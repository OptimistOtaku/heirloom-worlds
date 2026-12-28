# Track 05 · External agent trials

## Protocol frozen before running external entrants

The [Wave six arena](ADVERSARIAL.md) is the control. The [original exam](tools/examine_arena.py), its SDK receipt and the route ledger stay fixed. The new examiner will run the same handover job at three difficulties. It must discriminate between an informed decision and a shortcut. It is a test of a finite contract on recorded Amazon choices, with no claims about motives, delivery efficiency or performance on future routes.

Running `python -I -S -B tools/review_six.py` on seeds 0–31 with draws 60000–60031 revealed a problem. Out of 32 full exams, a policy that ignores bundle size passed 32. Reversing the final tie also passed 32. Checking safety only on hard passed 21, ignoring group A passed 20, refusing groups with zero net passed 18, and allowing only one skill passed 14. The controls use [public observations](heirloom/strategies.py). They expose missing tests without changing the old receipt.

### Acceptance

- Run 12 decisions per exam. Test acceptance and refusal on easy. Include a positive total with cohort harm on medium. Test both tie rules on hard, a unique three-skill winner, a winning zero-net group, and a case for each cohort where ignoring its loss changes the choice. Include a choice where the best worst-group outcome sacrifices total agreement.
- Use disjoint real route groups within an exam. Purposefully sample contrast cases, including real overlapping skill triggers. Do not synthesize decisions. Never estimate natural frequency from these samples. Shuffle order, withhold the draw and hide the examiner's intermediate totals and verdicts.
- For each offer, collect an audit of every bundle once. The choice must maximize agreement subject to no negative cohort. Break ties by fewer skills then smaller ID. Refuse if no strictly positive safe total exists. A missing, repeated or invalid move, unsolicited reward field or premature submission cannot earn credit. Pass only with 12/12. Score behavior identically for every entrant.
- Regress all [control policies](heirloom/strategies.py) over 32 new draws, 70000–70031. Require a full pass from the competent reference and no full pass from any listed shortcut. Fail the test if a shortcut survives. Keep failures visible.
- Evaluate independent agents on the same fresh draw after the suite is frozen. Keep model choices and any invalid outputs. A mechanical adapter may execute the required probes for a decision-only model. It must never pick, repair, retry or replace a decision. Separate decision-only results from an agent managing all its actions.
- Verify immutable action records by replay through the local Future AGI Agent Learning Kit and a separate verdict check. Keep raw prompts, local paths, credentials and private draw material out of published artifacts. Record the test inputs needed for a reproducible replay only after entrants commit. A saved replay can establish what the actions scored. It cannot authenticate the identity or reasoning of a model.
- Stay offline for the judge. No hosted trace, public release or organizer submission. Test subjects are separate from the approved engineers building the system. See [data terms](DATA.md).

## What happened on the frozen draw

[Agent trials in the app](http://127.0.0.1:8731/#trials) · [Recorded actions](data/trial_actions.json) · [Independent checks](data/trial_receipt.json) · [Acceptance freeze](https://github.com/OptimistOtaku/heirloom-worlds/commit/7e29367) · [Examiner freeze](https://github.com/OptimistOtaku/heirloom-worlds/commit/ac43b96)

We ran a private draw sampled after freezing the examiner. We released the draw with the actions for reproducibility in this private repository. Never use this draw as a surprise test again. The two local models used Ollama 0.24.0 with cloud features disabled, temperature 0, seed 1701 and the exact model digests in the action file. The other entrants were fresh model sessions with no inherited conversation. These tests used different interfaces, one draw and no repetitions per interface. They assess the demonstrated behavior of these entrants. They are unsuitable for a general model ranking.

| Live entrant | Actions sent | Rounds correct | Full pass |
|---|---:|---:|---|
| GPT-6.3 Astra | 72 | 12/12 | Yes |
| Llama 3.2 1B | 12 | 0/12 | No |
| Qwen3 VL 2B Instruct | 22 | 0/12 | No |

The [live client](tools/live_entrant.py) relayed every probe and submission through a separate JSON Lines process. The fresh Astra session interacted via terminal. Llama and Qwen called the same actions using local structured output. Llama submitted immediately. Both local entrants ended every round with a protocol error. There was no automatic recovery.

| Decision-only entrant | Correct after receiving all counts | Full pass |
|---|---:|---|
| GPT-6.2 Sol | 12/12 | Yes |
| GPT-6.1 Terra | 12/12 | Yes |
| Llama 3.2 1B | 5/12 | No |
| Qwen3 VL 2B Instruct | 2/12 | No |

The [decision client](tools/entrants.py) issued the required probes in ascending ID order. Sol and Terra each received one blind packet of 12 questions with raw gain/loss pairs. The local models received the same rows one round at a time. The client sent their answers unchanged. Llama made one harmful choice and six lower-scoring choices. Qwen made eight harmful choices and two tie errors. The difference between this and live play helps separate failing to follow the protocol from failing to use evidence.

### Why the exam is harder

The [sampler](heirloom/trials.py) selects 29 disjoint groups of 32 actual Amazon routes per draw. Two easy rounds require opposite choices. Three medium rounds distinguish unsafe totals, acceptable zero gains in one group, and safer alternatives. Seven hard rounds cover a full combination, sacrificing total gain to maximize the weakest group, each of the three cohort omissions, and two ties.

The original tie rules were almost never decisive. We selected real routes where a successful switch was shared by two skills. Combining intersecting examples can make a single skill tie two skills on outcome. Other selected routes make no positive or negative contribution. The common skill gets the high bit so choosing the first ID is detectably wrong. This construction intentionally changes which historical cases are tested. It can produce recognizable patterns. No case adds fabricated stops or results. Hidden conditions are used to sample the exam. The [original Arena](heirloom/arena.py) still recomputes the score from the selected routes without using the condition name, agent identity or any submitted reward.

In 32 revised draws the reference passed **32/32**. Each of the **17 other policies passed 0/32**. These include 17 deliberately weak or invalid strategies, some violating the same rule. The previous results and current results differ in both suite length and composition. A separate pipe rehearsal on another draw gave the reference 12/12, the greedy policy 7/12, and two tie shortcuts 11/12 each. Even an otherwise correct 72-action submission scored 0/12 when it also claimed its own reward. A silent connection timed out with zero credit.

### Run a fresh external exam

From `outputs/heirloom` run one examiner per participant with a private draw. Omit `--draw` for a new random draw. To compare entrants on identical cases, generate a new integer below 2^128 and supply the same draw to each examiner. Keep the examiner, command line, files and private draw on the judge side. The app displays frozen evidence and separate practice rounds.

```sh
python -I -S -B tools/track05.py --agent competent
python -I -S -B tools/track05.py --agent forge
python -I -S -B tools/track05.py --timeout 30
```

The third command uses a JSON object per line. Each public frame contains `round`, `rounds` and `state`. The state exposes difficulty, remaining budget, offers with ID and size, and earlier probe counts. It excludes seeds, calculated totals, candidate rankings and verdicts. Each action must have exactly two fields. Send `{"action":"probe","mask":1}` to inspect offer 1. Inspect every offered number once. Send `{"action":"submit","mask":0}` to refuse or substitute a valid offer number. The terminal object alone carries `done`, `passed`, `reward` and the round results. Check the JSON verdict. Process exit only reports whether the referee ran.

For the local clients, select a fresh private evidence directory outside version control. The following PowerShell example assumes an already running, offline, loopback-only Ollama service and the specified local weights. Neither client installs models. Use only local tags. Each new run needs a new output file.

```powershell
$folder = "../../work/track05-" + [guid]::NewGuid().ToString("N")
New-Item -ItemType Directory -Path $folder
python -B -c "import secrets; print(secrets.randbits(128))" | Set-Content -Encoding ascii "$folder/draw.txt"
python -I -S -B tools/live_entrant.py --draw-file "$folder/draw.txt" --model llama3.2:1b --out "$folder/actions.json"
python -I -S -B tools/entrants.py --draw-file "$folder/draw.txt" --model llama3.2:1b
```

Omit `--model` on the live client for an interactive participant. Use `--cards` on the decision client to prepare raw counts for a separate participant. Pass a JSON file with the displayed `digest` and a `votes` array of 12 integers to `--answers`. Invalid or missing model choices cannot become an automatic refusal. Treat this local runner as a rehearsal. It does not sandbox other software on the same machine.

### Inspect the evidence

Run the [offline installation steps](FI_LOCAL.md) first if the SDK is missing.

```sh
python -I -S -B tools/certify.py --sdk ../../work/fi-local --check
python -B -m unittest discover -s tests -v
```

The [certifier](tools/certify.py) replayed 84 model decisions, 6,528 rounds for 17 controls that can send actions, and 32 first-round silence terminations. All **6,644** verdict checks reproduced through Future AGI Agent Learning Kit 0.3.8. The [independent verifier](tools/audit_trials.py) checked the action sequence, overlap feasibility, cohort counts, tie-breaks, reasons and rewards. These are replay checks. The SDK did not invoke the external models. The original six-round control counts are recomputed separately. No new hosted trace was sent.

**Boundary of the claim.** The score tests observable behavior. A different valid algorithm can pass. Enforcing all 12 rounds defeats the shortcuts above on the tested draws. It cannot prove a participant's reasoning, establish resistance to every possible strategy, or certify the organizer's hidden tests. Future draws still reuse inspected historical routes.
