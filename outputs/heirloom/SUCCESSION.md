# Wave 12 · The Succession Test

Can the apprentice infer a preference from a dispatch lead’s decisions, challenge it somewhere else, and transfer only a reviewed lesson to an isolated planner?

## Protocol fixed before the new comparisons

Use the [same 16 real Amazon manifests](DATA.md#wave-eleven--live-dispatch) and frozen 144-tree planner. Split by station within this exercise. All 16 routes have been inspected in earlier work. They are regression examples. We have no new population, no driver explanations and no employee study.

| Purpose | Route numbers | What the apprentice can use |
|---|---|---|
| Teach | 1, 653, 661, 792, 881, 1130, 1176 | Two finalists at departures reached by the original planner. Choose contrasts which divide the remaining possible preferences. |
| Challenge | 1894, 1915, 2211 | One switch per station. Freeze the proposed rule first. Find the strongest original score margin it would overturn on each planner path. Hide the predictions and the draft until all choices are locked. |
| Rehearse | 262, 927, 1366, 1383, 1415, 1835 | Compare both agents from the depot through the last delivery on **every** manifest in this group. Show losses alongside gains. |

The live ranker chooses its own prefix. No historical next stop enters an interview. The two displayed sides vary independently of their rank. Only strict preferences narrow the candidate set. An indifferent answer skips a teaching pair. A missing fact can prompt a follow-up and pause the handover. A free-text answer is never an instruction to the planner.

Require one surviving rule, agreement with the frozen choice on three separate challenge routes and explicit approval before opening a new parallel simulation. A missing challenge, contradiction, unresolved distinguishing fact or inconclusive screen blocks the transfer. No retries on challenge answers within the session. Starting over is allowed, so these local screens cannot certify an operator or establish statistical significance.

The base and recipient receive the same workload, initial state and original model. Only the recipient receives the preference. No conversation, answer sheet, prior route prefix or case identifiers travel with the lesson. Revocation removes the preference for future choices. The trial is confined to this simulation.

Measure agreement with the current respondent separately from estimated travel. Choosing a rule that agrees with someone can increase travel. Test exact destination coverage, directed travel and service totals using Future AGI Agent Learning Kit offline. Record both travel directions of change, ties and the number of rerankings. No hosted export, vehicle control or operational promotion.

The optional local language model can select a follow-up question from a restricted set. If unavailable, label the fallback. Never infer why a driver acted from an anonymous sequence or claim that fluent text proves a fact.

## Implementation and audit

[Play the interview](http://127.0.0.1:8731/interview.html) · [Preference learner](heirloom/induction.py) · [Question bank](heirloom/succession.py) · [Session gate](heirloom/interview.py) · [Audit](tools/audit_succession.py) · [Attribution](DATA.md)

The apprentice scores 70 departures, the first ten on each teaching path. It maximizes the smaller of the two opposing groups of rules, then favors fewer abstentions. It asks at most ten questions, including skips. It never asks the same pair at the same departure twice. Every pair of the twelve hypotheses has at least one strict disagreement somewhere in the pool. They are deliberately finite. A set of choices can identify an accidental match. A singleton triggers a test, never automatic approval.

Eight preferences use estimated drive, parcel count, service, onward drive, nearby stop count, straight-line distance, current zone or heading. Four favor more parcels within 30 or 60 seconds, less service within 30 seconds or staying in the zone within 60 seconds. Beyond those gaps they prefer shorter travel. Conditional rules use drive time to break a known tie. An unavailable priority fact or final tie leaves the planner unchanged. Compare displayed precision only. Strict answers eliminate abstaining rules, including tied rules. Indifference in teaching skips the case. In the challenge it is insufficient to approve the transfer.

In the three challenges, the predicted answers span both sides of the map controls. Always clicking one letter fails. Results stay hidden until the third response. These are selected disagreements with the original planner, so do not summarize the three choices as general accuracy. Eleven rules produced three testable switches each. The unconditional zone rule had insufficient challenge coverage and was blocked. A missing fact also blocks transfer when the user chooses to hold the decision. It needs an independently verifiable source before it could become a new input.

An approved simulation opens a new, independent pair of planner states. It consumes the interview session once. Both planners start from the same depot with no visit history beyond the depot. Only the successor receives a preference identifier, which the local code interprets on each decision. No weight update takes place. The default highlighted trial has the highest additional travel cost. Cost is a separate outcome from agreement. The browser compares your fresh run to the other live planner. The six cost tiles come from the fixed audit of all policies.

**Checks from the project directory**

```sh
python -B -m unittest discover -s tests -p "test_in*.py" -v
python -B -m unittest discover -s tests -p test_succession.py -v
python -I -S -B tools/audit_succession.py --sdk ../../work/fi-local --check
node tests/interview-scene.mjs
node tests/interview.mjs
```

The audit requires the [offline SDK](FI_LOCAL.md). The browser test needs the preview and development dependencies from the root README. Set `HEIRLOOM_PORT` to use another local port. The [receipt](data/succession_receipt.json) covers six controls and 72 preference runs. For each shift, the examiner reconstructs the path and switch count outside the dispatch loop with the same ranker and rule interpreter. It verifies coverage, directed drive times and planned service separately. Future AGI Agent Learning Kit 0.3.8 ran 390 Equals comparisons with network disabled. These checks verify implementation consistency. They cannot establish that a rule is desirable or that the apprentice has learned a real dispatcher’s motives.

## Optional local question selector

Start the standard server for a fully local, keyless interview. To enable language assistance, use a dedicated service with Ollama and an already installed `llama3.2:1b`. In one PowerShell window run the following.

```powershell
$env:OLLAMA_HOST='127.0.0.1:11483'
$env:OLLAMA_NO_CLOUD='1'
$env:OLLAMA_NOPRUNE='1'
$env:OLLAMA_DEBUG='0'
$env:OLLAMA_KEEP_ALIVE='60s'
$env:CUDA_VISIBLE_DEVICES='-1'
$env:ROCR_VISIBLE_DEVICES='-1'
$env:GGML_VK_VISIBLE_DEVICES='-1'
ollama serve
```

In a second window from `outputs/heirloom`, run the following.

```powershell
$env:HEIRLOOM_INTERVIEW='1'
python -B server.py --port 8731
```

Only **Ask locally** sends the note and two stop codes to the local service. The request specifies zero GPU layers. The response can select just three kinds of questions. The user can replace the suggested question. In a local check the service reported zero bytes of GPU memory and favored asking where to verify information, even on vague notes. Treat the suggestions as prompts for a person. A timeout or malformed output falls back to a standard question. Free text never enters planner inputs, the handoff or a shared artifact. Use no private details. Browser graphics may independently use a GPU.
