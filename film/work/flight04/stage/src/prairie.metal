// Scene 1. Link after m_3ground, before m_9main. Uses only the existing maps.
// Call for terrain and the herd (materials >=65), leaving the performer unchanged.

float prairieShade(float2 p){
    // The camera emerges from a patch of cloud shadow into dry, open savanna.
    float f=fb(p*.012);
    float b=fb(p*.0031+8.12);
    float rim=abs(p.y-548.+.17*p.x+155.*(f-.5)+50.*(b-.5));
    return 1.-.64*ramp(109.,29.,rim)-.19*ramp(.52,.865,b);
}
float3 prairieCoat(Surface s,float3 n,float3 d){
    float3 local=float3(s.uv,s.aux);
    float h=local.y;
    float flank=abs(local.x);
    float grain=noise(float2(local.z*87.,h*34.)+local.x*29.);
    float3 coat=float3(.125,.092,.064);
    if(s.mat==65){
        // Blue wildebeest, darker shoulders with a brindled flank.
        float rug=saturate(.72+.35*sin(local.z*41.+sin(h*8.)+flank*5.));
        float shadow=ramp(.06,.79,local.z)*ramp(1.32,.91,h);
        coat=mix(float3(.071,.046,.029),float3(.199,.137,.079),.62*rug+.28*grain);
        coat*=.76+.28*ramp(.7,1.4,h)-.46*shadow;
    }else if(s.mat==67){
        // A broken, narrow network of pale lines between irregular giraffe patches.
        float2 pos=float2(local.z+.71*flank,local.y)*4.62+fb(local.zy*9.)*.22;
        float2 j=floor(pos);
        float a=9.,b=9.;
        for(int i=-1;i<2;i++)for(int k=-1;k<2;k++){
            float2 q=j+float2(i,k);
            float2 delta=q+.11+.78*float2(hash(q),hash(q+25.61))-pos;
            float e=dot(delta,delta);b=min(b,max(a,e));a=min(a,e);
        }
        float fill=ramp(.014,.091,sqrt(b)-sqrt(a))*ramp(.31,.96,h);
        coat=mix(float3(.613,.414,.219),float3(.224,.089,.027),fill);
    }else if(s.mat==68){
        float z=local.z;
        float phase=(z+.21*sin(h*4.+z*1.72)+.64*sq(h-1.13)*ramp(.13,-.66,z))*46.;
        // Rump bands sweep diagonally toward the tail instead of concentric rings.
        float bend=ramp(-.14,-.71,z);
        phase=mix(phase,39.*(.39*z-.68*h+flank*.38)+3.8*sin(4.14*h),bend);
        phase+=1.17*sin(z*15.+h*5.7)+flank*5.;
        phase=mix(phase,h*53.+flank*3.4+z*6.,ramp(.861,.662,h));
        float white=ramp(-.28,.28,sin(phase)+.24*cos(phase*.47));
        white=mix(white,.47,ramp(44.,132.,s.distance));
        coat=mix(float3(.029,.023,.018),float3(.522,.464,.388),white);
    }else if(s.mat==66)coat=float3(.031,.020,.013);
    else if(s.mat==69)coat=float3(.105,.07,.051);
    else if(s.mat==70)coat=float3(.011,.008,.006);
    else if(s.mat==71)coat=float3(.294,.214,.139);
    coat*=.89+.18*grain;
    return coat;
}

float3 prairieLight(Surface s,float3 eye,float3 d,float3 sun,Geo set,Geo actor,Assets a,constant Params& p,bool live){
    float r=s.distance;
    float3 x=s.p+(live?eye:float3(0.));
    float3 n=s.N;
    int m=s.mat;
    float3 org=x+s.Ng*max(.0011f,.000009f*r);
    // Keep the distant mountain treatment separate from the close grass.
    if(m==20 && s.aux>.995){
        float3 far=land(s,eye,d,sun,set,actor,a,p);
        if(x.y>408.){
            float folds=fb(x.xz*.00681+float2(.00472,.0138)*x.y);
            float channel=fb(x.xz*.0341+float2(.00031,.0022)*x.y);
            float cap=ramp(640.,1080.,x.y+(folds-.5)*497.+(channel-.5)*273.);
            float slope=ramp(.41,.89,n.y+(folds-.48)*.34);
            float mantle=saturate(cap*(.146+1.23*slope+.25*(channel-.47)));
            float3 blueIce=float3(.273,.372,.408)*(.58+.5*channel);
            float3 ridge=float3(.928,.893,.771)*(.76+.38*folds);
            float sunward=saturate(dot(sun,n)+.13);
            float3 rock=far*float3(.686,.747,.779);
            return mix(mix(far,rock,ramp(408.,742.,x.y)),blueIce+ridge*sunward,mantle);
        }
        return far;
    }
    float shade=prairieShade(x.xz);
    float3 base=.2;
    float3 sheen=0;
    float rough=.72, f0=.016, occlusion=1.;
    float back=saturate(dot(d,sun));
    if(m==20){
        float2 xz=x.xz;
        float f=fb(xz*.041+.52);
        float maturity=fb(xz*.263+f*.35);
        float2 uv=xz*.31+float2(f,maturity)*.054;
        float grazing=max(.24f,abs(dot(n,d)));
        float lod=max(0.f,log2(13007.*r*.31/(p.w*grazing))-.46);
        // Parallax within the mat of dried blades, independent of the mesh tussocks.
        float blade=.52;
        if(r<69.){
            float2 stepUV=d.xz*(.224*.31/grazing)+float2(-.018,.014);
            float2 sampleUV=uv;
            float remaining=1.;
            for(int k=0;k<6;k++){
                float h=.935-.163*float(k);
                float2 p1=uv-stepUV*h;
                float2 fibre=a.maps.sample(tiled,p1,8,level(lod+.23)).rg;
                float wt=remaining*ramp(h-.076,h+.126,.46+1.13*(fibre.g-.59)+.37*(fibre.r-.67));
                sampleUV+=wt*(p1-uv);
                blade+=wt*(h-.52);
                remaining-=wt;
            }
            uv=mix(uv,sampleUV,ramp(69.,29.,r));
        }
        float3 straw=a.maps.sample(tiled,uv,8,level(lod)).rgb;
        float2 height=a.maps.sample(tiled,uv,9,level(lod)).xy*2.-1.;
        float2 b=float2(.62*xz.x+.786*xz.y,.62*xz.y-.786*xz.x);
        float3 other=a.maps.sample(tiled,b*.078,8,level(max(.0f,lod-2.01f))).rgb;
        float strip=fb(b*float2(.52,.152)+.49*f);
        float var=dot(straw,LUMA)-.593;
        float mid=dot(other,LUMA)-.593;
        float chopped=.157+1.37*var+.71*mid+.32*maturity+.51*strip-.31*(.53-blade);
        float green=win(xz.y+f*94.,405.,581.,664.,843.);
        green=saturate(green*(.25+.64*ramp(.31,.68,maturity))+.3*ramp(.62,.89,f));
        float3 dry=mix(float3(.158,.098,.047),float3(.506,.371,.194),ramp(.04,.935,chopped));
        float3 greenish=mix(float3(.096,.091,.025),float3(.237,.243,.074),ramp(.22,.78,chopped));
        base=mix(dry,greenish,green)*(.634+.29*f+.153*strip+.27*mid+.087*blade);
        n=normalize(n+.59*float3(height.x,0.,-height.y));
        float3 grassLight=base*(.021+.036*pow(back,4.));
        sheen=grassLight;
        if (s.aux>.014){
            float3 far=land(s,eye,d,sun,set,actor,a,p);
            // The old distant terrain can be updated independently.
            if (s.aux>.58)return far;
            float t=ramp(.014,.58,s.aux);
            float3 low=base*(float3(.17,.235,.29)+float3(1.38,1.18,.953)*shade*saturate(dot(n,sun)));
            return mix(low,far,t);
        }
        occlusion=.86+.24*saturate(chopped);
    }else if(m==21){
        // Two-sided leaflet transmission and a warm sky edge.
        float weather=noise(x.xz*.83+x.y*.43);
        float grain=noise(x.xz*31.+x.y*13.);
        float tone=saturate(.74*s.aux+.29*weather+.12*grain);
        base=mix(float3(.021,.021,.007),float3(.157,.161,.044),tone);
        n=normalize(.68*n+.36*UP);
        sheen=base*(.027+.57*pow(back,4.)+.13*weather);
        rough=.64;
        f0=.008;
    }else if(m==22){
        float bark=fb(float2(x.x+x.z*.67,x.y*.12)*15.8);
        float grain=noise(float2(x.z-x.x*.23,x.y*.11)*73.);
        base=mix(float3(.041,.024,.011),float3(.207,.154,.096),.63*bark+.32*grain);
        n=normalize(n+float3(bark-.5,0.,grain-.5)*.41);
    }else if(m==23){
        float tip=s.uv.x;
        float green=win(x.z,389.,531.,654.,781.);
        base=mix(float3(.395,.243,.094),float3(.625,.458,.246),s.aux);
        base=mix(base,float3(.202,.209,.061),green*.64);
        base*=.67+.41*tip+.093*s.uv.y;
        n=normalize(n*.33+UP);
        sheen=base*(.048+.14*pow(back,6.));
    }else{
        base=prairieCoat(s,n,d);
        float edge=pow(1.-saturate(-dot(d,n)),3.);
        sheen=(float3(.048,.033,.019)+.23*base)*edge*(.21+pow(back,5.));
        f0=.009;rough=.63;
        if(m==70){f0=.069;rough=.29;}
        if(r<54.)occlusion*=aoFactor(s.p+s.Ng*.001,s.Ng,actor,.41,3);
    }
    float nl=saturate(dot(n,sun));
    if(m==21)nl=max(nl,.38*abs(dot(n,sun)));
    if(m==23)nl=mix(.54f,nl,.59f);
    float visibility=1.;
    if(nl>0){
        Hit block=intersectScene(set,org,sun,max(.001f,.000007f*r),3900.f);
        if(block.distance<3900.f){
            int occMat=int(set.v[set.idx[3*block.id]].mat+.5);
            visibility=occMat==23?.39:occMat==21?.17:0.;
        }
        if(r<144.&&blocked(actor,org-eye,sun,45.,.0012f))visibility=.025;
    }
    float up=saturate(n.y*.5+.5);
    float3 sky=mix(float3(.135,.094,.054),float3(.144,.187,.242),up);
    float3 light=float3(1.46,1.219,.967);
    float3 ambient=sky*occlusion*(.69+.31*shade);
    float3 direct=light*visibility*shade;
    return base*(ambient+direct*nl)+sheen*(.36+.64*shade)
           +direct*.41*min(.61f,shine(n,sun,-d,rough,f0));
}

// Hoof-level dust follows the two separating flanks and is clipped by the first
// ray hit. One short integration through each visible plume, in world space.
float3 prairieDust(float3 c,float dist,float3 eye,float3 d,float3 sun,Assets a,Frame q){
    if(dist<1.8f||q.f<3666.f||abs(d.y)>.86f)return c;
    float amount=0.;
    for(int zone=0;zone<3;zone++){
        float age=(q.f-(zone==0?3691.f:zone==1?3741.f:3755.f))*1001.f/24000.f;
        if(age<-.83f||age>2.31f)continue;
        float strength=win(age,-.83,-.12,.97,2.31);
        float z0=zone==0?944.f:zone==1?1170.f:1226.f;
        float2 center=float2(19.*sin(z0*.0057)+.032*z0,z0);
        float projected=dot(center-eye.xz,d.xz)/max(.05f,dot(d.xz,d.xz));
        float start=max(.23f,projected-28.f),stop=min(dist,projected+28.f);
        if(start>=stop)continue;
        float step=(stop-start)/7.f;
        for(int k=0;k<7;k++){
            float3 pos=eye+d*(start+(.5f+float(k))*step);
            float2 gap=pos.xz-center;
            float drift=gap.x-.043*gap.y-1.6*age;
            float u=abs(drift)-12.-3.6*age;
            float dz=gap.y-(drift>0.?6.:-4.);
            float coverage=ramp(1.57,.06,sq(u/12.)+sq(dz/(zone==0?25.:13.)));
            if(coverage<.01)continue;
            float x=pos.x,z=pos.z;
            float y=1.3*sin(.018*z+.014*x)+2.8*sin(.011*z-.023*x)+
                    .5*cos(.036*z+.037*x)+.3*sin(.053*z-.007*x);
            float height=pos.y-y;
            float4 detail=a.vol.sample(tile3,(pos-float3(1.66,.93,.89)*age)*.035);
            float puff=saturate(.068+.65*detail.g+.47*detail.r-.23*detail.a);
            float top=1.78+1.05*age+1.61*(detail.r-.5)+.7*(detail.a-.5);
            float envelope=ramp(top,.13,height)*ramp(-.12,.31,height);
            amount+=step*.108*puff*envelope*coverage*strength;
        }
    }
    float back=pow(saturate(dot(d,sun)),3.);
    float3 dust=mix(float3(.357,.232,.122),float3(.766,.539,.299),.14+.81*back);
    return mix(c,dust,1.-exp(-amount));
}
