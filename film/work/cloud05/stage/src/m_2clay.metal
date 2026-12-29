float aoFactor(float3 point,float3 n,Geo m,float maxDist,int count){
    float3 U=safeunit(cross(n,abs(n.y)>.81?float3(1,0,0):float3(0,1,0))),V=cross(n,U);
    float total=0;
    for(int k=0;k<count;k++){
        float a=k*2.399963+.521;
        float b=(k+.514)/float(count);
        float3 dir=U*cos(a)+V*sin(a);
        float3 d=n*sqrt(1.-b)+dir*sqrt(b);
        Hit hit=intersectScene(m,point,d,.00045f,maxDist);
        total+=max(0.f,1.-hit.distance/maxDist);
    }
    return 1.-.845*total/float(count);
}
float3 clay(Surface s,float3 eye,float3 d,float3 sun,Geo set,Geo actor,Assets a,constant Params& p,bool live){
    float3 w=s.p+(live?eye:float3(0));
    float3 n=s.N;
    float3 org=w+s.Ng*max(.00095f,s.distance*.000006f);
    float r=s.distance;
    float t=dot(n,sun);
    bool shadow=t<0||blocked(set,org,sun,540.f)||blocked(actor,org-eye,sun,2.56f);
    float k=s.mat>=10&&s.mat<=15?.45:s.mat>=50?.57:.85;
    float3 c=k*(float3(.109,.15,.19)*(.71+.5*n.y)+(shadow?0.f:t)*float3(1.52,1.15,.811));
    if(r<4)c*=aoFactor(org,n,set,.56,4)*aoFactor(org-eye,n,actor,.342,4);
    return c;
}

