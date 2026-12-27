# Share an offline Amazon route evaluation with Future AGI Observe

Heirloom Worlds runs locally by default. To share a run, set these environment variables in the process that starts the app, then restart it.

| Variable | Value |
| --- | --- |
| `HEIRLOOM_FUTURE_AGI` | `1` |
| `FI_API_KEY` | API key from Future AGI Keys |
| `FI_SECRET_KEY` | Matching secret from the same workspace |
| `FI_PROJECT_NAME` | A non-sensitive project name such as `heirloom-demo` |

Use printable ASCII values without spaces. Keep the keys in the server environment. Choose the run to share and explicitly request its export. Each request sends one trace with a fresh random ID. Open the named project in Observe and look for `heirloom.route_evaluation`. Future AGI can create the project on first use. To disable sharing, unset `HEIRLOOM_FUTURE_AGI` and restart. [Future AGI setup and project routing](https://docs.futureagi.com/docs/integrations/opentelemetry)

The span records the branch, decision count, match count and zone penalty in seconds. Each route event contains only decision and match counts. Route and sequence identifiers, addresses, coordinates and source records stay local. A match measures agreement with the recorded sequence. These offline metrics cannot establish delivery success. Span timestamps measure export preparation.

The Python standard library sends OTLP JSON over HTTPS to `https://api.futureagi.com/tracer/v1/traces`. The client refuses redirects and makes one attempt. If delivery is uncertain, check Observe before sending again to avoid duplicates. [OTLP JSON encoding](https://opentelemetry.io/docs/specs/otlp/#json-protobuf-encoding)

Run `python -B -m unittest discover -s tests -p test_observe.py -v` from the app directory for offline checks. Tests use a mock HTTPS client and synthetic credentials. Live ingestion remains unverified.
