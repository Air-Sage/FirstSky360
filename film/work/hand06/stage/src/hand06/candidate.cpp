#include <cstdlib>
#include <cstdio>
float rollDelta=0.f,handDelta=0.f,shaftDelta=0.f,diveDelta=0.f;
#include "candidate.hpp"
int main(int argc,char **argv){
  std::ifstream fp("work/path.bin",std::ios::binary);Frame q;Actor a;
  float frame=atof(argv[1]);int left=atoi(argv[2]);int i=lroundf(frame*2);
  fp.seekg(i*sizeof(q));fp.read((char*)&q,sizeof(q));fwrite(&q,sizeof(q),1,stdout);
  while(scanf("%f %f %f %f",&rollDelta,&handDelta,&shaftDelta,&diveDelta)==4){
     a.build(q);
     int start=-1,end=-1;
     for(int k=0;k<a.v.size();k++){
       if(a.v[k].m==55 && (k==0||a.v[k-1].m!=55)){
         if(start<0||!left){start=k;end=k;}
         while(end<a.v.size()&&a.v[end].m==55)end++;
       }
     }
     while(start>0&&a.v[start-1].m==50)start--;
     std::vector<Face> faces;
     for(auto t:a.tri)if(t.i>=start&&t.j>=start&&t.k>=start&&t.i<end&&t.j<end&&t.k<end)
        faces.push_back({t.i-start,t.j-start,t.k-start});
     int n=end-start,m=faces.size();
     fwrite(&n,4,1,stdout);fwrite(&m,4,1,stdout);
     fwrite(&a.v[start],sizeof(V),n,stdout);fwrite(faces.data(),sizeof(Face),m,stdout);
  }
}
