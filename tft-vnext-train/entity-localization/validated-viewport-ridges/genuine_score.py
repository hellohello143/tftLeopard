import hashlib,json,time,argparse
from pathlib import Path
import numpy as np
from scipy.optimize import linear_sum_assignment
from PIL import Image
from viewport import run
P=Path(__file__).resolve().parent
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def iou(a,b):
    x=max(0,min(a[2],b[2])-max(a[0],b[0]));y=max(0,min(a[3],b[3])-max(a[1],b[1]));n=x*y;return n/max(1,(a[2]-a[0])*(a[3]-a[1])+(b[2]-b[0])*(b[3]-b[1])-n)
def match(b,g):
    if not b or not g:return []
    q=np.array([[iou(x,y) for y in g] for x in b]);i,j=linear_sum_assignment((q>=.5)*(max(q.shape)+1+q),maximize=True);return [(int(u),int(v)) for u,v in zip(i,j) if q[u,v]>=.5]
def go(f,root):
    d=json.loads(f.read_text());freeze=json.loads((P/'private/freeze.json').read_text());assert all(sha(P/k)==v for k,v in freeze['code_sha256'].items());src=root/d['file'];assert sha(src)==d['sha256']
    with Image.open(src) as im:
        rgb=im.convert('RGB');assert all(hashlib.sha256(rgb.crop(q['xyxy']).tobytes()).hexdigest()==q['crop_sha256'] for q in d['refs'])
    refs=d['refs'];gt=[v['xyxy'] for v in refs];out={};arms=[('unmasked',[]),('caller_occlusion_withholding',d['occlusions'])];state={a:dict(ms=[],data=None) for a,_ in arms}
    for rep in range(9):
        for arm,mask in arms[::1 if rep%2==0 else -1]:
            t=time.perf_counter();v=run(src.read_bytes(),'board_verified',d['viewport'],mask);encoded=json.dumps(v,allow_nan=False);dt=(time.perf_counter()-t)*1000
            q=state[arm]
            if rep:assert q['data']==encoded;q['ms'].append(dt)
            else:q['data']=encoded
    for arm,q in state.items():
        v=json.loads(q['data']);ms=q['ms'];boxes=[z['bbox_xyxy_px'] for z in v['candidates']];ii=match(boxes,gt);withheld=[z['bbox_xyxy_px'] for z in v['withheld_candidate_regions']]
        ds=[float(np.hypot((boxes[u][0]+boxes[u][2])/2-refs[z]['reviewed_contact_xy'][0],boxes[u][3]-1-refs[z]['reviewed_contact_xy'][1])) for u,z in ii if refs[z].get('reviewed_contact_xy')]
        out[arm]=dict(candidates=len(boxes),matches=len(ii),refs=len(gt),missed=len(gt)-len(ii),unmatched=len(boxes)-len(ii),withheld=len(withheld),withheld_box_matches=len(match(withheld,gt)),contact_matched_count=len(ds),contact_median_source_px=round(float(np.median(ds)),1) if ds else None,full_path_p50_ms=round(float(np.median(ms)),1),full_path_p95_ms=round(float(np.percentile(ms,95)),1),timed_calls=len(ms),state_write=False)
    return dict(scope='One genuine 2560×1440 source preview, separately verified full-frame game viewport and caller-supplied opaque/chat mask rectangles. Independent source-only six selected visible field bodies, no bench absence, all outside occlusion; exact reference crop hashes verified. Same frozen viewport route unmasked and occlusion withholding, one-to-one IoU>=.5, conditional matched native contact residual. Complete local file-read→SHA→decode→geometry→JSON timing, 8 postwarm interleaved calls per arm; not full model, representative accuracy or native capture guarantee. No hidden occupancy, identity, item, or cell claims.',reference_sha256=sha(f),results=out)
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('manifest',type=Path);p.add_argument('source_root',type=Path);a=p.parse_args();print(json.dumps(go(a.manifest,a.source_root),indent=2))
