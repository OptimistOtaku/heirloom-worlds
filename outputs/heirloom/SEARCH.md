# Adaptive search and human handoff

## Protocol before scoring

Keep [the Amazon license and attribution](DATA.md) and the [wave-three replay](DREAM.md). The 3,052 evaluation routes have already been inspected. Treat this as a retrospective regression study. New data and permission would be needed for an independent deployment claim.

The reference is the original ranker with **both** Dream skills enabled. Restore the observed prefix before every decision. Score on all 430,179 departures. No user answers, synthetic examples, scan outcomes, driver identifiers or future visit order enter the predictors.

1. Reconstruct the 9,895 answers outside the original 12-stop list. Compare adding the next 12, 36, 84 or all unvisited alternatives in directed travel order. Extra candidate rows measure ranking work. Actual wall-clock cost depends on implementation and hardware.
2. Fit a shortlist omission classifier and a base error classifier on training shards 0–31. Fit a separate conditional model on **training** omissions to score every excluded option using advance planning data, the unordered remaining set and the recorded prefix. The predictor can never see whether the upcoming choice is actually missing.
3. On training shards 32–33 choose an omission-risk cutoff targeting roughly 12% of departures. Never expand a complete list. On expanded decisions, rank **all** unvisited alternatives outside the list. Use shards 34–41 to learn when the best challenger should replace the incumbent, with a fixed positive raw-score cutoff. Keep the incumbent on ties. No within-list swaps.
4. Rank cases for review using predicted error risk. Set thresholds for target review shares of 0%, 1%, 5%, 10% and 20% on training shards 42–47. Default to 5%. These are targets, not quotas. The frozen upstream model saw these training routes. No evaluation labels enter fitting or threshold selection. Freeze the packet before scoring.
5. Report shortlist recoveries separately from correctly chosen outsiders. Count regressions and matches among automated decisions. Keep a shadow proposal on every deferred row so that a request for help never earns artificial credit. The reviewer can choose a different remaining stop or defer. The app sends no requests to people and makes no claim of receiving expert testimony.

## Reconstruct the reference

Run in `outputs/heirloom` with the optional training requirements and the original [data pipeline](DATA.md) and [Dream files](DREAM.md) present. Intermediate arrays remain in the ignored local research workspace.

```sh
python -B tools/omission_study.py --verify
python -B tools/search_inputs.py train
python -B tools/search_routes.py train
python -B tools/search_inputs.py eval
python -B tools/search_routes.py eval
```
## Fit and verify

The training fit was [frozen before scoring](https://github.com/OptimistOtaku/heirloom-worlds/commit/f3a89c8). Use the same Python environment as the Dream pipeline. The fixed LightGBM seeds and portable scorer checks make the numerical policy inspectable. No GPU, cloud account or remote compute is required. Native preprocessing and fitting can take several minutes.

```sh
python -B tools/fit_search.py
python -B tools/score_search.py
python -B tools/index_review.py
```

The optional indexer verifies every proposal against the TSV, then creates a read-only worklist of the 85,804 departures eligible under at least one review setting. The generated SQLite database is about 129 MB on the development machine. It stays in the ignored research workspace. Without it the app still runs the frozen policy over 28 illustrative decisions, including both improvements and regressions. The review index is independent of the training packet.

After [setting up Future AGI Agent Learning Kit](FI_LOCAL.md), regenerate the local receipt using PowerShell. This never contacts the hosted service.

```powershell
$result = python -I -S -B tools/audit_search.py --sdk ../../work/fi-local --predictions ../../work/amazon-full/search.tsv
if ($LASTEXITCODE -ne 0) { throw "The adaptive search audit failed" }
$result | Set-Content -Encoding utf8 data/search_receipt.json
```

The [audit](tools/audit_search.py) reopens the Amazon sequence file after checking its digest, reconstructs the unvisited set and checks the full 12-stop shortlist on each row. It verifies all eligibility flags, inherited choices, historical targets, proposals and aggregate counts against the [saved result](data/search.json). The [receipt](data/search_receipt.json) covers **860,358** local equality checks, with one source comparison for each reference and proposal. Restart the app after regenerating files.

## What the policy actually observes

- The first two classifiers use the same top-two context that informed wave three, plus shortlist travel spread, zone counts, the prior pair model's margin and override flag. The omission model applies only when more than 12 stops remain. A complete shortlist has zero omission risk.
- The outside ranker trained on 14,588 original omissions among 600,941 training decisions. It learned to compare 1,296,962 outside options using 46 features, including directed travel, geographic estimates, neighborhood entries and exits, planned service and package windows. A schedule feature approximates elapsed time by summing previous travel estimates and planned service. It does not use actual leg durations.
- On an expansion, score every unvisited stop outside the shortlist. A separate binary comparator learns from those training pairs where the incumbent or challenger matches. It uses their travel context, original confidence and strength of the best new option. Otherwise retain the wave-three choice. A review model estimates error after reconsideration. Unexpanded cases use the original error model.
- The policy returns a proposal even when it asks for help. Treat that proposal as an offline comparison only. The selected threshold is applied before seeing the next recorded stop. The review page compares mean estimated and observed error in ten-point risk bands. Group counts matter, especially in the highest bands.

## Results on the previously examined partition

| Strategy | Additional candidate rows | Newly available of 9,895 | Still excluded |
|---|---:|---:|---:|
| Adaptive | 4,042,996 | 8,213 | 1,682 |
| Add up to 12 everywhere | 4,521,243 | 5,414 | 4,481 |
| Add up to 36 everywhere | 12,246,058 | 7,858 | 2,037 |
| Add up to 84 everywhere | 22,487,663 | 9,146 | 749 |
| Include every unvisited stop | 27,252,346 | 9,895 | 0 |

Adaptive search opened 52,233 lists (12.14%). It recovered 83.00% of missing targets using 14.84% of the extra candidate work of exhaustive expansion. The [static strategies](data/omissions.json) are availability comparisons only. They do not have measured prediction scores.

The challenger replaced the original proposal 850 times. It rescued **336** previously unreachable choices and displaced **189** correct choices. Both were wrong on 325 other switches. Overall agreement rose from 344,933 to 345,080 out of 430,179, a gain of 147 or 0.034 percentage points. There were 288 route-level gains, 158 losses and 2,606 ties. Ranking the newly visible stops remains the main limitation.

| Target review share | Actual queue | Errors in queue | Error share in queue | Agreement among unflagged proposals |
|---|---:|---:|---:|---:|
| 0% | 0 | 0 | — | 80.22% |
| 1% | 4,256 | 3,676 | 86.37% | 80.88% |
| 5% | 21,898 | 15,894 | 72.58% | 83.05% |
| 10% | 43,127 | 28,480 | 66.04% | 85.37% |
| 20% | 85,804 | 49,330 | 57.49% | 89.61% |

At the default budget of 5%, 339,076 of the 408,281 unflagged choices matched. There were 69,205 unflagged errors. Review identifies problems and reduces the number of fully automated decisions. No human answers are imputed and no improvement from human input is claimed.

## Local review

Open [Adaptive search](http://127.0.0.1:8731/#search). The recommended demo starts with DLA7, step 32. The 12-stop list favored YO. The policy widened the search to 128 options and proposed TR, then asked for help. Choose a stop or defer to reveal the recorded outcome. Try a smaller review target and see the same proposal proceed. Use **All flagged** to browse by estimated risk, with ties broken by row ID.

The review prompt excludes outcomes, omission flags and gallery selection categories. A separate local request fetches the recorded stop by decision ID after review. Votes stay in browser memory and reset with the session. No votes go to the server, alter the study or train a skill.

After a choice or deferral, **Replay in 3D** opens the same departure in a new tab. For example, [DLA7 step 32](http://127.0.0.1:8731/world.html?route=15&stop=32) shows the frozen planner at the 5% target, even if you changed the review budget. The city contains the full historical stop order for inspection. This local exercise cannot serve as a blind exam. Keep scored participants isolated from the replay archive and the browser.

Run `node tests/search.mjs` with the [browser prerequisites](../../README.md). The test checks threshold changes, risk bands, the review queue, requester isolation, a vote, a deferral and a reset. [Hosted sharing](FUTURE_AGI.md) is separate and requires specific authorization for any additional trace.
