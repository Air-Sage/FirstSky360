// Guaranteed bound on distance to static bank geometry for every interval.
// Sample spacing at most 0.4 m. Distance to triangles is 1-Lipschitz.
#include <algorithm>
#include <array>
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <fstream>
#include <vector>
using namespace std;
struct P{
 double x,y,z;
 P operator+(P p) const{return {x+p.x,y+p.y,z+p.z};}
 P operator-(P p) const{return {x-p.x,y-p.y,z-p.z};}
 P operator*(double c) const{return {x*c,y*c,z*c};}
};
double dot(P a,P b){return a.x*b.x+a.y*b.y+a.z*b.z;}
double norm(P a){return sqrt(dot(a,a));}
P closest(P p,P a,P b,P c){
 P ab=b-a,ac=c-a,ap=p-a;
 double x=dot(ab,ap),y=dot(ac,ap);
 if(x<=0 && y<=0)return a;
 P bp=p-b;
 double u=dot(ab,bp),v=dot(ac,bp);
 if(u>=0 && v<=u)return b;
 double z=x*v-u*y;
 if(z<=0 && x>=0 && u<=0 && x>u)return a+ab*(x/(x-u));
 P cp=p-c;
 double i=dot(ab,cp),j=dot(ac,cp);
 if(j>=0 && i<=j)return c;
 double k=i*y-x*j;
 if(k<=0 && y>=0 && j<=0 && y>j)return a+ac*(y/(y-j));
 double l=u*j-i*v;
 if(l<=0 && v>=u && i>=j && v-u+i-j>0)return b+(c-b)*((v-u)/(v-u+i-j));
 if(l+k+z<1e-20)return b;
 return a+ab*(k/(l+k+z))+ac*(z/(l+k+z));
}
template<class T>vector<T> read(const char *name){
 ifstream s(name,ios::binary|ios::ate);
 size_t n=s.tellg();if(!s || n%sizeof(T))abort();
 s.seekg(0); vector<T> r(n/sizeof(T)); s.read((char*)r.data(),n);
 return r;
}
int main(){
 using V=array<float,10>;
 auto v=read<V>("work/set3.vtx");auto f=read<array<int,3>>("work/set3.idx");auto q=read<array<float,24>>("work/path.bin");
 auto pos=[](auto s){return P{s[0],s[1],s[2]};};
 struct Way{P p; double f;double distance=8.;int mat=0;};
 vector<Way> path;
 double maxStep=0;
 for(int i=2*4050;i<2*4589;i++){
    P a=pos(q[i]),ab=pos(q[i+1])-a;
    int n=ceil(norm(ab)/.4); maxStep=max(maxStep,norm(ab)/n);
    for(int j=0;j<n;j++){double t=double(j)/n;path.push_back({a+ab*t,.5*(i+t)});}
 }
 path.push_back({pos(q[2*4589]),4589});
 for(auto tri:f){
    P a=pos(v[tri[0]]),b=pos(v[tri[1]]),c=pos(v[tri[2]]);
    double lo=min({a.z,b.z,c.z})-8.,hi=max({a.z,b.z,c.z})+8.;
    if(hi<0.||lo>path.back().p.z)continue;
    double lx=min({a.x,b.x,c.x})-8.,hx=max({a.x,b.x,c.x})+8.;
    if(lx>50.||hx< -500.)continue;
    double ly=min({a.y,b.y,c.y})-8.,hy=max({a.y,b.y,c.y})+8.;
    auto i=lower_bound(path.begin(),path.end(),lo,[](auto& r,double z){return r.p.z<z;});
    for(;i!=path.end()&&i->p.z<=hi;++i){
        auto p=i->p;if(p.x<lx||p.x>hx||p.y<ly||p.y>hy)continue;
        double d=norm(p-closest(p,a,b,c));
        if(i->distance>d){i->distance=d;i->mat=v[tri[0]][8];}
    }
 }
 double m=8;int ii=0;FILE *out=fopen("work/revision/valleyClear.csv","w");
 fprintf(out,"frame,clearance_capped_at_8m,material\n");
 for(int i=0;i<path.size();i++){
    auto &q=path[i];if(q.distance<m){m=q.distance;ii=i;}
    fprintf(out,"%.6f,%.5f,%d\n",q.f,q.distance,q.mat);
 }
 fclose(out);
 printf("%zu tris, %zu stations, closest %.3f m @ F%.3f material %d, guaranteed continuous lower bound %.3f m\n",f.size(),path.size(),m,path[ii].f,path[ii].mat,m-.5*maxStep);
 return m-.5*maxStep<3.1?5:0;
}
