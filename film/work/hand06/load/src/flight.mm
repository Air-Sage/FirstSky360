// A stereographically unconstrained 360 ray camera. Per-frame dynamic and set BVHs.
#import <Foundation/Foundation.h>
#import <Metal/Metal.h>
#import <CoreGraphics/CoreGraphics.h>
#import <ImageIO/ImageIO.h>
#include <cstdio>
#include <cstdlib>
#include <chrono>
#include <cassert>
#include <sstream>
#include <fstream>
#define RENDER_HAND_ATTRIBUTES 1
#include "body.hpp"
#include "v2/surf.hpp"

using D=id<MTLDevice>;using Cmd=id<MTLCommandBuffer>;using Buf=id<MTLBuffer>;using Tex=id<MTLTexture>;
using Q=id<MTLCommandQueue>;using AS=id<MTLAccelerationStructure>;
struct Mesh {Buf v,index,scratch;AS accel;};
void bvh(D dev,Cmd cmd,Mesh &mesh,int nf){
    auto geom=[MTLAccelerationStructureTriangleGeometryDescriptor descriptor];
    geom.vertexBuffer=mesh.v;geom.indexBuffer=mesh.index;geom.indexType=MTLIndexTypeUInt32;
    geom.vertexStride=sizeof(V);geom.vertexFormat=MTLAttributeFormatFloat3;
    geom.triangleCount=nf;geom.opaque=YES;
    auto desc=[MTLPrimitiveAccelerationStructureDescriptor descriptor];desc.geometryDescriptors=@[geom];
    auto size=[dev accelerationStructureSizesWithDescriptor:desc];
    if(!mesh.accel||mesh.accel.size<size.accelerationStructureSize)mesh.accel=[dev newAccelerationStructureWithSize:size.accelerationStructureSize];
    if(!mesh.scratch||mesh.scratch.length<size.buildScratchBufferSize)mesh.scratch=[dev newBufferWithLength:size.buildScratchBufferSize options:MTLResourceStorageModePrivate];
    auto enc=[cmd accelerationStructureCommandEncoder];
    [enc buildAccelerationStructure:mesh.accel descriptor:desc scratchBuffer:mesh.scratch scratchBufferOffset:0];[enc endEncoding];
}
Buf readBuffer(D dev,NSString* path){
    NSData* data=[NSData dataWithContentsOfFile:path options:NSDataReadingMappedIfSafe error:nil];
    assert(data && data.length);
    return [dev newBufferWithBytes:data.bytes length:data.length options:MTLResourceStorageModeShared];
}
Tex texture(D dev,int w,int h,int count,MTLPixelFormat fmt,bool mips=false){
    auto desc=[MTLTextureDescriptor texture2DDescriptorWithPixelFormat:fmt width:w height:h mipmapped:mips];
    if(count){desc.textureType=MTLTextureType2DArray;desc.arrayLength=count;}
    desc.storageMode=MTLStorageModeShared;desc.usage=MTLTextureUsageShaderRead;
    return [dev newTextureWithDescriptor:desc];
}
void jpg(Tex dest,int n,NSString* path){
    NSURL* url=[NSURL fileURLWithPath:path];
    auto source=CGImageSourceCreateWithURL((__bridge CFURLRef)url,NULL);assert(source);
    auto image=CGImageSourceCreateImageAtIndex(source,0,NULL);
    int w=(int)CGImageGetWidth(image),h=(int)CGImageGetHeight(image);
    if(w!=dest.width||h!=dest.height){NSLog(@"wrong dimensions %@ %d %d",path,w,h);abort();}
    std::vector<unsigned char> raw(w*h*4);
    CGColorSpaceRef cs=CGColorSpaceCreateDeviceRGB();
    auto ctx=CGBitmapContextCreate(raw.data(),w,h,8,w*4,cs,kCGImageAlphaNoneSkipLast|kCGBitmapByteOrder32Big);
    CGContextSetBlendMode(ctx,kCGBlendModeCopy);CGContextDrawImage(ctx,CGRectMake(0,0,w,h),image);
    [dest replaceRegion:MTLRegionMake2D(0,0,w,h) mipmapLevel:0 slice:n withBytes:raw.data() bytesPerRow:w*4 bytesPerImage:w*h*4];
    CGContextRelease(ctx);CGImageRelease(image);CFRelease(source);CGColorSpaceRelease(cs);
}
struct Textures {
    Tex maps,sky,volume,words,film,earth,photos;
    void init(D device,Q queue){
        @autoreleasepool{
            maps=texture(device,2048,2048,10,MTLPixelFormatRGBA8Unorm,true);
            int n=0;
            for(NSString* name in @[@"snow_02",@"rock_face_03",@"rocky_terrain",@"rusty_metal_02",@"withered_grass"]){
                for(NSString* type in @[@"Diffuse",@"nor_gl"])jpg(maps,n++,[NSString stringWithFormat:@"assets/%@_%@_2k.jpg",name,type]);
            }
            sky=texture(device,4096,2048,3,MTLPixelFormatRGBA16Float,true);
            NSData *env=[NSData dataWithContentsOfFile:@"work/env.bin" options:NSDataReadingMappedIfSafe error:nil];
            int w=4096,h=2048;
            const size_t bytes=size_t(w)*h*8;
            if(env && env.length!=3*bytes){fprintf(stderr,"Invalid size of work/env.bin\n");exit(11);}
            // When the local HDR cache was retired, upload one sky at a time.
            // Keep the same image decoder, precision and RGBA channel order.
            FILE *stream=env?nullptr:popen("python3 -B src/vol.py --pipe","r");
            std::vector<uint8_t> buffer(env?0:bytes);
            for(int i=0;i<3;i++){
                if(!env && (!stream || fread(buffer.data(),1,bytes,stream)!=bytes)){
                    fprintf(stderr,"Sky stream stopped at layer %d\n",i);exit(12);
                }
                const uint8_t *data=env?(const uint8_t*)env.bytes+i*bytes:buffer.data();
                [sky replaceRegion:MTLRegionMake2D(0,0,w,h) mipmapLevel:0 slice:i withBytes:data bytesPerRow:w*8 bytesPerImage:bytes];
            }
            if(stream && (getc(stream)!=EOF || pclose(stream)!=0)){
                fprintf(stderr,"Invalid sky stream\n");exit(12);
            }
            int k=160;
            NSData *vox=[NSData dataWithContentsOfFile:@"work/volume.bin"];assert(vox.length==k*k*k*4);
            MTLTextureDescriptor* d=[MTLTextureDescriptor new];d.textureType=MTLTextureType3D;
            d.width=k;d.height=k;d.depth=k;d.pixelFormat=MTLPixelFormatRGBA8Unorm;d.storageMode=MTLStorageModeShared;
            volume=[device newTextureWithDescriptor:d];
            [volume replaceRegion:MTLRegionMake3D(0,0,0,k,k,k) mipmapLevel:0 slice:0 withBytes:vox.bytes bytesPerRow:k*4 bytesPerImage:k*k*4];
            NSData *atlas=[NSData dataWithContentsOfFile:@"work/captions.bin"];assert(atlas.length==2048*176*16);
            words=texture(device,2048,176*16,0,MTLPixelFormatR8Unorm);
            [words replaceRegion:MTLRegionMake2D(0,0,2048,176*16) mipmapLevel:0 withBytes:atlas.bytes bytesPerRow:2048];
            film=texture(device,1920,800,2,MTLPixelFormatRGBA8Unorm,true);
            jpg(film,0,@"work/ref/0.jpg");jpg(film,1,@"work/ref/1070.jpg");
            earth=texture(device,2048,1024,2,MTLPixelFormatRGBA8Unorm,true);
            jpg(earth,0,@"assets/land_ocean_ice_cloud_2048.jpg");jpg(earth,1,@"assets/cloud_combined_2048.jpg");
            photos=texture(device,1774,887,6,MTLPixelFormatRGBA8Unorm,true);
            int kPlate=0;
            for(NSString* path in @[@"polar",@"summit",@"cumulus",@"savanna",@"coast",@"gorge"])
                jpg(photos,kPlate++,[NSString stringWithFormat:@"assets/photo/%@.png",path]);
            Cmd cmd=[queue commandBuffer];auto blit=[cmd blitCommandEncoder];
            for(Tex tex in @[maps,sky,film,earth,photos])[blit generateMipmapsForTexture:tex];
            [blit endEncoding];[cmd commit];[cmd waitUntilCompleted];assert(!cmd.error);
        }
    }
    void attach(id<MTLComputeCommandEncoder> e,Tex air){
        [e setTexture:maps atIndex:0];[e setTexture:sky atIndex:1];[e setTexture:volume atIndex:2];
        [e setTexture:words atIndex:3];[e setTexture:film atIndex:4];[e setTexture:earth atIndex:5];[e setTexture:air atIndex:6];[e setTexture:photos atIndex:7];
    }
};
#include "v2/frost.hpp"
struct CloudStream {
    int prev=-1;FILE* fp=nullptr;const int bytes=1920*1080*4;
    std::vector<unsigned char> dat[2];
    void close(){
        if(fp){pclose(fp);fp=nullptr;}
    }
    ~CloudStream(){close();}
    float get(float frame,Tex tex){
        if(frame<3240||frame>3540||getenv("NO_CLOUD"))return -1;
        // The last 38 frames contain the actual entry into the cloud bank.
        // Put it at F3484 of the source shot. The end frame is already opaque.
        float r=std::clamp((frame-3379.f)/113.f,0.f,1.f);
        float ft=min(288.f,(frame-3240.f)*.96f+46.f*r*r*(3.f-2.f*r));
        // Cross the pressure front only once. The background plate has
        // an unrelated second lens-like bubble. Bridge over those samples
        // behind the single, volumetric condensation wave.
        auto ease=[&](float a,float b){float t=std::clamp((frame-a)/(b-a),0.f,1.f);return t*t*(3.f-2.f*t);};
        float pre=.745f*(frame-3240.f);
        float post=ft+37.2f*(1.f-ease(3345.f,3484.f));
        ft=pre+(post-pre)*ease(3336.f,3345.f);
        int hi=min(288,int(ft)+1);
        if(prev>hi){close();prev=-1;}
        if(!fp){
            fp=popen("ffmpeg -nostdin -v error -threads 3 -i assets/flight_cloud.mp4 -map 0:v:0 -an -fps_mode passthrough -pix_fmt rgba -f rawvideo pipe:1 2>work/cloud-read.log","r");
            assert(fp);for(auto& im:dat)im.resize(bytes);prev=-1;
        }
        while(prev<hi){
            prev++;
            size_t n=fread(dat[prev%2].data(),1,bytes,fp);
            if(n!=bytes){fprintf(stderr,"Cloud read failed %d %zu\n",prev,n);exit(8);}
        }
        for(int i=0;i<=1;i++)[tex replaceRegion:MTLRegionMake2D(0,0,1920,1080) mipmapLevel:0 slice:i withBytes:dat[(hi-1+i)%2].data() bytesPerRow:1920*4 bytesPerImage:bytes];
        return ft-float(hi-1);
    }
};
// Reveal the next landscape through moving gaps in the second cloud bank.
// The source camera and shot table stay in metres at their original cut.
// Only the distant terrain is pre-rolled, inside fully overcast air.
static Frame landscape(Frame q) {
    if(q.scene==0 && q.f>=3525.f && q.f<3542.f){
        float d=q.f-3542.f;
        q.z=7.7f*d-.0092f*d*d;
        q.x=19.f*sinf(.0057f*q.z)+.032f*q.z;
        q.y=418.f-7.8f*d+1.3f*sinf(.018f*q.z+.014f*q.x)+2.8f*sinf(.011f*q.z-.023f*q.x)+.5f*cosf(q.z*.036f+.037f*q.x)+.3f*sinf(q.z*.053f-.007f*q.x);
        q.scene=1.f;
    }
    return q;
}
void loadSet(int index,Mesh& m,D device,Q queue){
    auto a=index==0?@"work/orig0":index==6?@"work/set0":[NSString stringWithFormat:@"work/set%d",index];
    auto vertexPath=[a stringByAppendingString:@".vtx"];
    auto elementPath=[a stringByAppendingString:@".idx"];
    m=Mesh{};
    const bool vertexFile=[[NSFileManager defaultManager] fileExistsAtPath:vertexPath];
    const bool elementFile=[[NSFileManager defaultManager] fileExistsAtPath:elementPath];
    if(index==0&&!vertexFile){
        // Boots and palm contact independently sample this exact elevation grid.
        fprintf(stderr,"Set 0 needs work/set0.vtx for surface contact. Run src/v2/cache.py 0.\n");
        exit(11);
    }
    if(index>=0 && index<=5 && (!vertexFile||!elementFile)){
        // Generate the requested landscape once. No uncompressed geometry
        // is written to disk in low-storage mode. Index is a validated integer.
        char command[128];
        snprintf(command,sizeof(command),"python3 -B src/v2/cache.py --pipe %d",index);
        FILE *stream=popen(command,"r");
        uint64_t size[2];
        if(!stream || fread(size,8,2,stream)!=2 || size[0]<3*sizeof(V) || size[1]<12 ||
           size[0]%sizeof(V) || size[1]%12 || size[0]>400000000 || size[1]>140000000){
            fprintf(stderr,"Set %d: invalid stream or geometry\n",index);exit(11);
        }
        m.v=[device newBufferWithLength:size[0] options:MTLResourceStorageModeShared];
        m.index=[device newBufferWithLength:size[1] options:MTLResourceStorageModeShared];
        if(!m.v || !m.index || fread(m.v.contents,1,size[0],stream)!=size[0] ||
           fread(m.index.contents,1,size[1],stream)!=size[1] || getc(stream)!=EOF || pclose(stream)!=0){
            fprintf(stderr,"Set %d: incomplete mesh transfer\n",index);exit(12);
        }
        if(index==0){
            NSData *contact=[NSData dataWithContentsOfFile:vertexPath options:NSDataReadingMappedIfSafe error:nil];
            if(!contact || contact.length!=size[0] || memcmp(contact.bytes,m.v.contents,size[0])!=0){
                fprintf(stderr,"Set 0: streamed geometry differs from the contact grid\n");
                exit(12);
            }
            fprintf(stderr,"Set 0 stream matches the local contact grid (%llu bytes)\n",(unsigned long long)size[0]);
        }
    }else{
        m.v=readBuffer(device,vertexPath);
        m.index=readBuffer(device,elementPath);
    }
    Cmd cmd=[queue commandBuffer];bvh(device,cmd,m,int(m.index.length/12));[cmd commit];[cmd waitUntilCompleted];
    if(cmd.error){NSLog(@"%@",cmd.error);exit(4);}
    m.scratch=nil;
    fprintf(stderr,"Set %d ready, %lu triangles\n",index,m.index.length/12);
}
struct Slot {Buf result;Mesh live;Tex air,negative;Cmd cmd;};
float option(const char* name,float fallback=0.f){return getenv(name)?atof(getenv(name)):fallback;}
int main(int argc,char**argv){@autoreleasepool{
    if(argc<6){fprintf(stderr,"flight width firstHalf count samples incrementHalf  [FRAMES=0,64,1480.5]\n");return 2;}
    U w=atoi(argv[1]),h=w/2,first=atoi(argv[2]),n=atoi(argv[3]),samples=atoi(argv[4]),step=atoi(argv[5]);
    auto device=MTLCreateSystemDefaultDevice();assert(device.supportsRaytracing);
    auto queue=[device newCommandQueue];
    bool extended=getenv("EXTENDED")!=nullptr;
    const U pathCount=extended?9954u:9762u;
    NSData* path=[NSData dataWithContentsOfFile:extended?@"work/path_insert.bin":@"work/path.bin"];
    NSData* captions=[NSData dataWithContentsOfFile:@"work/capidx.bin"];
    assert(path.length==pathCount*sizeof(Frame)&&captions.length==4881);
    std::vector<U> nums;
    if(getenv("FRAMES")){
        std::istringstream list(getenv("FRAMES"));std::string word;
        while(std::getline(list,word,','))nums.push_back((unsigned)round(atof(word.c_str())*2));
    }else for(U i=0;i<n;i++)nums.push_back(first+i*step);
    n=nums.size();
    assert(w>0&&h>0&&n>0&&samples>0&&*max_element(nums.begin(),nums.end())<pathCount);
    NSError* error=nil;
    NSString* code=[NSString stringWithContentsOfFile:@"src/flight.metal" encoding:NSUTF8StringEncoding error:&error];assert(code);
    auto lib=[device newLibraryWithSource:code options:nil error:&error];
    if(!lib){NSLog(@"%@",error);return 3;}
    auto fn=[lib newFunctionWithName:@"render"];
    auto pipe=[device newComputePipelineStateWithFunction:fn error:&error];
    if(!pipe){NSLog(@"%@",error);return 4;}
    auto develop=[device newComputePipelineStateWithFunction:[lib newFunctionWithName:@"develop"] error:&error];
    if(!develop){NSLog(@"%@",error);return 9;}
    if(getenv("COMPILE")){fprintf(stderr,"Metal pipeline OK, SIMD group %lu, maxThreads %lu\n",pipe.threadExecutionWidth,pipe.maxTotalThreadsPerThreadgroup);return 0;}
    Textures tex;tex.init(device,queue);
    fprintf(stderr,"ENVIRONMENT_OK 3 skies resident\n");fflush(stderr);
    unsigned long bytes=(unsigned long)w*h*4;
    Slot slots[3];
    for(auto &sl:slots){
        sl.result=[device newBufferWithLength:bytes options:MTLResourceStorageModeShared];
        sl.live.v=[device newBufferWithLength:sizeof(V)*340000 options:MTLResourceStorageModeShared];
        sl.live.index=[device newBufferWithLength:sizeof(Face)*650000 options:MTLResourceStorageModeShared];
        sl.air=texture(device,1920,1080,2,MTLPixelFormatRGBA8Unorm);
        MTLTextureDescriptor *color=[MTLTextureDescriptor texture2DDescriptorWithPixelFormat:MTLPixelFormatRGBA16Float width:w height:h mipmapped:YES];
        color.storageMode=MTLStorageModePrivate;color.usage=MTLTextureUsageShaderWrite|MTLTextureUsageShaderRead;
        // Only the final result crosses onto the CPU. The HDR target is
        // consumed by develop() on this same ordered, hazard-tracked queue.
        sl.negative=(&sl==&slots[0])?[device newTextureWithDescriptor:color]:slots[0].negative;
    }
    Actor actor;Mesh world;int scene=-1;CloudStream air;
    // Keep the entire flight resident so disk-backed caches can be
    // reclaimed after initialization, never between geography cuts.
    Mesh warm[6];
    const bool warmup=getenv("FLIGHT_PRELOAD")!=nullptr;
    if(warmup){
        for(int j=0;j<6;j++){@autoreleasepool{
            loadSet(j,warm[j],device,queue);
            assert(warm[j].v && warm[j].index && warm[j].accel);
            warm[j].scratch=nil;
        }}
        actor.build(((const Frame*)path.bytes)[2*2107],true);
        assert(std::isfinite(actor.iceHeight(P{})));
        actor.build(((const Frame*)path.bytes)[2*1321],true);
        assert(std::isfinite(actor.launchHeight(P{})));
        fprintf(stderr,"PRELOAD_OK 6 sets and local ground ready\n");fflush(stderr);
    }
    auto start=std::chrono::steady_clock::now();double gpu=0;
    for(U k=0;k<n+2;k++){@autoreleasepool{
        if(k<n){
            U fr=nums[k];Frame q=landscape(((const Frame*)path.bytes)[fr]);
            int region=(q.f>=0.f && q.f<1632.f && q.scene==0)?6:int(q.scene);
            if(scene!=region){scene=region;if(warmup&&scene<6)world=warm[scene];else loadSet(scene,world,device,queue);}
            actor.build(q,!getenv("NO_BODY"));
            bowSpray(actor,q);
            footFragments(actor,q);
            auto& sl=slots[k%3];
            Mesh& m=sl.live;
            assert(actor.v.size()*sizeof(V)<m.v.length&&actor.tri.size()*sizeof(Face)<m.index.length);
            memcpy(m.v.contents,actor.v.data(),actor.v.size()*sizeof(V));
            memcpy(m.index.contents,actor.tri.data(),actor.tri.size()*sizeof(Face));
            auto cmd=[queue commandBuffer];
            bvh(device,cmd,m,int(actor.tri.size()));
            U source=(!extended||fr<3906)?fr/2:max(1952u,fr/2-96u);
            U cap=getenv("NO_SUB")?0:((const unsigned char*)captions.bytes)[source];
            Params p={q,w,h,samples,cap,option("WHITE"),option("SHUTTER",.39f),air.get(q.f,sl.air),option("PASS")};
            auto enc=[cmd computeCommandEncoder];[enc setComputePipelineState:pipe];
            [enc setAccelerationStructure:world.accel atBufferIndex:0];[enc setAccelerationStructure:m.accel atBufferIndex:1];
            [enc setBuffer:world.v offset:0 atIndex:2];[enc setBuffer:world.index offset:0 atIndex:3];
            [enc setBuffer:m.v offset:0 atIndex:4];[enc setBuffer:m.index offset:0 atIndex:5];
            [enc setBytes:&p length:sizeof(p) atIndex:6];[enc setBuffer:sl.result offset:0 atIndex:7];
            U after=min(pathCount-1u,fr+1u),before=fr>0?fr-1:0;
            Frame a=landscape(((const Frame*)path.bytes)[after]),b=landscape(((const Frame*)path.bytes)[before]);
            if(a.scene!=q.scene)a=q;if(b.scene!=q.scene)b=q;
            // Limit shutter travel at ice, ground and the two joins to keep the ray origin inside free space.
            P travel={a.x-b.x,a.y-b.y,a.z-b.z};
            if(a.f>=1632.f&&b.f<1632.f)travel.z+=900.f;
            if(q.f>1942.f&&q.f<1975.f){
                float clearance=(q.f>1964.5f?1.45f:4.3f);
                travel=travel*min(1.f,clearance/max(.0001f,len(travel)));
            }
            if(step==1&&!getenv("FRAMES"))travel=travel*.586f;
            float delta[8]={travel.x,travel.y,travel.z,1.0f,a.yaw-b.yaw,a.pitch-b.pitch,a.roll-b.roll,0.f};
            [enc setBytes:delta length:sizeof(float)*4 atIndex:8];
            tex.attach(enc,sl.air);[enc setTexture:sl.negative atIndex:12];
            [enc dispatchThreads:MTLSizeMake(w,h,1) threadsPerThreadgroup:MTLSizeMake(16,8,1)];
            [enc endEncoding];
            auto blit=[cmd blitCommandEncoder];[blit generateMipmapsForTexture:sl.negative];[blit endEncoding];
            auto proc=[cmd computeCommandEncoder];[proc setComputePipelineState:develop];
            [proc setTexture:sl.negative atIndex:0]; [proc setTexture:tex.words atIndex:1];
            [proc setBytes:&p length:sizeof(p) atIndex:0];[proc setBytes:delta length:sizeof(delta) atIndex:2];[proc setBuffer:sl.result offset:0 atIndex:1];
            [proc dispatchThreads:MTLSizeMake(w,h,1) threadsPerThreadgroup:MTLSizeMake(16,8,1)];
            [proc endEncoding];[cmd commit];sl.cmd=cmd;
        }
        if(k>=2){
            auto& sl=slots[(k-2)%3];
            auto cmd=sl.cmd;[cmd waitUntilCompleted];
            if(cmd.error){NSLog(@"%@",cmd.error);return 6;}
            gpu+=cmd.GPUEndTime-cmd.GPUStartTime;
            if(fwrite(sl.result.contents,1,bytes,stdout)!=bytes)return 7;
            if((k-1)%48==0||k==n+1||k==2){
                double secs=std::chrono::duration<double>(std::chrono::steady_clock::now()-start).count();
                fprintf(stderr,"%u/%u | f=%.1f | %.2f fps | gpu %.2fms | %.2fs\n",k-1,n,nums[k-2]*.5,(k-1)/secs,gpu*1000/(k-1),secs);
            }
        }
    }}
    return 0;
}}

