"""Read-only package integrity check: rederive occurrence index and check Atlas still crops."""
import argparse
import hashlib
import io
import json
import subprocess
import sys
from collections import Counter
from pathlib import Path

from PIL import Image

ROOT=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(ROOT/'still-evidence-atlas'))
import still_contract as atlas

INDEX=ROOT/'temporal-artifact-index/artifact_index.py'
INDEX_PIN='b692e4226899a4d8f0d38bd63c5227fc1ad3430c21da6cd2aaf5a9ff650d60b0'
ATLAS_PINS={atlas.__file__:'55d80df3cc8dbc58a92c7e89eb80cc3e1ec0692c9ef18461f80351b18310870c',
  str(ROOT.parent/'tft-intelligence/workstreams/schema/contract.py'):'03f35d844ce441014ee0be4a590326e754bffb2e045f9c367ceb90938c1b5b62',
  str(ROOT.parent/'tft-intelligence/workstreams/schema/checks.py'):'7eb4ea5468a84ee86e1959f1462280ee118eaa2b114b2b725e66aa753d2816e7'}
PLAN='tftleopard-temporal-package-reproducibility-plan/1'
MAX_BYTES=64*1024*1024


def req(ok,msg):
    if not ok:raise ValueError(msg)


def sha(b):return hashlib.sha256(b).hexdigest()


def valid_sha(v):return type(v) is str and len(v)==64 and all(c in '0123456789abcdef' for c in v)


def read(path,h):
    with Path(path).open('rb') as f:r=f.read(MAX_BYTES+1)
    req(0<len(r)<=MAX_BYTES and valid_sha(h) and sha(r)==h,'exact artifact byte pin mismatch')
    return r


def decode(raw):
    def pairs(rows):
        out={}
        for k,v in rows:req(k not in out,'duplicate JSON key');out[k]=v
        return out
    def bad(v):raise ValueError('nonfinite JSON')
    return json.loads(raw,object_pairs_hook=pairs,parse_constant=bad)


def shape(o,k):req(type(o) is dict and set(o)==set(k.split()),'unexpected reproducibility plan fields')


def same(a,b):return json.dumps(a,sort_keys=True,separators=(',',':'),allow_nan=False)==json.dumps(b,sort_keys=True,separators=(',',':'),allow_nan=False)


def under(root,name):
    req(type(name) is str and not Path(name).is_absolute(),'relative artifact expected')
    p=(root/name).resolve();req(p.is_relative_to(root.resolve()) and p.is_file(),'artifact outside private package')
    return p


def reproduce_index(receipt,receipt_sha,registry,grant_id,intake_dir,intake_link_sha,private_root,artifact_manifest,artifact_manifest_sha,fixtures):
    # Isolate established modules: Atlas and body-contract packages both
    # use their own contract.py, and must not pollute each other's imports.
    req(sha(INDEX.read_bytes())==INDEX_PIN,'frozen occurrence index dependency changed')
    args=[sys.executable,'-B',str(INDEX),'--receipt',str(receipt),'--receipt-sha',receipt_sha,
          '--registry',str(registry),'--grant-id',grant_id,'--intake-dir',str(intake_dir),'--intake-link-sha',intake_link_sha,
          '--private-root',str(private_root),'--manifest',str(artifact_manifest),'--manifest-sha',artifact_manifest_sha]
    if fixtures:args.append('--include-fixtures')
    try:
        # Stream stdout to temporary file rather than unbounded capture.
        import tempfile
        with tempfile.TemporaryFile() as stdout, tempfile.TemporaryFile() as stderr:
            cp=subprocess.run(args,stdout=stdout,stderr=stderr,timeout=180)
            req(cp.returncode==0,'existing occurrence index reconstruction rejected package')
            stdout.seek(0);raw=stdout.read(MAX_BYTES+1);req(0<len(raw)<=MAX_BYTES,'reconstructed index exceeds byte budget')
            return decode(raw)
    except subprocess.TimeoutExpired as e:raise ValueError('occurrence index reconstruction timeout') from e


def check_atlas(plan,release,index,intake_dir,private_root,atlas_sha):
    req(release.get('scope')==('generated_fixture_only' if index['dataset_class']=='synthetic_fixture' else 'private_diagnostic_only'),'Atlas release and native dataset scope mismatch')
    idx=atlas.validate(release)
    by_png={}
    for o in index['occurrences']:
        h=o['png_sha256'];by_png.setdefault(h,[]).append(o)
    rows=plan['native_png_bindings'];req(type(rows) is list and len(rows)==len(by_png),'complete unique-PNG manifest required, including absent Atlas stills')
    seen_png=set();seen_still=set();c=Counter();still_png={};evidence_verified=set();seen_bytes=0;decoded_bytes=0
    evs={}
    for e in release['evidence']:evs.setdefault(e['still_id'],[]).append(e)
    for r in rows:
        shape(r,'png_sha256 atlas_still_id occurrence_frame_ids')
        h=r['png_sha256'];sid=r['atlas_still_id']
        req(valid_sha(h) and h in by_png and h not in seen_png,'duplicate or orphan native PNG binding')
        seen_png.add(h);occ=by_png[h]
        req(same(r['occurrence_frame_ids'],[o['locator']['frame_id'] for o in occ]),'binding must preserve exact full occurrence list for deduplicated PNG')
        if len(occ)>1:c['unique_pngs_with_multiple_native_occurrences']+=1
        if sid is None:c['unique_pngs_without_atlas_still']+=1;continue
        req(type(sid) is str and sid in idx['stills'] and sid not in seen_still,'invalid or duplicate Atlas still binding')
        seen_still.add(sid);still_png[sid]=h;st=idx['stills'][sid];source=idx['sources'][st['source_id']]
        req(source['sha256']==h and st['temporal_scope']=='still_only' and st['access']=='retrospective','Atlas source/role/timing mismatch')
        raw=read(under(intake_dir,f'images/{h}.png'),h);seen_bytes+=len(raw)
        req(seen_bytes<=512*1024*1024,'Atlas pixel verification byte budget exceeded')
        with Image.open(io.BytesIO(raw)) as im:
            req(im.format=='PNG' and im.mode=='RGB' and getattr(im,'n_frames',1)==1 and list(im.size)==[st['width'],st['height']],'Atlas source native raster shape mismatch')
            decoded_bytes+=im.width*im.height*3;req(decoded_bytes<=2*1024**3,'Atlas native decoded RGB budget exceeded')
            rgbh=sha(im.tobytes());req(all(o['native_rgb_sha256']==rgbh for o in occ),'Atlas native RGB digest mismatch')
            for e in evs.get(sid,[]):
                basis=e['hash_basis'];bb=e['bbox_xyxy_px']
                if basis=='raw_rgb':
                    req(atlas.bbox(bb,*im.size) and e['roi_sha256']==sha(im.crop(bb).tobytes()),'Atlas raw RGB ROI evidence digest mismatch')
                    evidence_verified.add(e['id']);c['raw_rgb_roi_evidence_verified']+=1
                elif basis=='not_available':c['evidence_without_crop_commitment']+=1
                else:c['evidence_hash_basis_not_recomputed']+=1
                if e['kind']=='visible_pixels' and e['id'] not in evidence_verified:c['visible_pixel_evidence_without_verified_raw_crop']+=1
    req(seen_png==set(by_png) and seen_still==set(idx['stills']),'all Atlas stills must map, no silent omission/extra source')
    c['unique_native_pngs']=len(by_png);c['bound_atlas_stills']=len(seen_still)
    c['metadata_sources_without_native_still_binding']=len(set(idx['sources'])-{idx['stills'][i]['source_id'] for i in seen_still})
    direct={r['claim_id'] for r in release['claim_evidence'] if r['evidence_id'] in evidence_verified and idx['evidence'][r['evidence_id']]['kind']=='visible_pixels'}
    c['claims_with_verified_direct_raw_pixel_evidence']=len(direct)
    c['claims_without_verified_direct_raw_pixel_evidence']=len(release['claims'])-len(direct)
    # Only HUD comparison artifacts intrinsically cite this Atlas release.
    occurrence={o['locator']['frame_id']:o for o in index['occurrences']}
    claim_edges={(l['claim_id'],l['evidence_id']) for l in release['claim_evidence']}
    for a in index['artifacts']:
        if a['kind']!='hud_cross_layer':continue
        raw=read(under(private_root,a['private_relative_file']),a['sha256']);report=decode(raw)
        req(report.get('still_release_sha256')==atlas_sha,'HUD artifact references different or absent Atlas release')
        req(len(a['occurrence_ids'])==1,'HUD artifact has no single occurrence')
        f=a['occurrence_ids'][0];o=occurrence[f]
        req(same(report.get('native_locator'),o['locator']),'HUD report native occurrence mismatch')
        for obs in report['observations']:
            k,e=obs.get('claim_id'),obs.get('evidence_id')
            req(type(k) is str and type(e) is str and (k,e) in claim_edges and e in evidence_verified,'HUD report claim/crop not found in exact Atlas release')
            cl=idx['claims'][k];ev=idx['evidence'][e]
            req(still_png.get(cl['still_id'])==o['png_sha256'] and cl['field']==report.get('field') and ev['roi_sha256']==report.get('roi_rgb_sha256')
                and same(cl['value'],obs.get('still_value')) and cl['status']==obs.get('still_status') and cl['origin']==obs.get('still_origin'),
                'HUD report Atlas observation provenance/value mismatch')
            c['cross_layer_atlas_observation_references_verified']+=1
        c['hud_reports_exact_atlas_release_verified']+=1
    return dict(sorted(c.items()))


def run(receipt,receipt_sha,registry,grant_id,intake_dir,intake_link_sha,private_root,artifact_manifest,artifact_manifest_sha,
        frozen_index,frozen_index_sha,atlas_release,atlas_release_sha,plan,plan_sha,include_fixtures=False):
    for f,h in ATLAS_PINS.items():req(sha(Path(f).read_bytes())==h,'Atlas validator source changed')
    p=decode(read(plan,plan_sha));shape(p,'schema scope source_export_sha256 intake_link_sha256 artifact_manifest_sha256 artifact_index_sha256 atlas_release_sha256 native_png_bindings')
    req(p['schema']==PLAN and p['scope']=='private_read_only_reproduction_check' and p['source_export_sha256']==receipt_sha and p['intake_link_sha256']==intake_link_sha
        and p['artifact_manifest_sha256']==artifact_manifest_sha and p['artifact_index_sha256']==frozen_index_sha and p['atlas_release_sha256']==atlas_release_sha,'package plan not exact artifact commitments')
    expected=decode(read(frozen_index,frozen_index_sha))
    actual=reproduce_index(receipt,receipt_sha,registry,grant_id,intake_dir,intake_link_sha,private_root,artifact_manifest,artifact_manifest_sha,include_fixtures)
    req(same(actual,expected),'frozen occurrence index differs from deterministic regeneration')
    r=decode(read(atlas_release,atlas_release_sha))
    out=check_atlas(p,r,actual,intake_dir,private_root,atlas_release_sha)
    return {'schema':'tftleopard-temporal-package-reproduction/1','scope':'private_read_only_reproduction_check','dataset_class':actual['dataset_class'],
            'plan_sha256':plan_sha,'source_export_sha256':receipt_sha,'artifact_index_sha256':frozen_index_sha,'atlas_release_sha256':atlas_release_sha,
            'occurrence_index_recomputed_exact_json_equal':True,'source_scope_and_all_recomputable_raw_rgb_roi_commitments_match':True,'unsupported_or_missing_crop_digests_not_verified':True,'pixel_commitment_truth_or_review_independence_proven':False,
            'claims_or_source_roles_changed':False,'timestamps_injected_into_still_claims':False,'training_or_publication_rights_inferred':False,
            'counts':out}


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for k in ('receipt','registry','intake-dir','private-root','artifact-manifest','frozen-index','atlas-release','plan'):p.add_argument('--'+k,type=Path,required=True)
    for k in ('receipt-sha','grant-id','intake-link-sha','artifact-manifest-sha','frozen-index-sha','atlas-release-sha','plan-sha'):p.add_argument('--'+k,required=True)
    p.add_argument('--include-fixtures',action='store_true')
    print(json.dumps(run(**vars(p.parse_args())),indent=2))
