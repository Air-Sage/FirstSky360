#include <cstdio>
#include <cstdlib>
#include <body.hpp>
int main(int argc,char**argv){
  std::ifstream file("work/path.bin",std::ios::binary);
  Actor a;
  int start=argc>1?int(std::atof(argv[1])*2):3020*2;
  int end=argc>2?int(std::atof(argv[2])*2):3226*2;
  int step=argc>3?std::atoi(argv[3]):1;
  for(int j=start;j<=end;j+=step){
    Frame q;file.seekg(j*sizeof(Frame));file.read(reinterpret_cast<char*>(&q),sizeof q);
    if(!file)return 1;
    a.build(q);
    float gap=1e5;int count=0;bool inside=false;P u;
    for(auto it=a.v.rbegin();it!=a.v.rend();++it){
      if(it->m!=55.f){if(inside)break;continue;}
      inside=true;
      float delta=1000*(it->p.y-a.snow(rotY(it->p,q.head-q.yaw)));
      if(delta<gap){gap=delta;u={it->u,it->aux,it->v};}
      if(delta<=1.f)count++;
    }
    std::printf("%.1f %.3f %d %.1f %.1f %.1f\n",q.f,gap,count,u.x,u.y,u.z);
  }
}
