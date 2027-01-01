"""Create one offline results view from the verified launch receipts."""
from pathlib import Path
import json
import sys

BASE = Path(__file__).resolve().parents[1] / 'data'


def report():
    data = {n: json.loads((BASE / ('launch_'+n+'.json')).read_bytes())
            for n in ('receipt','coverage','gpu_receipt','guard_receipt','four_receipt')}
    if data['receipt']['sha256'] != '983cfa3644e85aad9fda21fa11b0f2c8d6305239347877cf340d845d0c3cb7f1':
        raise ValueError('New evaluation needs a narrative review')
    if data['gpu_receipt']['digest'] != data['guard_receipt']['digest']:
        raise ValueError('GPU results differ')
    return HTML.replace('__INPUT__',json.dumps(data,separators=(',',':')).replace('<',r'\u003c'))


HTML = """<!doctype html><html lang="en"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Heirloom Worlds · Dispatch evidence</title>
<style>
*{box-sizing:border-box}body{margin:0;background:#faf9f3;color:#123f38;font:17px/1.45 system-ui,sans-serif}
header{background:#073f36;color:#fbf9f1;padding:24px 6%;display:flex;justify-content:space-between;align-items:center;gap:10px;flex-wrap:wrap}
header b{font:600 26px Georgia}header span,small{font-size:13px;letter-spacing:.1em;text-transform:uppercase}
main{max-width:1190px;padding:36px 5%;margin:auto}h1,h2{font:normal clamp(31px,4vw,53px)/1.09 Georgia;margin:5px 0 17px;letter-spacing:-1px}
h2{font-size:32px;margin-top:15px}p{max-width:79ch;margin:10px 0 20px}section{border-top:1px solid #b1c5bb;margin-top:30px;padding-top:18px}
nav,.switch,.figures{display:flex;flex-wrap:wrap;gap:8px}button{background:transparent;color:#17443a;font-weight:650;border:1px solid #99b5a8;border-radius:8px;padding:10px 17px;cursor:pointer;font-size:16px}
button[aria-pressed=true]{background:#0a5c49;color:white;border-color:#0a5c49}button:focus-visible{outline:3px solid #ce7931}
.figures{gap:20px;margin:19px 0}.figures div{flex:1;min-width:174px}strong{display:block;font:600 clamp(35px,4vw,55px) Georgia;color:#076b50;font-variant-numeric:tabular-nums}
#overall{color:#133e38}.bar{display:flex;overflow:hidden;height:24px;border-radius:5px;background:#d9ded7}
#hit{background:#08765a}#miss{background:#c75420}#review{background:#cfd7cc}
.legend{display:flex;flex-wrap:wrap;gap:12px 30px;margin:14px 0 20px;font-size:15px}.legend span:first-child{color:#076b50}.legend span:nth-child(2){color:#a53f12}
.explain{color:#47665e;font-size:15px}table{width:100%;border-collapse:collapse;margin:16px 0 18px;font-variant-numeric:tabular-nums}th,td{text-align:right;border-bottom:1px solid #c7d0c6;padding:10px 7px}tr>*:first-child{text-align:left}th{font-size:14px;color:#47665e}footer{padding-top:16px;border-top:1px solid #b1c5bb;color:#45625a;font-size:14px}a{color:#07604c}
.scroll{overflow:auto}#autoLine{font-weight:600}
@media(max-width:620px){main{padding:23px 5%}header{padding:16px 5%}body{font-size:16px}.figures{display:grid;grid-template-columns:1fr 1fr}.figures div{min-width:0}.figures div:last-child{grid-column:span 2}button{padding:9px 11px;font-size:14px}table{font-size:14px}td,th{padding:8px 4px}h2{font-size:26px}}
</style>
<header><b>Heirloom Worlds</b><span>Dispatch research · Wave 17</span></header>
<main><h1>Which decisions can the planner handle?</h1>
<p>Compare the proposed next stop with the recorded one. A stricter rule sends more decisions to a person. A referral never counts as a correct answer.</p>
<nav id="slice" aria-label="Route dates"><button data-v="all">All 3,052 routes</button><button data-v="later">1,492 later routes</button><button data-v="earlier_or_same">Earlier routes</button></nav>
<section><small>Estimated error risk limit</small>
<div class="switch" id="risk" style="margin-top:10px"><button data-v="0.09">9%</button><button data-v="0.20">20%</button><button data-v="0.30">30%</button><button data-v="0.40">40%</button><button data-v="full">Answer all</button></div>
<div aria-live="polite"><div class="figures"><div><strong id="accuracy"></strong>Accepted choices matched</div><div><strong id="coverage"></strong>Work accepted</div><div><strong id="overall"></strong>Match rate if forced to answer all</div></div>
<div class="bar"><div id="hit"></div><div id="miss"></div><div id="review"></div></div>
<div class="legend"><span id="good"></span><span id="bad"></span><span id="referred"></span></div>
<div id="autoLine"></div><p class="explain" id="notes"></p></div>
<p class="explain">The model sees the recorded history up to each choice. The later group is dated after 26 August 2018. All routes were available in prior development. The 30% limit was preselected for the broader test. Automatic acceptance also requires the pair, Dream and search policies to agree.</p></section>
<section><h2>Where the next-stop model falls short</h2>
<p id="ceiling"></p><p class="explain">Having the right stop on a list is only an upper bound. Choosing it is the harder task. A four-way classifier trained on 212,470 eligible training decisions scored below the combined system.</p></section>
<section><h2>What did the 8B models decide?</h2>
<p>Two fresh, 4-bit models ran on a Colab Tesla T4. Each chose among three tools for ten states, with six possible menu orders. The local simulator reused those choices on Amazon manifests. The models did not choose each street or stop.</p>
<div id="mode" class="switch"><button data-v="raw">Model alone</button><button data-v="guarded">With scope check</button></div>
<div class="scroll"><table><thead><tr><th>System</th><th>Tool tests</th><th>Finished</th><th>Referred</th><th>Failed</th></tr></thead><tbody id="results"></tbody></table></div>
<p id="diagnosis"></p><p class="explain">The tool tests always cover the same 60 prompts per model. The route columns follow the selected dates. The software check was added after the first run and blocks the optimizer outside two to five stops. An explicit rule achieved the same route outcomes. Passing the protocol does not prove human imitation.</p></section>
<section><h2>How much driving changed</h2><p id="drive"></p><p class="explain">This comparison uses the full set of unrestricted simulations. The route up to the last five stops stays the same. We exclude the return to the depot, waiting and service time. These are estimates, not measured savings.</p></section>
<footer>Future AGI Agent Learning Kit 0.3.8 · Local Equals checks. No hosted export.<br>Adapted from the <a href="https://registry.opendata.aws/amazon-last-mile-challenges/">2021 Amazon Last Mile Routing Research Challenge Dataset</a>. © Amazon.com, Inc. or its affiliates. All Rights Reserved. <a href="https://creativecommons.org/licenses/by-nc/4.0/">CC BY-NC 4.0</a>. Noncommercial research.</footer></main>
<script>
const data=__INPUT__
const $=id=>document.getElementById(id),fmt=n=>n.toLocaleString('en-US'),pct=(n,d)=>(100*n/d).toFixed(2)+'%'
let opt={slice:'all',risk:'0.30',mode:'raw'}
for(const id of Object.keys(opt))$(id).onclick=e=>{if(e.target.dataset.v){opt[id]=e.target.dataset.v;paint()}}
function paint(){
 for(const k in opt)for(const b of $(k).children)b.setAttribute('aria-pressed',String(b.dataset.v===opt[k]))
 const s=opt.slice,d=data.coverage[s],n=d.n,a=opt.risk==='full'?n:d[opt.risk+'_accepted'],c=opt.risk==='full'?d.correct:d[opt.risk+'_correct']
 $('accuracy').textContent=pct(c,a);$('coverage').textContent=pct(a,n);$('overall').textContent=pct(d.correct,n)
 $('hit').style.width=pct(c,n);$('miss').style.width=pct(a-c,n);$('review').style.width=pct(n-a,n)
 $('good').textContent=fmt(c)+' correct';$('bad').textContent=fmt(a-c)+' different';$('referred').textContent=fmt(n-a)+' sent for review'
 $('autoLine').textContent=fmt(c)+' matches on '+fmt(a)+' accepted decisions out of '+fmt(n)+'.'
 const forced=d['0.09_forced']
 $('notes').textContent='Excluding the '+fmt(forced)+' last stops with no alternative, agreement on accepted decisions was '+pct(c-forced,a-forced)+'.'
 const full=data.four_receipt.all,late=data.four_receipt.later,wide=s==='all'?full:s==='later'?late:{top4:full.top4-late.top4,correct:full.correct-late.correct}
 $('ceiling').textContent='The original two finalists included the recorded stop '+pct(d.top2,n)+' of the time. Four candidates raised that ceiling to '+pct(wide.top4,n)+'. The trained four-way model matched '+pct(wide.correct,n)+' of decisions.'
 let list=''
 for(const [k,name] of [['llama','Llama 3.1 8B'],['qwen','Qwen3 8B'],['explicit_rule','Rule only']]){
  if(k==='explicit_rule'&&opt.mode==='raw')continue
  const r=opt.mode==='raw'?data.gpu_receipt.models[k].after:data.guard_receipt.results[k]
  const cell=v=>s==='earlier_or_same'?(r.all[v]||0)-(r.later[v]||0):r[s][v]||0
  list+='<tr><td>'+name+'</td><td>'+(r.states??r.state_correct)+'/60</td><td>'+fmt(cell('completed'))+'</td><td>'+fmt(cell('reviewed'))+'</td><td>'+fmt(cell('failed'))+'</td></tr>'
 }
 $('results').innerHTML=list
 $('diagnosis').textContent=opt.mode==='raw'?'A wrong action stops the run. Qwen sometimes requested optimization with one stop left. Llama also invoked it too early.':'Llama still misses three abstract deadline cases. Those cases did not arise on these paths because a deadline at five stops caused an immediate referral.'
 const o=data.guard_receipt.outcomes,delta=o.nearest_ticks-o.optimal_ticks
 $('drive').textContent='On '+fmt(o.unrestricted)+' completed routes, exact search cut the final five stops’ estimated driving time by '+pct(delta,o.nearest_ticks)+' versus nearest first. Across those complete routes the reduction was '+pct(delta,o.fixed_prefix_ticks+o.nearest_ticks)+'.'
}
paint()
</script></html>"""


if __name__=='__main__':
    with Path(sys.argv[1]).open('x',encoding='utf8') as dest:
        dest.write(report())
