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

