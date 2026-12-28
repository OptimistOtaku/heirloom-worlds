# Heirloom Worlds at Future AGI Hacks

**Recommendation as of 29 December 2026 IST** — Enter **Problem 01 · Real business problems** and **Track 05 · Best RL environment**. Keep the dispatch workflow. Let the judges operate the examiner.

The [participant brief](https://docs.google.com/document/d/138zTq7Bk5HLe766m_JxdIRBIDW2GanSysDEPQUwgbbc/edit?tab=t.0) is marked draft. The [live event page and FAQ](https://spaces.geekroom.co.in/hackathons/future-agi-hacks) now distinguish six problem statements from five prize tracks, allow any pairing and confirm the test and prize structure. This supersedes the earlier suggestion to enter under hiring. Recheck the dashboard before submitting.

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
