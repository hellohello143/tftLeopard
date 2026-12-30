"""Private sample-recognition diagnostic; native approved glyph boxes, no model training."""
import argparse,collections,hashlib,json,pathlib
from PIL import Image
from resolution_predictor import predict_native_crop
from train_resolution import prior,o
FIELDS={'phase.round_raw':'stage','lobby.level':'level','economy.gold':'gold'}
def previous_native(crop,field,aspect):
    kind=FIELDS[field];_,p,t,th=prior(kind);x,_=o.to_features(crop,aspect)
    a,s=o.decode(o.forward(x[None,:],p)[0],'stage' if kind=='stage' else 'numeric',t)
    v=a[0] if a[0] is not None and float(s[0])>=th else None
    if field!='phase.round_raw' and v is not None:v=int(v)
    if field=='lobby.level' and v is not None and not 1<=v<=10:v=None
    return {'value':v,'score':float(s[0]),'raw_sequence':a[0],'threshold':th,'score_type':'synthetic prior raw slot score; not actual calibration'}
def main(inputs,truth,images,output):
    rows=json.load(open(inputs));pred=collections.defaultdict(list);images=pathlib.Path(images);out=pathlib.Path(output)
    for r in rows:
        assert 'manual_ground_truth' not in r and 'manual_visibility' not in r
        p=images/r['local_name'];assert hashlib.sha256(p.read_bytes()).hexdigest()==r['source_sha256']
        with Image.open(p) as im:crop=im.convert('RGB').crop(r['roi_xyxy_native'])
        assert hashlib.sha256(crop.tobytes()).hexdigest()==r['roi_sha256_pixels_rgb']
        for arm,fun in [('prior_synthetic_native',previous_native),('resolution_default_native',predict_native_crop),('resolution_strict_native',lambda c,f,a:predict_native_crop(c,f,a,True))]:
            q=fun(crop,r['field'],r['pixel_aspect_restore']);pred[arm].append({**r,**q})
    # Truth joined after inference; never passed into extractor.
    gt={(x['source_sha256'],x['field']):x['manual_ground_truth'] for x in json.load(open(truth))}
    results={}
    for arm,P in pred.items():
        c=collections.Counter();errors=[]
        for r in P:
            g=gt[(r['source_sha256'],r['field'])];v=r['value']
            z='hidden_false_accept' if g is None and v is not None else 'hidden_abstained' if g is None else 'visible_abstained' if v is None else 'correct' if v==g else 'wrong_visible'
            c[z]+=1
            if z in ('hidden_false_accept','wrong_visible'):errors.append({'field':r['field'],'local_name':r['local_name'],'truth':g,'candidate':v,'score':r['score']})
        (out/(arm+'-PRIVATE-predictions.json')).write_text(json.dumps(P,indent=2)+'\n')
        results[arm]={'counts':dict(c),'errors_private':errors}
    (out/'PRIVATE-native-diagnostic-report.json').write_text(json.dumps({'scope':'three 1920x1080 source-example stills, unknown patch/match, private permitted recognition only; 5 visible/4 hidden predictions, manually isolated native glyph fields, no automatic location/visibility test, no fitting or release','results':results},indent=2)+'\n')
    print({k:v['counts'] for k,v in results.items()},flush=True)
if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('--inputs',required=True);ap.add_argument('--truth',required=True);ap.add_argument('--images',required=True);ap.add_argument('--output',required=True);a=ap.parse_args();main(a.inputs,a.truth,a.images,a.output)
