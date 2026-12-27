# Adapt host-specific guards only; hash and content checks stay as published.
import pathlib,re,sys
p=pathlib.Path(sys.argv[1])
for name in ("produce_builder_support.py","produce_hao_helpers.py","activate_x299_runtime_variant.py","produce_tahoe_donors.py","register_userspace_and_kernel.py","reconcile_runtime_and_native.py"):
    f=p/name; s=f.read_text(); o=s
    s=s.replace('"25G429"','"25G450"')
    s=re.sub(r'if not any\(f" on \{(\w+)\} \(apfs,"', r'if os.stat(\1).st_dev != os.stat(Path.home()).st_dev and not any(f" on {\1} (apfs,"', s)
    assert s!=o,name
    f.write_text(s); print("adapted",name, 'st_dev' in s)
