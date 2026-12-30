"""Separate Spanish and English high-resolution tooltip/damage diagnostics."""
import argparse,hashlib,json,sys,time,re
from pathlib import Path
import numpy as np
from scipy.optimize import linear_sum_assignment
from PIL import Image
from footer import locate as foot,read as foot_read
P=Path(__file__).resolve().parent
sys.path.insert(0,str(P.parent/'damage-trait-evidence'));from tooltips import locate
from damage import locate as damage,read_number
from evidence import strict_text,line_boxes
sys.path.insert(0,str(P.parent/'tooltip-header-adaptive'));from header import region,read
sys.path.insert(0,str(P.parents[1]/'pretrained-ocr'));from probe import Reader
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def cover(a,b):
    if not a or not b:return 0
    return max(0,min(a[2],b[2])-max(a[0],b[0]))*max(0,min(a[3],b[3])-max(a[1],b[1]))/max(1,(b[2]-b[0])*(b[3]-b[1]))
def iou(a,b):
    n=cover(a,b)*(b[2]-b[0])*(b[3]-b[1]);return n/max(1,(a[2]-a[0])*(a[3]-a[1])+(b[2]-b[0])*(b[3]-b[1])-n)
def match(a,b):
    if not a or not b:return []
    q=np.array([[iou(x,y) for y in b] for x in a]);i,j=linear_sum_assignment((q>=.5)*(max(q.shape)+1+q),maximize=True);return [(int(u),int(v)) for u,v in zip(i,j) if q[u,v]>=.5]
def stat(x,truth):return 'withheld' if x is None else 'exact' if x==truth else 'wrong_candidate'
def header(im,g,box,reader,icon_ref,title_ref):
    ad=region(im,box);hd=ad['header'];ft=foot(im,box)
    title=read(im,hd['single_line_bbox_candidate'],reader) if hd else None
    text=foot_read(im,ft['literal_bbox_candidate'],reader) if ft else None
    return dict(title_contains80=bool(hd and title_ref and cover(hd['single_line_bbox_candidate'],title_ref)>=.8),icon_contains80=bool(hd and icon_ref and cover(hd['icon_bbox_candidate'],icon_ref)>=.8),title_candidate=stat(title,g['title']),footer_header_candidate=bool(ft),footer_literal_candidate=stat(text,g['footer_literal']),footer_icon_contains80=bool(ft and g.get('footer_portrait') and cover(ft['icon_bbox_candidate'],g['footer_portrait'])>=.8),footer_relation='unknown',ownership=None,consumable_target=None,selected_header_pips=None,world_body=None)
def go(ref,root,digest):
    assert sha(ref)==digest;freeze=json.loads((P/'private/forward-protocol.json').read_text());assert all(sha(P/k)==v for k,v in freeze['code_sha256'].items());rows=json.loads(ref.read_text());reader=Reader();out={}
    # Exactly the two explicitly authorized tooltip-bearing sources; third panel belongs separate lane.
    rs=[q for q in rows if 'tooltip' in q]
    assert len(rs)==2
    for q in rs:
        f=root/(q['source_group']+'.jpg');assert sha(f)==q['source_sha256'];g=q['tooltip'];lu=q['luna_independent'];w,h=q['native_size'];perf={'auto_tooltip_geometry':[],'damage_geometry':[]}
        for j in range(7):
            t=time.perf_counter()
            with Image.open(f) as im:ps=locate(im);full=[(region(im,p['panel_bbox_xyxy']),foot(im,p['panel_bbox_xyxy'])) for p in ps]
            if j:perf['auto_tooltip_geometry'].append((time.perf_counter()-t)*1000)
            t=time.perf_counter()
            with Image.open(f) as im:dr=damage(im)
            if j:perf['damage_geometry'].append((time.perf_counter()-t)*1000)
        a=dict(raster=[w,h],automatic_panel_count=len(ps),by_reviewer={})
        out['spanish1280' if w==1280 else 'english2560']=a
        with Image.open(f) as im:
            for rn,box,icon_ref,title_ref in [('root',g['outer'],g.get('icon_bbox'),g['title_bbox']),('luna',lu.get('tooltip_outer',lu.get('outer')),lu.get('icon'),lu['title_bbox'])]:
                z=dict(outer_matched=False,outer_iou=None,automatic={},oracle={});a['by_reviewer'][rn]=z
                idx=max(range(len(ps)),key=lambda i:iou(ps[i]['panel_bbox_xyxy'],box),default=None)
                if idx is not None:
                    v=ps[idx];z['outer_iou']=round(iou(v['panel_bbox_xyxy'],box),3)
                    if z['outer_iou']>=.5:
                        z['outer_matched']=True
                        z['automatic']['adaptive_with_new_footer']=header(im,g,v['panel_bbox_xyxy'],reader,icon_ref,title_ref)
                        text=strict_text(im.crop(v['title_bbox_candidate']),reader);footer_text=strict_text(im.crop(v['footer_text_region']),reader)
                        z['automatic']['fixed']=dict(title_contains80=cover(v['title_bbox_candidate'],title_ref)>=.8,icon_contains80=bool(icon_ref and cover(v['icon_bbox_candidate'],icon_ref)>=.8),title_candidate=stat(text,g['title']),footer_literal_candidate=stat(footer_text,g['footer_literal']),footer_relation='unknown',owner=None)
                z['oracle']=header(im,g,box,reader,icon_ref,title_ref)
            if 'damage' in q:
                gg=q['damage'];root_refs=[[b[0],b[1],gg['outer'][2],b[3]] for b in gg['row_portraits']];a['damage']=dict(reference_count=len(gg['values']),proposals=len(dr),reviewers={})
                for rn,gt in [('root_portrait_tight_envelope',root_refs),('luna_row_outer',lu['damage_rows'])]:
                    ii=match([v['row_bbox_xyxy'] for v in dr],gt);z=dict(matches=len(ii),printed_exact=0,printed_wrong_candidate=0,printed_abstained=0,portrait_contains80=0)
                    for i,j in ii:
                        n=read_number(im,dr[i]['number_bbox_candidate'],reader)
                        z['printed_abstained' if n is None else 'printed_exact' if n==gg['values'][j] else 'printed_wrong_candidate']+=1
                        z['portrait_contains80']+=cover(dr[i]['portrait_bbox_candidate'],gg['row_portraits'][j])>=.8
                    a['damage']['reviewers'][rn]=z
            a['geometry_decode_p50_p95_ms']={k:[round(float(x),1) for x in np.percentile(v,[50,95])] for k,v in perf.items()}
    return dict(scope='Authorized Spanish 1280 and English 2560 source previews with two blind manual agent reviews. English frame previously viewed for independent body geometry; incidental tooltip/damage pixels visible, but no semantic label consultation or tuning. Spanish pixels unseen before freeze. Existing generic spatial and adaptive title/number rules unchanged; new delimiter-footer rule frozen before independent truth. Outer bbox IoU≥.5, icon/title containment ≥80%; exact case/accents. Oracle separately given reviewer panel. Footer literal context never interpreted as selected header pips, actual equipped ownership or body identity. Recipe instruction is not an owner. Damage rows no champion identities. Timing decode+geometry, not OCR. No raw labels/media.',results=out)
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('reference',type=Path);p.add_argument('source_root',type=Path);p.add_argument('--sha256',required=True);a=p.parse_args();print(json.dumps(go(a.reference,a.source_root,a.sha256),indent=2))
