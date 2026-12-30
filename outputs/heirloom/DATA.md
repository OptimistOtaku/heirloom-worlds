# Amazon delivery routes

Heirloom Worlds uses the [2021 Amazon Last Mile Routing Research Challenge Dataset](https://registry.opendata.aws/amazon-last-mile-challenges/), accessed 27–28 December 2026 UTC. Wave two uses all 9,164 routes present in the full inputs. A separate 13-route fixture remains for historical regression tests.

## Attribution and permitted use

Copyright Amazon.com, Inc. or its affiliates. All Rights Reserved. Amazon provides the challenge data under [Creative Commons Attribution–NonCommercial 4.0 International](https://creativecommons.org/licenses/by-nc/4.0/) ([legal code](https://creativecommons.org/licenses/by-nc/4.0/legalcode.txt)). Heirloom Worlds adapted the data as described below for noncommercial research. Keep this attribution, link to the license, and identify further changes when sharing. The license excludes commercial use. No Amazon endorsement is implied. The material comes without warranties.

Daniel Merchán, Jatin Arora, Julian Pachon, Karthik Konduri, Matthias Winkenbach, Steven Parks and Joseph Noszek (2022). [2021 Amazon Last Mile Routing Research Challenge: Data Set](https://doi.org/10.1287/trsc.2022.1173). *Transportation Science* 58(1), 8–11.

## Wave two · Complete AWS inputs

The [source manifest](data/inputs.json) contains the public URLs, byte lengths and SHA-256 digests of all eight objects (3,332,930,336 bytes). The full inputs are in the ignored research workspace. We read stop attributes, directed travel estimates, planned package service and recorded sequence. The published challenge uses a different leaderboard objective. We evaluate next-stop agreement on recorded history.

| Partition | Published routes | Matched IDs | Decisions | Packages | Candidate rows |
|---|---:|---:|---:|---:|---:|
| Training | 6,112 | 6,112 | 898,415 | 1,457,175 | 10,377,588 |
| Evaluation | 3,072 | 3,052 | 430,179 | 724,913 | 4,960,716 |

The [metadata audit](data/partition_audit.json) checked routes, visit order, station origins, duplicates, missing zones and ID overlap. The [compiler](heirloom/features.py) then required matching route and stop sets across all sources and complete travel matrices. The evaluation objects have 20 fewer routes than the registry advertises. Their absence remains unexplained. No extra observations were generated. The two partitions share 17 stations and one calendar date, with zero shared route IDs. They cannot establish unseen-driver, unseen-station or strictly future performance.

### Observation and model

At each recorded departure, expose the current and previous stop, past visits and unvisited set. Sort anonymized codes for deterministic ties. Keep the nearest unvisited stop geographically and the nearest by travel in the current known zone where available. Fill to at most 12 by estimated travel time. The order target, later stop ordering, scan outcomes, route quality scores, driver identifiers and actual completion outcomes are excluded from prediction features. The original prefix is restored for every decision. The candidate generator cannot infer new routes from an alternative history.

The 24 inputs include forward and reverse travel, travel rank, straight-line distance from anonymized positions, heading alignment, zone availability and history, onward options, local density, parcel count, service plan and progress. Candidate proximity can be inaccurate due to obfuscation. The estimated times and service plans are distinct from measured times. The learner fits a binary classifier for each candidate and ranks the candidates by raw score. Training proceeds in 12 disjoint batches of up to 512 routes, continuing a single LightGBM model by 12 trees per batch. Every shortlist miss supplies all-negative candidates. The resulting [skill](data/skill.json) contains the feature contract and trees, with no stored histories.

The old zone penalty is held fixed at 300 seconds. Its nearest-in-zone and nearest-overall choices remain available. Scores count all 430,179 decisions, even those that no shortlisted option can match. Top-three and coverage are computed on the same denominator. The [diagnostic gallery](data/full_report.json) deliberately selects examples of corrections and regressions against nearest, limiting each to two per station and outcome. Selection also requires a full shortlist, known zones, a positive travel difference and limited leg duration. It is illustrative. Feature contributions are differences of LightGBM TreeSHAP values between the learned choice and the nearest alternative. Their sum must match the gap in raw scores. They explain the model under its training distribution.

### Reproduce a full run

Use an isolated Python environment in a fresh checkout. Commands below run in `outputs/heirloom`. The download needs network access and several GB of storage. Training and replay share no credentials. An existing checkout can skip download when the raw files and hashes are intact.

```sh
python -m pip install -r requirements-train.txt
python -B tools/fetch_full.py
python -B tools/audit_full.py
python -B tools/compile_full.py
python -B tools/fit_full.py
python -B tools/score_full.py
python -B tools/zone_check.py
```

Compare `../../work/amazon-full/download.json` with [the committed manifest](data/inputs.json) before training. The fetcher resumes partial downloads. Completed local files are hashed and size-checked. Require a separate review before changing the trusted manifest. Use sequential commands on reruns because `--follow` is for a fresh streaming run only. The reusable choice shards and full prediction TSV stay in `work/amazon-full`. All reported counts can be recomputed. Retraining or rescoring overwrites the corresponding model and reports. If the version changes, regenerate the [Future AGI receipt](FI_LOCAL.md) and restart the server before using it. A stale receipt blocks the app. The trained packet and checked-in results suffice for viewing and case-level replay without native training packages.

**Correction history** — The first full-data version treated the first code as a reserved candidate if every same-zone travel cost was infinite. A regression test exposed this on the first DLA3 training decision. [The initial run](https://github.com/OptimistOtaku/heirloom-worlds/commit/1c7cb48) had 420,122 available answers and 328,201 matches. [The fix](https://github.com/OptimistOtaku/heirloom-worlds/commit/9203a43) reserves a slot only when an eligible stop exists. We refitted with the same hyperparameters and rescored the full partition, reaching 420,284 available answers and 328,215 matches. Report this as a repeated evaluation. Reserve a new test source before further tuning.

## Wave one · Archived regression fixture

This section describes the original sample only. Its 13 routes all occur in the official training inputs. Keep the old four-route score out of the current test metrics.

### Source files and local split

The importer uses all 13 matching route IDs across these four files in the AWS **training** directory. The [challenge schema](https://github.com/MIT-CAVE/rc-cli/blob/main/templates/data_structures.md) defines their fields.

| Training subfolder | File | Fields used |
| --- | --- | --- |
| `model_apply_inputs` | [new_route_data.json](https://amazon-last-mile-challenges.s3.us-west-2.amazonaws.com/almrrc2021/almrrc2021-data-training/model_apply_inputs/new_route_data.json) | Date, station, UTC departure, stop IDs, types and zones |
| `model_apply_inputs` | [new_travel_times.json](https://amazon-last-mile-challenges.s3.us-west-2.amazonaws.com/almrrc2021/almrrc2021-data-training/model_apply_inputs/new_travel_times.json) | Directed travel time estimates |
| `model_apply_inputs` | [new_package_data.json](https://amazon-last-mile-challenges.s3.us-west-2.amazonaws.com/almrrc2021/almrrc2021-data-training/model_apply_inputs/new_package_data.json) | Packages by stop and planned service seconds |
| `model_score_inputs` | [new_actual_sequences.json](https://amazon-last-mile-challenges.s3.us-west-2.amazonaws.com/almrrc2021/almrrc2021-data-training/model_score_inputs/new_actual_sequences.json) | Observed visit order |

Heirloom Worlds sorts route IDs lexicographically and splits whole routes locally. This split has no official challenge standing. Stations can occur in both groups.

| Local use | Position in sorted list | Routes | Next stops | Packages |
| --- | --- | ---: | ---: | ---: |
| Fit | 1–9 | 9 | 1,451 | 2,191 |
| Holdout | 10–13 | 4 | 587 | 938 |

## How to read the extract

[The importer](tools/amazon_import.py) verifies that route IDs match across the four files. Each observed sequence must start at the station and visit every stop exactly once. Each route in [data/amazon.json](data/amazon.json) retains its ID, date, station code, UTC departure and a list of decisions. Each decision has seven fields in order.

```text
[current_stop, current_zone, same_zone_minimum, other_minimum, observed_next, planned_service, package_count]
```

At each step, the importer follows the recorded route up to the current stop. It considers every remaining stop and keeps the fastest option in each of two groups. The first group requires an exact match between two known zone IDs. The other includes every remaining alternative, including unknown zones. Empty groups use `null`. Ties go to the lexicographically smaller stop ID.

Each option and the observed next stop use `[stop_id, zone_id, travel_time]`. A missing zone becomes `null`. Travel and service values use **tenths of a second**, rounded to the nearest integer after scaling. Service is the sum of planned service times for packages at the observed destination. Package count also refers to that destination. Use these destination fields and the observed stop only as outcomes when predicting a choice.

### Interpretation limits

- **Observed choices.** No driver explanations appear in the extract. A fitted zone preference is a hypothesis. The data cannot establish why a driver chose a stop or whether that choice saved time.
- **One step at a time.** Each decision begins from the recorded history. The extract omits the complete travel matrix, so it cannot reconstruct an arbitrary alternative route. On 561 transitions the observed stop was neither retained minimum, including 152 of 587 holdout transitions. A policy restricted to those options can match at most 435 of 587 holdout next stops (74.1%).
- **Time and location.** Amazon provides historical average travel estimates and planned service durations. Actual trip durations are unavailable here. Three observed legs have a zero travel estimate, and 16 destinations lack a zone. Amazon regenerated identifiers and obfuscated locations for anonymity. The extract omits coordinates. Any displayed layout is schematic and unsuitable for navigation.
- **Scope.** Four held-out routes give limited evidence. Results do not establish performance across the full dataset, unseen stations or other delivery operations.

### Reproduce and check

Run from `outputs/heirloom` with Python 3.11 or newer. The first command runs offline. The second downloads the four public inputs, rebuilds in memory and compares the result byte for byte with the saved file.

```sh
python -B -m unittest discover -s tests -p test_data.py -v
python -B tools/amazon_import.py --verify
```

For offline verification, put the four original files in one directory with their original filenames and pass its path to `python -B tools/amazon_import.py --from-dir ./amazon-inputs --verify`. To regenerate and overwrite the extract, omit `--verify` from either importer command.

The extract records the AWS prefix in `source` and each input's SHA-256 in `sha256`. The distributed extract, including the final LF, has SHA-256 `70f59280493d2673680357f39ddf0387eaf9d0888d2a5b7b7d5babee9c938f32`.

## Wave five · Derived teaching materials

[Lesson generation](LESSONS.md) uses the same attributed Amazon inputs and the same noncommercial terms. The teaching bank contains pairs of stops from 512 training routes, rounded local offsets, planned service, estimated travel, a recorded next stop and derived action-time flags. The north-up diagram shows straight-line offsets in anonymized geography. It does not plot streets or actual travel. The discovery and validation indexes encode flags, route ordinals and paired match differences. The regression replay stores scoped flags and a separate scoring key. The published report contains aggregates and a gallery of real changes. Full code-by-code predictions, raw sources and private choices remain outside the repository.

## Wave nine · Route replay

The [3D replay](http://127.0.0.1:8731/world.html) adapts the same Amazon data under CC BY-NC 4.0. Its [compiler](tools/compile_city.py) checks the digests of the evaluation routes and actual sequences against the [input manifest](data/inputs.json) and the local Wave 4 prediction file against the [evaluation receipt](data/search_receipt.json). It verifies the recorded order, station, date, and every proposal against the unvisited stops. There are 3,052 routes and 430,179 departures. Each route ends with a stop that has no further proposal.

The [index](data/city.json) holds station, date, number of stops and compressed size for each route. Each block of `data/city.bin` holds stop codes, nullable zones, projected offsets, the planner's proposed stop, a review flag at the 5% target and a search expansion flag. The archive includes historical answers and decisions for inspection. Keep it outside agent observations, training and blind scoring. The city contains no review votes, original route IDs or raw latitude and longitude pairs.

Positions use route-local east and south offsets from the median anonymized coordinates. The compiler scales relative to the 90th percentile radius, compresses outliers, caps the range and rounds to a tenth of a world unit. The browser places stops at distinct road positions, connects them with rounded turns and generates scenery from the route ordinal. Lighting, streets, speed, dwell time and turns illustrate the sequence. The display cannot reconstruct real geography, driving time, intent or the outcome of taking another path.

The local server verifies the payload digest and the planner reference. `/api/city` serves the directory and `/api/city/0` the first route. Browser links count from one, with the depot at stop 1. Review links count departures globally, omitting the final stop of each route. The browser resolves each link to a route and stop. Training and evaluation never read the rendered city.

Run the first two commands from `outputs/heirloom` to check a checkout. With the original evaluation files and frozen `search.tsv` from the [adaptive search experiment](SEARCH.md) in place, the Python test also rebuilds the archive in memory and compares it byte for byte. The last command explicitly regenerates the two files.

```sh
python -B -m unittest discover -s tests -p test_city.py -v
node tests/replay.mjs
python -B tools/compile_city.py ../../work/amazon-full
```

## Wave ten · Parallel Worlds

[Parallel Worlds](http://127.0.0.1:8731/parallel.html?skill=3) reuses the Wave 9 archive and the [frozen lessons](LESSONS.md) derived from the same Amazon records under CC BY-NC 4.0. The [compiler](tools/compile_parallel.py) checks the local prediction file against the [original receipt](data/lesson_receipt.json) and writes only the two-byte alternative stop code for each of 2,908 changed departures in evaluation order. The resulting `data/parallel.bin` is 5,816 bytes. There are 3,109 single-rule applications because the rules overlap. Keep the input predictions and raw source files outside Git.

The [server](heirloom/parallel.py) reconstructs the full prediction table from the city archive, lesson observations and changed stops. It checks that every proposed destination remains unvisited and verifies the reconstructed table against the original digest. For each trial it checks the successor's switches against the selected rule on every row. The recipient sees only decision-time observations and action slots. Recorded answers remain with the examiner and review interface. The original offline Future AGI comparisons cover the bundled experiment. The new single-rule checks run locally.

Each panel shows one proposed leg from a recorded departure. The comparison ends at the proposed stop. Neither the next state nor a delivery outcome for an alternative path was observed. The comparison is for retrospective review only.

From `outputs/heirloom`, run the first two checks on a checkout. The last command regenerates the archive after the [lesson audit](LESSONS.md) has written the verified local `lessons.tsv`.

```sh
python -B -m unittest discover -s tests -p test_parallel.py -v
node tests/contrast.mjs
python -B tools/compile_parallel.py ../../work/amazon-full/lessons.tsv
```

## Wave eleven · Live dispatch

The [live simulation](http://127.0.0.1:8731/live.html) adapts the same Amazon inputs under CC BY-NC 4.0. The [compiler](tools/compile_dispatch.py) verifies the three evaluation files for route details, packages and directed travel estimates. The selection includes four demonstration routes, the three shortest routes and nine additional stations represented by their shortest routes. These are convenient examples from a regression set. They cannot establish population effects or field performance.

The 395,469-byte `data/dispatch.bin` contains 16 route manifests and 1,234 delivery stops. It stores station, depot, sorted anonymous stop codes, centered east and south offsets in meters, nullable zones, package counts, planned service and travel in tenths of a second. The compiler excludes scan outcomes, recorded order, raw coordinates and original route IDs. The browser places stops on an illustrative grid. The server calculates the clock from the directed travel matrix and planned service alone, stopping at the final delivery.

At each decision, [live ranking](heirloom/dispatch_rank.py) scores the current shortlist using the original Wave 2 model. The successor can run both [Wave 3 models](heirloom/dispatch_skills.py). No Wave 4 precomputed proposals or archived labels feed the live policies. The optional close-call prompt uses an absolute gap under 0.5 between the two leading raw scores. This is a user-interface heuristic, with no claim of calibrated uncertainty. The expert interview offers observable preferences between those two stops. Each choice adds one temporary rule. A hold excludes one immediate destination while preserving all remaining work. User directions, model choices and simulated costs are distinguishable in the shift log.

The [offline audit](tools/audit_dispatch.py) starts every manifest at its depot under three policies. The base ranks, the shorter-drive policy favors the quicker direct drive between the top two, and the Dream successor can apply either of the two learned skills. The [receipt](data/dispatch_receipt.json) records 48 simulated routes with 144 Future AGI Agent Learning Kit Equals checks. These verify exact stop coverage, independently summed travel costs and service totals. They do not judge optimality, arrival times, driver decisions or safety. The route comparison in the UI reads this fixed depot study separately from the interactive state.

Run from `outputs/heirloom`. The first three commands check the app and geometry. The last two additionally use the original local files and the [offline SDK](FI_LOCAL.md). Omit `--check` from the compiler only to regenerate the manifests. The audit refuses to overwrite an existing receipt.

```sh
python -B -m unittest discover -s tests -p "test_dispatch*.py" -v
node tests/live-geometry.mjs
node tests/live.mjs
python -B tools/compile_dispatch.py ../../work/amazon-full --check
python -I -S -B tools/audit_dispatch.py --sdk ../../work/fi-local --check
```

## Wave twelve · Succession Test

The [interview](SUCCESSION.md) uses the same sixteen attributed Amazon manifests under CC BY-NC 4.0. It derives decision pairs from the planner’s own paths and exposes eight rounded observations. No new records, recorded choices or operator responses enter the [rehearsal receipt](data/succession_receipt.json). The adaptation stores rule identifiers, model and manifest bindings, route ordinals, switch counts and estimated travel changes from six independent depot starts per preference. All maps, alternative paths and costs are illustrative simulations. The station split separates activities in this exercise only. The underlying routes were previously inspected.

The optional local question selector receives text only after an explicit local request. Follow-up answers are never used to fit a policy. Interviews are held in process memory for up to 30 minutes of inactivity, with expired records discarded on subsequent access. Restart and handover remove the old interview. The session handoff uses a one-time approval in the browser tab. Reloading a live shift begins a new simulation.

## Wave thirteen · Skill discovery

The same sixteen [Amazon manifests](DISCOVERY.md) supply public comparisons, actual prefixes and recorded next stops. The adaptation adds the fitted rule, route-level counts, three recorded examples with anonymized codes, six simulated route comparisons and independent checks. The station split and CC BY-NC 4.0 terms above still apply. Strict human choices are session-only. A fresh shift receives only the approved program.

The separate [Arena evaluation](LEARNING.md) retains small rank-one updates, frozen readouts, action logs and grades. The free Colab worker received aggregated preference differences and the training program. It did not receive raw manifests, human responses, credentials or the held-back test draws. The project includes no base weights. Review the original model licenses before redistributing derivatives.
