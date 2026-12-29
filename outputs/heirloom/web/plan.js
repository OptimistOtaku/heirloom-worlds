// An explicitly labeled top-down map for browsers without WebGL2.
export function createPlan(canvas,city,select,manual){
  const g=canvas.getContext('2d')
  let mode='orbit',scale=1,w,h,cx=0,cz=0,drag,dirty=true,last={}
  const x=p=>w/2+(p.x-cx)*scale
  const z=p=>h/2+(p.z-cz)*scale
  const events=new AbortController()
  const on=(name,fn)=>canvas.addEventListener(name,fn,{signal:events.signal})
  function camera(choice){
    mode=choice==='reset'?'orbit':choice
    scale=0;dirty=true
  }
  function zoom(factor){
    scale=Math.min(60,Math.max(1,scale*factor))
    manual();mode='manual';dirty=true
  }
  on('pointerdown',e=>{
    canvas.setPointerCapture(e.pointerId)
    drag={x:e.offsetX,z:e.offsetY,cx,cz}
  })
  on('pointermove',e=>{
    if(!drag)return
    const dx=e.offsetX-drag.x,dz=e.offsetY-drag.z
    if(Math.hypot(dx,dz)>4){
      manual();mode='manual'
      cx=drag.cx-dx/scale;cz=drag.cz-dz/scale
      dirty=true
    }
  })
  on('pointerup',e=>{
    if(!drag)return
    if(Math.hypot(e.offsetX-drag.x,e.offsetY-drag.z)<5){
      let hit=-1,d=12
      city.stops.forEach((p,i)=>{
        const dist=Math.hypot(e.offsetX-x(p),e.offsetY-z(p))
        if(dist<d){d=dist;hit=i}
      })
      if(hit>=0)select(hit)
    }
    drag=null
  })
  on('lostpointercapture',()=>{drag=null})
  on('wheel',e=>{e.preventDefault();zoom(e.deltaY>0?.85:1.18)})
  function draw(f){
    const width=canvas.clientWidth,height=canvas.clientHeight
    if(!width || !height)return {visible:false}
    if(width!==w || height!==h){
      canvas.width=w=width;canvas.height=h=height
      scale=0
    }
    if(!scale){
      scale=Math.min(w,h)/(mode==='follow'?50:mode==='overview'?168:100)
      cx=mode==='overview'?0:f.x;cz=mode==='overview'?0:f.z
      dirty=true
    }
    if(mode==='follow'){cx=f.x;cz=f.z}
    const marker={x:x(f),y:z(f),visible:true}
    if(!dirty && f.time===last.time && f.night===last.night)return marker
    dirty=false;last=f
    const dark=f.night>.5
    g.fillStyle=dark?'#112334':'#bdd7c4';g.fillRect(0,0,w,h)
    g.fillStyle=dark?'#314657':'#fff7e5'
    for(let i=-72;i<=72;i+=12){
      g.fillRect(x({x:i-1.8}),0,scale*3.6,h)
      g.fillRect(0,z({z:i-1.8}),w,scale*3.6)
    }
    for(const [i,leg] of city.legs.entries()){
      g.beginPath()
      for(const p of leg)g.lineTo(x(p),z(p))
      g.strokeStyle=i<f.index?'#159864':i===f.index?'#00b878':'#71948e66'
      g.lineWidth=i===f.index?5:2;g.stroke()
    }
    function dot(p,r,color){
      g.beginPath();g.arc(x(p),z(p),r,0,2*Math.PI);g.fillStyle=color;g.fill()
    }
    for(const p of city.stops)dot(p,4,dark?'#dfe8cf':'#255847')
    const next=city.stops[f.index+1]
    const proposal=city.stops.find(p=>p.code===city.stops[f.index].proposal)
    for(const p of new Set([proposal,next])){
      if(!p)continue
      dot(p,16,'#fff')
      dot(p,14,p===next?'#00e996':'#ffad42')
      g.fillStyle='#112e27';g.font='bold 12px sans-serif';g.textAlign='center'
      g.fillText(p.code,x(p),z(p)+4)
    }
    dot(f,11,'#142e26');dot(f,8,'#ffbd21')
    return marker
  }
  return {draw,camera,zoom,dispose:()=>events.abort()}
}
