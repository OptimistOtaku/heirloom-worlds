import * as T from './assets/three.module.min.js'
import {town} from './handoff-town.js'
import {deliveryVan} from './scape.js'

const $=id=>document.getElementById(id)
const matrix=[[0,657,691],[null,0,423],[null,304,0]]
let grant=null,actor,active=false,route=null,began=0,url
const map=$('map'),canvas=document.querySelector('canvas')
const scene=new T.Scene(),cam=new T.PerspectiveCamera(38,1,.1,180)
const renderer=new T.WebGLRenderer({antialias:true,canvas})
renderer.setPixelRatio(Math.min(2,devicePixelRatio))
scene.background=new T.Color(0xbedccc)
const sun=new T.DirectionalLight(0xffebd2,2.3)
sun.position.set(8,18,9)
const van=deliveryVan()
van.scale.setScalar(.47)
scene.add(town(T),van,sun,new T.HemisphereLight(0xfffaff,0xffddbe,1.85))
const strips=[0xaa4819,0x078379].map(color=>{
 const line=new T.Mesh(new T.BoxGeometry(.24,.052,1),new T.MeshBasicMaterial({color}))
 scene.add(line);return line
})
function resize(){
 const w=map.clientWidth,h=map.clientHeight
 renderer.setSize(w,h,false)
 cam.aspect=w/h
 cam.position.set(17,23,0);cam.lookAt(0,0,0);cam.updateProjectionMatrix();cam.updateMatrixWorld()
 for(const name of ['A','B']){
   const v=new T.Vector3(0,2.6,name==='A'?-6.6:6.6).project(cam)
   $(name).style.left=(v.x+1)*50+'%';$(name).style.top=(1-v.y)*47+'%'
 }
}
new ResizeObserver(()=>{resize();draw()}).observe(map);resize()
let raf
function draw(){
 cancelAnimationFrame(raf)
 const order=route?.path||[1,2],dir=order[0]===1?-1:1
 const first=matrix[0][order[0]],total=route?.cost||1
 const p=Math.min(1,(performance.now()-began)/4600)*total
 const near=Math.min(1,p/first),far=Math.max(0,(p-first)/(total-first))
 van.position.set(0,.15,route?dir*6.6*(near-2*far):0)
 van.rotation.y=(dir<0?Math.PI:0)+Math.PI*Math.min(1,far*10)
 strips.forEach((s,i)=>{
   const k=i?far:near
   s.visible=Boolean(route)&&k>0
   s.scale.z=k*(i?13.2:6.6)
   s.position.set(0,.1+i*.05,i?dir*6.6*(1-k):dir*3.3*k)
 })
 renderer.render(scene,cam)
 if(route&&p<total)raf=requestAnimationFrame(draw)
}
window.addEventListener('resize',()=>{resize();draw()})
function button(label,action,primary=false){
 const b=document.createElement('button')
 b.textContent=label;b.onclick=action;if(primary)b.className='primary'
 $('controls').append(b)
}
function teach(goal){
 grant={fallback:'ask',max_stops:5,objective:goal,requires:['matrix','no_priority','no_windows'],
        return_to_depot:false,schema:'heirloom.finish/1',time_unit:'tenths of a second'}
 const file=new Blob([JSON.stringify(grant)],{type:'application/json'})
 if(url)URL.revokeObjectURL(url)
 url=URL.createObjectURL(file);$('file').href=url
 $('file').textContent='Download the '+file.size+'-byte package'
 active=false;render()
}
function render(){
 actor?.terminate();route=null;draw()
 const priority=$('priority').checked
 const title=$('title'),desc=$('desc'),phase=$('phase'),status=$('status')
 $('file').style.display=grant?'block':'none'
 $('controls').replaceChildren()
 $('sa').classList.remove('chosen');$('sb').classList.remove('chosen')
 if(!grant){
   phase.textContent='01 / Senior dispatcher'
   title.textContent='Why go to B first?'
   desc.textContent='A is closer. The recorded route went to B. What should the apprentice optimize?'
   button('Finish both sooner',()=>teach('finish'),true)
   button('Nearest first',()=>teach('nearest'))
   $('caption').textContent='Two deliveries left'
   status.textContent='Choose the goal you want a new agent to inherit.'
   return
 }
 phase.textContent=active?'03 / Fresh agent · Rule loaded':'02 / Inheritance package'
 desc.textContent=grant.objective==='finish'?'Compare the total drive for every order. Ask first if any stop has priority.':'Choose the nearest stop first. Ask first if any stop has priority.'
 button(active?'Revoke rule':'Load into fresh agent',()=>{active=!active;render()},true)
 button('Start over',()=>{grant=null;active=false;$('priority').checked=false;render()})
 const current=new Worker('./finish-worker.js')
 actor=current
 current.onmessage=({data})=>{
   current.terminate()
   if(actor!==current)return
   route=data;began=performance.now()
   if(!route){
    title.textContent='Ask dispatch first.'
    $('caption').textContent='Paused for review'
    status.textContent='The rule only covers deliveries without special restrictions.'
   }else{
    const name=route.path[0]===1?'A':'B'
    title.textContent=active?'Start at '+name+'.':'Ready to transfer.'
    $('s'+name.toLowerCase()).classList.add('chosen')
    $('caption').textContent=(active?'New agent':'Original')+' · '+name+' first · '+(route.cost/10).toFixed(1)+' s'
    status.textContent=active?(route.cost===1080?'Matches the original order.':'8.5 seconds less estimated driving than nearest first.'):'Without this package the agent visits the closest stop first.'
   }
   draw()
 }
 current.onerror=()=>{if(actor===current){title.textContent='Unable to verify the plan.';status.textContent='No recommendation.'}}
 current.postMessage({packet:active?grant:null,matrix,priority})
}
$('priority').onchange=render
render()
