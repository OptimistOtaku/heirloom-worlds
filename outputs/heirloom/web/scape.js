import * as THREE from './assets/three.module.min.js'
import { buildBorough } from './borough.js'

const { Vector3, Color, MathUtils: { clamp } } = THREE

export function deliveryVan() {
  const van = new THREE.Group()
  const body = new THREE.BoxGeometry()
  const tire = new THREE.CylinderGeometry(1, 1, 1, 16)
  tire.rotateZ(Math.PI / 2)
  const paint = new THREE.MeshLambertMaterial()
  const parts = []
  const wheels = []
  const yellow = 0xffb100
  const trim = 0x24333d
  const glass = 0x24546a
  function box(color, x, y, z, width, height, depth) {
    parts.push({ color, x, y, z, width, height, depth })
  }
  box(trim, 0, .42, 0, 1.91, .36, 3.98)
  box(yellow, 0, 1.23, -.61, 1.94, 1.67, 2.78)
  box(0xffce36, 0, 2.09, -.61, 1.84, .13, 2.66)
  box(yellow, 0, .81, 1.32, 1.9, .7, 1.48)
  box(glass, 0, 1.5, 1.21, 1.83, .71, .93)
  box(yellow, 0, 1.91, 1.2, 1.93, .15, 1.05)
  box(trim, 0, .78, 2.07, 1, .27, .05)
  box(trim, 0, 1.12, -2.01, .04, 1.75, .04)
  for (const sign of [-1, 1]) {
    box(0xfffad3, sign * .72, .88, 2.08, .35, .21, .08)
    box(0xed4029, sign * .84, .88, -2.02, .18, .49, .07)
    box(trim, sign * 1.06, 1.36, 1.57, .2, .24, .16)
    box(yellow, sign * .92, 1.5, 1.63, .08, .71, .1)
    box(0xfffbe6, sign * .98, 1.33, -.6, .04, .25, 2.75)
    for (const z of [-1.29, 1.32]) {
      wheels.push(
        { color: trim, x: sign * .91, y: .39, z, width: .33, height: .39, depth: .39 },
        { color: 0xbac5c4, x: sign * 1.08, y: .39, z, width: .05, height: .2, depth: .2 },
      )
    }
  }
  function assemble(geometry, pieces) {
    const mesh = new THREE.InstancedMesh(geometry, paint, pieces.length)
    pieces.forEach(({ color, x, y, z, width, height, depth }, i) => {
      mesh.setMatrixAt(i, new THREE.Matrix4().makeScale(width, height, depth).setPosition(x, y, z))
      mesh.setColorAt(i, new Color(color))
    })
    van.add(mesh)
  }
  assemble(body, parts)
  assemble(tire, wheels)
  const shadow = new THREE.Mesh(new THREE.CircleGeometry(1, 24),
    new THREE.MeshBasicMaterial({ color: 0x142634, transparent: true, opacity: .35 }))
  shadow.rotation.x = -Math.PI / 2
  shadow.scale.set(1.42, 2.4, 1)
  shadow.position.set(.14, .1, -.15)
  van.add(shadow)
  return van
}

// Store route segments once. A draw range reveals the driven path and the
// final short strip ends at the interpolated vehicle, even on a rewind.
function routeLayer(scene, city) {
  const strip = []
  const dots = []
  const legs = city.legs.map(path => {
    const segments = []
    let distance = 0
    const start = strip.length / 3
    const dotStart = dots.length / 3
    for (let i = 1; i < path.length; i++) {
      const a = path[i - 1]
      const b = path[i]
      const dx = b.x - a.x
      const dz = b.z - a.z
      const length = Math.hypot(dx, dz)
      if (!length) continue
      const u = -dz / length * .39
      const v = dx / length * .39
      segments.push({ a, u, v, offset: strip.length / 3, distance })
      strip.push(a.x+u,0,a.z+v, a.x-u,0,a.z-v, b.x+u,0,b.z+v,
        b.x+u,0,b.z+v, a.x-u,0,a.z-v, b.x-u,0,b.z-v)
      for (let j = (1.55-distance%1.55)%1.55; j < length; j += 1.55) {
        dots.push(a.x + dx * j / length, .11, a.z + dz * j / length)
      }
      distance += length
    }
    return { segments, distance, start, dotStart, count: strip.length / 3 - start }
  })
  function buffer(vertices) {
    const geometry = new THREE.BufferGeometry()
    geometry.setAttribute('position', new THREE.Float32BufferAttribute(vertices, 3))
    return geometry
  }
  const plan = new THREE.Points(buffer(dots), new THREE.PointsMaterial({
    color: 0xe2fff3, transparent: true, opacity: .52, sizeAttenuation: false,
  }))
  scene.add(plan)
  function ribbon(geometry, color, height) {
    const mesh = new THREE.Mesh(geometry, new THREE.MeshBasicMaterial({ color, side: THREE.DoubleSide }))
    mesh.position.y = height
    scene.add(mesh)
    return mesh
  }
  const driven = ribbon(buffer(strip), 0x00a177, .14)
  const ahead = ribbon(buffer(strip), 0x5effb2, .16)
  const tail = ribbon(buffer(new Float32Array(18)), 0x00a177, .17)
  tail.frustumCulled = false
  return ({ index, progress, x, z }, scale, wide) => {
    plan.material.size = clamp(scale * .23, 1.5, 4)
    const start = legs[index+1]?.dotStart ?? dots.length/3
    const end = wide ? dots.length/3 : legs[index+7]?.dotStart ?? dots.length/3
    plan.geometry.setDrawRange(start,end-start)
    const leg = legs[index]
    ahead.geometry.setDrawRange(leg?.start ?? 0, leg?.count ?? 0)
    const segment = leg?.segments.findLast(s => s.distance <= progress * leg.distance)
    driven.geometry.setDrawRange(0, segment?.offset ?? leg?.start ?? strip.length / 3)
    tail.visible = !!segment
    if (segment) {
      const { a, u, v } = segment
      const position = tail.geometry.attributes.position
      position.array.set([a.x+u,0,a.z+v, a.x-u,0,a.z-v, x+u,0,z+v,
        x+u,0,z+v, a.x-u,0,a.z-v, x-u,0,z-v])
      position.needsUpdate = true
    }
  }
}

export function marker(label, fill, ink) {
  const tile = document.createElement('canvas')
  tile.width = tile.height = 128
  const ctx = tile.getContext('2d')
  ctx.shadowColor = '#15383166'
  ctx.shadowBlur = 7
  ctx.shadowOffsetY = 5
  ctx.fillStyle = fill
  ctx.beginPath()
  ctx.arc(64, 63, 53, 0, Math.PI * 2)
  ctx.fill()
  ctx.shadowColor = 'transparent'
  ctx.lineWidth = 7
  ctx.strokeStyle = '#ffffff'
  ctx.stroke()
  ctx.fillStyle = ink
  ctx.font = 'bold 51px sans-serif'
  ctx.textAlign = 'center'
  ctx.textBaseline = 'middle'
  ctx.fillText(label, 64, 66)
  const map = new THREE.CanvasTexture(tile)
  map.colorSpace = THREE.SRGBColorSpace
  return new THREE.Sprite(new THREE.SpriteMaterial({ map, depthTest: false, depthWrite: false, fog: false }))
}

function stopLayer(scene, stops) {
  const dots = new THREE.BufferGeometry().setFromPoints(stops.map(p => new Vector3(p.x, .2, p.z)))
  const material = new THREE.PointsMaterial({
    color: 0xf7fff9, sizeAttenuation: false, transparent: true, opacity: .78,
  })
  const points = new THREE.Points(dots, material)
  points.renderOrder = 5
  scene.add(points)
  const pins = new Map()
  const hit = stops.map(() => ({ x: 0, y: 0, size: 0 }))
  const projected = new Vector3()
  function update(view, index, width, height, scale, van) {
    material.size = clamp(scale * .43, 3, 7)
    const proposed = stops.findIndex(s=>s.code===stops[index].proposal)
    const show = [index+1,proposed,index+2,index+3,index+4].filter(i=>i>index && i<stops.length)
    for (const [i, sprite] of pins) {
      sprite.visible = false
      if (!show.includes(i)) {
        sprite.material.map.dispose()
        sprite.material.dispose()
        scene.remove(sprite)
        pins.delete(i)
      }
    }
    stops.forEach(({ x, z }, i) => {
      projected.set(x, .2, z).project(view)
      hit[i].x = (1 + projected.x) * width / 2
      hit[i].y = (1 - projected.y) * height / 2
      hit[i].size = 0
    })
    const occupied = [van]
    for (const i of new Set(show)) {
      const spot = hit[i]
      const active = i === index + 1
      const role = active ? 'recorded' : i===proposed ? 'proposal' : 'later'
      const size = role==='later' ? 27 : 39
      if (occupied.some(p => Math.hypot(p.x - spot.x, p.y - spot.y) < size) ||
          (Math.abs(spot.x-van.x)<58 && spot.y>van.y-50 && spot.y<van.y+2*scale)) continue
      if (!pins.has(i) || pins.get(i).userData.role !== role) {
        const old = pins.get(i)
        if (old) {
          old.material.map.dispose()
          old.material.dispose()
          scene.remove(old)
        }
        const pin = marker(stops[i].code, active ? '#00e996' : role==='proposal' ? '#ffad42' : '#17483f',
          role==='later' ? '#ffffff' : '#112e27')
        pin.userData.role = role
        pin.renderOrder = 6
        pin.position.set(stops[i].x, .2, stops[i].z)
        pins.set(i, pin)
        scene.add(pin)
      }
      const pin = pins.get(i)
      pin.scale.setScalar(size / scale)
      pin.visible = true
      spot.size = size
      occupied.push(spot)
    }
  }
  function pick(x, y) {
    let nearest = -1
    let best = Infinity
    hit.forEach((spot, i) => {
      const distance = Math.hypot(spot.x - x, spot.y - y)
      // A labeled pin takes precedence over a nearby, unlabeled stop.
      const score = distance + (spot.size ? 0 : 20)
      if (distance < (spot.size / 2 || 10) && score < best) {
        nearest = i
        best = score
      }
    })
    return nearest
  }
  return { update, pick }
}

export function createScape(canvas, city, onSelect, onOrbit) {
  const renderer = new THREE.WebGLRenderer({ canvas, antialias: true, alpha: false })
  const scene = new THREE.Scene()
  const view = new THREE.OrthographicCamera(-50, 50, 50, -50, 1, 510)
  const day = new Color(0xdfede6)
  const dusk = new Color(0x1d3047)
  scene.background = day.clone()
  scene.fog = new THREE.Fog(scene.background, 265, 417)
  const sky = new THREE.HemisphereLight(0xfffcf4, 0xcddeed, 1.95)
  const sun = new THREE.DirectionalLight(0xfff0cb, 2.05)
  sun.position.set(-45, 85, 35)
  sun.castShadow = true
  Object.assign(sun.shadow.camera, { left: -113, right: 113, top: 111, bottom: -111, near: .5, far: 235 })
  sun.shadow.camera.updateProjectionMatrix()
  sun.shadow.mapSize.set(2048, 2048)
  sun.shadow.normalBias = .07
  sun.shadow.bias = -.00025
  sun.shadow.radius = 2
  renderer.shadowMap.enabled = true
  renderer.shadowMap.type = THREE.PCFShadowMap
  renderer.shadowMap.autoUpdate = false
  renderer.shadowMap.needsUpdate = true
  scene.add(sky, sun)
  const borough = buildBorough(THREE, scene, city)
  const van = deliveryVan()
  scene.add(van)
  const trail = routeLayer(scene, city)
  const markers = stopLayer(scene, city.stops)
  const byCode = new Map(city.stops.map(stop => [stop.code, stop]))
  const target = new Vector3()
  const focus = new Vector3()
  const anchor = new Vector3()
  let width = 0, height = 0, scale = 1
  let yaw, pitch, span, mode, dirty, snap
  let previous = {}
  let lastDraw = 0
  let label = { x: 0, y: 0, visible: false }

  function camera(choice) {
    mode = choice === 'reset' ? 'orbit' : choice
    yaw = .72
    pitch = mode === 'overview' ? 1.07 : .79
    span = (mode === 'follow' ? 40 : 78) * clamp(canvas.clientWidth / 1000, .5, 1)
    snap = dirty = true
  }
  camera('reset')

  function fit() {
    const bounds = new THREE.Box3()
    for (const { x, z } of city.stops) {
      bounds.expandByPoint(new Vector3(x * Math.cos(yaw) - z * Math.sin(yaw), 0,
        x * Math.sin(yaw) + z * Math.cos(yaw)))
    }
    const center = bounds.getCenter(new Vector3())
    focus.set(center.x * Math.cos(yaw) + center.z * Math.sin(yaw), 0,
      center.z * Math.cos(yaw) - center.x * Math.sin(yaw))
    const dimensions = bounds.getSize(new Vector3())
    span = Math.max(36, dimensions.x + 14, (dimensions.z * Math.sin(pitch) + 18) * width / Math.max(100,height-inset()))
  }
  function inset() { return width<=650 ? 135 : 72 }

  // Pan just enough to keep the decision above the playback panel. When a
  // distant alternative cannot fit at this zoom, keep the van in view.
  function frameDecision(index, x, z) {
    const s = Math.sin(yaw), c = Math.cos(yaw), tilt = Math.sin(pitch)
    const px = width / span
    const origin = (height - inset()) / 2
    const top = Math.min(origin, 96)
    const bottom = Math.max(origin, height - (width <= 650 ? 248 : 174))
    let dx = 0, dy = 0
    for (const point of [byCode.get(city.stops[index].proposal), city.stops[index+1], {x,z}]) {
      if (!point) continue
      const u = (point.x - x) * c - (point.z - z) * s
      const v = (point.x - x) * s + (point.z - z) * c
      const bound = Math.max(0, width / 2 - 52) / px
      dx = clamp(dx, u - bound, u + bound)
      dy = clamp(dy, v - (bottom - origin) / (tilt * px), v + (origin - top) / (tilt * px))
    }
    focus.set(x + dx * c + dy * s, 0, z - dx * s + dy * c)
  }

  function draw(frame) {
    const { x, z, heading, index, night, time } = frame
    const w = canvas.clientWidth
    const h = canvas.clientHeight
    if (!w || !h) return { x: 0, y: 0, visible: false }
    const ratio = Math.min(window.devicePixelRatio || 1, 1.65, Math.sqrt(2300000 / (w * h)))
    if (width !== w || height !== h || renderer.getPixelRatio() !== ratio) {
      width = w
      height = h
      renderer.setDrawingBufferSize(w, h, ratio)
      if (mode === 'overview') fit()
      if (mode === 'orbit' || mode === 'follow') camera(mode)
      dirty = true
    }
    if (!dirty && x === previous.x && z === previous.z && index === previous.index &&
        heading === previous.heading && night === previous.night && frame.progress === previous.progress) return label
    if (snap && mode === 'overview') fit()
    if (mode === 'follow') focus.set(x, 0, z)
    if (mode === 'orbit') frameDecision(index, x, z)
    const now = performance.now()
    const jump = Math.abs(index - previous.index) > 1 || time < previous.time
    if (snap || jump || !frame.playing) target.copy(focus)
    else target.lerp(focus, 1 - Math.exp(-Math.min(100, now - lastDraw) / 160))
    lastDraw = now
    dirty = target.distanceToSquared(focus) > .0001
    snap = false
    view.position.set(Math.sin(yaw) * Math.cos(pitch), Math.sin(pitch), Math.cos(yaw) * Math.cos(pitch))
      .multiplyScalar(230).add(target)
    view.lookAt(target)
    scale = width / span
    view.left = -span / 2
    view.right = span / 2
    view.top = (height-inset()) / (2 * scale)
    view.bottom = view.top-height/scale
    view.updateProjectionMatrix()
    view.updateMatrixWorld()
    if (night !== previous.night) {
      scene.background.copy(day).lerp(dusk, night)
      scene.fog.color.copy(scene.background)
      sky.color.set(0xfffcf4).lerp(new Color(0x93bafa), night)
      sky.intensity = 1.95 - .95 * night
      sun.color.set(0xfff0cb).lerp(new Color(0xa6c9ff), night)
      sun.intensity = 2.05 - 1.55 * night
      borough.night(night)
    }
    previous = { x, z, index, heading, night, time, progress: frame.progress }
    van.position.set(x, 0, z)
    van.rotation.y = heading
    anchor.set(x, 2.25, z).project(view)
    label = { x: (anchor.x + 1) * w / 2, y: (1 - anchor.y) * h / 2,
      visible: Math.abs(anchor.x) <= 1 && Math.abs(anchor.y) <= 1 }
    markers.update(view, index, width, height, scale, label)
    trail(frame, scale, mode==='overview')
    renderer.render(scene, view)
    return label
  }

  const events = new AbortController()
  const pointers = new Map()
  const originalTouch = canvas.style.touchAction
  canvas.style.touchAction = 'none'
  function listen(type, handler) {
    canvas.addEventListener(type, handler, { signal: events.signal, passive: false })
  }
  function manual() {
    if (mode !== 'manual') {
      mode = 'manual'
      focus.copy(target)
      onOrbit()
    }
    dirty = true
  }
  function zoom(factor) {
    manual()
    span = clamp(span / factor, 18, Math.max(215, 180 * width / Math.max(height, 1)))
  }
  function pan(dx, dy) {
    const forward = dy / Math.sin(pitch)
    focus.x = clamp(focus.x + (forward * Math.sin(yaw) - dx * Math.cos(yaw)) / scale, -76, 76)
    focus.z = clamp(focus.z + (forward * Math.cos(yaw) + dx * Math.sin(yaw)) / scale, -76, 76)
  }
  listen('contextmenu', event => event.preventDefault())
  listen('wheel', event => {
    event.preventDefault()
    zoom(Math.exp(-clamp(event.deltaY * (event.deltaMode ? .025 : .0014), -.5, .5)))
  })
  listen('pointerdown', event => {
    canvas.setPointerCapture(event.pointerId)
    pointers.set(event.pointerId, {
      x: event.clientX, y: event.clientY, pan: event.shiftKey || event.button !== 0,
      moved: pointers.size > 0,
    })
    if (pointers.size > 1) for (const p of pointers.values()) p.moved = true
  })
  listen('pointermove', event => {
    const p = pointers.get(event.pointerId)
    if (!p) return
    const dx = event.clientX - p.x
    const dy = event.clientY - p.y
    if (!p.moved && Math.hypot(dx, dy) < 4) return
    p.moved = true
    manual()
    const other = [...pointers.values()].find(q => q !== p)
    if (other) {
      const before = Math.hypot(other.x - p.x, other.y - p.y)
      const after = Math.hypot(other.x - event.clientX, other.y - event.clientY)
      if (before && after) zoom(after / before)
      pan(dx / 2, dy / 2)
    } else if (p.pan || event.shiftKey) pan(dx, dy)
    else {
      yaw -= dx * .006
      pitch = clamp(pitch + dy * .005, .33, 1.48)
    }
    p.x = event.clientX
    p.y = event.clientY
  })
  listen('pointerup', event => {
    const p = pointers.get(event.pointerId)
    pointers.delete(event.pointerId)
    if (!p || p.moved || p.pan) return
    const rect = canvas.getBoundingClientRect()
    const index = markers.pick(event.clientX - rect.left, event.clientY - rect.top)
    if (index >= 0) onSelect(index)
  })
  listen('lostpointercapture', event => pointers.delete(event.pointerId))
  listen('pointercancel', event => pointers.delete(event.pointerId))
  listen('webglcontextrestored', () => {
    renderer.shadowMap.needsUpdate = true
    dirty = true
  })

  function dispose() {
    events.abort()
    canvas.style.touchAction = originalTouch
    const resources = new Set()
    scene.traverse(object => {
      if (object.isInstancedMesh) resources.add(object)
      if (object.geometry && !object.isSprite) resources.add(object.geometry)
      for (const material of [object.material].flat()) {
        if (material?.map) resources.add(material.map)
        if (material) resources.add(material)
      }
    })
    for (const resource of resources) resource.dispose()
    sun.shadow.dispose()
    renderer.dispose()
  }
  return { draw, camera, zoom, dispose }
}
