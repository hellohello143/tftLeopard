"""Offline candidate inference on reviewed single frames, not live gameplay or a facts exporter.
Use demo on generated data. Local real images require an existing exact analyze_local grant.
Private heldout benchmarking uses separate research-specific script.
"""
import argparse,io,time,sys,os,sqlite3,platform
from pathlib import Path
from PIL import Image,ImageDraw
from contracts import *
for k in ('OMP_NUM_THREADS','OPENBLAS_NUM_THREADS','MKL_NUM_THREADS'):os.environ.setdefault(k,'1')
from readers import RealReader,PretrainedReader,EntityReader,import_from
def auth(workspace,registry,grant,source_sha):
 require(Path(registry).is_file(),'missing reviewed rights registry')
 ingest=import_from(Path(workspace)/'tft-intelligence/workstreams/acquisition','ingest')
 with sqlite3.connect(Path(registry).resolve().as_uri()+'?mode=ro',uri=True) as c:
  hits=[g for g in ingest.allowed(c,'analyze_local',False) if g['grant_id']==grant and g['asset_id']=='sha256:'+source_sha and g['dataset_class']=='real']
 require(len(hits)==1,'no active matching real local analysis grant')
def setup_ocr(workspace,kind,private_manifest):
 if kind=='private-real':
  require(private_manifest is not None,'explicit authorized private model manifest required')
  return RealReader(workspace,private_manifest)
 if kind in ('pp-tiny','pp-medium'):return PretrainedReader(workspace,kind)
 raise ValueError('unknown OCR reader')
def frame_candidates(img,profile,source_sha,ocr,entity,*,source_class,profile_sha,grant=None):
 require(set(profile)=={'layout','source_sha256','fields'} and profile['source_sha256']==source_sha,'profile source binding')
 require(source_class in ('generated_fixture','authorized_completed_local') and (source_class!='authorized_completed_local' or bool(grant)),'local source class/grant missing')
 require(profile['layout']==LAYOUT and img.size==(640,640),'unsupported/unreviewed geometry')
 require(validhash(source_sha) and validhash(profile_sha),'source/profile hash missing')
 fields=profile['fields'];require(isinstance(fields,list) and 1<=len(fields)<=3 and len({r['field'] for r in fields})==len(fields),'field count/duplicate')
 # Check every source-bound ROI before running any model.
 for q in fields:
  check_input(q,img.size,True)
  require(rgbhash(img.crop(q['roi_xyxy']))==q['roi_rgb_sha256'],'reviewed crop hash mismatch')
 rows=[]
 for q in fields:
  check_input(q,img.size,True);crop=img.crop(q['roi_xyxy'])
  require(rgbhash(crop)==q['roi_rgb_sha256'],'reviewed crop hash mismatch')
  r={**q,'source_sha256':source_sha,'source_class':source_class,'profile_sha256':profile_sha,'source_pts':None,'model':ocr.meta,'candidate_only':True,'confirmed_gameplay':False,'retrospective_only':True,'training_or_publication_authorized':False,'probability':None}
  if q['visibility']!='visible_region_reviewed':a=dict(value=None,score=None,reason='reviewed_occluded_or_unknown_visibility');elapsed=0
  elif not compatible(q['field'],crop):a=dict(value=None,score=None,reason='unsupported_reviewed_geometry');elapsed=0
  else:
   t=time.perf_counter_ns();a=ocr(crop,q['field']);elapsed=(time.perf_counter_ns()-t)/1e6
  field_value(q['field'],a['value']);score_value(a['score'])
  require(a['value'] is None or a['score'] is not None,'candidate without raw score')
  # Emit only typed value and explicit evidence; do not retain arbitrary raw text.
  reason=a.get('reason') or ('candidate_only' if a['value'] is not None else 'reader_abstained')
  if not isinstance(reason,str) or not re.fullmatch(r'[a-zA-Z0-9_]{1,100}',reason):reason='reader_result_unclassified'
  r.update(value=a['value'],raw_score=a['score'],score_type='uncalibrated model score, not a real probability',reason=reason,elapsed_ms=elapsed)
  rows.append(r)
 entities=None
 if entity:
  t=time.perf_counter_ns();e=entity(img);elapsed=(time.perf_counter_ns()-t)/1e6
  entities=dict(model=entity.meta,source_sha256=source_sha,profile_sha256=profile_sha,candidate_only=True,confirmed_gameplay=False,retrospective_only=True,candidate_list_complete=False,source_pixel_coordinates='zero-based half-open xyxy',candidates=e,elapsed_ms=elapsed)
 return dict(schema='tft.experimental_frame_candidates/1',source_sha256=source_sha,source_class=source_class,profile_sha256=profile_sha,grant_id=grant,source_dimensions=list(img.size),ocr=rows,entities=entities,no_gameplay_facts_promoted=True)
def make_demo():
 im=Image.new('RGB',(640,640),(15,24,33));d=ImageDraw.Draw(im)
 specs=[(FIELDS[0],[270,5,295,24],'3-2',(274,6)),(FIELDS[1],[90,518,125,537],'7',(105,524)),(FIELDS[2],[290,518,311,537],'13',(290,524))]
 for field,b,text,xy in specs:d.text(xy,text,fill=(255,238,130))
 for x in (180,300,400):
  d.rectangle([x,250,x+32,254],fill=(80,195,120));d.rectangle([x+8,258,x+26,295],fill=(76,90,100))
 buf=io.BytesIO();im.save(buf,format='PNG');data=buf.getvalue();digest=hashlib.sha256(data).hexdigest()
 profile=dict(layout=LAYOUT,source_sha256=digest,fields=[dict(field=f,roi_xyxy=b,roi_rgb_sha256=rgbhash(im.crop(b)),visibility='visible_region_reviewed' if i!=1 else 'unknown') for i,(f,b,_,_) in enumerate(specs)])
 return im,profile,digest
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--workspace',required=True,type=Path);p.add_argument('--ocr',required=True,choices=['private-real','pp-tiny','pp-medium']);p.add_argument('--private-model-manifest',type=Path);p.add_argument('--entity-weights-sha256');p.add_argument('--out',type=Path,required=True)
 sub=p.add_subparsers(dest='mode',required=True);sub.add_parser('demo')
 l=sub.add_parser('local');l.add_argument('--source',required=True,type=Path);l.add_argument('--profile',required=True,type=Path);l.add_argument('--registry',required=True,type=Path);l.add_argument('--grant-id',required=True)
 a=p.parse_args();t=time.perf_counter_ns()
 if a.mode=='local':
  require(a.source.stat().st_size<=20_000_000 and a.profile.stat().st_size<=100000,'source/profile cap')
  data=a.source.read_bytes();source_sha=hashlib.sha256(data).hexdigest();auth(a.workspace,a.registry,a.grant_id,source_sha)
  pf=a.profile.read_bytes();profile_sha=hashlib.sha256(pf).hexdigest();profile=json.loads(pf)
  require(set(profile)=={'layout','source_sha256','fields'} and profile['source_sha256']==source_sha,'invalid source-bound reviewed profile')
  img=open_image(data);grant=a.grant_id;source_class='authorized_completed_local'
 else:
  img,profile,source_sha=make_demo();profile_sha=hashlib.sha256(json.dumps(profile,sort_keys=True).encode()).hexdigest();grant=None;source_class='generated_fixture'
 t2=time.perf_counter_ns();o=setup_ocr(a.workspace,a.ocr,a.private_model_manifest);entity=EntityReader(a.workspace,a.entity_weights_sha256) if a.entity_weights_sha256 else None;t3=time.perf_counter_ns()
 result=frame_candidates(img,profile,source_sha,o,entity,source_class=source_class,profile_sha=profile_sha,grant=grant)
 if a.mode=='local':
  auth(a.workspace,a.registry,grant,source_sha);require(sha(a.source)==source_sha and sha(a.profile)==profile_sha,'source/profile changed during inference')
 result['run_manifest']=dict(python=platform.python_version(),source_prepare_ms=(t2-t)/1e6,model_load_ms=(t3-t2)/1e6,total_wall_ms=(time.perf_counter_ns()-t)/1e6,code_sha256={p.name:sha(p) for p in [Path(__file__),Path(__file__).with_name('readers.py'),Path(__file__).with_name('contracts.py')]},source_digest_kind='file_sha256' if a.mode=='local' else 'generated_PNG_SHA256',raw_pixels_exported=False,source_publication_authorized=False)
 write(a.out,result)
if __name__=='__main__':main()
