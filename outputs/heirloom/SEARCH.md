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
