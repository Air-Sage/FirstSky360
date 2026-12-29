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

