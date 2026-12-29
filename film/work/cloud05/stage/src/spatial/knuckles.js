// Detail the last few millimetres of contact under the right fist.
// Inputs are in metres relative to Z=2528, Y=280 on the sampled polar set.
// X on the studio is the direction of travel, Z the horizontal body axis.
export function knuckleMap(T){
  const W=160,span=.224,scale=W/span
  const xo=1.075-span*.5,zo=.201-span*.5
  const data=new Uint8Array(W*W)
  const texture=new T.DataTexture(data,W,W,T.RedFormat)
  texture.minFilter=T.LinearFilter;texture.magFilter=T.LinearFilter
  texture.unpackAlignment=1;texture.needsUpdate=true
  const region=new T.Vector3(xo,zo,1/span)
  function project(skin,x0,y0,z0,snow){
    data.fill(0);texture.needsUpdate=true
    if(!skin)return
    const {st,n}=skin.handRanges[1],p=skin.body.geometry.attributes.position.array
    for(let i=st*3;i<(st+n)*3;i+=3){
       const x=p[i+2]+x0,z=p[i]+z0,y=p[i+1]+y0
       if(x<xo||x>xo+span||z<zo||z>zo+span||y>.037)continue
       const gap=Math.max(0,y-snow(x,z))
       if(gap>.020)continue
       const u=(x-xo)*scale-.5,v=(z-zo)*scale-.5
       const rad=Math.ceil((.006+.41*gap)*scale),power=251*Math.exp(-gap*285)
       const fall=1/((.0031+gap*.182)*scale)**2
       for(let r=Math.max(0,Math.floor(v-rad));r<=Math.min(W-1,v+rad);r++){
          const dy=(r-v)*(r-v)
          for(let c=Math.max(0,Math.floor(u-rad));c<=Math.min(W-1,u+rad);c++){
             const k=r*W+c,d=((c-u)*(c-u)+dy)*fall
             if(d<4&&power>data[k])data[k]=Math.max(data[k],power*Math.exp(-d))
          }
       }
    }
  }
  return {texture,project,region}
}
