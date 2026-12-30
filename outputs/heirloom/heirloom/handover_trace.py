"""Offline Wave 14 replay. Only a verified timing tree crosses the process boundary."""
from contextlib import contextmanager, redirect_stdout
from hashlib import sha256
from io import StringIO
import json
from pathlib import Path
import sys
import time


ROOT = Path(__file__).resolve().parents[1]
STUDY = ROOT / 'web' / 'expert-study.js'
NAME = 'heirloom.handover.ai_proxy'


def replay(sdk, folder):
    from tools.audit_expert import audit, offline_metric

    intervals = []
    stack = []
    start = time.time_ns()
    origin = time.perf_counter_ns()

    @contextmanager
    def measure(name):
        row = [name, stack[-1] if stack else None, time.perf_counter_ns() - origin]
        intervals.append(row)
        stack.append(name)
        yield
        stack.pop()
        row.append(time.perf_counter_ns() - origin)

    with measure(NAME):
        with measure('alk.load_offline'):
            metric = offline_metric(sdk)
        report = audit(folder, metric, span=measure)
        with measure('verify.receipt'):
            saved = STUDY.read_text(encoding='utf8')
            if saved != 'export default ' + json.dumps(report, indent=2, allow_nan=False) + '\n':
                raise ValueError('Study mismatch')
    return [start, intervals, sha256(saved.encode()).hexdigest()]


def phases(report):
    """Fixed span and aggregate allowlist for this frozen two-panel experiment."""
    exam, contrast = report['exam'], report['contrast']
    shifts = report['forecasts']
    cases = len(shifts)  # one disagreement per forecast route
    before = 'before.exam'
    after = 'after.travel_veto'
    diagnostic = 'diagnostic.assisted_rule'
    return [
        (NAME, None, dict(comparisons=report['comparisons'], seals=len(report['seals']))),
        ('alk.load_offline', NAME, {}),
        (before, NAME, dict(eligible_rules=int(exam['eligible']))),
        ('verify.first_seal', before, dict(cases=exam['answered'])),
        ('successor.fresh_process', before, dict(predictions=exam['total'], fallbacks=report['deferred'],
                                                masked_abstentions=exam['refused'])),
        ('alk.equals.exam', before, dict(comparisons=2*exam['answered'], cases=exam['answered'],
                                         base_matches=exam['base'], successor_matches=exam['learned'])),
        (after, NAME, dict(paired_shifts=cases)),
        ('simulate.shifts', after, dict(paired_shifts=cases, worse=sum(t['delta'] > 0 for t in shifts))),
        ('verify.refusal', after, dict(blocked_rules=int(report['veto'] == 'travel'))),
        ('verify.revocation', after, dict(restored=exam['restored'])),
        (diagnostic, NAME, dict(cases=cases)),
        ('verify.second_seal', diagnostic, {}),
        ('rebuild.disagreements', diagnostic, dict(disagreements=cases)),
        ('alk.equals.contrast', diagnostic, dict(comparisons=3*cases, cases=cases,
                                                base_matches=contrast['base'],
                                                shortcut_matches=contrast['shortcut'],
                                                assisted_matches=contrast['assisted'])),
        ('verify.receipt', NAME, dict(comparisons=report['comparisons'])),
    ]


def verified_trace(worker_result):
    """Reconstruct counts from the exact local receipt verified in the worker."""
    start, intervals, digest = worker_result
    saved = STUDY.read_text(encoding='utf8')
    if (digest != sha256(saved.encode()).hexdigest() or type(start) is not int
            or not 0 < start < 2**63 - 180_000_000_000):
        raise ValueError('Invalid study or time')
    report = json.loads(saved.removeprefix('export default '))
    spans, bounds, previous = [], {}, {}
    for (name, parent, counts), row in zip(phases(report), intervals, strict=True):
        observed, ancestor, begin, end = row
        lo, hi = bounds.get(parent, (0, 180_000_000_000))
        if (observed != name or ancestor != parent or type(begin) is not int or type(end) is not int
                or not previous.get(parent, lo) <= begin <= end <= hi
                or any(type(x) is not int or not 0 <= x <= 30 for x in counts.values())):
            raise ValueError('Invalid span')
        bounds[name] = (begin, end)
        previous[parent] = end
        spans.append(dict(name=name, parent=parent, start_ns=start+begin, end_ns=start+end,
                          duration_ns=end-begin, counts=counts))
    return spans


if __name__ == '__main__':
    sys.path.insert(0, str(ROOT))
    try:
        with redirect_stdout(StringIO()):
            result = replay(Path(sys.argv[1]), Path(sys.argv[2]))
        print(json.dumps(result))
    except Exception:
        sys.exit(1)
