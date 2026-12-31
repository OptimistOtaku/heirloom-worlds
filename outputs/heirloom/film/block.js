// Illustrative film set. Streets follow the animation grid, independent of route data.
export function town(T) {
  const root = new T.Group()
  const ivory = 0xfff2d9, ink = 0x253f4b, slate = 0x425a66, gold = 0xe9ac58
  const teal = 0x478786, tile = 0xbe6146, stone = 0xe6dfce
  const plaster = [0xeec499, 0xf1d7b0, 0xf8e6c8, 0xf0d0b7, 0xe99872, 0xedb393, 0xd5dfd5]
  const foliage = [0x5ca36c, 0x86b756, 0xb0c964, 0x75a94b, 0x438969, 0x74ab69]
  let seed = 1457
  function random() {
    seed = (Math.imul(seed, 1664525) + 1013904223) >>> 0
    return seed / 4294967296
  }
  const pick = list => list[Math.floor(random() * list.length)]
  const halfPi = Math.PI / 2
  const material = new T.MeshLambertMaterial({ flatShading: true })
  const batches = []
  function batch(geometry, surface = material, cast = true) {
    const instances = []
    batches.push({ geometry, surface, instances, cast })
    return (color, x, y, z, width, height, depth, yaw = 0, pitch = 0, roll = 0) =>
      instances.push({ color, x, y, z, width, height, depth, yaw, pitch, roll })
  }
  const box = batch(new T.BoxGeometry())
  const trim = batch(new T.BoxGeometry(), material, false)
  const disc = batch(new T.CylinderGeometry(.5, .5, 1, 24))
  const cone = batch(new T.CylinderGeometry(.025, .5, 1, 8))
  const leaf = batch(new T.DodecahedronGeometry(.5))
  const paint = batch(new T.PlaneGeometry().rotateX(-halfPi), material, false)
  const shade = batch(new T.CircleGeometry(.5, 12).rotateX(-halfPi),
    new T.MeshBasicMaterial({ transparent: true, opacity: .18, depthWrite: false }), false)

  // A fixed footprint and a smaller upper outline form curbs and hipped roofs.
  function profile(cut, topX, topZ) {
    const ring = (x, y, z) => [
      [-x + cut,y,z], [x - cut,y,z], [x,y,z - cut], [x,y,-z + cut],
      [x - cut,y,-z], [-x + cut,y,-z], [-x,y,-z + cut], [-x,y,z - cut],
    ]
    const bottom = ring(.5, -.5, .5), top = ring(topX, .5, topZ)
    const positions = []
    for (let i = 0; i < 8; i++) {
      if (cut === 0 && i % 2) continue
      const j = (i + 1) % 8
      positions.push(...bottom[i], ...bottom[j], ...top[i], ...top[i], ...bottom[j], ...top[j])
      positions.push(0,.5,0, ...top[i], ...top[j])
    }
    const geometry = new T.BufferGeometry()
    geometry.setAttribute('position', new T.Float32BufferAttribute(positions, 3))
    geometry.computeVertexNormals()
    return batch(geometry)
  }
  const curb = profile(.065, .495, .495)
  const hip = profile(0, .32, .013)
  const crown = profile(0, .24, .24)

  function tree(x, z, s) {
    shade(ink, x + .15, .115, z - .1, 1.85*s, 1, 1.5*s)
    box(0x785942, x, .1 + .55*s, z, .14*s, 1.1*s, .14*s)
    leaf(pick(foliage), x, .1 + 1.35*s, z, 1.45*s, (1.55 + random()*.6)*s, 1.45*s, random()*3)
    if (random() < .55)
      leaf(pick(foliage), x + .35*s, .1 + 1.1*s, z + .18*s, .95*s, 1.02*s, .95*s)
  }
  function bench(x, z) {
    shade(ink, x, .114, z, 1.6, 1, .61)
    for (const end of [-.44,.44]) trim(ink, x + end, .25, z, .08, .31, .36)
    for (const offset of [-.12,0,.12]) trim(0xb67043, x, .41, z + offset, 1.2, .065, .1)
    trim(0xd59056, x, .61, z - .16, 1.2, .27, .065)
  }
  function lamp(x, z) {
    trim(ink, x, .83, z, .065, 1.47, .065)
    trim(ink, x, .27, z, .15, .34, .15)
    trim(0xffe5ad, x, 1.63, z, .21, .28, .21)
    trim(slate, x, 1.8, z, .29, .07, .29)
  }
  function park(x, z) {
    for (const a of [-2.05,2.05]) for (const b of [-2.05,2.05]) {
      curb(0x9fc969, x+a, .14, z+b, 2.58, .08, 2.58)
      tree(x+a, z+b, .95 + random()*.37)
      leaf(0x61964e, x+a+.74, .41, z+b-.64, .78, .64, .81)
    }
    for (const side of [-1,1]) bench(x, z+side*2.74)
    disc(ivory, x, .24, z, 2.36, .28, 2.36)
    disc(0x56bcba, x, .39, z, 2.06, .035, 2.06)
    disc(teal, x, .73, z, .32, .73, .32)
    disc(ivory, x, 1.08, z, 1.1, .13, 1.1)
    disc(0x72bfbe, x, 1.16, z, .94, .04, .94)
    leaf(gold, x, 1.32, z, .28, .33, .28)
  }
  function house(x, z, w, d, floors, shop, flat) {
    const h = .1 + floors*1.14
    const color = pick(plaster), glass = pick([0x4c7983,0x649098,0x426873,0x537683])
    const accent = pick([teal,tile,0xf8bf51,0x446c86])
    shade(ink, x+.12, .112, z-.09, w*1.45, 1, d*1.45)
    box(color, x, (h+.1)/2, z, w, h-.1, d)
    trim(slate, x, .18, z, w+.055, .16, d+.055)
    for (let floor = 1; floor <= floors; floor++)
      trim(ivory, x, .1 + floor*1.14, z, w+.12, .09, d+.12)
    for (let face = 0; face < 4; face++) {
      const angle = face*halfPi
      const width = face%2 ? d : w, depth = face%2 ? w : d
      const bays = Math.max(2, Math.round(width/1.06))
      const step = (width-.22)/bays
      function detail(c, u, y, v, length, height, thick, pitch = 0) {
        const offset = depth/2+v
        trim(c, x+Math.cos(angle)*u+Math.sin(angle)*offset, y,
          z+Math.cos(angle)*offset-Math.sin(angle)*u, length, height, thick, angle, pitch)
      }
      for (let i = 0; i < bays; i++) {
        const u = (i-(bays-1)/2)*step
        for (let level = 0; level < floors; level++) {
          const y = .75+level*1.14
          if (!level && face < 2 && i === Math.floor(bays/2)) {
            detail(ink,u,.62,.02,.61,1,.05)
            detail(glass,u,.76,.05,.46,.61,.03)
            detail(gold,u+.19,.5,.08,.06,.06,.04)
          } else {
            detail(glass,u,y,.019,step*.65,.61,.042)
            detail(ivory,u,y-.32,.055,step*.8,.072,.135)
            if (face < 2) detail(ivory,u,y,.048,.035,.61,.025)
          }
        }
      }
      if (shop && face < 2) {
        const stripes = 2*bays+1, stripe = (width-.24)/stripes
        for (let i = 0; i < stripes; i++) {
          const u = (i-bays)*stripe, c = i%2 ? ivory : accent
          detail(c,u,1.12,.225,stripe,.066,.5,.36)
          detail(c,u,.985,.449,stripe,.14,.05)
        }
      }
    }
    if (flat) {
      box(0xd5c8ad,x,h+.07,z,w+.18,.11,d+.18)
      trim(stone,x,h+.15,z,w-.2,.07,d-.2)
      box(slate,x-.52,h+.3,z-.23,.79,.24,.62)
      trim(0x84979a,x-.52,h+.43,z-.23,.67,.04,.5)
    } else {
      const roof = pick([tile,0xb85d47,0xce7051,0xa9553d,0xd58b62,0x52717a])
      box(0x854d3b,x,h+.09,z,w+.29,.1,d+.29)
      hip(roof,x,h+.51,z,w+.33,.78,d+.33)
      trim(roof,x,h+.91,z,w*.69,.09,.14)
      box(color,x-.28*w,h+.69,z-.15*d,.35,1.08,.39)
      trim(slate,x-.28*w,h+1.25,z-.15*d,.45,.09,.49)
    }
  }
  function tower(x,z) {
    house(x,z,3.15,3.15,3,false,true)
    box(0xf2c084,x,4.43,z,1.97,1.77,1.97)
    for (const side of [-1,1]) {
      disc(ink,x+side,4.49,z,1.31,.09,1.31,0,0,halfPi)
      disc(ink,x,4.49,z+side,1.31,.09,1.31,0,halfPi)
      disc(ivory,x+side*1.05,4.49,z,1.12,.04,1.12,0,0,halfPi)
      disc(ivory,x,4.49,z+side*1.05,1.12,.04,1.12,0,halfPi)
      trim(ink,x+.14,4.59,z+side*1.09,.41,.062,.035,0,0,.61)
      trim(ink,x-.12,4.55,z+side*1.09,.31,.069,.035,0,0,-.48)
      trim(ink,x+side*1.09,4.59,z+.14,.035,.062,.41,0,-.61)
      trim(ink,x+side*1.09,4.55,z-.12,.035,.069,.31,0,.48)
    }
    box(ivory,x,5.31,z,2.22,.17,2.22)
    crown(teal,x,5.8,z,2.35,.84,2.35)
    box(ink,x,6.38,z,.73,.4,.73)
    cone(teal,x,6.91,z,1.23,.89,1.23,Math.PI/8)
    leaf(gold,x,7.35,z,.2,.24,.2)
  }

  box(0x788c94,0,-.08,0,80,.16,80)
  for (let road = -30; road <= 30; road += 10) {
    for (let along = -25; along <= 25; along += 10) {
      for (const yaw of [0,halfPi]) {
        const line = (color,u,v,w,d) => paint(color,
          yaw ? road+v : along+u,.006,yaw ? along+u : road+v,w,1,d,yaw)
        for (const side of [-1,1]) {
          line(0xc7ccc1,0,side*1.14,7.35,.04)
          for (let i = -3; i <= 3; i++) line(0xecebdc,side*3.22,i*.31,.48,.17)
          line(0xd5dacd,side*2.87,side*.59,.065,1)
        }
        for (let i = -2; i <= 2; i++) line(0xf1e7c9,i*1.08,0,.57,.056)
      }
    }
  }
  for (let x = -25; x <= 25; x += 10) {
    for (let z = -25; z <= 25; z += 10) {
      curb(stone,x,.05,z,7.5,.1,7.5)
      lamp(x+3.08,z-3.09)
      if ((x === 5 && z === -5) || (x === -15 && z === 15) || (x === 15 && z === 15)) {
        park(x,z)
        continue
      }
      if (x === -5 && z === -5) tower(x,z)
      else if (random() < .48) {
        for (const side of [-1,1])
          house(x+side*1.32,z-.46,2.55,3.6,random()<.38 ? 3 : 2,true,false)
      } else {
        house(x,z-.36,4.38+random()*.6,3.8+random()*.55,random()<.38 ? 3 : 2,true,random()<.58)
      }
      tree(x-2.99,z+2.83,.86+random()*.39)
      tree(x+2.99,z+2.83,.8+random()*.29)
      tree(x-3,z-2.84,.82+random()*.24)
      bench(x-1.32,z+3.08)
      curb(0xa7c66c,x+1.63,.15,z+2.92,1.43,.1,.62)
      for (const dx of [1.28,1.93]) leaf(pick(foliage),x+dx,.4,z+2.92,.79,.65,.69)
    }
  }
  const pose = new T.Object3D()
  const color = new T.Color()
  for (const { geometry, surface, instances, cast } of batches) {
    if (!instances.length) continue
    const mesh = new T.InstancedMesh(geometry, surface, instances.length)
    mesh.castShadow = cast
    mesh.receiveShadow = !surface.transparent
    instances.forEach((item, i) => {
      pose.position.set(item.x,item.y,item.z)
      pose.rotation.set(item.pitch,item.yaw,item.roll,'YXZ')
      pose.scale.set(item.width,item.height,item.depth)
      pose.updateMatrix()
      mesh.setMatrixAt(i,pose.matrix)
      mesh.setColorAt(i,color.set(item.color))
    })
    root.add(mesh)
  }
  return root
}
