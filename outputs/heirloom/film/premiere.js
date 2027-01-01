// Heirloom Worlds / launch master. Deterministic camera, materials and motion typography.
import * as T from '../web/assets/three.module.min.js'
import {town} from './block.js'
import {character} from './cast.js'
import {deliveryVan} from '../web/scape.js'

const W=1600,H=900,ink='#06080e',white='#f6f8ff',ice='#7ffae2',blue='#99a9ff',gold='#ffbc78',silver='#bcc4d4'
const {PI,sin,cos,pow}=Math, clamp=x=>Math.min(1,Math.max(0,x))
const ease=n=>{let p=clamp(n);return p*p*(3-2*p)}
const out=x=>1-pow(1-clamp(x),4)
const lerp=(a,b,u)=>a+(b-a)*u
function group(parent,x=0,y=0,z=0){let r=new T.Group();parent.add(r);r.position.set(x,y,z);return r}
function light(scene,color,p,x,y,z){let l=new T.DirectionalLight(color,p);l.position.set(x,y,z);scene.add(l);return l}
function mesh(p,geometry,mat,x,y,z){
 let m=new T.Mesh(geometry,mat);m.position.set(x,y,z);p.add(m);return m
}
const solid=(color,metalness=.2,roughness=.35)=>new T.MeshStandardMaterial({color,roughness,metalness})
const neon=color=>new T.MeshBasicMaterial({color})
const box=new T.BoxGeometry()
function block(p,mat,x,y,z,w,h,d){let m=mesh(p,box,mat,x,y,z);m.scale.set(w,h,d);return m}
function bevel(w,h,d,r){
 const s=new T.Shape(),x=-w/2,y=-h/2
 s.moveTo(x+r,y);s.lineTo(-x-r,y);s.quadraticCurveTo(-x,y,-x,y+r)
 s.lineTo(-x,-y-r);s.quadraticCurveTo(-x,-y,-x-r,-y)
 s.lineTo(x+r,-y);s.quadraticCurveTo(x,-y,x,-y-r)
 s.lineTo(x,y+r);s.quadraticCurveTo(x,y,x+r,y)
 const g=new T.ExtrudeGeometry(s,{depth:d,bevelThickness:.025,bevelSize:.02,bevelSegments:4,curveSegments:10})
 return g.translate(0,0,-d/2)
}
function decal(p,w,h,z,paint){
 const bitmap=document.createElement('canvas');bitmap.width=1250;bitmap.height=Math.round(1250*h/w)
 const pen=bitmap.getContext('2d');paint(pen,bitmap.width,bitmap.height)
 const tex=new T.CanvasTexture(bitmap);tex.colorSpace=T.SRGBColorSpace;tex.anisotropy=4
 return mesh(p,new T.PlaneGeometry(w,h),new T.MeshBasicMaterial({map:tex,transparent:true,depthWrite:false}),0,0,z)
}
function plaque(p,c,x,y,rad){
 for(let k=0;k<3;k++){
  p.beginPath();p.moveTo(x-rad,y+k*rad*.48);p.lineTo(x,y+rad*.43+k*rad*.48)
  p.lineTo(x+rad,y+k*rad*.48)
  if(!k){p.lineTo(x,y-rad*.43);p.closePath();p.fillStyle=c;p.fill()}
  else{p.lineJoin='round';p.lineWidth=rad*.168;p.strokeStyle=c;p.stroke()}
 }
}
export async function create(width,height){
 const canvas=document.createElement('canvas');canvas.width=width;canvas.height=height
 document.body.append(canvas)
 const c=canvas.getContext('2d',{alpha:false});c.scale(width/W,height/H)
 const R=new T.WebGLRenderer({antialias:true,alpha:true,preserveDrawingBuffer:true,powerPreference:'high-performance'})
 R.setSize(width,height);R.setClearColor(0,0)
 const cam=new T.PerspectiveCamera(35,16/9,.03,190)
 for(const [name,file]of [['DM','dm-sans'],['News','newsreader']]){
  const face=new FontFace(name,'url(/web/assets/'+file+'.woff2)',{weight:'100 900'})
  await face.load();document.fonts.add(face)
 }
 const load=async src=>{const pic=new Image();pic.src='/shots/'+src;await pic.decode();return pic}
 const captures=[]
 for(let i=0;i<96;i+=8)captures.push(...await Promise.all(Array.from({length:8},(_,k)=>load('h'+(i+k)+'.jpg'))))
 const trace=await load('trace.png')
 function camera(scene,x,y,z,u,v,w,fov,roll=0){
  cam.position.set(x,y,z);cam.lookAt(u,v,w);cam.rotation.z+=roll;cam.fov=fov;cam.updateProjectionMatrix()
  R.render(scene,cam);c.drawImage(R.domElement,0,0,W,H)
 }
 function text(str,x,y,size,col=white,weight=650,align='center',max=1460,font='DM',tracking=-.044){
  c.save();c.font=weight+' '+size+'px '+font;c.fillStyle=col;c.textAlign=align
  c.textBaseline='middle';c.letterSpacing=(size*tracking)+'px';c.fillText(str,x,y,max);c.restore()
 }
 function small(s,x,y,col=ice,align='left',size=24){text(s,x,y,size,col,720,align,1480,'DM',.088)}
 function hero(str,x,y,size,a,col=white,align='left',max=1440){
  const k=out(a/.63)
  c.save();c.globalAlpha*=k;c.beginPath();c.rect(0,y-size*.74,W,size*1.47);c.clip()
  text(str,x,y+size*.95*(1-k),size,col,690,align,max);c.restore()
 }
 function glow(x,y,r,color,alpha=1){
  c.save();c.globalAlpha*=alpha
  const g=c.createRadialGradient(x,y,0,x,y,r)
  g.addColorStop(0,color);g.addColorStop(1,color+'00');c.fillStyle=g;c.fillRect(x-r,y-r,2*r,2*r);c.restore()
 }
 function night(t,p=0){
  c.fillStyle=ink;c.fillRect(0,0,W,H)
  glow(1130+180*sin(.7*t),715,905,p?'#37213d':'#12334b',.82)
  glow(570+180*cos(.33*t),910,710,p?'#12233b':'#093a32',.55)
 }
 function shade(bottom=false){
   let g=bottom?c.createLinearGradient(0,290,0,914):c.createLinearGradient(1260,0,0,0)
   g.addColorStop(0,'#05081000');g.addColorStop(.64,'#030912ce');g.addColorStop(1,'#03060bf9')
   c.fillStyle=g;c.fillRect(0,0,W,H)
 }
 function vignette(){
   const g=c.createRadialGradient(800,424,230,800,424,990)
   g.addColorStop(0,'#02050b00');g.addColorStop(1,'#010310a0')
   c.fillStyle=g;c.fillRect(0,0,W,H)
 }
 function bar(x,y,w,h,col,r=10){
   c.beginPath();c.roundRect(x,y,w,h,r);c.fillStyle=col;c.fill()
 }
 function caption(label,words,a){
   shade(true);small(label,76,653);hero(words,72,754,83,a,white,'left',1445)
 }
 function streak(t,at,color){
   let u=(t-at+.31)/.62
   if(u<=0||u>=1)return
   const x=-500+W*1.65*ease(u)
   c.save();c.globalCompositeOperation='screen';c.translate(x,0);c.transform(1,0,-.3,1,0,0)
   let g=c.createLinearGradient(-630,0,120,0);g.addColorStop(0,color+'00');g.addColorStop(.8,color+'46')
   g.addColorStop(.84,color+'b8');g.addColorStop(1,color+'00');c.fillStyle=g;c.fillRect(-630,0,750,H)
   for(let i=0;i<20;i++){c.fillStyle=i%2?color+'99':'#ffffff6c';c.fillRect(-450-(i*53)%590,(i*131)%900,600+sin(i)*300,1+i%3)}
   c.restore()
 }
 function glowLogo(x,y,r,t){
   c.save();c.translate(x,y);c.shadowColor=ice;c.shadowBlur=18
   for(let i=2;i>=0;i--){
    let a=out((t-.11*(2-i))/.6),s=r*(.6+.4*a)
    c.globalAlpha=a;c.save();c.translate(0,i*s*.48-60*(1-a))
    c.beginPath();c.moveTo(-s,0);c.lineTo(0,s*.42);c.lineTo(s,0)
    if(!i){c.lineTo(0,-s*.42);c.closePath();c.fillStyle=white;c.fill()}
    else{c.lineWidth=s*.115;c.lineJoin='round';c.strokeStyle=i===1?ice:blue;c.stroke()}
    c.restore()
   }
   c.restore()
 }

 // A miniature city at night. Lit windows are geometry, not a photographic background.
 const city=new T.Scene(),blocks=town(T)
 city.add(blocks);city.background=new T.Color('#101428');city.fog=new T.FogExp2('#221c46',.024)
 light(city,'#b3baff',1.47,-7,6,2);light(city,'#f688bd',.79,3,1,-7)
 city.add(new T.HemisphereLight('#8bbcff','#096679',.59))
 const windows=[],darkGlass=new Set([0x4c7983,0x649098,0x426873,0x537683,0x56bcba,0xe9ac58])
 const m=new T.Matrix4(),col=new T.Color(),dim=new T.Vector3(),center=new T.Vector3()
 for(const layer of blocks.children){
   if(!layer.instanceColor)continue
   for(let j=0;j<layer.count;j++){
     layer.getColorAt(j,col);const color=col.getHex()
     layer.getMatrixAt(j,m);dim.setFromMatrixScale(m);center.setFromMatrixPosition(m)
     if(darkGlass.has(color)&&center.y>.27&&j%7!==1){
       windows.push([m.clone(),layer.geometry,(j*373)%19]);continue
     }
     if(color===0x788c94)layer.setColorAt(j,new T.Color('#243954'))
     else if(center.y>.5&&color!==0xfff2d9)layer.setColorAt(j,col.multiplyScalar(.41))
   }
 }
 for(const geom of new Set(windows.map(x=>x[1]))){
    const bits=windows.filter(x=>x[1]===geom),lit=new T.InstancedMesh(geom,neon(white),bits.length)
    bits.forEach(([M,_,n],i)=>{
      M.scale(new T.Vector3(1.012,1.012,1.06));lit.setMatrixAt(i,M)
      lit.setColorAt(i,new T.Color(n<8?'#ffcb91':n<11?'#79eedb':n<15?'#fca08c':'#617ac3'))
    });city.add(lit)
 }
 const van=deliveryVan();city.add(van);van.scale.setScalar(.51)
 const beam=new T.PointLight('#ffdf98',4.4,5);van.add(beam);beam.position.set(0,1.3,2.5)
 const rimLight=new T.PointLight('#4cf9ec',8,7);city.add(rimLight)
 const chain=group(city),lines=[]
 for(let j=0;j<3;j++){
   const p=block(chain,neon(j===0?ice:j===1?'#ed9ccb':'#ffb364'),0,.09,0,.07,.025,1)
   lines.push(p)
 }
 function fly(t,z,a,mode=0){
    chain.visible=true
    van.position.set(0,.06,z);van.rotation.y=0;rimLight.position.set(-1,2,z+1)
    lines.forEach((q,j)=>{q.position.set(j===0?0:j===1?-10:10,.056,z-9+j*1.6);q.scale.z=18-3*j})
    if(mode===0)camera(city,3.8+sin(t)*1.4,2.8+3*a,z+5.1+1.4*a,-.24,.5,z-.28,39,-.035*(1-a))
    else if(mode===1)camera(city,9-4*a,14+6*a,z+9-9*a,-4,.25,z,42,.08*sin(t*.5))
    else camera(city,5,34-16*a,5+.3*a,-4,0,0,40,.4-.52*a)
    vignette();chain.visible=false
 }
 const lab=new T.Scene()
 lab.add(new T.HemisphereLight(0xe8eeff,0x686fa6,1.42))
 light(lab,'#fff0d2',2.42,-2,6,4);light(lab,'#55ffe8',3.3,3,1,-4);light(lab,'#a391ff',3.1,-4,2,-2)
 const cast=['veteran','bot','successor'].map(role=>{const p=character(T,role);lab.add(p.root);return p})
 const cartridge=group(lab),plates=[],chrome=solid('#ccd5ea',.73,.24),graphite=solid('#252f40',.57,.29)
 const casing=solid('#164c50',.33,.23)
 for(let i=0;i<3;i++){
  let g=group(cartridge,0,0,i*.16)
  mesh(g,bevel(2.36,1.8,.108,.18),i===0?chrome:i===1?graphite:casing,0,0,0)
  plates.push(g)
 }
 const top=plates[2]
 for(let j=-4;j<=4;j++)block(plates[0],solid('#fdb66a',.54,.24),j*.204,-.95,0,.116,.38,.092)
 mesh(top,bevel(1.93,1.27,.05,.09),graphite,0,.055,.091)
 const chipMark=decal(top,1.88,1.19,.158,(p,w,h)=>{
   plaque(p,ice,w/2,h*.28,145);p.textAlign='center';p.fillStyle=white;p.font='680 99px DM';p.fillText('Heirloom',w/2,h*.79)
   p.font='520 36px DM';p.fillStyle=ice;p.fillText('S K I L L    /    0 1',w/2,h*.92)
 });chipMark.position.y=.055
 for(let i=0;i<3;i++)block(top,neon(i===2?gold:ice),.63+i*.13,-.749,.083,.079,.035,.025)
 const badge=group(lab)
 mesh(badge,bevel(2.34,3.33,.08,.135),chrome,0,0,0)
 mesh(badge,bevel(2.26,3.25,.063,.13),graphite,0,0,.06)
 decal(badge,2.18,3.17,.121,(p,w,h)=>{
   p.textAlign='left';p.fillStyle='#142334';p.fillRect(0,0,w,h)
   p.fillStyle=ice;p.font='720 66px DM';p.fillText('D I S P A T C H',103,248)
   plaque(p,ice,w-179,174,74)
   p.fillStyle='white';p.font='700 151px DM';p.fillText('Simon',92,1224)
   p.fillStyle='#b5c8de';p.font='560 72px DM';p.fillText('Senior dispatcher',101,1323)
   for(let i=0;i<83;i++){p.fillStyle=i%2?'#d3eee7':'#98bec6';p.fillRect(104+i*12.6,1474,2+(i*15%9),146)}
   p.fillStyle='#85a5b1';p.font='600 46px DM';p.fillText('OPERATIONS    /    NIGHT SHIFT',103,1722)
 })
 mesh(badge,bevel(.57,.21,.06,.07),chrome,0,1.54,.15)
 mesh(badge,bevel(.48,.11,.04,.04),graphite,0,1.54,.21)
 block(badge,solid('#168c83'),0,2.92,.01,.37,2.77,.038)
 const portrait=character(T,'veteran')
 badge.add(portrait.root);portrait.root.scale.setScalar(.56);portrait.root.position.set(0,-.352,.175)
 const keys=group(lab)
 mesh(keys,new T.TorusGeometry(.594,.054,16,64),chrome,0,.68,.04)
 for(let j=0;j<2;j++){
   const key=group(keys,j?.15:-.15,.18,.1*j)
   key.rotation.z=j?.48:-.48
   const metal=solid(j?'#e7b365':'#c4d1dd',.62,.23)
   mesh(key,new T.TorusGeometry(.28,.1,14,42),metal,0,-.22,0)
   block(key,metal,0,-1,0,.201,1.22,.13)
   for(let i=0;i<3;i++)block(key,metal,.12,-1.46+i*.18,0,.33-.08*(i%2),.11,.13)
 }
 function reset(){
   for(const p of cast)p.root.visible=false
   for(const o of [badge,keys,cartridge])o.visible=false
 }
 function characterShot(index,a,t,position=1){
   const person=cast[index];person.root.visible=true
   person.pose(t,t>43,index===0?'talk':'think');person.root.position.set(position*1.058,0,0)
   person.root.rotation.y=-position*.36+.14*sin(t*1.6);person.root.scale.setScalar(1)
   camera(lab,.26*sin(a),1.8,3.86-.39*ease(a),0,1.32,0,36)
 }
 function spin(t,a,exploded=false){
   cartridge.visible=true
   cartridge.position.set(1.48+.14*sin(t),.05+.085*sin(t*1.8),0)
   cartridge.rotation.set(-.26+.12*sin(t),-.48+sin(t*.86)*.18+PI*2*(1-out(a/1.4)),.09*sin(t))
   plates.forEach((x,i)=>x.position.z=i*(.16+(exploded?.46*(ease(a-1)-ease(a-4)):0)))
   camera(lab,.15*sin(a),.51,6+.27*cos(a*.72),0,0,0,36)
 }
 const tracks=group(city)
 const pathlines=[ice,gold].map(tint=>block(tracks,neon(tint),0,.06,0,.13,.026,1))
 tracks.visible=false
 function race(a,dir,preview=false){
    const one=dir===1?69.1:65.7,total=dir===1?99.5:108
    const clock=preview?0:Math.min(total,Math.max(0,(a-.25)/5.35)*108)
    const leg1=clamp(clock/one),leg2=clamp((clock-one)/(total-one))
    const f=preview?0:leg1-leg2*2
    van.position.set(0,.09,6.6*dir*f)
    van.rotation.y=(dir>0?0:PI)+PI*ease(leg2*6)
    rimLight.position.set(1.1,1.8,van.position.z)
    tracks.visible=true
    pathlines.forEach((s,j)=>{
       s.scale.z=preview?6.6:(j?13.2*leg2:6.6*leg1)
       s.position.z=preview?(j?-3.3:3.3):dir*(j?6.6*(1-leg2):3.3*leg1)
       s.position.y=.081+j*.012
    })
    camera(city,15,22.7,cos(.6*a)*1.7,0,.2,0,preview?33:42)
    for(let j=0;j<2;j++){
      const pin=new T.Vector3(0,1.2,j?6.6:-6.6).project(cam)
      const x=(1+pin.x)*800,y=(1-pin.y)*450-43
      const col=j?ice:gold,r=34*out((a+.15-j*.24)*2.7)
      if(r<1)continue
      c.save();c.shadowColor=col;c.shadowBlur=22
      bar(x-r,y-r,2*r,2*r,col,r);c.restore()
      text(j?'B':'A',x,y,r,ink,860)
      if(preview){
        bar(x-91,y+59,182,58,ink,22);text(j?'69.1 sec':'65.7 sec',x,y+87,30,col)
      }
    }
    tracks.visible=false
    return clock
 }
 function parallel(a){
   for(let j=0;j<2;j++){
    c.save();c.beginPath();c.rect(j*800,0,800,900);c.clip()
    c.translate(400+j*800,0);c.scale(.98,1);c.translate(-800,0)
    const n=race(a,j?1:-1)
    c.restore()
    c.save();c.beginPath();c.rect(j*800,0,800,900);c.clip()
    const x=400+j*800
    shade(true);const g=c.createLinearGradient(0,0,0,290)
    g.addColorStop(0,'#030713');g.addColorStop(1,'#03071300');c.fillStyle=g;c.fillRect(0,0,1600,290)
    small(j?'B FIRST':'A FIRST',x,80,j?ice:gold,'center',32)
    text(j?'69.1 + 30.4 seconds':'65.7 + 42.3 seconds',x,142,34,white,560)
    text(n.toFixed(1)+' s',x,750,109,j?ice:gold,710)
    c.restore()
   }
   bar(798,0,4,900,'#ffffff55',0)
   text('Estimated drive time',800,859,24,white,540)
 }
 function logo(a,end=false){
  const travel=1-out(a/1.1)
  glow(800,367,460+150*sin(a),ice,.10)
  glowLogo(800,231,84+88*travel,a)
  hero('Heirloom Worlds',800,468,136,a-.28,white,'center')
  if(a>.88){c.save();c.globalAlpha=ease((a-.88)*2)
  text(end?'Test your next handover.':'Turn expert judgment into a skill your AI can use.',800,605,44,ice,540)
  c.restore()}
 }
 function data(t,a){
   const colors=[ice,blue,gold]
   const items=['Stop lists','Drive times','Past choices']
   const k=ease((a-2)/1.35)
   for(let j=0;j<3;j++){
     const p=out((a-j*.27)/.55),x=lerp(350+450*j,800,k),y=lerp(432,442+(j-1)*45,k)+140*(1-p)
     c.save();c.translate(x,y);c.rotate((j-1)*.085*(1-k));c.globalAlpha=p*(1-ease((a-2.9)*2))
     c.transform(1,0,-.03,1-.62*k,0,0)
     bar(-201,-195,402,390,'#1d2735',39)
     bar(-199,-193,398,386,'#0b1421',39)
     const color=colors[j]
     small('0'+(j+1),-155,-133,color)
     text(items[j],-160,-56,44,white,700,'left',333)
     for(let q=0;q<5;q++)bar(-158,9+q*30,150+(j*84+q*61)%160,7,color+['bf','8a','55'][q%3],4)
     c.restore()
   }
   if(k>.36){c.save();c.globalAlpha=ease((k-.36)*1.7);glowLogo(800,320,116+ease((a-3.13)*3)*1380,a-2.46);c.restore()}
 }
 function titleLine(label,main,a,detail=''){
   small(label,800,240,ice,'center')
   hero(main,800,437,116,a,white,'center',1490)
   if(detail)hero(detail,800,596,44,a-.26,silver,'center',1460)
 }
 function app(a){
   const frame=Math.min(95,Math.floor(a*16)),key=frame<38?0:frame<78?1:2
   const s=.88+.046*ease(a/5)
   c.save();c.translate(800,424);c.scale(s,s)
   c.shadowColor='#58ead33d';c.shadowBlur=65
   bar(-735,-420,1470,840,'#495468',35)
   c.shadowBlur=0;c.beginPath();c.roundRect(-720,-405,1440,810,23);c.clip()
   c.drawImage(captures[frame],-720,-405,1440,810)
   c.restore()
   text(['Choose the goal.','The new agent picks B.','Add a priority. It asks for help.'][key],800,857,37,ice,640)
 }
 function chart(a){
  c.save()
  const z=1+.041*ease(a/11)
  c.translate(800,450);c.scale(z,z);c.translate(-800,-450)
  for(let j=0;j<26;j++)glow(1081+300*cos(j*1.04+.073*a),276+200*sin(j*1.04+.127*a),3+1.3*sin(j),ice,.13)
  const n=out(a/1.4)
  const x=130,y=513,wide=1340
  small('HISTORICAL NEXT-STOP TEST    /    430,179 DECISIONS',800,113,ice,'center',25)
  text('93.26%',800,302,201,white,700)
  text('agreement on accepted decisions',800,437,43,silver,520)
  bar(x,y,wide,24,'#202631',13);bar(x,y,wide*.7029*n,24,ice,12)
  bar(x+wide*.7029+7,y,(wide*.2971-7)*n,24,gold,12)
  text('70.29% accepted',x,603,52,ice,690,'left')
  text('29.71% referred for review',x+wide,603,50,gold,690,'right')
  text('281,982 matches on 302,361 accepted choices',x,671,27,silver,520,'left')
  text('127,818 decisions sent for review',x+wide,671,27,silver,520,'right')
  const p=out((a-5)/.55)
  c.save();c.globalAlpha=.65+.35*p
  text('When required to answer every case, the planner matched 80.54%.',800,795,34+5*p,white,600);c.restore();c.restore()
 }
 function glyphs(a){
    const p=ease((a-1.45)/1.35)
    for(let i=0;i<240;i++){
      const angle=i*.71+a*.4,r=155+((i*13)%450)
      const x=lerp(144+55*(i%25),800+r*cos(angle),p)
      const y=lerp(140+65*Math.floor(i/25),440+.61*r*sin(angle),p)
      c.globalAlpha=(.095+.17*pow((1+sin(.24*i+a*4))/2,6))*(1-.66*p)
      text(String((i*13+33)%97),x,y,26,i%6?ice:gold,570)
    }
    c.globalAlpha=1
 }
 function stamp(a){
  const q=out(a/.65)
  c.save();c.translate(1150,470);c.rotate(-.04+.025*sin(a));c.scale(q,q)
  c.shadowBlur=48;c.shadowColor='#7daaff40'
  bar(-342,-316,684,632,'#263342',25);c.shadowBlur=0
  c.beginPath();c.roundRect(-332,-306,664,612,17);c.clip();c.drawImage(trace,-332,-306,664,627)
  c.restore()
  small('FUTURE AGI',79,238)
  hero('5,180,852',72,377,121,a,white,'left',711)
  text('offline comparisons',81,501,53,white,630,'left')
  text('Across the project’s first 11 evaluation jobs.',81,589,30,silver,520,'left',685)
  text('Separate handover trace verified in Observe.',81,639,30,silver,520,'left',685)
 }
 function agentPair(a,t){
    cast.slice(1).forEach((bot,i)=>{
       bot.root.visible=true;bot.root.position.set((i?1:-1)*1.32,.01+.1*sin(t*2+i),0)
       bot.root.rotation.y=(i?-.51:.51)+.12*sin(t);bot.root.scale.setScalar(1)
       bot.pose(t,false,i?'listen':'talk')
    })
    camera(lab,cos(t*.63)*.45,1.8,6.68-.39*ease(a/3),0,1.05,0,34)
    shade(true)
    text('Llama 3.1 8B',454,738,56,white);text('Qwen3 8B',1146,738,56,white)
    small('TOOL SELECTION    /    COLAB T4',800,823,ice,'center')
 }
 function hit(x,y,lines,a,b=false){
   const tint=b?gold:ice
   const o=out(a/.45)
   c.save();c.globalAlpha=o;c.translate(x,y+55*(1-o));c.scale(.96+.04*o,.96+.04*o)
   bar(0,0,690,196,tint,43)
   c.fillStyle=tint;c.beginPath();c.moveTo(b?40:626,174);c.lineTo(b?12:678,230);c.lineTo(b?117:565,187);c.fill()
   lines.forEach((line,i)=>text(line,41,69+i*63,48,ink,660,'left',612))
   c.restore()
 }
 const permutations=s=>s.length===1?[s]:Array.from(s,k=>permutations(s.replace(k,'')).map(x=>k+'  '+x)).flat()
 const orderings=permutations('ABCDE')
 const edit=[0,2.6,4,6.2,8,11.9,16,18.7,21.85,24.6,28.17,31.57,34.5,36.2,40.4,44,48.5,54,56.1,63.15,66,71,74,77.2,82,88,93,99,103,115.8,121.7,125.75,132]
 return t=>{
   const shot=edit.findLastIndex(x=>x<=t),a=t-edit[shot],b=edit[shot+1]-t
   c.save();night(t,shot%3===0);reset()
   if(shot===0||shot===1){
     badge.visible=true;portrait.pose(t,false,'listen')
     const k=out(t/1.4)
     badge.rotation.set(.08+.04*sin(t),-.25+1.69*(1-k),.13*cos(t))
     badge.position.set(shot?0:1.57,-.16+.05*sin(t*2),0)
     camera(lab,0,.43,shot?2.42+.27*a:5.4+.54*k,0,shot?.33:0,0,40)
     if(!shot){hero('Your best',76,300,112,a);hero('dispatcher',76,420,112,a-.16)
       hero('just gave notice.',76,550,96,a-.38,gold,'left',839)
     }else{shade(true);hero('His last shift.',800,770,74,a,white,'center')}
     small('ILLUSTRATIVE STORY',78,77,silver,'left',19)
   }else if(shot===2){
     keys.visible=true;keys.rotation.set(-.14,-.65+1.24*ease(a/2.2),.26*sin(3*a));keys.position.set(-1.36,.55-.65*ease(a/2.1),0)
     camera(lab,0,.7,5.1-.55*a,0,0,0,39)
     hero('You get',845,365,98,a);hero('the keys.',845,482,98,a-.12,ice)
   }else if(shot===3){
     fly(t,-4+3*a,a/1.8,0);caption('THE KNOWLEDGE GAP','What about his judgment?',a)
   }else if(shot===4){
     glyphs(a);hero('What happens to',800,341,100,a,white,'center')
     hero('everything he knows?',800,470,112,a-.2,ice,'center')
   }else if(shot===5)logo(a)
   else if(shot===6||shot===7){
     characterShot(shot===6?0:1,.6*a,t,shot===6?1:-1)
     let x=shot===6?65:756
     hero(shot===6?'Unwritten':'Transferable',x,371,99,a,white,'left',781)
     hero(shot===6?'judgment.':'AI skills.',x,495,104,a-.14,ice,'left',780)
   }else if(shot===8)titleLine('01     /     RECREATE THE JOB','World Model Generator',a,'Rebuild the choices behind a working shift.')
   else if(shot===9)data(t,a)
   else if(shot===10){
     fly(t,1,clamp(a/3.5),2);shade();hero('9,164',70,355,166,a)
     hero('Amazon routes',78,510,75,a-.23,ice)
     text('Stop lists. Travel times. Past decisions.',80,612,35,white,580,'left')
   }else if(shot===11||shot===12){
     fly(t,-8+3.1*(t-31.57),clamp(a/3),shot===11?1:0)
     caption('THE APPRENTICE',shot===11?'Revisit the shift.':'Try a new choice.',a)
   }else if(shot===13||shot===14){
     race(t-36.2,1,true)
     caption('TWO STOPS LEFT    /    ESTIMATED DRIVE TIME',shot===13?'A is closer.':'Why did the route go to B?',a)
   }else if(shot===15||shot===16){
     const bot=shot===15;characterShot(bot?1:0,a,t,bot?1:-1)
     hit(bot?86:838,222,bot?['Why go to B first?','Does it have priority?']:['No deadline. Compare','the time to finish both.'],a,!bot)
     small(bot?'AI APPRENTICE':'SIMON    /    DISPATCH LEAD',bot?92:843,156,bot?ice:gold)
     text(bot?'The record tells us what.':'An expert tells us why.',800,814,51,white,640)
   }else if(shot===17)titleLine('02     /     SIMULATE THE CONSEQUENCES','Dream Engine',a,'One starting point. Two possible futures.')
   else if(shot===18)parallel(a)
   else if(shot===19){
     small('B FIRST    /    ONE SIMULATED EXAMPLE',800,212,ice,'center')
     hero('8.5 seconds',800,414,175,a,white,'center')
     text('less estimated driving',800,563,59,ice,600)
     text('99.5 seconds instead of 108',800,675,37,silver,540)
   }else if(shot===20){
     fly(t,-8+2.7*a,.3+.046*a,2);shade()
     for(let j=0;j<22;j++){const y=80+j*38;const x=1105+70*sin(j*.46+a)
       const k=1+Math.floor((a*24+j)%120)
       text(String(k).padStart(3,'0')+'     '+orderings[k-1],x,y,22,'#ffffff96',700,'left')
     }
     hero('5 stops.',70,296,119,a)
     hero('120 orders.',70,440,119,a-.2,ice)
     text('Check every order before choosing.',78,585,41,white,520,'left')
     text('Eligible deliveries without time windows',78,652,30,silver,500,'left')
   }else if(shot===21||shot===22){
     spin(t,t-71,true)
     small('03    /    PORTABLE RULE',71,168)
     if(shot===21){hero('Inheritance',66,342,103,a);hero('Package',66,469,103,a-.14,ice)}
     else{hero('188 bytes.',74,305,99,a);['Finish sooner','Two to five stops','Ask if restricted'].forEach((item,j)=>hero(item,78,456+j*63,43,a-.1*j,silver))}
   }else if(shot===23){
    const k=ease(a/3.1)
    for(let j=1;j<3;j++){const v=cast[j];v.root.visible=true;v.pose(t,false,j===1?'point':'wave')
     v.root.position.set(j===1?-1.8:1.8,.06,0);v.root.rotation.y=j===1?.55:-.45}
    cartridge.visible=true;cartridge.rotation.set(0,-.25+2*PI*k,-.16+.3*k)
    cartridge.scale.setScalar(.41-.29*ease((a-2.45)/1.2))
    cartridge.position.set(-1.22+2.85*k,1.2+.51*sin(k*PI),.42)
    camera(lab,.28*sin(a),1.94,6.52-.48*k,0,1,0,34)
    caption('THE HANDOVER','A fresh agent. No interview history.',a)
   }else if(shot===24)app(a)
   else if(shot===25)agentPair(a,t)
   else if(shot===26){
    small('3,052 SIMULATED ROUTES   /   WITH A SOFTWARE SCOPE CHECK',800,170,ice,'center')
    hero('2,055',450,394,153,a,white,'center');hero('997',1150,394,153,a-.18,gold,'center')
    text('completed',450,531,57,white);text('referred for review',1150,531,53,gold)
    text('Both systems reached the same outcomes as the explicit rule.',800,700,33,silver,560)
    text('Colab tool choices replayed locally. The planner calculated the stops.',800,757,28,silver,520)
   }else if(shot===27){night(t);hero('How often does it',800,367,107,a,white,'center')
     hero('match the next stop?',800,497,110,a-.13,ice,'center')}
   else if(shot===28)chart(a)
   else if(shot===29)stamp(a)
   else if(shot===30){
     fly(t,-7+2*a,.1+.15*a,1);shade()
     hero('People move on.',67,351,99,a)
     hero('Judgment can stay.',67,486,99,a-.49,ice)
   }else{
     logo(a,true)
     text('2021 Amazon Last Mile Routing Research Challenge Dataset  ·  Adapted for noncommercial research',800,793,23,silver,490)
     text('© Amazon.com, Inc. or its affiliates. All Rights Reserved.    creativecommons.org/licenses/by-nc/4.0/',800,835,22,silver,490)
   }
   for(const k of [4,11.9,21.85,28.17,36.2,54,63.15,71,82,88,103,115.8,125.75])streak(t,k,k===54||k===88?gold:ice)
   if([2,6,11,17,20,25,30].includes(shot)&&b<.18){
     c.fillStyle='rgba(3,6,11,'+(.8*ease(1-b/.18))+')';c.fillRect(0,0,W,H)
   }
   let fade=Math.max(1-clamp(t/.3),1-clamp((132-t)/.61))
   if(fade){c.fillStyle='rgba(3,5,9,'+fade+')';c.fillRect(0,0,W,H)}
   c.restore()
   return canvas
 }
}
