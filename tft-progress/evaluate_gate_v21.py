"""Readiness V2.1 extension: balanced timing and concentration controls.

Does not edit frozen V2 or treat aggregate histogram as identity proof.
"""
from __future__ import annotations
import argparse,json
from pathlib import Path
from evaluate_gate_v2 import assess as v2
def assess(report):
    result=v2(report);report=report if isinstance(report,dict) else {};errors=result['errors'];n=result['source_frames']
    def hist(d,k,groups,total):
        raw=d.get(k)
        if not isinstance(raw,dict) or not raw:errors.append(k+': exact nonempty histogram required');return {}
        out={}
        for key,value in raw.items():
            if not isinstance(key,str) or not key.isdigit() or key=='0' or str(int(key))!=key or isinstance(value,bool) or not isinstance(value,int) or value<=0:errors.append(k+': invalid positive count histogram');return {}
            out[int(key)]=value
        if sum(out.values())!=groups or sum(a*b for a,b in out.items())!=total:errors.append(k+': histogram does not exhaust reported distinct groups/frames/calls')
        return out
    matches=result['verified_match_groups'];creators=result['verified_creator_player_groups']
    m=hist(report,'match_frame_count_histogram',matches,n)
    c=hist(report,'creator_player_frame_count_histogram',creators,n)
    if m and max(m)>20:errors.append('more than 20 distinct frames per match; concentration violates conservative acquisition plan')
    if c and n and max(c)/n>.40:errors.append('one creator/player group contributes >40% of distinct frames; qualification concentrated')
    t=report.get('warm_full_frame_timing',{})
    if not isinstance(t,dict):t={}
    runs=t.get('calls')
    if isinstance(runs,bool) or not isinstance(runs,int) or runs<=0:runs=0
    h=hist(t,'calls_per_source_frame_histogram',n,runs)
    if h and len(h)!=1:errors.append('unbalanced repeated timing can overweight easy scenes: all distinct source frames must have equal timed calls')
    if t.get('balanced_timing_trace_verified') is not True:errors.append('balanced per-frame timing provenance not independently verified')
    if report.get('group_concentration_audit_verified') is not True:errors.append('match and creator count concentration provenance unverified')
    result['qualified']=not errors;result['thresholds'].update(max_distinct_frames_per_match=20,max_single_creator_player_fraction=.40,balanced_timing_repetitions=True)
    result['concentration']={'max_frames_per_verified_match':max(m) if m else None,'max_creator_player_frame_fraction':max(c)/n if c and n else None,'timed_calls_per_each_distinct_source_frame':next(iter(h)) if len(h)==1 else None}
    result['next_action']='model frozen; acquire separate 1,000 locked screenshots under reviewed plan' if result['qualified'] else 'do not start locked benchmark; continue independent development or resolve evidence'
    return result
def main():
    ap=argparse.ArgumentParser();ap.add_argument('aggregate_report',type=Path);a=ap.parse_args();print(json.dumps(assess(json.loads(a.aggregate_report.read_text())),indent=2))
if __name__=='__main__':main()
