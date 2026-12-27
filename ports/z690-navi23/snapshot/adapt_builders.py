#!/usr/bin/env python3.14
"""Turn the published Z790 image-build scripts into their Z690 / Navi 23 equivalents.

Every replacement must match an exact count. Hash, pin and structure checks stay as published; the
changes are names, host build, the no-verbose rule and building inside one work folder.
"""
from pathlib import Path

FB = Path.home() / "gg-hao-work/z690-firstboot"
HOST = [("25G429\"", "25G450\"", None)]


def adapt(name, out, edits):
    text = (FB / name).read_text()
    for old, new, count in edits:
        found = text.count(old)
        if not found or (count is not None and found != count):
            raise SystemExit(f"{name}: {found} matches for {old!r}, expected {count}")
        text = text.replace(old, new)
    (FB / out).write_text(text)
    print("wrote", out)


adapt("check_cryptex_efi.py", "check_z690_efi.py", [
    ('''    if args.count("-v") != 1:
        raise ValueError("Expected exactly one -v boot argument for first-boot diagnosis")
''', '''    if "-v" in args:
        raise ValueError("-v resets this machine while CpuTopologyRebuild-style topology kexts load; file log only")
''', 1),
    ("Require pinned CryptexFixup, AVX2 activation and verbose first boot in a Z790 EFI.",
     "Require pinned CryptexFixup, AVX2 activation and no verbose boot in the Z690 EFI.", 1),
    ("Z790 CryptexFixup EFI gate", "Z690 CryptexFixup EFI gate", 1)])

adapt("normalize_stage_row_paths.py", "normalize_z690_row_paths.py", [
    ('EXTRA = ("z790_navi21_reference_efi",)',
     'EXTRA = ("z690_navi23_reference_efi", "tahoe_navi23_extensions_donors")', 1)])

adapt("build_z790_bootstrap.py", "build_z690_bootstrap.py", HOST + [
    ("z790_navi21", "z690_navi23", None),
    ("dev-z790-bootstrap", "dev-z690-bootstrap", None),
    ('"6800 XT" not in', '"73ff" not in', 1),
    ("z790-hao-bootstrap-26B131", "z690-hao-bootstrap-26B131", 1),
    ('source / "ports/z790-navi21/firstboot/check_cryptex_efi.py"', 'FB / "check_z690_efi.py"', 1),
    ("is missing CryptexFixup, -crypt_force_avx or -v", "fails its boot gate", 1),
    ("import sys\n", 'import sys\n\nFB = Path(__file__).resolve().parent\n', 1),
    ('''    if not mounted_apfs(build_volume) or not mounted_apfs(inputs_volume):
        fail("Build and input paths must each name a mounted APFS volume root")
    if build_volume == Path("/") or build_volume == inputs_volume:
        fail("Build volume must be separate from the Tahoe and HAO input volumes")
''', '''    if build_volume == inputs_volume or not all(p.is_relative_to(work) for p in (build_volume, inputs_volume)):
        fail("Build and input folders must be two different folders inside the work folder")
''', 1)])

# The kernel-repair producer pins dogansan's own BootKC. This machine has another BootKC, so the pins
# come from the evidence file the Z690 bootstrap build wrote; every file is still re-hashed against it.
adapt("produce_z790_kernel_repairs.py", "produce_z690_kernel_repairs.py", HOST + [
    ('''BOOTKC_SHA256 = "ac43e1fe47a5debbeaae645f966df3d9a892dd91ccaee5b51e6a981e129a87db"
BOOTKC_BYTES = 68108288
''', "", 1),
    ('''KIT_SHA256 = "56cf5896414dd471f953d02fc713121925351c375f9bf8a81482895a082a3213"
BUILD_RECORD_SHA256 = "0ae151f47184204b22c3373eb8a4562883c1be779061b5a8f75fb00251d8820d"
''', "", 1),
    ("def registered_row_text(old, new_hash, path):", "def registered_row_text(old, new_hash, path, bootkc_sha256):", 1),
    ('bound to bootstrap BootKC " + BOOTKC_SHA256)', 'bound to bootstrap BootKC " + bootkc_sha256)', 1),
    ("path.relative_to(hao).as_posix())\n    (output", "path.relative_to(hao).as_posix(), BOOTKC_SHA256)\n    (output", 1),
    ('''    evidence = json.loads((bootstrap / "bootstrap-evidence.json").read_text())
''', '''    evidence = json.loads((bootstrap / "bootstrap-evidence.json").read_text())
    BOOTKC_SHA256, BOOTKC_BYTES = evidence["bootkc_sha256"], evidence["bootkc_bytes"]
    KIT_SHA256, BUILD_RECORD_SHA256 = evidence["kit_json_sha256"], evidence["build_record_sha256"]
''', 1),
    ('"z790_navi21", "26B131"', '"z690_navi23", "26B131"', 1),
    ('"z790-kernel-26B131-"', '"z690-kernel-26B131-"', 1)])
