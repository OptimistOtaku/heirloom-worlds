// Review votes never enter a training file or a network request.
export function createReview({control,esc,icon}){
  let index=0, votes=[]
  const reset=()=>{index=0;votes=[]}
  const next=()=>{if(votes[index]!==undefined)index++}
  function vote(code,cards){
    const card=cards[index]
    if(card && votes[index]===undefined && [card.base,card.alternate,'pass'].includes(code))votes[index]=code
  }
  function option(card,code,pick){
    const key=card.base===code?'base':'alternate'
    const other=card.base===code?card.alternate:card.base
    const field=i=>esc(card.evidence[i][key])
    const value=(text,n)=>`<div><span>${text}</span><b>${field(n)}</b></div>`
    const stop=(id,selected=false)=>`<span class="rv-node ${selected?'rv-target':''}">${esc(id)}</span>`
    const arc=i=>`<span class="rv-leg"><span>${field(i)}</span><i></i></span>`
    const revealed=pick!==undefined
    return `<article class="rv-option ${code===pick?'picked':''}">
      <div class="eyebrow">${icon('map-pin',15)} ${revealed?(key==='base'?'Original ranking':'With skill'):'Possible order'}</div>
      <div class="rv-diagram">${stop(card.current)}${arc(0)}${stop(code,true)}${arc(1)}${stop(other)}</div>
      <div class="rv-metrics">
        ${value('Both legs · estimate',2)}${value('Next zone',3)}${value('Packages at '+esc(code),4)}${value('Planned service',5)}
      </div>
      ${revealed?`<div class="rv-verdict">${pick===code?icon('check',16)+' Your pick · ':''}${code===card.actual?'Matches recorded choice':'Different from recorded choice'}</div>`
        :control('pick-'+code,'Visit '+esc(code)+' first','arrow-right','dream-action')}
    </article>`
  }
  function summary({review,skills,session}){
    const count=review.filter((c,i)=>votes[i]===c.actual).length
    const uncertain=votes.filter(v=>v==='pass').length
    return `<div class="rv-final">
      <div class="eyebrow">Six training decisions · Private review</div>
      <h2>Which skills should travel?</h2>
      <p>${uncertain===review.length?'You deferred every decision.':`You matched ${count} of ${review.length-uncertain} choices you made and deferred ${uncertain}.`} We suggest a skill when you picked its option in at least two of its three cases. The recorded answer has no vote.</p>
      <div class="rv-pair">${skills.map(skill=>{
        const n=review.filter((c,i)=>c.skill===skill.id && votes[i]===c.alternate).length
        const active=session.active.includes(skill.id)
        return `<article class="rv-option">
          <div class="eyebrow">${n>=2?'Suggested for transfer':'Review before transfer'}</div>
          <h2>${esc(skill.title)}</h2>
          <p>You picked the skill’s choice ${n} of 3 times. ${active?'Active on this successor.':'Currently inactive.'}</p>
          ${control((active?'revoke-':'inherit-')+skill.id+'-review',active?'Revoke skill':'Approve & inherit',active?'rotate-ccw':'layers','dream-action')}
        </article>`
      }).join('')}</div>
      <p role="status">Current successor · <b>${session.matches.toLocaleString('en-US')}</b> matches in the 430,179-decision evaluation.</p>
      ${control('skills','Inspect the transfer','arrow-right','dream-action')} ${control('again','Review again','rotate-ccw')}
      <p>These six disagreements are a preference exercise. Only your explicit skill changes affect the successor. Review votes stay in this tab until reset.</p>
    </div>`
  }
  function view(data){
    const cards=data.review, c=cards[index], pick=votes[index]
    if(!c)return summary(data)
    const shown=pick!==undefined
    const other=![c.base,c.alternate].includes(c.actual)
    return `<div class="rv-world">
      <div class="rv-head">
        <div class="eyebrow">${icon('git-fork',17)} Blind review · ${index+1} / ${cards.length}</div>
        <div class="rv-progress" aria-hidden="true">${cards.map((_,i)=>`<i class="${i<=index?'filled':''}"></i>`).join('')}</div>
      </div>
      <h2>From ${esc(c.current)}, which stop would you visit next?</h2>
      <p>${esc(c.station)} · ${esc(c.date)} · Step ${c.step} · Current zone ${esc(c.zone)}</p>
      <div class="rv-pair">${[c.base,c.alternate].sort().map(code=>option(c,code,pick)).join('')}</div>
      ${shown?`<div class="rv-reveal" role="status">
          <div><div class="eyebrow">Recorded next stop</div>
          <h2>${esc(c.current)} → ${esc(c.actual)}</h2>
          <p>${other?'Neither proposal matched.':c.actual===c.base?'The original ranking matched.':'The skill matched.'} ${pick==='pass'?'You deferred.':'You chose '+esc(pick)+'.'} The driver’s reason is unknown.</p></div>
          ${control('advance',index===cards.length-1?'Review handover':'Next decision','arrow-right','dream-action')}
        </div>`:control('pick-pass','I don’t know','circle-help','rv-skip')}
      <p class="dream-caption">Real training stops · Two possible orders using directed travel estimates. Only the recorded next stop is scored. The two-leg totals exclude service. We picked close calls where the skill disagrees with the original, before checking the answer.</p>
    </div>`
  }
  return {view,reset,next,vote}
}
