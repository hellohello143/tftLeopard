"""Post-freeze descriptive audit. No historical truth used, no model or thresholds changed."""
import os
os.environ['OPENBLAS_NUM_THREADS']='1';os.environ['OMP_NUM_THREADS']='1'
from pathlib import Path
import numpy as np,hashlib,json,statistics
from scipy.ndimage import label
from PIL import Image
import glyph_model as gm
import train_glyphs as syn
ROOT=Path(__file__).resolve().parent
def measure(im):
 a=gm.luma(im);lo,hi=np.percentile(a,[20,98]);span=float(hi-lo)
 mask=(a-lo)/max(span,1)>.55;lab,n=label(mask)
 sizes=[]
 for i in range(1,n+1):
  yy,xx=np.where(lab==i)
  if len(yy)>1:sizes.append((len(yy),int(yy.max()-yy.min()+1),int(xx.max()-xx.min()+1)))
 biggest=max(sizes,default=(0,0,0))
 yy,xx=np.nonzero(mask)
 return {'width':im.width,'height':im.height,'contrast_p98_p20':span,'luminance_median':float(np.median(a)),'native_fg_fraction':float(mask.mean()),'largest_bright_component_height':biggest[1],'largest_bright_component_width':biggest[2],'bright_component_count':len(sizes),'bright_bbox_width':int(xx.max()-xx.min()+1) if len(xx) else 0,'bright_bbox_height':int(yy.max()-yy.min()+1) if len(yy) else 0}
def summary(rows):
 out={}
 for key in rows[0]:
  a=np.asarray([r[key] for r in rows],float);out[key]={'min':float(a.min()),'p25':float(np.percentile(a,25)),'median':float(np.median(a)),'p75':float(np.percentile(a,75)),'max':float(a.max())}
 return out
def main():
 src=json.loads((ROOT.parent/'root-benchmark/prediction-inputs.json').read_text());old={k:[] for k in gm.GRAMMAR};new={k:[] for k in gm.GRAMMAR};dims={}
 for r in src:
  p=ROOT.parent.parent/'tft-cloud-test/private'/r['local_name'];assert hashlib.sha256(p.read_bytes()).hexdigest()==r['source_sha256'];im=Image.open(p).convert('RGB');dims[r['source_sha256']]=im.size
  old[r['field']].append(measure(im.crop(tuple(r['roi_xyxy']))))
 for f,y,im in syn.sequence_set('test',320):
  if y is not None:new[f].append(measure(im))
 result={'scope':'post-freeze descriptive pixel statistics, source input manifest excludes truth; no historical visibility adjudication in statistics; synthetic intended token only; do not tune thresholds from this audit','source_count':len(dims),'source_dimensions':sorted({tuple(x) for x in dims.values()}),'historical_rows':sum(map(len,old.values())),'synthetic_visible_rows':sum(map(len,new.values())),'by_field':{k:{'historical_all':summary(old[k]),'synthetic_generated_token':summary(new[k])} for k in old}}
 (ROOT/'domain-gap-audit.json').write_text(json.dumps(result,indent=2,allow_nan=False))
 print('source dimensions',result['source_dimensions'])
 for k in gm.GRAMMAR:
  print(k,{x:(result['by_field'][k]['historical_all'][x]['median'],result['by_field'][k]['synthetic_generated_token'][x]['median']) for x in ['width','height','contrast_p98_p20','largest_bright_component_height','bright_component_count','bright_bbox_width']})
if __name__=='__main__':main()
