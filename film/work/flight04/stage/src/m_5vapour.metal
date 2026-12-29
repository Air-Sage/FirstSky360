// At the end of the second climb the camera flies into two distinct banks.
// Work in metres, integrating extinction from the viewer to the first solid hit.
// Cores cast shadows on lower lobes, so the sun cannot shine through the cloud.
float4 sprayDensity(float3 world, float3 centre, float3 radii, Assets a){
    float3 p = world-centre;
    float3 x = p*.00249f+float3(.372,.217,.698);
    float4 v=a.vol.sample(tile3,x*.512);
    float4 w=a.vol.sample(tile3,x*1.387+v.rab*.146);
    float4 r=a.vol.sample(tile3,2.739*x+w.gbr*.061);
    float3 l=(p+(v.gba-.5)*93.+(w.gba-.5)*38.+(r.gba-.5)*13.)/radii;
    float s=1.-length(l);
    float left=.593-length(l+float3(.694,.081,-.235));
    float right=.846-length(l-float3(.522,.309,.251));
    float nearFold=.637-length(l-float3(.15,-.43,-.547));
    float edge=max(max(s,left),max(right,nearFold));
    float body=edge+(v.r-.5)*.294+(w.r-.5)*.191+(r.r-.5)*.125;
    return float4(ramp(-.166,.257,body),w.g,r.a,v.r);
}
// Secondary outflow from the upper bank. This is a fixed, tapered veil
// along the skimming trajectory. It remains in the world as the camera
// flies through and away, with a different extent at each azimuth.
float sprayWake(float3 pos,Assets a){
    float3 rel=pos-float3(-82.,4560.,5930.);
    float run=dot(rel.yz,float2(-.764,.645));
    float high=dot(rel.yz,float2(.645,.764));
    float side=rel.x-.14*high;
    float3 c=rel*float3(.00187,.00149,.00195)+float3(.472,.293,.578);
    float4 sheet=a.vol.sample(tile3,.636*c);
    float4 folds=a.vol.sample(tile3,c*1.217+.188*sheet.bgr);
    float4 filaments=a.vol.sample(tile3,c*2.841+.207*folds.gab);
    float slant=run+side*.52-.41*high;
    float end=721.+179.*(sheet.b-.5)+117.*(folds.r-.5)+29.*(filaments.g-.5);
    float lengthMask=ramp(-196.,29.,slant)*ramp(end,-86.,slant);
    float across=side+107.*(sheet.g-.5)+28.*(folds.b-.5);
    float v=high-.183*side+129.*(sheet.a-.5)+53.*(filaments.g-.5);
    float neck=ramp(1.086,.12,length(float2(across/619.,v/450.)));
    float roll=.54+.421*sheet.r+.246*folds.g+.191*filaments.a;
    return neck*lengthMask*roll;
}

// A sparse fringe develops outwards from both windward faces. It shares
// world coordinates with the extinction core, including rear-facing rays.
// Individual filaments continuously dilute the incoming light before it
// reaches the denser, multiply-scattering centre.
float preCloud(float3 p, bool upper, Assets a){
    float3 rel=p-(upper?float3(-85.,4748.,5686.):float3(-64.,3569.,6637.));
    float2 axis=upper?float2(-.48,.877):float2(-.86,.51);
    float forward=dot(rel.yz,axis);
    float height=dot(rel.yz,float2(axis.y,-axis.x));
    float3 uv=p*float3(.0021,.0011,.00167);
    float4 eddy=a.vol.sample(tile3,uv*.723);
    float4 band=a.vol.sample(tile3,uv*1.673+.21*eddy.abr);
    float4 grit=a.vol.sample(tile3,uv*3.524+.21*band.grb);
    float sway=.281*rel.x-.16*height+96.*(eddy.b-.5)+67.*(band.g-.5)+24.*(grit.g-.5);
    float extent=upper?443.:644.;
    float neck=ramp(1.18,.21,length(float2(rel.x/633.,height/538.)));
    float sleeve=ramp(-extent,upper?-49.:-20.,forward+sway)*ramp(extent*1.13,upper?129.:171.,forward-.33*sway);
    return neck*sleeve*(.575+.464*eddy.g+.292*band.r+.179*grit.b);
}
float3 traverseBank(bool upper,float3 c,float dist,float3 eye,float3 d,float3 sun,Frame q,Assets a,float2 seed){
    if(dist<.83 || q.f<3461. || q.f>3541.9) return c;
    float3 centre=upper?float3(-35.,4658.,5854.):float3(-168.,3356.,6791.);
    float3 radii=upper?float3(237.,216.,196.):float3(312.,231.,279.);
    if(q.scene==1.){
        float time=q.f-3525.;
        eye=float3(-57.+1.017*time,3371.8-50.83*time-.256*time*time,6750.+28.68*time+.044*time*time);
    }
    float atm=upper?win(q.f,3461.,3477.,3508.,3523.):win(q.f,3501.,3518.,3536.,3541.8);
    // Stop well before the opaque core. Raked light and locally varying
    // turbulence remain visible as the eye moves inside the water droplets.
    float maxD=min(dist,upper?216.f+477.f*ramp(3499.,3519.,q.f):362.f);
    float mu=dot(d,sun);
    // Optical depth inside the broken leeward face falls off over the last
    // 200 m. Multiple scattering rises before the distant sky can be seen.
    float edge=upper?ramp(3483.2,3499.1,q.f):ramp(3521.5,3531.0,q.f);
    float forward=ramp(-.302,.91,d.z-.59*d.y);
    float3 outColor=0.;
    float transmission=1.;
    float fwd=pow(saturate(mu),9.);
    float offset=.465+.044*hash(seed+.41);
    for(int i=0;i<33;i++){
        float t=((i+offset)*(i+offset)+3.4*(i+offset))*(maxD/1201.2);
        if(t>=maxD||transmission<.002)break;
        float3 p=eye+d*t;
        float4 air=sprayDensity(p,centre,radii,a);
        float wake=upper?sprayWake(p,a):0.;
        float entering=preCloud(p,upper,a);
        if(air.r<.002&&wake<.00031&&entering<.00031)continue;
        float4 sunward=sprayDensity(p+sun*79.,centre,radii,a);
        float extinction=air.r*(.761+.263*air.a+.17*air.g+.077*air.b);
        float coreMass=extinction*(1.-(upper?.569:.857)*min(1.,entering))*(1.-(upper?.868:.879)*edge*forward)*.0386;
        float blown= .00782*wake;
        float curl=entering*(upper?.00994:.00883);
        float tau=(coreMass+blown+curl)*(2.*(i+offset)+4.4)*(maxD/1201.2);
        float weight=(1.-exp(-tau))*transmission;
        float sky=ramp(-.84,.945,(p.y-centre.y)/radii.y);
        float top=.19+.86*sky;
        float shade=exp(-1.751*sunward.r-.624*air.r);
        float light=.442+.499*air.a+.411*air.g+.123*air.b;
        float4 wisps=a.vol.sample(tile3,.0076*(p-centre)+.873);
        light=mix(light,.393+.86*wisps.g+.412*wisps.r,.38);
        float3 core=mix(float3(.065,.101,.131),float3(.217,.281,.336),top);
        core+=float3(.095,.096,.093)*(fwd+.383*mu+.45);
        float3 rim=float3(.782,.674,.543)*(shade+.034)*(.61+.19*top+.54*fwd);
        float cumulusLight=a.vol.sample(tile3,(eye-centre)*.0027+float3(.13,.84,.399)+.254*d).r;
        float3 color=(core+rim)*light*(.533+.945*cumulusLight);
        float3 shadeColor=color*(.902-.248*extinction);
        float reach=edge*(.64+.36*forward);
        float3 bounced=float3(.313,.336,.342)*(.621+.31*air.a+.36*air.b+.29*air.g);
        shadeColor+=bounced*(.156+.947*reach);
        float3 broadLight=float3(.477,.503,.518)*(.891+.123*air.a);
        shadeColor=mix(shadeColor,broadLight,reach*.4);
        if(wake>.0){
            float sh=.70+.323*wisps.g+.284*air.b+.172*air.a;
            float3 curlLight=float3(.347,.393,.428)*sh+
                float3(.142,.13,.099)*(.68*fwd+.32*pow(saturate(mu),64.));
            shadeColor=mix(shadeColor,curlLight,blown/max(.000001,blown+coreMass));
        }
        if(entering>.0){
            float sh=.69+.213*wisps.r+.191*air.g+.201*air.b;
            float3 windLight=(upper?float3(.214,.283,.346):float3(.31,.367,.415))*sh+
                float3(.114,.101,.079)*(.54*fwd+.46*pow(saturate(mu),54.));
            shadeColor=mix(shadeColor,windLight,curl/max(.000001,blown+coreMass+curl));
        }
        if(upper && q.f>3461.f && q.f<3503.f) {
            // Crests and pockets in the upper bank scatter different amounts
            // of light. The wind shears them downhill along the leeward face.
            // Accumulate in the existing optical integral; no extra opacity.
            float3 rel=p-centre;
            float3 uv=float3(rel.x,.808*rel.y+.59*rel.z,.808*rel.z-.59*rel.y);
            float4 cell=a.vol.sample(tile3,uv*float3(.00184,.00381,.00097)+float3(.814,.421,.199));
            float4 trace=a.vol.sample(tile3,uv*float3(.00397,.0051,.0026)+.157*cell.gar+.17);
            float detail=.741*(cell.a-.5)+.461*(trace.g-.5)+.327*(trace.a-.5)+.228*(wisps.b-.5);
            float crest=ramp(-.139,.225,detail+.107*(air.g-.5));
            float penumbra=ramp(.061,-.249,detail+.082*(air.a-.5));
            float3 softKey=float3(.152,.130,.096)*0.970f*crest;
            float3 fill=shadeColor*(.176*penumbra-.141*detail);
            float blend=win(q.f,3461.,3475.,3487.,3497.)*ramp(4.,49.,t);
            float4 ribbons=a.vol.sample(tile3,uv*float3(.0071,.00625,.00144)+.146*cell.arb);
            float crenel=.571*(ribbons.r-.46)+.372*(trace.a-.51)+.62*(cell.g-.5)+.231*(wisps.b-.5);
            float glint=ramp(.037,.305,crenel)-ramp(-.019,-.245,crenel);
            float3 ridges=shadeColor*(.321*glint+.132*detail);
            shadeColor+=blend*(1.050f*(softKey-fill)+0.740f*ridges);
        }
        outColor+=shadeColor*weight;
        transmission-=weight;
    }
    return mix(c,c*transmission+outColor,atm*ramp(.83,2.17,dist));
}

float3 insideBank(float3 c,float dist,float3 eye,float3 d,float3 sun,Frame q,Assets a,float2 seed){
    if(dist<.83 || q.f<3461. || q.f>3541.9) return c;
    // Both media coexist on oblique, side and rearward rays. Rays looking
    // back at the previous layer can still reach it from the next one.
    if(q.f<3523.)c=traverseBank(true,c,dist,eye,d,sun,q,a,seed);
    if(q.f>=3501.)c=traverseBank(false,c,dist,eye,d,sun,q,a,seed);
    return c;
}
