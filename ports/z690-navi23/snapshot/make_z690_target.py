#!/usr/bin/env python3.14
"""Add the z690_navi23 target, recipes, sets and locked rows to a local HAO checkout.

Derived from the published z790_navi21 definitions. Creates new files only; refuses to replace one.
"""
import argparse
import json
import runpy
from pathlib import Path

OLD, NEW = "z790_navi21", "z690_navi23"
REFERENCE_ROW = f"{NEW}_reference_efi"
EXTENSIONS_ROW = "tahoe_navi23_extensions_donors"
GPU = "PciRoot(0x0)/Pci(0x1,0x0)/Pci(0x0,0x0)/Pci(0x0,0x0)/Pci(0x0,0x{})"
APPLE = "7C436110-AB2A-4BBB-A880-FE41995C9F82"
TAHOE = "Z690 provisional: carried from this machine's booting Tahoe 25G450 EFI; untested on 26B131: "

REASONS = {
    "acpi:SSDT-AWAC.aml": TAHOE + "legacy RTC in place of AWAC.",
    "acpi:SSDT-DMAC.aml": TAHOE + "DMA controller device.",
    "acpi:SSDT-DTPG.aml": TAHOE + "DTPG helper method used by the Thunderbolt table.",
    "acpi:SSDT-EC-USBX-Z690.aml": TAHOE + "embedded controller and USB power properties.",
    "acpi:SSDT-MAPLE-RIDGE-RP05-V2.aml": TAHOE + "ProArt Maple Ridge Thunderbolt controller on RP05.",
    "acpi:SSDT-PLUG-ALT.aml": TAHOE + "Alder Lake processor objects.",
    "acpi:SSDT-SBUS.aml": TAHOE + "SMBus device.",
    "acpi:SSDT-XH_ADLS3.aml": TAHOE + "disables the firmware's own USB port description for the USB map.",
    "booter-quirk:AvoidRuntimeDefrag": TAHOE + "UEFI runtime memory map.",
    "booter-quirk:DevirtualiseMmio": TAHOE + "MMIO regions out of the virtual map.",
    "booter-quirk:EnableSafeModeSlide": TAHOE + "KASLR slide in safe mode.",
    "booter-quirk:ProtectUefiServices": TAHOE + "runtime services protected from firmware overrides.",
    "booter-quirk:ProvideCustomSlide": TAHOE + "non-conflicting KASLR slide.",
    "booter-quirk:RebuildAppleMemoryMap": TAHOE + "memory map rebuilt for boot.efi.",
    "booter-quirk:SetupVirtualMap": TAHOE + "runtime virtual map.",
    "booter-quirk:SyncRuntimePermissions": TAHOE + "runtime memory permissions.",
    "device:" + GPU.format(0): TAHOE + "names for the RX 6600; no driver property.",
    "device:" + GPU.format(1): TAHOE + "names for the RX 6600 HDMI/DP audio function.",
    "kernel-quirk:CustomSMBIOSGuid": TAHOE + "SMBIOS kept apart from other systems on this machine.",
    "kernel-quirk:DisableIoMapper": TAHOE + "VT-d tables hidden from macOS.",
    "kernel-quirk:DisableRtcChecksum": TAHOE + "RTC checksum writes blocked.",
    "kernel-quirk:ForceAquantiaEthernet": TAHOE + "onboard AQC113C 10 GbE.",
    "kernel-quirk:PowerTimeoutKernelPanic": TAHOE + "no panic on device power-state timeouts.",
    "kernel-quirk:ProvideCurrentCpuInfo": TAHOE + "i7-12700K hybrid topology (12 cores, 20 threads).",
    "kext:NVMeFix.kext": TAHOE + "NVMe power management.",
    "kext:USBToolBox.kext": TAHOE + "loads the USB map.",
    "kext:UTBMap.kext": TAHOE + "this board's USB port map.",
    "kext:VirtualSMC.kext": TAHOE + "a PC has no Apple SMC.",
    "kext:WhateverGreen.kext": TAHOE + "display board-id check (agdpmod=pikera) for the RX 6600.",
    f"nvram-add:{APPLE}:run-efi-updater": "run-efi-updater=No: no Mac firmware updater on ASUS firmware.",
    f"nvram-delete:{APPLE}:run-efi-updater": "OpenCore replaces any stored value.",
    f"nvram-delete:{APPLE}:prev-lang:kbd": "Clear a retained language so 26B131 reaches the Language Chooser; "
                                           "X299 and Z790 first boots needed it.",
    "security:ExposeSensitiveData=6": TAHOE + "OpenCore version and boot path published to the OS.",
}


def write_new(path, text):
    if path.exists():
        raise SystemExit(f"refusing to replace {path}")
    path.write_text(text)
    print("created", path)


def dump(value):
    return json.dumps(value, indent=2) + "\n"


def target_definition(old, provenance):
    return {
        "model": "MacPro7,1", "board_id": old["board_id"],
        "gpu": "Radeon RX 6600 (1002:73ff, Navi 23)",
        "comment": "Experimental ASUS ProArt Z690-Creator / Core i7-12700K target. No Golden Gate boot yet.",
        "efi_build": {"base": "board_reference", "row": REFERENCE_ROW,
                      "comment": "Private sanitized Z690 Tahoe hardware reference; not a boot-qualified HAO EFI."},
        "facts": {"gpu": ["amd-navi"], "firmware": "none",
                  "cpu": {"class": "Alder Lake",
                          "why": "machdep.cpu.features and leaf7_features read on this i7-12700K.",
                          "flags": old["facts"]["cpu"]["flags"]}},
        "platform_data": {"opencore_reasons": REASONS, "kext_provenance": provenance,
                          "qualification": "Experimental Z690 26B131 first boot; no Golden Gate physical boot yet"},
    }


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--hao", type=Path, required=True)
    p.add_argument("--reference", type=Path, required=True)
    p.add_argument("--provenance", type=Path, required=True)
    p.add_argument("--extensions", type=Path, required=True, help="verified navi23-73ff extensions role")
    a = p.parse_args()
    hao = a.hao.resolve(strict=True)
    pipeline = hao / "pipeline"
    lock = runpy.run_path(str(pipeline / "lock.py"))

    old = json.loads((pipeline / f"targets/{OLD}.json").read_text())
    write_new(pipeline / f"targets/{NEW}.json", dump(target_definition(old, json.loads(a.provenance.read_text()))))

    bootstrap = json.loads((pipeline / "assemblies/dev-z790-bootstrap.json").read_text())
    bootstrap.update(target=NEW, patch_set="dev-z690-bootstrap")
    write_new(pipeline / "assemblies/dev-z690-bootstrap.json", dump(bootstrap))
    final = json.loads((pipeline / "assemblies/z790-navi21-26B131.json").read_text())
    final.update(target=NEW, patch_set=NEW, repo="store/images/z690-navi23-26B131")
    final["inputs"]["extensions"] = EXTENSIONS_ROW
    write_new(pipeline / "assemblies/z690-navi23-26B131.json", dump(final))

    for source, name in (("dev-z790-bootstrap", "dev-z690-bootstrap"), (OLD, NEW)):
        write_new(pipeline / f"sets/{name}.txt",
                  (pipeline / f"sets/{source}.txt").read_text().replace("Z790", "Z690"))
    write_new(pipeline / f"profiles/{NEW}.json", dump({
        "comment": "Experimental Z690 / Navi 23 HAO 26B131 build. Not a release profile, not boot-qualified.",
        "target": NEW, "packs": [], "recipes": [], "release": False}))
    oclp = json.loads((hao / f"tools/oclp-hardware/profiles/{OLD}.json").read_text())
    oclp.update(name="z690-navi23-no-oclp-patchsets",
                comment="Board-reference target. No OCLP GPU, Wi-Fi or audio patch set is applied.")
    write_new(hao / f"tools/oclp-hardware/profiles/{NEW}.json", dump(oclp))

    for row, folder, path, scope in (
            (REFERENCE_ROW, pipeline / "inputs/25G342", a.reference, ""),
            (EXTENSIONS_ROW, pipeline / "inputs/golden/26B131", a.extensions, "# hash: without build.json\n")):
        path = path.resolve(strict=True).relative_to(hao)
        header = f"# Local {NEW} input, produced on this machine.\n{scope}"
        write_new(folder / row, f"{header}{'0' * 64} {path}\n")
        digest = lock["row_hash"](str(folder), row, str(hao / path))
        (folder / row).write_text(f"{header}{digest} {path}\n")
        problems = lock["check_row"](str(folder), row, str(hao / path))
        if problems:
            raise SystemExit(f"{row}: {'; '.join(problems)}")
        print("locked", row, digest)


if __name__ == "__main__":
    main()
