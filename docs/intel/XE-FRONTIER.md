# Xe frontier: Tiger Lake port, UHD 770 and Core Ultra research


**December 27 — separate Tiger Lake `8086:9a49` experiment:** the
[HAO kernel/userspace port, scoped RenderBox and Full-Sync build](../IRIS-XE-9A49-BUILD.md)
is now reproducible offline for macOS 27.2.1 / 26B131 (native Darwin 27.2.0),
including an exact-UUID Xe collection link. Physical/effective 9a49 and explicit
opt-in are required. No accelerated Surface/Xe boot is claimed. This route
uses WhateverXe/Graphics and does not expand the Kaby/Ice donor-copy builder.
The following UHD 770 / Core Ultra targets remain separate, unported research.

These targets are indexed in
[`intel_gpu_families.json`](../../tools/intel_gpu_families.json) as
**research**, outside the six reproducible Golden Gate `26B131` Intel
packages. Neither has a HAO GPU payload, extensions role, scoped RenderBox
overlay, target EFI, linked BootKC or HAO hardware result. The pinned Tahoe
`25G342` KDK's extension personalities contain none of `8086:4680`,
`8086:a780` or `8086:7d67`; the Ice/Kaby donor-copy builder therefore cannot
be extended to them by adding PCI IDs. No Apple binary is redistributed.

| Target | Local identity | Relevant external source and evidence | HAO next gate |
| --- | --- | --- | --- |
| Z690/Z790 UHD 770 | Alder Lake-S `8086:4680`; Raptor Lake-S `8086:a780`. Confirm the actual revision and board. | [WhateverXe](https://github.com/b00t0x/WhateverXe) documents Alder Lake-S Tahoe support; its [Raptor Lake-S report](https://github.com/b00t0x/WhateverXe/issues/82) is a separate fork result. [Alder Lake issue #40](https://github.com/b00t0x/WhateverXe/issues/40) records a remaining Metal blit hang on a specific configuration. | Pin an upstream source revision and license, inspect per-ID kernel and userspace paths, reproduce an offline build and HAO manifest, then test on both boards/IDs. |
| Z890 Core Ultra 200S / 200S Plus | `8086:7d67` is documented on one Core Ultra 7 265K desktop; the product-family name alone does not establish that all models use this ID. | [WTLIntelGfx](https://github.com/watchthelight-labs/WTLIntelGfx) uses a separate XeGfx/i915 route. Its [desktop `7d67` report](https://github.com/watchthelight-labs/WTLIntelGfx/issues/15) reaches probe stages with an RX 6900 XT driving the display; it does not demonstrate desktop iGPU display or Metal on that system. | Pin the upstream source and firmware requirements, establish a physical iGPU render/display result, then design a HAO-specific offline role, boot and RenderBox integration. |

The upstream projects are valuable starting points, but the two architectures
cannot share the Kaby/Ice Apple donor recipe. A future HAO candidate needs a
version-pinned source build, exact component and PCI manifest, independent
hash comparison, static board EFI review, accepted BootKC, physical display
and Metal render/compute readback, followed by RenderBox and stability tests.
Until those gates are met, the registry is an honest map of work still to do,
not an install instruction.
