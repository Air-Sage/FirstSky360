// Bake the same skin field used in the panoramic renderer. Light-free base
// colour layers and scalar maps in material coordinates, padded over UV seams.
#import <Foundation/Foundation.h>
#import <Metal/Metal.h>
#include <vector>
#include <algorithm>
#include <cstdint>
#include <cmath>
#include <cstdio>
struct Row { float u,v,x,y,z,n,w; };
struct In {float x,y,z,n,w;};
struct RGB {
    unsigned char r,g,b;
};
struct Out {
    RGB open,fist,mask;
};
static_assert(sizeof(Out)==9&&sizeof(In)==20);
int main(int argc,char**argv){@autoreleasepool{
    int size=atoi(argv[1]);
    const size_t num=size_t(size)*size;
    id<MTLDevice> dev=MTLCreateSystemDefaultDevice();
    id<MTLCommandQueue> queue=[dev newCommandQueue];
    auto in=[dev newBufferWithLength:num*sizeof(In) options:MTLResourceStorageModeShared];
    auto out=[dev newBufferWithLength:num*sizeof(Out) options:MTLResourceStorageModeShared];
    if(!dev||!in||!out) return 7;
    In* input=(In*)in.contents;
    std::vector<uint8_t> valid(num,0);
    size_t count=0,overlap=0;float err=0;
    Row t[3];
    while(fread(t,sizeof(t),1,stdin)==1){
        for(auto&v:t){v.u*=size;v.v=(1.f-v.v)*size;}
        auto a=t[0],b=t[1],c=t[2];
        float dx=b.u-a.u,dy=b.v-a.v,sx=c.u-a.u,sy=c.v-a.v;
        float det=dx*sy-dy*sx;
        if(fabsf(det)<.00001f)continue;
        auto x0=std::max(0,(int)std::floor(std::min({a.u,b.u,c.u})));
        auto x1=std::min(size-1,(int)std::ceil(std::max({a.u,b.u,c.u})));
        auto y0=std::max(0,(int)std::floor(std::min({a.v,b.v,c.v})));
        auto y1=std::min(size-1,(int)std::ceil(std::max({a.v,b.v,c.v})));
        for(int y=y0;y<=y1;++y)for(int x=x0;x<=x1;++x){
            float px=x+.5f-a.u,py=y+.5f-a.v;
            float B=(px*sy-py*sx)/det,C=(dx*py-dy*px)/det,A=1.f-B-C;
            if(A<-.000002f||B<-.000002f||C<-.000002f)continue;
            auto i=y*size+x;
            auto lin=[&](float a,float b,float c){return A*a+B*b+C*c;};
            In p={lin(a.x,b.x,c.x),lin(a.y,b.y,c.y),lin(a.z,b.z,c.z),lin(a.n,b.n,c.n),lin(a.w,b.w,c.w)};
            if(valid[i]){
                auto q=input[i];float d=hypotf(hypotf(q.x-p.x,q.y-p.y),q.z-p.z);
                if(d>.15f)++overlap;err=std::max(err,d);
            }else ++count;
            input[i]=p;valid[i]=1;
        }
    }
    fprintf(stderr,"Atlas %d, %zu samples, %zu non-local overlaps, largest %.3f mm\n",size,count,overlap,err);
    if(overlap>count/5000||count<num/4)return 3;
    NSString* path=[NSString stringWithUTF8String:argv[2]];
    NSError *error=nil;
    auto source=[NSString stringWithContentsOfFile:path encoding:NSUTF8StringEncoding error:&error];
    auto lib=[dev newLibraryWithSource:source options:nil error:&error];
    if(!lib){fprintf(stderr,"%s\n",error.localizedDescription.UTF8String);return 5;}
    auto func=[lib newFunctionWithName:@"bake"];
    auto pipeline=[dev newComputePipelineStateWithFunction:func error:&error];
    if(!pipeline) return 6;
    // Limit each dispatch to keep the VR renderer responsive.
    for(unsigned start=0;start<num;start+=1<<20){@autoreleasepool{
        auto cmd=[queue commandBuffer];auto enc=[cmd computeCommandEncoder];
        [enc setComputePipelineState:pipeline];
        [enc setBuffer:in offset:0 atIndex:0];[enc setBuffer:out offset:0 atIndex:1];
        [enc setBytes:&start length:4 atIndex:2];
        auto width=std::min<size_t>(1<<20,num-start);
        [enc dispatchThreads:MTLSizeMake(width,1,1) threadsPerThreadgroup:MTLSizeMake(128,1,1)];
        [enc endEncoding];[cmd commit];[cmd waitUntilCompleted]; if(cmd.error)return 4;
    }}
    Out* result=(Out*)out.contents;
    // Extrapolate samples along each island boundary before filtering.
    std::vector<int> edge,next;
    const int offsets[]={-size,size,-1,1,-size-1,-size+1,size-1,size+1};
    for(int y=1;y<size-1;y++)for(int x=1;x<size-1;x++){
        int i=y*size+x;
        if(valid[i])for(int k:offsets)if(!valid[i+k]){edge.push_back(i);break;}
    }
    for(int r=0;r<size/110;r++){
        next.clear();
        for(int i:edge)for(int k:offsets){
            int j=i+k;
            if(j<size+1||j>=int(num)-size-1||valid[j])continue;
            valid[j]=1;result[j]=result[i];next.push_back(j);
        }
        edge.swap(next);
    }
    std::vector<RGB> img(num);
    if(argc>3){
        // glTF channels are independent of Blender node setup. Generate
        // in the same projection pass from the UV-space relief field.
        auto encode=[](float v){return (unsigned char)std::clamp<int>(lroundf(127.5f*(v+1.f)),0,255);};
        for(size_t j=0;j<num;j++)img[j]={255,result[j].mask.r,0};
        if(fwrite(img.data(),3,num,stdout)!=num)return 8;
        for(size_t j=0;j<num;j++){
            if(j<=size||j>=num-size-1||!valid[j]){img[j]={128,128,255};continue;}
            auto level=[&](int offset){return float(result[j+offset].mask.g)/255.f;};
            float x=(level(-1)-level(1))*.664f;
            float y=(level(size)-level(-size))*.664f;
            float z=1.f/sqrtf(1.f+x*x+y*y);
            img[j]={encode(x*z),encode(y*z),encode(z)};
        }
        if(fwrite(img.data(),3,num,stdout)!=num)return 8;
    }else for(int layer=0;layer<3;++layer){
        for(size_t j=0;j<num;j++)img[j]=layer==0?result[j].open:layer==1?result[j].fist:result[j].mask;
        if(fwrite(img.data(),3,num,stdout)!=num)return 8;
    }
    return 0;
}}
