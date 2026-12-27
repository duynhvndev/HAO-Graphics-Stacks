#import <Foundation/Foundation.h>
#import <Metal/Metal.h>
#import <MetalPerformanceShadersGraph/MetalPerformanceShadersGraph.h>
int main(void){@autoreleasepool{id<MTLDevice> d=nil;for(id<MTLDevice> x in MTLCopyAllDevices())if(!x.isLowPower)d=x;if(!d){puts("no GPU");return 2;}
 MPSGraph*g=[MPSGraph new];const int N=64;float*a=malloc(N*N*4),*b=malloc(N*N*4);for(int i=0;i<N*N;i++){a[i]=i%7;b[i]=i%5;}
 MPSGraphDevice*gd=[MPSGraphDevice deviceWithMTLDevice:d];NSArray*sh=@[@(N),@(N)];
 MPSGraphTensor*A=[g placeholderWithShape:sh dataType:MPSDataTypeFloat32 name:nil],*B=[g placeholderWithShape:sh dataType:MPSDataTypeFloat32 name:nil];
 MPSGraphTensor*m=[g matrixMultiplicationWithPrimaryTensor:A secondaryTensor:B name:nil];MPSGraphTensor*r=[g reLUWithTensor:[g additionWithPrimaryTensor:m secondaryTensor:A name:nil] name:nil];
 MPSGraphTensorData*(^td)(float*)=^(float*p){return [[MPSGraphTensorData alloc]initWithDevice:gd data:[NSData dataWithBytes:p length:N*N*4] shape:sh dataType:MPSDataTypeFloat32];};
 id<MTLCommandQueue> q=[d newCommandQueue];float*o=malloc(N*N*4);[[[g runWithMTLCommandQueue:q feeds:@{A:td(a),B:td(b)} targetTensors:@[r] targetOperations:nil][r] mpsndarray] readBytes:o strideBytes:nil];
 int bad=0;for(int i=0;i<N;i++)for(int j=0;j<N;j++){float s=a[i*N+j];for(int k=0;k<N;k++)s+=a[i*N+k]*b[k*N+j];if(fabsf(s-o[i*N+j])>0.01f)bad++;}
 printf("MPSGraph %s: mismatches %d/%d\n",d.name.UTF8String,bad,N*N);return bad!=0;}}
