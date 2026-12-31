// No transcript, stop codes, model weights or route history enter this worker.
self.onmessage=({data:{packet,matrix,priority}})=>{
 const n=matrix.length-1
 if(priority!==false||n<2||n>5||matrix.some((row,i)=>row.length!==n+1||
   row.some((v,j)=>!(j===0&&i>0&&v===null)&&(!Number.isSafeInteger(v)||v<0||v>=2**31))))
   return postMessage(null)
 const goal=packet?.objective||'nearest'
 if(packet && (!['finish','nearest'].includes(goal)||packet.schema!=='heirloom.finish/1'||
   packet.max_stops!==5||packet.time_unit!=='tenths of a second'||packet.return_to_depot!==false||
   packet.fallback!=='ask'||packet.requires?.join()!=='matrix,no_priority,no_windows'))return postMessage(null)
 let best=null
 function tryOrder(current,remaining,path,cost){
   if(!remaining.length){if(!best||cost<best.cost)best={path,cost};return}
   const next=goal==='finish'?remaining:[remaining.reduce((a,b)=>matrix[current][a]<=matrix[current][b]?a:b)]
   for(const v of next)tryOrder(v,remaining.filter(x=>x!==v),[...path,v],cost+matrix[current][v])
 }
 tryOrder(0,Array.from({length:n},(_,j)=>j+1),[],0)
 postMessage(best)
}
