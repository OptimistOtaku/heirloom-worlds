import {branch} from './branch.js'

const top=52
const green='#00845c'
const day={land:'#dbe7d4',curb:'#c1d3bd',road:'#fff8e9',dot:'#91a59a',divider:'#a2b6a8'}
const dark={land:'#122c33',curb:'#223b44',road:'#35505a',dot:'#8ca5a8',divider:'#54727b'}

function van(g,x,y,heading){
  g.save()
  g.translate(x,y)
  g.rotate(-heading)
  g.fillStyle='#172d38'
  g.beginPath()
  g.roundRect(-8,-13,16,26,4)
  g.fill()
  g.fillStyle='#ffb100'
  g.beginPath()
  g.roundRect(-6,-11,12,22,3)
  g.fill()
  g.fillStyle='#ffcf53'
  g.fillRect(-5,-10,10,12)
  g.fillStyle='#24546a'
  g.fillRect(-5,4,10,4)
  g.fillStyle='#fffee5'
  for(const i of [-5,2])g.fillRect(i,9,3,2)
  g.restore()
}

export function createFlatTwins(canvas){
  const g=canvas.getContext('2d')
  let scene,zoomLevel=1,last

  function setCase(city,index,left,right,recorded,alternative){
    const actual=city.stops[index+1]
    if(!actual || actual.code!==recorded)throw new Error('Recorded stop differs from route')
    // Fit both choices even while the inherited proposal is inactive.
    const points=[...left.path,...right.path,actual]
    if(alternative)points.push(...branch(city,index,alternative).path)
    const xs=points.map(p=>p.x),zs=points.map(p=>p.z)
    const x0=Math.min(...xs),x1=Math.max(...xs),z0=Math.min(...zs),z1=Math.max(...zs)
    if(scene?.city!==city || scene.index!==index)reset()
    scene={city,index,left,right,actual,cx:(x0+x1)/2,cz:(z0+z1)/2,dx:x1-x0,dz:z1-z0}
    last=null
  }

  function pane(leg,color,w,h,scale,palette,progress){
    const {city,index,actual,cx,cz}=scene
    const x=p=>w/2+(p.x-cx)*scale
    const y=p=>(h+top)/2+(p.z-cz)*scale
    const origin=city.stops[index],destination=leg.path.at(-1)
    g.beginPath()
    g.rect(0,0,w,h)
    g.clip()
    g.fillStyle=palette.land
    g.fillRect(0,0,w,h)
    for(const [fill,r] of [[palette.curb,2.15],[palette.road,1.8]]){
      g.fillStyle=fill
      for(let i=-72;i<=72;i+=12){
        g.fillRect(x({x:i-r}),0,2*r*scale,h)
        g.fillRect(0,y({z:i-r}),w,2*r*scale)
      }
    }
    g.beginPath()
    g.rect(0,top,w,h-top)
    g.clip()
    function dot(p,r,fill){
      g.fillStyle=fill
      g.beginPath()
      g.arc(x(p),y(p),r,0,Math.PI*2)
      g.fill()
    }
    for(const p of city.stops)dot(p,Math.min(3,scale*.45),palette.dot)
    g.lineJoin=g.lineCap='round'
    g.beginPath()
    for(const p of leg.path)g.lineTo(x(p),y(p))
    g.lineWidth=8
    g.strokeStyle='#fffef8'
    g.stroke()
    g.lineWidth=5
    g.strokeStyle=color
    g.stroke()

    // Prefer badges perpendicular to travel, outside the van's footprint.
    // Keep them fixed during playback, even for adjacent curb slots.
    const pins=[[origin,origin.code,'#183649'],[destination,leg.code,color]]
    if(leg.code===actual.code)pins[1][2]=green
    else pins.push([actual,actual.code,green])
    const occupied=pins.map(([p])=>[x(p),y(p)])
    const vertical=Math.abs(origin.x-destination.x)<Math.abs(origin.z-destination.z)
    pins.forEach(([p,code,ink],i)=>{
      let px,py
      for(let j=0;j<8;j++){
        const angle=(vertical?Math.PI/2:0)+i*Math.PI+j*Math.PI/4
        px=x(p)+Math.sin(angle)*36
        py=y(p)+Math.cos(angle)*36
        if(px>17 && px<w-17 && py>top+17 && py<h-17 &&
          occupied.every(([u,v])=>Math.hypot(u-px,v-py)>32))break
      }
      occupied.push([px,py])
      g.strokeStyle=ink
      g.lineWidth=2
      g.beginPath()
      g.moveTo(x(p),y(p))
      g.lineTo(px,py)
      g.stroke()
      dot(p,6,'#fffef8')
      dot(p,4,ink)
      g.fillStyle=ink
      g.strokeStyle='#fffef8'
      g.beginPath()
      g.arc(px,py,15,0,Math.PI*2)
      g.fill()
      g.stroke()
      g.fillStyle='#fff'
      g.font='bold 12px DM, sans-serif'
      g.textAlign='center'
      g.fillText(code,px,py+4)
    })
    const p=leg.pose(progress)
    van(g,x(p),y(p),p.heading)
  }

  function draw(progress,night){
    const width=canvas.clientWidth,height=canvas.clientHeight
    const ratio=Math.min(2,globalThis.devicePixelRatio || 1)
    const wide=width>=720,w=wide?width/2:width,h=wide?height:height/2
    if(!scene || !w || h<=top)return
    if(last?.width!==width || last.height!==height || last.ratio!==ratio){
      canvas.width=Math.round(width*ratio)
      canvas.height=Math.round(height*ratio)
      g.setTransform(ratio,0,0,ratio,0,0)
    }else if(last.progress===progress && last.night===night && last.zoomLevel===zoomLevel)return
    last={width,height,ratio,progress,night,zoomLevel}
    const {left,right,dx,dz}=scene
    const scale=zoomLevel*Math.min(w/26,Math.max(40,w-96)/Math.max(1,dx),
      Math.max(40,h-top-80)/Math.max(1,dz))
    const palette=night?dark:day
    g.save()
    pane(left,'#2265b6',w,h,scale,palette,progress)
    g.restore()
    g.save()
    g.translate(wide?w:0,wide?0:h)
    pane(right,'#d06725',w,h,scale,palette,progress)
    g.restore()
    g.fillStyle=palette.divider
    if(wide)g.fillRect(w-.5,0,1,h)
    else g.fillRect(0,h-.5,w,1)
  }

  function zoom(factor){zoomLevel=Math.max(.4,Math.min(4,zoomLevel*factor))}
  function reset(){zoomLevel=1}
  function dispose(){scene=last=null}
  return {setCase,draw,zoom,reset,dispose}
}
