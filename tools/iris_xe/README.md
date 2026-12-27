# Experimental HAO Iris Xe 9a49 source tools

Use the [complete implementation and build guide](../../docs/IRIS-XE-9A49-BUILD.md)
and [offline validation record](../../evidence/iris-xe-9a49-26b131.json).
Target: physical/effective 8086:9a49, macOS 27.2.1 / 26B131, native Darwin 27.2.0.
No physical Xe boot is claimed.

- `build.py` creates a new local candidate from exact released inputs and the
  source patch. It runs strict signature and native predicate/route checks.
- `check.py` reads and verifies the generated payload inventories.
- `prepare_assembly.py` derives a new private owner-reference EFI, Surface
  target/profile/set/assembly and locked Data role. The original EFI is unchanged.
- `register_assembly.py` adds those new inputs to a private patched HAO checkout,
  verifying the real HAO row hashes including directory permissions before copying.
- `install_data.py` is the generated offline-assembly post helper. It refuses
  the live volume group and conflicting GPUBundles; there is no live mode.
- `check_collections.py` verifies all3 exact Xe UUIDs in final Boot/System KCs.
- `check_installed_gpu.py` verifies native kernel, installed GPU/Data files and,
  optionally, currently loaded Xe UUIDs.
- `metal_readback.m` tests shader compilation, compute and rendering on the
  independently guarded9a49 default device. Compile it only from the guide.

System RenderBox trials use the existing native snapshot helper after a
verified accelerated boot. Its `--rollback` selects the fixed System snapshot;
it does not restore Data or EFI. Preserve the separate working Tahoe disk/EFI.

Read [source notices](NOTICE.md) before redistribution. These source tools
contain no Apple or generated driver/helper payloads.
