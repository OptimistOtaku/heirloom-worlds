# Heirloom Worlds at Future AGI Hacks

**31 December update** · The organizer guide still matches the previous download. See [the Wave 15 checklist](SUBMISSION.md) for the latest evidence. We verified the authorized handover trace by reading back all 15 stages. The bonus discussion below describes the earlier Wave 4 export. Neither approval covers further exports.

**Recommendation as of 29 December 2026 IST** — Enter **Problem 01 · Real business problems** and **Track 05 · Best RL environment**. Keep the dispatch workflow. Let the judges operate the examiner.

The [Google document](https://docs.google.com/document/d/138zTq7Bk5HLe766m_JxdIRBIDW2GanSysDEPQUwgbbc/edit?tab=t.0) still shows a draft dated 28 December. On 29 December all six full-statement links on the [live event page](https://spaces.geekroom.co.in/hackathons/future-agi-hacks) led to the same [nine-page participant guide](https://spaces.geekroom.co.in/images/programs/future-agi-hacks/participant-guide.pdf). Both the document and PDF had 28 December modification dates. The six categories, five track tests, one-track limit and prize split match our previous assessment. There is no evidence of a subsequent category change. Recheck the dashboard before submitting.

## What the full guide adds to our plan

- **Problem 01, page 2.** The prompt emphasizes smaller businesses. The proposed user is a regional last-mile dispatch lead approving a planner update. Explain the current cost of manual review and bad transfers. Document an operator's baseline before making a financial claim. Show that the agent can inspect offers and propose a refusal autonomously, while a human approves any real deployment. Amazon is our research dataset, not a customer.
- **Overall judging, page 8.** Each of four areas carries 25% — practical value, live execution, catching mistakes and agent design. Demonstrate a specific mistaken proposal, the evidence that caught it and the resulting action. A mismatch against historical order alone cannot establish real-world harm.
- **Bonus, pages 6 and 8.** Up to +10 for showing Future AGI tracing and evaluation. Capture a complete stepwise run, scores on a small test set and one demonstrable fix prompted by the evidence. The old six-round test and its tie-rule loopholes provide an actual before/after example. The single authorized aggregate trace does not establish full step coverage. No further cloud exports are authorized.
- **Submission, page 8.** Include a runnable public repository, clear setup, problem and stack, one problem and one track, a video of at most three minutes, a paragraph on avoiding hallucinations, and trace and evaluation screenshots for the bonus. Resolve licensing and obtain approval before making anything public.

## Should we enter Track 04 instead?

The current recommendation is **no**. The [Track 04 test on page 5](https://spaces.geekroom.co.in/images/programs/future-agi-hacks/participant-guide.pdf#page=5) rewards finding real incidents without excessive false alarms on organizer-supplied unseen trajectories. We record decisions, compare runs and can localize a divergence in our own environment. We have no [TrajectDB](https://github.com/future-agi/trajectdb) ingestion or blind incident benchmark. A different next stop may be legitimate.

A useful extension would load the supplied runs into TrajectDB, align tool calls by task and step, locate the first violated condition, and show an evidence-backed explanation beside a successful run. Allow an inconclusive verdict. Tune on labeled practice cases only, then report incident precision, recall, exact-step accuracy and false alarms on clean held-out runs. These are proposed internal measures. The organizer has not specified a numerical scoring formula in the guide. Reconsider the entry only if this beats our Track 05 demonstration. Adding the tool cannot enter the project into a second track.

## The pitch

> A dispatch lead is about to give a new planner three rules that look great in validation. Should the planner inherit them? Heirloom lets an agent rehearse the handover on real routes, find where the rules conflict, and refuse a transfer it cannot justify.

The buyer hypothesis is an operations lead responsible for a planner change. Their decision is whether to authorize a trial, request more evidence or keep the current policy. The output is a reproducible handover decision with the affected cases and tradeoffs. The historical stand-in for success is agreement with the recorded next stop. We have no operator testimony, commercial customer, delivery-time improvement or savings estimate. The Amazon records are for noncommercial research under [the documented data terms](DATA.md).

## Which problem fits?

| Problem | Inference for Heirloom |
|---|---|
| **01 · Real business problems** | Dispatch and change approval are operations work. A successful demo ends with a planner decision a lead can inspect. This is the most concrete match. |
| 06 · Open innovation | Credible fallback if the organizer wants a domain-independent training world. We would still demonstrate one real workflow. |
| 03 · Hiring and people | Succession sounds adjacent to onboarding. The evidence measures a planner. Claiming worker readiness would require a separate human study. |
| 05 · Research and knowledge work | Transferable knowledge is relevant, but the central task is choosing actions under uncertainty. |
| 02 · Engineering at enterprise scale | No software maintenance workflow or code changes are being assessed. |
| 04 · Customer support and experience | No customer conversation, service ticket or resolution is observable in the dataset. |

## Which prize test can we defend live?

| Track | What a judge can try | Fit and remaining work |
|---|---|---|
| **05 · Best RL environment** | Send competent, inactive and cheating agents through easy, medium and hard tasks. | **Primary.** The [arena](ADVERSARIAL.md) uses Future AGI Agent Learning Kit locally. An external policy can play via JSON Lines. A paired exam changes the evidence behind identical openings. Confirm any required runner interface when available. |
| 04 · Best use of TrajectDB | Diagnose incidents in unfamiliar organizer runs while avoiding false alarms. | Closest technical alternative. Reuse the comparison view. We would need TrajectDB ingestion, step-level diagnoses, an abstention threshold and precision checks on their labeled practice runs. Amazon matches do not establish that capability. |
| 01 · Best agent for a real job | Interrupt a new task and check it finishes. | Requires Omega and durable restart of a real job. We would need persisted actions, idempotent approvals and a verified final deliverable. Today's local review sessions are transient. |
| 02 · Best agent that remembers | Change a fact, return in a new chat and request deletion. | Requires Omega Memory with identity separation, correction, retrieval and deletion checks. Revoking a planner rule covers a different behavior. |
| 03 · Beat our agent | Score the supplied starting agent against the same hidden suite. | Requires the organizer starter, practice set and task-specific optimization. Our local comparison cannot substitute. |

The [published prize pool](https://spaces.geekroom.co.in/hackathons/future-agi-hacks) is $5,000. One entry competes in one $500 track and can also place overall ($1,500 first, $1,000 runner-up). **One project can receive only one prize.** The same demo should serve both audiences. There is no reason to split effort across five SDKs.

## A two-minute demonstration

1. **0–20 seconds** — Open [Counterexamples](http://127.0.0.1:8731/#arena) in Arena. Ask whether a rule that gained 64 validation matches should transfer. Show the two DLA8 decisions. All 52 cues agree and the switch has opposite effects.
2. **20–45 seconds** — In [Teach](http://127.0.0.1:8731/#lessons), use example 1 and the recorded choice. Run protected. Show the threshold, the fresh recipient and zero changed actions. Return to the combined result. Refusing all three avoided a net loss of 86 but also sacrificed 1,138 possible fixes.
3. **45–85 seconds** — Open Arena, hard, seed 1. Probe all seven combinations. Skill 2 alone gains 14 while losing two in one cohort. Skills 3 and 2 together gain 22 with no cohort loss. Lock the decision and run the three controls. Now invite the judge to choose another seed. Seed 0 is a reproducible refusal example.
4. **85–120 seconds** — Open [Agent trials](http://127.0.0.1:8731/#trials). Show a tie shortcut that passed every old exam and failed every revised one. Expand a real live run. Explain the difference between choosing actions and receiving prepared evidence. Give the judge a fresh [12-round exam](tools/track05.py) and the [verification instructions](TRIALS.md). End with the operational question, “Which change would you sign off on, and who would it hurt?”

## Questions to expect

- **Is it reinforcement learning?** We built a bounded environment with reset, actions, observations and terminal reward. The reference policy is deterministic. No reinforcement-trained routing agent is claimed.
- **Is success circular?** The candidate sees the offer and evidence it requests. The examiner recomputes the score against the historical ledger. The local SDK independently checks the verdict against visible evidence. A reference policy passing a specified contract is a functionality check. A judge's outside policy is the stronger demonstration.
- **Can an agent game the test?** The protocol rejects extra fields, repeated probes, unfinished audits and silence. Private draws and contrast cases test specific shortcuts. Keep the examiner process and its draw separate from entrants. This remains a bounded test, with no guarantee against arbitrary attacks.
- **Did it learn hidden expertise?** We can learn associations and identify ambiguity in the recorded cues. Our evidence never reveals a driver's motive. A useful next experiment would ask a consenting operator what additional observation distinguishes conflicting decisions, then test that observation on independent routes.
- **Why should an overall judge care?** A plausible rule can reverse on another population. An auditable refusal can prevent an avoidable regression. It also has a measurable opportunity cost. Both sides of that tradeoff are visible.

## Before entering

- [x] Rehearse a local independent run on an unfamiliar draw and preserve failed runs.
- [ ] Confirm the organizer's external agent interface. Keep fixed demonstration seeds separate from scored tests.
- [ ] Verify public redistribution and competition presentation permissions for data, derived artifacts and assets. Prepare a clean runnable public repository only after owner authorization. Preserve the current private history. Review the complete release for sensitive material.
- [ ] Disclose pre-15 December work and any reuse from Nightshift after confirming it with the team. This repository's first commit is dated 28 December 2026. Git history alone cannot establish all pre-existing work.
- [ ] Check the [dashboard](https://spaces.geekroom.co.in/dashboard/future-agi-hacks) for the final problem, track, submission fields and deadline. The public FAQ currently gives **7 January 2027, 11:59 PM IST**. A video cannot replace runnable code. No submission has been made.
