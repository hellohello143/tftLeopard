"""Fixed artificial v5 crop traces, aggregate-only exact CTC diagnostic."""
import collections, hashlib,json,math,os,sys,time
from pathlib import Path
for k in ('OMP_NUM_THREADS','OPENBLAS_NUM_THREADS','MKL_NUM_THREADS'):os.environ[k]='1'
import numpy as np
from PIL import Image
P=Path(__file__).resolve().parent
prior=P.parent/'level-lexical-oracle-audit';sys.path.insert(0,str(prior));sys.path.insert(0,str(P.parent/'level-ppv5-mobile-audit'))
import evaluate as e
from medium_probe import ort
from compact_pp_worker import CompactPPReader
from v5_reader import load
from marginal import diagnostic,logp_exact
# avoid module ambiguity: this script invoked as __main__; imported evaluate from pinned previous source.
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
PIN='97573f78499c3efadbe7eb2df15039da00d993ea75251293eff6b6e0f2da41f8'
def trace(r,im):
    im=im.convert('RGB');used=min(320,max(1,math.ceil(48*im.width/im.height)));w=r.tensor_width(used)
    a=np.asarray(im.resize((used,48),Image.Resampling.BILINEAR),dtype=np.float32)[:,:,::-1]
    x=np.zeros((1,3,48,w),dtype=np.float32);x[0,:,:,:used]=a.transpose((2,0,1))/127.5-1
    o=r.s.run(None,{'x':x})[0][0]
    if o.shape[-1]!=len(r.vocab) or np.min(o)<0 or not np.allclose(o.sum(axis=-1),1,atol=1e-3):raise ValueError('unexpected pinned v5 posterior semantics')
    return o
def pct(x):
    if not x:return {}
    return {'n':len(x),'p05':round(float(np.quantile(x,.05)),8),'p50':round(float(np.median(x)),8),'p95':round(float(np.quantile(x,.95)),8)}
def main():
    assert sha(prior/'evaluate.py')==PIN and Path(e.__file__).resolve()==prior/'evaluate.py'
    fonts=json.loads((prior/'PUBLIC-FILES.json').read_text())['font_sha256']
    assert {Path(fp).name:sha(Path(fp)) for fp in e.FONTS}==fonts
    r=CompactPPReader(load(P.parent/'level-ppv5-mobile-audit/private',ort));vocab=r.vocab;lookup={c:i for i,c in enumerate(vocab) if i!=0}
    cases=[(k,w+' '+str(v),(w.casefold().rstrip('.') if k=='en' else w,v),h,fp,jpeg) for k,w in e.WORDS.items() for v in (5,9,10) for h in (6,8,10) for fp in e.FONTS for jpeg in (False,True)]
    cases += [('negative',w,None,h,fp,jpeg) for w in e.NEG for h in (8,10) for fp in e.FONTS for jpeg in (False,True)]
    bucket=collections.defaultdict(lambda:collections.defaultdict(list));counts=collections.defaultdict(collections.Counter);case_counts=collections.defaultdict(collections.Counter)
    inference=[];overhead=[];n=0
    # Warm model prior to timing.
    trace(r,Image.new('RGB',(30,8)))
    for g,t,expected,h,fp,jpeg in cases:
        im,b,d=e.render(t,fp,h,jpeg,expected is not None);crop=im.crop((b[0]-1,b[1]-1,b[2]+1,b[3]+1));old_views=[]
        literal=tuple(lookup[ch] for ch in t) if all(ch in lookup for ch in t) else None
        for scale in (Image.Resampling.BILINEAR,Image.Resampling.NEAREST,Image.Resampling.BICUBIC):
            c=crop.resize((crop.width*2,crop.height*2),scale);ts=time.perf_counter_ns();raw=trace(r,c);inference.append((time.perf_counter_ns()-ts)/1e6)
            ts=time.perf_counter_ns();z,lp=diagnostic(raw);overhead.append((time.perf_counter_ns()-ts)/1e6)
            text=''.join(vocab[i] for i in z['greedy']);parsed=e.parse(text);m=z['mean'];old_views.append((parsed,m))
            # Raw-greedy path's probability is logically a subset of string marginal.
            assert z['greedy_log_path']<=z['greedy_log_mass']+1e-9
            mass=math.exp(z['greedy_log_mass']);path=math.exp(z['greedy_log_path']);key=e.classify(parsed,expected)
            for group in (g,g+'/'+key,'all_traces'):
                b=bucket[group];cnt=counts[group];cnt['traces']+=1;cnt['greedy_blank']+=int(not z['greedy']);cnt['shortlist_alternative_higher_mass']+=int(z['shortlist_disagreement']);cnt['greedy_mean_ge_085_mass_lt_085']+=int(m>=.85 and mass<.85);cnt['finite_set_candidates_total']+=z['candidate_count']
                b['emitted_mean'].append(m);b['greedy_exact_mass'].append(mass);b['argmax_path_mass'].append(path);b['empty_mass'].append(math.exp(z['blank_log_mass']));b['unlisted_residual'].append(z['residual'])
                if math.isfinite(z['best_other_log_mass']):b['greedy_minus_best_shortlist_log_mass'].append(z['greedy_log_mass']-z['best_other_log_mass'])
                if literal is not None:b['literal_exact_mass'].append(math.exp(logp_exact(lp,literal)))
                else:cnt['literal_not_representable']+=1
            n+=1
        known={x for x,p in old_views if x is not None};good=[x for x,p in old_views if x is not None and p>=.85]
        out=good[0] if len(known)==1 and len(good)>=2 else None
        case_counts[g][e.classify(out,expected)]+=1
    # This preserves the old exact-v5 three-view committed outcomes, not just counts.
    ref=json.loads((P.parent/'level-ppv5-mobile-audit/replication.json').read_text())['counts']
    for g,stats in case_counts.items():
        prior_stats={k.removeprefix('v5mobile_compact_'):v for k,v in ref[g].items() if k.startswith('v5mobile_compact_') and k!='v5mobile_compact_grammar_and_same_digit'}
        assert dict(stats)==prior_stats,(g,stats,prior_stats)
    print(json.dumps({'scope':'Previously fixed 188 generated oracle crops, three v5 compact posterior traces each. Exact string path mass vs original greedy mean and finite unconstrained shortlist; no model decision changes or calibrated correctness probability; no actual footage.', 'traces':n,'original_three_view_counts':dict(case_counts),'count_summary':dict(counts),'descriptive_mass_statistics':{k:{j:pct(v) for j,v in b.items()} for k,b in bucket.items()},'per_trace_cpu_ms':{'inference':pct(inference),'diagnostic_beam_and_exact_dp':pct(overhead)}},indent=2,allow_nan=False))
if __name__=='__main__':main()
