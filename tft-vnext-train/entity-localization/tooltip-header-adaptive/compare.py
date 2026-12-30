"""Evaluate adaptive local geometry against authorized held panel annotations."""
import argparse,hashlib,json,time,sys
from pathlib import Path
import numpy as np
from PIL import Image
P=Path(__file__).resolve().parent
sys.path.insert(0,str(P.parent/'damage-trait-evidence'));from tooltips import locate
from evidence import strict_text
sys.path.insert(0,str(P.parents[1]/'pretrained-ocr'));from probe import Reader
from header import region,read
def h(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def cover(a,b):
    if not a:return 0
    return max(0,min(a[2],b[2])-max(a[0],b[0]))*max(0,min(a[3],b[3])-max(a[1],b[1]))/max(1,(b[2]-b[0])*(b[3]-b[1]))
def iou(a,b):
    c=cover(a,b)*(b[2]-b[0])*(b[3]-b[1]);return c/max(1,(a[2]-a[0])*(a[3]-a[1])+(b[2]-b[0])*(b[3]-b[1])-c)
def metric(text,expected,d,base):
    if expected is None:
        if text is not None:d[base+'_unexpected_text']+=1
        return
    if text is None:d[base+'_abstained']+=1
    elif text.strip().casefold()==str(expected).strip().casefold():d[base+'_exact']+=1
    else:d[base+'_wrong']+=1
def score(ref,root,digest):
    freeze=json.loads((P/'private/freeze.json').read_text());assert all(h(P/k)==v for k,v in freeze['code_sha256'].items());assert h(ref)==digest
    rows=json.loads(ref.read_text())['rows'];reader=Reader();out={}
    keys=['outer_matched','header_opportunity','title_contains80','icon_contains80','footer_opportunity','footer_contains80','title_abstained','title_exact','title_wrong','title_unexpected_text','footer_abstained','footer_exact','footer_wrong','footer_unexpected_text']
    for arm in ['old','adaptive']:
        out[arm]={r:{k:0 for k in keys} for r in ['root','luna']}
    cnt=0;times=[]
    for row in rows:
        src=root/row.get('source_dir','')/row['source_file'];assert h(src)==row['source_sha256']
        gt=row.get('item_tooltip') or row.get('trait_tooltip')
        with Image.open(src) as im:
            panels=locate(im)
            if gt is None:continue
            cnt+=1
            for rn,pre in [('root',''),('luna','luna_')]:
                box=gt.get(pre+'outer_xyxy')
                if not box:continue
                cand=max(panels,key=lambda p:iou(p['panel_bbox_xyxy'],box),default=None)
                if cand is None or iou(cand['panel_bbox_xyxy'],box)<.5:continue
                ts=time.perf_counter();ad=region(im,cand['panel_bbox_xyxy']);times.append((time.perf_counter()-ts)*1000)
                expected=gt.get('title');footer=gt.get('owner_footer_printed');title_ref=gt.get(pre+'title_xyxy');icon_ref=gt.get(pre+'icon_xyxy');footer_ref=gt.get(pre+'owner_name_xyxy')
                for k in ['old','adaptive']:
                    a=out[k][rn];a['outer_matched']+=1
                    if k=='old':
                        hd=dict(single_line_bbox_candidate=cand['title_bbox_candidate'],icon_bbox_candidate=cand['icon_bbox_candidate']);ft=dict(single_line_bbox_candidate=cand['footer_text_region']);fn=strict_text
                    else:hd=ad['header'];ft=ad['footer'];fn=None
                    title=None;foot=None
                    if hd:
                        a['header_opportunity']+=1
                        if title_ref:a['title_contains80']+=cover(hd['single_line_bbox_candidate'],title_ref)>=.8
                        if icon_ref:a['icon_contains80']+=cover(hd['icon_bbox_candidate'],icon_ref)>=.8
                        title=read(im,hd['single_line_bbox_candidate'],reader) if not fn else fn(im.crop(hd['single_line_bbox_candidate']),reader)
                    if ft:
                        a['footer_opportunity']+=1
                        if footer_ref:a['footer_contains80']+=cover(ft['single_line_bbox_candidate'],footer_ref)>=.8
                        foot=read(im,ft['single_line_bbox_candidate'],reader) if not fn else fn(im.crop(ft['single_line_bbox_candidate']),reader)
                    metric(title,expected,a,'title');metric(foot,footer,a,'footer')
    return dict(scope='Fresh source-held item/trait tooltip test; same frozen outer panel candidates in both arms. Two independent source geometry references when provided. Title/footer OCR exact candidate only, no canonical identity or ownership. Footer unexpected text counts if no printed owner ground truth, never automatically assigned as owner. Local adaptation p95 excludes outer detection/OCR.',reviewed_tooltips=cnt,arms=out,local_header_adaptation_p95_ms=round(float(np.percentile(times,95)),1) if times else None)
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('reference',type=Path);p.add_argument('source_root',type=Path);p.add_argument('--sha256',required=True);a=p.parse_args();print(json.dumps(score(a.reference,a.source_root,a.sha256),indent=2))
