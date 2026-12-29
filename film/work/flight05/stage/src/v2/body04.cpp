#include <iostream>
#include <cstdio>
#include "../body.hpp"
#include "surf.hpp"
#include "frost.hpp"
int main(){
    Frame q;Actor a;
    puts("frame,scene,nearest,material,minY,matLow,extent,numVert,numTri,minHand,minPalm,minBoot,minCape,leak,spanXZ");
    while(std::cin.read(reinterpret_cast<char*>(&q),sizeof q)){
        a.build(q);footFragments(a,q);bowSpray(a,q);
        float nearest=100,md=0,minY=10000000,my=0,width=0,hand=99,palm=99,boot=99,cape=99,leak=0,spanXZ=0;
        for(auto &v:a.v){
            if(!std::isfinite(v.p.x+v.p.y+v.p.z+v.n.x+v.n.y+v.n.z))return 10;
            if(v.m<50.f||v.m>60.f)continue;
            auto r=len(v.p);
            if(r<nearest){nearest=r;md=v.m;}
            if(v.m==55.f)hand=min(hand,r);
            if(v.m==56.f)palm=min(palm,r);
            if(v.m==53.f)cape=min(cape,r);
            if(v.m==59.f)boot=min(boot,r);
            float y=q.y+v.p.y;
            width=max(width,r);
            spanXZ=max(spanXZ,hypotf(v.p.x,v.p.z));
            if(y<minY){minY=y;my=v.m;}
            if(q.f<1500.f && q.y<3.1f && y<.05f){
                // World-space vertex to actor launchHeight's local basis.
                auto local=rotY(v.p,-q.yaw+q.head);
                leak=min(leak,y-a.launchHeight(local));
            }
        }
        printf("%.1f,%d,%.5f,%.0f,%.5f,%.0f,%.5f,%zu,%zu,%.5f,%.5f,%.5f,%.5f,%.5f,%.5f\n",q.f,(int)q.scene,nearest,md,minY,my,width,a.v.size(),a.tri.size(),hand,palm,boot,cape,leak,spanXZ);
    }
    return 0;
}
