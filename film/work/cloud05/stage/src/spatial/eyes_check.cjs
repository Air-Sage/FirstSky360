// From film/, NODE_PATH=/path/to/node_modules node src/spatial/eyes_check.cjs
// Compare an independent ray from theater/player.js and m_0base.metal with
// the actual THREE camera. The centre alone cannot catch an inverted roll.
const fs = require('node:fs'), assert = require('node:assert/strict')
const {PerspectiveCamera, Vector3} = require('three')
const {sin,cos,PI} = Math
function native(x,y,z,a,b,u,v,r) {
  // Local pixel coordinates in player.js with +Z looking into the panorama.
  const depth=z*cos(b)-y*sin(b), h=y*cos(b)+z*sin(b)
  const X=x*cos(a)+depth*sin(a), Z=depth*cos(a)-x*sin(a)
  // m_0base.metal look().
  const X1=X*cos(r)-h*sin(r), Y1=X*sin(r)+h*cos(r)
  const Y2=Y1*cos(v)+Z*sin(v), Z2=Z*cos(v)-Y1*sin(v)
  return [Z2*cos(u)-X1*sin(u),Y2,X1*cos(u)+Z2*sin(u)]
}
;(async()=>{
  const {aimEye}=await import('./eyes.mjs')
  const c=new PerspectiveCamera(86,1,.005,200)
  const vec=new Vector3()
  const turns=[[0,0],[90,0],[-90,0],[180,0],[0,90],[0,-90],[134,-51],[-146,78]].map(([a,b])=>[a*PI/180,b*PI/180])
  const basis=[[0,0,1],[0,1,0],[1,0,0]]
  const stats=[]
  for(const [name,n] of [['path',4881],['path_insert',4977]]){
    const p=fs.readFileSync('work/'+name+'.bin')
    assert.equal(p.length,2*n*24*4)
    let max=0,count=0
    for(let i=0;i<2*n;i++){
      const index=i*96+16
      const yaw=p.readFloatLE(index),pitch=p.readFloatLE(index+4),roll=p.readFloatLE(index+8)
      for(const [a,b] of turns){
        aimEye(c,yaw,pitch,roll,a,b)
        for(const [x,y,z] of basis){
          vec.set(x,y,-z).applyQuaternion(c.quaternion)
          const [X,Y,Z]=native(x,y,z,a,b,yaw,pitch,roll)
          max=Math.max(max,Math.hypot(vec.x-X,vec.y-Y,vec.z-Z))
          count++
        }
      }
    }
    assert(max<1e-12, name+' maximum unit-vector error '+max)
    stats.push({name,frames:n,halfSteps:2*n,rays:count,worstDegrees:2*Math.asin(max*.5)*180/PI})
  }
  console.log('PASS',JSON.stringify(stats))
})().catch(e=>{console.error(e);process.exitCode=1})
