"""Fresh independent two-rater localization benchmark, no post-score tuning."""
import argparse,json,sys,hashlib,time
from pathlib import Path
import numpy as np
from PIL import Image
import choices,choices_v2,hover,evidence
from score import check_freeze,assignments,containment,iou
P=Path(__file__).resolve().parent
sys.path.insert(0,str(P.parents[1]/'pretrained-ocr'))
from probe import Reader
def norm(t):return ' '.join(t.strip().casefold().split())
def title(o,expected,out):
    text=o.get('text_candidate')
    out['ocr_reviewed_fields']+=1
    if text is None:out['ocr_abstained']+=1
    elif norm(text)==norm(expected):out['ocr_exact']+=1
    else:out['ocr_wrong_candidate']+=1
def go(f,A,expected_sha):
    check_freeze();assert hashlib.sha256(f.read_bytes()).hexdigest()==expected_sha;d=json.loads(f.read_text());reader=Reader();result={}
    for arm,fn in [('connected',choices.locate),('symmetric',choices_v2.locate)]:
        a=dict(card_refs=3,predicted_card_count=0,wrong_scene_card_count=0,metrics_by_reviewer={},ocr_reviewed_fields=0,ocr_exact=0,ocr_abstained=0,ocr_wrong_candidate=0);wall=[];ocrwall=[]
        for q in d['rows']:
            fp=A/q['source_file'];assert hashlib.sha256(fp.read_bytes()).hexdigest()==q['source_sha256']
            for n in range(7):
                st=time.perf_counter()
                with Image.open(fp) as im:r=fn(im)
                if n:wall.append(1000*(time.perf_counter()-st))
            if not q.get('cards'):
                a['wrong_scene_card_count']+=len(r);continue
            a['predicted_card_count']+=len(r)
            for rn,pre in [('root',''),('luna','luna_')]:
                refs=q['cards'];matches=assignments([v['card_bbox_xyxy'] for v in r],[v[pre+'outer_xyxy'] for v in refs]);v=dict(matches=len(matches),icon_contains80=0,title_contains80=0,mean_iou=None)
                if matches:v['mean_iou']=round(float(np.mean([iou(r[i]['card_bbox_xyxy'],refs[j][pre+'outer_xyxy']) for i,j in matches])),3)
                for i,j in matches:
                    pred,ref=r[i],refs[j]
                    v['icon_contains80']+=containment(pred['icon_bbox_candidate'],ref[pre+'icon_xyxy'])>=.8
                    v['title_contains80']+=containment(pred['name_strip_candidate'],ref[pre+'title_xyxy'])>=.8
                    if rn=='root':
                        with Image.open(fp) as im:
                            st=time.perf_counter();o=evidence.crop_read(im,pred['name_strip_candidate'],reader);ocrwall.append(1000*(time.perf_counter()-st))
                        title(o,ref['title'],a)
                a['metrics_by_reviewer'][rn]=v
        a['geometry_ms_p50_p95']=[round(float(z),2) for z in np.percentile(wall,[50,95])];a['single_name_ms_p50_p95']=[round(float(z),2) for z in np.percentile(ocrwall,[50,95])] if ocrwall else None;result[arm]=a
    a=dict(panel_refs=2,choice_scene_overlay_candidates=0,hover_scene_overlay_candidates=0,metrics_by_reviewer={},ocr_reviewed_fields=0,ocr_exact=0,ocr_abstained=0,ocr_wrong_candidate=0);wall=[]
    for q in d['rows']:
        fp=A/q['source_file']
        for n in range(7):
            st=time.perf_counter()
            with Image.open(fp) as im:r=hover.locate(im)
            if n:wall.append(1000*(time.perf_counter()-st))
        if 'cards' in q:a['choice_scene_overlay_candidates']+=len(r);continue
        a['hover_scene_overlay_candidates']=len(r)
        # Get frozen evidence fields using the previously frozen evidence API.
        with Image.open(fp) as im:ev=evidence.locate(im,reader)
        rr=ev['overlays']
        for rn,pre in [('root',''),('luna','luna_')]:
            gt=[q[pre+'list_outer_xyxy'],q['hovered'][pre+'outer_xyxy']];ii=assignments([v['bbox_xyxy'] for v in rr],gt);v=dict(matches=len(ii),list_outer_matched=False,hover_outer_matched=False,list_row_opportunities=0,list_icon_contains80=0,list_title_contains80=0,hover_icon_contains80=0,hover_title_contains80=0)
            for i,j in ii:
                pred=rr[i]
                if j==0:
                    v['list_outer_matched']=True;rows=pred['selected_list_rows_candidate'];v['list_row_opportunities']=len(rows)
                    for pred_row,ref in zip(rows,q['list_rows']):
                        v['list_icon_contains80']+=containment(pred_row['icon_bbox_candidate'],ref[pre+'icon_xyxy'])>=.8;v['list_title_contains80']+=containment(pred_row['text_bbox_candidate'],ref[pre+'title_xyxy'])>=.8
                        if rn=='root':title(pred_row['printed_name_evidence'],ref['title'],a)
                    if rn=='root':title(pred['header_text_evidence'],q['list_title'],a)
                else:
                    v['hover_outer_matched']=True;rf=q['hovered'];v['hover_icon_contains80']+=containment(pred['icon_candidate'],rf[pre+'icon_xyxy'])>=.8
                    if 'tooltip_title_candidate' in pred:
                        v['hover_title_contains80']+=containment(pred['tooltip_title_candidate'],rf[pre+'title_xyxy'])>=.8
                        if rn=='root':title(pred['tooltip_title_evidence'],rf['title'],a)
            a['metrics_by_reviewer'][rn]=v
    a['geometry_ms_p50_p95']=[round(float(z),2) for z in np.percentile(wall,[50,95])];result['dark_overlay']=a
    return dict(scope='Two genuinely new 1280x720 direct VOD previews, two creators, two independent reviewers agree text, retain both outer/icon/title geometry. Evaluation of all frozen arms without adjusting thresholds. Matching outer boxes IoU>=.50; icon and title opportunities require >=80% independent reference pixel containment. OCR fields conditional on matched outer and proposed row, result untrusted candidates not states. Geometry CPU timing includes decoded file, no OCR/init; tiny n2 not general accuracy. No raw media or per-image references.',results=result)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('reference',type=Path);p.add_argument('source_dir',type=Path);p.add_argument('--sha256',required=True);a=p.parse_args();print(json.dumps(go(a.reference,a.source_dir,a.sha256),indent=2))
