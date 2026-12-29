import {compileCity,atTime,nextMiss,locateDecision} from './replay.js'
import {createScape} from './scape.js'
import {createPlan} from './plan.js'

const $=id=>document.getElementById(id)
const canvas=$('city'), routes=$('routes'), scrub=$('scrub'), tag=$('tag')
const cameras=[...document.querySelectorAll('[data-camera]')]
const speeds=[1,2,4,8,.5]
const reduced=matchMedia('(prefers-reduced-motion: reduce)')
const webgl=!!canvas.getContext('webgl2',{antialias:true,alpha:false})
let catalog, city, renderer, loading, mode='orbit', playing=false, speed=0
let seconds=0, index=-1, last=0, night=0, target=0, selected=-1
const label=i=>catalog.routes[i][0]+' · Route '+String(i+1).padStart(4,'0')
const show=(el,text)=>{if(el.textContent!==text)el.textContent=text}

async function request(path,signal){
  const response=await fetch('/api/city'+path,{signal})
  if(!response.ok)throw Error('Replay unavailable')
  return response.json()
}
function camera(name,manual=false){
  mode=name==='reset'?'orbit':name
  for(const b of cameras)b.setAttribute('aria-pressed',String(b.dataset.camera===mode))
  if(!manual)renderer?.camera(name)
}
function play(value){
  playing=value
  last=performance.now()
  $('play').setAttribute('aria-pressed',String(playing))
  $('play').setAttribute('aria-label',playing?'Pause':'Play')
}
function toggle(){
  if(!city || loading)return
  if(seconds===city.duration)seek(0)
  play(!playing)
}
function seek(i){
  if(!city || loading || !Number.isInteger(i) || i<0 || i>=city.stops.length)return
  play(false)
  seconds=city.times[i]
  if(mode==='orbit')camera('orbit')
  sync(i)
}
function sync(i){
  const s=city.stops[i], next=city.stops[i+1]
  index=i
  scrub.value=i
  scrub.style.setProperty('--progress',(100*i/(city.stops.length-1))+'%')
  const pos=(i+1)+' / '+city.stops.length
  show($('position'),pos)
  const name=(i?'Stop ':'Depot ')+s.code
  show($('stopName'),name)
  scrub.setAttribute('aria-valuetext',name+' · '+pos)
  show($('zone'),i?(s.zone?'Zone '+s.zone:'Zone unavailable'):catalog.routes[selected][0])
  const miss=next && next.code!==s.proposal
  show($('insight'),!next?'End of recorded route':miss?
    'Planner '+s.proposal+' · Recorded '+next.code:'Planner matched '+s.proposal)
  $('insight').classList.toggle('miss',!!miss)
  $('insight').title=s.ask?'Flagged for expert review':s.expanded?'Expanded search':'Standard search'
  show($('decision'),!next?'End of recorded route.':
    name+' · '+(s.expanded?'The planner expanded its search.':'The planner used the original shortlist.')+
    (s.ask?' It flagged this decision for review.':' It did not request review.')+
    ' Replay uses the frozen 5% review target.')
  show($('tagText'),s.ask?'Ask expert':name)
  tag.classList.toggle('ask',!!s.ask)
  $('jump').disabled=nextMiss(city,i)<0
  $('next').disabled=!next
  $('prev').disabled=i===0
  const url=new URL(location.href)
  url.searchParams.delete('decision')
  url.searchParams.set('route',selected+1)
  url.searchParams.set('stop',i+1)
  history.replaceState(null,'',url)
}

function tick(now){
  requestAnimationFrame(tick)
  if(!city || loading || document.hidden)return
  const dt=Math.max(0,Math.min(.18,(now-last)/1000))
  last=now
  if(playing){
    seconds=Math.min(city.duration,seconds+dt*speeds[speed])
    if(seconds===city.duration)play(false)
  }
  night=reduced.matches?target:night+Math.sign(target-night)*Math.min(dt*1.6,Math.abs(target-night))
  const frame=atTime(city,seconds)
  if(index!==frame.index)sync(frame.index)
  show($('status'),playing?'Playing':seconds===city.duration?'Complete':'Paused')
  const marker=renderer.draw({...frame,night,playing})
  tag.hidden=!marker.visible || marker.y<48
  if(!tag.hidden)tag.style.transform='translate('+marker.x+'px,'+marker.y+'px)'
}

function busy(message){
  $('loading').hidden=!message
  show($('loading'),message)
  $('viewport').setAttribute('aria-busy',String(!!message))
}
async function load(i,start=0){
  play(false)
  loading?.abort()
  const ticket=loading=new AbortController()
  busy('Building the city…')
  try{
    const packet=await request('/'+i,ticket.signal)
    if(loading!==ticket)return
    if(packet.version!==catalog.version || packet.number!==i || packet.rows.length!==catalog.routes[i][2])
      throw Error('Route version mismatch')
    const data=compileCity(packet)
    renderer?.dispose()
    renderer=(webgl?createScape:createPlan)(canvas,data,seek,()=>camera('orbit',true))
    city=data
    selected=i
    routes.value=String(i)
    scrub.max=city.stops.length-1
    const matches=city.stops.filter((s,j)=>s.proposal && s.proposal===city.stops[j+1].code).length
    show($('sourceDetail'),label(i)+' · '+catalog.routes[i][1]+'. The Wave 4 planner matched '+matches+
      ' of '+(city.stops.length-1)+' recorded decisions. It flagged '+city.stops.filter(s=>s.ask).length+
      ' for expert review. A different stop does not prove a delivery error.')
    loading=null
    camera('reset')
    seek(city.times[start]===undefined?0:start)
    busy('')
  }catch(error){
    if(loading!==ticket)return
    loading=null
    routes.value=String(selected)
    busy('Could not load this route. Select another route or reload.')
  }
}

$('play').onclick=toggle
$('prev').onclick=()=>seek(index-1)
$('next').onclick=()=>seek(index+1)
$('jump').onclick=()=>{if(city)seek(nextMiss(city,index))}
$('speed').onclick=()=>{
  speed=(speed+1)%speeds.length
  show($('speed'),speeds[speed]+'×')
  $('speed').setAttribute('aria-label','Playback speed '+speeds[speed]+'×')
}
scrub.oninput=()=>seek(scrub.valueAsNumber)
routes.onchange=()=>load(Number(routes.value))
$('sources').onclick=()=>{play(false);$('info').showModal()}
$('closeInfo').onclick=()=>$('info').close()
$('night').onclick=()=>{
  target=1-target
  $('night').setAttribute('aria-pressed',String(!!target))
  $('night').setAttribute('aria-label',target?'Day view':'Night view')
}
for(const b of cameras)b.onclick=()=>camera(b.dataset.camera)
$('zoomIn').onclick=()=>renderer?.zoom(1.25)
$('zoomOut').onclick=()=>renderer?.zoom(.8)
$('reset').onclick=()=>camera('reset')
document.addEventListener('keydown',e=>{
  if(e.altKey || e.ctrlKey || e.metaKey || $('info').open || e.target.matches('input,select'))return
  if(e.code==='Space' && !e.target.matches('button,a'))toggle()
  else if(e.key==='ArrowLeft')seek(index-1)
  else if(e.key==='ArrowRight')seek(index+1)
  else if(e.key==='+' || e.key==='=')$('zoomIn').click()
  else if(e.key==='-')$('zoomOut').click()
  else return
  e.preventDefault()
})
document.addEventListener('visibilitychange',()=>{if(document.hidden)play(false)})
canvas.addEventListener('webglcontextlost',e=>{
  e.preventDefault();play(false);busy('Restoring the city…')
})
canvas.addEventListener('webglcontextrestored',()=>busy(''))
window.addEventListener('pagehide',e=>{if(!e.persisted)renderer?.dispose()})

async function start(){
  if(!webgl){
    cameras[0].querySelector('span').textContent='Map'
    cameras[0].setAttribute('aria-label','Map')
    cameras[0].title='Map'
    $('city').setAttribute('aria-label','Illustrative 2D map showing the recorded stop sequence')
    show($('navigation'),'Drag to pan and use + or − to zoom. Choose Follow to track the van or Overview to see the route.')
    document.querySelector('.caption').textContent='2D fallback · WebGL2 unavailable · Illustrative streets'
  }
  catalog=await request('')
  const query=new URLSearchParams(location.search)
  const n=Number(query.get('route'))-1
  const list=document.createDocumentFragment()
  catalog.routes.forEach((_,i)=>list.append(new Option(label(i),String(i))))
  routes.replaceChildren(list)
  if(query.has('decision')){
    const decision=locateDecision(catalog.routes,Number(query.get('decision'))-1)
    if(decision)await load(decision.route,decision.stop)
    else busy('Decision unavailable. Choose a route to start the replay.')
  }else await load(catalog.routes[n]?n:660,Number(query.get('stop'))-1)
  requestAnimationFrame(tick)
}
start().catch(()=>busy('City evidence unavailable. Reload or return to the lab.'))
