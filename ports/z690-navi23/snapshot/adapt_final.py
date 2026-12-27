#!/usr/bin/env python3.14
"""Create the Z690 final-image builder, EFI finalizer and kit check from the published Z790 ones."""
import runpy
from pathlib import Path

SRC = (Path(__file__).with_name("adapt_builders.py")).read_text()
ns = {}
exec(compile(SRC[:SRC.index('adapt("check_cryptex_efi.py"')], "adapt_builders", "exec"), ns)
adapt, HOST, FB = ns["adapt"], ns["HOST"], ns["FB"]


def between(name, start, end):
    text = (FB / name).read_text()
    i = text.index(start)
    return text[i:text.index(end, i)]


ROLE_CHECK = '''    gpu = manifest.get("offline_gpu_role", {})
    entries = {row["path"]: row for row in manifest.get("entries", [])}
    changed = gpu.get("changed_paths", [])
    if (manifest.get("operation") != "extensions" or manifest.get("origin", {}).get("build") != "25G342"
            or gpu.get("family") != "navi23-73ff" or gpu.get("effective_pci_ids") != ["1002:73ff"]
            or len(changed) != 52 or any(row["mode"] == "600" for row in entries.values())):
        BAD("Navi 23 role is not the verified, mode-corrected one")
    for key in changed:
        if entries[key]["kind"] == "file" and SHA(ROOT / "payload/extensions" / key) != entries[key]["sha256"]:
            BAD(f"Navi 23 role file differs: {key}")
'''


def role_check(bad, sha, root):
    return ROLE_CHECK.replace("BAD", bad).replace("SHA(", sha + "(").replace("ROOT", root)


F = "build_z790_final.py"
adapt(F, "build_z690_final.py", HOST + [
    (between(F, '    overlay = manifest.get("navi21_overlay", {})', "    return path, manifest"),
     role_check("fail", 'BOOT["sha256"]', "path"), 1),
    (between(F, "NAVI_BUNDLES = ", "\n\ndef fail"), "", 1),
    ("tahoe_navi21_extensions_donors", "tahoe_navi23_extensions_donors", 1),
    ("z790_navi21", "z690_navi23", None),
    ("z790-navi21-26B131.json", "z690-navi23-26B131.json", 1),
    ('"6800 XT" not in', '"73ff" not in', 1),
    ("build_z790_bootstrap.py", "build_z690_bootstrap.py", 1),
    ('HERE / "check_cryptex_efi.py"', 'HERE / "check_z690_efi.py"', 2),
    ("is missing CryptexFixup, -crypt_force_avx or -v", "fails its boot gate", 2),
    (between(F, '    audit = json.loads((HERE / "z790-target-audit.json")', "    reference_row = "), "", 1),
    ('''    if (not BOOT["mounted_apfs"](build_volume) or not BOOT["mounted_apfs"](inputs_volume)
            or build_volume == inputs_volume or build_volume == Path("/")):
        fail("Build and input paths must be different mounted APFS volume roots")
''', '''    if build_volume == inputs_volume or not all(p.is_relative_to(work) for p in (build_volume, inputs_volume)):
        fail("Build and input folders must be two different folders inside the work folder")
''', 1),
    ("z790-hao-final-26B131", "z690-hao-final-26B131", 1),
    ('source / "ports/z790-navi21/firstboot/check_z790_kit.py"', 'HERE / "check_z690_kit.py"', 1),
    ('source / "ports/z790-navi21/firstboot/finalize_navi21_efi.py"', 'HERE / "finalize_z690_efi.py"', 1),
    ('''        # HAO's generic hao-opencore post deliberately removes -v. The Z790
        # first-boot image requires it; update only the detached file image's
        # ESP and its exported EFI, then recheck the complete build evidence.
''', '''        # This machine resets with verbose output, so -v stays absent. Only the OpenCore
        # file log (Target 65) is restored in the file image's ESP and its exported EFI.
''', 1)])

Z = "finalize_navi21_efi.py"
adapt(Z, "finalize_z690_efi.py", HOST + [
    ("Finish a completed Z790 file image by retaining verbose boot in both EFIs.",
     "Finish a completed Z690 file image: OpenCore file log on, verbose off, in both EFIs.", 1),
    ('''HAO's generic hao-opencore post removes -v. This Z790 first-boot candidate
requires it. Only''', "Only", 1),
    ('r"z790-hao-final', 'r"z690-hao-final', 1),
    (between(Z, "    mounts = command(", "\n\ndef attached_whole"), "", 1),
    ("    volume = root.parent\n", "", 1),
    ("Require a named build folder directly on a separately mounted APFS volume.", "Require a named build folder.", 1),
    ('tokens.count("-v") not in (0, 1)', '"-v" in tokens', 1),
    ('    old_v_count = tokens.count("-v")\n', '    log_is_set = parsed["Misc"]["Debug"]["Target"] == FILE_LOG_ONLY\n', 1),
    ('''    if old_v_count == 0:
        updated["NVRAM"]["Add"][GUID]["boot-args"] = boot_args.rstrip() + " -v"
''', '''    updated["Misc"]["Debug"]["Target"] = FILE_LOG_ONLY
''', 1),
    ("        if old_v_count == 0:\n", "        if not log_is_set:\n", 1),
    ('"verbose_argument_added": old_v_count == 0', '"file_log_enabled": True, "verbose": False', 1),
    ("IMAGE_SIZE = 100 * (1 << 30)\n", "IMAGE_SIZE = 100 * (1 << 30)\nFILE_LOG_ONLY = 65\n", 1),
    ('HERE / "check_cryptex_efi.py"', 'HERE / "check_z690_efi.py"', 1),
    ("build_z790_final.py", "build_z690_final.py", 1),
    ("Z790_FINALIZED_FILE_IMAGE", "Z690_FINALIZED_FILE_IMAGE", 1)])

K = "check_z790_kit.py"
adapt(K, "check_z690_kit.py", [
    ('"z790-navi21-26B131"', '"z690-navi23-26B131"', 1),
    ('"z790_navi21"', '"z690_navi23"', 1),
    ("tahoe_navi21_extensions_donors", "tahoe_navi23_extensions_donors", 1),
    ('audit = json.loads((Path(__file__).with_name("z790-target-audit.json")).read_text())',
     'audit = json.loads((hao / "pipeline/targets/z690_navi23.json").read_text())["platform_data"]', 1),
    (between(K, '    overlay = extension_manifest.get("navi21_overlay", {})', "    canonical = json.loads("),
     "    manifest = extension_manifest\n" + role_check("parser.error", "file_sha", "extension") + "\n", 1),
    ("def main():\n", '''def file_sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
''', 1),
    # The repair rows were made on this machine: read the evidence next to them, and require it to name
    # the BootKC of the bootstrap build that exists here.
    (between(K, "    repair_report = json.loads(", "    lock_dir = hao"),
     '''    repair_names = {"intel_commpage_abi", "kernel_repair_efi", "kernel_repair_binding"}
    bootstrap = json.loads((hao.parent / "image-build/z690-hao-bootstrap-26B131/bootstrap-evidence.json").read_text())
    folder = f"z690-kernel-26B131-{bootstrap['bootkc_sha256'][:12]}-"
    reports = list((hao / "store/artifacts").glob(folder + "*/repair-evidence.json"))
    if len(reports) != 1:
        parser.error("expected exactly one kernel repair evidence file for this bootstrap")
    repair_report = json.loads(reports[0].read_text())
    if (repair_report.get("hao_commit") != build["commit"]
            or repair_report.get("bootstrap_bootkc_sha256") != bootstrap["bootkc_sha256"]
            or repair_report.get("binding_selftest") != "passed"
            or set(repair_report.get("row_hashes", {})) != repair_names):
        parser.error("kernel repair evidence does not match this bootstrap")
''', 1),
    ('''part.name ==
                         "z790-kernel-26B131-ac43e1fe47a5-repair-1"''', "part == reports[0].parent.resolve()", 1)])

I = "inspect_navi21_image.py"
adapt(I, "inspect_z690_image.py", [
    ("finalize_navi21_efi.py", "finalize_z690_efi.py", 1),
    ('"z790_navi21"', '"z690_navi23"', 1),
    (between(I, '    overlay = role_manifest.get("navi21_overlay", {})', "    attached = subprocess"),
     "    manifest = role_manifest\n" + role_check("fail", "sha", "staged"), 1),
    # Every changed role path must reach the installed System with its bytes AND a mode apps can read.
    ("        compiler = system / COMPILER\n", '''        problems = []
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
            fail("Installed Navi 23 files differ from the role:\\n" + "\\n".join(problems))
        compiler = system / COMPILER
''', 1),
    ("IMAGE_BYTES = 100", 'KDK = Path(__file__).resolve().parent.parent / "kdk-expanded/KDK.pkg/Payload"\nIMAGE_BYTES = 100', 1),
    ("NAVI21_IMAGE_AUDIT_PASSED", "NAVI23_IMAGE_AUDIT_PASSED", 1),
    ('                      overlay_manifest_sha256=overlay["overlay_manifest_sha256"],\n', "", 1),
    ("signed_executables=len(signed)", "changed_role_paths=len(changed)", 1),
    ("navi21-image-audit.json", "navi23-image-audit.json", 1)])
