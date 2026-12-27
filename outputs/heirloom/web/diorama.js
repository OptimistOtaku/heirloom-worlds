// All ground coordinates use the same square street grid. Height is in projected pixels.
const block = 6
const hubs = { depot: [0, 0], east: [6, 0], west: [0, 6] }
const project = ([x, y, z = 0]) => [(x - y) * 45, (x + y) * 22.5 - z]
const point = p => project(p).map(v => +v.toFixed(2)).join(',')
const polygon = (color, ...pts) => `<polygon fill="${color}" points="${pts.map(point).join(' ')}"/>`
const slab = (x, y, w, d, z, color) =>
  polygon(color, [x,y,z], [x+w,y,z], [x+w,y+d,z], [x,y+d,z])
const stroke = (color, width, pts, extra = '') =>
  `<polyline points="${pts.map(point).join(' ')}" fill="none" stroke="${color}" stroke-width="${width}" ${extra}/>`

function box(x, y, w, d, z, h, top, left, right) {
  const a = x + w
  const b = y + d
  return polygon(left, [x,b,z], [a,b,z], [a,b,z+h], [x,b,z+h]) +
    polygon(right, [a,y,z], [a,b,z], [a,b,z+h], [a,y,z+h]) +
    slab(x,y,w,d,z+h,top)
}

// A local seeded generator makes the same neighborhood on every replay.
function neighborhood() {
  let seed = 912
  const random = () => (seed = seed * 16807 % 2147483647) / 2147483647
  const pick = array => array[Math.floor(random() * array.length)]
  const objects = []
  const add = (x, y, markup) => objects.push([x+y, markup])
  let ground = ''
  function tree(x, y, scale = 1) {
    const [u,v] = project([x,y])
    ground += `<ellipse cx="${u-8}" cy="${v+3}" rx="${17*scale}" ry="${7*scale}" fill="#344e37" opacity=".17" transform="rotate(-14 ${u} ${v})"/>`
    add(x,y,`<use href="#TREE${pick([0,1,2,3])}" transform="translate(${u} ${v}) scale(${scale})"/>`)
  }
  function person(x,y) {
    add(x,y,slab(x-.16,y,.23,.09,1,'#0002') +
      box(x,y,.045,.045,1,4,'#39474c','#39474c','#354453') +
      box(x-.021,y-.02,.09,.09,5,5,'#fbecdc',pick(['#ab5d3e','#395977','#fff9eb']),'#726354') +
      box(x,y,.06,.06,10,3,'#865338','#bd845d','#805539'))
  }
  function streetlight(x,y) {
    const [u,v] = project([x,y])
    ground += stroke('#293f3726',3,[[x,y],[x-.27,y+.24]])
    add(x,y,`<g transform="translate(${u} ${v})">
      <path fill="#42534c" d="M-3 0V-4L-1-6V-24H1V-6L3-4V0Z"/>
      <path fill="#fff5cf" stroke="#42534c" d="M-2-23L-4-30H4L2-23Z"/>
      <path fill="#42534c" d="M-5-30L0-34L5-30Z"/>
    </g>`)
  }
  // Side = 0 faces southwest, side = 1 faces southeast.
  function building(x,y,w,d,h,palette,floors,hub) {
    const [roof,light,shade,trim] = palette
    ground += polygon('#35412f29',[x,y],[x+w,y],[x+w,y+d],[x+w-.2,y+d+.45],
      [x-.32,y+d+.45],[x-.32,y+.45])
    let house = box(x,y,w,d,1,h,roof,light,shade)
    for (let side=0; side<2; side++) {
      const length = side ? d : w
      const wall = (a,z) => side ? [x+w,y+a,z] : [x+a,y+d,z]
      const panel = (a,z,b,t,color) => polygon(color,wall(a,z),wall(b,z),wall(b,t),wall(a,t))
      house += panel(0,1,length,5,side ? '#545c5b':'#858b80')
      const columns = Math.max(2, Math.round(length * 2))
      const bay = length / columns
      for (let k=0; k<columns; k++) {
        const a = k*bay + .07
        const b = (k+1)*bay - .07
        if (hub && side === (hub==='east' ? 0 : 1) && k < columns-2) {
          house += panel(a,1,b,24,'#404d4c') + panel(a+.03,2,b-.03,22,'#a0ada9')
          for(let z=5; z<22; z+=4) house += panel(a+.03,z,b-.03,z+1,'#748689')
          house += panel(a-.02,24,b+.02,27,trim)
          continue
        }
        for(let i=0; i<floors; i++) {
          const base = 1 + (h-3)*i/floors
          const top = base + (h-3)/floors - 5
          const bottom = i===0 && k===1 ? 1 : top - Math.min(13,(h-3)/floors*.55)
          house += panel(a,bottom,b,top,side?'#344d53':'#42606a') +
            panel(a+.035,bottom+1,b-.03,top-3,pick(['#85a0a5','#688592','#f1d6a3','#93afaf'])) +
            panel(a-.02,bottom,b+.02,bottom+1.5,'#eee5d2')
        }
      }
      house += panel(0,h-3,length,h+1,trim)
      if (floors>1) house += panel(0,1+(h-3)/floors,length,3+(h-3)/floors,'#ede3cb')
    }
    house += slab(x+.075,y+.075,w-.15,d-.15,h+1,'#7a8079') +
      slab(x+.12,y+.12,w-.21,d-.22,h+1,roof)
    const units = hub ? 3 : 1
    for (let k=0;k<units;k++) {
      const a = x+.25+k*.53
      const b = y+.28
      house += slab(a-.07,b,.5,.48,h+1,'#777d77') +
        box(a,b,.4,.4,h+1,6,'#eee8d5','#afaea1','#797f79')
      const [u,v] = project([a+.2,b+.2,h+7])
      house += `<ellipse cx="${u}" cy="${v}" rx="7" ry="3.5" fill="#707b7a" stroke="#b7bfb5" stroke-width="2"/>`
    }
    if (hub) {
      for(let k=0;k<3;k++) house += box(x+.32+k*.56,y+d-.68,.49,.37,h+1,2,'#536f7a','#4e5e60','#303f49')
      house += box(x+w-.35,y+.3,.11,.11,h+1,12,'#d1c6ad','#9e8a79','#685f53')
    }
    add(x+w,y+d,house)
  }

  const brick = ['#ebd8be','#cc8768','#a6614b','#ede2c9']
  const blue = ['#d6e0df','#9bb1b8','#647e89','#385465']
  const cream = ['#f4e6ce','#e0c9a7','#bd9c77','#a25036']
  const mint = ['#edf0da','#bbc8ac','#779483','#466e64']
  const palettes = [brick,blue,cream,mint,['#f3eee0','#e6dcd0','#c0b3a2','#84776d']]
  for(let i=-4;i<=4;i++) for(let j=-4;j<=4;j++) {
    if (Math.abs(i-j)>5 || Math.abs(i+j-1)>6) continue
    const x=i*block, y=j*block
    for (const alongX of [true,false]) {
      const at = (a,b) => alongX ? [x+a,y+b] : [x+b,y+a]
      ground += stroke('#f8f1db',1.8,[at(.93,0),at(5.07,0)],'stroke-dasharray="12 11"')
      for (let k=-3;k<=3;k++) {
        ground += polygon('#f3efdc',at(.72,k*.16-.048),at(.94,k*.16-.048),
          at(.94,k*.16+.048),at(.72,k*.16+.048))
      }
      if (random()<.64 && !(alongX ? (i===0 && (j===0||j===1)) : (j===0 && (i===0||i===1)))) {
        const [u,v]=project(at(1.7+random()*2.7,pick([-.42,.42])))
        add(...at(3,0),`<use href="#CAR${pick([0,1,2,3])}" transform="translate(${u} ${v}) scale(${alongX?1:-1} 1)"/>`)
      }
    }
    ground += slab(x+.66,y+.66,4.68,4.68,0,'#858e85') +
      slab(x+.69,y+.69,4.62,4.62,1,'#e7e1cd') +
      slab(x+.76,y+.76,4.48,4.48,1,'#d7d5bf')
    const depot = i===-1 && j===-1
    const west = i===0 && j===1
    const east = i===1 && j===0
    if (i===0 && j===0) {
      ground += slab(1,1,4,4,1,'#a9bf8d') +
        polygon('#e7dbc0',[1,1.2],[1.2,1],[5,4.8],[4.8,5]) +
        polygon('#e7dbc0',[1,4.8],[4.8,1],[5,1.2],[1.2,5]) +
        '<ellipse cx="0" cy="135" rx="62" ry="31" fill="#ebe0c7"/>' +
        '<ellipse cx="0" cy="135" rx="46" ry="23" fill="#999d89"/>' +
        '<ellipse cx="0" cy="132" rx="46" ry="23" fill="#fff3dc"/>' +
        '<ellipse cx="0" cy="132" rx="40" ry="19" fill="#76acaa"/>' +
        '<ellipse cx="0" cy="132" rx="28" ry="12" fill="none" stroke="#b6d7c8" stroke-width="2"/>'
      add(3,3,'<ellipse cx="0" cy="131" rx="11" ry="6" fill="#ebe2ce"/><path d="M-6 131L-3 113H3L6 131" fill="#fff5e4"/><ellipse cx="0" cy="112" rx="16" ry="7" fill="#e3d8c1"/><ellipse cx="0" cy="110" rx="15" ry="6" fill="#97c6bf"/><path d="M0 111Q-1 90 -12 106M0 111Q2 88 12 105M0 111V91" fill="none" stroke="#fff" stroke-width="2"/>')
      for (const [a,b] of [[1.34,2],[2,1.42],[1.4,3.6],[1.9,4.42],[4.57,2],[4.25,1.35],[3.7,4.55],[4.6,4],[4.56,3.34]]) tree(a,b,.73+random()*.48)
      for(const [a,b] of [[2.8,1.4],[3.45,4.5],[1.47,2.77],[4.4,2.53]]) {
        add(a,b,box(a,b,.45,.13,2,4,'#b07b50','#835837','#674735')+
          box(a,b,.45,.025,6,5,'#c69360','#a56b3a','#77533a'))
      }
      person(2.16,3.84)
      person(2.32,3.88)
      person(3.7,2.3)
      for(const [a,b] of [[.88,1.17],[1.12,5.06],[5.06,1.12],[5.06,4.93]]) streetlight(a,b)
    } else if(depot || east || west) {
      const a = depot ? -4 : x+1.24
      const b = depot ? -4 : y+1.24
      const width = depot ? 2.95 : east ? 3.12 : 2.23
      const depth = depot ? 2.95 : east ? 2.23 : 3.12
      building(a,b,width,depth,depot?52:38,depot?mint:east?brick:blue,1,depot?'depot':east?'east':'west')
      for(let k=0;k<5;k++) {
        const p = x+1.25+k*.68
        const q = y+1.25+k*.68
        ground += depot ? slab(p,y+1,.03,.73,1,'#fff5d9') :
          east ? slab(p,y+3.68,.03,.75,1,'#fff5d9') : slab(x+3.68,q,.75,.03,1,'#fff5d9')
      }
      for(const [u,v] of [[1,1.6],[1,4.9],[4.98,1.36],[4.75,4.8]]) tree(x+u,y+v,.85)
      person(x+4.6,y+3.9)
      person(x+4.45,y+4.1)
      streetlight(x+3.3,y+5.1)
      streetlight(x+5.09,y+2.25)
      const c = depot ? -4.8 : x+4.22
      const e = depot ? -2 : y+4.55
      add(c,e,box(c,e,.3,.3,1,9,'#d5a868','#b4844f','#92623f')+
        box(c+.33,e,.3,.3,1,7,'#d5a868','#b4844f','#92623f'))
    } else {
      const lawn = random() < .19
      ground += slab(x+1,y+1,4,4,1,lawn?'#acbf91':'#c6cbb1')
      if(!lawn) {
        building(x+1.15,y+1.12,1.65,3.07,24+Math.floor(random()*3)*17,pick(palettes),2)
        building(x+3.15,y+1.32,1.55,2.6,31+Math.floor(random()*3)*15,pick(palettes),2)
      } else {
        ground += slab(x+1,y+2.8,4,.35,1,'#eee1c5')
        for(let n=0;n<6;n++) tree(x+1+random()*3.8,y+1+random()*3.6,1+random()*.4)
      }
      for(let n=0;n<3;n++) tree(x+1.1+n*1.56,y+4.68,.8+random()*.52)
      tree(x+4.91,y+1.36)
      person(x+5.07,y+3.4)
    }
  }
  return [ground,objects.sort((a,b)=>a[0]-b[0]).map(item=>item[1]).join('')]
}
function foliage() {
  return [['#4a7862','#739967','#92ac71'],['#75834a','#a4ac5b','#c5c776'],
    ['#326456','#538469','#759d6a'],['#a3703e','#cf9953','#e7bc6b']].map(([dark,mid,top],k) =>
    `<g id="TREE${k}">
      <path fill="#766449" d="M-2 0L-1-18H1L2 0Z"/>
      <path fill="${dark}" d="M-15-23Q-14-38 0-41Q14-40 15-23Q16-10 1-8Q-15-10-15-23Z"/>
      <path fill="${mid}" d="M-15-23Q-14-38 0-41Q9-39 10-27Q4-14-12-15Z"/>
      <path fill="${top}" d="M-13-28Q-11-40 0-41L7-37Q6-28-6-26Z"/>
    </g>`).join('')
}

function car(color) {
  return slab(-.43,-.15,.8,.34,0,'#3335') +
    box(-.36,-.15,.69,.3,2,6,color,color,'#556465') +
    box(-.21,-.145,.38,.29,8,5,color,'#36505b','#425663') +
    box(-.31,.15,.1,.045,1,5,'#393e3f','#393e3f','#393e3f') +
    box(.16,.15,.1,.045,1,5,'#393e3f','#393e3f','#393e3f')
}

function truck(direction) {
  const cab = direction>0 ? .14 : -.54
  const cargo = direction>0 ? -.56 : -.12
  let markup = slab(-.64,-.18,1.21,.52,0,'#31392d55') +
    box(-.53,-.22,1.06,.44,3,5,'#424e4c','#2c3939','#394442') +
    box(cab,-.21,.4,.42,7,13,'#fff9e8','#e7debe',direction>0?'#425255':'#9e9d8f') +
    box(cab+.04,-.195,.32,.405,12,7,'#f8f5dc','#365963','#4a707d') +
    box(cargo,-.25,.69,.5,6,20,'#fffdf1','#f4efdf','#c8c6b6') +
    polygon('var(--hw-road)',[cargo,.25,10],[cargo+.69,.25,10],[cargo+.69,.25,14],[cargo,.25,14]) +
    polygon('var(--hw-road)',[cargo+.69,-.25,10],[cargo+.69,.25,10],[cargo+.69,.25,14],[cargo+.69,-.25,14]) +
    slab(cargo+.18,-.125,.3,.25,26,'var(--hw-road)')
  for (const x of [-.35,.35]) {
    const [u,v]=project([x,.24,5])
    markup += `<ellipse cx="${u}" cy="${v}" rx="4.2" ry="5.6" fill="#273738"/><ellipse cx="${u-1}" cy="${v-1}" rx="2" ry="3" fill="#acb1a2"/>`
  }
  return markup
}

// Follow the four corners of the park, preserving a continuous path between customers.
function itinerary(from,to) {
  if (from===to) return [hubs[from]]
  return from!=='depot' && to!=='depot' ? [hubs[from],[6,6],hubs[to]] : [hubs[from],hubs[to]]
}

function road(legs) {
  const drawn = new Set()
  let lines = ''
  function segment(a,b) {
    const key = [a.join(),b.join()].sort().join('|')
    if (drawn.has(key)) return
    drawn.add(key)
    const [u,v] = project(a)
    const [s,t] = project(b)
    const angle = Math.atan2(t-v,s-u)*180/Math.PI
    lines += stroke('#fbf9e6',10,[a,b]) + stroke('var(--hw-road)',6.5,[a,b]) +
      `<g transform="translate(${(u+s)/2} ${(v+t)/2}) rotate(${angle})">
      <path d="M-5-5L2 0L-5 5" stroke="#fffdf3" stroke-width="2.7" fill="none"/></g>`
  }
  for (const leg of legs) {
    const points = itinerary(leg.from,leg.to)
    for (let k=1;k<points.length;k++) segment(points[k-1],points[k])
  }
  for (const p of new Set(legs.map(l=>hubs[l.to]))) {
    const [u,v] = project(p)
    lines += `<ellipse cx="${u}" cy="${v}" rx="12" ry="7" fill="var(--hw-road)" stroke="#fffcee" stroke-width="3"/>`
  }
  return lines
}

let nextScene = 0
export function createDiorama(container,onSelect) {
  const scope = 'hwTown'+(++nextScene)
  const [ground,buildings] = neighborhood()
  const root = document.createElement('div')
  root.className = scope
  root.style.cssText = 'position:absolute;inset:0;overflow:hidden;touch-action:none;cursor:grab;user-select:none;background:#a2a9a6;--hw-road:#11614e'
  root.innerHTML = `<style>
    .${scope} button {
      display:flex;align-items:center;gap:6px;justify-content:center;position:absolute;
      padding:6px 10px;border:1px solid #21352b24;background:#fffdf6;color:#20392f;
      border-radius:8px;box-shadow:0 3px 8px #263d3326,0 1px 2px #273d3422;
      cursor:pointer;font-family:inherit;font-size:13px;transition:none;
      font-weight:600;line-height:17px;white-space:nowrap;transform:translate(-50%,-50%);
    }
    .${scope} button span {overflow:hidden;text-overflow:ellipsis}
    .${scope} button svg {flex:none;color:var(--hw-road)}
    .${scope} button:hover,.${scope} button[aria-pressed=true] {
      background:var(--hw-road);border-color:#fff9;color:white;z-index:1
    }
    .${scope} button:hover svg,.${scope} button[aria-pressed=true] svg {color:white}
    .${scope} button:focus-visible {outline:3px solid #c78c34;outline-offset:2px}
    .${scope} .small {font-size:11px;gap:4px;padding:4px 6px}
  </style>
  <svg width="100%" height="100%" aria-hidden="true" style="display:block">
    <defs>${foliage()}${['#f2ead9','#b46a51','#4c6570','#dbad5b'].map((color,i)=>`<g id="CAR${i}">${car(color)}</g>`).join('')}</defs>
    <g data-town>
      ${ground}
      <g data-road stroke-linecap="round"></g>
      ${buildings}
      <g data-van>
        <g>${truck(1)}</g><g>${truck(-1)}</g>
      </g>
    </g>
    <g data-pins></g>
  </svg>`.replaceAll('TREE',scope+'TREE').replaceAll('CAR',scope+'CAR')
  const town = root.querySelector('[data-town]')
  const van = root.querySelector('[data-van]')
  const paths = root.querySelector('[data-road]')
  const pins = root.querySelector('[data-pins]')
  const labels = {}
  for (const id of Object.keys(hubs)) {
    const button = document.createElement('button')
    button.type='button'
    button.innerHTML = `<svg width="14" height="14" viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linejoin="round" aria-hidden="true">
      ${id==='depot' ? '<path d="M1 14V5L8 1L15 5V14H1ZM5 14V8H11V14M5 11H11"/>' :
      '<path d="M2 5L8 2L14 5V11L8 14L2 11ZM2 5L8 8L14 5M8 8V14M5 3.5L11 6.5"/>'}
      </svg><span></span>`
    button.addEventListener('click',()=>onSelect(id))
    root.append(button)
    const pin = document.createElementNS('http://www.w3.org/2000/svg','g')
    pin.innerHTML = '<path stroke="#fffdf4" stroke-width="4" fill="none"/><path stroke="var(--hw-road)" stroke-width="1.6" fill="none"/><circle r="4.5" fill="var(--hw-road)" stroke="#fffdf4" stroke-width="2"/>'
    pins.append(pin)
    labels[id] = {button,pin}
  }
  container.append(root)
  let width,height,scale,centerX,centerY
  let panX=0,panY=0,magnification=1
  const clamp = (n,lo,hi) => Math.max(lo,Math.min(n,hi))
  function layout() {
    width = root.clientWidth
    height = root.clientHeight
    if (!width || !height) return
    const compact = width<570
    scale = Math.max(width/1580,height/1060,Math.min(width/875,height/555))*magnification
    panX=clamp(panX,-Math.max(0,990*scale-width/2),Math.max(0,990*scale-width/2))
    panY=clamp(panY,-Math.max(0,650*scale-height/2),Math.max(0,650*scale-height/2))
    centerX = width/2+panX
    centerY = height*.42+panY
    town.setAttribute('transform',`translate(${centerX} ${centerY}) scale(${scale})`)
    for (const [id,{button,pin}] of Object.entries(labels)) {
      const isDepot = id==='depot'
      const x = centerX+(id==='east'?270:id==='west'?-270:0)*scale
      const y = centerY+(isDepot?-136:135)*scale
      const maxWidth = Math.min(210,width*(isDepot ? .62 : .45))
      const left = clamp(x,maxWidth*.5+5,width-maxWidth*.5-5)
      const top = clamp(y-(compact?29:37),81,height-81)
      const show = x>=0 && x<=width && y>=0 && y<=height
      button.hidden = !show
      button.style.display = show?'flex':'none'
      pin.style.display = show?'':'none'
      button.classList.toggle('small',compact)
      button.style.maxWidth = maxWidth+'px'
      button.style.left = left+'px'
      button.style.top = top+'px'
      for(const path of pin.querySelectorAll('path')) path.setAttribute('d',`M${left} ${top}L${x} ${y}`)
      const marker = pin.lastElementChild
      marker.setAttribute('cx',x)
      marker.setAttribute('cy',y)
    }
  }
  let routeKey, heading
  function update({sites,legs,minute,selected,accent='#11614e'}) {
    if (root.style.getPropertyValue('--hw-road')!==accent) root.style.setProperty('--hw-road',accent)
    for (const {id,name} of sites) {
      const {button} = labels[id]
      if(button.title!==name) {
        button.title=name
        button.lastElementChild.textContent=name
      }
      const active = String(selected===id)
      if(button.getAttribute('aria-pressed')!==active) button.setAttribute('aria-pressed',active)
    }
    const key = legs.map(l=>l.from+'-'+l.to).join('/')
    if(routeKey!==key) {
      routeKey=key
      paths.innerHTML=road(legs)
    }
    let location = hubs.depot
    let dx=1,dy=0
    for (const leg of legs) {
      if (minute<leg.start) break
      const route = itinerary(leg.from,leg.to)
      if (route.length===1) continue
      const fraction = minute>=leg.end ? 1 : (minute-leg.start)/(leg.end-leg.start)
      const distance = fraction*(route.length-1)
      const k = Math.min(Math.floor(distance),route.length-2)
      const [x,y] = route[k]
      dx=route[k+1][0]-x
      dy=route[k+1][1]-y
      location = [x+dx*(distance-k),y+dy*(distance-k)]
    }
    const [u,v] = project(location)
    van.setAttribute('transform',`translate(${u} ${v}) scale(${dx===0?-1:1} 1)`)
    if (heading!==Math.sign(dx+dy)) {
      heading=Math.sign(dx+dy)
      van.firstElementChild.style.display=heading>0?'':'none'
      van.lastElementChild.style.display=heading<0?'':'none'
    }
  }
  let drag
  root.addEventListener('pointerdown',event=>{
    if(event.button!==0 || event.target.closest('button') || drag) return
    drag={id:event.pointerId,x:event.clientX-panX,y:event.clientY-panY}
    root.setPointerCapture(event.pointerId)
    root.style.cursor='grabbing'
  })
  root.addEventListener('pointermove',event=>{
    if(drag?.id!==event.pointerId) return
    panX=event.clientX-drag.x
    panY=event.clientY-drag.y
    layout()
  })
  root.addEventListener('lostpointercapture',()=>{
    drag=null
    root.style.cursor='grab'
  })
  function zoom(factor) {
    const next=clamp(magnification*factor,.8,2.2)
    panX*=next/magnification
    panY*=next/magnification
    magnification=next
    layout()
  }
  root.addEventListener('wheel',event=>{
    if(!event.ctrlKey) return
    event.preventDefault()
    zoom(Math.exp(-event.deltaY*.003))
  },{passive:false})
  function reset() {
    panX=panY=0
    magnification=1
    layout()
  }
  const observer=new ResizeObserver(layout)
  observer.observe(root)
  layout()
  return {update,zoom,reset,destroy(){
    observer.disconnect()
    root.remove()
  }}
}
