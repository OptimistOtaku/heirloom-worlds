// Verify every selectable departure against an independent ranking of its
// opposing outcomes. The full catalog is available only to the examiner.
import {execFileSync} from 'node:child_process'
import assert from 'node:assert/strict'
import {compareCues,counterexample,rehearsalLink,skills} from '../web/contrast.js'

const source=[
  'import json',
  'from heirloom.parallel import experiment',
  'print(json.dumps(experiment().catalog))',
].join('\n')
const catalog=JSON.parse(execFileSync(process.env.PYTHON||'python',
  ['-B','-c',source],{encoding:'utf8',maxBuffer:4*1024*1024}))
assert.deepEqual(catalog.map(c=>c.version),skills.map(s=>s.version))
assert.equal(rehearsalLink(null,0),null)
const seen=new Set()
let checked=0
for(const {rows,skill,version,cues,pair} of catalog){
  assert.equal(cues.length,52)
  for(const anchor of rows){
    const url=new URL(rehearsalLink(version,anchor.row),'http://localhost/')
    assert.equal(url.searchParams.get('version'),version)
    assert.equal(Number(url.searchParams.get('skill')),skill)
    assert.equal(Number(url.searchParams.get('decision')),anchor.row+1)
    const target=counterexample(anchor,rows)
    const opposite=anchor.kind==='loss'?'gain':'loss'
    assert.equal(target.kind,opposite)
    assert.notEqual(anchor.route,target.route)
    const fields=BigInt(anchor.flags)
    let best=Infinity,expected
    for(const other of rows){
      if(other.kind!==opposite||other.route===anchor.route)continue
      const distance=(BigInt(other.flags)^fields).toString(2).replaceAll('0','').length
      const rank=distance+(anchor.station===other.station?0:.5)
      if(rank<best){
        best=rank
        expected=other.row
      }
    }
    assert.equal(target.row,expected)
    assert.equal(compareCues(anchor,target,cues).length,Math.floor(best))
    if(anchor.row===pair.gain)assert.equal(target.row,pair.loss)
    seen.add(anchor.row)
    checked++
  }
}
assert.equal(seen.size,2908)
assert.equal(checked,3109)
console.log(checked,'rule applications across',seen.size,'departures verified, including ties and neutral switches')
