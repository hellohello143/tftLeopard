"""Replay existing review metadata only, without inference or opening source pixels."""
import collections,hashlib,json
from pathlib import Path
P=Path(__file__).resolve().parent.parent/'positions-export/private'
DOCS={
'reviewed-contacts.json':'a6abec383e86275da583e0e0bd40c04e96d6b47792b3343abfef937184ad6461',
'native-reviewed-contacts.json':'4b1d617f20eb41b1e602f1826acb5d90727d5e20165f858cc5525285dca4d17b'}
def run():
    c=collections.Counter()
    for name,want in DOCS.items():
        raw=(P/name).read_bytes()
        if hashlib.sha256(raw).hexdigest()!=want:raise ValueError('review version mismatch')
        doc=json.loads(raw);rows=doc['observations'];c['sources']+=1
        c['old_review_records']+=len(rows)
        c['single_reviewer_sources']+=len(set(x['reviewer_id'] for x in rows))==1
        offsets=[]
        for r in rows:
            c['old_visible_'+r['contact_visible']]+=1
            if r['contact_visible']=='yes':
                x,y=r['point_xy_px'];l,t,R,B=r['evidence_bbox_xyxy_px'];offsets.append((l-x,t-y,R-x,B-y))
        if len(offsets)>1 and len(set(offsets))==1:
            c['visible_records_within_fixed_contact_centered_roi_template']+=len(offsets)
    return dict(c,eligible_two_review_independent_crop_training_targets=0,trained=False,qualified=False,scope='old two development previews metadata only; no source pixels or prediction evaluated')
if __name__=='__main__':print(json.dumps(run(),indent=2))
