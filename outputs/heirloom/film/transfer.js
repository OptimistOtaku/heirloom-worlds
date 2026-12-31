// The staged office is illustrative. The two-leg data and result totals are audited separately.
import {character} from './cast.js'
import {deliveryVan} from '../web/scape.js'

export async function direct(ctx){
 const {T,c,canvas,render,city,room,cam,view,stage,crew,seconds,actors,bubble,desk,group,obj,cyl,orb,van,frames,street,arena,tag,text,grad,clamp,ease,sin,cos,pine,paper,mint,orange,ink,teal,cream,wood,oak,blue,dark}=ctx
 const {PI}=Math
 const clip=[]
 for(let n=0;n<96;n+=8){
  clip.push(...await Promise.all(Array.from({length:8},async(_,i)=>{
   const f=new Image();f.src='/shots/h'+(i+n)+'.jpg';await f.decode();return f
  })))
 }
 function appFrame(seconds){
  const frame=Math.min(95,Math.floor(seconds*9.6))
  const ix=frame<16?0:frame<38?1:frame<78?2:3
  c.fillStyle=pine;c.fillRect(0,0,1600,900)
  c.drawImage(clip[frame],72,0,1456,819)
  text('APP DEMO',77,859,26,mint,790)
  text(['Teach the agent to finish both stops sooner.','Load the rule into a fresh agent.','The fresh agent picks B first.','Add a priority delivery. The agent asks for help.'][ix],303,859,32,paper,670)
 }
 const ochre='#aa4819', steel='#385a62'
 function panel(label,title,detail,progress=1){
   c.save()
   const g=c.createLinearGradient(0,528,0,860)
   g.addColorStop(0,'rgba(3,35,32,0)');g.addColorStop(.57,'rgba(3,35,32,.92)');g.addColorStop(1,'rgba(3,35,32,.99)')
   c.fillStyle=g;c.fillRect(0,528,1600,372)
   const y=12*(1-ease(progress*2.2))
   text(label,63,688+y,24,mint,790)
   text(title,60,760+y,58,paper,600,'left','News',1480)
   text(detail,63,836+y,31,paper,510,'left','DM',1470)
   c.restore()
 }
 function story(label,head,sub,dt){
   grad('left',1)
   text(label,76,211,26,mint,760)
   for(let i=0;i<head.length;i++)
     text(head[i],72,316+i*99+22*(1-ease(dt)),90,paper,570,'left','News',920)
   sub.forEach((l,i)=>text(l,79,338+99*head.length+i*48,34,paper,530,'left','DM',845))
 }
 function icon(x,y,num,label,fill){
   tag(x-70,y-38,140,75,fill,20)
   text(num,x,y+1,37,paper,830,'center')
   if(label){tag(x-118,y+49,236,50,paper,13);text(label,x,y+74,25,ink,760,'center')}
 }
 const map=stage('#c9e0cf',10)
 obj(map,'#72aa9b',0,-1.1,0,90,.15,80)
 const foundation=group(map,0,0,0)
 obj(foundation,'#074a45',0,-.51,0,12,.77,9)
 obj(foundation,'#ffcb82',0,-.14,0,11.94,.12,8.94)
 obj(foundation,'#92c5a1',0,-.06,0,11.85,.11,8.85)
 const parts=[]
 // Assemble a small physical desk model street by street.
 for(let i=-1;i<=1;i++){
   obj(foundation,'#688083',i*3.65,.01,0,1.16,.06,8.85)
   obj(foundation,'#688083',0,.01,i*3,11.85,.061,1.02)
   for(let k=-9;k<=9;k++){
    if(Math.abs(k%7)>1)obj(foundation,paper,i*3.65,.05,k*.43,.033,.01,.19)
    if(Math.abs(k%7)>1)obj(foundation,paper,k*.58,.051,i*3,.28,.01,.033)
   }
 }
 for(let i=0;i<8;i++){
   const r=group(map,(i%4-1.5)*3.65,0,i<4?-1.5:1.5)
   parts.push(r)
   const height=[.64,.85,1.55,.62,.67,1.18,.7,1][i]
   const color=[paper,'#f6ca88','#e19466','#fec988'][i%4]
   obj(r,cream,0,.095,0,i%4===1||i%4===2?2.47:.94,.18,1.94)
   if(i%4===0||i%4===3||i===6){
    for(let j=-1;j<=1;j++){
     obj(r,wood,0,.51,j*.62,.09,.77,.09,cyl)
     const leaf=obj(r,j===0?'#699c3d':'#a4c350',0,.93+.1*j,j*.62,.38,.54,.37,orb)
     leaf.scale.y+=.04*i
    }
    continue
   }
   obj(r,color,0,.16+height/2,0,1.72,height,1.48)
   obj(r,cream,0,.19+height,0,1.86,.12,1.59)
   obj(r,i%2?'#cf6340':'#187770',0,.29+height,0,1.79,.13,1.51)
   obj(r,cream,-.38,.41+height,.18,.4,.19,.41)
   for(let k=-2;k<=2;k++)for(let j=0;j<(height>1?2:1);j++){
    obj(r,steel,k*.31,.44+j*.55,.747,.19,.31,.024)
    obj(r,steel,.866,.44+j*.55,k*.27,.02,.31,.14)
   }
 }
 const files=[]
 for(let i=0;i<3;i++){
   const g=group(map,-3.4+i*3.4,2,.35);files.push(g)
   obj(g,i===0?teal:i===1?'#df8245':'#194454',0,0,0,2.25,.12,2.7)
   for(let k=0;k<4;k++)obj(g,paper,0,.09+k*.045,0,1.99,.045,2.47).rotation.y=.009*k
   for(let k=0;k<5;k++)obj(g,k===0?teal:'#82a79e',-.08,.277,-.8+k*.38,k%2?1.47:1.22,.02,k===0?.21:.09)
 }
 const minivan=deliveryVan();map.add(minivan);minivan.scale.setScalar(.285)
 const routeDots=[]
 for(const [x,z] of [[-3.65,-3],[3.65,-3],[0,3],[0,0],[-3.65,0],[3.65,0]]){
   const g=group(map,x,.08,z);routeDots.push(g)
   obj(g,pine,0,.26,0,.035,.51,.035,cyl)
   obj(g,'#ffad22',0,.69,0,.21,.21,.21,orb)
 }
 function point(o,x=0,y=0,z=0){
   const p=o.localToWorld(new T.Vector3(x,y,z)).project(cam)
   return [(p.x+1)*800,(1-p.y)*450]
 }
 function build(a){
   const p=ease((a-4)/3)
   foundation.scale.set(.001+.999*ease((a-3.6)/2.1),1,.001+.999*ease((a-3.6)/2.1))
   files.forEach((f,i)=>{f.position.y=1.34+.15*sin(2*a+i)-2.81*ease((a-3.6-i*.19)/1.5);f.rotation.y=.15*sin(a*.82+i);f.scale.setScalar(1.09*(1-ease((a-4-i*.19)/1.3)));f.visible=f.scale.x>.01})
   parts.forEach((o,i)=>{o.visible=a>5+.24*i;o.scale.y=.001+ease((a-5-.24*i)/1.7)})
   routeDots.forEach((o,i)=>o.scale.setScalar(.001+ease((a-7-.25*i)/1.2)))
   minivan.visible=a>8;minivan.position.set(0,.053,-2.45+clamp((a-8)/6)*5)
   view(map,1.6+5*p,10+2*p,9.4+2*p,0,.54-.7*p,.73,42+3*p)
   if(a<4.8)files.forEach((f,i)=>{
      const [x,y]=point(f,0,0,0)
      c.save();c.globalAlpha=1-ease((a-3.8)/.65)
      tag(x-125,y-35,250,70,pine,20);text(['Stop lists','Drive times','Past choices'][i],x,y,28,paper,760,'center')
      c.restore()
   })
   if(a<7){tag(52,40,707,55,pine,15);text('Process mining    /    van der Aalst et al.',77,69,25,mint,710);panel('01   /   WORLD MODEL GENERATOR','Rebuild the job on Simon’s desk.','We turn stop lists, travel times and past decisions into a working simulation.',a)}
   else panel('REAL AMAZON DATA     /     ILLUSTRATIVE 3D OFFICE','9,164 routes become practice material.','When the agent picks a stop, the clock advances and the remaining work changes.',a-7)
 }
 // Directional drive estimates from the median training contrast.
 function chartWorld(a,b){
   const distance=6.9,mid=3.45
   const q=clamp(a/9.65), first=b?69.1:65.7,total=b?99.5:108
   const elapsed=Math.min(total,q*111)
   const progress=elapsed<=first?elapsed/first:1+(elapsed-first)/(total-first)
   const direction=b?1:-1
   const x=progress<=1?direction*mid*progress:direction*mid*(3-2*progress)
   return {x,progress,elapsed,total,direction}
 }
 const paths=group(city,0,.1,0)
 const chips=[-1,1].map((sign,i)=>{
   const tip=group(paths,0,0,sign*6.6)
   obj(tip,paper,0,.033,0,.63,.05,.63,cyl)
   obj(tip,i?teal:ochre,0,.077,0,.49,.064,.49,cyl)
   obj(tip,ink,0,1.08,0,.05,2,.05,cyl)
   return tip
 })
 const near=obj(paths,'#fba154',0,.14,0,.22,.049,.01)
 const onward=obj(paths,'#17d9ad',0,.125,0,.26,.046,.01)
 paths.visible=false
 function route(a,b,preview=false){
   const {x,progress,direction}=chartWorld(a,b)
   paths.visible=true
   van.position.set(.11,.17,preview?0:x*6.6/3.45)
   van.rotation.y=(b?0:PI)+PI*ease((progress-.93)/.16)
   const len=Math.min(1,progress)
   near.position.z=direction*3.3*len;near.scale.z=Math.max(.002,len*6.6)
   onward.position.z=direction*6.6*(1-Math.max(0,progress-1))
   onward.scale.z=Math.max(.002,13.2*(progress-1))
   near.visible=onward.visible=!preview
   view(city,16.6,23.9,1.4*sin(a*.21),0,0,0,preview?37:41)
   const dots=chips.map(p=>point(p,0,2,0));paths.visible=false
   return dots
 }
 function two(a){
   for(let i=0;i<2;i++){
     c.save();c.beginPath();c.rect(800*i,0,800,900);c.clip()
     c.translate(400+i*800,0);c.scale(.98,.98);c.translate(-800,0)
     const dots=route(a,i)
     for(let j=0;j<2;j++)icon(dots[j][0],dots[j][1],j?'B':'A','',j?pine:ochre)
     c.restore()
   }
   tag(797,0,6,900,paper,0)
   for(let i=0;i<2;i++){
    const pos=400+i*800
    tag(i*800,0,800,139,i?pine:'#77381e',0)
    text(i?'B first':'A first',pos,50,46,paper,750,'center')
    text(i?'69.1 s  +  30.4 s':'65.7 s  +  42.3 s',pos,104,33,paper,570,'center')
   }
   panel('02   /   DREAM ENGINE      ·      ESTIMATED DRIVE TIME','The second leg changes the answer.','Starting at B takes longer at first. Going from B to A is quicker than going from A to B.',a)
   for(let i=0;i<2;i++){
    const v=chartWorld(a,i)
    const pos=400+800*i
    tag(pos-141,543,282,87,i?pine:'#77381e',23)
    text(v.elapsed.toFixed(1)+' s',pos,586,46,paper,740,'center')
   }
 }
 // The cartridge is a visual metaphor for a small declarative JSON contract.
 const lab=stage('#bae2d6',6)
 obj(lab,'#abcebb',0,-.33,0,80,.33,60)
 for(let i=-10;i<=10;i++){
   obj(lab,'#d6e5ce',0,-.153,i,28,.01,.021)
   obj(lab,'#d6e5ce',i,-.153,0,.021,.01,24)
 }
 const pad=(x)=>{
   for(const [j,color]of [dark,oak,pine,'#488d82'].entries())
     obj(lab,color,x,-.075+j*.103,0,1.31-j*.08,.12,1.31-j*.08,cyl)
 }
 pad(-2.2);pad(2.2)
 const sender=character(T,'bot'),receiver=character(T,'successor')
 for(const [j,p]of [sender,receiver].entries()){
    lab.add(p.root);p.root.position.set(j?2.2:-2.2,.285,0);p.root.rotation.y=j?-.48:.48
 }
 const packet=group(lab,0,1.74,.5)
 obj(packet,pine,0,0,0,1.27,.98,.28)
 obj(packet,teal,0,.04,.142,1.14,.77,.05)
 obj(packet,paper,0,.1,.19,.94,.49,.065)
 for(let j=-3;j<=3;j++)obj(packet,'#ffbe41',j*.145,-.437,.168,.083,.17,.026)
 for(let j=0;j<3;j++){
  obj(packet,j===0?pine:'#529278',-.093,.234-j*.144,.23,.56-j*.088,.048,.022)
  obj(packet,'#df8835',.327,.234-j*.144,.229,.065,.065,.023)
 }
 const lid=group(lab,0,.43,0)
 obj(lid,dark,0,-.093,0,2.41,.19,1.7)
 obj(lid,cream,0,.06,0,2.22,.16,1.56)
 obj(lid,ink,0,.153,0,1.43,.054,.5)
 for(let i=0;i<3;i++)obj(lid,orange,.74+.1*i,.16,.51,.063,.033,.063,cyl)
 const link=group(lab,0,.28,0)
 for(let j=-7;j<=7;j++)obj(link,'#e7ffd9',j*.23,0,0,.08,.08,.08,orb)
 function exchange(a){
   const r=ease((a-6.4)/5.3)
   sender.pose(a,false,a<8?'point':'listen');receiver.pose(a,a>10,a<9?'listen':'wave')
   receiver.root.rotation.y=-.65+.51*r
   packet.position.set(-.12+1.99*r,1.91+.12*sin(2*a)+.54*sin(r*PI)-.38*r,.42+.14*r)
   packet.scale.setScalar(1.28-.76*r)
   packet.rotation.y=.37*sin(a*1.1)-2*PI*r
   lid.visible=a<7
   view(lab,1.38*cos(a*.41),3.85,7.3+.69*sin(a*.27),.8*r,1.25,.12,33)
   if(a<7){
    tag(100,69,1400,92,pine,18)
    text('Finish sooner',325,116,35,paper,730,'center')
    text('2 to 5 stops',800,116,35,paper,730,'center')
    text('Ask if restricted',1275,116,35,paper,730,'center')
    panel('03   /   INHERITANCE PACKAGE','Simon’s rule fits in 188 bytes.','The file tells a compatible planner what to optimize, when to use it and when to ask.',a)
   }else{
    tag(80,71,442,71,pine,16);text('Apprentice',301,108,31,paper,700,'center')
    tag(1098,71,428,71,ochre,16);text('Fresh planner',1312,108,31,paper,700,'center')
    panel('HANDOVER    /    A NEW PROCESS LOADS THE FILE','The new agent never met Simon.','It already knows how to plan. It gets the rule, today’s stops and the drive times.',a-7)
   }
 }
 const fresh=character(T,'successor')
 room.add(fresh.root);fresh.root.position.set(0,1.014,.72);fresh.root.scale.setScalar(.50);fresh.root.visible=false;fresh.fresh=true
 const original=crew[2]
 const title=(t,dt)=>{
  street(1+dt*.63)
  if(t<6)story('A FICTIONAL STORY    /    REAL AMAZON ROUTE DATA',['Imagine Amazon’s','best dispatcher','is leaving.'],['How do you keep what he knows?'],dt)
  else if(t<24)story('THE DECISION HE NEVER WROTE DOWN',['Heirloom Worlds'],['Turn a departing expert’s judgment','into a skill another agent can use.'],dt)
  else{
    story('HEIRLOOM WORLDS',['Keep the skill','on the next shift.'],['Bring one decision your team','still takes to the same person.'],dt)
    tag(0,802,1600,98,pine,0)
    text('2021 Amazon Last Mile Routing Research Challenge Dataset   ·   Adapted for noncommercial research   ·   CC BY-NC 4.0',56,832,21,paper,580)
    text('© Amazon.com, Inc. or its affiliates. All Rights Reserved.     creativecommons.org/licenses/by-nc/4.0/     ·     Illustrative office and streets',56,866,19,mint,520)
  }
 }
 function metric(a,num,l1,l2,l3){
   street(1.3+.62*a);grad('left',1);c.fillStyle='#092a291a';c.fillRect(0,0,1600,900)
   text(l1,68,209,26,mint,780)
   text(num,62,368+22*(1-ease(a*1.7)),128,paper,780,'left','DM',930)
   text(l2,69,510,56,paper,600,'left','News',1016)
   l3.forEach((v,j)=>text(v,70,613+j*49,32,paper,550,'left','DM',990))
 }
 const board=group(map,0,.13,0)
 const pts=[[-3.65,3],[-3.65,0],[-3.65,-3],[0,-3],[0,0],[3.65,0]]
 const routes=[]
 function walk(list,left){
   if(!left.length){routes.push(list);return}
   for(const j of left)walk([...list,j],left.filter(v=>v!==j))
 }
 walk([0],[1,2,3,4,5])
 const segments=Array.from({length:5},(_,i)=>obj(board,teal,0,.06+i*.014,0,.145,.079,1))
 board.visible=false
 function lookahead(a){
    files.forEach(f=>f.visible=false);parts.forEach(p=>{p.visible=true;p.scale.y=1});foundation.scale.setScalar(1)
    board.visible=true;routeDots.forEach(d=>d.scale.setScalar(1))
    minivan.visible=true;minivan.position.set(-3.65,.17,3);minivan.rotation.y=PI
    const k=Math.min(119,Math.floor(ease(a/5)*120))
    segments.forEach((s,i)=>{
       const [x,z]=pts[routes[k][i]],[X,Z]=pts[routes[k][i+1]]
       s.position.set((x+X)/2,2.49+i*.015,(z+Z)/2)
       s.scale.z=Math.hypot(X-x,Z-z);s.rotation.y=Math.atan2(X-x,Z-z)
    })
    view(map,1.5*sin(a*.6),17.8,2.2,0,.4,1.15,36)
    tag(50,52,678,93,pine,17);text('Order '+String(k+1).padStart(3,'0')+' of 120',86,100,42,paper,760)
    tag(1123,56,428,68,paper,18);text('Illustrative paths',1337,92,26,pine,700,'center')
    panel('DREAM ENGINE    /    FIVE UNRESTRICTED STOPS','Five stops. 120 ways to finish.','Compare the estimated driving time of every order and choose the shortest.',a)
    board.visible=false
 }
 function proof(t,a){
   street(a*.55+1)
   c.fillStyle='#042e2bed';c.fillRect(0,0,1600,900)
   c.drawImage(frames.trace,55,54,796,739)
   text('FUTURE AGI    /    PROJECT TOTAL',910,202,26,mint)
   text('5,180,852',901,314,100,paper,770,'left','DM',636)
   text('offline comparisons',910,414,51,paper,600,'left','News')
   text('Agent Learning Kit scored decisions',912,517,30,paper,500)
   text('across multiple policies.',912,558,30,paper,500)
   text('We also verified 15 stages of a',912,647,30,mint,590)
   text('separate handover in Observe.',912,688,30,mint,590)
   text('Local report from the verified trace',57,838,24,paper,520)
 }
 const cuts=[0,6,12,18,24,31,38,45,52,58,65,71,81,87,94,100,107,115,121,127,135,142,151,157,164]
 return time=>{
   if(time>=115&&time<125){appFrame(time-115);return canvas}
   const t=time<115?time:time-10
   const i=cuts.findLastIndex(n=>n<=t),a=t-cuts[i]
   c.save();c.fillStyle=pine;c.fillRect(0,0,1600,900)
   const inherited=t>=115
   original.root.visible=!inherited;fresh.root.visible=inherited
   crew[2]=inherited?fresh:original
   crew[0].root.visible=!inherited
   if(i===0||i===3||i===23)title(t,a)
   else if(i===1)actors(t,1,a,['Simon, who makes the hard calls','when you leave tomorrow?'],'think')
   else if(i===2){
    actors(t,0,a,['My logs show which stop I picked.','They don’t explain why.'],'talk')
    panel('THE PROBLEM','The team loses the unwritten rules.','A new planner can copy yesterday’s choice and still miss what mattered.',a)
   }
   else if(i===4||i===5)build(t-24)
   else if(i===6)metric(a,'80.50%','LEARNING FROM HISTORY     /     CATBOOST + XGBOOST','of recorded next stops matched',['Two models compared the leading stops on 430,179 decisions.','But matching a choice doesn’t explain it.'])
   else if(i===7){
     const dots=route(a,0,true)
     dots.forEach(([x,y],j)=>icon(x,y,j?'B':'A',j?'69.1 seconds':'65.7 seconds',j?pine:ochre))
     panel('A REAL TRAINING EXAMPLE     /     TWO STOPS LEFT','A is quicker to reach. The route went to B.','Were the packages urgent, or was there a quicker way to finish?',a)
   }
   else if(i===8){actors(t,2,a,['Why go farther first?','Does B have priority?'],'point');panel('FOCUSED QUESTION     /     CRITICAL DECISION METHOD, KLEIN ET AL.','Ask only where the explanations differ.','Logs can’t tell the agent which goal matters. Simon can.',a)}
   else if(i===9)actors(t,0,a,['No deadline here. Compare how','long it takes to finish both stops.'],'talk')
   else if(i===10){street(1+.8*a);story('02    /    DREAM ENGINE',['One starting point.','Two possible','futures.'],['The agent tries both orders in simulation','before recommending a stop.'],a)}
   else if(i===11)two(a)
   else if(i===12)metric(a,'8.5 seconds','STOP B FIRST    /    ONE SIMULATED EXAMPLE','less estimated driving',['A first takes 108 seconds. B first takes 99.5.','The lesson is to compare the whole finish.'])
   else if(i===13)lookahead(a)
   else if(i===14){actors(t,2,a,['What if a parcel has a deadline?','I’ll ask before changing the route.'],'think')}
   else if(i===15||i===16)exchange(t-100)
   else if(i===17){actors(t,2,a,['I can compare all five stops.','I’ll ask about any special priority.'],'wave');panel('FRESH AGENT    /    NEW SHIFT','One rule travels to a new planner.','The new planner gets the rule without Simon’s conversation or answer sheet.',a)}
   else if(i===18)metric(a,'2,413 of 2,413','REVOCATION    /    THE MANAGER STAYS IN CONTROL','original next stops restored',['We removed the skill and checked each next decision.','The underlying planner kept its original behavior.'])
   else if(i===19)metric(a,'6.2% less','SIMULATION    /    FINAL FIVE STOPS ONLY','estimated driving time',['Against the original planner on 2,413 eligible endings.','1,129 shorter. 1,284 tied. None longer.','639 other routes were excluded by the eligibility check.'])
   else if(i===20)proof(t,a)
   else if(i===21)arena(a*1.23)
   else if(i===22){actors(t,1,a,['Now the next shift can use','Simon’s trick, even after he’s gone.'],'talk')}
   c.restore()
   const fade=Math.max(1-clamp(t/.5),1-clamp((164-t)/.55))
   if(fade){c.fillStyle='rgba(4,40,35,'+fade+')';c.fillRect(0,0,1600,900)}
   return canvas
 }
}
