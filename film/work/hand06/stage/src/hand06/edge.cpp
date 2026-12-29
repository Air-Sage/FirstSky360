#include <cstdio>
#include <cstdlib>
#include <body.hpp>
int main(){
  std::ifstream file("work/path.bin",std::ios::binary);
  Actor a;
  struct Trait{float nail,warm,digit,thumb;}; std::vector<Trait> skin(13194);
  std::ifstream input("assets/wardrobe/skin.bin",std::ios::binary);input.read((char*)skin.data(),13194*sizeof(Trait)); if(!input)return 3;
  for(int j=2*2083;j<=2*2273;j++){
    Frame q;file.seekg(j*sizeof(Frame)); file.read(reinterpret_cast<char*>(&q),sizeof q);
    if(!file)return 1;
    a.build(q);
    int total=0,c[2]={};float best[2][6]={};
    for(auto&v:best) for(auto&k:v) k=1e5f;
    for(auto&v:a.v){
      if(v.m!=55.f)continue;
      int side=total++/13194;
      float delta=1000*(v.p.y-a.snow(rotY(v.p,q.head-q.yaw)));
      float x=v.u,z=v.v;
      auto attr=skin[(total-1)%13194];int part=int(attr.digit); if(part<0)part=attr.thumb>.58f ? 4 : (x < -22.45f?0:x<.54f?1:x<23.36f?2:3);
      if(z<(part==4?79.f:part==3?118.f:132.f))part=5;
      best[side][part]=std::min(delta,best[side][part]);
      if(delta<=1.1f)c[side]++;
    }
    if(total!=26388)return 2;
    for(int i=0;i<2;i++)std::printf("%.1f %d %d %.3f %.3f %.3f %.3f %.3f %.3f\n",q.f,i,c[i],best[i][0],best[i][1],best[i][2],best[i][3],best[i][4],best[i][5]);
  }
}
