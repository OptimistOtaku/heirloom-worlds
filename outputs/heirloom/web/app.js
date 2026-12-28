import {createDiorama} from './diorama.js'
import {createDream} from './dream.js'

const $ = id => document.getElementById(id)
const icon = (id,n=18) => `<svg class="glyph" width="${n}" height="${n}" aria-hidden="true"><use href="/assets/icons.svg#${id}"/></svg>`
for(const el of document.querySelectorAll('[data-icon]')) el.outerHTML=icon(el.dataset.icon,20)
const steps=[['box','World'],['brain-circuit','Learn'],['git-branch','Contrast'],['layers','Inherit'],['graduation-cap','Test']]
const number=n=>n.toLocaleString('en-US')
const pct=(n,t)=>(t ? 100*n/t : 0).toFixed(1)+'%'
const signed=n=>(n>0?'+':'')+number(n)
const escapeText=s=>String(s).replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;').replaceAll('"','&quot;')
const seconds=d=>(d/10).toFixed(1)+'s'
const short=id=>id.replace(/^RouteID_/,'').slice(0,8)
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
const dream=createDream($('dream'),{request,icon,number,pct,signed,escapeText,short})
const training=()=>world.training
const group=()=>step===4 ? test:training()
const actualChoice=()=>scene.gain?'inherited':'baseline'
const option=()=>mode==='actual'?actualChoice():mode
const destination=()=>scene[option()]
const length=()=>Math.max(0,destination()[2]/10)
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
  modal.querySelector('[data-act="close"]').focus({preventScroll:true})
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
  $('slider').max=length()||1;$('slider').value=current
  $('slider').disabled=!length()
  $('slider').setAttribute('aria-valuetext',elapsed(current)+' of '+elapsed(length()))
  $('slider').style.setProperty('--progress',pct(current,length()||1))
  $('event').textContent=`${scene.current} → ${destination()[0]}`
  $('duration').textContent=seconds(destination()[2])+' est.'
}
function routeButton(){
  const name=mode==='actual'?'Recorded path':mode==='baseline'?'Nearest stop':'Learned skill'
  $('route').innerHTML=icon('route',17)+name+icon('chevron-down',15)
}
const withinZone=c=>c.zone && c.zone===c.baseline[1] && c.zone===c.inherited[1]
function go(i){
  if(i===4 && !test){go(3);toast('Approve the skill to unlock the holdout.');return}
  step=i
  if(innerWidth<=900)window.scrollTo(0,0)
  const cases=group().cases
  const first=cases.find(c=>withinZone(c) && c.gain===(i!==2)) || cases.find(c=>c.gain===(i!==2))
  setScene(first||cases[0],i===2||i===4?'inherited':'actual')
  render()
}
function context(){
  return `<button class="context" data-act="gallery"><strong>${icon('route',16)} ${scene.station}</strong> ${date(scene.date)} <span>·</span> Step ${scene.step} ${icon('chevron-down',14)}</button>`
}
function optionCard(id){
  const [key,z,time]=scene[id], active=option()===id
  return `<button data-act="view-${id}" class="choice ${active?'chosen':''}" aria-pressed="${active}">
  <span class="pin">${icon(id===actualChoice()?'truck':'map-pin',21)}</span>
  <span class="name"><b>Stop ${key}</b><small>Zone ${z||'unknown'}</small></span>
  <span class="right"><b>${seconds(time)}</b><small>${id===actualChoice()?'Driver’s choice':id==='baseline'?'Nearest stop':'Skill prediction'}</small></span>
  </button>`
}
function bars(summary) {
  const methods=[['Nearest stop','baseline'],['Original zone rule','wave1'],['Inherited skill','inherited']]
  return '<div class="bars">'+methods.map(([name,key])=>{
    const score=pct(summary[key],summary.decisions)
    return `<div class="bar ${key}"><div class="line"><span>${name}</span><b>${score}</b></div><div><i style="width:${score}"></i></div><small>${number(summary[key])} / ${number(summary.decisions)} matches</small></div>`
  }).join('')+'</div>'
}
function lift(t,baseline) {
  const diff=t.inherited-t[baseline]
  return diff===0?'the same number of matches':`${number(Math.abs(diff))} ${diff>0?'more':'fewer'} ${Math.abs(diff)===1?'match':'matches'}`
}
function panel(){
  const packet=world.packet,t=group().totals
  const options=optionCard('baseline')+optionCard('inherited')
  const difference=scene.actual[2]-scene.baseline[2]
  const farther=difference>0?` The travel estimate to ${scene.actual[0]} is ${seconds(difference)} longer.`:''
  switch(step){
    case 0:return ['Route replay',difference>0?'Why skip the closest stop?':'Which stop came next?',
      context()+desc(`From <b>${scene.current}</b>, the driver visited <b>${scene.actual[0]}</b> next.${withinZone(scene)?' Both choices were in the same zone.':''}${farther}`)+
      label('Two paths from '+scene.current)+options+
      note('The visit order is recorded. Travel times are estimates, and the driver’s reason is unknown.','book-open')+
      action('sources',number(world.holdout+packet.routes)+' Amazon routes'),
      button('next','Learn from the routes')]
    case 1:return ['Apprentice','How the skill learns',
      desc(`Across <b>${number(packet.routes)} routes</b>, ${packet.model} learned to rank up to ${packet.candidates} possible next stops using ${packet.features.length} features.`)+
      label('Training · next-stop agreement')+bars(t)+
      action('features','Compare model inputs')+
      note(`${number(packet.trees)} trees combine route features. These scores use the same decisions the model learned from.`,'brain-circuit'),
      button('next','Inspect a counterexample')]
    case 2:return ['Contrast',scene.gain?'Where the skill helps':'Where the model breaks',
      context()+desc(`The model chose <b>${scene.inherited[0]}</b>. The driver went to <b>${scene.actual[0]}</b>. Select a stop to replay its travel estimate.`)+options+
      action('features','Compare model inputs')+
      note(`Compared with the nearest stop, the model gained ${number(t.gains)} matches and lost ${number(t.losses)} across the training routes.`,'git-branch'),
      button('next','Review the skill')]
    case 3:return ['Inheritance','Pass on the skill',
      desc('A new planner receives the fitted trees and feature definitions. Each decision starts with the stops already visited on the recorded route.')+
      `<div class="packet">${icon('layers',26)}<div class="eyebrow">${escapeText(packet.format)}</div><h2>Next-stop ranking</h2>${desc(`${packet.model} · ${number(packet.trees)} trees · ${packet.features.length} inputs<br>${number(packet.support)} training decisions`)}<small>${escapeText(packet.version)}</small></div>`+
      '<a class="inline" href="/api/skill" data-act="download" download="heirloom-skill.json">Download skill JSON'+icon('download',16)+'</a>'+
      note(`Approve this version to reveal its precomputed evaluation on ${number(world.holdout)} held-out routes. Approval lasts for this session.`,'shield-check'),
      button('transfer',test?'View test results':'Approve & reveal results','graduation-cap')]
    case 4:return ['Succession test','What transferred?',
      desc(`On <b>${number(test.routes.length)} held-out routes</b>, the skill had <b>${lift(t,'wave1')}</b> than the original zone rule. Each step starts from the recorded history.`)+bars(t)+
      `<div class="twolinks">${action('results','By route')}${action('failure','Replay a miss')}</div>`+
      action('same-zone','What changed within a zone?')+
      button('dream','Explore the Dream Engine','sparkles','secondary')+
      note(`${number(test.live_checks)} replay decisions re-scored locally. The recorded stop ranked in the top three ${pct(t.top3,t.decisions)} of the time.`,'flask-conical'),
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
    desc('Locations are anonymized. This schematic shows choices and relative timing. Buildings and streets are illustrative.')+
    action('features','Compare model inputs'))
}
function gallery(){
  const rows=group().cases
  dialog('Replay a decision',desc(`These ${rows.length} examples compare the skill with the nearest stop. Exactly one choice matches. Totals include all ${number(group().totals.decisions)} decisions in ${step===4?'the holdout':'training'}.`)+
    rows.map((r,i)=>`<button class="rowbtn" data-act="case-${i}"><span>${r.station} · Step ${r.step} <small>${r.current} → ${r.actual[0]} · ${date(r.date)}</small></span><b class="${r.gain?'gain':'loss'}">${r.gain?'Skill match':'Skill miss'}</b>${icon('chevron-right',16)}</button>`).join(''))
}
function explanation(){
  const effects=scene.contributions.map((value,index)=>({value,name:world.packet.features[index]}))
    .sort((a,b)=>Math.abs(b.value)-Math.abs(a.value))
  const max=Math.max(...effects.map(x=>Math.abs(x.value)),.001)
  const rows=effects.slice(0,5)
  const remainder=scene.score_gap-rows.reduce((s,x)=>s+x.value,0)
  const fmt=n=>(n>0?'+':'')+n.toFixed(2)
  const line=({name,value})=>`<div class="effect"><span>${escapeText(name)}</span>
    <div><i class="${value<0?'neg':'pos'}" style="width:${Math.min(50,50*Math.abs(value)/max)}%"></i></div>
    <b>${fmt(value)}</b></div>`
  return `<section id="effects"><h3>What tipped the ranking?</h3>
    <p>Green favors ${scene.inherited[0]}. Amber favors ${scene.baseline[0]}. The largest effects appear first.</p>
    ${rows.map(line).join('')}${line({name:'Other inputs combined',value:remainder})}
    ${item('Model score difference',fmt(scene.score_gap))}
    <small>TreeSHAP contributions to the raw ranking score. These explain the model’s preference, not the driver’s reasons.</small></section>`
}
function evidence(){
  const rows=scene.evidence
  return `<table id="evidence"><thead><tr><th>Feature</th><th>Nearest<br>${scene.baseline[0]}</th><th>Skill<br>${scene.inherited[0]}</th></tr></thead><tbody>`+
    rows.map(r=>`<tr><th scope="row">${escapeText(r.label)}</th><td>${escapeText(r.baseline)}</td><td>${escapeText(r.inherited)}</td></tr>`).join('')+'</tbody></table>'+
    note('The table shows input values. Each prediction combines many inputs, so one difference alone cannot explain a choice.')+
    `<details id="featureList"><summary>All ${world.packet.features.length} model inputs</summary><ol>${world.packet.features.map(f=>`<li><code>${escapeText(f)}</code></li>`).join('')}</ol></details>`
}
function inspectModel(failure=false){
  dialog(failure?'A missed prediction':'Compare model inputs',
    context()+desc(`At <b>${scene.current}</b>, the skill picked <b>${scene.inherited[0]}</b>. The recorded next stop was <b>${scene.actual[0]}</b>. Choose a path to replay it on the map.`)+
    optionCard('baseline')+optionCard('inherited')+
    explanation()+label('Candidate comparison')+evidence()+
    desc(`The shortlist keeps the closest stop by distance and the fastest available option in the current zone. Travel estimates fill the remaining slots, up to ${world.packet.candidates} stops. The trees rank these candidates together.`)+
    action('gallery','Explore more decisions'))
}
function sourceInfo(){
  const count=world.packet.routes+world.holdout
  dialog('World sources',desc(`This replay uses <b>${number(count)} routes</b> from the 2021 Amazon Last Mile Routing Research Challenge. Amazon anonymized the original stops and locations.`)+
    item('Training routes',number(world.packet.routes))+item('Training decisions',number(training().totals.decisions))+
    item('Held-out routes',number(world.holdout))+(test?item('Held-out decisions',number(test.totals.decisions)):'')+
    item('Active route',short(scene.route))+
    desc('The counts follow the files in the AWS training and evaluation folders. Agreement measures imitation of a single recorded choice. It cannot establish time savings or better deliveries.')+
    label('Original files · SHA-256')+
    Object.entries(world.hashes).map(([k,v])=>`<details><summary>${escapeText(k)}</summary><code>${escapeText(v)}</code></details>`).join('')+
    desc('Heirloom Worlds joins records of stops, visit order, packages and travel estimates. It turns them into decision examples and measures next-stop agreement. The map illustrates individual choices.')+
    `<p>Copyright Amazon.com, Inc. or its affiliates. All Rights Reserved. Adapted for noncommercial research. <a target="_blank" rel="noopener" href="https://registry.opendata.aws/amazon-last-mile-challenges/">AWS source</a> · <a target="_blank" rel="noopener" href="https://creativecommons.org/licenses/by-nc/4.0/">CC BY-NC 4.0</a></p>`)
}
function traceInfo(){
  const t=group().totals,fi=world.fi_local
  const holdout=step===4
  dialog('Evaluation traces',item('Partition',holdout?'Holdout':'Training')+
    item('Decisions',number(t.decisions))+item('Predictions changed vs nearest',number(t.changed))+
    item('New matches','+'+number(t.gains))+item('Lost matches','−'+number(t.losses))+
    item('Both missed after change',number(t.changed-t.gains-t.losses))+
    action('gallery','Inspect examples')+
    (holdout?action('results','Browse holdout routes'):'')+
    (fi?label('Future AGI · Local')+item(escapeText(fi.name),number(fi.passed)+' / '+number(fi.checks)+' checks')+desc(escapeText(fi.message)):'')+
    (test?.receipt?button('receipt','Download Future AGI report','download','secondary'):'')+
    (test&&fi?.runnable?button('reaudit','Recheck with Future AGI','rotate-ccw','secondary')+'<p id="auditState" role="status"></p>':'')+
    label('Future AGI · Observe')+desc(escapeText(world.observe.message))+
    (test?`<div class="stack">${button('log','Download holdout trace','download','secondary')}${world.observe.configured?button('share','Review cloud export','cloud-upload','secondary'):''}</div>`:desc('Reveal the held-out evaluation to download its trace.')))
}

function sameZone(){
  const z=test.zone_check
  dialog('Beyond zone preference',
    desc(`In <b>${number(z.same_zone_disagreements)} decisions</b>, the two policies chose different stops inside the same current zone. The original zone rule chose the fastest stop there. Which choice matched the driver?`)+
    item('Inherited skill only',number(z.skill_only))+item('Original zone rule only',number(z.original_only))+
    item('Neither choice',number(z.neither))+
    desc(`This subset spans ${number(z.routes_with_disagreements)} routes. It excludes ties and zone changes. Scores on the main screen include all ${number(z.decisions)} decisions.`)+
    button('zone-gain','Replay a match','truck','secondary')+button('zone-loss','Replay a miss','git-branch','secondary'))
}
const pageSize=25
function results(){
  const t=test.totals
  const stations=[...new Set(test.routes.map(r=>r.station))].sort()
  dialog('Results by route',desc('Each step starts from the recorded history. The last column compares the skill against the original rule, which adds 300 seconds to the score for switching known zones.')+
    item('Always prefer same zone',number(t.zone_first)+' / '+number(t.decisions))+
    item('Skill top three',number(t.top3)+' / '+number(t.decisions))+
    item('Recorded stop in shortlist',number(t.covered)+' / '+number(t.decisions))+
    `<div class="filters"><select id="stationFilter" aria-label="Station"><option value="">All stations</option>${stations.map(s=>`<option>${s}</option>`).join('')}</select>
      <select id="outcomeFilter" aria-label="Skill versus original rule"><option value="all">All outcomes</option><option value="win">More matches</option><option value="loss">Fewer matches</option><option value="tie">Same count</option></select></div>
      <div id="routeSummary" aria-live="polite"></div>
      <div class="pagination"><button class="icon" data-act="page-prev" aria-label="Previous page">${icon('chevron-left')}</button>
      <select id="routePage" aria-label="Page"></select><button class="icon" data-act="page-next" aria-label="Next page">${icon('chevron-right')}</button></div>
      <table id="routesTable"><thead><tr><th>Route</th><th>Nearest</th><th>Original</th><th>Skill</th><th>Δ</th></tr></thead><tbody></tbody></table>`+
    note(`The shortlist held up to ${world.packet.candidates} stops. It omitted the recorded next stop on ${number(t.decisions-t.covered)} decisions. Those decisions count as misses.`)+
    action('gallery','Replay holdout decisions'))
  $('stationFilter').onchange=$('outcomeFilter').onchange=()=>pageRoutes(0)
  $('routePage').onchange=()=>pageRoutes(+$('routePage').value)
  pageRoutes(0)
}
function pageRoutes(page){
  const station=$('stationFilter').value, outcome=$('outcomeFilter').value
  const rows=test.routes.filter(r=>{
    if(station && r.station!==station)return false
    const delta=r.inherited-r.wave1
    return outcome==='all' || outcome===(delta>0?'win':delta<0?'loss':'tie')
  })
  const pages=Math.max(1,Math.ceil(rows.length/pageSize))
  page=Math.max(0,Math.min(pages-1,page))
  const first=page*pageSize
  $('routeSummary').textContent=rows.length?`${number(first+1)}–${number(Math.min(first+pageSize,rows.length))} of ${number(rows.length)} routes`:'No routes match these filters.'
  $('routePage').innerHTML=Array.from({length:pages},(_,i)=>`<option value="${i}">Page ${i+1} of ${pages}</option>`).join('')
  $('routePage').value=page
  modal.querySelector('[data-act="page-prev"]').disabled=page===0
  modal.querySelector('[data-act="page-next"]').disabled=page===pages-1
  $('routesTable').querySelector('tbody').innerHTML=rows.slice(first,first+pageSize).map(r=>{
    const delta=r.inherited-r.wave1
    return `<tr><th scope="row">${r.station}<small>${short(r.id)}</small></th><td>${r.baseline}/${r.decisions}</td><td>${r.wave1}/${r.decisions}</td><td>${r.inherited}/${r.decisions}</td><td class="${delta>0?'gain':delta<0?'loss':''}">${signed(delta)}</td></tr>`
  }).join('')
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
  dialog('Using Heirloom Worlds',desc(`Follow a recorded Amazon decision, inspect what the model learned from ${number(world.packet.routes)} routes, then reveal a precomputed test on ${number(world.holdout)} different routes.`)+
    label('Explore')+desc('Select a stop to see the evidence. Drag the map to pan. Choose a path and press play or scrub the timeline. The clock shows estimated time from the current stop. Speed changes playback only.')+
    label('Read the scores')+desc('Nearest stop uses estimated travel time. The original rule adds 300 seconds to the score for switching known zones. The skill ranks a shortlist of remaining stops. A match requires the same next stop as the recorded sequence.')+
    label('Review and approve')+desc('Compare model inputs on a miss, review the trees and approve the version to see the held-out scores. Reset returns to the first decision and clears the approval.')+
    label('Dream Engine')+desc('Explore missed stops, flag questions for review and give a new planner a reversible skill. Reset clears the planner and review flags.')+
    note('The map is schematic. These records give no driver explanation or measure of delivery quality.')+action('sources','View the data license'))
}
async function handle(a){
  if(!world||busy)return
  if(a==='dream'){
    pause()
    await dream.open()
    return
  }
  if(a==='reset')dream.reset()
  if(a.startsWith('step')||a.startsWith('case-')||a==='reset')dream.close()
  if(a.startsWith('step'))return go(+a.slice(4))
  if(a.startsWith('case-')){
    modal.close()
    if(step===3)step=0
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
    case 'features':inspectModel();break
    case 'same-zone':sameZone();break
    case 'zone-gain':case 'zone-loss':
      setScene(test.cases.find(c=>withinZone(c) && c.gain===(a==='zone-gain')),'inherited')
      paint();routeButton();inspectModel(a==='zone-loss');break
    case 'failure':
      setScene(test.cases.find(c=>!c.gain),'inherited')
      paint();routeButton();inspectModel(true);break
    case 'page-prev':pageRoutes(+$('routePage').value-1);break
    case 'page-next':pageRoutes(+$('routePage').value+1);break
    case 'routes':dialog('Replay a path',context()+desc('Estimates use the published travel matrix. Only the driver’s next stop was observed.')+
      button('view-actual','Recorded · '+scene.actual[0],'truck','secondary')+optionCard('baseline')+optionCard('inherited')+
      action('features','Compare model inputs')+action('gallery','Choose a different decision'));break
    case 'log':save('heirloom-evaluation.json',{skill:world.packet,totals:test.totals,within_zone:test.zone_check,receipt:test.receipt,routes:test.routes.map(({id,station,date,...metrics})=>metrics),credit:world.credit,license:'https://creativecommons.org/licenses/by-nc/4.0/',source:'https://registry.opendata.aws/amazon-last-mile-challenges/'});break
    case 'transfer':
      busy=true
      $('lab').setAttribute('aria-busy','true')
      const approve=$('lab').querySelector('[data-act="transfer"]')
      const original=approve.innerHTML
      approve.textContent='Checking the skill…'
      try{
        if(!test)test=await request('transfer',{approval:world.packet.version})
        go(4)
      }finally{
        approve.innerHTML=original
        $('lab').removeAttribute('aria-busy')
        busy=false
      }
      break
    case 'receipt':save('heirloom-future-agi.json',test.receipt);break
    case 'reaudit':{
      const progress=$('auditState')
      const trigger=modal.querySelector('[data-act="reaudit"]')
      trigger.disabled=true
      progress.textContent='Scoring all four policies offline. This can take a minute.'
      try{
        const r=await request('audit',{approval:world.packet.version})
        progress.textContent='Verified '+number(r.counts.decisions)+' decisions against the saved results. All four policies matched their recorded totals.'
      }catch(err){progress.textContent=err.message}
      finally{trigger.disabled=false}
      break
    }
    case 'share':dialog('Share one evaluation?',desc('Send aggregate holdout counts for one branch to your configured Future AGI project. Route IDs, locations and stop codes stay local.')+
      button('send-baseline','Send nearest-stop counts','cloud-upload','secondary')+button('send-inherited','Send inherited counts','cloud-upload','secondary'));break
    case 'send-baseline':case 'send-inherited':{
      busy=true
      try{
        const r=await request('export',{approval:world.packet.version,confirm:true,branch:a.slice(5)})
        dialog('Future AGI',desc(escapeText(r.message)))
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
  const dreamLink=()=>['#dream','#search','#lessons','#arena','#trials'].includes(location.hash)
  if(dreamLink())await handle('dream')
  window.addEventListener('hashchange',()=>{
    if(dreamLink())handle('dream')
    else if(!$('dream').hidden)handle('step'+step)
  })
}catch(err){
  $('lab').textContent='Could not load the world. '+err.message
  console.error(err)
}
