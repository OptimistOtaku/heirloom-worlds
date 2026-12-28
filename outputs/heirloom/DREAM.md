# Dream Engine study protocol

Use the [Amazon data](DATA.md) for retrospective, noncommercial research. Predict the next recorded stop from the prefix and remaining set. The original model, data and reports are frozen. The evaluation partition was previously examined, including a shortlist correction. This work does not establish independent generalization.

## Two separate uses of evidence

- Explore all 101,964 misses in the old evaluation. Report exclusions and ranking mistakes, and show recurring high-risk conditions with denominators. These patterns motivate review questions. None of the answers, examples or pattern statistics are shipped to the learner.
- Fit two separate second-choice models using only the 6,112 training routes. When the recorded stop is one of the original model's top two, learn whether to promote the runner-up. Train on both misrankings and already correct choices. Leave single-candidate decisions alone. Count every decision in the evaluation, including missing candidates and third-or-lower answers that this intervention cannot fix.

## Before scoring

Freeze two 110-tree binary LightGBM classifiers with raw score threshold zero. The local skill applies when both candidates are in the current known zone. The boundary skill gets the other pairs, including unknowns. Exactly one applies per pair. A pair is ordered by frozen base score, with stable ties. The secondary comparison uses both options' visible attributes, score gaps, directed travel to each other, possible entries, exits and detours via unvisited alternatives. A two-stop comparison is a hypothetical cost calculation with estimated travel times.

The first model already saw the training records used to fit the two skills. These fits are in-sample stacking. Preserve the model before examining new scores. No threshold optimization against the evaluation. Each successor starts with the original 144-tree packet and no additional skills. Enabling a skill permits an override only within its scope. Revoking both must reproduce the original stop code on **every** decision. Evaluate matched stops, changed choices, corrections, regressions and changes where both choices missed. Report results even if a skill hurts agreement.

Run from `outputs/heirloom` after [compiling the full data](DATA.md). The ranking environment needs `requirements-train.txt`.

```sh
python -B tools/fit_dream.py
python -B -m unittest discover -s tests -p test_dream_inputs.py -v
```
