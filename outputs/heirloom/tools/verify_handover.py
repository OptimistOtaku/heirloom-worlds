"""Read only the approved handover trace. Do not print IDs, payloads or credentials."""
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from tools.trace_handover import RECEIPTS, observe, handover_trace


def verify(result, trace_id):
    saved = json.loads(handover_trace.STUDY.read_text(encoding='utf8').removeprefix('export default '))
    expected = {name: parent for name, parent, _ in handover_trace.phases(saved)}
    trace = result['trace']
    if trace['id'].replace('-', '').lower() != trace_id or trace['name'] != handover_trace.NAME:
        raise ValueError('Trace mismatch')
    found = {}

    def visit(rows, parent=None):
        for row in rows:
            name = row['observation_span']['name']
            if name in found or name not in expected or parent != expected[name]:
                raise ValueError('Unexpected span')
            found[name] = parent
            visit(row.get('children') or [], name)

    visit(result['observation_spans'])
    if found != expected:
        raise ValueError('Incomplete trace')
    return dict(verified=True, spans=len(found), parent_links=len(found)-1)


def read():
    key, secret, _ = observe._settings()
    receipt = json.loads((RECEIPTS / 'handover-accepted.json').read_bytes())
    trace_id = receipt['trace_id']
    if not re.fullmatch('[a-f0-9]{32}', trace_id):
        raise ValueError('Invalid receipt')
    conn = observe.HTTPSConnection('api.futureagi.com', timeout=15)
    try:
        conn.request('GET', '/tracer/trace/'+trace_id+'/',
                     headers={'X-Api-Key': key, 'X-Secret-Key': secret})
        response = conn.getresponse()
        if response.status != 200:
            raise ValueError('Read failed')
        return verify(json.loads(response.read(2_000_000))['result'], trace_id)
    finally:
        conn.close()


if __name__ == '__main__':
    try:
        print(json.dumps(read()))
    except Exception as exc:
        print(json.dumps(dict(verified=False, error=type(exc).__name__)))
        sys.exit(1)
