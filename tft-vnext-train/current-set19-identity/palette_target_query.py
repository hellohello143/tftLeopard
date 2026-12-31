"""Private review sidecar for source-bound target-relative NN body ranking.

This is not an Atlas unit.identity observation. Exact literal panel review is
the query, not a world-body label. Output candidate ordering and source-local
ROI evidence only; no canonical or ownership assignments.
"""
import io,json,time
from pathlib import Path
from PIL import Image
import numpy as np
from dense_feature_eval import ROOT,feature,ranking_scores
from evaluate_dense_diagnostic import square_rgb
from panel_conditioned_body_rank import unique_query,rank_local_bodies
from shop_source_evidence import roi,digest
from shop_evidence_cascade import sha
class PaletteTargetQuery:
    def __init__(self):
        p=ROOT/'private/dense-feature-cache-dino/gallery.npz';self.gallery_sha256='33ce8c8f6c239dcd9caa005c699405fda9549e947d6276c41e55b2fd71c05d18'
        if sha(p.read_bytes())!=self.gallery_sha256:raise ValueError('frozen gallery SHA mismatch')
        with np.load(p,allow_pickle=False)as z:self.g={'labels':z['labels'],'palette':z['palette']}
        self.allowed=set(self.g['labels']);self.allowed.discard('');assert len(self.allowed)==94
        self.aliases=json.loads((ROOT/'PATCH-LANGUAGE-ALIASES.json').read_text())['rows']
    def rank(self,path,expected_sha256,*,locale,group_key,panel_review,body_proposals):
        if not digest(expected_sha256)or not isinstance(locale,str)or not isinstance(group_key,str)or not group_key:raise ValueError('source query context')
        raw=Path(path).read_bytes()
        if sha(raw)!=expected_sha256:raise ValueError('source digest mismatch')
        im=Image.open(io.BytesIO(raw)).convert('RGB')
        result={'schema_version':'tftleopard-panel-target-relative-rank/1.0','source_sha256':expected_sha256,'native_size':list(im.size),'group_key':group_key,'reference_patch':'19.2','capture_patch':None,'temporal_scope':'still_only','owner':None,'canonical_identity':None,'association_verified':False,'reviewed_literal_panel_name':None,'reference_query_key':None,'panel_name_evidence':None,'strict_ranked_hypotheses':[],'broad_ranked_hypotheses':[],'competitor_set_complete_verified':False}
        if not isinstance(panel_review,dict)or panel_review.get('source_sha256')!=expected_sha256 or panel_review.get('reviewed_visible_panel')is not True or not isinstance(panel_review.get('reviewers'),list)or len(set(panel_review['reviewers']))<2:return result|{'status':'panel_query_unreviewed'}
        e=roi(im,panel_review['name_bbox'])
        if e['roi_sha256']!=panel_review.get('name_roi_sha256'):raise ValueError('panel name ROI hash mismatch')
        text=panel_review.get('printed_name');q=unique_query(self.aliases,locale,text)
        result.update(reviewed_literal_panel_name=text,panel_name_evidence=e,reference_query_key=q)
        if q is None:return result|{'status':'ambiguous_or_unmapped_reference_query'}
        rows=[];seen=set();t=time.perf_counter_ns()
        for o in body_proposals:
            i=o.get('observation_id')
            if not isinstance(i,str)or not i or i in seen or o.get('source_sha256')!=expected_sha256:raise ValueError('unbound body proposal')
            seen.add(i);box=o['bbox_xyxy_px'];e=roi(im,box)
            if e['roi_sha256']!=o.get('crop_rgb_sha256'):raise ValueError('body ROI checksum mismatch')
            role=o.get('visual_role')
            if not isinstance(role,str)or not role:raise ValueError('body proposal role missing')
            rows.append((i,role,e,feature(square_rgb(im.crop(box)),None)))
        if not rows:return result|{'status':'no_body_proposals'}
        for mode,selected in [('strict',[r for r in rows if r[1]=='plausible_unit_body']),('broad',rows)]:
            if not selected:continue
            classes,scores,_=ranking_scores(self.g,{'palette':np.stack([r[3]for r in selected])},self.allowed,'palette')
            r=rank_local_bodies(scores,classes.tolist(),[x[0]for x in selected],q);meta={i:(role,e)for i,role,e,_ in selected}
            result[mode+'_ranked_hypotheses']=[dict(x,source_evidence=meta[x['observation_id']][1],visual_role=meta[x['observation_id']][0],canonical_identity=None,association_verified=False) for x in r['ranked_body_hypotheses']]
        result['warm_compute_ms']=(time.perf_counter_ns()-t)/1e6
        return result|{'status':'target_relative_review_hypotheses_only'}
