"""Predeclared explicit generated locale replay; no held-out footage."""
import collections,hashlib,json,os,sys,time
from pathlib import Path
for k in ('OMP_NUM_THREADS','OPENBLAS_NUM_THREADS','MKL_NUM_THREADS'):os.environ[k]='1'
import numpy as np
P=Path(__file__).resolve().parent
sys.path.insert(0,str(P.parent));sys.path.insert(0,str(P.parent/'level-ppv5-mobile-audit'))
sys.path.insert(0,str(P.parent/'level-explicit-locale-audit'))
import locale_route as r
import route_batch as br
from batch_reader import BatchReader
from v5_reader import load
from compact_pp_worker import CompactPPReader
from eval_lowres_level_semantic_v2_dev import insert,datasets,D,truth,down,status
from eval_lowres_level_semantic_v2_negatives import NEGATIVE
from probe_import import ort
WORDS={'en':'Lvl','tw':'等級','jp':'レベル'}
NEG=('5','Rank 5','XP 5','Lvl. 5/9','等級 5/9','レベル 5/9','ランク 5','經驗值 5','レベル','等級')
def st(a):return {'n':len(a),'p50':round(float(np.median(a)),3),'p95_nearest_rank':round(float(sorted(a)[int(np.ceil(.95*len(a)))-1]),3)}
def eq(z):return {k:v for k,v in z.items() if k!='elapsed_ms'}
def scrub(z):
    if isinstance(z,dict):return {k:scrub(v) for k,v in z.items() if k!='score'}
    if isinstance(z,list):return [scrub(x) for x in z]
    return z
def bind(im,loc):return dict(schema=r.SCHEMA,locale=loc,rgb_sha256=r.rgb_digest(im))
def main():
    r.original.configure();u=load(P.parent/'level-ppv5-mobile-audit/private',ort);v5=CompactPPReader(u);batched=BatchReader(u)
    refs=truth();ds=datasets()['live_dev'];rois={}
    for q in json.loads((D/'highres-live-consensus-reference.json').read_text())['rows']:
        if q['field']==r.F:rois[q['source_sha256']]=q.get('rater1_tight_roi_xyxy')
    cases=[]
    for i,(im,ref) in enumerate(ds):
        gt=refs['live_dev',i][r.F]
        if gt[0]=='agreed_hidden':
            # Existing hidden old development backdrop, fabricated bound JA claim.
            a=down(im,True);cases.append(('old_hidden',a,gt,bind(a,r.JA)));continue
        if gt[0]!='agreed_readable':continue
        x,y,X,Y=rois[ref['source_sha256']];box=(x-31,y-1,X,Y+1)
        for k,w in WORDS.items():
            for val in (5,9,10):
                a=down(insert(im,box,w+' '+str(val),k),True);label=('agreed_readable',val);loc={'en':'en_US','tw':'zh_TW','jp':'ja_JP'}[k]
                cases.append((k,a,label,bind(a,loc)))
                cases.append(('jp_missing' if k=='jp' else k+'_wrong_ja',a,label,None if k=='jp' else bind(a,r.JA)))
        for t in NEG:
            lang='jp' if any(c in t for c in 'レラン') else 'tw' if any(c in t for c in '等經') else 'en'
            a=down(insert(im,box,t,lang),True);cases.append(('generated_negative',a,('agreed_hidden',None),bind(a,r.JA)))
    assert len(cases)==63
    # Explicit bad evidence checks, in addition to ordinary non-JA branches:
    a=cases[0][1];good=bind(a,r.JA)
    assert r.eligible(a,good)
    for wrong in [dict(good,rgb_sha256='0'*64),dict(good,schema='unverified'),{'locale':r.JA},None,dict(good,locale='JA_JP')]:
        assert not r.eligible(a,wrong);assert eq(r.predict(a,wrong,v5)[0])==eq(r.original.predict(a))
    s=collections.defaultdict(collections.Counter);times=collections.defaultdict(list);frozen=[]
    for g,im,gt,ev in cases:
        a,old_au=r.predict(im,ev,v5);b,au=br.predict(im,ev,batched);frozen.append((eq(a),eq(b),au,old_au))
        c=s[g];c['cases']+=1;c['record_exact']+=int(eq(a)==eq(b));c['record_except_scores_exact']+=int(scrub(eq(a))==scrub(eq(b)));c['final_stage_level_gold_value_exact']+=int(all(a['fields'][f]['value']==b['fields'][f]['value'] for f in a['fields']));c['audit_exact']+=int(au==old_au);c.update({k:v for k,v in au.items() if k!='route'});c['route_'+au['route']]+=1
        c['old_'+status(a['fields'][r.F]['value'],gt)]+=1;c['new_'+status(b['fields'][r.F]['value'],gt)]+=1
        for fld in ('phase.round_raw','economy.gold'):assert a['fields'][fld]==b['fields'][fld];c['other_fields_exact']+=1
        if au['route']=='original':assert eq(a)==eq(b);c['original_record_exact']+=1
        if b['fields'][r.F]['value'] is not None and au['route']=='known_ja':assert au['digit_attempts']>=1
    for n in range(2):
        for i,(g,im,gt,ev) in enumerate(cases):
            for arm in ('original','routed') if (n+i)%2 else ('routed','original'):
                t=time.perf_counter_ns()
                if arm=='original':z,old_au=r.predict(im,ev,v5);assert old_au==frozen[i][3]
                else:z,au=br.predict(im,ev,batched);assert au==frozen[i][2]
                dt=(time.perf_counter_ns()-t)/1e6;assert eq(z)==frozen[i][0 if arm=='original' else 1]
                times[g,arm].append(dt);times[frozen[i][2]['route'],arm].append(dt)
    print(json.dumps({'scope':'Sequential versus exact-width three-view batch inside already rejected explicit JA source route. Generated-label substitutions on two previously designated live development backgrounds, seven old hidden regression scenes with artificially bound JA metadata. 63 correlated cases, no heldout/new source, training or promotion. Two balanced warmed full-frame calls per case per arm, input already decoded; all other fields exact, default unchanged.','counts':dict(s),'warm_full_frame_ms':{'/'.join(k):st(v) for k,v in times.items()}},indent=2))
if __name__=='__main__':main()
