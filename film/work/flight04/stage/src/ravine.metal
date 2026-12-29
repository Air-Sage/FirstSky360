// Insert immediately before land() and call when p.q.scene == 3.
// Uses the existing rock_face_03 and rocky_terrain color/normal pairs, with
// wavelength-aware sampling. All coordinates are stationary in world space.
float3 ravineRadiance(Surface s,float3 eye,float3 d,float3 sun,Geo set,Geo actor,Assets a,constant Params& p){
    float3 x=s.p;
    float r=s.distance;
    float3 n=normalize(mix(s.N,s.Ng,.235f));
    float3 org=x+s.Ng*max(.0022f,r*.000012f);
    float ground=s.mat==30?saturate(s.aux):0.f;
    float block=s.mat==32?1.f:0.f;
    float pixel=TWO*r/(p.w*max(.24f,abs(dot(n,d))));
    float fine=1.-ramp(.095,.47,pixel);
    float mid=1.-ramp(.56,2.21,pixel);
    float broad=fb(float2(x.x*.0154+x.z*.0087,x.z*.0131+x.y*.0159));
    float broken=fb(float2(x.x*.117+x.z*.045+x.y*.047,x.z*.126-x.x*.069-x.y*.105));
    float bed=x.y+.013*x.x-.018*x.z+2.24*sin(.014*x.x+.006*x.z)+.47*sin(.036*x.z+.019*x.x);
    float warp=(broken-.49)*1.07+(broad-.48)*3.457;
    float hardness=noise(float2(.34*bed+.32*warp,broad*3.43));
    float feather=noise(float2(1.56*bed+warp,x.z*.13+x.x*.061));
    float joint=x.z*.104+x.x*.063-x.y*.0053+broken*.157+.14*sin(.058*x.z+.13*x.x);
    float fault=noise(float2(joint*1.418+.16*warp,x.y*.039+.052*x.x+broken*.24));
    float rift=ramp(.128,.022,abs(fault-.48))*(.27+.73*broken)*mid;
    float seam=ramp(.18,.031,hardness)*mid+.41*ramp(.166,.039,feather)*fine;
    float patina=noise(float2(joint*.84+x.y*.0049,x.y*.051+broken*.54));
    float cavity=clamp(s.uv.x,-.28f,.87f);
    float3 bent=x+float3(.24*warp,.31*warp,.21*warp);
    TexturePair rough=terrainDetail(bent,n,d,r,a,2,7.61,p.w);
    float3 sheer=x+float3(2.78*warp,.71*warp,.99*warp);
    float turn=.461;
    TexturePair chunks=terrainDetail(ry(sheer,turn)+float3(57.,12.,-21.),ry(n,turn),ry(d,turn),r,a,4,25.7,p.w);
    chunks.normal=ry(chunks.normal,-turn);
    float rockLum=dot(rough.color,LUMA);
    float shelfLum=dot(chunks.color,LUMA);
    // Dry cement, worn faces and desert varnish have different roughness.
    float cap=ramp(.46,.89,n.y+.31*(broken-.5));
    float sand=ramp(.33,.97,ground+.63*cap+.46*(broken-.53)-.43*block);
    float3 base=mix(float3(.068,.060,.053),float3(.224,.166,.126),saturate(.32*patina+1.24*broad-.31));
    base=mix(base,float3(.321,.264,.199),sand*.79);
    float3 varnish=mix(float3(.78,.79,.81),float3(1.15,1.07,.97),hardness);
    float grains=clamp(1.+3.72*(rockLum-.427)+(1.87-.72*sand)*(shelfLum-.33),.21,1.89);
    float value=clamp(1.+1.42*(broken-.495)+.54*(patina-.47)+.16*(feather-.5)*fine,.34,1.67);
    base*=grains*value*mix(varnish,float3(1.),sand);
    base*=1.-(.49*seam+.54*rift)*(1.-.86*sand);
    if(s.mat==32)base*=.69+.45*s.aux;
    if(s.mat==33)base=float3(.109,.108,.062)*(.26+1.14*s.aux)*grains;
    float3 detail=(rough.normal*(.89-.32*sand)*fine+chunks.normal*(1.14-.41*sand)*mid);
    detail-=dot(n,detail)*n;
    n=normalize(n+detail+float3(.18,.64,.24)*(feather-.5)*fine*(1.-sand));
    float occ=max(.21f,1.-.68*cavity);
    if(r<114.){
        float reach=s.mat==33?1.18f:s.mat==32?4.8f:11.2f;
        occ*=mix(aoFactor(org,s.Ng,set,reach,3),1.f,ramp(58.,114.,r));
    }
    float ndl=saturate(dot(n,sun));
    float vis=ndl>.0&&!blocked(set,org,sun,2330.,max(.001f,r*.000008f))?1.f:0.f;
    if(vis>0.&&r<26.&&blocked(actor,org-eye,sun,32.))vis=0.;
    float up=saturate(.51+.47*n.y);
    float3 bounced=mix(float3(.071,.067,.057),float3(.201,.22,.218),up);
    float relief=win(p.q.f,4099.,4112.,4138.,4152.)+.83*win(p.q.f,4498.,4512.,4526.,4536.);
    float veil=win(p.q.f,4530.,4546.,4566.,4572.);
    float3 diffuse=base*(bounced+float3(.103,.087,.065)*relief+float3(.156,.139,.107)*veil)*occ;
    diffuse+=float3(.0044,.0031,.0025)*relief*(.52+.48*grains)*(.67+.33*up);
    diffuse+=veil*float3(.011,.012,.009)*(.62+.38*grains);
    float3 direct=float3(1.68,1.51,1.34);
    float roughness=.61+.16*broken+.084*sand;
    float glint=min(.14f,shine(n,sun,-d,roughness,.025f));
    float3 lit=base*ndl+.46*glint;
    return diffuse+lit*direct*vis*mix(.63,1.f,occ);
}
