// Scene 2. Link after m_3ground. For sc==2 && !live use coastRadiance(...).
// Vegetation, fractured chalk and wave-scoured ledges share the existing maps.
float3 coastRadiance(Surface s,float3 eye,float3 d,float3 sun,Geo set,Geo actor,Assets a,constant Params& p){
    float3 x=s.p, org=x+s.Ng*max(.0018f,s.distance*.000008f);
    float r=s.distance;
    int m=s.mat;
    float3 n=s.N, base=0., sheen=0.;
    float occlusion=1.,roughness=.79f,reflectivity=.014f;
    float wet=0.;
    float back=saturate(dot(d,sun));
    float wobble=noise(x.xz*.021);
    float shade=.85+.15*ramp(.23,.72,noise(x.xz*.0063));
    float grazing=max(.20f,abs(dot(n,d)));
    float pixel=r*TWO/(p.w*grazing);
    float fine=1.-ramp(.043,.32,pixel);
    if(m==21){
        // Bright tips with translucent rims, muted olive interiors.
        float tip=s.uv.x;
        float seed=noise(x.xz*5.1+x.y*1.35);
        float f=saturate(.45*s.aux+.54*tip+.28*seed-.132);
        base=mix(float3(.016,.023,.009),float3(.088,.126,.029),f);
        float gorse=ramp(.72,.95,seed)*ramp(.7,1.0,tip)*ramp(.61,.89,s.aux);
        base=mix(base,float3(.27,.154,.036),gorse*.76f);
        n=normalize(.34*n+.66*UP);
        sheen=base*(.27*pow(back,4.)+.05)*tip;
        occlusion=.52+.55*tip;
        reflectivity=.003;
    }else if(m==23){
        float t=s.uv.x;
        base=mix(float3(.032,.057,.018),float3(.087,.117,.041),s.aux);
        base*=.79+.31*t;
        n=normalize(n*.12+UP);
        sheen=base*(.06+.15*pow(back,3.))*t;
        reflectivity=.001;
    }else{
        float2 q=x.xz;
        float2 axis=float2(.735*q.x+.678*q.y,-.678*q.x+.735*q.y);
        float frail=fb(axis*float2(.071,.162)+wobble*.45);
        float broad=fb(q*.022+frail*.22);
        float cliff=m==25?1.f:s.uv.x;
        float exposed=m==25?1.f:saturate(s.aux);
        float stone=ramp(.265,.824,exposed+.48*(frail-.49)+.284*(broad-.49));
        stone=max(stone,cliff);
        // Two chalk outcrops in the downland pass between the forearms.
        if(x.z<239.&&x.z>67.&&m==24){
            float sag=8.2*(broad-.48)+5.4*(frail-.52);
            float sx=x.x-19.8+sag*.83;
            float cut=abs(x.z-187.4-.37*sx+sag);
            float bed=ramp(8.7,1.53,cut)*ramp(16.,4.,abs(sx));
            float cut2=abs(x.z-110.8+.71*sx+.92*sag);
            bed=max(bed,.78*ramp(6.4,.42,cut2)*ramp(14.,6.,abs(sx+12.)));
            stone=max(stone,.926*bed);
        }
        float3 grass=0.,grassN=n;
        if(stone<.999){
            // Bent growth and hand-width blades remain stable at every scale.
            float2 uv=q*.246+float2(broad,frail)*.046;
            float lod=max(.0f,log2(2048.f*pixel*.246f)-.44);
            float3 straw=a.maps.sample(tiled,uv,8,level(lod)).rgb;
            float2 blade=a.maps.sample(tiled,uv,9,level(lod)).xy*2.-1.;
            float3 wide=a.maps.sample(tiled,axis*.064+float2(frail,broad)*.131,8,level(max(.0f,lod-1.96))).rgb;
            float ripples=fb(axis*float2(.39,.14)+broad*.37);
            float fibre=1.63*(dot(straw,LUMA)-.594)+.96*(dot(wide,LUMA)-.594)+.32*(ripples-.503);
            float grassTone=saturate(.44+fibre+1.28*(broad-.51)+1.29*(frail-.5));
            float3 green=mix(float3(.017,.032,.014),float3(.091,.131,.037),grassTone);
            float fallow=ramp(.47,.82,wobble+.29*(broad-.51))*.53;
            float3 wheaten=mix(float3(.055,.048,.018),float3(.16,.141,.058),grassTone);
            grass=mix(green,wheaten,fallow);
            float patch=noise(axis*float2(.026,.017)+frail*.69);
            float bare=.7*ramp(.68,.88,patch+.44*(frail-.48));
            // A seam of bare limestone crosses the shadow at F3819.
            float bed=abs(x.z-134.7-.27*x.x+6.*(broad-.49));
            bare=max(bare,ramp(7.,2.,bed)*ramp(57.,27.,abs(x.x+9.))*.82);
            grass=mix(grass,float3(.243,.191,.133)*(.69+.48*frail+.52*fibre),bare);
            grassN=normalize(n+float3(blade.x,.0,-blade.y)*.42);
            sheen=grass*(.052+.086*pow(back,4.));
            occlusion=.78+.24*grassTone;
            reflectivity=.006;
        }
        if(stone>.001){
            float3 rockN=normalize(mix(n,s.Ng,.23));
            float3 bent=x+float3(.31,.34,.23)*(frail-.49)+float3(1.71,.89,1.04)*(broad-.49);
            TexturePair texture=terrainDetail(bent,rockN,d,r,a,2,6.57,p.w);
            TexturePair chunk=terrainDetail(bent+float3(2.,18.5,-32.),rockN,d,r,a,4,27.93,p.w);
            float layer=x.y+.028*x.x-.012*x.z+1.4*sin(.022*x.x)+.57*(frail-.48);
            float marl=noise(float2(layer*.46,1.3*broad+x.x*.022));
            float flint=noise(float2(layer*1.67,.093*x.x+.23*frail));
            float seep=fb(float2(.097*x.x+.071*x.z-.005*layer,layer*.014)+.27*broad);
            float wear=fb(float2(.27*x.x+.137*x.z,.29*layer)+.53*frail);
            float grain=dot(texture.color,LUMA)-.427;
            float pattern=dot(chunk.color,LUMA)-.33;
            float breakage=saturate(1.03*seep+.32*(marl-.5)+.19*(flint-.5)*fine+.32*pattern);
            float weather=ramp(.57,.84,breakage+.34*(wear-.48));
            float3 chalk=mix(float3(.664,.601,.517),float3(.237,.212,.169),weather);
            chalk*=clamp(.876+2.53*grain+1.78*pattern+.91*(wear-.49)+.32*(flint-.48)*fine,.194,1.28);
            float joints=ramp(.28,.061,marl+.19*(flint-.48));
            float runnel=ramp(.57,.786,seep+.43*(broad-.55)-.39*grain);
            chalk*=1.-.48*joints;
            float3 moss=mix(float3(.024,.034,.012),float3(.093,.096,.056),wear);
            moss*=clamp(.87+1.83*grain+1.84*pattern+.67*(flint-.48),.32,1.26);
            float path=ramp(.04,.68,stone)*ramp(.96,.62,stone);
            float drip=ramp(.27,.66,wear+.4*pattern+.19*grain);
            chalk=mix(chalk,moss,saturate((.47+.48*drip)*runnel*cliff+.29*path));
            float undercut=fb(float2(.019*x.x,.127*layer)+.139*float2(wear,seep));
            float trace=ramp(.575,.763,undercut+.156*(wear-.46)+.117*pattern)*cliff;
            chalk*=1.-.31*trace;
            chalk=mix(chalk,moss,saturate(trace*.75*(ramp(.153,.468,rockN.y)+.26)));
            if(m==25)chalk*=.48+.51*s.aux;
            if(cliff<.999){
                // Widen and branch the dark seams between exposed chalk slabs.
                // At the brink their shadows merge with soil and scrub.
                float2 fracture=axis*float2(.17,.044)+.71*float2(frail,broad);
                float fault=fb(fracture-.59*wear);
                float crack=fb(axis.yx*float2(.237,.047)+float2(wear,fault)*.68);
                float rift=ramp(.112,.019,abs(fault-.393+.117*pattern+.046*grain));
                float bed=ramp(.68,.86,max(crack,wear)+.09*frail-.29*grain+.38*s.uv.y);
                float soil=saturate(.84*rift+.71*bed+.21*(1.-runnel)*rift);
                float3 deposit=mix(float3(.029,.023,.015),moss*.68f,ramp(.23,.66,broad));
                chalk=mix(chalk,deposit,(1.-cliff)*soil);
                chalk*=1.-.16*(1.-cliff);
            }
            wet=ramp(5.7,.51,x.y+1.43*(frail-.5)+.44*(seep-.5));
            chalk=mix(chalk,float3(.029,.038,.032)*(.84+.57*wear+pattern),wet*.94);
            float3 detail=texture.normal*.86+chunk.normal*.91;
            rockN=normalize(rockN+detail-dot(detail,rockN)*rockN);
            base=mix(grass,chalk,stone);
            n=normalize(mix(grassN,rockN,stone));
            occlusion*=1.-.39*clamp(s.uv.y,-.2f,.83f);
            if(r<65.)occlusion*=mix(aoFactor(org,s.Ng,set,4.23,3),1.f,ramp(31.,65.,r));
            roughness=mix(.73f,.29f,wet);
            reflectivity=.021+.024*wet;
        }else{base=grass;n=grassN;}
    }
    float nl=saturate(dot(n,sun));
    float visibility=1.;
    if(nl>0){
        Hit block=intersectScene(set,org,sun,max(.0011f,r*.000008f),1230.f);
        if(block.distance<1230.f){
            int k=int(set.v[set.idx[3*block.id]].mat+.5);
            visibility=k==23?.836f:k==21?.259f:0.f;
        }
        // The actual moving costume casts the silhouette on the downs. Rays
        // remain in actor-local space, independent of the viewer's orientation.
        if(r<88.&&dot(-d,sun)>.865&&blocked(actor,org-eye,sun,96.,.0012))visibility=0.;
    }
    float up=saturate(.5+.48*n.y);
    float3 sky=mix(float3(.046,.065,.076),float3(.143,.178,.207),up);
    float3 light=float3(1.65,1.47,1.27)*shade*visibility;
    float3 c=base*(sky*occlusion+light*nl)+sheen*(.16+.84*visibility);
    c+=light*.58*min(.648f,shine(n,sun,-d,roughness,reflectivity));
    if(wet>.0)c+=float3(.032,.072,.084)*wet*pow(1.-saturate(-dot(d,n)),3.);
    return c;
}
