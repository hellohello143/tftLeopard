"""Exact frozen body ridge stage attribution on previously examined editorial references."""
import hashlib,json,sys
from pathlib import Path
from collections import Counter
import numpy as np
from PIL import Image
from scipy.optimize import linear_sum_assignment
P=Path(__file__).resolve().parent;E=P.parent;BASE=E.parent/'modern-global-acquisition'
sys.path.insert(0,str(E/'ridge-stage-loss-audit'))
from trace_ridges import trace
sys.path.insert(0,str(E/'thumbnail-ridges-fast'))
from fast_ridges import locate
W,H=1024,576
def sha(raw):return hashlib.sha256(raw).hexdigest()
def round_project(boxes):
    return np.rint(np.asarray(boxes,dtype=float).reshape(-1,4)*1.6).astype(np.int32)
def full_geometry(native):
    # Unscored geometric lattice with same fixed projected body sizes; no native photometric inference.
    if native:
        sy,sx=np.mgrid[0:H,0:W];x=sx.ravel()/1.6;y=sy.ravel()/1.6
        bw=22+5*y/360;bh=25+9*y/360
        b=np.rint(np.stack([(x-bw/2)*1.6,(y+3)*1.6,(x+bw/2)*1.6,(y+3+bh)*1.6],axis=1)).astype(np.int32)
    else:
        sy,sx=np.mgrid[0:360,0:640];x=sx.ravel();y=sy.ravel()
        bw=22+5*y/360;bh=25+9*y/360
        # Actual detector rounds at 640 before restored preview projection.
        q=np.rint(np.stack([x-bw/2,y+3,x+bw/2,y+3+bh],axis=1)).astype(np.int32);b=round_project(q)
    keep=(b[:,0]>=0)&(b[:,1]>=0)&(b[:,2]<=W)&(b[:,3]<=H)
    return b[keep]
def assess(boxes,refs,center=False):
    b=np.asarray(refs,dtype=float).reshape(-1,4);exists=np.zeros(len(b),bool);v=[]
    for start in range(0,len(boxes),32768):
        a=np.asarray(boxes[start:start+32768],float).reshape(-1,4)
        if center:
            dist=np.linalg.norm((a[:,:2]+a[:,2:])[:,None]*.5-(b[:,:2]+b[:,2:])[None,:]*.5,axis=2);good=dist<=12.;q=np.maximum(0.,1-dist/12.)
        else:
            inter=np.maximum(0.,np.minimum(a[:,None,2:],b[None,:,2:])-np.maximum(a[:,None,:2],b[None,:,:2])).prod(2)
            union=(a[:,2:]-a[:,:2]).prod(1)[:,None]+(b[:,2:]-b[:,:2]).prod(1)[None,:]-inter;q=inter/np.maximum(1.,union);good=q>=.5
        exists|=good.any(0);active=good.any(1)
        if active.any():v.append((good[active],q[active]))
    if not v:return 0,exists
    g=np.concatenate([z[0] for z in v]);q=np.concatenate([z[1] for z in v])
    i,j=linear_sum_assignment(g*(min(g.shape)+1+q),maximize=True);return int(g[i,j].sum()),exists
def run():
    for line in (P/'DEPENDENCIES.lock').read_text().splitlines():
        h,path=line.split(maxsplit=1);assert sha((P/path).read_bytes())==h
    rows=json.loads((BASE/'PRIVATE-editorial-dec31-blind-manual-v1.json').read_text())['frames'];assert len(rows)==4
    full_native=full_geometry(True);full_norm=full_geometry(False);stage_totals={};first={k:{s:Counter() for s in ('all','board','bench')} for k in ('iou','center')}
    for r in rows:
        f=BASE/'private'/r['source_file'];assert sha(f.read_bytes())==r['sha256']
        refs=[q for q in r['coarse_visible_body_refs'] if q['status']=='visible'];bb=[q['roi_xyxy'] for q in refs];board=np.asarray([q['region']=='board' for q in refs],bool);groups={'all':np.ones(len(bb),bool),'board':board,'bench':~board}
        with Image.open(f) as im:
            assert im.size==(W,H);rgb=im.convert('RGB').resize((640,360),Image.Resampling.BILINEAR);out,stages=trace(rgb)
            for c in (8,16,40):assert out[:c]==locate(rgb,c)
        ss={'native_pixel_geometry':full_native,'normalized_full_geometry':full_norm,**{k:round_project(v) for k,v in stages.items()}}
        old={m:np.ones(len(bb),bool) for m in first}
        for stage,b in ss.items():
            st=stage_totals.setdefault(stage,dict(coordinates_or_candidates=0,subsets={}))
            st['coordinates_or_candidates']+=len(b)
            for m in first:
                matches,exists=assess(b,bb,m=='center')
                for k,mask in groups.items():
                    a=st['subsets'].setdefault(k,dict(refs=0,iou_matches=0,center_matches=0,iou_compatible_refs=0,center_compatible_refs=0))
                    if m=='iou':a['refs']+=int(mask.sum())
                    mm=matches if k=='all' else assess(b,np.asarray(bb)[mask],m=='center')[0]
                    a[m+'_matches']+=mm;a[m+'_compatible_refs']+=int((exists&mask).sum())
                    if stage!='native_pixel_geometry':
                        assert not np.any(exists&~old[m]);first[m][k][stage]+=int((old[m]&~exists&mask).sum())
                if stage!='native_pixel_geometry':old[m]=exists
        for m in first:
            for k,mask in groups.items():first[m][k]['survives_cap8']+=int((old[m]&mask).sum())
    return dict(scope='Known four editorial same-family prelaunch previews; disclosed development attribution only. Native-pixel geometry ceiling unscored, normalized full and dense ROI hypothetical, later stages exact existing 640 trace restored to 1024. No direct native photometric comparison, no new accuracy or precision. Primary38 visible only; board/bench subset rematches.',frames=4,stages=stage_totals,first_absence={k:{s:dict(v) for s,v in d.items()} for k,d in first.items()})
if __name__=='__main__':print(json.dumps(run(),indent=2))
