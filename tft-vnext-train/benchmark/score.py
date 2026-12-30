"""Score complete crop predictions without treating hidden rows/abstentions as correct."""
import argparse,statistics,math
from PIL import Image
from common import *
def refs(m,t,msha):
 rows=validate_manifest(m)
 if set(t)!=set(['schema','manifest_sha256','source_reports_sha256','labels']) or t['schema']!=SCHEMA or t['manifest_sha256']!=msha:raise ValueError('truth/manifest mismatch')
 refs={}
 for l in t['labels']:
  if set(l)!=set(['row_id','expected','visibility']) or l['row_id'] not in rows or l['row_id'] in refs:raise ValueError('reference key')
  validate_value(rows[l['row_id']]['field'],l['expected'])
  if l['visibility']!=('hidden' if l['expected'] is None else 'visible'):raise ValueError('hidden truth mismatch')
  refs[l['row_id']]=l['expected']
 if set(refs)!=set(rows) or sum(x is not None for x in refs.values())!=32:raise ValueError('reference denominator')
 return refs
def summarize(data,policy):
 visible=[(r,t) for r,t in data if t is not None]
 hidden=[r for r,t in data if t is None]
 accepted=[(r,t) for r,t in visible if r['value'] is not None]
 correct=sum(r['value']==t for r,t in accepted); wrong=len(accepted)-correct
 ha=sum(r['value'] is not None for r in hidden); n=len(visible); h=len(hidden); count=len(accepted)
 lat=sorted(r['elapsed_ms'] for r,_ in data if r['elapsed_ms'] is not None)
 manual=policy=='legacy_manual_visibility_gate'
 return dict(visible=n,accepted=count,correct=correct,wrong_visible=wrong,abstained_visible=n-count,coverage=count/n if n else None,visible_precision=correct/count if count else None,visible_accuracy_with_abstention=correct/n if n else None,hidden=h,hidden_false_accepts=ha if not manual else None,hidden_manual_withheld=h-ha if manual else None,precision_including_hidden=(correct/(count+ha) if count+ha else None) if not manual else None,latency_ms=dict(n=len(lat),median=statistics.median(lat),p95_nearest_rank=lat[math.ceil(.95*len(lat))-1],sum=sum(lat)) if lat else None)
def score(predpath,manifest,truth,alternate=None):
 canonical=read(manifest);orig=validate_manifest(canonical);truthmap=refs(canonical,read(truth),digest(manifest))
 pred=read(predpath);m=read(alternate) if alternate else canonical
 rows=validate_manifest(m);p=validate_predictions(pred,m,digest(alternate or manifest))
 canonpairs={(r['source_sha256'],r['field']):r for r in orig.values()}
 compared=[];changed=0
 for k,r in rows.items():
  old=canonpairs[(r['source_sha256'],r['field'])]
  if r!=old:
   # Legacy tighter ROIs must preserve source identity, cohort and use exact subcrop.
   if not alternate or pred['policy']!='legacy_manual_visibility_gate' or any(r[s]!=old[s] for s in ['source_sha256','field','cohort','local_name']):raise ValueError('illegal alternate')
   b=old['roi_xyxy'];c=r['roi_xyxy']
   if not (b[0]<=c[0]<c[2]<=b[2] and b[1]<=c[1]<c[3]<=b[3]):raise ValueError('outside canonical crop')
   # Even a malicious alternate manifest with recomputed row ID must match source pixels.
   private=Path(__file__).resolve().parents[2]/'tft-cloud-test/private'
   fp=private/r['local_name']
   if digest(fp)!=r['source_sha256']:raise ValueError('alternate source mismatch')
   with Image.open(fp) as im:
    if pixel_digest(im.convert('RGB').crop(c))!=r['roi_rgb_sha256']:raise ValueError('alternate pixels mismatch')
   changed+=1
  compared.append((p[k],truthmap[old['row_id']],r['cohort']))
 pol=pred['policy']
 return dict(name=pred['name'],policy=pol,predictions_sha256=digest(predpath),manifest_sha256=pred['manifest_sha256'],changed_roi_count=changed,overall=summarize([(r,t) for r,t,c in compared],pol),by_field={f:summarize([(r,t) for r,t,c in compared if r['field']==f],pol) for f in FIELDS},by_cohort={co:summarize([(r,t) for r,t,c in compared if c==co],pol) for co in ('original_dev','formerly_unused')},errors=[dict(row_id=r['row_id'],field=r['field'],expected=t,predicted=r['value'],raw_score=r['score'],cohort=c) for r,t,c in compared if r['value'] is not None and r['value']!=t])
def consensus(manifest,inputs,out,name):
 m=read(manifest);idx=validate_manifest(m);sha=digest(manifest)
 if len(inputs)!=2 or digest(inputs[0])==digest(inputs[1]):raise ValueError('require two distinct canonical prediction artifacts')
 raw=[read(f) for f in inputs]
 if any(p['policy']!='blind_roi_only' for p in raw) or raw[0]['artifacts']==raw[1]['artifacts']:raise ValueError('two blind model configs required')
 pp=[validate_predictions(p,m,sha) for p in raw];rows=[]
 for k in idx:
  a,b=(p[k] for p in pp)
  if a['value'] is not None and a['value']==b['value']:
   value=a['value'];reason='two_model_same_candidate'
  else:
   value=None;reason='either_abstained' if a['value'] is None or b['value'] is None else 'candidates_conflict'
  rr={s:a[s] for s in ('row_id','field','source_sha256','roi_rgb_sha256')};rr.update(value=value,score=None,reason=reason,elapsed_ms=a['elapsed_ms']+b['elapsed_ms'] if a['elapsed_ms'] is not None and b['elapsed_ms'] is not None else None);rows.append(rr)
 p={'schema':SCHEMA,'manifest_sha256':sha,'name':name,'artifacts':{str(f.name):digest(f) for f in inputs},'policy':'consensus_blind','records':rows};validate_predictions(p,m,sha);dump(out,p)
def format_md(report):
 lines=['# Historical screenshot development diagnostic','',report['scope'],'','| Model | ROI changes | Visible correct / 32 | Visible wrong | Visible abstained | Coverage | Accepted precision (visible) | Hidden false accepts / 4 | Median ms |','|---|---:|---:|---:|---:|---:|---:|---:|---:|']
 pct=lambda x:'N/A' if x is None else f'{100*x:.1f}%'
 for r in report['models']:
  z=r['overall'];lat=z['latency_ms'];hidden='manual gate (not tested)' if z['hidden_false_accepts'] is None else str(z['hidden_false_accepts'])
  lines.append(f"| {r['name']} | {r['changed_roi_count']} | {z['correct']} | {z['wrong_visible']} | {z['abstained_visible']} | {pct(z['coverage'])} | {pct(z['visible_precision'])} | {hidden} | {'N/A' if not lat else round(lat['median'],3)} |")
 lines+=['','## Per-field visible counts','','| Model | Field | Correct / visible | Wrong | Abstained | Hidden false accepts |','|---|---|---:|---:|---:|---:|']
 for r in report['models']:
  for f,z in r['by_field'].items():lines.append(f"| {r['name']} | {f} | {z['correct']} / {z['visible']} | {z['wrong_visible']} | {z['abstained_visible']} | {'manual gate' if z['hidden_false_accepts'] is None else z['hidden_false_accepts']} |")
 lines+=['','Coverage counts accepted visible fields / all visible fields, correct/32 is not accepted precision, and no-accept precision is N/A. Hidden crops do not count as correct; legacy oracle-gated hidden rejections are not automatic visibility evidence. Fields are nested within only twelve sources, and all footage is historical and already seen. No test-set or modern-patch,VOD or production inference. Predictor latency is per crop including first call/model load if applicable; not E2E video speed. Consensus latency is summed single-crop calls, not speed measured for an assembled pipeline. No source pixels exported.']
 return '\n'.join(lines)+'\n'
if __name__=='__main__':
 here=Path(__file__).resolve().parent;ap=argparse.ArgumentParser();ap.add_argument('--manifest',type=Path,default=here/'manifest.json');ap.add_argument('--truth',type=Path,default=here/'truth.json');ap.add_argument('--prediction',type=Path,action='append',default=[]);ap.add_argument('--alternate',action='append',default=[],help='prediction_path=alternate_manifest_path');ap.add_argument('--consensus',type=Path,nargs=2);ap.add_argument('--consensus-out',type=Path,default=here/'consensus.json');ap.add_argument('--out',type=Path,default=here/'report.json');ap.add_argument('--markdown',type=Path,default=here/'REPORT.md')
 a=ap.parse_args()
 if a.consensus:consensus(a.manifest,a.consensus,a.consensus_out,'strict-two-model-consensus');a.prediction.append(a.consensus_out)
 alts={Path(p).resolve():Path(q) for p,q in (s.split('=',1) for s in a.alternate)}
 r={'schema':SCHEMA,'scope':'Known 12 historical stills; 36 exact reviewed crop fields of which 32 visible, four hidden. Formerly-unused subset is now development-only. No externally valid performance/training rights claim.','manifest_sha256':digest(a.manifest),'truth_sha256':digest(a.truth),'models':[score(p,a.manifest,a.truth,alts.get(p.resolve())) for p in a.prediction]}
 dump(a.out,r);a.markdown.write_text(format_md(r))
