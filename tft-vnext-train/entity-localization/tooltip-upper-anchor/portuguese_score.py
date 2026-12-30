import argparse,hashlib,json,time,sys,re
from pathlib import Path
import numpy as np
from PIL import Image
from upper import locate as partial
P=Path(__file__).resolve().parent
sys.path.insert(0,str(P.parent/'damage-trait-evidence'));from tooltips import locate
from evidence import strict_text,line_boxes
sys.path.insert(0,str(P.parent/'tooltip-header-adaptive'));from header import region,read
sys.path.insert(0,str(P.parents[1]/'pretrained-ocr'));from probe import Reader
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def cover(a,b):
    if not a or not b:return 0
    return max(0,min(a[2],b[2])-max(a[0],b[0]))*max(0,min(a[3],b[3])-max(a[1],b[1]))/max(1,(b[2]-b[0])*(b[3]-b[1]))
def iou(a,b):
    z=cover(a,b)*(b[2]-b[0])*(b[3]-b[1]);return z/max(1,(a[2]-a[0])*(a[3]-a[1])+(b[2]-b[0])*(b[3]-b[1])-z)
def output(st,truth,target=None):
    if st is None:return 'withheld'
    return 'exact' if st==truth else 'exact_title_plus_other_text' if st.startswith(truth) else 'wrong_candidate'
def go(ref,root,digest):
    assert sha(ref)==digest
    for folder in [P,P.parent/'tooltip-header-adaptive',P.parent/'damage-trait-evidence']:
        f=folder/'private/freeze.json'
        for k,v in json.loads(f.read_text())['code_sha256'].items():assert sha(folder/k)==v
    r=Reader();rows=json.loads(ref.read_text())['rows'];out={};wall={'generic_adaptive':[],'partial_upper':[]}
    for q in rows:
        p=root/q['source_dir']/q['source_file'];assert sha(p)==q['source_sha256']
        for j in range(6):
            t=time.perf_counter()
            with Image.open(p) as im:ps=locate(im);ads=[region(im,v['panel_bbox_xyxy']) for v in ps]
            if j:wall['generic_adaptive'].append((time.perf_counter()-t)*1000)
            t=time.perf_counter()
            with Image.open(p) as im:up=partial(im)
            if j:wall['partial_upper'].append((time.perf_counter()-t)*1000)
        if 'tooltip' not in q:
            out['negative_panel_control']={'generic_overlays':len(ps),'partial_upper_candidates':len(up)};continue
        g=q['tooltip'];out['positive_proposals']={'generic':len(ps),'partial':len(up)};out['by_reviewer']={}
        for rn,pre in [('root',''),('luna','luna_')]:
            a={};out['by_reviewer'][rn]=a;gt=g[pre+'outer_xyxy'];title_ref=g[pre+'title_xyxy'];icon_ref=g[pre+'icon_xyxy'];foot_ref=g[pre+'footer_text_xyxy'];idx=max(range(len(ps)),key=lambda j:iou(ps[j]['panel_bbox_xyxy'],gt),default=None)
            match=(idx is not None and iou(ps[idx]['panel_bbox_xyxy'],gt)>=.5)
            a['outer_matched']=match;a['outer_iou']=round(iou(ps[idx]['panel_bbox_xyxy'],gt),3) if idx is not None else None
            with Image.open(p) as im:
                if match:
                    pred=ps[idx];ad=ads[idx]
                    for k in ('fixed','adaptive'):
                        hd={'icon_bbox_candidate':pred['icon_bbox_candidate'],'single_line_bbox_candidate':pred['title_bbox_candidate']} if k=='fixed' else ad['header'];ft={'single_line_bbox_candidate':pred['footer_text_region']} if k=='fixed' else ad['footer']
                        st=strict_text(im.crop(hd['single_line_bbox_candidate']),r) if k=='fixed' and hd else read(im,hd['single_line_bbox_candidate'],r) if hd else None
                        ft_text=strict_text(im.crop(ft['single_line_bbox_candidate']),r) if k=='fixed' and ft else read(im,ft['single_line_bbox_candidate'],r) if ft else None
                        a[k]=dict(title_region_contains80=hd is not None and cover(hd['single_line_bbox_candidate'],title_ref)>=.8,icon_region_contains80=hd is not None and cover(hd['icon_bbox_candidate'],icon_ref)>=.8,target_footer_region_contains80=ft is not None and cover(ft['single_line_bbox_candidate'],foot_ref)>=.8,title_candidate=output(st,g['title']),remaining_uses_text_exact=bool(st and re.search(r'\b6\s+usos?\b',st,re.I)),printed_consumable_target_candidate=output(ft_text,g['footer_printed_target']),ownership=None,world_target=None)
                else:a['fixed']={'title_candidate':'withheld'};a['adaptive']={'title_candidate':'withheld'}
                # Partial geometry scoped to only visible icon+title, no full-panel IoU claim.
                qi=max(up,key=lambda z:cover(z['single_line_bbox_candidate'],title_ref),default=None)
                a['partial']=dict(title_region_contains80=qi is not None and cover(qi['single_line_bbox_candidate'],title_ref)>=.8,icon_region_contains80=qi is not None and cover(qi['icon_bbox_candidate'],icon_ref)>=.8,title_candidate='withheld',full_panel_known=False,world_target=None)
                if qi and a['partial']['title_region_contains80']:
                    tx=read(im,qi['single_line_bbox_candidate'],r);a['partial']['title_candidate']=output(tx,g['title'])
                # Distinct supplied-panel oracle to isolate missed geometry; not part of auto score.
                ad=region(im,gt);hd=ad['header'];ft=ad['footer']
                st=read(im,hd['single_line_bbox_candidate'],r) if hd else None;tt=read(im,ft['single_line_bbox_candidate'],r) if ft else None
                a['reviewer_supplied_outer_adaptive_oracle']=dict(title_region_contains80=hd is not None and cover(hd['single_line_bbox_candidate'],title_ref)>=.8,icon_region_contains80=hd is not None and cover(hd['icon_bbox_candidate'],icon_ref)>=.8,title_candidate=output(st,g['title']),printed_consumable_target_candidate=output(tt,g['footer_printed_target']),target_footer_region_contains80=ft is not None and cover(ft['single_line_bbox_candidate'],foot_ref)>=.8)
    return dict(scope='One fresh Portuguese consumable tooltip and one independently reviewed no-detail-panel control, two independent raters. Printed target is a PREVIEW CONSUMABLE TARGET, not equipped owner, body identity or indication of successful use. Fixed and adaptive header/footer use same frozen generic panel; separate partial upper candidates and supplied outer-box oracle clearly labeled. Title exact case/accents, distinct exact-title-prefix plus other printed text diagnostic. Remaining-use number requires matching explicit locale word. No semantic admission or owner assignment. Timing geometry-only including decode. No external media/per-source label rows.',results=out,decode_geometry_p50_p95_ms={k:[round(float(v),1) for v in np.percentile(z,[50,95])] for k,z in wall.items()})
if __name__=='__main__':
 ap=argparse.ArgumentParser();ap.add_argument('reference',type=Path);ap.add_argument('source_root',type=Path);ap.add_argument('--sha256',required=True);a=ap.parse_args();print(json.dumps(go(a.reference,a.source_root,a.sha256),indent=2))
