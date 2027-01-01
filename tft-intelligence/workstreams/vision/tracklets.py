#!/usr/bin/env python3
"""Sparse candidate evidence chains, NOT continuous labels or identity tracking.

Time gap, view, segment, cut and declared source/calibration scope reset continuity.
An absent/null calibration is unknown, not a verified calibration.
"""
import argparse, json, hashlib
from pathlib import Path

def track(frames,max_gap_us=1500000):
    if type(max_gap_us) is not int or max_gap_us<=0:raise ValueError('max_gap_us must be positive integer')
    open_={};last=None;last_key=None;last_scope=None;last_by_asset={};folded=[]
    def close(k,why):
        t=open_.pop(k); t['end_reason']=why
        t['sample_count']=len(t['evidence']);t['last_seen_us']=t['evidence'][-1]['elapsed_us']
        folded.append(t)
    for r in frames:
        t=r['elapsed_us'];key=(r['asset_sha256'],r['segment_id'],r['view'])
        # A repeated or regressing timestamp can otherwise reproduce a chain
        # ID after an intervening asset. Preserve existing IDs; require per-asset order.
        if key[0] in last_by_asset and t<=last_by_asset[key[0]]:
            raise ValueError('Frame stream out of temporal order')
        scope=(r['source_class'],r.get('calibration_sha256'))
        reason=('segment_or_view_change' if key!=last_key
                else 'source_or_calibration_change' if scope!=last_scope
                else 'visual_cut_candidate' if r['scene_cut_candidate']
                else 'observation_gap' if last is not None and t-last>max_gap_us else None)
        if reason:
            for k in list(open_):close(k,reason)
        seen=set()
        for o in r['observations']:
            k = o['field']
            if k in seen:
                raise ValueError('Repeated field at a single timestamp')
            seen.add(k)
            if o['status']!='machine_candidate' or o['value'] is None:
                if k in open_:close(k,'unobserved')
                continue
            if k in open_:
                previous = open_[k]
                if previous['evidence'][-1]['bbox_xyxy_px'] != o['bbox_xyxy_px']:
                    close(k, 'region_changed')
                elif type(previous['value']) is not type(o['value']) or previous['value'] != o['value']:
                    close(k, 'candidate_value_changed')
            if k not in open_:
                h=hashlib.sha256(json.dumps([key,k,t],separators=(',',':')).encode()).hexdigest()[:24]
                open_[k]={'id':'trk_'+h,'source_class':r['source_class'],'asset_sha256':r['asset_sha256'],'segment_id':r['segment_id'],'view':r['view'],'field':k,'value':o['value'],'first_seen_us':t,'evidence':[],'interpretation':'same_roi_candidate_at_listed_samples_only'}
            open_[k]['evidence'].append({'elapsed_us':t,'pts':r['pts'],'time_base':r['time_base'],'bbox_xyxy_px':o['bbox_xyxy_px'],'roi_rgb_sha256':o['roi_rgb_sha256']})
        for k in list(open_):
            if k not in seen:close(k,'missing_field')
        last=t;last_key=key;last_scope=scope;last_by_asset[key[0]]=t
    for k in list(open_):close(k,'end_of_input')
    return sorted(folded,key=lambda x:(x['first_seen_us'],x['field'],x['id']))
def main():
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('input',type=Path);ap.add_argument('--max-gap-us',type=int,default=1500000);ap.add_argument('--out',type=Path,required=True);a=ap.parse_args()
    with a.input.open() as f:rows=track((json.loads(l) for l in f if l.strip()),a.max_gap_us)
    with a.out.open('x') as f:
        for r in rows:f.write(json.dumps(r,sort_keys=True)+'\n')
    print(json.dumps({'evidence_chains':len(rows)}))
if __name__=='__main__':main()
