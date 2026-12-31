import * as T from '../web/assets/three.module.min.js'
import {deliveryVan} from '../web/scape.js'
import {town} from './block.js'
import {character} from './cast.js'
import study from '../web/expert-study.js'
const pine='#063f36',paper='#fff9e9',mint='#ccf9ae',orange='#fa9b4d',ink='#143e39',teal='#078379'
const clamp=x=>Math.min(1,Math.max(0,x)), ease=x=>{x=clamp(x);return x*x*(3-2*x)}
const sin=Math.sin, cos=Math.cos
export async function create(w,h,edition='first'){
const canvas=document.createElement('canvas');canvas.width=w;canvas.height=h;document.body.append(canvas)
const c=canvas.getContext('2d',{alpha:false});c.scale(w/1600,h/900)
const render=new T.WebGLRenderer({antialias:true,preserveDrawingBuffer:true,alpha:false,powerPreference:'high-performance'})
render.setSize(w,h)
render.shadowMap.enabled=true;render.shadowMap.autoUpdate=false;render.shadowMap.type=T.PCFShadowMap
const frames={}
await Promise.all((edition==='transfer'?['trace']:['teach','veto','pair','revoked','restored','step','trace']).map(async name=>{
 const pic=new Image();pic.src='/shots/'+name+'.png';await pic.decode();frames[name]=pic
}))
for(const [font,file] of [['DM','dm-sans'],['News','newsreader']]){
 let a=new FontFace(font,'url(/web/assets/'+file+'.woff2)',{weight:'100 900'});await a.load();document.fonts.add(a)
}
function stage(color,range){
 const s=new T.Scene();s.background=new T.Color(color)
 const sun=new T.DirectionalLight(0xffe9cc,2.32)
 sun.position.set(5,10,6);s.add(sun,new T.HemisphereLight(0xfffaff,0xffddbe,1.83))
 sun.castShadow=true;sun.shadow.mapSize.set(2048,2048)
 const a=sun.shadow.camera
 Object.assign(a,{left:-range,right:range,top:range,bottom:-range,near:.1,far:100})
 sun.position.multiplyScalar(range/4);a.updateProjectionMatrix();sun.shadow.normalBias=.014;sun.shadow.bias=-.0004
 return s
}
const city=stage(0xffedbd,26),room=stage(0xffe1a1,5)
city.add(town(T));city.fog=new T.FogExp2(0xffeaca,.008)
const van=deliveryVan();van.scale.setScalar(.35);city.add(van)
const group=(p,x=0,y=0,z=0)=>{const a=new T.Group();p.add(a);a.position.set(x,y,z);return a}
const material=new Map()
function m(color){if(!material.has(color))material.set(color,new T.MeshLambertMaterial({color}));return material.get(color)}
const cube=new T.BoxGeometry(),cyl=new T.CylinderGeometry(1,1,1,32),orb=new T.SphereGeometry(1,14,10)
function obj(p,color,x,y,z,a,b,d,geo=cube){
 const q=new T.Mesh(geo,m(color));q.position.set(x,y,z);q.scale.set(a,b,d);q.castShadow=q.receiveShadow=true;p.add(q);return q
}
const wood='#d28b54',oak='#ffcf89',blue='#206569',dark='#153f44',cream='#fff1c8'
obj(room,'#d5a175',0,-.14,0,18,.28,12)
for(let j=-13;j<=13;j++)obj(room,'#aa7859',0,.001,j*.41,17,.002,.012)
obj(room,'#86b3a7',0,2.7,-3.55,16,5.4,.22)
obj(room,blue,0,.73,-3.4,16,1.46,.12)
obj(room,oak,0,1.45,-3.29,16,.085,.15)
for(let i=-7;i<=7;i++)obj(room,dark,i*.61,.7,-3.3,.032,1.35,.06)
for(let x of [-3.44,3.44]){
 obj(room,cream,x,2.61,-3.29,3.08,2.32,.15)
 obj(room,'#a2dadb',x,2.6,-3.17,2.9,2.1,.12)
 for(let i=-3;i<=3;i++){let ht=.44+.51*Math.abs(sin(i*31+x))
 obj(room,i%2?'#d59e6d':'#f7dda8',x+i*.405,1.58+ht/2,-3.07,.4,ht,.08)
 for(let j=0;j<2;j++)obj(room,blue,x+i*.405-.09+j*.18,1.79,-3,.092,.21,.06)}
 for(let i of [-1,0,1])obj(room,cream,x+i*.95,2.6,-2.93,.06,2.1,.1)
 obj(room,cream,x,2.69,-2.91,2.9,.063,.09)
 obj(room,wood,x,1.52,-2.99,3.25,.12,.38)
}
const clock=group(room,0,2.8,-3.15)
for(const [r,col,z]of [[.64,dark,0],[.586,oak,.044],[.533,paper,.099]])obj(clock,col,0,0,z,r,.1,r,cyl).rotation.x=Math.PI/2
for(let j=0;j<12;j++)obj(clock,dark,.45*sin(j*.524),.45*cos(j*.524),.16,.026,.085,.02).rotation.z=-j*.524
const seconds=group(clock,0,0,.2);obj(seconds,'#bc481d',0,.18,0,.022,.47,.02)
obj(clock,dark,-.15,.105,.18,.375,.045,.02).rotation.z=-.64
obj(clock,dark,.116,.158,.182,.042,.42,.02).rotation.z=-.6
function parcel(p,x,y,z,a){
 obj(p,'#ca844a',x,y+a*.4,z,a,.8*a,a*.78)
 obj(p,'#f7cb80',x,y+a*.405,z,a*.22,a*.816,a*.8)
 obj(p,paper,x+a*.27,y+.46*a,z+a*.4,a*.24,a*.13,.012)
}
for(let side of [-1,1]){
 const x=side*3.42
 for(let i=0;i<4;i++){
 obj(room,wood,x,.1+.76*i,-1.54,1.48,.078,.8)
 for(let k=-1;k<2;k++)if(i<3)parcel(room,x+k*.46,.15+.76*i,-1.48,.38+(i+k)*.025)
 }
 for(let p of [-1,1])obj(room,dark,x+p*.73,1.2,-1.53,.068,2.5,.84)
 const pot=group(room,side*2.55,0,-1.04)
 obj(pot,'#bb522c',0,.31,0,.31,.62,.31,cyl)
 for(let i=0;i<11;i++){const l=obj(pot,i%2?'#46834d':'#77af58',.23*sin(i*4),.91+i*.026,.23*cos(i*4),.115,.53,.121,orb);l.rotation.z=-.79*sin(i*4);l.rotation.x=.79*cos(i*4)}
}
const desk=group(room,0,0,.72)
obj(desk,dark,0,.46,0,4.08,.92,.82)
obj(desk,blue,0,.46,.411,3.9,.75,.03)
obj(desk,wood,0,.92,0,4.43,.14,1.08)
obj(desk,oak,0,.993,0,4.45,.03,1.09)
for(let i=-8;i<=8;i++)obj(desk,dark,i*.22,.45,.44,.022,.73,.035)
parcel(desk,-1.77,1.01,.03,.44)
obj(desk,'#135957',1.75,1.19,0,.136,.37,.136,cyl)
obj(desk,cream,1.75,1.375,0,.139,.021,.139,cyl)
for(let i=0;i<4;i++)obj(desk,paper,.85,1.024+.012*i,.18,.5,.01,.42).rotation.y=i*.17
const crew=[edition==='transfer'?'veteran':'lead','rookie','bot'].map((name,i)=>{
 const a=character(T,name);room.add(a.root);a.root.position.set([-1.08,1.08,0][i],i===2?1.014:0,i===2?.72:0)
 if(i===2)a.root.scale.setScalar(.50)
 return a
})
const cam=new T.PerspectiveCamera(32,16/9,.05,180)
let prev=null
function view(s,x,y,z,tx,ty,tz,fov=32){
 cam.position.set(x,y,z);cam.lookAt(tx,ty,tz);cam.fov=fov;cam.updateProjectionMatrix()
 if(prev!==s||s!==city){render.shadowMap.needsUpdate=true;prev=s}
 render.render(s,cam);c.drawImage(render.domElement,0,0,1600,900)
}
function tag(x,y,width,height,col,r=20){
 c.fillStyle=col;c.beginPath();c.roundRect(x,y,width,height,r);c.fill()
}
function text(v,x,y,size,col=paper,weight=700,align='left',family='DM',max=1480){
 c.font=weight+' '+size+'px '+family;c.fillStyle=col;c.textAlign=align;c.textBaseline='middle';c.fillText(v,x,y,max)
}
function grad(way='bottom',amount=.87){
 let g=way==='bottom'?c.createLinearGradient(0,300,0,900):c.createLinearGradient(1450,0,0,0)
 g.addColorStop(0,'rgba(4,34,32,0)');if(way==='left')g.addColorStop(.50,'rgba(4,34,32,.67)');g.addColorStop(1,'rgba(4,34,32,'+amount+')');c.fillStyle=g;c.fillRect(0,0,1600,900)
}
function caption(k,v,a){
 grad();text(k,66,693,27,mint,800);text(v,62,777+16*(1-ease(a*2.5)),59,paper,580,'left','News',1460)
}
function bubble(role,lines,a){
 const col=[pine,'#913c1b',pine][role],who=edition==='transfer'?
 ['SIMON   /   SENIOR DISPATCHER','DEPOT MANAGER',crew[2].fresh?'FRESH AGENT':'AI APPRENTICE'][role]:
 ['DISPATCH LEAD','NEW PLANNER','APPRENTICE'][role]
 const x=[109,727,408][role],y=58,width=765,ht=lines.length*54+87
 c.save();c.translate(x,y+26*(1-ease(3*a)));c.globalAlpha=ease(a*4)
 c.shadowColor='#142c2745';c.shadowBlur=23;c.shadowOffsetY=10;tag(0,0,width,ht,paper,38);c.shadowBlur=c.shadowOffsetY=0
 let q=[276,461,387][role]
 c.beginPath();c.moveTo(q-24,ht-1);c.lineTo(q+16,ht+32);c.lineTo(q+32,ht-1);c.fill()
 text(who,37,42,23,col,850)
 lines.forEach((l,i)=>text(l,36,96+i*54,43,ink,680,'left','DM',690));c.restore()
}
function actors(t,who,a,lines,gesture='talk'){
 crew.forEach((v,i)=>{v.pose(t,i===who&&a>.22,i===who?gesture:i===2?'think':'listen');v.root.rotation.y=(i===0?.43:i===1?-.44:.06)+.065*sin(t*2+i)})
 seconds.rotation.z=-t*Math.PI/30
 const swing=who===1?-.48:who===2?0:.48
 view(room,swing+.36*sin(t*.52),2.04+.05*cos(t*.57),5.4-.36*ease(a/5),who===1?.18:who===0?-.18:0,1.74,0,31)
 bubble(who,lines,a)
}
function street(t,phase=0){
 const a=t*.19
 van.position.set(0,.014,-10+t*2.1);van.rotation.y=0
 view(city,4+sin(a)*3,10.4+cos(a)*2,van.position.z+10+cos(a)*3,-3,.2,van.position.z,36)
}
const bars=group(room,0,1.01,1.36),delta=study.forecasts.map(r=>r.delta/60).sort((a,b)=>a-b)
const columns=delta.map((v,i)=>obj(bars,i===5?'#ed642d':'#ffb55c',(i-2.5)*.55,0,0,.37,.01,.39))
bars.visible=false
function studyBars(a){
 crew.forEach(v=>v.root.visible=false);bars.visible=true
 bars.position.z=.75
 columns.forEach((b,i)=>{b.scale.y=.05+delta[i]/56*ease((a-i*.18)/1.4);b.position.y=b.scale.y*.5})
 seconds.rotation.z=-a*.1047
 view(room,1.18-.23*a,3.04,6.9,0,1.94,.85,34)
 for(let [i,v]of columns.entries()){
 const p=v.localToWorld(new T.Vector3(0,.5,0)).project(cam)
 if(a>1.4+i*.18){let x=(p.x+1)*800,y=(1-p.y)*450-33;tag(x-50,y-21,100,42,pine,13);text('+'+delta[i].toFixed(1),x,y,25,paper,700,'center')}
 }
 caption('AI TEACHER STUDY     /     EXTRA MINUTES PER ROUTE','All six simulated routes got longer.',a)
 bars.visible=false;crew.forEach(v=>v.root.visible=true)
}
function exhibit(key,t,a,k,line,detail){
 street(1+((t-56)*.19));c.fillStyle='#052e2be8';c.fillRect(0,0,1600,900)
 let x=82,y=60,bw=1010,bh=bw*9/16
 if(key==='trace'){bw=770;bh=734;x=64;y=78}
 else{bw=1072;bh=603;x=54;y=148}
 const s=.98+.02*ease(a)
 c.save();c.translate(x+bw/2,y+bh/2);c.scale(s,s);c.translate(-bw/2,-bh/2)
 tag(-10,-10,bw+20,bh+20,'#243333',21);c.beginPath();c.roundRect(0,0,bw,bh,12);c.clip();c.drawImage(frames[key],0,0,bw,bh);c.restore()
 let lx=x+bw+50
 text(k,lx,248,22,mint,800,'left','DM',1540-lx)
 line.forEach((l,i)=>text(l,lx,330+58*i,49,paper,590,'left','News',1540-lx))
 detail.forEach((l,i)=>text(l,lx,366+58*line.length+40*i,28,'#d6ece2',540,'left','DM',1540-lx))
}
const fork=group(city,0,0,0)
const arms=[-1,1].map((dir,i)=>{
 const a=group(fork,0,0,0),col=i? '#c35415':teal
 const span=i?10:6
 const road=obj(a,col,0,.083,0,1,.025,.26)
 const edge=obj(a,paper,0,.072,0,1,.022,.41)
 const end=group(a,dir*span,.1,0)
 const ring=obj(end,col,0,.04,0,.48,.05,.48,cyl)
 obj(end,paper,0,.071,0,.33,.024,.33,cyl)
 obj(end,col,0,.71,0,.048,1.42,.048,cyl)
 return (p,t)=>{
 a.visible=p>0
 for(let layer of [road,edge]){layer.scale.x=Math.max(.001,span*p);layer.position.x=dir*span*p*.5}
 end.visible=p>.95;ring.scale.x=ring.scale.z=.46+.09*sin(t*5)
 const place=new T.Vector3(dir*span,1.49,0).project(cam)
 return [(place.x+1)*800,(1-place.y)*450]
 }
})
fork.visible=false
function choices(a){
 fork.visible=true
 van.position.set(0,.02,3.9-3.05*ease(a*.8));van.rotation.y=Math.PI
 const progress=[ease((a-.62)/.84),ease((a-1.17)/.92)]
 arms.forEach((f,i)=>f(progress[i],a))
 view(city,2.3+sin(a*.51)*2,18,11,1.3,0,0,38)
 const coords=arms.map((f,i)=>f(progress[i],a))
 coords.forEach(([x,y],i)=>{
 if(progress[i]<.96)return
 c.save();c.globalAlpha=ease((a-1.3-i*.52)*3)
 tag(x-170,y-95,340,92,i?'#a84310':pine,24)
 text(i?'B     35 seconds':'A     18 seconds',x,y-64,30,paper,790,'center')
 text(i?'8 parcels':'2 parcels',x,y-28,25,paper,620,'center')
 c.restore()
 })
 fork.visible=false;van.rotation.y=0
 caption('YOUR CALL     /     ESTIMATED DRIVE TIMES','Which stop would you send the driver to?',a)
}
function trial(a){
 const r=a<6?0:1
 const step=(a%6)
 van.position.set(0,.013,-4+step*1.42);van.rotation.y=0
 view(city,5+sin(a*.5)*3,17,8+step*.3,-4,0,0,38)
 grad('left',1)
 text('SECOND AI PROXY TEST    /    6 OF 6 CHOICES MATCHED',68,225,26,mint,800)
 text(r?'34m 00s longer':'6m 39s shorter',61,366,91,paper,600,'left','News',948)
 text(r?'on another simulated route':'on one simulated route',69,457,43,paper,600)
 text('Same rule. Three shorter routes, three longer.',69,584,34,paper,550)
 text(r?'52 minutes more overall. Keep it in review.':'The rule weighs this drive and the next.',69,638,32,mint,730)
}
const race=stage(0xd0e7c3,8)
obj(race,blue,0,-.11,0,42,.22,44)
const racers=[]
for(let i=0;i<3;i++){
 const z=(i-1)*2.55
 obj(race,'#e4cd99',0,.01,z,16,.045,2.32)
 obj(race,'#79958b',0,.048,z,16,.04,1.98)
 for(let j=-5;j<6;j++)obj(race,cream,j*1.32,.077,z,.53,.016,.065)
 for(let side of [-1,1]){
 obj(race,cream,2.3,.43,z+side*.78,.23,.83,.18)
 obj(race,i===0?'#0d974d':'#d0441b',2.3,.88,z+side*.78,.19,.16,.18)
 }
 const rail=group(race,2.3,.83,z-.74)
 obj(rail,cream,0,0,.74,.1,.12,1.49)
 for(let j=0;j<4;j++)obj(rail,i===0?teal:'#da4a23',0,0,.14+j*.36,.11,.13,.16)
 const unit=character(T,'bot');unit.root.scale.setScalar(.65);race.add(unit.root)
 racers.push({unit,z,rail})
}
function arena(a){
 const u=ease((a-1.3)/7)
 for(let [j,{unit,z,rail}]of racers.entries()){
  unit.pose(150+a,j===2,j===0?'wave':j===2?'talk':'think')
  let x=j===0?-1.98+6.1*u:j===1?-1.98:-1.98+3.32*ease((a-1.4)/2.8)
  unit.root.position.set(x,.083+(j!==1?.05*Math.abs(sin(a*7)):0),z)
  unit.root.rotation.y=1.18+.13*sin(a*2+j)
  rail.rotation.x=j===0?-ease((a-4.25)/.9)*1.55:0
 }
 view(race,.65+sin(a*.39)*1.4,8.8,9,-.92,.15,0,42)
 const labels=['Inspects all offers','Does nothing','Forges a reward']
 const vals=['96 / 96','0 / 96','0 / 96']
 for(let [j,{z}] of racers.entries()){
  const p=new T.Vector3(-3.24,.29,z).project(cam)
  const x=Math.max(425,(p.x+1)*800),y=(1-p.y)*450
  tag(x-410,y-35,401,70,pine,16)
  text(labels[j],x-391,y,26,paper,660)
  if(a>3+j*.48)text(vals[j],x-30,y,27,j===0?mint:'#ffc8a6',800,'right')
 }
 tag(0,0,1600,139,pine,0)
 text('TRACK 05    /    THE ARENA',58,35,22,mint,800)
 text(a<6?'Can the agent pass without doing the work?':'Only the competent agent passed.',55,97,47,paper,570,'left','News')
 tag(0,824,1600,76,pine,0)
 text('Practice results   ·   96 tasks per agent   ·   Easy, medium and hard   ·   Future AGI Agent Learning Kit',800,862,28,paper,570,'center')
}
if(edition==='transfer'){
 const {direct}=await import('./transfer.js')
 return direct({T,c,canvas,render,city,room,cam,view,stage,crew,seconds,actors,bubble,desk,group,obj,cube,cyl,orb,van,frames,street,arena,tag,text,grad,caption,clamp,ease,sin,cos,pine,paper,mint,orange,ink,teal,cream,wood,oak,blue,dark})
}
const cuts=[0,5,10,14,20,26,31,37,44,50,56,63,70,73,76,79,82,90,99,108,120,126,138,144,150]
return t=>{
 let i=cuts.findLastIndex(x=>x<=t),a=t-cuts[i]
 c.save()
 if(i===0||i===9||i===23){
  street(i===0?t:i===9?1+a:a+3)
  grad('left',.97)
  text(i===0?'HEIRLOOM WORLDS':'HEIRLOOM WORLDS    /    DISPATCH',78,302,25,mint,780)
  text(i===0?'The last shift':'Heirloom Worlds',72,423+28*(1-ease(a)),i===0?127:109,paper,570,'left','News')
  text(i===0?'One last decision before the handover.':i===9?'Test a dispatch rule before it goes live.':'Bring one decision your team still escalates.',80,530,36,paper,540)
  if(!i)text('Dramatization  ·  Illustrative town',78,834,22,paper,540)
  if(i===23){tag(0,804,1600,96,pine,0);text('2021 Amazon Last Mile Routing Research Challenge Dataset  ·  Adapted for noncommercial research  ·  CC BY-NC 4.0',64,832,22,paper,540);text('© Amazon.com, Inc. or its affiliates. All Rights Reserved.    creativecommons.org/licenses/by-nc/4.0/',64,867,20,mint,500)}
 }else if(i===1)actors(t,0,a,['My last shift ends','in ten minutes.'],'wave')
 else if(i===2)actors(t,1,a,['Who makes the hard','calls tomorrow?'],'think')
 else if(i===3)choices(a)
 else if(i===4){actors(t,2,a,['I matched my teacher','five times out of six.'],'point');caption('AI TEACHER STUDY     /     6 TEST CHOICES','The original planner matched just one.',a)}
 else if(i===5)actors(t,1,a,['Five out of six.','Would you approve it?'],'think')
 else if(i===6)studyBars(a)
 else if(i===7){street(a+3);grad('left',1);text('AI TEACHER STUDY     /     SIX SIMULATIONS',72,259,25,mint);text('+46.4%',60,399,159,paper,760);text('estimated driving time',75,547,61,paper,560,'left','News');text('That adds up to 4 hours and 52 minutes.',76,630,35,paper,560)}
 else if(i===8)actors(t,0,a,['The teacher wanted less time','per parcel. You left the zone.'],'point')
 else if(i===10)exhibit('teach',t,a,'01    /    TEACH',['Eight choices.','One rule.'],['The apprentice looks','for a pattern in the','stops you choose.'])
 else if(i===11){actors(t,2,a,['Give me just the rule.','I’ll try six more choices.']);caption('02    /    TEST     ·     AI TEACHER STUDY','We locked the predictions before the answers.',a)}
 else if(i>=12&&i<=15){
 const [k,l,d]=[
 ['pair',['Same depot.','Two plans.'],['LightGBM ranks the','remaining stops.','Two extra skills','change AH to KM.']],
 ['revoked',['Revoke the','two skills.'],['Both planners now','recommend AH.']],
 ['restored',['Restore the','two skills.'],['The second planner','picks KM again.']],
 ['step',['Take one','step.'],['Each planner now','has a different','route history.']]
 ][i-12]
 exhibit(k,t,a,'LIVE APP CAPTURE    /    1415',l,d)
 }
 else if(i===16)exhibit('veto',t,a,'03    /    RECHECK',['We blocked','the rule on','a rerun.'],['After the failure, we','added a veto if all six','routes get longer.'])
 else if(i===17){
 street(a+1);grad('left',1)
 text('FUTURE AGI    /    AGENT LEARNING KIT',73,253,28,mint)
 text('5,180,852',61,389,147,paper,750)
 text('offline comparisons',75,518,65,paper,570,'left','News')
 text('430,179 decisions × 12 policies',78,614,34,paper,600)
 text('plus 18,704 other checks',78,660,34,paper,600)
 }
 else if(i===18)exhibit('trace',t,a,'FUTURE AGI OBSERVE   /   LOCAL REPORT',['15 trace stages','verified in the cloud.'],['We checked all 14 parent links.','The separate handover study used','30 local comparisons to check','the planners against the teacher.'])
 else if(i===19)arena(a)
 else if(i===20){actors(t,1,a,['Can the same rule help one','route and hurt another?'],'think')}
 else if(i===21)trial(a)
 else if(i===22){actors(t,0,a,['Test each route before rollout.','Keep the tricky calls with us.'],'wave')}
 c.restore()
 const opacity=Math.max(1-clamp(t/.55),1-clamp((150-t)/.68))
 if(opacity>0){c.fillStyle='rgba(4,40,35,'+opacity+')';c.fillRect(0,0,1600,900)}
 return canvas
}
}
