import {streetLeg,pathPose,smooth} from './replay.js'

// A branch ends at one proposed stop. Its clock represents a fraction of the
// animation, so different distances can be compared at the same progress.
export function branch(city,index,code){
  const {stops}=city
  if(!Number.isInteger(index) || index<0 || index>=stops.length-1)
    throw new RangeError('Expected a departure on this route')
  const destination=stops.findIndex(stop=>stop.code===code)
  if(destination<=index)throw new RangeError('Expected an unvisited stop on this route')

  // Detach the endpoints from the source stops and their decision metadata.
  const point=({x,z})=>({x,z})
  const {path,distances}=streetLeg(point(stops[index]),point(stops[destination]))
  function pose(progress){
    if(!Number.isFinite(progress))throw new RangeError('Expected finite playback progress')
    return pathPose(path,distances,smooth(Math.max(0,Math.min(1,progress))))
  }
  return {code,path,pose}
}
