float3 disk(float3 d,float3 sun){
    float b=max(0.f,1.f-dot(d,sun));
    return float3(1.,.794,.581)*(.098f/(.65+69*b)+.45f/(1.+741*b)+2.8*exp(-4900*b)+14.*ramp(.000039,.000012,b));
}
float3 airColor(float3 d,float3 sun,Frame q){
    float b=pow(saturate(dot(d,sun)),8.);
    float3 h=q.scene<.5?float3(.319,.405,.484):float3(.512,.502,.417);
    return h*(.69+.14*saturate(d.y))+float3(.216,.163,.121)*b;
}
float3 sky(float3 d,float3 sun,Frame q,Assets a,float mip=0){
    float h=asin(clamp(d.y,-1.f,1.f));
    float sc=q.scene;
    float alt=sc<.5?ramp(184,2640,q.y):sc==4?1.:0.;
    int day=sc==0?0:1;
    float angle=day==0?.134f:day==1?.8415f:.0372f;
    float2 uv=pano(d);
    uv.x+=.09985f-q.az/TWO;
    float trueH=atan(tan(clamp(h,0.f,1.5706f))*tan(angle)/max(.034f,tan(q.el)));
    uv.y=min(.499f,.5-trueH/PI);
    float3 col=float3(a.env.sample(planetS,uv,day,level(mip)).rgb);
    if(day==0){
        float l=dot(col,LUMA);
        float3 grad=mix(float3(.66,.787,.94),float3(.294,.644,.958),ramp(.0,1.,d.y));
        col=mix(float3(l),col,.27)*grad*(.71-.442*ramp(.036,.616,d.y))*.525;
    }else if(day==1){
        col=mix(float3(dot(col,LUMA)),col,.672)*float3(.731,.794,.782);
        if(sc==2)col=mix(float3(dot(col,LUMA)),col,.592)*float3(.42,.53,.58);
    }else{
        col=mix(float3(dot(col,LUMA)),col,.44)*float3(.59,.788,.969)*.58;
    }
    float3 hazy=airColor(d,sun,q);
    col=mix(hazy,col,ramp(-.08,.056,d.y));
    float b=saturate(dot(d,sun));
    // The lower edge of atmospheric path length varies smoothly through
    // tangency. A clipped power at y=0 made a hard line above the deck.
    float airY=d.y+.012;
    float curved=saturate(.5*(airY+sqrt(airY*airY+.0049)));
    float3 top=mix(float3(.291,.432,.524),float3(.011,.062,.135),pow(curved,.439));
    top=mix(top,float3(.006,.049,.119),ramp(2850,5240,q.y)*.62);
    col=mix(col,top+.051*pow(b,7.),alt*(.916+.056*exp(-47.*d.y*d.y)));
    col+=disk(d,sun)*(.83+.47*alt);
    return col;
}
// Replace orbit() at the end of m_1air.metal. The camera basis is unchanged.
// Distances here are in kilometres. Offsets are fixed to the planet, not the view.
constant float earthR=6371.f;

float3 atlasDirection(float3 ground){
    // West Mediterranean. The camera moves east above the Alboran Sea.
    float3 p=ry(ground,1.1898f);
    p.z=-p.z;
    return ry(rx(p,.9442f),-.0970f);
}
float3 orbitalSky(float3 dir,float3 sun,float progress){
    float mu=saturate(dot(dir,sun));
    float3 c=float3(.00022,.00031,.00048)+disk(dir,sun)*.092f;
    c+=float3(.0106,.0091,.0082)*pow(mu,71.);
    // A very sparse, inertial, subpixel star field. A 3-D lattice avoids
    // the longitude seam and the singularity of the top and bottom poles.
    float3 grid=rx(dir,progress)*224.f;
    float3 cell=floor(grid);
    float star=hash3(cell);
    if(star>.982){
        float3 offset=.18+.64*float3(hash3(cell+4.7),hash3(cell-1.5),hash3(cell+3.1));
        float size=dot(fract(grid)-offset,fract(grid)-offset);
        float energy=.018+.105*pow(star,441.);
        c+=float3(.86,.954,1.)*energy*exp2(-size*72.)*(1.-pow(mu,14.));
    }
    return c;
}
float3 orbitalPoint(float3 d,float range,float3 center,float progress){
    return rx(normalize(center+range*d),progress);
}
float3 orbitalSurface(float3 p,float3 local,float3 ray,float3 sun,Assets a,float footprint){
    // Decloud the Blue Marble base by its co-registered optical mask, retaining
    // channel ratios near shore. The render's weather lives on separate shells.
    float3 pos=p*earthR;
    float4 folds=a.vol.sample(tile3,pos*.00174);
    float4 ridge=a.vol.sample(tile3,pos*.00917);
    float4 sharp=a.vol.sample(tile3,pos*.0418);
    float micro=ramp(3.2,.44,footprint);
    float2 shift=(folds.rg-.5)*12.74+(ridge.ra-.5)*7.21+(sharp.rg-.5)*2.61*micro;
    float4 littoral=a.vol.sample(tile3,pos*.123+.041*sharp.gbr);
    shift+=micro*(littoral.rg-.5)*.92;
    float2 location=pano(atlasDirection(p))+shift/float2(35400.,40030.);
    float level0=max(0.f,log2(.061f*footprint));
    float3 rgb=a.earth.sample(planetS,location,0,level(level0)).rgb;
    float old=a.earth.sample(planetS,location,1,level(level0)).r;
    float3 clean=saturate((rgb-.82f*old)/max(.3f,1.-.77f*old));
    float coast=max(clean.g,clean.r)-clean.b;
    float edge=.007+.0023*footprint;
    float land=ramp(-.04-edge,-.031+edge,coast);
    float shore=ramp(-.247,-.061,coast);
    float sunEl=saturate(dot(local,sun));
    float day=ramp(-.053,.39,dot(local,sun));
    float wave=mix(.75f,1.12f,folds.b)+.077*ridge.a;
    float3 sea=float3(.0065,.0334,.044)*wave;
    sea+=float3(.0028,.0112,.0128)*shore;
    float shallows=exp(-abs(coast+.046)*56.);
    sea+=float3(.021,.064,.055)*shallows;
    // Ocean sunglint stretches toward the horizon at a low solar elevation.
    float3 halfV=safeunit(sun-ray);
    float slope=1.-saturate(dot(local,halfV));
    float spec=exp(-137.f*slope)*.424+exp(-19.f*slope)*.089;
    sea+=float3(.96,.914,.746)*spec*(.44+.95*ridge.r)*day;
    float3 desert=float3(.119,.087,.063);
    float3 forest=float3(.031,.052,.036);
    float arid=ramp(-.08,.257,clean.r-clean.g+.21*(clean.r-.55));
    float3 albedo=mix(forest,desert,arid);
    float plate=.51+.37*folds.r+.25*ridge.b+.43*micro*(sharp.g-.5);
    float3 mountain=a.maps.sample(tiled,(pos.xz+(folds.rg-.5)*14.)*.00272,2,
                                     level(max(0.f,log2(5.56f*footprint)))).rgb;
    float detail=dot(mountain,LUMA);
    float2 reliefUV=(pos.xz+(folds.rg-.5)*9.3+(ridge.ra-.5)*1.56)*.006;
    float3 crags=a.maps.sample(tiled,reliefUV,3,level(max(.0f,log2(10.f*footprint)))).rgb*2.-1.;
    float natural=saturate(.44+.71*dot(crags.xy,sun.xz)+.34*(littoral.g-.5)*micro);
    albedo*=plate*(.45+1.2*detail)*(.71+.63*natural);
    albedo+=.029*sq(clean);
    return mix(sea,albedo,land)*(.12+.88*day)*(.51+1.18*sunEl);
}

float cloudMass(float3 p,Assets a,float footprint,float high){
    // A nonrepeating satellite swath for each deck, longitude-safe throughout
    // the visible cap (surface arc under 3200 km in the supplied trajectory).
    float3 pos=p*earthR;
    float3 world=pos+high*float3(59.,-124.,417.);
    float4 curls=a.vol.sample(tile3,world*.00181);
    float4 billow=a.vol.sample(tile3,world*.00681+.038*curls.rab);
    float4 cumulus=a.vol.sample(tile3,world*.0294+.026*billow.arg);
    float2 drift=(curls.ga-.5)*26.+(billow.ra-.5)*7.4+(cumulus.ra-.5)*1.09;
    float2 g=pos.xz+drift;
    float2 axis=mix(float2(.817,.577),float2(-.461,.887),high);
    float2 loc=float2(dot(g,axis),dot(g,float2(axis.y,-axis.x)));
    float2 region=mix(float2(.405,.524),float2(.357,.461),high);
    float2 uv=region+loc/float2(15700.,7850.);
    float lod=max(0.f,log2(footprint*.132));
    float mask=a.earth.sample(planetS,uv,1,level(lod)).r;
    float patch=a.earth.sample(planetS,uv,1,level(max(lod,1.91f))).r;
    float micro=ramp(5.3,.8,footprint);
    float4 flakes=a.vol.sample(tile3,world*.086+.053*cumulus.gab);
    float density=mask*.792+.39*patch+.298*(curls.r-.5)+.332*(billow.r-.5);
    density+=ramp(18.,1.74,footprint)*(.281*(cumulus.r-.5)+.121*(billow.a-.5));
    density+=micro*(.143*(flakes.r-.5)+.106*(cumulus.g-.5));
    float w=max(0.f,density-(.231+.112*high));
    return w*1.405;
}

float3 orbit(float3 rd,float3 sun,Frame q,Assets a){
    float h=q.y*.001;
    float r0=earthR+h;
    float3 center=float3(0.,r0,0.);
    float b=-r0*rd.y;
    float progress=(q.z*.001)/earthR;
    float3 space=orbitalSky(rd,sun,progress);
    // Air at the observer fades continuously from deep cobalt to black.
    // All rays use the same horizon, above and below the atmosphere.
    float optical=exp(-max(0.f,h-9.)*.091);
    float3 veil=float3(.024,.107,.264)*optical*exp(-2.4*max(rd.y,0.f));
    space+=veil;
    if(b<=0.)return space;
    // Factored quadratic keeps the nearest intersection stable even at nadir.
    float c=h*(r0+earthR);
    float delta=b*b-c;
    float tangentH=-delta/(sqrt(max(0.f,earthR*earthR-delta))+earthR);
    float t=c/(b+sqrt(max(0.f,delta)));
    float3 normal=normalize(center+rd*min(b,t));
    float facing=saturate(-dot(rd,normal));
    float mu=saturate(dot(rd,sun));
    float sunlight=dot(normal,sun);
    float day=ramp(-.172,.234,sunlight);
    float forward=pow(saturate(dot(sun.xz,rd.xz)),3.21);
    float3 rim=mix(float3(.0029,.041,.059),float3(.014,.117,.141),day);
    rim+=float3(.733,.925,.813)*forward;
    float airHeight=max(0.f,tangentH);
    float3 upper=float3(.008,.044,.118)*(.43+.57*day);
    if(delta<=0.){
        // Slant-view optical depth falls away smoothly above the atmospheric limb.
        float haze=(1.-exp(-3.1*exp(-airHeight*.107)))/.95495;
        float halo=exp(-airHeight*.032);
        float through=ramp(.0,max(.006f,.985f*sqrt(c)/r0),-rd.y);
        float airglow=exp(-sq((airHeight-13.3)*.108));
        float3 blue=float3(.007,.049,.114)*airglow*(.52+.48*day);
        return space+((rim-upper)*haze+upper*halo+blue)*through;
    }
    float3 point=rx(normal,progress);
    float footprint=t*.00122/max(.071f,facing);
    float3 base=orbitalSurface(point,normal,rd,sun,a,footprint);
    // Drop elongated cloud shadows onto the surface before compositing the decks.
    float3 sunward=rx(sun,progress);
    float path=4.35/max(.14f,sunlight);
    float shadow=cloudMass(normalize(point*earthR+path*sunward),a,footprint+2.6,0.);
    float3 col=base*max(.29f,1.-.88*shadow);
    for(int k=0;k<2;k++){
        float high=float(k);
        float altitude=mix(3.7f,9.25f,high);
        float ci=(h-altitude)*(r0+earthR+altitude);
        float tc=ci/(b+sqrt(max(.0f,b*b-ci)));
        float3 pos=orbitalPoint(rd,tc,center,progress);
        float cover=cloudMass(pos,a,footprint,high);
        if(cover<.004)continue;
        float relief=cloudMass(normalize(pos*earthR+sunward*(2.34f+.96f*high)),a,footprint+.41,high);
        float veil=cloudMass(normalize(pos*earthR+sunward*(11.7f+6.3f*high)),a,footprint+4.15,high);
        float scatter=saturate(.42+.26*cover+1.78*(cover-relief)+.46*(cover-veil));
        float4 shafts=a.vol.sample(tile3,pos*earthR*.0163);
        scatter=saturate(scatter+.195*(shafts.g-.5)*ramp(5.4,.5,footprint));
        float3 lit=float3(1.038,.937,.786)*(.29+.84*day)*(.207+.433*sunlight+.24*forward);
        float3 shade=float3(.057,.079,.087)*(.42+.58*day);
        float3 cloud=mix(shade,lit,scatter)+float3(.203,.174,.135)*ramp(.37,1.,cover)*day*scatter;
        float alpha=1.-exp(-cover*(2.44-.99*high)/max(.48f,facing));
        col=mix(col,cloud,alpha);
    }
    // Slant air mass, approximating a spherical exponential density profile.
    float mass=2./(facing+sqrt(facing*facing+.00339));
    float3 trans=exp(-float3(.094,.139,.204)*mass);
    float3 air=mix(float3(.003,.022,.031),float3(.049,.097,.126),day);
    air+=float3(.308,.317,.286)*forward;
    col=col*trans+air*(1.-trans);
    col+=float3(.06,.074,.066)*pow(mu,4.);
    float gradient=exp(-facing*(8.27+2.92*forward));
    col=mix(col,air,.154*gradient);
    return mix(col,rim+space,gradient);
}
