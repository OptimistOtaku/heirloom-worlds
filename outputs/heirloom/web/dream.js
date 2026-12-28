import {createReview} from './review.js'
import {createSearch} from './search.js'
import {createLessons} from './lessons.js'
import {createArena} from './arena.js'

const percentage=rate=>(100*rate).toFixed(2)+'%'
const selected=active=>`aria-pressed="${active}"`

export function createDream(root,{request,icon,number,pct,signed,escapeText:esc,short}){
  let data,loading,working=false,page='atlas',group='patterns',index=0,caseIndex=0
  const flags=new Map()
  const trigger=document.querySelector('nav [data-act="dream"]')
  const main=root.parentElement
  const control=(act,text,glyph='',style='',attrs='')=>
    `<button type="button" class="${style}" data-dream="${act}" ${attrs}>${glyph?icon(glyph,17):''}${text}</button>`
  const review=createReview({control,esc,icon})
  const search=createSearch({request,icon,esc,number,pct,signed})
  const lessons=createLessons({request,icon,esc,number,signed})
  const arena=createArena({request,icon,esc,number,signed})
  const sections=['search','lessons','arena']
  const tab=(id,text,glyph)=>control(id,text,glyph,'',selected(page===id))
  const download=(file,text)=>`<a href="/api/dream/${file}" download="heirloom-${file}.json">${icon('download',15)}${text}</a>`

  function open(){
    const hash=location.hash.slice(1)
    const next=hash==='trials'?'arena':sections.includes(hash)?hash:sections.includes(page)?'atlas':page
    if(!sections.includes(next)&&hash!=='dream')history.replaceState(null,'','#dream')
    const changed=next!==page
    page=next
    main.classList.add('dream-open')
    trigger.setAttribute('aria-current','step')
    main.querySelector('#steps [aria-current]')?.removeAttribute('aria-current')
    root.hidden=false
    root.focus({preventScroll:true})
    if(innerWidth<=900)window.scrollTo(0,0)
    if(data){
      if(changed||page==='arena')render()
      return
    }
    if(loading)return loading
    root.innerHTML='<p role="status">Checking the failure atlas and preparing a fresh planner…</p>'
    const pending=request('dream').then(result=>{
      if(loading!==pending)return
      data=result
      render()
    }).catch(error=>{
      if(loading===pending)root.innerHTML=`<p role="alert">${esc(error.message)}</p>${control('retry','Try again','rotate-ccw')}`
    }).finally(()=>{if(loading===pending)loading=null})
    loading=pending
    return pending
  }
  function close(){
    if(['dream','trials',...sections].includes(location.hash.slice(1)))history.replaceState(null,'',location.pathname+location.search)
    main.classList.remove('dream-open')
    trigger.removeAttribute('aria-current')
    root.hidden=true
  }
  function reset(){
    data=loading=null
    working=false
    root.removeAttribute('aria-busy')
    page='atlas'
    group='patterns'
    index=caseIndex=0
    flags.clear()
    review.reset()
    search.reset()
    lessons.reset()
    arena.reset()
    root.replaceChildren()
  }
  function render(focus){
    root.innerHTML=`<div class="dream-wrap">
      <div class="dream-top">
        <h2>${icon('sparkles',25)} Dream Engine</h2>
        <div class="dream-tabs" aria-label="Dream Engine views">
          ${tab('atlas','Failure atlas','git-branch')}${tab('blind','Blind review','git-fork')}${tab('skills','Skill transfer','layers')}
          ${tab('search','Adaptive search','scan')}
          ${tab('lessons','Teach','sparkles')}
          ${tab('arena','Arena','shield-check')}
        </div>
      </div>
      ${page==='arena'?'<div id="arena-work"></div>':page==='lessons'?'<div id="lesson-work"></div>':page==='search'?'<div id="search-work"></div>':page==='atlas'?atlasView():page==='blind'?review.view(data):skillsView()}
      <div id="dream-status" role="status"></div>
    </div>`
    if(page==='search')search.open(root.querySelector('#search-work'))
    if(page==='lessons')lessons.open(root.querySelector('#lesson-work'))
    if(page==='arena')arena.open(root.querySelector('#arena-work'))
    if(focus)root.querySelector(`[data-dream="${focus}"]`)?.focus({preventScroll:true})
  }

  // Both bands share the same denominator. The gap separates outcomes visually.
  function flow({misses,misranked}){
    const split=100*misranked/misses
    const ranked=`M0 26H24C115 26 119 0 217 0H240V${split}H217C119 ${split} 115 ${split+26} 24 ${split+26}H0Z`
    const missing=`M0 ${split+26}H24C115 ${split+26} 119 ${split+52} 217 ${split+52}H240V152H217C119 152 115 126 24 126H0Z`
    return `<svg class="dream-flow" viewBox="0 0 240 152" preserveAspectRatio="none" aria-hidden="true">
      <defs>
        <linearGradient id="miss-fade">
          <stop stop-color="#103e31" stop-opacity=".65"/>
          <stop offset=".95" stop-color="#103e31" stop-opacity=".12"/>
        </linearGradient>
      </defs>
      <path fill="#addfb6" d="${ranked}"/>
      <path fill="#ffc078" d="${missing}"/>
      <path fill="url(#miss-fade)" d="${ranked} ${missing}"/>
      <path stroke="#103e31" stroke-width="2" d="M5 26V126M10 26V126M15 26V126M20 26V126"/>
    </svg>`
  }
  function atlasView(){
    const {totals:t,categories,patterns,caveat,routes_below_wave1:below}=data.atlas
    const summary=(title,n)=>`<div><b>${number(n)}</b> ${title}<small>${pct(n,t.misses)} of misses</small></div>`
    return `<div class="dream-hero">
      <div><div class="eyebrow">Inherited skill · Amazon evaluation</div>
        <strong>${number(t.misses)}</strong> <span>misses</span>
        <p>${percentage(t.rate)} of ${number(t.decisions)} predictions · ${number(t.routes)} routes</p>
      </div>
      ${flow(t)}
      <div class="dream-split">${summary('ranked too low',t.misranked)}${summary('outside shortlist',t.missing)}</div>
    </div>
    <div class="dream-grid">
      <div>
        <div class="dream-switch">
          ${control('patterns','Risk patterns','','',selected(group==='patterns'))}
          ${control('categories','All misses','','',selected(group==='categories'))}
        </div>
        <p>${group==='patterns'?'Miss rate on confirmation routes. Patterns can overlap.':'Share of all misses. Each missed stop counts once.'}</p>
        <div class="dream-list">${(group==='patterns'?patterns:categories).map((row,i)=>{
          const rate=group==='patterns'?row.confirmation.rate:row.count/t.misses
          const count=group==='patterns'?row.confirmation.misses:row.count
          const type=row.kind==='missing'?'missing':''
          return control('row-'+i,`<span>${esc(row.title)}${flags.has(row.id)?icon('notebook-text',14):''}</span>
            <b>${percentage(rate)}</b><span class="dream-bar ${type}"><i style="width:${100*rate}%"></i></span>
            <small>${number(count)} misses</small>`,'','dream-row',selected(i===index))
        }).join('')}</div>
      </div>
      <div id="dream-detail">${detail()}</div>
    </div>
    <p class="dream-caption">Discovery and confirmation use separate groups of routes. ${esc(caveat)}</p>
    <details><summary>How the patterns were selected</summary>
      <p>${esc(data.atlas.method.split)} ${esc(data.atlas.method.screen)} ${esc(data.atlas.method.ranking)} ${esc(data.atlas.method.examples)}</p>
      <p>On the ${number(below.routes)} routes where the inherited skill lost to the original zone rule, it missed ${number(below.misses)} of ${number(below.decisions)} decisions. The shortlist omitted ${number(below.missing)} of those recorded stops.</p>
    </details>`
  }
  function impact(row){
    const {base,chosen,inherited,decisions,gains,losses,case_id}=data.session.impact[row.id]
    const label=group==='patterns'?'Matches across both route groups':'Recovered misses in this category'
    const count=(name,n)=>`<div><small>${name}</small><b>${number(n)}</b></div>`
    return `<div class="dream-effect">
      <div class="eyebrow">${label}</div>
      <div class="dream-stats">${count('Original',base)}${count('Current',chosen)}${count('Both skills',inherited)}</div>
      <small>${group==='patterns'?`Both skills gain ${number(gains)} matches and lose ${number(losses)} across ${number(decisions)} decisions.`:`Both skills recover ${number(inherited)} of ${number(decisions)} original misses.`}</small>
      ${control('try',case_id==null?'Try skill transfer':'Replay another case in this group','arrow-right','dream-action')}
    </div>`
  }
  function detail(){
    const atlas=data.atlas,row=atlas[group][index],e=row.example
    const stat=(label,t)=>`<div><small>${label}</small><b>${percentage(t.rate)}</b><small>${number(t.misses)} / ${number(t.decisions)}</small></div>`
    const stop=(label,code,zone)=>`<div><small>${label}</small><b>${esc(code)}</b><small>Zone ${esc(zone||'unknown')}</small></div>`
    const flag=flags.get(row.id)
    return `<div class="eyebrow">Recorded miss · ${esc(e.station)} · Step ${e.step} of ${e.total}</div>
      <h2>${esc(row.title)}</h2>
      ${row.condition?`<p>${esc(row.condition)}</p>
      <div class="dream-stats">${stat('Discovery',row.discovery)}${stat('Confirmation',row.confirmation)}${stat('All confirmation',atlas.confirmation)}</div>`
        :`<p>${number(row.count)} misses · ${pct(row.count,atlas.totals.misses)} of all misses</p>`}
      <div class="dream-stops">
        ${stop('From',e.current,e.current_zone)}${icon('git-branch',19)}
        ${stop('Predicted',e.predicted,e.predicted_zone)}${stop('Recorded',e.actual,e.actual_zone)}
      </div>
      <small>Route ${esc(short(e.route))} · Recorded stop ${e.rank?'ranked #'+e.rank:'was outside the shortlist'}. ${esc(e.evidence||'')}</small>
      ${impact(row)}
      <div class="dream-review">
        <div class="eyebrow">${icon('messages-square',15)} Question for an expert</div>
        <p>${esc(row.question)}</p>
        <div>${control('review','Flag for review','notebook-text','',selected(flag==='review'))}
          ${control('defer','I don’t know','circle-help','',selected(flag==='defer'))}</div>
        <small role="status">${flag==='review'?'Flagged for review. ':flag==='defer'?'Deferred. ':''}Session only. Flags do not train the model.</small>
      </div>`
  }

  function skillsView(){
    const {study,session,skills,receipt}=data
    const t=study.totals
    const active=session.active
    const gains=skills.reduce((n,s)=>n+(active.includes(s.id)?study.by_skill[s.id].gains:0),0)
    const losses=skills.reduce((n,s)=>n+(active.includes(s.id)?study.by_skill[s.id].losses:0),0)
    return `<div class="dream-hero dream-score">
      <div><div class="eyebrow">Successor · ${active.length} of ${skills.length} skills active</div>
        <strong id="dream-matches">${number(session.matches)}</strong> <span>matches</span>
        <p>${pct(session.matches,t.decisions)} of ${number(t.decisions)} decisions · ${number(study.routes)} routes</p>
      </div>
      <div class="dream-delta">
        <div>Gained<b>+${number(gains)}</b></div>
        <div>Lost<b>−${number(losses)}</b></div>
        <div>Net matches<b>${signed(session.matches-t.base)}</b></div>
      </div>
    </div>
    <p>Each skill can swap the two highest-ranked stops. Evaluation totals were precomputed against the original skill (${number(t.base)} matches).</p>
    <div class="dream-verified" role="status">${icon('shield-check',18)}
      <span>${number(session.changed)} choices differ from the original. ${session.restored?`Last revocation restored ${number(session.restored)} original choices. `:''}${number(session.checks)} local replay checks.</span>
    </div>
    <div class="dream-grid">
      <div>
        <div class="dream-heading"><h2>Pass on a skill</h2>
          ${active.length===skills.length?control('revoke-all','Revoke all','rotate-ccw','dream-action'):control('inherit-all','Inherit all','layers','dream-action')}
        </div>
        ${skills.map(skill=>{
          const on=active.includes(skill.id),counts=study.by_skill[skill.id]
          return `<div class="dream-skill ${on?'enabled':''}">
            <div class="dream-heading"><b>${esc(skill.title)}</b>
              ${control((on?'revoke-':'inherit-')+skill.id,on?'Revoke':'Inherit',on?'rotate-ccw':'plus','dream-action',`aria-label="${on?'Revoke':'Inherit'} ${esc(skill.title)}"`)}
            </div>
            <p>${esc(skill.description)}</p>
            <small>${number(skill.support)} training examples · ${number(counts.decisions)} eligible decisions</small>
            <div class="dream-impact"><b>+${number(counts.gains)} gained</b><b>−${number(counts.losses)} lost</b>
              ${control('replay-'+skill.id,'Replay','play','',selected(session.cases[caseIndex].skill===skill.id))}</div>
          </div>`
        }).join('')}
        <div class="dream-links">${download('skill','Both skills · JSON')}${receipt?download('receipt','Evaluation receipt'):''}</div>
        ${receipt?`<small>Future AGI · ${number(receipt.comparisons)} offline comparisons across original, inherited and revoked predictions.</small>`:''}
      </div>
      <div id="dream-detail">${replay()}</div>
    </div>
    <details><summary>Transfer history · ${session.history.length} entries</summary>
      ${session.history.map(h=>`<p>#${h.revision} · ${esc(h.action)} ${esc(h.skill)} · ${number(h.matches)} matches</p>`).join('')}
    </details>
    <p class="dream-caption">This retrospective comparison uses the same evaluation routes as the atlas. Matching more recorded stops gives no evidence of faster deliveries or driver intent.</p>`
  }
  function replay(){
    const {cases,checks,active}=data.session
    const c=cases[caseIndex],on=active.includes(c.skill)
    const title=data.skills.find(s=>s.id===c.skill).title
    const subset=cases.filter(x=>x.skill===c.skill && x.gain===c.gain)
    const position=subset.indexOf(c)
    const stop=(label,code)=>`<div><small>${label}</small><b>${esc(code)}</b></div>`
    return `<div class="eyebrow">${icon('activity',16)} Live replay · ${number(checks)} decisions checked</div>
      <h2>${esc(title)}</h2>
      <div class="dream-heading dream-controls">
        <div class="dream-switch">
          ${control('gain','Gain','','',selected(c.gain))}${control('loss','Loss','','',selected(!c.gain))}
        </div>
        ${control((on?'revoke-':'inherit-')+c.skill+'-case',on?'Revoke skill':'Inherit skill',on?'rotate-ccw':'plus','dream-action')}
      </div>
      <p>${esc(c.station)} · ${esc(c.date)} · Step ${c.step} from <b>${esc(c.current)}</b> · Zone ${esc(c.zone)}</p>
      <div class="dream-stops">${stop('Original',c.base)}${icon('arrow-right',17)}${stop('Successor',c.chosen)}${stop('Recorded',c.actual)}</div>
      <p role="status">${on?'Skill active':'Skill inactive'} · Successor ${c.chosen===c.actual?'matches':'misses'} the recorded stop. ${on?'Revoking restores':'Inheriting selects'} <b>${esc(on?c.base:c.alternate)}</b>.</p>
      <table><thead><tr><th>Route evidence</th><th>${esc(c.base)} · original</th><th>${esc(c.alternate)} · alternate</th></tr></thead>
      <tbody>${c.evidence.map(row=>`<tr><td>${esc(row.label)}</td><td>${esc(row.base)}</td><td>${esc(row.alternate)}</td></tr>`).join('')}</tbody></table>
      <div class="dream-heading">
        ${control('previous','Previous','arrow-left')}<small>${position+1} / ${subset.length}</small>${control('next','Next','arrow-right')}
      </div>`
  }

  async function change(action,skill,suffix){
    const current=data,{session,version}=current
    working=true
    root.setAttribute('aria-busy','true')
    root.querySelectorAll('button').forEach(b=>b.disabled=true)
    const status=root.querySelector('#dream-status')
    status.textContent='Replaying local decisions…'
    try{
      const next=await request('dream',{id:session.id,revision:session.revision,version,action,skill})
      if(current!==data)return
      data.session=next
      const shown=next.cases[caseIndex]
      if(skill!=='all'&&shown.skill!==skill){
        caseIndex=next.cases.findIndex(c=>c.skill===skill&&c.gain===shown.gain)
      }
      render((action==='inherit'?'revoke-':'inherit-')+skill+suffix)
      root.querySelector('#dream-status').textContent=`Revision ${next.revision} · ${number(next.matches)} matches · ${number(next.checks)} live checks`
    }catch(error){
      if(current!==data)return
      status.textContent=error.message
      root.querySelectorAll('button').forEach(b=>b.disabled=false)
    }finally{
      if(current===data){
        working=false
        root.removeAttribute('aria-busy')
      }
    }
  }
  root.addEventListener('click',event=>{
    const action=event.target.closest('[data-dream]')?.dataset.dream
    if(!action||working)return
    if(action==='retry')return open()
    const [verb,key,target]=action.split('-')
    if(verb==='inherit'||verb==='revoke')return change(verb,key,target?'-'+target:'')
    if(verb==='pick'||action==='advance'||action==='again'){
      if(verb==='pick')review.vote(key,data.review)
      else if(action==='advance')review.next()
      else review.reset()
      render(verb==='pick'?'advance':'blind')
      if(verb==='pick')root.querySelector('.rv-reveal')?.scrollIntoView({block:'nearest'})
      else {root.scrollTop=0;if(innerWidth<=900)window.scrollTo(0,0)}
      return
    }
    if(['blind','skills','atlas',...sections,'try'].includes(action)){
      if(action==='try'){
        const id=data.session.impact[data.atlas[group][index].id].case_id
        caseIndex=id==null?0:Math.max(0,data.session.cases.findIndex(c=>c.id===id))
      }
      page=action==='try'?'skills':action
      history.replaceState(null,'',sections.includes(page)?'#'+page:'#dream')
      render(action==='try'?(data.session.cases[caseIndex].gain?'gain':'loss'):page)
      root.scrollTop=0
      if(action==='try'&&innerWidth<=900)root.querySelector('#dream-detail').scrollIntoView({block:'start'})
      else if(innerWidth<=900)window.scrollTo(0,0)
      return
    }
    if(action==='patterns'||action==='categories'){
      group=action
      index=0
      render(group)
      return
    }
    if(verb==='row')index=Number(key)
    else if(action==='review'||action==='defer'){
      const id=data.atlas[group][index].id
      if(flags.get(id)===action)flags.delete(id)
      else flags.set(id,action)
    }else{
      const cases=data.session.cases,c=cases[caseIndex]
      if(verb==='replay'||action==='gain'||action==='loss'){
        caseIndex=cases.findIndex(x=>x.skill===(key||c.skill) && x.gain===(verb==='replay'?c.gain:action==='gain'))
      }else{
        const subset=cases.filter(x=>x.skill===c.skill && x.gain===c.gain)
        const offset=action==='next'?1:-1
        caseIndex=cases.indexOf(subset[(subset.indexOf(c)+offset+subset.length)%subset.length])
      }
    }
    render(action)
    if((verb==='row'||verb==='replay')&&innerWidth<=900){
      root.querySelector('#dream-detail').scrollIntoView({block:'start'})
    }
  })
  return {open,close,reset}
}
