// Rest coordinates are in millimetres, with +y through the back of the hand.
// The skin stays attached to the mesh when the wrist rotates or a joint curls.
float skinBand(float x,float w){return exp2(-1.17*x*x/(w*w));}
float skinCrease(float d,float w){
    return skinBand(d,w)+.27*skinBand(d-1.91,w*.71)+.18*skinBand(d+2.53,w*.68);
}
struct SkinLobes {
    float3 diffuse,bump;
    float rough,spec,nail;
};
float4 skinControls(Surface s,Frame q){
#ifdef HAND_ATTRIBUTES
    // nail coverage, local curl, local pad pressure, warmth (0.5 neutral)
    return saturate(s.hand);
#else
    // The legacy rig has no nail map. A negative mask selects the analytic bed.
    return float4(-1.,saturate(q.fist),0.,.5);
#endif
}
float skinField(float3 at){
    // Three projections prevent radial streaks on the sides of the fingers.
    float a=noise(at.xy+at.z*float2(.77,-.42));
    float b=noise(at.yz+at.x*float2(.52,.88)+float2(39.,-14.));
    float c=noise(at.zx+at.y*float2(-.49,.65)+float2(-22.,8.));
    return (a+b+c-1.5)*.568;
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
    float phase=.71*tone+.268*fleck+.24*sin(.43*x+.31*z+.09*y);
    float palm=ramp(-4.2,-14.4,y)*ramp(98.,74.,z);
    float crease=0.,vessel=0.,pressure=0.,blood=0.,redden=0.,pad=0.;
    float nx=12.,nz=-20.,mask=0.;
    if(z<98.){
        float life=skinCrease(x+6.1+.0157*sq(z-33.)+phase,.59)*ramp(5.,18.,z)*ramp(65.,55.,z);
        float upper=skinCrease(z-63.-.196*x+.0041*x*x+phase,.53)*ramp(-31.,-7.,x);
        float middle=skinCrease(z-48.+.25*x+.0017*x*x+phase,.64)*ramp(-31.,-16.,x)*ramp(33.,9.,x);
        float wrist=skinCrease(z-5.6-.08*x+phase,.59)+.57*skinCrease(z-1.05-.04*x+phase,.48);
        float ridge=skinCrease(x-2.+.32*z+2.19*sin(.124*z)+.51*phase,.39)*ramp(6.,21.,z)*ramp(64.,37.,z);
        crease+=palm*(1.22*life+1.08*upper+1.13*middle+.58*wrist+.35*ridge)*(.83+.44*curl);
        crease+=.55*skinCrease(z-21.6+.62*x+phase,.49)*ramp(8.,-22.,x)*ramp(-2.,-17.,y);
        float thenar=skinBand(x+24.-.167*z,15.)*skinBand(z-24.,24.);
        float heel=skinBand(x-25.+.075*z,12.5)*skinBand(z-32.,26.);
        float heads=skinBand(z-70.+.004*x*x,12.)*ramp(47.,29.,abs(x));
        redden+=palm*(.16+.47*thenar+.41*heel+.38*heads)*ramp(-4.,16.,z);
        float v0=x+11.5-.388*max(0.,z-18.)+2.71*sin(.134*z+1.4);
        float v1=x-11.4-.17*z+1.68*sin(.217*z-.44);
        float v2=x+17.9-.149*(z-43.)+2.24*sin(.156*z+1.1);
        vessel=skinBand(v0,2.46)+.74*skinBand(v1,2.35)+.57*skinBand(v2,2.16)*ramp(23.,41.,z);
        vessel*=ramp(3.7,16.8,y)*ramp(-8.,12.,z)*ramp(73.,51.,z)*(.72+.35*curl);
    }
    if(z>48.&&x> -48.2){
        int j=x< -22.45?0:x<.54?1:x<23.36?2:3;
        float cx=float4(-34.1,-10.8,12.65,33.4)[j];
        float cy=float4(4.1,6.3,4.2,-.7)[j];
        float k=float4(81.,85.,81.,72.)[j];
        float b=k+float4(42.,45.,43.,35.4)[j];
        float h=b+float4(25.,28.,26.,21.)[j];
        float tip=h+float4(21.,22.,21.,18.4)[j];
        float rad=float4(12.1,12.65,11.95,10.7)[j];
        float v=x-cx,dd=abs(v);
        float dorsal=ramp(-4.5,6.,y-cy);
        float across=ramp(rad*1.08,rad*.49,dd);
        float metacarpal=skinBand(z-k,10.4)*skinBand(v,9.2);
        float ta=z-b+phase+.024*v*v*(1.-2.*dorsal);
        float tb=z-h+phase+.029*v*v*(1.-2.*dorsal);
        float joint=skinBand(ta,6.5)+.84*skinBand(tb,4.8);
        pad=ramp(tip-17.,tip-5.,z);
        float head=skinBand(v+.37*phase,6.95)*skinBand(z-k-.038*v*v,6.63);
        pressure=dorsal*head*(.22+.78*curl);
        float tension=.28*curl*across*dorsal*skinBand(ta,4.3);
        float tendon=skinBand(z-k+15.,18.)*skinBand(v+.077*(z-k)+.26*phase,3.58);
        redden+=metacarpal*(.27+.57*dorsal)+across*.49*joint+.42*pad-.62*pressure-tension-.135*dorsal*tendon;
        float crown=skinCrease(ta+2.72+.21*phase,.45)+.58*skinCrease(ta-3.81-phase,.46);
        float ridge=skinCrease(z-k-.022*v*v-1.45+.52*phase,.41);
        // The back of a bent knuckle stretches while its inside folds deepen.
        crease+=across*dorsal*(.55*crown+.54*ridge+.52*skinCrease(ta,.52)+.34*skinCrease(tb,.49))*(1.-.48*curl);
        crease+=across*(1.-dorsal)*(.94*skinCrease(ta,.54)+.78*skinCrease(tb,.49)+skinCrease(z-k-9.5+phase-.018*v*v,.67))*(.86+.43*curl);
        blood=metacarpal*.38+joint*.41+pad*.34;
        nx=(v+.052*(z-tip+9.))/(rad*.50);
        nz=(z-tip+9.8)/(rad*.594);
        mask=dorsal;
    }else if(x<=-48.2&&z>48.){
        float3 d=normalize(float3(-6.,8.,27.)),b=float3(-62.,-17.,78.);
        float3 t=normalize(float3(-.9,.36,0));
        t=normalize(t-d*dot(t,d));
        float3 l=normalize(cross(t,d));
        float h=dot(u-b,d),side=dot(u-b,l),depth=dot(u-b,t);
        nx=side/7.78;nz=(h-16.25)/8.18;
        mask=ramp(.5,6.,depth);
        pad=ramp(12.,25.,h);
        crease+=skinCrease(h+phase-.024*side*side,.57)*ramp(12.,4.,abs(side))*(1.-.56*mask);
        redden+=skinBand(h,6.3)*.39+.38*pad;
    }
    // Flatten the nail's free edge and round the base at the cuticle.
    float shape=pow(abs(nx)*abs(nx)*abs(nx)+sq(sq(nz)),.29);
    float nail=hand.x<0.?mask*ramp(1.055,.956,shape):hand.x;
    float rim=hand.x<0.?mask*skinBand(shape-1.061,.091):4.*nail*(1.-nail);
    float white=ramp(.715,.902,nz+.096*nx*nx);
    float moon=.26*ramp(-.42,-.83,nz-.134*nx*nx);
    float nailLoad=load*ramp(-.39,.84,nz);
    float pink=.23+.24*redden+.056*tone+.062*region+.19*warm-.19*load*pad;
    float3 base=mix(float3(.462,.277,.202),float3(.447,.169,.146),saturate(pink));
    base*=1.+float3(.077,.095,.12)*pressure+float3(.027,.044,.06)*(palm+load*.70);
    base*=1.-float3(.097,.029,.008)*vessel;
    base*=1.+.071*region+.073*tone+.054*fleck+.036*pore;
    base*=max(.62,1.-(.038+.128*folds)*crease-.138*rim);
    float3 bed=mix(float3(.477,.25,.235),float3(.605,.444,.383),saturate(.78*white+moon+.58*nailLoad));
    bed*=1.+.035*region+.021*tone+.017*fleck-.081*rim;
    base=mix(base,bed,nail);
    float rough=.485+.05*palm+.053*tone+.041*fleck-.034*blood-.047*pressure;
    float3 bump=float3(fleck,skinField(uvw*.58+13.)*fine,pore);
    bump=.047*bump+.067*float3(pore,pore-fleck*.41,skinField(uvw*1.78-7.)*micro);
    float sheen=skinField(uvw*.235);
    rough=mix(rough,.314+.036*sheen+.025*fleck,nail);
    return {base,bump*(1.-.73*nail),clamp(rough,.265,.61),mix(.028,.041,nail),nail};
}

