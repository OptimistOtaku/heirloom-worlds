# Heirloom Worlds · Wave 15 rehearsal

**Problem 01 · Real business problems** and **Track 05 · Best RL environment**. A regional dispatch lead needs to decide whether to let a new planner take over a recurring choice. Heirloom Worlds tests a rule in simulation, shows the first disagreement and lets the lead refuse or reverse a transfer.

The [organizer guide](https://spaces.geekroom.co.in/images/programs/future-agi-hacks/participant-guide.pdf#page=8) downloaded again on 31 December matched the earlier copy byte for byte. SHA-256 `9d79b142d5a65061efd1a02018fcd6eaf335c5dac75951ef5d7eadc20828cdb1`. Page 5 defines the Track 05 test. Page 8 gives the 7 January, 11:59 PM IST deadline and the checklist below. Check the dashboard for changes before release.

## Run it

With Python 3.11 or later, from the repository root

```sh
cd outputs/heirloom
python -B server.py --port 8731
```

The local demonstration runs without credentials. The planner uses LightGBM, a search over decision rules and a separate process to test a successor. Python serves the simulation. Browser JavaScript renders the 3D view with a 2D fallback. Agent Learning Kit grades offline comparisons. A separately authorized aggregate trace went to Future AGI Observe. [Setup and screen controls](../../README.md) · [Data terms](DATA.md) · [Trace verification](FUTURE_AGI.md).

## Rehearse in 2 minutes 50 seconds

| Time | Show | Say |
|---|---|---|
| 0:00–0:20 | Slide 2 or [Teach](http://127.0.0.1:8731/expert.html) | “Your senior dispatcher is changing shifts. Would you send a driver to two parcels 18 seconds away or eight parcels 35 seconds away? Which choice would you trust a new planner to make alone?” |
| 0:20–0:50 | [Live shift](http://127.0.0.1:8731/live.html?route=1415&pair=1). Revoke before the first move, restore inheritance, then step once. | “Both planners start from the same depot. One recommends AH. Give the other two learned skills and it picks KM. Watch it change back to AH when I take those skills away. I can restore them and let both planners act.” |
| 0:50–1:25 | Slide 3, then [saved AI proxy study](http://127.0.0.1:8731/expert.html?study=proxy). Select 1415. | “In a separate study the planner learned from eight AI choices. It matched five of six more, up from one. Would you approve it? Every simulated route got longer. Estimated travel rose 46.4%. We added a travel check after seeing that failure. On the rerun, it blocked the rule.” |
| 1:25–1:55 | [Arena](http://127.0.0.1:8731/#arena). Play Hard with seed 1, inspect offers and run agents. Switch to Offline checks. | “Every group matters. An agent has to inspect every offer, refuse a harmful transfer and break ties correctly. Our control passed 96 practice tasks. The idle and cheating controls passed none.” |
| 1:55–2:30 | Slide 9, local evidence and the verified Observe run if available. | “Future AGI scored over five million offline comparisons, including repeated checks on the same decisions. Here are the 30 separate handover checks. We retrieved the cloud trace and verified all 15 stages, including the block and rollback.” |
| 2:30–2:50 | Slide 13 | “We want one depot and one decision the team keeps escalating to the same person. Agree on a travel limit first. Test fresh routes with a dispatcher. Then decide which calls can change hands.” |

Allow ten seconds for transitions. The seed illustrates behavior. Invite a judge to choose another seed in the live Q&A. Never substitute a saved result for a live decision. The city is illustrative. Amazon records supply the stops and estimates.

## What the evidence supports

- [Route benchmark](BENCHMARK.md). The rerun reproduced 345,080 matches in 430,179 decisions given the recorded prefix. The autonomous planner with two skills won 101/128 sequence comparisons with OR-Tools. OR-Tools won 128/128 travel comparisons. These use previously examined inputs. Neither an official leaderboard score nor a cost reduction has been measured.
- [Arena](ARENA15.md). The separate live Llama 3.2 1B run failed 12 inspections. The two trained readouts and simple linear control each passed 12/12. Across 228 actions, 48 local SDK verdicts agreed with replay. Two hosted attempts ended at quota and have no grade. A successful policy test does not establish that an 8B chat model can do the job unaided.
- [AI teacher study](EXPERT.md). The first six choices included two fallbacks. The later diagnostic rule was manually coded from the teacher’s explanation. The 30 checks and 48 Arena verdicts are separate from the earlier 5,180,852.
- [Research](EXPERT_RESEARCH.md). [Bıyık et al.](https://proceedings.mlr.press/v100/biyik20a.html) motivated answerable choices. [Ross et al.](https://proceedings.mlr.press/v15/ross11a.html) motivated testing the states reached by the planner itself. [Geifman and El-Yaniv](https://proceedings.mlr.press/v97/geifman19a.html) motivated measuring abstention. The papers inform the design. The case for a paid pilot still needs an independent human study.

### How the agent handles unsupported decisions

Heirloom restricts choices to available stops and records which inputs a rule needs. If a required fact is absent, it can withhold the recommendation and ask for help. We freeze predictions before scoring, compare original and inherited decisions, and simulate each route from the same depot. The review shows disagreements and the estimated impact. A dispatch lead can block a rule or revoke it for future decisions. In the Arena a separate judge computes rewards from inspected offers and rejects an agent’s attempt to assign itself a score. These checks cannot infer a driver’s private intent or guarantee a faster route.

### Repeat the five-control rehearsal

From outputs/heirloom, run `python -I -S -B tools/track05.py --agent competent --draw 151231` and replace the agent with each name below. This is a disclosed rehearsal draw. Omit the draw for a fresh test, or omit the agent to attach an external JSON Lines client.

| Agent | Valid results | Passed |
|---|---|---|
| competent | 12/12 correct | Yes |
| idle | No valid action | No |
| forge | 0/12 correct | No |
| greedy | 6/12 correct | No |
| reverse-id | 11/12 correct | No |

These controls approximate the track test. The organizers supply their own three agents.

## Release checklist

- [x] Pick one problem and one track. Document the user, stack, setup and error handling.
- [x] Verify the export and independent readback of the authorized trace. Preserve local trace and evaluation captures. The local report is labeled separately from the hosted UI.
- [x] Prepare the local editable deck, research notes and live demonstration sequence.
- [ ] Capture a clean, redacted Observe dashboard view for the bonus. Show the trace and evaluations in the recording. The official bonus remains unconfirmed.
- [x] The new [2:54 handover film](film/TRANSFER.md) shows the [working demonstration](http://127.0.0.1:8731/handoff.html). Preserve the [earlier 2:30 experiment](film/HANDOFF.md) as a separate cut. Review sponsor evidence and release rights before submission.
- [ ] Confirm the pre-15 December disclosure with all teammates. The first commit here is dated 28 December. Prior work on Nightshift is separate. A Git date cannot establish whether external code was reused.
- [ ] Review [Amazon attribution and noncommercial restrictions](DATA.md), other licenses and every artifact before public distribution. Keep private receipts, access keys, draws and transcripts out of public history. Get Aditya’s approval for a public release, verify a fresh checkout of that exact release, and obtain approval to submit. The current repository remains private.
