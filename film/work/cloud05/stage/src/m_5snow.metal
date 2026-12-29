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
