"""Replay the AI proxy audit locally. Only an explicitly authorized --send-once can export."""
from argparse import ArgumentParser
import json
import os
from pathlib import Path
import secrets
import subprocess
import sys


PROJECT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT))
from heirloom import handover_trace, observe

RECEIPTS = PROJECT.parents[1] / 'work' / 'future-agi'


def run(sdk, folder):
    # Keep offline_metric's permanent socket ban and SDK imports in an isolated interpreter.
    env = {k: os.environ[k] for k in ('SystemRoot', 'LOCALAPPDATA', 'APPDATA', 'USERPROFILE', 'HOME', 'PATH')
           if k in os.environ}
    child = subprocess.run([sys.executable, '-I', '-S', '-B', handover_trace.__file__,
                            str(sdk), str(folder)], stdin=subprocess.DEVNULL, capture_output=True,
                           env=env, check=True, timeout=180)
    return json.loads(child.stdout)


def _payload(spans, project, trace_id):
    attr = observe._attribute
    ids = {}
    rows = []
    for span in spans:
        name = span['name']
        ids[name] = secrets.token_hex(8)
        attributes = [attr('fi.span.kind', 'chain')]
        attributes.extend(attr('heirloom.' + key, value) for key, value in span['counts'].items())
        row = dict(traceId=trace_id, spanId=ids[name], name=name, kind=1,
                   startTimeUnixNano=str(span['start_ns']), endTimeUnixNano=str(span['end_ns']),
                   attributes=attributes)
        if span['parent']:
            row['parentSpanId'] = ids[span['parent']]
        rows.append(row)
    resource = dict(attributes=[attr('service.name', 'heirloom-worlds'),
                                attr('project_name', project), attr('project_type', 'observe')])
    scope = dict(scope=dict(name='heirloom'), spans=rows)
    return json.dumps(dict(resourceSpans=[dict(resource=resource, scopeSpans=[scope])])).encode()


def reserve(file, data):
    with file.open('x', encoding='utf8') as stream:
        json.dump(data, stream, indent=2)
        stream.write('\n')


def send_once(worker_result):
    spans = handover_trace.verified_trace(worker_result)
    settings = observe._settings()
    if not settings:
        return 'disabled'
    api, secret, project = settings
    if api in project or secret in project:
        return 'disabled'
    trace_id = secrets.token_hex(16)
    body = _payload(spans, project, trace_id)
    RECEIPTS.mkdir(parents=True, exist_ok=True)
    receipt = RECEIPTS / 'handover-accepted.json'
    if receipt.exists():
        return 'already_attempted'
    try:
        reserve(RECEIPTS / 'handover-attempt.json', dict(trace_id=trace_id, spans=spans))
    except FileExistsError:
        return 'already_attempted'

    # From reservation on, an interruption must never trigger an automatic resend.
    try:
        connection = observe.HTTPSConnection('api.futureagi.com', timeout=10)
        try:
            connection.request('POST', '/tracer/v1/traces', body, {
                'Content-Type': 'application/json', 'X-Api-Key': api, 'X-Secret-Key': secret})
            response = connection.getresponse()
            if response.status != 200:
                return 'unconfirmed'
            raw = response.read(4097)
            if len(raw) > 4096 or json.loads(raw or b'{}') not in ({}, {'partialSuccess': {}}):
                return 'unconfirmed'
        finally:
            connection.close()
    except Exception:
        return 'unconfirmed'
    try:
        reserve(receipt, dict(trace_id=trace_id, http_status=200, spans=len(spans)))
    except OSError:
        return 'accepted_receipt_failed'
    return 'accepted'


class SafeParser(ArgumentParser):
    def error(self, message):
        self.exit(2, 'Invalid arguments. See --help.\n')


def main(argv=None):
    cli = SafeParser(description=__doc__, allow_abbrev=False)
    cli.add_argument('--sdk', type=Path, required=True)
    cli.add_argument('--private', type=Path, required=True)
    cli.add_argument('--send-once', action='store_true', help='Reserve and send one aggregate trace')
    args = cli.parse_args(argv)
    try:
        worker_result = run(args.sdk, args.private)
        spans = handover_trace.verified_trace(worker_result)
    except Exception:
        print(json.dumps(dict(verified=False, delivery='not_attempted')))
        return 1
    delivery = 'offline'
    if args.send_once:
        try:
            delivery = send_once(worker_result)
        except Exception:
            delivery = 'unconfirmed'
    print(json.dumps(dict(verified=True, delivery=delivery, spans=spans), indent=2))
    return 0 if delivery in ('offline', 'accepted') else 1


if __name__ == '__main__':
    sys.exit(main())
