"""Exact-center group geometry coverage and oracle bounds, aggregate only."""
import hashlib,json,time
from pathlib import Path
from collections import Counter
import numpy as np
from PIL import Image
from scipy.optimize import linear_sum_assignment
from grouping import center_key,project,row,kept,group_candidates,run as group_run,pool
from item_shapes import item_shapes
P=Path(__file__).resolve().parent;E=P.parent
def sha(raw):return hashlib.sha256(raw).hexdigest()
def quality(a,b,metric):
    if metric=='center':
        dist=np.linalg.norm((a[:2]+a[2:])*.5-(b[:,:2]+b[:,2:])*.5,axis=1)
        return dist<=6.,np.maximum(0.,1-dist/6.)
    inter=np.maximum(0.,np.minimum(a[2:],b[:,2:])-np.maximum(a[:2],b[:,:2])).prod(1)
    iou=inter/np.maximum(1.,(a[2:]-a[:2]).prod()+(b[:,2:]-b[:,:2]).prod(1)-inter)
    return iou>=.5,iou
def assign(good,q):
    if not good.size:return 0
    i,j=linear_sum_assignment(good*(min(good.shape)+1+q),maximize=True)
    return int(good[i,j].sum())
def groups_match(groups,refs,metric='iou',primary_only=False):
    b=np.asarray(refs,dtype=float).reshape(-1,4);good=np.zeros((len(groups),len(b)),bool);q=np.zeros(good.shape,float)
    for i,g in enumerate(groups):
        if metric=='anchor':
            dist=np.linalg.norm(np.asarray(g['native_anchor'])-(b[:,:2]+b[:,2:])*.5,axis=1);good[i]=dist<=6.;q[i]=np.maximum(0.,1-dist/6.);continue
        for alt in g['alternatives'][:1] if primary_only else g['alternatives']:
            gg,qq=quality(np.asarray(alt['source_item_like_xyxy'],float),b,metric);good[i]|=gg;q[i]=np.maximum(q[i],qq)
    return assign(good,q),good.any(0)
def as_groups(retained,size,collapse):
    groups=[];keys={}
    for c in retained:
        key=center_key(c[1],size);r=row(c,size)
        if collapse and key in keys:
            groups[keys[key]]['alternatives'].append(r);continue
        keys[key]=len(groups);groups.append(dict(native_anchor=list(key[2:]),alternatives=[r]))
    return groups
def statistics(groups,refs):
    n=sum(len(g['alternatives']) for g in groups)
    result=Counter(groups=len(groups),box_hypotheses=n,multiscale_groups=sum(len(g['alternatives'])>1 for g in groups),nonprimary_boxes=n-len(groups))
    for m in ('iou','center','anchor'):
        primary,pe=groups_match(groups,refs,m,True);oracle,oe=groups_match(groups,refs,m,False)
        result.update({m+'_primary_matches':primary,m+'_oracle_matches':oracle,m+'_primary_compatible_refs':int(pe.sum()),m+'_oracle_compatible_refs':int(oe.sum())})
    return result
def run():
    for l in (P/'DEPENDENCIES.lock').read_text().splitlines():
        h,path=l.split(maxsplit=1)
        if sha((P/path).read_bytes())!=h:raise ValueError('dependency mismatch')
    base=E.parent/'modern-global-acquisition';rows=json.loads((base/'PRIVATE-body-item-sprint-firstreview-frozen.json').read_text());assert len(rows)==18 and len({r['source_sha256'] for r in rows})==18
    acc={str(g):{k:Counter() for k in ('grouped','baseline_G','baseline_2G','baseline_same_actual')} for g in (16,32,64)}
    times={k:[] for k in ('base64','base128','group64')};n=0
    for i,r in enumerate(rows):
        f=base/'private'/r['source_file'];digest=sha(f.read_bytes());assert digest==r['source_sha256'];refs=r['item_icon_candidates'];n+=len(refs)
        with Image.open(f) as im:
            rgb=im.convert('RGB');size=rgb.size;assert list(size)==r['source_dimensions']==[1280,720]
            assert all(sha(rgb.crop(q['bbox_xyxy_half_open']).tobytes())==q['crop_rgb_sha256'] for q in refs)
            cand=pool(rgb);orig=kept(cand)
            for c in (16,32,64,128):assert [row(q,size) for q in orig[:c]]==item_shapes(rgb,c)
        boxes=[q['bbox_xyxy_half_open'] for q in refs];group64=None
        for g in (16,32,64):
            grouped=group_candidates(cand,size,digest,g)
            if g==64:group64=grouped
            result=statistics(grouped,boxes)
            assert result['groups']<=g and result['box_hypotheses']<=2*g
            acc[str(g)]['grouped'].update(result)
            for name,c in [('baseline_G',g),('baseline_2G',2*g),('baseline_same_actual',result['box_hypotheses'])]:
                rr=orig[:c];collapsed=as_groups(rr,size,True);v=statistics(collapsed,boxes)
                distinct=as_groups(rr,size,False)
                for m in ('iou','center','anchor'):v[m+'_individual_box_matches']=groups_match(distinct,boxes,m)[0]
                acc[str(g)][name].update(v)
        expected={'base64':[row(q,size) for q in orig[:64]],'base128':[row(q,size) for q in orig[:128]],'group64':group64}
        keys=list(times)
        for rep in range(3):
            for k in keys[(i+rep)%3:]+keys[:(i+rep)%3]:
                start=time.perf_counter()
                with Image.open(f) as im:out=group_run(im,digest,64) if k=='group64' else item_shapes(im,64 if k=='base64' else 128)
                ms=(time.perf_counter()-start)*1000;assert out==expected[k]
                if rep:times[k].append(ms)
    timing={k:dict(warmed_calls=len(v),p50_ms=round(float(np.median(v)),3),p95_ms=round(float(np.percentile(v,95)),3)) for k,v in times.items()}
    return dict(scope='Exact source-local score lattice anchor size alternatives on 18 retained partial item-like development sources. Each group at most one matched reference; oracle uses best geometry among fixed proposals, not detected object or chosen scale. Same score pool and unchanged seed suppression. No training, semantic or occupancy claims. Timings file read/decode+proposal geometry only, two warmed calls/frame.',frames=len(rows),selected_partial_refs=n,group_budgets=acc,timing=timing)
if __name__=='__main__':print(json.dumps(run(),indent=2))
