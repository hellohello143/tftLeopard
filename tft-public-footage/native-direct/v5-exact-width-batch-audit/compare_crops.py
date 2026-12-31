"""Exact-width batching comparison on fixed generated and prior authorized diagnostic crops."""
from pathlib import Path
import collections,json,math,os,sys,time,hashlib
for k in ('OMP_NUM_THREADS','OPENBLAS_NUM_THREADS','MKL_NUM_THREADS'):os.environ[k]='1'
from PIL import Image,ImageEnhance
import numpy as np
P=Path(__file__).resolve().parent
prior=P.parent/'level-lexical-oracle-audit'
sys.path.insert(0,str(prior));sys.path.insert(0,str(P.parent/'level-ppv5-mobile-audit'))
import evaluate as e
from medium_probe import ort
from v5_reader import load
from compact_pp_worker import CompactPPReader
from batch_reader import BatchReader
from eval_stage_crosscheck import datasets,D
from eval_lowres_dev import truth,down
from lowres_source_predictor import original_box
PIN='97573f78499c3efadbe7eb2df15039da00d993ea75251293eff6b6e0f2da41f8'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
class Proxy:
    def __init__(self,s,capture=False):self.s=s;self.x=None;self.o=None;self.capture=capture;self.inputs=[]
    def run(self,n,d):
        self.x=d['x'];
        if self.capture:self.inputs.append(self.x.copy())
        o=self.s.run(n,d);self.o=o[0];return o
class Reader:
    def __init__(self,s,v):self.s=s;self.vocab=v
def guard(vs):
    a=[(e.parse(t),p) for t,p in vs];known={x for x,p in a if x is not None};good=[x for x,p in a if x is not None and p>=.85]
    return good[0] if len(known)==1 and len(good)>=2 else None
def pct(v):return {'n':len(v),'p50':round(float(np.median(v)),3),'p95_nearest_rank':round(float(sorted(v)[int(np.ceil(.95*len(v)))-1]),3)}
def views(c):return [c.resize((c.width*2,c.height*2),m) for m in (Image.Resampling.BILINEAR,Image.Resampling.NEAREST,Image.Resampling.BICUBIC)]
def inputs():
    z=[]
    cases=[(k,w+' '+str(v),(w.casefold().rstrip('.') if k=='en' else w,v),h,fp,jpeg) for k,w in e.WORDS.items() for v in (5,9,10) for h in (6,8,10) for fp in e.FONTS for jpeg in (False,True)]
    cases += [('negative',w,None,h,fp,jpeg) for w in e.NEG for h in (8,10) for fp in e.FONTS for jpeg in (False,True)]
    for k,t,g,h,fp,jpeg in cases:
        im,b,d=e.render(t,fp,h,jpeg,g is not None);z.append(('generated',k,im.crop((b[0]-1,b[1]-1,b[2]+1,b[3]+1))))
    # Only known old reviewed source ROI coordinates and readable status used.
    refs=truth();rois={}
    for g,f in [('live_dev','highres-live-consensus-reference.json'),('staged','official-consensus-reference.json')]:
        for q in json.loads((D/f).read_text())['rows']:rois[g,q['source_sha256'],q['field']]=q.get('rater1_tight_roi_xyxy')
    for g,rows in datasets().items():
        for i,(im,r) in enumerate(rows):
            for f,(vis,_) in refs[g,i].items():
                if vis!='agreed_readable':continue
                b=original_box(rois[g,r['source_sha256'],f])
                for jpeg in (False,True):z.append(('retained_diagnostic',f,down(im,jpeg).crop(b)))
    return z
def main():
    assert sha(prior/'evaluate.py')==PIN
    font=json.loads((prior/'PUBLIC-FILES.json').read_text())['font_sha256'];assert {Path(fp).name:sha(Path(fp)) for fp in e.FONTS}==font
    u=load(P.parent/'level-ppv5-mobile-audit/private',ort)
    single=CompactPPReader(u);pr=Proxy(u.s);baseline=CompactPPReader(Reader(pr,u.vocab))
    batch={n:BatchReader(u,n) for n in (2,4,8)}
    fixtures=inputs();flat=[(i,j,sc,kind,im) for i,(sc,kind,c) in enumerate(fixtures) for j,im in enumerate(views(c))]
    base_score={};new_score={n:{} for n in batch};groups=collections.defaultdict(list);stat=collections.defaultdict(collections.Counter);maxdiff=collections.defaultdict(float);score_delta=collections.defaultdict(float)
    for k in flat:
        shp=batch[8].tensor(k[-1]).shape;groups[shp].append(k)
    single.read(Image.new('RGB',(28,8))) # warm
    for w,rows in groups.items():
        for start in range(0,len(rows),8):
            b=rows[start:start+8];expected=[];expected_inputs=[]
            for i,j,sc,kind,im in b:
                val=baseline.read(im);base_score[i,j]=val
                ts=batch[8].tensor(im);assert np.array_equal(pr.x[0],ts) and pr.x.shape==(1,*ts.shape);stat[sc]['baseline_input_tensor_exact']+=1
                expected.append(pr.o[0].copy());expected_inputs.append(pr.x[0].copy())
            ims=[k[-1] for k in b]
            for n,br in batch.items():
                pp=Proxy(u.s,capture=True);qq=BatchReader(Reader(pp,u.vocab),n);got=qq.logits_many(ims)
                assert all(1<=x.shape[0]<=n and x.shape[1:]==w for x in pp.inputs)
                packed=np.concatenate(pp.inputs,axis=0);assert len(packed)==len(expected_inputs);assert np.array_equal(packed,np.stack(expected_inputs))
                for k,o,ref in zip(b,got,expected):
                    i,j,sc,kind,im=k;s=stat[sc];prefix='N'+str(n)+'_'
                    s[prefix+'items']+=1;s[prefix+'batched_input_tensor_exact']+=1
                    assert o.shape==ref.shape;s[prefix+'output_shape_exact']+=1
                    eq=np.array_equal(o,ref);s[prefix+'posterior_bitwise_exact']+=int(eq);maxdiff[sc+'/'+prefix]=max(maxdiff[sc+'/'+prefix],float(np.max(np.abs(o-ref))))
                    val=br.decode(o);new_score[n][i,j]=val;orig=base_score[i,j]
                    s[prefix+'literal_exact']+=int(val[0]==orig[0]);s[prefix+'score_exact']+=int(val[1]==orig[1]);score_delta[sc+'/'+prefix]=max(score_delta[sc+'/'+prefix],abs(val[1]-orig[1]))
                    s[prefix+'timestep_argmax_exact']+=int(np.array_equal(o.argmax(-1),ref.argmax(-1)))
    for i,(sc,kind,c) in enumerate(fixtures):
        old=guard([base_score[i,j] for j in range(3)])
        for n in batch:
            new=guard([new_score[n][i,j] for j in range(3)]);stat[sc]['N'+str(n)+'_guard_exact']+=int(old==new);stat[sc]['N'+str(n)+'_guard_cases']+=1
    # Fixed actual same-width mixed-script/blank and repeated item first/last.
    # Generated challenge: explicitly force identical image dimensions across
    # English/TW/JP/blank to test cross-script batched numerical behavior, not
    # recognition quality. Repeated same image first and last in ONE N=8 batch.
    a=views(fixtures[0][2])[0];w=batch[8].tensor(a).shape
    friend={k:views(next(c for sc,n,c in fixtures if sc=='generated' and n==k))[0].resize(a.size,Image.Resampling.BILINEAR) for k in ('tw','jp','negative')}
    blank=Image.new('RGB',a.size,(18,22,20));challenge=[a,friend['tw'],friend['jp'],blank,friend['negative'],friend['tw'],friend['jp'],a]
    br=batch[8];o=br.logits_many(challenge);reference=[br.logits_many([q])[0] for q in challenge]
    challenge_summary={'items':len(challenge),'width':int(w[-1]),'explicit_mixed_script_and_blank':True,'posterior_exact':sum(np.array_equal(x,y) for x,y in zip(o,reference)),'literal_exact':sum(br.decode(x)[0]==br.decode(y)[0] for x,y in zip(o,reference)),'repeated_first_last_posterior_exact':bool(np.array_equal(o[0],o[-1])),'repeated_first_last_literal_and_score_exact':br.decode(o[0])==br.decode(o[-1])}
    # Actual caller-order restoration when two widths interleave.
    different=Image.new('RGB',(100,8),(40,40,40));mixed=[a,different,friend['jp'],different,a]
    assert br.tensor(a).shape!=br.tensor(different).shape
    mm=br.logits_many(mixed);rr=[br.logits_many([x])[0] for x in mixed]
    challenge_summary['interleaved_width_literal_exact']=sum(br.decode(x)[0]==br.decode(y)[0] for x,y in zip(mm,rr))
    challenge_summary['interleaved_width_items']=len(mixed)
    timing=collections.defaultdict(list)
    # full single-crop three-view lexical guard pipeline with all CPU work
    # included; one warm pass per arm; two balanced repeats per case.
    base=single;multi=batch[8];dummy=views(fixtures[0][2]);guard([base.read(q) for q in dummy]);guard(multi.read_many(dummy))
    for n in range(2):
        for i,(sc,k,c) in enumerate(fixtures):
            for arm in ('seq','same_width_batch3') if (n+i)%2 else ('same_width_batch3','seq'):
                t0=time.perf_counter_ns();vv=views(c);out=guard([base.read(q) for q in vv] if arm=='seq' else multi.read_many(vv));ms=(time.perf_counter_ns()-t0)/1e6
                timing[sc+'/'+arm].append(ms);timing['all/'+arm].append(ms)
                same=out==guard([base_score[i,j] for j in range(3)])
                stat[sc][arm+'_timed_guard_cases']+=1;stat[sc][arm+'_timed_guard_exact']+=int(same)
                if arm=='seq':assert same
    print(json.dumps({'scope':'Exact-width batch posterior and legacy literal/guard parity, fixed generated and previously retained diagnostic oracle crops (no truth scoring). p50/p95 full three-view crop pipeline only, not whole HUD.','fixtures_by_scope':dict(collections.Counter(k[0] for k in fixtures)),'distinct_normalized_widths':sorted(set(int(w[-1]) for w in groups)),'counts':dict(stat),'max_abs_posterior_difference':dict(maxdiff),'max_abs_emitted_mean_difference':dict(score_delta),'challenge':challenge_summary,'warm_three_view_pipeline_ms':{k:pct(v) for k,v in timing.items()}},indent=2))
if __name__=='__main__':main()
