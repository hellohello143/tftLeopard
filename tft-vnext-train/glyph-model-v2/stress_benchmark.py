"""Independent synthetic stress test after model freeze; expected generated tokens, not human visual legibility."""
import os
os.environ['OPENBLAS_NUM_THREADS']='1';os.environ['OMP_NUM_THREADS']='1';os.environ['MKL_NUM_THREADS']='1'
import io,json,hashlib,sys,time
from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw,ImageEnhance
try:import synthetic as syn
except ImportError:import train_glyphs as syn
if Path('retrieval.py').exists():import retrieval as model
else:import glyph_model as model
root=Path(__file__).resolve().parent

def challenge():
 rng=np.random.default_rng(681222);paths=syn.SPLITS['test'][1]
 for mode in ['downsample_restore','double_jpeg','low_contrast','adjacent_clutter']:
  for f in model.GRAMMAR:
   for i in range(72):
    if i%4==0:text=str(rng.choice(["","O","IO","X","S","B","?","=","II","$"]));truth=None
    elif f=='phase.round_raw':text=f'{rng.integers(1,10)}-{rng.integers(1,10)}';truth=text
    elif f=='lobby.level':text=str(rng.integers(1,11));truth=int(text)
    else:
     l=int(rng.integers(1,4));text=str(rng.integers(0 if l==1 else 10**(l-1),10**l));truth=int(text)
    im=syn.render(rng,text,paths)
    if mode=='downsample_restore':
     w,h=im.size;factor=float(rng.uniform(.45,.70));im=im.resize((max(2,round(w*factor)),max(2,round(h*factor))),Image.Resampling.BILINEAR).resize((w,h),Image.Resampling.BICUBIC)
    elif mode=='double_jpeg':
     for _ in range(2):
      b=io.BytesIO();im.save(b,format='JPEG',quality=int(rng.integers(12,28)),subsampling=2);im=Image.open(io.BytesIO(b.getvalue())).convert('RGB')
    elif mode=='low_contrast':
     a=np.asarray(im,np.float32);bg=np.median(a,axis=(0,1));factor=float(rng.uniform(.24,.48));im=Image.fromarray(np.uint8(np.clip(bg+(a-bg)*factor,0,255)))
    else:
     # Add unrelated generic border mark/line outside the target, never fabricate TFT UI.
     w,h=im.size;extra=int(rng.integers(4,9));bg=tuple(np.uint8(np.median(np.asarray(im),axis=(0,1))))
     new=Image.new('RGB',(w+extra,h),bg);new.paste(im,(extra,0));d=ImageDraw.Draw(new)
     tint=tuple(int(x) for x in np.clip(np.asarray(bg,dtype=int)+rng.integers(25,95),0,255))
     d.line((1,3,max(1,extra-2),max(3,h-4)),fill=tint,width=1)
     if rng.random()<.5:d.line((0,h-2,w+extra-1,h-2),fill=tint,width=1)
     im=new
    yield mode,f,truth,im

def main():
 out=[];hash_=hashlib.sha256();st=time.monotonic()
 for mode,f,t,im in challenge():
  hash_.update(json.dumps([mode,f,t,im.size],separators=(',',':')).encode());hash_.update(im.tobytes())
  p=model.predict_crop(im,f)
  out.append({'mode':mode,'field':f,'truth_generated':t,'value':p['value'],'score':p['score'],'reason':p['reason']})
 table={}
 for mode in sorted({x['mode'] for x in out}):
  table[mode]={}
  for f in model.GRAMMAR:
   rr=[x for x in out if x['mode']==mode and x['field']==f]
   vis=[x for x in rr if x['truth_generated'] is not None];h=[x for x in rr if x['truth_generated'] is None];a=[x for x in rr if x['value'] is not None]
   correct=sum(x['value']==x['truth_generated'] and x['truth_generated'] is not None for x in a);false=sum(x['truth_generated'] is None for x in a)
   table[mode][f]={'generated_token':len(vis),'generated_unknown':len(h),'accepted':len(a),'correct':correct,'wrong':len(a)-correct-false,'false_unknown':false,'accepted_precision':correct/len(a) if a else None}
 j={'scope':'synthetic out-of-distribution stress test after model freeze; intended generated token not adjudicated legibility; no threshold adjustments','ordered_stress_image_label_sha256':hash_.hexdigest(),'rows':len(out),'summary':table,'elapsed_sec':time.monotonic()-st,'records':out}
 (root/'stress-results.json').write_text(json.dumps(j,indent=2,allow_nan=False));print(json.dumps({k:v for k,v in j.items() if k!='records'},indent=2))
if __name__=='__main__':main()
