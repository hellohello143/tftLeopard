"""Frozen-model challenge for 0 versus 10 and partial leading/trailing digits."""
import os
os.environ['OPENBLAS_NUM_THREADS']='1';os.environ['OMP_NUM_THREADS']='1'
from pathlib import Path
import json,hashlib
import numpy as np
try:import synthetic as syn
except ImportError:import train_glyphs as syn
if Path('retrieval.py').exists():import retrieval as model
else:import glyph_model as model
root=Path(__file__).resolve().parent
rng=np.random.default_rng(770102)
values=[0,1,10,100,101,110,None]
h=hashlib.sha256();rows=[]
for t in values:
 for k in range(80):
  text=str(t) if t is not None else str(rng.choice(['','O','IO','lO','I0','O0','?']))
  im=syn.render(rng,text,syn.SPLITS['test'][1])
  h.update(json.dumps([t,im.size],separators=(',',':')).encode());h.update(im.tobytes())
  p=model.predict_crop(im,'economy.gold')
  rows.append({'truth_generated':t,'value':p['value'],'score':p['score'],'reason':p['reason']})
table={}
for t in values:
 rr=[x for x in rows if x['truth_generated']==t];a=[x for x in rr if x['value'] is not None];correct=sum(t is not None and x['value']==t for x in a)
 wrong=[x['value'] for x in a if t is None or x['value']!=t]
 table[str(t)]={'rows':len(rr),'accepted':len(a),'correct':correct,'wrong_values':{str(v):wrong.count(v) for v in sorted(set(wrong))}}
out={'scope':'post-freeze generic synthetic 0/10/100/partial digit challenge; no model retuning; not actual TFT pixels','ordered_image_label_sha256':h.hexdigest(),'summary':table,'records':rows}
(root/'zero-length-challenge.json').write_text(json.dumps(out,indent=2,allow_nan=False));print(json.dumps({k:v for k,v in out.items() if k!='records'},indent=2))
