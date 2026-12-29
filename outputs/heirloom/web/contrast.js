// Project the evidence only after an isolated trial. No city coordinates or
// recorded choices are available to the recipient making the switch.
export function compareCues(a,b,names){
  const left=BigInt(a.flags),right=BigInt(b.flags)
  return names.flatMap((name,i)=>{
    const bit=1n<<BigInt(i)
    return ((left^right)&bit)?[{name,left:!!(left&bit),right:!!(right&bit)}]:[]
  })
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
