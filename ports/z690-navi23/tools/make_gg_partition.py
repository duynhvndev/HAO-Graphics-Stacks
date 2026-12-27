#!/usr/bin/env python3
"""Shrink the Tahoe APFS container on the WD SSD and add one empty APFS partition, GoldenGate.

Without --apply it only checks and prints the plan. Drives are found by partition UUID, never by diskN.
"""
import argparse, hashlib, os, plistlib, subprocess, sys, time
from pathlib import Path

MODEL, DISK_BYTES = "WDS100T1X0E-00AFY0", 1000204886016
APFS_UUID, APFS_OFFSET, APFS_BYTES = "@TAHOE_CONTAINER_PARTITION_UUID@", 16777216, 999962968064
EFI_UUID, EFI_OFFSET = "@INTERNAL_EFI_PARTITION_UUID@", 999979745280
EFI_CONFIG = Path("/Volumes/EFI-MACDISK/EFI/OC/config.plist")
EFI_SHA = "42980386bff977ab194eb43e762c83af4e39694fa4d67d3ce0ddae3f9c397780"
NAME, NEW_BYTES = "GoldenGate", 150 * 10**9
TAHOE_BYTES = APFS_BYTES - NEW_BYTES
MIN_TAHOE_FREE = 100 * 10**9
LOGS = Path(__file__).resolve().parent / "logs"


def need(ok, message):
    if not ok:
        raise SystemExit(f"STOP: {message}")


def plist(*args):
    return plistlib.loads(subprocess.check_output(["/usr/sbin/diskutil", *args]))


def efi_sha():
    return hashlib.sha256(EFI_CONFIG.read_bytes()).hexdigest()


def partitions(whole):
    return plist("list", "-plist", whole)["AllDisksAndPartitions"][0]["Partitions"]


def preflight():
    apfs, efi = plist("info", "-plist", APFS_UUID), plist("info", "-plist", EFI_UUID)
    whole = apfs["ParentWholeDisk"]
    disk = plist("info", "-plist", whole)
    need(disk["MediaName"].strip() == MODEL and disk["TotalSize"] == DISK_BYTES and disk["Internal"],
         "khong phai SSD WD 1 TB")
    need(efi["ParentWholeDisk"] == whole and efi["PartitionMapPartitionOffset"] == EFI_OFFSET,
         "phan vung EFI-MACDISK khac luc kiem tra")
    need((apfs["PartitionMapPartitionOffset"], apfs["TotalSize"]) == (APFS_OFFSET, APFS_BYTES)
         and len(partitions(whole)) == 3, "bang phan vung da thay doi, co the da chia roi")
    root = plist("info", "-plist", "/")
    container = root["APFSContainerReference"]
    need([s["APFSPhysicalStore"] for s in root["APFSPhysicalStores"]] == [apfs["DeviceIdentifier"]],
         "Tahoe dang chay khong nam tren phan vung nay")
    limits = plist("apfs", "resizeContainer", container, "limits", "-plist")
    minimum = limits.get("MinimumSizePreferred", limits.get("MinimumSizeNoGuard"))
    need(minimum and TAHOE_BYTES > minimum, f"macOS khong cho thu nho toi muc nay: {limits}")
    free = root["APFSContainerFree"] - NEW_BYTES
    need(free > MIN_TAHOE_FREE, f"Tahoe chi con {free / 1e9:.0f} GB trong")
    need(efi_sha() == EFI_SHA, "config EFI o trong khac ban da biet")
    need("gg-hao-work" not in subprocess.check_output(["/usr/bin/hdiutil", "info"], text=True),
         "con image dang gan")
    print(f"O: {MODEL} ({whole}), container Tahoe {container}")
    print(f"Tahoe: {APFS_BYTES / 1e9:.0f} GB -> {TAHOE_BYTES / 1e9:.0f} GB (toi thieu {minimum / 1e9:.0f}), con trong ~{free / 1e9:.0f} GB")
    print(f"Moi:   {NAME}, APFS trong, ~{NEW_BYTES / 1e9:.0f} GB, giua Tahoe va EFI-MACDISK")
    return whole, container


def save_gpt(whole):
    sectors = DISK_BYTES // 512
    stamp = time.strftime("%Y%m%d-%H%M%S")
    with open(f"/dev/r{whole}", "rb", buffering=0) as disk:
        for label, start, count in (("first", 0, 40), ("last", sectors - 40, 40)):
            os.lseek(disk.fileno(), start * 512, os.SEEK_SET)
            data = os.read(disk.fileno(), count * 512)
            need(len(data) == count * 512, "khong doc duoc bang phan vung")
            (LOGS / f"wd-gpt-{label}40-{stamp}.bin").write_bytes(data)
    print(f"Da luu bang phan vung cu: {LOGS}/wd-gpt-*-{stamp}.bin")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--apply", action="store_true")
    apply = parser.parse_args().apply
    whole, container = preflight()
    if not apply:
        print("CHI KIEM TRA: dat, chua thay doi gi.")
        return
    need(os.geteuid() == 0, "can sudo")
    need(input('Da sao luu du lieu quan trong? Go TAO PHAN VUNG de lam: ').strip() == "TAO PHAN VUNG", "ban chua xac nhan")
    save_gpt(whole)
    preflight()
    print("Dang thu nho Tahoe. May co the dung hinh vai phut, DUNG tat may.", flush=True)
    result = subprocess.run(["/usr/sbin/diskutil", "apfs", "resizeContainer", container,
                             f"{TAHOE_BYTES}B", "APFS", NAME, "0"])
    print(subprocess.check_output(["/usr/sbin/diskutil", "list", whole], text=True))
    need(result.returncode == 0, "diskutil bao loi; dung tat may, dung chay lai, gui log cho Claude")
    apfs, efi = plist("info", "-plist", APFS_UUID), plist("info", "-plist", EFI_UUID)
    new = [p for p in partitions(whole) if p.get("DiskUUID") not in (APFS_UUID, EFI_UUID) and p["Content"] == "Apple_APFS"]
    need(apfs["PartitionMapPartitionOffset"] == APFS_OFFSET and efi["PartitionMapPartitionOffset"] == EFI_OFFSET
         and len(new) == 1 and new[0]["Size"] > 140 * 10**9, "bo cuc moi khong nhu du kien")
    need(efi_sha() == EFI_SHA, "EFI o trong da thay doi")
    print(f"PHAN VUNG XONG: {new[0]['DeviceIdentifier']} UUID {new[0]['DiskUUID']} {new[0]['Size']} bytes. EFI o trong nguyen ven.")


if __name__ == "__main__":
    sys.stdout.reconfigure(line_buffering=True)
    main()
