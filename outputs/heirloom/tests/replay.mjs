import assert from 'node:assert/strict'
import {readFileSync} from 'node:fs'
import {inflateSync} from 'node:zlib'
import {atTime,compileCity,nextMiss,locateDecision} from '../web/replay.js'

const archive=readFileSync('data/city.bin')
const catalog=JSON.parse(readFileSync('data/city.json'))
const gallery=JSON.parse(readFileSync('data/search.json')).cases
const reviews=new Map(gallery.map(c=>[c.id,c]))
for(const id of [-1,430179,NaN,3.5,null])assert.equal(locateDecision(catalog.routes,id),null)
let offset=0,count=0,matches=0
const near=(a,b)=>Math.abs(a-b)<1e-6
const road=v=>Math.abs(v-12*Math.round(v/12))
for(const [number,[,,size,bytes]] of catalog.routes.entries()){
  const rows=JSON.parse(inflateSync(archive.subarray(offset,offset+bytes)))
  offset+=bytes
  const city=compileCity({number,rows})
  assert.deepEqual(locateDecision(catalog.routes,count),{route:number,stop:0})
  assert.deepEqual(locateDecision(catalog.routes,count+size-2),{route:number,stop:size-2})
  assert.equal(city.stops.length,size)
  assert.equal(new Set(city.stops.map(s=>s.x*200+s.z)).size,size)
  assert.equal(atTime(city,-1).index,0)
  assert.equal(atTime(city,city.duration+1).index,size-1)
  for(let i=0;i<size;i++){
    const s=city.stops[i]
    assert.equal(s.code,rows[i][0])
    const pose=atTime(city,city.times[i])
    assert.equal(pose.index,i)
    assert.ok(near(pose.x,s.x) && near(pose.z,s.z) && Number.isFinite(pose.heading))
    if(i===size-1)break
    if(reviews.has(count)){
      const c=reviews.get(count)
      assert.deepEqual(locateDecision(catalog.routes,c.id),{route:number,stop:c.step-1})
      assert.deepEqual([s.code,s.proposal,city.stops[i+1].code,!!s.ask,!!s.expanded],
        [c.current,c.proposal,c.actual,c.ask,c.expanded])
      reviews.delete(count)
    }
    count++
    matches+=Number(s.proposal===city.stops[i+1].code)
    assert.ok(city.times[i]<city.times[i+1])
    const frame=atTime(city,(city.times[i]+city.times[i+1])/2)
    assert.ok(frame.progress>0 && frame.progress<1 && Number.isFinite(frame.heading))
    const path=city.legs[i]
    for(let j=1;j<path.length;j++){
      const p=path[j],prev=path[j-1]
      assert.ok(Math.min(road(p.x),road(p.z))<1.8)
      assert.ok(Math.min(road((p.x+prev.x)/2),road((p.z+prev.z)/2))<1.8)
      assert.ok(city.distances[i][j]>city.distances[i][j-1])
    }
  }
  const first=city.stops.findIndex((s,i)=>s.proposal && s.proposal!==city.stops[i+1].code)
  assert.equal(nextMiss(city,size-1),first)
}
assert.equal(count,430179)
assert.equal(reviews.size,0)
assert.equal(matches,345080)
assert.equal(offset,archive.length)
console.log(catalog.routes.length,'routes,',count,'legs,',matches,'matching proposals')
