"""Independent heldout highres full-frame candidate QA, no training or model selection.
Prediction phase never reads truth; source/model/profile hashes pinned; diagnostic and operational timings distinct.
"""
import argparse,hashlib,importlib.util,sys,os,json,math,statistics,time,collections
from pathlib import Path
from PIL import Image
for k in ('OMP_NUM_THREADS','OPENBLAS_NUM_THREADS','MKL_NUM_THREADS'):os.environ[k]='1'
H=Path(__file__).resolve().parent;ROOT=H.parent;W=H.parents[2];BASE=W/'tft-vnext-train/modern-global-acquisition/private'
FIELDS=('phase.round_raw','lobby.level','economy.gold')
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def read(p):return json.loads(Path(p).read_text())
def stat(v):
 s=sorted(v);return dict(n=len(s),p50_ms=statistics.median(s),p95_nearest_rank_ms=s[math.ceil(.95*len(s))-1],max_ms=s[-1])
def candidate_signature(r):
 return {f:(r.get('fields',{}).get(f,{}).get('value'),r.get('fields',{}).get(f,{}).get('roi')) for f in FIELDS}
def load_module(p):
 p=Path(p).resolve();sys.path.insert(0,str(p.parent));spec=importlib.util.spec_from_file_location('frozen_native_preview_candidate',p);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
def run_model(module,path,profile,expected,cohort,repeats,out):
 split=ROOT/'private'/{'live-heldout':'highres-live-split-freeze.json','staged-official':'official-staged-split-freeze.json','wave3-targeted':'wave3-targeted-shop-split-freeze.json'}[cohort]
 rows=read(split)['rows'];rows=[r for r in rows if r['partition']=='heldout'] if cohort=='live-heldout' else rows
 assert len(rows)=={'live-heldout':9,'staged-official':16,'wave3-targeted':3}[cohort]
 assert sha(profile)==expected
 module_sha=sha(path);ims={}
 for r in rows:
  p=BASE/r['local_name'];assert sha(p)==r['source_sha256']
  with Image.open(p) as im:ims[r['source_sha256']]=im.convert('RGB')
 runs={}
 for arm,diag in [('operational',False),('diagnostic_all_fields',True)]:
  predictions={};times=[];ocr_count=eligible=0;field_attempts=collections.Counter();scene=collections.Counter()
  for h,im in ims.items():
   d=module.predict(im,diagnostic_all_fields=diag);assert d.get('game_state') is None;predictions[h]=d
  for _ in range(repeats):
   for h,im in ims.items():
    t=time.perf_counter_ns();r=module.predict(im,diagnostic_all_fields=diag);times.append((time.perf_counter_ns()-t)/1e6)
    assert r.get('game_state') is None and candidate_signature(r)==candidate_signature(predictions[h])
    scene[str(r.get('scene','unknown'))]+=1
    for f,v in r.get('fields',{}).items():
     for a in v.get('attempts',[]):
      eligible+=int(bool(a.get('eligible')))
      attempted=bool(a.get('attempted',False));ocr_count+=int(attempted);field_attempts[f]+=int(attempted)
  runs[arm]=dict(predictions=predictions,timing=stat(times),eligible_region_attempts=eligible,ocr_region_attempts=ocr_count,field_ocr_attempts=dict(field_attempts),scene_counts=dict(scene))
 assert sha(path)==module_sha and sha(profile)==expected,'model/profile changed'
 result=dict(schema='private-preview-replay/1',cohort=cohort,predictor_sha256=module_sha,profile_sha256=expected,source_split_sha256=sha(split),source_count=len(rows),repeats=repeats,runs=runs,raw_media_exported=False)
 out.write_text(json.dumps(result,indent=2,allow_nan=False)+'\n')
def iou(a,b):
 if not (isinstance(a,list) and len(a)==4 and isinstance(b,list) and len(b)==4):return None
 x=max(0,min(a[2],b[2])-max(a[0],b[0]));y=max(0,min(a[3],b[3])-max(a[1],b[1]));aa=max(0,a[2]-a[0])*max(0,a[3]-a[1]);bb=max(0,b[2]-b[0])*max(0,b[3]-b[1]);u=aa+bb-x*y
 return x*y/u if u else 0
def score(pred,out):
 d=read(pred);co=d['cohort'];ref=read(ROOT/'private'/{'live-heldout':'highres-live-consensus-reference.json','staged-official':'official-consensus-reference.json','wave3-targeted':'wave3-consensus-reference.json'}[co])['rows']
 if co=='live-heldout':ref=[r for r in ref if r['partition']=='heldout']
 table={}
 for arm,a in d['runs'].items():
  c=collections.Counter();by=collections.defaultdict(collections.Counter);errs=[]
  for r in ref:
   p=a['predictions'][r['source_sha256']].get('fields',{}).get(r['field'],{});v=p.get('value');g=r['reference_value'];f=r['field'];st=r['status']
   if st=='agreed_readable':
    label='correct' if v==g else 'abstain' if v is None else 'wrong';c['visible']+=1;by[f]['visible']+=1;c[label]+=1;by[f][label]+=1
    if v is not None:
     for k in ('rater1_tight_roi_xyxy','rater2_roi_xyxy'):
      z=iou(p.get('roi'),r.get(k))
      if z is not None:c['roi_iou_ge05_vs_'+k]+=int(z>=.5)
    if v!=g:errs.append(dict(source_sha256=r['source_sha256'],field=f,expected=g,value=v,status=label))
   elif st=='agreed_hidden':
    c['hidden']+=1;c['hidden_false_accept']+=int(v is not None);by[f]['hidden']+=1;by[f]['hidden_false_accept']+=int(v is not None)
   else:c['excluded_or_unavailable']+=1
  table[arm]=dict(counts=dict(c),by_field={f:dict(z) for f,z in by.items()},warm_timing=a['timing'],eligible_region_attempts=a['eligible_region_attempts'],ocr_region_attempts=a['ocr_region_attempts'],field_ocr_attempts=a['field_ocr_attempts'],errors=errs)
 o=table['operational']['counts'];report=dict(scope='Private static preview resolution upgrade: same underlying frames as lowres and hidden lower HUD on heldout. No native-resolution/current patch/full-VOD/game independence claim. Staged official cohort separate single publisher.',cohort=co,predictions_sha256=sha(pred),source_count=d['source_count'],models=table,gate_met=False,reason='legacy live cohort stage only; targeted wave3 own-shop cohort has readable economy but is tiny/selection-biased; official staged cohort is one publisher, all lack independently verified current patch matches; no qualification by diagnostic attempts or fast rejects')
 out.write_text(json.dumps(report,indent=2)+'\n');print(json.dumps({k:{x:v[x] for x in ['counts','warm_timing','eligible_region_attempts','ocr_region_attempts','field_ocr_attempts']} for k,v in table.items()},indent=2))
if __name__=='__main__':
 p=argparse.ArgumentParser();s=p.add_subparsers(dest='mode',required=True);r=s.add_parser('predict');r.add_argument('--predictor',required=True,type=Path);r.add_argument('--profile',required=True,type=Path);r.add_argument('--profile-sha256',required=True);r.add_argument('--cohort',choices=['live-heldout','staged-official','wave3-targeted'],required=True);r.add_argument('--repeat',type=int,default=5);r.add_argument('--out',required=True,type=Path)
 q=s.add_parser('score');q.add_argument('--prediction',required=True,type=Path);q.add_argument('--out',required=True,type=Path);a=p.parse_args()
 if a.mode=='predict':run_model(load_module(a.predictor),a.predictor,a.profile,a.profile_sha256,a.cohort,a.repeat,a.out)
 else:score(a.prediction,a.out)
