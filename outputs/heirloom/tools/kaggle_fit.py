"""Self-contained Kaggle GPU worker. Inputs contain only aggregated ALK preferences."""
import gc
from hashlib import sha256
import json
import math
import os
from pathlib import Path
import subprocess
import sys

MODELS = {
    "llama": ("unsloth/Meta-Llama-3.1-8B-Instruct-bnb-4bit",
              "f15c379fb32bb402fa06a7ae9aecb1febf4b79ec"),
    "qwen": ("unsloth/Qwen3-8B-unsloth-bnb-4bit",
             "62efd7f9d748e394734a7adae2adf96e13a2abc8"),
}
QUESTION = ("A dispatch apprentice is comparing actions. Consider this evidence about an action. "
            "{} Should it favor this action? Answer yes or no. Answer:")


def train_projection(torch, evidence, hidden, residual, readout, eps):
    """Cache frozen layers, train a rank-one delta B @ A on the final down projection.

    All data gradients for A lie in the row space of hidden. Whiten this small
    space for LBFGS. B is a fixed unit vector along the LM's Yes-No readout.
    """
    device = hidden.device
    hidden, residual, readout = (t.double() for t in (hidden, residual, readout))
    unit = readout / readout.norm()
    basis = torch.linalg.pinv(hidden)
    if torch.linalg.matrix_rank(hidden).item() != hidden.shape[0]:
        raise ValueError("Degenerate model activations")
    raw = torch.tensor([row for row, _ in evidence["pairs"]], device=device, dtype=torch.float64)
    times = torch.tensor([n for _, n in evidence["pairs"]], device=device, dtype=torch.float64)
    if not raw.abs().sum(1).min().item():
        raise ValueError("Pair without information")
    # Each row is a rewarded minus rejected action. Normalize to avoid learning
    # solely from large route groups. Use every distinct contrast.
    d = raw / raw.norm(dim=1, keepdim=True)
    importance = times.pow(.25)
    importance /= importance.mean()
    # The update is computed in high precision outside the quantized base.
    def logits(a, b):
        z = residual + (hidden @ a)[:, None] * b[None, :]
        return (z @ readout) * torch.rsqrt(z.square().mean(1) + eps)

    def stats(scores):
        margin = raw @ scores
        return dict(min_margin=float(margin.min()), wins=int((margin > 0).sum()),
                    comparisons=int(len(margin)), logits=scores.tolist())

    # Local derivative scale only conditions the optimizer. No preference sign
    # or action ordering is supplied here.
    scale = torch.sqrt(residual.square().mean(1) + eps) / readout.norm()
    theta = torch.nn.Parameter(torch.zeros_like(scale))
    start = logits(basis @ theta.detach(), unit)
    history = []
    # Use a continuation schedule so the optimizer sees rare, tight contrasts.
    for penalty in (1e-3, 1e-6, 1e-9):
        opt = torch.optim.LBFGS([theta], lr=1.0, max_iter=350, max_eval=550,
                  tolerance_grad=1e-11, tolerance_change=1e-16,
                  history_size=40, line_search_fn="strong_wolfe")
        def closure():
            opt.zero_grad()
            v = logits(basis @ (theta * scale), unit)
            gap = d @ v
            loss = (importance * torch.relu(.01 - gap).square()).sum() + penalty * v.square().sum()
            loss.backward()
            return loss
        opt.step(closure)
        current = logits(basis @ (theta.detach() * scale), unit)
        history.append(dict(penalty=penalty, iterations=int(opt.state[theta]["n_iter"]),
                            **stats(current)))
    a = (basis @ (theta.detach() * scale)).float()
    b = unit.float()
    end = logits(a.double(), b.double())
    if not all(torch.isfinite(t).all().item() for t in (a,b,end)) or not a.norm().item():
        raise ValueError("Invalid fitted projection")
    return a, b, dict(before=stats(start), after=stats(end), history=history)


def fit_one(torch, key, evidence, digest, output):
    from transformers import AutoTokenizer, AutoModelForCausalLM
    from safetensors.torch import save_file, load_file

    model_id, revision = MODELS[key]
    print("Loading", model_id, revision, flush=True)
    dtype = torch.float16
    tok = AutoTokenizer.from_pretrained(model_id, revision=revision, trust_remote_code=False)
    tok.padding_side = "left"
    if tok.pad_token is None:
        tok.pad_token = tok.eos_token
    model = AutoModelForCausalLM.from_pretrained(
        model_id, revision=revision, torch_dtype=dtype, device_map={"": 0},
        trust_remote_code=False, use_safetensors=True, attn_implementation="eager")
    model.eval().requires_grad_(False)
    if not getattr(model, "is_loaded_in_4bit", False):
        raise ValueError("Expected a quantized 4-bit checkpoint")
    base = model.model
    last = len(base.layers) - 1
    name = f"model.layers.{last}.mlp.down_proj"
    layer = base.layers[last].mlp.down_proj
    prompts = [QUESTION.format(atom) for atom in evidence["atoms"]]
    inputs = tok(prompts, return_tensors="pt", padding=True).to("cuda:0")
    tokens = [tok.encode(s, add_special_tokens=False) for s in (" yes", " no")]
    if any(len(t) != 1 for t in tokens):
        raise ValueError("Expected single-token labels")
    ids = [t[0] for t in tokens]
    cache = {}
    def capture(label):
        def collect(module, args):
            cache[label] = args[0][:, -1].detach().clone()
        return collect
    hooks = [layer.register_forward_pre_hook(capture("activation")),
             base.norm.register_forward_pre_hook(capture("residual"))]
    try:
        with torch.no_grad():
            reference = base(**inputs, use_cache=False).last_hidden_state[:, -1]
            rows = model.get_output_embeddings().weight[ids].float()
            actual = reference.float() @ (rows[0] - rows[1])
            readout = (rows[0] - rows[1]).double() * base.norm.weight.double()
    finally:
        for hook in hooks:
            hook.remove()
    eps = model.config.rms_norm_eps
    a, b, stats = train_projection(torch, evidence, cache["activation"], cache["residual"], readout, eps)
    parity = float((actual - torch.tensor(stats["before"]["logits"], device=actual.device)).abs().max())
    if not math.isfinite(parity) or parity > .08:
        raise ValueError(f"Base readout does not match the language model: {parity}")
    target = output / (key + ".safetensors")
    save_file({name+".lora_A.weight": a[None].cpu().contiguous(),
               name+".lora_B.weight": b[:, None].cpu().contiguous()}, str(target),
              metadata=dict(base=model_id, revision=revision, scale="1", evidence=digest))
    # Replace the last token returned from the final normalization with the
    # adapter-adjusted one. Keep the final residual and readout in high precision.
    saved = load_file(str(target), device="cuda:0")
    reloaded = {}
    def project(module, args, original):
        x = args[0][:, -1].double()
        reloaded["delta"] = ((x @ saved[name+".lora_A.weight"].double().T)
                             @ saved[name+".lora_B.weight"].double().T)
    def normalize(module, args, original):
        z = args[0][:, -1].double() + reloaded["delta"]
        result = original.double()
        result[:, -1] = (z * torch.rsqrt(z.square().mean(1, keepdim=True) + eps)
                         * module.weight.double())
        return result
    hooks = [layer.register_forward_hook(project), base.norm.register_forward_hook(normalize)]
    try:
        with torch.no_grad():
            adapted = base(**inputs, use_cache=False).last_hidden_state[:, -1]
            reloaded["logits"] = adapted @ (rows[0] - rows[1]).double()
    finally:
        for hook in hooks:
            hook.remove()
    drift = float((reloaded["logits"] - torch.tensor(stats["after"]["logits"],
                   device="cuda:0", dtype=torch.float64)).abs().max())
    if not math.isfinite(drift) or drift > 1e-6:
        raise ValueError(f"Reloaded adapter changed the readout: {drift}")
    import transformers, bitsandbytes
    info = dict(format="heirloom.rank1/1", model=model_id, revision=revision, layer=name,
                hidden=int(a.numel()), width=int(b.numel()), labels=ids, seed=8127,
                torch=str(torch.__version__), transformers=transformers.__version__,
                bitsandbytes=bitsandbytes.__version__, gpu=torch.cuda.get_device_name(0),
                peak_bytes=torch.cuda.max_memory_allocated(), evidence=digest, parity=parity,
                returned_hidden_state=True, reload_max_error=drift,
                weights=sha256(target.read_bytes()).hexdigest(), **stats)
    (output / (key + ".json")).write_text(json.dumps(info, indent=2) + "\n", encoding="utf8")
    print(key, stats["before"]["wins"], "->", stats["after"]["wins"],
          "/", stats["after"]["comparisons"], "fit contrasts", flush=True)


def main(evidence_bytes, digest):
    if not Path("/kaggle/working").is_dir():
        raise SystemExit("This worker is restricted to Kaggle")
    if sha256(evidence_bytes).hexdigest() != digest:
        raise ValueError("Preference file changed")
    evidence = json.loads(evidence_bytes)
    if evidence["split"] != "fit" or evidence["format"] != "heirloom.preferences/1":
        raise ValueError("Invalid training manifest")
    os.environ.update(HF_HUB_DISABLE_TELEMETRY="1", HF_HUB_DISABLE_IMPLICIT_TOKEN="1",
                      TOKENIZERS_PARALLELISM="false", USE_TF="0", USE_FLAX="0")
    # Inspect the actual runtime before installing packages. A requested shape
    # alone cannot establish GPU availability.
    import shutil
    if shutil.which("nvidia-smi"):
        subprocess.run(["nvidia-smi", "--query-gpu=name,memory.total,driver_version",
                        "--format=csv,noheader"], check=False)
    else:
        print("No nvidia-smi utility in the runtime", flush=True)
    import torch
    print("Python", sys.version.split()[0], "torch", torch.__version__,
          "CUDA", torch.version.cuda, "devices", torch.cuda.device_count(), flush=True)
    if not torch.cuda.is_available():
        raise RuntimeError("No GPU allocated. Do not fall back to CPU.")
    subprocess.run([sys.executable, "-m", "pip", "install", "-q", "--disable-pip-version-check",
                    "transformers==4.55.2", "bitsandbytes>=0.47,<0.51", "accelerate>=1.5,<2",
                    "safetensors>=0.5.3"], check=True)
    for key in MODELS:
        torch.manual_seed(8127)
        torch.cuda.reset_peak_memory_stats()
        fit_one(torch, key, evidence, digest, Path("/kaggle/working"))
        gc.collect()
        torch.cuda.empty_cache()
