import json,hashlib,time,sys
from pathlib import Path
import numpy as np
from PIL import Image
from scipy.optimize import linear_sum_assignment
from repeat_rows import locate
P=Path(__file__).resolve().parent;E=P.parent
sys.path.insert(0,str(E/'damage-trait-evidence'));from damage import locate as prior,read_number
sys.path.insert(0,str(E.parent/'pretrained-ocr'));from probe import Reader
def iou(a,b):
    n=max(0,min(a[2],b[2])-max(a[0],b[0]))*max(0,min(a[3],b[3])-max(a[1],b[1]));return n/max(1,(a[2]-a[0])*(a[3]-a[1])+(b[2]-b[0])*(b[3]-b[1])-n)
def match(a,b):
    if not a or not b:return []
    m=np.array([[iou(x,y) for y in b] for x in a]);i,j=linear_sum_assignment((m>=.5)*(max(m.shape)+1+m),maximize=True);return [(int(u),int(v)) for u,v in zip(i,j) if m[u,v]>=.5]
def go():
    d=json.loads((E/'damage-viewport/private/old-dev-reference.json').read_text());fz=json.loads((P/'private/freeze.json').read_text());assert hashlib.sha256((P/'repeat_rows.py').read_bytes()).hexdigest()==fz['code_sha256']['repeat_rows.py'];r=Reader();out={}
    for ref in d['rows']:
        p=E.parents[1]/ref['file'];assert hashlib.sha256(p.read_bytes()).hexdigest()==ref['sha256']
        with Image.open(p) as im:
            rgb=im.convert('RGB');assert all(hashlib.sha256(rgb.crop(q['xyxy']).tobytes()).hexdigest()==q['crop_sha256'] for q in ref['refs'])
        w=ref['size'][0];g=out.setdefault('old_'+str(w),{k:dict(frames=0,refs=0,props=0,matches=0,number_exact=0,number_wrong=0,number_withheld=0,ts=[]) for k in ['prior','repeat']})
        for rep in range(4):
            for arm in ['prior','repeat'][::1 if rep%2==0 else -1]:
                t=time.perf_counter()
                with Image.open(p) as im:r0=prior(im) if arm=='prior' else locate(im,scene='damage_panel_visible',viewport=[0,0,*im.size])
                dt=(time.perf_counter()-t)*1000;a=g[arm]
                if rep:a['ts'].append(dt);continue
                gt=[q['xyxy'] for q in ref['refs']];pairs=match([q['row_bbox_xyxy'] for q in r0],gt);a['matches']+=len(pairs);a['refs']+=len(gt);a['props']+=len(r0);a['frames']+=1
                if ref['numeric_refs']:
                    with Image.open(p) as im:
                        for i,j in pairs:
                            n=read_number(im,r0[i]['number_bbox_candidate'],r);a['number_withheld' if n is None else 'number_exact' if n==ref['numeric_refs'][j] else 'number_wrong']+=1
    for g in out.values():
        for a in g.values():
            ts=a.pop('ts');a.update(p50_ms=round(float(np.median(ts)),1),p95_ms=round(float(np.percentile(ts,95)),1),unmatched=a['props']-a['matches'],missed=a['refs']-a['matches'])
    neg=json.loads((P/'private/negative-controls.json').read_text())['rows'];cases=[]
    for q in neg:
        p=E.parents[1]/q['file'];assert hashlib.sha256(p.read_bytes()).hexdigest()==q['sha256']
        with Image.open(p) as im:
            assert locate(im)==[];cases.append(len(locate(im,scene='damage_panel_visible',viewport=[0,0,*im.size])))
    return dict(scope='Four old previously seen dev actual sidebar frames, two1280 and two640, broad row refs reviewed; old source numeric truth only one actual1280 source. New repeated-row model developed on these old scenes; not prospective accuracy. Matching one-to-one IoU>=.5. Ten prior old non-damage controls forced scene incorrectly to quantify ambiguity; normal unknown gate withholds all. No later genuine2560 test accessed or rescored. Geometry timing decode+candidate list, no OCR. No portrait identity or canonical damage stats.',results=out,forced_wrong_scene_controls=dict(frames=len(cases),frames_with_spurious_proposals=sum(v>0 for v in cases),total_spurious_proposals=sum(cases),correct_unknown_gate_count=0))
if __name__=='__main__':print(json.dumps(go(),indent=2))
