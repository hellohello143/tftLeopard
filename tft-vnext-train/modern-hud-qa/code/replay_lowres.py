"""Frozen low-resolution preview v1 heldout replay, no fitting or model change.
Predictions generated before independent consensus is read. Warm diagnostic-all-fields vs operational path.
"""
import os
for k in ('OMP_NUM_THREADS','OPENBLAS_NUM_THREADS','MKL_NUM_THREADS'):os.environ[k]='1'
import json,hashlib,math,statistics,time,sys
from pathlib import Path
from PIL import Image
H=Path(__file__).resolve().parent;W=H.parents[2];root=H.parent;P=W/'tft-public-footage/native-preview';sys.path.insert(0,str(P))
import predictor
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def read(p):return json.loads(Path(p).read_text())
def stat(v):
 s=sorted(v);return dict(n=len(s),p50_ms=statistics.median(s),p95_nearest_rank_ms=s[math.ceil(.95*len(s))-1],max_ms=s[-1])
def run():
 src=root/'private/split-freeze.json';rows=[r for r in read(src)['rows'] if r['partition']=='heldout'];assert len(rows)==7
 imgs={}
 for r in rows:
  path=W/'tft-vnext-train/modern-global-acquisition/private'/r['local_name'];assert sha(path)==r['source_sha256']
  imgs[r['source_sha256']]=Image.open(path).convert('RGB')
 result={}
 for key,diag in [('operational',False),('diagnostic_all_fields',True)]:
  pred={};times=[];eligible=attempts=0
  for h,im in imgs.items():predictor.predict(im,diagnostic_all_fields=diag) # warm
  for _ in range(5):
   for h,im in imgs.items():
    t=time.perf_counter_ns();p=predictor.predict(im,diagnostic_all_fields=diag);times.append((time.perf_counter_ns()-t)/1e6);assert p['game_state'] is None
    pred[h]=p
    eligible+=sum(a.get('eligible',False) for f in p['fields'].values() for a in f.get('attempts',[]))
    attempts+=sum(a.get('attempted',False) for f in p['fields'].values() for a in f.get('attempts',[]))
  result[key]=dict(predictions=pred,warm_timing=stat(times),eligible_region_attempts=eligible,ocr_attempts=attempts,frames=7,repeats=5)
 # Freeze candidate-only results before reading truth.
 path=root/'private/lowres-heldout-replay.json';path.write_text(json.dumps(dict(profile_sha256=predictor.PROFILE_SHA,source_split_sha256=sha(src),predictor_sha256=sha(P/'predictor.py'),runs=result),indent=2)+'\n')
 ref=read(root/'private/strict-consensus-reference.json')['rows'];ref=[r for r in ref if r['partition']=='heldout'];assert len(ref)==21
 from collections import Counter
 score={}
 for name,a in result.items():
  c=Counter()
  for r in ref:
   pred=a['predictions'][r['source_sha256']]['fields'][r['field']];v=pred['value'];g=r['reference_value']
   if r['status']=='agreed_readable':
    c['visible']+=1;c['correct' if v==g else 'abstain' if v is None else 'wrong']+=1
    c['diagnostic_any_agreed_value']=c['diagnostic_any_agreed_value']+int(any(z.get('readback',{}).get('value')==g for z in pred.get('attempts',[])))
   elif r['status']=='agreed_hidden':c['hidden']+=1;c['hidden_false_accepts']+=int(v is not None)
   else:c['excluded_or_unavailable']+=1
  score[name]=dict(metrics=dict(c),warm_timing=a['warm_timing'],eligible_region_attempts=a['eligible_region_attempts'],ocr_attempts=a['ocr_attempts'],scope='diagnostic-only attempts do not become output candidates' if name!='operational' else 'operational gate, no fast-reject qualification')
 report=dict(scope='Heldout low-res preview diagnostic, 7 source images/6 groups, 3 agreed readable stages, 14 agreed hidden, 4 conflicts excluded; no training, current-patch/native or independent match claim. All predictions before reference scoring.',models=score,gate_met=False,reason='no representative editable native frames, tiny stage-only denominator, unsupported/withheld not success',raw_media_exported=False,profile_sha256=predictor.PROFILE_SHA,source_split_sha256=sha(src),predictions_sha256=sha(path))
 (root/'private/lowres-heldout-report.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2))
if __name__=='__main__':run()
