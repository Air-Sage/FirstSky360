// Shared acceptance checks for the standalone page and the review iframe.
// Reconstruct joint positions from the baked animation, independently of
// the HUD labels. The maximum pit depth and the two heights at the stop
// are different measurements.
const assert=require('node:assert/strict')

module.exports=async function checkLanding(pane){
  const m=await pane.evaluate(()=>{
    const {keys,bones,stages,score}=window.FlightData
    const decode=(s,T=Float32Array)=>new T(Uint8Array.from(atob(s),c=>c.charCodeAt(0)).buffer)
    const q=decode(keys),tracks={}
    function joint(name,f){
      const a=tracks[name]??=decode(bones.tracks[name],Int16Array)
      const i=3*bones.frames.indexOf(f)
      return [0,1,2].map(k=>q[f*24+2-k]+a[i+k]*.0001)
    }
    const drift=(name,start,end)=>{
      let worst=0
      const [z,,x]=joint(name,start)
      for(let f=start;f<=end;f++){
        const p=joint(name,f)
        worst=Math.max(worst,Math.hypot(p[0]-z,p[2]-x))
      }
      return worst
    }
    const {depth,stopGap,stopDrop,eyeDrop}=document.querySelector('#viewer').dataset
    return {
      depth:+depth,gap:+stopGap,drop:+stopDrop,eye:+eyeDrop,
      stopY:q[2016*24+1],stopZ:q[2016*24+2],shift:window.FlightData.origins?.polarZ||0,
      hip:drift('Hip',2016,2058),planted:drift('Palm.R',2107,2232),
      fingertip:joint('Middle3.R',2084),palm:joint('Palm.R',2107),
      stages:stages.filter(p=>p.f>=2016&&p.f<=2305).map(p=>[p.f,p.label]),
      lift:score.actions.find(([f])=>f===2058)?.[1],
      button:document.querySelector('#watchBasin').textContent
    }
  })
  console.log('Impact and recovery',m)
  assert.deepEqual(m.stages,[[2016,'贴沿缓气'],[2047,'伸手探沿'],[2107,'右手扣沿'],[2232,'双掌撑起'],[2305,'提膝站起']])
  assert.equal(m.button,'看起身')
  assert.equal(m.lift,'抬起右臂')
  assert(Math.abs(m.depth-2.4)<.05&&m.drop>0&&m.drop<m.depth-.5)
  assert(m.gap>0&&m.gap<.75&&Math.abs(m.gap-(2527.836+m.shift-m.stopZ))<.002)
  assert(m.eye>0&&m.eye<.65&&m.eye<m.drop&&Math.abs(m.eye-(280-m.stopY))<.02)
  assert(m.hip<.2,'the lower body must stay at the rim until the reach')
  assert(m.fingertip[1]>279.94&&m.fingertip[0]>2527.7+m.shift,'the fingers must emerge at the lip')
  assert(m.palm[0]>2527.8+m.shift&&Math.abs(m.palm[1]-280)<.08&&m.planted<.035,'planted palm slid on the rim')
  return m
}
