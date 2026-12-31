"""Read only previous approved static-development metadata, no source pixels."""
import json,collections
from pathlib import Path
P=Path(__file__).resolve().parent.parents[1]/'tft-vnext-train/modern-hud-qa/private'
def main():
    live=json.loads((P/'highres-live-split-freeze.json').read_text())['rows']
    live=[r for r in live if r.get('partition')=='development']
    staged=json.loads((P/'official-staged-split-freeze.json').read_text())['rows']
    assert len(live)==9 and len(staged)==16
    result={}
    for k,rows in [('old_live_development_preview',live),('old_official_staged_preview',staged)]:
        result[k]={'rows':len(rows),'explicit_set_id_present':sum(r.get('set_id') is not None for r in rows),'source_patch_claim_present':sum(r.get('patch_claim') is not None for r in rows),'capture_date_verified':sum(r.get('capture_date_verified') is True for r in rows),'explicit_native_client_build_present':sum(r.get('client_build') is not None for r in rows),'explicit_reviewed_layout_version_present':sum(r.get('layout_version') is not None and r.get('reviewed_layout') is True for r in rows),'static_preview_scope':sum('public static preview' in r['scope'] for r in rows),'dimensions':dict(collections.Counter('x'.join(map(str,r.get('dimensions',[]))) for r in rows))}
    print(json.dumps({'scope':'Only metadata of nine previously designated live-development and sixteen staged historical private research previews. Not historical video benchmark, no pixels, labels or forward data accessed. No source identities. No verified actual per-recording native layout signatures established.','counts':result},indent=2))
if __name__=='__main__':main()
