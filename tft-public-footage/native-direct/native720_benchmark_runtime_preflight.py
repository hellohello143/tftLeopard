"""Read-only static package-origin check for a clean frozen benchmark worker."""
from __future__ import annotations
import argparse, importlib.machinery, json, sys
from pathlib import Path
PACKAGE_NAMES=('numpy','PIL','scipy','joblib','sklearn','onnxruntime')
PRIVATE_PATH=Path('tft-vnext-train/pretrained-ocr/private_deps')
def audit(base, search_paths=None):
    base=Path(base).resolve(strict=True)
    if not base.is_dir(): raise ValueError('benchmark base must be a directory')
    ordinary=list(sys.path if search_paths is None else search_paths)
    results={}
    for name in PACKAGE_NAMES:
        locations=[str(base/PRIVATE_PATH),*ordinary] if name=='onnxruntime' else ordinary
        spec=importlib.machinery.PathFinder.find_spec(name,locations)
        if spec is None: state='missing'
        elif not spec.origin or spec.origin in ('built-in','frozen'): state='unresolved_origin'
        else:
            origin=Path(spec.origin).resolve()
            state='inside_benchmark_base' if origin==base or base in origin.parents else 'external_origin'
            if state=='external_origin' and any((p:=Path(x).resolve())==base or base in p.parents for x in (spec.submodule_search_locations or [])): state='inside_benchmark_base'
        results[name]=state
    return {'package_resolution':results,'import_resolution_preflight_passed':all(v=='external_origin' for v in results.values()),'qualification':False,'scope':'Static top-level import resolution only, fresh process; no modules imported, assets reviewed, runtime versions checked, or predictions run. Review full lock and actual imports independently.'}
def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--base',required=True,type=Path)
    args=parser.parse_args();report=audit(args.base);print(json.dumps(report,indent=2))
    return 0 if report['import_resolution_preflight_passed'] else 2
if __name__=='__main__': raise SystemExit(main())
