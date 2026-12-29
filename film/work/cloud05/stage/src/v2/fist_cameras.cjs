// Match the low, rear three-quarter cut. Keep a separate wide angle on
// the shoulder and wrist even after the original cuts to the launch.
module.exports=async p=>p.evaluate(()=>{
  const {r,scene,cam,controls,skin,section}=actorStage
  const panel=document.createElement('canvas');panel.width=1204;panel.height=734
  const g=panel.getContext('2d',{alpha:false})
  const sky=g.createLinearGradient(0,0,0,734);sky.addColorStop(0,'#b9cedd');sky.addColorStop(.53,'#eef3f3');sky.addColorStop(1,'#cedee8')
  g.imageSmoothingEnabled=true;g.imageSmoothingQuality='high'
  const t=(n,a,b)=>{let v=Math.min(1,Math.max(0,(n-a)/(b-a)));return v*v*(3-2*v)}
  const pivot=controls.target.clone(),center=pivot.clone()
  r.setPixelRatio(1);r.setSize(1734,1056,false)
  controls.enableDamping=false
  function draw(x,y,w,h,alpha,beta,d,fov){
    let a=Math.PI*alpha/180,b=Math.PI*beta/180
    cam.aspect=w/h;cam.fov=fov;cam.updateProjectionMatrix()
    cam.position.set(Math.cos(a)*Math.cos(b),Math.sin(b),Math.sin(a)*Math.cos(b)).multiplyScalar(d).add(pivot)
    cam.lookAt(pivot);cam.updateMatrixWorld(true)
    let u=Math.round(x*1.44),v=Math.round(y*1.44),sx=Math.round(w*1.44),sy=Math.round(h*1.44)
    r.setViewport(u,1056-v-sy,sx,sy);r.setScissor(u,1056-v-sy,sx,sy);r.setScissorTest(true)
    r.render(scene,cam)
    g.drawImage(r.domElement,u,v,sx,sy,x,y,w,h)
    r.setScissorTest(false)
  }
  window.shoot=n=>{
    actorStage.chooseFrame(n)
    if(actorStage.f!==n)throw Error('unexpected frame '+actorStage.f)
    g.fillStyle=sky;g.fillRect(0,0,1204,734)
    let launch=t(n,3225,3233)
    const {st,n:num}=skin.handRanges[1],v=skin.body.geometry.attributes.position.array
    let x=0,y=0,z=0
    for(let i=3*st;i<3*(st+num);i+=3){x+=v[i];y+=v[i+1];z+=v[i+2]}
    center.set(z/num,y/num+.025,x/num)
    const onset=t(n,2975,3024)
    pivot.copy(section.bed.position).add({x:1.075,y:.076,z:.207})
    pivot.lerp(center,.10*(1-onset)+.91*t(n,3225,3232))
    // Match the closeup's lateral camera drift and late push in. These
    // are camera offsets only. Neither the wrist nor its clock is retimed.
    const horizontal=.052*(1-t(n,2996,3035))+.004*(1-t(n,3028,3040))
    const approach=t(n,3044,3132)
    const vertical=.026*t(n,2998,3017)-.021*t(n,3017,3031)-.029*(1-t(n,2991,3008))+.014*approach
    const a=146.2+1.3*onset+10.9*launch
    pivot.x+=horizontal*Math.sin(a*Math.PI/180)
    pivot.z-=horizontal*Math.cos(a*Math.PI/180)
    pivot.y+=vertical*(1-launch)
    draw(0,0,580,734,a,7.65+6*launch,.485-.05*approach+.158*launch,32)
    // The other view stays wide enough to see the elbow and planted boot.
    let settle=t(n,2975,3040),release=t(n,3219,3233)
    pivot.set(-.356,-.309-.056*settle+.048*release,.025)
    draw(580,0,624,330,64-13*settle+32*release,9+3.6*settle+5*release,2.563+.31*(1-settle)+.57*release,33)
    return panel.toDataURL('image/jpeg',.984).split(',')[1]
  }
})

