import * as T from 'three'

// Compact fallback for the detailed suit. The same production capture feeds
// the animated wrist, knuckle, shoulder, knee, toe and cloak samples.
const V=T.Vector3
const cloth=c=>new T.MeshStandardMaterial({color:c,roughness:.8,side:T.DoubleSide})
export function capturedFigure({actors,scene,head,data,decode,q}){
  if(!data?.cloth)return null
  const {first,end}=data
  const frames=new Map(data.frames?.map((x,i)=>[x,i]))
  const tracks=Object.entries(data.tracks).map(([key,value])=>[key,decode(value,Int16Array)])
  const coat=decode(data.cloth,Int16Array)
  const body=new T.Group()
  actors.add(body);body.visible=false
  const skin=cloth(0xe5ac85),navy=cloth(0x133954),dark=cloth(0x102f46),boot=cloth(0x932820)
  const cape=cloth(0xba2627),thread=cloth(0xe2ab50)
  const pose={}
  for(const [key] of tracks)pose[key]=new V()
  function model(g,material){
    const mesh=new T.Mesh(g,material);body.add(mesh);return mesh
  }
  function sweep(rings,material,steps=14){
    const coords=[],ids=[]
    rings.forEach(([y,rx,rz],i)=>{
      for(let j=0;j<steps;j++){
        const a=2*Math.PI*j/steps
        coords.push(Math.cos(a)*rx,y,Math.sin(a)*rz)
        if(i){
          const n=i*steps+j,m=i*steps+(j+1)%steps
          ids.push(n-steps,n,m,m,m-steps,n-steps)
        }
      }
    })
    const g=new T.BufferGeometry()
    g.setAttribute('position',new T.Float32BufferAttribute(coords,3))
    g.setIndex(ids);g.computeVertexNormals()
    return model(g,material)
  }
  const axial=[]
  function limb(a,b,r,s,m,flatten=1){
    const part=sweep([[-.09,.07,.07],[-.028,.86,.86],[.15,1,1],[.36,.97,.94],
      [.71,s/r+.065,s/r+.05],[.98,s/r,s/r],[1.064,.1,.1]].map(([t,h,w])=>[t,r*h,r*w*flatten]),m)
    axial.push([part,a,b]);return part
  }
  const torso=sweep([[-.1,.04,.04],[-.045,.101,.14],[.11,.126,.172],[.27,.114,.157],
    [.46,.113,.149],[.62,.134,.178],[.79,.153,.219],[.95,.146,.24],[1.045,.113,.207],
    [1.13,.082,.125],[1.16,.064,.07]],navy,26)
  const neck=limb('Neck','Head',.079,.069,skin)
  const skull=head.clone()
  body.add(skull)
  const crest=model(new T.OctahedronGeometry(1),thread)
  crest.scale.set(.017,.065,.099)
  const soles=[]
  const jointBall=new T.SphereGeometry(1,10,8)
  for(let side of ['.L','.R']){
    const upper=limb('Shoulder'+side,'Elbow'+side,.087,.052,navy)
    limb('Elbow'+side,'Wrist'+side,.059,.035,navy)
    limb('Thigh'+side,'Knee'+side,.105,.066,navy)
    const shin=limb('Knee'+side,'Ankle'+side,.069,.043,dark)
    const cuff=limb('Knee'+side,'Ankle'+side,.076,.054,boot)
    const attr=cuff.geometry.attributes.position
    for(let j=0;j<attr.count;j++)attr.setY(j,.37+.63*attr.getY(j))
    attr.needsUpdate=true;cuff.geometry.computeVertexNormals()
    const sole=sweep([[-.30,.012,.014],[-.23,.043,.049],[.04,.062,.063],[.43,.045,.064],
      [.8,.038,.064],[.97,.026,.049],[1,.014,.028]],boot)
    const palm=model(jointBall,skin)
    palm.scale.set(.041,.07,.023)
    soles.push([side,sole,palm])
    for(const name of ['Index','Middle','Ring','Little','Thumb']){
      const r=name==='Thumb'?.014:name==='Little'?.009:.011
      limb('Wrist'+side,name+'0'+side,.02,r*1.26,skin)
      for(let i=1;i<=3;i++)limb(name+(i-1)+side,name+i+side,r*(1.21-.09*i),r*(1.1-.1*i),skin)
    }
  }
  const g=new T.BufferGeometry(),ids=[]
  const v=new T.BufferAttribute(new Float32Array(17*20*3),3)
  g.setAttribute('position',v)
  for(let i=1;i<17;i++)for(let j=1;j<20;j++){
    const n=i*20+j;ids.push(n-21,n-20,n,n-21,n,n-1)
  }
  g.setIndex(ids)
  const silk=model(g,cape);silk.frustumCulled=false
  const a=new V(),b=new V(),c=new V(),matrix=new T.Matrix4(),up=new V(0,1,0)
  function align(mesh,from,to,front){
    mesh.position.copy(from)
    b.copy(to).sub(from)
    mesh.scale.y=b.length()
    b.normalize()
    if(!front){mesh.quaternion.setFromUnitVectors(up,b);return}
    c.crossVectors(front,b).normalize()
    a.crossVectors(b,c).normalize()
    mesh.quaternion.setFromRotationMatrix(matrix.makeBasis(a,b,c))
  }
  let last=null
  return ({f,eye,scale,visible,cutaway})=>{
    const active=visible&&f>=first&&f<end&&(!frames.size||frames.has(Math.floor(f)))
    body.visible=active
    if(!active)return false
    const where=cutaway?actors:scene
    if(body.parent!==where)where.add(body)
    body.scale.setScalar(scale);body.position.copy(eye)
    if(last===f)return true
    last=f
    const lo=frames.get(Math.floor(f))??Math.floor(f-first),hi=Math.min(lo+1,(frames.size||end-first)-1),t=f-Math.floor(f)
    const sample=(array,i,stride=3)=>array[lo*stride+i]*(1-t)+array[hi*stride+i]*t
    for(const [name,array] of tracks)pose[name].set(sample(array,0),sample(array,1),sample(array,2)).multiplyScalar(.0001)
    // Older compact captures placed the head at the optical pivot even on
    // a steep downward look. Bound only this proxy's neck to anatomical
    // length; never alter the recorded eye, spine, limbs or full suit.
    pose.Head.sub(pose.Neck).clampLength(0,.177).add(pose.Neck)
    for(const [part,start,stop] of axial)align(part,pose[start],pose[stop])
    align(torso,pose.Hip,pose.Chest,pose.Front)
    const i=Math.round(f)*24
    skull.position.copy(pose.Head)
    skull.rotation.set(-q[i+6],-q[i+4],q[i+5],'YZX')
    crest.position.copy(pose.Chest).addScaledVector(pose.Front,.149).addScaledVector(pose.Up,-.066)
    crest.quaternion.copy(torso.quaternion)
    for(const [side,sole,palm] of soles){
      align(sole,pose['Ankle'+side],pose['Toe'+side],pose['SoleNormal'+side])
      palm.position.copy(pose['Palm'+side])
      b.copy(pose['PalmForward'+side]).normalize()
      c.copy(pose['PalmNormal'+side]).normalize()
      a.crossVectors(b,c).normalize()
      palm.quaternion.setFromRotationMatrix(matrix.makeBasis(a,b,c))
    }
    for(let i=0;i<v.array.length;i++)v.array[i]=sample(coat,i,v.array.length)*.000125
    v.needsUpdate=true;g.computeVertexNormals()
    return true
  }
}
