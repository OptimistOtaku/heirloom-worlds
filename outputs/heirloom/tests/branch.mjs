import assert from 'node:assert/strict'
import {readFileSync} from 'node:fs'
import {inflateSync} from 'node:zlib'
import {compileCity} from '../web/replay.js'
import {branch} from '../web/branch.js'

const archive=readFileSync('data/city.bin')
const {routes}=JSON.parse(readFileSync('data/city.json'))
const distance=(a,b)=>Math.hypot(b.x-a.x,b.z-a.z)
const road=v=>Math.abs(v-12*Math.round(v/12))

function check(leg,from,to){
  const {code,path,pose}=leg
  assert.equal(code,to.code)
  assert.notEqual(path[0],from)
  assert.notEqual(path.at(-1),to)
  assert.equal(distance(path[0],from),0)
  assert.equal(distance(path.at(-1),to),0)
  assert.equal(distance(pose(0),from),0)
  assert.ok(distance(pose(1),to)<1e-8)
  let total=0
  for(let j=1;j<path.length;j++){
    const a=path[j-1],b=path[j]
    assert.ok(distance(a,b)>0)
    assert.ok(Math.min(road(b.x),road(b.z))<1.8)
    assert.ok(Math.min(road((a.x+b.x)/2),road((a.z+b.z)/2))<1.8)
    total+=distance(a,b)
  }
  // Smoothstep covers 5/32 of the road by a quarter of the animation.
  // Check distance and heading on the actual segment, including turns.
  for(const [t,fraction] of [[.25,5/32],[.5,.5],[.75,27/32]]){
    const p=pose(t)
    let remaining=fraction*total
    for(let j=1;j<path.length;j++){
      const a=path[j-1],b=path[j],d=distance(a,b)
      if(remaining<=d+1e-8){
        assert.ok(Math.abs(distance(a,p)-remaining)<1e-8)
        assert.ok(Math.abs(distance(b,p)+remaining-d)<1e-8)
        assert.ok(Number.isFinite(p.heading))
        if(remaining>1e-8 && remaining<d-1e-8)
          assert.equal(p.heading,Math.atan2(b.x-a.x,b.z-a.z))
        break
      }
      remaining-=d
    }
  }
}

let offset=0,count=0,disagreements=0
for(const [number,[,,size,bytes]] of routes.entries()){
  const rows=JSON.parse(inflateSync(archive.subarray(offset,offset+bytes)))
  offset+=bytes
  const city=compileCity({number,rows})
  const before=JSON.stringify(city)
  const byCode=new Map(city.stops.map(s=>[s.code,s]))
  const [depot,first]=city.stops
  for(const i of [-1,null,.5,NaN,size-1,size])
    assert.throws(()=>branch(city,i,first.code),RangeError)
  for(const code of [null,undefined,'',depot.code,first.code])
    assert.throws(()=>branch(city,1,code),RangeError)
  const start=branch(city,0,first.code)
  assert.throws(()=>start.pose(NaN),RangeError)
  assert.deepEqual(start.pose(-1),start.pose(0))
  assert.deepEqual(start.pose(2),start.pose(1))
  for(let i=0;i<size-1;i++){
    const from=city.stops[i],actual=city.stops[i+1],proposed=byCode.get(from.proposal)
    const recorded=branch(city,i,actual.code)
    const planner=branch(city,i,from.proposal)
    check(recorded,from,actual)
    check(planner,from,proposed)
    assert.equal(recorded.path.length,city.legs[i].length)
    recorded.path.forEach((p,j)=>assert.equal(distance(p,city.legs[i][j]),0))
    if(actual===proposed)assert.deepEqual(planner.pose(.37),recorded.pose(.37))
    else disagreements++
    count++
  }
  assert.equal(JSON.stringify(city),before)
}
assert.equal(offset,archive.length)
assert.equal(routes.length,3052)
assert.equal(count,430179)
assert.equal(disagreements,85099)
console.log(routes.length,'routes,',count,'paired departures,',disagreements,'different destinations')
