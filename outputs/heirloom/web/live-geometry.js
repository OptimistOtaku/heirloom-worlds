import { streetLeg, pathPose, smooth } from './replay.js'

// The decision state is the only source of order, including for the trail.
export function liveLeg(stops, lane) {
  const current = stops.get(lane.current)
  const target = stops.get(lane.target)
  const recent = lane.visited.slice(-6).map(code => stops.get(code))
  const trail = recent.slice(1).map((stop, i) => streetLeg(recent[i], stop).path)
  const pins = [...new Set([lane.target, lane.held, ...lane.alternatives])]
    .filter(code => code && code !== lane.current)
    .map(code => ({ ...stops.get(code), chosen: code === lane.target, held: code === lane.held }))
  const visited = new Set(lane.visited)
  const pending = [...stops.values()].filter(stop => !visited.has(stop.code))
  const { path, distances } = target && target !== current
    ? streetLeg(current, target) : { path: [current] }
  function pose(progress) {
    if (distances) return pathPose(path, distances, smooth(progress))
    const previous = recent.at(-2) ?? current
    return { ...current, heading: Math.atan2(current.x - previous.x, current.z - previous.z) }
  }
  return { current, path, pins, pending, trail, pose }
}

// Both panes use the same orthographic projection, including for pointer hits.
export function frame(lanes, width, height, { yaw, pitch, factor, dx, dz }) {
  const s = Math.sin(yaw), c = Math.cos(yaw), tilt = Math.sin(pitch)
  const right = p => p.x*c - p.z*s
  const forward = p => p.x*s + p.z*c
  const bounds = lanes.flatMap(lane => [...lane.path, ...lane.pins])
  const xs = bounds.map(right), zs = bounds.map(forward)
  const left = Math.min(...xs), top = Math.min(...zs)
  const spanX = Math.max(...xs) - left, spanZ = Math.max(...zs) - top
  const u = left + spanX/2, v = top + spanZ/2
  const center = { x: u*c + v*s + dx, z: v*c - u*s + dz }
  const scale = factor * Math.min(width/32, height/23,
    Math.max(42, width - 108)/Math.max(1, spanX),
    Math.max(42, height - (height < 255 ? 112 : 164))/Math.max(1, spanZ*tilt))
  function project(p) {
    return {
      x: width/2 + (right(p) - right(center))*scale,
      y: height/2 + 15 + (forward(p) - forward(center))*scale*tilt,
    }
  }
  return { center, scale, project, width, height }
}

// Keep hit areas clear of the van, other pins and the overlaid controls.
export function placePins(lane, { width, height, project }) {
  const occupied = [project(lane.current)]
  const compact = height < 300 || width < 370
  return lane.pins.map(pin => {
    const anchor = project(pin)
    const radius = (pin.chosen ? 23 : 18) - (compact ? 3 : 0)
    let best, cost = Infinity
    for (let ring = 1; ring <= 7; ring++) {
      for (let step = 0; step < 16; step++) {
        const angle = step * Math.PI / 8
        const distance = radius + 13 + 19*(ring - 1)
        const x = anchor.x + Math.sin(angle)*distance
        const y = anchor.y - Math.cos(angle)*distance
        const overflow = Math.max(0, radius+4-x, x+radius+4-width, 58+radius-y, y+radius+28-height)
        const clearance = Math.min(...occupied.map(p => Math.hypot(x-p.x, y-p.y)))
        const score = 100*overflow + 100*Math.max(0, Math.max(44,radius+25)-clearance) + distance + step/16
        if (score < cost) {
          best = { x, y, radius, anchor, code: pin.code, chosen: pin.chosen, held: pin.held }
          cost = score
        }
      }
      if (cost < radius + 13 + 19*ring) break
    }
    occupied.push(best)
    return best
  })
}
