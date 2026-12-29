
// This export runs the actual trajectory table at a film frame, without a
// video clock. The studio crop and the 16:9 movie share one WebGL draw.
{
  const make=(w,h)=>{const c=document.createElement('canvas');c.width=w;c.height=h;return c}
  const big=make(1920,1080),small=make(1120,772),board=make(1920,1080)
  const wide=big.getContext('2d',{alpha:false}),narrow=small.getContext('2d',{alpha:false}),sheet=board.getContext('2d',{alpha:false})
  const ink='#172833',dim='#506772',stroke='#cad7da',red='#d94d21',teal='#275965'
  const face='"PingFang SC","Helvetica Neue",sans-serif'
  const mono='"SF Mono",Menlo,monospace'
  function label(g,t,x,y,size,fg=ink,weight=500,align='left',font=face){
    g.font=weight+' '+size+'px '+font
    g.textAlign=align;g.textBaseline='middle';g.fillStyle=fg;g.fillText(t,x,y)
    return g.measureText(t).width
  }
  function rect(g,x,y,w,h,r,fill,edge){
    g.beginPath();g.roundRect(x,y,w,h,r);g.fillStyle=fill;g.fill()
    if(edge){g.lineWidth=1;g.strokeStyle=edge;g.stroke()}
  }
  function line2(g,a,b,c,d,color,width,dash=[]){
    g.beginPath();g.moveTo(a,b);g.lineTo(c,d);g.lineCap='round'
    g.strokeStyle=color;g.lineWidth=width;g.setLineDash(dash);g.stroke();g.setLineDash([])
  }
  function ring(g,x,y,r,color,width,fill){
    g.beginPath();g.arc(x,y,r,0,Math.PI*2)
    if(fill){g.fillStyle=fill;g.fill()}
    if(width){g.strokeStyle=color;g.lineWidth=width;g.stroke()}
  }
  function project(p){
    let u=p.clone().project(cam)
    return [(u.x+1)*960,(1-u.y)*540]
  }
  function stageTag(g,x,y,id,name,active){
    const ww=74+name.length*24
    g.save()
    g.shadowColor='rgba(27,53,65,.12)';g.shadowBlur=9;g.shadowOffsetY=3
    rect(g,x-ww/2,y-23,ww,46,9,active?ink:'#fffffff5')
    g.restore()
    label(g,fmt(id),x-ww/2+14,y+1,20,active?'#ffa47c':'#6b818c',600,'left',mono)
    label(g,name,x-ww/2+50,y+1,23,active?'#fff':ink,600)
  }
  const peakTags=[[1817,'失速'],[3439,'越峰']]
  const maxLog=Math.log1p(Math.max(...speed))
  const logV=speed.map(v=>Math.log1p(Math.max(0,v))/maxLog)
  const top=()=>{
    const g=wide
    g.fillStyle='#fafcfc';g.fillRect(0,0,1920,116)
    g.save();g.translate(55,37);g.scale(1.42,1.42);g.lineWidth=2.15;g.strokeStyle=red;g.lineJoin='round'
    g.stroke(new Path2D('M1 24 14 7l8 9L35 2l-11 26-10-11-6 9Z M9 30 14 25 20 32'));g.restore()
    label(g,'初次飞行',129,63,37,ink,650)
    line2(g,309,43,309,80,stroke,2)
    label(g,'全局轨迹',336,64,30,dim,550)
    for(const [i,txt] of ['已走轨迹','后续轨迹','切场跳转'].entries()){
      const off=692+175*i
      line2(g,off,65,off+39,65,[red,'#df9b6c','#607f91'][i],[5.6,4,3.4][i],i===2?[8,7]:[])
      label(g,txt,off+54,65,23,dim,500)
    }
    label(g,'F '+fmt(f,4),1442,64,24,dim,500,'left',mono)
    label(g,tc(f),1866,64,35,ink,600,'right',mono)
    line2(g,56,116,1864,116,stroke,1.4)
  }
  // The film has hard geographic cuts. Keep the chart on the original
  // clock. Never draw an invented velocity between adjacent sets.
  function chart(g,x,y,bw,bh,detailed){
    const px=i=>x+i*bw/last,py=i=>y+bh-logV[i]*(bh-5)
    const cx=px(f)
    g.save()
    for(let set of sets){
      const a=set.f,e=set.e-1
      const curve=new Path2D()
      curve.moveTo(px(a),py(a))
      for(let n=a+1;n<=e;n++)curve.lineTo(px(n),py(n))
      const area=new Path2D(curve)
      area.lineTo(px(e),y+bh);area.lineTo(px(a),y+bh);area.closePath()
      g.fillStyle='#d7e3e7';g.fill(area);g.lineWidth=1.65;g.strokeStyle='#78929f';g.stroke(curve)
      if(a<f){
        g.save();g.beginPath();g.rect(x-3,y-4,cx-x+3,bh+9);g.clip()
        g.fillStyle='#f6c7b0';g.fill(area);g.strokeStyle=red;g.lineWidth=2.1;g.stroke(curve);g.restore()
      }
      if(a)line2(g,px(a),y-1,px(a),y+bh,'#879eab',1,[3,5])
    }
    line2(g,x,y+bh,x+bw,y+bh,'#98adb5',1)
    if(detailed)for(let sec=0;sec<=180;sec+=30){
      const xx=px(sec*F)
      line2(g,xx,y+bh,xx,y+bh+6,'#899ba1',1.4)
      label(g,fmt(Math.floor(sec/60))+':'+fmt(sec%60),xx,y+bh+23,17,dim,500,sec===0?'left':'center',mono)
    }
    line2(g,cx,y-2,cx,y+bh,red,2.5)
    ring(g,cx,py(f),6.5,'white',2.5,red)
    g.restore()
  }
  function metrics(){
    const g=wide
    g.fillStyle='#fbfcfc';g.fillRect(0,875,1920,205)
    line2(g,0,875,1920,875,'#c7d4d9',1)
    const stage=stages[k]
    const v=atSpeed(f),high=jumping?jumps.height(f):q[24*f+1]
    rect(g,58,914,53,34,7,red)
    label(g,fmt(k+1),84,932,22,'white',650,'center',mono)
    label(g,sets[s].name,128,932,24,dim,500)
    label(g,stage.label,56,996,43,ink,650)
    line2(g,321,922,321,1027,stroke,1.5)
    const heights=meters(high).split(' ')
    for(let [x,title,num,units] of [[363,'模型估速',val(s,v),unit(s)],[635,jumping?'视点离地':'场内高度',heights[0],heights[1]]]){
      label(g,title,x,933,23,dim,500)
      const size=label(g,num,x-2,998,40,ink,600,'left',mono)
      label(g,units,x+size+10,1001,24,dim,500)
    }
    label(g,'对数速度',917,911,21,dim,500)
    label(g,'各场景独立等比缩放',1864,911,20,dim,500,'right')
    chart(g,919,934,945,78,true)
    let cue=window.globalCues.find(([a,b])=>f>=a&&f<b)
    if(cue){
      g.font='550 35px '+face
      let n=g.measureText(cue[2]).width+58
      rect(g,960-n/2,788,n,65,12,'#152732ea')
      label(g,cue[2],960,821,35,'white',550,'center')
    }
  }
  // The model in the profile is the very same posed mesh as in the overview.
  // Reproject it from the side on a cleared, scissored portion of the renderer
  // only after copying the main view. Do not change the film camera or rig.
  let profile=null
  const iconWidth=240
  const figure=make(iconWidth,iconWidth)
  const fg=figure.getContext('2d',{willReadFrequently:true})
  const profileCam=new T.OrthographicCamera()
  function stamp(g,x,y){
    if(g.globalAlpha<.002)return
    const model=suitPose.model,u=model.scale.x,r=3.04*u,pc=profileCam
    pc.left=pc.bottom=-r;pc.right=pc.top=r;pc.near=.02*u;pc.far=13*u
    if(s>0){
      pc.up.set(0,0,-1)
      pc.position.set(0,6.5*u,.02*u)
    }else{
      pc.up.set(0,1,0)
      pc.position.set(.62*u,.25*u,6.5*u)
    }
    pc.position.add(model.position)
    pc.lookAt(model.position);pc.updateProjectionMatrix()
    const v=gl.getViewport(new T.Vector4()),sc=gl.getScissor(new T.Vector4())
    const was=gl.getScissorTest()
    gl.setViewport(0,0,iconWidth,iconWidth);gl.setScissor(0,0,iconWidth,iconWidth)
    gl.setScissorTest(true)
    try{
      gl.render(actors,pc)
      fg.clearRect(0,0,iconWidth,iconWidth)
      fg.drawImage(A,0,A.height-iconWidth,iconWidth,iconWidth,0,0,iconWidth,iconWidth)
    }finally{
      gl.setScissorTest(was);gl.setScissor(sc);gl.setViewport(v)
    }
    const pixels=fg.getImageData(0,0,iconWidth,iconWidth).data
    let first=iconWidth,last=-1,left=iconWidth,right=-1
    for(let i=3;i<pixels.length;i+=4){
      if(pixels[i]<78)continue
      const col=(i>>2)%iconWidth,row=Math.floor(i/(4*iconWidth))
      first=Math.min(first,row);last=Math.max(last,row)
      left=Math.min(left,col);right=Math.max(right,col)
    }
    if(first>=last||first===0||left===0||last===iconWidth-1||right===iconWidth-1)throw Error('Empty or clipped pose at '+f)
    const base=last+1,size=152
    g.save();g.imageSmoothingQuality='high'
    g.shadowColor='#ffffffee';g.shadowBlur=3
    const top=y-12-size*base/iconWidth
    profile=[f,x,y,g.globalAlpha,x+size*(left/iconWidth-.5),top+size*first/iconWidth,
             x+size*((right+1)/iconWidth-.5),top+size*base/iconWidth]
    g.drawImage(figure,x-size*.5,top,size,size)
    g.restore()
  }
  // Keep the six terrain trays visible. Small changes in height get their
  // own calibrated axis without magnifying the route on the main map.
  function movement(g){
    const x=814,w=554,y=308
    const caption=(title,value)=>{
      label(g,title,623,222,24,teal,600)
      label(g,value,623,264,26,ink,600,'left',mono)
    }
    const tick=(u,yy,name,side='center')=>{
      line2(g,u,yy+5,u,y+8,'#96aeb6',1.5,[4,5])
      label(g,name,u,y+31,21,dim,500,side)
    }
    if(f<922){
      const a=distance[898],b=Math.min(a,distance[f])
      const p=n=>x+n/a*w
      g.save();g.globalAlpha=gate(922,898,f)
      caption('出舱步行',b.toFixed(1)+' m')
      line2(g,x,y-24,x+w,y-24,'#bdcfd4',6)
      line2(g,x,y-24,p(b),y-24,red,6)
      for(const [dist,name,side] of [[0,'舱内','left'],[distance[249],'舱门','center'],[a,'起跳点','right']]){
        line2(g,p(dist),y-33,p(dist),y-12,dim,1.5)
        label(g,name,p(dist),y+13,21,dim,500,side)
      }
      ring(g,p(b),y-24,9,'white',3,red)
      stamp(g,p(b),y-24)
      g.restore()
    }else if(f<1242){
      const left=898,right=1263
      const px=n=>x+w*(n-left)/(right-left),py=n=>y-(q[24*n+1]-1.27)*156
      g.save();g.globalAlpha=gate(922,940,f)*gate(1242,1227,f)
      caption('蓄力时的视点',q[24*f+1].toFixed(2)+' m')
      line2(g,x,y,x+w,y,'#b4c6cb',1.5)
      tick(x,py(left),'握拳','left');tick(x+w,py(right),'起跳','right')
      curveAt(g,left,right,px,py);g.restore()
    }else if(f<1480){
      const left=1264,right=1462
      const px=n=>x+w*(n-left)/(right-left),py=n=>y-jumps.height(n)*.505
      g.save();g.globalAlpha=gate(1242,1256,f)*gate(1480,1464,f)
      label(g,'三次跳跃',623,222,25,teal,600)
      label(g,'视点离地',623,264,22,dim,500)
      line2(g,x,y,x+w,y,'#b4c6cb',1.5)
      for(const n of jumps.peaks)tick(px(n),py(n),jumps.height(n).toFixed(1)+' m')
      curveAt(g,left,right,px,py);g.restore()
    }else if(f>=1977&&f<3225){
      const squat=f>=2355
      const left=squat?2355:1977,right=squat?3224:2354
      const px=n=>x+w*(n-left)/(right-left),py=n=>y-(q[24*n+1]-280+(squat?-.5:2.25))*(squat?72:24)
      g.save();g.globalAlpha=gate(left,left+12,f)*gate(right,right-8,f)
      const dh=q[24*f+1]-280
      caption('相对坑沿高度',(dh>0?'+':'')+dh.toFixed(2)+' m')
      if(!squat)line2(g,x,y-54,x+w,y-54,'#7c979e',1.5,[4,5])
      for(const [n,name,side] of (squat?[[left,'站稳','left'],[2918,'下蹲','center'],[right,'起飞','right']]:
        [[2016,'滑停','center'],[2107,'扣沿','center'],[2232,'撑起','center'],[right,'站稳','right']]))tick(px(n),py(n),name,side)
      curveAt(g,left,right,px,py);g.restore()
    }else if(s>0&&s<4&&f-sets[s].f>=36){
      // A second orthographic projection shows the turns that are nearly
      // edge-on on the terrain trays. Keep horizontal metres isotropic.
      const first=sets[s].f,last=sets[s].e-1
      const px=n=>x+w*q[n*24+2]/q[last*24+2]
      const py=n=>262+w*(q[n*24]-sets[s].xc)/q[last*24+2]
      g.save();g.globalAlpha=gate(first+36,first+47,f)*gate(last,last-9,f)
      label(g,'俯视航迹',608,217,25,teal,600)
      label(g,'本场里程',608,257,19,dim,500)
      label(g,meters(distance[f]-distance[first]),608,293,27,ink,600,'left',mono)
      for(const [n,name] of [
        [],[[3619,'低掠'],[3659,'长颈鹿'],[3741,'兽群']],
        [[3864,'海崖'],[3908,'贴水'],[3996,'破浪']],
        [[4050,'入谷'],[4334,'转向'],[4559,'石拱']]][s]){
        tick(px(n),py(n),name,n===first?'left':'center')
      }
      curveAt(g,first,last,px,py);g.restore()
    }else if(s>0&&f-sets[s].f<36){
      // A camera cut changes both the length scale and the local origin.
      // Annotate it on the actual cut, with no extra film or held frames.
      const t=f-sets[s].f
      g.save();g.globalAlpha=gate(36,25,t)
      label(g,sets[s-1].name,915,219,29,dim,550,'right')
      line2(g,944,219,1009,219,'#748f9c',2.5,[6,6])
      line2(g,1002,212,1010,219,'#748f9c',2.5)
      line2(g,1002,226,1010,219,'#748f9c',2.5)
      label(g,sets[s].name,1039,219,29,teal,650)
      label(g,'各场景采用独立的高度基准',978,273,22,dim,500,'center')
      g.restore()
    }
  }
  function curveAt(g,a,b,px,py){
    const now=clamp(f,a,b)
    for(let [end,c] of [[b,'#94aeb7'],[now,red]]){
      g.beginPath()
      g.moveTo(px(a),py(a))
      for(let n=a+1;n<=end;n++)g.lineTo(px(n),py(n))
      g.lineJoin='round';g.lineWidth=4;g.strokeStyle=c;g.stroke()
    }
    const x=px(now),y=py(now)
    ring(g,x,y,8,'white',3,red)
    stamp(g,x,y)
  }
  function boardDraw(){
    const g=sheet
    let shade=g.createLinearGradient(0,0,110,1080)
    shade.addColorStop(0,'#fafcfc');shade.addColorStop(.60,'#ebf1f3');shade.addColorStop(1,'#dee8ec')
    g.fillStyle=shade;g.fillRect(0,0,1920,1080)
    g.drawImage(A,0,0,1920,1080)
    const [x,y]=project(atPoint())
    if(!suitPose?.model.visible||suitPose.model.parent!==actors)throw Error('Missing overview locator at '+f)
    const anchors=scenePin.map(t=>project(t.point))
    anchors.forEach(([u,v],i)=>stageTag(g,u,v+49,i+1,sets[i].name,i===s))
    for(const [n,name] of peakTags){
      const [u,v]=project(pts[n])
      const rise=clamp(1-Math.hypot(x-u,y-v)/108,0,1)*28
      if(rise<9)line2(g,u,v-9,u,v-28-rise,'#b47e62',1.7)
      label(g,name,u,v-47-rise,23,'#994925',650,'center')
    }
    // A registered centre ring and four very short marks leave the
    // actual moving figure clear. No easing on the measured position.
    ring(g,x,y,35,'#ffffffed',8)
    ring(g,x,y,35,red,4.5)
    for(let a=0;a<4;a++){
      const tx=Math.cos(a*Math.PI/2),ty=Math.sin(a*Math.PI/2)
      line2(g,x+tx*37,y+ty*37,x+tx*46,y+ty*46,red,3.2)
    }
    profile=null;movement(g)
    return [x,y,anchors]
  }
  window.captureGlobal=(at,quality=.944)=>{
    if(mode!=='all')choose('all')
    move(at)
    if(f!==at||simFrame!==at||holding||viewFrame!==at||mode!=='all'||routes?.active)throw Error('Global clock '+at)
    cam.clearViewOffset();fit('3d')
    cam.setViewOffset(1920,1080,0,86,1920,1080)
    // Retain the table's oblique overview. A slow arc supplies parallax
    // throughout the long walk, pause and crouch without following the head.
    const phase=2*Math.PI*f/last
    const offset=cam.position.clone().sub(ctl.target)
    const arc=.099*Math.sin(phase*1.38-.64)
    offset.applyAxisAngle(new V(0,1,0),arc)
    const side=new V().crossVectors(new V(0,1,0),offset).normalize()
    offset.applyAxisAngle(side,.043*Math.cos(phase*1.54))
    cam.position.copy(ctl.target).add(offset);ctl.update()
    dirty=true;draw()
    const [x,y,anchors]=boardDraw()
    const counts=sets.map(o=>o.travel.geometry.instanceCount)
    const visible=sets.every(o=>o.group.visible&&o.line.visible&&o.travel.visible)
    const expected=sets.map(o=>clamp(f-o.f,0,o.e-o.f-1))
    if(!visible||expected.some((n,i)=>n!==counts[i])||x<5||x>1915||y<0||y>1080)throw Error(JSON.stringify({f,mode,x,y,counts,expected,visible}))
    wide.drawImage(board,0,0)
    top();metrics()
    narrow.fillStyle='#f9fbfc';narrow.fillRect(0,0,1120,772)
    narrow.drawImage(board,0,0,1920,1080,0,71,1120,630)
    label(narrow,'全局轨迹',1090,36,23,teal,600,'right')
    for(const [i,text] of ['已走轨迹','后续轨迹','切场跳转'].entries()){
      const u=35+i*150
      line2(narrow,u,736,u+31,736,[red,'#df9b6c','#607f91'][i],[4.5,3.4,2.6][i],i===2?[7,6]:[])
      label(narrow,text,u+43,736,19,dim)
    }
    label(narrow,'各场景独立等比缩放',1084,736,19,dim,500,'right')
    return {
      full:big.toDataURL('image/jpeg',quality).split(',')[1],
      panel:small.toDataURL('image/jpeg',quality).split(',')[1],
      profile,
      key:[f,s,k,x,y,counts,anchors,project(pts[1817]),project(pts[3439]),tc(f)]
    }
  }
}

