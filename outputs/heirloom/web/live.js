import {compileCity} from './replay.js'
import {createLiveScene} from './live-scene.js'

const $=id=>document.getElementById(id)
const icon=name=>'<svg aria-hidden="true"><use href="/assets/icons.svg#'+name+'"/></svg>'
const reduced=matchMedia('(prefers-reduced-motion: reduce)')
const scene=createLiveScene($('liveMap'),inspect)
const query=new URLSearchParams(location.search)
let shift,city,night=false,busy=false,auto=false,moving=false,frame,timer,toast,progress=0
let pausedForHelp=false, notes=[]
const active=()=>shift.lanes.at(-1)
const paired=()=>shift.lanes.length===2
const done=()=>active().target===null
const total=()=>shift.rows.length-1
const used=lane=>lane.visited.length-1
const effectName=k=>({local:'Within-zone skill',boundary:'Zone boundary skill',operator:'Your choice'})[k]||shift.cues[k]||'Base planner'
const time=s=>s<60?Math.round(s*10)/10+'s':s<3600?Math.floor(s/60)+'m '+Math.floor(s%60)+'s':Math.floor(s/3600)+'h '+Math.floor(s/60%60)+'m'
const routeLabel=n=>String(n).padStart(4,'0')
const agent=i=>paired()?(i===0?'Original AI':'Successor AI'):'Apprentice AI'
const stopLabel=(c)=>'<b>'+c.code+'</b><small>'+time(c.travel)+'</small>'
const parcelLabel=n=>n+(n===1?' parcel':' parcels')
const transition=(lane,code)=>lane.current+icon('arrow-right')+code
const metric=(a,b)=>'<div class="metric"><span>'+a+'</span><b>'+b+'</b></div>'
const path=codes=>'<div class="path">'+codes.slice(0,6).map(c=>'<b>'+c+'</b>').join(icon('arrow-right'))+(codes.length>6?' …':'')+'</div>'
const button=(id,label,primary=false)=>'<button id="'+id+'" class="'+(primary?'primary':'')+'">'+label+'</button>'
const row=(...buttons)=>'<div class="row">'+buttons.join('')+'</div>'
const show=(id,visible)=>{$(id).hidden=!visible}
const html=(id,value)=>{$(id).innerHTML=value}
const text=(id,value)=>{$(id).textContent=value}
const watch=(id,fn)=>{if($(id))$(id).onclick=fn}

async function request(suffix='',payload=null){
  const res=await fetch('/api/dispatch'+suffix,payload?{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(payload)}:{})
  const data=await res.json()
  if(!res.ok)throw Error(data.error||'Unable to update this shift.')
  return data
}
function message(value){
  clearTimeout(toast)
  text('floating',value)
  show('floating',!!value)
  if(value)toast=setTimeout(()=>show('floating',false),3700)
}
function failure(err){
  stop()
  $('sheet').close()
  text('notice',err.message+'  Restart the route to reconnect.')
  show('notice',true)
}
function controls(){
  const locked=busy||!shift
  const end=shift&&done()
  for(const id of ['route','pair','restart','book','left','right','run'])
    $(id).disabled=locked&&id!=='restart'
  $('restart').disabled=busy
  for(const id of ['step','finish','coach','hold','ask'])$(id).disabled=locked||end
  if(!shift)return
  const lane=active()
  $('hold').disabled=locked||end||lane.visited.length===total()
  $('run').setAttribute('aria-pressed',String(auto))
  document.body.classList.toggle('running',moving||auto)
  html('run',end?icon('rotate-ccw')+'New shift':auto||moving?icon('pause')+'Pause AI':icon('sparkles')+(used(lane)?'Resume AI':'Run AI'))
  $('pair').setAttribute('aria-pressed',String(paired()))
  $('pair').title=paired()?'Continue with the successor only':active().rule?'Compare this lesson against the original AI':'Fork the current state and give the successor two skills'
  $('pair').querySelector('span').textContent=paired()?'Solo world':'Parallel Worlds'
}
function laneView(l,override){
  const target=override||l.target
  return {current:l.current,visited:l.visited,target,alternatives:l.choices.filter(c=>c.code!==target).map(c=>c.code),held:l.held}
}
function draw(override){
  scene.setState(city,shift.lanes.map((l,i)=>laneView(l,i===shift.lanes.length-1?override:null)))
  progress=0
  scene.draw(0,night)
}
function paint(){
  const l=active(), first=shift.lanes[0], twin=paired(), end=done()
  document.body.classList.toggle('paired',twin)
  show('right',twin)
  show('split',twin)
  shift.lanes.forEach((lane,i)=>{
    html(i?'right':'left','<i></i>'+agent(i)+'<b>'+(end?'Done':transition(lane,lane.target))+
       '</b><small>'+(used(lane)?time(lane.travel+lane.service)+' planned':lane.count+' stops ranked')+'</small>')
  })
  html('progress',icon('package')+'<b>'+used(l)+' / '+total()+' stops</b><progress aria-label="Stops served" max="'+total()+'" value="'+used(l)+'"></progress><span>'+l.parcels+' / '+shift.packages+' parcels</span>')
  show('hold',!end)
  show('coach',!end)
  $('hold').dataset.held=!!l.held
  html('hold',l.held?icon('refresh-ccw')+'Release '+l.held:icon('pause')+'Hold '+(l.target||''))
  html('coach',icon('graduation-cap')+(l.rule?'Your rule':l.choices.length===1?'Final stop':'Teach AI'))
  const forked=twin&&first.target!==l.target
  const label=l.rule?.startsWith('discovered/')?'Discovered rule':l.rule?.startsWith('trial/')?'Interview lesson':l.rule?shift.cues[l.rule]:l.skills?'2 skills inherited':'LightGBM'
  text('phase',end?'Shift complete · simulated':pausedForHelp?'Close call · AI paused':l.held?'On hold · '+l.held:
    (auto?'AI dispatching':'Live simulation')+' · '+label+' · '+l.count+' ranked')
  text('headline',end?'All '+total()+' stops served.':pausedForHelp?'Which stop would you choose?':
    l.held?'Rerouted to '+l.target+'.':forked?'Two plans. '+first.target+' or '+l.target+'?':
    twin?'Both AIs choose '+l.target+'.':l.effect?'The rule picks '+l.target+'.':'The AI picks '+l.target+' next.')
  if(end){
    const delta=Math.round((l.travel-first.travel)*10)/10
    text('choices',twin?(delta?'Successor planned '+time(Math.abs(delta))+(delta>0?' more':' less')+' travel.':'Both plans use the same travel time.'):
      time(l.travel)+' travel · '+time(l.service)+' planned service')

  }else{
    html('choices',l.choices.map((c,i)=>'<button data-tip="'+i+'" title="Inspect '+c.code+'">'+stopLabel(c)+'</button>').join('')+
      '<small>est. drive</small>')
    for(const b of $('choices').querySelectorAll('button'))b.onclick=()=>inspect(shift.lanes.length-1,l.choices[+b.dataset.tip].code)
  }
  html('foot',end?button('result',twin?'Compare the plans →':'See the shift →'):l.rule||l.skills?
    (/^(trial|discovered)\//.test(l.effect)?'Lesson applied':l.effect?effectName(l.effect):'Skills ready')+' · '+button('revoke','Revoke '+(l.rule?'rule':'skills')):
    twin?button('inherit',Object.keys(shift.cues).some(k=>/^(trial|discovered)\//.test(k))?'Try two Dream skills':'Inherit skills again'):'Tap a pin to redirect the AI · '+button('why','Why this stop?'))
  watch('why',()=>inspect(shift.lanes.length-1,l.target))
  watch('revoke',()=>change('revoke',{},'Removed for future decisions. Past stops stay visited.'))
  watch('inherit',()=>change('inherit',{},'Two skills transferred to the successor.'))
  watch('result',journal)
  controls()
  draw()
}
function stop(){
  clearTimeout(timer)
  cancelAnimationFrame(frame)
  auto=moving=false
  if(progress){progress=0;scene.draw(0,night)}
  if(shift)controls()
}
function modal(topic,question,body){
  const interrupted=auto||moving
  stop()
  if(interrupted)paint()
  text('topic',topic)
  html('content','<h2 id="question">'+question+'</h2>'+body)
  $('sheet').showModal()
  $('sheet').scrollTop=0
}
function post(action,fields={}){
  return request('',{session:shift.session,revision:shift.revision,action,...fields})
}
async function change(action,fields={},feedback=''){
  if(busy)return
  if(action!=='step'&&action!=='send')stop()
  busy=true
  $('sheet').close()
  controls()
  if(action==='finish')message('Planning the remaining stops…')
  try{
    const next=await post(action,fields)
    if(next.revision!==shift.revision+1||next.session!==shift.session)throw Error('Shift changed.')
    Object.assign(shift,next)
    pausedForHelp=false
    if(done())auto=false
    if(auto&&$('ask').checked&&active().close){
      auto=false
      pausedForHelp=true
      feedback='The two leaders are close. Choose a pin or let the AI decide.'
    }
    if(['fork','solo','teach'].includes(action))updateURL()
    paint()
    message(feedback)
    if(done())journal()
    else if(auto)timer=setTimeout(()=>move(true),1100)
  }catch(err){failure(err)}
  finally{busy=false;controls()}
}

function ranking(lane){
  const sorted=[...lane.choices].sort((a,b)=>b.score-a.score)
  const best=sorted[0]
  // A common multiplicative scale for the displayed raw model score gaps.
  return '<div class="ranking"><h3>AI ranking · '+lane.count+' considered</h3>'+
    sorted.map(c=>'<div class="rank"><b>'+c.code+'</b><div><i style="width:'+
      Math.max(3,100*Math.exp(c.score-best.score))+'%"></i></div><span>'+
      (c===best?'First':(c.score-best.score).toFixed(2))+'</span></div>').join('')+
    '<p class="detail">LightGBM weighs distance, route direction, workload and nearby stops. Bars show relative model preference. Numbers show gaps from the top score.</p>'+
    (lane.effect?'<p><b>'+effectName(lane.effect)+'</b> switched the plan from '+best.code+' to '+lane.target+'.</p>':'')+'</div>'
}
function inspect(index,code){
  if(busy)return
  const lane=shift.lanes[index], stop=lane.choices.find(c=>c.code===code)
  const editable=lane===active()
  if(code===lane.held){
    modal('Paused for one move',code+' is on hold.',
      '<p>The AI will consider it again after the next stop.</p>'+row(button('release','Release now',true)))
    watch('release',()=>change('release'))
    return
  }
  if(!stop)return
  modal(agent(index)+' · '+lane.current+' → '+code,
    code===lane.target?'The AI chose '+code+'.':'What if you send it to '+code+'?',
    '<div class="facts">'+metric('Estimated drive',time(stop.travel))+metric('Packages',stop.packages)+
    metric('Planned service',time(stop.service))+metric('Nearby stops within 90s',stop.neighbors)+'</div>'+
    ranking(lane)+
    '<p>'+(editable?'Change the next move and the AI replans from there.':'This is the comparison agent. Use the successor’s pins to change its next move.')+'</p>'+
    (editable?row(!lane.held&&lane.choices.length>1?button('skip','Hold for one move'):'',
      button('send','Send to '+code,true)):'')+
    (editable&&lane.choices[1]===stop&&!lane.rule?row(button('explain','Teach this preference')):''))
  watch('skip',()=>change('hold',{code}))
  watch('send',()=>move(false,code))
  watch('explain',coach)
  watch('release',()=>change('release'))
}
const cueValue=(key,c)=>({
  travel:time(c.travel),near:c.distance+' m',zone:c.same?'Same':'Other',load:c.packages+' pkg',
  service:time(c.service),next:time(c.onward),cluster:c.neighbors+' nearby',heading:c.heading.toFixed(2)
})[key]

function coach(){
  if(busy||done())return
  const l=active(),[a,b]=l.choices
  if(l.rule){
    modal('Your lesson',shift.cues[l.rule],'<p>When the runner-up fits this preference better than the AI’s first choice, the successor switches. This lesson lasts for this shift.</p>'+
      row(button('remove','Revoke rule'),button('keep','Keep rule',true)))
    watch('remove',()=>change('revoke'))
    watch('keep',()=>$('sheet').close())
    return
  }
  if(!b)return inspect(shift.lanes.length-1,a.code)
  modal('Expert interview · From '+l.current,'Why choose '+b.code+' over '+a.code+'?',
    '<p>The AI favors '+a.code+'. Pick a difference you would act on. We’ll test your idea before passing it on.</p>'+
    '<div class="facts">'+metric('First choice · '+a.code,time(a.travel)+' drive · '+parcelLabel(a.packages))+
    metric('Alternative · '+b.code,time(b.travel)+' drive · '+parcelLabel(b.packages))+'</div>'+
    b.cues.map(k=>'<button class="wide" data-cue="'+k+'">'+shift.cues[k]+'<span>'+cueValue(k,b)+' vs '+cueValue(k,a)+'</span></button>').join('')+
    row(button('missing','Something is missing'),button('agree','Keep '+a.code,true))+
    '<a class="interview" href="/discover.html" target="_blank" rel="noopener">Discover a new rule '+icon('arrow-right')+'</a>'+
    '<a class="interview" href="/interview.html" target="_blank" rel="noopener">Try the 12 preferences '+icon('arrow-right')+'</a>')
  for(const b of $('content').querySelectorAll('[data-cue]'))b.onclick=()=>forecast(b.dataset.cue)
  watch('agree',()=>move())
  watch('missing',()=>{
    modal('Open question','What would you check?',
      '<p>If the manifest lacks a fact, leave a question for review. It stays in this tab until you restart. The AI will not use an unverified answer.</p>'+
      '<textarea id="note" rows="3" maxlength="300" aria-label="Question for a dispatcher" placeholder="Describe the missing information. Avoid personal details."></textarea>'+
      row(button('save','Save question',true)))
    watch('save',()=>{
      const note=$('note').value.trim()
      if(!note)return $('note').focus()
      notes.push(l.current+' → '+a.code+' or '+b.code+' · '+note)
      $('sheet').close()
      message('Question added to the shift log. The plan is unchanged.')
    })
  })
}
function bars(before,after){
  const diff=Math.round((after.travel-before.travel)*10)/10
  const max=Math.max(before.travel,after.travel,1)
  return [before,after].map((p,i)=>'<div class="'+(i?'orange':'blue')+'">'+
    metric(i?'Successor':'Original',time(p.travel)+' travel')+
    '<div class="bar" style="width:'+100*p.travel/max+'%"></div>'+path(p.path)+'</div>').join('')+
    '<p><b>'+(diff?'Successor plans '+time(Math.abs(diff))+(diff<0?' less':' more')+' travel.':'Same planned travel time.')+
    '</b> Same remaining workload. These are estimates.</p>'
}
async function forecast(cue){
  if(busy)return
  const l=active(),[a,b]=l.choices
  modal('Dream Engine','Testing both routes…','<p>Each planner is choosing its own stops from '+l.current+' onward.</p>')
  busy=true
  controls()
  try{
    const r=await post('try',{cue})
    if(!$('sheet').open||r.revision!==shift.revision)return
    modal('Dream Engine · '+shift.cues[cue],a.code+' or '+b.code+' first?',
      bars(r.before,r.after)+'<p class="detail">The successor would favor “'+shift.cues[cue]+'” between its two finalists. It switches '+r.after.changes+' times. Applying it starts two worlds from '+l.current+' and replaces any previous comparison. This is a local experiment.</p>'+
      (cue==='travel'&&!l.skills?'<div id="bounds"></div>':'')+
      row(button('revise','Try another'),button('learn','Test in parallel',true)))
    if($('bounds'))showStudy($('bounds'),'shorter')
    watch('revise',coach)
    watch('learn',()=>change('teach',{cue},'Your lesson is active in the successor’s world.'))
  }catch(err){failure(err)}
  finally{busy=false;controls()}
}
async function showStudy(box,key){
  try{
    const report=await request('/study')
    if(!box.isConnected)return
    const results=report.routes.map(r=>({...r,delta:Math.round((r[key]-r.base)*10)/10}))
    const less=results.filter(r=>r.delta<0).length, more=results.filter(r=>r.delta>0).length
    box.innerHTML='<h3>'+(key==='dream'?'Two inherited skills':'Shorter drive')+' · From the depot</h3>'+
      '<div class="matrix">'+results.map(r=>'<button aria-label="Route '+r.route+'" data-route="'+r.route+
      '" class="'+(r.delta<0?'less':r.delta>0?'more':'')+'">'+(r.delta<0?'↓':r.delta>0?'↑':'=')+'</button>').join('')+'</div>'+
      metric(less+' shorter · '+more+' longer'+(less+more<results.length?' · '+(results.length-less-more)+' tied':''),'16 simulations')+
      '<div class="case"></div><p class="detail">Each square is a separate depot start against the base AI. Tap one to inspect it. Future AGI checked stops and estimates offline.</p>'
    const sample=box.querySelector('.case')
    for(const item of box.querySelectorAll('[data-route]'))item.onclick=()=>{
      const r=results.find(r=>r.route===+item.dataset.route)
      for(const b of box.querySelectorAll('[data-route]'))b.setAttribute('aria-pressed',String(b===item))
      sample.innerHTML=metric('Route '+routeLabel(r.route)+' · '+r.stops+' stops',r.delta?time(Math.abs(r.delta))+(r.delta<0?' less travel':' more travel'):'Same travel')+
        '<a href="/live.html?route='+r.route+(key==='dream'?'&pair=1':'')+'" target="_blank" rel="noopener">Open a fresh shift ↗</a>'
    }
  }catch{box.textContent='Route comparison unavailable. Your current shift is unchanged.'}
}
function journal(){
  if(!shift||busy&&!done())return
  const l=active(),twin=paired(),end=done()
  const summaries=shift.lanes.map((lane,i)=>{
    const codes=lane.visited
    const rule=lane.rule?shift.cues[lane.rule]:''
    return '<h3>'+agent(i)+'</h3>'+path(codes.slice(-6))+
      metric('Planned travel',time(lane.travel))+metric('Planned service',time(lane.service))+
      metric('Parcels served',lane.parcels+' / '+shift.packages)+
      (end?'':metric('Stops ranked now',lane.count))+
      metric('Active skills',[lane.skills?'Within zone + boundary':'',rule].filter(Boolean).join(' · ')||'Base planner')+
      '<details><summary>Decision log · '+lane.history.length+'</summary>'+
      lane.history.slice().reverse().map(h=>metric(h.start+' → '+h.end+(h.held?' · held '+h.held:''),effectName(h.effect)+' · '+time(h.travel))).join('')+'</details>'
  }).join('')
  const diff=twin?Math.round((l.travel-shift.lanes[0].travel)*10)/10:0
  modal(shift.station+' · Route '+routeLabel(shift.route),end?'Every stop visited once.':'Who is choosing the stops?',
    (end?'<p>'+shift.packages+' parcels served in simulation.'+(twin?' The successor planned '+(diff?time(Math.abs(diff))+(diff<0?' less':' more'):'the same')+' travel.':'')+'</p>':'')+
    (end?routeSummary():'')+
    '<details '+(end?'':'open')+'><summary>LightGBM · '+shift.trees+' trees</summary><p>The AI ranks up to 12 unvisited stops using 24 features. After each move it starts from its own position. It never sees the recorded order.</p>'+
    '<p>The two Dream skills use learned models. An interview trial compares the original planner with the same planner plus one approved preference. That preference can only reorder the top two.</p></details>'+
    (!end?row(button('askMode',$('ask').checked?'Stop asking on close calls':'Ask me on close calls')):'')+
    (notes.length?'<h3>Unresolved questions</h3><p id="notes"></p>':'')+summaries+
    '<div id="study"></div>'+
    '<p class="detail">The optional close-call prompt uses a score gap below 0.5. The clock adds estimated travel and planned service from the manifest. It excludes a return to the depot. Fast-forward computes all remaining choices. Data, scores and your decisions stay local.</p>'+
    '<h3>Historical evidence</h3><p>Explore the archived benchmark separately. These runs measure agreement with recorded stops.</p>'+
    row('<a href="/world.html?route='+shift.route+'&stop=1" target="_blank" rel="noopener">Recorded route ↗</a>',
        '<a href="/parallel.html?skill=3" target="_blank" rel="noopener">Counterexamples ↗</a>')+
    '<p class="detail">Adapted from the <a href="https://registry.opendata.aws/amazon-last-mile-challenges/">2021 Amazon Last Mile Routing Research Challenge Dataset</a>. © Amazon.com, Inc. or its affiliates. All Rights Reserved. <a href="https://creativecommons.org/licenses/by-nc/4.0/">CC BY-NC 4.0</a>. Streets and van motion are illustrative. No vehicle is controlled.</p>')
  if(notes.length)text('notes',notes.join('\n'))
  showStudy($('study'),'dream')
  watch('askMode',()=>{$('ask').checked=!$('ask').checked;$('sheet').close();message($('ask').checked?'AI will ask for help on close calls.':'AI will run through close calls.')})
}

watch('night',()=>{
  night=!night
  $('night').setAttribute('aria-pressed',String(night))
  scene.draw(progress,night)
})
watch('zoomIn',()=>scene.zoom(1.3))
watch('zoomOut',()=>scene.zoom(1/1.3))
watch('reset',()=>scene.reset())
watch('close',()=>$('sheet').close())
watch('book',journal)
watch('left',journal)
watch('right',journal)
watch('coach',coach)
watch('run',()=>{
  if(done())return open(shift.route,paired())
  if(auto||moving){stop();paint();message('AI paused before the next stop.')}
  else move(true)
})
watch('hold',()=>active().held?change('release'):change('hold',{code:active().target}))
watch('step',()=>move())
watch('finish',()=>change('finish'))
watch('restart',()=>open(shift?.route||1415,shift&&paired()))
watch('pair',()=>{
  if(done())return open(shift.route,!paired())
  change(paired()?'solo':'fork',{},paired()?'Continuing with the successor.':
    active().rule?'Comparing your lesson from here.':'The successor inherited two planning skills.')
})
$('route').onchange=()=>open($('route').value,paired())
document.addEventListener('visibilitychange',()=>{if(document.hidden&&(moving||auto)){stop();paint()}})
window.addEventListener('pagehide',e=>{if(!e.persisted){stop();scene.dispose()}})
function move(loop=false,manual=null){
  if(busy||done())return
  stop()
  auto=loop
  moving=true
  pausedForHelp=false
  $('sheet').close()
  if(manual){
    draw(manual)
    text('headline','You chose '+manual+'.')
    html(paired()?'right':'left','<i></i>Your call<b>'+transition(active(),manual)+'</b>')
  }
  text('phase',manual?'Your dispatch · '+manual:'AI dispatching · '+active().target)
  controls()
  const start=performance.now()
  function tick(now){
    const t=Math.max(0,Math.min(1,(now-start)/(reduced.matches?300:1350)))
    progress=reduced.matches?0:t
    scene.draw(progress,night)
    if(t<1)frame=requestAnimationFrame(tick)
    else{
      moving=false
      change(manual?'send':'step',manual?{code:manual}:{})
    }
  }
  frame=requestAnimationFrame(tick)
}
function updateURL(){
  history.replaceState(null,'','/live.html?route='+shift.route+(paired()?'&pair=1':''))
}
async function open(route,pair,transfer=false){
  if(busy)return
  stop()
  busy=true
  controls()
  $('sheet').close()
  notes=[]
  $('content').replaceChildren()
  pausedForHelp=false
  show('notice',true)
  text('notice','Planning from the depot…')
  try{
    if(transfer){
      const body=sessionStorage.getItem('heirloom.handoff')
      sessionStorage.removeItem('heirloom.handoff')
      if(!body)throw Error('The trial link has expired. Return to the interview.')
      const expert=location.hash==='#expert'
      const discovered=expert||location.hash==='#discovery'
      const endpoint=expert?'/api/expert':discovered?'/api/discover':'/api/interview'
      const res=await fetch(endpoint,{method:'POST',headers:{'Content-Type':'application/json'},body})
      const next=await res.json()
      if(!res.ok||!next.lanes?.[1]?.rule?.startsWith(discovered?'discovered/':'trial/'))throw Error(next.error||'No approved lesson.')
      shift=next
    }else shift=await request('?route='+encodeURIComponent(route)+'&pair='+(pair?'1':'0'))
    city=compileCity({number:shift.route-1,rows:shift.rows})
    $('route').replaceChildren(...shift.routes.map(r=>new Option(r.station+' · '+routeLabel(r.route)+' · '+(r.count-1)+' stops',r.route)))
    $('route').value=shift.route
    updateURL()
    paint()
    show('notice',false)
    message(transfer?'Inherited · '+shift.cues[active().rule]:scene.mode==='2D'?'2D map · Live AI decisions':'Goal · Visit every stop once with less travel')
  }catch(err){failure(err)}
  finally{busy=false;controls()}
}

function routeSummary(){
  const points=new Map(city.stops.map(p=>[p.code,p]))
  const diagrams=shift.lanes.map((lane,i)=>{
    const color=paired()?(i?'#b54e13':'#2364ad'):'#0b6c4c'
    const coords=lane.visited.map(code=>points.get(code))
    const route=coords.map(p=>p.x+','+p.z).join(' ')
    const pin=(p,r)=>'<circle cx="'+p.x+'" cy="'+p.z+'" r="'+r+'" fill="'+color+'" stroke="white"/>'
    return '<figure><svg viewBox="-80 -80 160 160" aria-label="'+agent(i)+' path">'+
      '<polyline points="'+route+'" stroke="'+color+'" stroke-width="1.6"/>'+
      coords.map(p=>pin(p,1.7)).join('')+pin(coords[0],4)+pin(coords.at(-1),4)+'</svg>'+
      '<figcaption>'+agent(i)+'<br><b>'+time(lane.travel)+' travel</b></figcaption></figure>'
  }).join('')
  return '<div class="diagrams">'+diagrams+'</div>'
}
open(query.get('route')||1415,query.get('pair')==='1',['#succession','#discovery','#expert'].includes(location.hash))
