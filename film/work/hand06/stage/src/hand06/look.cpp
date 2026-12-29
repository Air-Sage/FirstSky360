#include <algorithm>
#include <cmath>
#include <vector>
using namespace std;
struct F{
 float x,y,z;
 inline F operator-(F a)const{return {x-a.x,y-a.y,z-a.z};}
 inline F operator+(F a)const{return {x+a.x,y+a.y,z+a.z};}
 inline F operator*(F a)const{return {x*a.x,y*a.y,z*a.z};}
 inline F operator*(float w)const{return {x*w,y*w,z*w};}
};
static inline float dp(F a,F b){return a.x*b.x+a.y*b.y+a.z*b.z;}
static inline F unit(F a){return a*(1.f/sqrtf(dp(a,a)+1.e-7f));}
struct T{int a,b,c;};
struct V{F p,n,c;};
extern "C" void raster(int w,int h,int n,V *v,int m,T *idx,unsigned char* image,float d){
 vector<float> z(w*h,-1.e4f);
 vector<F> N(w*h),C(w*h);
 for(int j=0;j<m;++j){
  T t=idx[j];V a=v[t.a],b=v[t.b],c=v[t.c];
  F u=b.p-a.p,p=c.p-a.p;
  float det=u.x*p.y-u.y*p.x;
  if(fabsf(det)<.0001f)continue;
  float inv=1.f/det;
  int x0=max(0,(int)floor(min({a.p.x,b.p.x,c.p.x}))),x1=min(w-1,(int)ceil(max({a.p.x,b.p.x,c.p.x})));
  int y0=max(0,(int)floor(min({a.p.y,b.p.y,c.p.y}))),y1=min(h-1,(int)ceil(max({a.p.y,b.p.y,c.p.y})));
  for(int y=y0;y<=y1;y++)for(int x=x0;x<=x1;x++){
   float s=(x+.5f-a.p.x),r=(y+.5f-a.p.y);
   float wb=(s*p.y-r*p.x)*inv,wc=(r*u.x-s*u.y)*inv,wa=1.f-wb-wc;
   if(min({wa,wb,wc})<-.00001f)continue;
   int i=y*w+x;float depth=a.p.z+wb*u.z+wc*p.z;
   if(depth>z[i]){
    z[i]=depth;
    N[i]=unit(a.n*wa+b.n*wb+c.n*wc);
    C[i]=a.c*wa+b.c*wb+c.c*wc;
   }
  }
 }
 F light=unit({-.62f,-.88f,.77f});
 F reflect=unit(light+F{0,0,1});
 for(int y=0;y<h;y++)for(int x=0;x<w;x++){
  int i=y*w+x;
  if(z[i]<-9.e3f){image[i*3]=18;image[i*3+1]=25;image[i*3+2]=32;continue;}
  F a=N[i];
  float occ=0;
  for(int k=0;k<22;k++){
   float angle=2.39996f*k,r=d*(.33f+k*.535f);
   int dx=(int)round(cosf(angle)*r),dy=(int)round(sinf(angle)*r);
   int X=x+dx,Y=y+dy;if(X<0||Y<0||X>=w||Y>=h)continue;
   float delta=z[Y*w+X]-z[i];F direction={float(dx),float(dy),delta};
   occ+=max(0.f,dp(a,unit(direction))-.052f)*max(0.f,1.f-dp(direction,direction)/((d*28)*(d*28)));
  }
  float ao=1.f-min(.79f,occ*.112f);
  float diffuse=min(1.f,max(0.f,dp(a,light)*.82f+.18f));
  F lum=F{.205f,.251f,.293f}*(1.f-.34f*a.y)+F{1.13f,1.07f,.97f}*diffuse;
  float edge=powf(max(0.f,1.f-a.z),4)*.18f;
  float spec=.062f*powf(max(0.f,dp(a,reflect)),23);
  F out=(lum*C[i]+F{1,1,1}*(spec+edge))*ao;
  float vals[]={out.x,out.y,out.z};
  for(int k=0;k<3;k++)image[i*3+k]=(unsigned char)(255.9f*powf(clamp(vals[k],0.f,1.f),.4545f));
 }
}
