"""Separate prospective four creator 640 title-gate diagnostic."""
import argparse,hashlib,json,sys,time
from pathlib import Path
from PIL import Image
import numpy as np
from scipy.optimize import linear_sum_assignment
from title_gate import run as auto,P,norm
from repeat_rows import locate as repeat
sys.path.insert(0,str(P/'damage-trait-evidence'));from damage import read_number
sys.path.insert(0,str(P.parent/'pretrained-ocr'));from probe import Reader
S=Path(__file__).resolve().parent
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def iou(a,b):
 n=max(0,min(a[2],b[2])-max(a[0],b[0]))*max(0,min(a[3],b[3])-max(a[1],b[1]));return n/max(1,(a[2]-a[0])*(a[3]-a[1])+(b[2]-b[0])*(b[3]-b[1])-n)
def match(a,b):
 if not a or not b:return []
 q=np.array([[iou(x,y) for y in b] for x in a]);i,j=linear_sum_assignment((q>=.5)*(max(q.shape)+1+q),maximize=True);return [(int(u),int(v)) for u,v in zip(i,j) if q[u,v]>=.5]
def go(ref,root,digest):
 assert sha(ref)==digest;f=json.loads((S/'private/freeze.json').read_text());assert all(sha(S/k)==v for k,v in f['code_sha256'].items());d=json.loads(ref.read_text());reader=Reader();result={};neg=[];timing={'positive_auto':[],'negative_auto':[],'positive_caller':[]}
 for row in d:
    p=root/(row['source_group']+'.jpg');assert sha(p)==row['source_sha256'];vp=[0,0,*row['native_size']];g=row.get('damage');lu=row['luna_independent'];base=None
    for j in range(7):
        t=time.perf_counter();r=auto(p.read_bytes(),vp,reader,['Damage Dealt']);encoded=json.dumps(r,allow_nan=False);dt=(time.perf_counter()-t)*1000
        if j:assert base==encoded;timing['positive_auto' if g else 'negative_auto'].append(dt)
        else:base=encoded
    if not g:
        neg.append(dict(auto_candidate=r['damage_pane_candidate'],auto_rows=len(r['row_candidates']),literal_present=r['title_evidence']['title_candidate'] is not None))
        continue
    result['title_exact_candidate']=r['title_evidence']['title_candidate'] is not None and norm(r['title_evidence']['title_candidate'])==norm(g['title']);result['title_abstained']=r['title_evidence']['title_candidate'] is None;result['auto_called_repeat']=r['damage_pane_candidate'];result['title_checked_line_count']=r['title_evidence']['checked'];a=None
    for j in range(7):
        t=time.perf_counter()
        with Image.open(p) as im:rr=repeat(im,scene='damage_panel_visible',viewport=vp)
        dt=(time.perf_counter()-t)*1000
        if j:assert a==rr;timing['positive_caller'].append(dt)
        else:a=rr
    for k,rr in [('auto_gate_rows',r['row_candidates']),('caller_verified_rows',a)]:
        out=dict(proposals=len(rr),by_reviewer={})
        for n,refs in [('root',g['rows']),('luna',lu['rows'])]:
            ii=match([v['row_bbox_xyxy'] for v in rr],[v['row_bbox'] for v in refs]);z=dict(matches=len(ii),refs=len(refs),number_exact=0,number_wrong_candidate=0,number_withheld=0)
            with Image.open(p) as im:
                for i,j in ii:
                    assert g['rows'][j]['value']==lu['rows'][j]['value'];v=read_number(im,rr[i]['number_bbox_candidate'],reader);z['number_withheld' if v is None else 'number_exact' if v==refs[j]['value'] else 'number_wrong_candidate']+=1
            out['by_reviewer'][n]=z
        result[k]=out
 return dict(scope='Prospective four new actual 640×360 source previews/four distinct creators, one independently reviewed English title + four damage rows, three real no-damage controls. Exact independent title gate frozen before any images/labels. No fallback row if title not recognized. Caller-verified repeat separate on positive only, no scene claim or numeric fact admitted. Numeric exact agreement only for matched independent reviewer row. Automatic path timings file→hash/decode→title OCR→rows conditional, exclude numeric OCR; caller path decode+row geometry alone. 6 warm calls each. No source media or raw labels.',positive=result,negative_controls=dict(frames=len(neg),auto_called=sum(q['auto_candidate'] for q in neg),any_literal=sum(q['literal_present'] for q in neg),row_proposals=sum(q['auto_rows'] for q in neg)),timing_p50_p95_ms={k:[round(float(x),1) for x in np.percentile(v,[50,95])] for k,v in timing.items()})
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('ref',type=Path);p.add_argument('source_dir',type=Path);p.add_argument('--sha256',required=True);a=p.parse_args();print(json.dumps(go(a.ref,a.source_dir,a.sha256),indent=2))
