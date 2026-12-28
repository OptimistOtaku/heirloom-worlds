# Dream Engine study protocol

Use the [Amazon data](DATA.md) for retrospective, noncommercial research. Predict the next recorded stop from the prefix and remaining set. The original model, data and reports are frozen. The evaluation partition was previously examined, including a shortlist correction. This work does not establish independent generalization.

## Two separate uses of evidence

- Explore all 101,964 misses in the old evaluation. Report exclusions and ranking mistakes, and show recurring high-risk conditions with denominators. These patterns motivate review questions. None of the answers, examples or pattern statistics are shipped to the learner.
- Fit two separate second-choice models using only the 6,112 training routes. When the recorded stop is one of the original model's top two, learn whether to promote the runner-up. Train on both misrankings and already correct choices. Leave single-candidate decisions alone. Count every decision in the evaluation, including missing candidates and third-or-lower answers that this intervention cannot fix.

## Before scoring

Freeze two 110-tree binary LightGBM classifiers with raw score threshold zero. The local skill applies when both candidates are in the current known zone. The boundary skill gets the other pairs, including unknowns. Exactly one applies per pair. A pair is ordered by frozen base score, with stable ties. The secondary comparison uses both options' visible attributes, score gaps, directed travel to each other, possible entries, exits and detours via unvisited alternatives. A two-stop comparison is a hypothetical cost calculation with estimated travel times.

The first model already saw the training records used to fit the two skills. These fits are in-sample stacking. Preserve the model before examining new scores. No threshold optimization against the evaluation. Each successor starts with the original 144-tree packet and no additional skills. Enabling a skill permits an override only within its scope. Revoking both must reproduce the original stop code on **every** decision. Evaluate matched stops, changed choices, corrections, regressions and changes where both choices missed. Report results even if a skill hurts agreement.

Run from `outputs/heirloom` after [compiling the full data](DATA.md). The ranking environment needs `requirements-train.txt`.

```sh
python -B tools/fit_dream.py
python -B -m unittest discover -s tests -p test_dream_inputs.py -v
```

## Reproduce the three branches

```sh
python -B tools/mine_failures.py --verify
python -B tools/score_dream.py
python -B tools/review_deck.py
```

Omit `--verify` to regenerate the atlas and masks. Scoring writes [the paired report](data/dream.json) plus the ignored `work/amazon-full/dream.tsv`. Run the [offline SDK setup](FI_LOCAL.md) before refreshing [the receipt](data/dream_receipt.json). Use PowerShell from the application folder.

```powershell
$result = python -I -S -B tools/audit_dream.py --sdk ../../work/fi-local --predictions ../../work/amazon-full/dream.tsv
if ($LASTEXITCODE -ne 0) { throw "Future AGI did not verify the replay" }
$result | Set-Content -Encoding utf8 data/dream_receipt.json
python -B -m unittest discover -s tests -v
```

Restart the server after updating evidence. A fresh checkout can use every Dream Engine control with standard Python and the committed evidence alone. Fitting, mining, full native scoring and rebuilding the review deck require the large local data and training packages. Install the isolated Agent Learning Kit environment only for the independent full recheck.

## What the atlas found

The [failure atlas](data/failure_atlas.json) joins every evaluation row to the original prediction TSV and checks the sequence and route subtotals. All **101,964** misses appear exactly once in ten categories. **9,895** answers were absent from the shortlist. **92,069** were ranked too low. In 66,054 of those misrankings the original, predicted and recorded stops were all in the same known zone.

We used the first byte of SHA-256 of each anonymized route ID to separate 1,553 discovery routes from 1,499 confirmation routes. The procedure searched 16 observable conditions and 120 pairs. It required 750 decisions from at least 150 routes and a miss rate ten percentage points above the discovery average. Pairs also had to exceed each constituent by five points. After limiting redundant groups, we measured the selected six again on the confirmation routes. Thresholds and ranking are in [the miner](tools/mine_failures.py). Conditions overlap. This exploratory split is inside an already examined dataset.

| Condition on confirmation routes | Misses | Decisions | Miss rate |
|---|---:|---:|---:|
| All decisions | 49,919 | 211,030 | 23.65% |
| Top two raw scores within 0.5 | 11,113 | 18,046 | 61.58% |
| Two shortest travel estimates within 10 s | 23,264 | 62,246 | 37.37% |
| Current known zone exhausted | 11,941 | 27,675 | 43.15% |
| Station departure | 1,310 | 1,499 | 87.39% |
| Shortest leg at least 180 s, dense destination | 835 | 1,145 | 72.93% |
| Chosen leg at least 60 s beyond nearest | 1,699 | 3,472 | 48.93% |

## What changed after transfer

The [frozen bundle](data/dream_skill.json) was committed at `e0e321a` before scoring. It depends on base `311241343728003a`. The local model saw 572,967 training pairs, including 96,670 examples where the runner-up was chosen. The boundary model saw 217,292 pairs, including 23,308 runner-up examples. Each model takes 81 numerical inputs. No route IDs, expert claims or evaluation rows are part of the packet.

| Active skills | Matched / 430,179 | Agreement | Recovered | Newly wrong | Choices changed |
|---|---:|---:|---:|---:|---:|
| Original | 328,215 | 76.30% | 0 | 0 | 0 |
| Inside the zone | 342,451 | 79.61% | 23,666 | 9,430 | 40,034 |
| Beyond the zone | 330,697 | 76.87% | 4,585 | 2,103 | 10,416 |
| Both | 344,933 | 80.18% | 28,251 | 11,533 | 50,450 |
| Both revoked | 328,215 | 76.30% | 0 | 0 | 0 |

Of 50,450 changed decisions, 10,666 switched between two incorrect answers. Comparing both skills with the base, 2,762 routes improved, 132 tied and 158 declined. Across all 36,859 close-score decisions, matches rose from 14,179 to 19,307. Station departures gained just 29 net matches. The two skills cannot recover any omitted stop. This is a concrete limit of reordering.

The full offline run re-scores every base candidate using a fresh independent copy after removing both skills. Future AGI Agent Learning Kit 0.3.8 runs 1,290,537 local Equals checks on the three outputs. The verifier separately requires exact restoration of each original code and compares all base predictions and answers to the frozen wave-two TSV. The downloadable receipt binds both reports and both prediction files by SHA-256.

## Live behavior and review

Each transfer or revocation creates a new tree interpreter containing only enabled skills. It evaluates 32 verified examples live, eight gains and eight losses per skill, deliberately spread across stations. A compact bit per decision lets the server combine precomputed outcomes across the full partition and each atlas group. The score on a selected category is conditional on the base having missed. The overall score also counts newly wrong choices. The live app never refits the model.

A random session ID and increasing revision keep simultaneous tabs isolated and reject stale grants. Each session retains at most 64 recent changes. Sessions are local, in memory and bounded to 64 planners. Refreshing starts a fresh planner. Revocation removes an add-on from this recipient and restores its behavior. It cannot erase exported files, delete memories in another system or revoke a downloaded copy.

**Blind review** gives a person six disagreements from the first 128 training routes. Select for a small original score gap before inspecting any target. Require a distinct station per skill and at least five options. Each illustration compares the travel estimates for two possible orders, with the same departure and pair. The recorded action is shown after a vote or deferral. Two examples match neither proposal. The answers are concealed in the interface only. This is a rehearsal, not a secure exam.

Choosing the skill's option on two of three examples suggests it for approval. The reviewer can approve, decline by leaving it inactive, or revoke later. No vote or flag leaves the browser. Only the requested skill change goes to the local server. An application test exercises these controls. No operator demonstration, endorsement, motive, realized time or economic effect has been established.

The [Amazon attribution and noncommercial license](DATA.md) apply to every derived example and research artifact.
