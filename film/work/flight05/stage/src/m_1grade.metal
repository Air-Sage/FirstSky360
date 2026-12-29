float3 from709(float3 srgb){
    float3 z=pow(clamp(srgb,.001f,.984f),float3(2.117));
    float3 b=.03-.59*z,x=2.51-2.43*z;
    return max(float3(0.),(sqrt(b*b+.56*x*z)-b)/max(float3(.01),2.*x));
}
