"""Low-resolution route development measurements; never loads frozen new sources."""
import collections,json,time,math
from eval_lowres_dev import truth,down,status
from eval_stage_crosscheck import datasets,stat,sha
from lowres_source_predictor import configure,FIELDS
from pathlib import Path
def main():
    fn=configure();refs=truth();stats=collections.defaultdict(collections.Counter);times=collections.defaultdict(list);items=[]
    for group,rows in datasets().items():
        for i,(im,r) in enumerate(rows):
            for arm in ('downsampled','jpeg73'):
                low=down(im,arm=='jpeg73');out=fn(low);r={f:out['fields'][f]['value'] for f in FIELDS};items.append((group,i,arm,low,r))
                for f,v in r.items():stats[group,arm][status(v,refs[group,i][f])]+=1;stats[group,arm,f][status(v,refs[group,i][f])]+=1
    for rep in range(4):
        for group,i,arm,low,r in items[::(-1 if rep%2 else 1)]:
            st=time.perf_counter_ns();z=fn(low);times[group,arm].append((time.perf_counter_ns()-st)/1e6)
            assert {f:z['fields'][f]['value'] for f in FIELDS}==r
    print(json.dumps({'scope':'Nine previously known current development and 16 known staged official frames downsampled to 640 using LANCZOS with additional correlated quality73 JPEG; not naturally received 640 images. Complete source-frame calls, excluding disk and decode. No fresh code/labels or source opened.','code_sha256':sha(Path(__file__).with_name('lowres_source_predictor.py')),'counts':{'/'.join(k):dict(v) for k,v in stats.items()},'warm_full_frame_ms':{'/'.join(k):stat(v) for k,v in times.items()}},indent=2))
if __name__=='__main__':main()
