import {createDiorama} from './diorama.js'

const $ = id => document.getElementById(id)
const icon = (id,n=18) => `<svg class="glyph" width="${n}" height="${n}" aria-hidden="true"><use href="/assets/icons.svg#${id}"/></svg>`
for(const el of document.querySelectorAll('[data-icon]')) el.outerHTML=icon(el.dataset.icon,20)
const steps=[['box','World'],['brain-circuit','Learn'],['git-branch','Contrast'],['layers','Inherit'],['graduation-cap','Test']]
const number=n=>n.toLocaleString('en-US')
const pct=(n,t)=>(100*n/t).toFixed(1)+'%'
const seconds=d=>(d/10).toFixed(1)+'s'
const short=id=>id.slice(8,16)
const date=day=>new Date(day+'T00:00:00Z').toLocaleDateString('en-US',{month:'short',day:'numeric',year:'numeric',timeZone:'UTC'})
const button=(action,label,name='arrow-right',cls='primary')=>`<button class="${cls}" data-act="${action}">${label}${name?icon(name):''}</button>`
const desc=t=>`<p>${t}</p>`
const note=(t,i='info')=>`<div class="note">${icon(i,17)}<span>${t}</span></div>`
const label=t=>`<h3>${t}</h3>`
const item=(a,b)=>`<div class="line"><span>${a}</span><b>${b}</b></div>`
const action=(a,t)=>`<button class="inline" data-act="${a}">${t}${icon('chevron-right',15)}</button>`
let world, test, step=0, scene, mode='actual', current=0, speed=8, running=false, frame, last, toastTimer
let busy=false
const map=createDiorama($('map'),inspectStop)
const modal=$('modal')
const training=()=>world.training
const group=()=>step===4 ? test:training()
const actualChoice=()=>scene.gain?'inherited':'baseline'
const option=()=>mode==='actual'?actualChoice():mode
const destination=()=>scene[option()]
const length=()=>destination()[2]/10
const place=()=>option()==='baseline'?'east':'west'
const elapsed=t=>Math.floor(t/60).toString().padStart(2,'0')+':'+Math.floor(t%60).toString().padStart(2,'0')
const setScene=(c,branch='actual')=>{pause(); current=0;mode=branch;scene=c;map.reset()}
async function request(path,body){
  const r=await fetch('/api/'+path,body?{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(body)}:{})
  const j=await r.json()
  if(!r.ok)throw new Error(j.error||'Request failed')
  return j
}
function toast(msg){
  clearTimeout(toastTimer)
  $('toast').textContent=msg;$('toast').hidden=false
  toastTimer=setTimeout(()=>$('toast').hidden=true,4200)
}
function dialog(title,body){
  pause()
  modal.innerHTML=`<div class="dialogtop"><h2 id="modalTitle">${title}</h2><button class="icon" data-act="close" aria-label="Close">${icon('x',20)}</button></div><div class="dialogbody">${body}</div>`
  if(!modal.open)modal.showModal()
  modal.querySelector('.dialogbody').scrollTop=0
}
function pause(){
  running=false;cancelAnimationFrame(frame)
  $('play').innerHTML=icon('play',18);$('play').setAttribute('aria-label','Play')
  $('playing').textContent=current && scene && current>=length()?'Arrived':'Paused'
}
function play(){
  if(running){pause();return}
  if(current>=length())current=0
  running=true;last=performance.now();$('play').innerHTML=icon('pause')
  $('play').setAttribute('aria-label','Pause');$('playing').textContent='Playing'
  function tick(now){
    if(!running)return
    current=Math.min(length(),current+Math.min(.2,(now-last)/1000)*speed)
    last=now;paint()
    if(current>=length())pause()
    else frame=requestAnimationFrame(tick)
  }
  frame=requestAnimationFrame(tick)
}
function paint(){
  const sites=[['depot',scene.current],['west',scene.inherited[0]],['east',scene.baseline[0]]]
  const legs=[{from:'depot',to:place(),start:0,end:length()}]
  map.update({sites:sites.map(([id,key])=>({id,name:'Stop '+key})),legs,minute:current,
    selected:place(),accent:option()==='baseline'?'#995326':'#095f49'})
  $('clock').textContent=elapsed(current)
  $('slider').max=length();$('slider').value=current
  $('slider').style.setProperty('--progress',pct(current,length()||1))
  $('event').textContent=`${scene.current} → ${destination()[0]}`
  $('duration').textContent=seconds(destination()[2])+' est.'
}
function routeButton(){
  const name=mode==='actual'?'Driver route':mode==='baseline'?'Nearest stop':'Successor'
  $('route').innerHTML=icon('route',17)+name+icon('chevron-down',15)
}
function go(i){
  if(i===4 && !test){go(3);toast('Approve the skill to unlock the holdout.');return}
  step=i
  if(innerWidth<=900)window.scrollTo(0,0)
  const cases=group().cases
  const first=i===2?cases.find(c=>!c.gain):i===0?cases.find(c=>c.gain):null
  setScene(first||cases[0],i===2||i===4?'inherited':'actual')
  render()
}
function context(){
  return `<button class="context" data-act="gallery">${icon('route',17)} ${scene.station} <span>·</span> ${date(scene.date)} <span>·</span> Step ${scene.step} ${icon('chevron-down',14)}</button>`
}
function optionCard(id){
  const [key,z,time]=scene[id], active=option()===id
  return `<button data-act="view-${id}" class="choice ${active?'chosen':''}" aria-pressed="${active}">
  <span class="pin">${icon(id===actualChoice()?'truck':'map-pin',21)}</span>
  <span class="name"><b>Stop ${key}</b><small>Zone ${z||'unknown'}</small></span>
  <span class="right"><b>${seconds(time)}</b><small>${id===actualChoice()?'Driver’s choice':id==='baseline'?'Closest stop':'Skill prediction'}</small></span>
  </button>`
}
function bars(summary,compare=true){
  return `<div class="bars">${[['Nearest stop','baseline'],...(compare?[['Always prefer same zone','zone_first']]:[]),['Inherited skill','inherited']].map(([name,key])=>`<div class="bar ${key}"><div class="line"><span>${name}</span><b>${pct(summary[key],summary.decisions)}</b></div><div><i style="width:${pct(summary[key],summary.decisions)}"></i></div><small>${number(summary[key])} / ${number(summary.decisions)} matches</small></div>`).join('')}</div>`
}
function panel(){
  const packet=world.packet,t=group().totals
  const extra=seconds(scene.inherited[2]-scene.baseline[2])
  const options=optionCard('baseline')+optionCard('inherited')
  switch(step){
    case 0:return ['Route replay',scene.gain?'Why skip the closest stop?':'When is closer better?',
      context()+desc(`At <b>${scene.current}</b>, the driver ${scene.gain?'stayed in zone <b>'+scene.zone+'</b>, choosing a stop '+extra+' farther away.':'left zone <b>'+scene.zone+'</b> for the nearer stop.'}`)+
      label('Two paths from '+scene.current)+options+
      note('The visit order is recorded. Travel times are estimates, and the driver’s reason is unknown.','book-open'),
      button('next','Learn from the routes')]
    case 1:return ['Apprentice','Learn a routing preference',
      desc(`We tried ${world.curve.length} costs for switching zones across <b>${number(t.decisions)} decisions</b> on ${packet.routes} routes. Each prediction used only the stops still unvisited.`)+
      label('Training · next-stop agreement')+bars(t,false)+
      note(`The best fit adds <b>${packet.add_seconds}s</b> to the score for changing zones. This weight affects ranking only. It adds no time to a journey.`,'brain-circuit')+
      action('curve','See all candidate weights'),button('next','Inspect a counterexample')]
    case 2:return ['Contrast','Where the rule breaks',
      context()+desc(`The apprentice predicts <b>${scene.inherited[0]}</b>. The driver ${scene.gain?'agreed.':'went to <b>'+scene.baseline[0]+'</b> instead.'} Toggle the two paths to replay the difference.`)+options+
      note(`In training, the skill corrected ${t.gains} choices and lost ${t.losses}. On ${t.changed-t.gains-t.losses} other changes, both predictions missed the driver’s choice.`,'git-branch'),
      button('next','Review the skill')]
    case 3:return ['Inheritance','Pass on the skill',
      desc('A fresh planner will receive one ranking rule. The route histories and answer sequences stay behind.')+
      `<div class="packet">${icon('layers',26)}<div class="eyebrow">Next-stop skill · v1</div><h2>Zone continuity</h2>${desc(`Prefer less travel. If both zones are known and differ, add ${packet.add_seconds}s to the candidate’s score. Pick the lower score.`)}<small>${packet.version}</small></div>`+
      action('download','Download skill JSON')+note(`Evaluate once on ${world.holdout} other routes. Approval is local to this session and grants no dispatch authority.`,'shield-check'),
      button('transfer',test?'View test results':'Approve & run test', 'graduation-cap')]
    case 4:return ['Succession test','What transferred?',
      desc(`<b>${t.inherited-t.baseline} more matches</b> against the nearest-stop baseline over ${t.decisions} decisions on ${test.routes.length} held-out routes.`)+bars(t)+
      `<div class="twolinks">${action('results','By route')}${action('failure','Replay a miss')}</div>`+
      note(`Only ${t.inherited-t.zone_first} more match than a simple same-zone rule. These scores measure imitation, not delivery quality.`,'flask-conical'),
      button('traces','Inspect evaluation traces','activity')]
  }
}
function render(){
  const [title,headline,html,cta]=panel()
  $('steps').innerHTML=steps.map(([id,name],i)=>`<button data-act="step${i}" ${i===step?'aria-current="step"':''}><span>${icon(id,22)}</span>${name}</button>`).join('')
  $('company').innerHTML=icon('box',18)+'Amazon Last Mile'+icon('chevron-down',14)
  $('lab').innerHTML=`<div class="body"><div class="stageid"><span class="eyebrow">${title}</span><span>0${step+1} / 05</span></div>
    <div class="steps">${steps.map((_,i)=>`<i class="${i<=step?'on':''}"></i>`).join('')}</div>
    <h1>${headline}</h1>${html}</div>
    <div class="foot">${step?button('prev','<span class="sr">Back</span>', 'arrow-left','back'):''}${cta}</div>`
  routeButton();paint();pause()
}
function inspectStop(id){
  const [k,z,t]=id==='depot'?[scene.current,scene.zone,0]:scene[id==='west'?'inherited':'baseline']
  const observed=k===scene.actual[0]
  dialog('Stop '+k,item('Zone',z||'Unknown')+item('Station',scene.station)+item('Date',date(scene.date))+
    (id==='depot'?desc('Current position at the start of this decision.'):item('Travel estimate from '+scene.current,seconds(t)))+
    (observed?item('Packages',scene.packages)+item('Planned service',seconds(scene.service))+note('Recorded next stop.','truck'): '')+
    desc('Locations are anonymized. This schematic shows choices and relative timing. Buildings and streets are illustrative.'))
}
function gallery(){
  const rows=group().cases
  dialog('Replay a decision',desc(`${rows.length} cases where exactly one policy matched the driver. The evaluation includes all ${number(group().totals.decisions)} decisions.`)+
    rows.map((r,i)=>`<button class="rowbtn" data-act="case-${i}"><span>${r.station} · Step ${r.step} <small>${r.current} → ${r.actual[0]} · ${date(r.date)}</small></span><b>${r.gain?'Skill match':'Skill miss'}</b>${icon('chevron-right',16)}</button>`).join(''))
}
function sourceInfo(){
  dialog('World sources',desc('The 2021 Amazon Last Mile Routing Research Challenge includes 9,184 anonymized routes. We use all 13 matching routes in its small example files, recorded in 2018.')+
  item('Recorded next stops',number(training().totals.decisions+(test?.totals.decisions||587)))+
  item('Local split','9 training · 4 test')+item('Active route',short(scene.route))+
  label('Original files · SHA-256')+
  Object.entries(world.hashes).map(([k,v])=>`<details><summary>${k.split('/')[1]}</summary><code>${v}</code></details>`).join('')+
  desc('The server joins actual stop order, zones, package counts and travel estimates. It drops coordinates and package IDs. The illustrated map is schematic.')+
  `<p>Copyright Amazon.com, Inc. or its affiliates. Adapted for noncommercial research. <a target="_blank" rel="noopener" href="https://registry.opendata.aws/amazon-last-mile-challenges/">AWS source</a> · <a target="_blank" rel="noopener" href="https://creativecommons.org/licenses/by-nc/4.0/">CC BY-NC 4.0</a></p>`)
}
function traceInfo(){
  const t=group().totals
  dialog('Evaluation traces',item('Partition',step===4?'Holdout':'Training')+
    item('Candidate decisions',number(t.decisions))+item('Predictions changed',t.changed)+
    item('New matches','+'+t.gains)+item('Lost matches','−'+t.losses)+
    item('Both wrong after change',t.changed-t.gains-t.losses)+action('gallery','Inspect changed matches')+
    label('Future AGI · Observe')+desc(world.observe.message)+
    (test?`<div class="stack">${button('log','Download holdout trace','download','secondary')}${world.observe.configured?button('share','Review cloud export','cloud-upload','secondary'):''}</div>`:desc('Run the succession test to enable trace downloads.')))
}
function results(){
  dialog('Results by route',desc('Exact next-stop agreement. Each prediction starts from the recorded prefix. The model never sees the next answer before choosing.')+
    `<table><thead><tr><th>Route</th><th>Nearest</th><th>Zone first</th><th>Skill</th></tr></thead><tbody>${test.routes.map(r=>`<tr><td>${r.station}<small>${short(r.id)}</small></td><td>${r.baseline}/${r.decisions}</td><td>${r.zone_first}/${r.decisions}</td><td>${r.inherited}/${r.decisions}</td></tr>`).join('')}</tbody></table>`+
    note('The planner compares one nearby stop in the current zone with one outside it. In 152 cases the driver chose neither. The best possible score for this candidate set is 435 / 587.')+
    desc('These four routes are our own split of a public sample. A station may appear in both groups. This is a small retrospective study. No driver identity or reason is available.')+action('gallery','Replay holdout decisions'))
}
function save(name,value){
  const href=URL.createObjectURL(new Blob([JSON.stringify(value,null,2)],{type:'application/json'}))
  const a=document.createElement('a');a.href=href;a.download=name;a.click()
  setTimeout(()=>URL.revokeObjectURL(href),3000)
}
function view(branch){
  mode=branch;current=0;pause();paint();routeButton()
  for(const el of document.querySelectorAll('#lab .choice')){
    const active=el.dataset.act==='view-'+option()
    el.classList.toggle('chosen',active);el.setAttribute('aria-pressed',active)
  }
}
function help(){
  dialog('Using Heirloom Worlds',desc('Follow a real Amazon stop sequence from observation to a test on four unseen routes. All scoring runs locally.')+
    label('Explore')+desc('Select a stop to inspect the evidence. Drag the map to pan. Choose a route and press play or scrub the timeline. The clock shows estimated time from the current stop. Speed changes playback only.')+
    label('Teach and test')+desc('Learn a zone preference from nine routes. Contrast it with a real exception, review the skill, then approve the transfer. Reset returns to the start without changing the data.')+
    note('This is a constrained imitation-learning experiment. The map is schematic. It cannot infer driver intent or validate delivery quality.')+action('sources','View the data license'))
}
async function handle(a){
  if(!world||busy)return
  if(a.startsWith('step'))return go(+a.slice(4))
  if(a.startsWith('case-')){
    modal.close()
    if(step!==4)step=0
    setScene(group().cases[+a.slice(5)])
    render();return
  }
  if(a.startsWith('view-')){modal.close();view(a.slice(5));return}
  switch(a){
    case 'in':map.zoom(1.15);break
    case 'out':map.zoom(1/1.15);break
    case 'fit':map.reset();break
    case 'rewind':current=0;pause();paint();break
    case 'play':play();break
    case 'speed':speed=speed===16?1:speed*2;$('speed').textContent=speed+'×';break
    case 'reset':test=null;speed=8;$('speed').textContent='8×';go(0);break
    case 'next':go(step+1);break
    case 'prev':go(step-1);break
    case 'close':modal.close();break
    case 'help':help();break
    case 'gallery':gallery();break
    case 'sources':sourceInfo();break
    case 'traces':traceInfo();break
    case 'results':results();break
    case 'failure':setScene(test.cases.find(c=>!c.gain),'inherited');paint();routeButton();dialog('A missed prediction',context()+desc(`The successor picked <b>${scene.inherited[0]}</b>. The driver left the zone for <b>${scene.actual[0]}</b>. Select either stop and press play to compare.`)+optionCard('baseline')+optionCard('inherited'));break
    case 'curve':dialog('Choosing a weight',desc('Move the slider to see how the penalty changes training agreement. Ties go to the smaller weight. The transferred skill keeps the best fit.')+
      '<label for="weight">Zone change penalty</label><output id="weightScore"></output><input type="range" id="weight" step="1" min="0" max="'+(world.curve.length-1)+'" value="'+world.curve.findIndex(x=>x.penalty===world.packet.add_seconds)+'">'+
      world.curve.map(r=>item(r.penalty+' seconds',number(r.matches)+ ' matches'+(r.penalty===world.packet.add_seconds?' ✓':''))).join(''))
      $('weight').oninput=()=>{
        const row=world.curve[+$('weight').value]
        $('weightScore').textContent=row.penalty+'s  ·  '+number(row.matches)+' matches  ·  '+pct(row.matches,world.packet.support)
      }
      $('weight').oninput();break
    case 'routes':dialog('Replay a path',context()+desc('Estimates use the published travel matrix. Only the driver’s next stop was observed.')+
      button('view-actual','Recorded · '+scene.actual[0],'truck','secondary')+optionCard('baseline')+optionCard('inherited')+action('gallery','Choose a different decision'));break
    case 'download':save('heirloom-skill.json',world.packet);break
    case 'log':save('heirloom-evaluation.json',{skill:world.packet,totals:test.totals,routes:test.routes.map(({id,station,date,...metrics})=>metrics),credit:world.credit,license:'https://creativecommons.org/licenses/by-nc/4.0/',source:'https://registry.opendata.aws/amazon-last-mile-challenges/'});break
    case 'transfer':
      busy=true
      try{test=await request('transfer',{approval:world.packet.version});go(4)}finally{busy=false}
      break
    case 'share':dialog('Share one evaluation?',desc('Send decision and match counts for each of the four test routes, the branch and zone penalty to your configured Future AGI project. Route IDs, locations and stop codes stay local.')+
      button('send-baseline','Send nearest-stop counts','cloud-upload','secondary')+button('send-inherited','Send inherited counts','cloud-upload','secondary'));break
    case 'send-baseline':case 'send-inherited':{
      busy=true
      try{
        const r=await request('export',{approval:world.packet.version,confirm:true,branch:a.slice(5)})
        dialog('Future AGI',desc(r.message))
      }finally{busy=false}
      break
    }
  }
}
$('slider').addEventListener('input',e=>{current=+e.target.value;pause();paint()})
document.addEventListener('click',e=>{
  const el=e.target.closest('[data-act]')
  if(el)handle(el.dataset.act).catch(err=>toast(err.message))
  if(e.target===modal){
    const rect=modal.getBoundingClientRect()
    if(e.clientX<rect.left||e.clientX>rect.right||e.clientY<rect.top||e.clientY>rect.bottom)modal.close()
  }
})
document.addEventListener('visibilitychange',()=>{if(document.hidden)pause()})
try{
  world=await request('world')
  go(0)
}catch(err){
  $('lab').textContent='Could not load the world. '+err.message
  console.error(err)
}
