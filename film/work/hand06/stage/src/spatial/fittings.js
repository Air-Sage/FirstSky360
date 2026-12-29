// Initialised once per decoded performer. Positions are in performer space.
// The temporal decoder writes a fresh buffer, so this does not accumulate.
export function fittings(s,attr){
 const region=name=>s.ranges.find(v=>v.name===name)
 const smooth=(a,b,x)=>{const t=Math.min(1,Math.max(0,(x-a)/(b-a)));return t*t*(3-2*t)}
 const cloth=region('cape')
 if(!cloth||!region('sleeveL')||!region('sleeveR'))return ()=>{}
 // The two sides of the jersey's UV seam are simplified independently.
 // Pair the front rows in fabric order. Keep UVs and the end cap separate.
 const torso=region('torso'),chestSeam=[],lining=[]
 if(torso){
   const rails=[[],[]],tag=attr[3*torso.st+2]
   for(let j=3*torso.st;j<3*(torso.st+torso.n);j+=3){
     if(attr[j+2]!==tag)continue
     const u=attr[j],v=attr[j+1],side=u>.5?u-1:u
     if((u===0||u===1)&&v<1)rails[u].push(j)
     // Leave room beneath the recessed brass and the upper cast edge.
     // The decimated shirt bridges the pectoral hollow on the right.
     const weight=smooth(.153,.111,Math.abs(side))*smooth(.045,.099,v)*smooth(.305,.255,v)
     if(weight>0)lining.push([j,weight*(.0025+.0046*smooth(0,.025,side))])
   }
   for(const rail of rails)rail.sort((a,b)=>attr[a+1]-attr[b+1])
   if(rails[0].length===rails[1].length)rails[0].forEach((a,i)=>{
     const b=rails[1][i]
     if(Math.abs(attr[a+1]-attr[b+1])<.032)chestSeam.push([a,b])
   })
 }
 // Weight both halves of a sampled ring equally. Some azimuths of the
 // decimated sleeve have more vertices than others after simplification.
 const sleeves=['sleeveL','sleeveR'].map(name=>{
   const {st,n}=region(name)
   const ring=(lo,hi)=>{
     const ids=[]
     for(let j=3*st;j<3*(st+n);j+=3)if(attr[j+1]>=lo&&attr[j+1]<hi)ids.push(j)
     ids.sort((a,b)=>attr[a]-attr[b])
     const m=ids.length
     return ids.map((j,i)=>[j,.5*(attr[ids[(i+1)%m]]-attr[ids[(i+m-1)%m]]+(i===0||i===m-1?1:0))])
   }
   return {st,end:st+n,lip:ring(-.0045,.003),arm:ring(.058,.092)}
 })
 const centre=(P,r)=>{
    let x=0,y=0,z=0
    for(const [j,w] of r){x+=P[j]*w;y+=P[j+1]*w;z+=P[j+2]*w}
    return [x,y,z]
 }
 return (f,P,anchors,i,k,a,b)=>{
   const bone=(j)=>anchors[21*i+j]*a+anchors[21*k+j]*b
   const fx=bone(9),fy=bone(10),fz=bone(11)
   for(const [j,d] of lining){
     P[j]-=d*fx;P[j+1]-=d*fy;P[j+2]-=d*fz
   }
   for(const [left,right] of chestSeam)for(let c=0;c<3;c++){
     P[left+c]=P[right+c]=.5*(P[left+c]+P[right+c])
   }
   // A simplified fold spans more of the right heel than the full
   // simulation. Compensate only the panels crossing that boot, after
   // interpolation and before recomputing cloth normals.
   const back=.010*smooth(2065,2073,f)*smooth(2093,2086,f)
             +.016*smooth(2112,2122,f)*smooth(2149,2140,f)
   if(back>0)for(let j=3*cloth.st;j<3*(cloth.st+cloth.n);j+=3){
     P[j+2]-=back*smooth(.02,.12,P[j])*smooth(.425,.32,P[j])*smooth(.58,.80,-P[j+1])
   }
   // Under compression the rear half of the cuff folds up the forearm.
   // The hand and the distal contact points are separate vertex ranges.
   const push=smooth(2217,2239,f)*smooth(2295,2265,f)
   if(push>0)for(const {st,end,lip,arm} of sleeves){
     if(lip.length<3||arm.length<3)continue
     const c=centre(P,lip),d=centre(P,arm)
     let x=d[0]-c[0],y=d[1]-c[1],z=d[2]-c[2]
     const scale=1/Math.max(.0001,Math.hypot(x,y,z))
     x*=scale;y*=scale;z*=scale
     for(let j=3*st;j<3*end;j+=3){
       const v=attr[j+1]
       if(v>.052)continue
       const dx=P[j]-c[0],dy=P[j+1]-c[1],dz=P[j+2]-c[2]
       const tilt=dx*x+dy*y+dz*z-Math.max(v,0)
       const roll=smooth(.052,.004,v)*push
       const off=roll*(-.0148-.738*tilt)
       const flare=roll*(.024+.125*smooth(.018,-.017,tilt))
       const axial=tilt+Math.max(v,0)
       P[j]+=flare*(dx-x*axial);P[j+1]+=flare*(dy-y*axial);P[j+2]+=flare*(dz-z*axial)
       P[j]+=off*x;P[j+1]+=off*y;P[j+2]+=off*z
     }
   }
   const stand=(.76+.24*smooth(792,900,f))*(1-smooth(1245,1271,f))+.88*smooth(2340,2363,f)*smooth(2932,2893,f)
   const settle=stand*(1-.68*smooth(928,977,f)*smooth(1060,1020,f))+push*smooth(2225,2238,f)*smooth(2276,2257,f)
   if(!settle&&!push)return
   const rx=bone(6),ry=bone(7),rz=bone(8)
   const ux=bone(12),uy=bone(13),uz=bone(14)
   for(let j=3*cloth.st;j<3*(cloth.st+cloth.n);j+=3){
     const row=attr[j+1]*128
     if(row>=76||row===1)continue
     const side=Math.abs(2*attr[j]-1)
     const outer=smooth(.434,.911,side)
     const yoke=smooth(1,10,row)*smooth(32,22,row)*settle
     const pleat=Math.sin(37*attr[j]+.16*row)
     const tuck=row===0?smooth(.79,.982,side)*settle:0
     const drop=.025*tuck+stand*.014*outer*smooth(15,21,row)*smooth(33,26,row)+yoke*(.001+outer*(.026-.012*push+.0023*pleat+.014*smooth(14,22,row)))
     const drape=smooth(18,30,row)*smooth(73,58,row)*push
     const draw=drape*(.015+.011*smooth(38,54,row)+side*side*(.029+.065*smooth(30,43,row)))
     const front=draw-.025*tuck-.003*yoke*outer*smooth(19,9,row)-.006*stand*outer*smooth(1,4,row)*smooth(11,5,row)
     const hem=.016*tuck*Math.sign(.5-attr[j])
     P[j]+=front*fx-drop*ux+hem*rx
     P[j+1]+=front*fy-drop*uy+hem*ry
     P[j+2]+=front*fz-drop*uz+hem*rz
   }
 }
}
