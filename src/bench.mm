// Render the static calibration bench from a free spherical camera. Output is BGRA.
#import <Metal/Metal.h>
#import <Foundation/Foundation.h>
#include <cstdio>
#include <cstdlib>
#include <chrono>
#include <cassert>
struct Params {float x,y,z,t;unsigned w,h,samples,pad;};
struct P {float x,y,z;};
int main(int argc,char**argv){@autoreleasepool{
    if(argc<5){fprintf(stderr,"usage: bench width firstFrame nFrames spp [step]\n");return 2;}
    unsigned w=atoi(argv[1]),h=w/2,first=atoi(argv[2]),n=atoi(argv[3]),spp=atoi(argv[4]),step=argc>5?atoi(argv[5]):1;
    id<MTLDevice> device=MTLCreateSystemDefaultDevice();
    assert(device.supportsRaytracing);
    auto queue=[device newCommandQueue];
    NSData* data=[NSData dataWithContentsOfFile:@"work/geo.bin"];
    NSData* path=[NSData dataWithContentsOfFile:@"work/path.bin"];
    NSData* atlas=[NSData dataWithContentsOfFile:@"work/signs.bin"];
    assert(data && path && atlas && w>0 && n>0 && spp>0 && first+(n-1)*step<path.length/sizeof(P));
    auto words=[device newTextureWithDescriptor:[MTLTextureDescriptor texture2DDescriptorWithPixelFormat:MTLPixelFormatR8Unorm width:2048 height:2048 mipmapped:NO]];
    [words replaceRegion:MTLRegionMake2D(0,0,2048,2048) mipmapLevel:0 withBytes:atlas.bytes bytesPerRow:2048];
    NSError* err=nil;
    NSString* src=[NSString stringWithContentsOfFile:@"src/bench.metal" encoding:NSUTF8StringEncoding error:&err];
    auto library=[device newLibraryWithSource:src options:nil error:&err];
    if(!library){NSLog(@"%@",err);return 3;}
    auto fn=[library newFunctionWithName:@"render"];
    auto pipeline=[device newComputePipelineStateWithFunction:fn error:&err];
    if(!pipeline){NSLog(@"%@",err);return 4;}
    auto verts=[device newBufferWithBytes:data.bytes length:data.length options:MTLResourceStorageModeShared];
    auto geometry=[MTLAccelerationStructureTriangleGeometryDescriptor descriptor];
    geometry.vertexBuffer=verts;geometry.vertexStride=36;geometry.vertexFormat=MTLAttributeFormatFloat3;
    geometry.triangleCount=data.length/(36*3);geometry.opaque=YES;
    auto desc=[MTLPrimitiveAccelerationStructureDescriptor descriptor];
    desc.geometryDescriptors=@[geometry];
    auto sizes=[device accelerationStructureSizesWithDescriptor:desc];
    auto as=[device newAccelerationStructureWithSize:sizes.accelerationStructureSize];
    auto tmp=[device newBufferWithLength:sizes.buildScratchBufferSize options:MTLResourceStorageModePrivate];
    auto init=[queue commandBuffer];
    auto encoder=[init accelerationStructureCommandEncoder];
    [encoder buildAccelerationStructure:as descriptor:desc scratchBuffer:tmp scratchBufferOffset:0];
    [encoder endEncoding];[init commit];[init waitUntilCompleted];
    if(init.error){NSLog(@"%@",init.error);return 5;}
    size_t bytes=size_t(w)*h*4;
    id<MTLBuffer> dst[3];id<MTLCommandBuffer> cmds[3];
    for(int j=0;j<3;j++)dst[j]=[device newBufferWithLength:bytes options:MTLResourceStorageModeShared];
    auto start=std::chrono::steady_clock::now();
    for(unsigned k=0;k<n+2;k++){@autoreleasepool{
        if(k<n){
            unsigned fr=first+k*step;
            auto q=((const P*)path.bytes)[fr];
            Params par={q.x,q.y,q.z,fr/60.f,w,h,spp,0};
            auto buffer=[queue commandBuffer];
            auto enc=[buffer computeCommandEncoder];
            [enc setComputePipelineState:pipeline];
            [enc setAccelerationStructure:as atBufferIndex:0];
            [enc setBuffer:verts offset:0 atIndex:1];
            [enc setBytes:&par length:sizeof(par) atIndex:2];
            [enc setBuffer:dst[k%3] offset:0 atIndex:3];
            [enc setTexture:words atIndex:0];
            [enc dispatchThreads:MTLSizeMake(w,h,1) threadsPerThreadgroup:MTLSizeMake(16,8,1)];
            [enc endEncoding];[buffer commit];cmds[k%3]=buffer;
        }
        if(k>=2){
            unsigned idn=(k-2)%3;auto cmd=cmds[idn];[cmd waitUntilCompleted];
            if(cmd.error){NSLog(@"%@",cmd.error);return 6;}
            if(fwrite(dst[idn].contents,1,bytes,stdout)!=bytes)return 7;
            if((k-1)%60==0||k==n+1){
                double sec=std::chrono::duration<double>(std::chrono::steady_clock::now()-start).count();
                fprintf(stderr,"%u/%u  %.2f fps  %.2fs\n",k-1,n,(k-1)/sec,sec);
            }
        }
    }}
    return 0;
}}
