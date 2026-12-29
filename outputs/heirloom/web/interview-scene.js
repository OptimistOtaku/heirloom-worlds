import * as THREE from './assets/three.module.min.js'
import { buildBorough } from './borough.js'
import { deliveryVan } from './scape.js'
import { compileCity, streetLeg } from './replay.js'
import { frame } from './live-geometry.js'

const colors = ['#007d81', '#be580f']
const letters = ['A', 'B']
const ink = '#193748'
const distance = (a, b) => Math.hypot(a.x - b.x, a.y - b.y)

// Pick both label positions together. This avoids giving the first option
// the best position by default when the two stops share a curb.
export function interviewLayout(stops, visited, options, width, height, flat) {
  const current = stops.get(visited.at(-1))
  const paths = options.map(code => streetLeg(current, stops.get(code)).path)
  const camera = { yaw: flat ? 0 : .66, pitch: flat ? Math.PI/2 : .98, factor: 1, dx: 0, dz: 0 }
  const view = frame(paths.map(path => ({ path, pins: [] })), width, height, camera)
  const lines = paths.map(path => path.map(view.project))
  const origin = view.project(current)
  const anchors = lines.map(line => line.at(-1))
  function positions(anchor) {
    const result = []
    for (const radius of [38, 58, 82, 108]) {
      for (let step = 0; step < 16; step++) {
        const angle = step * Math.PI/8
        const x = anchor.x + Math.sin(angle)*radius
        const y = anchor.y - Math.cos(angle)*radius
        if (x < 28 || x > width-28 || y < 28 || y > height-28) continue
        const point = { x, y, anchor }
        const clearance = Math.min(...anchors.map(p => distance(p, point)))
        point.cost = radius + step/16 + 20*Math.max(0, 36-clearance)
          + 20*Math.max(0, 54-distance(origin, point))
        result.push(point)
      }
    }
    return result
  }
  const [left, right] = anchors.map(positions)
  let pins, best = Infinity
  for (const a of left) {
    for (const b of right) {
      const score = a.cost + b.cost + 100*Math.max(0, 58-distance(a, b))
        + 5*Math.max(0, distance(a, a.anchor) - distance(a, b.anchor))
        + 5*Math.max(0, distance(b, b.anchor) - distance(b, a.anchor))
      if (score < best) {
        pins = [a, b]
        best = score
      }
    }
  }
  return { view, camera, current, origin, lines, pins }
}

// Render the static city once per question or resize. Pointer changes only
// repaint the route overlay. A separate buffer lets the same canvas run in 2D.
function miniature() {
  const buffer = document.createElement('canvas')
  const context = buffer.getContext('webgl2', { antialias: true, preserveDrawingBuffer: true })
  if (!context) return null
  const renderer = new THREE.WebGLRenderer({ canvas: buffer, context })
  const scene = new THREE.Scene()
  const camera = new THREE.OrthographicCamera(-1, 1, 1, -1, 1, 510)
  const sky = new THREE.HemisphereLight(0xfffcf4, 0xffffff, 1.95)
  const sun = new THREE.DirectionalLight(0xfff0cb, 2.05)
  sun.position.set(-45, 85, 35)
  sun.castShadow = true
  Object.assign(sun.shadow.camera, { left: -113, right: 113, top: 111, bottom: -111, near: .5, far: 235 })
  sun.shadow.camera.updateProjectionMatrix()
  sun.shadow.mapSize.set(2048, 2048)
  sun.shadow.normalBias = .07
  sun.shadow.bias = -.00025
  renderer.shadowMap.enabled = true
  renderer.shadowMap.type = THREE.PCFShadowMap
  renderer.shadowMap.autoUpdate = false
  const van = deliveryVan()
  van.traverse(object => object.layers.set(1))
  sky.layers.enable(1)
  sun.layers.enable(1)
  scene.add(van, sky, sun)
  renderer.setClearColor(0xdfede6)
  renderer.autoClear = false
  let district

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
  function load(city) {
    if (district) release(district)
    district = new THREE.Group()
    buildBorough(THREE, district, city).night(0)
    scene.add(district)
    renderer.shadowMap.needsUpdate = true
  }
  function render({ view, camera: { yaw, pitch }, current }, ratio) {
    const { width, height, center, scale } = view
    renderer.setDrawingBufferSize(width, height, ratio)
    camera.position.set(Math.sin(yaw)*Math.cos(pitch), Math.sin(pitch), Math.cos(yaw)*Math.cos(pitch))
      .multiplyScalar(230).add(new THREE.Vector3(center.x, 0, center.z))
    camera.lookAt(center.x, 0, center.z)
    camera.left = -width/(2*scale)
    camera.right = -camera.left
    camera.top = (height/2 + 15)/scale
    camera.bottom = camera.top - height/scale
    camera.updateProjectionMatrix()
    renderer.clear()
    camera.layers.set(0)
    renderer.render(scene, camera)
    renderer.clearDepth()
    van.position.set(current.x, 0, current.z)
    van.scale.setScalar(Math.min(5, 11/scale))
    camera.layers.set(1)
    renderer.render(scene, camera)
  }
  function dispose() {
    release(scene)
    sun.shadow.dispose()
    renderer.dispose()
  }
  return { buffer, load, render, dispose }
}

function flatGrid(g, { project, scale, width, height }) {
  g.fillStyle = '#dbe7d4'
  g.fillRect(0, 0, width, height)
  for (const [color, size] of [['#bfd3bb', 4.3], ['#fff8e9', 3.6]]) {
    g.fillStyle = color
    for (let i = -72; i <= 72; i += 12) {
      const { x, y } = project({ x: i, z: i })
      g.fillRect(x-size*scale/2, 0, size*scale, height)
      g.fillRect(0, y-size*scale/2, width, size*scale)
    }
  }
}

function annotate(g, { lines, pins, origin }, focus, flat) {
  function stroke(points, color, width) {
    g.beginPath()
    for (const p of points) g.lineTo(p.x, p.y)
    g.strokeStyle = color
    g.lineWidth = width
    g.stroke()
  }
  function dot(p, radius, color) {
    g.beginPath()
    g.arc(p.x, p.y, radius, 0, 2*Math.PI)
    g.fillStyle = color
    g.fill()
  }
  g.lineJoin = g.lineCap = 'round'
  // Alternate equal lengths of both colors along any common street.
  const order = focus === 'A' ? [1, 0] : [0, 1]
  g.save()
  g.lineCap = 'butt'
  g.setLineDash([10, 10])
  stroke(lines[order[1]], colors[order[1]], 6)
  g.restore()
  g.save()
  g.globalCompositeOperation = 'destination-over'
  stroke(lines[order[0]], colors[order[0]], 6)
  stroke(lines[order[1]], colors[order[1]], 6)
  for (const line of lines) stroke(line, 'white', 10)
  if (focus) stroke(lines[order[1]], colors[order[1]] + '88', 16)
  g.restore()
  dot(origin, 28, 'white')
  dot(origin, 25, ink)
  g.save()
  g.globalCompositeOperation = 'destination-out'
  dot(origin, 22, 'white')
  g.restore()
  if (flat) {
    dot(origin, 22, ink)
    g.fillStyle = '#ffb100'
    g.beginPath()
    g.roundRect(origin.x-9, origin.y-17, 18, 34, 5)
    g.fill()
    g.fillStyle = ink
    g.fillRect(origin.x-7, origin.y+6, 14, 5)
  }
  for (const i of order) {
    const p = pins[i]
    stroke([p.anchor, p], 'white', 5)
    stroke([p.anchor, p], colors[i], 2.5)
    dot(p.anchor, 9, 'white')
    dot(p.anchor, 6, colors[i])
  }
}

export function createInterviewScene(canvas, onSelect) {
  const world = miniature()
  const g = canvas.getContext('2d')
  let stops, question, layout, focused = null
  const buttons = letters.map((letter, i) => {
    const button = document.createElement('button')
    button.type = 'button'
    button.dataset.pin = letter
    button.textContent = letter
    button.style.cssText = `position:absolute;transform:translate(-50%,-50%);width:46px;height:46px;
      border-radius:50%;border:3px solid white;background:${colors[i]};color:white;
      font:800 21px/1 "DM Sans",sans-serif;box-shadow:0 3px 9px #15303e55;
      padding:0;display:none;cursor:pointer;outline-offset:3px;touch-action:manipulation`
    button.onclick = () => onSelect(letter)
    button.onpointerenter = button.onfocus = () => focus(letter)
    button.onpointerleave = button.onblur = () => focus(null)
    canvas.after(button)
    return button
  })
  function focus(letter) {
    focused = letter
    if (!layout) return
    const { width, height } = layout.view
    g.clearRect(0, 0, width, height)
    annotate(g, layout, focused, !world)
    g.save()
    g.globalCompositeOperation = 'destination-over'
    g.fillStyle = 'rgba(255,251,241,.18)'
    g.fillRect(0, 0, width, height)
    if (world) g.drawImage(world.buffer, 0, 0, width, height)
    else flatGrid(g, layout.view)
    g.restore()
    buttons.forEach((button, i) => {
      button.style.transform = letters[i] === focused ? 'translate(-50%,-50%) scale(1.1)' : 'translate(-50%,-50%)'
    })
  }
  function resize() {
    const width = canvas.clientWidth, height = canvas.clientHeight
    if (!question || width < 120 || height < 120) return
    const ratio = Math.min(window.devicePixelRatio || 1, 2)
    canvas.width = Math.floor(width*ratio)
    canvas.height = Math.floor(height*ratio)
    g.setTransform(ratio, 0, 0, ratio, 0, 0)
    layout = interviewLayout(stops, question.visited, question.options, width, height, !world)
    world?.render(layout, ratio)
    buttons.forEach((button, i) => {
      const pin = layout.pins[i]
      button.style.left = canvas.offsetLeft + pin.x + 'px'
      button.style.top = canvas.offsetTop + pin.y + 'px'
      button.style.display = 'block'
      button.setAttribute('aria-label', 'Choose ' + letters[i] + ', stop ' + question.options[i])
    })
    focus(focused)
  }
  function show(next) {
    if (!question || question.route !== next.route) {
      const city = compileCity({ number: next.route-1, rows: next.rows })
      stops = new Map(city.stops.map(stop => [stop.code, stop]))
      world?.load(city)
    }
    question = next
    focused = null
    resize()
  }
  const observer = new ResizeObserver(resize)
  observer.observe(canvas)
  function dispose() {
    observer.disconnect()
    for (const button of buttons) button.remove()
    world?.dispose()
  }
  return { show, focus, dispose }
}
