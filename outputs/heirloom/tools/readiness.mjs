/** From outputs/heirloom run node tools/readiness.mjs <browser screenshot folder>. */
import { chromium } from 'playwright-core'
import { existsSync, readFileSync } from 'node:fs'
import { join } from 'node:path'
import assert from 'node:assert/strict'

const read = name => JSON.parse(readFileSync('data/'+name+'.json','utf8').replace(/^\uFEFF/,''))
const receipt = name => read(name+'_receipt')
const number = n => n.toLocaleString('en-US')
const pct = (n,d=1) => (100*n/d).toFixed(2)+'%'
const a = read('benchmark_accuracy'), b = read('benchmark_routes'), t = read('full_report').totals
const fi = receipt('fi'), dream = receipt('dream'), search = receipt('search'), lesson = receipt('lesson')
const arena = receipt('arena'), trial = receipt('trial'), discovery = receipt('discovery')
const test = read('adapters/test'), guest = read('adapters/guest'), overlap = read('adapters/overlap')
assert.deepEqual([t.decisions,t.inherited,search.counts.proposal],[a.decisions,a.base,a.full])
assert.equal(test.version,overlap.test)
for(const k of ['baseline','inherited','zone_first','wave1'])assert.equal(fi.counts[k],t[k])
const runs = [
  ['Ranker and three baselines',4*fi.counts.decisions],['Two inherited skills',dream.comparisons],
  ['Search expansion',search.comparisons],['Correction and rollback',lesson.comparisons],
  ['Arena trio',arena.comparisons],['Agent trials and controls',trial.comparisons],
  ['Five Arena policies',test.grades],['Guest agent',guest.grades],
  ['Live dispatch',receipt('dispatch').comparisons],['Succession',receipt('succession').comparisons],
  ['Skill discovery',discovery.comparisons]
]
const total = runs.reduce((sum,x)=>sum+x[1],0)
assert.equal(total,5180852)
const img = 'data:image/png;base64,'+readFileSync(join(process.argv[2],'discovery-inherited-1280.png'),'base64')
const face = name => `@font-face{font-family:${name};src:url(data:font/woff2;base64,${readFileSync('web/assets/'+name+'.woff2','base64')})}`
const style = `${face('dm-sans')}${face('newsreader')}
@page{size:794px 1122px;margin:0}*{box-sizing:border-box}
body{margin:0;color:#102e2a;font:16px/1.42 dm-sans;background:#faf9f1;font-variant-numeric:tabular-nums}
section{width:794px;height:1122px;position:relative;padding:43px 51px 68px;break-after:page}
section:last-child{break-after:auto}
header,footer,.caption,.row{display:flex;justify-content:space-between;align-items:center;gap:14px}
header,footer{font-size:12px;border-color:#bfcfc5;letter-spacing:1.3px}
header{border-bottom:1px solid #bfcfc5;padding-bottom:12px;margin-bottom:30px}
header b{font:23px newsreader;letter-spacing:-1px}
footer{position:absolute;bottom:26px;left:51px;right:51px;border-top:1px solid #bfcfc5;padding-top:12px;font-size:11px}
h1,h2,h3,p{margin:0}h1,h2,.big{font-family:newsreader;font-weight:460;letter-spacing:-1.6px;line-height:1.03}
h1{font-size:52px;margin-bottom:11px}h2{font-size:29px;margin:25px 0 8px;letter-spacing:-.8px}
h3,.caption{font-size:12px;text-transform:uppercase;letter-spacing:1.2px;color:#096450;margin:22px 0 11px}
p{margin-bottom:10px}.lead{font-size:19px;line-height:1.36;color:#34564c}
img{width:100%;display:block;border:1px solid #bfcfc5;margin:19px 0 10px}
.small{font-size:14px;color:#486259}.box{background:#e0eee5;padding:17px 20px;margin:18px 0 13px}
.dark{background:#093f35;color:white}.dark strong{color:#bae7ba}
.big{font-size:53px;display:block;margin:6px 0 0}.pair{display:grid;grid-template-columns:1fr 1fr;gap:20px}
.bar{display:grid;grid-template-columns:183px 1fr 80px;gap:10px;align-items:center;margin:9px 0;font-size:15px}
.bar b{text-align:right}.rail{height:16px;background:#e0e7de}.fill{height:100%;background:#719487}
.fill.hot{background:#006449}.fill.alt{background:#bd5822}
.row{border-top:1px solid #ccd6ca;padding:9px 0;align-items:start;font-size:15px}
.row b:first-child{width:141px;flex-shrink:0}.row span{flex:1}.row i{font-style:normal;font-weight:700;color:#a2461d}
a{color:#086351}strong{color:#00563d}
.chip{padding:6px 12px;background:#d4e9db;color:#074c3a}
table{width:100%;border-collapse:collapse;font-size:15px}
td,th{text-align:right;border-bottom:1px solid #c9d4ca;padding:7px 0}td:first-child,th:first-child{text-align:left}
.cols{columns:2;column-gap:28px}.cols .row{break-inside:avoid;padding:5px 0;font-size:14px}
.cols .row b:last-child{min-width:70px;text-align:right}
section:not(#slide){line-height:1.32}
section:not(#slide) header{margin-bottom:23px}
main .row{padding:7px 0}main .cols .row{padding:4px 0}
main h1{font-size:48px}main h2{margin-top:19px}
main .box{margin:14px 0 11px;padding:14px 18px}
main .bar{margin:8px 0}main .lead{font-size:18px}
main .caption,main h3{margin:17px 0 9px}
main img{width:95%;margin:16px auto 10px}
#slide{width:1600px;height:900px;padding:68px 83px;background:#073e35;color:#fff}
#slide header{font-size:21px;padding-bottom:24px;color:#e7f3e9}#slide header b{font-size:42px}
#slide h1{font-size:204px;color:#c2f3b0;margin-top:60px;letter-spacing:-8px;line-height:.95}
#slide h2{font-size:68px;margin:0 0 50px}#slide p{font-size:29px;max-width:1350px}
#slide .line{display:flex;gap:4px;height:18px;margin-bottom:30px}
#slide footer{font-size:20px;left:83px;right:83px;bottom:48px;color:#dcf2da;letter-spacing:0}
`
const pages=[]
function page(title,content){
  const n=String(pages.length+1).padStart(2,'0')
  pages.push(`<section><header><b>Heirloom <i>Worlds</i></b><span>${title.toUpperCase()} &nbsp; / &nbsp; ${n}</span></header><main>${content}</main><footer><span>FUTURE AGI HACKS &nbsp; / &nbsp; 30 DEC 2026</span><span>AMAZON LAST MILE &nbsp; · &nbsp; RESEARCH PROTOTYPE</span></footer></section>`)
}
function rows(items){return items.map(([k,v])=>`<div class="row"><b>${k}</b><span>${v}</span></div>`).join('')}
const bars = (items,max,fmt) => items.map(([k,v,c=''])=>`<div class="bar"><span>${k}</span><div class="rail"><div class="fill ${c}" style="width:${100*v/max}%"></div></div><b>${fmt(v)}</b></div>`).join('')
const cap=(left,right)=>`<div class="caption"><b>${left}</b><span>${right}</span></div>`
page('Product review',`
<h1>Would you pass this rule<br>to the next dispatcher?</h1>
<p class="lead">Heirloom lets a dispatch lead watch two planners make different calls, test a proposed lesson and take it back before the next stop.</p>
<img src="${img}"><p class="small">Live browser test · DBO1, route 1383. Both agents start at NV. The original prefers AL. An inherited rule changes the successor’s first choice to CN. The city is an illustration.</p>
<h2>A working demo with a narrow scope</h2>
${rows([
['Ready today','16 real Amazon manifests, independent planning, intervention, side-by-side choices and revocation. Three difficulty levels in the evaluation Arena.'],
['Partial','The apprentice combines measurable cues and asks for a preference. A record can reveal a pattern. Only an operator can tell us whether it reflects their judgment.'],
['Still missing','A general importer for company documents and logs, an expert pilot, persistent cross-shift learning and evidence of actual business value.']
])}
<div class="box dark"><strong>Lead with the handover.</strong> A team can rehearse a change before granting another agent permission to use it. The most useful result today is a lesson we caught making decisions worse.</div>`)
page('Next-stop accuracy',`
<h1>Four out of five next stops.</h1>
<p class="lead">Given the recorded route so far, the full pipeline matched ${number(a.full)} of ${number(a.decisions)} choices across ${number(a.routes)} routes and ${a.stations} stations.</p>
${cap('Historical next-stop agreement','0–100% · higher is closer')}
${bars([['Nearest by travel',t.baseline],['Same zone first',t.zone_first],['Early rules',t.wave1],['Live base ranker',t.inherited],['Two Dream skills',dream.counts.inherited,'hot'],['Skills + wider search',a.full,'hot']],a.decisions,v=>pct(v,a.decisions))}
<div class="pair box dark"><div><span class="big">+${number(a.absoluteGains)}</span>matches over nearest travel</div><div><span class="big">${a.errorReduction.toFixed(1)}%</span>fewer mismatches than nearest</div></div>
<p><b>How stable is the gap?</b> The full pipeline beats nearest on 3,049 routes, ties on one and loses on two. The paired advantage is 13.06 percentage points (95% interval 12.92–13.21). Station scores range from 78.27% to 86.39%.</p>
<p class="small">5,000 bootstrap samples of entire routes. Agreement interval 80.08–80.36%. This reused evaluation set measures regression performance. It cannot establish performance at a new company.</p>
<h2>Where the remaining errors go</h2>
${rows([
['Ranker','144 LightGBM trees rank candidates. The recorded stop appears in the top three '+pct(t.top3,a.decisions)+' of the time. The two skills add 28,251 matches and lose 11,533.'],
['Search','Widening 52,233 shortlists recovers 8,213 of 9,895 excluded choices. Only 336 become new hits, with 189 losses. Net gain is 147.'],
['Review','The queue flags 21,898 calls (5.09%). Of these, 15,894 disagree with the record. It catches just 18.68% of all 85,099 mismatches.'],
['Unflagged','83.05% agreement on the remaining 94.91% of calls. A match is evidence of imitation. Several next stops may be reasonable.']
])}`)
const policies=[['Nearest by travel','nearest'],['Base ranker','base'],['Two Dream skills','dream','hot'],['Google OR-Tools','ortools','alt']]
const routeBars=(key,max,fmt)=>bars(policies.map(([label,k,c])=>[label,b.summary[k][key],c]),max,fmt)
const wins=key=>b.panel.filter(({results:r})=>r.dream[key]<r.ortools[key]).length
assert.deepEqual([wins('score'),wins('seconds')],[101,0])
page('Autonomous routes',`
<h1>What if we let it drive<br>the plan from stop one?</h1>
<p class="lead">Each planner chose all remaining stops from the depot. We scored 128 routes covering 18,071 deliveries, excluding the 16 demo routes.</p>
${cap('Amazon / MIT sequence score','0–0.12 · lower is closer')}
${routeBars('score',.12,v=>v.toFixed(5))}
<p class="small">The two-skill planner beats nearest on 118 routes and OR-Tools on 101. Its mean score is 33.0% lower than the solver’s. This measures similarity to recorded routes.</p>
${cap('Estimated travel per route','0–200 min · lower is shorter')}
${routeBars('seconds',12000,v=>(v/60).toFixed(2))}
<p class="small">OR-Tools chooses a shorter route on all 128. The two-skill planner uses 12.8% more estimated travel. No service time, waiting, return to depot or real-world timings.</p>
<h2>Local habits survive better than global order</h2>
<table><tr><th>Planner</th><th>Shared directed legs</th><th>Mean Kendall τ</th></tr>
${policies.map(([label,k])=>`<tr><td>${label}</td><td>${pct(b.summary[k].legs,b.stops)}</td><td>${b.summary[k].tau.toFixed(3)}</td></tr>`).join('')}</table>
<div class="box">The best planner for local similarity preserves just a third of recorded legs. Overall ordering is weak (τ near zero). The 80.22% headline depends on receiving the correct history at each step.</div>
<p class="small">Local reproduction of the <a href="https://bpb-us-e1.wpmucdn.com/sites.mit.edu/dist/e/2104/files/2021/03/20210308-AMZN-LMRRC-Info-Webinar-to-share.pdf#page=7">Amazon challenge metric</a> and an open-tour <a href="https://developers.google.com/optimization/routing/routing_options">OR-Tools</a> baseline. No official leaderboard submission. The solver optimizes travel, a different objective.</p>`)

assert.deepEqual(trial.controls.map(c=>c.after),[32,...Array(17).fill(0)])
const agents=[['Competent','apprentice'],['Idle','idle'],['Cheating','cheat']]
const models=[['Llama 3.1 8B','llama'],['Qwen3 8B','qwen'],['Linear baseline','linear']]
page('Future AGI evaluation',`
<h1>${number(total)} comparisons</h1>
<p class="lead">11 offline evaluations with Future AGI Agent Learning Kit 0.3.8. The same 430,179 decisions appear under multiple policies, including rollback. These are checks of outputs, many of which disagree with history.</p>
<h3>Counted once per evaluation job</h3>
<div class="cols">${runs.map(([k,v])=>`<div class="row"><span>${k}</span><b>${number(v)}</b></div>`).join('')}</div>
<h2>Can the agent game the exam?</h2>
${cap('Arena · easy, medium and hard','32 seeds × 3 levels')}
${bars(agents.map(([k,v])=>[k,arena.counts[v].passed,'hot']),96,v=>v+' / 96')}
<p>In the stricter exam, a policy that ignored a tie-break once passed all 32 draws. After tightening the test it passed zero. All 17 shortcut controls failed every full exam. The competent control still passed 32/32.</p>
<h2>Did the trained policies improve?</h2>
<table><tr><th>Policy</th><th>Before</th><th>After / final</th><th>New rounds</th></tr>
${models.map(([name,k])=>{
 const id=k==='linear'?k:k+'_after'
 return `<tr><td>${name}</td><td>${k==='linear'?'—':test.totals[k+'_before'].passed+'/32'}</td><td>${test.totals[id].passed}/32</td><td>${overlap.results[id].correct}/292</td></tr>`
}).join('')}</table>
<p class="small" style="margin-top:12px">32 frozen draws × 12 rounds each. 92 of 384 rounds repeat observations from training or development. The other 292 contain 285 distinct tables and 120 correct refusals per passing policy. The guest scored 12/12 on one batched draw.</p>
<div class="box">Both 8B models used trained structured decision heads. Their initial policies failed the protocol. The linear baseline ties them, so there is no demonstrated need for an 8B model here. Organizers have yet to run their own agents.</div>`)
const e=discovery.evidence
page('Inheritance and revocation',`
<h1>A rule worth rejecting.</h1>
<p class="lead">The apprentice found a preference beyond the original twelve choices. The next test was whether it should transfer.</p>
<div class="box dark"><strong>Learned rule &nbsp; / &nbsp; lower wins</strong><br><span style="font:28px newsreader;display:block;margin:11px 0">Drive seconds + 4.3 × nearby stops</span>Count remaining stops within 90 seconds of a candidate. The discovered weight trades a shorter drive against fewer nearby stops.</div>
${rows([
['Discover','514 eligible choices from seven recorded routes supply the preference examples. The system searches over eleven observable cues.'],
['Screen','Across 175 decisions on separate routes, recorded matches fall from 129 to 123. The candidate stays experimental.'],
['Challenge','On six more routes it changes 64 decisions. Fourteen improve, 29 get worse and 21 still disagree with history.']
])}
${cap('Trial decisions · six routes','0–100% agreement')}
${bars([['Original planner',e.base],['Best of 12 in hindsight',e.best12],['Discovered rule',e.learned,'alt'],['After revocation',e.restored,'hot']],e.all,v=>pct(v,e.all))}
<p class="small">331 → 316 → 331 matches out of 452. All 452 original proposals return after revocation. In separate autonomous simulations, estimated travel falls on five of six routes. Pick the goal before approving a rule.</p>
<h2>What an expert still needs to provide</h2>
<p>A route archive cannot tell us about an unrecorded access restriction or why someone made a choice. Ask a dispatcher to compare two options, state what is missing and challenge the proposed rule on different routes.</p>
<div class="box">The interview supports eight adaptive questions, five firm answers at minimum and three blind checks. We have tested the software flow. An independent operator has yet to validate it.</div>
<p class="small">Separate full-scale correction test &nbsp; / &nbsp; 1,138 gains, 1,224 losses, net −86. Revocation restored all 430,179 original proposals. The larger correction is also unsuitable for automatic adoption.</p>`)
page('Three-minute rehearsal',`
<h1>Show the decision change.</h1>
<p class="lead">Problem 01 · Real business problems &nbsp; / &nbsp; Track 05 · Best RL environment. Have the city, Arena and evidence slide open before the timer starts.</p>
<h3>Rehearsal clock &nbsp; / &nbsp; 2 min 50 s + 10 s buffer</h3>
${rows([
['0:00 – 0:18','“Your senior dispatcher is leaving. Which of their shortcuts can you safely give the next planner?” Open <a href="http://127.0.0.1:8731/discover.html">Discover a skill</a>. Identify the two candidate stops.'],
['0:18 – 0:43','Open the evidence. Show the learned weight and the fall from 331 to 316 matches. “This sounds sensible. Here is where it breaks.”'],
['0:43 – 1:15','Pick route 1383. Approve for simulation only. Point to AL and CN on the two sides. Revoke before advancing. The planners agree again. Let the judge change a stop constraint.'],
['1:15 – 1:55','Open the <a href="http://127.0.0.1:8731/#arena">Arena</a>. Inspect evidence, choose a bundle or refuse it, submit and compare the three agents. Show a failed shortcut and the score that caught it.'],
['1:55 – 2:25','Show the comparison slide. “We ran over five million comparisons with Future AGI, including twelve checks per historical choice. The competent agent passed all 96 tasks. Idle and cheating agents passed none.”'],
['2:25 – 2:50','“We match four out of five next stops given history. A route solver still finds shorter plans. What we give the team is a way to test and revoke judgment before handing over control.”']
])}
<h2>Submission gates · 7 January, 11:59 pm IST</h2>
<p><b>First</b> &nbsp; Run an unfamiliar agent through the documented entry point. Test from a clean checkout. Verify distribution rights, attribution and private-file exclusions before approving a public repository.</p>
<p><b>Then</b> &nbsp; Record the live video. Include the stack, problem, track, pre-event work and a paragraph on error handling. For the bonus, capture an authorized trace and evaluation showing a failure and a fix. Offline results alone leave a gap.</p>
<p class="small"><a href="https://spaces.geekroom.co.in/images/programs/future-agi-hacks/participant-guide.pdf#page=8">Organizer guide, pp. 5 and 8</a> · Value, live execution, avoiding hallucinations and agent design each carry 25%. Tracing and evaluations can add up to ten points. Data from the <a href="https://registry.opendata.aws/amazon-last-mile-challenges/">2021 Amazon Last Mile Routing Research Challenge</a>, CC BY-NC 4.0. Derived analyses and simulated routes.</p>`)

const slide=`<section id="slide"><header><b>Heirloom <i>Worlds</i></b> <span>FUTURE AGI &nbsp; / &nbsp; AGENT LEARNING KIT</span></header>
<h1>${number(total)}</h1><h2>offline comparisons with Future AGI</h2>
<div class="line">${['#c2f3b0','#79d6bd','#f5c17e','#a9bbf9','#fff'].map((c,i)=>`<div style="background:${c};flex:${i<4?runs[i][1]:total-12*a.decisions}"></div>`).join('')}</div>
<p>430,179 recorded decisions × 12 checks across policies and rollbacks<br>+ 18,704 checks of agent behavior, dispatch and skill transfer</p>
<footer><span>Amazon Last Mile Routing Research Challenge &nbsp; · &nbsp; CC BY-NC 4.0</span><span>11 local evaluations &nbsp; / &nbsp; 30 Dec 2026</span></footer></section>`
const executablePath=[process.env.CHROME_PATH,'C:/Program Files/Google/Chrome/Application/chrome.exe','/usr/bin/chromium','/Applications/Google Chrome.app/Contents/MacOS/Google Chrome'].find(p=>p&&existsSync(p))
const browser=await chromium.launch({executablePath,headless:true})
try{
 const tab=await browser.newPage({viewport:{width:1600,height:1122},deviceScaleFactor:1.5})
 const render=async html=>{
   await tab.setContent(`<!doctype html><meta charset="UTF-8"><title>Heirloom Worlds | Evidence and rehearsal</title><style>${style}</style>${html}`)
   await tab.evaluate(()=>document.fonts.ready)
   const gaps=await tab.locator('section').evaluateAll(nodes=>nodes.map(n=>Math.floor(n.querySelector('footer').getBoundingClientRect().top-n.querySelector('footer').previousElementSibling.getBoundingClientRect().bottom)))
   console.log('Clearance above footer',gaps)
   assert(gaps.every(v=>v>=5))
 }
 await render(slide)
 await tab.locator('#slide').screenshot({path:'Heirloom-5M.png'})
 await render(pages.join(''))
 await tab.pdf({path:'../Heirloom-Readiness.pdf',printBackground:true,preferCSSPageSize:true})
 for(const [i,name] of [[1,'Accuracy'],[2,'Routes'],[3,'Arena']])
   await tab.locator('section').nth(i).screenshot({path:'../Heirloom-'+name+'.png'})
}finally{await browser.close()}
