"""Retained partial source frames only; emits aggregate counts, no third-party pixels."""
import hashlib,json,sys
from pathlib import Path
import numpy as np
from PIL import Image
from scipy.optimize import linear_sum_assignment
P=Path(__file__).resolve().parent;E=P.parent
sys.path.insert(0,str(E/'thumbnail-ridges-fast'))
from fast_ridges import locate
from routing import route

def sha(data):return hashlib.sha256(data).hexdigest()
def iou(a,b):
    w=max(0,min(a[2],b[2])-max(a[0],b[0]));h=max(0,min(a[3],b[3])-max(a[1],b[1]));inter=w*h
    return inter/((a[2]-a[0])*(a[3]-a[1])+(b[2]-b[0])*(b[3]-b[1])-inter)
def transplant(center,wh):
    x=(center[0]+center[2])/2;y=(center[1]+center[3])/2;w=(wh[2]-wh[0])/2;h=(wh[3]-wh[1])/2
    return [x-w,y-h,x+w,y+h]
def count(boxes,refs,oracle=None):
    if not boxes or not refs:return 0
    def q(a,b):
        v=iou(a,b)
        if oracle=='size':v=max(v,iou(transplant(a,b),b))
        elif oracle=='center':v=max(v,iou(transplant(b,a),b))
        elif oracle is not None:raise ValueError(oracle)
        return v
    arr=np.asarray([[q(a,b) for b in refs] for a in boxes])
    good=arr>=.5
    i,j=linear_sum_assignment(good*(min(arr.shape)+1+arr),maximize=True)
    return int(good[i,j].sum())
def run():
    for l in (P/'PROTOCOL.lock').read_text().splitlines():
        h,path=l.split(maxsplit=1)
        if sha((P/path).read_bytes())!=h:raise ValueError('lock mismatch '+path)
    summary={};seen=set()
    for corpus,root in [('arena-skin-review',E.parent),('fresh-board-review',E.parents[1])]:
        rows=json.loads((E/corpus/'private/frozen-reference.json').read_text())['rows']
        tot={};pair={}
        for r in rows:
            path=root/r['file'];digest=sha(path.read_bytes())
            if digest!=r['sha256'] or digest in seen:raise ValueError('invalid or duplicate source')
            seen.add(digest)
            with Image.open(path) as im:
                rgb=im.convert('RGB');sz=rgb.size;cs=locate(rgb,40)
                if not all(sha(rgb.crop(ref['xyxy']).tobytes())==ref['crop_sha256'] for ref in r['refs']):raise ValueError('changed crop')
                if not all(cs[:cap]==locate(rgb,cap) for cap in (8,16)):raise ValueError('unstable prefix')
            refs=[ref['xyxy'] for ref in r['refs']];v=dict(frames=1,reviewed_partial_boxes=len(refs),candidate_pool=len(cs))
            for cap in (8,16):
                base=[x['body_xyxy'] for x in cs[:cap]]
                routed=[x['body_xyxy'] for x in route(cs,sz,cap)]
                v[f'prefix{cap}']=count(base,refs);v[f'routed{cap}']=count(routed,refs);v[f'proposals_per_arm_cap{cap}']=len(base)
                pair.setdefault(str(cap),[]).append(v[f'routed{cap}']-v[f'prefix{cap}'])
            boxes=[x['body_xyxy'] for x in cs]
            for oracle in (None,'size','center'):
                v['pool_'+(oracle if oracle else 'unaltered')]=count(boxes,refs,oracle)
            for k,z in v.items():tot[k]=tot.get(k,0)+z
        summary[corpus]=dict(totals=tot,per_frame_paired_deltas=pair)
    return summary
if __name__=='__main__':print(json.dumps(run(),indent=2))
