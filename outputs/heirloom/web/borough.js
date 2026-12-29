// A schematic miniature. Only the seed, station location and local concentration
// of stops influence the scenery. No streets or buildings are surveyed geography.
export function buildBorough(T, scene, city) {
  let seed = city.seed >>> 0
  function random() {
    seed = (Math.imul(seed, 1664525) + 1013904223) >>> 0
    return seed / 4294967296
  }
  const pick = list => list[Math.floor(random() * list.length)]
  const range = (lo, hi) => lo + (hi - lo) * random()
  const pi = Math.PI
  const ivory = 0xfff2d9, slate = 0x425a66, ink = 0x253f4b, brass = 0xe9ac58
  const stone = 0xe6dfce, copper = 0xbe6146, patina = 0x478786
  const stucco = [0xeec499, 0xf1d7b0, 0xf8e6c8, 0xf0d0b7, 0xe99872, 0xedb393, 0xd5dfd5]
  const glass = [0x4c7983, 0x649098, 0x426873, 0x6f9da1, 0x537683]
  const leaves = [0x5ca36c, 0x86b756, 0xb0c964, 0x75a94b, 0x438969, 0x74ab69]
  const accents = [0xe38352, 0xf8bf51, patina, 0x446c86, 0xbc5644]
  const tile = [0xb85d47, 0xce7051, 0x52717a, 0xa9553d, 0xd58b62]

  // All models share unit meshes. Tiny trim receives shadows but is omitted
  // from the shadow pass. The two emissive batches light up without rebuilding.
  const batches = []
  function batch(name, geometry, cast = false, options = {}) {
    const items = []
    batches.push({name, geometry, cast, options, items})
    return (color, x, y, z, w, h, d, ry = 0, rx = 0, rz = 0) =>
      items.push([color, x, y, z, w, h, d, ry, rx, rz])
  }
  const mass = batch('Masonry', new T.BoxGeometry(), true)
  const trim = batch('Joinery', new T.BoxGeometry())
  const round = batch('Foundry', new T.CylinderGeometry(.5, .5, 1, 10), true)
  const cap = batch('Spires', new T.CylinderGeometry(.03, .5, 1, 9), true)
  const crown = batch('Canopy', new T.DodecahedronGeometry(.5), true)
  const bush = batch('Shrubs', new T.IcosahedronGeometry(.5), true)
  const lit = batch('Lanterns', new T.BoxGeometry(), false, {emissive: 0xffb454})
  const litWindow = batch('Occupied windows', new T.PlaneGeometry(), false, {emissive: 0xffac42})
  const pane = batch('Glass', new T.PlaneGeometry())
  const paint = batch('Street paint', new T.PlaneGeometry().rotateX(-pi / 2))
  const mark = (color, x, z, w, d, y = .013, angle = 0) => paint(color, x, y, z, w, 1, d, angle)

  // Soft contact shadows with vertex opacity. No textures or offscreen canvas.
  const shade = new T.BufferGeometry()
  const positions = [], colors = [], indices = []
  for (const [radius, opacity] of [[.001, .42], [.31, .24], [.5, 0]]) {
    for (let i = 0; i < 12; i++) {
      const a = i * pi / 6
      positions.push(Math.sin(a) * radius, 0, Math.cos(a) * radius)
      colors.push(1, 1, 1, opacity)
    }
  }
  for (let i = 0; i < 24; i++) {
    const next = i % 12 === 11 ? i - 11 : i + 1
    indices.push(i, i + 12, next, next, i + 12, next + 12)
  }
  shade.setAttribute('position', new T.Float32BufferAttribute(positions, 3))
  shade.setAttribute('color', new T.Float32BufferAttribute(colors, 4))
  shade.setIndex(indices)
  const contact = batch('Contact shade', shade, false, {
    transparent: true, depthWrite: false, vertexColors: true,
  })
  const shadow = (x, z, w, d, y = .18) => contact(0x243c39, x, y, z, w, 1, d)

  // Clipped corners give the sidewalk a rolled curb. The same loft makes
  // pitched roofs, the sloped glass of cars and the tiered copper crown.
  function loft(cut, insetX, insetZ) {
    const vertices = []
    const ring = (y, w, d) => [
      [-w + cut, y, d], [w - cut, y, d], [w, y, d - cut], [w, y, -d + cut],
      [w - cut, y, -d], [-w + cut, y, -d], [-w, y, -d + cut], [-w, y, d - cut],
    ]
    const low = ring(-.5, .5, .5), high = ring(.5, .5 - insetX, .5 - insetZ)
    for (let i = 0; i < 8; i++) {
      if (!cut && i % 2) continue
      const j = (i + 1) % 8
      vertices.push(...low[i], ...low[j], ...high[i], ...high[i], ...low[j], ...high[j])
      vertices.push(0, .5, 0, ...high[i], ...high[j])
    }
    const geometry = new T.BufferGeometry()
    geometry.setAttribute('position', new T.Float32BufferAttribute(vertices, 3))
    geometry.computeVertexNormals()
    return geometry
  }
  const curb = batch('Curbs', loft(.065, .004, .004))
  const roof = batch('Hipped roofs', loft(0, .49, .14), true, {side: T.DoubleSide})
  const taper = batch('Setbacks', loft(0, .13, .13), true)

  function tree(x, z, s = 1, evergreen = false) {
    const color = pick(leaves)
    shadow(x, z, 2.6 * s, 2.6 * s, .202)
    trim(0x785942, x, .15 + .64 * s, z, .19 * s, 1.3 * s, .19 * s)
    if (evergreen) {
      cap(0x397760, x, .15 + 1.53 * s, z, 1.68 * s, 2.12 * s, 1.68 * s)
      cap(0x559267, x, .15 + 2.28 * s, z, 1.24 * s, 1.85 * s, 1.24 * s)
    } else {
      crown(color, x, .15 + 1.63 * s, z, 1.9 * s, range(1.9, 2.8) * s, 1.85 * s, random() * pi)
      if (random() < .48)
        bush(pick(leaves), x + .4 * s, .15 + 1.28 * s, z + .25 * s, 1.26 * s, 1.3 * s, 1.23 * s)
    }
  }
  function lamp(x, z) {
    trim(ink, x, 1.09, z, .082, 1.96, .082)
    trim(ink, x, .34, z, .19, .4, .19)
    lit(ivory, x, 2.12, z, .25, .33, .25)
    trim(slate, x, 2.32, z, .33, .08, .33)
  }
  function person(x, z) {
    shadow(x, z, .66, .5, .197)
    trim(ink, x, .34, z, .16, .33, .16)
    trim(pick(accents), x, .61, z, .26, .34, .22)
    bush(pick([0x9a6041, 0xfbc89f, 0xad7853]), x, .875, z, .23, .25, .23)
    trim(ink, x, .97, z - .02, .21, .09, .2)
  }
  function car(x, z) {
    const color = pick([ivory, ivory, 0x477f9e, 0xbd5644, 0xe8ad49, 0x549388, slate])
    shadow(x, z, 3.35, 1.67, .185)
    trim(ink, x, .29, z, 1.94, .21, .94)
    mass(color, x, .49, z, 2.12, .34, .94)
    taper(slate, x - .07, .8, z, 1.52, .36, .88)
    trim(color, x - .07, .99, z, 1.14, .075, .7)
    trim(color, x - .19, .8, z, .08, .32, .87)
    for (const side of [-1, 1]) {
      lit(ivory, x + 1.06, .53, z + side * .31, .04, .105, .2)
      trim(0xc54433, x - 1.06, .55, z + side * .3, .04, .12, .22)
    }
    for (const dx of [-.65, .65]) round(ink, x + dx, .35, z, .38, 1, .38, 0, pi / 2)
  }

  // The asphalt is one uninterrupted plane. All markings stop before junctions.
  trim(0xb9d9cb, 0, -1.08, 0, 156, 1.4, 156)
  trim(0xe8e4cf, 0, -.26, 0, 155.8, .32, 155.8)
  trim(0x788c94, 0, -.05, 0, 148, .1, 148)
  function street(a, b, flip) {
    const stripe = (u, v, w, d, color) => flip
      ? mark(color, b + v, a + u, d, w)
      : mark(color, a + u, b + v, w, d)
    for (const side of [-1, 1]) {
      stripe(0, side * 1.55, 8.25, .055, 0xc7ccc1)
      if (b % 36 === 0) stripe(0, side * .086, 6.64, .065, 0xf2ca7f)
      if (b % 24 === 0 || (a + side * 6) % 24 === 0) {
        for (let k = -3; k <= 3; k++) stripe(side * 3.79, k * .43, .65, .23, 0xecebdc)
        stripe(side * 3.23, side * (flip ? -.8 : .8), .09, 1.38, 0xd5dacd)
      }
    }
    if (b % 36 !== 0)
      for (let i = -2; i <= 2; i++) stripe(i * 1.31, 0, .71, .088, 0xf1e7c9)
  }
  for (let a = -66; a <= 66; a += 12) {
    for (let b = -72; b <= 72; b += 12) {
      street(a, b, false)
      street(a, b, true)
    }
  }
  // Tree-lined outer promenades and a narrow canal along the northern edge.
  trim(stone, 0, 0, 75.9, 155.8, .24, 4)
  trim(stone, 0, 0, -74.36, 155.8, .24, 1)
  trim(0x72bfbe, 0, -.047, -76.4, 155.8, .09, 3.1)
  for (let i = 0; i < 142; i++)
    mark(pick([0x9ad7cc, 0xcaeee0, 0x60b3b8]), range(-76, 76), range(-77.8, -75), range(.32, 2.7), .075)
  for (const sign of [-1, 1]) trim(stone, sign * 75.9, 0, 0, 4, .24, 147.8)
  for (let i = -70; i <= 70; i += 4) {
    for (const sign of [-1, 1]) tree(sign * 75.65, i, range(.74, 1.32), random() < .4)
    tree(i, 75.75, range(.7, 1.15))
    if ((i + 70) % 12 === 0) {
      lamp(i, -74.33)
      trim(0xc79868, i + 2.6, .052, -75.58, 3.7, .14, 1.48)
      for (const dx of [1, 4.2]) round(slate, i + dx, .17, -76.12, .19, .53, .19)
    }
  }

  function facade(x, z, w, d, floors, color, modern = false, base = .16) {
    const h = floors * 1.39
    mass(color, x, base + h / 2, z, w, h, d)
    trim(slate, x, base + .12, z, w + .04, .24, d + .04)
    const tint = pick(glass)
    for (let side = 0; side < 4; side++) {
      const a = side * pi / 2
      const width = side % 2 ? d : w
      const depth = side % 2 ? w : d
      const n = Math.max(2, Math.round(width / 1.25))
      const bay = (width - .38) / n
      for (let i = 0; i < n; i++) {
        const u = (i - (n - 1) / 2) * bay
        const v = depth / 2 + .033
        const px = x + Math.sin(a) * v + Math.cos(a) * u
        const pz = z + Math.cos(a) * v - Math.sin(a) * u
        for (let level = 0; level < floors; level++) {
          const door = level === 0 && side === 0 && i === Math.floor(n / 2)
          const window = random() < .35 ? litWindow : pane
          window(door ? ink : random() < .2 ? pick(glass) : tint,
            px, base + level * 1.39 + (door ? .59 : .8), pz,
            bay * (modern ? .94 : .67), door ? 1.18 : modern ? 1.03 : .73, 1, a)
        }
      }
    }
    for (let i = 1; i < floors; i++)
      trim(modern ? ivory : color, x, base + i * 1.39, z, w + .14, .12, d + .14)
    const top = base + h
    trim(ivory, x, top, z, w + .26, .21, d + .26)
    return top + .105
  }
  function flatRoof(x, z, w, d, y) {
    trim(pick([0xb9bcb2, 0xcfc8b7, 0xe0dacf, 0x9caeac]), x, y, z, w - .25, .05, d - .25)
    trim(stone, x - w * .26, y + .32, z - d * .25, 1.2, .64, 1.14)
    trim(slate, x - w * .26, y + .66, z - d * .25, 1.31, .11, 1.25)
    if (random() < .36) {
      for (let i = 0; i < 3; i++)
        trim(0x4a7187, x + .85, y + .18, z + (i - 1) * .65, 1.46, .09, .6, 0, .26)
    } else {
      trim(0x95a2a2, x + .81, y + .2, z + .56, 1.22, .4, .78)
      for (let i = 0; i < 2; i++)
        round(slate, x + .51 + i * .6, y + .41, z + .56, .45, .042, .45)
    }
  }
  function apartments(x, z, floors, modern) {
    const w = range(4.25, 5.7), d = range(3.9, 5.05)
    shadow(x, z, w * 1.63, d * 1.63)
    const y = facade(x, z, w, d, floors, modern ? pick([ivory, stone, patina]) : pick(stucco), modern)
    flatRoof(x, z, w, d, y)
    const awning = pick(accents)
    const stripes = modern ? 1 : 9
    for (let i = 0; i < stripes; i++)
      trim(i % 2 ? ivory : awning, x + (i - (stripes - 1) / 2) * w * .81 / stripes,
        1.49, z + d / 2 + .28, w * .81 / stripes, .14, .7, 0, .29)
    if (floors >= 4 && !modern && random() < .48) {
      for (const dx of [-.44, .44]) trim(ink, x + dx, y + .49, z + 1, .1, .98, .11)
      round(0xac6f47, x, y + 1.52, z + 1, 1.21, 1.34, 1.21)
      for (const dy of [1.03, 1.94]) round(slate, x, y + dy, z + 1, 1.24, .09, 1.24)
      cap(patina, x, y + 2.46, z + 1, 1.52, .65, 1.52)
    }
    tree(x - 3.34, z - 2.67, .77)
    tree(x + 3.37, z + 2.59, .8)
    if (random() < .51) car(x, z - 3.37)
    if (random() < .7) person(x + 1.41, z + 3.26)
  }
  function cottages(x, z) {
    mark(0xb8cc85, x, z, 7.02, 6.8, .166)
    for (const dx of [-1.64, 1.64]) {
      const p = x + dx, q = z - range(.25, 1)
      mark(stone, p + .5, z + 2.12, .79, 2.78, .171)
      shadow(p, q, 4.18, 5.5)
      const top = facade(p, q, 2.54, 3.37, random() < .36 ? 2 : 1, pick(stucco))
      roof(pick(tile), p, top + .54, q, 2.91, 1.11, 3.8)
      trim(copper, p - .64, top + .72, q - .76, .43, 1.23, .44)
      trim(stone, p - .64, top + 1.36, q - .76, .51, .13, .52)
      trim(ivory, p + .5, 1.41, q + 1.88, 1.25, .14, .55)
      trim(0x68944d, p - .74, .43, z + 3, 1.65, .53, .53)
      tree(p - .68, z + 2.21, range(.68, .92))
    }
    if (random() < .55) car(x + 1.93, z + 2.64)
  }
  function garden(x, z, plaza) {
    mark(0xb0cb7c, x, z, 7.19, 7.19, .167)
    mark(stone, x, z, 1.04, 7.25, .173)
    mark(stone, x, z, 7.25, 1.04, .174)
    for (const i of [-1, 1]) for (const j of [-1, 1]) {
      tree(x + 2.58 * i, z + 2.54 * j, range(1, 1.39), !plaza)
      tree(x + 1.29 * i, z + 2.55 * j, .77, !plaza)
      bush(pick(leaves), x + 2.63 * i, .56, z + 1.32 * j, 1.47, 1.07, 1.12)
    }
    round(stone, x, .24, z, 3.5, .14, 3.5)
    round(ivory, x, .43, z, 2.72, .32, 2.72)
    round(0x63c3c6, x, .57, z, 2.4, .09, 2.4)
    round(patina, x, .93, z, .3, .78, .3)
    round(ivory, x, 1.31, z, 1.04, .13, 1.04)
    cap(0x8fd4da, x, 1.65, z, .31, .65, .31)
    person(x + 2.58, z + .11)
    lamp(x - 3.4, z - 3.4)
  }
  function clockTower(x, z) {
    shadow(x, z, 9, 9)
    let y = facade(x, z, 5.7, 5.7, 2, stone, true)
    y = facade(x, z, 3.91, 3.91, 5, 0xf1c99b, true, y)
    for (const i of [-1, 1]) for (const j of [-1, 1])
      mass(ivory, x + i * 1.91, y - 3.57, z + j * 1.91, .41, 7.37, .41)
    taper(patina, x, y + .46, z, 4.39, .92, 4.39)
    mass(0xe5ab79, x, y + 2.26, z, 3.16, 2.72, 3.16)
    for (let i = 0; i < 4; i++) {
      const a = i * pi / 2
      const face = (r, offset = 0) => [
        x + Math.sin(a) * r + Math.cos(a) * offset,
        z + Math.cos(a) * r - Math.sin(a) * offset,
      ]
      for (const [r, size, color] of [[1.59, 2.31, ink], [1.66, 2.02, ivory]]) {
        const [px, pz] = face(r)
        round(color, px, y + 2.28, pz, size, .1, size, a, pi / 2)
      }
      const [px, pz] = face(1.73)
      trim(ink, px, y + 2.63, pz, .105, .81, .06, a)
      const [hx, hz] = face(1.73, .24)
      trim(ink, hx, y + 2.28, hz, .57, .105, .066, a)
    }
    mass(ivory, x, y + 3.73, z, 3.58, .28, 3.58)
    taper(patina, x, y + 4.51, z, 3.51, 1.32, 3.51)
    cap(0x35676c, x, y + 6.55, z, 2.57, 2.85, 2.57)
    round(brass, x, y + 8.14, z, .11, 1.37, .11)
    crown(brass, x, y + 8.61, z, .42, .42, .42)
    for (const dx of [-3.26, 3.26]) tree(x + dx, z + 3.07, .8)
  }
  function depot(x, z) {
    shadow(x, z - 1, 9.6, 6.7)
    mass(0xe1d6bd, x, 1.75, z - 1, 6.4, 3.2, 4.39)
    trim(ink, x, 2.83, z - 1, 6.58, .52, 4.51)
    trim(brass, x, 2.49, z - 1, 6.57, .15, 4.5)
    trim(ivory, x, 3.38, z - 1, 6.77, .21, 4.68)
    for (let i = -1; i <= 1; i++) {
      const bay = x + i * 2.02
      trim(slate, bay, 1.24, z + 1.22, 1.7, 2.18, .1)
      trim(ink, bay, 1.13, z + 1.29, 1.46, 1.95, .11)
      lit(ivory, bay, 2.83, z + 1.28, .73, .13, .09)
      for (let j = 0; j < 4; j++) trim(i ? 0x9eb2b2 : slate, bay, 1.94 - j * .36, z + 1.37, 1.4, .32, .04)
      for (let j = 0; j < 4; j++) trim(0x467489, bay, 3.66, z - 2.35 + j * .86, 1.83, .12, .77, 0, .22)
      mark(brass, bay - .91, z + 2.69, .095, 2.1, .17)
    }
    car(x + 1.89, z + 2.67)
    person(x - .72, z + 2.75)
    for (let i = 0; i < 3; i++) {
      mass(0xca935f, x - 2.4 + i * .51, .41, z + 2.14, .49, .51, .59)
      trim(stone, x - 2.4 + i * .51, .68, z + 2.14, .1, .03, .59)
    }
  }

  const station = city.stops[0] || {x: 0, z: 0}
  const nearestLot = v => Math.max(-66, Math.min(66, Math.ceil(v / 12) * 12 - 6))
  const sx = nearestLot(station.x), sz = nearestLot(station.z)
  const towerX = sx === -18 && sz === 6 ? -30 : -18
  for (let x = -66; x <= 66; x += 12) {
    for (let z = -66; z <= 66; z += 12) {
      curb(0xb2afa4, x, .045, z, 8.4, .09, 8.4)
      curb(stone, x, .11, z, 8.22, .1, 8.22)
      let density = 0
      for (const stop of city.stops)
        if ((x - stop.x) ** 2 + (z - stop.z) ** 2 < 15 ** 2) density++
      const downtown = Math.hypot(x + 26, z + 5) < 24
      const roll = random()
      if (x === sx && z === sz) depot(x, z)
      else if (x === sx && z === sz + 12) garden(x, z, true)
      else if (x === towerX && z === 6) clockTower(x, z)
      else if ((x === 6 && z === -6) || roll < (density ? .1 : .18)) garden(x, z, roll < .09)
      else if (!downtown && roll < (density > 4 ? .33 : .62)) cottages(x, z)
      else {
        const height = downtown ? 3 + Math.floor(random() * 4) : 2 + Math.floor(random() * (density ? 3 : 2))
        apartments(x, z, Math.hypot(x, z) < 17 ? Math.min(2, height) : height, random() < (downtown ? .68 : .28))
      }
      if (random() < .55) lamp(x + 3.65, z - 3.43)
    }
  }

  const lights = []
  const matrix = new T.Object3D(), color = new T.Color()
  for (const {name, geometry, cast, options, items} of batches) {
    const material = options.transparent ? new T.MeshBasicMaterial(options) : new T.MeshLambertMaterial(options)
    if (options.emissive) lights.push(material)
    const mesh = new T.InstancedMesh(geometry, material, items.length)
    mesh.name = name
    mesh.castShadow = cast
    mesh.receiveShadow = !options.transparent
    items.forEach(([tint, x, y, z, w, h, d, ry, rx, rz], i) => {
      matrix.position.set(x, y, z)
      matrix.scale.set(w, h, d)
      matrix.rotation.set(rx, ry, rz, 'YXZ')
      matrix.updateMatrix()
      mesh.setMatrixAt(i, matrix.matrix)
      mesh.setColorAt(i, color.setHex(tint))
    })
    scene.add(mesh)
  }
  function night(value) {
    for (const material of lights) material.emissiveIntensity = value * 1.22
  }
  night(0)
  return {night}
}
