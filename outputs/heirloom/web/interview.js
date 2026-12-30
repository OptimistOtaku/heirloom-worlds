import {createInterviewScene} from './interview-scene.js'

const $=id=>document.getElementById(id)
const icon=name=>'<svg aria-hidden="true"><use href="/assets/icons.svg#'+name+'"/></svg>'
const scene=createInterviewScene($('city'), choose)
const letters=['A','B']
const fmt=n=>String(n).padStart(4,'0')
const duration=n=>n<60?n+'s':Math.floor(n/60)+'m '+Math.round(n*10%600)/10+'s'
const $all=q=>document.querySelectorAll(q)
let state, busy=false, current, requestNote
const choosing=()=>state && ['teach','exam'].includes(state.stage)
const button=(id,label,cls='')=>'<button id="'+id+'" class="'+cls+'">'+label+'</button>'
const heading=(topic,title,body)=>'<div class="eyebrow">'+topic+'</div><h1 tabindex="-1">'+title+'</h1><p>'+body+'</p>'
const watch=(id,fn)=>{if($(id))$(id).onclick=fn}
function popup(title,body){
  $('detail').innerHTML='<h2 id="dialogTitle">'+title+'</h2>'+body
  $('sheet').showModal()
  $('sheet').scrollTop=0
}
function problem(error){
  $('loading').hidden=true
  popup('Interview paused','<p id="problem"></p>'+button('again','Start over','primary'))
  $('problem').textContent=error.message
  watch('again',()=>location.reload())
}
async function call(action,fields={}){
  const data=action?{method:'POST',headers:{'Content-Type':'application/json'},
    body:JSON.stringify({action,session:state.session,revision:state.revision,...fields})}:{}
  const res=await fetch('/api/interview',data)
  const result=await res.json()
  if(!res.ok)throw Error(result.error||'The interview could not continue.')
  return result
}
async function update(action,fields){
  if(busy)return
  busy=true
  $('sheet').close()
  $('panel').inert=true
  $('scene').inert=true
  const waiting=setTimeout(()=>{
    $('loading').textContent='Choosing the next comparison…'
    $('loading').hidden=false
  },350)
  try{
    if(action==='restart'){
      await call('discard')
      requestNote=null
      action=null
    }
    state=await call(action,fields)
    render()
  }catch(error){problem(error)}
  finally{
    clearTimeout(waiting)
    busy=false
    $('panel').inert=false
    $('scene').inert=!choosing()
    $('loading').hidden=true
  }
}

function choose(side){
  if(choosing()&&!busy)update('answer',{side})
}
function draw(c,caption){
  current=c
  scene.show(c)
  for(const pin of $all('[data-pin]')){
    const stop=c.options[letters.indexOf(pin.dataset.pin)]
    pin.textContent=choosing()?pin.dataset.pin:stop
    pin.style.fontSize=choosing()?'21px':'16px'
  }
  $('origin').innerHTML=icon('route')+c.station+' · '+fmt(c.route)+'<small>From '+c.visited.at(-1)+'</small>'
  $('mapNote').textContent=caption
}
function facts(c){
  const fields=[['Est. drive','travel',duration],['Parcels','packages'],['Planned service','service',duration],
    ['Same zone','same',v=>v===null?'Unknown':v?'Yes':'No'],['Next drive¹','onward',duration],
    ['Stops within 90s','neighbors'],['Straight line','distance',v=>v+' m'],['Heading²','heading',v=>v.toFixed(2)]]
  const columns='<tr><th>Stop</th>'+
    letters.map((l,i)=>'<th scope="col" data-letter="'+l+'"><span class="letter">'+l+'</span>'+c.options[i]+'</th>').join('')+
    '</tr>'
  return '<div class="facts12">'+[fields.slice(0,4),fields.slice(4)].map(group=>
    '<table aria-label="Compare two possible stops"><thead>'+columns+'</thead><tbody>'+
    group.map(([label,k,fn=String])=>'<tr><th scope="row">'+label+'</th>'+
      c.facts.map(f=>'<td data-fact="'+k+'">'+fn(f[k])+'</td>').join('')+'</tr>').join('')+'</tbody></table>').join('')+'</div>'
}
function question(){
  const c=state.case, exam=state.stage==='exam'
  const title=exam?'Would you do the same here?':'Where would you go next?'
  const body=exam?'The apprentice locked in its prediction. Choose independently on three new routes.':
    state.taught?'Your last choices narrowed the possibilities. This pair separates the remaining ideas.':
      'Teach the apprentice by choosing a stop. It will look for the rule behind your decisions.'
  const count=exam?state.tested:state.possible, max=exam?state.required:state.total
  const meter='<div class="meter">'+Array.from({length:max},(_,i)=>'<i class="'+(i<count?'on':'')+'"></i>').join('')+
    '<b>'+(exam?count+' of '+max+' checked':count+' possible rules')+'</b></div>'
  $('screen').innerHTML=heading(exam?'Blind challenge · '+(state.tested+1)+' of 3':'The Succession Test · Choice '+(state.taught+state.skipped+1),title,body)+
    meter+facts(c)+'<div class="pair">'+letters.map((l,i)=>'<button id="pick'+l+'" data-letter="'+l+'">'+
    '<span class="letter">'+l+'</span>Choose '+c.options[i]+'</button>').join('')+'</div>'+
    '<div class="actions12">'+button('either',exam?'Either works':'Either works · Skip')+button('missing','I need more information')+'</div>'
  for(const l of letters){
    const b=$('pick'+l)
    b.onclick=()=>choose(l)
    b.onpointerenter=b.onfocus=()=>scene.focus(l)
    b.onpointerleave=b.onblur=()=>scene.focus(null)
  }
  watch('either',()=>choose('either'))
  watch('missing',missing)
  draw(c,'Tap a pin to choose  ·  Streets are illustrative')
}
function missing(){
  const note=state.language?'Ask locally sends this note only to the local interview service. Llama 3.2 1B may suggest a follow-up.':
    'A standard question is available. The local language model is off.'
  popup('What would you need to know?',
    '<p>Leave out names, addresses and private details. Your note cannot become a rule.</p>'+
    '<label for="note">Missing fact</label><textarea id="note" rows="3" maxlength="280" placeholder="What would change this decision?"></textarea>'+
    '<p class="small">'+note+' Free text stays out of the lesson.</p>'+
    button('askLocal',state.language?'Ask locally':'Show standard question','primary')+
    '<div class="actions12">'+button('backToCase','Back to both stops')+button('block','Block handover')+'</div>')
  watch('backToCase',()=>$('sheet').close())
  watch('block',()=>block())
  watch('askLocal',async()=>{
    const note=$('note').value.trim()
    if(!note)return $('note').focus()
    const btn=$('askLocal')
    btn.disabled=true
    btn.textContent='Choosing a follow-up…'
    try{
      const reply=state.language?await call('ask',{note,consent:true}):{source:'fallback',intent:'fact'}
      if(!btn.isConnected||!$('sheet').open)return
      $('note').value=note
      $('note').readOnly=true
      const pair=current.options.join(' and ')
      const labels={fact:'What fact is missing?',source:'Where could you check it?',exception:'When would it matter?'}
      const prompts={fact:'What information, if any, would help you choose between '+pair+'?',
        source:'Where could you check that before choosing between '+pair+'?',
        exception:'When, if ever, would that change your choice between '+pair+'?'}
      const box=document.createElement('div')
      box.className='box'
      box.innerHTML='<div class="eyebrow">'+(reply.source==='fallback'?'Standard follow-up':'Suggested by Llama 3.2 1B')+'</div>'+
        '<select id="intent" aria-label="Change follow-up question">'+Object.keys(labels).map(k=>'<option value="'+k+'">'+labels[k]+'</option>').join('')+'</select>'+
        '<label id="prompt" for="context"></label><textarea id="context" rows="2" maxlength="280"></textarea>'
      btn.replaceWith(box)
      $('intent').value=reply.intent
      $('prompt').textContent=reply.question||prompts[reply.intent]
      $('intent').onchange=()=>{$('context').value='';$('prompt').textContent=prompts[$('intent').value]}
      $('block').textContent='Hold for review'
      $('context').focus()
      $('block').scrollIntoView({block:'nearest'})
    }catch(error){problem(error)}
  })
}
function block(){
  requestNote={fact:$('note').value.trim(),prompt:$('prompt')?.textContent,context:$('context')?.value.trim()}
  update('missing')
}
function outcome(){
  const good=state.stage==='review'
  const votes=state.results||[]
  const hits=votes.filter(r=>r.agree).length
  const problems={
    coverage:'This preference could not change the planner’s mind on all three challenge routes. We need stronger evidence.',
    unclear:'Several rules still fit. The apprentice needs a clearer comparison.',
    missing:'A fact is missing. The apprentice will wait for a verified source before treating it as evidence.',
    conflict:'No rule explains every choice. Keep the original planner.',
    disagreement:'The lesson missed at least one challenge. The original planner keeps control.'
  }
  $('screen').innerHTML=heading('Succession Test · '+(good?'Human review':'Paused'),good?'The lesson held up.':'Handover blocked.',
    good?'The apprentice matched all three choices. Check the cost before giving a fresh planner this lesson.':problems[state.reason])+
    (state.lesson?'<div class="box"><span class="eyebrow">Inferred from '+state.taught+' choices</span><strong>'+state.lesson+'</strong></div>':'')+
    (votes.length?'<h3>'+hits+' of 3 matches · Select a challenge</h3><div class="scores">'+votes.map((r,i)=>
      '<button data-check="'+i+'" class="'+(r.agree?'':'miss')+'">'+fmt(r.case.route)+' · '+(r.agree?'✓':'×')+
      '<span>You '+(r.choice||'–')+' · AI '+r.prediction+'</span></button>').join('')+'</div><p class="small" id="match"></p>':'')+
    (good?'<h3>Dream Engine · Estimated travel</h3><p class="small">Six other shifts, both agents starting at the depot. Select one to try.</p>'+
    '<div class="routePicks">'+state.trials.map((r,i)=>'<button data-trip="'+i+'" class="'+(r.delta<0?'less':r.delta>0?'more':'same')+'"><small>Route '+fmt(r.route)+
    '</small><b>'+(r.delta===0?'No change':(r.delta<0?'−':'+')+duration(Math.abs(r.delta)))+'</b></button>').join('')+
    '</div><p id="cost" class="small"></p>'+button('approve','Approve trial','primary')+
    '<p class="small">One simulated shift. Only the inferred rule transfers. You can revoke it at any time.</p>':
    '<div id="blocked"></div>'+button('again','Start a new interview','primary'))
  if(votes.length){
    const see=i=>{
      const r=votes[i]
      draw(r.case,'Original '+r.base+'  ·  Successor '+r.prediction+'  ·  You '+(r.choice||'chose either'))
      $('match').textContent='From '+r.case.visited.at(-1)+', the lesson switches '+r.base+' to '+r.prediction+'. You '+(r.choice?'picked '+r.choice+'.':'accepted either stop.')
      for(const b of $all('[data-check]'))b.setAttribute('aria-pressed',String(+b.dataset.check===i))
    }
    for(const b of $all('[data-check]'))b.onclick=()=>{see(+b.dataset.check);$('world').scrollIntoView({block:'nearest'})}
    see(Math.max(0,votes.findIndex(r=>!r.agree)))
  }else{
    draw(current,'Original planner retained  ·  No transfer')
  }
  if(!good){
    if(requestNote?.fact){
      const box=$('blocked')
      box.className='box'
      for(const line of ['Unverified · This page only',requestNote.fact,requestNote.prompt,requestNote.context]){
        if(!line)continue
        const p=document.createElement('p')
        p.textContent=line
        box.append(p)
      }
    }
    watch('again',()=>update('restart'))
    return
  }
  function trial(i){
    const t=state.trials[i]
    $('cost').textContent='Original '+duration(t.before)+' · Successor '+duration(t.after)+' · '+t.switches+' switches'
    for(const b of $all('[data-trip]'))b.setAttribute('aria-pressed',String(+b.dataset.trip===i))
    $('approve').innerHTML='Approve trial on '+fmt(t.route)+icon('arrow-right')
    watch('approve',()=>{
      try{
        sessionStorage.setItem('heirloom.handoff',JSON.stringify({session:state.session,revision:state.revision,
          action:'approve',route:t.route,consent:true}))
        location.replace('/live.html#succession')
      }catch{problem(Error('This browser blocked the temporary handover. Allow session storage to open a trial.'))}
    })
  }
  for(const b of $all('[data-trip]'))b.onclick=()=>trial(+b.dataset.trip)
  // Lead with the largest travel penalty, even when another route looks attractive.
  trial(state.trials.findIndex(t=>t.delta===Math.max(...state.trials.map(r=>r.delta))))
}
function render(){
  const step=state.stage==='teach'?0:state.stage==='exam'?1:2
  Array.from($('steps').children).forEach((el,i)=>{
    el.classList.toggle('past',i<step)
    if(i===step)el.setAttribute('aria-current','step')
    else el.removeAttribute('aria-current')
  })
  $('world').classList.toggle('review',!choosing())
  $('screen').dataset.stage=state.stage
  if(choosing())question()
  else outcome()
  $('panel').scrollTop=0
  window.scrollTo(0,0)
  $('screen').querySelector('h1').focus({preventScroll:true})
}
function guide(){
  popup('The Succession Test',
    '<p>Act as the dispatch lead. Pick the stop you would serve first. You can also say either works or hold the handover for a missing fact.</p>'+
    '<h3>What the AI does</h3><p>A 144-tree LightGBM planner ranks stops on real Amazon manifests. The apprentice compares 12 possible rules. It asks for a choice that divides them. Only strict matches survive. A tied rule cannot explain a strict answer.</p>'+
    '<p><a href="/discover.html">Discover a new rule</a> to combine observations and learn trade-offs from your decisions or recorded departures.</p>'+
    '<p>After at most ten teaching questions it needs one rule. Three other stations test that rule against the planner’s strongest objections. One disagreement or an unresolved fact blocks the transfer.</p>'+
    '<h3>Reading the map</h3><p>Streets illustrate the choice. Drive times use the travel matrix. Straight-line distances use anonymized coordinates. Zone data can be missing.</p>'+
    '<p>¹ Shortest drive from that stop to another unvisited stop. ² Alignment with the last move ranges from −1 (reverse) to 1 (forward). Zero also means no previous direction.</p>'+
    '<h3>What carries over</h3><p>Only your approved rule changes the order of the two finalists. Conditional rules use the shorter drive to break a known tie. Missing priority data or a final tie keeps the base choice.</p>'+
    '<p>Future AGI checked paths, switches, stops and estimates offline for the six rehearsal routes. Results describe simulations on previously inspected routes. They cannot explain a driver’s intent or prove a saving.</p>'+
    '<p>The interview stays local. Restart clears the session. Idle sessions expire after 30 minutes. Never enter personal or confidential details.</p>'+
    '<p class="small">Adapted for noncommercial research from the <a href="https://registry.opendata.aws/amazon-last-mile-challenges/">2021 Amazon Last Mile Routing Research Challenge Dataset</a>. © Amazon.com, Inc. or its affiliates. All Rights Reserved. <a href="https://creativecommons.org/licenses/by-nc/4.0/">CC BY-NC 4.0</a>.</p>')
}
watch('guide',guide)
watch('restart',()=>update('restart'))
watch('close',()=>$('sheet').close())
$('sheet').addEventListener('close',()=>{if(!$('sheet').open)$('detail').replaceChildren()})
window.addEventListener('pagehide',e=>{if(!e.persisted)scene.dispose()})
update()
