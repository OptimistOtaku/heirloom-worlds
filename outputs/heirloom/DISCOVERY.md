# Wave 13 · Discover a skill

Can the apprentice construct a new decision rule from a set of examples and measure what changes after a fresh planner inherits it?

## Design fixed before opening the screen

Use the existing [Wave 12 station groups](SUCCESSION.md) and the same frozen planner. These 16 Amazon routes were inspected before this experiment. They can test reproducibility, behavior and regressions only. No unseen-driver or production claim is warranted.

**Recorded track.** Reconstruct every departure with two or more deliveries remaining from the actual prefix. Use the two leading planner choices. Fit only on the seven teaching manifests when one of these choices was recorded. Freeze the first program ranked by the penalized training loss. No choosing by screen results. Report the three screen routes separately. Compare once on all six trial routes, including departures where both candidates miss. Compare the original planner, the twelve old rules individually, their best retrospective count and the newly inferred program. Account for gains, losses, both-wrong switches and exact restoration. Show even harmful rules in an isolated simulation, with an explicit warning. Never change the default planner.

**Human track.** Select informative pairs from the seven teaching routes using disagreement among refitted programs. Ask at most eight questions. Skip indifference, stop for a missing fact and require at least five strict answers and a consistent program. Freeze the rule before the three other-station challenges. Require three matches with the respondent at departures where the proposed preference would overturn the base choice. Conceal predictions until all three decisions are committed. Vary the display sides. A failed or incomplete test blocks handoff. Require explicit approval for a single fresh trial. No respondent data is committed.

**Language and limitations.** The grammar supports signed preferences, tie breaks, conditional branches with learned thresholds, and two-feature scores with learned weights. Compare eleven rounded observations only. Reverse travel, remaining work in the destination zone and estimated drive plus shortest onward leg extend the previous display. No route id, score, answer, stop code or screen position is an operand. Abstain on a missing required fact. The engine learns within that language. It cannot observe an absent fact or infer a person's intent.

**Travel comparison.** Each planner starts from the same depot and advances only on its own actions. Compare travel from the directed matrix through the final stop. Check the manifest, service totals, path, switches and revocation separately. Fewer estimated seconds need not mean closer agreement with a recorded sequence.

## What we learned

The [fit](data/discovery_skill.json) at `176b24e` used 514 recorded next stops from seven routes. It excluded 77 choices outside the planner's two finalists. The selected rule minimizes **drive seconds + 4.3 × remaining stops within 90 seconds**. Its score is an ordering preference. It adds no time to the simulation. The coefficient came from the examples and was frozen before checking three separate stations.

| Recorded decisions | Departures | Original matches | New rule | Difference |
|---|---:|---:|---:|---:|
| Seven teaching routes, including excluded pairs | 591 | 439 | 428 | −11 |
| Three screening routes | 175 | 129 | 123 | −6 |
| Six comparison routes | 452 | 331 | 316 | −15 |

The strongest old rule in hindsight matched 330 of 452. The new rule made different decisions from every old rule, including 42 differences from the closest one, shorter drive. Across 64 changes from the base, it gained 14 matches, lost 29 and missed both ways 21 times. Only 385 recorded choices were among the two finalists. Revocation restored all 452 original proposals, including the 121 original mistakes. Fitting a preference to the examples did not outperform the original planner. We kept the result for study and left the default untouched.

**A visible failure.** On route 0262 at departure 19, CD scored 11.7 + 13 × 4.3 = 67.6. SK scored 34.3 + 7 × 4.3 = 64.4. The apprentice switched to SK. The next recorded stop was CD. The available facts do not explain why. Use step 7 to see a gain and step 27 to see both choices miss.

In separate autonomous simulations estimated travel fell on five manifests and rose on one. The total change was −1,468.9 seconds. On 0262 it rose 47.9 seconds. These are directed matrix estimates for different paths, without service or a depot return. No measured savings or expert validation are implied. The [scorecard](data/discovery.json) and [independent offline Future AGI receipt](data/discovery_receipt.json) preserve the failures, controls and six trials. The examiner made 9,306 comparisons.

## Try it

1. Open [Discover a skill](http://127.0.0.1:8731/discover.html). Switch among the three departures. Use the station button to inspect facts. Choose route 1383 and approve one simulation. The two agents immediately propose different stops. Revoke before moving to restore the same proposal. Revoking later preserves stops already visited.
2. Open [Teach it yourself](http://127.0.0.1:8731/discover.html?mode=teach). For a repeatable software check, choose the smaller **Both drives** value each time and skip ties. Eight questions teach the rule. Three other stations test it. Disagree on one or request a missing fact to block transfer. These are scripted tests. No employee responses were collected.
3. After a successful check, inspect estimated travel before approving. A new planner receives the validated program. Recording tokens, original answers and historical next stops are absent from that planner. Approval is consumed once. Reloading starts a fresh comparison without the lesson.

The [learner](heirloom/synthesis.py) ranks up to 48 explanations. An error costs four units and abstention costs three. Tie breaks add two, a learned weight adds five and a learned threshold adds six. The [session](heirloom/discovery.py) refits from strict votes, chooses a question where highly ranked explanations disagree and accepts only a perfectly consistent finalist. The frozen finalist must oppose the base on every challenge. Display order varies and both sides appear in the exam. This checks the participant's consistency on three specific cases. A missing observation cannot be recovered from those votes.

## Reproduce locally

Run from `outputs/heirloom`. The independent audit uses the offline SDK environment described in [FI_LOCAL.md](FI_LOCAL.md). The browser check requires the local server and the existing Playwright setup.

```sh
python -I -S -B tools/fit_discovery.py --check
python -I -S -B tools/score_discovery.py --check
python -I -S -B tools/audit_discovery.py --sdk ../../work/fi-local --check
python -B -m unittest discover -s tests -p "test_synthesis.py" -v
python -B -m unittest discover -s tests -p "test_discovery*.py" -v
node tests/discover.mjs
```
