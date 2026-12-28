# Heirloom Worlds

**Test the handover before the expert leaves.**

Heirloom Worlds learns to rank possible next stops from recorded Amazon delivery sequences and tests whether a fresh planner can use it on different routes. The illustrated city is schematic. All scored decisions come from the [2021 Amazon Last Mile Routing Research Challenge Dataset](https://registry.opendata.aws/amazon-last-mile-challenges/).

This noncommercial research prototype uses all 9,164 matching routes in the eight AWS files under CC BY-NC 4.0. Read [data attribution, changes and reproduction](outputs/heirloom/DATA.md) before reuse. See [the project](outputs/heirloom) and [verified offline Future AGI evaluation](outputs/heirloom/FI_LOCAL.md).

## Start here

Python 3.11 or later is sufficient. The local app includes its data, fonts, icons and browser code. No API keys, database, npm installation or cloud services are required to run it.

```sh
cd outputs/heirloom
python -B server.py --port 8731
```

Open [Heirloom Worlds on localhost](http://127.0.0.1:8731/). Stop the local server with Ctrl+C. Use the repository's [masterplan](outputs/masterplan.md) for the research, product vision, delegation and continuation notes.

1. **World** — Replay a driver's recorded next stop or switch to the nearest alternative. Use the clock, zoom, playback and site labels. The diagram is schematic and travel is estimated.
2. **Learn** — Compare the options from one of 898,415 training decisions. Inspect how the trees weighed heading, travel, proximity, zone history and workload.
3. **Contrast** — Replay a real miss and examine the contribution of each feature to the model score. The driver’s rationale is unknown.
4. **Inherit** — Download the versioned 144-tree skill. Approval runs a fresh Python interpreter over all 70 held-out gallery cases and reveals the full precomputed evaluation.
5. **Test** — Open **What changed within a zone?** to see where the old and new policies diverged. Filter the full route table, replay a miss, and inspect the evaluation traces. The local recheck button appears when the isolated SDK and prediction file are present.

## Dream Engine

Open [Dream](http://127.0.0.1:8731/#dream) from the navigation rail. [Study protocol, methods and reproduction](outputs/heirloom/DREAM.md) · [Failure atlas](outputs/heirloom/data/failure_atlas.json) · [Future AGI audit](outputs/heirloom/data/dream_receipt.json)

1. **Failure atlas** accounts for all 101,964 misses. Compare six risk patterns on two disjoint groups of routes. Inspect a real mistake, flag a question for review, or see how a skill changes that group.
2. **Blind review** asks you to compare two possible orders in six real training decisions. Choose a stop or defer. Your votes stay in this tab. They can suggest a skill for review. Approval is separate.
3. **Skill transfer** starts a fresh planner with the wave-two ranking model. Inherit the two add-ons individually or together. Switch between gains and losses, then revoke either one. Watch the original choice return. Each update runs the portable interpreter on 32 examples and recombines the saved results across every evaluation decision.

## Results on Amazon's evaluation files

| Policy | Exact matches | Agreement on 430,179 decisions |
|---|---:|---:|
| Nearest by estimated travel | 288,880 | 67.15% |
| Always prefer current zone | 312,192 | 72.57% |
| Wave one · 300-second zone penalty | 313,151 | 72.80% |
| Wave two · 24-feature ranking model | 328,215 | 76.30% |
| Wave three · inside-zone skill only | 342,451 | 79.61% |
| Wave three · boundary skill only | 330,697 | 76.87% |
| **Wave three · both skills** | **344,933** | **80.18%** |
| After revoking both | 328,215 | 76.30% |

The two new skills use only training examples to learn when the second-ranked stop should go first. They corrected 28,251 misses while introducing 11,533 new ones. The net gain was 16,718 matches. All 430,179 original predictions were reproduced after revocation. An independent [offline receipt](outputs/heirloom/data/dream_receipt.json) covers 1,290,537 Future AGI Equals comparisons. Revocation applies to the local recipient. An exported packet stays with whoever downloaded it.

### Wave-two baselines

The wave-two policy matched 15,064 more choices than wave one. The actual stop ranked in the top three 93.62% of the time. The shortlist omitted 9,895 actual stops. Every omission counts as a miss.

Across 20,354 cases in which the two models chose **different stops within the current zone**, the learned model alone matched 13,369. The original alone matched 3,420. Both missed 3,565. This is a diagnostic subset of decisions across 2,950 routes. [Reproducible comparison](outputs/heirloom/data/zone_check.json)

Future AGI Agent Learning Kit 0.3.8 rescored all four predictions on every evaluation row offline. [Evaluation receipt](outputs/heirloom/data/fi_receipt.json) · [SDK instructions](outputs/heirloom/FI_LOCAL.md) · [Optional cloud tracing](outputs/heirloom/FUTURE_AGI.md). No hosted trace is claimed.

### Scope

The registry describes 9,184 routes. The AWS objects contain 6,112 training and 3,052 evaluation routes, 20 fewer than published. All eight files were joined. No route IDs cross the split, though 17 stations do. [Input manifest](outputs/heirloom/data/inputs.json) · [Audit](outputs/heirloom/data/partition_audit.json)

Each decision begins from recorded history. This retrospective experiment measures next-stop imitation. It cannot establish driver intent, end-to-end routing quality, delivery success or savings. The initial evaluation was repeated after correcting a shortlist bug. Treat this split as a regression benchmark going forward.

## Check a change

From `outputs/heirloom` run the offline tests.

```sh
python -B -m unittest discover -s tests -v
```

[Reproduce the data](outputs/heirloom/DATA.md) separately if source verification is needed. For optional interface tests, leave the server running and open a second terminal in `outputs/heirloom`. With Node 22 and a local Chrome, Chromium or Edge executable, run the commands below. Set `CHROME_PATH` to a custom executable if needed.

```sh
npm ci --ignore-scripts
node tests/browser.mjs
node tests/dream.mjs
```

The test covers replay, model explanations, approval, held-out comparisons and trace inspection at three viewport sizes. `node assets.mjs` regenerates only the offline font and icon subset. The accompanying license files live in `web/assets`.

## Code map

- [Dream Engine](outputs/heirloom/heirloom/dream.py) manages local successors and evidence. [Mining](outputs/heirloom/tools/mine_failures.py), [pair training](outputs/heirloom/tools/fit_dream.py) and [three-way scoring](outputs/heirloom/tools/score_dream.py) run separately.
- [Data compiler](outputs/heirloom/heirloom/features.py) reconstructs choice sets without exposing subsequent decisions.
- [Training](outputs/heirloom/tools/fit_full.py) fits one gradient-boosted classifier. [Evaluation](outputs/heirloom/tools/score_full.py) ranks candidates with the frozen model.
- [Transfer](outputs/heirloom/heirloom/skill.py) reproduces numeric tree traversal with only Python. [World](outputs/heirloom/heirloom/world.py) validates model and audit integrity.
- [Server](outputs/heirloom/server.py) serves the [interactive workspace](outputs/heirloom/web/app.js) and [schematic city](outputs/heirloom/web/diorama.js). Approval is a local interaction.
- [Future AGI](outputs/heirloom/heirloom/fi_local.py) independently checks the predictions. [Observe](outputs/heirloom/heirloom/observe.py) is an optional, count-only cloud exporter. Only mock transport has been tested.
- The [original sample](outputs/heirloom/heirloom/amazon.py) is preserved for regression. All 13 of its routes occur in the full training split.
