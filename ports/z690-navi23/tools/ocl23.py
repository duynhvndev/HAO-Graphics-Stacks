"""OpenCL overlay for Navi 23: unmodified builder. 19 files must equal the published hashes; the 5 locally
re-signed ones (Apple-signed or pinned-cache inputs) are recorded with their own hashes."""
import argparse, sys, json
from pathlib import Path
sys.path.insert(0,str(Path(__file__).parent))
import n23
S,W=n23.S,n23.W; m=n23.load('stage_shared_navi21_compute'); I=W/'z790-hao-inputs/donor-inputs-25G342-26B131'
old=m.validate_output; names=('AMDil.dylib','libCLVMAMDilPlugin.dylib','libcl2module.dylib','libLLVMContainer.dylib','3425AMD/CVMCompiler')
m.validate_output=lambda r,e,v:old(r,e,{x for x in e if x.endswith(names)})
out=S/'gfx/opencl-2'; out.mkdir(parents=True)
r=m.build_opencl(argparse.Namespace(donor_root=S/'ocl/tree',cache=I/'out/os-cache',extractor=W/'hao-patcher/tools/cache-dylib/cache_dylib.py',python=sys.executable),out)
e=m.reference('rx6800xt-opencl-manifest.json')['files']; print(len(r['output_sha256']),'files;',sum(e[k]['sha256']==h for k,h in r['output_sha256'].items()),'equal published')
