# The decision he never wrote down

[Timed script](film/TRANSFER.md) · [Try the live case](http://127.0.0.1:8731/handoff.html) · [Downloadable rule](data/finish_skill.json) · [Model comparison](PAIR_MODELS.md) · [Dataset and license](DATA.md)

## What the product transfers

Imagine a skilled dispatcher leaving. The team keeps a record of where each van went, but the log rarely explains which trade-off mattered. Heirloom reconstructs a decision, asks the person to identify the goal, tests the consequences and gives a new agent a rule that a manager can withdraw. The film uses a fictional dispatcher called Simon. No actual employee was interviewed. The underlying Amazon example and the timing comparisons are real dataset calculations.

### 1. World Model Generator

The [compiler](heirloom/features.py) aligns route and package records, the recorded sequence and a directed matrix of estimated drive times. At each decision we separate what has happened from what comes next. The state includes the current stop, remaining work, available travel costs and constraints. Selecting a stop advances the simulated clock, marks that delivery served and changes the available choices. The office and streets are authored 3D scenery. We generate the operational state from structured records. Arbitrary office geometry, PDF policy extraction and reconstructing a person’s thoughts are outside this implementation.

The historical model asks which available stop came next. The original LightGBM ranker proposes candidates. The new CatBoost and XGBoost experiment reorders its two finalists. The mean of their probabilities matched 346,315 of 430,179 recorded decisions, or 80.50%. The model comparison is offline. The demo uses a separate decision rule. It does not silently change the live ranker.

### 2. Dream Engine

The [study](tools/finish_study.py) looked for decisions that separate two explanations. Among 5,368 eligible two-stop training endings, 281 had different unique winners for nearest first and quickest finish. In 119, the recorded order matched quickest finish. We chose the median benefit among those 119 to make the question concrete. Choosing B could reflect a priority package, a shorter finish or something outside the dataset. Ask the dispatcher before encoding a reason.

| First stop | First leg | Next leg | Estimated total |
|---|---:|---:|---:|
| A | 65.7 s | 42.3 s | 108.0 s |
| B | 69.1 s | 30.4 s | 99.5 s |

The film’s answer expresses a goal, to minimize total driving when no delivery has priority or a time window. We set that goal explicitly for the experiment. No human validation is implied. The rules are limited to two through five unserved deliveries. In a five-stop world there are 120 permutations. The engine evaluates them all, retaining the lowest total directed travel time. A separate dynamic programming calculation checks the minimum.

### 3. Inheritance Package

The [188-byte file](data/finish_skill.json) carries the objective, scope, units, required inputs, depot-return assumption and instruction to ask. It contains no transcript, answer sheet, employee identity or model weights. The agent already needs a compatible interpreter and a tool for ordering stops. A model with no such tools cannot perform the task by reading 188 bytes.

A [clean Python process](heirloom/receive_finish.py) loads the standard LightGBM planner independently. It receives anonymous candidate features and a matrix for the current job, ranks the next stop, uses the skill for its whole finish and reranks without the skill to check restoration. The [browser demonstration](web/handoff.js) transfers the same file to a new JavaScript worker. For this small illustration the unassisted browser baseline is nearest first. It has no study memory. A priority flag makes it ask rather than dispatch. A new goal, deadline or missing observation needs review.

## What changed in simulation

We used all 3,052 previously inspected evaluation routes as the starting panel. Keep each recorded prefix up to the final five deliveries, hide the suffix order and start every policy at the same stop. Exclude 639 routes where the five stops fail the package and time-window eligibility check. Assume no additional priority constraints in the scenarios. Service, waiting, depot return and actual delivery times are outside this metric. The model’s earlier choices are fixed by the recorded prefix and therefore do not measure end-to-end autonomous routing.

| Comparator | Estimated seconds before | After exact search | Shorter | Tied | Longer | Reduction |
|---|---:|---:|---:|---:|---:|---:|
| Original LightGBM planner | 795,419.5 | 746,079.2 | 1,129 | 1,284 | 0 | 6.203% |
| Nearest first | 786,314.9 | 746,079.2 | 1,060 | 1,353 | 0 | 5.117% |

[Aggregate result](data/finish_results.json) · [Training contrast](data/finish_question.json). The fresh process restored the original first recommendation on 2,413/2,413 checks. Across 289,560 possible orders, each original order was itself an option, so zero longer endings follows from exact minimization of this particular cost. The improvement measures the size of the opportunity under these assumptions. No causal claim about actual drivers, real time savings or universal superiority follows.

The earlier [AI-proxy trials](film/HANDOFF.md) asked whether inferred rules would help on whole shifts. They exposed travel regressions, including 46.4% in the first study. The new test scopes the rule to an explicit objective and a bounded horizon. It leaves those earlier findings intact. The existing 5,180,852 offline checks, 15-stage Observe trace and 96 Arena tasks per control are separate project evidence. No new hosted traces were sent for this film.

## Research and product decisions

- [Process Mining Manifesto, van der Aalst et al.](https://doi.org/10.1007/978-3-642-28108-2_19) motivates reconstructing a workflow from event records. Heirloom uses a dispatch-specific compiler. We do not claim automatic discovery of any company’s complete operating model.
- [Critical Decision Method, Klein, Calderwood and MacGregor](https://doi.org/10.1109/21.31053) motivates asking about a particular incident and the cue that changed the choice. [Asking Easy Questions, Bıyık et al.](https://proceedings.mlr.press/v100/biyik20a.html) supports making comparisons answerable. The example uses a short scripted question.
- [Ross, Gordon and Bagnell](https://proceedings.mlr.press/v15/ross11a.html) explain the effect of visiting states induced by a learner’s own decisions. That motivates checking complete simulated branches alongside single next-stop matches.
- [SelectiveNet](https://proceedings.mlr.press/v97/geifman19a.html) motivates considering coverage alongside accuracy. Our abstention checks are explicit scope conditions. We did not train SelectiveNet.
- The pretrained components and baselines are described in [the comparison](PAIR_MODELS.md). This is neither a submission to the Amazon leaderboard nor an independent state-of-the-art result. A credible claim of human transfer requires a new participant with direct experience and a prospectively agreed objective. See the [interview procedure](HUMAN.md).

## Reproduce

Start the server as in the [README](../../README.md). The interactive page runs offline. Select **Finish both sooner**, download the file and choose **Load into fresh agent**. Toggle **Test a priority delivery** and observe the request for help. Clear it and revoke the rule. Try **Nearest first** to confirm the answer changes. For a local command-line version use `python -B tools/handoff_demo.py`.

For the aggregate experiment use the full private Amazon data in the expected work folder, Python and NumPy, and an existing private directory. Copy data/finish_skill.json there as skill.json. Run from outputs/heirloom.

```sh
python -B tools/finish_study.py teach ../../work/my-run
python -B tools/finish_study.py assess ../../work/my-run
python -B -m unittest discover -s tests -p test_finish.py
```

The first run of the study hit the older demo archive’s 16-bit travel storage limit. The analysis now uses the full input matrix with single-precision model features and integer tenths of a second for the exact search. No route was dropped to work around this. A recheck in a separate process reproduced the same totals.

## Film and handoff

The 174-second edition is local in outputs/Heirloom-The-Handover.mp4. It uses original characters, on-screen dialogue, ambient sound and effects. No spoken narration or music is included. The local model archive is outputs/Heirloom-Models.zip. The previous film is preserved. Do not upload either cut, individual captures, weights, participant records or runtime credentials to the repository. Review usage rights before public distribution.

For rendering, follow [the original setup](film/HANDOFF.md), using a fresh private SHOTS directory and the local trace image as trace.png. With the app on port 8731 run `node film/handoff_capture.mjs`. This verifies the transfer at desktop and phone widths and captures the 96 app frames. Set EDITION to transfer, WIDTH to 1920, RENDER to 0,174 and CUT to heirloom. Run `node film/render.mjs`, then `python -B film/transfer_foley.py <output.wav>`. Mux heirloom0.h264 at 24 fps with the 48 kHz WAV into an MP4. The master decoded with 4,176 frames. Its SHA-256 is 4bfcb09e443ffc7d0d8c99b4a9e02aa2c6418f70eeda700704a0c25e4886dec8. The compute logs and model artifacts remain in work/codex-cleanup/w16-transfer/evidence.
