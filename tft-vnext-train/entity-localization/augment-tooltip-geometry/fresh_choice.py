"""Fresh choice source and three nonchoice controls using the unchanged frozen V2."""
import argparse,json,hashlib,time,sys
from pathlib import Path
import numpy as np
from PIL import Image
from choices_v2 import locate
from evidence import crop_read
from score import assignments,containment,iou
P=Path(__file__).resolve().parent;sys.path.insert(0,str(P.parents[1]/'pretrained-ocr'));from probe import Reader
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def go(ref,root,digest):
    assert sha(ref)==digest;f=json.loads((P/'private/freeze-v2.json').read_text());assert all(sha(P/k)==v for k,v in f['code_sha256'].items());d=json.loads(ref.read_text());reader=Reader();rows=[];tt=[];times=[];neg=[];result={}
    for v in d:
        # Use exact hash to locate only source JPEG via local directory; never read related files.
        files=[p for p in root.glob('*.jpg') if sha(p)==v['source_sha256']];assert len(files)==1;p=files[0]
        for rep in range(7):
            t=time.perf_counter()
            with Image.open(p) as im:r=locate(im)
            if rep:times.append((time.perf_counter()-t)*1000)
        if 'choice_cards' not in v:neg.append(len(r));continue
        result['card_refs']=len(v['choice_cards']);result['candidates']=len(r);result['metrics_by_reviewer']={}
        for rn,refs in [('root',v['choice_cards']),('luna',v['luna_independent']['choice_cards'])]:
            ii=assignments([q['card_bbox_xyxy'] for q in r],[q['outer'] for q in refs]);stats=dict(matches=len(ii),mean_iou=round(float(np.mean([iou(r[i]['card_bbox_xyxy'],refs[j]['outer']) for i,j in ii])),3) if ii else None,icon_contains80=0,title_contains80=0,ocr_exact=0,ocr_abstained=0,ocr_wrong_candidate=0)
            with Image.open(p) as im:
                for i,j in ii:
                    q=r[i];g=refs[j];stats['icon_contains80']+=containment(q['icon_bbox_candidate'],g['icon'])>=.8;stats['title_contains80']+=containment(q['name_strip_candidate'],g['title_box'])>=.8
                    t=time.perf_counter();word=crop_read(im,q['name_strip_candidate'],reader)['text_candidate'];tt.append((time.perf_counter()-t)*1000)
                    stats['ocr_abstained' if word is None else 'ocr_exact' if word.casefold()==g['title'].casefold() else 'ocr_wrong_candidate']+=1
            result['metrics_by_reviewer'][rn]=stats
    return dict(scope='Four newly acquired 1280 previews from two creators (three videos same creator); one genuine chooser and three nonchoice scenes with possibly correlated appearance. Frozen V2 geometry and same optional unadmitted OCR rules untouched since prior Deisik test; no semantic choice or reward inferred. Outer IoU>=.5, independent title/icon containment ≥80%, exact printed text unadmitted candidate; both raters same source. Timings geometry decode separately from single-name OCR, no whole-state claim. No labels/media published.',frames=len(d),choice=result,negative_scene_count=len(neg),negative_choice_proposals=neg,geometry_ms_p50_p95=[round(float(z),1) for z in np.percentile(times,[50,95])],single_title_ms_p50_p95=[round(float(z),1) for z in np.percentile(tt,[50,95])] if tt else None)
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('reference',type=Path);p.add_argument('source_dir',type=Path);p.add_argument('--sha256',required=True);a=p.parse_args();print(json.dumps(go(a.reference,a.source_dir,a.sha256),indent=2))
