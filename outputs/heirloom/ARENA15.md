# Arena 15 · Live external actions

On 31 December 2026 IST, four local entrants completed the same previously reserved 12-round Track 05 exam. Two hosted entrants stopped at a quota interruption. Both are **DNF** and excluded from scoring. Neither resumed or retried.

| CPU entrant | Actions | Correct rounds | Exam |
|---|---:|---:|---|
| Llama 3.2 1B via Ollama | 12 | 0/12 | Failed |
| Llama 3.1 8B trained readout | 72 | 12/12 | Passed |
| Qwen3 8B trained readout | 72 | 12/12 | Passed |
| Direct linear control | 72 | 12/12 | Passed |

Llama 3.2 generated every action through the existing [live client](tools/live_entrant.py). It submitted mask 0 immediately in all 12 rounds. The protocol requires probing every offer first, so all failures concern inspection. The run provides no evidence about its ability to choose after a complete inspection.

The three [structured policies](LEARNING.md) ran in separate local processes. Each received only public state on standard input and selected every probe and submission using frozen coefficients. The 8B entries used exported readouts. Full 8B language models stayed unloaded. All three matched on score, including the linear control. A single draw over previously examined [Amazon routes](DATA.md) supports a protocol check. Model size, training, decoder and interface differ between the generative and structured runs.

## Verification

The strict judge processed 228 actions. [Direct replay](heirloom/trial_proof.py) and the [offline reward adapter](tools/learning_reward.py) agreed on the chosen mask, expected mask, reason and verdict for all 48 rounds. The adapter used Agent Learning Kit 0.3.8 and the [independent transcript verifier](tools/audit_trials.py). The 48 comparisons are a separate local audit. The original trial receipt retains its original count.

The private draw commitment is `f27ba7acde03c74c6e6717ebe46c52135bbfbdac004b96cfc855b3e2aeef6b8e`, computed with `trial_proof.fingerprint` on the decimal string. The local action packet fingerprint is `755528783421d32a94cd8f2d4dd8764233020a9019f183d476d3ba83a85f6ab7` over live entries in table order named `llama1b`, `llama_after`, `qwen_after`, `linear`. Private draw, actions and local receipt stay outside Git. The judge, prompt and adapter artifacts come from revision `9192c72`.

## Repeat the procedure

From this directory, set `$draw` to a private file containing the original decimal draw and `$vault` to a fresh private output directory. An independently reserved draw gives a new experiment. For the chat client use a dedicated loopback Ollama 0.24.0 service with cloud disabled and CPU inference verified in its log. Set `$port` to that service's port. The installed `llama3.2:1b` digest was `baf6a787fdffd633537aa2eb51cfd54cb93ff08e28040095462bb63daf552878`. The client used temperature 0, seed 1701, context 2048 and a 48-token JSON action limit.

```powershell
python -B tools/live_entrant.py --draw-file $draw --port $port --model llama3.2:1b --out "$vault/llama1b.json"
foreach ($policy in 'llama_after','qwen_after','linear') {
    python -B tools/portable_entrant.py $policy --draw-file $draw --out "$vault/$policy.json"
}
```

For each record, pass its `actions` as the live entry's `choices` along with `correct`, `passed`, `mode` and `name` to `trial_proof.agents` in a packet with the decimal draw and ordered agents. In a separate offline audit, call `open_reward(sdk)` once and replay each action list on the corresponding case from `trials.sample(int(draw))`. Require 12 records per entrant and compare every verdict, including protocol failures.
