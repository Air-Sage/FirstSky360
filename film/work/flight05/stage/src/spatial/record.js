
// Appended only to the headless white-model export entry point. Uses the same
// set geometry and kinematics as the interactive viewer, never a film clock.
const plate=document.createElement('canvas')
const W=plate.width=1120,H=plate.height=772, pen=plate.getContext('2d',{alpha:false})
const backdrop=pen.createLinearGradient(0,0,145,H)
backdrop.addColorStop(0,'#f8fafb');backdrop.addColorStop(1,'#dbe5e9')
const mixSpace=(a,b,t)=>a+(b-a)*t
let routeNow=-1
function mapText(label,cx,cy,fg,bg,dx=0){
  pen.font='600 17px -apple-system,"PingFang SC",sans-serif'
  const size=pen.measureText(label).width+22
  let y=clamp(cy-54,64,H-117),x=clamp(cx-size/2+dx,18,W-18-size)
  if(cx<0||cx>=W||cy<74||cy>=H-80)return
  pen.strokeStyle=fg;pen.lineWidth=1.2;pen.beginPath();pen.moveTo(cx,cy-4);pen.lineTo(x+size/2,y+30);pen.stroke()
  pen.fillStyle=bg;pen.beginPath();pen.roundRect(x,y,size,31,5);pen.fill()
  pen.fillStyle=fg;pen.textAlign='center';pen.textBaseline='middle';pen.fillText(label,x+size/2,y+15.5)
}
function panMark(z,txt,dx=0){
  const v=pts[z].clone().project(cam)
  if(v.z<-1||v.z>1)return
  mapText(txt,(v.x+1)*W*.5,(1-v.y)*H*.5,'#824427','#fffcf3ef',dx)
}
// Camera coverage for the recorded study only. During close-ups the path
// would pass through the eyes. Keep the tracker in the wide shots instead.
function shotLens(){
 window.studyClose=false
 window.cabinInterior=false
 const sc=sets[s].scale
 function place(bearing,lift,down,span,offset=0,fov=31,lead=0,focus=atPoint().clone()){
    const axis=new V(Math.cos(bearing),lift,Math.sin(bearing)).normalize()
    focus.y-=down*sc
    focus.x+=lead*sc
    focus.addScaledVector(new V(axis.z,0,-axis.x).normalize(),offset*sc)
    const dist=.5*sc*span/Math.tan(fov*radians*.5)
    cam.fov=fov;ctl.minDistance=Math.min(ctl.minDistance,dist*.35)
    ctl.maxDistance=Math.max(ctl.maxDistance,dist*1.6)
    ctl.target.copy(focus)
    cam.position.copy(focus).addScaledVector(axis,dist)
    prevFocus=mode==='follow'?atPoint().clone():null
    ctl.update();window.studyClose=true
 }
 const at=(a,b)=>clamp((f-a)/(b-a),0,1)
 if(f<249){
    const u=gate(0,248,f)
    window.cabinInterior=true
    place(3.128-.097*u,.027+.018*u,.443+.166*u,4.474-1.453*u,.058,52,.45)
 }else if(f<347){
    const u=at(249,346)
    place(3.60-.23*u,.142+.029*u,.756,2.85+.22*u,-.18,34)
 }else if(f>=558&&f<662){
    const u=at(558,661)
    place(2.14+.26*u,.015,.97,2.4+.22*u,-.15,33)
 }else if(f>=662&&f<898){
    const u=at(662,897)
    place(.43-.25*u,.082,.799,3.8-1.42*u,.0,31)
 }else if(f>=898&&f<1019){
    const u=gate(898,1018,f)
    place(1.34-.72*u,.118+.26*u,.27,1.26-.26*u,.058,33,.084)
 }else if(f>=1019&&f<1264){
    const u=gate(1019,1263,f)
    place(-.39+.29*u,.48+.45*u,.281+.058*u,1.025+.32*u,.036,32)
 }else if(f>=1525&&f<1586){
    place(.481+.086*at(1525,1585),.69,.184,1.82,.08,34)
 }else if(f>=1632&&f<1684){
    place(.32,.54-.15*at(1632,1683),.142,1.31,0,33)
 }else if(f>=1747&&f<1849){
    const u=gate(1747,1849,f)
    place(-.2-.84*u,.18-.26*u,.229+.136*u,1.43+.75*u,0,31)
 }else if(f>=2047&&f<=2136){
    // Establish the stationary shoulder and the nearby rim before the arm
    // rises. Push in only as the hand reaches over, then hold on contact.
    const u=gate(2058,2107,f),settle=gate(2107,2136,f)
    const focus=pts[2016].clone().addScaledVector(new V(-.24,-.42,0),sc)
    focus.lerp(sets[0].wpos(.215,280.039,2527.967),u)
    place(1.79-.27*u-.34*settle,.193+.40*u-.15*settle,0,2.58-2.17*u-.064*settle,0,31-9*u,0,focus)
 }else if(f>=2137&&f<=2244){
    const u=gate(2137,2244,f)
    place(-.124+.302*u,.135+.151*u,0,.935+.128*u,0,30,0,sets[0].wpos(.024-.088*u,280.28+.07*u,2527.894))
 }else if(f>=2245&&f<=2357){
    const u=gate(2245,2357,f),plant=gate(2256,2298,f)*gate(2350,2312,f)
    place(1.69+.29*plant,.203+.175*plant,0,2.035+.788*u+.31*plant,0,32,0,sets[0].wpos(0,280.103+.721*u+.268*plant,2528.032+.578*u))
 }else if(f>=2358&&f<2477){
    const u=at(2358,2476)
    place(-.21+.53*u,.108+.17*u,.241,.91+.11*u,.033,29)
 }else if(f>=2477&&f<2592){
    const u=gate(2477,2592,f)
    place(3.53-.53*u,.021,.327+.14*u,1.13+.84*u,.206-.32*u,32)
 }else if(f>=2592&&f<2679){
    const u=at(2592,2678)
    place(.28+.26*u,.04,.268,.965+.13*u,.04,31)
 }else if(f>=2679&&f<2787){
    const u=at(2679,2786)
    place(3.057-.967*u,-.018,.435,1.76-.35*u,-.098,31)
 }else if(f>=2787&&f<2918){
    const u=at(2787,2917)
    place(.912-.35*u,.042-.091*u,.235,.793+.087*u,.093,31)
 }else if(f>=2918&&f<2975){
    const u=at(2918,2974)
    place(2.63-1.42*u,.195+.415*u,.678-.348*u,2.72-.93*u,0,31,-.17*u)
 }else if(f>=2975&&f<3225){
    // In the film's low insert the foreground knee stays on the left.
    // Aim at a fixed snow patch. Compensate gently for the knee settling
    // and the cape lifting, without altering the position of the fist.
    const settle=gate(2975,3024,f),approach=gate(3044,3132,f)
    const bias=.062*(1-gate(2996,3034,f))-.075+.016*approach
    const y=.026*gate(2998,3017,f)-.021*gate(3017,3031,f)-.029*(1-gate(2991,3008,f))+.01*approach
    const focus=sets[0].wpos(.207,280.030+y+.016*gate(2984,2992,f)*gate(3010,2999,f),2529.075)
    // Keep the camera clear of the cape. At a fixed working distance,
    // narrow the field of view as the shoulder settles.
    const az=176.54+3.04*gate(2971,3000,f)-2.3*gate(3005,3037,f)+1.07*approach+.23*gate(3015,3040,f)-.85*gate(3150,3199,f)-.99*gate(3198,3222,f)
    const span=.380-.06*approach
    place(az*radians,.177,0,span,bias,2*Math.atan(span/2.126)/radians,0,focus)
 }else if(f>=3225&&f<3239){
    const u=gate(3225,3238,f),h=Math.max(0,q[24*f+1]-280.78)
    place(.996-.19*u,1.26+1.66*u,.436+.17*h,2.214+.322*u+1.127*h,0,38,-.306)
 }else if(f>=3239&&f<3262){
    const u=gate(3239,3262,f)
    place(.134+.159*u,4.92-3.1*u,.836,10.41-6.12*u,0,46,-.156)
 }else if(f>=3370&&f<3473){
    const u=gate(3370,3473,f)
    place(-.115+.07*u,.348-.242*u,.109,1.344-.264*u,-.025,34)
 }else if((f>=4221&&f<4284)||(f>=4358&&f<4432)){
    const u=f<4284?at(4221,4284):at(4358,4432)
    const v=pts[Math.min(4588,f+4)].clone().sub(pts[f-3])
    const bearing=Math.atan2(v.z,v.x)
    const climb=v.y/Math.max(.0000001,Math.hypot(v.x,v.z))
    place(bearing+(f<4284?.25:-.51)+.21*u,.274+.34*climb,.056,1.57+.49*u,0,35)
 }else if(f>=3619&&f<3793){
    const u=at(3619,3792)
    place(2.518+.34*u,.141+.342*u,.26,6.749+5.12*u,0,51,1.316+1.316*u)
 }else if(f>=3937&&f<4050){
    const u=gate(3937,4050,f)
    place(2.609-.619*u,.175-.072*u,.309,5.71-2.16*u,.013,46,.164)
 }else if(f>=4624&&f<4693){
    const u=gate(4624,4692,f)
    place(2.77-1.543*u,.205+.172*u,.803,4.48-1.32*u,.056,49)
 }else if(f>=4740){
    const u=gate(4740,4880,f)
    place(.46+1.08*u,.245+.08*u,-.14-.17*u,3.24-.37*u,0,43,-.66)
 }
}

function captureWhite(x){
 const [v,pass,fraction]=x
 fillIce=document.documentElement.hasAttribute('data-expanded');holding=fillIce&&v>HOLD&&v<=HOLD+EXTRA;subframe=holding?v-HOLD:0
 if(routeNow!==pass&&routeNow>=0){routes.close();routeNow=-1;prevFocus=null}
 move(toFilm(v))
 const st=stages[k]
 const u=clamp((simFrame-st.f)/Math.max(1,st.e-1-st.f),0,1)
 if(pass>=0){
  if(routeNow!==pass){routes.open(pass,false);routeNow=pass}
  $('routeSlide').value=Math.round(fraction*3600)
  $('routeSlide').oninput()
  routes.draw(1)
 }else{
  // The wide establishing shot at each location is held long enough to read.
  // Keep the pilot at the centre through long walk and recovery close-ups.
  const trailing=(f>=249&&f<460)||(f>=662&&f<1264)||(f>=2358&&f<2477)||
    (f>=2790&&f<3225)||(f>=3620&&f<3727)||(f>=3937&&f<3996)||(f>=4221&&f<4360)||
    (f>=4624&&f<4692)
  const want=trailing?'follow':'local'
  if(mode!==want)choose(want)
  fit('3d')
  if(!section){
   if(trailing){
    let head=(k===1?(f-249)/648:f>=2047&&f<2918?(f-2047)/870:f>=2918&&f<3225?(f-2918)/306:u)
    head=clamp(head,0,1)
    let yaw=closeFigure(f)?mixSpace(-.66,1.26,head):mixSpace(-.96,-.49,head)
    if(f>=898&&f<1264)yaw=.65+.69*(f-898)/366
    if(f>=2790&&f<3225)yaw=.87-.64*(f-2790)/435
    const d=camDistance()*(closeFigure(f)?.81:1.03)
    const dir=new V(Math.sin(yaw),(f>=2790&&f<3225?.17:.27),Math.cos(yaw)).normalize()
    const center=atPoint().clone()
    const dist=(f>=2047&&f<2245?0.1:(f<1264||f>=2245&&f<3225?.68:0))
    center.y-=dist*sets[s].scale
    ctl.target.copy(center);cam.position.copy(center).addScaledVector(dir,d);prevFocus=atPoint().clone();ctl.update()
   }else{
    const t=u-.5
    const amount=jumping||s===3?0:k===0?-.28:f>=2047&&f<2918?-.92:k>=3&&k<=5?.11:.23
    const offset=cam.position.clone().sub(ctl.target)
    offset.applyAxisAngle(new V(0,1,0),amount*t)
    if(k===0)offset.multiplyScalar(1-.18*u)
    if(f>=2047&&f<3225)offset.multiplyScalar(1.07-.09*u)
    cam.position.copy(ctl.target).add(offset);ctl.update()
   }
  }
  shotLens()
  dirty=true;draw()
 }
 pen.fillStyle=backdrop;pen.fillRect(0,0,W,H)
 pen.drawImage(A,0,0,W,H)
 if(pass>=0){
  for(const id of ['routeOut','routeIn']){
    const pin=$(id)
    if(!pin.hidden){
      const r=pin.getBoundingClientRect()
      mapText(pin.textContent,r.x+r.width*.5,r.y+r.height+18,'#174f5b','#f9fffeed')
    }
  }
 }else if(s===5){
  const angle=Math.min(180,Math.round(-trackNow()[24*viewFrame+6]/radians))
  const label=angle>=180?'背朝地球':Math.abs(angle-90)<2?'侧身':'翻身'
  pen.save()
  const x=W-290,y=66,rad=19
  pen.fillStyle='#061323ce';pen.beginPath();pen.roundRect(x-40,y-33,285,66,11);pen.fill()
  pen.lineWidth=3.5;pen.strokeStyle='#89abbb76';pen.beginPath();pen.arc(x,y,rad,0,2*Math.PI);pen.stroke()
  pen.strokeStyle='#78efd7';pen.beginPath();pen.arc(x,y,rad,.5*Math.PI,.5*Math.PI-angle*radians,true);pen.stroke()
  pen.fillStyle='#78efd7';pen.beginPath();pen.arc(x+rad*Math.sin(angle*radians),y+rad*Math.cos(angle*radians),4,0,2*Math.PI);pen.fill()
  pen.font='600 29px -apple-system,"PingFang SC",sans-serif';pen.fillStyle='#fcffff';pen.textBaseline='middle';pen.textAlign='left'
  pen.fillText(label+'  '+angle+'°',x+38,y+1);pen.restore()
 }else if(jumping){
  for(const top of jumps.peaks)panMark(top,jumps.height(top).toFixed(1)+' m')
 }else if(basin){
  if(f<2047){
    panMark(1977,'触雪',20)
    panMark(2016,'贴沿滑停',42)
    if(f>=1991){
      for(const [point,label,color] of [[basinDraw.midpoint,basinDraw.label,'#155363'],[basinDraw.stopMid,basinDraw.stopLabel,'#80401c']]){
        const pt=point.clone().project(cam)
        const dx=W*(pt.x+1)/2,dy=H*(1-pt.y)/2
        pen.font='600 17px -apple-system,"PingFang SC",sans-serif'
        const half=pen.measureText(label).width*.5+11
        if(dx<half+8||dx>W-half-8||dy<52||dy>H-52)continue
        pen.textAlign='center';pen.textBaseline='middle'
        pen.fillStyle='#fcffffeb';pen.beginPath();pen.roundRect(dx-half,dy-16,2*half,32,6);pen.fill()
        pen.fillStyle=color;pen.fillText(label,dx,dy)
      }
    }
  }
 }else if(section){
  panMark(1952,'入冰',26);panMark(1958,'破冰',-23);panMark(1977,'触雪',30);panMark(2016,'滑停',-45)
 }else if(mode==='local'&&!window.studyClose){
  for(const ix of [1264,1321,1378,1470,1817,1952,3225,3343,3908,4559,4647]){
    let names={1264:'初跃',1321:'第一次着地',1378:'第二次着地',1470:'蹬离雪面',1817:'失速',1952:'撞山',3225:'再起飞',3343:'云中加速',3908:'贴水',4559:'穿拱',4647:'悬停'}
    if(ix>=st.f-1&&ix<=st.e&&Math.abs(f-ix)>16&&st.e-st.f>55&&st.label!=='撑冰起身')panMark(ix,names[ix])
  }
 }
 return plate.toDataURL('image/jpeg',.955).split(',')[1]
}
window.captureWhite=captureWhite

window.walkEyes=({at,theta=0,tilt=0,fov=85})=>{
 window.studyClose=false
 window.cabinInterior=false
 choose('eye');move(at)
 fx=theta*radians;fy=tilt*radians;lockFov=fov
 dirty=true;draw()
 return A.toDataURL('image/jpeg',.938).split(',')[1]
}
