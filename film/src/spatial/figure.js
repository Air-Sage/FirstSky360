import * as T from 'three'

// Articulated maquette. The parent transform is the eye, not the hips.
// Units are metres. At full scale the eye is 1.77 m above the boot sole.
export function figure(actors,scene){
  const group=(parent,x=0,y=0,z=0)=>{
    const g=new T.Group();parent.add(g);g.position.set(x,y,z);return g
  }
  const rig=group(actors),body=group(rig),head=group(body),bones=[]
  const cloth=(color,roughness=.74)=>new T.MeshStandardMaterial({color,roughness,side:T.DoubleSide})
  const ink=cloth(0x184268),panel=cloth(0x10283e),high=cloth(0x286889),
      leather=cloth(0xa61f21,.45),red=cloth(0xdc3026),flesh=cloth(0xe1ad87),hair=cloth(0x241f20),gold=cloth(0xe3aa50,.36)
  const orb=new T.SphereGeometry(1,14,11)
  function ellipse(p,m,x,y,z,h,w,d){
    const s=new T.Mesh(orb,m);s.position.set(x,y,z);s.scale.set(h,w,d);p.add(s);return s
  }
  function mesh(p,m,v,ids){
    const g=new T.BufferGeometry()
    g.setAttribute('position',new T.Float32BufferAttribute(v,3))
    g.setIndex(ids);g.computeVertexNormals()
    const s=new T.Mesh(g,m);p.add(s);return s
  }
  // Every section is height, anterior radius, lateral radius, anterior offset.
  function shell(p,m,levels,n=18){
    const v=[],ids=[]
    levels.forEach(([y,rx,rz,dx=0],j)=>{
      for(let i=0;i<n;i++){
        const t=i*2*Math.PI/n
        v.push(dx+rx*Math.cos(t),y,rz*Math.sin(t))
        if(j){
          const l=j*n+i,r=j*n+(i+1)%n
          ids.push(l-n,r-n,l,r-n,r,l)
        }
      }
    })
    return mesh(p,m,v,ids)
  }
  // Smooth hair silhouette, angular jaw, unobtrusive face in a neutral finish.
  shell(head,flesh,[[.09,.01,.01,-.024],[.067,.094,.079,-.01],[.022,.104,.085,-.006],[-.047,.095,.079,.004],[-.097,.079,.067,.014],[-.127,.044,.038,.04],[-.13,0,0,.05]])
  shell(head,hair,[[.123,0,0,-.017],[.109,.072,.061,-.014],[.068,.116,.087,-.017],[.044,.113,.09,-.016],[.006,.088,.082,-.042],[-.077,.052,.065,-.06],[-.1,0,0,-.077]])
  ellipse(head,hair,.054,.075,.017,.054,.038,.067).rotation.x=-.36
  ellipse(head,flesh,.093,-.022,0,.022,.027,.016).rotation.z=.24
  shell(body,flesh,[[-.059,.069,.069,-.05],[-.151,.083,.084,-.056],[-.19,.1,.109,-.06]])
  shell(body,ink,[[-.111,.036,.046,-.073],[-.151,.097,.167,-.074],[-.2,.125,.231,-.068],[-.288,.153,.232,-.047],[-.365,.146,.219,-.052],[-.427,.127,.197,-.072],[-.6,.115,.151,-.077],[-.693,.127,.162,-.08],[-.758,.136,.179,-.085],[-.851,.092,.169,-.075],[-.886,0,0,-.078]])
  shell(body,panel,[[-.613,.119,.159,-.076],[-.636,.123,.157,-.076],[-.68,.129,.166,-.078]])
  ellipse(body,gold,.052,-.649,0,.012,.026,.049)
  const badge=(m,x,w)=>mesh(body,m,
    [x,-.244,-w*.68,x,-.244,w*.68,x+.009,-.289,w,x-.009,-.407,0,x+.009,-.289,-w,x+.019,-.299,0],
    [0,1,5,1,2,5,2,3,5,3,4,5,4,0,5])
  badge(gold,.101,.124)
  const crest=badge(red,.105,.124);crest.scale.set(1,.86,.86);crest.position.y=-.041
  for(let side of [-1,1]){
    ellipse(head,flesh,-.016,-.022,.083*side,.018,.034,.014)
    ellipse(head,hair,.089,.004,.041*side,.006,.006,.022).rotation.y=.21*side
    ellipse(body,red,-.118,-.162,side*.166,.094,.04,.083)
    const arm=group(body,-.068,-.227,side*.238)
    shell(arm,ink,[[.078,.01,.009],[.046,.076,.071],[-.012,.092,.082],[-.089,.079,.069],[-.161,.077,.065,.012],[-.212,.067,.062,.015],[-.309,.052,.051],[-.34,.022,.024]])
    const elbow=group(arm,0,-.307)
    shell(elbow,ink,[[.034,.032,.036],[-.015,.062,.063],[-.089,.064,.061,.009],[-.163,.051,.047],[-.262,.036,.035]])
    shell(elbow,high,[[-.19,.052,.048],[-.25,.04,.042],[-.271,.04,.039]])
    ellipse(elbow,flesh,.003,-.317,0,.051,.078,.047)
    ellipse(elbow,flesh,.042,-.301,-side*.019,.021,.046,.024)
    const leg=group(body,-.083,-.792,side*.094)
    shell(leg,ink,[[.048,.097,.082],[-.023,.114,.097],[-.145,.108,.093,.009],[-.231,.098,.083,.013],[-.341,.077,.072,.006],[-.413,.065,.063,.007],[-.442,.026,.029]])
    const shin=group(leg,0,-.416)
    shell(shin,ink,[[.059,.034,.036],[0,.069,.063],[-.087,.075,.067,-.011],[-.16,.076,.069,-.012],[-.23,.065,.06,-.013]])
    shell(shin,leather,[[-.148,.078,.07,-.012],[-.21,.072,.063,-.013],[-.358,.047,.049],[-.431,.055,.052],[-.493,.061,.065],[-.515,0,0]])
    const foot=group(shin,0,-.432)
    shell(foot,leather,[[.019,.05,.047],[0,.072,.057,.015],[-.055,.129,.064,.066],[-.09,.141,.067,.077],[-.118,.138,.066,.076],[-.12,0,0,.07]])
    bones.push({side,arm,elbow,leg,shin,foot})
  }
  // Cascaded panels share the fold profile at each joint. The scarf edge
  // is scalloped rather than a stack of solid, constant-width slabs.
  const cloak=group(body,-.187,-.158),tails=[]
  let parent=cloak,folds=[],index=[]
  for(let i=0;i<5;i++){
    const tail=group(parent,0,i?-.279:0),v=[],ids=[]
    for(let j=0;j<=4;j++)for(let k=0;k<=26;k++){
      const u=k/13-1,t=(i+j/4)/5
      const wide=.207+.214*Math.pow(t,.79)
      const fold=Math.cos(u*10.7+t*3.6)*(.02+.011*t)+.012*Math.cos(u*19-t*2.7)
      const hem=Math.max(0,(t-.9)*10)*(.088*u*u+.017*Math.cos(9*u))
      v.push(fold-.015-.048*(1-u*u),-.279*j/4+hem,u*wide)
      const n=j*27+k
      if(j*k)ids.push(n-28,n-27,n,n-28,n,n-1)
    }
    const base=i*4*27
    for(let id of ids)index.push(id+base)
    folds.push(v);tails.push(tail);parent=tail
  }
  const fabric=mesh(cloak,red,Array(21*27*3).fill(0),index)
  fabric.frustumCulled=false
  const matrix=new T.Matrix4(),vertex=new T.Vector3()
  function drape(chain){
    matrix.identity()
    const p=fabric.geometry.attributes.position
    for(let i=0;i<5;i++){
      chain[i].updateMatrix();matrix.multiply(chain[i].matrix)
      for(let j=0;j<(i===4?5:4)*27;j++){
        vertex.fromArray(folds[i],j*3).applyMatrix4(matrix)
        p.setXYZ(i*108+j,vertex.x,vertex.y,vertex.z)
      }
    }
    p.needsUpdate=true;fabric.geometry.computeVertexNormals()
  }
  drape(tails)
  const air=new T.BufferGeometry(),v=[],c=[]
  for(let side of [-1,1])for(let j=0;j<3;j++)for(let i=0;i<12;i++)for(let u of [i/12,(i+1)/12]){
    v.push(-.1+.061*j-.176*u,-.39-(4.35-.72*j)*u,side*(.295+.083*j+.34*u))
    c.push(.35+.17*j,.74+.09*j,.93,Math.pow(1-u,1.26)*.72)
  }
  air.setAttribute('position',new T.Float32BufferAttribute(v,3))
  air.setAttribute('color',new T.Float32BufferAttribute(c,4))
  const wake=new T.LineSegments(air,new T.LineBasicMaterial({transparent:true,vertexColors:true,depthWrite:false}))
  body.add(wake)
  const halo=new T.Mesh(new T.RingGeometry(.77,.91,48),new T.MeshBasicMaterial({color:0xf65123,transparent:true,depthWrite:false,depthTest:false,side:T.DoubleSide}))
  halo.renderOrder=8;actors.add(halo)
  const shadow=new T.Mesh(new T.PlaneGeometry(2,2),new T.ShaderMaterial({transparent:true,depthWrite:false,polygonOffset:true,polygonOffsetFactor:-2,
    vertexShader:'varying vec2 u;void main(){u=position.xy;gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}',
    fragmentShader:`varying vec2 u;uniform float alpha;
    void main(){float d=dot(u,u);gl_FragColor=vec4(.016,.047,.094,alpha*(.27*exp(-d*5.)+.31*exp(-d*17.)));
      #include <colorspace_fragment>
    }`,uniforms:{alpha:{value:0}}}))
  shadow.renderOrder=0;scene.add(shadow)
  return {rig,body,bones,tails,cloak,halo,head,shadow,drape,wake}
}
