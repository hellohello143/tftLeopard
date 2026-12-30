"""Independent exact-source visible selected panel portrait art diagnostic only."""
import json,time
from pathlib import Path
from PIL import Image
import numpy as np
from icon_retrieval import ReferenceMatcher,features
from shop_evidence_cascade import ROOT,sha
def main():
 a=ROOT.parent/'modern-global-acquisition/private/luna-twitch-shoma'
 p=a/'PRIVATE-frozen-shoma-panel-portrait.json';assert sha(p.read_bytes())=='70b7027bbf07bae0db3783c0236d5c721e4ae93480e1933c004554264ae9150f'
 row=json.loads(p.read_text());source=a/row['source_file'];assert sha(source.read_bytes())==row['source_sha256']
 im=Image.open(source).convert('RGB');assert list(im.size)==row['source_dimensions']
 crop=im.crop(row['portrait_bbox_xyxy_px']);assert sha(crop.tobytes())==row['portrait_rgb_sha256']
 cat=json.loads((ROOT/'catalog.json').read_text());wanted=[r['canonical_id'] for r in cat['rows'] if r['display_name_en_US']==row['printed_name']];assert len(wanted)==1
 m=ReferenceMatcher(cat,ROOT/'private');th=json.loads((ROOT/'PUBLIC-REFERENCE-AGGREGATE.json').read_text())['threshold']
 t=time.perf_counter_ns();p0=m.predict(crop,th)
 # ReferenceMatcher.rank exposes only top3; use exact same matrix & feature
 # calculation to disclose full target rank without changing scores.
 scores=(m.matrix@features(crop)).reshape(len(m.ids),6).max(1);order=np.argsort(-scores,kind='stable')
 rank=[m.ids[i] for i in order].index(wanted[0])+1;ms=(time.perf_counter_ns()-t)/1e6
 out={'source_stills':1,'source_groups':1,'native_source_size':list(im.size),'native_portrait_size':list(crop.size),'visible_printed_name':row['printed_name'],'class_count':len(m.ids),'printed_name_art_rank':rank,'top1':int(rank==1),'top3':int(rank<=3),'frozen_threshold_would_admit':p0['canonical_id'] is not None,'frozen_threshold_correct_agreement':p0['canonical_id']==wanted[0],'portrait_comparison_ms':ms,'trusted_identity_assignments':0,'scope':'Panel portrait only; two reviewers agreed directly visible printed name; exact source and art ROI hash checked. Name not input to art matcher. Portrait includes some trait text overlap. No singular spatial link, exact capture patch, PTS, price or body identity established. Same frozen reference matcher and thresholds; no tuning or source selection based on predictions.'}
 print(json.dumps(out,indent=2))
 with (ROOT/'PUBLIC-FRESH-SELECTED-PANEL-PORTRAIT-AGGREGATE.json').open('x') as f:json.dump(out,f,indent=2)
if __name__=='__main__':main()
