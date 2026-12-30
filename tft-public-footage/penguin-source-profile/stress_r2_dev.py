"""Source-local validation, generated perturbations on the five development inputs only."""
import io,json,hashlib
from collections import Counter
from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw,ImageEnhance,ImageFilter
import predict as base
from predict_r2 import predict
P=base.P; D=base.W/'tft-vnext-train/modern-global-acquisition'
def jpeg(im):
    b=io.BytesIO();im.save(b,'JPEG',quality=55);b.seek(0)
    with Image.open(b) as j:return j.convert('RGB')
def occlude(im,b):
    im=im.copy();x,y,X,Y=b
    ImageDraw.Draw(im).rectangle([max(0,x-4),max(0,y-3),min(im.width-1,X+19),min(im.height-1,Y+3)],fill=(21,21,21))
    return im
def main():
    refs=json.loads((D/'PRIVATE-penguin-dev-source-only.json').read_text())
    assert len(refs)==5 and all(x['role']=='development' for x in refs)
    src={}
    for r in refs:
        p=D/r['local_path'];assert hashlib.sha256(p.read_bytes()).hexdigest()==r['source_sha256']
        src[r['source_sha256']]=Image.open(p).convert('RGB')
    labels={(r['source_sha256'],r['field']):r for r in json.loads((D/'PRIVATE-penguin-ocr-independent-freeze.json').read_text())['rows'] if r['source_sha256'] in src}
    prof,_=base.load();out={}
    for mode,fn in [('unaltered',lambda im:im),('jpeg_q55',jpeg),('brightness_80pct',lambda im:ImageEnhance.Brightness(im).enhance(.8)),('mild_blur_0p5px',lambda im:im.filter(ImageFilter.GaussianBlur(.5)))]:
        ctr=Counter()
        for key,im in src.items():
            fields=predict(fn(im))['fields']
            for f in base.FIELDS:
                truth=labels[key,f]
                assert truth['visibility']=='readable'
                v=fields[f]['value'];ctr['correct' if v is not None and str(v)==str(truth['reference_value']) else 'abstain' if v is None else 'wrong']+=1
        out[mode]=dict(ctr)
    ctr=Counter()
    for key,im in src.items():
        for f,b in prof['fixed_boxes'].items():
            value=predict(occlude(im,b))['fields'][f]['value']
            ctr['withheld' if value is None else 'false_candidate']+=1
    out['field_erasure_generated_control']=dict(ctr)
    wrong_size=0
    for im in src.values():
        r=predict(im.resize((768,403)))
        assert r['status']=='unsupported_derivative_geometry' and all(r['fields'][f]['value'] is None for f in base.FIELDS)
        wrong_size+=1
    out['unsupported_size_frames_withheld']=wrong_size
    print(json.dumps(dict(scope='Five source-bound development stills, separate generated image variants share underlying frames. Correlated diagnostics only; not real hidden examples or independent accuracy.',model_sha256=hashlib.sha256((P/'predict_r2.py').read_bytes()).hexdigest(),results=out),indent=2))
if __name__=='__main__':main()
