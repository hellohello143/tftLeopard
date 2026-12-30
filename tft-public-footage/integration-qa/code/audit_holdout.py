"""Private reproducibility audit for existing grouped real-still RF100 test artifacts.
No downloads, no training values read. Run preparation, prediction, scoring in separate processes.
"""
import argparse,sys,time,collections
from pathlib import Path
from contracts import *
FIELDS=FIELDS
def keyed(rows):
 out={}
 for r in rows:
  k=(r['source_sha256'],r['field']);require(k not in out and validhash(k[0]) and k[1] in FIELDS,'duplicate/bad key');out[k]=r
 require(len(out)==21 and len({k[0] for k in out})==7,'locked test count')
 return out
def setup(base,workspace):
 acq=base/'rf100-real-training';tr=base/'training';summary=read(tr/'PRIVATE-result-summary.json')
 require(summary['primary_manifest_sha256']==sha(tr/'PRIVATE-normalized-rf100-labels.json'),'normalized training manifest hash mismatch (hash only; labels not read)')
 require(summary['independent_test_rater_comparison_sha256']==sha(tr/'PRIVATE-independent-rater-comparison.json'),'rater comparison hash mismatch')
 source=read(acq/'manifest.json');idx={r['image_sha256_from_lfs']:r for r in source}
 require(len(idx)==len(source)==49,'source manifest count/duplicate')
 families=collections.defaultdict(set);dates=collections.defaultdict(set)
 for r in source:
  require(r['source_split']=='train' and r['source_license']=='CC-BY-4.0' and r['source_revision']=='bb86f9450fffa8b0ad4a012b9c41ef7487341aa7' and r['verified'],'unreviewed source provenance')
  families[r['family_key']].add(r['split']);dates[r['source_date']].add(r['split'])
 require(all(len(s)==1 for s in (*families.values(),*dates.values())),'source date or family metadata leakage')
 require(collections.Counter(r['split'] for r in source)=={'train':35,'calibration':7,'test':7},'source split count mismatch')
 prior=set()
 for p in [workspace/'tft-vnext-train/root-benchmark/frozen-ground-truth.json',workspace/'tft-vnext-train/fresh-ocr/frozen-ground-truth.json']:
  prior.update(r['source_sha256'] for r in read(p))
 require(len(prior)==24 and not prior.intersection(idx),'old source hashes overlap')
 return acq,tr,summary,idx
def prepare(base,workspace,out):
 acq,tr,summary,idx=setup(base,workspace)
 t=keyed(read(acq/'test-labels.json'));ind=keyed(read(tr/'PRIVATE-independent-test-labels.json'))
 require(set(t)==set(ind),'rater key mismatch')
 inputs=[]
 for k,x in t.items():
  b=ind[k];s=idx[k[0]]
  require(s['split']=='test' and x['split']=='test','not locked test row')
  require(x['manual_ground_truth']==b['independent_manual_ground_truth'] and x['manual_visibility']==b['visibility']=='visible','rater disagreement/visibility')
  field_value(k[1],x['manual_ground_truth'])
  for key in ('roi_xyxy','roi_sha256_pixels_rgb','local_name'):require(x[key]==b[key],'rater evidence differs')
  require(x['local_name']==s['local_name'],'source mismatch')
  inputs.append({key:x[key] for key in ('source_sha256','field','local_name','roi_xyxy','roi_sha256_pixels_rgb')})
 write(out,dict(schema='private-locked-test-inputs/1',source_manifest_sha256=sha(acq/'manifest.json'),rows=inputs))
def predict(base,workspace,inputs,out,arm):
 # No test-reference or training labels loaded by prediction process.
 from readers import RealReader,FrozenPriorReader
 acq=base/'rf100-real-training';tr=base/'training';m=read(inputs)
 require(set(m)=={'schema','source_manifest_sha256','rows'} and m['schema']=='private-locked-test-inputs/1' and m['source_manifest_sha256']==sha(acq/'manifest.json'),'input manifest mismatch')
 idx={r['image_sha256_from_lfs']:r for r in read(acq/'manifest.json')}
 rows=keyed(m['rows']);start=time.perf_counter_ns();r=(RealReader if arm=='finetuned' else FrozenPriorReader)(workspace,tr/'PRIVATE-result-summary.json');load_ms=(time.perf_counter_ns()-start)/1e6
 results=[]
 for key,x in rows.items():
  require(set(x)=={'source_sha256','field','local_name','roi_xyxy','roi_sha256_pixels_rgb'},'label/time data in inference input')
  src=idx[x['source_sha256']]
  require(src['source_split']=='train' and src['source_license']=='CC-BY-4.0' and src['source_revision']=='bb86f9450fffa8b0ad4a012b9c41ef7487341aa7' and src['verified'] and src['split']=='test' and src['local_name']==x['local_name'],'not permitted pinned test source')
  source_path=contained(acq/'private',x['local_name']);require(source_path.stat().st_size<=20_000_000,'source byte cap');data=source_path.read_bytes()
  require(hashlib.sha256(data).hexdigest()==x['source_sha256'],'source hash mismatch')
  img=open_image(data);require(img.size==(640,640) and box_valid(x['roi_xyxy'],img.size),'bad ROI')
  crop=img.crop(x['roi_xyxy']);require(rawhash(crop)==x['roi_sha256_pixels_rgb'],'raw crop hash mismatch')
  require(compatible(key[1],crop),'geometry mismatch');t=time.perf_counter_ns();y=r(crop,key[1]);ms=(time.perf_counter_ns()-t)/1e6
  results.append({**x,'value':y['value'],'score':y['score'],'reason':y['reason'],'elapsed_ms':ms,'tight_roi_relative_xyxy':y['tight_roi_relative_xyxy'],'tight_roi_rgb_sha256':y['tight_roi_rgb_sha256'],'candidate_only':True})
 write(out,dict(schema='private-locked-test-predictions/1',manifest_sha256=sha(inputs),model=r.meta,model_load_ms=load_ms,records=results))
def score(base,workspace,inputs,preds,out):
 acq,tr,summary,idx=setup(base,workspace);ref=keyed(read(acq/'test-labels.json'));refs2=keyed(read(tr/'PRIVATE-independent-test-labels.json'));inp=keyed(read(inputs)['rows'])
 for k,r in ref.items():
  require(r['manual_ground_truth']==refs2[k]['independent_manual_ground_truth'] and r['manual_visibility']==refs2[k]['visibility']=='visible','rater mismatch')
  require(all(r[x]==inp[k][x] for x in ('source_sha256','field','roi_xyxy','local_name','roi_sha256_pixels_rgb')),'input/reference mismatch')
 models=[]
 for pred in preds:
  d=read(pred);require(d['manifest_sha256']==sha(inputs),'prediction manifest mismatch');xx=keyed(d['records'])
  field_counts=collections.defaultdict(collections.Counter);score_by_date=collections.defaultdict(collections.Counter);elapsed=[]
  prior_name='fine_tuned_same_score' if d['model']['reader']=='private-real-still' else 'frozen_prior'
  original=tr/'private-real-still-models'/(prior_name+'-PRIVATE-predictions-label-free.json')
  aentry=next(e for e in summary['label_free_prediction_exports'] if e['path']==original.name);require(sha(original)==aentry['sha256'],'original locked prediction hash mismatch')
  old=keyed(read(original));parity=0
  for k,r in xx.items():
   require(set(r)==set(inp[k])|{'value','score','reason','elapsed_ms','tight_roi_relative_xyxy','tight_roi_rgb_sha256','candidate_only'},'non-candidate schema')
   require(all(r[x]==inp[k][x] for x in inp[k]),'source/key evidence mismatch')
   require(r['candidate_only'] and r['value']==old[k]['value'] and abs(r['score']-old[k]['score'])<1e-5,'independent inference disagrees with frozen recorded values/scores')
   parity+=1;field_value(k[1],r['value']);score_value(r['score'])
   result='abstained_visible' if r['value'] is None else 'correct' if r['value']==ref[k]['manual_ground_truth'] else 'wrong_visible'
   field_counts[k[1]][result]+=1;score_by_date[idx[k[0]]['source_date']][result]+=1;elapsed.append(r['elapsed_ms'])
  counts=sum(field_counts.values(),collections.Counter());require(sum(counts.values())==21,'counts')
  models.append(dict(reader=d['model']['reader'],prediction_sha256=sha(pred),recorded_value_and_score_parity=parity,by_field={f:dict(v) for f,v in field_counts.items()},by_date={f:dict(v) for f,v in score_by_date.items()},counts=dict(counts),visible=21,hidden=0,median_crop_ms=sorted(elapsed)[len(elapsed)//2],total_crop_ms=sum(elapsed),model_load_ms=d['model_load_ms']))
 write(out,dict(scope='Independent replay of existing locked real still test; 7 RF100 source train-split frames held out by filename date and source hashes. No hidden test cells. No game/creator independence or current patch or video claims.',replayed_models=models,exact_source_overlap_old24=0,date_group_split_overlap=0,family_metadata_split_overlap=0,source_split_counts=dict(collections.Counter(r['split'] for r in idx.values())),training_labels_read=False,normalized_metadata_hash_verified=True,rater_count_agreement=21,source_manifest_sha256=sha(acq/'manifest.json'),test_reference_sha256=sha(acq/'test-labels.json'),independent_test_reference_sha256=sha(tr/'PRIVATE-independent-test-labels.json'),recorded_crop_exclusion_count=summary['exact_cross_split_roi_exclusions'],exact_roi_exclusions_scope='recorded by training audit; not independently replayed over training pixels',raw_media_exported=False,derived_real_weights_publication_allowed=False))
if __name__=='__main__':
 ap=argparse.ArgumentParser();ap.add_argument('--base',type=Path,required=True);ap.add_argument('--workspace',type=Path,required=True);sub=ap.add_subparsers(dest='cmd',required=True)
 for k in ('prepare','predict','score'):
  a=sub.add_parser(k);a.add_argument('--out',type=Path,required=True)
  if k!='prepare':a.add_argument('--inputs',type=Path,required=True)
  if k=='predict':a.add_argument('--arm',choices=['prior','finetuned'],required=True)
  if k=='score':a.add_argument('--predictions',nargs='+',type=Path,required=True)
 a=ap.parse_args()
 if a.cmd=='prepare':prepare(a.base,a.workspace,a.out)
 elif a.cmd=='predict':predict(a.base,a.workspace,a.inputs,a.out,a.arm)
 else:score(a.base,a.workspace,a.inputs,a.predictions,a.out)
