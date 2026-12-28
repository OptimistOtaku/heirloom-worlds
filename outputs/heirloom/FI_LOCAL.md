# Rescore Amazon next-stop decisions with Future AGI

Run the [Agent Learning Kit](https://docs.futureagi.com/docs/agent-learning-kit/quickstart) locally in a dedicated Python environment. Its `fi` namespace overlaps the Future AGI platform SDK. The app and cloud exporter run independently of this environment. [Agent Learning Kit 0.3.8 on PyPI](https://pypi.org/project/agent-learning-kit/0.3.8/)

## Reproduce the Windows run

Use 64-bit CPython 3.13 from the app directory. The first three commands install into an isolated directory. Only installation requires internet access. Use a fresh `fi-local` path if you already have a different installation.

```powershell
python -B -m pip install --no-cache-dir --no-compile --target ../../work/fi-local --no-deps agent-learning-kit==0.3.8
python -B -m pip install --no-cache-dir --no-compile --target ../../work/fi-local --prefer-binary jsonschema==4.26.0 pydantic==2.14.4 requests==2.34.2 requests-futures==1.1.0 nltk==3.10.4 levenshtein==0.28.0 rouge-score==0.0.4 jmespath==1.1.0 pyyaml==6.0.5
python -B -m pip install --no-cache-dir --no-compile --target ../../work/fi-local/imports --prefer-binary litellm==1.115.1
python -I -S -B tools/evaluate_local.py --sdk ../../work/fi-local --sample
```

This installation targets the Equals import path only. The kit's metrics module imports text similarity packages and LiteLLM even for a string comparison. The complete kit requires rouge-score 0.1.2 or later, which lacked a compatible binary on the tested Windows setup. The local run uses the 0.0.4 wheel for its import only. Other evaluators can require additional dependencies. The SDK path goes on the import path after its `imports` subdirectory. The `-I -S` flags exclude the user's Python packages. If you already installed the full kit into a dedicated virtual environment, use its interpreter with `-B` and omit `--sdk`, `-I` and `-S`.

## Wave seven · External agent replay

Run `python -I -S -B tools/certify.py --sdk ../../work/fi-local --check` after installation. This replays the saved choices and runs the control policies locally. The SDK handles reset and step and checks each verdict. A separate verifier reconstructs the scores from group counts. The [trial record](TRIALS.md) explains the 6,644 comparisons, failure categories and fresh agent interface. No model service or API key is needed to verify the recorded run.

## Wave six · Agent Learning Kit environment

After installing the local SDK above, run this from the app directory.

```powershell
python -I -S -B tools/audit_arena.py --sdk ../../work/fi-local
```

Compare the printed JSON with the [saved receipt](data/arena_receipt.json). The local `fi.alk.simulate.ToolMockEnvironment` routes reset and step calls to the actual [arena](heirloom/arena.py). The [audit](tools/audit_arena.py) derives the expected outcome from the revealed group counts, checks the reward and uses `fi.alk.evals.Equals` for the pass flag. It binds the receipt to the exact arena code, audit code and historical replay. The tool adapter uses no hosted endpoint. The web app loads the verified receipt and runs live rounds in Python.

Across 32 seeds and three difficulties the reference policy passed 96/96, the idle control 0/96 and the reward-forging control 0/96. The additional [six-round examination](ADVERSARIAL.md) is a distinct local stress test outside this 288-episode receipt.

## Wave five · Correction audit

After [scoring the frozen packet](LESSONS.md), run this check from the app directory with the local Agent Learning Kit installed.

```powershell
python -I -S -B tools/audit_lessons.py --sdk ../../work/fi-local --predictions ../../work/amazon-full/lessons.tsv
```

The [receipt](data/lesson_receipt.json) covers 1,290,537 case-sensitive comparisons of baseline, inherited and revoked choices against 430,179 recorded next stops. The verifier checks sequence digests, Wave 4 proposal identity, unvisited shortlist membership, unchanged expanded searches, restoration even on wrong-to-wrong switches, counts, route deltas and packet revision. The SDK checks the frozen bundle only. Live trials use the local Python examiner. No new hosted trace was sent.

## Full wave-two verification

The [saved receipt](data/fi_receipt.json) records 430,179 real decisions, four policies and 1,720,716 exact-match calculations with Future AGI Agent Learning Kit 0.3.8. It contains the report and prediction digests, aggregate counts and the percentage-point change relative to nearest. This is a local run. It makes no claim of cloud ingestion.

After completing [the model pipeline](DATA.md), use the following command in `outputs/heirloom`. The receipt is created only after the CLI succeeds. Restart the preview when replacing evidence files.

```powershell
$result = python -I -S -B tools/evaluate_local.py --sdk ../../work/fi-local --predictions ../../work/amazon-full/predictions.tsv
if ($LASTEXITCODE -ne 0) { throw "Local evaluation failed" }
$result | Set-Content -Encoding utf8 data/fi_receipt.json
```

On the configured project machine, **Inherit → Approve & reveal results → Inspect evaluation traces → Recheck with Future AGI** reruns the same offline check. A clean clone shows the verified receipt. The rerun control requires the local SDK installation and prediction TSV. A short browser timeout or missing SDK cannot change the published score. Heirloom compares the result against the saved receipt and fails closed on discrepancies.

## Choose the population

`--sample` fits the policy on the first nine bundled routes, then rescores every next-stop decision in the other four. Both predictions come from the local policy. Only predicted and actual stop codes enter the SDK. Expect a slow first import on Windows because the SDK imports numerous optional metrics.

On Windows with Python 3.13.1 and Agent Learning Kit 0.3.8, the sample produced **386 baseline matches and 431 inherited matches in 587 decisions**. That is an increase of 7.67 percentage points, with 46 gains and one loss. The SHA-256 of the bundled Amazon sample was `70f59280493d2673680357f39ddf0387eaf9d0888d2a5b7b7d5babee9c938f32`. See [the Amazon data notes](DATA.md) for attribution and limitations.

The default command reads the examples in `data/full_report.json`. Each case contains the driver’s recorded next stop and the predictions of the nearest and inherited policies. The gallery deliberately selects decisions where one policy matched and the other missed. Treat the resulting `selected_cases` scores as an audit of the gallery. Use the full prediction file to measure overall agreement.

```powershell
python -I -S -B tools/evaluate_local.py --sdk ../../work/fi-local --predictions path/to/predictions.tsv
```

The UTF-8 tab-separated file uses the columns `actual`, `baseline`, `inherited`, `wave1`, `zone_first` and contains every held-out decision once, including decisions where both policies miss. The evaluator runs the case-sensitive Future AGI Equals metric four times per full row. It compares each proposed stop code with the historical next stop. The CLI rejects discrepancies in decision, match, gain and loss counts against the report. The input digest must match the scored file. The separate `zone_check.py` pass also validates each recorded label against the input sequence, every policy proposal against the remaining set and all route subtotals. The older three-column format remains readable for prior reports.

The output gives the evaluation scope, exact-match rates, percentage-point difference, SDK version and SHA-256 fingerprints of the inputs. This measures agreement with historical decisions. It cannot establish faster deliveries. The CLI disables Python socket connections and strips credential environment variables before loading the SDK. No API keys, model calls or cloud export are needed. [Future AGI local evaluation](https://docs.futureagi.com/docs/sdk/evals/local/)
