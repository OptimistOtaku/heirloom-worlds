# Two new model candidates

The live planner remains frozen. We trained CatBoost 1.2.10 and XGBoost 3.5.0 to reassess the two highest-ranked stops from the 144-tree LightGBM planner. Both use 81 action-time features. They receive no future stop code. The separate Python scoring process reloads the weights and validates their byte hashes and feature order. The deployment artifact is local to this workspace.

Training used the 790,259 eligible decisions on 6,112 training routes where two distinct options existed and one was recorded. The ranking model saw these same routes during training, so this is in-sample stacking. On the previously inspected 3,052-route evaluation panel we counted all 430,179 decisions, including those where neither option could win. The selection threshold was 0.5. The ensemble averages the two probabilities. No refit followed scoring.

| Policy | Matches | Agreement | Gained vs base | Lost vs base |
|---|---:|---:|---:|---:|
| Original ranker | 328,215 | 76.30% | — | — |
| Previous two Dream skills | 344,933 | 80.18% | 28,251 | 11,533 |
| CatBoost | 346,159 | 80.47% | 28,977 | 11,033 |
| XGBoost | 346,072 | 80.45% | 29,338 | 11,481 |
| Mean probability | **346,315** | **80.50%** | 29,133 | 11,033 |

[Model receipts](data/pair_results.json) · [Previous result](DREAM.md) · [Separate historical pipeline](BENCHMARK.md) · [Data and rights](DATA.md). This is historical next-stop agreement given the true prefix. The team has not established a global state-of-the-art result, lower driving time from these classifiers, an independent generalization score or performance in another organization. The [official Amazon challenge](https://www.math.uwaterloo.ca/tsp/amz/) evaluated complete sequences on different data and a different metric.

## Reproduction

First compile the Amazon choice and search caches from the preserved full input workspace. Use Python 3.13, NumPy 2.4.3, LightGBM 4.6.0, CatBoost 1.2.10 and XGBoost 3.5.0. Choose a new private output path for training. Scoring works from the saved manifest and both weight files. No cloud calls.

```sh
python -B tools/compare_pair_models.py train ../../work/pair-experiment
python -B tools/compare_pair_models.py score ../../work/pair-experiment
```

[CatBoost](https://arxiv.org/abs/1706.09516) and [XGBoost](https://arxiv.org/abs/1603.02754) are the algorithms used here. For the last five unrestricted stops we separately tested a small exact search with [a portable preference](data/finish_skill.json). That experiment optimizes an explicitly specified objective. Keep the results separate.
