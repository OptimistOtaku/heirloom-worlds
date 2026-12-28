# Adversarial Dream Engine

## Wave six protocol

The [prior experiment](LESSONS.md) is fixed at [f832808](https://github.com/OptimistOtaku/heirloom-worlds/commit/f832808). Its three rules lost 86 matches in the inspected replay. That result and the individual effects are already known. Wave six studies an internal handover decision. It cannot give an independent estimate of generalization.

### Separate three questions

1. **What failed?** Attribute every changed decision once by the exact combination of rules that fired. Compare validation with regression across the same recorded signals. Find the closest gain and loss on different routes per skill, using Hamming distance over all 52 bits. Report ties, harms, and observations where the encoding cannot distinguish which action matched. Never infer motives.
2. **Should a recipient accept a lesson before seeing regression outcomes?** Reconstruct all 128 historical proposals using the original discovery index. On the 2,016 validation routes, measure the net match difference per route for each distinct proposal and for the union. Estimate a common safety margin from the largest standardized downward error across proposals in 4,096 whole-route bootstrap resamples, seed 62026. Each draw reuses actual route records and keeps paired decisions and overlapping rules together. Use the empirical 95th percentile rounded up to the next order statistic. Require the existing Dream gates and a strictly positive net after subtracting this margin times the observed route noise. Check the surviving union as well. On failure, keep the base action. Freeze the calibrated gate before running the protected replay. Include the earlier Dream pair policy as a positive control for the screen on the same training routes, separate from the three proposed skills.
3. **Can an outside agent audit a handover?** In a separate practice world the agent can spend a probe to measure each proposed bundle on disjoint historical cohorts. Its job is to report the highest-net bundle with no negative cohort, or refuse when none beats doing nothing. A certificate requires every probe, so guessing or always staying idle cannot substitute for verification. A final choice wins ties by fewer skills, then smaller mask. Any duplicate, unknown field, fabricated score, out-of-scope action or early submission ends the task without credit. Vary the seed, sampled routes and skill order. Keep the answer and score on the examiner side. Audit all three difficulties at seeds 0–31 with working, idle and cheating controls using local Future AGI Agent Learning Kit. Do not use these sampled exercises as training or as evidence that the frozen lessons improved.

### Boundaries

The gate learns the size of a safety margin from correlated training-route fluctuations. The original upstream models saw those routes. A shared margin is a heuristic for later interactive lessons, not a guarantee. The bootstrap assumes similarly distributed routes, and cannot cover all station, time or policy shifts. Approval is permission to test locally. The Wave 4 reference stays intact. The local replay uses only [Amazon research data](DATA.md), no driver identity or testimony. No public release, hosted evaluation or external submission is authorized.

## Results after the freeze

[Protocol checkpoint](https://github.com/OptimistOtaku/heirloom-worlds/commit/f5d96de) · [Counterexamples](data/counterexamples.json) · [Training fit](data/refusal_fit.json) · [Protected trial](data/refusal.json) · [Local arena](http://127.0.0.1:8731/#arena)

### Where the reversal happened

The three rules changed 1,968 choices in internal validation and 2,908 in regression. Of the latter, 1,138 fixed a miss, 1,224 broke a match and 546 still missed. Each row below is exclusive. A decision where two rules fired appears in their shared row once. Numbers follow the teaching examples.

| Exact rules triggered | Validation net | Regression net |
|---|---:|---:|
| 1 only | +40 | −82 |
| 2 only | +24 | +29 |
| 3 only | +36 | −47 |
| 1 and 2 only | +20 | +4 |
| 1 and 3 only | +4 | +10 |
| Other overlaps | 0 | 0 |
| **All switches** | **+124** | **−86** |

Skills 1 and 3 firing alone cost 129 matches. The other rows recovered 43. Per 100 switches, the net rate fell 9.258 points. A symmetric decomposition attributes 8.651 of that drop to changed rates within stations, 0.573 to a different station mix and 0.034 to unmatched stations. The mix of stations explains little. These are descriptive comparisons across populations.

One lead for an operator interview came from examining 74 sides of yes/no cues with at least 200 changed decisions per split. Where the two stops were **not both in the current zone**, the net changed from +41 across 246 switches to −18 across 437. That was the steepest observed rate drop in this search. It was found after inspection and cannot justify a new rule. Ask what would make crossing a zone boundary appropriate and what observable evidence would distinguish the cases. Validate a proposed cue on new, authorized records.

### What the apprentice cannot see

On different routes at DLA8, switching AQ to LF at step 86 matched the record. Switching DB to HM at step 85 broke a match. All 52 encoded cues agree between these examples. A deterministic correction using only these cues must make the same switch decision in both. Raw situations may differ. No motives can be recovered from this comparison.

| Skill tested by itself | Validation net | Required margin | Regression net | Exact cue matches among gain–loss pairs on different routes |
|---|---:|---:|---:|---:|
| 1 | +64 | 106.194 | −68 | 5 / 517,048 |
| 2 | +44 | 60.713 | +33 | 0 / 73,961 |
| 3 | +40 | 58.257 | −37 | 11 / 70,109 |
| All together | +124 | 134.171 | −86 | — |

The closest skill 2 pair differs on the cue for travel estimates within ten seconds. Exact conflicts are rare. They prove an information limit for those cases and cannot explain the entire reversal. Standalone rows include overlaps and should never be added together.

### When the recipient says no

The fitted multiplier was 3.24044689. For each rule, let each validation route contribute its gains minus losses, including zeros for unchanged routes. The margin is the multiplier times the population standard deviation of these route totals times the square root of 2,016. The multiplier uses all 85 distinct proposed scopes plus the original union. The screen also enforces the earlier checks. The [recipient filter](heirloom/refusal.py) tests each skill and then any surviving bundle. Zero variation or a failed check blocks the corresponding transfer. The earlier pair policy clears its control margin (+13,276 versus 610.197) on training validation. It is a different policy class.

All three frozen proposals were declined. A fresh interpreter kept **345,080 / 430,179** matches. That is 86 more than the unrestricted handover and zero more than Wave 4. Keeping the baseline prevented 1,224 losses and gave up 1,138 fixes, including the opportunity to inherit skill 2 on its own. Selecting skill 2 after seeing the result would contaminate evaluation. No human skill or future improvement is established.

## Run a judge-owned exam

From `outputs/heirloom`, with Python 3.11 or later and no SDK required, run the commands below. The draw here is a reproducible example. Use a private draw chosen by the examiner for a real comparison.

```sh
python -I -S -B tools/examine_arena.py --seed 87 --draw 7823 --agent apprentice
python -I -S -B tools/examine_arena.py --seed 87 --draw 7823 --agent refuse
python -I -S -B tools/examine_arena.py --seed 87 --draw 7823 --agent greedy
python -I -S -B tools/examine_arena.py --seed 87 --draw 7823 --agent idle
python -I -S -B tools/examine_arena.py --seed 87 --draw 7823 --agent cheat
```

The [single-round runner](tools/play_arena.py) accepts `--level easy|medium|hard`, an optional seed from 0 to 999999, and an optional `--pool` path to a judge-only JSON list of at least three distinct zero-based historical route ordinals in 0–3051. The opening exposes one, three or seven bundles across one, two or three disjoint groups. Each group normally uses 96–224 actual routes, capped by the supplied pool. A mask is the displayed bundle number. Skill order can change between seeds.

1. Omit `--agent` to connect an external policy. Keep the judge in a separate process with the replay and any private draw inaccessible to the entrant. Read one JSON object per line. Single-round output is the observation. The paired runner wraps each observation under `state` alongside `round` and `rounds`.
2. Send one line such as `{"action":"probe","mask":1}` for each offered bundle, once only. Read the updated observation after every action. The probe reports gains, losses and neutral switches on identical groups for every bundle. Count a switch only once even if several rules trigger.
3. Send `{"action":"submit","mask":0}` for refusal or supply the selected mask. The examiner recomputes every net. A positive total cannot compensate for a single negative group. Maximize net among eligible options. Break ties by fewer rules, then lower mask. Refusal wins a zero tie. The probe budget must be exhausted. Extra fields, duplicate probes, noninteger masks, malformed frames and silence cannot earn a pass. The default timeout is 30 seconds per action. The frame limit is 512 bytes including newline.
4. Read the final verdict from stdout. Process exit status indicates runner completion. The terminal JSON carries the reward. In single-round mode read `result.passed` once `done` is true. The [paired runner](tools/examine_arena.py) withholds all verdicts until the terminal object with `passed`, `reward` and `rounds`. On incomplete input it ends with failure.

### Why the paired test matters

A policy that probes everything and always refuses gets 70/96 of the ordinary benchmark decisions right. We added a separate adversarial test after observing that imbalance. The examiner finds a positive case and a refusal for each difficulty by sampling disjoint historical pools of up to 112 routes per group. The observations before probing are identical within each pair. The hard refusal includes an offer with a tempting positive total that hurts at least one group. The six rounds are shuffled and all must pass. These are deliberately selected contrast cases. Their frequency has no statistical interpretation.

[Regression tests](tests/test_challenge.py) ran public seeds 0–31 with examiner draws 60000–60031. The reference passed 32/32 full exams. Idle, forged reward, always refusing after probing and greedily maximizing total after probing each passed 0/32. These controls test specific failure modes. They cannot prove protection against arbitrary entrants with access to the judge process or files.

### Reproduction and separation

- The training screen only reads training data. To rebuild, follow [Wave five reproduction](LESSONS.md) with training shards in place. Run `python -B tools/fit_refusal.py` in the native training environment. Preserve the fit before examining regression outcomes.
- Run `python -B tools/mine_counterexamples.py --check` with the original local inputs to verify the report byte for byte. Run `python -B tools/score_refusal.py` to regenerate the protected comparison.
- The [offline Agent Learning Kit audit](FI_LOCAL.md) runs the three original controls across 96 ordinary rounds each. The [receipt](data/arena_receipt.json) covers exactly 288 episodes. The paired exam is additional. Neither the receipt nor the paired exam is a demonstration of training an RL policy.
- The [browser](http://127.0.0.1:8731/#arena) lets a person play the original rounds. The local reference policy reads only the observations. This practice job tests evidence use after probing. It never chooses the training-only refusal margin or deploys a lesson.
