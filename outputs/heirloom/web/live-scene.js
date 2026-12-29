import * as THREE from './assets/three.module.min.js'
import { buildBorough } from './borough.js'
import { deliveryVan } from './scape.js'
import { liveLeg, frame, placePins } from './live-geometry.js'

const { clamp } = THREE.MathUtils
const ivory = '#fffef6'
const ink = '#193748'
const amber = '#ffb100'

function release(root) {
  const resources = new Set()
  root.traverse(object => {
    if (object.isInstancedMesh) resources.add(object)
    if (object.geometry) resources.add(object.geometry)
    if (object.material) resources.add(object.material)
  })
  for (const resource of resources) resource.dispose()
  root.removeFromParent()
}

function scenery(canvas) {
  const context = canvas.getContext('webgl2', { antialias: true })
  if (!context) return null
  const renderer = new THREE.WebGLRenderer({ canvas, context })
  renderer.autoClear = false
  renderer.setScissorTest(true)
  renderer.shadowMap.enabled = true
  renderer.shadowMap.type = THREE.PCFShadowMap
  renderer.shadowMap.autoUpdate = false
  const scene = new THREE.Scene()
  const camera = new THREE.OrthographicCamera(-1, 1, 1, -1, 1, 510)
  const sky = new THREE.HemisphereLight()
  const sun = new THREE.DirectionalLight()
  sun.position.set(-45, 85, 35)
  sun.castShadow = true
  Object.assign(sun.shadow.camera, { left: -113, right: 113, top: 111, bottom: -111, near: .5, far: 235 })
  sun.shadow.camera.updateProjectionMatrix()
  sun.shadow.mapSize.set(2048, 2048)
  sun.shadow.normalBias = .07
  sun.shadow.bias = -.00025
  const van = deliveryVan()
  van.traverse(object => object.layers.set(1))
  sky.layers.enable(1)
  sun.layers.enable(1)
  scene.add(van, sky, sun)
  let borough, district

  function load(city) {
    if (district) release(district)
    district = new THREE.Group()
    borough = buildBorough(THREE, district, city)
    scene.add(district)
    renderer.shadowMap.needsUpdate = true
  }
  function prepare({ width, height, center, scale }, { yaw, pitch }, night) {
    const tilt = Math.sin(pitch)
    camera.position.set(Math.sin(yaw)*Math.cos(pitch), tilt, Math.cos(yaw)*Math.cos(pitch))
      .multiplyScalar(230).add(new THREE.Vector3(center.x, 0, center.z))
    camera.lookAt(center.x, 0, center.z)
    camera.left = -width / (2*scale)
    camera.right = -camera.left
    camera.top = (height/2 + 15) / scale
    camera.bottom = camera.top - height/scale
    camera.updateProjectionMatrix()
    van.scale.setScalar(clamp((height < 300 ? 32 : 43)/(4.2*scale), .23, 3.8))
    renderer.setClearColor(night ? 0x1d3047 : 0xdfede6)
    sky.color.set(night ? 0x93bafa : 0xfffcf4)
    sky.intensity = night ? 1 : 1.95
    sun.color.set(night ? 0xa6c9ff : 0xfff0cb)
    sun.intensity = night ? .5 : 2.05
    borough.night(Number(night))
  }
  function paint(left, bottom, width, height, pose) {
    renderer.setViewport(left, bottom, width, height)
    renderer.setScissor(left, bottom, width, height)
    renderer.clear()
    camera.layers.set(0)
    renderer.render(scene, camera)
    renderer.clearDepth()
    van.position.set(pose.x, 0, pose.z)
    van.rotation.y = pose.heading
    camera.layers.set(1)
    renderer.render(scene, camera)
  }
  function dispose() {
    release(scene)
    sun.shadow.dispose()
    renderer.dispose()
  }
  return { load, prepare, paint, dispose, renderer }
}

function flatCity(g, { project, scale, width, height }, night) {
  g.fillStyle = night ? '#142d37' : '#dbe7d4'
  g.fillRect(0, 0, width, height)
  for (const [color, size] of [[night ? '#263d47' : '#bfd3bb', 4.3], [night ? '#385365' : '#fff8e9', 3.6]]) {
    g.fillStyle = color
    for (let i = -72; i <= 72; i += 12) {
      const { x, y } = project({ x: i, z: i })
      g.fillRect(x - size*scale/2, 0, size*scale, height)
      g.fillRect(0, y - size*scale/2, width, size*scale)
    }
  }
}

function flatVan(g, { x, y }, heading) {
  g.save()
  g.translate(x, y)
  g.rotate(-heading)
  for (const [color, width, height] of [[ink, 20, 36], [amber, 16, 32]]) {
    g.fillStyle = color
    g.beginPath()
    g.roundRect(-width/2, -height/2, width, height, 5)
    g.fill()
  }
  g.fillStyle = ink
  g.fillRect(-6, 6, 12, 5)
  g.fillStyle = '#ffdc75'
  g.fillRect(-6, -13, 12, 15)
  g.restore()
}

function annotate(g, lane, view, color, night, pose, flat) {
  const { project, width, height } = view
  function dot({ x, y }, radius, fill, border, weight = 1.5) {
    g.beginPath()
    g.arc(x, y, radius, 0, Math.PI*2)
    g.fillStyle = fill
    g.fill()
    if (border) {
      g.strokeStyle = border
      g.lineWidth = weight
      g.stroke()
    }
  }
  function stroke(points, weight, fill) {
    g.beginPath()
    for (const p of points) g.lineTo(p.x, p.y)
    g.strokeStyle = fill
    g.lineWidth = weight
    g.stroke()
  }
  g.lineJoin = g.lineCap = 'round'
  g.globalAlpha = .82
  for (const stop of lane.pending) dot(project(stop), 3, ivory, night ? '#749a95' : '#42655d', 1)
  lane.trail.forEach((path, index) => {
    const points = path.map(project)
    g.globalAlpha = .8 * (index + 1) / lane.trail.length
    g.setLineDash([1, 7])
    stroke(points, 4, night ? ivory : color)
    g.setLineDash([])
    dot(points[0], 4, color, ivory)
  })
  g.globalAlpha = 1
  const route = lane.path.map(project)
  if (route.length > 1) {
    stroke(route, 10, ivory)
    stroke(route, 6.5, color)
    dot(route.at(-1), 6, color, ivory, 2)
  }
  const vehicle = project(pose)
  for (const pin of lane.labels) {
    const accent = pin.held ? '#8a3269' : color
    stroke([pin.anchor, pin], 3.5, ivory)
    stroke([pin.anchor, pin], 1.8, accent)
    dot(pin.anchor, 4, accent, ivory)
  }
  if (flat) flatVan(g, vehicle, pose.heading)
  else {
    // The route is drawn on the annotation layer. Keep it off the van's roof.
    g.save()
    g.globalCompositeOperation = 'destination-out'
    const ahead = project({x:pose.x+Math.sin(pose.heading),z:pose.z+Math.cos(pose.heading)})
    const size = clamp((height < 300 ? 32 : 43)/(4.2*view.scale), .23, 3.8)
    const u = (ahead.x-vehicle.x)*size, v = (ahead.y-vehicle.y)*size
    stroke([{x:vehicle.x-1.55*u,y:vehicle.y-1.55*v-4},
      {x:vehicle.x+1.55*u,y:vehicle.y+1.55*v-4}],2.25*size*view.scale,ink)
    g.restore()
  }
  g.textAlign = 'center'
  g.textBaseline = 'middle'
  for (const pin of lane.labels) {
    const accent = pin.held ? '#8a3269' : color
    const filled = pin.chosen || pin.held
    g.shadowColor = '#14291e55'
    g.shadowBlur = 6
    g.shadowOffsetY = 2
    dot(pin, pin.radius, ivory)
    g.shadowColor = 'transparent'
    dot(pin, pin.radius-2, filled ? accent : ivory, accent, 2)
    g.fillStyle = filled ? ivory : accent
    g.font = 'bold ' + Math.round(pin.radius*.83) + 'px DM, sans-serif'
    g.fillText(pin.code, pin.x, pin.y + .5, pin.radius*1.6)
    if (pin.held) {
      const x = pin.x + pin.radius*.7, y = pin.y - pin.radius*.7
      dot({ x, y }, 9, amber, ivory)
      g.fillStyle = ink
      for (const dx of [-4, 1]) g.fillRect(x+dx, y-4, 3, 8)
    }
  }
  g.fillStyle = night ? '#c6dbda' : '#436964'
  g.globalAlpha = .4
  g.fillRect(width-1, 0, 1, height)
  g.fillRect(0, height-1, width, 1)
}

export function createLiveScene(canvas, onPick) {
  const world = scenery(canvas)
  const overlay = world ? document.createElement('canvas') : canvas
  if (world) {
    overlay.setAttribute('aria-hidden', 'true')
    overlay.style.cssText = 'position:absolute;inset:0;width:100%;height:100%;pointer-events:none'
    canvas.after(overlay)
  }
  const g = overlay.getContext('2d')
  let city, lanes, view, progress = 0, night = false
  const defaults = { yaw: world ? .66 : 0, pitch: world ? .92 : Math.PI/2, factor: 1, dx: 0, dz: 0 }
  let camera = { ...defaults }

  function setState(nextCity, nextLanes) {
    const stops = new Map(nextCity.stops.map(stop => [stop.code, stop]))
    const next = nextLanes.map(lane => liveLeg(stops, lane))
    if (city !== nextCity) {
      world?.load(nextCity)
      city = nextCity
      camera = { ...defaults }
    }
    lanes = next
    draw(0, night)
  }

  function draw(nextProgress = progress, nextNight = night) {
    const w = canvas.clientWidth, h = canvas.clientHeight
    if (!lanes?.length || !w || !h) return
    progress = clamp(nextProgress, 0, 1)
    night = nextNight
    const ratio = Math.min(window.devicePixelRatio || 1, 1.65, Math.sqrt(2300000/(w*h)))
    if (overlay.width !== Math.floor(w*ratio) || overlay.height !== Math.floor(h*ratio)) {
      world?.renderer.setDrawingBufferSize(w, h, ratio)
      overlay.width = Math.floor(w*ratio)
      overlay.height = Math.floor(h*ratio)
    }
    g.setTransform(ratio, 0, 0, ratio, 0, 0)
    g.clearRect(0, 0, w, h)
    const across = w >= 720
    const width = across ? w/lanes.length : w
    const height = across ? h : h/lanes.length
    view = frame(lanes, width, height, camera)
    world?.prepare(view, camera, night)
    lanes.forEach((lane, index) => {
      const left = across ? index*width : 0
      const top = across ? 0 : index*height
      const color = lanes.length === 1 ? '#0b6c4c' : index ? '#be5110' : '#2265b6'
      const pose = lane.pose(progress)
      world?.paint(left, h-top-height, width, height, pose)
      g.save()
      g.translate(left, top)
      g.beginPath()
      g.rect(0, 0, width, height)
      g.clip()
      if (!world) flatCity(g, view, night)
      lane.labels = placePins(lane, view)
      lane.left = left
      lane.top = top
      annotate(g, lane, view, color, night, pose, !world)
      g.restore()
    })
  }

  function zoom(factor) {
    camera.factor = clamp(camera.factor*factor, .5, 6)
    draw()
  }
  function reset() {
    camera = { ...defaults }
    draw()
  }
  function hit(event) {
    const rect = canvas.getBoundingClientRect()
    for (const [index, lane] of (lanes ?? []).entries()) {
      const x = event.clientX - rect.left - lane.left, y = event.clientY - rect.top - lane.top
      if (x < 0 || y < 0 || x >= view.width || y >= view.height) continue
      const pin = lane.labels.find(p => Math.hypot(x-p.x, y-p.y) <= Math.max(p.radius, 21))
      if (pin) return { index, code: pin.code }
    }
  }
  const events = new AbortController()
  const pointers = new Map()
  const { touchAction, cursor } = canvas.style
  canvas.style.touchAction = 'none'
  canvas.style.cursor = 'grab'
  function listen(type, handler) {
    canvas.addEventListener(type, handler, { signal: events.signal, passive: false })
  }
  listen('wheel', event => {
    event.preventDefault()
    zoom(Math.exp(-clamp(event.deltaY * (event.deltaMode ? .025 : .0014), -.5, .5)))
  })
  listen('contextmenu', event => event.preventDefault())
  listen('pointerdown', event => {
    canvas.setPointerCapture(event.pointerId)
    const pan = event.shiftKey || event.button !== 0
    for (const p of pointers.values()) p.tap = false
    pointers.set(event.pointerId, {
      x: event.clientX, y: event.clientY, pan, tap: !pointers.size && !pan,
    })
  })
  listen('pointermove', event => {
    const p = pointers.get(event.pointerId)
    if (!p || !view) {
      canvas.style.cursor = hit(event) ? 'pointer' : 'grab'
      return
    }
    const dx = event.clientX-p.x, dy = event.clientY-p.y
    if (p.tap && Math.hypot(dx, dy) < 5) return
    p.tap = false
    canvas.style.cursor = 'grabbing'
    const other = [...pointers.values()].find(q => q !== p)
    if (!world || other || p.pan || event.shiftKey) {
      if (other) {
        const before = Math.hypot(other.x-p.x, other.y-p.y)
        const after = Math.hypot(other.x-event.clientX, other.y-event.clientY)
        if (before && after) camera.factor = clamp(camera.factor*after/before, .5, 6)
      }
      const forward = dy/Math.sin(camera.pitch)
      const pixels = other ? view.scale*2 : view.scale
      const s = Math.sin(camera.yaw), c = Math.cos(camera.yaw)
      camera.dx += (forward*s - dx*c)/pixels
      camera.dz += (forward*c + dx*s)/pixels
    } else {
      camera.yaw -= dx*.006
      camera.pitch = clamp(camera.pitch + dy*.005, .33, 1.48)
    }
    p.x = event.clientX
    p.y = event.clientY
    draw()
  })
  listen('pointerup', event => {
    const p = pointers.get(event.pointerId)
    pointers.delete(event.pointerId)
    const pick = hit(event)
    canvas.style.cursor = pick ? 'pointer' : 'grab'
    if (p?.tap && pick && Math.hypot(event.clientX-p.x, event.clientY-p.y) < 6)
      onPick(pick.index, pick.code)
  })
  for (const type of ['lostpointercapture', 'pointercancel']) {
    listen(type, event => pointers.delete(event.pointerId))
  }
  const observer = new ResizeObserver(() => draw())
  observer.observe(canvas)
  function dispose() {
    events.abort()
    observer.disconnect()
    Object.assign(canvas.style, { touchAction, cursor })
    if (world) overlay.remove()
    world?.dispose()
  }
  return { setState, draw, zoom, reset, dispose, mode: world ? '3D' : '2D' }
}
