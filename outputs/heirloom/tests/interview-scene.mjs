import assert from 'node:assert/strict'
import { execFileSync } from 'node:child_process'
import { compileCity } from '../web/replay.js'
import { interviewLayout } from '../web/interview-scene.js'

const source = 'import json; from heirloom.dispatch import lab; print(json.dumps(lab.open(1383)["rows"]))'
const rows = JSON.parse(execFileSync(process.env.PYTHON || 'python', ['-B', '-c', source], { encoding: 'utf8' }))
const city = compileCity({ number: 1382, rows })
const stops = new Map(city.stops.map(p => [p.code, p]))
const distance = (a, b) => Math.hypot(a.x-b.x, a.y-b.y)

// Use both adjacent and distant curbs, including pairs sharing a street.
for (const [width, height] of [[268, 220], [390, 300], [820, 470]]) {
  for (const flat of [true, false]) {
    for (const current of city.stops) {
      const others = city.stops.filter(p => p !== current)
      const curb = p => Math.hypot(p.x-current.x, p.z-current.z)
      others.sort((a,b) => curb(a)-curb(b))
      for (const pair of [[others[0], others[1]], [others[0], others.at(-1)], others.slice(-2)]) {
        const options = pair.map(p => p.code)
        const { pins, origin, lines } = interviewLayout(stops, [current.code], options, width, height, flat)
        assert.ok(distance(...pins) >= 55)
        for (const [i, pin] of pins.entries()) {
          assert.ok(pin.x >= 28 && pin.x <= width-28)
          assert.ok(pin.y >= 28 && pin.y <= height-28)
          assert.ok(distance(origin, pin) >= 50)
          assert.deepEqual(lines[i][0], origin)
          assert.deepEqual(lines[i].at(-1), pin.anchor)
        }
      }
    }
  }
}
console.log('Interview pins and common departure verified on route 1383.')
