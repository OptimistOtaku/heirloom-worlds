// Titles belong to these exact frozen packets, in teaching gallery order.
// A custom rule never opens a similarly named but incompatible comparison.
export const skills=[
  {version:'a57ba6734591ae60',name:'Close calls'},
  {version:'a4901405fbdb016c',name:'Final stops'},
  {version:'ccef2e6d3ced9df8',name:'Nearby stops'}
]

export function rehearsalLink(version,row){
  const skill=skills.findIndex(s=>s.version===version)+1
  if(!skill)return null
  return '/parallel.html?skill='+skill+'&version='+version+(row==null?'':'&decision='+(row+1))
}

export function cueValues(a,b,names){
  const left=BigInt(a.flags),right=BigInt(b.flags)
  return names.map((name,i)=>{
    const bit=1n<<BigInt(i)
    return {name,left:!!(left&bit),right:!!(right&bit)}
  })
}

export function compareCues(a,b,names){
  return cueValues(a,b,names).filter(d=>d.left!==d.right)
}

// Find the most similar opposing outcome on a different route. A neutral
// switch has no opposite, so show a loss. Ties keep source order within station.
export function counterexample(anchor,rows){
  const wanted=anchor.kind==='loss'?'gain':'loss'
  let selected=null,best=Infinity
  const flags=BigInt(anchor.flags)
  for(const candidate of rows){
    if(candidate.route===anchor.route || candidate.kind!==wanted)continue
    let diff=flags^BigInt(candidate.flags),distance=0
    while(diff){diff&=diff-1n;distance++}
    const score=2*distance+Number(candidate.station!==anchor.station)
    if(score<best){
      selected=candidate
      best=score
    }
  }
  if(!selected)throw Error('No opposing case on a separate route.')
  return selected
}

export function chosenStop(record,departure){
  if(record.phase==='baseline')return departure.base
  const {trial,regression}=record
  if(trial.totals.decisions!==regression.decisions || trial.totals.changed!==record.rows.length ||
     trial.totals.gains!==regression.gains || trial.totals.losses!==regression.losses)
    throw Error('The live trial differs from the archived decisions.')
  if(record.phase==='inherited' && !trial.restored)return departure.alternative
  if(record.phase==='revoked' && trial.restored && trial.revoked_sha256===trial.baseline_sha256 &&
      trial.totals.restored===regression.decisions)return departure.base
  throw Error('Could not verify the successor state.')
}
