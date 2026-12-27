# Heirloom Worlds

**Test the handover before the expert leaves.**

Heirloom Worlds learns a next-stop preference from recorded Amazon delivery sequences and tests whether a fresh planner can use it on different routes. The illustrated city is schematic. All scored decisions come from the [2021 Amazon Last Mile Routing Research Challenge Dataset](https://registry.opendata.aws/amazon-last-mile-challenges/).

This noncommercial research prototype uses a 13-route subset under CC BY-NC 4.0. Read [data attribution, changes and reproduction](outputs/heirloom/DATA.md) before reuse. See [the project](outputs/heirloom) and [Future AGI setup](outputs/heirloom/FUTURE_AGI.md).

## Start here

Python 3.11 or later is sufficient. The local app includes its data, fonts, icons and browser code. No API keys, database, npm installation or cloud services are required to run it.

```sh
cd outputs/heirloom
python -B server.py --port 8731
```

Open [Heirloom Worlds on localhost](http://127.0.0.1:8731/). Stop the local server with Ctrl+C. Use the repository's [masterplan](outputs/masterplan.md) for the research, product vision, delegation and continuation notes.

1. **World** — Replay a driver's recorded next stop or switch to the nearest alternative. Use the clock, zoom, playback and site labels. The diagram is schematic and travel is estimated.
2. **Learn** — Inspect how 11 different zone-switch penalties fit 1,451 decisions across nine training routes. Use the slider to examine sensitivity.
3. **Contrast** — See a recorded exception. No driver motive is available.
4. **Inherit** — Inspect and download a versioned, one-parameter ranking skill. Approve the local transfer.
5. **Test** — Compare a fresh successor against both nearest-stop and fixed same-zone policies on four other routes. Replay a miss and inspect or download the evaluation counts. Reset clears local UI progression.

## Findings and limitations

| Policy | Exact next-stop agreement on 587 held-out choices |
|---|---:|
| Nearest by estimated travel time | 386 (65.8%) |
| Prefer a candidate in the current known zone | 430 (73.3%) |
| Inherited zone-switch penalty | 431 (73.4%) |

The small learned policy gains one match over a strong simple heuristic. The agent sees the current zone and at most two candidate stops per decision. The recorded next stop falls outside that pair in 152 cases. We restore the recorded prefix after each prediction. These figures measure imitation on four routes. They do not measure end-to-end routing quality, driver intent or savings. This experiment uses neither an LLM nor a customer interview.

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

The test covers replay, penalty selection, approval, held-out comparisons and trace inspection at three viewport sizes. `node assets.mjs` regenerates only the offline font and icon subset. The accompanying license files live in `web/assets`.

## Code map

- [Importer](outputs/heirloom/tools/amazon_import.py) joins real source files and builds the compact extract.
- [Learner and evaluator](outputs/heirloom/heirloom/amazon.py) split routes, fit a policy and construct a fresh successor from the packet.
- [Server](outputs/heirloom/server.py) serves the local app and accepts explicit test or export requests. Approval is a local interaction, not authentication.
- [Workspace](outputs/heirloom/web/app.js) drives the [schematic city](outputs/heirloom/web/diorama.js) and evidence views.
- [Future AGI exporter](outputs/heirloom/heirloom/observe.py) sends count-only OTLP JSON after configuration and explicit opt-in. Its tests mock the receiver. Live ingestion has yet to be verified.
