"""Private visual source scoring with frozen router; external outputs aggregate only."""
import os
for k in ('OMP_NUM_THREADS','OPENBLAS_NUM_THREADS','MKL_NUM_THREADS'):os.environ[k]='1'
import json,collections,time
from PIL import Image,ImageDraw
import joblib
from evaluate import *

def get_model():
    m=json.loads((PRIV/'freeze.json').read_text());assert sha(PRIV/'router-weights.joblib')==m['weights_sha256'];m2=joblib.load(PRIV/'router-weights.joblib');return m,m2['real'],m2['synthetic']
def external_predict():
    m,real,synth=get_model();x=json.loads((W/'tft-vnext-train/root-benchmark/prediction-inputs.json').read_text());src={r['local_name']:r['source_sha256'] for r in x};ex=[]
    for name,d in sorted(src.items()):
        p=W/'tft-cloud-test/private'/name;assert sha(p)==d;v=route(real,synth,Image.open(p));ex.append(dict(source=name,source_sha256=d,**v))
    dump(PRIV/'external-label-free.json',ex);print('External frozen',sha(PRIV/'external-label-free.json'),flush=True)
    # Contact sheet created only once prediction ledger has been saved.
    im=Image.new('RGB',(4*250,3*272),(20,20,20));draw=ImageDraw.Draw(im)
    for j,n in enumerate(sorted(src)):
        x=j%4*250;y=j//4*272;im.paste(Image.open(W/'tft-cloud-test/private'/n).convert('RGB').resize((250,250)),(x,y));draw.text((x+7,y+251),n,fill='white')
    im.save(PRIV/'external-contact.jpg',quality=92)
    p=W/'tft-vnext-train/visual-acquisition';cop=[]
    for row in json.loads((p/'copilot-example-manifest.json').read_text()):
        f=p/'private'/row['local_name'];assert sha(f)==row['sha256'];r=route(real,synth,Image.open(f));cop.append(dict(source=row['local_name'],source_sha256=row['sha256'],**r))
    dump(PRIV/'copilot-label-free.json',cop);print('Copilot frozen',sha(PRIV/'copilot-label-free.json'),flush=True)
if __name__=='__main__':external_predict()
