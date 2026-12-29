import {compileCity} from './replay.js'
import {branch} from './branch.js'
import {chosenStop,compareCues,counterexample,cueValues,skills} from './contrast.js'
import {createTwins} from './twins.js'
import {createFlatTwins} from './flat-twins.js'

const $=id=>document.getElementById(id)
const text=(id,value)=>{$(id).textContent=value}
const number=n=>n.toLocaleString('en-US')
const signed=n=>n>0?'+'+number(n):number(n)
const canvas=$('twins'), scrub=$('scrub')
const reduced=matchMedia('(prefers-reduced-motion: reduce)')
const speeds=[1,2,.5]
let run, departure, paired, city, renderer, three
let busy=false, failed=false, playing=false, night=false, progress=0, previous=0, speed=0
const inherited=()=>run?.phase==='inherited'
const routeName=c=>c.station+' · Route '+String(c.route+1).padStart(4,'0')+' · Step '+c.step

async function request(path,body){
  const response=await fetch('/api/'+path,body?{
    method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(body)
  }:{})
  const result=await response.json()
  if(!response.ok)throw Error(result.error||'Local evidence unavailable.')
  return result
}
function controls(){
  for(const id of ['skill','cases','prev','next','play','scrub','speed','evidence','zoomIn','zoomOut','reset','night'])
    $(id).disabled=busy||failed
  $('skill').disabled||=inherited()
  $('skill').title=inherited()?'Revoke the active skill before switching.':'Choose a skill to rehearse.'
  $('inherit').disabled=busy||failed||inherited()
  for(const id of ['counter','revoke'])$(id).disabled=busy||failed||!inherited()
}
function play(value){
  playing=value
  previous=performance.now()
  $('play').setAttribute('aria-pressed',String(value))
  $('play').setAttribute('aria-label',value?'Pause':'Play')
}
function setProgress(value){
  progress=value
  scrub.value=Math.round(value*1000)
  scrub.style.setProperty('--t',value*100+'%')
  scrub.setAttribute('aria-valuetext',Math.round(value*100)+'% of the simulated leg')
}
function toggle(){
  if(busy||failed)return
  if(progress===1)setProgress(0)
  play(!playing)
}
function tick(now){
  if(failed)return
  requestAnimationFrame(tick)
  if(!renderer||busy||document.hidden)return
  if(playing){
    const dt=Math.max(0,Math.min(180,now-previous))
    previous=now
    setProgress(Math.min(1,progress+dt*speeds[speed]/3600))
    if(progress===1)play(false)
  }
  renderer.draw(progress,night)
}
async function operation(message,task){
  if(busy||failed)return
  busy=true
  play(false)
  controls()
  $('loading').hidden=false
  text('loading',message)
  try{
    await task()
    $('loading').hidden=true
  }catch(error){
    failed=true
    text('loading',error.message+' ')
    const link=document.createElement('a')
    link.href=location.href
    link.textContent='Reload comparison'
    $('loading').append(link)
    text('status','Comparison stopped. Start a new rehearsal to continue.')
  }finally{
    busy=false
    controls()
  }
}
function describe(c,proposal){
  text('original',c.base)
  text('successor',proposal)
  text('recorded',c.actual)
  for(const [id,code] of [['leftVerdict',c.base],['rightVerdict',proposal]]){
    const match=code===c.actual
    text(id,match?'Matches record':'Differs')
    $(id).classList.toggle('match',match)
  }
  const active=inherited(), revoked=run.phase==='revoked'
  document.body.dataset.mode=active?c.kind:run.phase
  const fix=c.kind==='gain',loss=c.kind==='loss'
  const title=active?(fix?'The successor matches the record.':loss?
    'The rule breaks a match.':'Both planners miss the recorded stop.'):
    revoked?'Original choices restored.':'Should the successor inherit this rule?'
  text('headline',title)
  text('phase',active?(paired?'Paired case':'Skill active'):revoked?'Skill revoked':'Dispatch review')
  let status='Both planners recommend '+c.base+' from '+c.current+'. Test switching to '+c.alternative+' when all five conditions hold.'
  if(active){
    status='From '+c.current+', the rule switches '+c.base+' to '+proposal+'. '
    if(paired){
      const n=compareCues(paired,c,run.cues).length
      status+=n?(run.cues.length-n)+' of '+run.cues.length+' cues match the previous case.':
        'All '+run.cues.length+' cues match the previous case.'
    }else status+=fix?'Find a similar case where it fails.':loss?'Compare a case where it helps.':'The record goes to '+c.actual+'.'
  }else if(revoked)status='All '+number(run.trial.totals.restored)+' choices verified. Both planners propose '+c.base+' again.'
  text('status',status)
  $('inherit').querySelector('span').textContent=active?'Inherited':'Inherit skill'
  $('counter').querySelector('span').textContent=paired?'Back to first case':loss&&active?'Find a gain':'Find counterexample'
  $('counter').classList.toggle('primary',active&&!loss&&!paired)
  $('revoke').classList.toggle('emphasis',active&&loss)
  const t=run.trial?.totals
  text('impact',active?number(t.gains)+' gains · '+number(t.losses)+' losses · '+signed(t.inherited-t.base)+' net matches':
    revoked?'Trial ended · Reference planner unchanged':'Simulation only · Protected planner declined this rule')
  const link='/world.html?route='+(c.route+1)+'&stop='+c.step
  $('source').href=link
  $('back').href=link
  text('location',routeName(c))
  $('cases').value=String(c.row)
  text('position',number($('cases').selectedIndex+1)+' / '+number(run.rows.length))
  const url=new URL(location.href)
  url.search='?skill='+run.skill+'&decision='+(c.row+1)
  history.replaceState(null,'',url)
}
function render(animate){
  const c=departure,i=c.step-1
  const proposal=chosenStop(run,c)
  if(city.stops[i]?.code!==c.current||city.stops[i].proposal!==c.base||
      city.stops[i+1]?.code!==c.actual)throw Error('The route and skill evidence disagree.')
  const left=branch(city,i,c.base),right=branch(city,i,proposal)
  renderer.setCase(city,i,left,right,c.actual,c.alternative)
  setProgress(0)
  renderer.draw(progress,night)
  describe(c,proposal)
  play(animate&&!reduced.matches&&!document.hidden)
}
async function select(c,comparison=null){
  if(!c)throw Error('This departure is unavailable for this skill.')
  const packet=await request('city/'+c.route)
  if(packet.version!==run.cityVersion || packet.number!==c.route)throw Error('The route archive has changed.')
  city=compileCity(packet)
  departure=c
  paired=comparison
  render(inherited())
}
function loadSkill(skill,decision=null,version=null){
  return operation('Checking the route evidence…',async()=>{
    run=await request('parallel?skill='+encodeURIComponent(skill))
    if(skills[run.skill-1]?.version!==run.version || (version!==null&&version!==run.version))
      throw Error('The requested skill version is unavailable.')
    $('skill').value=run.skill
    const options=document.createDocumentFragment()
    for(const c of run.rows)options.append(new Option(routeName(c)+' · '+c.current,String(c.row)))
    $('cases').replaceChildren(options)
    const row=decision===null?run.pair.gain:Number(decision)-1
    await select(run.rows.find(c=>c.row===row))
  })
}
function apply(action){
  const inherit=action==='inherit'
  return operation(inherit?'Testing a fresh successor on 430,179 departures…':'Verifying every original choice…',async()=>{
    const result=await request('parallel',{session:run.session,revision:run.revision,approval:run.version,action})
    if(result.session!==run.session||result.revision!==run.revision+1||result.version!==run.version||
      result.phase!==(inherit?'inherited':'revoked'))throw Error('Unexpected trial response.')
    Object.assign(run,result)
    paired=null
    render(true)
  })
}
function browse(offset){
  const index=($('cases').selectedIndex+offset+run.rows.length)%run.rows.length
  operation('Opening departure…',()=>select(run.rows[index]))
}

function list(id,values){
  $(id).replaceChildren(...values.map(value=>{
    const li=document.createElement('li')
    li.textContent=value
    return li
  }))
}
function showEvidence(){
  play(false)
  const c=departure,{source,trial,screen,audit,validation,regression}=run
  text('story',routeName(c)+'. As dispatch lead, you decide whether to accept a planning rule. Starting from '+c.current+
    ', the original planner recommends '+c.base+' and the successor recommends '+chosenStop(run,c)+
    '. Each van illustrates one recommendation. The record shows '+c.actual+' came next. It cannot tell us why or which route would have delivered faster.')
  text('anchor','At '+source.station+' step '+source.step+', the planner proposed '+source.proposal+
    ' from '+source.current+'. The record shows '+source.recorded+'. This example stands in for an expert correction. The learner used training routes to find five conditions for switching to the other finalist. They apply when the planner keeps its original shortlist and has two distinct finalists.')
  list('conditions',run.conditions)
  text('safety','The validation gain of '+signed(screen.observed)+
    ' matches fell below the required margin of '+screen.margin.toFixed(1)+
    '. This local trial lets you see what accepting it would change. The reference planner stays untouched.')
  $('pairing').hidden=!paired
  $('cueDetails').open=false
  if(paired){
    const diffs=compareCues(paired,c,run.cues)
    text('pairText',routeName(paired)+' compared with '+routeName(c)+'. We searched other routes for '+
      (c.kind==='gain'?'a gain':'a loss')+' with the fewest differences across '+run.cues.length+
      ' cues. Ties favor the same station, then source order. '+
      (diffs.length?'Differing cues are listed in that order of routes.':'No recorded cue available to the rule separates these cases.'))
    list('differences',diffs.map(d=>d.name+' — '+(d.left?'yes':'no')+' / '+(d.right?'yes':'no')))
    text('firstStop','1 · '+paired.current)
    text('secondStop','2 · '+c.current)
    const table=$('cueRows')
    table.replaceChildren()
    for(const {name,left,right} of cueValues(paired,c,run.cues)){
      const row=table.insertRow()
      row.classList.toggle('diff',left!==right)
      for(const v of [name,left?'Yes':'No',right?'Yes':'No'])row.insertCell().textContent=v
    }
  }
  const table=$('scores')
  table.replaceChildren()
  for(const [name,t] of [['Validation',validation],['Regression',regression]]){
    const row=table.insertRow()
    for(const v of [name,number(t.gains),number(t.losses),number(t.neutral),signed(t.net)])row.insertCell().textContent=v
  }
  text('audit','Only '+number(regression.changed)+' of '+number(regression.decisions)+' historical decisions change under this rule. Browse those cases with the arrows. A gain adds a match and a loss removes one.'+
    (trial?' The isolated trial reproduced the full set of switches.'+(trial.restored?' Revocation restored every choice.':''):' These are frozen study results.'))
  text('versions','Skill '+run.skill+' · '+run.version+'\nOffline Future AGI Agent Learning Kit · '+audit.evaluator+
    ' · '+number(audit.comparisons)+' comparisons on the original three-skill bundle '+audit.bundle+
    '. The single-rule rehearsal runs locally in a fresh Python process with no historical answers supplied to it.')
  text('hashes','Audited bundle predictions · '+audit.sha256+(trial?'\nOriginal · '+trial.baseline_sha256+
    '\nInherited · '+trial.switches_sha256+(trial.restored?'\nRevoked · '+trial.revoked_sha256:''):''))
  text('help',(three?'Drag to orbit both views, Shift-drag to pan and pinch or scroll to zoom. ':'This browser is using the 2D map. ')+
    'Use + and − to zoom. Space plays both paths. Streets, buildings and timing are illustrative. Each path ends at one proposed stop. Revoke before changing skills. Reloading starts a fresh trial.')
  $('details').showModal()
  $('details').scrollTop=0
}

$('skill').onchange=()=>loadSkill($('skill').value)
$('cases').onchange=()=>browse(0)
$('next').onclick=()=>browse(1)
$('prev').onclick=()=>browse(-1)
$('inherit').onclick=()=>apply('inherit')
$('revoke').onclick=()=>apply('revoke')
$('counter').onclick=()=>operation('Comparing decisions on other routes…',()=>
  paired?select(paired):select(counterexample(departure,run.rows),departure))
$('play').onclick=toggle
$('speed').onclick=()=>{speed=(speed+1)%speeds.length;text('speed',speeds[speed]+'×')}
scrub.oninput=()=>{play(false);setProgress(scrub.valueAsNumber/1000)}
$('night').onclick=()=>{
  night=!night
  $('night').setAttribute('aria-pressed',String(night))
  $('night').setAttribute('aria-label',night?'Day view':'Night view')
}
$('zoomIn').onclick=()=>renderer.zoom(1.2)
$('zoomOut').onclick=()=>renderer.zoom(1/1.2)
$('reset').onclick=()=>renderer.reset()
$('evidence').onclick=showEvidence
$('close').onclick=()=>$('details').close()
document.addEventListener('visibilitychange',()=>{if(document.hidden)play(false)})
document.addEventListener('keydown',e=>{
  if(e.altKey||e.ctrlKey||e.metaKey||busy||failed||$('details').open||e.target.matches('input,select'))return
  if(e.code==='Space'&&!e.target.matches('button,a'))toggle()
  else if(e.key==='+'||e.key==='=')renderer.zoom(1.2)
  else if(e.key==='-')renderer.zoom(1/1.2)
  else if(e.key==='ArrowLeft')browse(-1)
  else if(e.key==='ArrowRight')browse(1)
  else return
  e.preventDefault()
})
window.addEventListener('pagehide',e=>{if(!e.persisted)renderer?.dispose()})

three=!!canvas.getContext('webgl2',{antialias:true})
renderer=(three?createTwins:createFlatTwins)(canvas)
if(!three)text('caption','2D fallback · Simulated paths · Recorded stop order')
const query=new URLSearchParams(location.search)
$('skill').replaceChildren(...skills.map((s,i)=>new Option('Skill '+(i+1)+' · '+s.name,String(i+1))))
loadSkill(query.get('skill')??'3',query.get('decision'),query.get('version'))
requestAnimationFrame(tick)
