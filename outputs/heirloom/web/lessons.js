import {rehearsalLink} from './contrast.js'

export function createLessons({request,icon,esc,number,signed}){
  let root,data,pending,index=0,example=0
  const button=(action,text,glyph='',style='',attrs='')=>
    `<button type="button" data-lesson="${action}" class="${style}" ${attrs}>${text}${glyph?icon(glyph,16):''}</button>`
  const primary=(action,text,glyph='arrow-right')=>button(action,text,glyph,'dream-action')
  const label=(glyph,text)=>`<div class="eyebrow">${icon(glyph,16)} ${text}</div>`
  const zone=z=>esc(z??'Unknown')
  const list=items=>`<ul class="lesson-list">${items.map(item=>`<li>${esc(item)}</li>`).join('')}</ul>`
  const counts=items=>`<div class="lesson-counts">${items.map(([name,value,style=''])=>
    `<div class="${style}">${name}<b>${esc(value)}</b></div>`).join('')}</div>`
  const clear=()=>button('clear','Choose another case','rotate-ccw')

  function reset(){
    if(data?.active&&!pending)request('lessons',{action:'clear',session:data.session,revision:data.revision}).catch(()=>{})
    root=data=pending=null
    index=example=0
  }

  function open(container){
    root=container
    root.onclick=act
    root.onchange=event=>{
      if(event.target.id==='lesson-page')return turn(Number(event.target.value)-1)
      if(event.target.id==='lesson-consent'){
        root.querySelectorAll('.lesson-pick').forEach(b=>b.disabled=!event.target.checked)
      }
    }
    if(!data&&!pending)return update()
    render()
  }

  function turn(page){
    if(!data||pending||!Number.isInteger(page)||page< -1||page>=data.pages)return render()
    return update({session:data.session,revision:data.revision,action:'page',page})
  }

  // Keep a pending transition through a view switch. Ignore replies after a reset.
  async function update(body,last=false,stay=false){
    const task=request('lessons',body)
    pending=task
    render()
    try{
      const next=await task
      if(task!==pending)return
      if(body?.action==='clear'&&!stay)index=(index+1)%next.cards.length
      if(body?.action==='page')index=last?next.cards.length-1:0
      data=next
      example=0
      pending=null
      render(body?'[data-lesson-heading]':null)
    }catch(error){
      if(task!==pending)return
      pending=null
      render()
      root.querySelector('[role=alert]').textContent=error.message
    }
  }

  function act(event){
    const target=event.target.closest('[data-lesson]')
    if(!target||pending)return
    const action=target.dataset.lesson
    if(action==='retry')return update()
    if(action==='gallery')return turn(-1)
    if(action==='bank')return turn(0)
    if(action==='next'||action==='previous'){
      if(data.page>=0&&action==='next'&&index===data.cards.length-1)return turn((data.page+1)%data.pages)
      if(data.page>=0&&action==='previous'&&index===0){
        return update({session:data.session,revision:data.revision,action:'page',page:(data.page+data.pages-1)%data.pages},true)
      }
      index=(index+(action==='next'?1:-1)+data.cards.length)%data.cards.length
      return render(`[data-lesson="${action}"]`)
    }
    if(action==='example'){
      example=Number(target.dataset.example)
      return render(`[data-example="${example}"]`)
    }
    const {session,revision,active,cards}=data
    if(action==='revise')return update({session,revision,action:'clear'},false,true)
    if(action==='packet'){
      const link=document.createElement('a')
      const file=new Blob([JSON.stringify(active.trial.packet,null,2)],{type:'application/json'})
      link.href=URL.createObjectURL(file)
      link.download='heirloom-lesson.json'
      link.click()
      setTimeout(()=>URL.revokeObjectURL(link.href),1000)
      return
    }
    const body={session,revision,action}
    if(action==='teach'){
      body.id=cards[index].id
      body.choice=target.dataset.choice
      if(target.classList.contains('lesson-pick')){
        if(!root.querySelector('#lesson-consent').checked)return
        body.consent=true
      }
      const cue=root.querySelector('#lesson-cue').value
      if(cue!==''&&body.choice!=='defer')body.cue=Number(cue)
    }
    if(action==='inherit'||action==='protect')body.approval=active.lesson.version
    update(body)
  }

  function decision(card){
    const {proposal:p,alternative:a}=card
    const row=(title,left,right)=>`<span>${title}</span><span>${esc(left)}</span><span>${esc(right)}</span>`
    const nav=(id,title)=>button(id,'','chevron-'+(id==='next'?'right':'left'),'',`aria-label="${title}"`)
    return `<div class="lesson-nav">
        ${label('route',data.page<0?`Example ${index+1} of ${data.cards.length}`:`Training case ${number(data.page*10+index+1)} of ${number(data.available)}`)}
        <div>${data.page<0?button('bank','All '+number(data.available)):""}${nav('previous','Previous case')}${nav('next','Next case')}</div>
      </div>
      <h2 data-lesson-heading tabindex="-1">Where should the planner go after ${esc(card.current)}?</h2>
      <p>${esc(card.station)} · ${esc(card.date)} · Step ${card.step} · Zone ${zone(card.zone)}</p>
      ${diagram(card)}
      <div class="lesson-stops">
        <span>Next stop</span><strong>Proposal</strong><strong>Alternative</strong>
        <span>From ${esc(card.current)}</span><b>${esc(p.code)}</b><b>${esc(a.code)}</b>
        ${row('Zone',p.zone??'Unknown',a.zone??'Unknown')}
        ${row('Est. travel',p.seconds+' s',a.seconds+' s')}
        ${row('Planned service',p.service+' s',a.service+' s')}
        ${row('Packages',p.packages,a.packages)}
      </div>
      <small>Amazon route data · The recorded sequence shows which stop came next. The reason is unknown.</small>
      ${data.page<0?'':'<div class="lesson-bank">'+button('gallery','Back to examples','rotate-ccw')+
        '<label>Page <input id="lesson-page" type="number" min="1" max="'+data.pages+'" value="'+(data.page+1)+'"> of '+number(data.pages)+'</label></div>'}`
  }

  function diagram({current,proposal:p,alternative:a}){
    const max=Math.max(Math.abs(p.east),Math.abs(a.east),Math.abs(p.north),Math.abs(a.north),1)
    const scale=44/max,x=c=>180+c.east*scale,y=c=>56-c.north*scale
    const point=(c,col,tx,anchor,side)=>`<path d="M180 56 L${x(c)} ${y(c)}" stroke="${col}" stroke-width="2.2"/>
      <path d="M${x(c)} ${y(c)} L${180+side*65} 56 H${180+side*82}" stroke="${col}" stroke-dasharray="3 3" fill="none" opacity=".65"/>
      <circle cx="${x(c)}" cy="${y(c)}" r="5" fill="${col}" stroke="white" stroke-width="1.5"/>
      <text x="${tx}" y="53" fill="${col}" text-anchor="${anchor}" font-size="18" font-weight="650">${esc(c.code)}</text>
      <text x="${tx}" y="70" text-anchor="${anchor}" font-size="12" fill="#40594e">${Math.round(Math.hypot(c.east,c.north))} m</text>`
    return `<svg class="lesson-plot" viewBox="0 0 360 112" role="img" aria-label="North up. Approximate straight-line distances from ${esc(current)} to ${esc(p.code)} and ${esc(a.code)} in meters.">
      <defs><pattern id="lesson-dots" width="12" height="12" patternUnits="userSpaceOnUse"><circle cx="1" cy="1" r="1" fill="#c1d3c6"/></pattern></defs>
      <rect width="360" height="112" fill="url(#lesson-dots)"/>
      <circle cx="180" cy="56" r="45" fill="none" stroke="#bdcfc2"/><circle cx="180" cy="56" r="24" fill="none" stroke="#bdcfc2"/>
      ${point(p,'#125a3c',84,'end',-1)}${point(a,'#9b4926',276,'start',1)}
      <circle cx="180" cy="56" r="4" fill="#19312b" stroke="white" stroke-width="1.5"/>
      <text x="15" y="18" font-size="10" fill="#415d51">↑ N</text>
      <text x="12" y="102" font-size="10" fill="#415d51">From ${esc(current)} · straight line</text></svg>`
  }

  function prompt(card){
    const pick=stop=>button('teach','Choose '+esc(stop.code),'','lesson-pick',`data-choice="${esc(stop.code)}" disabled`)
    return `${label('git-branch','Dream · Local replay')}
      <h2>What should the planner learn from this choice?</h2>
      <p>Try a recorded choice or teach your own. The Dream Engine looks for a rule that works on other training routes.</p>
      <label for="lesson-cue">Required condition</label>
      <select id="lesson-cue">
        <option value="">Automatic</option>
        ${card.clues.map((clue,i)=>`<option value="${i}">${esc(clue)}</option>`).join('')}
      </select>
      <div class="lesson-actions">
        ${button('teach','Use recorded choice','arrow-right','dream-action','data-choice="archive"')}
        ${button('teach','I don’t know','','','data-choice="defer"')}
      </div>
      <div class="lesson-vote">
        <label><input id="lesson-consent" type="checkbox">I agree to use my own choice in local memory for this lesson only. It stays separate from Amazon’s record.</label>
        <div class="lesson-actions">${pick(card.proposal)}${pick(card.alternative)}</div>
      </div>
      <div class="lesson-method">
        ${label('layers','Separate routes at every stage')}
        <div>${data.report.splits.map(s=>`<span>${esc(s.role)}<b>${number(s.routes)}</b></span>`).join('')}</div>
      </div>`
  }

  function correction(card,active){
    const {lesson,source,actual,choice}=active
    const stop=code=>`<b>${esc(code)}</b>`
    const outcome=source==='review'?`Your pick ${stop(choice)} · ${choice===actual?'Matches record':'Differs from record'}`:
      source==='archive'?'Lesson source · Amazon record':'You deferred'
    return `${label('history',`${esc(card.station)} · ${esc(card.date)} · Step ${card.step}`)}
      <h2 data-lesson-heading tabindex="-1">${lesson?esc(lesson.title):'After stop '+esc(card.current)}</h2>
      <div class="lesson-record">
        Proposal ${stop(card.proposal.code)} ${icon('arrow-right',15)} Recorded ${stop(actual)}
        <small>${outcome}</small>
      </div>
      ${lesson?`<h3>Scope</h3><p>${esc(lesson.scope)} A margin near zero means a close call.</p>
        <h3>Apply only when</h3>${list(lesson.conditions)}
        <small>Lesson ${esc(lesson.version)} · Local revision ${data.revision}</small>`:''}
      ${active.trial?`<div class="lesson-actions">${button('packet','Download lesson','download')}
        ${active.phase==='inherited'?button('revoke','Revoke lesson','rotate-ccw','lesson-revoke'):button('revise','Revisit case')+clear()}</div>`:''}`
  }

  function metric(name,m){
    return `<div class="lesson-metric"><b>${name}</b>
      <small>${number(m.support)} decisions on ${number(m.routes)} routes</small>
      ${counts([['Gains',number(m.gains),'gain'],['Losses',number(m.losses),'loss'],['Neutral',number(m.neutral)]])}</div>`
  }

  function validation({phase,lesson,protection}){
    if(phase==='protected'){
      const t=protection.totals
      return `${label('shield-check','Protected handover')}
        <h2>${protection.retained?'Lesson tested':'Inheritance refused'}</h2>
        <p>${esc(protection.reason)}</p>
        ${counts([['Decisions',number(t.decisions)],['Changed',number(t.changed)],['Net matches',signed(t.inherited-t.base)]])}
        <p>A fresh recipient matched ${number(t.inherited)} recorded choices. ${protection.retained?'The original policy stays available.':'It kept the original policy.'}</p>
        <div class="lesson-actions">${button('revise','Revisit case')}${clear()}</div>`
    }
    const outcomes={
      confirmed:['Proposal confirmed','The chosen stop agrees with the proposal. There’s no correction to test.'],
      outside:['Neither finalist matched','The recorded next stop fell outside this pair. No two-choice lesson can reproduce this example.'],
      deferred:['Question deferred','The recorded choice is now visible. No lesson was created.'],
      discarded:['Lesson discarded','The successor keeps its original policy.'],
      validated:[lesson?.screen?.outcome==='refuse'?'The apprentice would refuse':'Ready for a protected trial','Both options run locally. A trial alone cannot change the reference planner.'],
      blocked:['Transfer blocked','The successor keeps its original policy.']
    }
    const [title,detail]=outcomes[phase]
    return `${label('scan','Dream validation')}<h2>${title}</h2>
      ${lesson?`${metric('Discovery',lesson.discovery)}${metric('Validation',lesson.validation)}
        <small>Gains add a recorded match. Losses remove one. Neutral cases still miss.</small>
        ${lesson.reasons.length?list(lesson.reasons):`<small class="lesson-screen">Validation net ${signed(lesson.validation.gains-lesson.validation.losses)} · Required above ${(2*Math.sqrt(lesson.validation.gains+lesson.validation.losses)).toFixed(1)} and at least 40 routes.</small>`}`:''}
      ${lesson?.screen?`<div class="lesson-verdict ${lesson.screen.outcome==='refuse'?'regressed':''}"><b>Route uncertainty</b> · ${esc(lesson.screen.reason)}</div>`:''}
      <p>${detail}</p>
      <div class="lesson-actions">
        ${phase==='validated'?primary('protect','Run protected','shield-check')+button('inherit','Test without guard','layers'):''}
        ${['validated','blocked'].includes(phase)?button('revise','Revise')+button('discard','Discard lesson','x'):clear()}
      </div>`
  }

  function impact(t,routes){
    return `${counts([['Base matches',number(t.base)],['Inherited',number(t.inherited)],['Net matches',signed(t.inherited-t.base),t.inherited>=t.base?'gain':'loss']])}
      <small>${number(t.changed)} of ${number(t.decisions)} choices changed · ${number(t.gains)} gains · ${number(t.losses)} losses</small>
      <small>Routes · ${number(routes.wins)} improved · ${number(routes.ties)} tied · ${number(routes.losses)} declined</small>`
  }

  function replay(examples,version){
    const item=examples[example]
    if(!item)return ''
    const link=rehearsalLink(version,item.row)
    const names={gain:'Gain',loss:'Loss',other:'Other'}
    return `<div class="lesson-example">
      <div class="lesson-nav">
        <small>${esc(item.station)} · Step ${item.step} · From ${esc(item.current)}</small>
        <div class="dream-switch">${examples.map((sample,i)=>button('example',names[sample.kind],'','',
          `aria-pressed="${i===example}" data-example="${i}"`)).join('')}</div>
      </div>
      ${counts([['Base',item.base],['Inherited',item.alternative,item.alternative===item.actual?'gain':'loss'],['Recorded',item.actual]])}
      <p>Current choice <b id="lesson-selected">${esc(item.selected)}</b> · ${item.selected===item.actual?'Matches record':'Differs from record'}</p>
        ${link?`<a id="lesson-rehearsal" href="${link}" target="_blank" rel="noopener">${icon('git-branch',16)} Rehearse this case in 3D</a>`:''}
    </div>`
  }

  function trialView({phase,trial}){
    const {totals:t,by_route,examples,restored}=trial
    const revoked=phase==='revoked'
    return `${label('layers','Fresh successor · One lesson')}
      <h2>${revoked?(restored?'Original choices restored':'Restoration incomplete'):'What changed after inheritance?'}</h2>
      ${!revoked?`<p>New planner · ${number(t.decisions)} decisions · No teaching examples or answers supplied</p>`:''}
      ${impact(t,by_route)}
      ${!revoked?`<div class="lesson-verdict ${trial.status}">${trial.status==='regressed'?'Regression detected. Keep the original policy.':trial.status==='unchanged'?'No net change. Keep the original policy.':'More historical matches. Independent validation is still required.'}</div>`:''}
      ${revoked?`<p>${number(t.restored)} of ${number(t.decisions)} choices returned to baseline after revocation. The planner now matches ${number(t.revoked)} recorded stops.</p>`:''}
      ${replay(examples,trial.packet.version)}
      <small>Historical replay · Each decision starts from the recorded prefix. The comparison shows the effect of inheritance.</small>`
  }

  function archive(){
    const {report:{totals:t,by_route,version,rules,single_rules,probes,approved,validation:v},receipt}=data
    return `<details class="lesson-archive">
      <summary>${icon('database',17)} Frozen benchmark · ${number(rules)} rules ${icon('chevron-down',17)}</summary>
      <p>${probes} recorded corrections produced ${approved} passing proposals and ${rules} distinct rules. This separate replay excludes your choices.</p>
      <p>Validation gained ${number(v.gains-v.losses)} matches on training routes. The previously inspected regression set gave a different result. Wave 4 stays active.</p>
      ${impact(t,by_route)}
      <table><caption>Each rule tested alone</caption><thead><tr><th>Version</th><th>Gains</th><th>Losses</th><th>Net</th></tr></thead><tbody>
        ${single_rules.map(r=>`<tr><td><code>${esc(r.version.slice(0,8))}</code></td><td>${r.gains}</td><td>${r.losses}</td><td>${signed(r.gains-r.losses)}</td></tr>`).join('')}
      </tbody></table>
      <p>After revocation, ${number(t.restored)} choices matched the baseline and ${number(t.revoked)} matched the record.</p>
      <p>Offline Future AGI Agent Learning Kit ${esc(receipt.agent_learning_kit)} · ${esc(receipt.evaluator)} · ${number(receipt.comparisons)} comparisons · Version ${esc(version)}</p>
    </details>`
  }

  function render(focus){
    if(!data){
      root.innerHTML=pending?'<p role="status">Preparing the training cases…</p>':
        `<p role="alert"></p>${button('retry','Try again')}`
      return
    }
    const {active,cards}=data
    const card=active?cards.find(c=>c.id===active.id):cards[index]
    const step=active?.trial||active?.protection?2:active?.lesson?1:0
    const steps=['Correct','Validate','Transfer'].map((name,i)=>
      `<li ${i===step?'aria-current="step"':i<step?'class="complete"':''}><span>${i<step?icon('check',14):i+1}</span>${name}</li>`).join('')
    root.innerHTML=`<div class="lesson-head"><h2>Teach a successor</h2>
        <ol class="lesson-steps" aria-label="Lesson progress">${steps}</ol></div>
      <div class="lesson-spread">
        <section>${active?correction(card,active):decision(card)}</section>
        <section>${!active?prompt(card):active.trial?trialView(active):validation(active)}</section>
      </div>
      <div role="status">${pending?'Checking the lesson against recorded routes…':''}</div>
      <div role="alert"></div>
      ${archive()}`
    if(pending)root.querySelectorAll('button,select,input').forEach(el=>el.disabled=true)
    if(focus&&root.isConnected&&!root.closest('[hidden]')){
      const next=root.querySelector(focus)
      next?.focus({preventScroll:true})
      if(focus==='[data-lesson-heading]')root.querySelector('.lesson-head').scrollIntoView({block:'nearest'})
    }
  }

  return {open,reset}
}
