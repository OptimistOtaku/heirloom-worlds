import {createInterviewScene} from './interview-scene.js'

const $ = id => document.getElementById(id)
const scene = createInterviewScene($('city'), choose)
const letters = ['A','B']
const route = n => String(n).padStart(4,'0')
const count = n => n.toLocaleString('en-US')
const seconds = n => n + 's'
const clock = n => (n >= 60 ? Math.floor(n / 60) + 'm ' : '') + Math.round(n * 10) % 600 / 10 + 's'
const delta = n => n ? (n > 0 ? '+' : '−') + clock(Math.abs(n)) : 'No change'
const escape = s => String(s).replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;')
const icon = name => `<svg aria-hidden="true"><use href="/assets/icons.svg#${name}"/></svg>`
const fields = [
  ['Drive','travel',seconds], ['Parcels','packages'], ['Service','service',seconds],
  ['Same zone','same',v => v ? 'Yes' : 'No'], ['Zone stops left','zoneLeft'],
  ['Return drive','back',seconds], ['Next drive','onward',seconds],
  ['Both drives','twoHop',seconds], ['Within 90s','neighbors'],
  ['Direct distance','distance',v => v + ' m'], ['Heading','heading',v => v.toFixed(2)]
]
let state, current, busy = false
const recorded = () => state.mode === 'archive'
const asking = () => ['teach','exam'].includes(state?.stage)

function dialog(title,content) {
  $('detail').innerHTML = `<h2 id="dialogTitle">${title}</h2>${content}`
  $('sheet').showModal()
  $('sheet').scrollTop = 0
}
function problem(error) {
  dialog('Discovery paused', '<p>' + escape(error.message) + '</p><button id="retry" class="primary">Start over</button>')
  $('retry').onclick = () => location.reload()
}

async function update(mode,side) {
  if (busy) return
  busy = true
  $('sheet').close()
  $('panel').inert = $('world').inert = true
  const waiting = setTimeout(() => {
    $('loading').textContent = mode === 'archive' ? 'Reading recorded departures…' : 'Comparing possible rules…'
    $('loading').hidden = false
  },300)
  try {
    if (state) {
      const {session, revision} = state
      const response = await fetch('/api/discover', {
        method:'POST',headers:{'Content-Type':'application/json'},
        body:JSON.stringify({session,revision,action:side?'answer':'discard',side})
      })
      if (side || !response.ok) {
        const result = await response.json()
        if (!response.ok) throw Error(result.error || 'Start a new discovery session.')
        state = result
      }
    }
    if (!side) {
      const response = await fetch('/api/discover?mode=' + mode)
      const result = await response.json()
      if (!response.ok) throw Error(result.error || 'Discovery is unavailable.')
      state = result
    }
    render()
  } catch(error) {
    problem(error)
  } finally {
    clearTimeout(waiting)
    $('loading').hidden = true
    $('panel').inert = $('world').inert = busy = false
    $('screen').querySelector('h1')?.focus({preventScroll:true})
  }
}
function choose(side) {
  if (asking()) update(state.mode,side)
}

function draw(c,note,agree) {
  current = c
  scene.show(c)
  for (const pin of document.querySelectorAll('[data-pin]')) {
    pin.disabled = !asking()
    pin.textContent = asking() ? pin.dataset.pin : c.options[letters.indexOf(pin.dataset.pin)]
    pin.style.fontSize = asking() ? '21px' : '16px'
  }
  $('origin').innerHTML = icon('route') + c.station + ' · ' + route(c.route) +
    '<small>From ' + c.visited.at(-1) + '</small>'
  $('mapNote').textContent = note
  $('mapNote').dataset.match = agree === false ? 'no' : 'yes'
}

function table(c,rows) {
  return `<table><thead><tr><th>Stop</th>${c.options.map((code,i) =>
    `<th data-letter="${letters[i]}"><span class="letter">${letters[i]}</span>${code}</th>`).join('')}</tr></thead>
    <tbody>${rows.map(([label,key,format=String]) =>
      `<tr data-fact="${key}"><th scope="row">${label}</th>${c.facts.map(f =>
        '<td>' + (f[key] == null ? '—' : format(f[key])) + '</td>').join('')}</tr>`).join('')}</tbody></table>`
}

function question() {
  const c = state.case, exam = state.stage === 'exam'
  const index = exam ? state.tested : state.taught + (state.skipped || 0)
  const total = exam ? state.required : state.limit
  $('screen').innerHTML = `
    <div class="eyebrow">${exam?'Blind test':'Teach a skill'} · ${index+1} of ${total}</div>
    <h1 tabindex="-1">${exam?'Which stop comes next?':'Where would you go next?'}</h1>
    <p>${exam?'The apprentice has made its pick. All three predictions stay hidden until you finish.':
      'Pick a stop on the map or below. The apprentice builds a rule from your choices.'}</p>
    <div class="meter">${Array.from({length:total},(_,i)=>'<i class="'+(i<index?'on':'')+'"></i>').join('')}</div>
    <div class="facts12">${table(c,fields.slice(0,6))}${table(c,fields.slice(6))}</div>
    <div class="pair">${c.options.map((code,i)=>`<button id="pick${letters[i]}" data-letter="${letters[i]}">
      <span class="letter">${letters[i]}</span>Choose ${code}</button>`).join('')}</div>
    <div class="actions12"><button id="either">Either works</button><button id="missing">I need more information</button></div>`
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

function evidence(e) {
  if (!e) return ''
  return `<h3>Recorded departures</h3>
    <p>${count(e.fit)} teaching examples had the recorded next stop among the two candidates.
    On six previously inspected routes, ${count(e.eligible)} of ${count(e.all)} departures had it in the pair.
    Scores include departures where both candidates missed. Forced final stops are excluded.</p>
    <table><thead><tr><th>Next-stop matches</th><th>Count</th><th>Share</th></tr></thead><tbody>
    ${[['Original planner',e.base],['Best of 12 in hindsight',e.best12],['Learned rule',e.learned]].map(([title,n]) =>
      `<tr><th>${title}</th><td>${count(n)}</td><td>${(100*n/e.all).toFixed(1)}%</td></tr>`).join('')}</tbody></table>
    <p>Of ${count(e.changed)} switches, ${e.gains} gained a match, ${e.losses} lost one and ${e.changed-e.gains-e.losses} missed both ways. Revoking the rule restored all ${count(e.all)} original decisions, with ${count(e.restored)} matches.</p>`
}

function guide() {
  dialog('Field guide', evidence(state?.evidence) + `
      <h3><a href="/expert.html">Take the transfer test →</a></h3>
      <a href="/expert.html?study=proxy">See why a proxy lesson was refused →</a>
      <p>Teach eight decisions. Try six blind comparisons with a fresh apprentice and see what happens when a fact disappears.</p>
    <h3>How a rule takes shape</h3>
    <p>On seven Amazon routes the apprentice compares simple preferences, tie breaks, conditions and weighted scores. It can only use the eleven facts in the comparison. Missing required facts leave the original choice in place.</p>
    <p>Recorded choices show real departures. The three examples illustrate how a prediction compares with the recorded stop. They cannot tell us why a stop came next.</p>
    <p>Teach it yourself gives you eight questions to make at least five firm choices. Either skips a teaching pair. A missing fact stops transfer. A consistent rule must then match all three of your choices at other stations.</p>
    <h3>Reading the map</h3>
    <p>Streets illustrate the comparison. Travel estimates come from the directed matrix. Return drive reverses the trip. Next drive is the shortest onward leg to an unvisited stop. Both drives adds that leg to the first drive.</p>
    <p>Zone stops left counts remaining work in the destination zone. A dash marks missing data. Within 90s counts nearby stops. Heading ranges from −1 for reverse to 1 for straight ahead. Zero also covers an unknown direction. Service is planned time.</p>
    <h3>One simulated shift</h3>
    <p>Each planner leaves the same depot and follows its own path. Travel excludes service. A shorter estimate can coincide with fewer recorded matches. Approval gives a fresh planner the rule for one local simulation. Restart discards this session.</p>
    <p class="small">Adapted from the 2021 Amazon Last Mile Routing Research Challenge Dataset. © Amazon.com, Inc. or its affiliates. All Rights Reserved. <a href="https://creativecommons.org/licenses/by-nc/4.0/">CC BY-NC 4.0</a>.</p>`)
}

function resultView(index) {
  const r = state.results[index]
  const who = recorded() ? 'Recorded' : 'You'
  const choice = r.choice || 'either'
  draw(r.case,`Planner ${r.base} · Rule ${r.prediction} · ${who} ${choice}`,r.agree)
  $('match').textContent = `${r.case.station} · From ${r.case.visited.at(-1)}, the rule ${r.base===r.prediction?'keeps '+r.base:'switches '+r.base+' to '+r.prediction}. ${who} ${recorded()?'next stop':'chose'} ${choice}.`
  if (r.calculation) $('match').textContent += ' ' + r.calculation
  for (const button of document.querySelectorAll('[data-check]')) {
    button.setAttribute('aria-pressed',String(+button.dataset.check === index))
  }
}

function trip(index) {
  const t = state.trials[index]
  for (const button of document.querySelectorAll('[data-trip]')) {
    button.setAttribute('aria-pressed',String(+button.dataset.trip === index))
  }
  $('cost').textContent = `Original ${clock(t.before)} · With rule ${clock(t.after)} · ${t.switches} switches`
  $('approve').innerHTML = 'Approve simulation on ' + route(t.route) + icon('arrow-right')
  $('approve').onclick = () => {
    try {
      const {session,revision} = state
      sessionStorage.setItem('heirloom.handoff',JSON.stringify({
        session,revision,action:'approve',route:t.route,consent:true
      }))
      location.replace('/live.html#discovery')
    } catch {
      problem(Error('Allow session storage to start this trial.'))
    }
  }
}

function review() {
  const {results=[],trials=[],evidence:e,lesson,stage,reason} = state
  const allowed = stage === 'review'
  const reasons = {
    missing:'You needed another fact. The apprentice can only use the eleven observations on the screen.',
    conflict:'No rule in the search explains all of your choices.',
    insufficient:'The apprentice needs at least five firm choices.',
    disagreement:'The apprentice needed three matches on new routes before it could pass on this rule.',
    coverage:'The rule could not challenge the original planner at three separate stations.'
  }
  const net = e && e.learned - e.base
  const warning = e && net < 0 ? `<p class="warning"><b>Simulation only.</b> The rule lost ${-net} matches overall. It gained ${e.gains} and lost ${e.losses}.</p>` : ''
  const hits = results.filter(r=>r.agree).length
  const label = recorded() ? 'Recorded' : 'You'
  $('screen').innerHTML = `
    <div class="eyebrow">${recorded()?'From recorded choices':'From your decisions'} · ${allowed?'New skill':'Transfer blocked'}</div>
    <h1 tabindex="-1" class="${lesson?'lesson':''}">${escape(lesson || 'The planner keeps its rule.')}</h1>
    ${allowed ? '' : '<p class="warning">'+escape(reasons[reason] || reason || 'The challenge is incomplete.')+'</p>'}
    ${e ? `<p><b>${count(e.learned)} of ${count(e.all)}</b> recorded stops matched across six routes. Original planner · ${count(e.base)}. <button class="link" id="evidence">See evidence</button></p>` : ''}
    ${warning}
    ${results.length ? `<h3>${recorded()?'Compare recorded departures':hits+' of '+state.required+' blind matches'}</h3>
      <div class="scores">${results.map((r,i) => `
        <button data-check="${i}" class="${r.agree?'':'miss'}">${recorded()?'Step '+r.case.visited.length:route(r.case.route)} ${r.agree?'✓':'×'}
          <span>${label} ${r.choice || 'either'} · Rule ${r.prediction}</span></button>`).join('')}</div>
      <p id="match" class="small" role="status"></p>` : ''}
    ${allowed ? `<h3>Simulated drive time · Choose a route</h3>
      <div class="routePicks">${trials.map((t,i) =>
        `<button data-trip="${i}" class="${t.delta>0?'more':t.delta<0?'less':'same'}"><small>Route ${route(t.route)}</small><b>${delta(t.delta)}</b></button>`).join('')}</div>
      <p class="small" id="cost" role="status"></p>
      <button class="primary" id="approve"></button>
      <p class="small">One simulated shift with a fresh planner. Revoke the rule at any time.</p>` : ''}
    <button id="again" class="${allowed?'link':'primary'}">${recorded()?'Teach it yourself':'Start over'}</button>`
  $('again').onclick = () => update('teach')
  if ($('evidence')) $('evidence').onclick = guide
  for (const button of document.querySelectorAll('[data-check]')) {
    button.onclick = () => {
      resultView(+button.dataset.check)
      $('world').scrollIntoView({block:'nearest'})
    }
  }
  if (results.length) resultView(recorded() ? 1 : 0)
  else if (current) draw(current,'Transfer blocked · Original planner retained')
  if (!allowed) return
  for (const button of document.querySelectorAll('[data-trip]')) {
    button.onclick = () => trip(+button.dataset.trip)
  }
  // Open on the largest travel penalty so the reviewer sees the cost first.
  const largest = Math.max(...trials.map(t=>t.delta))
  trip(trials.findIndex(t=>t.delta===largest))
}

function render() {
  $('screen').dataset.mode = state.mode
  $('screen').dataset.stage = state.stage
  for (const mode of ['teach','archive']) $(mode).setAttribute('aria-pressed',String(mode===state.mode))
  $('world').classList.toggle('review',!asking())
  if (asking()) question()
  else review()
  $('panel').scrollTop = 0
  window.scrollTo(0,0)
}

$('origin').onclick = () => dialog('Departure from ' + current.visited.at(-1),table(current,fields))
$('guide').onclick = guide
$('restart').onclick = () => update(state?.mode ?? 'archive')
$('close').onclick = () => $('sheet').close()
for (const mode of ['teach','archive']) {
  $(mode).onclick = () => {
    if (state?.mode !== mode) update(mode)
  }
}
window.addEventListener('pagehide',e => { if (!e.persisted) scene.dispose() })
update(new URLSearchParams(location.search).get('mode') === 'teach' ? 'teach' : 'archive')
