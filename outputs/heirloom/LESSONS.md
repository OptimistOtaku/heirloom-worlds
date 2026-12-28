# Teach a successor

This is a local research experiment on [real Amazon routes](DATA.md). It asks whether a correction can change decisions **on other routes** through a small, inspectable rule. No driver interview, user vote or synthetic outcome enters the frozen study. Recorded choices serve as demonstrations, and do not establish the driver's intent. The control is the [Wave 4 search policy](SEARCH.md) with both Dream skills enabled.

## Protocol before evaluation

- Preserve every earlier result. Use only training shards 0–3 for teaching cards, 4–31 to discover conditions and 32–47 for Dream validation. These are disjoint routes for this lesson layer. Earlier planners used training routes across these groups, so the validation is an internal filter. The original 3,052 evaluation routes are a previously inspected regression set.
- Give both branches the same recorded prefix, options and computing budget. Allow a correction only when no expansion was requested, two different finalists exist and the absolute Dream pair margin is at most 1. The alternative is the other finalist in the original ranking. Frozen action-time observations include direction, local geometry, workload, zone, travel, deadline and score comparisons. Keep row identity, outcomes and reviewer data out of the recipient.
- Learn a conjunction of visible conditions consistent with the demonstrated switch. Count gains, losses and switches between two wrong proposals separately. Include cases where the original proposal was right during discovery and validation. Always count every evaluation row. Do not use evaluation labels for the vocabulary, trigger, thresholds, card selection or revision.
- Require at least 40 validation routes, positive discovery net and a validation net exceeding twice the square root of validation gains plus losses. This is a screening heuristic, not a significance claim. The discovery and validation procedure may reject every proposal. Freeze the packet, gate and teaching examples in Git before scoring. Keep unapproved suggestions off the live successor.
- Run isolated Python recipients with an empty packet, the approved packet and a new empty packet. Compare the baseline with the original search predictions, and demand row-by-row restoration on revocation. A deterministic rule interpreter is the agent here. No language-model weights change.
- Audit all three branches with Future AGI Agent Learning Kit Equals offline, independently checking actual sequences, eligible choices and route boundaries. No cloud authority is included. Keep full prediction TSVs and any operator choices outside Git. Charge all harms as well as gains. The benchmark measures historical agreement only.

## Frozen selection

The [input adapter](tools/lesson_inputs.py) encodes 52 binary observations. The two finalists come from the Wave 2 ranker and are ordered by the Wave 3 decision. The input adapter matches the non-selected finalist by its full 24-feature vector. All context is based on the recorded prefix, unordered remaining set and planning fields. Deadline comparisons are estimates relative to the scheduled departure. An unspecified deadline uses the existing one-day placeholder. The two-stop comparison covers both orders. The three-stop comparison adds the cheapest onward leg to a third remaining stop if available. No claim is made that either itinerary was driven.

For each teaching route use the lowest absolute pair margin among eligible switches matching the record, when available. Probe the first 128 of these corrections in source order. Also retain confirmations for the teaching interface. The corrected action chooses the alternative, and the example determines which side of each condition is legal. The [learner](heirloom/corrections.py) tries conjunctions of up to five conditions, optionally starting with a user-required cue. It keeps 12 paths at each depth by (gains − losses) / √(gains + losses + 25) on discovery data, requiring 100 matches. The final score subtracts 0.20 per condition. A correction fixes the direction of the change. Evidence from thousands of other decisions determines its scope.

Only the selected rule for each correction enters the validation gate. Order passing proposals by validation net, take at most 64 and deduplicate. Test the union again, counting overlaps once. The [training record](data/lesson_training.json) lists all 128 attempts and the three groups. The pre-existing split and testing many proposals prevent any statistical independence claim. Ten attempts passed, producing [three distinct rules](data/lesson_skill.json). Their union gained 852 matches and lost 728 among 1,968 validation triggers on 1,239 routes. After this freeze, do not choose the winner by regression score.

## Results after the [freeze](https://github.com/OptimistOtaku/heirloom-worlds/commit/f1e8d1a)

The [regression report](data/lessons.json) compares each lesson and their union with the same Wave 4 policy. The union triggered 2,908 changes among 61,200 eligible departures. The other 368,979 departures could never change. All 430,179 rows enter the denominator.

| Teaching example | Changed | Gains | Losses | Both wrong | Net | Matched |
|---|---:|---:|---:|---:|---:|---:|
| Wave 4 | 0 | 0 | 0 | 0 | 0 | 345,080 |
| 1 · DBO3 · PL → LT | 1,792 | 686 | 754 | 352 | −68 | 345,012 |
| 2 · DSE4 · YO → UO | 695 | 289 | 256 | 150 | +33 | 345,113 |
| 3 · DBO2 · QT → IF | 622 | 247 | 284 | 91 | −37 | 345,043 |
| Frozen union | 2,908 | 1,138 | 1,224 | 546 | −86 | 344,994 |
| Revoked | 0 | 0 | 0 | 0 | 0 | 345,080 |

The union improved 656 routes, tied 1,662 and hurt 734. Individual scopes overlap, so individual effects do not add. The combined result fell from 80.2178% to 80.1978%. The test demonstrates transfer and exact rollback. **Keep Wave 4 as the reference.** The promising single rule was identified after looking at the regression scores. Its +33 is descriptive evidence. A fresh evaluation source and consenting operators would be needed before claiming an improvement in practice.

### How to interpret the result

The trial starts a fresh deterministic decision layer. The adapter supplies the same Wave 4 proposal and alternate **slots** and predicate bits to the baseline, inherited and revoked processes. Out of scope, both slots point to the same action. The recipient sees no labels, source codes, route IDs, reviewer answers, training examples, conversation or SDK credentials. The parent resolves the selected slot to a stop and compares it with the recorded next stop. Reusing the upstream reference means the trial measures the marginal effect of a correction, without retraining the underlying policy.

The versioned packet includes the parent revision, predicate schema and sorted numeric masks. Each rule requires every on bit and excludes every off bit. Any passing rule chooses the other finalist. The isolated Python worker reads a bounded binary stream, applies the conditions and returns one byte per decision. All context comes from the local adapter. No generated code executes. Process isolation limits input and state sharing. It does not provide an operating-system security sandbox. A content digest detects modification but does not authenticate an expert.

### Demonstrate the learning loop

Wave six adds a [route uncertainty screen](ADVERSARIAL.md). Choose **Run protected** to use it. The original Wave five research trial below is now labeled **Test without guard**. Neither path replaces the production candidate. A local authorized trial is the only effect.

Open [Teach](http://127.0.0.1:8731/#lessons). Pick example 2. At DSE4 step 148, **Use recorded choice** changes YO to UO. The learned rule acts only on close calls with at most 20 stops left, at least 40 m between the finalists and additional constraints on entry and onward travel. Its validation changed 480 decisions on 427 routes, gaining 204 and losing 160 matches. Approve a trial, inspect a gain and a loss, then revoke. In one different route at DAU1 step 115, EM changes to PB and matches the record. Revocation returns EM. Next try example 1 to see harmful transfer and example 4 to see rejection. These are selected illustrations.

**All 10,654** exposes every eligible pair from the 512 teaching routes, including cases where neither candidate matched. The 3,584 discovery routes and 2,016 validation routes remain separate. A reviewer can supply either choice, constrain one condition, confirm, decline or revise. A confirmation teaches no switch. When the archived choice is outside the pair, the app declines to infer a two-action rule. Human choices require consent and stay separate from archived outcomes. A disagreement does not overwrite the archive. The operator can require a cue but the system cannot observe an unrecorded fact or infer why a person acted.

Each exercise has one active lesson. Starting another clears that local state. The server keeps at most 32 sessions in memory and expires inactive sessions on a later request after 30 minutes. No votes persist to disk or enter the benchmark. Revision checks prevent duplicate approvals and stale transfers. Both the trial and its revocation run entirely locally. A downloaded rule remains in the recipient's possession after revocation. Neither the web app nor the replay CLI can deploy a lesson into the default planner.

### Reproduce the handoff

Run in `outputs/heirloom` with only Python. Use the path of your downloaded JSON in place of the bundled file to repeat a single trial. The tool reruns the Dream checks and fresh recipients, then prints the branch counts and action hashes.

```sh
python -I -S -B tools/replay_lesson.py data/lesson_skill.json
python -B -m unittest discover -s tests -v
```

With the app running, `node tests/lessons.mjs` checks desktop and phone layouts, full-bank navigation, deferral, consent controls, validation, rejection, transfer, download and restoration. It runs the downloaded packet in a separate interpreter and compares every decision through the selection digest. Tests exercise the consent flow as software. They do not represent an expert study.

### Regenerate the study

Prepare the optional native training environment, full inputs and shard caches through [adaptive search](SEARCH.md) first. Preserve the original predictions and hashes. The commands below regenerate the files from the same frozen base. Re-fitting after examining the regression scores cannot create a new independent test.

```sh
python -B tools/lesson_inputs.py train
python -B tools/fit_lessons.py
python -B tools/lesson_cards.py
python -B tools/lesson_inputs.py eval
python -B tools/score_lessons.py
python -I -S -B tools/audit_lessons.py --sdk ../../work/fi-local --predictions ../../work/amazon-full/lessons.tsv
```

The final command prints the [offline Future AGI receipt](data/lesson_receipt.json). Compare it with the saved version. [SDK installation](FI_LOCAL.md) is separate. The compressed indexes ship with the local app. The server checks their digests, so changing inputs, library versions or the adapter can require a new reviewed checkpoint. A modified study should get a new version and its own evidence.
