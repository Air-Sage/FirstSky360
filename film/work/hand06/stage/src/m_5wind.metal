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
