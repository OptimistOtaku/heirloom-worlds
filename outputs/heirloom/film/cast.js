// All joints are sampled from film time so that scrubbing and offline renders agree.
export function character(T, role) {
  const bot = role === 'bot' || role==='successor'
  const lead = role === 'lead' || role==='veteran'
  const side = role === 'rookie' ? -1 : 1
  const ink = 0x172e39, teal = role==='successor'?0xdf6e24:0x128780, ivory = 0xffefcd, brass = 0xfbb440
  const skin = bot ? teal : lead ? 0xbb6b49 : 0xf2af79
  const hair = role==='veteran'?0x4e4542:lead ? 0x2a202a : 0x683824
  const coat = bot ? ivory : lead ? 0x166d71 : 0xde653b
  const trim = lead ? brass : ivory
  const materials = new Map()
  const sphere = new T.SphereGeometry(1, 24, 16)
  function joint(parent, x, y, z) {
    const group = new T.Group()
    group.position.set(x, y, z)
    parent?.add(group)
    return group
  }
  function part(parent, color, geometry, x, y, z) {
    if (!materials.has(color)) {
      const roughness = color === ink ? .29 : bot ? .36 : .72
      materials.set(color, new T.MeshStandardMaterial({color, roughness}))
    }
    const mesh = new T.Mesh(geometry, materials.get(color))
    mesh.position.set(x, y, z)
    mesh.castShadow = true
    parent.add(mesh)
    return mesh
  }
  function oval(parent, color, x, y, z, a, b, c) {
    const mesh = part(parent, color, sphere, x, y, z)
    mesh.scale.set(a, b, c)
    return mesh
  }
  // Round the edges of the toy shells without depending on Three addons.
  function shell(parent, color, x, y, z, w, h, d, r) {
    const geo = new T.BoxGeometry(w, h, d, 8, 8, 8)
    const vertices = geo.attributes.position
    const limit = new T.Vector3(w / 2 - r, h / 2 - r, d / 2 - r)
    const low = limit.clone().negate()
    const point = new T.Vector3(), center = new T.Vector3()
    for (let i = 0; i < vertices.count; i++) {
      point.fromBufferAttribute(vertices, i)
      center.copy(point).clamp(low, limit)
      point.sub(center).setLength(r).add(center)
      vertices.setXYZ(i, point.x, point.y, point.z)
    }
    geo.computeVertexNormals()
    return part(parent, color, geo, x, y, z)
  }
  function cord(parent, color, radius, points) {
    const curve = new T.CatmullRomCurve3(points.map(p => new T.Vector3(...p)))
    return part(parent, color, new T.TubeGeometry(curve, 18, radius, 8, false), 0, 0, 0)
  }

  const root = joint(null, 0, 0, 0)
  const chest = joint(root, 0, .63, 0)
  const head = joint(chest, 0, 1.01, 0)
  const eyes = [], brows = []
  for (const s of [-1, 1]) {
    const x = s * .15
    oval(root, ink, x, .41, 0, .143, .354, .151)
    shell(root, bot ? ivory : hair, x, .126, .048, .282, .212, .405, .08)
    shell(root, ink, x, .047, .048, .289, .094, .415, .04)
    shell(root, bot ? teal : trim, x, .19, .133, .17, .032, .12, .014)
  }
  shell(chest, coat, 0, .31, 0, .609, .67, .441, .158)
  oval(chest, bot ? ink : skin, 0, .665, 0, .137, .204, .138)
  if (bot) {
    shell(chest, teal, 0, .32, .203, .355, .25, .08, .039)
    for (const s of [-1, 1]) {
      oval(chest, brass, s * .051, .356, .252, .055, .035, .024).rotation.z = s * .6
    }
    oval(chest, ivory, 0, .292, .25, .015, .052, .015)
    shell(head, ivory, 0, 0, 0, 1.01, .729, .72, .19)
    shell(head, ink, 0, 0, .287, .926, .596, .25, .12)
    oval(head, teal, 0, .406, 0, .036, .12, .036)
    oval(head, brass, 0, .509, 0, .079, .079, .079)
  } else {
    shell(chest, ink, 0, .325, .214, .023, .52, .022, .01)
    shell(chest, brass, 0, .474, .232, .035, .063, .017, .008)
    shell(chest, ivory, -.155, .385, .224, .15, .094, .02, .009)
    shell(chest, teal, -.155, .399, .235, .113, .019, .01, .004)
    for (const s of [-1, 1]) {
      shell(chest, trim, s * .085, .582, .169, .181, .102, .075, .03).rotation.z = s * .54
      shell(chest, trim, s * .16, .164, .216, .163, .025, .016, .008).rotation.z = s * .29
    }
    oval(head, hair, 0, .071, -.089, .449, .434, .39)
    oval(head, skin, 0, 0, .032, .423, .423, .396)
    oval(head, skin, 0, -.072, .422, .054, .047, .045)
    oval(head, hair, -.172, .309, .209, .271, .136, .162).rotation.z = .41
    oval(head, hair, .192, .341, .139, .228, .134, .178).rotation.z = -.45
    if (lead) {
      if(role==='veteran'){
        for(const s of [-1,1]){
          oval(head, 0x9b9a88,s*.39,.12,.076,.067,.17,.095)
          oval(head, hair,s*.067,-.103,.417,.080,.031,.02).rotation.z=-s*.21
          const rim=part(head,ink,new T.TorusGeometry(.106,.012,8,30),s*.155,.015,.437)
          rim.scale.y=.90
          cord(head,ink,.011,[[s*.258,.024,.434],[s*.404,.06,.103]])
        }
        cord(head,ink,.011,[[-.05,.019,.442],[0,.037,.45],[.05,.019,.442]])
      }else oval(head, hair, -.1, .277, -.367, .219, .224, .202)
      cord(head, ink, .027, [[-.466,0,0],[-.38,.36,0],[0,.514,0],[.38,.36,0],[.466,0,0]])
      cord(head, ink, .014, [[-.486,0,.045],[-.414,-.153,.27],[-.182,-.185,.421]])
      oval(head, ink, -.182, -.185, .421, .059, .033, .036)
    }
  }
  for (const s of [-1, 1]) {
    if (!bot) {
      oval(head, skin, s * .414, -.024, 0, .081, .105, .069)
      oval(head, hair, s * .376, .185, .126, .066, .183, .118).rotation.z = s * .32
      oval(head, lead ? 0xc25b48 : 0xed8864, s * .243, -.087, .337, .068, .032, .018).rotation.y = s * .61
      const brow = oval(head, hair, s * .161, .134, .386, .079, .021, .019)
      brow.rotation.y = s * .41
      brows.push(brow)
    }
    if (bot || lead) {
      oval(head, ink, s * .461, 0, 0, .102, .151, .144)
      oval(head, teal, s * .503, 0, 0, .088, .123, .12)
      oval(head, brass, s * .579, 0, 0, .022, .051, .051)
    }
    const eye = joint(head, s * (bot ? .191 : .155), .019, bot ? .419 : .402)
    eyes.push(eye)
    oval(eye, bot ? 0x78ffe0 : 0x241d27, 0, 0, 0, .047, .075, .025)
    oval(eye, 0xffffff, -.012, .028, .021, .014, .016, .008)
  }
  const mouth = joint(head, 0, -.155, bot ? .416 : .4)
  const lip = bot ? 0x78ffe0 : 0x4e2430
  cord(mouth, lip, .012, [[-.078,.014,-.006],[0,-.007,0],[.078,.014,-.006]])
  const vowel = oval(mouth, lip, 0, -.005, 0, .069, .05, .012)
  const tongue = oval(mouth, bot ? ivory : 0xfd8070, 0, -.029, .01, .039, .014, .006)

  function arm(s) {
    const shoulder = joint(chest, s * .303, .493, 0)
    oval(shoulder, coat, 0, -.117, 0, .108, .223, .122)
    const elbow = joint(shoulder, 0, -.271, 0)
    oval(elbow, bot ? ink : coat, 0, -.111, 0, .095, .199, .105)
    oval(elbow, trim, 0, -.221, 0, .093, .048, .094)
    const hand = joint(elbow, 0, -.303, 0)
    oval(hand, skin, 0, 0, 0, .094, .116, .093)
    oval(hand, skin, -s * .064, .004, .064, .045, .072, .045)
    return {shoulder, elbow, hand}
  }
  const active = arm(side), resting = arm(-side)
  const finger = oval(active.hand, skin, 0, -.121, 0, .042, .109, .045)
  if (role === 'rookie') {
    const board = joint(resting.hand, -.086, .038, .026)
    shell(board, 0x855037, 0, 0, 0, .345, .447, .04, .017)
    shell(board, ivory, 0, 0, .023, .312, .401, .015, .006)
    shell(board, ink, 0, .199, .037, .15, .059, .021, .009)
    for (let i = 0; i < 4; i++) {
      shell(board, teal, -.021, .106 - i * .066, .033, .182, .014, .007, .003)
    }
    oval(board, skin, .118, .01, .057, .044, .073, .038)
    resting.shoulder.rotation.set(-.14, 0, -.09)
    resting.elbow.rotation.set(-1.22, .18, 0)
    resting.hand.rotation.set(1.19, 0, .09)
  } else {
    resting.shoulder.rotation.z = -side * .22
    resting.elbow.rotation.x = -.46
  }

  function pose(t, speaking, gesture) {
    const u = t + (lead ? 0 : bot ? 1.38 : 2.71)
    const beat = Math.sin(u * 5.6), breath = Math.sin(u * 2.8)
    const thinking = gesture === 'think'
    const syllable = speaking ? Math.abs(Math.sin(t * 13.8 + .7 * Math.sin(t * 5))) : 0
    chest.position.y = .63 + breath * (bot ? .036 : .012)
    chest.rotation.z = .018 * breath
    head.rotation.set(thinking ? .145 : .034 * breath + (speaking ? .047 * beat : .018 * beat),
      side * (.085 + .049 * Math.sin(u * 1.7)), side * (thinking ? -.143 : .037 * breath))
    const blink = 1 - .93 * Math.pow(Math.max(0, Math.cos(u * 1.95)), 240)
    for (const eye of eyes) eye.scale.y = blink
    brows.forEach((brow, i) => {
      brow.position.y = .134 + syllable * .017 + (thinking && i ? .036 : 0)
      brow.rotation.z = (i ? -1 : 1) * (thinking ? .28 : .09)
    })
    vowel.scale.y = .005 + .05 * syllable
    vowel.scale.x = .068 + .015 * Math.sin(t * 19)
    tongue.visible = syllable > .55
    tongue.position.y = -.035 * syllable
    finger.visible = gesture === 'point' || thinking
    let lift = .21, bend = -.41, spread = .22
    if (gesture === 'wave') {
      lift = .25
      spread = 2.1 + .28 * beat
      bend = -.32
    } else if (gesture === 'point') {
      spread = 1.48 + .055 * breath
      lift = .1
      bend = -.36
    } else if (thinking) {
      spread = .14
      lift = .69
      bend = -2.66
    } else if (gesture === 'talk') {
      spread = .48 + .14 * beat
      lift = .48
      bend = -1.16 + .26 * breath
    }
    active.shoulder.rotation.set(-lift, 0, side * spread, 'ZXY')
    active.elbow.rotation.set(bend, 0, thinking ? -side * .37 : 0)
    active.hand.rotation.z = gesture === 'wave' ? side * (.65 + .22 * beat) : 0
  }
  pose(0, false, 'listen')
  return {root, pose}
}
