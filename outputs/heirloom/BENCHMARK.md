# Heirloom Worlds | 30 December 2026

[Six-page report and rehearsal](../Heirloom-Readiness.pdf) · [Demo slide](Heirloom-5M.png) · [Local evaluation instructions](FI_LOCAL.md) · [Track requirements](TRACKS.md)

## The line for the video

“We ran over five million offline comparisons with Future AGI. We tested the same decisions under different policies, including after taking a lesson away. On 96 Arena tasks, our competent agent passed every one. The idle and cheating agents passed none.”

Use the slide at 1:55 in the [rehearsal](../Heirloom-Readiness.pdf#page=6). Show a failed rule and the rollback live. The local tests approximate the organizer's test. Only the organizers can assess their own entrants.

## Reconcile 5,180,852 comparisons

All eleven jobs ran offline with Future AGI Agent Learning Kit 0.3.8. We count output comparisons or verdicts, including failures. We do not multiply by internal probes, training steps, browser tests or repeated invocations of an audit. No hosted export is part of this run.

| Job | Comparisons | Receipt |
|---|---:|---|
| Ranker, nearest, zone-first and early rules | 1,720,716 | [4 × 430,179](data/fi_receipt.json) |
| Dream base, skills, revoke | 1,290,537 | [3 × 430,179](data/dream_receipt.json) |
| Search base and proposal | 860,358 | [2 × 430,179](data/search_receipt.json) |
| Corrections base, skills, revoke | 1,290,537 | [3 × 430,179](data/lesson_receipt.json) |
| Arena | 288 | [3 policies × 96 tasks](data/arena_receipt.json) |
| Trials and controls | 6,644 | [Episode verdicts](data/trial_receipt.json) |
| Structured policies | 1,920 | [5 × 384](data/adapters/test.json) |
| Guest | 12 | [One draw](data/adapters/guest.json) |
| Dispatch | 144 | [Checks](data/dispatch_receipt.json) |
| Succession | 390 | [Checks](data/succession_receipt.json) |
| Discovery | 9,306 | [Checks](data/discovery_receipt.json) |

The first four jobs account for 5,162,148 checks on the same 430,179 decisions. The others add 18,704. Some of those also use historical examples. This measures evaluation volume. The count gives no guarantee of independent samples or correctness. See [adapter overlap](data/adapters/overlap.json) and [policy limitations](LEARNING.md). One useful improvement to show judges is the [shortcut that won until the exam changed](TRIALS.md).

## Two different questions about routing

**Given the recorded prefix, what comes next?** The full historical pipeline matched 345,080/430,179 (80.22%). The live base ranker matched 328,215 (76.30%). Against nearest travel the full system gains 56,200 matches. Its 95% paired gain interval is 12.92–13.21 percentage points. Against the base ranker it is 3.83–4.01 points. The [paired analysis](data/benchmark_accuracy.json) checks TSV digests, aligns labels and route boundaries and resamples entire routes 5,000 times with replacement (seed 1305, percentile intervals). These intervals measure variation within the observed panel. The 3,052 routes have been inspected in development. Future changes need fresh data for claims about generalization.

**What happens if the planner chooses every step?** [Per-route scores](data/benchmark_routes.json) cover 128 random routes from that same panel after excluding all 16 demo manifests (seed 13052026). Each planner starts at its depot. The generator never loads recorded order. The scorer checks complete permutations and joins reference sequences separately. The planner with both Dream skills uses the live dispatch implementation. The wider historical search policy is outside this experiment.

| Planner | Amazon score ↓ | Estimated min ↓ | Directed legs shared ↑ | Mean Kendall τ ↑ |
|---|---:|---:|---:|---:|
| Nearest travel | 0.10544 | 168.46 | 28.06% | −0.018 |
| Base ranker | 0.06141 | 172.20 | 30.65% | 0.029 |
| Both skills | 0.05861 | 166.66 | 33.11% | 0.025 |
| OR-Tools | 0.08742 | 147.72 | 30.70% | −0.011 |

The [Amazon/MIT challenge metric](https://bpb-us-e1.wpmucdn.com/sites.mit.edu/dist/e/2104/files/2021/03/20210308-AMZN-LMRRC-Info-Webinar-to-share.pdf#page=7) is sequence deviation multiplied by edit distance per edit. Our independent local implementation compares adjacent delivery positions for deviation and includes the closing depot in the edit calculation. Divide directed costs by their population standard deviation and shift the minimum to zero. A gap costs 1,000. See also the [public scoring implementation](https://github.com/donato-maragno/Amazon-LMRRC/blob/main/score.py). We did not enter an official leaderboard. Kendall τ compares all pairs of deliveries. Shared legs count identical directed edges out of 18,071, including departure. Other columns average routes equally.

[Google OR-Tools](https://developers.google.com/optimization/routing/routing_options) 9.14.6206 provides a travel baseline. One vehicle, fixed depot, free return arc, directed costs in tenths of a second, PATH_CHEAPEST_ARC then GREEDY_DESCENT. No optimality claim. Travel excludes return, time windows, service and waiting. Both skills win on sequence score on 101/128 routes. OR-Tools wins on estimated travel on 128/128. No measured delivery times, safety claims, driver intent or savings follow from these results. See [data credit and license](DATA.md).

## Reproduce from outputs/heirloom

**Clean export check, 30 December.** The original development tree passed all 255 tests. A Git export then exposed an Arena startup failure. Git had normalized the line endings of `tools/audit_search.py`, one of 28 files fingerprinted before the blind tests. Commit `b5b49a2` preserves the exact original bytes. Both frozen input lists now agree with the export. No policy, draw, score or integrity check changed.

The server running from that export with Python site packages disabled passed all 13 browser configurations across discovery, Arena and live dispatch, including narrow screens and 2D fallbacks. The isolated source suite reported 239 tests, OK with 12 optional data-dependent skips. The test harness used local Chrome and Playwright. A public release will need the same check on its final contents.

Use [the verified inputs and local prediction exports](DATA.md) outside Git. Use NumPy 2.4.3 for the bootstrap. Run the scorer in a separate environment with ortools==9.14.6206. Choose a new private path for the generated plans. The heavyweight dependencies are optional for the demo.

```sh
python -B tools/benchmark_accuracy.py ../../work/amazon-full --check
python -B tools/benchmark_paths.py ../../work/amazon-full ../../work/panel-private.jsonl
python -B tools/benchmark_score.py ../../work/amazon-full ../../work/panel-private.jsonl --check
python -B -m unittest discover -s tests -p test_benchmark.py -v
```

Use the SDK setup in [FI_LOCAL.md](FI_LOCAL.md). The first five commands print JSON for comparison with the receipts above. The remaining six verify frozen results.

```sh
python -I -S -B tools/evaluate_local.py --sdk ../../work/fi-local --predictions ../../work/amazon-full/predictions.tsv
python -I -S -B tools/audit_dream.py --sdk ../../work/fi-local --predictions ../../work/amazon-full/dream.tsv
python -I -S -B tools/audit_search.py --sdk ../../work/fi-local --predictions ../../work/amazon-full/search.tsv
python -I -S -B tools/audit_lessons.py --sdk ../../work/fi-local --predictions ../../work/amazon-full/lessons.tsv
python -I -S -B tools/audit_arena.py --sdk ../../work/fi-local
python -I -S -B tools/certify.py --sdk ../../work/fi-local --check
python -I -S -B tools/evaluate_adapters.py --sdk ../../work/fi-local --phase test --check
python -I -S -B tools/paired_guest.py check --sdk ../../work/fi-local
python -I -S -B tools/audit_dispatch.py --sdk ../../work/fi-local --check
python -I -S -B tools/audit_succession.py --sdk ../../work/fi-local --check
python -I -S -B tools/audit_discovery.py --sdk ../../work/fi-local --check
```

To regenerate this dated report with the server running, set SHOTS to an existing private screenshot folder, run `node tests/discover.mjs`, then `node tools/readiness.mjs <screenshot-folder>` with Chrome and playwright-core. The renderer checks the counts, uses the captured split city and checks page clearance. Review any dated narrative before reusing the report after a change of model or dataset.
