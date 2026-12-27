// Loads the built helpers beside the running Tahoe X6000 driver on the real RX 6600 (test process only).
#import <Foundation/Foundation.h>
#import <Metal/Metal.h>
#import <IOSurface/IOSurface.h>
#include <dlfcn.h>
int main(int argc,char**argv){@autoreleasepool{
 id<MTLDevice> d=nil; for(id<MTLDevice> x in MTLCopyAllDevices()) {printf("found: %s\n",x.name.UTF8String);if([x.name containsString:@"AMD"]) d=x;}
 if(!d){puts("no RX 6600");return 2;}
 printf("device %s class %s registry %llx\n",d.name.UTF8String,object_getClassName(d),d.registryID);
 for(int i=1;i<argc;i++){void*h=dlopen(argv[i],RTLD_NOW);printf("dlopen %s: %s\n",strrchr(argv[i],'/')+1,h?"ok":dlerror());if(!h)return 3;
  int(*r)(void)=dlsym(h,"hao_v20_ready");if(r)printf("engine ready=%d\n",r());}
 id<MTLCommandQueue> q=[d newCommandQueue],q2=[d newCommandQueue]; printf("shared queue: %s\n",q==q2?"yes":"no");
 NSError*e=nil; id<MTLLibrary> l=[d newLibraryWithSource:@"#include <metal_stdlib>\nusing namespace metal;struct V{float4 p[[position]];};vertex V v(uint i[[vertex_id]]){float2 a[3]={{-1,-1},{3,-1},{-1,3}};return{float4(a[i],0,1)};}fragment float4 f(constant float4&c[[buffer(0)]]){return c;}kernel void k(device uint*b[[buffer(0)]],uint i[[thread_position_in_grid]]){b[i]=i*3+1;}" options:nil error:&e];
 if(!l){NSLog(@"%@",e);return 4;}
 id<MTLComputePipelineState> cp=[d newComputePipelineStateWithFunction:[l newFunctionWithName:@"k"] error:&e];
 MTLRenderPipelineDescriptor*pd=[MTLRenderPipelineDescriptor new];pd.vertexFunction=[l newFunctionWithName:@"v"];pd.fragmentFunction=[l newFunctionWithName:@"f"];pd.colorAttachments[0].pixelFormat=MTLPixelFormatBGRA8Unorm;
 id<MTLRenderPipelineState> rp=[d newRenderPipelineStateWithDescriptor:pd error:&e]; if(!cp||!rp){NSLog(@"%@",e);return 5;}
 NSMutableArray*tex=[NSMutableArray array];
 for(int i=0;i<3;i++){IOSurfaceRef s=IOSurfaceCreate((__bridge CFDictionaryRef)@{(id)kIOSurfaceWidth:@256,(id)kIOSurfaceHeight:@256,(id)kIOSurfaceBytesPerElement:@4,(id)kIOSurfacePixelFormat:@((uint32_t)0x42475241),(id)kIOSurfaceName:@"CoreDisplay Scanout"});
  MTLTextureDescriptor*t=[MTLTextureDescriptor texture2DDescriptorWithPixelFormat:MTLPixelFormatBGRA8Unorm width:256 height:256 mipmapped:NO];t.usage=MTLTextureUsageRenderTarget|MTLTextureUsageShaderRead;t.storageMode=MTLStorageModeManaged;
  [tex addObject:[d newTextureWithDescriptor:t iosurface:s plane:0]];}
 id<MTLBuffer> cb=[d newBufferWithLength:4096*4 options:MTLResourceStorageModeManaged]; int bad=0; NSDate*t0=[NSDate date];
 for(int n=0;n<600;n++){@autoreleasepool{id<MTLCommandBuffer> c=[q commandBuffer];MTLRenderPassDescriptor*r=[MTLRenderPassDescriptor renderPassDescriptor];id<MTLTexture> t=tex[n%3];
  r.colorAttachments[0].texture=t;r.colorAttachments[0].loadAction=n<3?MTLLoadActionClear:MTLLoadActionLoad;r.colorAttachments[0].storeAction=MTLStoreActionStore;
  id<MTLRenderCommandEncoder> x=[c renderCommandEncoderWithDescriptor:r];[x setRenderPipelineState:rp];
  id<MTLBuffer> col=[d newBufferWithLength:16 options:MTLResourceStorageModeManaged];float v=(n%256)/255.0f;float cc[4]={v,1-v,v,1};memcpy(col.contents,cc,16);[col didModifyRange:NSMakeRange(0,16)];
  [x setFragmentBuffer:col offset:0 atIndex:0];[x setScissorRect:(MTLScissorRect){0,0,128,256}];[x drawPrimitives:MTLPrimitiveTypeTriangle vertexStart:0 vertexCount:3];[x endEncoding];
  id<MTLComputeCommandEncoder> k=[c computeCommandEncoder];[k setComputePipelineState:cp];[k setBuffer:cb offset:0 atIndex:0];[k dispatchThreads:MTLSizeMake(4096,1,1) threadsPerThreadgroup:MTLSizeMake(64,1,1)];[k endEncoding];
  id<MTLBlitCommandEncoder> b=[c blitCommandEncoder];[b synchronizeResource:t];[b synchronizeResource:cb];[b endEncoding];[c commit];[c waitUntilCompleted];
  if(c.error){NSLog(@"cb error %@",c.error);bad++;break;}
  uint8_t p[4];[t getBytes:p bytesPerRow:1024 fromRegion:MTLRegionMake2D(10,10,1,1) mipmapLevel:0];int w=(int)lroundf(v*255);if(abs(p[2]-w)>1)bad++;
  uint32_t*u=cb.contents;if(u[4095]!=4095*3+1)bad++;}}
 for(int i=1;i<argc;i++){void*h=dlopen(argv[i],RTLD_NOLOAD);unsigned long(*f)(void)=dlsym(h,"hao_v20_flushes"),(*g)(void)=dlsym(h,"hao_v20_queue_requests");if(f)printf("flushes=%lu queue requests=%lu\n",f(),g());}
 printf("600 frames, errors=%d, %.2fs\n",bad,-t0.timeIntervalSinceNow);return bad!=0;}}
