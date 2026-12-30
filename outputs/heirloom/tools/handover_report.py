"""Write a local, self-contained view of approved handover evidence. No cloud calls."""
from argparse import ArgumentParser
from html import escape
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from tools.trace_handover import RECEIPTS, handover_trace

PAGE = """<!doctype html><html lang="en"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Heirloom Worlds | Handover evidence</title>
<style>
*{box-sizing:border-box}body{margin:0;background:#fbf9f1;color:#153e37;font:17px/1.4 Arial,sans-serif}
header{background:#063f36;color:#fcfbf3;padding:20px 6%;display:flex;align-items:center;gap:22px;flex-wrap:wrap}
strong{font-family:Georgia;font-size:26px}a{color:#d4f9b5}header a:first-of-type{margin-left:auto}
main{max-width:1160px;margin:0 auto;padding:0 4%}section{padding:32px 3.5% 54px}
h1,h2{font:normal 44px/1.1 Georgia;margin:8px 0 15px;letter-spacing:-1px}
small,footer{color:#4a635d;font-size:15px}p{max-width:75ch}
table{width:100%;border-collapse:collapse;margin:26px 0 18px}th,td{text-align:left;padding:9px 8px;border-bottom:1px solid #d6dcd1}
th{font-size:14px;color:#557166}td:last-child,th:last-child{text-align:right;font-variant-numeric:tabular-nums}
tr.root{background:#e3f1df}tr.child td:first-child{padding-left:28px}tr.detail td:first-child{padding-left:52px}
td:first-child{font-weight:600}td:nth-child(2){color:#3a6259}td:last-child{white-space:nowrap}
#eval{border-top:2px solid #164941}.result{color:#a33b0b;font:bold 34px/1.2 Arial;margin:32px 0 16px}
footer{padding:22px 0;border-top:1px solid #c0d3c8}footer a{color:#075d52}
@media(max-width:710px){body{font-size:14px}h1,h2{font-size:31px}td,th{padding:8px 3px;overflow-wrap:anywhere}
tr.child td:first-child{padding-left:7px}tr.detail td:first-child{padding-left:13px}header a:first-of-type{margin-left:0}table{table-layout:fixed}th:last-child{width:21%}td:last-child{white-space:normal}}
@media print{header{display:none}#eval{break-before:page}body{font-size:13px}td{padding:5px}section{padding:0}}
</style><header><strong>Heirloom Worlds</strong> Handover evidence
<a href="#trace">Trace</a><a href="#eval">Evaluations</a></header><main>
<section id="trace"><small>Future AGI Observe · Local report from one verified trace</small>
<h1>What happened during the handover?</h1>
<p>We retrieved all 15 stages and verified 14 parent links. These times and counts come from the local export. A parent’s time includes its children.</p>
<table><thead><tr><th>Stage</th><th>Recorded counts</th><th>Duration</th></tr></thead><tbody>{ROWS}</tbody></table>
<small>The cloud accepted the aggregate trace. Agent Learning Kit 0.3.8 scored the choices locally.</small></section>
<section id="eval"><small>Future AGI Agent Learning Kit · Equals · 30 local comparisons</small>
<h2>Should the new planner inherit this rule?</h2>
<p>After eight teaching decisions, we compared the new planner with an AI teacher on six more choices. In two cases the new planner used the original planner’s answer.</p>
<table><thead><tr><th>Test</th><th>Planner</th><th>Matches</th></tr></thead><tbody>{SCORES}</tbody></table>
<p class="result">Estimated driving rose by {DELTA}%</p>
<p>All six simulated routes got longer. We added a travel check after seeing the failure. On the rerun, the check blocked the rule. Removing it restored the six original choices.</p>
<p>The teacher later described a preference for seconds per parcel. We coded that rule and tested six more cases chosen because the rules disagreed. This small AI study leaves human transfer untested.</p>
<small>We report the 30 checks separately from the earlier 5,180,852 offline comparisons and the 48 new Arena verdicts.</small></section>
<footer>Adapted for noncommercial research from the <a href="https://registry.opendata.aws/amazon-last-mile-challenges/">Amazon Last Mile Routing Research Challenge Dataset</a>. © Amazon.com, Inc. or its affiliates. All Rights Reserved. <a href="https://creativecommons.org/licenses/by-nc/4.0/">CC BY-NC 4.0</a></footer></main></html>"""


def render(study, spans):
    rows, scores, depth = [], [], {None: -1}
    for span, (name, parent, counts) in zip(spans, handover_trace.phases(study), strict=True):
        if (name, parent, counts) != (span['name'], span['parent'], span['counts']):
            raise ValueError('Unexpected trace')
        depth[name] = depth[parent] + 1
        css = ['root', 'child', 'detail'][depth[name]]
        ns = span['duration_ns']
        if type(ns) is not int or ns < 0 or ns != span['end_ns'] - span['start_ns']:
            raise ValueError('Invalid duration')
        elapsed = f'{ns/1e9:.2f} s' if ns >= 1e9 else (f'{ns/1e6:.2f} ms' if ns >= 1e6 else f'{ns/1e3:.1f} µs')
        single = dict(eligible_rules='eligible rule', blocked_rules='blocked rule',
                      base_matches='base match', shortcut_matches='shortcut match')
        label = ' · '.join(f'{v} {single[k] if v == 1 and k in single else k.replace("_"," ")}'
                           for k, v in counts.items())
        if not label:
            label = 'SDK startup' if name == 'alk.load_offline' else 'Second commitment verified'
        rows.append(f'<tr class="{css}"><td>{escape(name)}</td><td>{escape(label)}</td><td>{elapsed}</td></tr>')
    for panel, test, entries in [
        ('exam', 'First exam', [('base','Original'),('learned','Successor')]),
        ('contrast','New disagreements',[('base','Original'),('shortcut','Learned shortcut'),('assisted','Explained rule')])
    ]:
        for k, name in entries:
            scores.append(f'<tr><td>{test}</td><td>{name}</td><td>{int(study[panel][k])} / 6</td></tr>')
    trips = study['forecasts']
    delta = 100 * sum(t['delta'] for t in trips)/sum(t['before'] for t in trips)
    return PAGE.replace('{ROWS}', ''.join(rows)).replace('{SCORES}', ''.join(scores)).replace('{DELTA}', f'{delta:.1f}')


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('output', type=Path)
    parser.add_argument('--verified', type=Path, required=True, help='Successful verify_handover.py JSON')
    args = parser.parse_args()
    accepted = json.loads((RECEIPTS/'handover-accepted.json').read_bytes())
    sent = json.loads((RECEIPTS/'handover-attempt.json').read_bytes())
    if (accepted['trace_id'] != sent['trace_id'] or accepted['http_status'] != 200
            or json.loads(args.verified.read_bytes()) != dict(verified=True, spans=15, parent_links=14)):
        raise ValueError('Missing verified receipt')
    study = json.loads(handover_trace.STUDY.read_text(encoding='utf8').removeprefix('export default '))
    if (study['source'], study['comparisons'], study['veto'], study['exam']['restored'],
        len(study['forecasts']), sum(t['delta'] > 0 for t in study['forecasts'])) != (
            'AI proxy', 30, 'travel', 6, 6, 6):
        raise ValueError('Narrative requires the original proxy study')
    html = render(study, sent['spans'])
    with args.output.open('x', encoding='utf8') as out:
        out.write(html)
