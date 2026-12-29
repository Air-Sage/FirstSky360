import * as T from 'three'

// Joint framing for the three arcs. All heights are measured from the eye
// to the production snow grid at the same X and Z, never a stage origin.
export function jumpStudy({data,decode,q,points,set,scene,line,pin}){
  if(!data)return null
  const f0=data.first,levels=decode(data.heights)
  const height=f=>levels[f-f0]
  const starts=[1269,1321,1378,1462]
  const peaks=data.apex||starts.slice(0,3).map((left,j)=>{
    let top=left
    for(let i=left+1;i<starts[j+1];i++)if(height(i)>height(top))top=i
    return top
  })
  const base=f=>set.wpos(q[24*f],q[24*f+1]-height(f),q[24*f+2])
  const markers=[],traces=[]
  // A longitudinal cut removes the foreground bank only when the whole
  // trio is in profile. Use the actual elevations along each cut edge.
  const lips=[-1,1].map(sign=>{
    const idx=set.x.reduce((best,x,i)=>Math.abs(x-18*sign)<Math.abs(set.x[best]-18*sign)?i:best,0)
    const p=[],faces=[],colors=[]
    for(let i=0;i<set.z.length;i++){
      const y=set.h[i*set.x.length+idx]
      const z=set.z[i]
      for(let k=0;k<3;k++){
        p.push(z,k===0?y:k===1?y-2.5:-850,set.x[idx]-sign*.08)
        colors.push(...(k===0?[.66,.83,.9]:k===1?[.42,.63,.7]:[.041,.141,.22]))
        if(i*k){
          const n=3*i+k
          faces.push(n-4,n-3,n,n-4,n,n-1)
        }
      }
    }
    const g=new T.BufferGeometry()
    g.setAttribute('position',new T.Float32BufferAttribute(p,3))
    g.setAttribute('color',new T.Float32BufferAttribute(colors,3))
    g.setIndex(faces)
    const wall=new T.Mesh(g,new T.MeshBasicMaterial({vertexColors:true,side:T.DoubleSide}))
    set.group.add(wall);wall.visible=false
    const plane=new T.Plane(new T.Vector3(0,0,-sign),sign*(set.off.z+set.x[idx]*set.scale)+.000003)
    return {sign,wall,plane}
  })
  // The ballistic apex and the maximum clearance can differ by several
  // frames over a crevasse. Anchor the dimension to the launch elevation,
  // and reserve the live height readout for the actual ground under the eye.
  for(const [j,f] of peaks.entries()){
    const top=points[f],bottom=top.clone(),start=base(starts[j])
    bottom.y=start.y
    const span=data.distances[j],rise=(top.y-start.y)/set.scale
    const drop=line([bottom,top],0x17606c,1.15,true,1,.74)
    drop.material.dashSize=3.1*set.scale
    drop.material.gapSize=2.2*set.scale
    traces.push(drop)
    const foot=new T.Vector3(4.5*set.scale,0,0)
    traces.push(line([bottom.clone().sub(foot),bottom.clone().add(foot)],0x136171,2,false,1,.84))
    const label=pin('<b><i>跨度 </i>'+Math.round(span)+' m</b><span>高 '+Math.round(rise)+' m</span>',top,f,true)
    label.peak=true
    label.el.classList.add('apex')
    label.el.title='第'+(j+1)+'跳，水平跨度 '+span.toFixed(1)+' m，顶点视点高出起跳面 '+rise.toFixed(1)+' m。F'+f+' 当前离地 '+height(f).toFixed(1)+' m'
    label.el.dataset.apex=String(f);label.el.dataset.span=String(span)
    markers.push(label)
  }
  const limits=new T.Box3().setFromPoints([...points.slice(f0,1471),...peaks.map(base)])
  limits.expandByScalar(7*set.scale)
  const live=line([points[f0],base(f0)],0x037f8c,2,false,3,.78)
  live.frustumCulled=false
  for(const layer of [...traces,live])layer.visible=false
  function draw(f,mode,cam,renderer){
    const active=f>=f0&&f<=1470
    for(const {sign,wall,plane} of lips){
      wall.visible=active&&mode==='local'&&sign*(cam.position.z-set.off.z)>22*set.scale
      if(wall.visible)renderer.clippingPlanes=[plane]
    }
    for(const layer of traces)layer.visible=active&&mode==='local'
    live.visible=active&&(mode==='local'||mode==='follow')
    if(live.visible){
      const g=live.geometry.attributes.instanceStart.data
      points[f].toArray(g.array,0);base(f).toArray(g.array,3);g.needsUpdate=true
    }
  }
  return {height,peaks,markers,limits,draw}
}
