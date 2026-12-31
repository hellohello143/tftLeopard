"""Deterministic generated sequence scheduling exercise; no gameplay timing accuracy."""
import collections,json,tempfile,time
from pathlib import Path
from PIL import Image,ImageDraw
import numpy as np
from timed_inference_scheduler import Policy
from test_timed_inference_scheduler import Fixture

def main():
 all_results={}
 with tempfile.TemporaryDirectory()as tmp:
  f=Fixture(tmp);im=Image.new('RGB',(1280,720),(50,65,80));d=ImageDraw.Draw(im);d.rectangle((60,100,660,500),outline=(90,120,140),width=2);d.rectangle((1100,600,1260,680),fill=(70,80,90));crit=(1100,600,1260,680)
  def add(x,t,**kw):return f.add(x,t,critical_roi=crit,**kw)
  for i in range(11):add(im,i*100,same_file='f0.png' if i else None)
  tiny=im.copy();tiny.putpixel((300,300),(51,65,80));add(tiny,1100)
  tiny2=im.copy();tiny2.putpixel((301,300),(51,65,80));add(tiny2,1200)
  crit_change=tiny2.copy();crit_change.putpixel((1110,610),(75,80,90));add(crit_change,1300)
  for i in (14,15,16):add(crit_change,i*100,same_file='f13.png')
  add(crit_change,1700,continuity='cut',same_file='f13.png');add(crit_change,1800,same_file='f13.png')
  add(crit_change,2200,same_file='f13.png');add(crit_change,2300,context=False,same_file='f13.png');add(crit_change,2400,same_file='f13.png')
  big=crit_change.copy();big.paste((200,120,80),(200,200,320,320));add(big,2500)
  for i in range(23,30):add(big,2500+(i-22)*100,same_file='f22.png')
  for mode,policy in [('default_exact_only',Policy()),('opt_in_similarity',Policy(allow_similarity_deferral=True))]:
   s=f.scheduler(policy);dec=collections.Counter();reasons=collections.Counter();ms=[]
   for row in f.rows:
    t=time.perf_counter_ns();r=s.step(row['frame_id']);ms.append((time.perf_counter_ns()-t)/1e6);dec[r['decision']]+=1;reasons[r['reason']]+=1
    assert r['canonical_identity'] is None and r['owner']is None and not r['assignment_verified']and not r['interpolated']
    if r['decision']=='run_inference':f.confirm(s,r)
   assert dec['run_inference']+dec['skip_exact_repeat']+dec['defer_similar_frame']==30
   all_results[mode]={'decisions':dict(dec),'reasons':dict(reasons),'scheduler_step_p50_ms':float(np.percentile(ms,50)),'scheduler_step_p95_ms':float(np.percentile(ms,95))}
 assert all_results['default_exact_only']['decisions'].get('defer_similar_frame',0)==0
 assert all_results['opt_in_similarity']['decisions'].get('defer_similar_frame',0)==2
 out={'fixture_frames':30,'fixture_dimensions':[1280,720],'real_source_frames':0,'actual_inference_model_runs':0,'results':all_results,'scope':'Original procedural fixture, explicit synthetic PTS/timestamps and reviewed context assertions. Confirmed stub artifacts prove scheduling controls, NOT executed vision inference. Exact duplicates, near similarity, critical ROI change, cut, gap, unknown context, and periodic refresh exercised. Warm scheduler step includes exact local raster file hashing, RGB decode and comparison; excludes fixture write and stub artifact confirmation. No gameplay accuracy, throughput, detection recall, actual compute savings or identity association implied.'}
 print(json.dumps(out,indent=2));Path('PUBLIC-TIMED-INFERENCE-SCHEDULER-FIXTURE-AGGREGATE.json').write_text(json.dumps(out,indent=2)+'\n')
if __name__=='__main__':main()
