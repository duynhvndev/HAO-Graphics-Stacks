#!/usr/bin/env python3
"""Read-only mounted-image audit of the rebuilt Z790 Navi 21 System volume.

Attaches only the named 100 GiB file image read-only, verifies the five bundle
trees against the staged HAO input and the Golden Gate compiler file, then
detaches the image. No installed system, EFI or physical disk is written.
"""

import argparse
import hashlib
import json
from pathlib import Path
import plistlib
import runpy
import subprocess
import time


EXPECTED_COMPILER = "f6f396f1de9da15ade127b54adc20a82a2d482e83453bc67a55e34919fb8b89b"
COMPILER = Path("System/Library/PrivateFrameworks/GPUCompiler.framework/Versions/32023/Libraries/libGPUCompilerImplLazy.dylib")
BUNDLES = ("AMDRadeonX6000MTLDriver.bundle", "AMDRadeonX6000Shared.bundle",
           "AMDShared.bundle", "AMDRadeonX6000GLDriver.bundle",
           "AMDRadeonVADriver2.bundle")
EXT = Path("System/Library/Extensions")
KDK = Path(__file__).resolve().parent.parent / "kdk-expanded/KDK.pkg/Payload"
IMAGE_BYTES = 100 * (1 << 30)
SELECT_GPT_DISK = runpy.run_path(str(Path(__file__).with_name("finalize_z690_efi.py")))["attached_whole"]


def fail(message):
    raise SystemExit(message)


def sha(path):
    digest = hashlib.sha256()
    with Path(path).open("rb") as source:
        for block in iter(lambda: source.read(8 << 20), b""):
            digest.update(block)
    return digest.hexdigest()


def detach(device):
    for attempt in range(7):
        result = subprocess.run(["/usr/bin/hdiutil", "detach", device],
                                capture_output=True, text=True)
        if result.returncode == 0:
            return
        if attempt < 6 and ("Resource busy" in result.stderr or result.returncode == 16):
            time.sleep(3)
            continue
        fail(f"Read-only image audit could not detach {device}: {result.stderr.strip()}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--final-root", required=True, type=Path,
                        help="new z790-hao-final-26B131-ATTEMPT folder")
    args = parser.parse_args()
    root = args.final_root.resolve(strict=True)
    evidence_path = root / "final-evidence.json"
    if not evidence_path.is_file():
        fail("Final image builder has not completed")
    evidence = json.loads(evidence_path.read_text())
    image = root / "assembly/target.img"
    if (evidence.get("status") != "file-backed final image assembled and EFI bound; physical boot not tested" or
            evidence.get("target") != "z690_navi23" or evidence.get("golden_build") != "26B131" or
            evidence.get("donor_build") != "25G342" or
            Path(evidence.get("image_path", "/missing")).resolve() != image or
            evidence.get("image_bytes") != IMAGE_BYTES or image.stat().st_size != IMAGE_BYTES or
            sha(image) != evidence.get("image_sha256")):
        fail("Final 100 GiB image differs from its completed builder evidence")
    staged = root / "kit-work/share/assembly-inputs/extensions"
    role_manifest = json.loads((staged / "manifest.json").read_text())
    manifest = role_manifest
    gpu = manifest.get("offline_gpu_role", {})
    entries = {row["path"]: row for row in manifest.get("entries", [])}
    changed = gpu.get("changed_paths", [])
    if (manifest.get("operation") != "extensions" or manifest.get("origin", {}).get("build") != "25G342"
            or gpu.get("family") != "navi23-73ff" or gpu.get("effective_pci_ids") != ["1002:73ff"]
            or len(changed) != 52 or any(row["mode"] == "600" for row in entries.values())):
        fail("Navi 23 role is not the verified, mode-corrected one")
    for key in changed:
        if entries[key]["kind"] == "file" and sha(staged / "payload/extensions" / key) != entries[key]["sha256"]:
            fail(f"Navi 23 role file differs: {key}")
    attached = subprocess.check_output(
        ["/usr/bin/hdiutil", "attach", "-readonly", "-nobrowse", "-owners", "on",
         "-plist", str(image)], stderr=subprocess.PIPE)
    entities = plistlib.loads(attached).get("system-entities", [])
    whole = SELECT_GPT_DISK(entities)
    try:
        systems = []
        for entity in entities:
            mount = entity.get("mount-point")
            if not mount:
                continue
            path = Path(mount)
            version = path / "System/Library/CoreServices/SystemVersion.plist"
            if version.is_file():
                try:
                    build = plistlib.loads(version.read_bytes()).get("ProductBuildVersion")
                except (ValueError, OSError):
                    continue
                if build == "26B131" and (path / EXT).is_dir():
                    systems.append(path)
        if len(systems) != 1:
            fail("Expected exactly one mounted 26B131 System volume in the read-only image")
        system = systems[0]
        verified = {}
        for name in BUNDLES:
            actual = system / EXT / name
            expected = staged / "payload/extensions" / EXT / name
            if not actual.is_dir() or not expected.is_dir():
                fail(f"Image lacks Navi 21 bundle: {name}")
            expected_files = {p.relative_to(expected): p for p in expected.rglob("*") if p.is_file()}
            actual_files = {p.relative_to(actual): p for p in actual.rglob("*") if p.is_file()}
            if expected_files.keys() != actual_files.keys():
                fail(f"Image Navi 21 bundle file inventory differs: {name}")
            for relative, source in expected_files.items():
                if sha(source) != sha(actual_files[relative]):
                    fail(f"Image Navi 21 file differs: {name}/{relative}")
            subprocess.run(["/usr/bin/codesign", "--verify", "--strict", str(actual)],
                           check=True, capture_output=True)
            verified[name] = len(expected_files)
        problems = []
        for key in changed:
            entry, path = entries[key], system / key
            if entry["kind"] == "symlink":
                if not path.is_symlink():
                    problems.append(f"{key}: not a symlink")
            elif entry["kind"] == "file":
                # HAO merges the 25G342 KDK over the role: the three X6000 kexts then carry the KDK's own
                # signed copy of the same program, which is accepted; userspace files must be the role's.
                merged = KDK / key
                accepted = {entry["sha256"]} | ({sha(merged)} if ".kext/" in key and merged.is_file() else set())
                if not path.is_file() or sha(path) not in accepted:
                    problems.append(f"{key}: missing or different")
                elif not path.stat().st_mode & 0o004:
                    problems.append(f"{key}: not readable by apps")
        if problems:
            fail("Installed Navi 23 files differ from the role:\n" + "\n".join(problems))
        compiler = system / COMPILER
        if not compiler.is_file() or sha(compiler) != EXPECTED_COMPILER:
            fail("Image does not contain the checked 26B131 GPUCompilerImplLazy file")
        report = dict(status="NAVI23_IMAGE_AUDIT_PASSED; no disk written",
                      image_sha256=evidence["image_sha256"],
                      compiler_sha256=EXPECTED_COMPILER, bundles=verified,
                      changed_role_paths=len(changed))
    finally:
        detach(whole)
    output = root / "navi23-image-audit.json"
    if output.exists():
        fail("Image audit already exists; preserve the earlier report")
    output.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n")
    print(json.dumps(report, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
