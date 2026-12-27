// Which kind of core does an interactive thread run on, and how fast is it? Reads only, writes nothing.
#include <cpuid.h>
#include <pthread.h>
#include <pthread/qos.h>
#include <stdint.h>
#include <stdio.h>
#include <mach/mach_time.h>
#include <unistd.h>
static int core_type(void) { unsigned a=0,b,c,d; __cpuid_count(0x1A,0,a,b,c,d); return a>>24; }
static double now(void) { static mach_timebase_info_data_t t; if(!t.denom) mach_timebase_info(&t); return mach_absolute_time()*(double)t.numer/t.denom/1e6; }
static double work(void) { double s=now(); volatile uint64_t out; uint64_t x=88172645463325252ull; for(int i=0;i<20000000;i++){ x^=x<<13; x^=x>>7; x^=x<<17; } out=x; (void)out; return now()-s; }
static void *spin(void *p) { while(!*(volatile int*)p) ; return NULL; }
static void run(const char *name) {
    int p=0,e=0,o=0; double best=1e9,worst=0,sum=0;
    for(int i=0;i<60;i++){ usleep(20000); int t=core_type(); double ms=work(); if(t==0x40)p++; else if(t==0x20)e++; else o++; if(ms<best)best=ms; if(ms>worst)worst=ms; sum+=ms; }
    printf("%-14s P-core %2d  E-core %2d  other %d | ms best %.1f avg %.1f worst %.1f\n",name,p,e,o,best,sum/60,worst); fflush(stdout);
}
int main(void) {
    pthread_set_qos_class_self_np(QOS_CLASS_USER_INTERACTIVE,0);
    run("idle machine");
    int stop=0; pthread_t t[4]; for(int i=0;i<4;i++) pthread_create(&t[i],NULL,spin,&stop);
    run("4 busy threads"); stop=1; for(int i=0;i<4;i++) pthread_join(t[i],NULL);
    return 0;
}
