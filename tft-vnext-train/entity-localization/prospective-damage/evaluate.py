"""Prospective same-creator Spanish damage layout: separate pane geometry and consensus numbers."""
import argparse,hashlib,json,sys,time
from pathlib import Path
import numpy as np
from scipy.optimize import linear_sum_assignment
from PIL import Image
P=Path(__file__).resolve().parent;E=P.parent
sys.path.insert(0,str(E/'damage-row-repeat'));from repeat_rows import locate as repeat
sys.path.insert(0,str(E/'damage-trait-evidence'));from damage import locate as prior,read_number
sys.path.insert(0,str(E/'damage-pane-gate'));from gate import run as gate
sys.path.insert(0,str(E.parent/'pretrained-ocr'));from probe import Reader
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def cover(a,b):
    return max(0,min(a[2],b[2])-max(a[0],b[0]))*max(0,min(a[3],b[3])-max(a[1],b[1]))/max(1,(b[2]-b[0])*(b[3]-b[1]))
def iou(a,b):
    x=max(0,min(a[2],b[2])-max(a[0],b[0]));y=max(0,min(a[3],b[3])-max(a[1],b[1]));n=x*y;return n/max(1,(a[2]-a[0])*(a[3]-a[1])+(b[2]-b[0])*(b[3]-b[1])-n)
def pairs(a,b):
    if not a or not b:return []
    q=np.array([[iou(x,y) for y in b] for x in a]);i,j=linear_sum_assignment((q>=.5)*(max(q.shape)+1+q),maximize=True);return [(int(u),int(v)) for u,v in zip(i,j) if q[u,v]>=.5]
def go(ref,source_dir,digest):
    assert sha(ref)==digest;d=json.loads((P/'private/protocol.json').read_text());assert all(sha(P/k)==v for k,v in d['predictor_sha'].items())
    rows=json.loads(ref.read_text());reader=Reader();results={}
    assert {v['source_sha256'] for v in rows}=={v['sha256'] for v in d['rows']}
    for q in rows:
        p=source_dir/(q['source_group']+'.jpg');assert sha(p)==q['source_sha256'];g=q['damage'];lu=q['luna_independent'];isdouble='left_rows' in g;key='double_pane' if isdouble else 'single_pane';out={};results[key]=out
        panes=['left_rows','right_rows'] if isdouble else ['rows'];cons={}
        for pn in panes:
            cons[pn]=[r['value'] if r['value'] is not None and r['value']==l['value'] else None for r,l in zip(g[pn],lu[pn])]
        # No automatic viewport calibration implied, full 640 source UI comparison only.
        vp=[0,0,640,360];state={k:dict(ms=[],rows=None) for k in ['prior','repeat','structural_gate']}
        for rep in range(7):
            order=list(state);order=order[rep%3:]+order[:rep%3]
            for arm in order:
                t=time.perf_counter();data=p.read_bytes()
                if arm=='structural_gate':z=gate(data,vp);rr=z['rows']
                else:
                    with Image.open(p) as im:rr=prior(im) if arm=='prior' else repeat(im,scene='damage_panel_visible',viewport=vp)
                dt=(time.perf_counter()-t)*1000;a=state[arm]
                if rep:assert a['rows']==rr;a['ms'].append(dt)
                else:a['rows']=rr
        gate_extra=gate(p.read_bytes(),vp,reader,['Daño infligido'])
        for arm,a in state.items():
            rr=a['rows'];res=dict(total_proposals=len(rr),geometry_ms_p50_p95=[round(float(x),1) for x in np.percentile(a['ms'],[50,95])],by_reviewer={});out[arm]=res
            if arm=='structural_gate':res.update(visual_candidate=gate_extra['pane_visual_candidate'],title_literal_corroborated=gate_extra['title_literal_corroborated'],withheld_rows=gate_extra['withheld_row_count'])
            for name,rv in [('root',g),('luna',lu)]:
                # One assignment across all panes so one prediction cannot count twice.
                refs=[(pane,i,row) for pane in panes for i,row in enumerate(rv[pane])]
                mm=pairs([v['row_bbox_xyxy'] for v in rr],[v[2]['row_bbox'] for v in refs]);a2={pn:dict(geometry_refs=len(g[pn]),numeric_consensus_refs=sum(v is not None for v in cons[pn]),matches=0,portrait_contains80=0,matched_numeric_opportunities=0,printed_exact=0,printed_wrong_candidate=0,printed_withheld=0) for pn in panes}
                with Image.open(p) as im:
                    for i,j in mm:
                        pane,k,tgt=refs[j];s=a2[pane];s['matches']+=1;s['portrait_contains80']+=cover(rr[i]['portrait_bbox_candidate'],tgt['portrait_bbox'])>=.8
                        truth=cons[pane][k]
                        if truth is None:continue
                        v=read_number(im,rr[i]['number_bbox_candidate'],reader);s['matched_numeric_opportunities']+=1;s['printed_withheld' if v is None else 'printed_exact' if v==truth else 'printed_wrong_candidate']+=1
                res['by_reviewer'][name]=a2
            res['unmatched_proposals_vs_root']=len(rr)-sum(pane['matches'] for pane in res['by_reviewer']['root'].values())
    return dict(scope='Prospective genuine two 640 Spanish VOD stills, same creator/2 source clips. Both damage panels scene externally supplied, single and double-pane layouts separated. No evidence of exact game viewport mapping needed for this full source UI region comparison. Frozen original, repeat, structural gate untouched. Two independent row geometry raters; one-to-one IoU>=.5 across both columns (no double counting), exact numeric only where both raters agreed (17/18 double,9/9 single). Printed damage candidate never canonical stat, portrait identity not inferred incl final sword-like icon. Full read+decode+candidate geometry p95 separate from number OCR; gate optional exact Spanish title corroboration measured outside timing. No 1280/2560 claims, no score on held earlier 2560. No raw source rows.',results=results)
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('reference',type=Path);p.add_argument('source_dir',type=Path);p.add_argument('--sha256',required=True);a=p.parse_args();print(json.dumps(go(a.reference,a.source_dir,a.sha256),indent=2))
