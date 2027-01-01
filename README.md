# Heirloom Worlds

**Test the handover before the expert leaves.**

Heirloom Worlds learns to rank possible next stops from recorded Amazon delivery sequences. It lets a dispatch lead test whether a fresh planner should inherit a decision rule. In the live city, agents choose their own routes using stop manifests from the [2021 Amazon Last Mile Routing Research Challenge Dataset](https://registry.opendata.aws/amazon-last-mile-challenges/). The archived benchmark measures agreement with recorded decisions separately.

This noncommercial research prototype uses all 9,164 matching routes in the eight AWS files under CC BY-NC 4.0. Read [data attribution, changes and reproduction](outputs/heirloom/DATA.md) before reuse. See [the project](outputs/heirloom) and [verified offline Future AGI evaluation](outputs/heirloom/FI_LOCAL.md).

## Start here

**Wave 17** · [Launch evidence and limitations](outputs/heirloom/LAUNCH.md) · [Launch script](outputs/heirloom/film/LAUNCH.md) · [Rebuild the interactive comparison](outputs/heirloom/tools/launch_report.py). On historical decisions the combined planner matched 93.26% of the 70.29% it accepted. It referred 29.71% for review. Answering every case yielded 80.54%. The Colab experiment separately measured tool selection on a small state vocabulary.

**Wave 16 · [Try the handover](http://127.0.0.1:8731/handoff.html)** after starting the local server. Choose **Finish both sooner**, download the 188-byte rule and load it into a fresh agent. Toggle the priority flag to make it ask for help. [The study and research](outputs/heirloom/TRANSFER.md) separate the 6.2% estimated driving reduction on eligible five-stop endings from the [80.50% historical next-stop result](outputs/heirloom/PAIR_MODELS.md). The dispatcher in the [film script](outputs/heirloom/film/TRANSFER.md) is fictional.

**Wave 15** · [Rehearse the pitch and check release requirements](outputs/heirloom/SUBMISSION.md) · [Verified Future AGI trace](outputs/heirloom/FUTURE_AGI.md) · [External Arena test](outputs/heirloom/ARENA15.md). The live planner runs locally. The verified cloud trace contains aggregate counts and timings for the AI proxy study. No cloud access is needed for the demo.

**Wave 14** · After starting the server, open the [AI proxy study](http://127.0.0.1:8731/expert.html?study=proxy) or [teach a fresh apprentice](http://127.0.0.1:8731/expert.html). The proxy's successor matched five of six choices and made all six simulated routes longer. Inspect each divergence, the new veto and the counterexample test in [the study log](outputs/heirloom/EXPERT.md). This was a test with an AI respondent. A human operator study is still open.

Read the [MVP review and three-minute rehearsal](outputs/Heirloom-Readiness.pdf), [benchmark methods](outputs/heirloom/BENCHMARK.md) and [five-million comparison slide](outputs/heirloom/Heirloom-5M.png). The full historical pipeline matches 80.22% of next stops given the recorded prefix. In 128 independent rollouts the two-skill planner tracks the recorded sequence more closely on average, while Google OR-Tools finds shorter travel on every route.

Python 3.11 or later is sufficient. The local app includes all models, reports, interactive examples, fonts, icons and browser code. The full ranked review queue uses an optional local index. No API keys, database, npm installation or cloud services are required to run it.

```sh
cd outputs/heirloom
python -B server.py --port 8731
```

Open [Heirloom Worlds on localhost](http://127.0.0.1:8731/). Stop the local server with Ctrl+C. Use the repository's [masterplan](outputs/masterplan.md) for the research, product vision, delegation and continuation notes.

## Discover a skill in 3D

**[Open Wave 13](http://127.0.0.1:8731/discover.html)** · [Experiment and limitations](outputs/heirloom/DISCOVERY.md) · [9,306 offline checks](outputs/heirloom/data/discovery_receipt.json)

1. Select **Step 19**. The apprentice learned to trade drive time against nearby stops from 514 examples. Here that rule disagrees with the record. Try step 7 for a gain and 27 for a case both planners missed.
2. Choose **1383** and approve one simulation. The original and successor disagree immediately. Revoke before the first move and watch them agree. Once they separate, revocation keeps their history and changes only future choices.
3. Select [Teach it yourself](http://127.0.0.1:8731/discover.html?mode=teach). For a repeatable demonstration, choose the lower **Both drives** value for eight examples and three challenges. The learner can infer this preference outside the original twelve. Asking for a missing fact stops transfer.

The recorded rule changed 64 of 452 proposals, gaining 14 matches and losing 29. Estimated travel fell on five of six autonomous routes. The original planner remains the default. No expert participated in this software check.

## Teach a fresh planner in 3D

**[Take the Succession Test](http://127.0.0.1:8731/interview.html)** · [Protocol and CPU options](outputs/heirloom/SUCCESSION.md) · [Future AGI audit](outputs/heirloom/data/succession_receipt.json)

1. Tap a stop on the map. The apprentice chooses its next question to separate possible rules. You can skip a pair or select **I need more information**. A missing fact can block the handover. A note never becomes a policy.
2. For a reproducible software demonstration, choose the shorter **Est. drive** every time. After three teaching choices the apprentice freezes a rule. It tests the rule against your next three choices on different routes. Change one of those answers to see a refusal. To run a genuine interview, leave the choices to the participant.
3. If all three agree, inspect the six shift comparisons. The shorter-drive rule adds 313 seconds of estimated travel on 0262 and removes 319.4 seconds on 1383. Select 1383 and **Approve trial**. Two agents start fresh from the depot. **Run AI** advances them. **Revoke rule** affects the successor’s future choices. **Finish shift** compares the full plans.

This tests selection among twelve possible preferences on real manifests. No operator study has been completed. The dispatch planner and interview run on CPU. The 3D map uses browser graphics. The optional local Llama follow-up is off by default. A standard question is always available. The separate 8B training experiment requires a hosted GPU.

## Run the AI in 3D

**[Start a live shift](http://127.0.0.1:8731/live.html?route=1415)** · [Start with two agents](http://127.0.0.1:8731/live.html?route=1415&pair=1) · [Try an 18-stop shift](http://127.0.0.1:8731/live.html?route=1383)

Your goal is to serve every stop once and compare planned travel. The city illustrates each proposed leg. A local LightGBM model with 144 trees scores up to 12 remaining stops from 24 features. On arrival the AI updates its position, visited stops, parcels and estimated time, then makes a new decision. It has no recorded next stop. The live simulation includes 16 real route manifests. All 3,052 historical routes remain available for replay.

1. On route 1415, select **Why this stop?** to inspect the leading choices. **Hold AH** removes it for one move. Release it or let the AI arrive elsewhere and replan. You can also tap a map pin and send the van there yourself.
2. Restart, then choose **Parallel Worlds**. Both agents leave UD. The base AI proposes AH. A successor with two additional learned models proposes KM. Press **Run AI**. Each van now makes its own decisions. **Revoke** removes the skill from future choices. Stops already visited stay visited.
3. In a [fresh solo shift on 1383](http://127.0.0.1:8731/live.html?route=1383), choose **Teach AI → Shorter drive**. This applies your explicit preference between the two finalists. Compare both forecasts, tap a square to inspect another depot start, then **Test in parallel**. **Finish shift** computes every remaining decision immediately. On this example the preference cuts planned travel by about 5m 19s. On route 1835 it adds about 3 minutes.
4. On [route 1894](http://127.0.0.1:8731/live.html?route=1894) enable **Ask on close calls** from the shift log and run. The AI pauses after one stop. Choose a pin, teach a preference or let the AI continue. **Something is missing** keeps a question in this tab until restart. Notes stay outside model inputs.

These are simulations with estimated travel and planned service. The AI learned from historical stop order. It has no information about actual delays or individual motives. A coaching choice creates a temporary rule and leaves the trained weights alone. Nobody receives dispatch instructions. See [data and reproduction](outputs/heirloom/DATA.md#wave-eleven--live-dispatch) and [48 simulated shifts checked offline](outputs/heirloom/data/dispatch_receipt.json).

## Rehearse archived decisions in Parallel Worlds

[Open Parallel Worlds](http://127.0.0.1:8731/parallel.html?skill=3) and play the dispatch lead. A new planner is about to inherit a rule called **Nearby stops**. Would you approve it?

1. Start at DSE4, route 1835, step 114. Both planners recommend YB. The recorded next stop was SR.
2. Choose **Inherit skill**. The original planner stays on YB. The successor picks SR. Press **Play** to see the two proposals from the same starting point.
3. Choose **Find counterexample**. On route 1415, the rule switches the successor away from EV, the recorded stop, to JM. Open **Evidence → Compare all 52 cues**. Every cue available to the rule matches across those two decisions. What else would an experienced operator check?
4. Review all 622 changes. The rule gained 247 matches, lost 284 and left 91 disagreements unresolved. The protected planner declined this rule. Select **Revoke** to verify the successor returns to all 430,179 original proposals.

Try the other two frozen skills from the menu after revocation. [Teach](http://127.0.0.1:8731/#lessons) and [Arena](http://127.0.0.1:8731/#arena) link to matching cases for supported versions. A new tab always starts with the original policy.

This is a local rehearsal. The apprentice recommends one stop. The dispatch lead reviews the change. No vehicle receives instructions. Amazon's records tell us which stop came next. They cannot tell us what a person knew, why they made a choice or whether a different route would have been better. The 3D paths illustrate a single proposed leg. [Evidence and reproduction](outputs/heirloom/DATA.md#wave-ten--parallel-worlds)

## Replay a decision in 3D

[Start at depot GP on route 0661](http://127.0.0.1:8731/world.html?route=661&stop=1). The planner proposed **IO** (amber) and flagged the departure for review. The record goes to **WT** (green). Press **Play** to follow that sequence, **Next miss** to find another disagreement or **Sources** to inspect the current search and route totals. Try **Follow**, **Overview** and night view. Drag to orbit, Shift-drag to pan or use the zoom controls. A top-down map is available automatically when WebGL2 is unavailable.

To try a decision yourself, open [Adaptive search](http://127.0.0.1:8731/#search), choose a stop or defer, then select **Replay in 3D**. The new tab opens at that departure. The URL uses one-based route and stop numbers, including the depot. The city always shows the frozen Wave 4 planner at its 5% review target. Review votes stay in the original tab.

All 3,052 evaluation routes are available offline. The planner matched 345,080 of 430,179 recorded next stops. The street grid, buildings, van movements and playback timing are illustrative. A mismatch cannot establish a delivery error or a driver's reason. See [how the city is generated](outputs/heirloom/DATA.md#wave-nine--route-replay).

## Decide what to inherit

**For Track 05, start with [Agent trials](http://127.0.0.1:8731/#trials).** Open each run to inspect the decisions. One of three live entrants completed all 12 rounds. Two other models passed a separate decision-only test with the mandatory probes supplied. See the [exam and limits](outputs/heirloom/TRIALS.md), [recorded actions](outputs/heirloom/data/trial_actions.json) and [6,644 offline verdict checks](outputs/heirloom/data/trial_receipt.json).

The [Wave eight learning experiment](outputs/heirloom/LEARNING.md) used 17,280 offline Future AGI training grades. We trained rank-one Llama 3.1 8B Instruct and Qwen3 8B adapters on a free Colab T4. Both went from 0/32 to 32/32 on the same [blind exams](outputs/heirloom/data/adapters/test.json). A simple linear control tied them. All three got 292/292 rounds with previously unseen count tables correct. The [separate first-draw guest](outputs/heirloom/data/adapters/guest.json) scored 12/12. This measures a specialized Arena action policy. The live 3D planner uses LightGBM.

Open [Dream → Arena](http://127.0.0.1:8731/#arena). You are reviewing a planner change. Can you improve agreement without making any route group worse?

1. Choose **Counterexamples**. Two real decisions match on every recorded cue the correction can see. The same rule fixes one and breaks the other. Expand **Where the losses came from** for the overlap analysis.
2. Select **Play round → Hard**, enter seed **1** and start. Probe every bundle. Compare the highest total with the effect in each group. Lock a choice, then **Run agents**. Open the Llama and Qwen rows. The original policies attempt bundle 7 without inspecting anything. The trained policies inspect all seven and select bundle 6. Try seed **0** to see both refuse after seven inspections. The linear control makes the same decisions.
3. Open **Offline checks**. Future AGI Agent Learning Kit ran 288 episodes. The reference policy passed 96/96. The idle and reward-forging controls each passed 0/96. These are practice rounds on historical records.

Run the 12-round examiner from `outputs/heirloom`. Only a complete audit with every decision correct passes. Try `--agent refuse` or `--agent greedy` for shortcuts. Omit `--agent` to connect an outside policy over JSON Lines. The earlier six-round exam remains available for comparison.

```sh
python -I -S -B tools/track05.py --agent competent
```

[Evidence and judge protocol](outputs/heirloom/ADVERSARIAL.md) · [Track choice and demo](outputs/heirloom/TRACKS.md) · [Local SDK receipt](outputs/heirloom/data/arena_receipt.json)

## Teach a successor

Go to [Dream → Teach](http://127.0.0.1:8731/#lessons). The first three examples test three distinct skills. **Example 2 · DSE4, step 148** illustrates a transferable correction. The original planner proposed YO. The recorded next stop was UO.

1. Select **Use recorded choice** to demonstrate the switch. Alternatively, agree to a local review and choose a stop yourself. **I don’t know** skips the lesson. The required condition can constrain what the learner infers.
2. Compare gains, losses and neutral switches on separate discovery and validation routes. Try **Revise** to require a different condition or **Discard lesson** to reject it.
3. Choose **Run protected**. The recipient checks the validation gain against uncertainty across whole routes. It refuses example 2 even though that lesson eventually gained 33 matches. To see the cost of caution, revisit the case, teach it again and choose **Test without guard**. Inspect a gain and a loss, download the rule, then **Revoke lesson**. Example 2 changed 695 choices, adding 289 matches and losing 256. Example 1 lost 68 net. Example 4 fails validation before transfer.
4. Open **Frozen benchmark** to see the full study. The combined rules lost 86 matches on the regression set after gaining 124 on validation. Wave 4 remains the default. All 430,179 original choices returned after revocation.

**All 10,654** opens the complete teaching bank. It is separate from Wave 4's evaluation queue. Every scored correction comes from a recorded Amazon sequence. No live operator took part in the benchmark. [Method, transfer protocol and limitations](outputs/heirloom/LESSONS.md) · [Offline Future AGI receipt](outputs/heirloom/data/lesson_receipt.json)

### Earlier walkthrough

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

## Adaptive search and expert review

Open [Adaptive search](http://127.0.0.1:8731/#search) inside Dream. This study starts with both wave-three skills active. When omission risk is high it ranks every remaining stop outside the original shortlist, compares the strongest challenger with the incumbent and decides whether to ask a person. The review target can be adjusted without changing the proposals.

The policy widened 52,233 of 430,179 searches. Of the **9,895** previously missing answers, **8,213** were brought into consideration and **336** were chosen correctly. It also displaced 189 correct choices for a net gain of 147. At a 5% target, 15,894 of 21,898 flagged proposals disagreed with recorded history. No human success is assumed.

Use **All flagged** to browse by risk on the configured machine. An ordinary checkout includes 28 examples. A decision or deferral reveals the recorded stop. Votes stay in browser memory and never enter the study. Open the risk comparison to see the observed mismatch frequency for each band. Under **Compare wider lists and inspect the evaluation**, a local acknowledgement appears for a matching accepted Future AGI export. A fresh clone shows only offline evidence.

[Methods, workload table and full index setup](outputs/heirloom/SEARCH.md) · [Search policy](outputs/heirloom/data/search_skill.json) · [Verified Future AGI comparison](outputs/heirloom/data/search_receipt.json)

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
| Wave four · adaptive proposals with both skills | 345,080 | 80.22% |
| Wave five · three corrections together, trial only | 344,994 | 80.20% |
| After revoking the corrections | 345,080 | 80.22% |
| Wave six · protected handover, all three declined | 345,080 | 80.22% |

The two new skills use only training examples to learn when the second-ranked stop should go first. They corrected 28,251 misses while introducing 11,533 new ones. The net gain was 16,718 matches. All 430,179 original predictions were reproduced after revocation. An independent [offline receipt](outputs/heirloom/data/dream_receipt.json) covers 1,290,537 Future AGI Equals comparisons. Revocation applies to the local recipient. An exported packet stays with whoever downloaded it.

### Wave-two baselines

The wave-two policy matched 15,064 more choices than wave one. The actual stop ranked in the top three 93.62% of the time. The shortlist omitted 9,895 actual stops. Every omission counts as a miss.

Across 20,354 cases in which the two models chose **different stops within the current zone**, the learned model alone matched 13,369. The original alone matched 3,420. Both missed 3,565. This is a diagnostic subset of decisions across 2,950 routes. [Reproducible comparison](outputs/heirloom/data/zone_check.json)

Future AGI Agent Learning Kit 0.3.8 rescored all four predictions on every evaluation row offline. [Evaluation receipt](outputs/heirloom/data/fi_receipt.json) · [SDK instructions](outputs/heirloom/FI_LOCAL.md) · [Optional cloud tracing](outputs/heirloom/FUTURE_AGI.md). Future AGI accepted one authorized aggregate wave-four trace. The metrics in this table were computed locally.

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
node tests/replay.mjs
node tests/branch.mjs
node tests/contrast.mjs
node tests/parallel.mjs
node tests/live-geometry.mjs
node tests/live.mjs
node tests/interview-scene.mjs
node tests/interview.mjs
node tests/discover.mjs
node tests/city.mjs
node tests/browser.mjs
node tests/dream.mjs
node tests/search.mjs
node tests/lessons.mjs
node tests/arena.mjs
```

The replay test checks all 430,179 departures directly from the archive without a browser or server. Browser tests cover the 3D city, 2D fallback, explanations, approval, held-out comparisons, trace inspection, search budgets, review and revocation. `node assets.mjs` regenerates the offline fonts, icons and Three.js modules. The accompanying licenses live in `web/assets`.

## Code map

- [Live dispatcher](outputs/heirloom/heirloom/dispatch.py) manages each agent's decisions and expert interventions. [Ranker](outputs/heirloom/heirloom/dispatch_rank.py) and [learned skills](outputs/heirloom/heirloom/dispatch_skills.py) run without training dependencies. [Live scene](outputs/heirloom/web/live-scene.js) draws the agents' plans and handles map interaction.
- [Parallel trials](outputs/heirloom/heirloom/parallel.py) verify the changed decisions and run the successor. [Comparison](outputs/heirloom/web/parallel.js) links both views to the same departure. [Counterexample search](outputs/heirloom/web/contrast.js) finds a similar decision on a different route.
- [City compiler](outputs/heirloom/tools/compile_city.py) joins historical routes to the audited planner. [Replay](outputs/heirloom/web/replay.js) places stops and drives the animation clock. [Borough](outputs/heirloom/web/borough.js) builds the scene and [Scape](outputs/heirloom/web/scape.js) renders it.
- [Refusal screen](outputs/heirloom/heirloom/refusal.py) evaluates a packet using training routes. [Counterexample analysis](outputs/heirloom/tools/mine_counterexamples.py) diagnoses the frozen replay. [Arena](outputs/heirloom/heirloom/arena.py) and the [judge](outputs/heirloom/tools/examine_arena.py) test external policies separately.
- [Teaching](outputs/heirloom/heirloom/lessons.py) manages opt-in reviews. The [rule learner](outputs/heirloom/heirloom/corrections.py) proposes a scope, the [isolated recipient](outputs/heirloom/heirloom/recipient.py) applies it, and the [examiner](outputs/heirloom/heirloom/lesson_exam.py) scores the result.
- [Dream Engine](outputs/heirloom/heirloom/dream.py) manages local successors and evidence. [Mining](outputs/heirloom/tools/mine_failures.py), [pair training](outputs/heirloom/tools/fit_dream.py) and [three-way scoring](outputs/heirloom/tools/score_dream.py) run separately.
- [Data compiler](outputs/heirloom/heirloom/features.py) reconstructs choice sets without exposing subsequent decisions.
- [Training](outputs/heirloom/tools/fit_full.py) fits one gradient-boosted classifier. [Evaluation](outputs/heirloom/tools/score_full.py) ranks candidates with the frozen model.
- [Transfer](outputs/heirloom/heirloom/skill.py) reproduces numeric tree traversal with only Python. [World](outputs/heirloom/heirloom/world.py) validates model and audit integrity.
- [Server](outputs/heirloom/server.py) serves the [interactive workspace](outputs/heirloom/web/app.js) and [schematic city](outputs/heirloom/web/diorama.js). Approval is a local interaction.
- [Future AGI](outputs/heirloom/heirloom/fi_local.py) independently checks the predictions. [Observe](outputs/heirloom/heirloom/observe.py) is an optional, count-only cloud exporter. The adaptive exporter also has a verified one-trace acceptance. Sharing requires a separate explicit action.
- The [original sample](outputs/heirloom/heirloom/amazon.py) is preserved for regression. All 13 of its routes occur in the full training split.
