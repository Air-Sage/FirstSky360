#include <iostream>
#include <fstream>
#include "body.hpp"
int main(){
    std::ifstream fp("work/path.bin",std::ios::binary);
    Frame p;Actor a;int n=0;float nearest=1000;float nearestF=0;float mat=0;
    while(fp.read((char*)&p,sizeof p)){
        if(n++%4!=0)continue;
        a.build(p);
        float d=1e9,md=1e9,hand=1e8;int which=0;
        for(auto &v:a.v) {
            if(!std::isfinite(v.p.x+v.p.y+v.p.z+v.n.x+v.n.y+v.n.z))return 9;
            if(v.m<50||v.m>60)continue;
            float x=len(v.p);if(x<d){d=x;which=v.m;}
            if(v.m==55&&v.p.x>0)hand=min(hand,v.p.y+p.y-p.ground);
            md=min(md,v.p.y+p.y-p.ground);
        }
        if(d<nearest){nearest=d;nearestF=p.f;mat=which;}
        if(n%200==1||p.f==2108||p.f==3040||p.f==3154) printf("%.1f %.4f %d %.4f %.4f %zu %zu\n",p.f,d,which,md,hand,a.v.size(),a.tri.size());
    }
    std::cerr<<"min "<<nearest<<" frm "<<nearestF<<" mat "<<mat<<std::endl;
}
