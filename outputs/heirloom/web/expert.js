import {createInterviewScene} from './interview-scene.js'

const $ = id => document.getElementById(id)
const scene = createInterviewScene($('city'), choose)
const letters = ['A','B']
const route = n => String(n).padStart(4,'0')
const seconds = n => n + 's'
const escape = s => String(s).replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;')
const fields = [
  ['Drive','travel',seconds], ['Parcels','packages'], ['Service','service',seconds],
  ['Same zone','same',v => v ? 'Yes' : 'No'], ['Zone stops left','zoneLeft'],
  ['Return drive','back',seconds], ['Next drive','onward',seconds],
  ['Both drives','twoHop',seconds], ['Within 90s','neighbors'],
  ['Direct distance','distance',v => v + ' m'], ['Heading','heading',v => v.toFixed(2)]
]
let state, current, busy = false
const asking = () => ['teach','exam'].includes(state?.stage)

function dialog(title, content) {
  $('detail').innerHTML = `<h2 id="dialogTitle">${title}</h2>${content}`
  $('sheet').showModal()
  $('sheet').scrollTop = 0
}

function guide() {
  dialog('Field guide', `
    <h3>Can a new planner learn your preferences?</h3>
    <p>Choose as you would on a shift. Tap a map pin or a button to submit. Either skips a pair. If you need another fact during teaching, the lesson stops. A missing fact during the test blocks approval once the test ends.</p>
    <p>The apprentice learns from up to ${state.limit} pairs. It fixes its rule before you answer ${state.required} more questions on different routes. You’ll see its choices after your final answer.</p>
    <h3>Reading the comparison</h3>
    <p>The streets are illustrative. Drive times are estimates. Return drive reverses the trip. Next drive is the shortest drive from that stop to an unvisited stop. Both drives adds the first and next drives.</p>
    <p>Service is planned time. Zone stops left counts remaining work in the destination zone. Within 90s counts nearby stops. Heading runs from −1 for reverse to 1 for straight ahead. Zero also covers an unknown direction. A dash means unavailable.</p>
    <h3>Local session</h3>
    <p>Your answers stay in local memory. Restart to discard them. Refresh starts a new session. Only you can approve a rule for one simulated shift. You can revoke it during the shift.</p>
    <p class="small">Adapted from the 2021 Amazon Last Mile Routing Research Challenge Dataset. © Amazon.com, Inc. or its affiliates. All Rights Reserved. <a href="https://creativecommons.org/licenses/by-nc/4.0/">CC BY-NC 4.0</a>.</p>`)
}

async function update(side) {
  if (busy) return
  busy = true
  $('sheet').close()
  $('panel').inert = $('world').inert = true
  $('guide').disabled = $('restart').disabled = true
  const wait = setTimeout(() => {
    $('loading').textContent = 'Preparing the next departure…'
    $('loading').hidden = false
  }, 300)
  try {
    if (state) {
      const {session, revision} = state
      const response = await fetch('/api/expert', {
        method:'POST', headers:{'Content-Type':'application/json'},
        body:JSON.stringify({session, revision, action:side ? 'answer' : 'discard', side})
      })
      if (!response.ok) throw Error((await response.json()).error || 'Please restart the session.')
      state = side ? await response.json() : null
    }
    if (!state) {
      const response = await fetch('/api/expert', {cache:'no-store'})
      const result = await response.json()
      if (!response.ok) throw Error(result.error || 'The transfer test is unavailable.')
      state = result
    }
    $('screen').dataset.stage = state.stage
    const phase = state.stage === 'teach' ? 0 : state.stage === 'exam' ? 1 : 2
    for (const [i, step] of [...$('steps').children].entries()) {
      if (i === phase) step.setAttribute('aria-current','step')
      else step.removeAttribute('aria-current')
      step.classList.toggle('past', i < phase)
    }
    $('world').classList.toggle('review', !asking())
    if (asking()) question()
    else review()
    $('panel').scrollTop = 0
    window.scrollTo(0,0)
    $('panel').inert = $('world').inert = false
    $('screen').querySelector('h1').focus({preventScroll:true})
  } catch (error) {
    // A lost response can mean the server already recorded this decision.
    dialog('Session paused', '<p>' + escape(error.message) + '</p><button class="primary" id="retry">Start a new session</button>')
    $('retry').onclick = () => location.reload()
  } finally {
    clearTimeout(wait)
    $('loading').hidden = true
    $('guide').disabled = $('panel').inert
    $('restart').disabled = busy = false
  }
}

function choose(side) {
  if (asking()) update(side)
}

function draw(c, note, selected) {
  current = c
  delete $('origin').dataset.hiddenFact
  scene.show(c)
  for (const pin of document.querySelectorAll('[data-pin]')) {
    const code = c.options[letters.indexOf(pin.dataset.pin)]
    pin.disabled = !asking()
    pin.textContent = asking() ? pin.dataset.pin : code
    pin.setAttribute('aria-label', asking() ? 'Choose ' + pin.dataset.pin + ', stop ' + code : 'Stop ' + code)
    pin.classList.toggle('chosen', selected === code)
  }
  $('origin').innerHTML = '<svg><use href="/assets/icons.svg#route"/></svg>' +
    escape(c.station) + ' · ' + route(c.route) + '<small>From ' + escape(c.visited.at(-1)) + '</small>'
  $('mapNote').textContent = note
}

function table(c, rows) {
  return `<table><thead><tr><th>Stop</th>${c.options.map((code,i) =>
    `<th data-letter="${letters[i]}"><span class="letter">${letters[i]}</span>${escape(code)}</th>`).join('')}</tr></thead>
    <tbody>${rows.map(([label,key,format=String]) =>
      `<tr data-fact="${key}"><th scope="row">${label}</th>${c.facts.map(f =>
        '<td>' + (f[key] == null ? '—' : format(f[key])) + '</td>').join('')}</tr>`).join('')}</tbody></table>`
}

function question() {
  const c = state.case, exam = state.stage === 'exam'
  const index = exam ? state.tested : state.taught + state.skipped
  const total = exam ? state.required : state.limit
  $('screen').innerHTML = `
    <div class="eyebrow">${exam?'Blind test':'Teach your apprentice'} · ${index+1} of ${total}</div>
    <h1 tabindex="-1">Which stop would you visit next?</h1>
    <p>${exam?'The rule is locked. You’ll see its picks after the last decision.':
      'Tap a pin or choose below. Your answers teach a rule for other routes.'}</p>
    <div class="meter">${Array.from({length:total},(_,i)=>'<i class="'+(i<index?'on':'')+'"></i>').join('')}</div>
    <div class="facts12">${table(c,fields.slice(0,6))}${table(c,fields.slice(6))}</div>
    <div class="pair">${c.options.map((code,i)=>`<button id="pick${letters[i]}" data-letter="${letters[i]}">
      <span class="letter">${letters[i]}</span>Choose ${escape(code)}</button>`).join('')}</div>
    <div class="actions12"><button id="either">Either works</button><button id="missing">I need another fact</button></div>
    <p class="small privacy">Local memory only · ${exam?'Rule seal ' + escape(state.seal):'Restart to discard answers'}</p>`
  for (const letter of letters) {
    const button = $('pick'+letter)
    button.onclick = () => choose(letter)
    button.onpointerenter = button.onfocus = () => scene.focus(letter)
    button.onpointerleave = button.onblur = () => scene.focus(null)
  }
  $('either').onclick = () => choose('either')
  $('missing').onclick = () => choose('missing')
  draw(c, 'Tap a pin to choose · Illustrative streets')
}
const reasons = {
  travel:'The rule passed your blind test, but it adds estimated drive time on every trial route. Approval is blocked.',
  missing:'You needed another fact. The planner keeps its original choices.',
  uncertain:'The test needs five firm choices across six departures.',
  harm:'The rule lost a match with you where the original planner agreed.',
  support:'The rule needs to gain matches at two different stations.',
  conflict:'The available rules could not explain all your decisions.',
  coverage:'There weren’t enough independent departures to test this rule.',
  insufficient:'The apprentice needs at least five firm teaching choices.'
}

function replay(index, mode) {
  const r = state.results[index]
  const yours = {either:'Either', missing:'Need a fact'}[r.choice] || r.choice
  const selected = {full:r.prediction, hide:null, revoke:r.restored}[mode]
  const outcome = {
    full:r.deferred ? 'Rule abstains · Planner keeps ' + r.base : 'Rule picks ' + r.prediction,
    hide:'Rule abstains · Planner keeps ' + r.base,
    revoke:'Original choice restored · ' + r.restored
  }[mode]
  draw(r.case, outcome, selected ?? r.base)
  $('match').textContent = `${r.case.station} · ${r.kind === 'audit'?'Route check':'Challenge'} · You chose ${yours}. ` +
    {full:r.deferred ? 'The rule defers to the original planner, which picks ' + r.base + '.' :
      'Original planner ' + r.base + '. With the rule ' + r.prediction + '.',
      hide:'Without ' + r.maskedCue + ', the rule abstains. The planner uses ' + r.base + '.',
      revoke:'Revoking the lesson restores ' + r.restored + '.'}[mode]
  $('hide').title = 'Hide ' + r.maskedCue
  $('origin').dataset.hiddenFact = mode === 'hide' ? r.maskedKey : ''
  for (const button of document.querySelectorAll('[data-check]')) {
    button.setAttribute('aria-pressed', String(+button.dataset.check === index))
    button.onclick = () => {
      replay(+button.dataset.check,mode)
      $('world').scrollIntoView({block:'nearest'})
    }
  }
  for (const id of ['full','hide','revoke']) {
    $(id).setAttribute('aria-pressed', String(id === mode))
    $(id).onclick = () => replay(index,id)
  }
}

function time(value) {
  const tenths = Math.round(value * 10)
  return (tenths >= 600 ? Math.floor(tenths/600) + 'm ' : '') + (tenths%600)/10 + 's'
}

function trip(t) {
  for (const button of document.querySelectorAll('[data-trip]')) {
    button.setAttribute('aria-pressed', String(+button.dataset.trip === t.route))
  }
  $('cost').textContent = `Original ${time(t.before)} · With rule ${time(t.after)} · ${t.switches} switches`
  $('consent').checked = false
  $('approve').disabled = true
  $('approve').textContent = 'Approve simulation on ' + route(t.route)
  $('approve').onclick = () => {
    if (!$('consent').checked) return
    const {session,revision} = state
    try {
      sessionStorage.setItem('heirloom.handoff',JSON.stringify({
        session,revision,action:'approve',route:t.route,consent:true
      }))
      location.replace('/live.html#expert')
    } catch {
      dialog('Simulation paused','<p>Allow session storage for the one-time approval.</p>')
    }
  }
}

function travelChart(trials) {
  const longest = Math.max(...trials.flatMap(t => [t.before,t.after]))
  return `<h3>Estimated drive time · ${trials.length} simulations</h3>
    <div class="travelKey"><span>Original</span><span>With rule</span></div>
    ${trials.map(t => `
      <div class="travelRow" data-cost="${t.route}">
        <span>${route(t.route)}</span>
        <div aria-label="Original ${time(t.before)}, with rule ${time(t.after)}" role="img">
          <i style="width:${100*t.before/longest}%"></i><i style="width:${100*t.after/longest}%"></i>
        </div>
        <b>+${time(t.delta)}</b>
      </div>`).join('')}`
}

function review() {
  const {results=[], trials=[], lesson, stage, reason, score} = state
  const allowed = stage === 'review'
  $('screen').innerHTML = `
    <div class="eyebrow">Transfer test · ${allowed?'Awaiting approval':'Transfer blocked'}</div>
    <h1 tabindex="-1">${allowed?'Ready for a trial shift.':'The original planner stays.'}</h1>
    ${allowed?'':'<p class="warning">'+escape(reasons[reason] || 'There is too little evidence to pass this rule on.')+'</p>'}
    ${reason === 'travel' ? travelChart(trials) : ''}
    ${lesson?`<p class="rule"><b>Learned rule</b> ${escape(lesson)}</p>`:''}
    ${score ? `
      <h3>Matches with your ${score.answered} firm choices</h3>
      <div class="tally"><span>Original <b>${score.base}</b></span><span>With rule <b>${score.learned}</b></span>
        <span>${score.gains} gained · ${score.losses} lost</span></div>
      <div class="scores">${results.map((r,i) => `
        <button data-check="${i}" class="${r.agree?'':'miss'}">
          ${escape(r.case.station)}<span>${['either','missing'].includes(r.choice)?'Skipped':r.deferred?'Deferred':r.agree?'Match':'Miss'}</span></button>`).join('')}</div>
      <div class="modes" role="group" aria-label="Replay this departure">
        <button id="full">Full facts</button><button id="hide">Hide a fact</button><button id="revoke">Revoke</button>
      </div>
      <p id="match" role="status"></p>
      <p class="small">Rule seal ${escape(state.seal)} · ${score.restored}/${score.total} original picks restored in replay.</p>`:''}
    ${allowed ? `
      <h3>Choose a shift · Estimated drive time change</h3>
      <div class="routePicks">${trials.map(t =>
        `<button data-trip="${t.route}" class="${t.delta>0?'more':t.delta<0?'less':'same'}"><small>Route ${route(t.route)}</small>
        <b>${t.delta?(t.delta>0?'+':'−')+time(Math.abs(t.delta)):'No change'}</b></button>`).join('')}</div>
      <p class="small" id="cost" role="status"></p>
      <label class="approval"><input id="consent" type="checkbox">I agree to use this rule for one local simulated shift.</label>
      <button class="primary" id="approve" disabled></button>`:''}
    <button id="again" class="${allowed?'link':'primary'}">Discard and start over</button>`
  $('again').onclick = restart
  if (results.length) {
    const changed = results.findIndex(r => r.prediction !== r.base)
    replay(Math.max(0,changed),'full')
  } else draw(current,'Transfer blocked · No rule passed on')
  if (!allowed) return
  $('consent').onchange = () => { $('approve').disabled = !$('consent').checked }
  for (const t of trials) {
    document.querySelector(`[data-trip="${t.route}"]`).onclick = () => trip(t)
  }
  // Start with the most expensive route so any travel penalty is visible.
  trip(trials.reduce((a,b) => a.delta > b.delta ? a : b))
}

function restart() {
  dialog('Start over?', '<p>This discards the local session and all your choices.</p><button id="discard" class="primary">Discard and start over</button>')
  $('discard').onclick = () => update()
}

$('origin').onclick = () => {
  const hidden = $('origin').dataset.hiddenFact
  dialog('From ' + escape(current.visited.at(-1)),table(current,fields))
  for (const row of $('detail').querySelectorAll('[data-fact]')) {
    if (row.dataset.fact === hidden) {
      for (const cell of row.querySelectorAll('td')) cell.textContent = 'Hidden'
    }
  }
}
$('guide').onclick = guide
$('restart').onclick = restart
$('close').onclick = () => $('sheet').close()
window.addEventListener('pagehide',e => { if (!e.persisted) scene.dispose() })
if (new URLSearchParams(location.search).get('study') === 'proxy') {
  study().catch(error => dialog('Study unavailable',escape(error.message)))
} else {
  update()
}

async function study() {
  const [{default:data},{default:forks}] = await Promise.all([import('./expert-study.js'),import('./expert-forks.js')])
  state = {stage:'study',limit:8,required:6}
  const rows=data.forecasts, sum=key=>rows.reduce((a,r)=>a+r[key],0)
  const percent=(100*sum('delta')/sum('before')).toFixed(1)
  const score=data.exam
  $('loading').hidden=true
  $('steps').hidden=$('restart').hidden=true
  $('studyLink').href='/expert.html'
  $('studyLink').textContent='New test'
  $('world').classList.add('review')
  $('screen').dataset.stage='study'
  $('screen').innerHTML=`
    <div class="eyebrow">AI proxy study · Transfer refused</div>
    <h1>Five matches.<br>One costly shortcut.</h1>
    <p>A fresh apprentice learned from eight choices. It often agreed with the proxy, yet added <b>${percent}%</b> to estimated travel across six routes.</p>
    <div class="studyTotals"><span>Original <b>${score.base} / 6</b></span><span>Successor <b>${score.learned} / 6</b></span><span>Longer routes <b>${rows.filter(r=>r.delta>0).length} / 6</b></span></div>
    <h3>Where the plans split</h3>
    <p class="small">Select a route to inspect its first change. Bars show total estimated drive time.</p>
    <div id="forks">${travelChart(rows).replace(/<h3>.*?<\/h3>/,'')}</div>
    <p id="forkNote" aria-live="polite"></p>
    <button id="why" class="primary">What did the apprentice miss?</button>
    <p class="small privacy">AI proxy · Amazon route simulations · Future AGI offline</p>`
  const buttons=[...document.querySelectorAll('[data-cost]')].map((el,i)=>{
    const button=document.createElement('button')
    button.className=el.className
    button.dataset.cost=el.dataset.cost
    button.innerHTML=el.innerHTML
    el.replaceWith(button)
    button.onclick=()=>select(i)
    return button
  })
  function select(i) {
    const c=forks[i], t=rows[i]
    buttons.forEach((b,j)=>b.setAttribute('aria-pressed',String(i===j)))
    draw(c,'Original → '+c.options[0]+'  ·  Successor → '+c.options[1],c.options[1])
    $('forkNote').textContent='Stop '+c.visited.length+' · '+time(t.before)+' → '+time(t.after)+' estimated across the shift. The rule changed '+t.switches+' decisions.'
  }
  select(rows.findIndex(t=>t.route===1383))
  $('why').onclick=()=>dialog('The rule behind the choices',`
    <h3>The first six decisions</h3>
    <p>The proxy was an AI acting on a short description of the founder’s priorities. No dispatcher or founder supplied votes. The rule matched 2 of 3 fixed questions and 3 of 3 deliberate challenges. Twice, the original planner stepped in because zone data was missing.</p>
    <h3>What the apprentice learned</h3>
    <p>${escape(data.lesson)}. That matched the examples but increased drive time on every trial route. After seeing this result we added a safeguard that blocks a rule if all six simulations get longer.</p>
    <h3>What the proxy meant</h3>
    <p>It described a preference for fewer seconds per parcel, counting the first drive, service and next drive. We encoded that explanation and froze six new cases where the rules disagreed.</p>
    <div class="studyTotals"><span>Original <b>${data.contrast.base}/6</b></span><span>Shortcut <b>${data.contrast.shortcut}/6</b></span><span>Explained <b>${data.contrast.assisted}/6</b></span></div>
    <p>A diagnostic comparison on selected cases. The explained rule has no approval to run a shift.</p>
    <p class="small">Future AGI Agent Learning Kit ${data.sdk} · ${data.comparisons} offline comparisons · ${data.seals.map(s=>s.slice(0,12)).join(' · ')}</p>
    <a href="/expert.html">Take the test yourself →</a>`)
}
