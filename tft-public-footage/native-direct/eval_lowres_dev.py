"""Prior 1280 development/staged frames downsampled, never fresh 640 stills."""
from eval_stage_crosscheck import datasets,stat,D,sha
import collections,io,json,time
from PIL import Image
from compact_pp_worker import configure_dedicated_worker
from pathlib import Path
F=('phase.round_raw','lobby.level','economy.gold')
def truth():
    out={}
    for kind,split,ref in [('live_dev','highres-live-split-freeze.json','highres-live-consensus-reference.json'),('staged','official-staged-split-freeze.json','official-consensus-reference.json')]:
        rr=json.loads((D/split).read_text())['rows'];rr=[r for r in rr if r['partition']=='development'] if kind=='live_dev' else rr
        byhash=collections.defaultdict(dict)
        for z in json.loads((D/ref).read_text())['rows']:byhash[z['source_sha256']][z['field']]=(z['status'],z['reference_value'])
        for i,r in enumerate(rr):out[kind,i]=byhash[r['source_sha256']]
    return out
def down(im,jpeg=False):
    x=im.resize((640,360),Image.Resampling.LANCZOS)
    if jpeg:
        b=io.BytesIO();x.save(b,'JPEG',quality=73);b.seek(0)
        with Image.open(b) as i:return i.convert('RGB')
    return x
def status(v,t):
    vis,g=t
    if vis=='agreed_readable':return 'correct' if v==g else 'abstain' if v is None else 'wrong'
    if vis=='agreed_hidden':return 'hidden_withheld' if v is None else 'hidden_false'
    return 'excluded'
def main():
    fn=configure_dedicated_worker();refs=truth();stats=collections.defaultdict(collections.Counter);times=collections.defaultdict(list);methods={'bilinear':Image.Resampling.BILINEAR,'nearest':Image.Resampling.NEAREST,'bicubic':Image.Resampling.BICUBIC,'lanczos':Image.Resampling.LANCZOS}
    for group,rows in datasets().items():
        for i,(im,_) in enumerate(rows):
            for arm in ('downsampled','jpeg73'):
                low=down(im,arm=='jpeg73');outputs={}
                for name,m in methods.items():
                    t=time.perf_counter_ns();out=fn(low.resize((1280,720),m));times[group,arm,name].append((time.perf_counter_ns()-t)/1e6);outputs[name]={f:out['fields'][f]['value'] for f in F}
                for a,b in [('nearest','bicubic'),('bilinear','bicubic'),('bicubic','lanczos')]:
                    outputs[a+'+'+b]={f:outputs[a][f] if outputs[a][f]==outputs[b][f] else None for f in F}
                for name,r in outputs.items():
                    for f,v in r.items():stats[group,arm,name][status(v,refs[group,i][f])]+=1;stats[group,arm,name,f][status(v,refs[group,i][f])]+=1
    print(json.dumps({'counts':{'/'.join(k):dict(v) for k,v in stats.items()},'full_frame_timing_ms':{'/'.join(k):stat(v) for k,v in times.items()}},indent=2))
if __name__=='__main__':main()
