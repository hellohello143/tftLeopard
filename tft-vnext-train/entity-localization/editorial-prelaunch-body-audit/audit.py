"""Source-normalized body proposal diagnostic; aggregate only, no identity semantics."""
import hashlib,json,sys,time
from pathlib import Path
import numpy as np
from PIL import Image
from scipy.optimize import linear_sum_assignment
P=Path(__file__).resolve().parent;E=P.parent
sys.path.insert(0,str(E/'thumbnail-ridges-fast'))
from fast_ridges import locate
def sha(raw):return hashlib.sha256(raw).hexdigest()
def project(box,w=1024,h=576):return [round(v*(w/640 if i%2==0 else h/360)) for i,v in enumerate(box)]
def predict(f,cap):
    with Image.open(f) as im:
        assert im.size==(1024,576)
        rgb=im.convert('RGB').resize((640,360),Image.Resampling.BILINEAR)
        return [project(v['body_xyxy']) for v in locate(rgb,cap)]
def match(a,b,center=False):
    a=np.asarray(a,dtype=float).reshape(-1,4);b=np.asarray(b,dtype=float).reshape(-1,4)
    if not len(a) or not len(b):return 0
    if center:
        dist=np.linalg.norm((a[:,:2]+a[:,2:])[:,None]*.5-(b[:,:2]+b[:,2:])[None,:]*.5,axis=2);good=dist<=12.;q=np.maximum(0.,1-dist/12.)
    else:
        inter=np.maximum(0.,np.minimum(a[:,None,2:],b[None,:,2:])-np.maximum(a[:,None,:2],b[None,:,:2])).prod(2)
        union=(a[:,2:]-a[:,:2]).prod(1)[:,None]+(b[:,2:]-b[:,:2]).prod(1)[None,:]-inter
        q=inter/np.maximum(union,1e-12);good=q>=.5
    i,j=linear_sum_assignment(good*(min(good.shape)+1+q),maximize=True)
    return int(good[i,j].sum())
def run():
    for line in (P/'DEPENDENCIES.lock').read_text().splitlines():
        h,path=line.split(maxsplit=1)
        if sha((P/path).read_bytes())!=h:raise ValueError('freeze mismatch')
    base=E.parent/'modern-global-acquisition';doc=json.loads((base/'PRIVATE-editorial-dec31-blind-manual-v1.json').read_text())
    rows=doc['frames'];assert len(rows)==4 and len(set(r['sha256'] for r in rows))==4
    stats={str(c):dict(proposals=0,times=[],subsets={}) for c in (8,16,40)}
    for i,r in enumerate(rows):
        f=base/'private'/r['source_file'];assert sha(f.read_bytes())==r['sha256'] and r['raster_size']==[1024,576] and r['native_capture_size'] is None
        refs=r['coarse_visible_body_refs'];visible=[z for z in refs if z['status']=='visible'];partial=[z for z in refs if z['status']=='partial' and i!=0];sets={'visible':visible,'mixed_visible_plus_partial_body':visible+partial,'visible_board':[z for z in visible if z['region']=='board'],'visible_bench':[z for z in visible if z['region']=='bench'],'partial_body_only':partial}
        for z in refs:
            x,y,X,Y=z['roi_xyxy'];assert 0<=x<X<=1024 and 0<=y<Y<=576 and z['identity'] is None
        for c in (8,16,40):
            out=predict(f,c);a=stats[str(c)];a['proposals']+=len(out)
            for _ in range(3):
                t=time.perf_counter();v=predict(f,c);a['times'].append((time.perf_counter()-t)*1000);assert v==out
            for k,ref in sets.items():
                bb=[z['roi_xyxy'] for z in ref];q=a['subsets'].setdefault(k,dict(refs=0,iou_matches=0,center_matches=0));q['refs']+=len(bb);q['iou_matches']+=match(out,bb);q['center_matches']+=match(out,bb,True)
    for a in stats.values():
        tt=a.pop('times');a.update(p50_ms=round(float(np.median(tt)),3),p95_ms=round(float(np.percentile(tt,95)),3),warmed_calls=len(tt))
        for k in ('visible','mixed_visible_plus_partial_body'):
            v=a['subsets'][k];v.update(iou_missed=v['refs']-v['iou_matches'],iou_unmatched_unknown=a['proposals']-v['iou_matches'],center_missed=v['refs']-v['center_matches'],center_unmatched_unknown=a['proposals']-v['center_matches'])
    return dict(scope='Four prior publisher Set19 prelaunch editorial rasters, one conservative creator family, exact hash, blind manually coarse partial refs. Whole delivered raster bilinear normalized to640 then unchanged ridge, round restore, no verified viewport/native/current live. Primary visible refs38; optional mixed40 excludes one healthbar-only partial. Max cardinality IoU≥.5 / center≤12 delivered pixels. Unknown unmatched, no precision or semantic/occupancy claim. 12 warmed calls per cap full read/decode/resize/geometry/restore.',frames=4,caps=stats)
if __name__=='__main__':print(json.dumps(run(),indent=2))
