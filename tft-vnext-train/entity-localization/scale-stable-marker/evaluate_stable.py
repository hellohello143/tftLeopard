"""No fitted parameters: compare projections using exactly the same frozen marker list."""
import os
for k in ('OMP_NUM_THREADS','MKL_NUM_THREADS','OPENBLAS_NUM_THREADS'):os.environ[k]='1'
import hashlib,json,time,sys,argparse
from pathlib import Path
import numpy as np
from PIL import Image
from stable import stable_box
P=Path(__file__).resolve().parent; F=P.parent/'fast-region-proposals';sys.path.insert(0,str(F))
from evaluate import A,E,load,pairs,pct,sha,detect_hybrid

def get_sets():
    sets={};fresh=json.loads((P/'private/boxbox-reference.json').read_text())['rows']
    sets['predeclared_BoxBox_two_VOD_groups']=[(Path(r['file']),r['source_sha256'],[(x['xyxy'],x['rgb_crop_sha256']) for x in r['boxes']]) for r in fresh]
    rows=json.loads((F/'private/fresh-4-blind-body-references.json').read_text())['rows']
    sets['previous_four_diagnostic']=[(A/'private'/r['file'],r['sha256'],[(x['xyxy'],x['crop_rgb_sha256']) for x in r['manual_boxes']]) for r in rows]
    for name,key,group in [('PRIVATE-body-item-sprint-firstreview-frozen.json','boxes','development18'),('PRIVATE-penguin-dev-body-geometry-frozen.json','body_boxes','penguin_dev5'),('PRIVATE-ggfactory-body-geometry-frozen.json','body_boxes','ggfactory_crops4'),('PRIVATE-official-board-body-geometry-v1.json','boxes','official_staged_3'),('PRIVATE-december-board-body-geometry-v1.json','boxes','earlier_contextual_3')]:
        raw=json.loads((A/name).read_text());raw=raw if isinstance(raw,list) else raw['rows'];rows=[]
        for r in raw:
            f=A/r['source_file']
            if not f.exists():f=A/'private'/r['source_file']
            boxes=[(x.get('xyxy',x.get('bbox_xyxy_half_open')),x.get('crop_rgb_sha256',x.get('pixel_sha256',x.get('rgb_crop_sha256')))) for x in r[key]]
            rows.append((f,r['source_sha256'],boxes))
        sets[group]=rows
    return sets

def go(out,extra=None):
    fixed=json.loads((P/'private/predeclaration.json').read_text());assert sha(P/'stable.py')==fixed['predictor_sha256']
    sets=get_sets()
    if extra:
        for key,rows in json.loads(extra.read_text()).items():
            assert key not in sets
            sets[key]=[(Path(r['file']),r['source_sha256'],[(x['xyxy'],x['rgb_crop_sha256']) for x in r['boxes']]) for r in rows]
    model,cut=load(E/'v2/weights.npz');result={};seen=set()
    for group,rows in sets.items():
        st={n:dict(proposals=0,matches=0) for n in ('prior','stable')};count=0;empty=0;times=[];baseline_t=[]
        for f,digest,ref in rows:
            assert sha(f)==digest and digest not in seen;seen.add(digest)
            with Image.open(f) as im:
                rgb=im.convert('RGB');size=rgb.size
                for bb,ch in ref:assert hashlib.sha256(rgb.crop(bb).tobytes()).hexdigest()==ch
                markers=detect_hybrid(np.asarray(rgb),model,cut)
            gt=[x[0] for x in ref];count+=len(gt);empty+=not bool(gt)
            for arm,boxes in [('prior',[m['estimated_body_xyxy'] for m in markers]),('stable',[stable_box(m['marker_xyxy'],size) for m in markers])]:
                st[arm]['matches']+=pairs(boxes,gt);st[arm]['proposals']+=len(boxes)
            # Incremental cost only. Detection and image decode excluded here.
            for _ in range(10):
                t=time.perf_counter_ns();[stable_box(m['marker_xyxy'],size) for m in markers];times.append((time.perf_counter_ns()-t)/1e6)
        for arm,v in st.items():
            m=v['matches'];p=v['proposals'];v.update(refs=count,misses=count-m,unmatched=p-m,reference_precision=m/max(1,p),reference_recall=m/max(1,count),reference_f1=2*m/max(1,p+count))
        assert st['prior']['proposals']==st['stable']['proposals']
        result[group]=dict(frames=len(rows),no_visible_reference_frames=empty,arms=st,stable_geometry_only_incremental_p95_ms=pct(times,.95))
    report={'scope':'Source-bound localization experiment with identical unchanged marker hypotheses and counts; no training/fitting, class or item assignments. Primary frozen two BoxBox stills, separate VOD groups but same creator, one 19.2 LIVE and one 19.2B broadcast caption. Other cohorts development or contextual comparison. Reference-relative IoU>=0.5 one-to-one; reference not guaranteed exhaustive. Runtime measures only projection from cached marker coordinates; do not compare with end-to-end HUD latency. No raw source rows/media in this aggregate.', 'frozen_geometry_sha256':sha(P/'stable.py'),'predeclaration_sha256':sha(P/'private/predeclaration.json'),'results':result}
    out.write_text(json.dumps(report,indent=2)+'\n');print(json.dumps({k:(v['arms']['prior']['matches'],v['arms']['stable']['matches'],v['arms']['prior']['proposals'],v['arms']['prior']['refs']) for k,v in result.items()}))
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--out',required=True,type=Path);p.add_argument('--extra',type=Path);a=p.parse_args();go(a.out,a.extra)
