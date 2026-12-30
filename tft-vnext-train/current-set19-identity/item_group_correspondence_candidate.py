"""Rank source-local visible item-square group appearance, not item identity.

Exactly supplied native square boxes, no inferred item count from empty pixels,
no holder name or canonical IDs. Unreviewed/partly occluded competitors prevent
unique shortlist; ring alone never influences ranking. Candidate only.
"""
import itertools
from dataclasses import dataclass
import numpy as np
from icon_retrieval import features
from shop_source_evidence import roi,digest
@dataclass(frozen=True)
class Policy:
    min_mean_cosine:float=.45
    min_pair_cosine:float=.28
    min_competitor_margin:float=.15

def _descriptor(im,b):
    checked=roi(im,b);l,t,r,bot=checked['bbox_xyxy_px']
    w=r-l;h=bot-t
    if min(w,h)<8 or not .65<=w/h<=1.5:return None
    x=round(w*.08);y=round(h*.08)
    return features(im.crop((l+x,t+y,r-x,bot-y)))
def _group(im,g,h):
    if not isinstance(g,dict) or g.get('source_sha256')!=h:raise ValueError('source group mismatch')
    if g.get('visibility')!='complete_visible_square_group' or g.get('geometry_reviewed_or_proposed') is not True:return None
    boxes=g.get('icon_bboxes')
    if not isinstance(boxes,list) or len(boxes)>4:return None
    # Explicit reviewer-confirmed complete group alone may represent zero
    # visible squares; no automatic empty inference.
    if len(boxes)==0 and g.get('explicit_zero_visible_squares_reviewed') is not True:return None
    values=[_descriptor(im,b) for b in boxes]
    if any(v is None for v in values):return None
    return values
def rank_groups(im,source_sha256,panel,competitors,*,competitor_set_complete_reviewed=False,policy=Policy()):
    if not digest(source_sha256):raise ValueError('source digest')
    out={'source_sha256':source_sha256,'ranked_group_hypotheses':[],'spatial_candidate_id':None,'association_verified':False,'canonical_identity':None,'item_identities':None,'ownership':None,'score_kind':'raw_appearance_cosine_not_probability'}
    a=_group(im,panel,source_sha256)
    if not a:return out|{'status':'panel_visible_item_group_unavailable'}
    rows=[];seen=set();unknown=0
    for c in competitors:
        key=c.get('body_observation_id')
        if not isinstance(key,str) or not key or key in seen:raise ValueError('body candidate id missing/duplicate')
        seen.add(key)
        b=_group(im,c,source_sha256)
        if b is None:unknown+=1;continue
        if len(b)!=len(a):continue
        sim=np.stack(a)@np.stack(b).T
        orders=[]
        for perm in itertools.permutations(range(len(a))):
            z=[float(sim[i,j])for i,j in enumerate(perm)];orders.append((float(np.mean(z)),min(z),perm))
        orders.sort(key=lambda z:(-z[0],-z[1],z[2]))
        mean,mn,_=orders[0];second=orders[1][0] if len(orders)>1 else None
        rows.append({'body_observation_id':key,'group_mean_similarity':mean,'minimum_paired_similarity':mn,'internal_permutation_margin':None if second is None else mean-second,'visible_square_count':len(a)})
    rows.sort(key=lambda x:(-x['group_mean_similarity'],-x['minimum_paired_similarity'],x['body_observation_id']))
    out['ranked_group_hypotheses']=rows;out['unknown_competitor_groups']=unknown
    if competitor_set_complete_reviewed is not True or unknown:return out|{'status':'incomplete_or_unclear_competitor_set'}
    if len(seen)<2:return out|{'status':'no_independent_competing_group'}
    if not rows:return out|{'status':'no_same_count_group'}
    first=rows[0]
    if first['group_mean_similarity']<policy.min_mean_cosine or first['minimum_paired_similarity']<policy.min_pair_cosine:return out|{'status':'weak_appearance_agreement'}
    if len(rows)>1 and first['group_mean_similarity']-rows[1]['group_mean_similarity']<policy.min_competitor_margin:return out|{'status':'ambiguous_group_appearance'}
    return out|{'status':'unconfirmed_group_appearance_hypothesis','spatial_candidate_id':first['body_observation_id']}
