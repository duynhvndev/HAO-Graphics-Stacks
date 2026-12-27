// One display, three buffers. Each frame uses TWO command buffers on the same buffer, the second encoded BEFORE the first is committed:
// first draws the opaque base of the damaged strip, second blends a 50% layer over it. Correct = base*0.5+layer. mode 1: Load/Load, 2: first is DontCare full redraw
#import <Foundation/Foundation.h>
#import <Metal/Metal.h>
#import <IOSurface/IOSurface.h>
#include <dlfcn.h>
#define N 240
int main(int argc,char**argv){@autoreleasepool{setvbuf(stdout,NULL,_IONBF,0);
 int mode=atoi(argv[1]);id<MTLDevice> d=nil;for(id<MTLDevice> x in MTLCopyAllDevices())if([x.name containsString:@"AMD"])d=x;
 if(argc>2){void*h=dlopen(argv[2],RTLD_NOW);if(!h){puts(dlerror());return 3;}int(*r)(void)=dlsym(h,"hao_v20_ready");if(!r())return 4;}
 id<MTLCommandQueue> q=[d newCommandQueue];NSError*e=nil;
 id<MTLLibrary> l=[d newLibraryWithSource:@"#include <metal_stdlib>\nusing namespace metal;struct V{float4 p[[position]];};vertex V v(uint i[[vertex_id]]){float2 a[3]={{-1,-1},{3,-1},{-1,3}};return{float4(a[i],0,1)};}fragment float4 f(constant float4&c[[buffer(0)]]){return c;}" options:nil error:&e];
 id<MTLRenderPipelineState> rp[2];for(int b=0;b<2;b++){MTLRenderPipelineDescriptor*pd=[MTLRenderPipelineDescriptor new];pd.vertexFunction=[l newFunctionWithName:@"v"];pd.fragmentFunction=[l newFunctionWithName:@"f"];MTLRenderPipelineColorAttachmentDescriptor*a=pd.colorAttachments[0];a.pixelFormat=MTLPixelFormatBGRA8Unorm;if(b){a.blendingEnabled=YES;a.sourceRGBBlendFactor=MTLBlendFactorSourceAlpha;a.destinationRGBBlendFactor=MTLBlendFactorOneMinusSourceAlpha;}rp[b]=[d newRenderPipelineStateWithDescriptor:pd error:&e];}
 int W=3440,H=1440;id<MTLTexture> tex[3];int want[8]={0};int bad=0,errs=0;
 for(int i=0;i<3;i++){IOSurfaceRef io=IOSurfaceCreate((__bridge CFDictionaryRef)@{(id)kIOSurfaceWidth:@(W),(id)kIOSurfaceHeight:@(H),(id)kIOSurfaceBytesPerElement:@4,(id)kIOSurfacePixelFormat:@((uint32_t)0x42475241),(id)kIOSurfaceName:@"CoreDisplay Scanout"});
  MTLTextureDescriptor*t=[MTLTextureDescriptor texture2DDescriptorWithPixelFormat:MTLPixelFormatBGRA8Unorm width:W height:H mipmapped:NO];t.usage=MTLTextureUsageRenderTarget|MTLTextureUsageShaderRead;t.storageMode=MTLStorageModeManaged;tex[i]=[d newTextureWithDescriptor:t iosurface:io plane:0];}
 srand(7);
 for(int n=0;n<N;n++)@autoreleasepool{id<MTLTexture> t=tex[n%3];int k=rand()%8,base=rand()%256,layer=rand()%256;BOOL full=n<3||(mode==2&&n%5==0);id<MTLCommandBuffer> c[2]={[q commandBuffer],[q commandBuffer]};
  if(mode==3)k=(n/2)%8;
  for(int p=0;p<2;p++){MTLRenderPassDescriptor*r=[MTLRenderPassDescriptor renderPassDescriptor];MTLRenderPassColorAttachmentDescriptor*a=r.colorAttachments[0];a.texture=t;a.storeAction=MTLStoreActionStore;a.loadAction=p==0&&full?(n<3?MTLLoadActionClear:MTLLoadActionDontCare):MTLLoadActionLoad;a.clearColor=MTLClearColorMake(0,0,0,1);
   id<MTLRenderCommandEncoder> x=[c[p] renderCommandEncoderWithDescriptor:r];float cc[4]={0,0,(p?layer:base)/255.0f,p?0.5f:1};[x setRenderPipelineState:rp[p]];[x setFragmentBytes:cc length:16 atIndex:0];
   if(!full)[x setScissorRect:(MTLScissorRect){(NSUInteger)(k*W/8),0,(NSUInteger)(W/8),(NSUInteger)H}];[x drawPrimitives:MTLPrimitiveTypeTriangle vertexStart:0 vertexCount:3];[x endEncoding];}
  int w=(base+layer+1)/2;if(full)for(int j=0;j<8;j++)want[j]=w;else want[k]=w;
  id<MTLBlitCommandEncoder> b=[c[1] blitCommandEncoder];[b synchronizeResource:t];[b endEncoding];[c[0] commit];[c[1] commit];[c[1] waitUntilCompleted];if(c[0].error||c[1].error)errs++;
  int f=0;for(int j=0;j<8;j++){uint8_t p[4];[t getBytes:p bytesPerRow:W*4 fromRegion:MTLRegionMake2D(j*W/8+20,H/2,1,1) mipmapLevel:0];f+=abs(p[0]-want[j])>2;}bad+=f>0;}
 printf("split mode %d %-9s wrong frames %3d/%d | GPU errors %d\n",mode,argc>2?"helper":"no helper",bad,N,errs);return 0;}}
