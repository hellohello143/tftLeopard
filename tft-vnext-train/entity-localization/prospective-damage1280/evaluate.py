"""Prospective five independent source-file high-raster damage diagnostics."""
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
def cover(a,b):return max(0,min(a[2],b[2])-max(a[0],b[0]))*max(0,min(a[3],b[3])-max(a[1],b[1]))/max(1,(b[2]-b[0])*(b[3]-b[1]))
def iou(a,b):
    n=max(0,min(a[2],b[2])-max(a[0],b[0]))*max(0,min(a[3],b[3])-max(a[1],b[1]));return n/max(1,(a[2]-a[0])*(a[3]-a[1])+(b[2]-b[0])*(b[3]-b[1])-n)
def match(a,b):
    if not a or not b:return []
    q=np.array([[iou(x,y) for y in b] for x in a]);i,j=linear_sum_assignment((q>=.5)*(max(q.shape)+1+q),maximize=True);return [(int(u),int(v)) for u,v in zip(i,j) if q[u,v]>=.5]
def go(ref,source_dir,digest):
    assert sha(ref)==digest;d=json.loads((P/'private/protocol.json').read_text());assert all(sha(P/k)==v for k,v in d['code_sha256'].items());rows=json.loads(ref.read_text());reader=Reader();result={}
    assert {v['source_sha256'] for v in rows}=={v['sha256'] for v in d['rows']}
    for q in rows:
        p=source_dir/(q['source_group']+'.jpg');assert sha(p)==q['source_sha256'];g=q['damage'];lu=q['luna_independent'];vp=[0,0,*q['native_size']]
        key='non_damage_control' if g is None else 'single_row_portrait_occluded' if len(g['rows'])==1 else 'two_row_sparse' if len(g['rows'])==2 else 'six_row' if len(g['rows'])==6 else 'eight_row'
        a={};result[key]=a
        arms=['prior','repeat','gate'];st={k:dict(ms=[],rr=None) for k in arms}
        for rep in range(7):
            order=arms[rep%3:]+arms[:rep%3]
            for k in order:
                t=time.perf_counter()
                if k=='gate':z=gate(p.read_bytes(),vp);rr=z['rows']
                else:
                    with Image.open(p) as im:rr=prior(im) if k=='prior' else repeat(im,scene='damage_panel_visible',viewport=vp)
                dt=(time.perf_counter()-t)*1000;v=st[k]
                if rep:assert rr==v['rr'];v['ms'].append(dt)
                else:v['rr']=rr
        z=gate(p.read_bytes(),vp,reader,['Damage Dealt'])
        for k,v in st.items():
            rr=v['rr'];r0=dict(proposals=len(rr),geometry_p50_p95_ms=[round(float(x),1) for x in np.percentile(v['ms'],[50,95])]);a[k]=r0
            if k=='gate':r0.update(visual_candidate=z['pane_visual_candidate'],title_literal_corroborated=z['title_literal_corroborated'],withheld_rows=z['withheld_row_count'])
            if g is None:
                r0['wrong_scene_control']=True;continue
            cons=[x['value'] if x['value']==y['value'] else None for x,y in zip(g['rows'],lu['rows'])];r0['by_reviewer']={}
            for rn,refrows in [('root',g['rows']),('luna',lu['rows'])]:
                ii=match([r['row_bbox_xyxy'] for r in rr],[x['row_bbox'] for x in refrows]);res=dict(refs=len(refrows),readable_consensus_refs=sum(x is not None for x in cons),matches=len(ii),portrait_refs=len(refrows) if key!='single_row_portrait_occluded' else 0,portrait_contains80=0,numeric_matched_opportunities=0,number_exact=0,number_wrong=0,number_withheld=0);r0['by_reviewer'][rn]=res
                with Image.open(p) as im:
                    for i,j in ii:
                        r=rr[i]
                        if key!='single_row_portrait_occluded':res['portrait_contains80']+=cover(r['portrait_bbox_candidate'],refrows[j]['portrait_bbox'])>=.8
                        if cons[j] is None:continue
                        n=read_number(im,r['number_bbox_candidate'],reader);res['numeric_matched_opportunities']+=1;res['number_withheld' if n is None else 'number_exact' if n==cons[j] else 'number_wrong']+=1
    return dict(scope='Five genuinely new 1280×720 direct source previews from two creators, four independently reviewed visible damage panes (17 readable rows), one no-damage selected-detail panel negative. Original, repeat and structural gate frozen before source pixels/labels accessed; no post-Manute adjustment. Separate 1/2 sparse and 6/8 dense, single portrait occlusion excluded portrait score. Independent row geometries IoU>=.5, exact numeric candidates conditional on matched consensus rows; never canonical damage or portrait identities. Non-damage original/repeat forced as deliberate wrong-scene control; unknown verified scene must gate. Gate optional title corroboration measured separately. Geometry timing decode+proposals, no reader init/OCR. No 2560 or whole-game claim.',results=result)
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('ref',type=Path);p.add_argument('source_dir',type=Path);p.add_argument('--sha256',required=True);a=p.parse_args();print(json.dumps(go(a.ref,a.source_dir,a.sha256),indent=2))
