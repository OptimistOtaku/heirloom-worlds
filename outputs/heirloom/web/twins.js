import * as THREE from './assets/three.module.min.js'
import { buildBorough } from './borough.js'
import { deliveryVan, marker } from './scape.js'
import { smooth } from './replay.js'
import { branch } from './branch.js'

const { Vector3, MathUtils: { clamp } } = THREE
const header = 52

function release(root) {
  const resources = new Set()
  root.traverse(object => {
    if (object.isInstancedMesh) resources.add(object)
    if (object.geometry && !object.isSprite) resources.add(object.geometry)
    if (object.material?.map) resources.add(object.material.map)
    if (object.material) resources.add(object.material)
  })
  for (const resource of resources) resource.dispose()
  root.removeFromParent()
}

// A pale border keeps the path distinct from the asphalt in both light settings.
// Replay paths are sampled on the ground plane, including through the bends.
function road(group, path, color) {
  const strip = new THREE.PlaneGeometry(1, 1, 1, path.length - 1)
  const normals = path.map((point, i) => {
    const a = path[i - 1] ?? point
    const b = path[i + 1] ?? point
    const heading = Math.atan2(b.x - a.x, b.z - a.z)
    return { x: Math.cos(heading), z: -Math.sin(heading) }
  })
  const edge = new THREE.Mesh(strip, new THREE.MeshBasicMaterial({
    color: 0xfffdf1, side: THREE.DoubleSide, transparent: true,
    depthWrite: false, depthTest: false, opacity: .9, fog: false,
  }))
  edge.renderOrder = 1
  const ribbon = edge.clone()
  ribbon.geometry = strip.clone()
  ribbon.material = edge.material.clone()
  ribbon.material.color.set(color)
  ribbon.renderOrder = 2
  group.add(edge, ribbon)
  const dots = []
  let remaining = 1
  for (let i = 1; i < path.length; i++) {
    const a = path[i - 1], b = path[i]
    const distance = Math.hypot(b.x - a.x, b.z - a.z)
    while (remaining < distance) {
      dots.push(new Vector3(a.x, .2, a.z).lerp(new Vector3(b.x, .2, b.z), remaining / distance))
      remaining += 1.65
    }
    remaining -= distance
  }
  const trail = new THREE.Points(new THREE.BufferGeometry().setFromPoints(dots),
    new THREE.PointsMaterial({ color: 0xffffff, sizeAttenuation: false, transparent: true,
      depthTest: false, depthWrite: false, fog: false }))
  trail.renderOrder = 3
  group.add(trail)
  function resize(scale, ratio) {
    // Increase the minimum stroke width at district scale.
    const radius = Math.max(.37, 4 / scale)
    for (const mesh of [edge, ribbon]) {
      const width = mesh === edge ? radius + Math.max(.09, 1.5 / scale) : radius
      const vertices = mesh.geometry.attributes.position
      path.forEach((point, i) => {
        const dx = normals[i].x * width, dz = normals[i].z * width
        vertices.setXYZ(i * 2, point.x - dx, .15, point.z - dz)
        vertices.setXYZ(i * 2 + 1, point.x + dx, .15, point.z + dz)
      })
      vertices.needsUpdate = true
      mesh.geometry.computeBoundingSphere()
    }
    trail.material.size = clamp(scale * .38, 2, 5) * ratio
  }
  function advance(progress) {
    trail.geometry.setDrawRange(0, Math.round(smooth(progress) * dots.length))
  }
  return { resize, advance }
}

function badge(group, stop, color) {
  const pin = marker(stop.code, color, '#ffffff')
  const anchor = new Vector3(stop.x, .2, stop.z)
  const line = new THREE.Line(new THREE.BufferGeometry().setFromPoints([anchor, anchor]),
    new THREE.LineBasicMaterial({ color, depthTest: false, transparent: true, fog: false }))
  line.frustumCulled = false
  line.renderOrder = 4
  pin.renderOrder = 5
  group.add(line, pin)
  return { pin, anchor, line }
}

// Shift neighboring pins in screen space and retain a leader to the true curb.
function placeBadges(pins, view, width, height, scale) {
  const size = width < 390 || height < 300 ? 35 : 41
  const occupied = pins.map(({anchor})=>{
    const point = anchor.clone().project(view)
    return {x:point.x*width/2, y:point.y*height/2}
  })
  pins.forEach(({ pin, anchor, line }, i) => {
    const p = anchor.clone().project(view)
    let x = 0, y = 0
    for (let j = 0; j < 16; j++) {
      const angle = i * Math.PI + j * Math.PI / 4
      const radius = size + 10 + 17*Math.floor(j/8)
      x = p.x * width / 2 + Math.sin(angle) * radius
      y = p.y * height / 2 + Math.cos(angle) * radius
      if (Math.abs(x) < width / 2 - size / 2 && y < height / 2 - header - size / 2 &&
          y > -height / 2 + size / 2 &&
          occupied.every(q => Math.hypot(x - q.x, y - q.y) >= size)) break
    }
    occupied.push({ x, y })
    pin.position.set(2 * x / width, 2 * y / height, p.z).unproject(view)
    pin.scale.setScalar(size / scale)
    line.geometry.attributes.position.setXYZ(1, pin.position.x, pin.position.y, pin.position.z)
    line.geometry.attributes.position.needsUpdate = true
  })
}

export function createTwins(canvas) {
  const renderer = new THREE.WebGLRenderer({ canvas, antialias: true })
  renderer.autoClear = false
  renderer.setScissorTest(true)
  renderer.shadowMap.enabled = true
  renderer.shadowMap.type = THREE.PCFShadowMap
  renderer.shadowMap.autoUpdate = false
  const scene = new THREE.Scene()
  const view = new THREE.OrthographicCamera(-1, 1, 1, -1, 1, 510)
  const sky = new THREE.HemisphereLight(0xfffcf4, 0xcddeed)
  const sun = new THREE.DirectionalLight(0xfff0cb)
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
  let city, borough, district, branches, bounds, departure
  let yaw, pitch, magnification, scale
  const offset = new Vector3()
  let progress = 0, night = false, dirty = true

  function setCase(nextCity, index, left, right, recorded, alternative) {
    const actual = nextCity.stops[index + 1]
    if (!actual || actual.code !== recorded) throw new Error('Recorded stop differs from route')
    if (city !== nextCity) {
      if (district) release(district)
      city = nextCity
      district = new THREE.Group()
      borough = buildBorough(THREE, district, city)
      scene.add(district)
      renderer.shadowMap.needsUpdate = true
    }
    for (const branch of branches ?? []) release(branch.group)
    const current = city.stops[index]
    bounds = [...left.path, ...right.path, actual]
    if (alternative) bounds.push(...branch(city, index, alternative).path)
    branches = [left, right].map(({ code, pose, path }, i) => {
      const group = new THREE.Group()
      scene.add(group)
      const color = i ? '#d06725' : '#2265b6'
      const pins = [badge(group, { ...path.at(-1), code }, color),
        badge(group, current, '#183649')]
      if (code !== recorded) pins.push(badge(group, actual, '#00845c'))
      return { group, pose, pins, trail: road(group, path, color) }
    })
    if (departure === current) redraw()
    else reset()
    departure = current
  }

  function frame(w, h) {
    const s = Math.sin(yaw), c = Math.cos(yaw), tilt = Math.sin(pitch)
    const box = new THREE.Box3()
    for (const { x, z } of bounds) box.expandByPoint(new Vector3(x * c - z * s, 0, x * s + z * c))
    const center = box.getCenter(new Vector3())
    const span = box.getSize(new Vector3())
    const target = new Vector3(center.x * c + center.z * s, 0, center.z * c - center.x * s).add(offset)
    scale = Math.min(w / 32, Math.max(40, w - 84) / Math.max(1, span.x),
      Math.max(40, h - header - 72) / Math.max(15, span.z * tilt)) * magnification
    view.position.set(s * Math.cos(pitch), tilt, c * Math.cos(pitch)).multiplyScalar(230).add(target)
    view.lookAt(target)
    view.left = -w / (2 * scale)
    view.right = -view.left
    view.top = (h + header) / (2 * scale)
    view.bottom = view.top - h / scale
    view.updateProjectionMatrix()
    view.updateMatrixWorld()
    // The mesh itself is 4.2 units long. Keep short curb-to-curb hops legible.
    const length = h < 320 ? 30 : 48
    van.scale.setScalar(clamp(length / (4.2 * scale), .28, 1.3))
  }

  function draw(nextProgress, nextNight) {
    if (!branches) return
    const w = canvas.clientWidth, h = canvas.clientHeight
    if (!w || !h) return
    const ratio = Math.min(window.devicePixelRatio || 1, 1.65, Math.sqrt(2300000 / (w * h)))
    if (canvas.width !== Math.floor(w * ratio) || canvas.height !== Math.floor(h * ratio)) {
      renderer.setDrawingBufferSize(w, h, ratio)
      dirty = true
    }
    if (!dirty && nextProgress === progress && nextNight === night) return
    progress = nextProgress
    night = nextNight
    const width = w >= 720 ? w / 2 : w
    const height = w >= 720 ? h : h / 2
    if (dirty) {
      frame(width, height)
      for (const branch of branches) {
        placeBadges(branch.pins, view, width, height, scale)
        branch.trail.resize(scale, ratio)
      }
      dirty = false
    }
    renderer.setClearColor(night ? 0x1d3047 : 0xdfede6)
    sky.color.set(night ? 0x93bafa : 0xfffcf4)
    sky.intensity = night ? 1 : 1.95
    sun.color.set(night ? 0xa6c9ff : 0xfff0cb)
    sun.intensity = night ? .5 : 2.05
    borough.night(Number(night))
    branches.forEach((branch, i) => {
      const u = w >= 720 ? i * width : 0
      const v = w >= 720 ? 0 : (1 - i) * height
      renderer.setViewport(u, v, width, height)
      renderer.setScissor(u, v, width, height)
      renderer.clear()
      for (const item of branches) item.group.visible = item === branch
      branch.trail.advance(progress)
      view.layers.set(0)
      renderer.render(scene, view)
      // Keep the vehicle legible behind taller blocks while preserving depth
      // testing between the vehicle's own body, wheels and cab.
      const { x, z, heading } = branch.pose(progress)
      van.position.set(x, 0, z)
      van.rotation.y = heading
      renderer.clearDepth()
      view.layers.set(1)
      renderer.render(scene, view)
    })
  }

  function redraw() {
    dirty = true
    draw(progress, night)
  }
  function reset() {
    yaw = .66
    pitch = .92
    offset.set(0, 0, 0)
    magnification = 1
    redraw()
  }
  function zoom(factor) {
    magnification = clamp(magnification * factor, .5, 5)
    redraw()
  }
  const events = new AbortController()
  const pointers = new Map()
  const touchAction = canvas.style.touchAction
  canvas.style.touchAction = 'none'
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
    pointers.set(event.pointerId, { x: event.clientX, y: event.clientY, pan: event.shiftKey || event.button !== 0 })
  })
  listen('pointermove', event => {
    const p = pointers.get(event.pointerId)
    if (!p || !scale) return
    const dx = event.clientX - p.x, dy = event.clientY - p.y
    const other = [...pointers.values()].find(q => q !== p)
    if (other || p.pan || event.shiftKey) {
      if (other) {
        const before = Math.hypot(other.x - p.x, other.y - p.y)
        const after = Math.hypot(other.x - event.clientX, other.y - event.clientY)
        if (before && after) magnification = clamp(magnification * after / before, .5, 5)
      }
      const forward = dy / Math.sin(pitch)
      const pixels = other ? scale * 2 : scale
      offset.x += (forward * Math.sin(yaw) - dx * Math.cos(yaw)) / pixels
      offset.z += (forward * Math.cos(yaw) + dx * Math.sin(yaw)) / pixels
    } else {
      yaw -= dx * .006
      pitch = clamp(pitch + dy * .005, .33, 1.48)
    }
    p.x = event.clientX
    p.y = event.clientY
    redraw()
  })
  for (const type of ['lostpointercapture', 'pointerup', 'pointercancel']) {
    listen(type, event => pointers.delete(event.pointerId))
  }
  listen('webglcontextrestored', () => {
    renderer.shadowMap.needsUpdate = true
    redraw()
  })
  const observer = new ResizeObserver(redraw)
  observer.observe(canvas)
  function dispose() {
    events.abort()
    observer.disconnect()
    canvas.style.touchAction = touchAction
    release(scene)
    sun.shadow.dispose()
    renderer.dispose()
  }
  return { setCase, draw, zoom, reset, dispose }
}
