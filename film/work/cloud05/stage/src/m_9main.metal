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
