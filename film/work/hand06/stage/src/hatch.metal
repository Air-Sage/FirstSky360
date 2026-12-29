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
