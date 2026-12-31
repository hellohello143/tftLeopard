"""Local source/occurrence catalogue of existing reviewed diagnostic artifacts.
Integrity and recorded scope only; never an Atlas merge or evidence truth engine."""
import argparse
import hashlib
import io
import json
import sys
from collections import Counter
from pathlib import Path

from PIL import Image

ROOT=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(ROOT/'temporal-body-intake'))
import body_intake_bridge as bridge
b=bridge.b

MANIFEST='tftleopard-reviewed-artifact-index-input/1'
LINK='tftleopard-reviewed-artifact-occurrence-link/1'
FRAME_KINDS=('partial_region_body','stage_loss','visible_contact','hud_cross_layer','timed_contact_pair')
STILL_KINDS=FRAME_KINDS[:3]
KINDS={
 'partial_region_body':'tftleopard-partial-region-detection-audit/1',
 'stage_loss':'tftleopard-stage-loss-audit/1',
 'visible_contact':'tftleopard-contact-evidence-candidate/1',
 'hud_cross_layer':'tftleopard-hud-cross-layer-audit/1',
 'timed_contact_pair':'tftleopard-timed-contact-transition-audit/1',
 'sparse_track_audit':'tftleopard-sparse-track-audit/1',
 'terminal_roster':'tftleopard-terminal-roster-audit/1',
}
BRIDGE_PIN='639a3f7f610be9bb2059c2d09e85c0ec3ba60bf3cd87e30a5ba87fa782d85395'


def req(ok,msg):
    if not ok:raise ValueError(msg)


def shape(d,k):
    req(type(d) is dict and set(d)==set(k.split()),'unexpected index input fields')


def local(root,name):
    req(type(name) is str and 0<len(name)<=1024 and not Path(name).is_absolute(),'relative private file required')
    p=(root/name).resolve();req(p.is_relative_to(root.resolve()) and p.is_file(),'artifact outside specified private root or absent')
    return p


def read_pin(path,h):
    raw=b.read(path);req(b.isdigest(h) and b.digest(raw)==h,'artifact digest mismatch')
    return b.strict(raw)


def count(d,k,default=None):
    v=d.get(k,default);req(type(v) is int and v>=0,'invalid recorded diagnostic count')
    return v


def load_occurrences(receipt,receipt_sha,intake_dir,link_sha,g,ge):
    req(receipt.name=='receipt.json' and receipt.is_file() and not receipt.is_symlink(),'original completed native export required')
    original=b.read(receipt);r,rows=bridge.receipt_info(original,receipt_sha,g)
    d=read_pin(local(intake_dir,'link-receipt.json'),link_sha)
    req(type(d) is dict and d.get('schema_version')==bridge.VERSION and d.get('source_export_sha256')==receipt_sha
        and d.get('source_export_schema')==r['schema_version'] and d.get('source_grant_evidence')==ge
        and d.get('private_local_only') is True and type(d.get('training_admitted')) is int and d.get('training_admitted')==0 and d.get('human_review_produced') is False,
        'intake receipt does not bind exact export/grant/diagnostic scope')
    req(d.get('source_export_copy')=='source-export-receipt.json' and b.read(local(intake_dir,d['source_export_copy']))==original,
        'intake source export copy mismatch')
    req(d.get('intake_file')=='intake.json','unexpected intake filename')
    iv=read_pin(local(intake_dir,'intake.json'),d['intake_sha256']);sources=iv.get('sources')
    req(type(sources) is list and all(type(x) is dict and type(x.get('id')) is str and b.isdigest(x.get('sha256')) for x in sources),'invalid diagnostic intake source list')
    by={s['id']:s for s in sources};req(len(by)==len(sources),'duplicate intake source ID')
    links=d.get('links');req(type(links) is list and len(links)==len(rows)==d.get('occurrence_count'),'intake occurrence count mismatch')
    out={};png_ids={};total=0
    for l,row in zip(links,rows):
        shape(l,'original native_rgb24_sha256 png_sha256 png_file intake_source_id')
        lr=b.fields(row,b.LOC);req(b.equal(l['original'],lr),'intake link not exact exported occurrence')
        req(b.isdigest(l['png_sha256']) and b.isdigest(l['native_rgb24_sha256']) and l['png_file']==f"images/{l['png_sha256']}.png",'invalid exact PNG locator')
        src=by.get(l['intake_source_id']);req(type(src) is dict and src['sha256']==l['png_sha256'] and src.get('file')==l['png_file']
            and b.equal(src.get('frame_size'),lr['frame_size']) and src.get('partition')=='diagnostic_only'
            and src.get('review_status')=='unreviewed' and src.get('rights',{}).get('training_allowed') is False
            and src.get('rights',{}).get('redistribute_allowed') is False,'intake source binding/rights mismatch')
        if l['png_sha256'] in png_ids:req(png_ids[l['png_sha256']]==src['id'],'PNG reused with different intake rows')
        else:png_ids[l['png_sha256']]=src['id']
        rgb,n=bridge.ppm_pixels(receipt.parent,row);total+=n
        req(total<=bridge.MAX_TOTAL_BYTES and b.digest(rgb)==l['native_rgb24_sha256'],'native pixel digest or byte budget mismatch')
        path=local(intake_dir,l['png_file']);raw=bridge.contract.read_bounded(path,bridge.MAX_RASTER_BYTES)
        req(b.digest(raw)==l['png_sha256'],'intake PNG digest mismatch')
        with Image.open(io.BytesIO(raw)) as im:
            req(im.format=='PNG' and im.mode=='RGB' and list(im.size)==lr['frame_size'] and getattr(im,'n_frames',1)==1 and im.tobytes()==rgb,'contact PNG not exact native pixels')
        out[lr['frame_id']]={'locator':lr,'png_sha256':l['png_sha256'],'native_rgb_sha256':l['native_rgb24_sha256'],'artifact_ids':[]}
    req(len(png_ids)==len(by)==d.get('unique_raster_count') and set(png_ids.values())==set(by),'orphan intake source/raster count mismatch')
    return out


def native_ref(rows,v):
    req(type(v) is dict and type(v.get('frame_id')) is str and v['frame_id'] in rows and b.equal(rows[v['frame_id']]['locator'],v),'unbound native report locator')
    return v['frame_id']


def extract_summary(kind,doc,rows,receipt_sha,ge):
    req(type(doc) is dict and doc.get('schema')==KINDS[kind],'artifact schema does not match declared kind')
    generated=ge['dataset_class']=='synthetic_fixture'
    scope='generated_software_fixture' if generated else 'authorized_local_postgame_diagnostic'
    flags=[];fids=[];coverage=None
    if kind=='partial_region_body':
        req(doc.get('scope')==scope and doc.get('whole_frame_precision_ap_or_tn_reported') is False and doc.get('identity_training_or_qualification_claimed') is False,'body artifact scope unsafe')
        coverage=doc.get('coverage');req(coverage in ('partial_diagnostic','exhaustive_visible'),'unknown body review coverage')
        if count(doc,'missed_known_references')>0:flags.append('recorded_known_reference_misses')
    elif kind=='stage_loss':
        req(doc.get('source_scope')==scope and doc.get('identity_labels_or_training_admitted') is False and doc.get('whole_frame_precision_or_ap_reported') is False,'stage artifact scope unsafe')
        coverage=doc.get('coverage');req(coverage in ('partial_diagnostic','exhaustive_visible'),'unknown stage review coverage')
    elif kind=='visible_contact':
        req(doc.get('scope')==scope and doc.get('confirmed_occupancy') is False and doc.get('body_identity_or_owner_inferred') is False and doc.get('status') in ('candidate_only','withheld'),'contact artifact scope unsafe')
        coverage=doc['status']
    elif kind=='hud_cross_layer':
        req(doc.get('scope')==('generated_fixture_only' if generated else 'private_diagnostic_only') and doc.get('source_export_sha256')==receipt_sha
            and doc.get('still_clock_assigned') is False and doc.get('claim_overwritten_or_promoted') is False,'HUD comparison scope unsafe')
        fids=[native_ref(rows,doc.get('native_locator'))]
        cs=doc.get('comparison_counts');obs=doc.get('observations')
        req(type(cs) is dict and type(obs) is list and all(type(v) is int and v>=0 for v in cs.values())
            and all(type(o) is dict and type(o.get('comparison')) is str for o in obs)
            and dict(Counter(o['comparison'] for o in obs))==cs,'HUD consistency counts mismatch')
        if count(cs,'independent_readings_conflict',0):flags.append('recorded_independent_hud_reading_conflict')
        if count(cs,'shared_review_lineage_not_independent',0):flags.append('recorded_shared_review_lineage')
        coverage='cross_layer_review_recorded'
    elif kind=='timed_contact_pair':
        req(doc.get('scope')==scope and doc.get('source_export_sha256')==receipt_sha
            and doc.get('asset_sha256')==ge['asset_sha256'] and doc.get('source_grant_sha256')==ge['record_sha256']
            and doc.get('source_event_or_training_label_produced') is False and doc.get('status') in ('candidate_only','withheld'),'timed contact comparison scope unsafe')
        ends=doc.get('endpoint_observations');req(type(ends) is list and len(ends)==2,'invalid pair endpoint count')
        for e in ends:
            f=native_ref(rows,e.get('locator'));req(e.get('png_sha256')==rows[f]['png_sha256'],'contact endpoint PNG mismatch');fids.append(f)
        req(len(set(fids))==2 and fids==sorted(fids),'reversed or duplicate temporal endpoints')
        coverage=doc['status']
    elif kind=='sparse_track_audit':
        req(doc.get('access')=='private_local_retrospective_only' and doc.get('source_export_sha256')==receipt_sha
            and doc.get('source_grant_sha256')==ge['record_sha256'] and doc.get('dataset_class')==ge['dataset_class']
            and doc.get('sampled_occurrences')==len(rows) and doc.get('identity_labels_emitted') is False and doc.get('time_interpolation_emitted') is False,
            'track report not exact export-wide diagnostic')
        cs=doc.get('counts');req(type(cs) is dict,'invalid track counts')
        if count(cs,'known_different_instance_links',0):flags.append('recorded_known_instance_link_disagreement')
        if count(cs,'track_reuse_across_rejected_boundary',0) or count(cs,'track_reuse_after_missing_sample',0):flags.append('recorded_track_reuse_violation')
        coverage='export_wide_only'
    else:
        req(kind=='terminal_roster' and doc.get('access')=='private_retrospective_review_only'
            and doc.get('identities_or_training_labels_emitted') is False and doc.get('timestamps_inferred') is False,'terminal artifact scope unsafe')
        if count(doc,'minimum_reviewed_cards_without_a_distinct_compatible_row')>0:flags.append('recorded_terminal_roster_compatibility_deficit')
        coverage='terminal_unbound_no_native_time'
    return fids,coverage,flags


def attach_still(kind,doc,row,catalog,root,receipt_sha,artifact_sha,png_counts):
    req(type(row) is dict,'still artifact needs explicit occurrence review binding')
    shape(row,'file sha256')
    v=read_pin(local(root,row['file']),row['sha256'])
    shape(v,'schema scope source_export_sha256 artifact_sha256 native_locator source_png_sha256 occurrence_review_evidence_sha256 reviewed_occurrence_binding_attested')
    req(v['schema']==LINK and v['scope']=='reviewed_still_occurrence_link_only_no_clock_injection'
        and v['source_export_sha256']==receipt_sha and v['artifact_sha256']==artifact_sha
        and v['reviewed_occurrence_binding_attested'] is True and b.isdigest(v['occurrence_review_evidence_sha256']),'missing reviewed occurrence binding')
    f=native_ref(catalog,v['native_locator'])
    req(v['source_png_sha256']==catalog[f]['png_sha256']==doc.get('source_sha256'),'still artifact/source PNG mismatch')
    if kind=='visible_contact':req(doc.get('native_rgb_sha256')==catalog[f]['native_rgb_sha256'],'contact native RGB digest mismatch')
    # A still-only report is not intrinsically occurrence-specific; when
    # an exported PNG repeats, preserve source linkage but no temporal attach.
    repeats=png_counts[v['source_png_sha256']]
    return ([] if repeats>1 else [f]), ('repeated_raster_still_only_unattached' if repeats>1 else 'caller_reviewed_still_occurrence_link'), row['sha256']


def build(receipt,receipt_sha,registry,grant_id,intake_dir,intake_link_sha,private_root,manifest,manifest_sha,include_fixtures=False):
    req(b.digest(Path(bridge.__file__).read_bytes())==BRIDGE_PIN,'native bridge dependency changed');bridge.pins()
    g,ge=bridge.grant_evidence(registry,grant_id,include_fixtures)
    rows=load_occurrences(receipt,receipt_sha,intake_dir,intake_link_sha,g,ge)
    m=read_pin(manifest,manifest_sha);shape(m,'schema scope source_export_sha256 intake_link_sha256 expected_occurrence_artifact_kinds artifacts')
    req(m['schema']==MANIFEST and m['scope']=='private_retrospective_artifact_discovery_only' and m['source_export_sha256']==receipt_sha and m['intake_link_sha256']==intake_link_sha,'artifact manifest not exact source/receipt scope')
    expected=m['expected_occurrence_artifact_kinds'];req(type(expected) is list and len(expected)>0 and all(type(k) is str and k in FRAME_KINDS for k in expected)
        and len(set(expected))==len(expected),'invalid predeclared occurrence artifact coverage kinds')
    rs=m['artifacts'];req(type(rs) is list and len(rs)<=10000,'artifact listing exceeds bound')
    by={};export_wide=[];detached=[];artifact_bytes=0;png_counts=Counter(r['png_sha256'] for r in rows.values())
    for a in rs:
        shape(a,'kind file sha256 still_occurrence_link')
        k=a['kind'];h=a['sha256'];req(type(k) is str and k in KINDS and b.isdigest(h) and h not in by,'duplicate or unsupported artifact')
        path=local(private_root,a['file']);artifact_bytes+=path.stat().st_size
        req(artifact_bytes<=512*1024*1024,'total diagnostic artifact read budget exceeded')
        doc=read_pin(path,h);ids,coverage,flags=extract_summary(k,doc,rows,receipt_sha,ge)
        binding='intrinsic_native_locator';lh=None
        if k in STILL_KINDS:
            ids,binding,lh=attach_still(k,doc,a['still_occurrence_link'],rows,private_root,receipt_sha,h,png_counts)
        else:req(a['still_occurrence_link'] is None,'native or detached artifact cannot be manually attached')
        if k=='sparse_track_audit':binding='export_wide_not_per_occurrence';export_wide.append(h)
        elif k=='terminal_roster':binding='terminal_only_unbound_no_occurrence';detached.append(h)
        elif not ids:detached.append(h)
        for f in ids:rows[f]['artifact_ids'].append(h)
        by[h]={'kind':k,'private_relative_file':a['file'],'sha256':h,'binding':binding,'occurrence_ids':ids,
               'occurrence_link_sha256':lh,'recorded_coverage_or_status':coverage,'recorded_flags':flags,'artifact_truth_not_revalidated':True}
    counts={k:0 for k in expected}
    for f,r in rows.items():
        kinds={by[h]['kind'] for h in r['artifact_ids']}
        r['available_expected_kinds']=sorted(kinds&set(expected));r['missing_expected_kinds']=sorted(set(expected)-kinds)
        r['recorded_flags']=sorted(set(flag for h in r['artifact_ids'] for flag in by[h]['recorded_flags']))
        for k in r['available_expected_kinds']:counts[k]+=1
    req(bridge.grant_evidence(registry,grant_id,include_fixtures)==(g,ge),'active local grant changed')
    return {'schema':'tftleopard-reviewed-artifact-discovery-index/1','scope':'private_retrospective_artifact_discovery_only','dataset_class':g['dataset_class'],
            'asset_sha256':ge['asset_sha256'],'source_export_sha256':receipt_sha,'body_intake_link_sha256':intake_link_sha,'manifest_sha256':manifest_sha,
            'selected_export_occurrences':len(rows),'not_full_video_or_field_observation_coverage':True,
            'expected_occurrence_artifact_kinds':expected,'selected_occurrences_with_kind':counts,
            'occurrences':list(rows.values()),'artifacts':list(by.values()),'export_wide_artifact_ids':export_wide,'detached_artifact_ids':detached,
            'raw_values_or_identities_promoted':False,'event_timeline_or_still_clocks_created':False}


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for k in ('receipt','registry','intake-dir','private-root','manifest'):p.add_argument('--'+k,type=Path,required=True)
    for k in ('receipt-sha','grant-id','intake-link-sha','manifest-sha'):p.add_argument('--'+k,required=True)
    p.add_argument('--include-fixtures',action='store_true')
    print(json.dumps(build(**vars(p.parse_args())),indent=2))
