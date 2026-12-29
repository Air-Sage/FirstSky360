#define RENDER_HAND_ATTRIBUTES 1
#include <body.hpp>
#include <cstdio>
#include <cassert>
// Extract the posed surface exactly as it enters Metal, without large world
// coordinate rounding. Blender's vertical direction is +Z.
int main(){
  std::ifstream file("work/path.bin",std::ios::binary);
  Actor a;
  std::ofstream grip("work/studio/load/keys.tsv");
  const float X=.23f,Y=280.f,Z=2529.074f;
  int base=2982,hi=3078;
  for(int q2=base*2;q2<hi*2;q2++){
    Frame q;file.seekg(q2*sizeof(Frame));file.read(reinterpret_cast<char*>(&q),sizeof q);
    assert(file);
    a.build(q);
    int fi=-1,count=0;
    for(int i=0;i<a.v.size();i++)if(int(a.v[i].m+.5f)==55){
        if(count++==13194)fi=i;
    }
    assert(count==2*13194 && fi>0);
    int lo=fi;
    while(lo&&a.v[lo-1].m==50.f)--lo;
    const int n=fi-lo;
    assert(n%77==0&&n>=77*75);
    int N=77*145;
    if(q2==2*base){
        std::fprintf(stderr,"cuff actual %d, taking %d near hand\n",n,N);
        std::vector<float> uv;
        for(int i=lo;i<lo+N;i++){auto &w=a.v[i];uv.push_back(w.u);uv.push_back(w.v/.306f);}
        assert(lo+N<=fi);
        std::ofstream f("work/studio/load/cuff.tex",std::ios::binary);f.write((char*)uv.data(),uv.size()*sizeof(float));
    }
    std::vector<P> mesh;
    int skin=std::lround((a.v[fi].m-54.5f)*262144.f);
    grip<<q.f<<"\t"<<((skin>>7)&63)/63.f<<"\n";
    for(int i=fi;i<fi+13194;i++){
        auto &v=a.v[i];P p=v.p;
        mesh.push_back({p.x+(q.x-X),p.z+(q.z-Z),p.y+(q.y-Y)});
    }
    for(int i=lo;i<lo+N;i++){
        auto &v=a.v[i];P p=v.p;
        mesh.push_back({p.x+(q.x-X),p.z+(q.z-Z),p.y+(q.y-Y)});
    }
    mesh.push_back({q.x-X,q.z-Z,q.y-Y});
    mesh.push_back({q.yaw,q.pitch,q.roll});
    assert(std::fwrite(mesh.data(),sizeof(P),mesh.size(),stdout)==mesh.size());
  }
  return 0;
}
