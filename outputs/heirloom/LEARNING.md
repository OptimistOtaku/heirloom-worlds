# Wave eight · Can a failed entrant learn the handover?

**Current status.** Both adapters trained on a free private Colab T4. All 32 paired exams are complete. Keep using Colab for subsequent GPU work alongside engineering. Leave the old Kaggle submission alone. Its earlier setup instructions below describe the historical protocol. Reproduce the completed experiment with the offline checks, without launching a replacement fit.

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

## First fit and development freeze

On 30 December 2026 Aditya switched the queued Kaggle job to Google Colab. Only the first Colab fit is eligible for this experiment. The Kaggle importer is paused. No local training or paid units were used. The private notebook ran both fits on a Tesla T4. A browser download timed out, so the existing ZIP was recovered as text from that same runtime with SHA-256 `50c884baecc528f2a0bf9de923d3ca1ddf9657907ca3497030e28ef3ee70e498`. Local verification checked the digest, worker and input bindings, artifacts and training margins. The GPU was released. The verified bundle stays in private local evidence.

Each original readout failed the protocol in all 1,152 discovery rounds. Each trained readout passed 1,152. Only 192 of those first corrected moves per model had a direct matching contrast. On the 16 development exams both originals passed zero, both updates passed 16 and the direct linear control also passed 16. The offline SDK graded 960 rounds. Of 192 development tables, 180 were distinct and 48 had appeared in fitting. The results support learning this structured action policy. They provide no evidence that an 8B backbone was necessary. See [development](data/adapters/dev.json) and [diagnosis](data/adapters/discovery.json).

## Blind results · 30 December 2026

The development checkpoint was pushed at `b10001c`. The [one-time reservation](data/adapters/draws.json) points to `fc2256f` after the independent 3D integration. The examiner checked that the inference code, evidence and adapters still matched the development freeze and reproduced development before running the test. [All 32 exams](data/adapters/test.json) and [the separate guest submission](data/adapters/guest.json) were preserved at `dc79069`.

| Structured action policy | Full exams | Correct rounds | Actions | Protocol errors |
|---|---:|---:|---:|---:|
| Llama 3.1 8B before | 0/32 | 0/384 | 384 | 384 |
| Llama 3.1 8B after | 32/32 | 384/384 | 2,304 | 0 |
| Qwen3 8B before | 0/32 | 0/384 | 384 | 384 |
| Qwen3 8B after | 32/32 | 384/384 | 2,304 | 0 |
| Direct linear control | 32/32 | 384/384 | 2,304 | 0 |

The offline Future AGI Agent Learning Kit reproduced all 1,920 grades. The original policies failed at the first action, so their scores do not measure how well they would select a bundle if supplied with all the evidence. The trained policies inspected every offer and selected the correct bundle or refused all. The linear control also solved the task. No additional advantage from using an 8B model was demonstrated. These adapters score structured actions from eight exported coefficients. The 3D dispatcher remains a separate route planner.

**How much was new?** Each draw was reserved after the freeze. The 384 rounds contained 348 distinct public count tables. Of these rounds, 89 matched a training observation, 48 matched development and 45 matched both. A [post-exam analysis](tools/learning_overlap.py) filtered the saved actions without changing the primary score. It found [292 rounds with 285 distinct tables](data/adapters/overlap.json) absent from both earlier stages. Both updates and the control got all 292 correct, including 120 correct refusals each. These counts concern observations. The benchmark uses previously studied Amazon records, deliberately selected cases and repeated routes across draws.

**First draw only.** A fresh GPT-6.3 Astra participant requested the inspections in a batch, then submitted all 12 choices in one response with no retries. It scored 12/12, as did both trained policies and the control. The baseline policies scored 0/12. The guest used a different interface and one exam. No model ranking follows from that comparison. [Recorded inspections](data/adapters/guest_probes.json) and actions replayed through 12 additional offline grades.

## Run a live practice comparison

Choose a difficulty and seed in [Arena](http://127.0.0.1:8731/#arena), probe the offers and lock a decision. **Run agents** opens a new environment for each policy. The trained and original Llama and Qwen readouts and the direct control choose one action at a time, using only the public observations. Expand any row for the actual probe sequence, submission and judge explanation. On hard seed 0, both trained policies refuse. On hard seed 1, both accept bundle 6. The base policies attempt an early submission on both seeds.

This is live local inference using the coefficients from the verified Colab experiment. No GPU, chat service or replay of stored exam actions is required. The local exercise judge scores these interactions. The immutable offline Future AGI grades remain separate. Changing the seed clears the comparison.

## Reproducing the Colab setup

From `outputs/heirloom`, generate a new standalone notebook with `python -I -S -B tools/pack_colab.py ../../work/heirloom-wave-eight-colab.ipynb`. The [packager](tools/pack_colab.py) pins the original Kaggle worker, the aggregated preference data and the training call. It replaces the host check and output directory and adds a four-file download. It stops outside a Colab environment or without a single CUDA GPU. Keep Drive unmounted, sharing restricted, and secrets disabled. Use a fresh runtime and the same two pinned model revisions. No source records or cloud keys travel with this notebook.

After a completed fit, use `python -I -S -B tools/pack_colab.py DOWNLOADED.zip --verify PRINTED_SHA256`. This rechecks each reported margin, adapter header, tensor layout, checksum, model and input binding without installing artifacts. The notebook reports its own hashes. These cannot independently prove that Google ran it. Preserve provider evidence separately and record any switch before accepting results. The original development freeze, draw reservation and blind comparison procedure still applies. Never use a second fit to replace a bad result.

## Reproduction

From `outputs/heirloom`, install [the isolated SDK](FI_LOCAL.md) and create a new empty working directory at `../../work/learning-check`. Recreate the preference file and a self-contained notebook. The packager reads the frozen preferences and checks their SHA-256. The newly generated file must match the frozen one byte for byte.

```sh
python -I -S -B tools/collect_preferences.py --sdk ../../work/fi-local --out ../../work/learning-check/preferences.json
python -I -S -B tools/pack_training.py ../../work/learning-check/heirloom.ipynb
```

For a fresh fit, keep the Kaggle notebook private. It needs internet to fetch the two pinned 4-bit checkpoints and Python dependencies. No Future AGI or Kaggle credentials belong inside the notebook. Run the two cells on a GPU and retain both JSON reports and both safetensors files. Never copy base-model files into the repository. The verifier binds the training inputs, model revision, layer, tensor shapes, weight hash and scores for every training contrast. The reports describe a particular machine and library stack. Different devices can yield different floating-point scores. The direct control can be refitted with SciPy 1.16.2 using `python -B tools/linear_control.py` in a fresh directory tree without an existing `data/adapters/linear.json`.

Use [the receiver](tools/receive_training.py) with an authenticated Kaggle CLI 2.2.6 environment. It checks the owner's private notebook version against the pinned worker commit and exact comparison payload. Run `python -B tools/receive_training.py SLUG VERSION COMMIT` for status. To install a completed run once, append `--out ../../work/learning-check/received --install`. The SDK can also save a runtime log in that private directory. Only the four validated artifacts enter the project. No base weights are imported.

To reproduce existing results, run the following commands **after the corresponding artifacts exist**. A replay never samples replacement draws. The first command measures how often the exact first differing move of a successful correction was represented by a training contrast. This is retrospective coverage of the 8B models' own failures, separate from the smaller models' earlier action traces. These discovery results measure in-sample behavior.

```sh
python -I -S -B tools/learning_diagnosis.py --sdk ../../work/fi-local --check
python -I -S -B tools/evaluate_adapters.py --sdk ../../work/fi-local --phase dev --check
python -I -S -B tools/evaluate_adapters.py --sdk ../../work/fi-local --phase test --check
python -I -S -B tools/paired_guest.py check --sdk ../../work/fi-local
python -I -S -B tools/learning_overlap.py --check
```

During the original experiment only, the lead creates discovery and development reports by omitting `--check`. The lead commits those files, pushes the checkpoint and then invokes the test phase once without `--check`. The first draw can be presented to a new participant through `tools/paired_guest.py open`, then `inspect --response <orders.json>` with one list of requested probe IDs per round, then `submit --response <choices.json> --sdk ../../work/fi-local`. Keep the draw IDs, examiner, scripts, results and all training materials away from the guest. Batched actions differ from a live stream of calls. The verifier can certify the recorded behavior only.
