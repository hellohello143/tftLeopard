"""Map selected existing public aggregate diagnostics into readiness V2
without inventing missing source rights, creator ancestry, PTS, timing traces
or frame-level outcomes. Deliberately does not open raw source/labels."""
from __future__ import annotations
import argparse,hashlib,json
from pathlib import Path
from evaluate_gate_v2 import assess,FIELDS
SELECTED=('native720-v37-forward6-aggregate.json','native720-stage-track-pc4-aggregate.json','lowres-dim-exposure-jptw6-aggregate.json','lowres-v32-forward5-aggregate.json','lowres-stage-track-forward4-aggregate.json','native720-viewport-exact-forward2560-aggregate.json','lowres-dim-exposure-forward5-aggregate.json')
KNOWN={'correct','wrong','abstain','hidden_withheld','hidden_false','unscored_withheld','unscored_candidate','unreadable_withheld_unscored','unreadable_candidate_unscored','unknown_withheld','unknown_candidate'}
def normalize(m):
    result={}
    for f in FIELDS:
        d=m['by_field'][f];extra=set(d)-KNOWN
        if extra:raise ValueError('Unrecognized outcome vocabulary for '+f+': '+repr(extra))
        def count(*keys):return sum(d.get(k,0) for k in keys)
        c,w,a=count('correct'),count('wrong'),count('abstain');hw,he=count('hidden_withheld'),count('hidden_false');uw,ue=count('unscored_withheld','unreadable_withheld_unscored','unknown_withheld'),count('unscored_candidate','unreadable_candidate_unscored','unknown_candidate')
        result[f]=dict(readable=c+w+a,correct=c,wrong=w,abstain_readable=a,hidden=hw+he,hidden_withheld=hw,hidden_emitted=he,unknown=uw+ue,unknown_withheld=uw,unknown_emitted=ue)
    return result
def audit(root):
    results=[]
    for name in SELECTED:
        p=root/name;b=p.read_bytes();q=json.loads(b);n=q['source_count']
        for label,m in q['models'].items():
            t=m['warm_full_frame_ms'].get('all',m['warm_full_frame_ms']);r=dict(source_scope='published_static_previews_diagnostic',distinct_source_frames=n,static_preview_frames=n,by_field=normalize(m),warm_full_frame_timing={'calls':t['n'],'p50_ms':t['p50'],'p95_ms':t['p95_nearest_rank'],'p95_method':'nearest_rank'})
            # Model reports source-level timing loops, but do not turn reported
            # scene/creator counts into verified match/creator groups, or assign
            # a source preview to a frame PTS. Fields whose truth was unreadable
            # are explicit unscored unknown, never hidden.
            a=assess(r);assert not a['qualified']
            results.append({'aggregate':name,'aggregate_sha256':hashlib.sha256(b).hexdigest(),'model':label,'reported_creator_groups_unverified':q.get('creator_count'),'reported_distinct_previews':n,'reported_warm_calls':t['n'],'readable_field_correctness':a['readable_field_correctness'],'selective_precision':a['selective_precision'],'field_outcomes':a['field_outcomes'],'p95_warm_full_frame_hud_ms':a['p95_warm_full_frame_hud_ms'],'qualified':False,'gate_reasons':a['errors']})
    return dict(scope='Audited explicitly selected published aggregate-only static-preview policy/cohort results; one same source potentially occurs in more than one historical diagnostic. Never sum them as unique, never infer match/creator identity from VOD label. No raw images, row truth, private predictions or source/fps/PTS invented. Missing source rights/ancestry/patch/timing trace/screenshot outcomes remain unverified, not data errors in the descriptive reports.',cohort_count=len(SELECTED),policy_cohort_records=len(results),qualified_count=sum(x['qualified'] for x in results),results=results)
def main():
    ap=argparse.ArgumentParser();ap.add_argument('public_aggregate_dir',type=Path);a=ap.parse_args();print(json.dumps(audit(a.public_aggregate_dir),indent=2))
if __name__=='__main__':main()
