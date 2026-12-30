"""Independent PP-OCRv6 medium local candidate diagnostic. No training, no remote inference."""
import argparse,json,pathlib,re,sys,time,hashlib
from PIL import Image
import numpy as np
from probe import Reader,ort,sha,roi_hash,metrics,synthetics,candidate,accept
HERE=pathlib.Path(__file__).resolve().parent
MODEL=HERE/'PP-OCRv6_rec_medium.onnx'
EXPECTED='eef444829dbbe18d7fea59a3f6eb75647518d2b3a9568d27c92e42940204894b'
class Medium(Reader):
 def __init__(self):
  assert sha(MODEL)==EXPECTED
  opt=ort.SessionOptions();opt.intra_op_num_threads=1;opt.inter_op_num_threads=1
  self.s=ort.InferenceSession(str(MODEL),sess_options=opt,providers=['CPUExecutionProvider'])
  self.vocab=['']+self.s.get_modelmeta().custom_metadata_map['character'].splitlines()+[' ']
def main():
 ap=argparse.ArgumentParser();ap.add_argument('--count',type=int,default=225);a=ap.parse_args()
 reader=Medium()
 cf=[pathlib.Path('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'),pathlib.Path('/usr/share/fonts/truetype/dejavu/DejaVuSansCondensed-Bold.ttf'),pathlib.Path('/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf')]
 tf=[pathlib.Path('/usr/share/fonts/truetype/noto/NotoSans-Regular.ttf'),pathlib.Path('/usr/share/fonts/truetype/noto/NotoSans-Bold.ttf'),pathlib.Path('/usr/share/fonts/truetype/noto/NotoSerif-Regular.ttf')]
 cal=synthetics(reader,826230,cf,a.count);print('cal complete',len(cal),flush=True)
 test=synthetics(reader,826231,tf,a.count);print('test complete',len(test),flush=True)
 grid=[(t,metrics(cal,t,2)['overall']) for t in [.50,.65,.75,.80,.85,.90,.95,.98,.99]]
 eligible=[(t,mm) for t,mm in grid if mm['precision'] is not None and mm['precision']>=.98 and mm['hidden_false_accept']==0 and mm['correct']>=15]
 if eligible:t,_=max(eligible,key=lambda x:(x[1]['correct'],-x[0]));gate='synthetic_calibration_only'
 else:t=.85;gate='no_calibration_candidate_passed_exploratory_fixed_gate_only'
 base=HERE.parent/'root-benchmark';ins=json.loads((base/'prediction-inputs.json').read_text());private=HERE.parent.parent/'tft-cloud-test/private';rows=[]
 for inp in ins:
  p=private/inp['local_name'];assert sha(p)==inp['source_sha256'];crop=Image.open(p).convert('RGB').crop(inp['roi_xyxy']);start=time.perf_counter();attempts=candidate(reader,crop,inp['field']);v,score,reason=accept(attempts,t,2)
  rows.append({**inp,'roi_rgb_sha256':roi_hash(crop),'candidate':v,'normalized_candidate':v,'score':score,'reason':reason,'attempts':attempts,'elapsed_seconds':time.perf_counter()-start})
 (HERE/'medium-historical-predictions.json').write_text(json.dumps(rows,indent=2))
 gold={(r['source_sha256'],r['field']):r['manual_ground_truth'] for r in json.loads((base/'frozen-ground-truth.json').read_text())}
 scored=[{**r,'gold':gold[r['source_sha256'],r['field']]} for r in rows]
 summary={'model_sha256':EXPECTED,'onnxruntime':ort.__version__,'cal_seed':826230,'test_seed':826231,'synthetic_count_each':a.count,'threshold':t,'vote_count':2,'gate_status':gate,'calibration_grid':grid,'calibration':metrics(cal,t,2),'independent_generated_test':metrics(test,t,2),'historical_development':metrics(scored,t,2),'historical_fixed_gates':{str(i):metrics(scored,i,2)['overall'] for i in [.65,.85,.95]},'median_ms_per_crop':float(np.median([1000*r['elapsed_seconds'] for r in rows]))}
 (HERE/'medium-metrics.json').write_text(json.dumps(summary,indent=2)+'\n')
 print('MEDIUM FINAL',json.dumps(summary,indent=2),flush=True)
if __name__=='__main__':main()
