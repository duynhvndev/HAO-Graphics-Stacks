// Two displays, three buffers each, every frame draws only its own damage strip (load=Load), like WindowServer.
// After each frame the buffer must equal the full picture. mode 1: one display; 2: two displays, own command buffers; 3: two displays in one command buffer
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
 MTLRenderPipelineDescriptor*pd=[MTLRenderPipelineDescriptor new];pd.vertexFunction=[l newFunctionWithName:@"v"];pd.fragmentFunction=[l newFunctionWithName:@"f"];pd.colorAttachments[0].pixelFormat=MTLPixelFormatBGRA8Unorm;
 id<MTLRenderPipelineState> rp=[d newRenderPipelineStateWithDescriptor:pd error:&e];
 int W[2]={3440,3360},H[2]={1440,1890},nd=mode==1?1:2;id<MTLTexture> tex[2][3];uint8_t want[2][8]={{0}};long stale[2]={0};int badFrames[2]={0},errs=0;
 for(int s=0;s<nd;s++)for(int i=0;i<3;i++){IOSurfaceRef io=IOSurfaceCreate((__bridge CFDictionaryRef)@{(id)kIOSurfaceWidth:@(W[s]),(id)kIOSurfaceHeight:@(H[s]),(id)kIOSurfaceBytesPerElement:@4,(id)kIOSurfacePixelFormat:@((uint32_t)0x42475241),(id)kIOSurfaceName:@"CoreDisplay Scanout"});
  MTLTextureDescriptor*t=[MTLTextureDescriptor texture2DDescriptorWithPixelFormat:MTLPixelFormatBGRA8Unorm width:W[s] height:H[s] mipmapped:NO];t.usage=MTLTextureUsageRenderTarget|MTLTextureUsageShaderRead;t.storageMode=MTLStorageModeManaged;tex[s][i]=[d newTextureWithDescriptor:t iosurface:io plane:0];}
 srand(7);
 for(int n=0;n<N;n++)@autoreleasepool{id<MTLCommandBuffer> c=nil;
  for(int s=0;s<nd;s++){id<MTLTexture> t=tex[s][n%3];if(!c||mode!=3)c=[q commandBuffer];
   MTLRenderPassDescriptor*r=[MTLRenderPassDescriptor renderPassDescriptor];r.colorAttachments[0].texture=t;r.colorAttachments[0].storeAction=MTLStoreActionStore;
   r.colorAttachments[0].loadAction=n<3?MTLLoadActionClear:MTLLoadActionLoad;r.colorAttachments[0].clearColor=MTLClearColorMake(0,0,0,1);
   int k=rand()%8;uint8_t v=1+rand()%255;
   id<MTLRenderCommandEncoder> x=[c renderCommandEncoderWithDescriptor:r];
   if(n>=3){[x setRenderPipelineState:rp];float cc[4]={0,0,v/255.0f,1};[x setFragmentBytes:cc length:16 atIndex:0];[x setScissorRect:(MTLScissorRect){(NSUInteger)(k*W[s]/8),0,(NSUInteger)(W[s]/8),(NSUInteger)H[s]}];[x drawPrimitives:MTLPrimitiveTypeTriangle vertexStart:0 vertexCount:3];want[s][k]=v;}
   [x endEncoding];
   if(mode!=3||s==nd-1){id<MTLBlitCommandEncoder> b=[c blitCommandEncoder];for(int z=(mode==3?0:s);z<=s;z++)[b synchronizeResource:tex[z][n%3]];[b endEncoding];[c commit];[c waitUntilCompleted];if(c.error)errs++;}
  }
  for(int s=0;s<nd;s++){int b=0;for(int k=0;k<8;k++){uint8_t p[4];[tex[s][n%3] getBytes:p bytesPerRow:W[s]*4 fromRegion:MTLRegionMake2D(k*W[s]/8+20,H[s]/2,1,1) mipmapLevel:0];b+=p[0]!=want[s][k];}stale[s]+=b;badFrames[s]+=b>0;}
 }
 printf("mode %d %-9s display A: %3d/%d frames with stale strips | display B: %3d/%d | GPU errors %d\n",mode,argc>2?"helper":"no helper",badFrames[0],N,badFrames[1],nd>1?N:0,errs);return 0;}}
