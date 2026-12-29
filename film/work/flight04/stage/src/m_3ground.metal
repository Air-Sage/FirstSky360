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

