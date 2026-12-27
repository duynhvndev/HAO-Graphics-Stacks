#!/usr/bin/env python3
"""Copy the audited Golden Gate APFS container into the GoldenGate partition of the WD SSD.

Only that one partition is opened for writing; it is found by its partition UUID. Without --apply it only checks.
"""
import argparse, hashlib, json, os, plistlib, queue, subprocess, sys, threading, time
from pathlib import Path

HERE = Path(__file__).resolve().parent
FINAL = HERE / "image-build/z690-hao-final-26B131-navi23-1"
IMAGE = FINAL / "assembly/target.img"
IMAGE_BYTES, IMAGE_SHA = 107374182400, "434fbb698b6a988dea72454f27f00c6bb33897a56effea589f8c319e3cde3998"
PART_OFFSET, PART_BYTES = 409640 * 512, 107164426240
PART_SHA = "2278758fbb3378602fc815e9a8a54d0a9075c9f7a7b0c1e1b7c8090504ac6e3e"
MODEL, DISK_BYTES = "WDS100T1X0E-00AFY0", 1000204886016
TARGET_UUID, TARGET_BYTES, TARGET_OFFSET = "@GG_PARTITION_UUID@", 150000001024, 849979744256
TAHOE_UUID, EFI_UUID = "@TAHOE_CONTAINER_PARTITION_UUID@", "@INTERNAL_EFI_PARTITION_UUID@"
EFI_CONFIG = Path("/Volumes/EFI-MACDISK/EFI/OC/config.plist")
EFI_SHA = "42980386bff977ab194eb43e762c83af4e39694fa4d67d3ce0ddae3f9c397780"
BLOCK = 8 << 20


def need(ok, message):
    if not ok:
        raise SystemExit(f"STOP: {message}")


def plist(*args):
    return plistlib.loads(subprocess.check_output(["/usr/sbin/diskutil", *args]))


def container_of(store):
    found = [c for c in plist("apfs", "list", "-plist")["Containers"]
             if [s["DeviceIdentifier"] for s in c["PhysicalStores"]] == [store]]
    need(len(found) == 1, f"khong thay dung mot container APFS tren {store}")
    return found[0]


def hashed_copy(read, size, label, write=None):
    """Read size bytes in order, hash them in a second thread, optionally write each block."""
    digest, blocks = hashlib.sha256(), queue.Queue(8)
    worker = threading.Thread(target=lambda: [digest.update(b) for b in iter(blocks.get, None)])
    worker.start()
    done, shown = 0, 0
    try:
        while done < size:
            data = read(min(BLOCK, size - done), done)
            need(data, f"{label}: het du lieu som tai {done}")
            blocks.put(data)
            if write:
                view = memoryview(data)
                while view:
                    view = view[write(view):]
            done += len(data)
            if done * 10 // size > shown:
                shown = done * 10 // size
                print(f"{label} {shown * 10}%", flush=True)
    finally:
        blocks.put(None)
        worker.join()
    return digest.hexdigest()


def transfer(image, offset, size, expected, device):
    """Write image[offset:offset+size] to /dev/r<device>, then read the partition back; both must match expected."""
    subprocess.run(["/usr/sbin/diskutil", "unmountDisk", container_of(device)["ContainerReference"]], check=True)
    disk = os.open(f"/dev/r{device}", os.O_RDWR | os.O_EXCL)
    try:
        with image.open("rb", buffering=0) as source:
            wrote = hashed_copy(lambda n, at: os.pread(source.fileno(), n, offset + at), size, "Ghi",
                                lambda view: os.write(disk, view))
        os.fsync(disk)
        need(wrote == expected, "du lieu nguon khac ban da kiem; phan vung GoldenGate chua dung duoc")
        need(hashed_copy(lambda n, at: os.pread(disk, n, at), size, "Doc lai") == expected,
             "doc lai khac ban da kiem; phan vung GoldenGate chua dung duoc")
    finally:
        os.close(disk)


def grow(device):
    for _ in range(15):
        time.sleep(2)
        if any(s["DeviceIdentifier"] == device for c in plist("apfs", "list", "-plist")["Containers"] for s in c["PhysicalStores"]):
            break
    # diskutil refuses "0" while the partition is already full size, even if the copied container is smaller:
    # step just below the partition size first, then take everything back.
    below = plist("info", "-plist", device)["TotalSize"] - (128 << 20)
    for size in (f"{below}B", "0"):
        subprocess.run(["/usr/sbin/diskutil", "apfs", "resizeContainer", device, size], check=True)
    return container_of(device)


def preflight():
    target, tahoe = plist("info", "-plist", TARGET_UUID), plist("info", "-plist", TAHOE_UUID)
    efi, whole = plist("info", "-plist", EFI_UUID), target["ParentWholeDisk"]
    disk, device = plist("info", "-plist", whole), target["DeviceIdentifier"]
    need(disk["MediaName"].strip() == MODEL and disk["TotalSize"] == DISK_BYTES and disk["Internal"]
         and tahoe["ParentWholeDisk"] == efi["ParentWholeDisk"] == whole, "khong phai SSD WD 1 TB")
    need((target["TotalSize"], target["PartitionMapPartitionOffset"]) == (TARGET_BYTES, TARGET_OFFSET)
         and device not in (tahoe["DeviceIdentifier"], efi["DeviceIdentifier"]), "phan vung GoldenGate khac du kien")
    need([s["APFSPhysicalStore"] for s in plist("info", "-plist", "/")["APFSPhysicalStores"]] == [tahoe["DeviceIdentifier"]],
         "Tahoe dang chay khong nam tren phan vung da biet")
    box = container_of(device)
    need([v["Name"] for v in box["Volumes"]] == ["GoldenGate"] and box["Volumes"][0]["CapacityInUse"] < 50 * 10**6,
         "GoldenGate khong con trong")
    need(IMAGE.stat().st_size == IMAGE_BYTES
         and json.loads((FINAL / "final-evidence.json").read_text())["image_sha256"] == IMAGE_SHA
         and json.loads((FINAL / "navi23-image-audit.json").read_text())["image_sha256"] == IMAGE_SHA, "image khong phai ban da kiem")
    need("gg-hao-work" not in subprocess.check_output(["/usr/bin/hdiutil", "info"], text=True), "con image dang gan")
    need(hashlib.sha256(EFI_CONFIG.read_bytes()).hexdigest() == EFI_SHA, "config EFI o trong khac ban da biet")
    print(f"Se XOA va ghi: {device}, GoldenGate, {TARGET_BYTES / 1e9:.0f} GB, SSD {MODEL}")
    print(f"Khong dung toi: Tahoe {tahoe['DeviceIdentifier']}, EFI-MACDISK {efi['DeviceIdentifier']}, cac o khac")
    return device


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--apply", action="store_true")
    apply = parser.parse_args().apply
    device = preflight()
    if not apply:
        print("CHI KIEM TRA: dat, chua ghi gi.")
        return
    need(os.geteuid() == 0, "can sudo")
    need(input("Go GHI GOLDENGATE de lam: ").strip() == "GHI GOLDENGATE", "ban chua xac nhan")
    need(preflight() == device, "so o vua thay doi")
    transfer(IMAGE, PART_OFFSET, PART_BYTES, PART_SHA, device)
    box = grow(device)
    need(box["CapacityCeiling"] > 149 * 10**9, "container chua noi rong het phan vung")
    subprocess.run(["/usr/sbin/diskutil", "unmountDisk", box["ContainerReference"]])
    need(hashlib.sha256(EFI_CONFIG.read_bytes()).hexdigest() == EFI_SHA, "EFI o trong da thay doi")
    print("Volumes:", ", ".join(v["Name"] for v in box["Volumes"]))
    print("GHI XONG: doc lai khop, EFI o trong nguyen ven. Chua boot thu.")


if __name__ == "__main__":
    main()
