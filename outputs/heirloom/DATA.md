# Amazon delivery routes

Heirloom Worlds uses 13 historical routes from the [2021 Amazon Last Mile Routing Research Challenge Dataset](https://registry.opendata.aws/amazon-last-mile-challenges/), accessed 27 December 2026 (UTC). The sample contains **2,038 recorded next stops** and **3,129 packages**. The full release covers 9,184 routes driven in 2018.

## Attribution and permitted use

Copyright Amazon.com, Inc. or its affiliates. All Rights Reserved. Amazon provides the challenge data under [Creative Commons Attribution–NonCommercial 4.0 International](https://creativecommons.org/licenses/by-nc/4.0/) ([legal code](https://creativecommons.org/licenses/by-nc/4.0/legalcode.txt)). Heirloom Worlds adapted the data as described below for noncommercial research. Keep this attribution, link to the license, and identify further changes when sharing. The license excludes commercial use. Amazon does not endorse this project. The material comes without warranties.

Daniel Merchán, Jatin Arora, Julian Pachon, Karthik Konduri, Matthias Winkenbach, Steven Parks and Joseph Noszek (2022). [2021 Amazon Last Mile Routing Research Challenge: Data Set](https://doi.org/10.1287/trsc.2022.1173). *Transportation Science* 58(1), 8–11.

## Source files and local split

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

## Interpretation limits

- **Observed choices.** No driver explanations appear in the extract. A fitted zone preference is a hypothesis. The data cannot establish why a driver chose a stop or whether that choice saved time.
- **One step at a time.** Each decision begins from the recorded history. The extract omits the complete travel matrix, so it cannot reconstruct an arbitrary alternative route. On 561 transitions the observed stop was neither retained minimum, including 152 of 587 holdout transitions. A policy restricted to those options can match at most 435 of 587 holdout next stops (74.1%).
- **Time and location.** Amazon provides historical average travel estimates and planned service durations. Actual trip durations are unavailable here. Three observed legs have a zero travel estimate, and 16 destinations lack a zone. Amazon regenerated identifiers and obfuscated locations for anonymity. The extract omits coordinates. Any displayed layout is schematic and unsuitable for navigation.
- **Scope.** Four held-out routes give limited evidence. Results do not establish performance across the full dataset, unseen stations or other delivery operations.

## Reproduce and check

Run from the project root with Python 3.11 or newer. The first command runs offline. The second downloads the four public inputs, rebuilds in memory and compares the result byte for byte with the saved file.

```sh
python -B -m unittest discover -s tests -p test_data.py -v
python -B tools/amazon_import.py --verify
```

For offline verification, put the four original files in one directory with their original filenames and pass its path to `python -B tools/amazon_import.py --from-dir ./amazon-inputs --verify`. To regenerate and overwrite the extract, omit `--verify` from either importer command.

The extract records the AWS prefix in `source` and each input's SHA-256 in `sha256`. The distributed extract, including the final LF, has SHA-256 `70f59280493d2673680357f39ddf0387eaf9d0888d2a5b7b7d5babee9c938f32`.
