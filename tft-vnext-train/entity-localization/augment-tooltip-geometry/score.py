"""Aggregate evaluation against explicitly authorized local source annotations."""
import argparse,hashlib,json,time
from pathlib import Path
import numpy as np
from scipy.optimize import linear_sum_assignment
from PIL import Image
import choices as v1,choices_v2 as v2,hover
from evidence import crop_read
def iou(a,b):
    x=max(0,min(a[2],b[2])-max(a[0],b[0]));y=max(0,min(a[3],b[3])-max(a[1],b[1])); inter=x*y;tot=(a[2]-a[0])*(a[3]-a[1])+(b[2]-b[0])*(b[3]-b[1])-inter;return inter/max(1,tot)
def assignments(cand,refs):
    if not cand or not refs:return []
    a=np.array([[iou(x,y) for y in refs] for x in cand]);i,j=linear_sum_assignment((a>=.5)*(max(a.shape)+1+a),maximize=True);return [(int(u),int(v)) for u,v in zip(i,j) if a[u,v]>=.5]
def containment(candidate,reference):
    l,t,r,b=candidate;L,T,R,B=reference
    return max(0,min(r,R)-max(l,L))*max(0,min(b,B)-max(t,T))/max((R-L)*(B-T),1)
def check_freeze():
    p=Path(__file__).resolve().parent
    for name in ['freeze','freeze-v2']:
        e=json.loads((p/f'private/{name}.json').read_text())
        for file,sha in e['code_sha256'].items():assert hashlib.sha256((p/file).read_bytes()).hexdigest()==sha
def counts():return dict(frames=0,regions=0,candidates=0,matches=0,icon_reference_count=0,icon_region_contains80=0,title_reference_count=0,title_region_contains80=0,ocr_attempted=0,ocr_exact=0,ocr_wrong_candidate=0,ocr_abstained=0,ts=[])
def score(rows,root,reader):
    report={a:counts() for a in ['connected_choice','symmetric_choice','dark_overlay']}
    for q in rows:
        src=root/q['file'];assert hashlib.sha256(src.read_bytes()).hexdigest()==q['sha256']
        for arm,fn in [('connected_choice',v1.locate),('symmetric_choice',v2.locate),('dark_overlay',hover.locate)]:
            expected=q['overlays'] if arm=='dark_overlay' else q['cards']
            a=report[arm];a['frames']+=1;a['regions']+=len(expected)
            for j in range(4):
                t=time.perf_counter()
                with Image.open(src) as im:r=fn(im)
                dt=(time.perf_counter()-t)*1000
                if j:a['ts'].append(dt)
            bkey='bbox_xyxy' if arm=='dark_overlay' else 'card_bbox_xyxy'
            b=[v[bkey] for v in r];matches=assignments(b,[v['bbox'] for v in expected]);a['matches']+=len(matches);a['candidates']+=len(r)
            for u,j in matches:
                pred,ref=r[u],expected[j];ik='icon_candidate' if arm=='dark_overlay' else 'icon_bbox_candidate';tk='header_candidate' if arm=='dark_overlay' else 'name_strip_candidate'
                if ref.get('icon_bbox'):
                    a['icon_reference_count']+=1;a['icon_region_contains80']+=containment(pred[ik],ref['icon_bbox'])>=.8
                if ref.get('title_bbox'):
                    a['title_reference_count']+=1;a['title_region_contains80']+=containment(pred[tk],ref['title_bbox'])>=.8
                if reader is not None and ref.get('text'):
                    with Image.open(src) as im:o=crop_read(im,pred[tk],reader)['text_candidate']
                    a['ocr_attempted']+=1
                    if o is None:a['ocr_abstained']+=1
                    elif ' '.join(o.casefold().split())==' '.join(ref['text'].casefold().split()):a['ocr_exact']+=1
                    else:a['ocr_wrong_candidate']+=1
    for a in report.values():
        ts=a.pop('ts');a.update(missed=a['regions']-a['matches'],unmatched=a['candidates']-a['matches'],geometry_p50_ms=round(float(np.median(ts)),1),geometry_p95_ms=round(float(np.percentile(ts,95)),1),timed_calls=len(ts))
    return dict(scope='One-to-one outer geometry IoU>=0.50; optional icon/title containment counts conditional on matched outer regions only; text is an unadmitted two-view OCR candidate even if exact. No canonical item or augmentation identities, scene state, rank or holder inferred. Geometry timing excludes OCR and model startup. Two or fewer source groups are diagnostic only. No source rows public.',arms=report)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('manifest',type=Path);p.add_argument('root',type=Path);p.add_argument('--ocr',action='store_true');a=p.parse_args();reader=None
    if a.ocr:
        import sys
        sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'pretrained-ocr'));from probe import Reader;reader=Reader()
    check_freeze();print(json.dumps(score(json.loads(a.manifest.read_text())['rows'],a.root,reader),indent=2))
