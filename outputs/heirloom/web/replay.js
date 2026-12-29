// One deterministic event clock drives the driver, trail, labels and controls.
// Distances and seconds below are model units, never delivery observations.
const clamp = (x,a,b) => Math.max(a, Math.min(b,x))
const length = (a,b) => Math.hypot(b.x-a.x,b.z-a.z)
const mix = (a,b,t) => ({x:a.x+(b.x-a.x)*t,z:a.z+(b.z-a.z)*t})
export const smooth = t => t*t*(3-2*t)
const street = v => 12*Math.round(v/12)

// The review index counts departures globally, starting at zero. Each route
// includes a final stop with no decision. Never carry that stop into the next route.
export function locateDecision(routes,id){
  if(!Number.isSafeInteger(id) || id<0)return null
  for(let route=0;route<routes.length;route++){
    const count=routes[route][2]-1
    if(id<count)return {route,stop:id}
    id-=count
  }
  return null
}

function place(x,z,used) {
  // Find the closest unused curb slot. Consecutive stops with identical source
  // coordinates remain distinct. Keep junctions clear for turning.
  const u=2*Math.round(x/2), v=2*Math.round(z/2)
  let best, score=Infinity
  for(let r=0;r<=144;r+=2) {
    for(let i=-r;i<=r;i+=2) {
      consider(u+i,v-r); consider(u+i,v+r)
      consider(u-r,v+i); consider(u+r,v+i)
    }
    if(score < (r+1)**2) break
  }
  function consider(a,b){
    if(Math.max(Math.abs(a),Math.abs(b))>72 || (a%12===0)===(b%12===0))return
    const id=a*200+b
    const d=(x-a)**2+(z-b)**2
    if(d<score && !used.has(id)){score=d;best={x:a,z:b,id}}
  }
  if(!best)throw Error('City capacity exceeded')
  used.add(best.id)
  return {x:best.x,z:best.z}
}

export function streetLeg(a,b){
  const vertical=a.x%12===0
  const road=vertical?'x':'z', axis=vertical?'z':'x'
  const corners=[]
  if(b[road]%12){
    corners.push({[road]:a[road],[axis]:b[axis]})
  }else if(a[road]!==b[road]){
    const crossing=street((a[axis]+b[axis])/2)
    for(const p of [a,b])corners.push({[road]:p[road],[axis]:crossing})
  }
  const pts=[a,...corners,b], path=[a]
  for(let i=1;i<pts.length-1;i++){
    const p=pts[i], prev=pts[i-1], next=pts[i+1]
    const start=mix(p,prev,1.3/length(p,prev)), end=mix(p,next,1.3/length(p,next))
    for(let j=0;j<=6;j++){
      const t=j/6
      path.push(mix(mix(start,p,t),mix(p,end,t),t))
    }
  }
  path.push(b)
  const distances=[0]
  for(let j=1;j<path.length;j++)distances.push(distances.at(-1)+length(path[j-1],path[j]))
  return {path,distances}
}

export function compileCity({number,rows}){
  const used=new Set()
  const stops=rows.map(([code,zone,x,z,proposal,ask,expanded])=>
    ({code,zone,...place(x,z,used),proposal,ask,expanded}))
  const legs=[], times=[0], distances=[]
  for(let i=1;i<stops.length;i++){
    const {path,distances:d}=streetLeg(stops[i-1],stops[i])
    legs.push(path);distances.push(d)
    times.push(times.at(-1)+.7+Math.sqrt(d.at(-1))*.43)
  }
  return {seed:number+1,stops,legs,distances,times,duration:times.at(-1)}
}

export function pathPose(path,d,progress){
  const target=progress*d.at(-1)
  let j=1
  while(j<d.length-1 && target>d[j])j++
  const a=path[j-1], b=path[j]
  return {...mix(a,b,(target-d[j-1])/(d[j]-d[j-1])), heading:Math.atan2(b.x-a.x,b.z-a.z)}
}

function pose(city,i,progress){
  return pathPose(city.legs[i],city.distances[i],progress)
}

export function atTime(city,seconds){
  const time=clamp(seconds,0,city.duration), {times}=city
  let index=0
  while(index+1<times.length && time>=times[index+1])index++
  if(index===times.length-1)
    return {...pose(city,index-1,1),index,time,progress:1}
  const elapsed=time-times[index], dwell=.42
  const progress=smooth(Math.max(0,elapsed-dwell)/(times[index+1]-times[index]-dwell))
  const p=pose(city,index,progress)
  if(index && elapsed<dwell){
    const old=pose(city,index-1,1).heading, delta=p.heading-old
    p.heading=old+Math.atan2(Math.sin(delta),Math.cos(delta))*smooth(elapsed/dwell)
  }
  return {...p,index,time,progress}
}

export function nextMiss(city,index){
  for(let n=1;n<city.stops.length;n++){
    const j=(index+n)%city.stops.length
    if(city.stops[j].proposal && city.stops[j].proposal!==city.stops[j+1].code)return j
  }
  return -1
}
