// Evidence is fixed. The budget only changes which proposals wait for review.
export function createSearch({request,icon,esc,number,pct,signed}){
  let root,data,pending,policy,index=0,worklist=null,working=false
  const cases=()=>worklist?.cases||data.cases
  const votes=new Map()
  const asks=c=>policy.budget>0 && c.risk>=policy.threshold
  const rate=r=>(100*r).toFixed(2)+'%'
  const button=(action,label,attributes='')=>
    `<button type="button" data-search="${action}" ${attributes}>${label}</button>`

  function reset(){
    data=pending=root=worklist=null
    working=false
    index=0
    votes.clear()
  }
  function open(container){
    root=container
    root.onclick=act
    if(data)return render()
    root.innerHTML='<p role="status">Loading the search results and route examples…</p>'
    if(pending)return
    const task=request('search').then(result=>{
      if(task!==pending)return
      data=result
      policy=data.budgets.find(b=>b.budget===data.default_budget)
      index=Math.max(0,data.cases.findIndex(asks))
      render()
    }).catch(error=>{
      if(task!==pending)return
      data=null
      root.innerHTML=`<p role="alert">${esc(error.message)}</p>${button('retry','Try again')}`
    }).finally(()=>{if(task===pending)pending=null})
    pending=task
  }

  function results(){
    const t=data.totals
    const metric=(n,label,detail)=>`<div><strong>${number(n)}</strong>${label}<small>${detail}</small></div>`
    return `<section class="search-results">
      <div>
        <div class="eyebrow">Amazon evaluation · ${number(t.decisions)} decisions</div>
        <h2>When should the apprentice look further?</h2>
        <p>Start with up to 12 stops. If the apprentice predicts the recorded stop may be missing, it considers every remaining stop. A high risk of choosing incorrectly triggers a question.</p>
      </div>
      <div class="search-counts">
        ${metric(t.missing,'omitted','From the original list')}
        ${metric(t.recovered,'brought into view',pct(t.recovered,t.missing)+' of omissions')}
        ${metric(t.rescued,'chosen correctly',pct(t.rescued,t.missing)+' of omissions')}
        <div class="search-bar" aria-hidden="true">
          <i style="width:${100*t.recovered/t.missing}%"><i style="width:${t.recovered?100*t.rescued/t.recovered:0}%"></i></i>
        </div>
      </div>
    </section>
    <div class="search-summary">
      <span><b>${number(t.expanded)}</b> searches widened · ${number(t.added)} extra candidates</span>
      <span><b>${number(t.base)} → ${number(t.proposal)}</b> matches · ${rate(t.proposal/t.decisions)} agreement across all proposals
      (${signed(t.gains)} gains, −${number(t.losses)} losses)</span>
    </div>`
  }

  function budgetView(){
    const {decisions,proposal}=data.totals
    const {asked,asked_errors,auto_matches,threshold,budget}=policy
    const automatic=decisions-asked
    const baseError=(decisions-proposal)/decisions
    const stat=(label,n)=>`<div><span>${label}</span><b>${number(n)}</b></div>`
    return `<div class="eyebrow">${icon('messages-square',16)} Expert budget</div>
      <small>Target share on training routes. Evaluation traffic can differ.</small>
      <div class="dream-switch" role="group" aria-label="Target review share">
        ${data.budgets.map(b=>button('budget-'+b.budget,b.budget+'%',`aria-pressed="${b===policy}"`)).join('')}
      </div>
      <div aria-live="polite">
        <small>${budget?'Ask at predicted error risk ≥ '+rate(threshold):'Proceed on every decision'} · ${pct(asked,decisions)} flagged for review</small>
        <div class="search-stats">
          ${stat('Questions for an expert',asked)}
          ${stat('Mismatches in that queue',asked_errors)}
          ${stat('Automatic matches',auto_matches)}
          ${stat('Automatic errors',automatic-auto_matches)}
          <div><span>Automatic agreement</span><b>${automatic?rate(auto_matches/automatic):'—'}</b></div>
        </div>
        <div class="search-meter" aria-hidden="true"><i style="width:${100*asked_errors/(decisions-proposal)}%"></i></div>
        <small>Review covers ${pct(asked_errors,decisions-proposal)} of proposal errors. Expert outcomes are unknown.</small>
        ${asked?`<div class="search-focus">
          <strong>${rate(asked_errors/asked)}</strong> of flagged proposals missed the recorded stop.
          That’s ${((asked_errors/asked)/baseError).toFixed(2)}× the overall miss rate.
        </div>`:''}
      </div>`
  }

  function queue(){
    const page=cases()
    const count=page.filter(c=>votes.has(c.id)).length
    const tabs=data.full_queue?`<div class="dream-switch search-queue-tabs" role="group" aria-label="Select a worklist">
      ${button('examples','Examples',`aria-pressed="${!worklist}"`)}
      ${button('queue','All flagged · '+number(policy.asked),`aria-pressed="${!!worklist}" `+(policy.asked?'':'disabled'))}
    </div>`:''
    const pages=worklist?`<div class="search-page">
      ${button('prevpage','Earlier',worklist.offset?'':'disabled')}
      <small>${number(worklist.offset+1)}–${number(worklist.offset+page.length)} of ${number(worklist.total)}</small>
      ${button('nextpage','Later',worklist.offset+page.length<worklist.total?'':'disabled')}
    </div>`:''
    return `<div class="dream-heading"><h2>Review queue</h2><small>${count} / ${page.length} reviewed here</small></div>
      ${tabs}
      <small>${worklist?'Highest estimated error risk first. No outcomes used for ordering.':'Selected sample · '+page.filter(asks).length+' flagged. “Proceed” cases are for comparison.'}</small>
      <div class="search-list">${page.map((c,i)=>button('case-'+i,
        `<span>${votes.has(c.id)?icon('circle-check',15):''}${esc(c.station)} · Step ${esc(c.step)}</span>
         <span>${asks(c)?'Ask':'Proceed'} · ${rate(c.risk)}</span>`,`aria-pressed="${index===i}"`)).join('')}
      </div>${pages}`
  }

  function trace(c){
    const stage=(label,value,detail)=>`<div><small>${label}</small><b>${value}</b><small>${detail}</small></div>`
    return `<div class="search-trace">
      ${stage('Shortlist',esc(c.base),c.shortlist.length+' stops')}
      ${icon('arrow-right',16)}
      ${stage(c.expanded?'Widened':'Kept list',esc(c.proposal),(c.expanded?c.remaining:c.shortlist.length)+' stops')}
      ${icon('arrow-right',16)}
      ${stage('Decision',asks(c)?'Ask expert':'Proceed',rate(c.risk)+' error risk')}
    </div>
    <p>${c.remaining>c.shortlist.length?
      `Estimated omission risk <b>${rate(c.miss_risk)}</b> ${c.expanded?'meets':'falls below'} the ${rate(data.expand_threshold)} expansion threshold.`:
      'The shortlist already includes every remaining stop.'} ${esc(c.reason)}</p>`
  }

  function prompt(c){
    const label=o=>`${esc(o.code)} · ${esc(o.zone||'Unknown zone')} · ${esc(o.seconds)} s · ${esc(o.packages)} pkg${c.shortlist.includes(o.code)?' · shortlist':''}`
    const choices=[...new Set([c.base,c.challenger,c.options[0].code].filter(Boolean))]
    return `<div class="search-prompt">
      <label for="search-stop">${esc(c.question)}</label>
      <div class="search-choices">
        ${choices.map(code=>{
          const o=c.options.find(option=>option.code===code)
          const role=code===c.base?'Original':code===c.challenger?'Challenger':'Nearest'
          return button('select-'+esc(code),`<small>${role}</small><b>${esc(code)}</b> · ${esc(o.zone||'Unknown zone')}<small>${esc(o.seconds)} s · ${esc(o.packages)} pkg</small>`,'aria-pressed="false"')
        }).join('')}
      </div>
      <small>All ${c.options.length} remaining stops by estimated travel time · Zone, seconds and packages</small>
      <select id="search-stop" required>
        <option value="" disabled selected>Choose the next stop</option>
        ${c.options.map(o=>`<option value="${esc(o.code)}">${label(o)}</option>`).join('')}
      </select>
      <div class="search-actions">
        ${button('pick','Choose & reveal','class="dream-action" disabled')}
        ${button('defer','I don’t know · Reveal')}
      </div>
    </div>`
  }

  function outcome(c){
    const {vote,actual,missing}=votes.get(c.id)
    const summary=missing?
      (c.expanded?'Widening brought it into consideration.':'It was outside the shortlist and the search stayed narrow.'):
      'It was already on the shortlist.'
    return `<div class="search-reveal" role="status">
      <div class="eyebrow">${vote===null?'You deferred':'You chose '+esc(vote)}</div>
      <h2>Recorded stop · ${esc(actual)}</h2>
      ${vote?`<p>${vote===actual?'Your choice matches the record.':'Your choice differs from the record.'}</p>`:''}
      <p>${summary} The apprentice’s proposal ${c.proposal===actual?'matched':'missed'} the recorded choice.</p>
      <div class="search-actions">
        ${data.cases.length>1?button('next','Next example '+icon('arrow-right',16),'class="dream-action"'):''}
        <a href="/world.html?decision=${Number(c.id)+1}" target="_blank" rel="noopener" aria-label="Replay this decision in 3D in a new tab">${icon('box',16)} Replay in 3D</a>
      </div>
    </div>`
  }

  function reliability(c){
    const bins=data.reliability.error
    const band=bins.find(r=>r.start<=c.risk&&c.risk<(Math.round(10*r.start)+1)/10)
    if(!band)return ''
    const label=r=>Math.round(100*r.start)+'–'+Math.round(100*r.start+10)+'%'
    const pair=(n,name)=>`<span><b>${rate(n)}</b><small>${name}</small></span>`
    return `<details class="search-reliability">
      <summary>How reliable is the risk estimate?</summary>
      <div class="search-band">
        ${pair(band.mean,'Mean estimate')}
        ${pair(band.observed,'Observed misses')}
        <span><b>${number(band.decisions)}</b><small>Decisions</small></span>
      </div>
      <p>Across all proposals in the ${label(band)} risk range, ${number(Math.round(band.decisions*band.observed))} disagreed with the recorded next stop. ${band.decisions<100?'There are few examples in this range. ':''}The highlighted row includes this decision.</p>
      <div class="search-legend">Estimated <i></i> &nbsp; Observed <i></i></div>
      <div class="search-calibration" role="list" aria-label="Predicted and observed mismatch rates by risk">
      ${bins.map(r=>`<div role="listitem" class="${r===band?'selected':''}">
        <span>${label(r)}</span><span><i style="width:${100*r.mean}%"></i><i style="width:${100*r.observed}%"></i></span>
        <span>${rate(r.mean)} / ${rate(r.observed)}</span>
      </div>`).join('')}
      </div>
      <small>Historical evidence from the same evaluation routes. Low counts make an estimate less precise. These are model disagreements with records, independent of your answers.</small>
    </details>`
  }

  function example(){
    const c=cases()[index]
    return `<div class="eyebrow">${icon('route',16)} ${esc(c.station)} · ${esc(c.date)} · Step ${esc(c.step)}</div>
      <h2>From ${esc(c.current)} · ${esc(c.zone||'Unknown zone')}</h2>
      ${trace(c)}
      ${reliability(c)}
      ${votes.has(c.id)?outcome(c):prompt(c)}
      <small>Local review only. Your answers stay in this tab, separate from training and scores. The recorded sequence gives no reason for the choice.</small>`
  }

  function evidence(){
    const {receipt,totals}=data
    return `<details>
      <summary>Compare wider lists and inspect the evaluation</summary>
      <p>Expanding every shortlist would change how often the recorded stop is available. These counts measure availability before ranking.</p>
      <table><thead><tr><th>Search</th><th>Extra candidates</th><th>Included again</th><th>Still missing</th><th>Recoveries per 1M extra</th></tr></thead>
      <tbody>${[totals,...data.omissions.all.expansion].map(row=>`<tr>
        <th>${row===totals?'Adaptive':row.extra==='all'?'All remaining':'Up to '+esc(row.extra)+' extra'}</th>
        <td>${number(row.added)}</td><td>${number(row.recovered)}</td><td>${number(totals.missing-row.recovered)}</td>
        <td>${row.added?(1e6*row.recovered/row.added).toFixed(1):'—'}</td></tr>`).join('')}</tbody></table>
      <p>The comparison starts with both transferred skills enabled, independently of the Skill transfer tab. Of ${number(totals.decisions)} retrospective decisions, ${number(totals.gains)} switched to a match and ${number(totals.losses)} lost an earlier match. Each decision starts from recorded history. All ${data.cases.length} gallery decisions are also replayed locally with the portable policy.</p>
      ${data.accepted_trace?`<div class="search-focus">
        <strong>Future AGI accepted this aggregate trace</strong>
        <p>Observe · heirloom.route_evaluation · adaptive_search</p>
        <code style="overflow-wrap:anywhere;user-select:all">${esc(data.accepted_trace)}</code>
        <p>Local record of receiver acceptance. The export contained 12 counts with no stop codes or reviewer choices.</p>
      </div>`:''}
      <a href="/api/search/skill" download="heirloom-adaptive-search.json">${icon('download',15)} Adaptive search policy</a>
      <a href="/api/search/receipt" download="heirloom-search-receipt.json">${icon('download',15)} ${esc(receipt.evaluator)} · ${number(receipt.comparisons)} comparisons</a>
    </details>`
  }

  function render(){
    root.innerHTML=`<div id="search-error" role="alert"></div>${results()}
      <div class="search-grid">
        <div class="search-side">${budgetView()}${queue()}</div>
        <section id="search-case">${example()}</section>
      </div>
      ${evidence()}`
    const stop=root.querySelector('#search-stop')
    if(stop)stop.onchange=()=>{
      root.querySelector('[data-search="pick"]').disabled=!stop.value
      for(const option of root.querySelectorAll('.search-choices button')){
        option.setAttribute('aria-pressed',option.dataset.search==='select-'+stop.value)
      }
    }
  }

  async function act(event){
    const action=event.target.closest('[data-search]')?.dataset.search
    if(!action||working)return
    if(action==='retry')return open(root)
    const [verb,key]=action.split('-')
    const stop=root.querySelector('#search-stop')
    if(verb==='select'){
      stop.value=action.slice(7)
      stop.onchange()
      return
    }
    const snapshot=data
    working=true
    const oldId=cases()[index].id
    try{
      const budget=verb==='budget'?data.budgets.find(b=>b.budget===Number(key)):policy
      if(['queue','prevpage','nextpage'].includes(verb) || (verb==='budget' && worklist && budget.asked)){
        const offset=verb==='prevpage'?worklist.offset-worklist.size:verb==='nextpage'?worklist.offset+worklist.size:0
        const result=await request('search/queue?budget='+budget.budget+'&offset='+offset)
        if(snapshot!==data)return
        worklist=result
        index=0
      }else if(verb==='examples'||(verb==='budget'&&!budget.asked&&worklist)){
        index=0
        worklist=null
      }else if(verb==='case')index=Number(key)
      else if(verb==='next'){
        const page=cases()
        const unreviewed=page.some(c=>!votes.has(c.id))
        do index=(index+1)%page.length
        while(unreviewed&&votes.has(page[index].id))
      }else if(verb==='pick'||verb==='defer'){
        if(!stop||verb==='pick'&&!stop.value)return
        const vote=verb==='pick'?stop.value:null
        const outcome=await request('search/reveal?id='+oldId)
        if(snapshot!==data)return
        votes.set(oldId,{vote,...outcome})
      }
      policy=budget
    }catch(err){
      if(snapshot===data)root.querySelector('#search-error').textContent=err.message
      return
    }finally{if(snapshot===data)working=false}
    const scroll=root.querySelector('.search-list').scrollTop
    render()
    const list=root.querySelector('.search-list')
    list.scrollTop=scroll
    const selected=list.querySelector('[aria-pressed="true"]')
    const offset=selected.getBoundingClientRect().top-list.getBoundingClientRect().top
    if(offset<0)list.scrollTop+=offset
    else if(offset+selected.offsetHeight>list.clientHeight)list.scrollTop+=offset+selected.offsetHeight-list.clientHeight
    if(verb==='budget'&&stop&&oldId===cases()[index].id){
      const current=root.querySelector('#search-stop')
      current.value=stop.value
      current.onchange()
    }
    const target=verb==='budget'?root.querySelector(`[data-search="${action}"]`):
      root.querySelector('[data-search="next"], #search-stop')
    target?.focus({preventScroll:true})
    if(verb==='pick'||verb==='defer')root.querySelector('.search-reveal').scrollIntoView({block:'nearest'})
    if(['case','next','queue','prevpage','nextpage'].includes(verb))root.querySelector('#search-case').scrollIntoView({block:'nearest'})
  }
  return {open,reset}
}
