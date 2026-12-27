#import "Navi21DeviceGuard.h"
#include <stdio.h>
int main(){for(id<MTLDevice> d in MTLCopyAllDevices())printf("%s allowed=%d\n",d.name.UTF8String,HAONavi21DeviceAllowed(d));}
