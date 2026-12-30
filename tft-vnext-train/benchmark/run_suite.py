"""Reproducible local orchestration. Only existing sources/models; no network or training."""
import argparse,subprocess,os,sys
from pathlib import Path
from datetime import datetime,timezone
from common import *
from score import consensus
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
def main():
 ap=argparse.ArgumentParser();ap.add_argument('--refresh-predictions',action='store_true');ap.add_argument('--refresh-fast',action='store_true');ap.add_argument('--extra-prediction',type=Path,action='append',default=[]);a=ap.parse_args()
 started=datetime.now(timezone.utc).isoformat()
 env=os.environ|dict(OMP_NUM_THREADS='1',OPENBLAS_NUM_THREADS='1',OMP_THREAD_LIMIT='1',PYTHONDONTWRITEBYTECODE='1')
 def call(module,*args):subprocess.run([sys.executable,str(HERE/module),*(str(x) for x in args)],check=True,env=env)
 refreshed=[]
 def pred(name,stem,module,artifacts,policy='blind_roi_only',slow=False):
  out=HERE/f'{stem}.json'
  current=artifact_hashes([module,*artifacts])
  stale=not out.exists() or read(out).get('artifacts')!=current or read(out).get('policy')!=policy
  if a.refresh_predictions or (a.refresh_fast and not slow) or stale:
   refreshed.append(stem)
   call('predict.py','--module',module,'--name',name,'--out',out,'--policy',policy,*[x for f in artifacts for x in ['--artifact',f]])
  return out
 orig=pred('rerun-original','rerun-original',HERE/'original_adapter.py',[ROOT/'tft-intelligence/workstreams/vision/vision.py'],slow=True)
 tuned=pred('rerun-dev-tuned','rerun-tuned',HERE/'tuned_adapter.py',[ROOT/'tft-cloud-test/ocr_ensemble.py',ROOT/'tft-vision-next/ocr-specialist/stage_diagnostic.py'],slow=True)
 s=HERE.parent/'sequence-ocr';g=HERE.parent/'glyph-model'
 seq_art=[s/'train_ocr.py',s/'stage-weights.npz',s/'numeric-weights.npz']
 seq=pred('synthetic-sequence-v1','sequence-v1',s/'predictor.py',seq_art)
 glyph=pred('synthetic-glyph-v1','glyph-v1',g/'glyph_model.py',[g/'weights.joblib'])
 agree=pred('synthetic-sequence-dev-reader-agreement','sequence-agreement-v1',s/'agreement_predictor.py',[s/'predictor.py',*seq_art],slow=True)
 outfiles=[HERE/'archived-original.json',orig,HERE/'archived-ensemble.json',HERE/'archived-tuned.json',tuned,glyph,seq,agree,*a.extra_prediction]
 g2=HERE.parent/'glyph-model-v2'
 if (g2/'weights.joblib').exists():
  outfiles.append(pred('synthetic-glyph-v2','glyph-v2',g2/'glyph_model.py',[g2/'weights.joblib']))
 gr=HERE.parent/'glyph-retrieval'
 if (gr/'weights.npz').exists():outfiles.append(pred('synthetic-whole-token-retrieval','retrieval-v1',gr/'retrieval.py',[gr/'weights.npz',gr/'glyph_model.py']))
 pp=HERE.parent/'pretrained-ocr';pp_art=[pp/'PP-OCRv6_rec_tiny.onnx',pp/'probe.py',pp/'model_registry.yaml']
 if (pp/'adapter.py').exists():
  for n,mod,name,art in [('090','adapter.py','pretrained-PP-OCRv6-tiny-synth-gate-090',pp_art),('085','adapter_fixed085.py','pretrained-PP-OCRv6-tiny-exploratory-085',[pp/'adapter.py',*pp_art])]:
   f=pred(name,'ppocr-'+n,pp/mod,art);outfiles.append(f)
   out=HERE/f'ppocr-{n}-dev-union.json';call('pair_union.py','--inputs',tuned,f,'--out',out,'--name','posthoc-dev-union-PP-'+n);outfiles.append(out)
   if n=='090':cascade_module=HERE/'cascade_adapter.py';cascade_art=[]
   else:cascade_module=HERE/'cascade_adapter085.py';cascade_art=[pp/'adapter_fixed085.py']
   ca_art=[HERE/'tuned_adapter.py',ROOT/'tft-cloud-test/ocr_ensemble.py',ROOT/'tft-vision-next/ocr-specialist/stage_diagnostic.py',pp/'adapter.py',pp/'probe.py',pp/'PP-OCRv6_rec_tiny.onnx',*cascade_art]
   outfiles.append(pred('posthoc-dev-cascade-PP-'+n,'cascade-'+n,cascade_module,ca_art,policy='exploratory_dev_anchored',slow=True))
 medium=None
 if (pp/'medium_adapter.py').exists():
  medium=pred('pretrained-PP-OCRv6-medium-synth-gate-050','ppocr-medium-050',pp/'medium_adapter.py',[pp/'medium_probe.py',pp/'probe.py',pp/'PP-OCRv6_rec_medium.onnx',pp/'model_registry.yaml'])
  outfiles.append(medium)
 if (s/'strict-calibration.json').exists():
  outfiles.append(pred('synthetic-sequence-strict','sequence-strict',s/'strict_predictor.py',[s/'predictor.py',s/'strict-calibration.json',*seq_art]))
 tiny=s/'tiny-variant'
 if (tiny/'stage-weights.npz').exists() and (tiny/'numeric-weights.npz').exists():
  tiny_art=[s/'predictor.py',s/'train_ocr.py',s/'tiny_variant.py',tiny/'stage-weights.npz',tiny/'numeric-weights.npz']
  tiny_pred=pred('synthetic-sequence-tiny','sequence-tiny',s/'tiny_predictor.py',tiny_art);outfiles.append(tiny_pred)
  gold=s/'gold-variant'
  if (gold/'numeric-weights.npz').exists():
   gt_art=[s/'predictor.py',s/'tiny_predictor.py',s/'train_ocr.py',s/'tiny_variant.py',s/'gold_specialist.py',tiny/'stage-weights.npz',tiny/'numeric-weights.npz',gold/'numeric-weights.npz']
   outfiles.append(pred('synthetic-sequence-gold-hybrid','sequence-gold',s/'gold_predictor.py',gt_art))
   outfiles.append(pred('synthetic-sequence-gold-agreement','sequence-gold-agreement',s/'gold_agreement_predictor.py',[s/'gold_predictor.py',*gt_art]))
  cc=HERE/'broad-tiny-consensus.json';consensus(HERE/'manifest.json',[seq,tiny_pred],cc,'broad-tiny-model-consensus');outfiles.append(cc)
  if (s/'strict-tiny-calibration.json').exists():
   outfiles.append(pred('synthetic-sequence-tiny-strict','sequence-tiny-strict',s/'strict_tiny_predictor.py',[s/'strict-tiny-calibration.json',*tiny_art]))
   if medium:
    call('selective_medium.py');outfiles.append(HERE/'selective-medium.json')
  if (HERE/'ppocr-090.json').exists() and (HERE/'ppocr-085.json').exists():
   if medium:
    call('medium_fusions.py')
    mf=sorted((HERE/'medium-routing').glob('*.json'));outfiles.extend(mf)
    call('score.py','--prediction',medium,*[x for f in mf for x in ['--prediction',f]],'--out',HERE/'medium-report.json','--markdown',HERE/'medium-report.md')
   call('matrix.py')
   matrix=[p for p in (HERE/'routing-matrix').glob('*.json') if p.name!='conflicts.json']
   outfiles.extend(sorted(matrix))
   call('score.py','--prediction',tiny_pred,*[x for f in matrix for x in ['--prediction',f]],'--out',HERE/'matrix-report.json','--markdown',HERE/'matrix-report.md')
 for mode in ['anchor_veto','lenient_union']:
  out=HERE/f'{mode}.json';call('route.py','--anchor',tuned,'--learned',seq,glyph,'--mode',mode,'--out',out);outfiles.append(out)
 call('score.py',*[x for f in outfiles for x in ['--prediction',f]],'--consensus',glyph,seq,'--alternate',f"{HERE/'archived-ensemble.json'}={HERE/'ensemble-manifest.json'}",'--alternate',f"{HERE/'archived-tuned.json'}={HERE/'tuned-manifest.json'}")
 call('synthetic_summary.py')
 call('test_harness.py')
 call('integration_smoke.py')
 versions={}
 for cmd,name in [(['ffmpeg','-version'],'ffmpeg'),(['tesseract','--version'],'tesseract')]:
  v=subprocess.run(cmd,capture_output=True,text=True,check=True);versions[name]=v.stdout.splitlines()[0]
 dump(HERE/'suite-run.json',dict(schema='benchmark-suite/1',started_utc=started,completed_utc=datetime.now(timezone.utc).isoformat(),refresh_predictions=a.refresh_predictions,refresh_fast=a.refresh_fast,refreshed=refreshed,python=sys.version.split()[0],environment={k:env[k] for k in ['OMP_NUM_THREADS','OMP_THREAD_LIMIT','OPENBLAS_NUM_THREADS']},software=versions,report_sha256=digest(HERE/'report.json'),integration_sha256=digest(HERE/'integration-smoke.json'),tests_passed=True))
 files=sorted(p for p in HERE.rglob('*') if p.is_file() and p.name!='SHA256SUMS.txt' and '__pycache__' not in p.parts)
 (HERE/'SHA256SUMS.txt').write_text(''.join(f'{digest(p)}  {p.relative_to(HERE)}\n' for p in files))
if __name__=='__main__':main()
