# Wave 13 · Discover a skill

Can the apprentice construct a new decision rule from a set of examples and measure what changes after a fresh planner inherits it?

## Design fixed before opening the screen

Use the existing [Wave 12 station groups](SUCCESSION.md) and the same frozen planner. These 16 Amazon routes were inspected before this experiment. They can test reproducibility, behavior and regressions only. No unseen-driver or production claim is warranted.

**Recorded track.** Reconstruct every departure with two or more deliveries remaining from the actual prefix. Use the two leading planner choices. Fit only on the seven teaching manifests when one of these choices was recorded. Freeze the first program ranked by the penalized training loss. No choosing by screen results. Report the three screen routes separately. Compare once on all six trial routes, including departures where both candidates miss. Compare the original planner, the twelve old rules individually, their best retrospective count and the newly inferred program. Account for gains, losses, both-wrong switches and exact restoration. Show even harmful rules in an isolated simulation, with an explicit warning. Never change the default planner.

**Human track.** Select informative pairs from the seven teaching routes using disagreement among refitted programs. Ask at most eight questions. Skip indifference, stop for a missing fact and require at least five strict answers and a consistent program. Freeze the rule before the three other-station challenges. Require three matches with the respondent at departures where the proposed preference would overturn the base choice. Conceal predictions until all three decisions are committed. Vary the display sides. A failed or incomplete test blocks handoff. Require explicit approval for a single fresh trial. No respondent data is committed.

**Language and limitations.** The grammar supports signed preferences, tie breaks, conditional branches with learned thresholds, and two-feature scores with learned weights. Compare eleven rounded observations only. Reverse travel, remaining work in the destination zone and estimated drive plus shortest onward leg extend the previous display. No route id, score, answer, stop code or screen position is an operand. Abstain on a missing required fact. The engine learns within that language. It cannot observe an absent fact or infer a person's intent.

**Travel comparison.** Each planner starts from the same depot and advances only on its own actions. Compare travel from the directed matrix through the final stop. Check the manifest, service totals, path, switches and revocation separately. Fewer estimated seconds need not mean closer agreement with a recorded sequence.
