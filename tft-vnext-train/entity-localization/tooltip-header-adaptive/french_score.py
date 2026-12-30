import argparse,hashlib,json,time,sys
from pathlib import Path
from PIL import Image
import numpy as np
P=Path(__file__).resolve().parent
sys.path.insert(0,str(P.parent/'damage-trait-evidence'));from tooltips import locate
from evidence import strict_text,line_boxes
sys.path.insert(0,str(P.parents[1]/'pretrained-ocr'));from probe import Reader
from header import region,read
from compare import cover,iou,h
def go(ref,A,digest):
 d=json.loads(ref.read_text());assert h(ref)==digest
 freeze=json.loads((P/'private/freeze.json').read_text());assert all(h(P/k)==v for k,v in freeze['code_sha256'].items());src=A/d['source_file'];assert h(src)==d['source_sha256']
 g=d['tooltip'];r=Reader();wall=[]
 for rep in range(11):
  t=time.perf_counter()
  with Image.open(src) as im:ps=locate(im);aa=[region(im,p['panel_bbox_xyxy']) for p in ps]
  if rep:wall.append(1000*(time.perf_counter()-t))
 out={}
 with Image.open(src) as im:
  for pre in ('','luna_'):
   rn='root' if not pre else 'luna';idx=max(range(len(ps)),key=lambda j:iou(ps[j]['panel_bbox_xyxy'],g[pre+'outer_xyxy']),default=None)
   q=dict(outer_matched=False,outer_iou=None,methods={})
   out[rn]=q
   if idx is None:continue
   p=ps[idx];q['outer_iou']=round(iou(p['panel_bbox_xyxy'],g[pre+'outer_xyxy']),3)
   if q['outer_iou']<.5:continue
   q['outer_matched']=True;ad=aa[idx]
   for arm in ("fixed","adaptive"):
    hd=dict(icon_bbox_candidate=p['icon_bbox_candidate'],single_line_bbox_candidate=p['title_bbox_candidate']) if arm=='fixed' else ad['header']
    ft=dict(single_line_bbox_candidate=p['footer_text_region']) if arm=='fixed' else ad['footer']
    z=dict(header_candidate=hd is not None,footer_candidate=ft is not None,title_contains80=False,icon_contains80=False,title_exact=False,title_abstained=True,title_wrong_candidate=False,owner_footer_text_candidate=False,stat_exact_fragments=0,stat_reviewed_roi_coverage80=0);q['methods'][arm]=z
    if hd:
     z['title_contains80']=cover(hd['single_line_bbox_candidate'],g[pre+'title_xyxy'])>=.8;z['icon_contains80']=cover(hd['icon_bbox_candidate'],g[pre+'icon_xyxy'])>=.8
     st=strict_text(im.crop(hd['single_line_bbox_candidate']),r) if arm=='fixed' else read(im,hd['single_line_bbox_candidate'],r)
     z['title_exact']=st==g['title_printed'];z['title_abstained']=st is None;z['title_wrong_candidate']=st is not None and st!=g['title_printed']
    if ft:
     tt=strict_text(im.crop(ft['single_line_bbox_candidate']),r) if arm=='fixed' else read(im,ft['single_line_bbox_candidate'],r);z['owner_footer_text_candidate']=tt is not None
    # Same frozen body-lines detector in both arms. Compare only exact visible printed fragments.
    bs=line_boxes(im,p['body_text_region']);txt=[strict_text(im.crop(b),r) for b in bs[:16]]
    for field in [g['visible_stat_text'],g['visible_description_fragment']]:
     z['stat_exact_fragments']+=field in txt
    for k in ['luna_upper_stat_xyxy','luna_second_stat_xyxy']:
     if k in g:z['stat_reviewed_roi_coverage80']+=any(cover(bb,g[k])>=.8 for bb in bs)
 oracle={}
 with Image.open(src) as im:
  for rn,pre in [('root',''),('luna','luna_')]:
   manual=g[pre+'outer_xyxy'];ad=region(im,manual);hd=ad['header'];ft=ad['footer'];q=dict(header_candidate=hd is not None,footer_candidate=ft is not None,title_exact=False,title_abstained=True,title_wrong_candidate=False,icon_contains80=False,title_contains80=False)
   if hd:
    q['icon_contains80']=cover(hd['icon_bbox_candidate'],g[pre+'icon_xyxy'])>=.8
    q['title_contains80']=cover(hd['single_line_bbox_candidate'],g[pre+'title_xyxy'])>=.8
    st=read(im,hd['single_line_bbox_candidate'],r);q['title_exact']=st==g['title_printed'];q['title_abstained']=st is None;q['title_wrong_candidate']=st is not None and st!=g['title_printed']
   oracle[rn]=q
 return dict(oracle_scope='Separate diagnostic given the reviewer-supplied outer box, not automatic extraction, no detector promotion.',oracle_adaptive=oracle,scope='One independent French item-tooltip still, partially obscured, two independent geometry raters, approved source hash. Frozen generic panel and adaptive candidate algorithms unchanged. Exact accent-sensitive printed title; exact stat fragments only. No visible owner established; any lower text remains untrusted, never interpreted as holder. Geometry wall-clock file decode+all panels+adaptive geometry, no OCR startup/read. No raw reference text or media.',panel_count=len(ps),by_reviewer=out,decode_and_adaptive_geometry_p50_p95_ms=[round(float(x),2) for x in np.percentile(wall,[50,95])])
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('reference',type=Path);p.add_argument('source_dir',type=Path);p.add_argument('--sha256',required=True);a=p.parse_args();print(json.dumps(go(a.reference,a.source_dir,a.sha256),indent=2))
