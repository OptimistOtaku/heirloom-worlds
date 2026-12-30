# Wave 14 · The transfer test

[Research and limits](EXPERT_RESEARCH.md) · [Amazon attribution and terms](DATA.md)

## Protocol locked before the first proxy exam

Aditya requested a separate agent to represent him. One GPT-6.3 Astra agent with separate context receives high-level project priorities, never the planner, predicted actions or training code. Aditya has supplied no personal dispatch policy. This is a test of an AI proxy's behavior on real Amazon inputs. It cannot verify his own judgment, a driver's motives, or real transport benefits. No human answers or respondent transcripts belong here.

1. Present eight pairs from the autonomous planning paths on seven teaching routes. Prioritize coverage, disagreement across cues and diversity of contrasts. Randomize the display sides. The proxy sees estimated drive, parcels, planned service, shortest onward drive, stops within 90 seconds and current-zone match. The learner can also sum the two displayed drives. A browser participant can see all eleven Wave 13 observations.
2. Require five firm choices and a consistent solution under the existing synthesis grammar. A missing essential fact blocks teaching. Preserve the first consistent program. No answer-driven tuning or replacement after testing.
3. Start a new isolated Python interpreter with just the program on stdin. It rebuilds its own observations from the frozen planner and manifests. On each of the three exam stations, reserve a deterministic question selected before fitting and separately target the strongest planner disagreement on a different step. No challenge on any station means no transfer. Freeze the program, cases, actions, input masking and reversal checks with randomized order and sides before asking for the six new decisions.
4. Score both policies against the same firm answers. Report the fixed and disagreement subsets separately. Require five firm answers, zero losses relative to the original, gains at two distinct stations, six abstentions when a required cue is hidden, and six restored original decisions. Any missing-fact response vetoes adoption. With three forced disagreements the station condition is a redundant cross-check. Ties and missing cues fall back to the base planner. The gate concerns simulated inheritance only.
5. A verified run may enter a fresh two-planner simulation only by explicit approval on a separate trial route. Keep failures, exact scope and software controls separate from respondent outcomes. No skill becomes a production default.

The 16 manifests were inspected in earlier waves. Blind refers to the timing of the six respondent choices relative to this learner's predictions. The six cases include deliberate challenges and do not estimate field accuracy.

**First proxy exam commitment** · `e8f048a5da3faddf602dd9697902bb4fe06511523ab5452b26b5e49a24c4d58a`. The private, salted prediction record stays outside the repository. See `Test.commitment` for the format. The agent has supplied the eight teaching decisions only at this checkpoint.

## First exam and follow-up design

After `a5e741c`, the proxy answered six blind comparisons. Original 1/6, successor 5/6. On the fixed questions the scores were 1/3 and 2/3. On the three targeted switches they were 0/3 and 3/3. Two decisions fell back to the base when zone data was missing. All four actual transfers agreed with the proxy. The required-operand check produced six abstentions, including two already deferred. All six original actions returned on revocation.

The program preferred leaving the zone, breaking ties toward longer two-leg drives. Its six autonomous forecasts rose from 37,782.9 to 55,303.9 estimated travel seconds. Every route deteriorated. The first exam alone would have permitted a trial. **After observing this failure**, we added a veto when all six forecasts worsen and verified it blocks the same program. The veto is a design change, not prospective evidence. A single non-worsening route suffices to escape this narrow veto. Never infer safety from that.

After replying, the proxy described a different priority, estimated seconds per parcel. The new assisted comparison uses the sum of drive, planned service and shortest onward travel divided by parcel count. Missing inputs or exact ties defer. The proxy's unspecified close-call tolerance is not modeled. A fresh interpreter finds one case per trial route where the assisted rule and first rule cast opposite votes. Select the minimum stable hash of route and step among those cases. These six observations are diagnostic contrasts on previously inspected simulation routes. No retuning on these responses, no population accuracy estimate and no automatic handoff.

**Second proxy exam commitment** · `d29cace29b6bccb582736df1edc3793ddf49fc403a4d16fd7aa32084f7d5eb7a`. Hash of canonical JSON [protocol name, secret random salt, ordered private prediction rows] before asking the proxy, using `proxy-contrast/1` and [the contrast selector](tools/contrast_expert.py).

## What changed after the explanation

On the six selected disagreements after `f988fb5`, the original matched 4/6 proxy answers, the shortcut 1/6 and the explanation-assisted rule 5/6. The proxy could select either option. The two candidate rules necessarily make complementary predictions here. Do not pool these with the first six cases. The proxy supplied its rationale after seeing the first questions, and the stated formula is a manual translation. It grants no live capability or approval.

The assisted comparison suggests a next question for interviews. Ask the respondent what they optimize and which costs they include before measuring the benefit of that explanation on an independently drawn panel. Travel time alone may conflict with a respondent's goal. Agree on the objective and freeze any veto before collecting new decisions.

## Demo and verification

Run `python -B server.py --port 8731` from this directory. If using a different port, change the links accordingly. The [read-only case study](http://127.0.0.1:8731/expert.html?study=proxy) shows the first divergence on each forecast route. Click a bar and inspect the two next stops. Open **What did the apprentice miss?** to compare the explanation with the shortcut. The map is illustrative. Each bar covers a full simulated shift using the directed Amazon estimates.

In the [live test](http://127.0.0.1:8731/expert.html), teach eight decisions, then judge six without seeing the predictions. Any essential missing fact stops a teaching run. In review, examine the six departures, hide a required input and inspect a rollback. The controls display outcomes already computed by the isolated recipient. Only eligible runs can open a live shift. The simulation starts from a fresh depot state and requires explicit consent. Revoke before moving to compare actions at the same state. Revoking after moving preserves the trip history. Browser responses stay in local server memory, bounded to 32 sessions and pruned after 30 minutes of inactivity on the next request. Discard explicitly releases the interview. Refresh opens a new session. The one-time handoff uses a session token only, without the teaching transcript.

The [aggregate receipt](web/expert-study.js) is from Future AGI Agent Learning Kit 0.3.8, local Equals. We checked 12 first-round predictions and 18 second-round predictions. This is separate from the earlier 5,180,852-comparison slide. No hosted send. The original sealed predictions, proxy responses and salts live outside Git. A teammate can validate the software and reconstruct the six vehicle forecasts without private replies. They cannot independently reconstruct the proxy votes from aggregate scores.

Verified on 30 December 2026 IST from this directory.

- `python -B -m unittest discover -s tests -v` with the optional reference dependencies and original source inputs passed 266 tests, including a 4,096-combination scoring check. Software controls exercise positive transfer, missing evidence, harmful switches and the travel veto. They do not count as respondent data.
- `node tests/expert.mjs` with Chrome, Playwright and HEIRLOOM_PORT set to the running port passed 1280×720, 537×615, 390×844, 1440×900 and 390×844 without WebGL. Includes every study route, blind screen, discard, consent, live handoff and revocation.
- `python -B tools/illustrate_expert.py --check` reproduced all six forecasts and first divergences. `python -I -S -B tools/audit_expert.py --sdk <isolated-sdk> --private <private-run-folder> --check` reproduced the two commitments, predictions, scores and revised veto. See [SDK setup](FI_LOCAL.md). The private run folder is deliberately excluded.

The study is a small behavioral experiment on real Amazon data. It establishes neither an employee's proficiency nor field savings. Public release, external operator involvement and any future hosted trace remain separate decisions.
