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

