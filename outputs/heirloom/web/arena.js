export function createArena({request,icon,esc,number,signed}){
  let root,data,pending,selected,rule=0,view='play',error=''
  const button=(action,text,attrs='',style='')=>
    `<button type="button" data-arena="${action}" class="${style}" ${attrs}>${text}</button>`
  const pressed=active=>`aria-pressed="${active}"`
  const label=(glyph,text)=>`<div class="eyebrow">${icon(glyph,16)}${text}</div>`
  const delta=n=>`<b class="${n<0?'ar-loss':n>0?'ar-win':''}">${signed(n)}</b>`

  function open(container){
    root=container
    if(location.hash==='#trials')view='trials'
    else if(view==='trials')view='play'
    root.onclick=act
    root.onsubmit=event=>{
      event.preventDefault()
      if(pending)return
      const form=new FormData(event.target)
      update({action:'reset',level:form.get('level'),seed:Number(form.get('seed'))})
    }
    if(!data&&!pending)return update()
    render()
  }

  function reset(){
    root=data=pending=selected=null
    view='play'
    rule=0
    error=''
  }

  async function update(action){
    const body=action&&{session:data.session,revision:data.revision,...action}
    const task=request('arena',body)
    pending=task
    error=''
    if(!data)render()
    root.setAttribute('aria-busy','true')
    if(data)root.querySelector('[role=status]').textContent='Checking replay…'
    for(const item of root.querySelectorAll('button,input,select'))item.disabled=true
    try{
      const next=await task
      if(task!==pending)return
      data=next
      if(!action||action.action==='reset'||action.action==='probe')selected=action?.mask
    }catch(e){
      if(task!==pending)return
      error=e.message
    }
    pending=null
    render()
    if(error)focus('[role=alert]')
    else if(action?.action==='race')focus('.ar-race')
    else if(data.state.done)focus('.ar-result')
    else if(action?.action==='probe')focus(`[data-mask="${selected}"]`)
    else if(action)focus('.ar-board')
  }

  function focus(selector){
    if(!root.isConnected)return
    const item=root.querySelector(selector)
    item?.focus({preventScroll:true})
    item?.scrollIntoView({block:'nearest'})
  }

  function act(event){
    const target=event.target.closest('[data-arena]')
    if(!target||pending)return
    const {arena,mask,index}=target.dataset
    switch(arena){
      case 'retry':
        view='play'
        return update()
      case 'play':
      case 'study':
      case 'trials':
        view=arena
        history.replaceState(null,'',view==='trials'?'#trials':'#arena')
        render()
        return focus(`[data-arena="${view}"]`)
      case 'skill':
        rule=Number(index)
        render()
        return focus(`[data-index="${rule}"]`)
      case 'select':
        selected=Number(mask)
        render()
        return focus(`[data-mask="${selected}"]`)
      case 'probe':return update({action:'probe',mask:Number(mask)})
      case 'submit':return update({action:'submit',mask:selected})
      case 'race':return update({action:'race'})
      case 'next':
        return update({action:'reset',seed:(data.state.seed+1)%1000000,level:data.state.level})
    }
  }

  function settings({level,seed}){
    return `<form class="ar-form">
      <label>Difficulty<select name="level">${['easy','medium','hard'].map(key=>
        `<option value="${key}" ${key===level?'selected':''}>${key[0].toUpperCase()+key.slice(1)}</option>`).join('')}</select></label>
      <label>Seed<input type="number" required min="0" max="999999" name="seed" value="${seed}"></label>
      <button type="submit" data-start>${icon('rotate-ccw',15)} Start round</button>
    </form>`
  }

  function board({offers,slices,probes,budget,level,seed,done,result}){
    function row({mask,label}){
      const probe=probes.find(p=>p.mask===mask)
      const inspected=!!probe||mask===0
      const attrs=`data-mask="${mask}" ${inspected?pressed(mask===selected):''}`
      const values=mask===0?slices.map(()=>0):probe&&slices.map(s=>probe.groups.find(g=>g.name===s).net)
      const cells=values?.map((value,i)=>`<span><span class="ar-sr">${esc(slices[i])} </span>${delta(value)}</span>`).join('')
      return button(inspected?'select':'probe',`<span>${mask?'<i>'+mask+'</i>':icon('shield-check',16)}${esc(label)}</span>
        ${inspected?cells+`<span><span class="ar-sr">Total </span>${delta(probe?.net??0)}</span>`:
          `<span class="ar-probe">Probe ${icon('arrow-right',14)}</span>`}`,attrs,'ar-row')
    }
    const name=mask=>mask===0?'Refuse all':offers.find(o=>o.mask===mask)?.label
    return `<section class="ar-board" tabindex="-1" aria-label="Bundle selection">
      <div class="ar-line">${label('route',`${esc(level)} · Seed ${seed}`)}
        <small role="status">${budget} probes left · ${probes.length} of ${offers.length} tested</small></div>
      <div class="ar-grid" style="--slices:${slices.length}">
        <div class="ar-row ar-labels" aria-hidden="true"><span>Bundle</span>
          ${slices.map(s=>`<span>${esc(s)}</span>`).join('')}<span>Net</span></div>
        ${offers.map(row).join('')}${row({mask:0,label:'Refuse all'})}
      </div>
      ${done?verdict(result,name):`<div class="ar-line ar-lock">
        <span>${budget?'Probe every bundle':selected==null?'Select a row':`Selected · <b>${esc(name(selected))}</b>`}</span>
        ${button('submit','Lock decision '+icon('shield-check',16),budget||selected==null?'disabled':'','dream-action')}
      </div>`}
    </section>`
  }

  function verdict(result,name){
    return `<div class="ar-result ${result.passed?'':'ar-fail'}" tabindex="-1">
      <div class="ar-line"><strong>${result.passed?'Passed':'Failed'} · Reward ${result.reward}</strong>
        ${button('next','Next seed '+icon('arrow-right',15),'','dream-action')}</div>
      <p>${esc(result.reason)}</p>
      Your choice · <b>${esc(name(result.chosen)??'None')}</b> · Net ${signed(result.net)}<br>
      Best safe choice · <b>${esc(name(result.optimal))}</b> · Regret ${signed(result.regret)}
    </div>`
  }
  function inspector({probes,offers}){
    const probe=probes.find(p=>p.mask===selected)
    const offer=offers.find(o=>o.mask===selected)
    if(!probe)return `<aside class="ar-inspector">
      ${label('shield-check','Inheritance test')}
      <h2>${selected===0?'Refuse all':'Protect every group'}</h2>
      <p>${selected===0?'Keeping the original planner changes zero decisions in every group. ':''}Probe each bundle on the same route groups. A gain fixes a miss. A loss breaks a match.</p>
      <p>Choose the highest positive net with <b>no negative group</b>. Refuse all if none qualifies.</p>
      <small>Ties favor fewer skills, then the lower bundle ID. Test bundles together because rules can overlap.</small>
    </aside>`
    return `<aside class="ar-inspector" aria-live="polite">
      ${label('scan',`Bundle ${probe.mask} · Net ${signed(probe.net)}`)}
      <h2>${esc(offer.label)}</h2>
      <p>${probe.worst<0?'Refuse this bundle. At least one group loses matches.':probe.net>0?'Passes the safety check. Compare its net with the other safe bundles.':'No improvement. Keep the original planner over this bundle.'}</p>
      ${probe.groups.map(g=>`<div class="ar-group">
        <div class="ar-line"><strong>${esc(g.name)} · ${number(g.routes)} routes</strong> ${delta(g.net)}</div>
        <div class="ar-bar" aria-hidden="true"><i style="flex:${g.gains}"></i><i style="flex:${g.losses}"></i><i style="flex:${g.neutral}"></i></div>
        ${number(g.gains)} gains · ${number(g.losses)} losses · ${number(g.neutral)} neutral
      </div>`).join('')}
      <small>Skill versions · ${offer.versions.map(esc).join(' · ')}</small>
    </aside>`
  }

  function practice(){
    if(!data.practice)return ''
    const rows=[['llama_before','Llama 3.1 8B · Before'],['llama_after','Llama 3.1 8B · Trained'],
      ['qwen_before','Qwen3 8B · Before'],['qwen_after','Qwen3 8B · Trained'],['linear','Linear control']]
    return `<div class="ar-practice">
      ${label('network','Colab policies · Practice seed '+data.state.seed)}
      <p>Each policy starts with no inspections. Open a row to follow its moves.</p>
      ${rows.map(([key,name])=>{
        const row=data.practice[key]
        const moves=row.actions.map(m=>m.action==='probe'?'Inspect '+m.mask:m.mask?'Select '+m.mask:'Refuse all')
        const decision=row.chosen==null?'No decision':row.chosen?'Bundle '+row.chosen:'Refuse all'
        return `<details data-run="${key}"><summary><b>${name}</b>
          <span>${row.inspected} of ${data.state.offers.length} inspected</span>
          <strong class="${row.passed?'ar-win':'ar-loss'}">${decision} · ${row.passed?'Passed':'Failed'}</strong></summary>
          <p>${moves.join(' → ')}</p><small>${esc(row.reason)}</small></details>`
      }).join('')}
      <small>Local decisions use the saved eight coefficients from each fit. This practice run leaves the blind scores unchanged.</small>
    </div>`
  }

  function race(){
    const agents={apprentice:'Apprentice',idle:'Idle',cheat:'Cheating'}
    const offers=data.state.offers
    return `<section class="ar-race" tabindex="-1">
      <div class="ar-line">${label('network','Same seed · Agent comparison')}
        ${button('race','Run agents '+icon('play',15),'','ar-outline')}</div>
      ${practice()}
      ${data.race?`<div class="ar-trio">${data.race.map(a=>`<article>
        <div class="ar-line"><b>${agents[a.agent]}</b><strong class="${a.passed?'ar-win':'ar-loss'}">${a.passed?'Passed':'Failed'} · ${a.reward}</strong></div>
        <p>${esc(a.reason)}</p>
        <small>${a.cost} probes · ${a.chosen==null?'No decision':esc(offers.find(o=>o.mask===a.chosen)?.label??'Refuse all')}</small>
      </article>`).join('')}</div>`:'<small>Run Llama and Qwen before and after training, the linear control and three reference agents.</small>'}
    </section>`
  }

  function play(){
    const {state}=data
    return `<div class="ar-head">
      <div><h2>What should the apprentice inherit?</h2>
        <p>Probe every bundle. Maximize gains minus losses without hurting any group. If no safe bundle improves agreement, refuse all.</p></div>
      ${settings(state)}
    </div>
    <div class="ar-stage">${board(state)}${inspector(state)}</div>
    ${state.done?race():'<p class="ar-source">Lock your decision to compare trained policies on this seed. Ties favor fewer skills, then the lower bundle ID.</p>'}
    ${receipt(data.receipt)}
    <p class="ar-source">Practice rounds sample separate groups of Amazon routes from the previously inspected regression set. Each match means choosing the recorded next stop. The reason for that choice is unknown.</p>`
  }

  function receipt(report){
    if(!report)return ''
    const {agent_learning_kit,episodes,comparisons,counts}=report
    return `<details class="ar-receipt"><summary>Offline checks · ${number(episodes)} episodes</summary>
      <p>Agent Learning Kit ${esc(agent_learning_kit)} · ${number(comparisons)} comparisons across the saved benchmark.</p>
      <div class="ar-line">${Object.entries(counts).map(([agent,c])=>
        `<span>${esc(agent)} · <b>${number(c.passed)} / ${number(c.episodes)}</b> passed</span>`).join('')}</div>
    </details>`
  }
  function comparison({validation,regression}){
    return `<table class="ar-stats"><caption>Matches against the original planner</caption>
      <thead><tr><th scope="col">Replay</th><th scope="col">Validation</th><th scope="col">Regression</th></tr></thead>
      <tbody>${[['Decisions','decisions'],['Gains','gains'],['Losses','losses'],['Both missed','neutral'],['Net','net']].map(([name,key])=>
        `<tr><th scope="row">${name}</th>${[validation,regression].map(s=>
          `<td>${key==='net'?delta(s[key]):number(s[key])}</td>`).join('')}</tr>`).join('')}</tbody>
    </table>`
  }

  function evidence({gain,loss,distance,differences,identical_pairs,pairs_examined}){
    function record(caption,c){
      return `<div class="ar-record">
        ${label(caption==='Gain'?'circle-check':'circle-alert',caption+' · '+esc(c.station)+' · Step '+c.step)}
        <div>${esc(c.current)} ${icon('arrow-right',18)} <s>${esc(c.base)}</s> ${icon('arrow-right',18)} ${esc(c.alternative)}</div>
        Recorded next stop · <b>${esc(c.actual)}</b>
      </div>`
    }
    return `<h2>Same rule, opposite outcomes</h2>
      <p>Both decisions met every condition. The correction switched the planner’s choice from the crossed-out stop to the alternative.</p>
      <div class="ar-pair">${record('Gain',gain)}${record('Loss',loss)}</div>
      <p>These different routes disagree on ${distance} of 52 recorded cues. Across ${number(pairs_examined)} gain–loss pairs, ${number(identical_pairs)} matched on all 52. We know which stop came next. We don’t know why.</p>
      ${distance?`<table class="ar-stats"><thead><tr><th scope="col">Differing cue</th><th scope="col">Gain</th><th scope="col">Loss</th></tr></thead>
        <tbody>${differences.map(d=>`<tr><th scope="row">${esc(d.name)}</th><td>${d.gain?'Yes':'No'}</td><td>${d.loss?'Yes':'No'}</td></tr>`).join('')}</tbody></table>`:
        '<strong>None of the available cues separates this pair.</strong>'}`
  }

  function attribution(masks,{stations}){
    const rows=masks.filter(m=>m.regression.changed||m.validation.changed)
    const losses=rows.filter(m=>m.regression.net<0)
    const sum=values=>values.reduce((n,m)=>n+m.regression.net,0)
    return `<details class="ar-receipt ar-breakdown"><summary>Where the losses came from</summary>
      <p>Each switch counts once. ${losses.map(m=>'Skill '+m.examples.join(' + ')+' alone').join(' and ')} accounted for ${delta(sum(losses))} matches. The other groups contributed ${delta(sum(rows)-sum(losses))}.</p>
      <table class="ar-stats"><thead><tr><th scope="col">Skills triggered together</th><th scope="col">Validation net</th><th scope="col">Regression net</th></tr></thead>
        <tbody>${rows.map(m=>`<tr><th scope="row">${m.examples.join(' + ')}</th><td>${delta(m.validation.net)}</td><td>${delta(m.regression.net)}</td></tr>`).join('')}</tbody></table>
      <p>Net agreement fell by ${Math.abs(stations.delta).toFixed(2)} per 100 switches. Changes within stations accounted for ${Math.abs(stations.within).toFixed(2)} of that drop. Station mix alone explains little. This breakdown describes the replay and cannot establish cause.</p>
    </details>`
  }

  function study({union,rules,refusal,masks,drift}){
    const item=rules[rule]
    return `<div class="ar-head">
      <div><h2>Which skill broke the handoff?</h2>
        <p>All three skills together scored ${delta(union.validation.net)} on validation and ${delta(union.regression.net)} on regression. Inspect each skill on its own.</p></div>
      <div class="dream-switch">${rules.map((r,i)=>button('skill','Skill '+r.example,`data-index="${i}" ${pressed(rule===i)}`)).join('')}</div>
    </div>
    <div class="ar-stage">
      <section class="ar-board">
        ${label('git-branch',`Skill ${item.example} · ${esc(item.version)}`)}
        <ul>${item.conditions.map(c=>`<li>${esc(c)}</li>`).join('')}</ul>
        ${comparison(item)}
        <p class="ar-screen"><b>Before transfer</b> · ${esc(item.screen.reason)}</p>
        <small>${number(item.regression.affected_routes)} routes changed on regression. ${number(item.regression.by_route.wins)} gained matches and ${number(item.regression.by_route.losses)} lost matches.</small>
      </section>
      <section class="ar-board">${evidence(item.pair)}
        <a href="/parallel.html?skill=${item.example}" target="_blank" rel="noopener">${icon('git-branch',16)} Rehearse this pair in Parallel Worlds</a>
      </section>
    </div>
    <aside class="ar-gate">
      ${label('shield-check','Training-only check · '+esc(refusal.outcome))}
      <p>${esc(refusal.reason)}</p>
      <strong>${refusal.retained} of ${rules.length} skills retained · ${delta(refusal.net)} vs original planner · ${delta(refusal.avoided)} vs unguarded transfer</strong>
      <div>Keeping the planner protected ${number(refusal.saved)} correct choices and gave up ${number(refusal.missed)} possible fixes.</div>
    </aside>
    ${attribution(masks,drift)}
    <p class="ar-source">These frozen results use the full Amazon regression set. Practice rounds score samples separately. Regression was already inspected and cannot establish performance on fresh routes.</p>`
  }

  function trialAgent({name,mode,correct,passed,moves,errors,decisions},rounds){
    const choice=id=>id==null?'None':id===0?'Refuse all':'Bundle '+id
    return `<details class="ar-agent">
      <summary>
        <span><b>${esc(name)}</b><small>${mode==='live'?'Live agent':'Decision only'} · ${moves} moves</small></span>
        <span class="ar-marks" aria-hidden="true">${decisions.map(d=>`<i class="${d.passed?'ar-win':'ar-loss'}">${d.passed?'✓':'×'}</i>`).join('')}</span>
        <strong class="${passed?'ar-win':'ar-loss'}">${correct} / ${rounds} · ${passed?'Passed':'Failed'}</strong>
        ${icon('arrow-right',16)}
      </summary>
      <div class="ar-errors">Protocol errors ${errors.protocol} · Unsafe choices ${errors.unsafe} · Tie errors ${errors.tie} · Suboptimal choices ${errors.suboptimal}</div>
      <ol>${decisions.map(d=>`<li>
        <div class="ar-line"><b>${esc(d.level)} · ${esc(d.condition)}</b>
          <strong class="${d.passed?'ar-win':'ar-loss'}">${d.passed?'Passed':'Failed'}</strong></div>
        Chosen · ${choice(d.chosen)} &nbsp; ${d.optimal==null?'Audit incomplete':'Best safe · '+choice(d.optimal)}
        <small>${esc(d.reason)}</small>
      </li>`).join('')}</ol>
    </details>`
  }

  function learningResults({totals,observations,first,grades,coverage},guest,rounds){
    const models=[['llama','Llama 3.1 8B Instruct'],['qwen','Qwen3 8B']]
    const score=({passed,exams,correct,rounds})=>
      `<strong>${passed}/${exams}</strong><small>${correct}/${rounds}</small>`
    const control=totals.linear
    return `<table>
      <caption>Full exams passed · Correct rounds below each score</caption>
      <thead><tr><th scope="col">Model</th><th scope="col">Before</th><th scope="col">After</th></tr></thead>
      <tbody>${models.map(([id,name])=>`<tr><th scope="row">${name}</th>
        <td>${score(totals[id+'_before'])}</td><td>${score(totals[id+'_after'])}</td></tr>`).join('')}
      </tbody>
    </table>
    <p><b>Linear control</b> · ${control.passed}/${control.exams} exams passed · ${control.correct}/${control.rounds} rounds correct.
        This policy fit the eight signals directly. The larger models showed no advantage on this test.</p>
    <small>Each policy faced the same draws. Passing required all ${rounds} rounds. Historical routes can recur across exams.</small>
    ${guest?`<div class="ar-errors">
      <b>First draw only · Correct rounds</b>
      <p>GPT-6.3 Astra completed a separate batched trial on this draw. The agents used different interfaces.</p>
      <b>GPT-6.3 Astra ${guest.correct}/${guest.grades}</b> ·
      ${models.map(([id,name])=>`${name} ${first[id+'_before']}/${rounds} before and ${first[id+'_after']}/${rounds} after`).join(' · ')}
      · Linear control ${first.linear}/${rounds}
    </div>`:''}
    <details class="ar-receipt">
      <summary>Inspect errors and repeated observations</summary>
      <ul>${[...models,['linear','Linear control']].map(([id,name])=>{
        const errors=key=>{
          const {protocol=0,unsafe=0,tie=0,suboptimal=0}=totals[key].errors
          return `${protocol} protocol, ${unsafe} unsafe, ${tie} tie, ${suboptimal} suboptimal`
        }
        return `<li><b>${name}</b> · ${id==='linear'?errors(id):`Before · ${errors(id+'_before')}<br>After · ${errors(id+'_after')}`}</li>`
      }).join('')}</ul>
      <p>The offline SDK graded ${number(grades)} runs. Across ${observations.total} test rounds, agents saw ${observations.distinct} distinct count tables.
          ${observations.seen_in_fit} rounds matched a training table and ${observations.seen_in_dev} matched a development table. ${coverage.both} matched both.</p>
        <p>Excluding tables seen in either earlier stage left ${coverage.newRounds} rounds with ${coverage.newTables} distinct tables.</p>
        <ul>${[...models,['linear','Linear control']].map(([id,name])=>{
          const row=coverage.results[id==='linear'?id:id+'_after']
          return `<li>${name} · ${row.correct}/${coverage.newRounds} correct · ${row.refused} correct refusals</li>`
        }).join('')}</ul>
    </details>`
  }

  function learning({grades,contrasts,cases,failures,fit_draws,sdk,test,guest},rounds){
    return `<section class="ar-board ar-learning" aria-label="Learning experiment">
      <div>
        ${label('network','Learning experiment')}
        <h3>Can practice improve the handover?</h3>
        <p>We trained Llama 3.1 8B Instruct and Qwen3 8B adapters on a Colab T4 to weigh eight signals. They decide when to inspect an offer, which bundle to accept and when to refuse all.</p>
        <p>Before and after training, the same code lists actions and does the arithmetic. Only the weights change. These scores measure a specialized policy and cannot predict chat performance.</p>
        <details class="ar-receipt">
          <summary>How the eight weights work</summary>
          <p>Four signals distinguish new probes, repeats and submissions with or without probes left. Four more describe net gains and losses summed separately across route groups, bundle size and bundle ID.</p>
          <p>A small rank-one update changes how the model scores those signals. The policy multiplies each signal by its coefficient and chooses the action with the highest total.</p>
        </details>
      </div>
      <div>
        ${test?learningResults(test,guest,rounds):'<strong>GPU evaluation pending</strong>'}
        <small>Future AGI Agent Learning Kit ${esc(sdk)} graded ${number(grades)} training runs offline over ${fit_draws} draws and ${number(cases)} cases.
          Training includes failed action patterns from ${failures} earlier rounds and ${number(contrasts)} distinct comparisons between successful and rejected moves.</small>
      </div>
    </section>`
  }

  function trials(report){
    if(!report)return '<p role="status">Agent trial results are unavailable.</p>'
    const {rounds,agents,controls,draws,sdk,comparisons}=report
    return `<div class="ar-head"><div>
      <h2>Can an agent pass every round?</h2>
      <p>Live agents chose every action. Decision-only agents received the counts. A pass requires ${rounds} correct rounds on the same draw.</p>
    </div></div>
    <div class="ar-stage">
      <section class="ar-board" aria-label="External agent trials">
        ${label('network','External agents · Saved runs')}
        <p>Open a run to compare each choice with the best safe bundle.</p>
        ${agents.map(a=>trialAgent(a,rounds)).join('')}
      </section>
      <section class="ar-board" aria-label="Scripted controls">
        ${label('shield-check','Scripted controls')}
        <table class="ar-stats"><caption>Full exams passed out of ${draws} draws per test</caption>
          <thead><tr><th scope="col">Policy</th><th scope="col">Original<br>6 rounds</th><th scope="col">Revised<br>${rounds} rounds</th></tr></thead>
          <tbody>${controls.map(c=>`<tr><th scope="row">${esc(c.name)}</th><td>${c.before}</td><td>${c.after}</td></tr>`).join('')}</tbody>
        </table>
        <small>The revised exam tests shortcuts with tied bundles and cases where a positive total hides a loss for one group.</small>
      </section>
    </div>
    <aside class="ar-gate">
      ${label('circle-check','Saved offline receipt')}
      <p>Future AGI Agent Learning Kit ${esc(sdk)} · ${number(comparisons)} comparisons. Replay checks the recorded actions and scores. Model identity and reasoning remain unverified.</p>
    </aside>
    ${data.learning?learning(data.learning,rounds):''}
    <p class="ar-source">These cases deliberately sample previously inspected Amazon routes. Scores describe these trials only.</p>`
  }

  function render(){
    root.setAttribute('aria-busy',String(!!pending))
    root.innerHTML=`${error?`<div role="alert" tabindex="-1">${esc(error)} ${button('retry','Reload session')}</div>`:''}
      ${data?`<div class="ar-line ar-title">
        ${label('shield-check','Inheritance arena')}
        <div class="dream-switch">${button('play','Play round',pressed(view==='play'))}
          ${button('study','Counterexamples',pressed(view==='study'))}
          ${button('trials','Agent trials',pressed(view==='trials'))}</div>
      </div>
      ${view==='play'?play():view==='study'?study(data.study):trials(data.trials)}`:pending?'<p role="status">Preparing the inheritance test…</p>':''}`
  }

  return {open,reset}
}
