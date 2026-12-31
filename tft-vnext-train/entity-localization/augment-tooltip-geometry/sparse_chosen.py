"""Independent sparse chosen-list source; empty sockets are not records of selected augments."""
import argparse,json,hashlib,sys,time
from pathlib import Path
import numpy as np
from PIL import Image
from score import iou,containment
from evidence import locate
P=Path(__file__).resolve().parent;sys.path.insert(0,str(P.parents[1]/'pretrained-ocr'));from probe import Reader
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def go(ref,root,digest):
 assert sha(ref)==digest;f=json.loads((P/'private/freeze.json').read_text());assert all(sha(P/k)==v for k,v in f['code_sha256'].items());d=json.loads(ref.read_text());q=next(r for r in d if 'chosen_augment_list' in r);p=root/(q['source_group']+'.jpg');assert sha(p)==q['source_sha256'];g=q['chosen_augment_list'];lu=q['luna_independent'];reader=Reader();times=[]
 for n in range(7):
    t=time.perf_counter()
    with Image.open(p) as im:raw=locate(im)
    if n:times.append((time.perf_counter()-t)*1000)
 with Image.open(p) as im:r=locate(im,reader)
 out={}
 for rn,outer,ic,tx,name in [('root',g['outer'],g['visible_rows'][0]['icon'],g['visible_rows'][0]['title_bbox'],g['visible_rows'][0]['literal']),('luna',lu['augment_list_outer'],lu['icon_bbox'],lu['name_bbox'],lu['row_title'])]:
    ps=r['overlays'];idx=max(range(len(ps)),key=lambda i:iou(ps[i]['bbox_xyxy'],outer),default=None);z=dict(outer_matched=False,outer_iou=None,proposed_list_rows=0,visible_row_icon_contains80=False,visible_row_title_contains80=False,visible_row_exact_candidate=False,visible_row_wrong_candidate=False,visible_row_withheld=True,empty_socket_overlap_candidates=0,empty_socket_nonempty_text_candidates=0);out[rn]=z
    if idx is None:continue
    a=ps[idx];z['outer_iou']=round(iou(a['bbox_xyxy'],outer),3)
    if z['outer_iou']<.5:continue
    z['outer_matched']=True;rows=a.get('selected_list_rows_candidate',[]);z['proposed_list_rows']=len(rows)
    if rows:
        best=max(range(len(rows)),key=lambda i:containment(rows[i]['icon_bbox_candidate'],ic));p=rows[best];z['visible_row_icon_contains80']=containment(p['icon_bbox_candidate'],ic)>=.8;z['visible_row_title_contains80']=containment(p['text_bbox_candidate'],tx)>=.8;t=p['printed_name_evidence']['text_candidate'];z['visible_row_exact_candidate']=t is not None and t.casefold()==name.casefold();z['visible_row_wrong_candidate']=t is not None and not z['visible_row_exact_candidate'];z['visible_row_withheld']=t is None
        for i,v in enumerate(rows):
            if i==best:continue
            if any(containment(v['icon_bbox_candidate'],b)>=.5 for b in g['two_empty_visible_slots']):
                z['empty_socket_overlap_candidates']+=1;z['empty_socket_nonempty_text_candidates']+=v['printed_name_evidence']['text_candidate'] is not None
 return dict(scope='One previously authorized new1280 sparse selected augment list preview, one reviewed visible literal row and two empty socket shapes with lower decoration occlusion. Exact old frozen generic hover/list geometry and OCR, no postscore tuning. Two rater pixel bounds. Empty-looking socket candidates never infer selected augments, count, or choice made. Geometry decode p95 excludes OCR. No media, raw labels or state facts.',overlay_proposals=len(r['overlays']),by_reviewer=out,geometry_p50_p95_ms=[round(float(v),1) for v in np.percentile(times,[50,95])])
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('ref',type=Path);p.add_argument('source_dir',type=Path);p.add_argument('--sha256',required=True);a=p.parse_args();print(json.dumps(go(a.ref,a.source_dir,a.sha256),indent=2))
