// This program is built against FirstSky360's unmodified 05 geometry.
// It takes the delivered asset (mounted in an isolated working directory)
// through exactly the same wrist and knuckle correction as the VR renderer.
#include <cstdio>
#include <cstdlib>
#include <chrono>
#include <cassert>
#include <sstream>
#include <fstream>
#include "body.hpp"

int main(int argc,char** argv){
    assert(argc==3);
    Actor actor{};
    actor.q.f=actor.f=1582;
    actor.front=axisZ;actor.right=axisX;actor.up=axisY;actor.fly=1.f;
    actor.sleeve({0,0,-.652f},{0,0,-.306f},{},1,axisZ,axisY);
    U n=0;
    while(n<actor.v.size() && actor.v[n].v<.305f)n++;
    U m=0;
    while(m<actor.tri.size() && actor.tri[m].i<n && actor.tri[m].j<n && actor.tri[m].k<n)m++;
    assert(n>100 && m>100);
    fwrite(&n,4,1,stdout);fwrite(&m,4,1,stdout);
    fwrite(actor.tri.data(),sizeof(Face),m,stdout);
    fwrite(actor.v.data(),sizeof(V),n,stdout);
    int steps=atoi(argv[1]);
    float spread=atof(argv[2]);
    if(steps>0)for(int i=0;i<=steps;i++){
        actor.v.clear();
        actor.tri.clear();
        actor.hand({},axisZ,axisY,1.f,i/float(steps),spread,axisZ,0);
        std::vector<float> result;
        result.reserve(6*actor.v.size());
        for(auto const& v:actor.v){
            result.insert(result.end(),{1000.f*v.p.x,1000.f*v.p.y,1000.f*v.p.z,v.n.x,v.n.y,v.n.z});
        }
        fwrite(result.data(),sizeof(float),result.size(),stdout);
    }
}
