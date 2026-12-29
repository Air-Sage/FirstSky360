// Requires terrainDetail and shine in m_3ground.metal. For static materials
// 5–8. Keep the photographic backdrop off these surfaces in atmosphere().
float3 impactRadiance(Surface s,float3 eye,float3 d,float3 sun,
                      Geo set,Geo actor,Assets a,constant Params& p){
    float3 P=s.p;
    float3 n=normalize(mix(s.N,s.Ng,s.mat==8?.78f:.146f+.29f*s.uv.x));
    float3 x=P-float3(-21.,371.,2316.);
    float3 rayO=P+s.Ng*max(.0014f,.000012f*s.distance);
    float r=s.distance;
    float ice=saturate(s.uv.x);
    float3 w=normalize(float3(14.,-61.,122.));
    float line=dot(x,w);
    float along=min(line,49.4535f-line);
    float depth=max(.0f,along);

    float crystal=ice;
    float incidence=saturate(-dot(n,d));
    float px=r*TWO/p.w/max(.127f,incidence);
    float4 curl=a.vol.sample(tile3,x*.0029);
    float4 vein=a.vol.sample(tile3,x*.0147+.053*curl.arb);
    float4 salt=a.vol.sample(tile3,x*.0663+.039*vein.rba);
    float veinNoise=.45*(curl.r-.5)+.42*(vein.g-.5)+.27*(salt.r-.5);
    float cut=saturate(.33+.51*s.aux+.42*veinNoise);
    float ao=.71+.46*s.aux;
    if(r<48.){
        ao*=mix(aoFactor(rayO,s.Ng,set,2.8,5),1.f,ramp(24.,48.,r));
    }
    float3 c=0.;
    if(crystal<.999){
        // Outcrops and snow gullies. Use the same measured maps as the basin.
        auto rock=terrainDetail(x,n,d,r,a,2,11.34,p.w);
        auto bulk=terrainDetail(x+float3(13,11,24),n,d,r,a,2,36.1,p.w);
        auto snow=terrainDetail(x,n,d,r,a,0,8.37,p.w);
        float3 grn=mix(rock.color,bulk.color,.38);
        float ridge=dot(grn,LUMA);
        float powder=ramp(.12,.84,n.y+.76*veinNoise+.44*(curl.b-.48)+.27*(salt.a-.45)+.14*(s.aux-.5));
        powder+=.24*(1.-powder)*ramp(.26,.72,vein.r)*(1.-saturate(-2.4*n.y));
        float3 mineral=mix(grn,float3(ridge),.61);
        float3 slate=sq(mineral)*float3(.551,.671,.764)*(.49+.86*cut);
        float3 frost=float3(.617,.735,.805)*(.53+.63*dot(snow.color,LUMA));
        float3 dark=slate+.13*float3(.146,.297,.351)*ramp(.29,.78,vein.g);
        float3 albedo=mix(dark,frost,powder);
        float3 nn=normalize(n+mix(.61*rock.normal+.31*bulk.normal,.429*snow.normal,powder));
        float mu=saturate(dot(nn,sun));
        float vis=mu>.0&&!blocked(set,rayO,sun,2700.f,max(.001f,.000008f*r))?1.:0.;
        float up=.5+.5*nn.y;
        float3 amb=mix(float3(.053,.074,.096),float3(.112,.162,.208),up);
        amb+=float3(.019,.027,.032)*cut;
        float3 direct=float3(.823,.786,.719);
        c=albedo*(amb*ao+direct*mu*vis);
        c+=min(1.f,shine(nn,sun,-d,.49,.036))*vis*direct*.69;
        c+=float3(.016,.026,.032)*pow(1.-saturate(-dot(nn,d)),5.)*powder;
    }
    if(crystal>.001){
        // A fractured, scattering volume. Firn and dark temperate ice differ
        // in absorption length. Internal flaws are sampled below the face so
        // that tiny bubbles and compression lines show parallax at grazing angles.
        float3 refr=refract(d,n,.76336);
        float3 deep=x+refr*(.28+1.07*vein.r);
        float4 body=a.vol.sample(tile3,deep*.0183+.036*vein.rgb);
        float4 frost=a.vol.sample(tile3,x*.217+.043*salt.rab);
        float4 haze=a.vol.sample(tile3,deep*float3(.073,.106,.033)+.011*body.agr);
        float band=dot(x,float3(.037,.343,.132));
        float4 shear=a.vol.sample(tile3,float3(.011*x.x,.36*band,.009*x.z)+.017*vein.grb);
        float crack=abs(.21*(haze.r-.5)+.69*(shear.a-.5)+.074*(salt.g-.5));
        float lineWidth=.003+.076*min(.14f,px);
        float cracks=ramp(1.55*lineWidth,.21*lineWidth,crack)*(.3+.7*haze.b);
        float firn=ramp(.36,.8,.35*body.b+.4*shear.g+.32*salt.g+.28*veinNoise);
        float fleck=ramp(.89,.531,frost.g)*ramp(.81,.38,frost.a);
        float shade=saturate(.06+.71*firn+.18*cracks+.29*fleck+.42*(s.aux-.5));
        auto fissure=terrainDetail(x,n,d,r,a,2,3.42,p.w);
        if(s.mat==8) shade=mix(shade,.26+.51*s.aux,.52);
        float3 nn=normalize(n+.234*fissure.normal+.083*(frost.arg-.5));
        // Fine pressure laminations embedded below a milky, broken surface.
        float4 plane=a.vol.sample(tile3,float3(.032*deep.x,.23*band,.028*deep.z)+.013*salt.gra);
        float seams=ramp(.61,.82,plane.a)*ramp(.21,.64,salt.b);
        float4 hoar=a.vol.sample(tile3,x*.514+.12*haze.brg);
        float grit=(hoar.g-.5)*ramp(.148,.012,px);
        shade=saturate(shade+.34*seams+.19*grit);
        float ndv=saturate(-dot(nn,d));
        float Fr=.022+.56*pow(1.-ndv,5.);
        float front=exp(-max(0.f,line)*.077);
        float back=exp(-max(0.f,49.4535f-line)*.06);
        float seep=.66*front+.98*back;
        float3 light=normalize((back-front)*w+float3(-.044,.46,.028));
        float up=.5+.5*nn.y;
        float open=saturate(.62-.38*nn.y+.27*dot(nn,light));
        float3 blue=float3(.006,.048,.082)*(.35+.84*open+.45*body.r);
        float3 white=float3(.151,.269,.346)*(.64+.49*up);
        float3 albedo=mix(blue,white,shade);
        float3 ambient=float3(.63,.81,.93)*(.39+.67*open);
        float transmit=.64+.73*curl.r+.83*(body.g-.5)+.123*grit;
        float3 inside=albedo*ambient*(.59+.81*seep)*transmit;
        float3 glaze=normalize(float3(-.43,.81,.47)+.36*(curl.gra-.5));
        float cap=saturate(.38+.81*dot(nn,glaze));
        inside+=float3(.038,.106,.132)*cap*cap*(.32+.61*firn)*transmit;
        inside+=float3(.005,.058,.097)*body.r*(.31+.69*open)*(.46+seep);
        inside+=float3(.026,.061,.069)*cracks*(.24+.76*shade);
        float glacial=ramp(.17,.59,vein.b+.2*(body.r-.5))*ramp(.62,.92,salt.r+.29*hoar.a);
        inside+=float3(.036,.094,.128)*glacial*(.42+.76*open);
        float3 incident=reflect(d,nn);
        float glare=pow(abs(dot(w,incident)),34.);
        float glint=pow(abs(dot(w,incident)),163.);
        float3 ref=float3(.142,.31,.428)*(.41+.69*up);
        ref+=float3(.281,.543,.681)*(1.8*glare+3.4*glint);
        float3 glossy=Fr*ref*(.35+.59*seep)*(1.-.49*shade);
        float scatter=pow(saturate(dot(incident,glaze)),7.)+.53*pow(saturate(-dot(incident,glaze)),4.);
        glossy+=float3(.033,.061,.093)*scatter*(.19+.6*shade+.55*transmit);
        float nl=saturate(dot(nn,sun));
        float vis=nl>.0&&depth<18.&&!blocked(set,rayO,sun,2400.f)&&!blocked(actor,rayO-eye,sun,24.)?1.:0.;
        float3 dir=float3(1.24,1.086,.93);
        float3 direct=dir*vis*(min(1.38f,shine(nn,sun,-d,.21+.28*shade,.028))+.89*nl*albedo);
        if(s.mat==8){
            inside+=float3(.015,.039,.052)*sq(s.aux)*(.61+.73*seep);
            glossy*=1.23;
        }
        float3 col=(inside+glossy)*ao+direct;
        c=mix(c,col,crystal);
    }
    if (crystal>0. && r>8.) {
        // Blue transmission is visible inside the ice. Viewed back against the
        // sun, the deep shaft falls into shadow beneath a layer of rock flour.
        float farSide=ramp(8.,37.,r);
        float core=ramp(.5,7.5,along);
        float dry=ramp(.32,.77,salt.r+.3*(curl.g-.38));
        float3 stone=mix(float3(.051,.061,.067),float3(.27,.316,.333),dry);
        float alpine=saturate(.41+.75*dot(n,sun))*(.56+.51*ao);
        float frost=.36+.75*alpine;
        float lum=dot(c,LUMA);
        float3 blue=lum*float3(.734,.911,.977);
        float3 edge=mix(blue,stone*frost,.32+.26*dry);
        float3 shadow=blue*(.137+.29*dry)*(.58+.47*salt.g);
        float3 muted=mix(edge,shadow,core);
        c=mix(c,muted,farSide*crystal*.94);
    }
    return c;
}

float3 windwardSnow(float3 c, Surface s,float3 ro,float3 d,float3 sun,
                    Geo set,Geo actor,Assets a,constant Params& p){
    float dist=s.distance;
    // The buttresses approaching the trough use the same snow gullies
    // as the enclosing cirque. Protect the polished valley floor.
    float2 loc=s.p.xz-float2(0.,2528.75);
    float slope=ramp(.976,.35,s.N.y);
    float rise=ramp(278.,297.,s.p.y);
    float sides=ramp(.76,1.95,abs(loc.x)/(24.+.56*max(0.f,loc.y)));
    float load=ramp(26.,62.,abs(loc.x))*ramp(342.,192.,abs(loc.y))*ramp(580.,344.,dist)
             *win(p.q.f,1987.,2046.,3246.,3266.)*mix(slope,1.,max(rise,sides));
    if(load>.0001){
        Surface face=s;
        float3 P=s.p;
        float4 mid=a.vol.sample(tile3,P*.0131);
        float3 dip=float3(.691*P.x+.567*P.z,.191*P.x-.357*P.z+P.y,.31*P.x+1.13*P.z);
        float4 ice=a.vol.sample(tile3,dip*float3(.0135,.057,.0261)+.128*mid.gra);
        float4 chip=a.vol.sample(tile3,dip*.117+.056*ice.agr);
        float strata=ramp(.31,.697,.45*mid.a+.32*ice.r+.23*chip.g);
        float slip=.46*ice.b+.28*mid.g+.26*chip.r;
        face.uv=0.;
        face.mat=5;
        face.aux=saturate(.18+strata*.38+.48*slip);
        float3 scatter=mid.rga*.294+ice.gra*.438+chip.arg*.268-.5;
        face.N=safeunit(s.N+scatter*(0.897+.064));
        float bowl=ramp(.82,.07,abs(face.N.y))*ramp(67.,103.,dist);
        float glacier=clamp(.43*strata+.61*slip+.29*(chip.a-.424),0.f,1.f);
        face.N=safeunit(face.N+float3(0.,bowl*0.41*glacier,0.));
        float3 col=impactRadiance(face,ro,d,sun,set,actor,a,p);
        float3 lit=mix(float3(.049,.088,.12),float3(.202,.263,.324),strata);
        float l=dot(col,LUMA);
        float diffuse=ramp(.025,.38,l);
        col=col*mix(1.06,0.71,diffuse)+lit*0.059*mix(.293,1.24,1.-diffuse);
        col*=.98+0.897*.43*(slip-.42);
        float3 wind=float3(.135,.175,.208)*(.566+.519*slip);
        col=mix(col,wind,(.099+.13*strata)*bowl);
        col*=1.-.27*abs(.47-glacier);
        c=mix(c,col,load*0.945);
    }
    return c;
}
