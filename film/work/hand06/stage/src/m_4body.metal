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

