#!/usr/bin/env python3.14
"""Stage a sanitized Z690 / RX 6600 hardware reference EFI for HAO's board_reference builder.

Reads the USB EFI, writes only a new output folder. Serial, MLB, ROM and UUID become placeholders.
Not a bootable HAO EFI: the image build adds IntelCommpage, HaoExec and the BootKC-bound patches.
"""
import argparse
import hashlib
import json
import plistlib
import shutil
import subprocess
import tempfile
import zipfile
from pathlib import Path

OPENCORE = "2608743afe81001114a85b6fba6555edbc43813b82538e1f70220aeb0662d8be"
APFS = "b671a487460b26bc5db0f7f3e7149d40f0c0c53a9e42930ba9081286d178162d"
APPLE = "7C436110-AB2A-4BBB-A880-FE41995C9F82"
RESTRICT_EVENTS = "4D1FDA02-38C7-4A6A-9CC6-4BCCA8B30102"
KEXTS = ("Lilu.kext", "CryptexFixup.kext", "VirtualSMC.kext", "WhateverGreen.kext",
         "NVMeFix.kext", "USBToolBox.kext", "UTBMap.kext")
DRIVERS = ("HfsPlus.efi", "OpenRuntime.efi", "OpenCanopy.efi", "ResetNvramEntry.efi", "ToggleSipEntry.efi")
BOOT_ARGS = ("keepsyms=1 -lilubetaall -vsmcbeta -wegbeta -no_compat_check "
             "ipc_control_port_options=0 agdpmod=pikera -crypt_force_avx")
FILE_LOG_ONLY = 65  # verbose output resets this machine


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def edit_config(c):
    c["ACPI"]["Add"] = [a for a in c["ACPI"]["Add"] if a["Enabled"]]
    c["DeviceProperties"]["Add"] = {k: v for k, v in c["DeviceProperties"]["Add"].items()
                                    if not k.startswith("#")}
    entries = {k["BundlePath"]: k for k in c["Kernel"]["Add"] if k["BundlePath"] in KEXTS}
    c["Kernel"]["Add"] = [dict(entries[k], Enabled=True, MaxKernel="", Arch="x86_64") for k in KEXTS]
    c["Kernel"]["Add"][1].update(Comment="CryptexFixup", MinKernel="20.0.0",
                                 ExecutablePath="Contents/MacOS/CryptexFixup",
                                 PlistPath="Contents/Info.plist")
    for section in ("Patch", "Block", "Force"):
        c["Kernel"][section] = []
    c["Misc"]["Tools"], c["Misc"]["Entries"] = [], []
    c["Misc"]["Debug"]["Target"] = FILE_LOG_ONLY
    c["UEFI"]["Audio"]["AudioSupport"] = False
    template = next({k: v for k, v in d.items() if k != "HideVerbose"}  # key unknown to OpenCore 1.0.5
                    for d in c["UEFI"]["Drivers"] if d["Path"] == "HfsPlus.efi")
    c["UEFI"]["Drivers"] = [dict(template, Path=d, Enabled=True, Comment="") for d in DRIVERS]
    nvram = c["NVRAM"]
    for part in ("Add", "Delete"):
        nvram[part].pop(RESTRICT_EVENTS, None)
    nvram["Add"][APPLE] = {"boot-args": BOOT_ARGS, "csr-active-config": bytes.fromhex("03080000"),
                           "run-efi-updater": "No"}
    nvram["Delete"][APPLE] = ["boot-args", "csr-active-config", "run-efi-updater", "prev-lang:kbd"]
    c["PlatformInfo"]["Generic"].update(
        SystemProductName="MacPro7,1", SystemSerialNumber="SERIAL000000", MLB="0" * 17,
        SystemUUID="00000000-0000-0000-0000-000000000000", ROM=bytes(6))
    c["PlatformInfo"] = {k: v for k, v in c["PlatformInfo"].items()
                         if k == "Generic" or not isinstance(v, dict)}


def copy_files(source, c, cryptex, apfs, oc):
    ignore = shutil.ignore_patterns("._*", ".DS_Store")
    (oc / "ACPI").mkdir(parents=True)
    (oc / "Drivers").mkdir()
    for a in c["ACPI"]["Add"]:
        shutil.copyfile(source / "OC/ACPI" / a["Path"], oc / "ACPI" / a["Path"])
    for k in KEXTS:
        origin = cryptex if k == "CryptexFixup.kext" else source / "OC/Kexts" / k
        shutil.copytree(origin, oc / "Kexts" / k, ignore=ignore)
    shutil.copyfile(source / "OC/Drivers/HfsPlus.efi", oc / "Drivers/HfsPlus.efi")
    shutil.copyfile(apfs, oc / "Drivers/apfs_aligned.efi")
    shutil.copytree(source / "OC/Resources", oc / "Resources", ignore=ignore)


def install_opencore(archive, output):
    """Copy the pinned 1.0.5 core and validate the config with its own ocvalidate."""
    members = {"BOOT/BOOTx64.efi", "OC/OpenCore.efi"} | {f"OC/Drivers/{d}" for d in DRIVERS if d != "HfsPlus.efi"}
    with zipfile.ZipFile(archive) as z, tempfile.TemporaryDirectory() as t:
        for name in sorted(members):
            (output / "EFI" / name).write_bytes(z.read("X64/EFI/" + name))
        tool = Path(t) / "ocvalidate"
        tool.write_bytes(z.read("Utilities/ocvalidate/ocvalidate"))
        tool.chmod(0o755)
        result = subprocess.run([tool, output / "EFI/OC/config.plist"], capture_output=True, text=True)
    print(result.stdout + result.stderr)
    if result.returncode:
        raise SystemExit("ocvalidate 1.0.5 rejected the config")


def provenance(kexts):
    return {k: {"kind": "local",
                "source": "Acidanthera CryptexFixup 1.0.5 RELEASE" if k == "CryptexFixup.kext"
                else "owner's booting Tahoe Z690 EFI",
                "files": {str(f.relative_to(kexts / k)): sha(f)
                          for f in sorted((kexts / k).rglob("*")) if f.is_file()}} for k in KEXTS}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for n in ("source-efi", "opencore", "cryptexfixup", "apfs-driver", "output", "provenance"):
        p.add_argument("--" + n, type=Path, required=True)
    p.add_argument("--dry-run-host-apfs", action="store_true", help="logic test only: accept another apfs driver")
    a = p.parse_args()
    if a.output.exists():
        raise SystemExit(f"output exists: {a.output}")
    if sha(a.opencore) != OPENCORE:
        raise SystemExit("OpenCore 1.0.5 archive differs from its pin")
    if sha(a.apfs_driver) != APFS and not a.dry_run_host_apfs:
        raise SystemExit("apfs_aligned.efi is not the 25G342 one")
    config = plistlib.loads((a.source_efi / "OC/config.plist").read_bytes())
    edit_config(config)
    oc = a.output / "EFI/OC"
    (a.output / "EFI/BOOT").mkdir(parents=True)
    copy_files(a.source_efi, config, a.cryptexfixup, a.apfs_driver, oc)
    (oc / "config.plist").write_bytes(plistlib.dumps(config, sort_keys=False))
    install_opencore(a.opencore, a.output)
    a.provenance.write_text(json.dumps(provenance(oc / "Kexts"), indent=1) + "\n")


if __name__ == "__main__":
    main()
