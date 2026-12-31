"""All 188 previously generated oracle crops, no private imagery."""
import collections, hashlib, json, os, sys, time
from pathlib import Path
for k in ('OMP_NUM_THREADS','OPENBLAS_NUM_THREADS','MKL_NUM_THREADS'):os.environ[k]='1'
import numpy as np
from PIL import Image
P=Path(__file__).resolve().parent
PRIOR=P.parent/'level-lexical-oracle-audit'
sys.path.insert(0,str(PRIOR))
import evaluate as e
from medium_probe import Medium,ort
from compact_pp_worker import CompactPPReader
import v5_reader
PIN='97573f78499c3efadbe7eb2df15039da00d993ea75251293eff6b6e0f2da41f8'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def st(v):return {'n':len(v),'p50':round(float(np.median(v)),3),'p95_nearest_rank':round(float(sorted(v)[int(np.ceil(.95*len(v)))-1]),3)}
class Timed:
    def __init__(self,r):self.r=r;self.times=[]
    def read(self,im):
        t=time.perf_counter_ns();z=self.r.read(im);self.times.append((time.perf_counter_ns()-t)/1e6);return z
def main():
    assert sha(PRIOR/'evaluate.py')==PIN
    assert {Path(fp).name:sha(Path(fp)) for fp in e.FONTS}=={'NotoSansCJK-Regular.ttc': 'b76b0433203017ca80401b2ee0dd69350349871c4b19d504c34dbdd80541690a', 'NotoSansCJK-Bold.ttc': 'faa5f3656a78b2e2d450d27fe8382c778bc2b6bb5ea29c986664a6a435056ceb'}
    e.original.configure()
    u=v5_reader.load(P/'private',ort)
    raw={'v6tiny_compact':e.original.pp.pp_reader(),'v6medium_compact':CompactPPReader(Medium()),'v5mobile_compact':CompactPPReader(u),'v5mobile_pad320':u}
    readers={k:Timed(v) for k,v in raw.items()}
    vocab={k:{'symbols':len(v.vocab),'complete_wordform':{n:all(c in v.vocab for c in w) for n,w in e.WORDS.items()}} for k,v in raw.items()}
    for r in raw.values():r.read(Image.new('RGB',(28,8),(20,30,30)))
    cases=[(k,w+' '+str(v),(w.casefold().rstrip('.') if k=='en' else w,v),h,fp,jpeg) for k,w in e.WORDS.items() for v in (5,9,10) for h in (6,8,10) for fp in e.FONTS for jpeg in (False,True)]
    cases += [('negative',w,None,h,fp,jpeg) for w in e.NEG for h in (8,10) for fp in e.FONTS for jpeg in (False,True)]
    allc=collections.defaultdict(collections.Counter);times=collections.defaultdict(list);parity=collections.Counter()
    for i,(g,t,expected,h,fp,jpeg) in enumerate(cases):
        im,b,d=e.render(t,fp,h,jpeg,expected is not None);crop=im.crop((b[0]-1,b[1]-1,b[2]+1,b[3]+1));vals={}
        order=list(readers);off=i%len(order);order=order[off:]+order[:off]
        for name in order:
            t0=time.perf_counter_ns();o=e.recognize(readers[name],crop,e.parse);times[name].append((time.perf_counter_ns()-t0)/1e6);vals[name]=o
            allc[g][name+'_'+e.classify(o,expected)]+=1
            if expected:allc[g][name+'_grammar_and_same_digit']+=int(o is not None and o[1]==expected[1])
        parity[g+'_v5_padding_decision_same']+=int(vals['v5mobile_compact']==vals['v5mobile_pad320'])
    print(json.dumps({'scope':'Same 188 generated oracle label crops; four balanced CPU reader arms; no real footage, fitting, model promotion, or full-frame timing.', 'model_revision':v5_reader.REV,'assets':v5_reader.MANIFEST,'vocab':vocab,'counts':dict(allc),'v5_compact_pad320_decision_agreement':dict(parity),'one_crop_read_ms':{k:st(r.times) for k,r in readers.items()},'three_view_oracle_ms':{k:st(v) for k,v in times.items()}},indent=2))
if __name__=='__main__':main()
