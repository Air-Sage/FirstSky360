#include <metal_stdlib>
#include <metal_raytracing>
using namespace metal;
using namespace raytracing;
constant float PI=3.141592653589793f;
constant float TWO=6.283185307179586f;
constant float3 UP=float3(0,1,0);
constant float3 LUMA=float3(.2126,.7152,.0722);
struct Vertex{ packed_float3 p,n;float u,v,mat,aux; };
struct Frame{float x,y,z,f,yaw,pitch,roll,scene,tilt,arm,fist,squat,walk,phase,drag,ground,az,el,open,jolt,head,breath,t,pad;};
struct Params{Frame q;uint w,h,spp,cap;float white,shutter,cloud,pass;};
#define HAND_ATTRIBUTES 1
struct Surface{float3 p,N,Ng;float2 uv;float distance,aux;int mat;float4 hand;};
inline float4 unpackSkinTag(float a){
    uint u=uint(round((a-54.5f)*262144.f));
    return float4(u&127u,(u>>7u)&63u,(u>>13u)&3u,(u>>15u)&7u)*float4(1.f/127.f,1.f/63.f,1.f/3.f,1.f/6.f);
}
struct Geo{primitive_acceleration_structure accel;device const Vertex* v;device const uint* idx;};
struct Assets{
    texture2d_array<float> maps;
    texture2d_array<half> env;
    texture3d<float> vol;
    texture2d<float> labels;
    texture2d_array<float> film;
    texture2d_array<float> earth;
    texture2d_array<float> skyclip;
    texture2d_array<float> photos;
};
struct Hit{float distance;uint id;float2 bary;};
constexpr sampler tiled(coord::normalized,address::repeat,filter::linear,mip_filter::linear);
constexpr sampler tile3(coord::normalized,address::repeat,filter::linear);
constexpr sampler clampS(coord::normalized,address::clamp_to_edge,filter::linear,mip_filter::linear);
constexpr sampler flatS(coord::normalized,address::clamp_to_edge,filter::linear);
constexpr sampler planetS(coord::normalized,s_address::repeat,t_address::clamp_to_edge,filter::linear,mip_filter::linear);
float pow2(float a){return a*a;}
float sq(float a){return a*a;}
float3 sq(float3 a){return a*a;}
float ramp(float a,float b,float x){float y=saturate((x-a)/(b-a));return y*y*(3.-2.*y);}
float win(float f,float a,float b,float c,float d){return ramp(a,b,f)*(1.-ramp(c,d,f));}
float hash(float2 q){float3 p=fract(q.xyx*float3(.1031,.1030,.0973));p+=dot(p,p.yzx+33.33);return fract((p.x+p.y)*p.z);}
float hash3(float3 q){float3 p=fract(q*float3(.1031,.1030,.0973));p+=dot(p,p.yzx+33.33);return fract((p.x+p.y)*p.z);}
float noise(float2 q){
    float2 f=fract(q),i=floor(q); f=f*f*(3.-2.*f);
    return mix(mix(hash(i),hash(i+float2(1,0)),f.x),mix(hash(i+float2(0,1)),hash(i+1.),f.x),f.y);
}
float fb(float2 q){
    float sum=0.,a=.544;
    for(int i=0;i<5;i++){sum+=a*noise(q);q=2.06*float2(.8*q.x-.6*q.y,.6*q.x+.8*q.y)+12.1;a*=.476;}
    return sum;
}
float3 safeunit(float3 q){return q*rsqrt(max(dot(q,q),1e-13f));}
float3 ry(float3 p,float a){float c=cos(a),s=sin(a);return float3(p.x*c+p.z*s,p.y,p.z*c-p.x*s);}
float3 rx(float3 p,float a){float c=cos(a),s=sin(a);return float3(p.x,p.y*c-p.z*s,p.y*s+p.z*c);}
float3 rz(float3 p,float a){float c=cos(a),s=sin(a);return float3(p.x*c-p.y*s,p.y*c+p.x*s,p.z);}
float3 look(float3 p,Frame q){return ry(rx(rz(p,q.roll),-q.pitch),q.yaw);}
float3 unlook(float3 p,Frame q){return rz(rx(ry(p,-q.yaw),q.pitch),-q.roll);}
float3 sphereRay(float2 pos,float2 dim){
    float2 angle=(pos/dim-.5)*float2(TWO,-PI);
    return float3(sin(angle.x)*cos(angle.y),sin(angle.y),cos(angle.x)*cos(angle.y));
}
float2 pano(float3 d){return float2(.5+atan2(d.x,d.z)/TWO,.5-asin(clamp(d.y,-1.f,1.f))/PI);}
float3 sunDir(Frame q){return float3(sin(q.az)*cos(q.el),sin(q.el),cos(q.az)*cos(q.el));}
bool blocked(Geo g,float3 a,float3 d,float dist,float nearV=.00055){
    intersector<triangle_data> it;it.assume_geometry_type(geometry_type::triangle);it.accept_any_intersection(true);
    return it.intersect(ray(a,d,nearV,dist),g.accel).type==intersection_type::triangle;
}
Hit intersectScene(Geo g,float3 a,float3 d,float nearV,float farV){
    intersector<triangle_data> rt;rt.assume_geometry_type(geometry_type::triangle);
    auto hit=rt.intersect(ray(a,d,nearV,farV),g.accel);
    if(hit.type==intersection_type::triangle)return {hit.distance,hit.primitive_id,hit.triangle_barycentric_coord};
    return {1e10f,0,float2(0)};
}
Surface unpack(Geo g,Hit h,float3 ro,float3 rd){
    uint i=h.id*3;
    const device Vertex &a=g.v[g.idx[i]],&b=g.v[g.idx[i+1]],&c=g.v[g.idx[i+2]];
    float3 pa=a.p,pb=b.p,pc=c.p;
    float3 N=safeunit(cross(pb-pa,pc-pa));
    float3 sn=(1.-h.bary.x-h.bary.y)*float3(a.n)+h.bary.x*float3(b.n)+h.bary.y*float3(c.n);
    if(dot(sn,sn)<.15)sn=N;else sn=normalize(sn);
    if(dot(N,rd)>0)N=-N;
    if(dot(sn,N)<0)sn=-sn;
    if(dot(sn,rd)>.02)sn=N;
    float3 uv=(1.-h.bary.x-h.bary.y)*float3(a.u,a.v,a.aux)+h.bary.x*float3(b.u,b.v,b.aux)+h.bary.y*float3(c.u,c.v,c.aux);
    int mat=int(a.mat+.5);
    float4 attributes=0.f;
    if(mat==55)attributes=(1.f-h.bary.x-h.bary.y)*unpackSkinTag(a.mat)+h.bary.x*unpackSkinTag(b.mat)+h.bary.y*unpackSkinTag(c.mat);
    return {ro+rd*h.distance,sn,N,uv.xy,h.distance,uv.z,mat,attributes};
}
float3 filmic(float3 color){
    float3 c=max(float3(.0),color);
    c=clamp((c*(2.51*c+.03))/(c*(2.43*c+.59)+.14),0.,1.);
    c=pow(c,float3(.469));
    c=mix(float3(dot(c,LUMA)),c,.926);
    return saturate(c*.998+float3(.005,.011,.016)*(1.-c));
}
float3 caption(float3 c,float3 local,constant Params& p,texture2d<float> labels){
    if(!p.cap)return c;
    // Text is mapped to a rectilinear plane, then sampled along the same spherical rays as the image.
    float3 r=rx(local,-.324f);
    if(r.z<=.01)return c;
    float2 st=float2(r.x,-r.y)/r.z;
    float W=1.072f,H=W*(176./2048.);
    float2 uv=st/float2(W,H)+.5;
    if(any(uv<=0.)||any(uv>=1.))return c;
    float2 tc=float2(uv.x,(float(p.cap)+uv.y)/16.);
    float2 px=1./float2(2048,2816);
    float w=labels.sample(flatS,tc).r;
    float edge=0.;
    for(int i=0;i<12;i++){
        float angle=float(i)*TWO/12.;
        edge=max(edge,labels.sample(flatS,tc+float2(cos(angle),sin(angle))*px*3.92).r);
    }
    float bg=.245*ramp(.05,.24,uv.y)*ramp(.95,.76,uv.y)*ramp(0.,.094,uv.x)*ramp(1.,.906,uv.x);
    c=mix(c,float3(.025,.032,.049),max(bg,.94*edge));
    return mix(c,float3(.987,.99,1.),saturate(w*1.1));
}

float3 disk(float3 d,float3 sun){
    float b=max(0.f,1.f-dot(d,sun));
    return float3(1.,.794,.581)*(.098f/(.65+69*b)+.45f/(1.+741*b)+2.8*exp(-4900*b)+14.*ramp(.000039,.000012,b));
}
float3 airColor(float3 d,float3 sun,Frame q){
    float b=pow(saturate(dot(d,sun)),8.);
    float3 h=q.scene<.5?float3(.319,.405,.484):float3(.512,.502,.417);
    return h*(.69+.14*saturate(d.y))+float3(.216,.163,.121)*b;
}
float3 sky(float3 d,float3 sun,Frame q,Assets a,float mip=0){
    float h=asin(clamp(d.y,-1.f,1.f));
    float sc=q.scene;
    float alt=sc<.5?ramp(184,2640,q.y):sc==4?1.:0.;
    int day=sc==0?0:1;
    float angle=day==0?.134f:day==1?.8415f:.0372f;
    float2 uv=pano(d);
    uv.x+=.09985f-q.az/TWO;
    float trueH=atan(tan(clamp(h,0.f,1.5706f))*tan(angle)/max(.034f,tan(q.el)));
    uv.y=min(.499f,.5-trueH/PI);
    float3 col=float3(a.env.sample(planetS,uv,day,level(mip)).rgb);
    if(day==0){
        float l=dot(col,LUMA);
        float3 grad=mix(float3(.66,.787,.94),float3(.294,.644,.958),ramp(.0,1.,d.y));
        col=mix(float3(l),col,.27)*grad*(.71-.442*ramp(.036,.616,d.y))*.525;
    }else if(day==1){
        col=mix(float3(dot(col,LUMA)),col,.672)*float3(.731,.794,.782);
        if(sc==2)col=mix(float3(dot(col,LUMA)),col,.592)*float3(.42,.53,.58);
    }else{
        col=mix(float3(dot(col,LUMA)),col,.44)*float3(.59,.788,.969)*.58;
    }
    float3 hazy=airColor(d,sun,q);
    col=mix(hazy,col,ramp(-.08,.056,d.y));
    float b=saturate(dot(d,sun));
    // The lower edge of atmospheric path length varies smoothly through
    // tangency. A clipped power at y=0 made a hard line above the deck.
    float airY=d.y+.012;
    float curved=saturate(.5*(airY+sqrt(airY*airY+.0049)));
    float3 top=mix(float3(.291,.432,.524),float3(.011,.062,.135),pow(curved,.439));
    top=mix(top,float3(.006,.049,.119),ramp(2850,5240,q.y)*.62);
    col=mix(col,top+.051*pow(b,7.),alt*(.916+.056*exp(-47.*d.y*d.y)));
    col+=disk(d,sun)*(.83+.47*alt);
    return col;
}
// Replace orbit() at the end of m_1air.metal. The camera basis is unchanged.
// Distances here are in kilometres. Offsets are fixed to the planet, not the view.
constant float earthR=6371.f;

float3 atlasDirection(float3 ground){
    // West Mediterranean. The camera moves east above the Alboran Sea.
    float3 p=ry(ground,1.1898f);
    p.z=-p.z;
    return ry(rx(p,.9442f),-.0970f);
}
float3 orbitalSky(float3 dir,float3 sun,float progress){
    float mu=saturate(dot(dir,sun));
    float3 c=float3(.00022,.00031,.00048)+disk(dir,sun)*.092f;
    c+=float3(.0106,.0091,.0082)*pow(mu,71.);
    // A very sparse, inertial, subpixel star field. A 3-D lattice avoids
    // the longitude seam and the singularity of the top and bottom poles.
    float3 grid=rx(dir,progress)*224.f;
    float3 cell=floor(grid);
    float star=hash3(cell);
    if(star>.982){
        float3 offset=.18+.64*float3(hash3(cell+4.7),hash3(cell-1.5),hash3(cell+3.1));
        float size=dot(fract(grid)-offset,fract(grid)-offset);
        float energy=.018+.105*pow(star,441.);
        c+=float3(.86,.954,1.)*energy*exp2(-size*72.)*(1.-pow(mu,14.));
    }
    return c;
}
float3 orbitalPoint(float3 d,float range,float3 center,float progress){
    return rx(normalize(center+range*d),progress);
}
float3 orbitalSurface(float3 p,float3 local,float3 ray,float3 sun,Assets a,float footprint){
    // Decloud the Blue Marble base by its co-registered optical mask, retaining
    // channel ratios near shore. The render's weather lives on separate shells.
    float3 pos=p*earthR;
    float4 folds=a.vol.sample(tile3,pos*.00174);
    float4 ridge=a.vol.sample(tile3,pos*.00917);
    float4 sharp=a.vol.sample(tile3,pos*.0418);
    float micro=ramp(3.2,.44,footprint);
    float2 shift=(folds.rg-.5)*12.74+(ridge.ra-.5)*7.21+(sharp.rg-.5)*2.61*micro;
    float4 littoral=a.vol.sample(tile3,pos*.123+.041*sharp.gbr);
    shift+=micro*(littoral.rg-.5)*.92;
    float2 location=pano(atlasDirection(p))+shift/float2(35400.,40030.);
    float level0=max(0.f,log2(.061f*footprint));
    float3 rgb=a.earth.sample(planetS,location,0,level(level0)).rgb;
    float old=a.earth.sample(planetS,location,1,level(level0)).r;
    float3 clean=saturate((rgb-.82f*old)/max(.3f,1.-.77f*old));
    float coast=max(clean.g,clean.r)-clean.b;
    float edge=.007+.0023*footprint;
    float land=ramp(-.04-edge,-.031+edge,coast);
    float shore=ramp(-.247,-.061,coast);
    float sunEl=saturate(dot(local,sun));
    float day=ramp(-.053,.39,dot(local,sun));
    float wave=mix(.75f,1.12f,folds.b)+.077*ridge.a;
    float3 sea=float3(.0065,.0334,.044)*wave;
    sea+=float3(.0028,.0112,.0128)*shore;
    float shallows=exp(-abs(coast+.046)*56.);
    sea+=float3(.021,.064,.055)*shallows;
    // Ocean sunglint stretches toward the horizon at a low solar elevation.
    float3 halfV=safeunit(sun-ray);
    float slope=1.-saturate(dot(local,halfV));
    float spec=exp(-137.f*slope)*.424+exp(-19.f*slope)*.089;
    sea+=float3(.96,.914,.746)*spec*(.44+.95*ridge.r)*day;
    float3 desert=float3(.119,.087,.063);
    float3 forest=float3(.031,.052,.036);
    float arid=ramp(-.08,.257,clean.r-clean.g+.21*(clean.r-.55));
    float3 albedo=mix(forest,desert,arid);
    float plate=.51+.37*folds.r+.25*ridge.b+.43*micro*(sharp.g-.5);
    float3 mountain=a.maps.sample(tiled,(pos.xz+(folds.rg-.5)*14.)*.00272,2,
                                     level(max(0.f,log2(5.56f*footprint)))).rgb;
    float detail=dot(mountain,LUMA);
    float2 reliefUV=(pos.xz+(folds.rg-.5)*9.3+(ridge.ra-.5)*1.56)*.006;
    float3 crags=a.maps.sample(tiled,reliefUV,3,level(max(.0f,log2(10.f*footprint)))).rgb*2.-1.;
    float natural=saturate(.44+.71*dot(crags.xy,sun.xz)+.34*(littoral.g-.5)*micro);
    albedo*=plate*(.45+1.2*detail)*(.71+.63*natural);
    albedo+=.029*sq(clean);
    return mix(sea,albedo,land)*(.12+.88*day)*(.51+1.18*sunEl);
}

float cloudMass(float3 p,Assets a,float footprint,float high){
    // A nonrepeating satellite swath for each deck, longitude-safe throughout
    // the visible cap (surface arc under 3200 km in the supplied trajectory).
    float3 pos=p*earthR;
    float3 world=pos+high*float3(59.,-124.,417.);
    float4 curls=a.vol.sample(tile3,world*.00181);
    float4 billow=a.vol.sample(tile3,world*.00681+.038*curls.rab);
    float4 cumulus=a.vol.sample(tile3,world*.0294+.026*billow.arg);
    float2 drift=(curls.ga-.5)*26.+(billow.ra-.5)*7.4+(cumulus.ra-.5)*1.09;
    float2 g=pos.xz+drift;
    float2 axis=mix(float2(.817,.577),float2(-.461,.887),high);
    float2 loc=float2(dot(g,axis),dot(g,float2(axis.y,-axis.x)));
    float2 region=mix(float2(.405,.524),float2(.357,.461),high);
    float2 uv=region+loc/float2(15700.,7850.);
    float lod=max(0.f,log2(footprint*.132));
    float mask=a.earth.sample(planetS,uv,1,level(lod)).r;
    float patch=a.earth.sample(planetS,uv,1,level(max(lod,1.91f))).r;
    float micro=ramp(5.3,.8,footprint);
    float4 flakes=a.vol.sample(tile3,world*.086+.053*cumulus.gab);
    float density=mask*.792+.39*patch+.298*(curls.r-.5)+.332*(billow.r-.5);
    density+=ramp(18.,1.74,footprint)*(.281*(cumulus.r-.5)+.121*(billow.a-.5));
    density+=micro*(.143*(flakes.r-.5)+.106*(cumulus.g-.5));
    float w=max(0.f,density-(.231+.112*high));
    return w*1.405;
}

float3 orbit(float3 rd,float3 sun,Frame q,Assets a){
    float h=q.y*.001;
    float r0=earthR+h;
    float3 center=float3(0.,r0,0.);
    float b=-r0*rd.y;
    float progress=(q.z*.001)/earthR;
    float3 space=orbitalSky(rd,sun,progress);
    // Air at the observer fades continuously from deep cobalt to black.
    // All rays use the same horizon, above and below the atmosphere.
    float optical=exp(-max(0.f,h-9.)*.091);
    float3 veil=float3(.024,.107,.264)*optical*exp(-2.4*max(rd.y,0.f));
    space+=veil;
    if(b<=0.)return space;
    // Factored quadratic keeps the nearest intersection stable even at nadir.
    float c=h*(r0+earthR);
    float delta=b*b-c;
    float tangentH=-delta/(sqrt(max(0.f,earthR*earthR-delta))+earthR);
    float t=c/(b+sqrt(max(0.f,delta)));
    float3 normal=normalize(center+rd*min(b,t));
    float facing=saturate(-dot(rd,normal));
    float mu=saturate(dot(rd,sun));
    float sunlight=dot(normal,sun);
    float day=ramp(-.172,.234,sunlight);
    float forward=pow(saturate(dot(sun.xz,rd.xz)),3.21);
    float3 rim=mix(float3(.0029,.041,.059),float3(.014,.117,.141),day);
    rim+=float3(.733,.925,.813)*forward;
    float airHeight=max(0.f,tangentH);
    float3 upper=float3(.008,.044,.118)*(.43+.57*day);
    if(delta<=0.){
        // Slant-view optical depth falls away smoothly above the atmospheric limb.
        float haze=(1.-exp(-3.1*exp(-airHeight*.107)))/.95495;
        float halo=exp(-airHeight*.032);
        float through=ramp(.0,max(.006f,.985f*sqrt(c)/r0),-rd.y);
        float airglow=exp(-sq((airHeight-13.3)*.108));
        float3 blue=float3(.007,.049,.114)*airglow*(.52+.48*day);
        return space+((rim-upper)*haze+upper*halo+blue)*through;
    }
    float3 point=rx(normal,progress);
    float footprint=t*.00122/max(.071f,facing);
    float3 base=orbitalSurface(point,normal,rd,sun,a,footprint);
    // Drop elongated cloud shadows onto the surface before compositing the decks.
    float3 sunward=rx(sun,progress);
    float path=4.35/max(.14f,sunlight);
    float shadow=cloudMass(normalize(point*earthR+path*sunward),a,footprint+2.6,0.);
    float3 col=base*max(.29f,1.-.88*shadow);
    for(int k=0;k<2;k++){
        float high=float(k);
        float altitude=mix(3.7f,9.25f,high);
        float ci=(h-altitude)*(r0+earthR+altitude);
        float tc=ci/(b+sqrt(max(.0f,b*b-ci)));
        float3 pos=orbitalPoint(rd,tc,center,progress);
        float cover=cloudMass(pos,a,footprint,high);
        if(cover<.004)continue;
        float relief=cloudMass(normalize(pos*earthR+sunward*(2.34f+.96f*high)),a,footprint+.41,high);
        float veil=cloudMass(normalize(pos*earthR+sunward*(11.7f+6.3f*high)),a,footprint+4.15,high);
        float scatter=saturate(.42+.26*cover+1.78*(cover-relief)+.46*(cover-veil));
        float4 shafts=a.vol.sample(tile3,pos*earthR*.0163);
        scatter=saturate(scatter+.195*(shafts.g-.5)*ramp(5.4,.5,footprint));
        float3 lit=float3(1.038,.937,.786)*(.29+.84*day)*(.207+.433*sunlight+.24*forward);
        float3 shade=float3(.057,.079,.087)*(.42+.58*day);
        float3 cloud=mix(shade,lit,scatter)+float3(.203,.174,.135)*ramp(.37,1.,cover)*day*scatter;
        float alpha=1.-exp(-cover*(2.44-.99*high)/max(.48f,facing));
        col=mix(col,cloud,alpha);
    }
    // Slant air mass, approximating a spherical exponential density profile.
    float mass=2./(facing+sqrt(facing*facing+.00339));
    float3 trans=exp(-float3(.094,.139,.204)*mass);
    float3 air=mix(float3(.003,.022,.031),float3(.049,.097,.126),day);
    air+=float3(.308,.317,.286)*forward;
    col=col*trans+air*(1.-trans);
    col+=float3(.06,.074,.066)*pow(mu,4.);
    float gradient=exp(-facing*(8.27+2.92*forward));
    col=mix(col,air,.154*gradient);
    return mix(col,rim+space,gradient);
}
float3 from709(float3 srgb){
    float3 z=pow(clamp(srgb,.001f,.984f),float3(2.117));
    float3 b=.03-.59*z,x=2.51-2.43*z;
    return max(float3(0.),(sqrt(b*b+.56*x*z)-b)/max(float3(.01),2.*x));
}
float aoFactor(float3 point,float3 n,Geo m,float maxDist,int count){
    float3 U=safeunit(cross(n,abs(n.y)>.81?float3(1,0,0):float3(0,1,0))),V=cross(n,U);
    float total=0;
    for(int k=0;k<count;k++){
        float a=k*2.399963+.521;
        float b=(k+.514)/float(count);
        float3 dir=U*cos(a)+V*sin(a);
        float3 d=n*sqrt(1.-b)+dir*sqrt(b);
        Hit hit=intersectScene(m,point,d,.00045f,maxDist);
        total+=max(0.f,1.-hit.distance/maxDist);
    }
    return 1.-.845*total/float(count);
}
float3 clay(Surface s,float3 eye,float3 d,float3 sun,Geo set,Geo actor,Assets a,constant Params& p,bool live){
    float3 w=s.p+(live?eye:float3(0));
    float3 n=s.N;
    float3 org=w+s.Ng*max(.00095f,s.distance*.000006f);
    float r=s.distance;
    float t=dot(n,sun);
    bool shadow=t<0||blocked(set,org,sun,540.f)||blocked(actor,org-eye,sun,2.56f);
    float k=s.mat>=10&&s.mat<=15?.45:s.mat>=50?.57:.85;
    float3 c=k*(float3(.109,.15,.19)*(.71+.5*n.y)+(shadow?0.f:t)*float3(1.52,1.15,.811));
    if(r<4)c*=aoFactor(org,n,set,.56,4)*aoFactor(org-eye,n,actor,.342,4);
    return c;
}

// Six distant environment shells. Each is fixed to a set, never parented to the head.
// Intersect in world coordinates before converting directions into photographic radiance.
float3 wrapPhoto(float2 uv,int i,Assets a,float sharp){
    uv.x=fract(uv.x);
    float seam=min(uv.x,1.-uv.x);
    float3 C=a.photos.sample(clampS,uv,i,level(sharp)).rgb;
    if(seam<.021){
        float3 B=a.photos.sample(clampS,float2(1.-uv.x,uv.y),i,level(sharp)).rgb;
        C=mix(C,B,.5*ramp(.021,0.,seam));
    }
    float fade=min(uv.y,1.-uv.y);
    if(fade<.061){
        float3 zen=a.photos.sample(planetS,float2(.5,uv.y),i,level(8.)).rgb;
        C=mix(zen,C,ramp(.006,.061,fade));
    }
    return C;
}
float3 shellRay(float3 eyeDelta,float3 rd,float R){
    float projection=dot(eyeDelta,rd);
    float delta=projection*projection+R*R-dot(eyeDelta,eyeDelta);
    float t=sqrt(max(.01f,delta))-projection;
    return normalize(eyeDelta+t*rd);
}
float3 backdrop(float3 c,float dist,float3 eye,float3 d,float3 sun,Frame q,Assets a,constant Params& p){
    // A panorama may illuminate a ray that misses geometry. Distance
    // through solid rock must never be interpreted as transparency.
    if(p.white>.1||p.pass>0.||dist<1.e6)return c;
    int sc=int(q.scene);float f=q.f;
    int idx=0;
    float weight=0.,rad=5000.;
    float2 sunuv=float2(.3805,.509);
    float3 center=float3(0.,1.76,32.);
    float adjust=0.;
    float3 grade=1.;
    float cloudMask=0.;
    if(sc==0){
        float summit=step(1900.f,f);
        float low=1.-ramp(1236.,1545.,f);
        float high=win(f,1913.,1953.,3210.,3286.);
        float mnt=saturate(low+high);
        if(mnt<.001){
            // A subtler secondary bank behind independently marched clouds.
            idx=2;
            center=float3(0.,2220.,f<2600?1560.:4270.);
            rad=22000.;sunuv=float2(.238,.304);
            float deck=win(f,1540.,1584.,1881.,1913.)+ramp(3286.,3327.,f);
            weight=.208*deck*ramp(1170.,2750.,eye.y)*ramp(.393,-.19,d.y)*ramp(500.,5200.,dist);
            grade=float3(.548,.686,.79);
        }else if(summit>.5){
            idx=1;center=float3(0.,281.5,2528.6);
            rad=15800.;sunuv=float2(.4325,.4698);
            weight=high*ramp(11.2,59.5,dist)*(.129+.871*ramp(1330.,2460.,dist));
            weight*=1.-.76*ramp(-.03,-.54,d.z)*ramp(1890.,1945.,f);
            grade=float3(.884,.926,.998);
        }else{
            idx=0;rad=22100.;
            float lift=ramp(1265.,1438.,f);
            float rise=ramp(1438.,1498.,f);
            weight=low*ramp(mix(8.,76.,lift)+237.*rise,mix(43.,272.,lift)+308.*rise,dist);
            weight*=1.-.24*ramp(-.35,-.876,d.z)*ramp(87.,205.,dist)*ramp(25.,0.,eye.z);
            weight=saturate(weight);
            grade=float3(.843,.927,1.013);
        }
    }else if(sc==1){
        idx=3;rad=4240.;center=float3(20,4,760);
        sunuv=float2(.071,.269);
        weight=ramp(153.,544.,dist)*(.961-.21*ramp(280.,451.,eye.y));
        grade=float3(.65,.932,1.028);
        weight*=.681;
    }else if(sc==2){
        idx=4;rad=7200.;center=float3(0,7,920);
        sunuv=float2(.838,.294);
        weight=ramp(353.,1132.,dist);
        // Avoid the far cliff creeping across the coastal horizon during the dive.
        weight=max(weight,.978*ramp(77.,255.,dist)*ramp(3864.,3925.,f)*ramp(-.49,.3,d.z));
        grade=float3(.877,.965,.991);
    }else if(sc==3){
        idx=5;center=float3(206,57,1210);
        rad=38500.;sunuv=float2(.112,.22);
        weight=mix(.372,.826,ramp(-.047,.328,d.y))*(1.-ramp(4528.,4586.,f));
        grade=float3(.911,.976,.952);
    }else if(sc==4){
        idx=2;center=float3(0,2260,35);
        rad=26300.;sunuv=float2(.244,.305);
        weight=.746*(1.-ramp(4693.,4706.,f));
        grade=float3(.843,.936,.922);
    }
    if(weight<.0001)return c;
    if(sc==0 && f>1269. && f<1632.)center.z+=900.*ramp(1270.,1462.,f);
    float3 dir=shellRay(eye-center,d,rad);
    float2 uv=pano(dir);
    uv.x+=sunuv.x-.5-q.az/TWO;
    float h=uv.y;
    float delta=sunuv.y-.5+q.el/PI;
    // Preserve a stable local horizon; change the sun elevation progressively upward.
    if(idx==5){
        // Use the clouds above the mesa, not a second wall behind the
        // physical skyline. Distant ground remains fully ray traced.
        uv.y=.205*pow(saturate(h*2.),1.061);
        weight*=.66+.25*ramp(-.16,.34,d.y);
    }else if(idx==3||idx==4){
        float zero=idx==4?.502:idx==3?.488:.468;
        float st=ramp(.51f,.5-q.el/PI,uv.y);
        float offset=mix(zero-.5,delta,st);
        uv.y+=offset*ramp(.0,.22,uv.y)*ramp(1.,.753,uv.y);
    }else if(idx==0){
        uv.y+=delta*ramp(.0,.231,h)*ramp(.78,.463,h);
    }else{
        uv.y+=delta*ramp(.0,.17,h)*ramp(.945,.657,h);
    }
    float3 tex=wrapPhoto(uv,idx,a,0.);
    // Use the camera-solid-angle footprint for the weaker wide band.
    float3 broad=wrapPhoto(uv,idx,a,1.54);
    tex+=clamp((tex-broad)*.38,-.039,.039);
    float3 col=from709(tex)*grade;
    float mu=saturate(dot(d,sun));
    if(idx<=1){
        float b=max(0.f,1.f-mu);
        col+=float3(1.,.836,.653)*(.67*exp(-1727.*b)+6.47*exp(-9104.*b)+.076*exp(-102.*b));
        float hill=ramp(.18,-.32,d.y);
        float relief=ramp(.19,.69,tex.b);
        col*=.991+.08*relief*hill;
        weight*=.981;
    }
    if(idx==5){
        float mountain=ramp(.329,-.014,d.y);
        float3 veil=mix(float3(.217,.232,.231),float3(.516,.463,.356),pow(mu,3.3));
        col=mix(col,veil,.864*mountain);
        // Flatten saturation in distant reflected rock only.
        c=mix(c,veil,.725*mountain);
    }
    if(idx==2)col+=disk(d,sun)*.44;
    if(idx==0)weight*=mix(.91,.61,ramp(380.,1387.,f));
    if(idx>=3)col+=disk(d,sun)*(idx==4?.04:.14);
    return mix(c,col,saturate(weight));
}

float horizon(Frame q,float3 d){
    return mix(.685,1.f,saturate(d.y*.42+.5));
}
// Microfacet response. The normals use the same mip level as the measured colour.
float shine(float3 N,float3 L,float3 V,float rough,float F0){
    float3 H=safeunit(L+V);
    float NL=saturate(dot(N,L)),NV=max(.03f,saturate(dot(N,V))),NH=saturate(dot(N,H));
    float a2=max(.00022f,pow(rough,4.f));
    float t=(NH*NH*(a2-1.)+1.);
    float D=a2/max(.00000015f,PI*t*t);
    float k=.5*rough*rough;
    float vis=1./max(.03f,4.*(NV*(1.-k)+k)*(NL*(1.-k)+k));
    float F=F0+(1.-F0)*pow(1.-saturate(dot(V,H)),5.);
    return NL*D*F*vis;
}
struct TexturePair{float3 color,normal;};
TexturePair terrainDetail(float3 x,float3 n,float3 d,float r,Assets a,int slot,float scale,float width){
    float3 w=pow(abs(n),float3(4.));
    w/=max(.0001f,w.x+w.y+w.z);
    float face=max(.15f,abs(dot(n,d)));
    float lod=max(0.f,log2((r*12867.963f)/(width*scale*face)));
    float3 p=x/scale;
    float3 diffuse=0,normal=0;
    if(w.y>.01f){
        float3 b=a.maps.sample(tiled,p.xz,slot,level(lod)).rgb;
        float3 m=a.maps.sample(tiled,p.xz,slot+1,level(lod)).xyz*2.-1.;
        diffuse+=w.y*b;normal+=w.y*float3(m.x,0.,-m.y);
    }
    if(w.x>.01f){
        float3 b=a.maps.sample(tiled,p.zy,slot,level(lod)).rgb;
        float3 m=a.maps.sample(tiled,p.zy,slot+1,level(lod)).xyz*2.-1.;
        diffuse+=w.x*b;normal+=w.x*float3(m.z-1.,-m.y,m.x);
    }
    if(w.z>.01f){
        float3 b=a.maps.sample(tiled,p.xy,slot,level(lod)).rgb;
        float3 m=a.maps.sample(tiled,p.xy,slot+1,level(lod)).xyz*2.-1.;
        diffuse+=w.z*b;normal+=w.z*float3(m.x,-m.y,m.z-1.);
    }
    return {diffuse,normal};
}
// Drop in after terrainDetail(). Surfaces 10 through 15 are static. Door
// panels 42–44 retain the original body mesh, UV coordinates and motion.
float3 hatchRime(Surface s,float3 org,float3 eye,float3 d,float3 sun,
                 Geo set,Geo actor,Assets a,constant Params& p){
    float3 x=s.p;
    float r=s.distance;
    float3 n=normalize(mix(s.N,s.Ng,.212f));
    float4 ice=a.vol.sample(tile3,x*.0121);
    float4 fine=a.vol.sample(tile3,x*.082+.041*ice.rgb);
    float streak=.51*ice.g+.36*fine.a+.13*ice.b;
    float frost=ramp(-.033,.708,n.y+.63*(streak-.45)+.42*(fine.b-.49));
    float vein=ramp(.061,.013,abs(.69*ice.g+.31*fine.r-.48));
    frost*=1.-.23*vein*ramp(2.,6.,x.y);
    bool icicle=s.aux>11.;
    auto rock=terrainDetail(x,n,d,r,a,2,6.71,p.w);
    auto snow=terrainDetail(x,n,d,r,a,0,3.29,p.w);
    float3 powder=float3(.642,.738,.823)*(.5+.61*dot(snow.color,LUMA));
    float3 deep=sq(rock.color)*float3(.42,.581,.703);
    float cavity=ramp(.12,.78,streak);
    float3 body=mix(deep,float3(.113,.212,.288),.16+.57*cavity);
    float3 base=mix(body,powder,frost);
    float3 bump=mix(.64*rock.normal,.398*snow.normal,frost);
    if(icicle){
        base=float3(.194,.302,.387)*(.72+.49*ice.r);
        bump=.073*rock.normal;
    }
    n=normalize(n+bump);
    float ao=1.;
    if(r<29.)ao=mix(aoFactor(org,s.Ng,set,1.74,4),1.f,ramp(19.,29.,r));
    float mu=saturate(dot(n,sun));
    float vis=mu>.0&&!blocked(set,org,sun,2000.)&&!blocked(actor,org-eye,sun,21.)?1.:0.;
    float3 amb=mix(float3(.023,.043,.061),float3(.105,.152,.203),.5+.5*n.y);
    float bank=ramp(2.,7.,x.y)+ramp(17.,35.,abs(x.x));
    float cover=saturate(bank)*(.62+.31*ice.b+.17*fine.g);
    float3 direct=mix(float3(.784,.712,.634),float3(.182,.195,.221),saturate(cover));
    float3 c=base*(amb*ao+direct*mu*vis);
    if(s.aux>10.24&&s.aux<10.42){
        c=base*(amb*ao+.46*direct*mu*vis)+float3(.068,.096,.114)*saturate(.63+.37*n.y);
    }
    c+=float3(.013,.021,.027)*ramp(2.,6.,x.y)*(.53+.71*cavity);
    float edge=pow(1.-saturate(-dot(n,d)),4.);
    c+=min(1.12f,shine(n,sun,-d,icicle?.221:.52,.031))*vis*direct*.65;
    c+=float3(.024,.042,.061)*edge;
    if(icicle)c+=float3(.026,.046,.055)*(.31+.69*edge);
    // Let the footing pick up the same distant snow-field radiance as the
    // underlying pass. This avoids an apparent cutout at grazing angles.
    float bankFoot=ramp(11.,28.,abs(x.x))*ramp(8.1,-.41,x.y);
    float far= max(ramp(39.,58.,abs(x.x)),ramp(74.,210.,r));
    float feather=max(bankFoot,far);
    if(feather>.001){
        c=mix(c,backdrop(c,r,eye,d,sun,p.q,a,p),feather);
    }
    return c;
}

float3 metalwork(Surface s,float3 eye,float3 d,float3 sun,Geo set,Geo actor,
                 Assets a,constant Params& p,bool live){
    Frame q=p.q;
    float3 x=live?s.p+eye:s.p;
    float r=s.distance;
    float3 org=x+s.Ng*max(.0011f,.000007f*r);
    int m=s.mat;
    if(m==10&&s.aux>=9.)return hatchRime(s,org,eye,d,sun,set,actor,a,p);
    float3 n=normalize(mix(s.N,s.Ng,.093f));
    float open=ramp(8.,128.,q.f);
    float light=win(q.f,28.,166.,303.,587.);
    float2 offset=x.xy-float2(0.,1.72);
    float radius=length(offset);
    float angle=atan2(offset.x,offset.y);
    float front=ramp(-1.27,.01,x.z);
    if(m==10) front=1.;
    float inside=1.-front;
    float view=saturate(-dot(n,d));
    float metric=TWO*r/(p.w*max(view,.167f));
    float lod=max(0.f,log2(103.*metric));
    // World-space corrosion, hoarfrost and fine hammering are independent of
    // the eye. The original relief of the supplied door is locked to each leaf.
    float4 corr=a.vol.sample(tile3,x*.0243);
    float4 spot=a.vol.sample(tile3,x*.144+.038*corr.gar);
    float4 frost=a.vol.sample(tile3,x*.482+.026*spot.gbr);
    float patches=.43*corr.g+.35*spot.r+.22*frost.a;
    auto grain=terrainDetail(x,n,d,r,a,6,2.24,p.w);
    auto scale=terrainDetail(x+float3(4.21,13.5,-1.24),n,d,r,a,6,8.14,p.w);
    float pit=dot(grain.color,LUMA);
    float ox=dot(scale.color,LUMA);
    float rough=.357;
    float brushed=.37;
    float wear=.735+.44*pit+.23*ox+.28*(patches-.49);
    float3 base=float3(.118,.126,.132);
    float3 emissive=0.;
    float plate=1.;
    float bearing=saturate(s.aux);
    if(m==10){
        base=s.aux<1.55?float3(.139,.149,.157):float3(.183,.181,.172);
        brushed=.46;
        rough=.487;
        if(s.aux<.4)base*=.54;
    }
    if(m==10&&s.aux>.7&&s.aux<1.3){
        float cup=length(float2((abs(x.x)-7.42-.14*x.y)/3.18,(x.y-.56-.075*abs(x.x-1.4))/2.74));
        float recess=ramp(1.019,.942,cup);
        float edge=ramp(.018,.002,abs(cup-.975));
        base*=1.-.684*recess;
        base+=float3(.093,.094,.078)*edge;
    }
    if(m==11){
        float step=angle*30.+.19*sin(x.z*1.19)+.107*x.z;
        float valley=ramp(.77,.964,cos(2.*step));
        float stripe=.78+.217*cos(step)-.39*valley;
        base=float3(.056,.068,.077)*stripe;
        brushed=.31;
        rough=.443;
    }
    if(m==12){
        base=mix(float3(.021,.026,.031),float3(.201,.201,.184),bearing);
        rough=.438-.114*bearing;
        brushed=.283;
    }
    if(m==13||m==43){
        base=float3(.244,.223,.186)*(.47+.65*bearing);
        rough=.271+.174*patches;
        brushed=.191;
        if(m==43)base*=.374;
    }
    if(m==14||m==44){
        base=float3(.118,.141,.161);
        rough=.321;
        brushed=.163;
        if(m==44){
            emissive=float3(.144,.191,.209)*(.17+.71*ramp(0.,44.,q.f));
        }else if(x.z<-16.5&&s.aux>2.2){
            float rotor=angle*33.+1.4*radius+sin(radius*4.1)*.38;
            float lock=ramp(.391,.345,abs(radius-.825))*.74;
            float seam=ramp(.22,.032,abs(sin(.5*rotor)));
            float fine=ramp(.52,.06,abs(sin(6.19*radius+.49*spot.g)));
            float rim=ramp(.035,.009,abs(radius-1.416))+.73*ramp(.055,.008,abs(radius-.447));
            base=mix(float3(.028,.035,.041),float3(.117,.098,.072),lock+.16*patches);
            base*=.86+.216*cos(rotor)-.49*seam-.27*fine;
            emissive=(.007+.039*light)*float3(.443,.54,.596)*(.69+.238*patches+.12*cos(rotor));
            emissive+=rim*float3(.42,.277,.123)*(.71+.338*open+.16*spot.g);
            rough=.398;
        }else if(s.aux>1.5){
            float aperture=ramp(3.63,.31,radius);
            float etch=.79+.09*cos(13.*angle+1.73*radius)+.085*spot.g;
            float strength=.013+.063*open+6.74*light;
            emissive=float3(1.035,.969,.824)*etch*(.43+.75*aperture)*strength;
        }else{
            float breaks=.46+.54*ramp(-.59,.014,cos(angle*7.+x.z*.063));
            emissive=float3(.664,.876,.984)*(.39+.47*spot.a)*breaks*s.aux*(.86+.96*open+1.76*light);
        }
    }
    if(m==15){
        float grooves=x.z-.183*x.x*x.x;
        float ring=abs(sin(PI*(grooves+17.)/1.453));
        float tread=ramp(.11,.047,ring)+.55*ramp(.32,.03,ring);
        float rib=pow(abs(sin(59.3*x.x+3.1*corr.g+.44*x.z)),6.);
        float track=.74+.13*spot.a+.22*rib-.31*tread;
        base=float3(.071,.083,.096)*track;
        rough=.37+.094*patches;
        brushed=.179;
        plate=.73;
    }
    if(m==42){
        base=float3(.033,.046,.055);
        brushed=.29;
        rough=.471;
    }
    // Reproject the hatch at a fixed physical scale. Only luminance and relief
    // condition the metal; the baked sky, snow, exposure and borders are excluded.
    if(m==42||(front>.004&&m!=15&&m!=14&&m!=44)){
        float2 uv=m==42?s.uv:float2(.434,.567)+offset*float2(-.0534,-.1286);
        float2 mrg=min(uv,1.-uv);
        float use=m==42?1.:front*ramp(.005,.071,mrg.x)*ramp(.016,.127,mrg.y)*ramp(.816,.691,uv.y);
        float3 b=a.film.sample(clampS,uv,0,level(lod)).rgb;
        float3 broad=a.film.sample(clampS,uv,0,level(lod+2.18)).rgb;
        float l=dot(b,LUMA);
        float emboss=l-dot(broad,LUMA);
        if(m==42){
            float2 arm=(uv-float2(.434,.562))*float2(18.484,-7.776);
            float2 q=float2(abs(arm.x),arm.y);
            float curl=q.x-.95-.104*q.y*q.y+.14*q.y;
            float spine=ramp(.052,.012,abs(curl));
            float vein=pow(abs(cos(atan2(q.y-.11,q.x-.36)*14.+.93*q.x)),17.);
            float detail=ramp(.119,.052,metric);
            base+=float3(.572,.641,.636)*max(.0f,l+1.11f*emboss);
            base+=float3(.055,.065,.062)*(spine+.29*vein)*detail;
            emissive+=float3(.019,.026,.027)*l;
        }else{
            float modulation=.294+1.39*l+.91*emboss;
            base*=mix(1.f,modulation,use);
        }
        if(lod<2.6&&use>.03){
            float2 jump=float2(1./1920.,1./800.)*exp2(lod);
            float du=dot(a.film.sample(clampS,uv+float2(jump.x,0),0,level(lod)).rgb-b,LUMA);
            float dv=dot(a.film.sample(clampS,uv+float2(0,jump.y),0,level(lod)).rgb-b,LUMA);
            float3 slope=float3(m==42?-du:du,dv,0.);
            n=normalize(n+use*slope*(m==42?1.417:.87)*ramp(2.6,.96,lod));
        }
    }
    float rim=pow(1.-view,3.);
    float rust=ramp(.425,.791,ox+.43*(corr.g-.5)+.24*(spot.a-.5));
    base=mix(base,base*float3(1.16,1.042,.841),rust*.661);
    base*=wear*wear;
    // Windward edges carry a salt-and-ice scale; the sill is scoured in
    // the middle and holds snow in the incised outer drainage channels.
    float edge=front*ramp(.16,.91,n.y+.45*(corr.r-.45));
    float cold=front*ramp(.43,.71,.63*patches+.26*frost.b+.27*spot.b);
    float snowgrain=ramp(.4,.77,spot.g+.83*(frost.r-.47));
    float iceRun=a.vol.sample(tile3,x*float3(.74,.063,.341)+.043*spot.rgb).a;
    float run=ramp(.62,.88,iceRun+.44*(spot.r-.42));
    float white=saturate(.167*cold+.43*edge*(.47+.68*frost.r));
    if(m==15){
        white+=ramp(-1.31,.94,x.z)*ramp(.16,1.85,abs(x.x))*(.51+.84*patches);
    }
    if(m==42||m==43||m==44)white*=.24;
    if(m==10){
        white*=.32+.67*snowgrain;
        white+=.164*run*(.53+.56*edge);
    }
    base=mix(base,float3(.61,.701,.743),saturate(white));
    n=normalize(n+brushed*(.715*grain.normal+.37*scale.normal)+.036*(frost.rgb-.5));
    rough=clamp(rough+.12*(spot.g-.53)+.27*white,.22,.73);
    float ao=1.;
    if(r<44.){
        float occ=aoFactor(org,s.Ng,set,1.21,4);
        ao=mix(occ,1.f,ramp(23.,44.,r));
    }
    float nl=saturate(dot(n,sun));
    float vis=nl>.0&&!blocked(set,org,sun,1230.f)&&!blocked(actor,org-eye,sun,28.f)?1.:0.;
    float up=.5+.5*n.y;
    float3 ambient=mix(float3(.047,.071,.093),float3(.171,.216,.276),up);
    float3 hatch=normalize(float3(.0,1.91,.73)-x);
    float entry=saturate(dot(n,hatch));
    float falloff=exp(min(.0f,.147f*x.z));
    float3 bounce=float3(.086,.113,.132)*(.66+.61*up);
    bounce+=float3(.421,.534,.621)*open*(.16+.82*entry)*falloff;
    bounce+=float3(.291,.286,.251)*light*(.23+.64*saturate(-n.z))*ramp(-3.,-17.,x.z);
    ambient=mix(ambient,bounce,inside);
    if(live)ambient=mix(float3(.239,.286,.289),ambient,open);
    float3 direct=float3(.544,.507,.447);
    if(live&&d.z<0.){
        direct*=.226;
        ambient*=.426;
        base*=.68;
    }
    float3 color=base*(ao*ambient+direct*vis*nl);
    float spec=min(.87f,shine(n,sun,-d,rough,.168));
    color+=direct*vis*spec*.426;
    // A single secondary intersection preserves reflections from the arch,
    // ice overhang and character. Glancing highlights soften on oxidized metal.
    float3 reflected=reflect(d,n);
    float3 env=sky(reflected,sun,q,a,4.);
    Hit h=intersectScene(set,org,reflected,.0026,48.);
    if(h.distance<47.99){
        const device Vertex& v=set.v[set.idx[h.id*3]];
        int mat=int(v.mat+.5);
        if(mat==14){
            env=v.aux>1.f?float3(.194,.185,.177)*(.16+.448*light):float3(.231,.386,.441)*(.59+open);
        }else if(mat<5||(mat==10&&v.aux>9.f)){
            env=float3(.116,.149,.196)*(.53+.48*up);
        }else{
            env=float3(.023,.032,.039)*(.53+.75*up+.6*light);
        }
    }
    if(blocked(actor,org-eye,reflected,16.f))env*=.21;
    float reflectedGlow=pow(saturate(-reflected.z),17.);
    env+=float3(.353,.279,.173)*light*reflectedGlow*inside;
    color+=min(float3(2.43),env)*(.059+.226*rim)*(.933-.52*rough)*ao*plate;
    color+=float3(.022,.03,.034)*rim*(.34+.46*pit)*ao;
    // Forward scatter from the aft luminous canopy. It is confined to the
    // interior, with the real aperture and its flanges providing occlusion.
    float spill=light*ramp(.52,-4.14,x.z);
    float glare=pow(saturate(-d.z),10.14);
    color+=float3(.389,.342,.291)*spill*glare*(.53+.76*open);
    if(m==10||m==12||m==13){
        float cover=front*ramp(2.2,6.1,x.y);
        color*=1.-.43*cover;
        float etched=ramp(.63,.886,iceRun+.68*(frost.r-.42));
        color+=float3(.031,.042,.051)*etched*front*ao*(.28+.71*up);

    }
    if(m==10&&s.aux>1.5){
        float sweep=ramp(-.091,.23,reflected.y);
        color+=float3(.027,.034,.038)*sweep*(.4+.69*pit);
    }
    if(!live&&inside>.0&&m!=14){
        float running=ramp(1.04,.1,abs(sin((x.z+.046)*18.+.22*corr.r)));
        color*=1.-.21*inside*running*ramp(.141,.032,metric);
    }
    color+=emissive;
    return color;
}

float3 land(Surface s,float3 eye,float3 d,float3 sun,Geo set,Geo actor,Assets a,constant Params& p){
    int m=s.mat;
    if(m>=10&&m<=15)return metalwork(s,eye,d,sun,set,actor,a,p,false);
    Frame q=p.q;
    float3 x=s.p;float r=s.distance;
    float3 ng=s.Ng,n=s.N;
    float3 albedo=.5;float rough=.63,ks=.029,ao=1.;
    float3 emission=0;
    float3 texx=x;
    float scale=1;
    float3 org=x+ng*max(.00121f,r*.000008f);
    float vdiff=hash3(floor(x*11.));
    float3 mask=0;
    float snow=0;
    // Granular ice and basalt flecks are modelled at contact distance.
    // The edges take light at a different angle from the compressed bed.
    if(m==9){
        float rnd=s.aux;
        n=normalize(mix(n,ng,.39));
        float nl=saturate(dot(n,sun));
        float fres=pow(1.-saturate(-dot(d,n)),4.);
        float light=nl>.0&&!blocked(set,org,sun,412.,.00081f)&&!blocked(actor,org-eye,sun,6.)?1.:0.;
        float3 scatter=mix(float3(.087,.144,.166),float3(.448,.626,.683),rnd);
        float3 env=float3(.124,.179,.205)*(.64+.67*saturate(n.y*.5+.5));
        float3 lit=float3(1.05,.956,.834)*light;
        float sparkle=min(2.5f,shine(n,sun,-d,.13+.24*rnd,.065));
        float3 ice=scatter*(env+.17+lit*nl)+float3(.19,.29,.37)*fres;
        return ice+lit*sparkle*.639;
    }
    if(m<=4){
        // Snowpack and graphite rock. Larger world scales are blended logarithmically.
        float aheight=length(float2(x.x,x.z-2530));
        float dist=min(aheight,length(float2(x.x,x.z-35)));
        float xh=ramp(13,200,dist);
        float qf=fb((x.xz+float2(x.y*.452,-x.y*.36))*.097f);
        float fine=noise(x.xz*2.1+x.y*.9);
        float3 coverNormal=n;
        // Only static snow stores dy/dx and dy/dz. The moving pressure
        // front (78, remapped to 1) stores metres in UV, with v above 2463.
        if(q.scene==0 && m==1 && q.f>1954. && q.f<2010. && r<198. &&
           x.z>2396. && x.z<2503. && abs(x.x)<24. && all(abs(s.uv)<float2(8.))){
            float bank=win(x.z,2396.,2421.,2486.,2503.)*ramp(24.,7.,abs(x.x));
            float w=win(q.f,1954.,1962.,1984.,2010.)*ramp(198.,125.,r)*ramp(3.5,13.,r)*bank;
            float4 field=a.vol.sample(tile3,x*.0242);
            float4 broad=a.vol.sample(tile3,x*.124+.211*field.gra);
            float4 crystal=a.vol.sample(tile3,x*.512+.073*broad.agr);
            float3 grit=.419*field.bga+.388*broad.arg+.193*crystal.rga-.5;
            float3 fitted=safeunit(float3(-s.uv.x,1.,-s.uv.y)+0.48*grit);
            coverNormal=safeunit(mix(n,fitted,.963*w));
            n=safeunit(mix(n,coverNormal,0.899*w));
        }
        if(q.scene==0 && m==1 && x.z>2530.35 && x.z<2733. && abs(x.x)<42. && r<241.){
            // The UVs of the heightfield hold gradients fitted over a
            // metric disc. A one-cell slope would turn sub-pixel crosswise
            // flutes into long stripes of exposed rock on the snowpack.
            float spread=ramp(2549.,2585.,x.z);
            float across=ramp(mix(9.2,42.,spread),mix(2.18,9.,spread),abs(x.x));
            float w=0.97*across*win(x.z,2530.35,2533.45,2670.,2733.);
            float3 broad=safeunit(float3(-s.uv.x,1.,-s.uv.y));
            w*=ramp(241.,164.,r)*win(q.f,2117.,2160.,3241.,3262.);
            coverNormal=safeunit(mix(n,broad,w));
            n=safeunit(mix(n,coverNormal,0.44*w));
            float2 plane=float2(.81*x.x+.58*x.z,-.58*x.x+.81*x.z)+.072*x.y;
            float4 strata=a.vol.sample(tile3,x*.116f);
            float4 roll=a.vol.sample(tile3, float3(plane*float2(.042,.31),.602*x.y)+.306*strata.agr);
            float4 grain=a.vol.sample(tile3,float3(plane*float2(.39,1.28),1.04*x.y)+.29*roll.abg);
            float wind=saturate(.28*strata.r+.6*roll.g+.12*grain.a);
            float tuft=.51*wind+.33*grain.r+.16*grain.b;
            float load=w*ramp(146.,45.,r);
            float2 shifts=load*.493*float2(tuft-.48,wind-.49);
            qf=saturate(qf+.262*shifts.x);
            fine=saturate(fine+.286*shifts.y);
            coverNormal=safeunit(coverNormal+float3(shifts.y,shifts.x,-shifts.y)*.637);
            n=safeunit(n+float3(-shifts.y,shifts.x,shifts.y)*.682);
        }
        float steep=1.-abs(coverNormal.y);
        float wn=ramp(.83,.22,steep+.37*(qf-.41)+.085*(fine-.44));
        snow=m==1?saturate(wn+.095f):m==4?.69:m==3?.15f:.91*ramp(.26,.74,n.y+.51*(qf-.49));
        if(m==1)snow*=1.-.55*ramp(.933,.76,coverNormal.y)*ramp(.25,.7,qf);
        float3 snowN=n;
        float3 powder=0;
        if(snow>.004){
            auto sa=terrainDetail(x,n,d,r,a,0,3.84,p.w);
            auto sb=terrainDetail(x+float3(56.,11.,41.),n,d,r,a,0,29.4,p.w);
            float tone=.69*dot(sa.color,LUMA)+.31*dot(sb.color,LUMA);
            powder=float3(.741,.795,.829)*(.57+.58*tone+.085*(qf-.42));
            snowN=normalize(n+.434*sa.normal+.218*sb.normal);
            if(q.scene==0 && m==1 && x.z>2530.3 && x.z<2597. && abs(x.x)<42. && r<64.){
                // Fine wind crust drifts across rather than along the fall line.
                float smear=ramp(57.,19.,r)*win(q.f,2117.,2160.,3241.,3262.)
                           *win(x.z,2530.3,2533.15,2565.,2597.)*ramp(42.,21.,abs(x.x));
                float3 t=x-float3(.0,280.,2530.);
                float3 along=float3(.814*t.x+.581*t.z,t.y,-.581*t.x+.814*t.z);
                float4 a0=a.vol.sample(tile3,along*float3(.085,.26,.171));
                float4 a1=a.vol.sample(tile3,along*float3(.29,.58,.76)+.116*a0.arg);
                float4 a2=a.vol.sample(tile3,along*float3(1.4,2.24,2.18)+.194*a1.bar);
                float frost=.25*a0.g+.35*a1.a+.25*a1.r+.15*a2.g;
                float rim=ramp(.22,.69,frost+.16*(a2.a-.45));
                float crystal=ramp(.41,.56,.29*a1.b+.312*a0.a+.39*a2.r);
                powder*=1.+smear*(0.243*(rim-.61)+0.076*(crystal-.5));
                snowN=safeunit(snowN+0.168*smear*(a2.bgr-.5));
            }
            if(r<32&&m==1){
                float ripple=fb(x.xz*float2(.82,3.72)+.75*qf);
                float ice=ramp(.24,.67,ripple)*(.47+.53*qf);
                powder=mix(powder,float3(.292,.372,.417),ice*.48);
                float2 uv=x.xz;
                float blood=0.;
                if(x.z<min(35.f,eye.z-.6f)&&x.z>.2){
                    float id=round((x.z+6.7)/.746);
                    float side=fmod(id,2.)*2.-1.;
                    float2 dx=float2(x.x-.147*side-(.56*ramp(.0,9.,x.z)*(1.-ramp(9.,31.,x.z))),x.z-(id*.746-6.7));
                    float footprint=length(dx*float2(15.f+2.5f*sin(dx.y*39.),6.14f));
                    blood=ramp(.96,.44,footprint);
                    powder*=1.-.34*blood;
                }
                if(x.z>2524.&&x.z<2534.){
                    float2 dp=x.xz-float2(.18,2529.214);
                    float dent=length(dp);
                    float pressure=ramp(2990.,3040.,q.f);
                    float a1=atan2(dp.y,dp.x);
                    float crack=pow(saturate(cos(a1*14.+noise(dp*36.)*3.)),23.);
                    powder*=1.-pressure*(.52*ramp(.164,.06,dent)+.26*crack*ramp(.6,.08,dent));
                }
                // The crust contains mineral pockets, small plane changes,
                // refrozen ridges, subsurface white scatter and pressure ice.
                // Filter by the solid angle of a pixel to avoid sparkling at range.
                if(r<6.6){
                    float foot=r*TWO/p.w/max(.17f,dot(n,-d));
                    float macro=ramp(6.6,2.1,r);
                    float mids=ramp(.0135,.0027,foot);
                    float grains=ramp(.0031,.00043,foot);
                    float3 vtx=float3(uv.x,uv.y-2528.,x.y-280.);
                    float4 pack=a.vol.sample(tile3,vtx*.129);
                    float4 band=a.vol.sample(tile3,vtx*float3(.69,.49,.81)+.098*pack.bga);
                    float4 grit=a.vol.sample(tile3,vtx*2.214+.135*band.gba);
                    float4 dot0=a.vol.sample(tile3,vtx*5.97+.061*band.arg);
                    float flaw=.4*(pack.a-.37)+.58*band.g+.39*grit.r;
                    float dust=ramp(.47,.866,flaw)*(.31+.61*grit.g);
                    float mantle=ramp(.52,.878,pack.g+.17*band.a+.068*grit.r);
                    float pebble=ramp(.601,.805,.46*band.b+.65*grit.b+.18*(dot0.g-.34));
                    float coffee=pebble*ramp(.38,.69,pack.a+band.a*.13);
                    float hoar=.13*band.a+.94*grit.r+.416*(dot0.r-.45)*grains;
                    float3 sCold=mix(float3(.482,.595,.652),float3(.932,.974,.969),hoar);
                    float3 shard=mix(sCold,float3(.073,.139,.147),min(.87f,coffee*mids+.32*dust));
                    float paint=.63-.19*mantle;
                    powder=mix(powder,shard,macro*paint);
                    float3 pN=grit.bgr-.5+(dot0.gra-.5)*grains*.68;
                    snowN=normalize(mix(snowN,n,.49*macro)+pN*(.365+.561*dust)*mids*macro+.146*(band.bra-.5)*macro);
                    float3 soft=mix(float3(.135,.205,.245),float3(.312,.431,.483),.74*pack.r);
                    emission+=soft*macro*max(0.f,hoar-.46)*.174;
                    // Cold white crust along the bank where the fingers and fist land.
                    float cuff=ramp(2495.,2527.,x.z)*ramp(2532.,2530.,x.z);
                    float contact=saturate(ramp(.043,.49,abs(x.x-.193))+.52*ramp(.19,.622,abs(x.z-2529.22)));
                    emission+=float3(.064,.087,.091)*(.4+.7*contact)*cuff*macro*powder;
                    rough=.67-.251*mantle+.129*dust;
                    ks=.023+.024*grit.g;
                }
                float frost=pow(hash3(floor(x*520)),59.)*(1.-ramp(2.75,10.,r));
                emission+=frost*float3(.160,.217,.25);
            }
            if(r>6.6||m!=1){rough=mix(.63,.57,1.-ramp(0.,28.,r));ks=.034;}
        }
        float3 dark=float3(.14,.15,.17);float3 rockN=n;
        if(snow<.998){
            auto s0=terrainDetail(x,n,d,r,a,2,m==3?.33f:9.7f,p.w);
            auto s1=terrainDetail(x,n,d,r,a,2,38.52f,p.w);
            dark=sq(mix(s0.color,s1.color,.36))*(.36+.62*qf);
            dark=mix(float3(dot(dark,LUMA)),dark,.49)*float3(.611,.748,.813);
            rockN=normalize(n+.78*s0.normal+.31*s1.normal);
        }
        n=normalize(mix(rockN,snowN,snow));
        albedo=mix(dark,powder,snow);
        if(m==2 && x.z<43. && r<21.){
            // The nearest basalt blocks on either side of the ramp need a
            // different grain scale from the valleys behind them. Wind crust
            // bridges the fine clefts without filling the exposed lee side.
            const float blend=ramp(21.,8.,r)*ramp(43.,37.,x.z);
            float4 rind=a.vol.sample(tile3,x*.117f);
            float4 speck=a.vol.sample(tile3,x*.588f+.118*rind.bga);
            float4 dust=a.vol.sample(tile3,x*1.697+.087*speck.agr);
            float strata=abs(sin(x.y*24.3+x.x*3.1+x.z*3.5+3.16*rind.a+1.01*speck.g));
            float split=ramp(.288,.026,strata)*ramp(.38,.76,rind.b+.19*speck.b);
            auto fleck=terrainDetail(x,s.N,d,r,a,2,1.08,p.w);
            float drift=ramp(-.36,.71,s.N.y+.59*(rind.g-.43)+.83*(speck.g-.46));
            float cover=mix(snow,drift,.79);
            float3 plate=sq(fleck.color)*float3(.46,.555,.65)*(.51+.76*speck.a);
            float grain=(.632+.36*speck.b+.338*dust.a);
            float3 pack=float3(.639,.726,.775)*grain;
            float3 talus=mix(plate,pack,cover)*(1.-.46*split*(1.-cover));
            albedo=mix(albedo,talus,blend*.915);
            n=safeunit(n+blend*(.31*fleck.normal*(1.-.56*cover)
                     +.39*(speck.arg-.5)+.17*(dust.bga-.5)*ramp(9.,2.,r)));
            ao*=1.-.184*blend*split;
            snow=mix(snow,cover,blend);
        }
        if(m==1)ao=1.-.37*saturate(s.aux);
        if(m==3&&r<15.){
            float soot=ramp(.24,.87,s.aux);
            albedo=mix(albedo,float3(.071,.093,.104)*(.82+.61*s.aux),soot*.71);
            albedo+=float3(.151,.178,.193)*ramp(.14,.91,n.y)*sq(1.-soot);
        }
    }else if(m==20||m==23||m==21||m==22){
        float fl=fb(x.xz*.096+.41*x.y);
        if(m==20){
            auto grass=terrainDetail(x,n,d,r,a,8,8.86,p.w);
            auto rock=terrainDetail(x,n,d,r,a,4,47.6,p.w);
            float wt=saturate(.5*s.aux+.62*ramp(.92,.56,abs(n.y)));
            float lum=dot(grass.color,LUMA);
            albedo=mix(float3(.79,.515,.216)*(.29+lum*lum)*(.76+.51*fl),sq(rock.color)*.71f,wt);
            n=normalize(n+mix(.36*grass.normal,.47*rock.normal,wt));
        }else if(m==23){
            float v=.695+.38*s.aux+.15*fl;albedo=float3(.477,.359,.183)*v;
            emission=float3(.083,.055,.022)*(.46+.78*s.aux);
            n=normalize(n+UP*.94);
        }else if(m==21){
            float f=fb(x.xz*3.+x.y*.87);
            albedo=mix(float3(.035,.042,.016),float3(.139,.169,.058),saturate(f*.72+.41*s.aux))*(.7+fl);
            n=normalize(n+.28*float3(f-.5,.35,fl-.5));
        }else albedo=float3(.081,.046,.026)*(.69+fl);
    }else{
        auto s1=terrainDetail(x,n,d,r,a,2,13.72,p.w);
        auto s2=terrainDetail(x+float3(34.,12.,-23.),n,d,r,a,4,65.7,p.w);
        float split=fb(x.xz*.042+float2(x.y*.056,-x.y*.11));
        float stripe=fb(float2(x.y*.217+x.x*.0065+split*.66,x.z*.0062));
        float f=fb(x.xz*.119+x.y*.084);
        if(m==24||m==25){
            albedo=float3(.744,.698,.582)*(.62+stripe*.47+f*.37);
            if(m==24)albedo=mix(float3(.095,.136,.039)*(.56+.73*split),albedo,ramp(.07,.36,s.aux));
            if(m==25)albedo=sq(s1.color)*.71;
        }else{
            float w=ramp(.53,.91,n.y*.64+.49*split+.31*f);
            float3 rock=mix(s1.color,s2.color,.31);
            albedo=sq(rock)*float3(1.168,.784,.549)*(.58+.69*stripe+.36*split);
            albedo=mix(albedo,float3(.46,.323,.194)*(.76+.43*f),w*.62);
            albedo*=.84+.23*ramp(.34,.56,stripe);
            ao=clamp(.84+.25*split+.18*(f-.55),.47,1.);
        }
        n=normalize(n+.81*s1.normal+.52*s2.normal);
    }
    float ndl=saturate(dot(n,sun));
    float visibility=ndl>0.&&!blocked(set,org,sun,4300.,max(.00071f,r*.000006f))?1.:0.;
    if(q.scene==0&&m==1&&r<6.8&&q.f>1975.&&q.f<3259.){
        // A diffuse contribution under a broad overcast sky shortens the
        // long, hard streaks from tiny particles at grazing incidence.
        float3 A=normalize(sun+float3(-.31,.42,-.053));
        float3 B=normalize(sun+float3(.172,.293,.12));
        float3 C=normalize(sun+float3(.48,.595,.102));
        float3 rays[3]={A,B,C};
        float macro=0.f;
        for(int j=0;j<3;++j){
            float3 R=rays[j];
            if(!blocked(set,org,R,14.,.00091f)&&!blocked(actor,org-eye,R,4.2))macro+=.31+.69*saturate(dot(R,n));
        }
        float soft=ramp(6.8,3.8,r);
        float illum=.26*visibility+.291*macro;
        visibility=mix(visibility,min(1.f,illum),soft);
        ndl=mix(ndl,.107+.446*ndl+.121*saturate(n.y),soft);
    }
    // A broad lobe from the overcast sky softly fills the shadows cast
    // by the small chips near the door without flattening the far mountains.
    if(q.scene==0 && m<=2 && r<13. && x.z>0. && x.z<48.){
        float cover=ramp(13.,4.,r)*ramp(0.,2.,x.z)*ramp(48.,41.,x.z);
        float sky=saturate(.31+.69*n.y);
        float soft=saturate(.67*visibility+.33*sky);
        visibility=mix(visibility,soft,cover);
        ndl=mix(ndl,ndl*.705+.128*sky,cover);
    }
    if(r<36.&&visibility>.0){
        // The camera can skim less than a metre above the trough.
        // Feather the angular solar samples into the distant shadow.
        // A binary cutoff makes a contour slide with the viewer.
        bool polar=q.scene==0&&q.f>1975.&&q.f<3249.;
        float blend=polar?ramp(3.27,.92,r):0.f;
        float contactSun=1.f;
        if(blend>0.){
            // Integrate a shadow penumbra over a finite, overcast polar sun.
            // A large contribution comes from the low sky around the solar disk.
            float3 tangent=normalize(cross(sun,UP));
            float3 plane=cross(tangent,sun);
            float phi=hash3(floor(x*125.))*6.283;
            float blockedSamples=0.f;
            for(int j=0;j<5;j++){
                float theta=phi+j*2.39996;
                float radius=sqrt(.11+.194*j);
                float3 ray=normalize(sun+.047*radius*(cos(theta)*tangent+sin(theta)*plane));
                blockedSamples+=blocked(actor,org-eye,ray,6.)?1.:0.;
            }
            contactSun=1.-.086*blockedSamples;
        }
        float distantSun=1.;
        if(blend<1.&&blocked(actor,org-eye,sun,40.)){
            distantSun=m==1?.38*(polar?ramp(7.4,4.2,r):float(r<6.8)):0.;
        }
        visibility*=mix(distantSun,contactSun,blend);
    }
    if(r<8.){
        float occ=aoFactor(org,ng,set,1.23,4);
        float contact=r<3.?aoFactor(org-eye,ng,actor,.27,6):1.;
        if(r<1.27&&q.scene==0&&q.f>1975.&&q.f<3245.){
            float close=aoFactor(org-eye,ng,actor,.047,9);
            contact*=.329+.671*close;
        }
        ao*=mix(occ*contact,1.,ramp(3.,8.,r));
    }
    float up=saturate(.53+.47*n.y);
    float3 ambient=mix(float3(.025,.041,.067),float3(.157,.236,.334),up);
    float3 direct=float3(1.62,1.36,1.072);
    if(q.scene==0){
        ambient=mix(float3(.03,.042,.054),float3(.093,.132,.165),up);
        direct=float3(1.02,.89,.774);
        float oc=1.-ramp(-4.,8.,x.z);
        ao*=1.-oc*.43;
        ambient*=.97+.156*pow(saturate(dot(d,sun)),6.);
        float skyWeight=.31+.69*ramp(-.114,.291,n.y);
        float terrainHaze=1.-ramp(.5,6.,r);
        ambient*=.94+.06*skyWeight;
        // The overturned layer beneath the rim is compact ice in shade.
        // Its grains pick up the sky through the thinner upper edge and
        // stay fixed in object space as the viewer looks up the bank.
        if(m==1 && x.z>2525.25 && x.z<2528.42 && r<4.7 && q.f>1988. && q.f<2248.){
            float lip=win(x.z,2525.25,2527.08,2527.84,2528.42)
                     *win(q.f,1988.,2004.,2178.,2248.)*ramp(4.7,1.78,r);
            float3 l=x-float3(0.,280.,2528.);
            float4 strata=a.vol.sample(tile3,l*float3(.142,.339,.131));
            float4 crystals=a.vol.sample(tile3,l*float3(.849,1.045,.713)+.061*strata.bgr);
            float4 mill=a.vol.sample(tile3,l*2.85+.124*crystals.grb);
            float slope=ramp(.845,.11,abs(ng.y));
            float top=ramp(-1.32,.094,l.y);
            float drift=.08*strata.g+.036*strata.b-.066;
            float3 anisotropy=float3(l.x,l.y*1.59+drift,l.z);
            auto snowpack=terrainDetail(anisotropy,ng,d,r,a,0,1.05,p.w);
            auto seams=terrainDetail(anisotropy+float3(.54,.097,.53),ng,d,r,a,2,1.47,p.w);
            float3 opacity=a.vol.sample(tile3,float3(.117*l.x,.746*(l.y+drift),.19*l.z)).bgr;
            float oxide=dot(seams.color,LUMA);
            float shape=saturate(.11+1.21*slope)*lip;
            float granule=saturate(.46*strata.b+.17*crystals.b+.37*mill.r);
            float iceDepth=ramp(.12,.86,.24*granule+.34*opacity.r+.38*opacity.g+.42*oxide-.08);
            float plane=ramp(.19,.88,.58*oxide+.83*dot(snowpack.color,LUMA)+.32*granule-.1);
            float3 crust=normalize(ng+.72*snowpack.normal+.37*seams.normal+.12*(mill.brg-.5));
            float trace=.53+.47*saturate(dot(crust,normalize(float3(.315,.881,-.319))));
            float3 frost=mix(float3(.169,.205,.239),float3(.632,.687,.734),.29*iceDepth+.71*plane);
            frost*=trace*(.717+.72*oxide);
            float3 bank=mix(albedo,frost,.703+.119*plane);
            albedo=mix(albedo,bank,shape);
            float3 fill=float3(.075,.088,.112)*(.52+.77*top);
            ambient+=shape*fill*trace;
            emission+=shape*top*top*float3(.03,.038,.048)*(.57+.676*iceDepth)*trace;
            n=normalize(mix(n,crust,.72*shape));
            rough=mix(rough,.485+.16*mill.a,shape);
            ks=mix(ks,.032,shape);
            // Broken grains along the freshly sheared lip collect soft
            // light. Their position is independent of the view direction.
            float ledge=ramp(-.186,.018,l.y+.061*(strata.g-.59)+.019*(mill.r-.5));
            float veins=ramp(.35,.69,plane+.237*(mill.b-.63));
            float porous=lip*ledge*veins*(.69+.31*slope);
            albedo=mix(albedo,float3(.688,.765,.819)*(.247+.839*trace),porous*.241);
            emission+=porous*float3(.044,.046,.051)*(.63+.53*oxide)*ao;
        }
        float takeoffLight=win(q.f,1199.,1283.,1550.,1623.);
        float liftSky=takeoffLight*(.32+.492*ramp(6.,92.,eye.y))*(1.-.72*win(q.f,1254.,1288.,1480.,1578.));
        ambient*=1.+liftSky*float3(1.264,1.123,1.003);
        direct+=liftSky*float3(.073,.053,.043);
        float shell=win(q.f,1976.3,2017.,3246.,3263.);
        float nearPowder=shell*ramp(26.,.96,r)*snow;
        ambient*=float3(1.+.669*nearPowder,1.+.654*nearPowder,1.+.612*nearPowder);
        direct*=float3(1.-.148*nearPowder,1.-.124*nearPowder,1.-.035*nearPowder);
    }else if(q.scene==3){
        ambient*=float3(1.19,.98,.72);
        direct*=float3(1.1,1.09,1.11);
    }
    float3 color=albedo*(ambient*ao+direct*visibility*ndl);
    color+=min(3.f,shine(n,sun,-d,rough,ks))*visibility*direct*.59;
    color+=emission*(.46+.54*visibility);
    color+=float3(.028,.044,.059)*pow(1.-saturate(-dot(n,d)),5.)*snow;
    if(q.scene==0 && m==1 && x.z>2534.9 && x.z<2792. && r<314.){
        // Wind-scoured glacial pavement. Long mineral seams and diffuse
        // wind slabs are evaluated in the same world frame in every eye.
        float2 loc=x.xz-float2(0.,2529.);
        float lead=abs(loc.x+.266*loc.y);
        float pad=win(loc.y,6.3,16.,167.,259.)*ramp(2.346,1.04,lead/(19.+.81*loc.y));
        float glaze=pad*win(q.f,2117.,2157.,3244.,3265.)*ramp(313.,201.,r);
        if(glaze>.0001){
            float travel=.91*loc.x+.408*loc.y;
            float grade=.91*loc.y-.408*loc.x;
            float4 field=a.vol.sample(tile3,float3(travel*.0037,.12,grade*.0046));
            float bias=2.42*field.g-.42*field.r+1.38*field.a;
            float4 ripple=a.vol.sample(tile3,float3(travel*.00174,.517,grade*.0126)+.013*field.gra);
            float2 toe=float2(travel*.0234,grade*.106+(.21*ripple.a+.035*bias));
            float4 frost=a.vol.sample(tile3,float3(toe,x.y*.034)+.18*field.grg);
            float vein=fb(float2(travel*.059,.267*grade)+1.97*field.ar+.316*ripple.gr);
            float funnel=noise(float2(travel*.118,grade*.776)+.616*ripple.bg+.05*field.gr);
            float dry=saturate(.203*field.a+.423*ripple.g+.235*vein+.139*frost.r);
            float blueLead=ramp(.421,.266,dry-.043*funnel)*ramp(.69,.941,ng.y);
            float shoal=ramp(.29,.515,vein+.124*(ripple.b-.4)+.061*(frost.b-.5));
            float striae=.26*field.g+.41*ripple.g+.23*frost.g+.1*funnel;
            float3 prism=safeunit(float3(.049*(ripple.r-.5)+.023*(field.g-.56),1.,.049*(frost.r-.5)));
            float3 driftN=safeunit(mix(prism,s.N,0.29)+float3(.118,0.,.064)*(striae-.52));
            float3 bounced=reflect(d,driftN);
            float lobe=pow(saturate(dot(bounced,sun)),163.);
            float whole=pow(saturate(dot(bounced,sun)),22.);
            float front=saturate(-d.y);
            float up=saturate(.54+.46*ng.y);
            float slope=saturate(dot(driftN,sun));
            float3 dark=float3(.089,.126,.158)*(.904+.389*striae);
            float3 snowTone=float3(.129,.164,.201)*(.778+.226*shoal+.211*striae);
            float ice=saturate(.296*shoal+.8*blueLead);
            float3 flat=mix(snowTone,dark,ice);
            flat*=.485+.489*up;
            flat+=float3(.58,.532,.507)*(slope+.095)*(.493+.507*visibility);
            float3 glint=float3(.925,.813,.714)*(.134*whole+.287*lobe)
                        *(.46+.31*ice+.31*striae)*(.80+.20*visibility);
            flat+=glint*0.41;
            // Aeolian snow ribbons catch on the edge of the darker ice
            // pans. Drag the pigment through the world, not over the image.
            float2 ribbon=float2(.0271*travel,.395*grade)+float2(.356,.823)*bias;
            float warp=fb(float2(.071*travel,.117*grade)+field.rg*.51);
            float band=fb(ribbon+float2(.44,.92)*warp);
            float4 crust=a.vol.sample(tile3,float3(toe*.613,.183)+.132*field.arg);
            float grain=ramp(.285,.671,.32*band+.23*frost.a+.23*vein+.22*crust.b);
            float dryIce=ramp(.279,.588,.42*ripple.g+.32*warp+.26*vein);
            float group=.37*striae+.13*crust.b+.18*band+.32*warp;
            float drift=ramp(.396,.592,group+.142*(grain-.38));
            float peel=exp2(-7.2*abs(group-.461));
            float scratch=mix(.84,1.12,grain)*(.76+.31*dryIce+.41*drift+.131*(peel-.6));
            float3 warm=whole*float3(.051,.031,.016);
            flat=flat*0.43*scratch + warm*drift*0.34;
            float distanceHaze=ramp(71.,251.,r);
            flat=mix(flat,float3(.131,.156,.172),.182*distanceHaze);
            float coat=0.77*ramp(.684,.938,ng.y)*glaze;
            color=mix(color,flat,coat);
        }
    }
    if(q.scene==0 && m==1 && q.f>=0. && q.f<1632. && x.z>48. && x.z<1430.){
        // Blue ice is visible in the crevices. Deep shaded faces carry
        // exposed seams of darker rock and wind-polished snow higher up.
        float patch=win(x.z,49.,82.,1372.,1430.)*ramp(421.,307.,abs(x.x));
        float ice=ramp(-.69,-10.8,x.y);
        float4 bands=a.vol.sample(tile3,float3(x.x*.0032,x.y*.022,x.z*.0049));
        float4 fleck=a.vol.sample(tile3,x*.0163+bands.gra*.071);
        float mineral=ramp(.37,.66,.53*bands.b+.47*fleck.r);
        float slope=ramp(.81,.37,ng.y+.28*(bands.r-.54)+.18*(fleck.r-.47));
        float crag=slope*(.61+.39*mineral)*ramp(2.5,20.,x.y);
        float3 blue=mix(float3(.092,.285,.374),float3(.407,.674,.767),mineral);
        float wideIce=patch*ramp(-4.2,-14.,x.y)*ramp(671.,1022.,x.z);
        float3 flank=mix(float3(.211,.283,.334),float3(.535,.624,.667),fleck.g);
        color*=mix(float3(1.),mix(mix(float3(1.),flank,crag),blue,ice),patch);
        color+=patch*ice*float3(.004,.028,.047)*(.37+.75*fleck.a)*(.78+.52*visibility);
        if(wideIce>.001){
            float2 slab=float2(.146*x.x-.038*x.z,.106*x.x+.427*x.z);
            float stream=fb(slab*.186+bands.rg*.881);
            float face=ramp(.224,.867,ng.y);
            float vein=ramp(.28,.62,.49*stream+.25*bands.a+.26*fleck.g);
            float3 turquoise=float3(.005,.109,.156)*(.57+.57*vein)*(.43+.65*face);
            color+=turquoise*wideIce;
            color=mix(color,float3(.314,.435,.492),.18*wideIce*face*vein);
        }
    }
    if(q.scene==0&&r<14&&q.f>3100&&q.f<3260)color+=float3(.071,.142,.186)*win(q.f,3124,3232,3235,3254)*ramp(8.,0.,r);
    return color;
}

// Requires terrainDetail and shine in m_3ground.metal. For static materials
// 5–8. Keep the photographic backdrop off these surfaces in atmosphere().
float3 impactRadiance(Surface s,float3 eye,float3 d,float3 sun,
                      Geo set,Geo actor,Assets a,constant Params& p){
    float3 P=s.p;
    float3 n=normalize(mix(s.N,s.Ng,s.mat==8?.78f:.146f+.29f*s.uv.x));
    float3 x=P-float3(-21.,371.,2316.);
    float3 rayO=P+s.Ng*max(.0014f,.000012f*s.distance);
    float r=s.distance;
    float ice=saturate(s.uv.x);
    float3 w=normalize(float3(14.,-61.,122.));
    float line=dot(x,w);
    float along=min(line,49.4535f-line);
    float depth=max(.0f,along);

    float crystal=ice;
    float incidence=saturate(-dot(n,d));
    float px=r*TWO/p.w/max(.127f,incidence);
    float4 curl=a.vol.sample(tile3,x*.0029);
    float4 vein=a.vol.sample(tile3,x*.0147+.053*curl.arb);
    float4 salt=a.vol.sample(tile3,x*.0663+.039*vein.rba);
    float veinNoise=.45*(curl.r-.5)+.42*(vein.g-.5)+.27*(salt.r-.5);
    float cut=saturate(.33+.51*s.aux+.42*veinNoise);
    float ao=.71+.46*s.aux;
    if(r<48.){
        ao*=mix(aoFactor(rayO,s.Ng,set,2.8,5),1.f,ramp(24.,48.,r));
    }
    float3 c=0.;
    if(crystal<.999){
        // Outcrops and snow gullies. Use the same measured maps as the basin.
        auto rock=terrainDetail(x,n,d,r,a,2,11.34,p.w);
        auto bulk=terrainDetail(x+float3(13,11,24),n,d,r,a,2,36.1,p.w);
        auto snow=terrainDetail(x,n,d,r,a,0,8.37,p.w);
        float3 grn=mix(rock.color,bulk.color,.38);
        float ridge=dot(grn,LUMA);
        float powder=ramp(.12,.84,n.y+.76*veinNoise+.44*(curl.b-.48)+.27*(salt.a-.45)+.14*(s.aux-.5));
        powder+=.24*(1.-powder)*ramp(.26,.72,vein.r)*(1.-saturate(-2.4*n.y));
        float3 mineral=mix(grn,float3(ridge),.61);
        float3 slate=sq(mineral)*float3(.551,.671,.764)*(.49+.86*cut);
        float3 frost=float3(.617,.735,.805)*(.53+.63*dot(snow.color,LUMA));
        float3 dark=slate+.13*float3(.146,.297,.351)*ramp(.29,.78,vein.g);
        float3 albedo=mix(dark,frost,powder);
        float3 nn=normalize(n+mix(.61*rock.normal+.31*bulk.normal,.429*snow.normal,powder));
        float mu=saturate(dot(nn,sun));
        float vis=mu>.0&&!blocked(set,rayO,sun,2700.f,max(.001f,.000008f*r))?1.:0.;
        float up=.5+.5*nn.y;
        float3 amb=mix(float3(.053,.074,.096),float3(.112,.162,.208),up);
        amb+=float3(.019,.027,.032)*cut;
        float3 direct=float3(.823,.786,.719);
        c=albedo*(amb*ao+direct*mu*vis);
        c+=min(1.f,shine(nn,sun,-d,.49,.036))*vis*direct*.69;
        c+=float3(.016,.026,.032)*pow(1.-saturate(-dot(nn,d)),5.)*powder;
    }
    if(crystal>.001){
        // A fractured, scattering volume. Firn and dark temperate ice differ
        // in absorption length. Internal flaws are sampled below the face so
        // that tiny bubbles and compression lines show parallax at grazing angles.
        float3 refr=refract(d,n,.76336);
        float3 deep=x+refr*(.28+1.07*vein.r);
        float4 body=a.vol.sample(tile3,deep*.0183+.036*vein.rgb);
        float4 frost=a.vol.sample(tile3,x*.217+.043*salt.rab);
        float4 haze=a.vol.sample(tile3,deep*float3(.073,.106,.033)+.011*body.agr);
        float band=dot(x,float3(.037,.343,.132));
        float4 shear=a.vol.sample(tile3,float3(.011*x.x,.36*band,.009*x.z)+.017*vein.grb);
        float crack=abs(.21*(haze.r-.5)+.69*(shear.a-.5)+.074*(salt.g-.5));
        float lineWidth=.003+.076*min(.14f,px);
        float cracks=ramp(1.55*lineWidth,.21*lineWidth,crack)*(.3+.7*haze.b);
        float firn=ramp(.36,.8,.35*body.b+.4*shear.g+.32*salt.g+.28*veinNoise);
        float fleck=ramp(.89,.531,frost.g)*ramp(.81,.38,frost.a);
        float shade=saturate(.06+.71*firn+.18*cracks+.29*fleck+.42*(s.aux-.5));
        auto fissure=terrainDetail(x,n,d,r,a,2,3.42,p.w);
        if(s.mat==8) shade=mix(shade,.26+.51*s.aux,.52);
        float3 nn=normalize(n+.234*fissure.normal+.083*(frost.arg-.5));
        // Fine pressure laminations embedded below a milky, broken surface.
        float4 plane=a.vol.sample(tile3,float3(.032*deep.x,.23*band,.028*deep.z)+.013*salt.gra);
        float seams=ramp(.61,.82,plane.a)*ramp(.21,.64,salt.b);
        float4 hoar=a.vol.sample(tile3,x*.514+.12*haze.brg);
        float grit=(hoar.g-.5)*ramp(.148,.012,px);
        shade=saturate(shade+.34*seams+.19*grit);
        float ndv=saturate(-dot(nn,d));
        float Fr=.022+.56*pow(1.-ndv,5.);
        float front=exp(-max(0.f,line)*.077);
        float back=exp(-max(0.f,49.4535f-line)*.06);
        float seep=.66*front+.98*back;
        float3 light=normalize((back-front)*w+float3(-.044,.46,.028));
        float up=.5+.5*nn.y;
        float open=saturate(.62-.38*nn.y+.27*dot(nn,light));
        float3 blue=float3(.006,.048,.082)*(.35+.84*open+.45*body.r);
        float3 white=float3(.151,.269,.346)*(.64+.49*up);
        float3 albedo=mix(blue,white,shade);
        float3 ambient=float3(.63,.81,.93)*(.39+.67*open);
        float transmit=.64+.73*curl.r+.83*(body.g-.5)+.123*grit;
        float3 inside=albedo*ambient*(.59+.81*seep)*transmit;
        float3 glaze=normalize(float3(-.43,.81,.47)+.36*(curl.gra-.5));
        float cap=saturate(.38+.81*dot(nn,glaze));
        inside+=float3(.038,.106,.132)*cap*cap*(.32+.61*firn)*transmit;
        inside+=float3(.005,.058,.097)*body.r*(.31+.69*open)*(.46+seep);
        inside+=float3(.026,.061,.069)*cracks*(.24+.76*shade);
        float glacial=ramp(.17,.59,vein.b+.2*(body.r-.5))*ramp(.62,.92,salt.r+.29*hoar.a);
        inside+=float3(.036,.094,.128)*glacial*(.42+.76*open);
        float3 incident=reflect(d,nn);
        float glare=pow(abs(dot(w,incident)),34.);
        float glint=pow(abs(dot(w,incident)),163.);
        float3 ref=float3(.142,.31,.428)*(.41+.69*up);
        ref+=float3(.281,.543,.681)*(1.8*glare+3.4*glint);
        float3 glossy=Fr*ref*(.35+.59*seep)*(1.-.49*shade);
        float scatter=pow(saturate(dot(incident,glaze)),7.)+.53*pow(saturate(-dot(incident,glaze)),4.);
        glossy+=float3(.033,.061,.093)*scatter*(.19+.6*shade+.55*transmit);
        float nl=saturate(dot(nn,sun));
        float vis=nl>.0&&depth<18.&&!blocked(set,rayO,sun,2400.f)&&!blocked(actor,rayO-eye,sun,24.)?1.:0.;
        float3 dir=float3(1.24,1.086,.93);
        float3 direct=dir*vis*(min(1.38f,shine(nn,sun,-d,.21+.28*shade,.028))+.89*nl*albedo);
        if(s.mat==8){
            inside+=float3(.015,.039,.052)*sq(s.aux)*(.61+.73*seep);
            glossy*=1.23;
        }
        float3 col=(inside+glossy)*ao+direct;
        c=mix(c,col,crystal);
    }
    if (crystal>0. && r>8.) {
        // Blue transmission is visible inside the ice. Viewed back against the
        // sun, the deep shaft falls into shadow beneath a layer of rock flour.
        float farSide=ramp(8.,37.,r);
        float core=ramp(.5,7.5,along);
        float dry=ramp(.32,.77,salt.r+.3*(curl.g-.38));
        float3 stone=mix(float3(.051,.061,.067),float3(.27,.316,.333),dry);
        float alpine=saturate(.41+.75*dot(n,sun))*(.56+.51*ao);
        float frost=.36+.75*alpine;
        float lum=dot(c,LUMA);
        float3 blue=lum*float3(.734,.911,.977);
        float3 edge=mix(blue,stone*frost,.32+.26*dry);
        float3 shadow=blue*(.137+.29*dry)*(.58+.47*salt.g);
        float3 muted=mix(edge,shadow,core);
        c=mix(c,muted,farSide*crystal*.94);
    }
    return c;
}

float3 windwardSnow(float3 c, Surface s,float3 ro,float3 d,float3 sun,
                    Geo set,Geo actor,Assets a,constant Params& p){
    float dist=s.distance;
    // The buttresses approaching the trough use the same snow gullies
    // as the enclosing cirque. Protect the polished valley floor.
    float2 loc=s.p.xz-float2(0.,2528.75);
    float slope=ramp(.976,.35,s.N.y);
    float rise=ramp(278.,297.,s.p.y);
    float sides=ramp(.76,1.95,abs(loc.x)/(24.+.56*max(0.f,loc.y)));
    float load=ramp(26.,62.,abs(loc.x))*ramp(342.,192.,abs(loc.y))*ramp(580.,344.,dist)
             *win(p.q.f,1987.,2046.,3246.,3266.)*mix(slope,1.,max(rise,sides));
    if(load>.0001){
        Surface face=s;
        float3 P=s.p;
        float4 mid=a.vol.sample(tile3,P*.0131);
        float3 dip=float3(.691*P.x+.567*P.z,.191*P.x-.357*P.z+P.y,.31*P.x+1.13*P.z);
        float4 ice=a.vol.sample(tile3,dip*float3(.0135,.057,.0261)+.128*mid.gra);
        float4 chip=a.vol.sample(tile3,dip*.117+.056*ice.agr);
        float strata=ramp(.31,.697,.45*mid.a+.32*ice.r+.23*chip.g);
        float slip=.46*ice.b+.28*mid.g+.26*chip.r;
        face.uv=0.;
        face.mat=5;
        face.aux=saturate(.18+strata*.38+.48*slip);
        float3 scatter=mid.rga*.294+ice.gra*.438+chip.arg*.268-.5;
        face.N=safeunit(s.N+scatter*(0.897+.064));
        float bowl=ramp(.82,.07,abs(face.N.y))*ramp(67.,103.,dist);
        float glacier=clamp(.43*strata+.61*slip+.29*(chip.a-.424),0.f,1.f);
        face.N=safeunit(face.N+float3(0.,bowl*0.41*glacier,0.));
        float3 col=impactRadiance(face,ro,d,sun,set,actor,a,p);
        float3 lit=mix(float3(.049,.088,.12),float3(.202,.263,.324),strata);
        float l=dot(col,LUMA);
        float diffuse=ramp(.025,.38,l);
        col=col*mix(1.06,0.71,diffuse)+lit*0.059*mix(.293,1.24,1.-diffuse);
        col*=.98+0.897*.43*(slip-.42);
        float3 wind=float3(.135,.175,.208)*(.566+.519*slip);
        col=mix(col,wind,(.099+.13*strata)*bowl);
        col*=1.-.27*abs(.47-glacier);
        c=mix(c,col,load*0.945);
    }
    return c;
}
// Scene 1. Link after m_3ground, before m_9main. Uses only the existing maps.
// Call for terrain and the herd (materials >=65), leaving the performer unchanged.

float prairieShade(float2 p){
    // The camera emerges from a patch of cloud shadow into dry, open savanna.
    float f=fb(p*.012);
    float b=fb(p*.0031+8.12);
    float rim=abs(p.y-548.+.17*p.x+155.*(f-.5)+50.*(b-.5));
    return 1.-.64*ramp(109.,29.,rim)-.19*ramp(.52,.865,b);
}
float3 prairieCoat(Surface s,float3 n,float3 d){
    float3 local=float3(s.uv,s.aux);
    float h=local.y;
    float flank=abs(local.x);
    float grain=noise(float2(local.z*87.,h*34.)+local.x*29.);
    float3 coat=float3(.125,.092,.064);
    if(s.mat==65){
        // Blue wildebeest, darker shoulders with a brindled flank.
        float rug=saturate(.72+.35*sin(local.z*41.+sin(h*8.)+flank*5.));
        float shadow=ramp(.06,.79,local.z)*ramp(1.32,.91,h);
        coat=mix(float3(.071,.046,.029),float3(.199,.137,.079),.62*rug+.28*grain);
        coat*=.76+.28*ramp(.7,1.4,h)-.46*shadow;
    }else if(s.mat==67){
        // A broken, narrow network of pale lines between irregular giraffe patches.
        float2 pos=float2(local.z+.71*flank,local.y)*4.62+fb(local.zy*9.)*.22;
        float2 j=floor(pos);
        float a=9.,b=9.;
        for(int i=-1;i<2;i++)for(int k=-1;k<2;k++){
            float2 q=j+float2(i,k);
            float2 delta=q+.11+.78*float2(hash(q),hash(q+25.61))-pos;
            float e=dot(delta,delta);b=min(b,max(a,e));a=min(a,e);
        }
        float fill=ramp(.014,.091,sqrt(b)-sqrt(a))*ramp(.31,.96,h);
        coat=mix(float3(.613,.414,.219),float3(.224,.089,.027),fill);
    }else if(s.mat==68){
        float z=local.z;
        float phase=(z+.21*sin(h*4.+z*1.72)+.64*sq(h-1.13)*ramp(.13,-.66,z))*46.;
        // Rump bands sweep diagonally toward the tail instead of concentric rings.
        float bend=ramp(-.14,-.71,z);
        phase=mix(phase,39.*(.39*z-.68*h+flank*.38)+3.8*sin(4.14*h),bend);
        phase+=1.17*sin(z*15.+h*5.7)+flank*5.;
        phase=mix(phase,h*53.+flank*3.4+z*6.,ramp(.861,.662,h));
        float white=ramp(-.28,.28,sin(phase)+.24*cos(phase*.47));
        white=mix(white,.47,ramp(44.,132.,s.distance));
        coat=mix(float3(.029,.023,.018),float3(.522,.464,.388),white);
    }else if(s.mat==66)coat=float3(.031,.020,.013);
    else if(s.mat==69)coat=float3(.105,.07,.051);
    else if(s.mat==70)coat=float3(.011,.008,.006);
    else if(s.mat==71)coat=float3(.294,.214,.139);
    coat*=.89+.18*grain;
    return coat;
}

float3 prairieLight(Surface s,float3 eye,float3 d,float3 sun,Geo set,Geo actor,Assets a,constant Params& p,bool live){
    float r=s.distance;
    float3 x=s.p+(live?eye:float3(0.));
    float3 n=s.N;
    int m=s.mat;
    float3 org=x+s.Ng*max(.0011f,.000009f*r);
    // Keep the distant mountain treatment separate from the close grass.
    if(m==20 && s.aux>.995){
        float3 far=land(s,eye,d,sun,set,actor,a,p);
        if(x.y>408.){
            float folds=fb(x.xz*.00681+float2(.00472,.0138)*x.y);
            float channel=fb(x.xz*.0341+float2(.00031,.0022)*x.y);
            float cap=ramp(640.,1080.,x.y+(folds-.5)*497.+(channel-.5)*273.);
            float slope=ramp(.41,.89,n.y+(folds-.48)*.34);
            float mantle=saturate(cap*(.146+1.23*slope+.25*(channel-.47)));
            float3 blueIce=float3(.273,.372,.408)*(.58+.5*channel);
            float3 ridge=float3(.928,.893,.771)*(.76+.38*folds);
            float sunward=saturate(dot(sun,n)+.13);
            float3 rock=far*float3(.686,.747,.779);
            return mix(mix(far,rock,ramp(408.,742.,x.y)),blueIce+ridge*sunward,mantle);
        }
        return far;
    }
    float shade=prairieShade(x.xz);
    float3 base=.2;
    float3 sheen=0;
    float rough=.72, f0=.016, occlusion=1.;
    float back=saturate(dot(d,sun));
    if(m==20){
        float2 xz=x.xz;
        float f=fb(xz*.041+.52);
        float maturity=fb(xz*.263+f*.35);
        float2 uv=xz*.31+float2(f,maturity)*.054;
        float grazing=max(.24f,abs(dot(n,d)));
        float lod=max(0.f,log2(13007.*r*.31/(p.w*grazing))-.46);
        // Parallax within the mat of dried blades, independent of the mesh tussocks.
        float blade=.52;
        if(r<69.){
            float2 stepUV=d.xz*(.224*.31/grazing)+float2(-.018,.014);
            float2 sampleUV=uv;
            float remaining=1.;
            for(int k=0;k<6;k++){
                float h=.935-.163*float(k);
                float2 p1=uv-stepUV*h;
                float2 fibre=a.maps.sample(tiled,p1,8,level(lod+.23)).rg;
                float wt=remaining*ramp(h-.076,h+.126,.46+1.13*(fibre.g-.59)+.37*(fibre.r-.67));
                sampleUV+=wt*(p1-uv);
                blade+=wt*(h-.52);
                remaining-=wt;
            }
            uv=mix(uv,sampleUV,ramp(69.,29.,r));
        }
        float3 straw=a.maps.sample(tiled,uv,8,level(lod)).rgb;
        float2 height=a.maps.sample(tiled,uv,9,level(lod)).xy*2.-1.;
        float2 b=float2(.62*xz.x+.786*xz.y,.62*xz.y-.786*xz.x);
        float3 other=a.maps.sample(tiled,b*.078,8,level(max(.0f,lod-2.01f))).rgb;
        float strip=fb(b*float2(.52,.152)+.49*f);
        float var=dot(straw,LUMA)-.593;
        float mid=dot(other,LUMA)-.593;
        float chopped=.157+1.37*var+.71*mid+.32*maturity+.51*strip-.31*(.53-blade);
        float green=win(xz.y+f*94.,405.,581.,664.,843.);
        green=saturate(green*(.25+.64*ramp(.31,.68,maturity))+.3*ramp(.62,.89,f));
        float3 dry=mix(float3(.158,.098,.047),float3(.506,.371,.194),ramp(.04,.935,chopped));
        float3 greenish=mix(float3(.096,.091,.025),float3(.237,.243,.074),ramp(.22,.78,chopped));
        base=mix(dry,greenish,green)*(.634+.29*f+.153*strip+.27*mid+.087*blade);
        n=normalize(n+.59*float3(height.x,0.,-height.y));
        float3 grassLight=base*(.021+.036*pow(back,4.));
        sheen=grassLight;
        if (s.aux>.014){
            float3 far=land(s,eye,d,sun,set,actor,a,p);
            // The old distant terrain can be updated independently.
            if (s.aux>.58)return far;
            float t=ramp(.014,.58,s.aux);
            float3 low=base*(float3(.17,.235,.29)+float3(1.38,1.18,.953)*shade*saturate(dot(n,sun)));
            return mix(low,far,t);
        }
        occlusion=.86+.24*saturate(chopped);
    }else if(m==21){
        // Two-sided leaflet transmission and a warm sky edge.
        float weather=noise(x.xz*.83+x.y*.43);
        float grain=noise(x.xz*31.+x.y*13.);
        float tone=saturate(.74*s.aux+.29*weather+.12*grain);
        base=mix(float3(.021,.021,.007),float3(.157,.161,.044),tone);
        n=normalize(.68*n+.36*UP);
        sheen=base*(.027+.57*pow(back,4.)+.13*weather);
        rough=.64;
        f0=.008;
    }else if(m==22){
        float bark=fb(float2(x.x+x.z*.67,x.y*.12)*15.8);
        float grain=noise(float2(x.z-x.x*.23,x.y*.11)*73.);
        base=mix(float3(.041,.024,.011),float3(.207,.154,.096),.63*bark+.32*grain);
        n=normalize(n+float3(bark-.5,0.,grain-.5)*.41);
    }else if(m==23){
        float tip=s.uv.x;
        float green=win(x.z,389.,531.,654.,781.);
        base=mix(float3(.395,.243,.094),float3(.625,.458,.246),s.aux);
        base=mix(base,float3(.202,.209,.061),green*.64);
        base*=.67+.41*tip+.093*s.uv.y;
        n=normalize(n*.33+UP);
        sheen=base*(.048+.14*pow(back,6.));
    }else{
        base=prairieCoat(s,n,d);
        float edge=pow(1.-saturate(-dot(d,n)),3.);
        sheen=(float3(.048,.033,.019)+.23*base)*edge*(.21+pow(back,5.));
        f0=.009;rough=.63;
        if(m==70){f0=.069;rough=.29;}
        if(r<54.)occlusion*=aoFactor(s.p+s.Ng*.001,s.Ng,actor,.41,3);
    }
    float nl=saturate(dot(n,sun));
    if(m==21)nl=max(nl,.38*abs(dot(n,sun)));
    if(m==23)nl=mix(.54f,nl,.59f);
    float visibility=1.;
    if(nl>0){
        Hit block=intersectScene(set,org,sun,max(.001f,.000007f*r),3900.f);
        if(block.distance<3900.f){
            int occMat=int(set.v[set.idx[3*block.id]].mat+.5);
            visibility=occMat==23?.39:occMat==21?.17:0.;
        }
        if(r<144.&&blocked(actor,org-eye,sun,45.,.0012f))visibility=.025;
    }
    float up=saturate(n.y*.5+.5);
    float3 sky=mix(float3(.135,.094,.054),float3(.144,.187,.242),up);
    float3 light=float3(1.46,1.219,.967);
    float3 ambient=sky*occlusion*(.69+.31*shade);
    float3 direct=light*visibility*shade;
    return base*(ambient+direct*nl)+sheen*(.36+.64*shade)
           +direct*.41*min(.61f,shine(n,sun,-d,rough,f0));
}

// Hoof-level dust follows the two separating flanks and is clipped by the first
// ray hit. One short integration through each visible plume, in world space.
float3 prairieDust(float3 c,float dist,float3 eye,float3 d,float3 sun,Assets a,Frame q){
    if(dist<1.8f||q.f<3666.f||abs(d.y)>.86f)return c;
    float amount=0.;
    for(int zone=0;zone<3;zone++){
        float age=(q.f-(zone==0?3691.f:zone==1?3741.f:3755.f))*1001.f/24000.f;
        if(age<-.83f||age>2.31f)continue;
        float strength=win(age,-.83,-.12,.97,2.31);
        float z0=zone==0?944.f:zone==1?1170.f:1226.f;
        float2 center=float2(19.*sin(z0*.0057)+.032*z0,z0);
        float projected=dot(center-eye.xz,d.xz)/max(.05f,dot(d.xz,d.xz));
        float start=max(.23f,projected-28.f),stop=min(dist,projected+28.f);
        if(start>=stop)continue;
        float step=(stop-start)/7.f;
        for(int k=0;k<7;k++){
            float3 pos=eye+d*(start+(.5f+float(k))*step);
            float2 gap=pos.xz-center;
            float drift=gap.x-.043*gap.y-1.6*age;
            float u=abs(drift)-12.-3.6*age;
            float dz=gap.y-(drift>0.?6.:-4.);
            float coverage=ramp(1.57,.06,sq(u/12.)+sq(dz/(zone==0?25.:13.)));
            if(coverage<.01)continue;
            float x=pos.x,z=pos.z;
            float y=1.3*sin(.018*z+.014*x)+2.8*sin(.011*z-.023*x)+
                    .5*cos(.036*z+.037*x)+.3*sin(.053*z-.007*x);
            float height=pos.y-y;
            float4 detail=a.vol.sample(tile3,(pos-float3(1.66,.93,.89)*age)*.035);
            float puff=saturate(.068+.65*detail.g+.47*detail.r-.23*detail.a);
            float top=1.78+1.05*age+1.61*(detail.r-.5)+.7*(detail.a-.5);
            float envelope=ramp(top,.13,height)*ramp(-.12,.31,height);
            amount+=step*.108*puff*envelope*coverage*strength;
        }
    }
    float back=pow(saturate(dot(d,sun)),3.);
    float3 dust=mix(float3(.357,.232,.122),float3(.766,.539,.299),.14+.81*back);
    return mix(c,dust,1.-exp(-amount));
}
// Insert immediately before land() and call when p.q.scene == 3.
// Uses the existing rock_face_03 and rocky_terrain color/normal pairs, with
// wavelength-aware sampling. All coordinates are stationary in world space.
float3 ravineRadiance(Surface s,float3 eye,float3 d,float3 sun,Geo set,Geo actor,Assets a,constant Params& p){
    float3 x=s.p;
    float r=s.distance;
    float3 n=normalize(mix(s.N,s.Ng,.235f));
    float3 org=x+s.Ng*max(.0022f,r*.000012f);
    float ground=s.mat==30?saturate(s.aux):0.f;
    float block=s.mat==32?1.f:0.f;
    float pixel=TWO*r/(p.w*max(.24f,abs(dot(n,d))));
    float fine=1.-ramp(.095,.47,pixel);
    float mid=1.-ramp(.56,2.21,pixel);
    float broad=fb(float2(x.x*.0154+x.z*.0087,x.z*.0131+x.y*.0159));
    float broken=fb(float2(x.x*.117+x.z*.045+x.y*.047,x.z*.126-x.x*.069-x.y*.105));
    float bed=x.y+.013*x.x-.018*x.z+2.24*sin(.014*x.x+.006*x.z)+.47*sin(.036*x.z+.019*x.x);
    float warp=(broken-.49)*1.07+(broad-.48)*3.457;
    float hardness=noise(float2(.34*bed+.32*warp,broad*3.43));
    float feather=noise(float2(1.56*bed+warp,x.z*.13+x.x*.061));
    float joint=x.z*.104+x.x*.063-x.y*.0053+broken*.157+.14*sin(.058*x.z+.13*x.x);
    float fault=noise(float2(joint*1.418+.16*warp,x.y*.039+.052*x.x+broken*.24));
    float rift=ramp(.128,.022,abs(fault-.48))*(.27+.73*broken)*mid;
    float seam=ramp(.18,.031,hardness)*mid+.41*ramp(.166,.039,feather)*fine;
    float patina=noise(float2(joint*.84+x.y*.0049,x.y*.051+broken*.54));
    float cavity=clamp(s.uv.x,-.28f,.87f);
    float3 bent=x+float3(.24*warp,.31*warp,.21*warp);
    TexturePair rough=terrainDetail(bent,n,d,r,a,2,7.61,p.w);
    float3 sheer=x+float3(2.78*warp,.71*warp,.99*warp);
    float turn=.461;
    TexturePair chunks=terrainDetail(ry(sheer,turn)+float3(57.,12.,-21.),ry(n,turn),ry(d,turn),r,a,4,25.7,p.w);
    chunks.normal=ry(chunks.normal,-turn);
    float rockLum=dot(rough.color,LUMA);
    float shelfLum=dot(chunks.color,LUMA);
    // Dry cement, worn faces and desert varnish have different roughness.
    float cap=ramp(.46,.89,n.y+.31*(broken-.5));
    float sand=ramp(.33,.97,ground+.63*cap+.46*(broken-.53)-.43*block);
    float3 base=mix(float3(.068,.060,.053),float3(.224,.166,.126),saturate(.32*patina+1.24*broad-.31));
    base=mix(base,float3(.321,.264,.199),sand*.79);
    float3 varnish=mix(float3(.78,.79,.81),float3(1.15,1.07,.97),hardness);
    float grains=clamp(1.+3.72*(rockLum-.427)+(1.87-.72*sand)*(shelfLum-.33),.21,1.89);
    float value=clamp(1.+1.42*(broken-.495)+.54*(patina-.47)+.16*(feather-.5)*fine,.34,1.67);
    base*=grains*value*mix(varnish,float3(1.),sand);
    base*=1.-(.49*seam+.54*rift)*(1.-.86*sand);
    if(s.mat==32)base*=.69+.45*s.aux;
    if(s.mat==33)base=float3(.109,.108,.062)*(.26+1.14*s.aux)*grains;
    float3 detail=(rough.normal*(.89-.32*sand)*fine+chunks.normal*(1.14-.41*sand)*mid);
    detail-=dot(n,detail)*n;
    n=normalize(n+detail+float3(.18,.64,.24)*(feather-.5)*fine*(1.-sand));
    float occ=max(.21f,1.-.68*cavity);
    if(r<114.){
        float reach=s.mat==33?1.18f:s.mat==32?4.8f:11.2f;
        occ*=mix(aoFactor(org,s.Ng,set,reach,3),1.f,ramp(58.,114.,r));
    }
    float ndl=saturate(dot(n,sun));
    float vis=ndl>.0&&!blocked(set,org,sun,2330.,max(.001f,r*.000008f))?1.f:0.f;
    if(vis>0.&&r<26.&&blocked(actor,org-eye,sun,32.))vis=0.;
    float up=saturate(.51+.47*n.y);
    float3 bounced=mix(float3(.071,.067,.057),float3(.201,.22,.218),up);
    float relief=win(p.q.f,4099.,4112.,4138.,4152.)+.83*win(p.q.f,4498.,4512.,4526.,4536.);
    float veil=win(p.q.f,4530.,4546.,4566.,4572.);
    float3 diffuse=base*(bounced+float3(.103,.087,.065)*relief+float3(.156,.139,.107)*veil)*occ;
    diffuse+=float3(.0044,.0031,.0025)*relief*(.52+.48*grains)*(.67+.33*up);
    diffuse+=veil*float3(.011,.012,.009)*(.62+.38*grains);
    float3 direct=float3(1.68,1.51,1.34);
    float roughness=.61+.16*broken+.084*sand;
    float glint=min(.14f,shine(n,sun,-d,roughness,.025f));
    float3 lit=base*ndl+.46*glint;
    return diffuse+lit*direct*vis*mix(.63,1.f,occ);
}
// Scene 2. Link after m_3ground. For sc==2 && !live use coastRadiance(...).
// Vegetation, fractured chalk and wave-scoured ledges share the existing maps.
float3 coastRadiance(Surface s,float3 eye,float3 d,float3 sun,Geo set,Geo actor,Assets a,constant Params& p){
    float3 x=s.p, org=x+s.Ng*max(.0018f,s.distance*.000008f);
    float r=s.distance;
    int m=s.mat;
    float3 n=s.N, base=0., sheen=0.;
    float occlusion=1.,roughness=.79f,reflectivity=.014f;
    float wet=0.;
    float back=saturate(dot(d,sun));
    float wobble=noise(x.xz*.021);
    float shade=.85+.15*ramp(.23,.72,noise(x.xz*.0063));
    float grazing=max(.20f,abs(dot(n,d)));
    float pixel=r*TWO/(p.w*grazing);
    float fine=1.-ramp(.043,.32,pixel);
    if(m==21){
        // Bright tips with translucent rims, muted olive interiors.
        float tip=s.uv.x;
        float seed=noise(x.xz*5.1+x.y*1.35);
        float f=saturate(.45*s.aux+.54*tip+.28*seed-.132);
        base=mix(float3(.016,.023,.009),float3(.088,.126,.029),f);
        float gorse=ramp(.72,.95,seed)*ramp(.7,1.0,tip)*ramp(.61,.89,s.aux);
        base=mix(base,float3(.27,.154,.036),gorse*.76f);
        n=normalize(.34*n+.66*UP);
        sheen=base*(.27*pow(back,4.)+.05)*tip;
        occlusion=.52+.55*tip;
        reflectivity=.003;
    }else if(m==23){
        float t=s.uv.x;
        base=mix(float3(.032,.057,.018),float3(.087,.117,.041),s.aux);
        base*=.79+.31*t;
        n=normalize(n*.12+UP);
        sheen=base*(.06+.15*pow(back,3.))*t;
        reflectivity=.001;
    }else{
        float2 q=x.xz;
        float2 axis=float2(.735*q.x+.678*q.y,-.678*q.x+.735*q.y);
        float frail=fb(axis*float2(.071,.162)+wobble*.45);
        float broad=fb(q*.022+frail*.22);
        float cliff=m==25?1.f:s.uv.x;
        float exposed=m==25?1.f:saturate(s.aux);
        float stone=ramp(.265,.824,exposed+.48*(frail-.49)+.284*(broad-.49));
        stone=max(stone,cliff);
        // Two chalk outcrops in the downland pass between the forearms.
        if(x.z<239.&&x.z>67.&&m==24){
            float sag=8.2*(broad-.48)+5.4*(frail-.52);
            float sx=x.x-19.8+sag*.83;
            float cut=abs(x.z-187.4-.37*sx+sag);
            float bed=ramp(8.7,1.53,cut)*ramp(16.,4.,abs(sx));
            float cut2=abs(x.z-110.8+.71*sx+.92*sag);
            bed=max(bed,.78*ramp(6.4,.42,cut2)*ramp(14.,6.,abs(sx+12.)));
            stone=max(stone,.926*bed);
        }
        float3 grass=0.,grassN=n;
        if(stone<.999){
            // Bent growth and hand-width blades remain stable at every scale.
            float2 uv=q*.246+float2(broad,frail)*.046;
            float lod=max(.0f,log2(2048.f*pixel*.246f)-.44);
            float3 straw=a.maps.sample(tiled,uv,8,level(lod)).rgb;
            float2 blade=a.maps.sample(tiled,uv,9,level(lod)).xy*2.-1.;
            float3 wide=a.maps.sample(tiled,axis*.064+float2(frail,broad)*.131,8,level(max(.0f,lod-1.96))).rgb;
            float ripples=fb(axis*float2(.39,.14)+broad*.37);
            float fibre=1.63*(dot(straw,LUMA)-.594)+.96*(dot(wide,LUMA)-.594)+.32*(ripples-.503);
            float grassTone=saturate(.44+fibre+1.28*(broad-.51)+1.29*(frail-.5));
            float3 green=mix(float3(.017,.032,.014),float3(.091,.131,.037),grassTone);
            float fallow=ramp(.47,.82,wobble+.29*(broad-.51))*.53;
            float3 wheaten=mix(float3(.055,.048,.018),float3(.16,.141,.058),grassTone);
            grass=mix(green,wheaten,fallow);
            float patch=noise(axis*float2(.026,.017)+frail*.69);
            float bare=.7*ramp(.68,.88,patch+.44*(frail-.48));
            // A seam of bare limestone crosses the shadow at F3819.
            float bed=abs(x.z-134.7-.27*x.x+6.*(broad-.49));
            bare=max(bare,ramp(7.,2.,bed)*ramp(57.,27.,abs(x.x+9.))*.82);
            grass=mix(grass,float3(.243,.191,.133)*(.69+.48*frail+.52*fibre),bare);
            grassN=normalize(n+float3(blade.x,.0,-blade.y)*.42);
            sheen=grass*(.052+.086*pow(back,4.));
            occlusion=.78+.24*grassTone;
            reflectivity=.006;
        }
        if(stone>.001){
            float3 rockN=normalize(mix(n,s.Ng,.23));
            float3 bent=x+float3(.31,.34,.23)*(frail-.49)+float3(1.71,.89,1.04)*(broad-.49);
            TexturePair texture=terrainDetail(bent,rockN,d,r,a,2,6.57,p.w);
            TexturePair chunk=terrainDetail(bent+float3(2.,18.5,-32.),rockN,d,r,a,4,27.93,p.w);
            float layer=x.y+.028*x.x-.012*x.z+1.4*sin(.022*x.x)+.57*(frail-.48);
            float marl=noise(float2(layer*.46,1.3*broad+x.x*.022));
            float flint=noise(float2(layer*1.67,.093*x.x+.23*frail));
            float seep=fb(float2(.097*x.x+.071*x.z-.005*layer,layer*.014)+.27*broad);
            float wear=fb(float2(.27*x.x+.137*x.z,.29*layer)+.53*frail);
            float grain=dot(texture.color,LUMA)-.427;
            float pattern=dot(chunk.color,LUMA)-.33;
            float breakage=saturate(1.03*seep+.32*(marl-.5)+.19*(flint-.5)*fine+.32*pattern);
            float weather=ramp(.57,.84,breakage+.34*(wear-.48));
            float3 chalk=mix(float3(.664,.601,.517),float3(.237,.212,.169),weather);
            chalk*=clamp(.876+2.53*grain+1.78*pattern+.91*(wear-.49)+.32*(flint-.48)*fine,.194,1.28);
            float joints=ramp(.28,.061,marl+.19*(flint-.48));
            float runnel=ramp(.57,.786,seep+.43*(broad-.55)-.39*grain);
            chalk*=1.-.48*joints;
            float3 moss=mix(float3(.024,.034,.012),float3(.093,.096,.056),wear);
            moss*=clamp(.87+1.83*grain+1.84*pattern+.67*(flint-.48),.32,1.26);
            float path=ramp(.04,.68,stone)*ramp(.96,.62,stone);
            float drip=ramp(.27,.66,wear+.4*pattern+.19*grain);
            chalk=mix(chalk,moss,saturate((.47+.48*drip)*runnel*cliff+.29*path));
            float undercut=fb(float2(.019*x.x,.127*layer)+.139*float2(wear,seep));
            float trace=ramp(.575,.763,undercut+.156*(wear-.46)+.117*pattern)*cliff;
            chalk*=1.-.31*trace;
            chalk=mix(chalk,moss,saturate(trace*.75*(ramp(.153,.468,rockN.y)+.26)));
            if(m==25)chalk*=.48+.51*s.aux;
            if(cliff<.999){
                // Widen and branch the dark seams between exposed chalk slabs.
                // At the brink their shadows merge with soil and scrub.
                float2 fracture=axis*float2(.17,.044)+.71*float2(frail,broad);
                float fault=fb(fracture-.59*wear);
                float crack=fb(axis.yx*float2(.237,.047)+float2(wear,fault)*.68);
                float rift=ramp(.112,.019,abs(fault-.393+.117*pattern+.046*grain));
                float bed=ramp(.68,.86,max(crack,wear)+.09*frail-.29*grain+.38*s.uv.y);
                float soil=saturate(.84*rift+.71*bed+.21*(1.-runnel)*rift);
                float3 deposit=mix(float3(.029,.023,.015),moss*.68f,ramp(.23,.66,broad));
                chalk=mix(chalk,deposit,(1.-cliff)*soil);
                chalk*=1.-.16*(1.-cliff);
            }
            wet=ramp(5.7,.51,x.y+1.43*(frail-.5)+.44*(seep-.5));
            chalk=mix(chalk,float3(.029,.038,.032)*(.84+.57*wear+pattern),wet*.94);
            float3 detail=texture.normal*.86+chunk.normal*.91;
            rockN=normalize(rockN+detail-dot(detail,rockN)*rockN);
            base=mix(grass,chalk,stone);
            n=normalize(mix(grassN,rockN,stone));
            occlusion*=1.-.39*clamp(s.uv.y,-.2f,.83f);
            if(r<65.)occlusion*=mix(aoFactor(org,s.Ng,set,4.23,3),1.f,ramp(31.,65.,r));
            roughness=mix(.73f,.29f,wet);
            reflectivity=.021+.024*wet;
        }else{base=grass;n=grassN;}
    }
    float nl=saturate(dot(n,sun));
    float visibility=1.;
    if(nl>0){
        Hit block=intersectScene(set,org,sun,max(.0011f,r*.000008f),1230.f);
        if(block.distance<1230.f){
            int k=int(set.v[set.idx[3*block.id]].mat+.5);
            visibility=k==23?.836f:k==21?.259f:0.f;
        }
        // The actual moving costume casts the silhouette on the downs. Rays
        // remain in actor-local space, independent of the viewer's orientation.
        if(r<88.&&dot(-d,sun)>.865&&blocked(actor,org-eye,sun,96.,.0012))visibility=0.;
    }
    float up=saturate(.5+.48*n.y);
    float3 sky=mix(float3(.046,.065,.076),float3(.143,.178,.207),up);
    float3 light=float3(1.65,1.47,1.27)*shade*visibility;
    float3 c=base*(sky*occlusion+light*nl)+sheen*(.16+.84*visibility);
    c+=light*.58*min(.648f,shine(n,sun,-d,roughness,reflectivity));
    if(wet>.0)c+=float3(.032,.072,.084)*wet*pow(1.-saturate(-dot(d,n)),3.);
    return c;
}
// Rest coordinates are in millimetres, with +y through the back of the hand.
// The skin stays attached to the mesh when the wrist rotates or a joint curls.
float skinBand(float x,float w){return exp2(-1.17*x*x/(w*w));}
float skinCrease(float d,float w){
    // One soft ridge next to the principal fold, then two fading skin lines.
    return .95*skinBand(d,w)-.23*skinBand(d+w*1.66,w*1.28)
           +.26*skinBand(d-1.91,w*.71)+.14*skinBand(d+2.53,w*.68);
}
struct SkinLobes {
    float3 diffuse,bump;
    float rough,spec,nail,fuzz;
};
float4 skinControls(Surface s,Frame q){
#ifdef HAND_ATTRIBUTES
    // nail coverage, local curl, local pad pressure, warmth (0.5 neutral)
    return saturate(s.hand);
#else
    // The legacy rig has no nail map. Rebuild the bed in rest space.
    return float4(0.,saturate(q.fist),0.,.5);
#endif
}
float skinField(float3 at){
    // Three projections prevent radial streaks on the sides of the fingers.
    float a=noise(at.xy+at.z*float2(.77,-.42));
    float b=noise(at.yz+at.x*float2(.52,.88)+float2(39.,-14.));
    float c=noise(at.zx+at.y*float2(-.49,.65)+float2(-22.,8.));
    return (a+b+c-1.5)*.568;
}
// A few curved, subpixel hairs on the back of the hand. Integrate their
// width over the footprint so a distant highlight does not pop on or off.
float skinHair(float2 q,float mmpp){
    float2 tile=q/float2(3.3,4.35);
    float2 id=floor(tile);
    float2 p=(fract(tile)-.5)*float2(3.3,4.35);
    float r=hash(id+float2(31.,13.));
    float u=hash(id+float2(-17.,27.));
    float v=hash(id+float2(11.,-19.));
    float h=.48+.89*r;
    p.y+=.86*(v-.5);
    float dx=p.x+1.32*(u-.5)+.31*p.y*(v-.43)+.171*(u-.28)*p.y*p.y;
    float w=max(.096,mmpp*.69);
    float strand=skinBand(dx,w)*ramp(h+.32,h-.39,abs(p.y));
    float root=skinBand(dx,1.25*w)*skinBand(p.y+h,max(w,.27));
    return (.89*strand+.47*root)*(.11/w)*ramp(.29,.79,r)
           *ramp(1.46,1.15,abs(p.x))*ramp(1.21,.59,mmpp);
}
SkinLobes skinMaterial(float3 u,float mmpp,float4 hand){
    float x=u.x,y=u.y,z=u.z;
    float curl=hand.y,load=hand.z,warm=hand.w-.5;
    float micro=ramp(.51,.159,mmpp),fine=ramp(1.23,.31,mmpp);
    float folds=ramp(1.74,.37,mmpp);
    float3 uvw=u+float3(21.3,71.6,-6.2);
    float region=skinField(uvw*.047),tone=skinField(uvw*.133);
    float pore=micro*skinField(uvw*2.41);
    float fleck=fine*skinField(uvw*.715);
    float phase=.93*tone+.318*fleck+.26*sin(.43*x+.31*z+.09*y);
    float palm=ramp(-4.2,-14.4,y)*ramp(98.,74.,z);
    float crease=0.,vessel=0.,pressure=0.,blood=0.,redden=0.,pad=0.,relief=0.;
    float nx=12.,nz=-20.,mask=0.;
    float back=ramp(-2.5,10.2,y);
    back=max(back,ramp(-31.,-57.,x)*ramp(-15.,-.5,y)*.76);
    float follicle=back*ramp(-19.,4.,z)*ramp(132.,85.,z);
    if(z<98.){
        // Same primary folds as the displacement field in hand06/detail.py.
        float life=skinCrease(x+3.+.013*sq(z-29.)+.65*phase,.65)*ramp(5.,18.,z)*ramp(73.,56.,z);
        float upper=skinCrease(z-67.+.18*x+.004*x*x+.67*phase,.58)*ramp(-44.,-26.,x);
        float middle=skinCrease(z-54.6+.32*x-.0013*x*x+.64*phase,.68)*ramp(-25.,-12.,x)*ramp(34.,18.,x);
        float wrist=skinCrease(z-5.6-.08*x+phase,.59)+.57*skinCrease(z-1.05-.04*x+phase,.48);
        float ridge=skinCrease(x-2.+.32*z+2.19*sin(.124*z)+.51*phase,.39)*ramp(6.,21.,z)*ramp(64.,37.,z);
        crease+=palm*(1.06*life+.91*upper+.91*middle+.58*wrist+.39*ridge)*(.83+.44*curl);
        crease+=.55*skinCrease(z-21.6+.62*x+phase,.49)*ramp(8.,-22.,x)*ramp(-2.,-17.,y);
        // Creases radiate around the thenar eminence and fade towards
        // the hypothenar pad. Keep their smaller branches out of the nails.
        float axisFold=z-54.6+.32*x-.0013*x*x;
        float branchA=skinCrease(axisFold-2.8-.25*x+.31*phase,.38)*ramp(-25.,-12.,x)*ramp(16.,4.,x);
        float branchB=skinCrease(z-37.4-.71*x+.83*sin(.33*x)+phase,.31)*ramp(-8.,9.,x)*ramp(37.,23.,x);
        crease+=palm*(.25*branchA+.33*branchB);
        float thenar=skinBand(x+27.-.189*(z-24.),13.65)*skinBand(z-32.,25.);
        float heel=skinBand(x-27.-.037*z,12.1)*skinBand(z-37.,25.3);
        float heads=skinBand(z-70.+.004*x*x,12.)*ramp(47.,29.,abs(x));
        redden+=palm*(.16+.58*thenar+.51*heel+.51*heads)*ramp(-4.,16.,z);
        relief+=palm*(.45*thenar+.21*heel+.31*heads)*ramp(-1.,13.,z);
        float hollow=skinBand(x-3.,13.4)*skinBand(z-47.,25.1);
        relief+=palm*(.17*thenar+.12*heel-.34*hollow);
        float u=x-.15*z+.29*phase;
        float v0=u+11.8-2.*sin(.087*z);
        float v1=u+.3-2.*sin(.087*z+1.);
        float v2=u-11.2-2.*sin(.087*z+2.);
        vessel=skinBand(v0,2.1)+.81*skinBand(v1,2.18)+.63*skinBand(v2,2.11);
        vessel*=ramp(3.4,16.2,y)*skinBand(z-23.,24.)*(.37+.21*curl);
        float channelAxis=-9.2+.186*z+2.35*sin(.096*z+.29)+.75*sin(.25*z+.17);
        float network=skinBand(x-channelAxis,2.47)*skinBand(z-39.,29.5);
        network+=.93*skinBand(x-channelAxis+.84*(z-37.)-1.27*sin(.18*(z-37.)),2.25)*skinBand(z-53.,18.)*ramp(31.,43.,z);
        network+=.67*skinBand(x-11.6-.163*z+2.28*sin(.113*z+.29),2.61)*skinBand(z-37.,26.);
        vessel+=network*ramp(1.8,11.6,y)*(.54+.16*curl);
        // Match the longitudinal glow of the sculpted extensor tendons.
        float4 xx=float4(-34.,-10.55,12.2,33.32);
        float4 zz=float4(82.7,86.2,82.2,73.8);
        float4 t=saturate((z-5.)/(zz+5.));t=t*t*(3.-2.*t);
        float4 axis=xx*(.655+.345*t)+1.8*(1.-t);
        float4 dx=x-axis+.71*sin(.13*z+float4(0,1,2,3))+.18*phase;
        float4 dy=z-zz+29.;
        float4 e=exp2(-.86*(dx*dx/11.+dy*dy/625.));
        relief+=dot(e,float4(.97,1.,.83,.67))*back*(.29+.23*curl);
        float thumbBase=z-52.-.43*(x+54.)-.009*sq(x+54.)+phase;
        float saddle=ramp(-28.,-51.,x)*ramp(-72.,-61.,x)*ramp(8.,-3.,y);
        crease+=saddle*(.44+.37*curl)*(skinCrease(thumbBase,.56)+.41*skinCrease(thumbBase-3.4+.125*(x+54.),.47));
        redden+=saddle*(.25+.31*curl)*skinBand(thumbBase,12.);
    }
    if(z>48.&&x> -48.2){
        int j=x< -22.45?0:x<.54?1:x<23.36?2:3;
#ifdef HAND_ATTRIBUTES
        // Rest-space locations agree with the 06 rig's metacarpal centres
        // and proximal, middle and distal phalanx lengths.
        float cx=float4(-34.,-10.55,12.2,33.32)[j];
        float cy=float4(3.8,5.55,3.,-1.9)[j];
        float k=float4(82.7,86.2,82.2,73.8)[j];
        float b=k+float4(42.1,45.4,43.8,36.8)[j];
        float h=b+float4(25.7,29.4,26.1,19.4)[j];
        float tip=h+float4(22.8,23.4,22.4,19.65)[j];
#else
        float cx=float4(-34.1,-10.8,12.65,33.4)[j];
        float cy=float4(4.1,6.3,4.2,-.7)[j];
        float k=float4(81.,85.,81.,72.)[j];
        float b=k+float4(42.,45.,43.,35.4)[j];
        float h=b+float4(25.,28.,26.,21.)[j];
        float tip=h+float4(21.,22.,21.,18.4)[j];
#endif
        float rad=float4(12.1,12.65,11.95,10.7)[j];
        float v=x-cx,dd=abs(v);
        float dorsal=ramp(-5.,7.,y-cy);
        float across=ramp(rad*1.08,rad*.49,dd);
        float metacarpal=skinBand(z-k,10.4)*skinBand(v,9.2);
        float arc=.024*v*v+.035*v;
        float ta=z-b+.57*phase+arc*(2.*dorsal-1.);
        float tb=z-h+.56*phase+arc*(2.*dorsal-1.);
        float joint=skinBand(ta,6.5)+.84*skinBand(tb,4.8);
        pad=ramp(tip-17.,tip-5.,z);
        float head=skinBand(v+.37*phase,6.95)*skinBand(z-k-.038*v*v,6.63);
        pressure=dorsal*head*(.19+.87*curl);
        float tension=.28*curl*across*dorsal*skinBand(ta,4.3);
        float tendon=skinBand(z-k+15.,18.)*skinBand(v+.077*(z-k)+.26*phase,3.58);
        float dorsalRoot=dorsal*ramp(48.,60.,z)*ramp(rad*1.15,rad*.63,dd);
        float channel=skinBand(abs(v+.46*phase)-6.8,3.1)*skinBand(z-k+1.5,13.);
        relief+=dorsalRoot*(.32*tendon+.52*head-.36*channel)*(.71+.51*curl);
        redden+=metacarpal*(.27+.68*dorsal)+across*.54*joint+.46*pad-.62*pressure-tension-.157*dorsalRoot*tendon;
        float crown=skinBand(ta+1.3,.66)+.81*skinBand(ta-2.,.63)+.42*skinBand(ta-4.,.53);
        float endFold=skinBand(tb+.9,.57)+.5*skinBand(tb+3.,.49);
        float ridge=skinCrease(z-k-.022*v*v-1.45+.52*phase,.48);
        // The back of a bent knuckle stretches while its inside folds deepen.
        crease+=across*dorsal*(1.05*crown+.69*ridge+.91*endFold)*(1.-.41*curl);
        float fold1=skinCrease(ta-.2,.62)+.58*skinBand(ta+3.,.64);
        float fold2=skinCrease(tb-.2,.55);
        crease+=across*(1.-dorsal)*(.93*fold1+.82*fold2+skinCrease(z-k-9.5+phase-.018*v*v,.66))*(.89+.39*curl);
        blood=metacarpal*.38+joint*.41+pad*.34;
#ifdef HAND_ATTRIBUTES
        nx=(x-float4(-34.37,-10.82,12.36,34.55)[j])/float4(5.02,4.93,4.97,4.16)[j];
        nz=(z-float4(166.16,177.2,167.66,142.9)[j])/float4(4.91,5.18,5.16,4.42)[j];
#else
        nx=(v+.052*(z-tip+9.))/(rad*.501);
        nz=(z-tip+9.8)/(rad*.604);
#endif
        mask=dorsal;back=mix(back,dorsal,ramp(84.,109.,z));
    }else if(x<=-48.2&&z>48.){
#ifdef HAND_ATTRIBUTES
        float3 d=normalize(float3(-8.13,-1.08,23.86));
        float3 b=float3(-68.24,-18.9,79.35);
        float3 t=normalize(float3(-.881,.271,-.387));
        t=normalize(t-d*dot(t,d));
        float3 l=normalize(cross(t,d));
        float h=dot(u-b,d),side=dot(u-b,l),depth=dot(u-b,t);
        float3 np=u-float3(-80.21,-18.84,91.90);
        nx=dot(np,float3(.211,.959,.191))/5.58;
        nz=dot(np,float3(-.423,-.087,.902))/7.12;
#else
        float3 d=normalize(float3(-6.,8.,27.)),b=float3(-62.,-17.,78.);
        float3 t=normalize(float3(-.9,.36,0));
        t=normalize(t-d*dot(t,d));
        float3 l=normalize(cross(t,d));
        float h=dot(u-b,d),side=dot(u-b,l),depth=dot(u-b,t);
        nx=side/7.78;nz=(h-16.25)/8.18;
#endif
        mask=ramp(.5,6.,depth);
        pad=ramp(12.,25.,h);
        float thumbArc=(x+65.)*(-.406)+(z-77.)*.911-(y+18.)*.08;
        float thumbFold=skinCrease(thumbArc+.61*phase,.65)+.42*skinBand(thumbArc+3.1+.55*phase,.58);
        crease+=thumbFold*ramp(12.,4.,abs(side))*(1.-.41*mask);
        back=mix(back,mask,ramp(55.,81.,z));
        redden+=skinBand(h,6.3)*.39+.38*pad;
    }
    // The nail boundary is authored on the mesh. Only the bed colouration
    // needs longitudinal coordinates, including the rotated thumbnail.
#ifdef HAND_ATTRIBUTES
    float nail=hand.x, rim=4.*nail*(1.-nail);
    float white=ramp(.763,.962,nz+.082*nx*nx);
    float moon=.26*ramp(-.42,-.83,nz-.134*nx*nx);
#else
    float shape=pow(abs(nx)*abs(nx)*abs(nx)+sq(sq(nz)),.29);
    float nail=mask*ramp(1.085,.947,shape);
    float rim=mask*skinBand(shape-1.047,.077);
    float white=ramp(.63,.84,nz+.13*nx*nx);
    float moon=.27*ramp(-.42,-.81,nz-.08*nx*nx);
#endif
    float nailLoad=load*ramp(-.39,.84,nz);
    // A broad melanin variation and a fine vascular flush are independent.
    // This keeps coloured detail visible in skylight without dark spot noise.
    float wash=.30*region+.17*tone+.076*fleck;
    float pink=.181+.461*redden+wash+.27*warm-.21*load*pad;
    float skinCells=noise(float2(.754*x+.32*z,1.31*z+.387*x-.764*y)+.5*phase);
    float cells2=noise(float2(.887*y+.625*x,.96*y-.838*z+.472*x)-phase*.67);
    float troughs=ramp(.46,.132,.6*skinCells+.4*cells2)*fine;
    // Fragment the fine pads at the final skin level. High-frequency
    // ridges are only visible at close range and fade with the footprint.
    float2 ip=float2((x+phase*.28)*.82,z+.21*x+.31*phase);
    float ridgePrint=.5+.5*sin(12.57*ip.y+.74*sin(.87*ip.x)+1.38*sin(.26*ip.x));
    float volar=ramp(3.,-6.,y);
    float printMask=volar*saturate(.57*pad+.24*palm)*ramp(.329,.131,mmpp);
    troughs+=.314*printMask*ridgePrint;
    float lineStrength=.7+.46*palm+.53*blood;
    crease=crease*(.94+.31*tone+.23*fleck)+.432*troughs*lineStrength;
    float3 base=mix(float3(.439,.236,.162),float3(.428,.144,.121),saturate(pink));
    base*=1.+float3(.118,.201,.238)*pressure+float3(.061,.074,.084)*(palm+load*.70);
    base*=1.+float3(.141,.155,.147)*relief;
    base*=1.-float3(.176,.072,.026)*vessel;
    base*=1.+.151*region+.17*tone+.139*fleck+.092*pore;
    base*=max(float3(.47),1.-(.064+.185*folds)*crease*float3(.89,1.07,1.13)-.176*rim);
    // Dorsal skin sees more sun than the palm. Its tiny, uneven follicles
    // give the grazing sheen a direction without dirtying the palmar pads.
    float hair=0.,pits=0.;
    if(follicle>.001){
        float2 q=float2(x+.371*y+.098*z,z-.16*y);
        hair=skinHair(q+.29*region,mmpp)*follicle;
        float granular=noise(q*1.147+.22*phase);
        pits=ramp(.301,.088,granular)*fine*follicle;
    }
    base*=1.-back*float3(.059,.096,.143);
    base*=1.+back*(.047*tone+.043*fleck+.034*pore)-.089*pits-.275*hair;
    float3 bed=mix(float3(.443,.218,.204),float3(.682,.527,.474),saturate(.78*white+moon+.58*nailLoad));
    bed*=1.+.035*region+.021*tone+.017*fleck-.081*rim;
    base=mix(base,bed,nail);
    float rough=.435+.049*palm+.078*tone+.081*fleck-.039*blood-.031*pressure+.062*troughs+.025*crease;
    float3 bump=float3(fleck,skinField(uvw*.58+13.)*fine,pore);
    bump=.108*bump+.116*float3(pore,pore-fleck*.41,skinField(uvw*1.78-7.)*micro);
    bump+=.071*fine*float3(skinCells-.5,cells2-.5,skinCells-cells2);
    bump+=.031*printMask*(ridgePrint-.5)*float3(.73,1.,.6);
    float sheen=skinField(uvw*.235);
    rough+=.023*back+.044*pits+.057*hair-.018*relief;
    rough=mix(rough,.314+.036*sheen+.025*fleck,nail);
    float fuzz=follicle*(.64+.27*sheen)+1.71*hair+.21*pits;
    return {base,bump*(1.-.73*nail),clamp(rough,.265,.61),mix(.028,.041,nail),nail,fuzz};
}

float3 performer(Surface s,float3 eye,float3 d,float3 sun,Geo set,Geo actor,Assets a,constant Params& p){
    int m=s.mat;
    Frame q=p.q;
    if(m>=42&&m<=44)return metalwork(s,eye,d,sun,set,actor,a,p,true);
    float3 x=s.p,n=s.N,ng=s.Ng;
    float3 origin=x+ng*.00072;
    float3 world=eye+origin;
    // The local path reports the floor under the eyes. While hanging from the
    // ice shelf a planted palm is up to 1.3 m higher than that floor. Blend
    // to the actual lip elevation as the hand rolls over the rounded edge.
    float rim=(m==55 && q.scene==0) ? win(q.f,2093.,2105.,2278.,2294.)
                   *ramp(2527.755,2527.856,world.z)*ramp(279.81,279.965,world.y) : 0.;
    float surfaceY=mix(q.ground,280.f,rim);
    float gapToSnow=world.y-surfaceY;
    float2 uv=s.uv;
    float dist=s.distance;
    float epsilon=max(.001f,length(eye)*.00000021f);
    float3 base=float3(.035,.064,.113);float rough=.48,ks=.052,ao=1.;
    float3 velvet=0,light=0;
    float grazing=pow(1.-saturate(-dot(n,d)),3.);
    float day=ramp(15.,89.,q.f);
    float inside=ramp(2.,-1.,eye.z);
    float vis=1.;
    float fresnel=.018;
    float nail=0.,skinScatter=0.;
    float3 tissue=0.;
    if(m==50||m==51||m==60){
        bool onSleeve=s.aux>.421&&s.aux<.443;
        bool yoke=s.aux>.117&&s.aux<.138;
        float2 coord=yoke?uv:float2(uv.x*(onSleeve?.362:s.aux>.2?.481:1.18),uv.y);
        float theta=uv.x*TWO;
        float2 link=coord*float2(301.1,369.7);
        link.x+=.08*sin(coord.y*83.2+coord.x*56.1);
        link.x+=.5*floor(link.y);
        float2 h=fract(link)-.5;
        // Cast rounded chain scale with a triangular shoulder and recessed core.
        float2 loop=float2(h.x*(.99+.271*h.y),1.053*h.y-.068+.416*h.x*h.x);
        float radius=length(loop);
        float slope=1.-saturate(-dot(n,d));
        float mmpp=dist*6283.185/p.w;
        float footprint=mmpp*(1.+slope*slope*1.64);
        float fade=ramp(1.171,.19,footprint);
        // Integrate the chain relief over the cone subtended by the pixel.
        float width=.062+.083*min(1.,footprint);
        float ring=skinBand(radius-.333,width)*(.971-.158*saturate(footprint));
        float3 T=safeunit(cross(n,abs(n.y)>.94f?float3(1,0,0):UP)),B=cross(T,n);
        float2 tile=coord*float2(71.,143.);
        float ripple=noise(tile*.67);
        float knot=noise(tile*3.7);
        float grain=.48*ripple+.31*noise(tile*.292)+.21*knot;
        float ridge=(radius-.321)*ring*(10.3-3.6*saturate(footprint));
        ridge*=ramp(.503,.434,radius);
        float wd=mix(.378,ring,fade);
        float3 macro=safeunit(n);
        float knit=1.;
        if(m==50){
            // Very dark midnight-blue cast rubber on a fine staggered chain mesh.
            base=float3(.0068,.0238,.0432)*(.412+.491*grain+.962*wd);
            float line=skinBand(radius-.352,.041)*fade;
            base+=float3(.0035,.0062,.0079)*line;
            base*=1.-.24*fade*ramp(.217,.069,radius);
            if(yoke){
                float rib=abs(uv.x)-.131+.163*(uv.y-.298);
                float fascia=ramp(.011,.001,abs(rib))*ramp(.151,.25,uv.y);
                base+=fascia*float3(.004,.009,.016);
                n=normalize(n+.073*fascia*T);
            }
            rough=.468+.082*grain-.116*wd;
            ks=.028+.062*wd;
            fresnel=.012+.009*wd;
            if(onSleeve){
                float a=sin(theta),b=cos(theta),e=uv.y*1000.;
                float r=48.4+17.5*b-19.8*a+6.52*a*b;
                float pitch=15.6+4.71*b-3.25*a;
                float t=(e-r)/pitch;
                float ridges=ramp(-.62,-.22,t)*ramp(3.55,3.17,t);
                float across=fract(t+.5)-.5;
                float raised=skinBand(across,.151)*ridges;
                float cut=skinBand(across+.217,.073)*ridges;
                float border=skinBand(t-3.59,.129);
                float lip=skinBand(e-4.9,1.94);
                float band=ramp(3.91,3.54,t);
                float gloss=.17+.48*raised+.27*lip+.13*border;
                float radius=sin(1.74*theta+.014*e-a*.39);
                float streak=.44*noise(float2(uv.x*173.,e*.14+.13*radius))
                          +.56*noise(float2(uv.x*393.+.119*e,e*.59));
                float grain2=fb(float2(uv.x*26.+.051*e,e*.105))-.5;
                float metal=raised+.47*lip+.29*border;
                float3 cuff=float3(.0072,.0177,.0257)*(.741+.568*grain+.179*grain2+.159*(streak-.5)*fade);
                cuff+=float3(.021,.028,.032)*gloss+float3(.009,.011,.014)*metal;
                cuff*=1.-.512*cut-.428*border;
                float edge=skinBand(across-.104,.051)*ridges;
                cuff+=float3(.011,.013,.015)*edge;
                // Cast channels roll into a fine wire edge. The satin rubber
                // in the troughs is rougher than the burnished raised folds.
                base=mix(base,cuff,band);
                rough=mix(rough,.426-.183*gloss+.047*knot+.059*grain2+.057*cut,band);
                ks=mix(ks,.045+.094*gloss+.013*streak,band);
                fresnel=mix(fresnel,.026+.042*gloss,band);
                knit=mix(1.,.168,band);
                float abrasion=fade*(.67+.33*band);
                n=safeunit(n+abrasion*((streak-.495)*.083*T+(knot-.513)*.074*B));
                float relief=skinBand(.29*cos(theta-.0079*e)+.132*b-.157,.077)*ramp(112.,156.,e)*ramp(301.,239.,e);
                base*=1.+.129*relief;
                float fold=sin(.19*e+3.61*a+2.17*b+1.12*ripple);
                float inner=ramp(161.,242.,e)*ramp(392.,296.,e);
                base*=1.+.124*inner*fold;
                n=safeunit(n+.065*inner*(T*fold+B*grain2));
                // Double-stitched inside seam. Its course winds away from the wrist.
                float q=abs(sin(.5*(theta-2.97+.574*e*.001)));
                float seam=ramp(.023,.007,q)*ramp(111.,184.,e)*ramp(624.,561.,e);
                base*=1.-.47*seam;
            }
        }else{
            float striae=sin(theta*27.+uv.y*92.)*.15+cos(theta*12.-uv.y*41.)*.11;
            base=(m==60?float3(.033,.052,.061):float3(.0086,.022,.032))*(.841+.27*grain+striae);
            rough=.284+.113*grain;
            ks=.137+.057*striae;
            fresnel=.039;
            knit=.084;
        }
        // The top half of each interlocking scale catches the sky. Recesses
        // retain a cooler blue and the knit fades before it can alias.
        float lap=fade*knit*ring*(.55-.86*h.y);
        base*=1.+.362*lap;
        float3 tangent=(T*loop.x+B*loop.y)*(.079+1.711*ridge);
        n=safeunit(n+fade*knit*(tangent+.11*(T*(ripple-.5)+B*(knot-.5))));
        float3 reflected=reflect(d,safeunit(mix(n,macro,.654)));
        if(q.scene!=5){
            float2 ur=pano(reflected);
            ur.x+=.09985-q.az/TWO;
            float3 image=min(float3(2.),float3(a.env.sample(planetS,ur,q.scene==0?0:1,level(6.35)).rgb));
            float3 glint=mix(float3(dot(image,LUMA)),image,.315)*float3(.64,.884,1.);
            velvet+=glint*(.0038+.009*(1.-knit))*(.2+.8*day);
        }

    }else if(m==52||m==53){
        float2 st=uv*float2(192.,324.);
        float weave=.568*noise(st)+.31*noise(st*.37)+.122*noise(st*2.29);
        float fleck=noise(st*3.8);
        float face=saturate(-dot(n,d));
        float fade=ramp(1.6,.3,dist*6283.18/p.w);
        float rim=min(uv.x,1.-uv.x);
        float hem=min(rim,(1.-uv.y)*2.9);
        float stitch=skinBand(hem-.013,.0016);
        float selvedge=ramp(.017,.012,hem);
        float collar=ramp(.0092,.002,uv.y);
        float rimline=skinBand(uv.y-.0112,.00238);
        float satin=(.784+.37*weave+.087*(fleck-.5)*fade);
        float edge=.277*selvedge+.264*collar+.17*rimline-.071*stitch;
        float3 albedo=m==53?float3(.137,.0041,.0097):float3(.122,.0087,.0136);
        base=albedo*satin*(1.-edge);
        float3 T=safeunit(cross(n,abs(n.y)>.941f?float3(1,0,0):UP)),B=cross(n,T);
        n=safeunit(n+fade*(.047*T*(weave-.48)+.063*B*(fleck-.5)));
        float velvetEdge=pow(1.-face,3.48);
        velvet=float3(.058,.009,.014)*velvetEdge*(.361+.69*weave);
        if(m==53){
            // Shot silk with a brushed face and a doubled selvedge. Light
            // diffuses through the loose fibres, especially over the free hem.
            float core=ramp(.019,.161,uv.y)*(1.-.82*selvedge);
            float through=saturate(-dot(n,sun));
            float trans=pow(saturate(dot(d,sun)),3.7)*through;
            velvet+=float3(.102,.0057,.0075)*trans*day*core;
            velvet+=float3(.022,.0027,.0039)*pow(1.-face,1.91);
            float halfVec=saturate(dot(n,safeunit(sun-d)));
            float fuzz=pow(1.-halfVec,2.15)*ramp(-.52,.79,dot(n,sun));
            float crimp=noise(uv*float2(71.,39.)+weave*.35)-.5;
            float pick=sin((uv.x*469.+uv.y*211.+crimp*.38)*TWO)*fade;
            velvet+=float3(.021,.0023,.0028)*fuzz*(1.+.29*crimp);
            base*=1.+.109*crimp+.032*pick;
            velvet+=float3(.019,.002,.0022)*core*day*through*(.6+.23*weave);
        }
        rough=m==53?.633-.087*weave:.413;
        ks=m==53?.014+.006*weave:.086;
        fresnel=m==53?.006:.021;
        if(m==52){
            float shin=ramp(.52,.58,s.aux);
            float outsole=ramp(.233,.19,s.aux);
            float cuff=shin*skinBand(uv.y-.613,.0056);
            float inset=shin*(skinBand(uv.y-.623,.0027)+.55*skinBand(uv.y-.644,.0021));
            float shaft=skinBand(abs(uv.x-.5)-(.177+.092*sin(uv.y*14.)),.008);
            float crease=shin*skinBand(uv.y-.965,.057)*sin(uv.y*234.+3.69*cos(uv.x*TWO)+weave);
            float leather=.735+.273*weave+.112*fleck+.109*crease-.27*inset;
            base=mix(float3(.122,.0086,.0123),float3(.021,.0086,.0094),outsole)*leather;
            base*=1.+cuff*.37+shaft*.142;
            ks=.059+.064*cuff-.045*outsole;
            rough=.449+.045*weave-.078*cuff+.086*outsole;
            fresnel=.017;
        }

    }else if(m==55||m==56){
        float4 hand=skinControls(s,q);
        float mmpp=(dist*6283.185/p.w)*(1.+1.2*grazing);
        SkinLobes skin=skinMaterial(float3(uv.x,s.aux,uv.y),mmpp,hand);
        nail=skin.nail;
        velvet+=float3(.017,.012,.008)*day*skin.fuzz*grazing;
        skinScatter=(1.-.51*nail)*(1.-.18*hand.z);
        base=skin.diffuse;
        float skid=win(q.f,1976.3,1981.8,2045.,2112.);
        float planted=win(q.f,3033.,3044.,3227.,3241.);
        float frost=max(max(.56*skid,win(q.f,2106.,2110.,2193.,2310.)),.438*planted);
        if(frost>0.){
            float2 frostUV=float2(uv.x+.61*s.aux,uv.y-.28*s.aux);
            float seed=noise(frostUV*.421);
            float grains=ramp(.679,.882,seed)*ramp(.49,.85,noise(frostUV*.151));
            float finger=max(ramp(97.,148.,uv.y),ramp(-36.,-64.,uv.x)*ramp(37.,79.,uv.y));
            float contact=ramp(.053,.019,gapToSnow)*ramp(55.,82.,uv.y);
            float wet=frost*mix(finger,contact,planted)*(1.-.61*skid*ramp(-4.,9.,s.aux));
            base=mix(base,float3(.612,.736,.832),wet*grains*.49);
            skin.rough-=wet*.079;
        }
        rough=skin.rough;ks=skin.spec;
        n=safeunit(n+skin.bump-n*dot(n,skin.bump));
    }else if(m==57){
        float phase=uv.x*TWO;
        float groove=pow(abs(sin(phase*8.+11.*uv.y)),18.);
        base=float3(.312,.155,.045)*(.83+.24*noise(uv*142.)-.23*groove);ks=.23;rough=.336;
    }else if(m==58||m==59){
        bool rolled=m==58;
        float2 p2=uv*float2(800.,520.);
        float edge=min(p2.y,min((250.+p2.y*(150./135.)-abs(p2.x-400.))*.669,(400.*(520.-p2.y)/385.-abs(p2.x-400.))*.694));
        float sheen=rolled?1.:skinBand(edge-10.9,3.6);
        float trough=rolled?.0:skinBand(edge-19.6,3.13)+skinBand(edge-2.9,2.1);
        float gold=rolled?0.:ramp(-1.16,2.29,s.aux);
        float casting=rolled?1.:skinBand(s.aux+5.8,4.31);
        float recess=rolled?.0:skinBand(s.aux-2.73,4.24);
        float2 cell=uv*float2(113.5,83.);
        cell.x+=.5*floor(cell.y);
        float2 delta=fract(cell)-.5;
        float grain=.41*fb(p2*.054)+.59*noise(p2*.71);
        float patina=fb(p2*.019+.071*delta);
        float ring=skinBand(length(delta)-.318,.083);
        float face=saturate(-dot(n,d));
        float tooth=ramp(1.34,.363,dist*6283.18/p.w);
        float strokes=noise(float2(p2.x*.051,p2.y*.567+p2.x*.171));
        float scratches=ramp(.693,.839,strokes)*ramp(.343,.621,patina)*tooth;
        float wear=saturate(casting*.74+sheen*.87+scratches*.62);
        float reveal=rolled?.0:skinBand(edge-13.5,1.03);
        float3 red=float3(.119,.0049,.0097)*(.796+.367*grain+.063*ring*tooth);
        float3 bronze=float3(.172,.115,.047)*(.519+.437*grain+.376*ring*tooth);
        bronze*=mix(float3(1.23,.974,.823),float3(.617,.981,1.193),patina);
        red*=.881+.181*patina+.127*(strokes-.5)*tooth;
        float3 alloy=float3(.216,.102,.047)*(.639+.721*grain);
        red=mix(red,alloy,saturate(.13*wear+.49*reveal+.11*scratches));
        if(rolled)red=mix(float3(.074,.0092,.013),alloy,.213+.211*strokes);
        base=mix(red,bronze,gold)*(1.+.074*wear-.471*trough-.364*recess);
        rough=.351+.061*grain-.079*wear-.062*gold-.041*ring*gold+.043*scratches;
        ks=.078+.107*wear+.082*gold+.064*reveal;
        fresnel=.039+.021*gold+.015*wear;
        float3 T=safeunit(cross(n,abs(n.y)>.98?float3(1,0,0):UP)),B=cross(T,n);
        float emboss=(.241*gold+.036)*(.581+.53*ring)*face*tooth;
        float3 hammer=delta.x*T+delta.y*B;
        n=safeunit(n+emboss*hammer+tooth*(.052*T*(strokes-.5)+.033*B*(grain-.5)));
        float3 ray=reflect(d,n);
        float2 lookup=pano(ray);lookup.x+=.09985-q.az/TWO;
        float3 dome=min(float3(2.27),float3(a.env.sample(planetS,lookup,q.scene==0?0:1,level(4.76+rough*3.2)).rgb));
        float3 sky=mix(float3(dot(dome,LUMA)),dome,.44);
        float3 tint=mix(float3(.028,.0096,.0091),float3(.127,.107,.064),gold);
        tint+=float3(.047,.021,.012)*wear+float3(.102,.065,.029)*reveal;
        velvet+=sky*tint*(.57+.68*grain)*(.19+.81*day)*(1.-.46*recess);
        velvet+=float3(.015,.0011,.0012)*pow(1.-face,2.41)*day;
        if(rolled)velvet+=float3(.013,.006,.002)*day*strokes;

    }else if(m==61||m==62||m==63){
        if(m==63)return float3(.281,.387,.466)*(.718+.649*s.aux);
        float ratio=m==62?.071+.077*s.aux:.664+.343*s.aux;
        base=float3(.681,.788,.873)*ratio;
        if(m==61)light+=float3(.138,.231,.273)*s.aux;
        float4 speckles=a.vol.sample(tile3,world*float3(.78,.517,.9));
        float4 cold=a.vol.sample(tile3,world*float3(.132,.272,.129)+.05*speckles.bag);
        base*=.61+.55*speckles.g+.193*cold.b+.223*(cold.g-.5);
        light*=.67+.44*speckles.b+.38*(cold.r-.5);
        base+=float3(.04,.052,.06)*ramp(.5,.734,cold.b+.25*(speckles.g-.47));
        n=normalize(n+.348*(speckles.gab-.5));
        rough=.221+.264*speckles.r;ks=.053;
    }else if(m>=65){
        float3 g=world;
        if(m==67){
            float patch=fb(float2(g.x+g.z*.94,g.y)*2.19);
            base=mix(float3(.748,.518,.243),float3(.29,.082,.022),ramp(.404,.48,patch));
        }else if(m==68){
            float stripe=sin(g.x*21.f+g.z*19.f+g.y*6.5+sin(g.y*8));
            base=mix(float3(.083,.046,.022),float3(.832,.736,.562),ramp(-.57,.19,stripe));
        }else base=float3(.162,.079,.035)*(.44+s.aux);
        rough=.68;ks=.028;
    }
    // Shadow rays remain performer-local to preserve centimetre precision even in orbit.
    if(m==55 || m==56){
        // Preserve the shape of the knuckles. Keep the fine surface normal
        // for reflections only; skin receives a much wider diffuse lobe.
        float nl=dot(s.N,sun);
        float3 U=safeunit(cross(sun,UP)),B=cross(U,sun);
        float cone=q.scene>=4 ? mix(.063,.022,ramp(4500.,35400.,q.y)) : .114;
        float covered=0.,bounce=0.;
        if(nl>-.27){
            for(int j=0;j<6;j++){
                float a=2.399963*float(j);
                float2 k=float2(cos(a),sin(a))*cone*sqrt(float(j)*.2);
                Hit h=intersectScene(actor,origin,safeunit(sun+U*k.x+B*k.y),.00041,3.4);
                if(h.distance<3.4){
                    covered+=1.;
                    bounce+=exp(-h.distance*110.);
                }
            }
            vis=saturate(1.-covered*(1./6.));
            tissue+=skinScatter*float3(.036,.012,.007)*(bounce/6.)*ramp(-.19,.52,nl);
        }else vis=0.;
        // A second ray starts just inside the surface. Only thin, backlit
        // patches transmit a warm glow. A folded fist or cuff stops this ray.
        float back=ramp(.04,.74,dot(d,sun))*ramp(.04,-.53,nl);
        if(back>.002){
            float3 start=x-ng*.00017;
            Hit exitSkin=intersectScene(actor,start,sun,.000027,.032);
            if(exitSkin.distance<.032 && !blocked(actor,start+sun*exitSkin.distance,sun,.36,.00046)){
                float mm=max(.14,exitSkin.distance*1.e3);
                float3 scatter=exp(-mm*float3(.246,.59,.89));
                tissue+=skinScatter*back*float3(.256,.097,.047)*scatter;
            }
        }
    }else if(m==53){
        float3 U=safeunit(cross(sun,UP)),B=cross(U,sun);
        // Wide, stratified shadow rays keep folds from breaking into bands.
        // The angular scramble is tied to each yarn, not to the camera.
        if(dot(n,sun)>.0){
            float total=0.;
            float angle=hash(floor(uv*float2(893.,2143.)))*TWO;
            float radius=.114;
            for(int i=0;i<6;i++){
                float spin=2.399963*i+angle;
                float2 k=float2(cos(spin),sin(spin))*(radius*sqrt((i+.73)/6.));
                Hit h=intersectScene(actor,origin,safeunit(sun+U*k.x+B*k.y),.00051,3.4);
                if(h.distance<3.4)total+=(1.-.26*exp(-h.distance*1.68))/6.;
            }
            vis=1.-total*.852;
        }else vis=0.;
    }else if((m==50||m==51||m==58||m==59||m==60)
             && ((q.f>1253.&&q.f<1534.)||q.f>4579.)){
        // Integrate the illumination around the solar core in local space.
        // Phase stays glued to the cloth as the foreground sweeps past.
        // The orbital light lobe is narrower than the high-altitude haze.
        float mixLight=q.f<2100. ? win(q.f,1253.,1266.,1519.,1534.) : ramp(4579.,4589.,q.f);
        float lightCone=q.scene==0?0.041:mix(0.053,0.019,ramp(4696.,4724.,q.f));
        float3 U=safeunit(cross(sun,UP)),B=cross(U,sun);
        float center=blocked(actor,origin,sun,4.7,.00042)?0.:1.;
        if(dot(n,sun)>.0){
            float phase=hash(floor(uv*float2(1154.,2869.)))*TWO;
            float energy=.112*center;
            for(int i=0;i<8;i++){
                float phi=2.39996323*i+phase;
                float2 off=float2(cos(phi),sin(phi))*(lightCone*sqrt((i+.75)/8.));
                float3 ray=safeunit(sun+off.x*U+off.y*B);
                if(!blocked(actor,origin,ray,4.7,.00042))energy+=.111;
            }
            float topLight=saturate(energy);
            // Residual sky bounce in the forward-scattering weave only.
            float softLift=0.018*(1.-topLight)*smoothstep(.067,.32,dist)*saturate(.5+.5*n.y);
            vis=mix(center,topLight+softLift,mixLight);
        }else vis=center;
    }else if((m==50||m==58||m==59)&&q.f>931.&&q.f<1064.){
        // The palm throws a moving, soft penumbra over the chest as it turns.
        float3 U=safeunit(cross(sun,UP)),B=cross(U,sun);
        for(int j=0;j<5;j++){
            float2 k=float2(cos(2.4*j),sin(2.4*j))*(.019*sqrt(float(j)));
            if(blocked(actor,origin,safeunit(sun+U*k.x+B*k.y),4.7,.00042))vis-=.2;
        }
        vis=saturate(vis);
    }else if(blocked(actor,origin,sun,4.7,.00042))vis=0.;
    if(q.scene<4&&vis>.001&&eye.y<3300&&blocked(set,world+ng*epsilon,sun,3124.,epsilon))vis=0.;
    if(m>=50&&m<=60){
        ao=(m==55||m==56)?aoFactor(origin,s.N,actor,.069,15):m==53?aoFactor(origin,n,actor,.086,5):aoFactor(origin,ng,actor,.107,6);
        if(q.scene==0&&eye.y-surfaceY<2.11&&gapToSnow<.37){
            ao*=aoFactor(world+ng*.002,ng,set,.245,4);
        }
    }
    float up=.5+.5*n.y;
    float3 env=mix(float3(.128,.179,.24),float3(.357,.491,.609),up);
    float3 L=float3(1.25,1.107,.907);
    env+=.29*float3(.607,.749,.873)*saturate(-n.y);
    if(q.scene==0){
        env=mix(env,float3(.063,.095,.139)+float3(.161,.205,.26)*day,inside);
        vis*=1.-inside*(1.-day);
        // Sky light drops out in the bore. Blue scatter travels through the
        // ice and across the two sleeves until the exit comes into view.
        float through=win(q.f,1951.48,1952.53,1957.18,1958.12);
        if(through>0.){
            float bounce=.64+.32*up+.15*dot(n,float3(.19,.05,-.962));
            env=mix(env,float3(.097,.246,.338)*bounce,through*.872);
            vis*=1.-through*.66;
            velvet+=through*float3(.015,.041,.062)*(.263+.931*grazing)*bounce;
            if(m==55)base=mix(base,base*float3(.905,1.073,1.251),through);
        }
    }else if(q.scene>=4){
        float outer=ramp(5500.,39500.,q.y);
        env=mix(env,mix(float3(.281,.367,.468),float3(.065,.103,.168),up),outer);
        L=mix(L,float3(1.93,1.56,1.122),outer);
    }else if(q.scene==1||q.scene==3){
        env*=float3(1.159,.877,.639);
        L=float3(1.62,1.33,1.064);
    }
    float deepCloud=max(win(q.f,3474.,3483.,3493.,3499.),win(q.f,3515.,3522.,3529.,3548.));
    if(deepCloud>0.){
        float3 scattered=mix(float3(.122,.163,.186),float3(.296,.358,.395),up);
        env=mix(env,scattered,deepCloud);
        L=mix(L,float3(.235,.271,.288),deepCloud);vis*=1.-.82*deepCloud;
    }
    float lambert=saturate(dot(n,sun));
    if(m==55||m==56){
        // Broad sky fill and snow bounce stay coupled to the scene. The
        // flight sees a larger solid angle of illuminated cloud from below.
        float3 macro=s.N;
        float skyWeight=ramp(-.69,.88,macro.y);
        float flight=q.scene==0?ramp(26.,568.,eye.y-surfaceY)*win(q.f,1270.,1492.,1860.,1952.):0.;
        float ice=q.scene==0?win(q.f,1978.,2077.,3251.,3295.):0.;
        float insideIce=q.scene==0?win(q.f,1951.,1953.,1957.,1958.):0.;
        float3 mappedFill=env*mix(float3(.858,.838,.879),float3(1.047,1.066,1.113),skyWeight);
        // The sun lights the cloud cap, which acts as a large soft source.
        // Its falloff leaves the curled fingertips legible in the shadow.
        float cloudKey=saturate(.49+.51*dot(macro,safeunit(.48*sun+.72*UP-.16*d)));
        float3 snowy=mix(float3(.212,.259,.309),float3(.97,1.09,1.212),cloudKey*cloudKey);
        mappedFill+=flight*snowy;
        float exam=q.scene==0?win(q.f,831.,928.,1203.,1261.):0.;
        mappedFill+=exam*mix(float3(.049,.061,.072),float3(.141,.155,.171),cloudKey);
        mappedFill*=mix(float3(1.),float3(.785,.879,.991),ice);
        if(q.scene==3||q.scene==1){
            mappedFill*=float3(.827,1.11,1.42);
            L*=float3(.892,.98,1.093);
        }
        env=mappedFill;
        L*=mix(float3(1.),float3(.79,.838,.95),ice);
        if(q.scene>=4){
            float outside=ramp(5500.,39500.,q.y);
            env+=float3(.023,.029,.046)*outside;
            L*=mix(float3(1.),float3(.718,.776,.859),outside);
        }
        float nl=dot(macro,sun);
        float3 wrap=skinScatter*float3(.153,.079,.058);
        float3 diffuse=saturate((nl+wrap)/(1.+wrap));
        float3 ambientOcclusion=ao+(1.-ao)*skinScatter*float3(.159,.085,.052);
        float3 col=base*(env*ambientOcclusion+L*vis*diffuse)+velvet*ao;
        float sunPath=.14+.86*(q.scene==0?1.-inside:1.)*(1.-insideIce)*(.22+.78*day);
        col+=tissue*L*sunPath*(.37+.63*ao);
        float dry=shine(n,sun,-d,rough,ks);
        float broad=shine(macro,sun,-d,min(.74,rough+.142),ks);
        col+=L*vis*min(1.41f,mix(broad,dry,.52+.31*nail))*(.71+.135*nail);
        float3 reflected=reflect(d,safeunit(mix(n,macro,.44)));
        float3 dome=mix(float3(.11,.137,.159),float3(.417,.534,.644),ramp(-.74,.64,reflected.y));
        if(q.scene<5){
            float2 lookup=pano(reflected);lookup.x+=.09985-q.az/TWO;
            float3 sampleSky=min(float3(1.86),float3(a.env.sample(planetS,lookup,q.scene==0?0:1,level(4.1+rough*5.2)).rgb));
            dome=mix(dome,mix(float3(dot(sampleSky,LUMA)),sampleSky,.38),.235+.224*nail);
        }else dome*=float3(.49,.61,.744);
        float fr=ks+(.181+.083*nail-ks)*grazing;
        col+=dome*fr*ao*(.40+.311*nail)*(.36+.64*day)*(1.-.57*insideIce);
        if(m==55&&q.scene==0&&gapToSnow<.17){
            float press=win(q.f,3031.,3040.,3228.,3236.);
            float catchIce=rim*win(q.f,2105.,2108.,2264.,2277.);
            float contact=max(press,catchIce*.55)*ramp(.061,.017,gapToSnow);
            col*=mix(float3(1.),float3(.695,.735,.831),contact);
        }
        return col;
    }
    if(m==53){
        // Broad red bounce softens deep folds without removing the cast
        // shadows at the collar. The shoulder lining is opaque.
        float open=ramp(.083,.273,uv.y);
        ao=mix(ao,.213+.787*ao,open);
        env+=day*float3(.019,.008,.012)*(.66+open);
        lambert*=.936-.096*open;
    }
    float3 col=base*(env*ao+L*vis*lambert)+velvet*ao+light;
    col+=L*vis*min(2.67f,shine(n,sun,-d,rough,ks))*.721;
    float skyspec=pow(saturate(.56+.44*reflect(d,n).y),3.);
    col+=fresnel*float3(.378,.542,.683)*ao*(.113+skyspec+.812*grazing);
    return col;
}

// Split ice carries a crystalline fracture line at the perimeter of each physical plate.
float3 fractureLight(Surface s,float3 eye,float3 d,float3 sun,Geo set,Geo actor,Assets a,constant Params& p){
    if(s.mat==76){
        float scatter=.11+.94*sq(s.aux);
        return mix(float3(.089,.196,.293),float3(.787,.93,1.14),scatter);
    }
    if(s.mat==77){
        float3 u=normalize(.36*s.Ng+.64*s.N);
        auto strata=terrainDetail(s.p+float3(s.aux,0.,0.),u,d,s.distance,a,2,.83+1.21*s.aux,p.w);
        float3 pt=float3(s.uv.x*.21,s.uv.y*.21,s.aux);
        float4 fine=a.vol.sample(tile3,pt+.126*s.p);
        float4 vein=a.vol.sample(tile3,pt*2.85+.06*fine.abg);
        u=normalize(u+.382*(fine.rgb-.5)+.26*(vein.gra-.5)+.71*strata.normal);
        float snow=ramp(.351,.81,.66*s.aux+.21*fine.b+.21*(u.y+.46));
        float3 mineral=float3(.051,.077,.088)*(.42+1.21*fine.r+.39*fine.a+.31*vein.g);
        float3 cover=float3(.328,.436,.493)*(.57+.94*fine.g);
        mineral*=.41+1.61*strata.color;cover*=.59+1.15*strata.color;
        float o=.61+.49*u.y;
        return mix(mineral,cover,snow)*(.117+.291*o+.531*saturate(dot(u,sun)));
    }
    float3 x=s.p+eye;
    float3 n=normalize(mix(s.Ng,s.N,s.mat==75?.69:.12));
    float3 q=x-float3(-21.,371.,2316.);
    float3 u=normalize(float3(14.,-61.,122.));
    float z=dot(q,u);
    float3 r=q-u*z;
    float side=saturate(1.-.215*length(r));
    float4 low=a.vol.sample(tile3,q*.0186);
    float4 detail=a.vol.sample(tile3,q*.1914+.016*low.grb);
    float4 micro=a.vol.sample(tile3,q*.784+.051*detail.grb);
    float4 layer=a.vol.sample(tile3,float3(q.x*.027,q.y*.107+.054*q.x,q.z*.05)+.065*low.bga);
    float edge=abs(.19*(micro.b-.5)+.54*(detail.r-.5)+.79*(layer.g-.5));
    float fracture=ramp(.013,.001,edge)*(.392+.51*low.b);
    float fog=clamp(.092+.47*detail.g+.53*layer.g+.38*(low.r-.5),0.,1.);
    float release=s.mat==73?ramp(1952.058,1952.28,p.q.f):ramp(1957.34,1957.735,p.q.f);
    float notch=.54*low.b+.26*micro.a+.31*detail.r;
    float rim=s.mat==75?.19:ramp(.113,.0,s.uv.x)*(.022+.967*release)*ramp(.218,.63,notch);
    float3 nc=normalize(n+.32*(detail.rab-.5)+.19*(micro.gbr-.5));
    float3 ragged=normalize(float3(.73*(detail.r-.5),.596*(low.g-.5),-1.));
    if(s.mat<75)nc=normalize(mix(ragged,nc,.34+.66*release));
    float3 crystal=q+refract(d,nc,.7624)*(.183+.427*detail.g);
    float4 gas=a.vol.sample(tile3,.444*crystal+.078*detail.gba);
    float4 veil=a.vol.sample(tile3,float3(.037*crystal.x,.159*crystal.y+.061*crystal.x,.04*crystal.z)+.011*gas.arg);
    float4 macro=a.vol.sample(tile3,.064*crystal+.039*veil.gba);
    float4 flaw=a.vol.sample(tile3,.021*crystal+.017*gas.grb);
    float nodule=abs(.68*(veil.b-.5)+.24*(gas.r-.5)+.32*(macro.g-.5)+.116*(detail.g-.5));
    float cracks=ramp(.024,.001,nodule)*(.24+.76*gas.g);
    float shards=ramp(.334,.719,.66*macro.a+.419*flaw.r+.238*(gas.g-.4));
    float fogOccl=.64+.22*detail.r+.284*veil.g+.37*(macro.b-.5)+.27*(micro.g-.5);
    float3 frostLuma=(.63+.54*layer.g)*float3(.091,.178,.224)*(.374*cracks+.46*shards+.24*gas.g);
    
    float crack=s.mat==75?.37:mix(1.,.19,s.uv.y)*pow(rim,4.);
    float nl=saturate(dot(nc,sun));
    float ndv=saturate(-dot(nc,d));
    float fresnel=.044+.54*pow(1.-ndv,4.);
    float up=saturate(.5+.5*nc.y);
    float3 ray=reflect(d,nc);
    float sheen=pow(abs(dot(ray,u)),11.);
    float3 cold=mix(float3(.005,.031,.055),float3(.093,.196,.264),fog);
    float3 body=cold*(.57+.82*up+.54*mix(.5,s.aux,release));
    float3 frost=float3(.122,.25,.293)*ramp(.47,.88,layer.b+.31*(detail.b-.32));
    body+=frost*(.23+.67*up);
    body+=float3(.084,.186,.24)*(.66*fracture+.61*crack+.44*rim)*(.5+.72*micro.g);
    body+=float3(.27,.46,.55)*(.56+1.92*sheen)*fresnel;
    float dir=nl>.0&&!blocked(set,x+.002*n,sun,1820.f)&&!blocked(actor,s.p+.002*n,sun,8.)?1.:0.;
    body+=float3(.92,.846,.73)*dir*(.27*nl+min(1.49f,shine(nc,sun,-d,.31,.042)));
    float aperture=win(p.q.f,1952.04,1952.28,1952.61,1953.33)+win(p.q.f,1957.31,1957.64,1957.89,1958.94);
    if(s.mat==73){
        // Unbroken entry face picks up the colour of the adjacent dark stone.
        auto rock=terrainDetail(q,n,d,s.distance,a,2,7.64,p.w);
        float3 mineral=sq(rock.color)*float3(.081,.155,.243);
        mineral+=float3(.006,.039,.074)*(.6+.79*gas.r+.63*detail.g);
        float ice=ramp(.216,.77,low.b+.18*(.37-layer.r))*.49;
        float shell=(1.-ramp(1952.087,1952.538,p.q.f))*(1.-ice);
        body=mix(body,mineral+float3(.014,.042,.057)*fog,shell);
        body+=frostLuma*(.37+.51*shards);
    }else if(s.mat==74){
        float glow=(.23+.77*side)*(.36+.71*layer.r+.25*micro.a);
        float translucence=(.65+.34*mix(veil.g,s.aux,release))*(.328+.461*shards+.58*crack+.61*fracture+.3*cracks);
        body+=float3(.291,.494,.571)*glow*translucence*(.628+aperture*.98);
        body+=frostLuma*(.68+shards);
    }else{
        body*=.692+.64*s.aux;
        body+=float3(.091,.136,.187)*(.39+.67*nl+.4*up);
    }
    float edgeOpacity=(1.-ndv)*(.94-.39*micro.r);
    if(s.mat<76 && release>.08 && s.distance<18.5){
        // The freshly exposed fracture faces cast rays through the surrounding set.
        float3 normal=normalize(nc+.081*(gas.rab-.5));
        if(dot(normal,d)>0.)normal=n;
        float3 thru=refract(d,normal,.764f);
        float3 start=x+.031*thru;
        Hit bg=intersectScene(set,start,thru,.016f,1200.f);
        float3 outside;
        if(bg.distance<1199.9){
            Surface prev=unpack(set,bg,start,thru);
            if(prev.mat>=5&&prev.mat<=8){
                outside=mix(float3(.012,.034,.061),float3(.193,.343,.442),saturate(dot(prev.N,float3(.1,.72,.31))+.27*detail.r+.26));
            }else{
                outside=float3(.51,.586,.648)*(.31+.68*saturate(dot(prev.N,sun)));
            }
        }else outside=sky(thru,sun,p.q,a,3);
        float weight=(.036+.427*shards)*(.2+.8*release)*(.31+.69*edgeOpacity);
        body=mix(body,outside*float3(.693,.84,.96),weight);
    }
    body*=fogOccl;
    if(s.mat==75){
        float variation=ramp(.25,.83,.48*layer.r+.36*micro.a+.32*detail.g);
        float rockLine=ramp(.514,.781,detail.b*.62+macro.r*.32+.16*micro.a);
        body*=.52+.73*variation;
        body=mix(body,float3(.041,.071,.091)*(.35+.75*nl),.47*rockLine);
    }
    float glint=pow(saturate(dot(ray,normalize(float3(-.57,.42,.84)))),19.);
    body+=float3(.63,.823,.883)*glint*(.32+1.45*aperture)*(.46+.45*micro.b);
    return body*(.74+.34*detail.b);
}
// World-space plumes. At the ridge only the gas and entrained ice drift.
// When the viewer turns back, the source stays fixed on the slope.
float3 snowVortex(float3 scene,float dist,float3 eye,float3 d,float3 sun,
                  Assets a,Frame q,float2 samplePt,int stage){
    float age=q.f-(stage==0?1953.7f:stage==1?1956.87f:1976.43f);
    if(age<=0.||age>(stage<2?149.f:199.f)||dist<.126)return scene;
    float t=age*(1001.f/24000.f);
    float3 center,radius;
    float extinction;
    if(stage==0){
        center=float3(-17.4,380.,2333.)+float3(3.3,11.2,2.5)*t;
        radius=float3(10.,7.,10.)+float3(21.,14.,17.)*min(3.9f,t*1.34f);
        extinction=.082*win(q.f,1953.7,1956.6,1975.,2091.)/(.735+1.32*t);
    }else if(stage==1){
        center=float3(-15.95,349.,2360.)+float3(-.46,2.6,13.1)*(t+min(.42f,t*3.f));
        radius=float3(4.3,4.7,5.1)+float3(10.6,7.41,9.8)*(t+min(.82f,t*5.f));
        extinction=.141*ramp(.0,.031,t)*ramp(6.,2.,t)/(.63+1.52*t);
    }else{
        // The second impact leaves a low rolling front and a windborne veil.
        float rise=1.-exp(-3.8*t);
        float z=min(31.8f,34.7*(1.-exp(-2.11*t)));
        center=float3(1.68*t,280.07+1.57*rise-1.27*ramp(5.,24.,z),2497.+z+.62*t);
        radius=float3(2.26+6.2*rise+1.43*t,1.67+5.31*rise+.87*t,3.7+7.67*rise+3.5*t);
        extinction=.297*ramp(.0,.051,t)*ramp(7.36,1.02,t)*(.64+1.3*exp(-2.*t));
    }
    if(extinction<=.001)return scene;
    float3 origin=(eye-center)/radius;
    float3 direction=d/radius;
    float A=dot(direction,direction),B=dot(origin,direction);
    float discriminant=B*B-A*(dot(origin,origin)-1.);
    if(discriminant<=.0)return scene;
    float root=sqrt(discriminant);
    float begin=max(.135f,(-B-root)/A);
    float end=min(dist,(-B+root)/A);
    if(end<=begin+.012)return scene;
    float nearGate=stage<2?.43:1.11;
    float ds=(end-begin)/12.;
    float bias=hash(samplePt+float2(79.42*float(stage),39.8));
    float mu=saturate(dot(sun,d));
    float3 cold=float3(.073,.115,.169),warm=float3(.401,.523,.603)+.369*pow(mu,6.)*float3(.743,.711,.646);
    float absorb=1.;float3 light=0.;
    for(int i=0;i<12;i++){
        float r=begin+ds*(i+.16+.68*bias);
        float3 delta=eye-center+d*r;
        float3 local=delta/radius;
        float3 drift=delta*float3(1.,.82,.97)-float3(.99,1.83,1.1)*t;
        float4 billow=a.vol.sample(tile3,.019*drift+float3(.51,.131,.317));
        float4 fold=a.vol.sample(tile3,.053*drift+.127*billow.rag-float3(0,.057*t,0));
        float4 powder=a.vol.sample(tile3,.145*drift+.027*fold.gbr+.031*t);
        float4 haze=a.vol.sample(tile3,local*.18+float3(.17,.72,.96)+.038*fold.abg-float3(t*.11,.081*t,.03*t));
        float3 warped=local+.503*(haze.grb-.5)+.277*(fold.rgb-.5);
        float mass=ramp(.973,.701,dot(local,local))*ramp(.704,.042,dot(warped,warped))*(.47+.81*billow.g);
        mass*=ramp(.19,.67,haze.b+.446*(fold.a-.48)+.343*(powder.r-.47));
        float detail=.63*(billow.r-.45)+.55*(fold.b-.36)+.5*(powder.b-.36)+.37*fold.r;
        float seed=stage==2?.29:.34;
        float density=mass*ramp(.791,.061,1.014-seed-detail)*ramp(.14,nearGate,r);
        if(stage==2)density*=ramp(277.21,278.14,eye.y+d.y*r)*ramp(.15,.81,abs(local.x)+.49*fold.g+.21*powder.b);
        float shade=saturate(.421+.32*dot(local,sun)+.24*local.y+.43*(fold.r-.43)+.31*powder.g-.34*density);
        float3 radiance=mix(cold,warm,shade);
        float opacity=1.-exp(-extinction*ds*density);
        light+=absorb*opacity*radiance;
        absorb*=1.-opacity;
        if(absorb<.021)break;
    }
    return scene*absorb+light;
}

// The denser shock wave ejects the snow faster than the outer drifts.
// The airborne column remains at the contact point when looking back.
float3 launchFlour(float3 c,float3 eye,float3 d,float dist,float3 sun,Assets a,Frame q,float2 seed){
    if(q.f<1268.3||q.f>1558. || dist<.149)return c;
    for(int i=0;i<4;i++){
        float event=i==0?1269.4:i==1?1320.04:i==2?1376.75:1459.04;
        float age=q.f-event;
        if(age<=0. || age>=86.)continue;
        float3 centre=i==0?float3(0.,0.,35.08):i==1?float3(-1.6,0.,235.08):i==2?float3(5.,0.,595.08):float3(-7.,0.,1395.67);
        float scale=i==0?.615:i==1?.87:i==2?1.682:1.321;
        float surge=1.-exp(-.109*age);
        float3 r=(float3(4.51,1.5,4.61)+float3(28.3,44.7,33.9)*surge)*scale;
        centre+=float3(-.164*age,scale*(.132+19.*surge)*ramp(89.,25.,age),.162*age);
        // Follow the rising spray above the second take-off point.
        // Keep the original footprint at impact, then distribute the
        // thinning vertical plume over the next several metres.
        float column=i==1 ? win(age,1.541,5.81,9.1,23.4) : 0.;
        if(i==1){
            centre.y+=0.277*column*r.y;
            r.y*=1.+0.912*column;
            r.xz*=1.+0.213*column;
        }
        // The second landing sends a taller, thinner trail of powder
        // after the initial blast. Keep expansion and dilution in phase.
        float veil=i==2 ? win(age,2.65,6.84,9.3,14.12) : 0.;
        r.y*=1.+.105*veil;
        centre.y+=.081*veil*r.y;
        float3 t0=(eye-centre)/r,dp=d/r;
        float A=dot(dp,dp),B=dot(t0,dp),D=B*B-A*(dot(t0,t0)-1.);
        if(D<.000000001)continue;
        float L=sqrt(D);
        float start=max(.052f,(-B-L)/A),stop=min(dist,(L-B)/A);
        if(stop<=start)continue;
        float step=(stop-start)/17.;
        float T=1.;float3 radiance=0.;
        float weight=ramp(.04,2.7,age)*ramp(84.,8.,age)*(.79+.95*exp(-.16*age));
        float strength=weight*mix(.554,.0723,surge);
        if(i==1){
            strength*=1.-0.748*column;
            strength*=1.-0.46*ramp(3.04,6.96,age)*ramp(21.,8.2,age);
        }
        if(i==3){
            // The leading edge rises from the contact point. The upper
            // forward cone clears first when the body accelerates again.
            float sky=ramp(-.67,.21,d.y);
            float start=1.-ramp(1.23,4.26,age);
            float leave=ramp(6.15,12.27,age);
            strength*=mix(.28,.11,sky)*start+mix(.778,.59,sky)*(1.-start);
            strength*=1.-leave*(.864+.128*sky);
        }
        if(i==3){
            // A narrow ground-hugging precursor precedes the impact.
            strength*=mix(1.,.49,win(age,1.07,1.89,2.13,3.32));
        }
        // Preserve a burst below the gaze. Do not blind the pilot on rebound.
        float openness=ramp(-.72,.23,d.y)*ramp(-.67,.72,d.z);
        strength*=1.-openness*(i==3?.40:i==2?.68:.49);
        float j=.305+.39*hash(seed);
        for(int k=0;k<17;k++){
            float t=start+step*(k+j);
            float3 x=eye+t*d-centre;
            float3 pos=x/r;
            float3 coords=.521*pos+float3(.82,.16,.30)+float3(.043,-.031,.012)*age;
            float4 shape=a.vol.sample(tile3,coords);
            float4 curl=a.vol.sample(tile3,.129*x+.17*shape.gbr-float3(.0,.15,.036)*age);
            float4 crack=a.vol.sample(tile3,.516*x+.04*curl.gra+.081*age);
            float mass=ramp(1.,.293,length(pos))*(.27+.924*ramp(.196,.704,shape.g+.66*curl.r+.27*crack.a-.461));
            // The first grains rise above the densest part of the
            // ground spray. Thin the leading edge in world metres, even
            // for rays behind the viewer. No view-dependent alpha.
            if(i==0){
                float loft=ramp(1.1,4.5,x.y+centre.y)*(1.-ramp(1.43,3.4,age));
                float edgeLoss=.12*win(age,.64,1.61,1.82,2.73);
                mass*=mix(1.,.23,loft)*(1.-edgeLoss);
            }
            if(i==2){
                float loft=ramp(1.25,2.87,x.y+centre.y)*(1.-ramp(1.12,2.84,age));
                mass*=mix(1.,.08,loft)*(1.-.152*veil);
            }
            float cover=T*(1.-exp(-step*strength*mass*ramp(.11,.78,t)));
            float scattering=.39+.286*shape.a+.28*curl.g+.21*crack.r;
            float shade=dot(pos,sun)*.63+pos.y*.384+.75*shape.a+.32*curl.g;
            float3 ice=mix(float3(.046,.089,.127),float3(.582,.646,.655),ramp(.056,1.21,shade));
            ice+=float3(.767,.695,.609)*pow(saturate(dot(d,sun)),9.)*(.72+.38*shape.r);
            radiance+=ice*scattering*cover;
            T-=cover;
            if(T<.007)break;
        }
        c=c*T+radiance;
    }
    return c;
}
// At the end of the second climb the camera flies into two distinct banks.
// Work in metres, integrating extinction from the viewer to the first solid hit.
// Cores cast shadows on lower lobes, so the sun cannot shine through the cloud.
float4 sprayDensity(float3 world, float3 centre, float3 radii, Assets a){
    float3 p = world-centre;
    float3 x = p*.00249f+float3(.372,.217,.698);
    float4 v=a.vol.sample(tile3,x*.512);
    float4 w=a.vol.sample(tile3,x*1.387+v.rab*.146);
    float4 r=a.vol.sample(tile3,2.739*x+w.gbr*.061);
    float3 l=(p+(v.gba-.5)*93.+(w.gba-.5)*38.+(r.gba-.5)*13.)/radii;
    float s=1.-length(l);
    float left=.593-length(l+float3(.694,.081,-.235));
    float right=.846-length(l-float3(.522,.309,.251));
    float nearFold=.637-length(l-float3(.15,-.43,-.547));
    float edge=max(max(s,left),max(right,nearFold));
    float body=edge+(v.r-.5)*.294+(w.r-.5)*.191+(r.r-.5)*.125;
    return float4(ramp(-.166,.257,body),w.g,r.a,v.r);
}
// Secondary outflow from the upper bank. This is a fixed, tapered veil
// along the skimming trajectory. It remains in the world as the camera
// flies through and away, with a different extent at each azimuth.
float sprayWake(float3 pos,Assets a){
    float3 rel=pos-float3(-82.,4560.,5930.);
    float run=dot(rel.yz,float2(-.764,.645));
    float high=dot(rel.yz,float2(.645,.764));
    float side=rel.x-.14*high;
    float3 c=rel*float3(.00187,.00149,.00195)+float3(.472,.293,.578);
    float4 sheet=a.vol.sample(tile3,.636*c);
    float4 folds=a.vol.sample(tile3,c*1.217+.188*sheet.bgr);
    float4 filaments=a.vol.sample(tile3,c*2.841+.207*folds.gab);
    float slant=run+side*.52-.41*high;
    float end=721.+179.*(sheet.b-.5)+117.*(folds.r-.5)+29.*(filaments.g-.5);
    float lengthMask=ramp(-196.,29.,slant)*ramp(end,-86.,slant);
    float across=side+107.*(sheet.g-.5)+28.*(folds.b-.5);
    float v=high-.183*side+129.*(sheet.a-.5)+53.*(filaments.g-.5);
    float neck=ramp(1.086,.12,length(float2(across/619.,v/450.)));
    float roll=.54+.421*sheet.r+.246*folds.g+.191*filaments.a;
    return neck*lengthMask*roll;
}

// A sparse fringe develops outwards from both windward faces. It shares
// world coordinates with the extinction core, including rear-facing rays.
// Individual filaments continuously dilute the incoming light before it
// reaches the denser, multiply-scattering centre.
float preCloud(float3 p, bool upper, Assets a){
    float3 rel=p-(upper?float3(-85.,4748.,5686.):float3(-64.,3569.,6637.));
    float2 axis=upper?float2(-.48,.877):float2(-.86,.51);
    float forward=dot(rel.yz,axis);
    float height=dot(rel.yz,float2(axis.y,-axis.x));
    float3 uv=p*float3(.0021,.0011,.00167);
    float4 eddy=a.vol.sample(tile3,uv*.723);
    float4 band=a.vol.sample(tile3,uv*1.673+.21*eddy.abr);
    float4 grit=a.vol.sample(tile3,uv*3.524+.21*band.grb);
    float sway=.281*rel.x-.16*height+96.*(eddy.b-.5)+67.*(band.g-.5)+24.*(grit.g-.5);
    float extent=upper?443.:644.;
    float neck=ramp(1.18,.21,length(float2(rel.x/633.,height/538.)));
    float sleeve=ramp(-extent,upper?-49.:-20.,forward+sway)*ramp(extent*1.13,upper?129.:171.,forward-.33*sway);
    return neck*sleeve*(.575+.464*eddy.g+.292*band.r+.179*grit.b);
}
float3 traverseBank(bool upper,float3 c,float dist,float3 eye,float3 d,float3 sun,Frame q,Assets a,float2 seed){
    if(dist<.83 || q.f<3461. || q.f>3541.9) return c;
    float3 centre=upper?float3(-35.,4658.,5854.):float3(-168.,3356.,6791.);
    float3 radii=upper?float3(237.,216.,196.):float3(312.,231.,279.);
    if(q.scene==1.){
        float time=q.f-3525.;
        eye=float3(-57.+1.017*time,3371.8-50.83*time-.256*time*time,6750.+28.68*time+.044*time*time);
    }
    float atm=upper?win(q.f,3461.,3477.,3508.,3523.):win(q.f,3501.,3518.,3536.,3541.8);
    // Stop well before the opaque core. Raked light and locally varying
    // turbulence remain visible as the eye moves inside the water droplets.
    float maxD=min(dist,upper?216.f+477.f*ramp(3499.,3519.,q.f):362.f);
    float mu=dot(d,sun);
    // Optical depth inside the broken leeward face falls off over the last
    // 200 m. Multiple scattering rises before the distant sky can be seen.
    float edge=upper?ramp(3483.2,3499.1,q.f):ramp(3521.5,3531.0,q.f);
    float forward=ramp(-.302,.91,d.z-.59*d.y);
    float3 outColor=0.;
    float transmission=1.;
    float fwd=pow(saturate(mu),9.);
    float offset=.465+.044*hash(seed+.41);
    for(int i=0;i<33;i++){
        float t=((i+offset)*(i+offset)+3.4*(i+offset))*(maxD/1201.2);
        if(t>=maxD||transmission<.002)break;
        float3 p=eye+d*t;
        float4 air=sprayDensity(p,centre,radii,a);
        float wake=upper?sprayWake(p,a):0.;
        float entering=preCloud(p,upper,a);
        if(air.r<.002&&wake<.00031&&entering<.00031)continue;
        float4 sunward=sprayDensity(p+sun*79.,centre,radii,a);
        float extinction=air.r*(.761+.263*air.a+.17*air.g+.077*air.b);
        float coreMass=extinction*(1.-(upper?.569:.857)*min(1.,entering))*(1.-(upper?.868:.879)*edge*forward)*.0386;
        float blown= .00782*wake;
        float curl=entering*(upper?.00994:.00883);
        float tau=(coreMass+blown+curl)*(2.*(i+offset)+4.4)*(maxD/1201.2);
        float weight=(1.-exp(-tau))*transmission;
        float sky=ramp(-.84,.945,(p.y-centre.y)/radii.y);
        float top=.19+.86*sky;
        float shade=exp(-1.751*sunward.r-.624*air.r);
        float light=.442+.499*air.a+.411*air.g+.123*air.b;
        float4 wisps=a.vol.sample(tile3,.0076*(p-centre)+.873);
        light=mix(light,.393+.86*wisps.g+.412*wisps.r,.38);
        float3 core=mix(float3(.065,.101,.131),float3(.217,.281,.336),top);
        core+=float3(.095,.096,.093)*(fwd+.383*mu+.45);
        float3 rim=float3(.782,.674,.543)*(shade+.034)*(.61+.19*top+.54*fwd);
        float cumulusLight=a.vol.sample(tile3,(eye-centre)*.0027+float3(.13,.84,.399)+.254*d).r;
        float3 color=(core+rim)*light*(.533+.945*cumulusLight);
        float3 shadeColor=color*(.902-.248*extinction);
        float reach=edge*(.64+.36*forward);
        float3 bounced=float3(.313,.336,.342)*(.621+.31*air.a+.36*air.b+.29*air.g);
        shadeColor+=bounced*(.156+.947*reach);
        float3 broadLight=float3(.477,.503,.518)*(.891+.123*air.a);
        shadeColor=mix(shadeColor,broadLight,reach*.4);
        if(wake>.0){
            float sh=.70+.323*wisps.g+.284*air.b+.172*air.a;
            float3 curlLight=float3(.347,.393,.428)*sh+
                float3(.142,.13,.099)*(.68*fwd+.32*pow(saturate(mu),64.));
            shadeColor=mix(shadeColor,curlLight,blown/max(.000001,blown+coreMass));
        }
        if(entering>.0){
            float sh=.69+.213*wisps.r+.191*air.g+.201*air.b;
            float3 windLight=(upper?float3(.214,.283,.346):float3(.31,.367,.415))*sh+
                float3(.114,.101,.079)*(.54*fwd+.46*pow(saturate(mu),54.));
            shadeColor=mix(shadeColor,windLight,curl/max(.000001,blown+coreMass+curl));
        }
        if(upper && q.f>3461.f && q.f<3503.f) {
            // Crests and pockets in the upper bank scatter different amounts
            // of light. The wind shears them downhill along the leeward face.
            // Accumulate in the existing optical integral; no extra opacity.
            float3 rel=p-centre;
            float3 uv=float3(rel.x,.808*rel.y+.59*rel.z,.808*rel.z-.59*rel.y);
            float4 cell=a.vol.sample(tile3,uv*float3(.00184,.00381,.00097)+float3(.814,.421,.199));
            float4 trace=a.vol.sample(tile3,uv*float3(.00397,.0051,.0026)+.157*cell.gar+.17);
            float detail=.741*(cell.a-.5)+.461*(trace.g-.5)+.327*(trace.a-.5)+.228*(wisps.b-.5);
            float crest=ramp(-.139,.225,detail+.107*(air.g-.5));
            float penumbra=ramp(.061,-.249,detail+.082*(air.a-.5));
            float3 softKey=float3(.152,.130,.096)*0.970f*crest;
            float3 fill=shadeColor*(.176*penumbra-.141*detail);
            float blend=win(q.f,3461.,3475.,3487.,3497.)*ramp(4.,49.,t);
            float4 ribbons=a.vol.sample(tile3,uv*float3(.0071,.00625,.00144)+.146*cell.arb);
            float crenel=.571*(ribbons.r-.46)+.372*(trace.a-.51)+.62*(cell.g-.5)+.231*(wisps.b-.5);
            float glint=ramp(.037,.305,crenel)-ramp(-.019,-.245,crenel);
            float3 ridges=shadeColor*(.321*glint+.132*detail);
            shadeColor+=blend*(1.050f*(softKey-fill)+0.740f*ridges);
        }
        outColor+=shadeColor*weight;
        transmission-=weight;
    }
    return mix(c,c*transmission+outColor,atm*ramp(.83,2.17,dist));
}

float3 insideBank(float3 c,float dist,float3 eye,float3 d,float3 sun,Frame q,Assets a,float2 seed){
    if(dist<.83 || q.f<3461. || q.f>3541.9) return c;
    // Both media coexist on oblique, side and rearward rays. Rays looking
    // back at the previous layer can still reach it from the next one.
    if(q.f<3523.)c=traverseBank(true,c,dist,eye,d,sun,q,a,seed);
    if(q.f>=3501.)c=traverseBank(false,c,dist,eye,d,sun,q,a,seed);
    return c;
}
// A moving wave field at world scale. The same height evaluator drives intersections,
// crests and short-wave normals. Very distant detail is filtered by ray footprint.
float waves(float2 q,float time,Assets a,float fp){
    float t=time-159.f;
    float4 swell=a.vol.sample(tile3,float3((q+float2(.34,-1.73)*t)*.00434,.025*t));
    float4 curl=a.vol.sample(tile3,float3((q+float2(-.22,-.68)*t)*.017,.345+.014*t));
    float4 front=a.vol.sample(tile3,float3(q*.00376+float2(.0012,-.003)*t,.161+.017*t));
    float2 st=q+float2(swell.g-.5,curl.r-.5)*float2(2.39,1.12);
    st+=float2(6.8,4.7)*(front.rb-.5)+float2(4.23,2.91)*(swell.ra-.5);
    float4 phase=float4(.417*st.x+.57*st.y+1.81*t,-.783*st.x+.37*st.y+2.26*t,.61*st.x+1.16*st.y+2.81*t,-.4*st.x+1.73*st.y+3.65*t);
    phase+=float4(3.76,4.8,4.09,5.86)*(front.garb-.5)+1.26*(curl.bggr-.5);
    float4 sw=sin(phase);
    float h=dot(sw,float4(.119,.081,.046,.039))+dot(sw*sw-.5,float4(.041,.026,.021,.013));
    h+=dot(swell-.5,float4(.352,.171,.072,.06))+dot(curl-.5,float4(.179,.112,.047,.051));
    if(fp<.54){
        float4 rip=a.vol.sample(tile3,float3(st*.046+float2(.028,-.082)*t,.047*t));
        h+=ramp(.54,.047,fp)*dot(rip-.5,float4(.113,.047,.026,.029));
        if(fp<.108){
            float4 tiny=a.vol.sample(tile3,float3(st*.189+float2(-.064,-.121)*t,.176*t));
            h+=ramp(.108,.008,fp)*dot(tiny-.5,float4(.038,.016,.011,.006));
        }
    }
    return h;
}
float3 ocean(float3 o,float3 d,float3 sun,float sea,Geo set,Geo actor,Assets a,constant Params& p){
    Frame q=p.q;
    float t=q.t,dt=t-158.1;
    float dist=sea;
    float2 x=o.xz+d.xz*dist;
    float fp=max(.0005f,sea*TWO/p.w);
    // Resolve the first visible crest before refining the ray-height root. This gives
    // shape to silhouettes at eye level instead of shading a perfectly flat sheet.
    if(sea<216.&&o.y<57.){
        float k=ramp(216.,71.,sea);
        float nearV=(o.y-.568)/max(.0001f,-d.y),farV=(o.y+.519)/max(.0001f,-d.y);
        float dl=(farV-nearV)*.10;
        float lo=nearV,hi=farV;
        bool found=false;
        for(int it=1;it<=10;it++){
            float z=nearV+dl*float(it);
            if(o.y+z*d.y<waves(o.xz+d.xz*z,t,a,fp)){
                hi=z;lo=z-dl;found=true;break;
            }
        }
        if(found){
            for(int it=0;it<5;it++){
                float z=(hi+lo)*.5f;
                if(o.y+z*d.y<waves(o.xz+d.xz*z,t,a,fp))hi=z;else lo=z;
            }
            dist=mix(sea,(hi+lo)*.5f,k);
        }
        x=o.xz+d.xz*dist;
    }
    float e=clamp(.0041+fp*.51,.006f,.59f);
    float h=waves(x,t,a,fp);
    float y0=waves(x+float2(0,e),t,a,fp),y1=waves(x+float2(e,0),t,a,fp);
    float2 m=float2(y1-h,y0-h)/e;
    float4 wind=a.vol.sample(tile3,float3(x*float2(.31,.57)+float2(.34,-.2)*dt,.294*dt));
    float4 ruffle=a.vol.sample(tile3,float3(x*float2(.043,.119)+float2(.07,-.091)*dt,.079*dt));
    m+=(wind.ra-.5)*.315*ramp(.078,.008,fp);
    m+=((ruffle.ab-.5)*float2(.146,.222)+(ruffle.gr-.5)*.091)*ramp(.37,.026,fp);
    float3 N=normalize(float3(-m.x,1.,-m.y));
    float3 refl=reflect(d,N);float facing=saturate(-dot(d,N));
    float fresnel=.026+.971*pow(1.-facing,5.);
    float2 envUV=pano(float3(refl.x,abs(refl.y),refl.z));
    envUV.x+=.338-q.az/TWO;envUV.y-=.054*ramp(.51,.39,envUV.y);
    float3 env=from709(wrapPhoto(envUV,4,a,1.45));
    float3 tint=mix(float3(.0012,.0097,.0107),float3(.0057,.037,.034),saturate(.32+1.53*h+.39*m.y));
    float transmission=ramp(.1,.48,h)*(.21+.82*pow(saturate(dot(sun,d)),4.1));
    float3 c=mix(tint,.68*env,fresnel*.89);
    c+=float3(.002,.037,.03)*transmission;
    float mixRough=ramp(.021,.357,fp);
    float glint=pow(saturate(dot(N,normalize(sun-d))),mix(284.,106.,mixRough))*mix(.876,.39,mixRough);
    glint+=pow(saturate(dot(refl,sun)),mix(2887.,711.,mixRough))*mix(4.27,1.12,mixRough);
    c+=float3(1.,.853,.684)*glint*(.48+.30*N.y)*(.44+.86*ruffle.r)*(.53+.47*ramp(.146,.016,fp));
    float2 uv=x*1.46+float2(.41*dt,dt*.23);
    float fizz=fb(uv)+.147*noise(uv*7.6)+.16*(wind.b-.44);
    float breaker=ramp(.34,.555,h+.137*fizz+.134*m.y);
    float foam=breaker*ramp(.371,.703,fizz+.27*breaker);
    float behind=o.z-x.y;
    float track=26.*sin(x.y*.005);
    float across=abs(x.x-track);
    float trail=ramp(.3,3.1,behind)*ramp(374.,47.,behind)*ramp(594.,736.,x.y);
    float swirl=sin(.053*behind+11.*wind.x)*.28+(fizz-.47)*2.47;
    float crest=exp(-abs(across-(behind*.238+1.33+swirl))*.9/(1.+max(.0f,behind)*.016));
    float stripe=ramp(behind*.25+2.,.4,across)*ramp(.263,.806,fizz);
    float wake=trail*(crest*1.27+stripe*.92)*ramp(.261,.751,fizz+.08);
    float shore=ramp(580.,439.,x.y)*ramp(.31,.681,fizz+.034);
    foam+=wake+shore;
    float pressure=win(q.f,3901.,3934.,4013.,4043.)*(.53+.49*win(q.f,3971.,3988.,4002.,4026.));
    // The bow wave is anchored to metres of travel. Its froth builds at
    // the fast outer edges while the centre of the V stays in shadow.
    if(pressure>.0&&sea<28.){
        float lead=behind+3.14;
        float ridge=across-(.42+.29*lead+.81*(wind.a-.5)+1.17*(fizz-.54));
        float bow=exp(-1.51*abs(ridge))*ramp(-.18,2.83,lead);
        foam+=pressure*(1.82+.69*wind.g)*bow*ramp(.289,.664,fizz+.19*wind.b);
        c*=1.-.27*pressure*bow;
    }
    float3 suds=float3(.485,.591,.608)*(.55+.76*fizz)*(.761+.31*N.y);
    c=mix(c,suds,saturate(foam));
    if(sea<381.&&blocked(set,float3(x.x,h+.096,x.y),sun,1105.))c*=float3(.41,.527,.602);
    if(sea<42.&&blocked(actor,float3(x.x,h+.096,x.y)-o,sun,28.))c*=.51;
    return c;
}
float3 spindrift(float3 color,float3 eye,float3 d,float dist,Frame q,Assets a){
    float wake=win(q.f,3889.,3914.,4031.,4048.);
    float blast=win(q.f,3972.,3992.,4004.,4028.);
    if(wake<.001||dist<1.17)return color;
    float3 outColor=0.;float sum=0.;
    float at=1.1,span=.21;
    float side=ramp(.12,.65,abs(d.x));float away=ramp(.3,-.66,d.z);
    float mask=ramp(.02,.65,away+.84*side);if(mask<.0005)return color;
    for(int k=0;k<24;k++){
        if(at>=dist||sum>.994)break;
        float3 P=eye+at*d;
        float aft=eye.z-P.z,ax=abs(P.x-26.*sin(P.z*.005));
        float awayMeter=max(0.f,aft);
        float radius=.55+awayMeter*.091+.261*blast;
        float dx=(ax-1.286-awayMeter*.267-.38*blast)/radius;
        float cap=.59+min(3.48,.295*awayMeter)+1.11*blast;
        float ht=P.y/cap;
        float envelope=exp(-.971*dx*dx)*ramp(-.64,.26,ht)*ramp(1.68,.18,ht)*ramp(-2.91,.47,aft);
        if(envelope>.004){
            float3 tex=float3(P.x*1.19,P.y-q.t*5.2,P.z+q.t*.55);
            float4 noiseA=a.vol.sample(tile3,tex*.063);
            float4 noiseB=a.vol.sample(tile3,tex*.212);
            float turbulence=(.82*noiseA.r+.69*noiseA.a+.33*noiseB.r+.46*noiseB.g-.84);
            float mass=saturate(envelope*.481+turbulence*1.23-.18)*envelope;
            float w=(1.-exp(-mass*span*.94))*(1.-sum);
            float3 scatter=float3(.415,.574,.621)*(.38+.94*noiseA.g+.23*noiseB.b+.16*saturate(ht));
            outColor+=scatter*w;sum+=w;
        }
        at+=span;span*=1.188;
    }
    return mix(color,color*(1.-sum)+outColor,.896*wake*mask);
}

// Condensation front crossing the viewpoint. The cones are ray-integrated about
// a moving axis, so looking sideways and behind reveals the wake at the same time.
float3 condensation(float3 scene,float3 d,float range,float3 light,Frame q,Assets a,float2 sampleUV){
    float f=q.f;
    float phase=win(f,3332.,3339.,3355.,3374.);
    if(phase<.001||range<.38)return scene;
    float3 axis=look(normalize(float3(-.032,.143,.989)),q);
    float3 up=normalize(UP-dot(axis,UP)*axis);
    float3 right=cross(up,axis);
    float t=f-3343.;
    float ct=dot(d,axis),st=sqrt(max(0.f,1.-ct*ct));
    float reach=5.71+.334*t+.082*t*t;
    float R=max(.917,3.65+.34*t);
    float cone=1.-ramp(-4.,15.,t);
    float tail=saturate(.56-.18*ct);
    float mu=saturate(dot(d,light));
    float3 transverse=right*dot(d,right)+up*dot(d,up);
    float3 N=normalize(transverse + .002*axis);
    float3 jitter=N*float3(.293,.191,.244)+float3(.853,.501,-.373)+axis*(.037*t);
    float4 stream=a.vol.sample(tile3,jitter);
    float radius=R*(1.+.112*(stream.g-.5)+.086*(stream.r-.5));
    float lead=3.87-.78*t-.026*t*t;
    float collar=lead-.27*R+.49*(stream.b-.57);
    // Parameter at the closest approach to the moving, ragged pressure front.
    float mid=max(0.f,dot(d,axis*collar+radius*N));
    float start=max(.31f,mid-3.91f);
    float end=min(range,mid+4.28f);
    if(end<=start)return scene;
    float jitterT=hash(sampleUV);
    float ds=(end-start)/14.0f;
    float optical=0.f,bare=0.f;
    float3 grab=float3(0);
    for(uint j=0;j<14;j++){
        float r=start+(j+.33+.34*jitterT)*ds;
        float3 pos=d*r;
        float z=r*ct,rho=r*st;
        float3 vox=pos-axis*lead-axis*(.094*t)+jitter*.101;
        float4 billow=a.vol.sample(tile3,vox*.071);
        float4 frost=a.vol.sample(tile3,vox*.216+.036*billow.rgb);
        float ripple=.872*(billow.r-.5)+.374*(frost.g-.5)+.36*(billow.a-.52);
        float s=z-(lead-.29*rho+.042*rho*rho*.081)+ripple;
        float thick=.21+.24*tail+.044*rho;
        float mist=exp(-.88*sq(s/thick));
        float inside=(rho-radius+.37*ripple)/(.34+.294*radius);
        float core=exp(-.65*inside*inside);
        float edge=exp(-26.*sq(s+.158))*exp(-.91*inside*inside);
        float density=(mist*.69+edge*.269)*core*(.419+.61*billow.b+.527*billow.a+.181*frost.r);
        float residue=ramp(.28,2.2,-s)*exp(-abs(s)*.71)*ramp(.623,.218,.44*frost.r+.56*billow.r)*core;
        float w=ds*(density+.312*residue)*phase;
        optical+=w;
        bare+=ds*edge*.061*phase*billow.g;
        grab+=w*float3(billow.b,frost.r,billow.g);
    }
    float lerpV=1.-exp(-1.577*optical);
    float3 billows=grab/max(.01f,optical);
    float3 lightBlue=float3(.316,.471,.616)*(.73+.31*tail);
    float3 silver=float3(.931,.948,.918)*(1.07+.37*stream.g+.79*pow(mu,5.));
    float3 tint=mix(lightBlue,silver,.136+.51*billows.r+.32*billows.g);
    float inside=ramp(.18,.83,ct)*win(f,3333.,3341.,3344.,3350.);
    scene*=1.-.21*inside;
    scene=mix(scene,tint*(1.+.143*inside),lerpV);
    scene+=bare*float3(.811,.986,1.16);
    return scene;
}
// Backlit sand entrained in the wake. Integrate to the first surface,
// including the occlusion of the far wall and the opening under the arch.
float3 canyonAir(float3 c,float dist,float3 eye,float3 d,float3 sun,Frame q,Assets a,float2 seed){
    float f=q.f;
    float nearDust=win(f,4315.,4330.,4355.,4384.);
    if(nearDust>.0&&dist>1.7){
        float3 p=eye+d*min(dist,53.f);
        float4 n=a.vol.sample(tile3,(p-float3(q.t,-.42*q.t,.712*q.t))*.00547);
        float veil=nearDust*ramp(-.1,.58,.43-d.y)*ramp(1.,63.,dist)*(.91+.47*n.g);
        c=mix(c,float3(.46,.368,.263),.13*veil);
    }
    if(f<4488. || f>4564.)return c;
    float amp=win(f,4488.,4510.,4545.,4564.);
    float halo=win(f,4515.,4527.,4535.,4547.);
    float glow=pow(saturate(dot(sun,d)),6.);
    float3 tint=float3(1.,.739,.456);
    if(dist<1.37){
        // Flash of warm bounced light on the gauntlets.
        return c*(1.+.24*halo*tint)+tint*halo*.018;
    }
    float3 mid=float3(-344.,26.,4273.)+float3(-.358,.263,.116)*(f-4530.);
    float3 radius=float3(85.,67.,177.);
    float3 o=(eye-mid)/radius,dp=d/radius;
    float A=dot(dp,dp),B=dot(o,dp),D=B*B-A*(dot(o,o)-1.);
    if(D<=0.)return c;
    float begin=max(1.08f,(-B-sqrt(D))/A),end=min(dist,(sqrt(D)-B)/A);
    if(end<=begin)return c;
    float ds=(end-begin)/25.;
    float j=.394+.212*hash(seed);
    float T=1.;float3 sand=0.;
    float rim=pow(saturate(dot(d,normalize(float3(-.46,.27,.875)))),5.7);
    for(int it=0;it<25;it++){
        float t=begin+ds*(it+j);
        float3 rel=eye-mid+t*d;
        float3 pos=rel/radius;
        float4 v=a.vol.sample(tile3,.0065*rel+float3(.31,.62,.45));
        float4 m=a.vol.sample(tile3,.017*rel+.21*v.gra+float3(.0,.04,-.02));
        float4 flake=a.vol.sample(tile3,.034*rel+.143*m.rga);
        float shell=length(pos+.17*(v.gbr-.5)+.092*(m.gbr-.5));
        float mass=ramp(.995,.438,shell)*ramp(.284,.87,v.r+.62*m.g+.28*flake.b-.266);
        float rho=mass*(.02+.011*flake.a)*ramp(.68,3.,t);
        // Keep suspended sand in the wash. The high, wind-torn edge
        // absorbs less light above the wash so the arch emerges gradually.
        float altitude=ramp(-.39,.23,pos.y+.19*(m.b-.5));
        float broken=ramp(.16,.77,flake.g+.254*(m.a-.5)+.23*(v.g-.5));
        float openAir=altitude*(.84+0.480f*(broken-.44));
        rho*=max(.29f,1.-0.330f*openAir-0.125f*(.42+.56*broken));
        float w=T*(1.-exp(-rho*ds));
        float shade=ramp(-.36,.72,pos.y+.36*m.r+.16*flake.g-.26*mass-.23*pos.x);
        float3 light=mix(float3(.086,.066,.053),float3(.875,.628,.394),shade);
        float edgeLight=.062+.639*rim+.183*glow;
        light+=float3(.934,.746,.49)*edgeLight*(.655+.556*shade);
        sand+=w*light*(.47+.51*v.b+.48*m.r+.13*flake.a);
        T-=w;
        if(T<.005)break;
    }
    return mix(c,T*c+sand,amp);
}

// One continuous atmospheric volume spanning the two coordinate systems.
// Samples stay fixed in metres during the rock-to-altitude edit at F4590.
float3 summitAir(float3 c,float dist,float3 eye,float3 d,float3 sun,Frame q,Assets a,float2 seed){
    if(q.f<=4565. || q.f>=4620. || dist<=.866)return c;
    if(q.scene==3.)eye+=float3(265.34,1156.,-4996.5);
    float3 anchor=float3(-17.,1581.,38.);
    float3 radius=float3(552.,486.,493.);
    float3 o=(eye-anchor)/radius,dp=d/radius;
    float A=dot(dp,dp),B=dot(o,dp),D=B*B-A*(dot(o,o)-1.);
    if(D<=0.)return c;
    float begin=max(.863f,(-B-sqrt(D))/A),end=min(dist,(sqrt(D)-B)/A);
    if(end<=begin)return c;
    float f=q.f;
    float amp=win(f,4565.,4577.,4605.,4620.);
    float dt=(end-begin)/30., T=1.;
    float j=.423+.154*hash(seed+.481);
    float3 white=0.;
    float3 light=normalize(float3(-.48,.63,.86));
    float b=pow(saturate(dot(light,d)),6.);
    for(int i=0;i<30;i++){
        float t=begin+dt*(i+j);
        float3 rel=eye+t*d-anchor;
        float3 st=rel/radius;
        float4 low=a.vol.sample(tile3,.00186*rel+float3(.87,.53,.18));
        float4 high=a.vol.sample(tile3,.00411*rel+.151*low.agr);
        float4 billow=a.vol.sample(tile3,.00871*rel+.081*high.gar);
        float3 p=st+.198*(low.bga-.5)+.107*(high.gra-.5);
        float l=length(p);
        float occ=ramp(1.,.654,l+.134*(high.r-.49)+.116*(billow.a-.46));
        float turb=.531+.383*low.r+.536*high.b+.342*billow.g;
        // Open the upwards sight lines progressively as the eye clears
        // the sunlit windward rim. Keep a broken deck in the rear hemisphere.
        float churn=.943*(low.y-.5)+.36*(high.z-.5)+.115*(billow.a-.5);
        float thin=ramp(4574.2,4593.7,f+churn*3.1)*ramp(-1.07,.381,d.y);
        float rho=.0157*occ*turb*ramp(.863,2.4,t)*exp(-3.06*thin*thin);
        float w=T*(1.-exp(-dt*rho));
        float up=ramp(-.331,.974,p.y+.317*high.r+.283*billow.r);
        float4 strand=a.vol.sample(tile3,float3(.017,.009,.012)*rel+.17*billow.bra+.072*high.gar);
        float lightness=.19+.43*up+.481*low.g+.427*high.r+.37*b+.294*billow.a;
        lightness*=.548+.564*strand.r+.256*strand.a;
        float3 curl=float3(.006,.0021,.0072)*(eye-anchor)+d*.268;
        float4 streamer=a.vol.sample(tile3,curl+.034*low.rga);
        float shade=ramp(.142,.934,.368*streamer.r+.563*streamer.g+.291*streamer.a);
        lightness*=.294+.804*shade;
        float3 scatter=mix(float3(.533,.606,.662),float3(1.01,.939,.837),up*.67+.231*b);
        white+=w*scatter*lightness;
        T-=w;
        if(T<.002)break;
    }
    return mix(c,T*c+white,amp*ramp(.867,2.7,dist));
}
float density(float3 p,Assets a,float base,float top,float seed){
    float t=(p.y-base)/(top-base);
    float3 uv=(p+float3(237.6*seed,-45.1,356.43*seed))*.000352;
    float4 v=a.vol.sample(tile3,uv);
    float4 m=a.vol.sample(tile3,uv*3.61+float3(.167,.413,.061));
    float weather=.748*v.r+.24*v.b+.119*m.r+.11*v.g-.16*m.g;
    float coverage=.518+.188*ramp(.17,1.,t)+.074*ramp(.285,0.,t);
    coverage-=.011*seed;
    float d=(weather-coverage)*5.4;
    float envelope=ramp(.0,.155,t)*ramp(1.,.59,t);
    if(seed>1.){
        // The viewer hovers inside a gap between clouds. Cumulus towers are seeded at the edge of the gap.
        float3 o=p+float3(176.,0.,263.);
        float rim=length(o.xz);
        float3 warped=o+287.*(v.gar-.5);
        float b1=length((warped-float3(968.,1880.,412.))/float3(924.,1168.,771.));
        float b2=length((warped-float3(-1192.,1758.,631.))/float3(794.,1174.,753.));
        float b3=length((warped-float3(-255.,1779.,-917.))/float3(703.,766.,665.));
        float core=1.-min(min(b1,b2),b3)+.444*(v.b-.5)+.249*(m.r-.5);
        float bank=ramp(1660.,973.,p.y)+ramp(.025,.43,core);
        float hole=ramp(240.,784.,rim)+ramp(2090.,1060.,p.y);
        float lane=ramp(1540.,622.,abs(o.x-.238*o.z))*ramp(-692.,-107.,o.z)*ramp(1450.,2180.,o.y);
        return saturate((d+.093)*.61+bank)*saturate(hole)*(1.-lane)*ramp(.0,.08,t)*ramp(.999,.78,t);
    }
    float3 w=p+float3(228.,58.,176.)*(v.gbr-.5)+61.*(m.agr-.5);
    // Keep cold air broken by irregular towers. From beneath the cloud deck
    // the same lane is visible that the camera will enter a few seconds later.
    float laneX=seed>.3?-56.+.119*(w.z-3160.):44.+.21*(w.z-1086.);
    float gap=abs(w.x-laneX);
    if(seed>.3){
        float bank=abs(w.z-3710.);
        gap=length(float2(gap+.21*(w.y-2473.)*(v.r-.5)+222.*(m.a-.48),.323*bank));
        gap+=175.*(v.b-.5)+137.*(m.r-.52);
    }
    float gate=ramp(seed>.3?414.:69.,seed>.3?1096.:397.,gap+.048*abs(w.z-(seed>.3?3570.:1102.)));
    float lightBand=ramp(.03,.45,t)*ramp(.92,.49,t);
    float push=seed>.3?1.:.721;
    float plate=saturate(d+.033*m.b+.041*(v.a-.5));
    float fine=saturate(.36*d+.41*m.r+.066*v.a-.126);
    return mix(plate,fine,.12)*envelope*(1.-push*(1.-gate)*(1.-(seed>.3?.012:.27)*lightBand));
}
float4 cumulus(float3 ro,float3 rd,float3 sun,float dist,Frame q,Assets a,float2 seed,constant Params& p){
    float sec=q.scene==4?1.:0.;
    float rise=step(3000.f,q.f);
    float base=sec>0.?630.f:rise>.5f?1390.f:983.f;
    float top=sec>0.?3470.f:rise>.5f?4230.f:2380.f;
    float riseToSpace=sec*ramp(4693.,4708.,q.f);
    float distMax=min(dist,6850.f+riseToSpace*min(105000.f,3.39f*ro.y));
    float inv=1.f/copysign(max(abs(rd.y),.000001f),rd.y);
    float y0=(base-ro.y)*inv,y1=(top-ro.y)*inv;
    float enter=max(0.f,min(y0,y1)),leave=min(distMax,max(y0,y1));
    if(enter>=leave)return float4(0.);
    float3 origin=ro-float3(q.t*.91,0.,q.t*1.57);
    float alpha=0.;float3 col=0.;
    float mu=saturate(dot(rd,sun));
    float glow=pow(mu,9.)*.478+pow(mu,86.)*.629;
    // The upper and lower cloud planes can be nearly parallel to the
    // viewing ray. Don't phase-lock depth samples to either intersection.
    // Subdivide in radial distance from the eye, with short near cells.
    // Each cell covers [B*j+A*j^2, B*(j+1)+A*(j+1)^2) metres.
    const float B=8.0f, A=.046f;
    float cell=floor(2.f*enter/(B+sqrt(B*B+4.f*A*enter)));
    float left=enter;
    // The four aperture samples occupy disjoint depth strata. Rotate the
    // strata for successive cells, with a static pixel phase across time.
    float2 pix=floor(seed);
    float scramble=fract(52.982f*fract(dot(pix,float2(.06711056f,.00583715f))));
    float phase=scramble+fract(seed.x);
    float layer=sec>0.?1.47:rise>.5f?.52:.04;
    for(int i=0;i<1600;i++){
        if(left>=leave||alpha>.99975f)break;
        float xi=fract(phase+cell*.38196601125f);
        cell+=1.f;
        float right=min(leave,cell*(B+A*cell));
        float dd=max(0.f,right-left);
        float t=left+dd*xi;
        left=max(left,right);
        float3 pos=origin+t*rd;
        float c=density(pos,a,base,top,layer);
        if(c>.00004f){
            float altitude=saturate((pos.y-base)/(top-base));
            float shade0=density(pos+sun*62.,a,base,top,layer);
            float shade1=density(pos+sun*183.,a,base,top,layer);
            float shade2=density(pos+sun*397.,a,base,top,layer);
            float shade=exp(-3.16*shade0-2.11*shade1-1.68*shade2);
            float3 light=mix(float3(.085,.125,.152),float3(.295,.387,.453),altitude);
            light*=1.-.307*c;
            float edge=(1.-c)*(1.-c);
            float3 silver=float3(1.089,.975,.825)*(shade+.031+glow*.215)*(1.043+.53*edge+glow);
            float3 scatter=mix(light+silver,float3(.267,.407,.498),ramp(1811.,7189.+riseToSpace*11057.,t)*(.642-.17*riseToSpace));
            float weight=(1.-exp(-c*dd*.0081))*(1.-alpha);
            col+=weight*scatter;alpha+=weight;
        }
    }
    return float4(col,alpha);
}
float3 primaryCloud(float3 c,float3 d,float dist,Frame q,Assets a,constant Params& p){
    // A forward cloud plate is placed on a curved atmospheric layer; its contribution fades into 3D vapour.
    if(p.cloud<0||dist<360.)return c;
    // World-space projected cloud light. The pilot turns inside it.
    float3 v=rx(ry(d,.038),.187);
    float eyeH=q.y;
    float3 center=float3(-37.,3250.,3980.);
    v=normalize(v+.000036*(float3(q.x,q.y,q.z)-center));
    // Nonlinear fisheye remap reserving full angular coverage through both poles.
    float y=v.y;
    float phase=win(q.f,3249,3293,3487,3495)*ramp(410.,1760.,eyeH)*ramp(382.,1672.,dist);
    float4 warp=a.vol.sample(tile3,d*.297f+float3(q.t*.013,0.,-.053*q.t));
    float lateral=ramp(.904,-.39,v.z);
    float gate=ramp(-.533,.504,v.z+(warp.g-.5)*.372)*phase;
    if(gate<.0001)return c;
    float2 uv=.5+float2(v.x*.432f/(1.+.17*v.z), -y*.649f*rsqrt(1.+1.057*y*y));
    uv+=(warp.ga-.5)*.066*lateral;
    uv=clamp(uv,float2(.011),float2(.989));
    float3 first=a.skyclip.sample(flatS,uv,0).rgb;
    float3 last=a.skyclip.sample(flatS,uv,1).rgb;
    float3 value=mix(first,last,p.cloud);
    float3 linear=from709(value);
    float3 grad=linear*float3(.892,.984,1.051);
    grad=mix(grad,sqrt(max(float3(.0005),c*grad)),.49*lateral);
    float cap=ramp(-.93,.13,v.y);
    float white=dot(grad,LUMA);
    float3 aerial=mix(grad,sqrt(max(float3(.000001),c*grad)),.178+.067*cap);
    float closer=ramp(3382.,3451.,q.f)*ramp(.11,.814,v.z);
    float cover=mix((.628+.323*cap)*(.78+.22*ramp(.042,.41,white)),1.f,closer);
    // Hide the glassy secondary bubble in the sky source while the
    // three-dimensional pressure front passes around both shoulders.
    return mix(c,aerial,gate*cover*(1.-.98*win(q.f,3335.,3339.,3344.,3348.)));
}
float3 atmosphere(float3 c,float dist,float3 eye,float3 d,float3 sun,Geo set,Geo actor,Assets a,constant Params& p,float2 seed,int matID){
    Frame q=p.q;float f=q.f;int sc=int(q.scene);
    float b=dot(d,sun);
    float mu=saturate(b);
    float3 h=airColor(d,sun,q);
    float absorb=sc==0?.000392:sc==1?.000391:sc==2?.000461:sc==3?.000628:.00015;
    if(sc==0)absorb*=mix(1.,.455,ramp(260.,2200.,eye.y))*(1.+.285*win(f,1256.,1291.,1487.,1594.));
    if(sc==0&&eye.y>1000.)h=mix(h,float3(.282,.448,.558),ramp(740.,2740.,eye.y)*.58);
    if(sc==3)h=float3(.201,.283,.294)+float3(.148,.126,.096)*pow(mu,6.);
    if(sc==2)h*=float3(.765,.815,.837);
    if(sc==1){
        float field=ramp(246.,1112.,dist);
        h=mix(h,float3(.19,.244,.281)+float3(.12,.103,.069)*pow(mu,6.),field);
        absorb*=.668;
    }
    if(dist<1e6){
        float transmission=exp(-absorb*max(.0f,dist-3.));
        c=mix(h,c,transmission);
    }
    if(matID==-1&&dist>1.e6)c=backdrop(c,dist,eye,d,sun,q,a,p);
    float cloudOn=sc==4?(.636+.198*ramp(4693.,4703.,f))*(1.-ramp(14500.,35100.,q.y)):0.;
    if(sc==0){
        float A=win(f,1239.,1575.,1875.,1944.)*(.109+.891*ramp(1430.,1615.,f));
        float B=win(f,3118.,3305.,3500.,3558.);
        cloudOn=max(A,B);
        // Camera height controls transmittance into the deck and back out,
        // without removing the sky sphere as an arbitrary frame is crossed.
        cloudOn=max(cloudOn,ramp(370.,1090.,eye.y));
    }
    if(sc==3)cloudOn=.53*ramp(4458.,4583.,f);
    if(sc==1)cloudOn=win(f,3524,3526,3533,3564)*.246;
    if(p.cloud>=0){
        c=primaryCloud(c,d,dist,q,a,p);
        float opaque=ramp(3380.,3445.,f);
        cloudOn*=1.-mix(.629,.988,opaque)*win(q.f,3253.,3296.,3488.,3495.)*ramp(-.27,.74-.27*opaque,d.z);
    }
    if(dist>8.&&cloudOn>.0){
        float3 start=eye;
        if(sc==0 && f>1269. && f<1632.)start.z-=900.*ramp(1270.,1462.,f);
        if(sc==1)start.y+=1267.;
        if(sc==3)start.y+=1076.;
        float4 cc=cumulus(start,d,sun,dist,q,a,seed,p);
        c=mix(c,c*(1.-cc.w)+cc.rgb,cloudOn);
    }
    // While passing through the core, expose only the lighting that will
    // surround the eye above the bank. Both frames use the exact same
    // ray and origin transform as the summit volume on exit.
    if(sc==3&&f>4573.&&dist>8.){
        Frame high=q;
        high.scene=4.;high.az=-.6632251;high.el=.3665191;
        float3 point=eye+float3(265.34,1156.,-4996.5);
        high.x=point.x;high.y=point.y;high.z=point.z;
        float3 sunlight=sunDir(high);
        float3 horizon=backdrop(sky(d,sunlight,high,a),1.e7,point,d,sunlight,high,a,p);
        float4 above=cumulus(point,d,sunlight,1.e7,high,a,seed,p);
        horizon=mix(horizon,horizon*(1.-above.w)+above.rgb,.636);
        float weight=ramp(4573.,4584.,f)*ramp(7.,59.,dist);
        c=mix(c,horizon,weight);
    }
    if(f>3523. && f<3558. && dist>1.){
        float3 flow=float3(.041,.128,-.213)*(f-3530.);
        float3 coord=d*.711+flow*.38;
        float4 nA=a.vol.sample(tile3,.54*coord+float3(.12,.48,.22));
        float4 nB=a.vol.sample(tile3,.834*coord+.17*nA.bgr);
        float soft=win(f,3523.,3527.,3529.,3558.)*ramp(.9,8.,dist);
        float alpha=ramp(.213,.99,soft*(.45+.44*nA.r+.438*nB.g));
        float3 vapor=float3(.462,.497,.516)*(.714+.39*nA.g+.303*nB.g+.18*ramp(-.814,.72,d.y));
        c=mix(c,vapor,alpha*.833);
    }
    if(f>3332.&&f<3374.){
        float opening=win(f,3332.,3340.,3347.,3362.)*ramp(.13,.91,d.z)*ramp(.21,2.1,dist);
        float ext=ramp(-.05,.77,d.y);
        c=mix(c,c*float3(.503,.672,.814)+float3(.001,.016,.023),opening*(.31+.63*ext));
        c=condensation(c,d,dist,sun,q,a,seed);
    }
    // Ground-coupled powder impulses, radiating debris, vapour halo and slipstream spray.
    if(sc==0){
        if(f>1953.7&&f<2176.){
            c=snowVortex(c,dist,eye,d,sun,a,q,seed,0);
            c=snowVortex(c,dist,eye,d,sun,a,q,seed,1);
            if(f>1976.43)c=snowVortex(c,dist,eye,d,sun,a,q,seed,2);
        }
        float blink=win(f,2804.,2827.,2890.,2914.);
        float flash=.13*win(f,1952.07,1952.32,1952.56,1953.23)+.23*win(f,1957.48,1957.87,1958.15,1959.28)+.216*win(f,1975.88,1977.94,1978.6,1982.15)+.26*win(f,1979.42,1982.11,1983.32,1992.);
        float drift=.16*win(f,1952.13,1952.64,1957.43,1959.72)+.32*win(f,1957.38,1958.21,1959.41,1966.23)+.86*win(f,1976.13,1979.42,1992.,2117.);
        float push=win(f,3140.,3234.,3239.,3252.);
        float blast=win(f,3222.,3235.,3239.,3253.);
        float burst=win(f,1268,1274,1276,1289)+win(f,1318,1323,1324,1334)+win(f,1375,1380,1384,1396)+win(f,1458.6,1462.5,1466.,1477.);
        burst*=.44;
        float dust=win(f,0.,82.,1220.,1296.)*.259;
        if(eye.z<0) dust*=ramp(16.,95.,f);
        float nearFog=flash+drift*.46+push*.41+blast+burst+dust;
        if(nearFog>0){
            float r=min(dist,8.23f);
            float3 pos=eye+d*r;
            float3 puffCoord=(pos-float3(q.t*.961,.13*q.t,.2*q.t))*.045;
            float4 puff=a.vol.sample(tile3,puffCoord);
            float height=saturate(1.-(pos.y-q.ground)*.59);
            float n=.412+.58*puff.g+.289*puff.r;
            float mist=(dust*.42*height*height+burst*(.177+.245*height+.074*ramp(.14,-.89,d.y))+drift*.241+push*.288+blast*.24)*n;
            float coverage=saturate(ramp(.0,1.35,r)*mist+(flash*.66+blast*.15)*ramp(.09,1.23,r));
            float3 ice=mix(float3(.276,.411,.531),float3(1.32,1.179,1.05),pow(mu,4.)*.59+.32*puff.b);
            ice*=(.64+.42*puff.a+flash*.45)*float3(.856,.947,.97);
            c=mix(c,ice,coverage);
        }
        if(f>1268. && f<1559.)c=launchFlour(c,eye,d,dist,sun,a,q,seed);
        if(f<248){
            bool outView=d.z>0.&&dist>max(.0f,-eye.z/max(.001f,d.z))+.67f;
            float white=win(f,10,41,117,215);
            float aperture=ramp(10.,111.,f);
            float facing=pow(saturate(d.z),11.);
            if(outView){
                c*=1.+1.86*white;
                c=mix(c,float3(3.18,2.73,2.11),white*pow(saturate(d.z),3.4)*.333);
            }
            float gap=3.46*ramp(4.,136.,f);
            float boundary=(abs(eye.x-eye.z*d.x/max(.001f,d.z))-gap);
            float gl=exp(-max(0.f,boundary)*2.98)*win(f,7.,32.,87.,145.);
            c+=float3(.14,.123,.099)*white*facing*(.13+.87*aperture);
            c+=float3(.348,.281,.193)*gl*facing;
            c+=float3(.16,.252,.316)*win(f,12,26,47,141)*exp(-abs(d.y-.042)*76.)*smoothstep(.481,1.,d.z);
        }
        // Wind-blown spindrift hugs the basin floor. A near crystal
        // cannot occlude a closer hand or continue through a rock face.
        float shelfAir=win(f,2011.,2113.,3236.,3259.)*ramp(364.,295.,eye.y);
        if(shelfAir>.0001 && dist>3.8){
            float shadow=ramp(3.8,9.2,dist)*ramp(98.,22.,dist);
            c*=mix(1.,0.914,shadow*shelfAir);
            float range=min(172.f,dist);
            float density=0.;
            if(range>5.3 && d.y<.48 && d.y>-.92){
                float3 origin=eye-float3(0.,276.5,2528.);
                float end=range-4.8;
                for(int j=0;j<5;++j){
                    float t0=4.8+end*sq((j+.48)/5.);
                    float3 v=origin+t0*d;
                    float ht=v.y+.018*v.z;
                    float exposure=exp2(-max(0.f,ht)*.538)*ramp(-3.8,-.29,ht);
                    float time=(f-2187.)*(1./23.976);
                    float3 pos=(v-float3(1.53*time,.092*time,.51*time))*float3(.0124,.049,.018);
                    float4 a0=a.vol.sample(tile3,pos*.124);
                    float4 a1=a.vol.sample(tile3,pos*.283+.035*a0.bra);
                    float4 a2=a.vol.sample(tile3,pos*.753+.04*a1.rga);
                    float dust=ramp(.274,.665,.451*a0.g+.278*a1.b+.111*a2.r+.16*a2.g);
                    float depth=2.*(j+.48)*end*.04;
                    density+=depth*exposure*(.067+.933*dust);
                }
            }
            float forward=pow(mu,5.);
            float extinction=(1.-exp(-density*.157))*0.168;
            float3 powder=mix(float3(.247,.299,.351),float3(.428,.41,.376),forward);
            float veil=ramp(46.,365.,dist)*ramp(.526,.016,abs(d.y))*0.149;
            c=mix(c,powder,saturate(extinction+veil*(.642+.358*forward))*shelfAir);
        }
        c*=1.-blink*.641;
    }
    if(sc==1){
        float dust=win(f,3572,3629,3781,3793);
        if(dist>1.5){
            float3 pos=eye+d*min(37.f,dist);
            float puff=a.vol.sample(tile3,(pos-float3(q.t*1.84,.3*q.t,0.))*.0098).g;
            float haze=dust*ramp(2.,42.,dist)*ramp(.252,-.39,d.y)*.194;
            c=mix(c,float3(.867,.652,.372),haze*(.45+.83*puff));
        }
    }
    if(sc==2)c=spindrift(c,eye,d,dist,q,a);
    if(sc==3)c=canyonAir(c,dist,eye,d,sun,q,a,seed);
    if(sc==3||sc==4)c=summitAir(c,dist,eye,d,sun,q,a,seed);
    if(sc==4 && dist>8. && q.y>3560.){
        // A single ray in the local tangent frame. The atmosphere fades
        // from dense scattering through cobalt to the actual planetary limb.
        float air=ramp(3600.,13200.,q.y);
        float3 skytop=float3(.031,.137,.317)*(.46+.54*exp(-3.4*max(0.f,d.y)))+disk(d,sun)*.64;
        float tilt=ramp(-.135,.34,d.y);
        c=mix(c,skytop,.91*air*tilt);
        if(q.y>9950.){
            float3 earth=orbit(d,sun,q,a);
            // Scatter the waning lower cloud deck on the way up. Avoid
            // turning the nadir into a flat patch in the transitional shot.
            float fading=ramp(11000.,30200.,q.y);
            c=mix(c,c*float3(.71,.85,.94),fading);
            float u=ramp(10000.,36800.-9200.*tilt,q.y);
            c=mix(c,earth,u);
        }
    }
    // Anamorphic streak follows the actual direction of the sun in the environment.
    if(mu>.31&&dist>1.5){
        if(q.f>=3250. && q.f<3542. && q.scene==0.){
            // The live cloud plate carries its own solar aureole.
            return insideBank(c,dist,eye,d,sun,q,a,seed);
        }
        // Only the unobstructed sun can generate long lens streaks.
        if(matID>=0&&dist<1.e6)return insideBank(c,dist,eye,d,sun,q,a,seed);
        float illum=sc==0?ramp(28.,153.,f):1.;
        if(sc==4)illum*=1.-ramp(4698.,4715.,f);
        if(sc==3)illum*=1.-ramp(4571.,4582.,f);
        if(sc==4)illum*=ramp(4590.,4598.,f);
        if(sc==0)illum*=1.-win(f,1943.,1956.,2061.,2181.)*.87;
        float flare=exp(-max(.0,1.-mu)*64.);
        float diff=abs(d.y-sun.y);
        float bar=pow(mu,14.)*exp(-diff*228.);
        float streak=pow(mu,5.)*exp(-abs(d.y-sun.y-.028)*352.);
        float glare=(.016*pow(mu,5.)+.059*flare);
        float3 hot=float3(1.,.736,.407);
        if(q.scene==0&&f<3210.&&mu>.956){
            float heat=exp(-max(.0,1.-mu)*151.3);
            c+=hot*heat*(.196+.45*exp(-max(.0,1.-mu)*2300.))*illum*ramp(65.,212.,dist);
        }
        c+=hot*glare*illum;
        c+=float3(.058,.093,.168)*illum*(bar+.27*streak);
        if(sc==0&&f<3253.){
            float vision=win(f,225.,275.,380.,503.)*.429+win(f,876.,1045.,1170.,1296.)*.372+
                         win(f,2320.,2493.,2811.,3024.)*.848;
            if(vision>.0&&mu>.69){
                float source=dot(d,sun);
                float golden=exp(-61.2*max(.0,1.-source))+1.728*exp(-432.8*max(.0,1.-source));
                float lens=exp(-diff*185.)*pow(mu,8.);
                float thin=exp(-abs(d.y-sun.y+.0088)*380.)*pow(mu,10.);
                float cold=exp(-abs(d.y-sun.y+.096)*157.)*pow(mu,4.);
                float eyeLine=ramp(39.,520.,dist);
                c+=(float3(1.07,1.022,.958)*golden*.636+float3(.164,.145,.209)*lens+
                     float3(.367,.165,.119)*thin+.074*float3(.272,.44,1.)*cold)*vision*eyeLine;
            }
        }
    }
    return insideBank(c,dist,eye,d,sun,q,a,seed);
}

float3 trace(float3 ro,float3 d,Geo set,Geo actor,Assets a,constant Params& p,float2 seed,thread float& drift){
    Frame q=p.q;float3 sun=sunDir(q);
    int sc=int(q.scene);
    if(p.pass==1)return sky(d,sun,q,a);
    float sea=sc==2&&d.y<-.0001f?-ro.y/d.y:1e8f;
    float3 c=0;
    float dist=1e7;int matID=-1;
    Hit dyn=intersectScene(actor,float3(0),d,.022,655.f);
    Hit geo=intersectScene(set,ro,d,.026f,min(22600.f,min(sea,dyn.distance)+.00001f));
    bool live=dyn.distance<geo.distance&&dyn.distance<sea;
    if(live||geo.distance<1e9){
        Surface s=live?unpack(actor,dyn,float3(0),d):unpack(set,geo,ro,d);
        dist=s.distance;matID=s.mat;
        if(live && matID>=73 && matID<=77 && dist<22. && ((q.f>=1951. && q.f<=1964.) || (q.f>=1976. && q.f<=1989.)))
            drift+=ramp(22.,1.18,dist)*((matID==75||matID==77)?1.:.42);
        if(p.pass==2)return float3(fmod(s.mat*.25f,.9f),fmod(s.mat*.32f,.8f),fmod(s.mat*.13f,1.f));
        if(p.pass==3)return .5f+.5f*s.N;
        if(p.white>.1f) c=clay(s,ro,d,sun,set,actor,a,p,live);
        else if(sc==1&&(!live||s.mat>=65))c=prairieLight(s,ro,d,sun,set,actor,a,p,live);
        else if(!live&&s.mat>=5&&s.mat<=8&&sc==0)c=impactRadiance(s,ro,d,sun,set,actor,a,p);
        else if(sc==2&&!live)c=coastRadiance(s,ro,d,sun,set,actor,a,p);
        else if(sc==3&&!live)c=ravineRadiance(s,ro,d,sun,set,actor,a,p);
        else if(sc==0&&live&&s.mat==78){
            s.mat=1;s.p+=ro;matID=1;
            c=land(s,ro,d,sun,set,actor,a,p);
        }
        else if(sc==0&&live&&s.mat>=73&&s.mat<=77)c=fractureLight(s,ro,d,sun,set,actor,a,p);
        else if(sc==2&&live&&s.mat==79){
            float3 l=normalize(sun-d);
            float gleam=pow(saturate(dot(l,s.N)),64.);
            float trans=pow(saturate(dot(sun,d)),6.);
            float halo=.21+.349*s.aux+.25*pow(1.-saturate(-dot(d,s.N)),3.);
            c=halo*float3(.762,.91,1.)+float3(1.09,1.04,.98)*(gleam*1.34+.64*trans);
        }
        else if(live)c=performer(s,ro,d,sun,set,actor,a,p);
        else{
            c=land(s,ro,d,sun,set,actor,a,p);
            if(sc==0 && (s.mat==1 || s.mat==2) && q.f>1987. && q.f<3266.
                && abs(s.p.x)>26. && abs(s.p.z-2528.75)<342. && dist<580.)
                c=windwardSnow(c,s,ro,d,sun,set,actor,a,p);
        }
    }else if(sc==5)c=orbit(d,sun,q,a);
    else if(sea<12500.f){dist=sea;c=ocean(ro,d,sun,sea,set,actor,a,p);}
    else c=sky(d,sun,q,a);
    if(p.pass==4)return float3(1.-exp(-dist*.5f));
    // Store inverse background depth separately from the near-eye arms.
    // The second pass integrates translational and rotational screen velocity.
    bool action=(sc==3 || sc==2 || sc==1 || (q.f>=1263. && q.f<=1580.));
    if(action && (!live || (matID>=60 && matID!=78))){
        drift+=max(.000043f,1.f/max(1.13f,dist));
    }
    if(sc!=5)c=atmosphere(c,dist,ro,d,sun,set,actor,a,p,seed,matID);
    if(sc==1)c=prairieDust(c,dist,ro,d,sun,a,q);
    return c;
}
kernel void render(primitive_acceleration_structure env [[buffer(0)]],primitive_acceleration_structure body [[buffer(1)]],
    device const Vertex* ev [[buffer(2)]],device const uint* ei [[buffer(3)]],
    device const Vertex* bv [[buffer(4)]],device const uint* bi [[buffer(5)]],
    constant Params& p [[buffer(6)]],device uchar4* dst [[buffer(7)]],constant float4& motion [[buffer(8)]],
    texture2d_array<float> maps [[texture(0)]],texture2d_array<half> skies [[texture(1)]],
    texture3d<float> vol [[texture(2)]],texture2d<float> sub [[texture(3)]],
    texture2d_array<float> film [[texture(4)]],texture2d_array<float> earth [[texture(5)]],
    texture2d_array<float> clouds [[texture(6)]],texture2d_array<float> photos [[texture(7)]],texture2d<half,access::write> negative [[texture(12)]],uint2 ij [[thread_position_in_grid]]){
    if(ij.x>=p.w||ij.y>=p.h)return;
    Frame q=p.q;float3 ro=float3(q.x,q.y,q.z);
    Assets a={maps,skies,vol,sub,film,earth,clouds,photos};
    Geo set={env,ev,ei},actor={body,bv,bi};
    float2 dim=float2(p.w,p.h);
    float3 pixel=0;float drift=0.;
    float jit=hash(float2(ij)+.526);
    for(uint i=0;i<p.spp;i++){
        float u=(float(i)+.16f+.68f*fract(jit+float(i)*.6180339))/p.spp;
        float2 off=float2(.5);
        if(p.spp==2)off=i==0?float2(.248,.30):float2(.752,.70);
        if(p.spp==4)off=float2(.125+.25*i,.125+.25*((2*i+(i>>1)+1)%4));
        if(p.spp==3||p.spp>4)off=fract(float2(.75487766,.56984029)*(float(i)+.5));
        float3 d=look(sphereRay(float2(ij)+off,dim),q);
        
        float shutter=min(p.shutter,q.scene==1?.055f:q.scene==2?.058f:q.scene==3?.058f:.39f);
        shutter*=1.-.822*win(q.f,1262.,1268.,1548.,1578.);
        shutter*=1.-.518*win(q.f,1949.5,1952.,1959.8,1965.);
        shutter*=1.-.55*win(q.f,1972.,1975.,1981.,1989.);
        float3 eye=ro+(u-.5)*shutter*motion.xyz;
        pixel+=trace(eye,d,set,actor,a,p,float2(ij)+off,drift);
    }
    negative.write(half4(half3(clamp(pixel/float(p.spp),0.,32.)),half(drift/float(p.spp))),ij);
}
// Angular exposure, halation and print grain on the full sphere, before subtitles.
// The samplers wrap along longitude only, with no edge vignette or face borders.
float3 filmScan(texture2d<half> neg,float2 uv,float lod){
    return float3(neg.sample(planetS,uv,level(lod)).rgb);
}
float3 gradePrint(float3 raw,float3 local,float3 spread,float3 ambient,float3 d,constant Params& p){
    float index=p.q.scene,frame=p.q.f;
    float3 light=raw;
    // A small positive MTF correction at normal edges only. Highlights roll into
    // a gentle wide shoulder with no hard threshold.
    float L=dot(raw,LUMA),Lo=dot(local,LUMA),Lh=dot(spread,LUMA),La=dot(ambient,LUMA);
    float midtone=ramp(.003,.065,L)*ramp(1.37,.42,L);
    light+=clamp(raw-local,-.032,.032)*.126*midtone;
    float3 broad=.58*spread+.42*ambient;
    float3 halo=max(float3(0),broad-.65*raw);
    float gain=.049+.138*ramp(.33,1.46,Lh)+.043*ramp(.34,1.13,La);
    gain*=1.-.67*ramp(.57,.99,abs(d.y));
    light+=halo*gain*float3(1.034,.969,.928);
    light+=float3(.019,.0067,.0042)*max(0.f,Lh-1.18f*L)*ramp(.31,1.82,Lh);
    float3 balance=float3(1.);
    float expEV=0.;
    if(index==0){
        float takeoff=win(frame,1270.,1480.,1938.,1990.);
        float scatter=win(frame,1460.,1574.,1905.,1954.);
        float home=1.-ramp(48.,203.,frame);
        float blast=ramp(3214.,3261.,frame);
        expEV=-.34-.19*home-.365*takeoff-.20*scatter+.13*blast;
        // Negative density is matched over whole actions, not over cuts
        // between external views or changing amounts of the costume.
        expEV+=.64*(1.-ramp(18.,81.,frame))-.24*win(frame,67.,126.,169.,231.);
        expEV-=.15*win(frame,225.,372.,825.,934.);
        expEV+=.119*win(frame,904.,962.,1117.,1255.);
        expEV-=.324*win(frame,1467.,1504.,1830.,1871.);
        expEV+=.212*win(frame,1854.,1902.,1910.,1926.);
        expEV-=.163*win(frame,1927.,1941.,1950.,1953.);
        expEV-=.205*win(frame,1958.,1963.,1994.,2072.);
        expEV+=.111*win(frame,2224.,2312.,2916.,2969.);
        expEV-=.22*win(frame,2934.,2994.,3206.,3231.);
        expEV-=.523*win(frame,3210.,3225.,3248.,3266.);
        expEV-=.204*win(frame,3262.,3287.,3430.,3473.);
        expEV-=.282*win(frame,3473.,3496.,3520.,3541.);
        expEV-=.172*win(frame,215.,466.,1220.,1287.);
        expEV-=.434*win(frame,1555.,1624.,1832.,1912.);
        expEV-=.134*win(frame,1975.,1981.,2038.,2145.);
        expEV-=.25*win(frame,3225.,3250.,3270.,3316.);
        expEV-=.251*win(frame,3364.,3377.,3456.,3481.);
        balance=mix(float3(.894,.985,1.016),float3(.827,.97,1.037),scatter);
        balance=mix(balance,float3(.923,1.013,1.021),win(frame,1948.,1952.,1959.,1967.));
        balance=mix(balance,float3(.962,1.009,.926),win(frame,873.,953.,1176.,1260.));
        balance=mix(balance,float3(.952,.982,.918),win(frame,1524.,1636.,1841.,1891.));
        balance=mix(balance,float3(.928,.994,.937),win(frame,1963.,2082.,2940.,3012.));
        balance=mix(balance,float3(.919,.978,.897),win(frame,2941.,3051.,3199.,3241.));
        balance=mix(balance,float3(.862,1.033,1.062),ramp(3249.,3311.,frame));
    }else if(index==1){
        float join=ramp(3525.,3547.,frame);
        expEV=mix(-.445,-.745,join);balance=mix(float3(.862,1.033,1.062),float3(.978,.987,.958),join);
    }else if(index==2){
        expEV=-.681-.253*win(frame,3792.,3794.,3892.,3940.);balance=float3(.835,1.011,.961);
    }else if(index==3){
        expEV=-.277-.274*win(frame,4520.,4554.,4567.,4587.);
        expEV+=.17*win(frame,4100.,4114.,4143.,4162.)+.26*win(frame,4497.,4510.,4519.,4530.);balance=float3(1.057,1.007,.923);
    }else if(index==4){
        expEV=-.851;balance=float3(1.018,1.,.974);
    }else{
        expEV=.137;balance=float3(.895,1.044,1.075);
    }
    if(frame>=4570.&&frame<=4607.){
        float rise=ramp(4570.,4607.,frame);
        expEV=mix(-.441,-.851,rise)+.135*win(frame,4570.,4580.,4586.,4598.);
        balance=mix(float3(1.057,1.007,.923),float3(1.018,1.,.974),rise);
    }
    if(index==4){
        float depart=ramp(4698.,4719.,frame);
        balance=mix(balance,float3(.895,1.044,1.075),depart);
        expEV=mix(expEV,.137,depart);
    }
    float3 c=filmic(max(float3(0),light)*balance*exp2(expEV));
    float lum=dot(c,LUMA);
    float high=ramp(.47,1.,lum),dark=ramp(.41,.009,lum);
    float sat=index==0?.917:index==2?.904:index==5?.981:.941;
    if(index==0){
        // Desaturate the polar light without greying out the red wool
        // and the gold inlay in the bottom portion of the sphere.
        float neutral=ramp(.321,.117,max(c.r,max(c.g,c.b))-min(c.r,min(c.g,c.b)));
        sat-=neutral*(.105+.053*win(frame,2034.,2109.,3192.,3270.));
        float glacial=win(frame,1867.,1929.,2110.,2204.);
        c+=float3(-.023,.008,.002)*neutral*glacial*ramp(.004,.121,lum);
    }
    c=mix(float3(lum),c,sat);
    // A cool black point and restrained warm highlights, with the outer-space
    // blacks kept neutral. Preserve original contrast on the text pass.
    float die=index==5?.324:1.;
    float3 shadows=float3(-.013,.0049,.0125)*dark*(1.-dark*.39);
    float3 lights=float3(.016,.002,-.018)*high;
    c+=(lights+shadows)*die;
    c+=.172*(lum-.49)*ramp(.0,.28,lum)*ramp(1.,.739,lum);
    if(index==0||index==2||index==3){
        float shade=ramp(.012,.146,lum)*ramp(.57,.219,lum);
        c-=shade*float3(.018,.016,.021);
        c+=float3(.003,.007,.002)*ramp(.387,.72,lum);
    }
    c=c*(1.-.093*dark*die)+float3(.0042,.0052,.0058)*die;
    return clamp(c,0.,1.);
}
kernel void develop(texture2d<half> negative [[texture(0)]],texture2d<float> labels [[texture(1)]],
        constant Params& p [[buffer(0)]],device uchar4* dest [[buffer(1)]],constant float4 *camera [[buffer(2)]],uint2 ij [[thread_position_in_grid]]){
    if(ij.x>=p.w||ij.y>=p.h)return;
    float2 pix=float2(ij)+.5,dim=float2(p.w,p.h);
    float2 uv=pix/dim;
    float3 d=sphereRay(pix,dim);
    float3 raw=float3(negative.read(ij).rgb);
    Frame q=p.q;
    bool active=q.scene==3||q.scene==1||q.scene==2||(q.f>=1263. && q.f<=1580.);
    if(active && p.white<.1 && p.pass==0){
        float invD=float(negative.read(ij).a);
        if(invD>1.e-6){
            float3 shift=unlook(camera[0].xyz,q)*invD;
            float3 velocity=d*dot(d,shift)-shift;
            Frame ahead=q;
            ahead.yaw+=camera[1].x;ahead.pitch+=camera[1].y;ahead.roll+=camera[1].z;
            Frame behind=q;
            behind.yaw-=camera[1].x;behind.pitch-=camera[1].y;behind.roll-=camera[1].z;
            float3 world=look(d,q);
            float3 angular=.5*(unlook(world,ahead)-unlook(world,behind));
            float weight=q.scene==2?.175:q.scene==1?.193:q.scene==3?.232:.185;
            weight+=-.027*win(q.f,4102.,4111.,4143.,4154.)+.012*win(q.f,4311.,4321.,4338.,4344.);
            weight+=-.029*win(q.f,4500.,4515.,4534.,4543.)+.039*win(q.f,4564.,4569.,4576.,4587.);
            float3 flow=(velocity+angular)*(.5*min(weight,p.shutter+.054));
            float maxTrail=q.scene==2?.081f:q.scene==1?.097f:q.scene==3?.108f:.097f;
            float theta=length(flow);flow*=min(1.f,maxTrail/max(.000001f,theta));
            float width=min(theta,maxTrail)*p.w/TWO;
            if(width>.393){
                int samples=clamp(2+int(width*1.07f),3,21);
                float lod=clamp(log2(width/samples*.904f),.0f,1.61f);
                float3 sum=raw;float count=1.;
                float scatter=(hash((pix+.351)*1.617)-.5)*.914;
                for(int j=1;j<=samples;j++){
                    float dt=(float(j)-.273+scatter*.463)/float(samples);
                    float strength=1.-.56*dt*dt;
                    float2 u0=pano(normalize(d-flow*dt));
                    float2 u1=pano(normalize(d+flow*dt));
                    float4 a0=float4(negative.sample(planetS,u0,level(lod)));
                    float4 a1=float4(negative.sample(planetS,u1,level(lod)));
                    float w0=strength*ramp(.03,.73,a0.a/invD);
                    float w1=strength*ramp(.03,.73,a1.a/invD);
                    sum+=w0*a0.rgb+w1*a1.rgb;count+=w0+w1;
                }
                raw=mix(raw,sum/count,ramp(.392,1.63,width));
            }
        }
    }
    // Integrate the nearby debris along projected motion, wrapping the
    // longitude. Forearms and fingers have zero shutter mask.
    if(((q.f>=1951. && q.f<=1964.) || (q.f>=1976. && q.f<=1989.)) && p.white<.1 && p.pass==0){
        float m=float(negative.read(ij).a);
        if(m>.005){
            float3 axis=normalize(unlook(normalize(q.f>=1976.?float3(6.,-26.,96.):float3(14.,-61.,122.)),p.q));
            float3 tangent=d*dot(d,axis)-axis;
            float3 flow=(.017+.031*m)*(tangent+.126*cross(axis,d));
            float3 acc=raw*2.;float count=2.;
            for(int i=-5;i<=5;i++){
                if(i==0)continue;
                float f=i*.20;
                float2 st=pano(normalize(d+flow*f));
                float4 pick=float4(negative.sample(planetS,st,level(.48)));
                float wt=(1.-.57*abs(f))*(.21+1.31*pick.a);
                acc+=pick.rgb*wt;count+=wt;
            }
            raw=mix(raw,acc/count,min(1.,m*1.7));
        }
    }
    float scale=log2(float(p.w)/5760.f);
    float3 local=filmScan(negative,uv,1.24);
    float3 spread=filmScan(negative,uv,4.28+scale);
    float3 ambient=filmScan(negative,uv,6.07+scale);
    float3 c=gradePrint(raw,local,spread,ambient,d,p);
    if(p.pass>0||p.white>.1)c=filmic(raw);
    float l=dot(c,LUMA);
    float2 grainUV=fract(.127892*float2(floor(p.q.f),floor(p.q.f*.413)));
    float grain=(hash(float2(ij)+grainUV*71.3)+hash(float2(ij.yx)*1.107+grainUV*301.5)-1.);
    c+=grain*(.0052+.009*ramp(.01,.27,l)*ramp(.986,.68,l));
    c=caption(c,d,p,labels);
    dest[ij.y*p.w+ij.x]=uchar4(uchar3(saturate(c.bgr)*255.+.5),255);
}

