// Prints whether each display is in an HDR-capable state (potential > 1). Changes nothing.
#import <AppKit/AppKit.h>
int main(void) { @autoreleasepool { for (NSScreen *s in NSScreen.screens)
    printf("%s %.0fx%.0f HDR potential %.2f current %.2f => %s\n", s.localizedName.UTF8String, s.frame.size.width, s.frame.size.height,
        s.maximumPotentialExtendedDynamicRangeColorComponentValue, s.maximumExtendedDynamicRangeColorComponentValue,
        s.maximumPotentialExtendedDynamicRangeColorComponentValue > 1.0 ? "HDR BAT" : "HDR TAT"); } return 0; }
