"""Put the Golden Gate EFI on USB OCBACKUP; the Tahoe EFI there is kept as EFI-TAHOE. Nothing is deleted."""
import hashlib, json, os, plistlib, shutil, subprocess
from pathlib import Path
W = Path.home() / "gg-hao-work"; U = Path("/Volumes/OCBACKUP")
SRC = W / "image-build/z690-hao-final-26B131-navi23-1/assembly/work/boot-efi"
files = json.loads((SRC / "manifest.json").read_text())["files"]
files = {k: v for k, v in files.items() if k.startswith("EFI/")}  # drop .fseventsd noise
sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
def tree(root): return {p.relative_to(root).as_posix(): sha(p) for p in root.rglob("*") if p.is_file()}
info = plistlib.loads(subprocess.check_output(["diskutil", "info", "-plist", str(U)]))
assert not info["Internal"] and info["BusProtocol"] == "USB" and info["VolumeName"] == "OCBACKUP", "not the USB"
assert sha(U / "EFI/OC/config.plist") == "0ae1a6a9b98ca1c9adf0749a5674598a9fef1e78a1407d889e25ec6c9bf220b9", "USB config unexpected"
new, old = U / "EFI-GG-NEW", U / "EFI-TAHOE"
assert not new.exists() and not old.exists(), "target folder exists"
before = tree(U / "EFI"); local = W / "usb-EFI-TAHOE-copy"
if not local.exists(): shutil.copytree(U / "EFI", local, copy_function=shutil.copyfile)
assert tree(local) == before
for name in files:
    out = new / Path(name).relative_to("EFI"); out.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(SRC / "payload" / name, out)
want = {Path(k).relative_to("EFI").as_posix(): v for k, v in files.items()}
os.sync(); assert tree(new) == want, "copy differs; EFI not switched"
os.rename(U / "EFI", old); os.rename(new, U / "EFI"); os.sync()
assert tree(U / "EFI") == want and tree(old) == before
print("USB OK:", len(want), "Golden Gate files; Tahoe kept:", len(before), "files, copy in", local)
