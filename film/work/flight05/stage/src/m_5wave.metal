// Condensation front crossing the viewpoint. The cones are ray-integrated about
// a moving axis, so looking sideways and behind reveals the wake at the same time.
float3 condensation(float3 scene,float3 d,float range,float3 light,Frame q,Assets a,float2 sampleUV){
    float f=q.f;
    float phase=win(f,3332.,3339.,3355.,3374.);
    if(phase<.001||range<.38)return scene;
    float3 axis=look(normalize(float3(-.032,.143,.989)),q);
    float3 up=normalize(UP-dot(axis,UP)*axis);
    float3 right=cross(up,axis);
    float t=f-3343.;
    float ct=dot(d,axis),st=sqrt(max(0.f,1.-ct*ct));
    float reach=5.71+.334*t+.082*t*t;
    float R=max(.917,3.65+.34*t);
    float cone=1.-ramp(-4.,15.,t);
    float tail=saturate(.56-.18*ct);
    float mu=saturate(dot(d,light));
    float3 transverse=right*dot(d,right)+up*dot(d,up);
    float3 N=normalize(transverse + .002*axis);
    float3 jitter=N*float3(.293,.191,.244)+float3(.853,.501,-.373)+axis*(.037*t);
    float4 stream=a.vol.sample(tile3,jitter);
    float radius=R*(1.+.112*(stream.g-.5)+.086*(stream.r-.5));
    float lead=3.87-.78*t-.026*t*t;
    float collar=lead-.27*R+.49*(stream.b-.57);
    // Parameter at the closest approach to the moving, ragged pressure front.
    float mid=max(0.f,dot(d,axis*collar+radius*N));
    float start=max(.31f,mid-3.91f);
    float end=min(range,mid+4.28f);
    if(end<=start)return scene;
    float jitterT=hash(sampleUV);
    float ds=(end-start)/14.0f;
    float optical=0.f,bare=0.f;
    float3 grab=float3(0);
    for(uint j=0;j<14;j++){
        float r=start+(j+.33+.34*jitterT)*ds;
        float3 pos=d*r;
        float z=r*ct,rho=r*st;
        float3 vox=pos-axis*lead-axis*(.094*t)+jitter*.101;
        float4 billow=a.vol.sample(tile3,vox*.071);
        float4 frost=a.vol.sample(tile3,vox*.216+.036*billow.rgb);
        float ripple=.872*(billow.r-.5)+.374*(frost.g-.5)+.36*(billow.a-.52);
        float s=z-(lead-.29*rho+.042*rho*rho*.081)+ripple;
        float thick=.21+.24*tail+.044*rho;
        float mist=exp(-.88*sq(s/thick));
        float inside=(rho-radius+.37*ripple)/(.34+.294*radius);
        float core=exp(-.65*inside*inside);
        float edge=exp(-26.*sq(s+.158))*exp(-.91*inside*inside);
        float density=(mist*.69+edge*.269)*core*(.419+.61*billow.b+.527*billow.a+.181*frost.r);
        float residue=ramp(.28,2.2,-s)*exp(-abs(s)*.71)*ramp(.623,.218,.44*frost.r+.56*billow.r)*core;
        float w=ds*(density+.312*residue)*phase;
        optical+=w;
        bare+=ds*edge*.061*phase*billow.g;
        grab+=w*float3(billow.b,frost.r,billow.g);
    }
    float lerpV=1.-exp(-1.577*optical);
    float3 billows=grab/max(.01f,optical);
    float3 lightBlue=float3(.316,.471,.616)*(.73+.31*tail);
    float3 silver=float3(.931,.948,.918)*(1.07+.37*stream.g+.79*pow(mu,5.));
    float3 tint=mix(lightBlue,silver,.136+.51*billows.r+.32*billows.g);
    float inside=ramp(.18,.83,ct)*win(f,3333.,3341.,3344.,3350.);
    scene*=1.-.21*inside;
    scene=mix(scene,tint*(1.+.143*inside),lerpV);
    scene+=bare*float3(.811,.986,1.16);
    return scene;
}
