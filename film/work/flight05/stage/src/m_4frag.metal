// Split ice carries a crystalline fracture line at the perimeter of each physical plate.
float3 fractureLight(Surface s,float3 eye,float3 d,float3 sun,Geo set,Geo actor,Assets a,constant Params& p){
    if(s.mat==76){
        float scatter=.11+.94*sq(s.aux);
        return mix(float3(.089,.196,.293),float3(.787,.93,1.14),scatter);
    }
    if(s.mat==77){
        float3 u=normalize(.36*s.Ng+.64*s.N);
        auto strata=terrainDetail(s.p+float3(s.aux,0.,0.),u,d,s.distance,a,2,.83+1.21*s.aux,p.w);
        float3 pt=float3(s.uv.x*.21,s.uv.y*.21,s.aux);
        float4 fine=a.vol.sample(tile3,pt+.126*s.p);
        float4 vein=a.vol.sample(tile3,pt*2.85+.06*fine.abg);
        u=normalize(u+.382*(fine.rgb-.5)+.26*(vein.gra-.5)+.71*strata.normal);
        float snow=ramp(.351,.81,.66*s.aux+.21*fine.b+.21*(u.y+.46));
        float3 mineral=float3(.051,.077,.088)*(.42+1.21*fine.r+.39*fine.a+.31*vein.g);
        float3 cover=float3(.328,.436,.493)*(.57+.94*fine.g);
        mineral*=.41+1.61*strata.color;cover*=.59+1.15*strata.color;
        float o=.61+.49*u.y;
        return mix(mineral,cover,snow)*(.117+.291*o+.531*saturate(dot(u,sun)));
    }
    float3 x=s.p+eye;
    float3 n=normalize(mix(s.Ng,s.N,s.mat==75?.69:.12));
    float3 q=x-float3(-21.,371.,2316.);
    float3 u=normalize(float3(14.,-61.,122.));
    float z=dot(q,u);
    float3 r=q-u*z;
    float side=saturate(1.-.215*length(r));
    float4 low=a.vol.sample(tile3,q*.0186);
    float4 detail=a.vol.sample(tile3,q*.1914+.016*low.grb);
    float4 micro=a.vol.sample(tile3,q*.784+.051*detail.grb);
    float4 layer=a.vol.sample(tile3,float3(q.x*.027,q.y*.107+.054*q.x,q.z*.05)+.065*low.bga);
    float edge=abs(.19*(micro.b-.5)+.54*(detail.r-.5)+.79*(layer.g-.5));
    float fracture=ramp(.013,.001,edge)*(.392+.51*low.b);
    float fog=clamp(.092+.47*detail.g+.53*layer.g+.38*(low.r-.5),0.,1.);
    float release=s.mat==73?ramp(1952.058,1952.28,p.q.f):ramp(1957.34,1957.735,p.q.f);
    float notch=.54*low.b+.26*micro.a+.31*detail.r;
    float rim=s.mat==75?.19:ramp(.113,.0,s.uv.x)*(.022+.967*release)*ramp(.218,.63,notch);
    float3 nc=normalize(n+.32*(detail.rab-.5)+.19*(micro.gbr-.5));
    float3 ragged=normalize(float3(.73*(detail.r-.5),.596*(low.g-.5),-1.));
    if(s.mat<75)nc=normalize(mix(ragged,nc,.34+.66*release));
    float3 crystal=q+refract(d,nc,.7624)*(.183+.427*detail.g);
    float4 gas=a.vol.sample(tile3,.444*crystal+.078*detail.gba);
    float4 veil=a.vol.sample(tile3,float3(.037*crystal.x,.159*crystal.y+.061*crystal.x,.04*crystal.z)+.011*gas.arg);
    float4 macro=a.vol.sample(tile3,.064*crystal+.039*veil.gba);
    float4 flaw=a.vol.sample(tile3,.021*crystal+.017*gas.grb);
    float nodule=abs(.68*(veil.b-.5)+.24*(gas.r-.5)+.32*(macro.g-.5)+.116*(detail.g-.5));
    float cracks=ramp(.024,.001,nodule)*(.24+.76*gas.g);
    float shards=ramp(.334,.719,.66*macro.a+.419*flaw.r+.238*(gas.g-.4));
    float fogOccl=.64+.22*detail.r+.284*veil.g+.37*(macro.b-.5)+.27*(micro.g-.5);
    float3 frostLuma=(.63+.54*layer.g)*float3(.091,.178,.224)*(.374*cracks+.46*shards+.24*gas.g);
    
    float crack=s.mat==75?.37:mix(1.,.19,s.uv.y)*pow(rim,4.);
    float nl=saturate(dot(nc,sun));
    float ndv=saturate(-dot(nc,d));
    float fresnel=.044+.54*pow(1.-ndv,4.);
    float up=saturate(.5+.5*nc.y);
    float3 ray=reflect(d,nc);
    float sheen=pow(abs(dot(ray,u)),11.);
    float3 cold=mix(float3(.005,.031,.055),float3(.093,.196,.264),fog);
    float3 body=cold*(.57+.82*up+.54*mix(.5,s.aux,release));
    float3 frost=float3(.122,.25,.293)*ramp(.47,.88,layer.b+.31*(detail.b-.32));
    body+=frost*(.23+.67*up);
    body+=float3(.084,.186,.24)*(.66*fracture+.61*crack+.44*rim)*(.5+.72*micro.g);
    body+=float3(.27,.46,.55)*(.56+1.92*sheen)*fresnel;
    float dir=nl>.0&&!blocked(set,x+.002*n,sun,1820.f)&&!blocked(actor,s.p+.002*n,sun,8.)?1.:0.;
    body+=float3(.92,.846,.73)*dir*(.27*nl+min(1.49f,shine(nc,sun,-d,.31,.042)));
    float aperture=win(p.q.f,1952.04,1952.28,1952.61,1953.33)+win(p.q.f,1957.31,1957.64,1957.89,1958.94);
    if(s.mat==73){
        // Unbroken entry face picks up the colour of the adjacent dark stone.
        auto rock=terrainDetail(q,n,d,s.distance,a,2,7.64,p.w);
        float3 mineral=sq(rock.color)*float3(.081,.155,.243);
        mineral+=float3(.006,.039,.074)*(.6+.79*gas.r+.63*detail.g);
        float ice=ramp(.216,.77,low.b+.18*(.37-layer.r))*.49;
        float shell=(1.-ramp(1952.087,1952.538,p.q.f))*(1.-ice);
        body=mix(body,mineral+float3(.014,.042,.057)*fog,shell);
        body+=frostLuma*(.37+.51*shards);
    }else if(s.mat==74){
        float glow=(.23+.77*side)*(.36+.71*layer.r+.25*micro.a);
        float translucence=(.65+.34*mix(veil.g,s.aux,release))*(.328+.461*shards+.58*crack+.61*fracture+.3*cracks);
        body+=float3(.291,.494,.571)*glow*translucence*(.628+aperture*.98);
        body+=frostLuma*(.68+shards);
    }else{
        body*=.692+.64*s.aux;
        body+=float3(.091,.136,.187)*(.39+.67*nl+.4*up);
    }
    float edgeOpacity=(1.-ndv)*(.94-.39*micro.r);
    if(s.mat<76 && release>.08 && s.distance<18.5){
        // The freshly exposed fracture faces cast rays through the surrounding set.
        float3 normal=normalize(nc+.081*(gas.rab-.5));
        if(dot(normal,d)>0.)normal=n;
        float3 thru=refract(d,normal,.764f);
        float3 start=x+.031*thru;
        Hit bg=intersectScene(set,start,thru,.016f,1200.f);
        float3 outside;
        if(bg.distance<1199.9){
            Surface prev=unpack(set,bg,start,thru);
            if(prev.mat>=5&&prev.mat<=8){
                outside=mix(float3(.012,.034,.061),float3(.193,.343,.442),saturate(dot(prev.N,float3(.1,.72,.31))+.27*detail.r+.26));
            }else{
                outside=float3(.51,.586,.648)*(.31+.68*saturate(dot(prev.N,sun)));
            }
        }else outside=sky(thru,sun,p.q,a,3);
        float weight=(.036+.427*shards)*(.2+.8*release)*(.31+.69*edgeOpacity);
        body=mix(body,outside*float3(.693,.84,.96),weight);
    }
    body*=fogOccl;
    if(s.mat==75){
        float variation=ramp(.25,.83,.48*layer.r+.36*micro.a+.32*detail.g);
        float rockLine=ramp(.514,.781,detail.b*.62+macro.r*.32+.16*micro.a);
        body*=.52+.73*variation;
        body=mix(body,float3(.041,.071,.091)*(.35+.75*nl),.47*rockLine);
    }
    float glint=pow(saturate(dot(ray,normalize(float3(-.57,.42,.84)))),19.);
    body+=float3(.63,.823,.883)*glint*(.32+1.45*aperture)*(.46+.45*micro.b);
    return body*(.74+.34*detail.b);
}
