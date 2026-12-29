"""Inspect a private Kaggle notebook version and verify outputs before importing them."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
import re
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from heirloom.arena import read
from heirloom.corrections import require
from tools.adapter_artifacts import ADAPTERS, MODELS, validate
from tools.pack_training import notebook


def check_source(remote, revision):
    """Match both cells to the pinned worker and the approved aggregate bytes."""
    require(re.fullmatch(r"[0-9a-f]{7,40}", revision), "Use a Git commit hash")
    worker = subprocess.check_output(
        ["git","show",revision+":outputs/heirloom/tools/kaggle_fit.py"],cwd=ROOT).decode("utf8")
    run = "".join(notebook()["cells"][2]["source"])
    code = ["".join(c["source"]) for c in remote["cells"] if c["cell_type"] == "code"]
    require(code == [worker,run], "Unexpected executable cell in the remote notebook")
    return sha256(worker.encode()).hexdigest()


def collect(api, slug, version, revision, destination=None, install=False):
    from kaggle.api.kaggle_api_extended import ApiGetKernelRequest
    require(re.fullmatch("heirloom-[a-z0-9-]+", slug) and version > 0, "Invalid notebook version")
    owner = api.get_config_value("username")
    ref = f"{owner}/{slug}/{version}"
    with api.build_kaggle_client() as client:
        req = ApiGetKernelRequest()
        req.user_name, req.kernel_slug = owner, slug
        req.version_label = f"v{version}"
        result = client.kernels.kernels_api_client.get_kernel(req)
    metadata = result.metadata
    require(metadata.is_private and metadata.enable_gpu and metadata.ref == f"{owner}/{slug}",
            "Expected the owner's private GPU notebook")
    digest = check_source(json.loads(result.blob.source), revision)
    status = api.kernels_status(ref).status.name
    print("Verified private worker", digest[:12], "version",version,metadata.machine_shape,status)
    if status != "COMPLETE" or destination is None:
        return status
    destination.mkdir(parents=True, exist_ok=True)
    require(not any(destination.iterdir()), "Choose an empty private download directory")
    api.kernels_output(ref, path=str(destination), quiet=True,
                       file_pattern=r"^(llama|qwen)\.(json|safetensors)$")
    pairs = read("training_preferences.json")["pairs"]
    outputs = {}
    for name in MODELS:
        for ext in (".json", ".safetensors"):
            path = destination/(name+ext)
            require(path.is_file() and path.stat().st_size < 100000, "Missing or oversized output")
            outputs[path.name] = path.read_bytes()
        info = json.loads(outputs[name+".json"])
        validate(info,outputs[name+".safetensors"],name,pairs)
        print(name,info["gpu"],info["before"]["wins"],"to",info["after"]["wins"],"of",len(pairs))
    if install:
        require(all(not (ADAPTERS/name).exists() for name in outputs), "Do not overwrite a checkpoint")
        for name, data in outputs.items():
            with (ADAPTERS/name).open("xb") as file:
                file.write(data)
    return status


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("slug")
    parser.add_argument("version",type=int)
    parser.add_argument("revision")
    parser.add_argument("--out",type=Path)
    parser.add_argument("--install",action="store_true")
    args = parser.parse_args()
    if args.install and not args.out:
        parser.error("Specify an empty download directory with --out")
    from kaggle import api
    collect(api,args.slug,args.version,args.revision,args.out,args.install)
