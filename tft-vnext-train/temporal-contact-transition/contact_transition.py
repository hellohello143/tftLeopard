"""Offline two-endpoint source-bound positional comparison, never a move event."""
import argparse
import json
import sys
from fractions import Fraction
from pathlib import Path

ROOT=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(ROOT/'temporal-body-intake'))
import body_intake_bridge as bridge
sys.path.insert(0,str(ROOT/'board-coordinate-map/contact-evidence-adapter'))
import contact_evidence as contact
b=bridge.b

END='tftleopard-timed-contact-endpoint/1'
LINK='tftleopard-anonymous-contact-link-review/1'
PINS={bridge.__file__:'639a3f7f610be9bb2059c2d09e85c0ec3ba60bf3cd87e30a5ba87fa782d85395',
      contact.__file__:'3c9c96ed9e3461e08d4c3e4457207084c136c9fa239814bae1aefcc0e715f005'}


def req(ok,m):
    if not ok:raise ValueError(m)


def shape(x,k):
    req(type(x) is dict and set(x)==set(k.split()),'unexpected endpoint/link fields')


def local(root,name):
    req(type(name) is str and 0<len(name)<=1024 and not Path(name).is_absolute(),'relative private artifact path required')
    p=(root/name).resolve();req(p.is_relative_to(root.resolve()) and p.is_file(),'artifact outside private root or absent')
    return p


def loc(row):return b.fields(row,b.LOC)


def read_endpoint(path,pin,root,export_dir,rows,scope,rights):
    e=contact.document(path,pin)
    shape(e,'schema locator png_file png_sha256 profile_file profile_sha256 first_review_file first_review_sha256 second_review_file second_review_sha256 adjudicator')
    req(e['schema']==END and type(e['locator']) is dict,'invalid endpoint schema')
    fid=e['locator'].get('frame_id')
    req(type(fid) is str and fid in rows and b.equal(e['locator'],loc(rows[fid])),'endpoint not bound to exact native exported occurrence')
    source=local(root,e['png_file']);raw=contact.pinned(source,e['png_sha256'])
    im=contact.raster(raw)
    with contact.Image.open(contact.io.BytesIO(raw)) as fmt:
        req(fmt.format=='PNG' and fmt.mode=='RGB','contact endpoint must be native RGB PNG')
    pix,_=bridge.ppm_pixels(export_dir,rows[fid])
    req(list(im.size)==rows[fid]['frame_size'] and im.tobytes()==pix,'endpoint PNG and exported native RGB differ')
    profile_path=local(root,e['profile_file'])
    r=contact.audit(source,e['png_sha256'],profile_path,e['profile_sha256'],local(root,e['first_review_file']),e['first_review_sha256'],
                    local(root,e['second_review_file']),e['second_review_sha256'],e['adjudicator'],scope,rights)
    profile=contact.document(profile_path,e['profile_sha256'])
    return e,r,profile


def read_link(path,pin,source_export_sha,endpoint_shas,ends):
    x=contact.document(path,pin)
    shape(x,'schema scope export_receipt_sha256 endpoint_sha256 endpoint_locators endpoint_observation_ids reviewer_id independence_attested segment_id camera_id own_view_session_id stage phase_view interval_state association_state evidence_sha256')
    req(x['schema']==LINK and x['scope']=='independent_anonymous_instance_and_context_interval_review'
        and x['export_receipt_sha256']==source_export_sha and x['endpoint_sha256']==endpoint_shas
        and b.equal(x['endpoint_locators'],[e['locator'] for e,r,p in ends])
        and x['endpoint_observation_ids']==[r['observation_id'] for e,r,p in ends],'link not bound to exact temporal/contact endpoints')
    req(contact.reviewer(x['reviewer_id']) and x['independence_attested'] is True and contact.valid_sha(x['evidence_sha256']),'explicit independent interval/association evidence required')
    for k in ('segment_id','camera_id','own_view_session_id','stage'):
        req(x[k] is None or contact.token(x[k]) and x[k].casefold() not in ('unknown','unresolved','none','placeholder','n/a','null'),'invalid reviewed context token')
    req(x['phase_view'] in ('own_planning','scout','camera_changed','combat','unknown')
        and x['interval_state'] in ('clear_same_camera','cut','unknown','occluded','view_changed')
        and x['association_state'] in ('same_anonymous_instance','possible_same','different','unknown'),'invalid interval/association state')
    return x


def compare(ends,links,max_gap_ms):
    (a,ra,pa),(z,rz,pz)=ends
    left,right=a['locator'],z['locator']
    gap=right['pts']*Fraction(*right['time_base'])-left['pts']*Fraction(*left['time_base'])
    out={'endpoint_observations':[{'locator':r['locator'],'png_sha256':r['png_sha256'],'candidate_screen_slot':o['candidate_screen_slot'],
                                    'contact_review_status':o['status'],'reason':o['reason']} for r,o,p in ends],
         'sample_gap_seconds_exact':[gap.numerator,gap.denominator],
         'status':'withheld','reason':None,'possible_slot_change':None,'observed_same_endpoint_slot':None,
         'inferred_move_action_event_count_time_path':None,'continuous_stationary_presence_inferred':False,'deployment_owner_identity_empty_inferred':False}
    if int(right['frame_id'][1:])!=int(left['frame_id'][1:])+1:
        out['reason']='not_adjacent_native_decoder_occurrences';return out
    if gap<=0 or gap*1000>max_gap_ms:
        out['reason']='unverified_or_excessive_exact_pts_gap';return out
    if left['source_sha256']==right['source_sha256']:
        out['reason']='repeated_native_pixels';return out
    l,r=links
    context=('segment_id','camera_id','own_view_session_id','stage')
    if any(l[k] is None or l[k]!=r[k] for k in context) or any(v['phase_view']!='own_planning' for v in links):
        out['reason']='unverified_or_disagreeing_own_view_context';return out
    if any(v['interval_state']!='clear_same_camera' for v in links):
        out['reason']='cut_changed_occluded_or_unreviewed_interval';return out
    if any(v['association_state']!='same_anonymous_instance' for v in links):
        out['reason']='anonymous_instance_link_not_independently_supported';return out
    if any(p.get('view')!='own' or p.get('phase')!='planning' for p in (pa,pz)):
        out['reason']='endpoint_profiles_not_own_planning';return out
    # An identical screen-coordinate lattice is required. Profiles still
    # independently bind to their exact native source; do not align them by guess.
    for k in ('frame_size','viewport_xyxy_px','owner_alignment','board','bench_slots'):
        if not b.equal(pa.get(k),pz.get(k)):
            out['reason']='different_or_unverified_screen_calibration_geometry';return out
    if ra['candidate_screen_slot'] is None or rz['candidate_screen_slot'] is None:
        out['reason']='one_or_both_contact_slots_unresolved';return out
    same=b.equal(ra['candidate_screen_slot'],rz['candidate_screen_slot'])
    out.update(status='candidate_only',reason='independent_anonymous_endpoint_comparison',possible_slot_change=not same,observed_same_endpoint_slot=same)
    return out


def audit(receipt,receipt_sha,registry,grant_id,private_root,left,left_sha,right,right_sha,first_link,first_link_sha,
          second_link,second_link_sha,adjudicator,max_gap_ms=300,include_fixtures=False):
    for f,h in PINS.items():req(contact.sha(Path(f).read_bytes())==h,'pinned dependency mismatch')
    req(type(max_gap_ms) is int and 1<=max_gap_ms<=300,'max gap must be 1 to 300ms')
    bridge.pins()
    g,ge=bridge.grant_evidence(registry,grant_id,include_fixtures)
    req(receipt.name=='receipt.json' and receipt.is_file() and not receipt.is_symlink(),'completed original native export required')
    rr,frames=bridge.receipt_info(b.read(receipt),receipt_sha,g)
    rows={r['frame_id']:r for r in frames}
    scope='generated_software_fixture' if g['dataset_class']=='synthetic_fixture' else 'authorized_local_postgame_diagnostic'
    # The active original asset and local-analysis grant are checked; no
    # evaluation/training or redistribution permission inferred.
    ends=[read_endpoint(path,pin,private_root,receipt.parent,rows,scope,ge['record_sha256']) for path,pin in ((left,left_sha),(right,right_sha))]
    req(ends[0][0]['locator']['frame_id']!=ends[1][0]['locator']['frame_id'],'same occurrence cannot form two endpoints')
    req(ends[0][0]['locator']['pts']*Fraction(*ends[0][0]['locator']['time_base'])<ends[1][0]['locator']['pts']*Fraction(*ends[1][0]['locator']['time_base']),'endpoints must be in exact native presentation order')
    links=[read_link(path,pin,receipt_sha,[left_sha,right_sha],ends) for path,pin in ((first_link,first_link_sha),(second_link,second_link_sha))]
    req(len({contact.reviewer(x['reviewer_id']) for x in links}|{contact.reviewer(adjudicator)})==3,'two independent link reviewers and distinct adjudicator required')
    out=compare(ends,links,max_gap_ms)
    req(bridge.grant_evidence(registry,grant_id,include_fixtures)==(g,ge),'active local rights grant changed')
    return {'schema':'tftleopard-timed-contact-transition-audit/1','scope':scope,'asset_sha256':ge['asset_sha256'],
            'source_grant_sha256':ge['record_sha256'],'source_export_sha256':receipt_sha,'endpoint_receipt_sha256':[left_sha,right_sha],
            'link_review_sha256':[first_link_sha,second_link_sha],'max_gap_ms':max_gap_ms,
            'scope_context_and_anonymous_link_truth_caller_attested':True,'source_event_or_training_label_produced':False,**out}


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for k in ('receipt','registry','private-root','left','right','first-link','second-link'):p.add_argument('--'+k,type=Path,required=True)
    for k in ('receipt-sha','grant-id','left-sha','right-sha','first-link-sha','second-link-sha','adjudicator'):p.add_argument('--'+k,required=True)
    p.add_argument('--max-gap-ms',type=int,default=300);p.add_argument('--include-fixtures',action='store_true')
    print(json.dumps(audit(**vars(p.parse_args())),indent=2))
