"""Panel-conditioned frozen body query rank, never a body identity fact.

A separately reviewed unique literal panel name is a query to the pinned
reference catalog, not proof about any body. Rank all supplied body candidates;
unknown/incomplete competitor geometry prevents spatial shortlist promotion.
"""
import numpy as np
from shop_evidence_cascade import normalize
def unique_query(alias_catalog,locale,printed_name):
 if not isinstance(printed_name,str) or not printed_name.strip() or not isinstance(locale,str):return None
 locale=locale.replace('-','_')
 found={cid for cid,ls in alias_catalog.items() if locale in ls and normalize(ls[locale])==normalize(printed_name)}
 return next(iter(found))if len(found)==1 else None
def rank_local_bodies(logits,classes,observation_ids,target_key):
 a=np.asarray(logits,dtype=float)
 if a.ndim!=2 or a.shape!=(len(observation_ids),len(classes)) or len(classes)<2 or not np.isfinite(a).all():raise ValueError('invalid frozen body logits')
 if len(set(classes))!=len(classes) or len(set(observation_ids))!=len(observation_ids):raise ValueError('duplicate keys')
 if target_key not in classes:return {'ranked_body_hypotheses':[],'strict_unique_shape_leader':None,'canonical_identity':None,'association_verified':False}
 j=list(classes).index(target_key);out=[]
 for k,row in zip(observation_ids,a):
  # Global class rank per crop; deterministic tie handling by class index.
  rank=list(np.argsort(-row,kind='stable')).index(j)+1
  margin=float(row[j]-np.max(np.delete(row,j)))
  out.append({'observation_id':k,'target_within_crop_rank':rank,'target_vs_best_other_logit_margin':margin})
 out.sort(key=lambda r:(r['target_within_crop_rank'],-r['target_vs_best_other_logit_margin'],r['observation_id']))
 # Strictly better integer class rank than any other visible crop; never
 # resolve equal ranks by uncalibrated logit margin for unique leader.
 leader=out[0]['observation_id']if len(out)>=2 and out[0]['target_within_crop_rank']<=3 and out[0]['target_within_crop_rank']<out[1]['target_within_crop_rank'] else None
 return {'ranked_body_hypotheses':out,'strict_unique_shape_leader':leader,'canonical_identity':None,'association_verified':False,'score_kind':'target_class_rank_and_raw_logit_margin_not_probability'}
def corroborate_group(shape_rank,item_group_rank,*,body_competitor_set_complete_reviewed=False,item_competitor_set_complete_reviewed=False):
 out={'candidate_body_observation_id':None,'association_verified':False,'canonical_identity':None,'item_identity':None,'ownership':None,'status':'review_only_no_complete_corroboration'}
 if body_competitor_set_complete_reviewed is not True or item_competitor_set_complete_reviewed is not True:return out
 x=shape_rank.get('strict_unique_shape_leader');y=item_group_rank.get('spatial_candidate_id')
 if x is not None and x==y and item_group_rank.get('status')=='unconfirmed_group_appearance_hypothesis' and not item_group_rank.get('association_verified'):
  out.update(candidate_body_observation_id=x,status='unconfirmed_two_cue_spatial_hypothesis')
 return out
