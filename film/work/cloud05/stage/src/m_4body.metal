// The pose cache carries undeformed skin positions in millimetres. This detail
// sticks to each joint as the fingers curl and the two hands pronate.
float skinBand(float x,float w){return exp2(-1.17*x*x/(w*w));}
float skinCrease(float d,float w){
    return skinBand(d,w)+.41*skinBand(d-1.83,w*.752)+.29*skinBand(d+2.57,w*.743);
}
struct SkinLobes {float3 diffuse,bump;float rough,spec,nail;};
SkinLobes skinMaterial(float3 u,float scale,float clench){
    float x=u.x,y=u.y,z=u.z;
    float2 g=float2(x+.73*y,z-.36*y);
    float2 st=float2(x,z);
    float pore=noise(g*2.35+.26*noise(g*.4));
    float freckle=noise(g*.67);
    float blotch=fb(g*.137+.031*st);
    float soft=fb(.034*st+.06*float2(y,-y));
    float warp=.64*(blotch-.5)+.23*(freckle-.5)+.366*sin(.52*x+.28*z);
    float openPalm=ramp(-4.,-14.,y)*ramp(98.,75.,z);
    float red=.056+blotch*.229;
    float crease=0.,vein=0.,blood=0.,nail=0.,nailRim=0.,nailWhite=0.,pressurePad=0.;
    float detail=ramp(.025,1.88,scale);
    // Carpals, pressure creases, thenar arch and the two transverse palm lines.
    if(z<96.){
        float vital=x+5.7+.0157*sq(z-33.)+.93*warp;
        float life=skinCrease(vital,.61)*ramp(5.,18.,z)*ramp(65.,56.,z);
        float a=z-63.-.196*x+.0041*x*x;
        float b=z-48.+.25*x+.0017*x*x;
        float heart=skinCrease(a+warp,.55)*ramp(-31.,-7.,x);
        float head=skinCrease(b+warp,.62)*ramp(-31.,-16.,x)*ramp(33.,9.,x);
        float wrist=skinCrease(z-5.6-.08*x+warp,.59)+.67*skinCrease(z-1.05-.04*x+warp,.51);
        float fine=skinBand(z-36.+.81*x+warp,.45)*ramp(4.,-4.,x)+skinBand(z-22.-.61*x+warp,.4)*ramp(0.,5.,x);
        float stress=skinCrease(z-28.-.36*x+.013*x*x+.53*warp,.39)*ramp(9.,23.,x);
        float ridge=skinCrease(x-2.+.32*z+2.19*sin(.124*z)+.51*warp,.39)*ramp(6.,21.,z)*ramp(64.,37.,z);
        float heel=skinCrease(x-18.+.93*z+.43*warp,.47)*ramp(19.,8.,z);
        crease+=openPalm*(.81*life+.89*heart+.89*head+.58*wrist+.53*fine+.46*stress+.43*ridge+.36*heel);
        red+=openPalm*(.155+.54*skinBand(x-24.,17.)+.45*skinBand(x+24.,18.))*ramp(-5.,21.,z);
        float web=skinBand(x+35.-.126*(z-26.),4.7)*skinBand(z-49.,17.);
        float pad=skinBand(x+28.-.167*z,8.8)*skinBand(z-21.,13.);
        red+=.21*web+.198*pad;
        crease+=.61*skinCrease(z-21.6+.62*x+warp,.51)*ramp(8.,-22.,x)*ramp(-2.,-17.,y);
        float veinA=x+11.5-.388*max(0.,z-18.)+2.71*sin(.134*z+1.4);
        float veinB=x-11.4-.17*z+1.68*sin(.217*z-.44);
        float veinC=x+17.9-.149*(z-43.)+2.24*sin(.156*z+1.1);
        vein=(skinBand(veinA,2.03)+.79*skinBand(veinB,1.93)+.67*skinBand(veinC,1.76)*ramp(23.,41.,z));
        float branch=skinBand(x-21.+.281*(z-52.)+.91*sin(z*.27),1.82)*ramp(35.,49.,z);
        vein=(vein+.64*branch)*ramp(3.7,16.8,y)*ramp(-8.,12.,z)*ramp(73.,51.,z);
    }
    float nx=19.,nz=-8.,r=0.;
    if(z>49.&&x> -48.2){
        int j=x< -22.45?0:x<.54?1:x<23.36?2:3;
        float cx=float4(-34.1,-10.8,12.65,33.4)[j];
        float cy=float4(4.1,6.3,4.2,-.7)[j];
        float k=float4(81.,85.,81.,72.)[j];
        float b=k+float4(42.,45.,43.,35.4)[j];
        float h=b+float4(25.,28.,26.,21.)[j];
        float tip=h+float4(21.,22.,21.,18.4)[j];
        float rad=float4(12.1,12.65,11.95,10.7)[j];
        float v=x-cx,dd=abs(v);
        float dorsal=ramp(-5.,7.,y-cy);
        float across=ramp(rad*1.057,rad*.39,dd);
        float metacarpal=skinBand(z-k,9.)*skinBand(v,8.);
        float ta=z-b+warp+.027*v*v*(1.-2.*dorsal);
        float tb=z-h+warp+.028*v*v*(1.-2.*dorsal);
        float joint=skinBand(ta,6.1)+.86*skinBand(tb,4.6);
        float pad=ramp(tip-13.,tip-4.,z);
        red+=metacarpal*(.36+.665*dorsal)+.431*joint+.463*pad;
        float pressure=skinBand(z-k-9.1,.94)*across+skinBand(ta,1.37)*across;
        float head=skinBand(v+.14*warp,6.5)*skinBand(z-k-.041*v*v,5.6);
        pressurePad=dorsal*head*(.43+.56*clench);
        red-=.117*pressure+.79*pressurePad;
        float tendon=skinBand(z-k+15.,18.)*skinBand(v+.077*(z-k)+.26*warp,3.58);
        red-=dorsal*.19*tendon;
        float folds=skinCrease(ta+2.7+.27*warp,.447)+.64*skinCrease(ta-3.8-warp,.468);
        float ridge=skinCrease(z-k-.028*v*v-1.4+.49*warp,.486);
        crease+=across*dorsal*(.282*folds+.412*ridge);
        float tiny=sin(.85*ta+1.45*sin(v*.419)+.26*warp);
        crease+=.145*(.51+.49*tiny)*joint*dorsal;
        blood=metacarpal*.42+joint*.32+pad*.39;
        crease+=across*(skinCrease(ta,.57)+.76*skinCrease(tb,.49))*(1.-.47*dorsal);
        crease+=across*(1.-dorsal)*skinCrease(z-k-9.5+warp-.018*v*v,.67);
        crease+=dorsal*metacarpal*skinBand(z-k+warp-.041*v*v,1.1)*.46;
        nx=(v+.052*(z-tip+9.))/(rad*.501);
        nz=(z-tip+9.8)/(rad*.604);
        r=dorsal;
    }else if(x< -48.2&&z>49.){
        float3 d=normalize(float3(-6.,8.,27.));
        float3 b=float3(-62.,-17.,78.);
        float3 t=normalize(float3(-.9,.36,0));
        t=normalize(t-d*dot(t,d));
        float3 l=normalize(cross(t,d));
        float h=dot(u-b,d);
        float side=dot(u-b,l),depth=dot(u-b,t);
        nx=side/7.78;nz=(h-16.25)/8.18;
        r=ramp(.5,6.,depth);
        float f=ramp(12.,4.,abs(side));
        crease+=skinCrease(h+warp-.024*side*side,.6)*f*(1.-.47*r);
        red+=skinBand(h,6.)*.51+.38*ramp(13.,26.,h);
    }
    if(r>.02){
        // Curved bed, darker cuticle and thin translucent free edge.
        float shape=pow(abs(nx)*abs(nx)*abs(nx)+sq(sq(nz)),.29);
        nail=r*ramp(1.085,.947,shape);
        nailRim=r*skinBand(shape-1.047,.077);
        nailWhite=nail*(.84*ramp(.63,.84,nz+.13*nx*nx)+.27*ramp(-.42,-.81,nz-.08*nx*nx));
        crease+=nailRim*.932;
    }
    float haze=.867+.176*soft+.137*(blotch-.5)+.112*(freckle-.5)*detail+.094*(pore-.5)*detail;
    float fineLines=.52*noise(float2(x*.426+z*.183,z*1.67+.17*x+warp))
                   +.48*noise(float2(x*1.18-.12*z,x*.093+z*.23));
    float dermis=ramp(.01,.54,detail);
    crease+=dermis*ramp(.537,.293,fineLines)*(.19+.21*ramp(-11.,17.,y));
    // Mottling and scattered pore highlights remain fixed in the relaxed pose.
    float flush=saturate((soft-.46)*1.7+(blotch-.53)*.61);
    red+=.22*flush+.19*openPalm*ramp(9.,32.,z)*ramp(65.,38.,z);
    float scar=ramp(.695,.966,freckle)*ramp(.54,.761,soft);
    float3 base=mix(float3(.412,.214,.145),float3(.402,.143,.106),saturate(red));
    base*=1.+float3(.131,.169,.154)*pressurePad;
    base+=float3(.006,.001,-.002)*(blotch+soft-1.);
    base*=haze-.105*scar-.204*crease*(.69+.31*detail);
    base*=1.-float3(.213,.061,.012)*vein;
    base*=1.-.034*ramp(.645,.816,freckle)*smoothstep(.371,.76,blotch);
    float3 nailCol=mix(float3(.478,.217,.18),float3(.648,.484,.408),nailWhite);
    base=mix(base,nailCol*(.88+.142*blotch+.061*pore),nail);
    float3 bump=(.48+.52*detail)*float3(.079*(pore-.5),.106*(freckle-.5),.087*(freckle-pore));
    bump+=.049*float3(crease,-.38*crease,.44*nailRim);
    bump+=detail*.075*float3(fineLines-.5,.5-pore,freckle-.5);
    bump*=1.-.48*nail;
    return {base,bump,mix(.486+.083*(blotch-.5)-.031*blood-.047*pressurePad,.304,nail),mix(.026,.052,nail),nail};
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
        SkinLobes skin=skinMaterial(float3(uv.x,s.aux,uv.y),p.w/(dist*5760.),q.fist);
        base=skin.diffuse;
        float skid=win(q.f,1976.3,1981.8,2045.,2112.);
        float planted=win(q.f,3033.,3044.,3227.,3241.);
        float frost=max(max(.56*skid,win(q.f,2106.,2110.,2193.,2310.)),.438*planted);
        if(frost>0.){
            float2 frostUV=float2(uv.x+.61*s.aux,uv.y-.28*s.aux);
            float seed=noise(frostUV*.421);
            float grains=ramp(.579,.832,seed)*ramp(.391,.78,noise(frostUV*.151));
            float finger=max(ramp(97.,148.,uv.y),ramp(-36.,-64.,uv.x)*ramp(37.,79.,uv.y));
            float contact=ramp(.053,.019,gapToSnow)*ramp(55.,82.,uv.y);
            float wet=frost*mix(finger,contact,planted)*(1.-.61*skid*ramp(-4.,9.,s.aux));
            base=mix(base,float3(.612,.736,.832),wet*grains*.73);
            skin.rough-=wet*.079;
        }
        rough=skin.rough;ks=skin.spec;fresnel=.016+.021*skin.nail;
        n=safeunit(n+skin.bump);
        // Thin areas take on a warm transmission tint against the snow and sun.
        float back=saturate(dot(sun,d));
        float trans=pow(back,4.)*grazing;
        light+=float3(.153,.029,.012)*trans;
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
    if(m==55){
        // A thin, warm penumbra softens the hard shadow over the extensor tendons.
        float3 U=safeunit(cross(sun,UP)),B=cross(U,sun);
        for(int j=0;j<5;j++){
            float2 k=float2(cos(2.3999*j),sin(2.3999*j))*(.071*sqrt(float(j)));
            Hit h=intersectScene(actor,origin,safeunit(sun+U*k.x+B*k.y),.00041,3.4);
            if(h.distance<3.4){
                vis-=.2;
                light+=float3(.031,.011,.0059)*exp(-h.distance*86.)*saturate(.15+.85*dot(n,sun));
            }
        }
        vis=saturate(vis);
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
        ao=m==55?aoFactor(origin,n,actor,.082,11):m==53?aoFactor(origin,n,actor,.086,5):aoFactor(origin,ng,actor,.107,6);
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
        lambert=saturate(.128+.872*dot(n,sun));
        env+=float3(.037,.016,.012)*saturate(.5+n.y);
        if(q.scene>=4){
            float outside=ramp(5500.,39500.,q.y);
            env+=float3(.023,.029,.046)*outside;
            L*=mix(float3(1.),float3(.718,.776,.859),outside);
        }
    }
    if(m==53){
        // Broad red bounce softens deep folds without removing the cast
        // shadows at the collar. The shoulder lining is opaque.
        float open=ramp(.083,.273,uv.y);
        ao=mix(ao,.213+.787*ao,open);
        env+=day*float3(.019,.008,.012)*(.66+open);
        lambert*=.936-.096*open;
    }
    if(m==55&&q.scene==0&&gapToSnow<.17){
        float press=win(q.f,3031.,3040.,3228.,3236.);
        float catchIce=rim*win(q.f,2105.,2108.,2264.,2277.);
        float contact=max(press,catchIce*.55)*ramp(.061,.017,gapToSnow);
        ao*=1.-.43*contact;
        base*=mix(float3(1.),float3(.879,.952,.994),contact);
    }
    float3 col=base*(env*ao+L*vis*lambert)+velvet*ao+light;
    col+=L*vis*min(2.67f,shine(n,sun,-d,rough,ks))*.721;
    float skyspec=pow(saturate(.56+.44*reflect(d,n).y),3.);
    col+=fresnel*float3(.378,.542,.683)*ao*(.113+skyspec+.812*grazing);
    return col;
}

