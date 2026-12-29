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
static const int W=1920,H=1080,HH=H;
const char *kernelString=R"msl(
#include <metal_stdlib>
using namespace metal;
kernel void mirror(texture2d<float,access::sample> y [[texture(0)]], texture2d<float,access::sample> cbcr [[texture(1)]],
 texture2d<float,access::read> ui [[texture(2)]],device uchar4 *out [[buffer(0)]],constant float *a [[buffer(1)]],device uchar4 *film [[buffer(2)]],uint2 p [[thread_position_in_grid]]){
 if(p.x>=1920 || p.y>=1080)return;
 constexpr sampler s(coord::normalized,filter::linear,s_address::repeat,t_address::clamp_to_edge);
 float2 pos=float2(p)+.5f;
 float3 rgb=float3(.03529f,.062745f,.08627f);
 bool close=pos.x>=48&&pos.x<1200&&pos.y>=106&&pos.y<1010;
 bool head=pos.x>=1232&&pos.x<1872&&pos.y>=492&&pos.y<852;
 bool old=pos.x>=1232&&pos.x<1872&&pos.y>=106&&pos.y<466;
 if(close||head){
    float2 delta=pos-(close?float2(624,558):float2(1552,672));
    float2 angles=close?float2(a[0],a[1]):float2(a[3],a[4]);
    float scale=close?a[2]:.00385905363f;
    float sn=sin(angles.y),cs=cos(angles.y);
    float3 pix=0.0;
    int side=close?2:4;
    for(int i=0;i<side*side;i++){
        float2 o=(float2(i%side,i/side)+.5f)/float(side)-.5;
        float2 xy=(delta+o)*float2(1,-1)*scale;
        float Z=cs-sn*xy.y, Y=sn+cs*xy.y;
        float2 uv=float2(.5f+(atan2(xy.x,Z)+angles.x)*.159154943091895f,.5f-atan2(Y,sqrt(xy.x*xy.x+Z*Z))*.31830988618379f);
        pix+=float3(y.sample(s,uv).r,cbcr.sample(s,uv).rg);
    }
    float3 c=(pix*(255.f/float(side*side))-float3(16,128,128))/float3(219,224,224);
    rgb=saturate(c.x+float3(1.5748*c.z,-.187324*c.y-.468124*c.z,1.8556*c.y));
 }else if(old)rgb=float3(film[(p.y-106)*640+(p.x-1232)].rgb)/255.f;
 if(close||head||old){
    float2 size=close?float2(576,452):float2(320,180);
    float2 local=abs(pos-(close?float2(624,558):head?float2(1552,672):float2(1552,286)))-size+14.f;
    float edge=length(max(float2(0),local))-14.f;
    rgb=mix(rgb,float3(.03529f,.062745f,.08627f),smoothstep(-.55f,.55f,edge));
 }
 float4 label=ui.read(p);
 rgb=rgb*(1.-label.a)+label.rgb;
 out[p.y*1920+p.x]=uchar4(uchar3(saturate(rgb.bgr)*255.f+.5f),255);
}
)msl";
static CGContextRef ctx;
static unsigned char* layer;
static CGColorSpaceRef color;
static void fill(unsigned c,float alpha=1){
    CGContextSetRGBFillColor(ctx,((c>>16)&255)/255.,((c>>8)&255)/255.,(c&255)/255.,alpha);
}
static void box(int x,int y,int w,int h,float r,unsigned col,float alpha=1){
   if(w<=0)return;
   auto path=CGPathCreateWithRoundedRect(CGRectMake(x,H-y-h,w,h),r,r,nullptr);
   fill(col,alpha);CGContextAddPath(ctx,path);CGContextFillPath(ctx);CGPathRelease(path);
}
static NSString *strong=@"PingFangSC-Semibold",*regular=@"PingFangSC-Regular",*mono=@"Menlo";
static const unsigned ivory=0xf0f6fa,mint=0xa9eee1,smoke=0xb2c7d5;
static void label(NSString*s,int x,int y,int size,NSString *font=strong,unsigned col=ivory,bool right=false){
    CTFontRef f=CTFontCreateWithName((__bridge CFStringRef)font,size,nullptr);
    CGFloat rgba[]={((col>>16)&255)/255.,((col>>8)&255)/255.,(col&255)/255.,1.};
    CGColorRef c=CGColorCreate(color,rgba);
    NSDictionary* att=@{(__bridge NSString*)kCTFontAttributeName:(__bridge id)f,(__bridge NSString*)kCTForegroundColorAttributeName:(__bridge id)c};
    NSAttributedString* as=[[NSAttributedString alloc]initWithString:s attributes:att];
    CTLineRef ln=CTLineCreateWithAttributedString((__bridge CFAttributedStringRef)as);
    if(right)x-=round(CTLineGetTypographicBounds(ln,nullptr,nullptr,nullptr));
    CGContextSetTextPosition(ctx,x,HH-y);CTLineDraw(ln,ctx);
    CFRelease(ln);CGColorRelease(c);CFRelease(f);
}
struct Lens{double frame,yaw,pitch,scale,headY,headP,degrees,boundX,boundY;};
static void screen(int i,const Lens&l){
    memset(layer,0,W*HH*4);
    NSString* names[]={@"迎光张掌",@"云下加速",@"撑住冰沿",@"握拳蓄力",@"高空松拳",@"翻身掠过地球"};
    NSString* notes[]={@"手指依次卷向掌心，拇指最后扣住。",@"沿前臂看过去，四个拳峰有高有低。",@"指腹先挂住冰沿，掌根再压下来。",@"拳峰先触雪，拇指随后贴紧食指。",@"穿过云顶，指尖逐渐松开。",@"地平线旋转，手腕随着前臂转向。"};
    const int edges[]={0,144,336,528,720,816,960};
    int idx=std::upper_bound(edges,edges+7,i)-edges-1,ms=lround(l.frame*1001/24.),frame=int(l.frame);
    NSString* t=[NSString stringWithFormat:@"%02d:%02d.%03d",ms/60000,(ms/1000)%60,ms%1000];
    fill(0xfa524e);CGContextMoveToPoint(ctx,48,H-73);
    for(auto p:std::vector<CGPoint>{{73,39},{96,33},{77,61},{65,66},{82,45},{57,69}})CGContextAddLineToPoint(ctx,p.x,H-p.y);
    CGContextFillPath(ctx);
    fill(0xaa3e3e);CGContextMoveToPoint(ctx,61,H-72);CGContextAddLineToPoint(ctx,77,H-58);CGContextAddLineToPoint(ctx,68,H-70);CGContextFillPath(ctx);
    label(@"初次飞行",116,69,40);
    box(297,35,57,37,10,0x133438);label(@"06",311,62,24,mono,mint);
    box(388,36,2,34,1,0x374957);label(@"手部动作对照",419,65,30,strong,smoke);
    label(@"原片时间",1346,64,23,regular,smoke);
    label(t,1464,66,30,mono,mint);
    label([NSString stringWithFormat:@"F%04d",frame],1872,66,28,mono,smoke,true);
    box(72,130,170,49,11,0x08111c,.81);box(92,150,10,10,5,0x93f3dc);
    label(@"右手特写",116,164,25);
    box(1248,117,136,42,10,0x08111c,.80);label(@"原片参考",1265,147,24);
    box(1248,508,238,42,10,0x08111c,.80);label(@"PICO 模拟视角",1266,538,24);
    label([NSString stringWithFormat:@"0%d / 06",idx+1],1232,911,24,mono,mint);
    label(names[idx],1232,963,38);
    label(notes[idx],1232,1005,25,regular,smoke);
    for(int k=0;k<6;k++){
       const int x=48+k*306;
       box(x,1043,294,5,2,0x293d48);
       box(x,1043,lround(294*std::clamp(double(i+1-edges[k])/(edges[k+1]-edges[k]),0.,1.)),5,2,mint);
    }
}
int main(int argc,char**argv){@autoreleasepool{
    assert(argc==5);
    int count=atoi(argv[2]),offset=atoi(argv[3]),first=atoi(argv[4]);
    std::vector<Lens> head;
    FILE *fp=fopen("lens.tsv","r");
    Lens l;
    while(fscanf(fp,"%lf%lf%lf%lf%lf%lf%lf%lf%lf",&l.frame,&l.yaw,&l.pitch,&l.scale,&l.headY,&l.headP,&l.degrees,&l.boundX,&l.boundY)==9)head.push_back(l);
    fclose(fp);assert(head.size()==960 && count+offset<=960);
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
    id<MTLBuffer>film=[dev newBufferWithLength:640*360*4 options:MTLResourceStorageModeShared];
    CVMetalTextureCacheRef cache=NULL;
    assert(CVMetalTextureCacheCreate(NULL,NULL,dev,NULL,&cache)==0);
    AVURLAsset *asset=[AVURLAsset URLAssetWithURL:[NSURL fileURLWithPath:[NSString stringWithUTF8String:argv[1]]] options:@{AVURLAssetPreferPreciseDurationAndTimingKey:@YES}];
    AVAssetTrack *v=[asset tracksWithMediaType:AVMediaTypeVideo].firstObject;
    AVAssetReader *reader=[[AVAssetReader alloc]initWithAsset:asset error:&err];
    AVAssetReaderTrackOutput *read=[AVAssetReaderTrackOutput assetReaderTrackOutputWithTrack:v outputSettings:@{(id)kCVPixelBufferPixelFormatTypeKey:@(kCVPixelFormatType_420YpCbCr8BiPlanarVideoRange),(id)kCVPixelBufferMetalCompatibilityKey:@YES,(id)kCVPixelBufferIOSurfacePropertiesKey:@{}}];
    if(first>0)reader.timeRange=CMTimeRangeMake(CMTimeMake(first*1001,48000),CMTimeMake((count+1)*1001,48000));
    read.alwaysCopiesSampleData=NO;[reader addOutput:read];assert([reader startReading]);
    auto start=std::chrono::steady_clock::now();
    int lastY=-900,lastP=-900;
    setvbuf(stdout,0,_IONBF,0);
    for(int i=0;i<count;i++){@autoreleasepool{
        CMSampleBufferRef sb=[read copyNextSampleBuffer];if(!sb){NSLog(@"failed %d %@",i,reader.error);return 3;}
        CMTime pts=CMSampleBufferGetPresentationTimeStamp(sb);assert(fabs(CMTimeGetSeconds(pts)*48000/1001-i-first)<.01);
        CVPixelBufferRef im=CMSampleBufferGetImageBuffer(sb);
        CVMetalTextureRef l=NULL,c=NULL;
        assert(CVPixelBufferGetWidth(im)==7680);
        assert(CVMetalTextureCacheCreateTextureFromImage(NULL,cache,im,NULL,MTLPixelFormatR8Unorm,7680,3840,0,&l)==0);
        assert(CVMetalTextureCacheCreateTextureFromImage(NULL,cache,im,NULL,MTLPixelFormatRG8Unorm,3840,1920,1,&c)==0);
        int j=offset+i;
        if(!(i&1)){ if(fread(film.contents,1,640*360*4,stdin)!=640*360*4)return 9; }
        Lens optics=head[j];
        screen(j,optics);
        [ui replaceRegion:MTLRegionMake2D(0,0,W,HH) mipmapLevel:0 withBytes:layer bytesPerRow:W*4];
        id<MTLCommandBuffer> cb=[queue commandBuffer];id<MTLComputeCommandEncoder> enc=[cb computeCommandEncoder];
        [enc setComputePipelineState:ps];[enc setTexture:CVMetalTextureGetTexture(l) atIndex:0];[enc setTexture:CVMetalTextureGetTexture(c) atIndex:1];
        [enc setTexture:ui atIndex:2]; [enc setBuffer:out offset:0 atIndex:0];
        const double rad=M_PI/180;
        float angles[5]={float(optics.yaw*rad),float(optics.pitch*rad),float(optics.scale),float(optics.headY*rad),float(optics.headP*rad)};
        [enc setBytes:angles length:sizeof(angles) atIndex:1];
        [enc setBuffer:film offset:0 atIndex:2];
        [enc dispatchThreadgroups:MTLSizeMake(W/16,H/8,1) threadsPerThreadgroup:MTLSizeMake(16,8,1)];
        [enc endEncoding];[cb commit];[cb waitUntilCompleted];assert(!cb.error);
        CFRelease(c);CFRelease(l);CFRelease(sb);
        if(fwrite(out.contents,1,W*H*4,stdout)!=W*H*4)return 8;
        if(i%240==0||i==count-1){double t=std::chrono::duration<double>(std::chrono::steady_clock::now()-start).count();fprintf(stderr,"%d frames, %.2f s, %.2f fps\n",i+1,t,(i+1)/t);}
    }}
    [reader cancelReading];
    return 0;
}}
