"""Generated-only fixed crop ablation; calibration separate from font-held-out evaluation."""
import collections,json,sys,os,time,math,hashlib
from pathlib import Path
from PIL import Image
import numpy as np
from generator import dataset,prep,parse,FIELDS,VOCAB
from model import setup,restore,torch,ROOT
P=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT/'tft-public-footage/native-direct'));sys.path.insert(0,str(ROOT/'tft-vnext-train/pretrained-ocr'));sys.path.insert(0,str(ROOT/'tft-public-footage/native-direct/level-ctc-marginal-audit'))
from probe import Reader
from compact_pp_worker import CompactPPReader
from marginal import collapse,normalize,ln,logp_exact
GRID=(0.,.05,.10,.20,.40,.60,.80,.90,.95,.98)
def head_raw(m,im):
    with torch.inference_mode():
        x=torch.from_numpy(prep(im))[None];p=m(x)[0].softmax(-1).numpy()
    n=normalize(p);lp=ln(n);ids=collapse(n.argmax(-1));return ''.join(VOCAB[i] for i in ids),float(math.exp(logp_exact(lp,ids)))
def two_view(fn,im,field):
    outcomes=[fn(im.resize((im.width*2,im.height*2),r)) for r in (Image.Resampling.BILINEAR,Image.Resampling.BICUBIC)]
    vals=[parse(field,t) for t,_ in outcomes]
    v=vals[0] if vals[0] is not None and vals[0]==vals[1] else None
    return v,min(q for _,q in outcomes)
def classify(v,truth):
    if truth is None:return 'negative_withheld' if v is None else 'negative_false_accept'
    return 'readable_abstain' if v is None else 'readable_correct' if v==truth else 'readable_wrong'
def accept(r,thr):return r['h'] if thr is not None and r['h'] is not None and r['hscore']>=thr else None
def select(rows,f,fallback=False):
    rr=[r for r in rows if r['field']==f and (not fallback or r['generic'] is None)]
    emp=[];good=[]
    for t in GRID:
        c=collections.Counter(classify(accept(r,t),r['truth']) for r in rr)
        yes=[r for r in rr if accept(r,t) is not None];n=len(yes);ok=n>=30 and c['negative_false_accept']==0 and c['readable_correct']/n>=.98 and len({r['font'] for r in yes})>=2
        emp.append({'threshold':t,'accepted':n,'counts':dict(c),'font_groups_accepting':len({r['font'] for r in yes}),'eligible':bool(ok)})
        if ok:good.append((c['readable_correct'],t))
    return {'threshold':max(good)[1] if good else None,'calibration_only_grid':emp}
def pct(v):
    return {'n':len(v),'p50':round(float(np.median(v)),3),'p95_nearest_rank':round(float(sorted(v)[int(np.ceil(.95*len(v)))-1]),3)}
def get_rows(data,generic,m,timed=False):
    rows=[];times=collections.defaultdict(list);hfn=lambda im:head_raw(m,im)
    for i,(im,f,truth,_,font,style) in enumerate(data):
        out={}
        for label,fn in [('generic',generic.read),('head',hfn)] if i%2 else [('head',hfn),('generic',generic.read)]:
            t=time.perf_counter_ns();v,p=two_view(fn,im,f);ms=(time.perf_counter_ns()-t)/1e6;out[label]=(v,p)
            if timed:times[label].append(ms)
        gv,gs=out['generic'];hv,hs=out['head'];rows.append(dict(field=f,truth=truth,font=font,style=style,generic=gv if gv is not None and gs>=.90 else None,h=hv,hscore=hs))
    return rows,times
def main():
    setup();tr=json.loads((P/'train.json').read_text());w=P/'private'/'head.npz';assert hashlib.sha256(w.read_bytes()).hexdigest()==tr['weights_sha256']
    m=restore(w);generic=CompactPPReader(Reader());sample=dataset('calibration',1,333333)[0][0];two_view(generic.read,sample,FIELDS[0]);two_view(lambda z:head_raw(m,z),sample,FIELDS[0])
    ca,_=get_rows(dataset('calibration',600,373921),generic,m);th={f:select(ca,f) for f in FIELDS};fb={f:select(ca,f,True) for f in FIELDS}
    test,times=get_rows(dataset('test',900,482679),generic,m,True);s=collections.defaultdict(collections.Counter)
    for r in test:
        f=r['field'];g=r['generic'];h=accept(r,th[f]['threshold']);ag=h if g is not None and g==h else None;res=g if g is not None else accept(r,fb[f]['threshold'])
        for arm,v in [('generic_fixed',g),('head_calibrated',h),('agreement',ag),('generic_then_calibrated_increment',res)]:
            q=classify(v,r['truth']);s[f+'/'+arm][q]+=1;s['all/'+arm][q]+=1;s[r['style']+'/'+arm][q]+=1
            if g is None and v is not None and arm=='generic_then_calibrated_increment':s['increment_only'][q]+=1
    metrics={k:dict(v) for k,v in s.items()}
    out={'scope':'Purely generated independent font-family split, unconstrained short CTC greedy literal with exact transcript mass; no actual footage or qualification. Fixed generic two-view current tiny baseline, no grammar forcing.','calibration_cases':len(ca),'locked_generated_test_cases':len(test),'calibration_head':th,'calibration_increment':fb,'locked_test_counts':metrics,'crop_cpu_ms_paired_first_calls':{k:pct(v) for k,v in times.items()},'model_parameters':tr['parameter_count'],'weights_sha256':tr['weights_sha256']}
    print(json.dumps(out,indent=2,allow_nan=False))
if __name__=='__main__':main()
