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

## Results on Amazon's evaluation files

| Policy | Exact matches | Agreement on 430,179 decisions |
|---|---:|---:|
| Nearest by estimated travel | 288,880 | 67.15% |
| Always prefer current zone | 312,192 | 72.57% |
| Wave one · 300-second zone penalty | 313,151 | 72.80% |
| **Inherited skill · 24 features** | **328,215** | **76.30%** |

The new policy matched 15,064 more choices than wave one. The actual stop ranked in the top three 93.62% of the time. The shortlist omitted 9,895 actual stops. Every omission counts as a miss.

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
```

The test covers replay, model explanations, approval, held-out comparisons and trace inspection at three viewport sizes. `node assets.mjs` regenerates only the offline font and icon subset. The accompanying license files live in `web/assets`.

## Code map

- [Data compiler](outputs/heirloom/heirloom/features.py) reconstructs choice sets without exposing subsequent decisions.
- [Training](outputs/heirloom/tools/fit_full.py) fits one gradient-boosted classifier. [Evaluation](outputs/heirloom/tools/score_full.py) ranks candidates with the frozen model.
- [Transfer](outputs/heirloom/heirloom/skill.py) reproduces numeric tree traversal with only Python. [World](outputs/heirloom/heirloom/world.py) validates model and audit integrity.
- [Server](outputs/heirloom/server.py) serves the [interactive workspace](outputs/heirloom/web/app.js) and [schematic city](outputs/heirloom/web/diorama.js). Approval is a local interaction.
- [Future AGI](outputs/heirloom/heirloom/fi_local.py) independently checks the predictions. [Observe](outputs/heirloom/heirloom/observe.py) is an optional, count-only cloud exporter. Only mock transport has been tested.
- The [original sample](outputs/heirloom/heirloom/amazon.py) is preserved for regression. All 13 of its routes occur in the full training split.
