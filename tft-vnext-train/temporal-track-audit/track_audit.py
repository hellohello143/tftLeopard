"""Private source-bound sparse track-link audit; not a tracker or MOT benchmark."""
import argparse
import json
import re
import sys
from collections import Counter
from fractions import Fraction
from pathlib import Path

ROOT=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(ROOT/'temporal-body-intake'))
import body_intake_bridge as bridge
b=bridge.b

TRACE='tftleopard-panel-track-trace/1'
GOLD='tftleopard-independent-sparse-instance-review/1'
CONTEXT=('segment','owner','view','camera','stage','phase','patch')
LOC=b.LOC


def require(ok,message):
    if not ok:
        raise ValueError(message)


def key(x):
    return type(x) is str and bool(re.fullmatch(r'[A-Za-z0-9_.:/-]{1,180}',x))


def shape(row, fields):
    require(type(row) is dict and set(row)==set(fields),'unexpected input fields')


def index(trace, gold, loc):
    shape(trace,('locator','rows'))
    shape(gold,('locator','rows','context','incoming','interval_review_sha256'))
    require(b.equal(trace['locator'],loc) and b.equal(gold['locator'],loc),'evidence locator mismatch')
    ctx=gold['context']
    if ctx is not None:
        shape(ctx,CONTEXT);require(all(key(x) for x in ctx.values()),'invalid reviewed context')
    require(gold['incoming'] in ('start','clear','cut','unknown','change'),'invalid interval status')
    require(b.isdigest(gold['interval_review_sha256']),'missing interval review digest')
    require(type(trace['rows']) is list and type(gold['rows']) is list and len(trace['rows'])<=100 and len(gold['rows'])<=100,'invalid frame row count')
    pred={}; refs={}
    for r in trace['rows']:
        require(type(r) is dict and all(k in r for k in ('body_id','source_sha256','status','canonical_id','candidate_identity')),'invalid tracker row')
        i=r['body_id'];t=r.get('track_id');status=r['status'];c=r['canonical_id'];h=r['candidate_identity']
        require(key(i) and i not in pred and r['source_sha256']==loc['source_sha256'],'wrong raster or duplicate body')
        require(status in ('source_visible_name_observation','unconfirmed_track_hypothesis','unknown'),'unsupported tracker status')
        require(t is None or key(t),'invalid track key')
        if status=='unknown':require(t is None and c is None and h is None,'unknown row promoted')
        elif status=='unconfirmed_track_hypothesis':
            require(t is not None and c is None and key(h),'hypothesis promoted or track missing')
        else:
            require(t is not None and key(c) and c==h,'direct observation malformed')
        pred[i]=(t,status)
    for r in gold['rows']:
        shape(r,('body_id','instance_id','evidence_sha256'))
        i=r['body_id'];ident=r['instance_id']
        require(key(i) and i not in refs and (ident is None or key(ident)) and b.isdigest(r['evidence_sha256']),'invalid gold assertion')
        refs[i]=ident
    require(set(pred)==set(refs),'must review exact shared body universe; use null for unknown')
    known=[x for x in refs.values() if x is not None]
    require(len(known)==len(set(known)),'duplicate known instance in one frame')
    tracks=[v[0] for v in pred.values() if v[0] is not None]
    require(len(tracks)==len(set(tracks)),'tracker assigned same track to multiple bodies in a frame')
    return pred,refs


def clean_boundary(prev, cur, pg, cg, max_gap):
    if pg['context'] is None or cg['context'] is None: return 'unknown_context'
    if pg['context']!=cg['context']:return 'context_change'
    context = cg['context']
    if context['view']!='own' or context['phase']!='planning':return 'unsupported_view_or_phase'
    if cg['incoming']!='clear':return 'interval_'+cg['incoming']
    if prev['source_sha256']==cur['source_sha256']:return 'repeated_raster'
    t0=prev['pts']*Fraction(*prev['time_base']);t1=cur['pts']*Fraction(*cur['time_base'])
    if t1-t0>max_gap: return 'observation_gap'
    return None


def score(locators, traces, reviews, max_gap):
    """Score only exact shared frame-local bodies; no inferred duration."""
    require(type(max_gap) is Fraction and 0<max_gap<=Fraction(3,10),'gap bound must be <= tracker default 300ms')
    require(type(traces) is list and type(reviews) is list and len(locators)==len(traces)==len(reviews) and len(locators)>0,'exact full selected occurrence sequence required')
    counters=Counter({k:0 for k in ('sampled_body_rows','reviewed_known_instance_rows','review_unknown_instance_rows','track_observed_rows','clean_adjacent_sample_pairs','track_reuse_after_missing_sample','track_reuse_across_rejected_boundary','hypothesis_without_earlier_observed_anchor','known_same_instance_adjacent_opportunities','retained_known_instance_links','same_instance_track_key_changed','same_instance_link_abstained','candidate_adjacent_links','unknown_gold_candidate_links_excluded','known_correct_candidate_links','known_different_instance_links')});boundary_counts=Counter();seen_tracks={};old=None
    for n,(loc,tr,gr) in enumerate(zip(locators,traces,reviews)):
        require((gr.get('incoming')=='start')==(n==0),'start marker not first occurrence')
        p,g=index(tr,gr,loc)
        counters['sampled_body_rows']+=len(p)
        counters['reviewed_known_instance_rows']+=sum(x is not None for x in g.values())
        counters['review_unknown_instance_rows']+=sum(x is None for x in g.values())
        counters['track_observed_rows']+=sum(t is not None for t,_ in p.values())
        reason='first_occurrence' if old is None else clean_boundary(old[0],loc,old[1],gr,max_gap)
        if reason:boundary_counts[reason]+=1
        else:counters['clean_adjacent_sample_pairs']+=1
        cur_tracks={t:(i,s) for i,(t,s) in p.items() if t is not None}
        old_tracks={} if old is None else {t:(i,s) for i,(t,s) in old[2].items() if t is not None}
        for t,(i,status) in cur_tracks.items():
            if t in seen_tracks:
                if seen_tracks[t]!=n-1:
                    counters['track_reuse_after_missing_sample']+=1
                elif reason:
                    counters['track_reuse_across_rejected_boundary']+=1
            elif status=='unconfirmed_track_hypothesis':
                counters['hypothesis_without_earlier_observed_anchor']+=1
            seen_tracks[t]=n
        if reason is None:
            prior_g=old[3]
            prev_by={v:i for i,v in prior_g.items() if v is not None}
            cur_by={v:i for i,v in g.items() if v is not None}
            for instance in prev_by.keys() & cur_by.keys():
                counters['known_same_instance_adjacent_opportunities']+=1
                a=old[2][prev_by[instance]][0];c=p[cur_by[instance]][0]
                if a is not None and a==c:counters['retained_known_instance_links']+=1
                elif a is not None and c is not None:counters['same_instance_track_key_changed']+=1
                else:counters['same_instance_link_abstained']+=1
            for t in old_tracks.keys() & cur_tracks.keys():
                counters['candidate_adjacent_links']+=1
                a=prior_g[old_tracks[t][0]];c=g[cur_tracks[t][0]]
                if a is None or c is None:counters['unknown_gold_candidate_links_excluded']+=1
                elif a==c:counters['known_correct_candidate_links']+=1
                else:counters['known_different_instance_links']+=1
        old=loc,gr,p,g
    numer=counters['known_correct_candidate_links']
    require(numer==counters['retained_known_instance_links'],'internal count mismatch')
    def ratio(a,d):return a/d if d else None
    return {'counts':dict(sorted(counters.items())), 'excluded_boundary_counts':dict(sorted(boundary_counts.items())),
            'sample_link_precision_given_known_review':ratio(numer,numer+counters['known_different_instance_links']),
            'sample_link_retention_given_known_adjacent_instances':ratio(numer,counters['known_same_instance_adjacent_opportunities'])}


def audit(receipt, expected_receipt_sha, registry, grant_id, trace_file, gold_file, max_gap_ms=300, include_fixtures=False):
    require(type(max_gap_ms) is int and 1<=max_gap_ms<=300,'gap must be <= 300 ms')
    bridge.pins()
    g,ge=bridge.grant_evidence(registry,grant_id,include_fixtures)
    require(g['dataset_class']=='synthetic_fixture' or g['scopes'].get('evaluate') is True,'real evaluation requires explicit active evaluation scope')
    require(receipt.name=='receipt.json' and receipt.is_file() and not receipt.is_symlink(),'original export receipt required')
    raw=b.read(receipt);r,frames=bridge.receipt_info(raw,expected_receipt_sha,g)
    locs=[b.fields(x,LOC) for x in frames];total=0
    for loc in locs:
        _,size=bridge.ppm_pixels(receipt.parent,loc);total+=size
        require(total<=bridge.MAX_TOTAL_BYTES,'raster byte budget exceeded')
    def load(path,version):
        raw=b.read(path);doc=b.strict(raw)
        shape(doc,('schema','source_export_sha256','scope','frames'))
        require(doc['schema']==version and doc['source_export_sha256']==expected_receipt_sha,'wrong trace/review scope or exact source receipt')
        return raw,doc
    tb,tr=load(trace_file,TRACE);gb,gr=load(gold_file,GOLD)
    require(tr['scope']=='frozen_panel_tracker_outputs' and gr['scope']=='independent_blind_instance_review_shared_body_universe','unverified trace/review scope')
    require(b.digest(tb)!=b.digest(gb),'trace and review must be separate artifacts')
    out=score(locs,tr['frames'],gr['frames'],Fraction(max_gap_ms,1000))
    require(bridge.grant_evidence(registry,grant_id,include_fixtures)==(g,ge),'grant changed')
    return {'schema':'tftleopard-sparse-track-audit/1','access':'private_local_retrospective_only','source_export_sha256':expected_receipt_sha,
            'trace_sha256':b.digest(tb),'review_sha256':b.digest(gb),'source_grant_sha256':ge['record_sha256'],
            'dataset_class':g['dataset_class'],'sampled_occurrences':len(locs),'max_gap_ms':max_gap_ms,
            'caller_attested_gold_independence_and_review_truth':True,
            'identity_labels_emitted':False,'time_interpolation_emitted':False,
            'accuracy_scope':'conditional_sparse_association_only_not_detector_or_mot_score',**out}


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for k in ('receipt','registry','trace-file','gold-file'):p.add_argument('--'+k,type=Path,required=True)
    p.add_argument('--expected-receipt-sha',required=True);p.add_argument('--grant-id',required=True)
    p.add_argument('--max-gap-ms',type=int,default=300);p.add_argument('--include-fixtures',action='store_true')
    print(json.dumps(audit(**vars(p.parse_args())),indent=2))
