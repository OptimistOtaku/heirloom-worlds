import assert from 'node:assert/strict'
import {execFileSync} from 'node:child_process'
import { liveLeg, frame, placePins } from '../web/live-geometry.js'
import { compileCity } from '../web/replay.js'

const src = 'import json; from heirloom.dispatch import lab; print(json.dumps(lab.open(1383)["rows"]))'
const rows = JSON.parse(execFileSync(process.env.PYTHON||'python',['-B','-c',src],{encoding:'utf8'}))
const city = compileCity({ number: 1382, rows })
const stops = new Map(city.stops.map(p => [p.code, p]))
const state = { current: 'CN', target: 'AL', visited: ['NV', 'CN'], held: 'EI', alternatives: ['EI', 'ZF'] }
const left = liveLeg(stops, state)
const right = liveLeg(stops, { ...state, target: 'JO', alternatives: ['EK'] })
assert.deepEqual(left.pending.map(p => p.code), [...stops.keys()].filter(c=>!state.visited.includes(c)))
assert.deepEqual(left.pins.map(p => p.code), ['AL', 'EI', 'ZF'])
assert.ok(left.pins[1].held)
assert.equal(left.trail.at(-1).at(-1).code, 'CN')
for (const lane of [left, right]) {
  for (const t of [0, .1, .5, .9, 1]) {
    const pose = lane.pose(t)
    assert.ok([pose.x, pose.z, pose.heading].every(Number.isFinite))
    if (t === 0 || t === 1) {
      const endpoint = t ? lane.pins[0] : lane.current
      assert.ok(Math.hypot(pose.x-endpoint.x, pose.z-endpoint.z) < 1e-6)
    }
  }
}
const done = liveLeg(stops, { ...state, target: null, held: null, alternatives: [] })
assert.deepEqual(done.pose(1), done.pose(0))
assert.equal(done.pins.length, 0)

for (const [width, height] of [[325, 220], [440, 490], [925, 550]]) {
  for (const [yaw, pitch] of [[.66, .92], [0, Math.PI/2], [1.2, .85]]) {
    for (const lanes of [[left], [right], [left, right]]) {
      const view = frame(lanes, width, height, { yaw, pitch, factor: 1, dx: 0, dz: 0 })
      for (const lane of lanes) {
        const labels = placePins(lane, view)
        for (const p of labels) {
          assert.ok(p.x >= p.radius && p.x <= width-p.radius)
          assert.ok(p.y >= 54+p.radius && p.y <= height-24-p.radius)
          for (const q of labels) {
            if (p !== q) assert.ok(Math.hypot(p.x-q.x, p.y-q.y) >= 42)
          }
        }
      }
    }
  }
}
