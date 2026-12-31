"""Retrospective exact-ROI consistency audit between Atlas still and native HUD review."""
import argparse
import hashlib
import io
import json
import re
import sys
import unicodedata
from collections import Counter
from pathlib import Path

from PIL import Image

ROOT=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(ROOT/'still-evidence-atlas'))
import still_contract as atlas
sys.path.insert(0,str(ROOT/'temporal-native-frame-bridge'))
import native_frame_bridge as native
import review_brackets as brackets

JOIN='tftleopard-hud-cross-layer-binding/1'
PINS={atlas.__file__:'55d80df3cc8dbc58a92c7e89eb80cc3e1ec0692c9ef18461f80351b18310870c',
      native.__file__:'3a30c1bd9b80ed06b43f23b8d43828d8796a2e68ebd48fd0320768fe8ce595a8',
      brackets.__file__:'ccf64c9627d19bd1029dee9cab389051d772be672235a1962dc7f55d23c52ea9',
      str(ROOT.parent/'tft-intelligence/workstreams/schema/contract.py'):'03f35d844ce441014ee0be4a590326e754bffb2e045f9c367ceb90938c1b5b62',
      str(ROOT.parent/'tft-intelligence/workstreams/schema/checks.py'):'7eb4ea5468a84ee86e1959f1462280ee118eaa2b114b2b725e66aa753d2816e7'}
MAX_BYTES=64*1024*1024


def req(ok,msg):
    if not ok:raise ValueError(msg)


def sha(v):return hashlib.sha256(v).hexdigest()


def valid_sha(x):return type(x) is str and re.fullmatch('[a-f0-9]{64}',x) is not None


def pinned(p,h):
    with Path(p).open('rb') as f:r=f.read(MAX_BYTES+1)
    req(0<len(r)<=MAX_BYTES and valid_sha(h) and sha(r)==h,'exact artifact pin mismatch')
    return r


def shape(d,s):req(type(d) is dict and set(d)==set(s.split()),'unexpected cross-layer binding fields')


def reviewer(v):
    req(type(v) is str and bool(v.strip()),'reviewer key missing')
    return ' '.join(unicodedata.normalize('NFKC',v).casefold().split())


def same(a,b):return native.equal(a,b)


def read_native(receipt,receipt_sha,index,index_sha,temporal,temporal_sha,registry,grant_id,fixtures,binding):
    g=native.grant(registry,grant_id,fixtures);er=brackets.strict(pinned(receipt,receipt_sha))
    req(type(er) is dict and er.get('schema_version')==native.VERSION and er.get('private_local_only') is True and er.get('gameplay_labels_produced') is False,
        'only original completed single native export supported')
    req(er.get('asset_sha256')==g['asset_id'][7:] and er.get('dataset_class')==g['dataset_class'] and er.get('index_sha256')==index_sha,
        'source grant and exact reviewed index mismatch')
    ir=pinned(index,index_sha);tr=pinned(temporal,temporal_sha)
    idx=brackets.strict(ir);review=brackets.strict(tr)
    brackets.plan(ir,tr) # reuse original bounded temporal review validation; discard generated review requests/intervals
    req(idx.get('asset_sha256')==g['asset_id'][7:] and idx.get('schema_version')==native.INDEX and
        idx.get('bridge_version')==native.VERSION and idx.get('timestamp_review_complete') is True and idx.get('dataset_class')==g['dataset_class'],
        'not original reviewed native occurrence index')
    lr=binding['locator'];req(type(lr) is dict and type(lr.get('frame_id')) is str and re.fullmatch(r'f[0-9]{8}',lr['frame_id']),'invalid native frame locator')
    n=int(lr['frame_id'][1:]);req(n<len(idx['rows']),'frame outside original native index');r=idx['rows'][n]
    req(same(lr,native.fields(r,native.LOC)) and r['frame_id']==lr['frame_id'],'locator not exact reviewed native index')
    req(type(er.get('frames')) is list and len(er['frames'])>0 and type(er.get('frame_count_verified')) is int and er['frame_count_verified']==len(idx['rows']),'incomplete native export')
    selected=[q for q in er['frames'] if q.get('frame_id')==lr['frame_id']]
    req(len(selected)==1 and same(native.fields(selected[0],native.LOC),lr),'locator not exact exported occurrence')
    req(sum(q['source_sha256']==r['source_sha256'] for q in idx['rows'])==1,'repeated native raster occurrence; no unique still-to-time comparison')
    ctx=brackets.context(r)
    req(ctx is not None and ctx[2]=='own' and ctx[3] in ('planning','combat'),'own visible gameplay HUD context required')
    read=[q for q in review['readings'] if q['frame_id']==lr['frame_id'] and q['field']==binding['field']]
    req(len(read)==1 and read[0]['source_sha256']==lr['source_sha256'],'no exactly bound temporal scalar reading')
    w,h=lr['frame_size'];req(w*h<=16*1024*1024,'raster dimensions exceed diagnostic bound')
    filename=f"frames/{lr['frame_id']}.ppm";req(lr['file']==filename,'unsafe native export locator')
    f=receipt.parent/filename
    req(f.is_file() and not f.is_symlink() and not f.parent.is_symlink() and f.resolve().is_relative_to(receipt.parent.resolve()),'native frame file outside export')
    raw=pinned(f,lr['source_sha256']);hdr=f'P6\n{w} {h}\n255\n'.encode()
    req(raw.startswith(hdr) and len(raw)==len(hdr)+w*h*3,'not canonical native RGB24 PPM')
    return g,raw[len(hdr):],read[0]


def compare_claims(release,im,binding,reading):
    idx=atlas.validate(release)
    subject_id=binding['still_subject_id'];req(type(subject_id) is str and subject_id in idx['subjects'],'unknown still subject')
    subject=idx['subjects'][subject_id];s=idx['stills'][subject['still_id']]
    req(subject['kind']=='hud_field' and s['view_role']=='own' and s['view_status']=='verified_visible_context' and s['temporal_scope']=='still_only'
        and idx['sources'][s['source_id']]['sha256']==binding['still_png_sha256'] and [s['width'],s['height']]==list(im.size),'still subject not same exact own-view HUD raster')
    roi=binding['roi_xyxy_px'];req(atlas.bbox(roi,*im.size) and sha(im.crop(roi).tobytes())==binding['roi_rgb_sha256'],'comparison ROI bytes mismatch')
    links={}
    for l in release['claim_evidence']:links.setdefault(l['claim_id'],[]).append(l['evidence_id'])
    comp={};omitted=0
    for c in release['claims']:
        if c['subject_id']!=subject_id or c['field']!=binding['field']:continue
        eligible=[e for e in links[c['id']] if idx['evidence'][e]['kind']=='visible_pixels' and
                  idx['evidence'][e]['bbox_xyxy_px']==roi and idx['evidence'][e]['hash_basis']=='raw_rgb' and
                  idx['evidence'][e]['roi_sha256']==binding['roi_rgb_sha256']]
        if eligible:comp[c['id']]=(c,set(eligible))
        else:omitted+=1
    records=binding['claim_lineage'];req(type(records) is list and 0<len(records)<=1000,'same-field evidence lineage list required')
    recs={}
    for r in records:
        shape(r,'claim_id evidence_id review_record_sha256 ancestor_review_sha256s')
        i=r['claim_id'];req(type(i) is str and i in comp and i not in recs and type(r['evidence_id']) is str and r['evidence_id'] in comp[i][1],
                            'unbound claim/evidence lineage')
        h=r['review_record_sha256'];anc=r['ancestor_review_sha256s']
        req(type(anc) is list and len(anc)<=100 and all(valid_sha(v) for v in anc) and len(set(anc))==len(anc),'invalid ancestry review digests')
        c=comp[i][0]
        if c['origin'] in ('manual_label','adjudicated_label'):
            req(valid_sha(h) and h not in anc,'manual review lineage digest required')
        else:req(h is None and not anc,'machine/source-context claim cannot claim independent review lineage')
        recs[i]=r
    req(set(recs)==set(comp),'must account for all exact comparable same-subject field claims')
    superseded=set();sup_parents={};outside_parent=set()
    for rel in release['claim_relations']:
        if rel['relation']!='supersedes':continue
        i,j=rel['left_claim_id'],rel['right_claim_id']
        if j in comp:superseded.add(j)
        if i in comp:
            if j in comp:sup_parents.setdefault(i,[]).append(j)
            else:outside_parent.add(i)
    # Existing schema does not promise a complete human review ancestry.
    # Explicitly verify citations to in-scope superseded ancestors and keep
    # out-of-scope ancestor uncertainty from becoming independent agreement.
    for i,parents in sup_parents.items():
        for j in parents:
            if recs[j]['review_record_sha256'] is not None:
                req(set([recs[j]['review_record_sha256'],*recs[j]['ancestor_review_sha256s']])<=set(recs[i]['ancestor_review_sha256s']),'superseded ancestor lineage not carried forward')
    # A supersession cycle would otherwise silently classify every node as historical.
    pending={i:set(sup_parents.get(i,())) for i in comp}
    while pending:
        leaves={i for i,parents in pending.items() if not parents}
        req(bool(leaves),'cyclic supersession lineage')
        pending={i:parents-leaves for i,parents in pending.items() if i not in leaves}
    seen=Counter(h for r in recs.values() for h in [r['review_record_sha256'],*r['ancestor_review_sha256s']] if h is not None)
    th=binding['temporal_review_record_sha256'];tv=reading['value'];ts=reading['status'];out=[]
    for i,(c,evs) in comp.items():
        r=recs[i];lineage={r['review_record_sha256'],*r['ancestor_review_sha256s']}-{None}
        reused=any(seen[h]>1 for h in lineage)
        equal=same(c['value'],tv) if c['status']=='known' and ts=='visible' else None
        if i in superseded:status='superseded_still_claim_preserved'
        elif c['origin'] not in ('manual_label','adjudicated_label'):status='nonmanual_candidate_or_context_not_truth'
        elif c['status']!='known' or ts!='visible':status='unknown_or_hidden_preserved'
        elif not brackets.value_ok(binding['field'],c['value']) or not atlas.safe_value(binding['field'],tv):status='literal_domain_not_shared'
        elif c['basis']!='visible_text' or i in outside_parent:status='review_basis_or_parent_scope_unresolved'
        elif th in lineage or reviewer(c['reviewer_key'])==reviewer(reading['reviewer_id']):status='shared_review_lineage_not_independent'
        else:status='independent_readings_agree' if equal else 'independent_readings_conflict'
        out.append({'claim_id':i,'evidence_id':r['evidence_id'],'still_origin':c['origin'],'still_status':c['status'],'still_value':c['value'],
                    'temporal_status':ts,'temporal_value':tv,'exact_known_literal_equal':equal,'reused_still_lineage':reused,'comparison':status})
    return {'comparison_counts':dict(sorted(Counter(r['comparison'] for r in out).items())),
            'same_subject_field_other_roi_or_unbound_evidence_count':omitted,
            'reused_still_review_lineage_digest_count':sum(v>1 for v in seen.values()),'observations':out}


def audit(receipt,receipt_sha,index,index_sha,temporal,temporal_sha,registry,grant_id,still_png,still_release,still_release_sha,binding_file,binding_sha,include_fixtures=False):
    for f,h in PINS.items():req(sha(Path(f).read_bytes())==h,'pinned dependency source changed')
    native.decoder_contract()
    req(receipt.name=='receipt.json' and receipt.is_file() and not receipt.is_symlink(),'original native export receipt required')
    q=brackets.strict(pinned(binding_file,binding_sha))
    shape(q,'schema scope source_export_sha256 index_sha256 temporal_review_sha256 still_release_sha256 locator still_png_sha256 still_subject_id field roi_xyxy_px roi_rgb_sha256 native_occurrence_evidence_sha256 temporal_review_record_sha256 independent_semantic_context_review_attested claim_lineage')
    req(q['schema']==JOIN and q['scope']=='same_native_occurrence_own_visible_literal_hud_diagnostic' and q['source_export_sha256']==receipt_sha and q['index_sha256']==index_sha
        and q['temporal_review_sha256']==temporal_sha and q['still_release_sha256']==still_release_sha
        and q['field'] in brackets.FIELDS and q['independent_semantic_context_review_attested'] is True and all(valid_sha(q[k]) for k in ('native_occurrence_evidence_sha256','temporal_review_record_sha256')),'semantic/source binding or scope unsupported')
    g,pix,reading=read_native(receipt,receipt_sha,index,index_sha,temporal,temporal_sha,registry,grant_id,include_fixtures,q)
    with Image.open(io.BytesIO(pinned(still_png,q['still_png_sha256']))) as img:
        req(img.format=='PNG' and img.mode=='RGB' and getattr(img,'n_frames',1)==1 and img.getexif().get(274,1)==1
            and list(img.size)==q['locator']['frame_size'],'same exact native RGB PNG required')
        im=img.copy();req(im.tobytes()==pix,'still pixels differ from exact native exported occurrence')
    release=brackets.strict(pinned(still_release,still_release_sha))
    wanted='generated_fixture_only' if g['dataset_class']=='synthetic_fixture' else 'private_diagnostic_only'
    req(type(release) is dict and release.get('scope')==wanted,'synthetic/real layer scope mismatch')
    out=compare_claims(release,im,q,reading)
    req(native.grant(registry,grant_id,include_fixtures)==g,'local analysis grant changed')
    return {'schema':'tftleopard-hud-cross-layer-audit/1','scope':wanted,'source_export_sha256':receipt_sha,'binding_sha256':binding_sha,
            'native_locator':q['locator'],'still_release_sha256':still_release_sha,'temporal_review_sha256':temporal_sha,
            'field':q['field'],'roi_rgb_sha256':q['roi_rgb_sha256'],
            'still_clock_assigned':False,'claim_overwritten_or_promoted':False,'independent_review_and_semantic_scope_truth_caller_attested':True,**out}


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for k in ('receipt','index','temporal','registry','still-png','still-release','binding-file'):p.add_argument('--'+k,type=Path,required=True)
    for k in ('receipt-sha','index-sha','temporal-sha','grant-id','still-release-sha','binding-sha'):p.add_argument('--'+k,required=True)
    p.add_argument('--include-fixtures',action='store_true')
    print(json.dumps(audit(**vars(p.parse_args())),indent=2))
