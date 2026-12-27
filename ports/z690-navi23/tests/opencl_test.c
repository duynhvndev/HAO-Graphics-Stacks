#include <OpenCL/opencl.h>
#include <stdio.h>
#include <string.h>
int main(void){cl_platform_id p;cl_uint n=0,bad=0,gpu=0;clGetPlatformIDs(1,&p,NULL);cl_device_id d[8];clGetDeviceIDs(p,CL_DEVICE_TYPE_ALL,8,d,&n);
 for(cl_uint i=0;i<n;i++){char nm[256];cl_device_type t;clGetDeviceInfo(d[i],CL_DEVICE_NAME,256,nm,NULL);clGetDeviceInfo(d[i],CL_DEVICE_TYPE,sizeof t,&t,NULL);
  cl_int e;cl_context c=clCreateContext(NULL,1,&d[i],NULL,NULL,&e);if(e){printf("%s: context error %d\n",nm,e);bad++;continue;}
  cl_command_queue q=clCreateCommandQueue(c,d[i],0,&e);const char*s="__kernel void k(__global uint*a){size_t i=get_global_id(0);a[i]=(uint)i*7u+3u;}";
  cl_program g=clCreateProgramWithSource(c,1,&s,NULL,&e);e=clBuildProgram(g,1,&d[i],"",NULL,NULL);
  if(e){char l[4096]="";clGetProgramBuildInfo(g,d[i],CL_PROGRAM_BUILD_LOG,4096,l,NULL);printf("%s: build error %d %s\n",nm,e,l);bad++;continue;}
  cl_kernel k=clCreateKernel(g,"k",&e);cl_mem m=clCreateBuffer(c,CL_MEM_READ_WRITE,4096*4,NULL,&e);clSetKernelArg(k,0,sizeof m,&m);size_t w=4096;
  e=clEnqueueNDRangeKernel(q,k,1,NULL,&w,NULL,0,NULL,NULL);cl_uint r[4096];memset(r,0,sizeof r);cl_int e2=clEnqueueReadBuffer(q,m,CL_TRUE,0,sizeof r,r,0,NULL,NULL);
  int x=0;for(int j=0;j<4096;j++)x+=r[j]!=(cl_uint)j*7u+3u;printf("%s (%s): run %d read %d mismatches %d/4096\n",nm,t&CL_DEVICE_TYPE_GPU?"GPU":"CPU",e,e2,x);if(t&CL_DEVICE_TYPE_GPU)gpu++;if(x||e||e2)bad++;}
 printf("OpenCL: %u devices, %u GPU, %u errors\n",n,gpu,bad);return bad||!gpu;}
