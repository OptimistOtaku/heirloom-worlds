# Share an offline Amazon route evaluation with Future AGI Observe

The working [Agent Learning Kit evaluation](FI_LOCAL.md) runs offline without keys. The official OTLP receiver accepted one authorized wave-four aggregate trace. No dashboard view or credits were verified. To enable the optional cloud exporter, use the [Future AGI key dashboard](https://app.futureagi.com/dashboard/keys) and set these process environment variables or literal assignments in the Git-ignored `outputs/heirloom/.env`. Environment variables take precedence. Refresh the app after changing the file.

| Variable | Value |
| --- | --- |
| `HEIRLOOM_FUTURE_AGI` | `1` |
| `FI_API_KEY` | API key from Future AGI Keys |
| `FI_SECRET_KEY` | Matching secret from the same workspace |
| `FI_PROJECT_NAME` | A non-sensitive project name such as `heirloom-demo` |

Use printable ASCII values without spaces. Keep credentials on the local server. Never send them through chat or add the file to Git. Choose the run to share and explicitly request its export. Each request sends one trace with a fresh random ID. Open the named project in Observe and look for `heirloom.route_evaluation`. Future AGI can create the project on first use. To disable sharing, set `HEIRLOOM_FUTURE_AGI=0` and refresh. [Future AGI setup and project routing](https://docs.futureagi.com/docs/integrations/opentelemetry)

The earlier ranking export records the branch, decision and match counts, tree count and maximum shortlist size. The 24 batch events contain only decision and match counts, aggregating at most 128 routes per event. Route and sequence identifiers, addresses, coordinates and source records stay local. A match measures agreement with the recorded sequence. These offline metrics cannot establish delivery success. Span timestamps measure export preparation.

The Python standard library sends OTLP JSON over HTTPS to `https://api.futureagi.com/tracer/v1/traces`. The client refuses redirects and makes one attempt. If delivery is uncertain, check Observe before sending again to avoid duplicates. [OTLP JSON encoding](https://opentelemetry.io/docs/specs/otlp/#json-protobuf-encoding)

Run `python -B -m unittest discover -s tests -p test_observe.py -v` from the app directory for offline checks. Tests use a mock HTTPS client and synthetic credentials. The tests never contact Future AGI.

## Adaptive search

Run `python -B tools/share_search.py` to preview the allowlisted counts locally. The command checks the [offline receipt](data/search_receipt.json) against the report digest first. Its `--send-once` switch makes one real request and requires explicit authorization. The earlier one-time authorization has been used. Do not repeat the export without new permission.

The `adaptive_search` branch of `heirloom.route_evaluation` includes the total decisions, original and new matches, expansions, omissions, recovered candidates, correctly chosen outsiders, review requests, flagged mismatches, automatic matches, gains and losses. It sends zero route events. Credentials travel only in authentication headers. No stop IDs, route IDs, user votes, model weights or source files enter the payload. The local receipt is kept under the ignored `work/future-agi` directory. Under **Adaptive search → Compare wider lists and inspect the evaluation**, the app displays the stored trace ID only when the branch and report digest match. The offline scoring receipt alone never implies hosted acceptance. Keep trace IDs and request receipts local.

## Wave 15 handover trace

One separately authorized export of `heirloom.handover.ai_proxy` returned HTTP 200. A separate [Future AGI trace lookup](https://docs.futureagi.com/reference/rest/futureagi/tracer/tracer_trace_read) matched its ID, all 15 stage names and all 14 parent links. The measured local replay took 17.07 seconds including 13.73 seconds of SDK loading. This is a single instrumented run, not a latency benchmark. Future AGI Agent Learning Kit 0.3.8 scored 12 exam comparisons and 18 diagnostic comparisons locally. Observe stored the timing tree and counts. No claim of hosted grading, dashboard visibility or organizer credit.

The replay requires the two original private AI proxy commitments, the source Amazon inputs and the local SDK. From this directory run

```sh
python -I -S -B tools/trace_handover.py --sdk ../../work/fi-local --private ../../work/codex-cleanup/hw14-expert/evidence
python -I -S -B tools/verify_handover.py
```

The first command stays offline. The second reads only the accepted trace in the configured project. The one authorized `--send-once` has been consumed. Preserve the private attempt and acceptance files in work/future-agi. No automatic retries, even on ambiguous responses. The payload includes aggregate study counts, names of fixed stages and timings. Predictions, route details, study answers, and credentials are excluded from the trace body. See [experiment limitations](EXPERT.md).

### Rehearsal evidence

Save the readback JSON privately. Use a new destination for the local report. The report combines that verification result with the original local counts and timings. The API check validates the ID, names and hierarchy. It does not compare the stored attribute values. Keep screenshots labeled as local reports.

```sh
python -I -S -B tools/verify_handover.py > ../../work/verified.json
python -I -S -B tools/handover_report.py ../Handover-evidence.html --verified ../../work/verified.json
```

Use UTF-8 for the file redirection. With Playwright Core and Chrome installed, set SHOTS to an existing private folder. Run `node tools/capture_report.mjs` to test the local report and save both views. With the local server running, `node tools/pitch_capture.mjs` captures the proxy study. The scripts use local files and localhost. The optional CHROME_PATH setting overrides the Chrome location.
