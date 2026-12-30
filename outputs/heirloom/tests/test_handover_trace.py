"""Cloud boundary checks with mock HTTPS, fake credentials and synthetic clocks."""
from contextlib import redirect_stderr, redirect_stdout
from hashlib import sha256
from io import StringIO
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from heirloom import handover_trace as trace, observe
from tools import trace_handover as cli


def fixture():
    saved = trace.STUDY.read_text(encoding='utf8')
    report = json.loads(saved.removeprefix('export default '))
    intervals, stack = [], []
    for name, parent, _ in trace.phases(report):
        while stack and stack[-1][0] != parent:
            stack.pop().append(len(intervals)*10)
        row = [name, parent, len(intervals)*10]
        stack.append(row)
        intervals.append(row)
    for row in stack:
        row.append(len(intervals)*10)
    return [1_000_000_000, intervals, sha256(saved.encode()).hexdigest()]


class HandoverTraceTests(unittest.TestCase):
    def setUp(self):
        self.result = fixture()
        self.args = ['--sdk', 'private-sdk', '--private', 'private-input']
        self.settings = self.enterContext(patch.object(observe, '_settings',
                                                      return_value=('api-test', 'key-test', 'unit')))
        self.https = self.enterContext(patch.object(observe, 'HTTPSConnection'))
        self.conn = self.https.return_value
        self.response = self.conn.getresponse.return_value
        self.response.status = 200
        self.response.read.return_value = b'{}'
        self.folder = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.enterContext(patch.object(cli, 'RECEIPTS', self.folder))

    def test_default_offline_isolated_worker_and_no_private_output(self):
        out = StringIO()
        with patch.object(cli.subprocess, 'run') as worker, redirect_stdout(out):
            worker.return_value.stdout = json.dumps(self.result)
            self.assertEqual(cli.main(self.args), 0)
        self.assertEqual(worker.call_args.args[0][1:4], ['-I', '-S', '-B'])
        self.assertNotIn('FI_API_KEY', worker.call_args.kwargs['env'])
        self.assertTrue(worker.call_args.kwargs['capture_output'])
        self.settings.assert_not_called()
        self.https.assert_not_called()
        data = json.loads(out.getvalue())
        self.assertEqual(data['delivery'], 'offline')
        by_name = {s['name']: s['counts'] for s in data['spans']}
        self.assertEqual(by_name[trace.NAME], {'comparisons': 30, 'seals': 2})
        self.assertEqual(by_name['alk.equals.exam']['comparisons'], 12)
        self.assertEqual(by_name['alk.equals.contrast']['comparisons'], 18)
        self.assertEqual(by_name['simulate.shifts']['worse'], 6)
        self.assertEqual(by_name['verify.refusal']['blocked_rules'], 1)
        self.assertEqual(by_name['verify.revocation']['restored'], 6)
        self.assertNotRegex(out.getvalue(), r'private|trace_id|traceId|spanId|[a-f0-9]{64}')
        self.assertFalse(list(self.folder.iterdir()))

    def test_rejects_stale_or_corrupt_worker_response_before_settings(self):
        for change in (lambda x: x.pop(), lambda x: x.__setitem__(2, 'private-input'),
                       lambda x: x[1].pop(), lambda x: x[1][0].__setitem__(0, 'private-input'),
                       lambda x: x[1][4].__setitem__(1, trace.NAME),
                       lambda x: x[1][1].__setitem__(2, True),
                       lambda x: x[1][1].__setitem__(3, 10000),
                       lambda x: x[1][3].__setitem__(3, 50)):
            result = fixture()
            change(result)
            with self.assertRaises(ValueError):
                cli.send_once(result)
        self.settings.assert_not_called()
        self.https.assert_not_called()

    def test_errors_redacted_and_abbreviated_send_rejected(self):
        buf = StringIO()
        with redirect_stdout(buf), redirect_stderr(buf), patch.object(cli, 'run', side_effect=OSError('private')):
            self.assertEqual(cli.main(self.args + ['--send-once']), 1)
            with self.assertRaises(SystemExit):
                cli.main(self.args + ['--send', 'private'])
        self.assertNotIn('private', buf.getvalue())
        self.settings.assert_not_called()
        self.https.assert_not_called()

    def test_nested_otlp_one_request_and_private_receipt(self):
        out = StringIO()
        with patch.object(cli, 'run', return_value=self.result), redirect_stdout(out):
            self.assertEqual(cli.main(self.args + ['--send-once']), 0)
        self.assertEqual(json.loads(out.getvalue())['delivery'], 'accepted')
        self.assertEqual(cli.send_once(self.result), 'already_attempted')
        self.https.assert_called_once_with('api.futureagi.com', timeout=10)
        self.conn.request.assert_called_once()
        method, path, body, headers = self.conn.request.call_args.args
        self.assertEqual((method, path), ('POST', '/tracer/v1/traces'))
        self.assertEqual(headers['X-Api-Key'], 'api-test')
        self.assertEqual(headers['X-Secret-Key'], 'key-test')
        self.assertNotRegex(body.decode(), r'private|key-test|api-test|forecast[s"]|route|[a-f0-9]{64}')
        rows = json.loads(body)['resourceSpans'][0]['scopeSpans'][0]['spans']
        receipt = json.loads((self.folder / 'handover-accepted.json').read_text())
        self.assertEqual({r['traceId'] for r in rows}, {receipt['trace_id']})
        self.assertNotIn(receipt['trace_id'], out.getvalue())
        ids = {r['name']: r['spanId'] for r in rows}
        self.assertEqual(len(set(ids.values())), len(rows))
        for span, row in zip(trace.verified_trace(self.result), rows, strict=True):
            self.assertEqual(row.get('parentSpanId'), ids.get(span['parent']))
            self.assertEqual(row['startTimeUnixNano'], str(span['start_ns']))
            self.assertEqual(row['endTimeUnixNano'], str(span['end_ns']))
            self.assertEqual({a['key']: a['value']['intValue'] for a in row['attributes'][1:]},
                             {'heirloom.'+k: str(v) for k, v in span['counts'].items()})

    def test_disabled_or_key_as_project_reserves_nothing(self):
        for value in (None, ('api-test', 'key-test', 'project-key-test')):
            self.settings.return_value = value
            self.assertEqual(cli.send_once(self.result), 'disabled')
        self.https.assert_not_called()
        self.assertFalse(list(self.folder.iterdir()))

    def test_failure_consumes_attempt_without_receipt_or_retry(self):
        for i, (status, reply, exc) in enumerate([
                (307, b'{}', None), (200, b'private', None),
                (200, b'{"partialSuccess":{"rejectedSpans":"1"}}', None),
                (200, b'', TimeoutError('private'))]):
            with patch.object(cli, 'RECEIPTS', self.folder / str(i)):
                self.response.status = status
                self.response.read.return_value = reply
                self.conn.getresponse.side_effect = exc
                self.assertEqual(cli.send_once(self.result), 'unconfirmed')
                self.assertEqual(cli.send_once(self.result), 'already_attempted')
                self.assertFalse((cli.RECEIPTS / 'handover-accepted.json').exists())
                self.assertEqual(self.conn.request.call_count, i+1)
                self.assertEqual(self.conn.close.call_count, i+1)
