"""Existing detector vs exact viewport wrapper on old dev and generated derivatives."""
import argparse,hashlib,io,json,sys,time
from pathlib import Path
import numpy as np
from scipy.optimize import linear_sum_assignment
from PIL import Image
from viewport_damage import run,locate,P
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def iou(a,b):
    z=max(0,min(a[2],b[2])-max(a[0],b[0]))*max(0,min(a[3],b[3])-max(a[1],b[1]));return z/max(1,(a[2]-a[0])*(a[3]-a[1])+(b[2]-b[0])*(b[3]-b[1])-z)
def match(a,b):
    if not a or not b:return []
    x=np.array([[iou(u,v) for v in b] for u in a]);i,j=linear_sum_assignment((x>=.5)*(max(x.shape)+1+x),maximize=True);return [(int(u),int(v)) for u,v in zip(i,j) if x[u,v]>=.5]
def go():
    S=Path(__file__).resolve().parent;d=json.loads((S/'private/old-dev-reference.json').read_text());freeze=json.loads((S/'private/freeze.json').read_text());assert all(sha(S/k)==v for k,v in freeze['code_sha256'].items())
    sys.path.insert(0,str(P.parent/'pretrained-ocr'));from probe import Reader
    reader=Reader();agg={};box_keys=['row_bbox_xyxy','number_bbox_candidate','bar_color_bbox','portrait_bbox_candidate'];all_equal=0;total_cases=0
    for r in d['rows']:
        p=P.parents[1]/r['file'];raw=p.read_bytes();assert sha(p)==r['sha256']
        with Image.open(p) as im:
            orig=im.convert('RGB');assert all(hashlib.sha256(orig.crop(v['xyxy']).tobytes()).hexdigest()==v['crop_sha256'] for v in r['refs'])
        ow,oh=orig.size
        for target in [640,1280,1920,2560]:
            h=target*9//16;s=target/ow
            if target==ow:img=orig;b=raw;group=f'actual_{ow}'
            else:
                img=orig.resize((target,h),Image.Resampling.BILINEAR);x=io.BytesIO();img.save(x,format='PNG');b=x.getvalue();group=f'derived_{ow}_to_{target}'
            z=agg.setdefault(group,dict(frames=0,reference_rows=0,direct_proposals=0,wrapper_proposals=0,direct_matches=0,wrapper_matches=0,complete_box_parity_frames=0,number_exact=0,number_withheld=0,number_wrong_candidate=0,direct_geometry_ms=[],wrapper_geometry_ms=[]))
            for rep in range(3):
                t=time.perf_counter()
                with Image.open(io.BytesIO(b)) as im:legacy=locate(im)
                t1=(time.perf_counter()-t)*1000;t=time.perf_counter();q=run(b,'damage_panel_visible',[0,0,target,h]);json.dumps(q,allow_nan=False);t2=(time.perf_counter()-t)*1000
                if rep:z['direct_geometry_ms'].append(t1);z['wrapper_geometry_ms'].append(t2)
            # Full-frame legacy and wrapper must be exact geometry twins, not claimed improved recognition.
            v=q['candidates'];same=len(legacy)==len(v) and all(all(a[k]==b[k] for k in box_keys) for a,b in zip(legacy,v));assert same,(group,legacy[:1],v[:1]);all_equal+=same;total_cases+=1
            gt=[x['xyxy'] for x in r['refs']];dr=[[x/s for x in n['row_bbox_xyxy']] for n in legacy];wr=[[x/s for x in n['row_bbox_xyxy']] for n in v];pairs=match(wr,gt)
            z['frames']+=1;z['reference_rows']+=len(gt);z['direct_proposals']+=len(legacy);z['wrapper_proposals']+=len(v);z['direct_matches']+=len(match(dr,gt));z['wrapper_matches']+=len(pairs);z['complete_box_parity_frames']+=same
            if r['numeric_refs']:
                with Image.open(io.BytesIO(b)) as im:rr=run(b,'damage_panel_visible',[0,0,target,h],reader=reader)
                for i,j in pairs:
                    read=rr['candidates'][i]['candidate_numeric_literal'];z['number_withheld' if read is None else 'number_exact' if read==r['numeric_refs'][j] else 'number_wrong_candidate']+=1
    for z in agg.values():
        for k in ('direct_geometry_ms','wrapper_geometry_ms'):
            ts=z.pop(k);z[k+'_p50_p95']=[round(float(v),1) for v in np.percentile(ts,[50,95])]
    return dict(scope='Four previously seen old actual source damage panels (two1280,two640), source hashes/crop labels verified, plus generated bilinear PNG resizes to 640/1280/1920/2560 from same original. No new 2560 semantic test. Every direct full-frame frozen damage rectangle equals exact wrapper projection across all sizes. No layout threshold altered. Broad row IoU>=.5, original exact numeric truth only for one prior seen source. Text candidate read from original resized raster not confirmed game damage. Direct timing decode+geometry vs wrapper read bytes/hash/decode/geometry+JSON and crop hash; different overhead. No identity/owner/occupancy.',complete_geometry_parity_cases=all_equal,total_cases=total_cases,results=agg)
if __name__=='__main__':print(json.dumps(go(),indent=2))
