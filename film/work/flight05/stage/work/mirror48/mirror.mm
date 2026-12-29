#import <Foundation/Foundation.h>
#import <AVFoundation/AVFoundation.h>
#import <Metal/Metal.h>
#import <CoreText/CoreText.h>
#include <cstdio>
#include <cmath>
#include <vector>
#include <algorithm>
#include <chrono>
#include <cassert>
static const int W=1920,H=1080,HH=122;
const char *kernelString=R"msl(
#include <metal_stdlib>
using namespace metal;
kernel void mirror(texture2d<float,access::sample> y [[texture(0)]], texture2d<float,access::sample> cbcr [[texture(1)]],
    texture2d<float,access::read> ui [[texture(2)]],device uchar4 *out [[buffer(0)]],constant float2 &angles [[buffer(1)]],uint2 p [[thread_position_in_grid]]) {
    if(p.x>=1920 || p.y>=1080)return;
    constexpr sampler s(coord::normalized,filter::linear,s_address::repeat,t_address::clamp_to_edge);
    float2 pos=float2(p)+.5-float2(960,540);
    float sn=sin(angles.y),cs=cos(angles.y);
    float3 pix=0.0;
    for(int i=0;i<4;i++){
        float2 o=float2(i&1,i>>1)*.5-.25;
        float2 xy=(pos+o)*float2(1,-1)*0.00128635121f;
        float Z=cs-sn*xy.y, Y=sn+cs*xy.y;
        float2 uv=float2(.5f+(atan2(xy.x,Z)+angles.x)*.159154943091895f,.5f-atan2(Y,sqrt(xy.x*xy.x+Z*Z))*.31830988618379f);
        pix+=float3(y.sample(s,uv).r,cbcr.sample(s,uv).rg);
    }
    float3 c=(pix*63.75-float3(16,128,128))/float3(219,224,224);
    float3 rgb=saturate(c.x+float3(1.5748*c.z,-.187324*c.y-.468124*c.z,1.8556*c.y));
    if(p.y<122){float4 head=ui.read(p);rgb=rgb*(1-head.a)+head.rgb;}
    out[p.y*1920+p.x]=uchar4(uchar3(saturate(rgb.bgr)*255.f+.5f),255);
}
)msl";
static CGContextRef ctx;
static unsigned char* layer;
static CGColorSpaceRef color;
static void fill(float r,float g,float b,float a){CGContextSetRGBFillColor(ctx,r,g,b,a);}
static void stroke(float x,float y,float a,float b,float w,float alpha){
    CGContextSetRGBStrokeColor(ctx,1,1,1,alpha);CGContextSetLineWidth(ctx,w);
    CGContextMoveToPoint(ctx,x,HH-y);CGContextAddLineToPoint(ctx,a,HH-b);CGContextStrokePath(ctx);
}
static void panel(int x,int y,int w,int h,int r){
    CGPathRef path=CGPathCreateWithRoundedRect(CGRectMake(x,HH-y-h,w,h),r,r,NULL);
    CGContextAddPath(ctx,path);fill(.026,.066,.111,.69);CGContextFillPath(ctx);
    CGContextSetRGBStrokeColor(ctx,1,1,1,.21);CGContextSetLineWidth(ctx,1.0);
    CGContextAddPath(ctx,path);CGContextStrokePath(ctx);CGPathRelease(path);
}
static void label(NSString* s,int x,int baseline,int size,NSString *font, float a=1.0,bool right=false){
    CTFontRef f=CTFontCreateWithName((__bridge CFStringRef)font,size,NULL);
    CGColorRef c=CGColorCreateGenericRGB(1,1,1,a);
    NSDictionary* att=@{(__bridge NSString*)kCTFontAttributeName:(__bridge id)f,(__bridge NSString*)kCTForegroundColorAttributeName:(__bridge id)c};
    NSAttributedString* as=[[NSAttributedString alloc]initWithString:s attributes:att];
    CTLineRef ln=CTLineCreateWithAttributedString((__bridge CFAttributedStringRef)as);
    if(right)x-=round(CTLineGetTypographicBounds(ln,NULL,NULL,NULL));
    CGContextSetTextPosition(ctx,x,HH-baseline);CTLineDraw(ln,ctx);
    CFRelease(ln);CGColorRelease(c);CFRelease(f);
}
static void hud(float yaw,float pitch){
    memset(layer,0,W*HH*4);
    panel(43,36,402,59,17);
    // outlined headset, cyan lenses
    CGContextSaveGState(ctx);
    CGContextTranslateCTM(ctx,83,HH-66);
    CGContextSetRGBStrokeColor(ctx,.45,1,.92,1);CGContextSetLineWidth(ctx,2.65);CGContextSetLineJoin(ctx,kCGLineJoinRound);
    CGContextMoveToPoint(ctx,-17,4);CGContextAddQuadCurveToPoint(ctx,-17,11,-10,11);CGContextAddLineToPoint(ctx,10,11);
    CGContextAddQuadCurveToPoint(ctx,17,11,17,4);CGContextAddLineToPoint(ctx,18,-5);
    CGContextAddQuadCurveToPoint(ctx,18,-12,11,-12);CGContextAddLineToPoint(ctx,7,-12);CGContextAddQuadCurveToPoint(ctx,4,-12,2,-8);
    CGContextAddQuadCurveToPoint(ctx,0,-5,-2,-8);CGContextAddQuadCurveToPoint(ctx,-4,-12,-7,-12);
    CGContextAddLineToPoint(ctx,-11,-12);CGContextAddQuadCurveToPoint(ctx,-18,-12,-18,-5);CGContextClosePath(ctx);CGContextStrokePath(ctx);
    fill(.45,1,.92,1);for(int i:{-1,1}) CGContextFillEllipseInRect(ctx,CGRectMake(8*i-2.2,-1.2,4.4,4.4));
    CGContextRestoreGState(ctx);
    label(@"PICO 4 Ultra",117,74,25,@"HelveticaNeue-Medium");
    stroke(272,53,272,78,1.4,.43);
    label(@"模拟 48 fps",294,74,24,@"PingFangSC-Medium",.98);
    panel(1590,36,287,59,17);
    CGContextSaveGState(ctx);
    CGContextTranslateCTM(ctx,1629,HH-65.5);
    CGContextSetRGBStrokeColor(ctx,1,1,1,.52);CGContextSetLineWidth(ctx,1.4);
    CGContextStrokeEllipseInRect(ctx,CGRectMake(-17,-17,34,34));
    fill(1,1,1,.97);CGContextFillRect(ctx,CGRectMake(-1,15,2,6));
    CGContextRotateCTM(ctx,-yaw*M_PI/180);
    fill(.34,.99,.89,.52);CGContextMoveToPoint(ctx,0,0);CGContextAddArc(ctx,0,0,16.8,39*M_PI/180,141*M_PI/180,false);CGContextClosePath(ctx);CGContextFillPath(ctx);
    fill(.48,1,.94,1);CGContextFillEllipseInRect(ctx,CGRectMake(-3.6,12.7,7.2,7.2));CGContextFillEllipseInRect(ctx,CGRectMake(-2.5,-2.5,5,5));
    CGContextRestoreGState(ctx);
    int h=lround(yaw),p=lround(pitch);
    label((h==0?@"正":h>0?@"右":@"左"),1662,73,21,@"PingFangSC-Medium",.81);
    label([NSString stringWithFormat:@"%d°",abs(h)],1745,74,24,@"HelveticaNeue-Medium",1,true);
    stroke(1760,53,1760,78,1.4,.43);
    label((p==0?@"平":p>0?@"仰":@"俯"),1777,73,21,@"PingFangSC-Medium",.81);
    label([NSString stringWithFormat:@"%d°",abs(p)],1855,74,24,@"HelveticaNeue-Medium",1,true);
    CGContextFlush(ctx);
}
int main(int argc,char**argv){@autoreleasepool{
    int count=argc>=3?atoi(argv[2]):9762;
    std::vector<std::pair<float,float>> head;
    int n; float a,b;
    FILE *fp=fopen("head.tsv","r");while(fscanf(fp,"%d%f%f",&n,&a,&b)==3){assert(n==head.size());head.emplace_back(a,b);}fclose(fp);
    assert(head.size()==9762);
    NSError*err=nil;
    id<MTLDevice> dev=MTLCreateSystemDefaultDevice();
    id<MTLLibrary>lib=[dev newLibraryWithSource:[NSString stringWithUTF8String:kernelString] options:nil error:&err];
    if(!lib){NSLog(@"%@",err);return 2;}
    id<MTLComputePipelineState> ps=[dev newComputePipelineStateWithFunction:[lib newFunctionWithName:@"mirror"] error:&err];assert(ps);
    id<MTLCommandQueue>queue=[dev newCommandQueue];
    id<MTLBuffer> out=[dev newBufferWithLength:W*H*4 options:MTLResourceStorageModeShared];
    layer=(unsigned char*)calloc(4,W*HH); color=CGColorSpaceCreateDeviceRGB();
    ctx=CGBitmapContextCreate(layer,W,HH,8,W*4,color,kCGBitmapByteOrder32Big|kCGImageAlphaPremultipliedLast);
    id<MTLTexture>ui=[dev newTextureWithDescriptor:[MTLTextureDescriptor texture2DDescriptorWithPixelFormat:MTLPixelFormatRGBA8Unorm width:W height:HH mipmapped:NO]];
    CVMetalTextureCacheRef cache=NULL;
    assert(CVMetalTextureCacheCreate(NULL,NULL,dev,NULL,&cache)==0);
    AVURLAsset *asset=[AVURLAsset URLAssetWithURL:[NSURL fileURLWithPath:[NSString stringWithUTF8String:argv[1]]] options:@{AVURLAssetPreferPreciseDurationAndTimingKey:@YES}];
    AVAssetTrack *v=[asset tracksWithMediaType:AVMediaTypeVideo].firstObject;
    AVAssetReader *reader=[[AVAssetReader alloc]initWithAsset:asset error:&err];
    AVAssetReaderTrackOutput *read=[AVAssetReaderTrackOutput assetReaderTrackOutputWithTrack:v outputSettings:@{(id)kCVPixelBufferPixelFormatTypeKey:@(kCVPixelFormatType_420YpCbCr8BiPlanarVideoRange),(id)kCVPixelBufferMetalCompatibilityKey:@YES,(id)kCVPixelBufferIOSurfacePropertiesKey:@{}}];
    read.alwaysCopiesSampleData=NO;[reader addOutput:read];assert([reader startReading]);
    auto start=std::chrono::steady_clock::now();
    int lastY=-900,lastP=-900;
    setvbuf(stdout,0,_IONBF,0);
    for(int i=0;i<count;i++){@autoreleasepool{
        CMSampleBufferRef sb=[read copyNextSampleBuffer];if(!sb){NSLog(@"failed %d %@",i,reader.error);return 3;}
        CMTime pts=CMSampleBufferGetPresentationTimeStamp(sb);assert(fabs(CMTimeGetSeconds(pts)*48000/1001-i)<.01);
        CVPixelBufferRef im=CMSampleBufferGetImageBuffer(sb);
        CVMetalTextureRef l=NULL,c=NULL;
        assert(CVPixelBufferGetWidth(im)==7680);
        assert(CVMetalTextureCacheCreateTextureFromImage(NULL,cache,im,NULL,MTLPixelFormatR8Unorm,7680,3840,0,&l)==0);
        assert(CVMetalTextureCacheCreateTextureFromImage(NULL,cache,im,NULL,MTLPixelFormatRG8Unorm,3840,1920,1,&c)==0);
        auto [yaw,pitch]=head[i+0];
        if(lround(yaw*5)!=lastY || lround(pitch)!=lastP){
            lastY=lround(yaw*5);lastP=lround(pitch);hud(yaw,pitch);
            [ui replaceRegion:MTLRegionMake2D(0,0,W,HH) mipmapLevel:0 withBytes:layer bytesPerRow:W*4];
        }
        id<MTLCommandBuffer> cb=[queue commandBuffer];id<MTLComputeCommandEncoder> enc=[cb computeCommandEncoder];
        [enc setComputePipelineState:ps];[enc setTexture:CVMetalTextureGetTexture(l) atIndex:0];[enc setTexture:CVMetalTextureGetTexture(c) atIndex:1];
        [enc setTexture:ui atIndex:2]; [enc setBuffer:out offset:0 atIndex:0];
        float angles[2]={yaw*float(M_PI/180),pitch*float(M_PI/180)};
        [enc setBytes:angles length:8 atIndex:1];
        [enc dispatchThreadgroups:MTLSizeMake(W/16,H/8,1) threadsPerThreadgroup:MTLSizeMake(16,8,1)];
        [enc endEncoding];[cb commit];[cb waitUntilCompleted];assert(!cb.error);
        CFRelease(c);CFRelease(l);CFRelease(sb);
        if(fwrite(out.contents,1,W*H*4,stdout)!=W*H*4)return 8;
        if(i%240==0||i==count-1){double t=std::chrono::duration<double>(std::chrono::steady_clock::now()-start).count();fprintf(stderr,"%d frames, %.2f s, %.2f fps\n",i+1,t,(i+1)/t);}
    }}
    [reader cancelReading];
    return 0;
}}
