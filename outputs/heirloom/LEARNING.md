# Wave eight · Can a failed entrant learn the handover?

## Protocol before fitting

The [original agent runs](TRIALS.md) are fixed. Both local models failed every live episode, mainly by trying to finish without an audit. Their decision-only attempts also mishandled harmful switches and ties. We will address both using one learned action score per model. The base model checkpoint, the original external exam, reward and historical records stay unchanged.

- **Inputs, amended before fitting.** At Aditya's request use a private Kaggle GPU for [Llama 3.1 8B Instruct](https://huggingface.co/unsloth/Meta-Llama-3.1-8B-Instruct-bnb-4bit) and [Qwen3 8B](https://huggingface.co/unsloth/Qwen3-8B-unsloth-bnb-4bit). The earlier 1B and 2B failures supply action patterns only. Train a small rank-one update to the last feed-forward down projection by preference learning. Score the actions of a structured policy using model token logits on a shared vocabulary of evidence types. Arithmetic and candidate enumeration are fixed. The learned weights must determine when to probe, avoid repeats, submit, and select a bundle or refuse. No answer table, condition, draw, grader output, optimal mask, bundled reference policy or model-specific hand-authored preference at inference. Retain failing actions as negative examples of protocol behavior. Use the same structured interface with the update removed as the matched baseline. This tests specialized weight adapters. It does not retest free-form chat or rank these systems against the earlier GPT entrants.
- **Training and development.** Use only historical Amazon data. Reconstruct discovery (3,584 routes) for training and validation (2,016) for development. Reproduce earlier invalid action types on these training routes. Make the local Future AGI Agent Learning Kit run the actual environment and independently check the terminal rewards. Derive preferences from accepted versus failed traces. Never put the original exam observations or optimal bundles into training. Keep model selection confined to the training and development partitions. These splits concern the new learner. The original route planner already used Amazon training data.
- **Blind evaluation.** Commit both learned checkpoints, inference code, evaluation rules and the development results before generating 32 fresh 128-bit draws. Use the unchanged Wave seven sampler and scorer on its 3,052 historical routes. Neither draw IDs nor route outcomes are accessible to the policy. Give both adapters and their frozen baselines the same draws. Require every action, with no automatic probing, action repair or retries. Each exam needs all 12 rounds correct to pass. Report all 32 exams even if a model regresses. Also report recurring public observations across partitions. New draws do not establish new real-world performance.
- **Evidence.** Save reproducible training settings, weight identifiers, failure counts, frozen-checkpoint identity, SDK totals, draw IDs after scoring, chosen actions and independent verification. Preserve any negative result. Do not distribute the original weights. The original lesson and trial receipts must still verify. No hosted Future AGI trace, paid training, public release or submission.

## Training inputs

The offline Future AGI Agent Learning Kit graded 17,280 trajectories over 96 discovery draws, each with 12 real cases. These include four distinct failed action sequences from 24 earlier rounds, counterfactual terminal choices and protocol violations. Replays generate 38,880 comparisons before deduplication, with 2,437 unique differences. Each comparison pairs a move on a successful path with one on a rejected path. This is offline preference optimization with an environment reward. The SDK supplies verdicts while PyTorch updates the projection. Only the [aggregated differences](data/training_preferences.json) and [worker](tools/kaggle_fit.py) are transferred to Kaggle. See the [Amazon attribution and noncommercial use terms](DATA.md).

## What the learner does

The [decoder](heirloom/action_policy.py) represents each available action with eight quantities. It distinguishes new probes, repeated probes, submissions with budget left and submissions without remaining budget. For submission it adds the magnitudes of positive and negative changes across groups separately, bundle size and ID. It exposes every submission at every step, including refusal. All fresh probes tie, so the original offer order determines inspection order. The policy must learn to prefer a fresh probe to a repeat or an early submission. The grader also checks all terminal choices. A wrong answer ends the episode immediately.

On Kaggle the model reads eight fixed evidence prompts. The difference between its yes and no logits prices each feature. We cache activations entering the last feed-forward down projection. A rank-one update changes its contribution to the final residual. The output direction is fixed along the language model's normalized readout. The input vector is learned in the span of the eight activations. LBFGS minimizes a squared hinge objective on unit-length differences weighted by the fourth root of their multiplicities. Only insufficient margins incur a ranking loss. The final normalization and label calculation use high precision. A second forward pass recomputes this custom readout from the saved tensors. The exported logits let a CPU score every action with exactly the same fixed arithmetic. The base model never receives the route table as text.

This architecture deliberately makes the reasoning boundary small. Full row rank gives the adapter eight independent degrees of freedom on these prompts. To measure the importance of the backbone we include a [direct linear control](tools/linear_control.py) trained on the same differences, minimizing the L1 norm subject to unit margins. If it matches the adapters, the experiment shows a transferable policy and supplies no evidence of a benefit from the 8B models over this simpler fit. The result cannot establish improved free-form reasoning, model scaling or a general advantage over another agent.

## Evaluation commitments

1. Run 16 development draws (82000–82015) for all five systems. Validation previously helped choose the three skills, so this remains an internal check. Freeze both adapters, the readouts, development report and implementation on private main.
2. Reserve 32 new draws once, using 128 bits of randomness per draw. Persist the reservation before executing any policy. Reuse it on interruption. Require 12/12 on each exam. Record every action, failure type, repeat of a complete public count table across partitions and independent SDK grade. Across draws the same historical routes may recur.
3. For a small side-by-side demonstration, reserve the **first** of those draws for a fresh GPT-6.3 Astra participant. Give it the public instructions and the opening states only. It must specify its own inspections. After those actions, show the counts it obtained and accept a single submission per open round. Report it separately as a batched, single-draw test. Do not extrapolate that result to 32 draws or combine it with Wave seven.

## Reproduction

From `outputs/heirloom`, install [the isolated SDK](FI_LOCAL.md) and create a new empty working directory at `../../work/learning-check`. Recreate the preference file and a self-contained notebook. The packager reads the frozen preferences and checks their SHA-256. The newly generated file must match the frozen one byte for byte.

```sh
python -I -S -B tools/collect_preferences.py --sdk ../../work/fi-local --out ../../work/learning-check/preferences.json
python -I -S -B tools/pack_training.py ../../work/learning-check/heirloom.ipynb
```

For a fresh fit, keep the Kaggle notebook private. It needs internet to fetch the two pinned 4-bit checkpoints and Python dependencies. No Future AGI or Kaggle credentials belong inside the notebook. Run the two cells on a GPU and retain both JSON reports and both safetensors files. Never copy base-model files into the repository. The verifier binds the training inputs, model revision, layer, tensor shapes, weight hash and scores for every training contrast. The reports describe a particular machine and library stack. Different devices can yield different floating-point scores. The direct control can be refitted with SciPy 1.16.2 using `python -B tools/linear_control.py` in a fresh directory tree without an existing `data/adapters/linear.json`.

To reproduce existing results, run the following commands **after the corresponding artifacts exist**. A replay never samples replacement draws. The first command measures how often the exact first differing move of a successful correction was represented by a training contrast. This is retrospective coverage of the 8B models' own failures, separate from the smaller models' earlier action traces. These discovery results measure in-sample behavior.

```sh
python -I -S -B tools/learning_diagnosis.py --sdk ../../work/fi-local --check
python -I -S -B tools/evaluate_adapters.py --sdk ../../work/fi-local --phase dev --check
python -I -S -B tools/evaluate_adapters.py --sdk ../../work/fi-local --phase test --check
python -I -S -B tools/paired_guest.py check --sdk ../../work/fi-local
```

During the original experiment only, the lead creates discovery and development reports by omitting `--check`. The lead commits those files, pushes the checkpoint and then invokes the test phase once without `--check`. The first draw can be presented to a new participant through `tools/paired_guest.py open`, then `inspect --response <orders.json>` with one list of requested probe IDs per round, then `submit --response <choices.json> --sdk ../../work/fi-local`. Keep the draw IDs, examiner, scripts, results and all training materials away from the guest. Batched actions differ from a live stream of calls. The verifier can certify the recorded behavior only.
