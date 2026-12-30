"""Source-bound offline panel-to-body observations and conservative track hypotheses.

This module cannot verify a reviewer's visual claim or authenticate media itself.
Its caller must verify decoded raster, capture PTS, and evidence records before
setting review flags. Every propagated identity remains a hypothesis (canonical
ID null); a direct name may be observed only at its explicitly associated body.
No live capture, gameplay recommendations, or automatic label promotion.
"""
from __future__ import annotations
import hashlib, json, math, re
from collections import Counter
from dataclasses import dataclass
from fractions import Fraction

def digest(v):return type(v) is str and re.fullmatch(r'[a-f0-9]{64}',v) is not None
def key(v):return type(v) is str and bool(v.strip())
def real(v):return type(v) in (int,float) and math.isfinite(v)
def vector(v,n=None):return isinstance(v,(list,tuple)) and len(v)>0 and (n is None or len(v)==n) and all(real(x) for x in v)
def dist(a,b):return math.hypot(a[0]-b[0],a[1]-b[1])
def cosine(a,b):
    if not vector(a) or not vector(b,len(a)):return None
    na=math.sqrt(sum(x*x for x in a));nb=math.sqrt(sum(x*x for x in b))
    return max(-1,min(1,sum(x*y for x,y in zip(a,b))/na/nb)) if na and nb else None

@dataclass(frozen=True)
class Policy:
    # Research defaults only, not calibrated gameplay probabilities.
    max_gap_s:float=.30
    max_anchor_age_s:float=1.0
    max_step_hex:float=.40
    max_point_error_hex:float=.12
    min_appearance_cos:float=.95
    ambiguity_margin:float=.12
    def __post_init__(self):
        v=[self.max_gap_s,self.max_anchor_age_s,self.max_step_hex,self.max_point_error_hex,self.min_appearance_cos,self.ambiguity_margin]
        if not all(real(x) and x>0 for x in v) or self.min_appearance_cos>1 or self.ambiguity_margin>=1:raise ValueError('invalid research policy')

def rational_time(frame):
    # Never fabricate timing for screenshot-only inputs, even if they carry stage.
    if frame.get('temporal_provenance_verified') is not True or not digest(frame.get('asset_sha256')) or not key(frame.get('timestamp_evidence_id')):return None
    p,b=frame.get('pts'),frame.get('time_base')
    if type(p) is not int or not isinstance(b,(list,tuple)) or len(b)!=2 or not all(type(x) is int and x>0 for x in b):return None
    return p*Fraction(*b)

def ctx(frame):
    return tuple(frame.get(k) for k in ('asset_sha256','segment_id','viewed_owner_id','camera_id','stage','patch'))
def context_ok(frame):
    return (digest(frame.get('source_sha256')) and frame.get('view')=='own' and frame.get('phase')=='planning'
            and frame.get('context_verified') is True and key(frame.get('context_evidence_id'))
            and frame.get('patch')=='19.2' and frame.get('patch_verified') is True and key(frame.get('patch_evidence_id'))
            and all(key(frame.get(k)) for k in ('segment_id','viewed_owner_id','camera_id','stage')))

def from_geometry(frame,geometry,body_reviews):
    """Adapt Sol's exact-raster map output; proposal IDs alone do not pass.
    body_reviews keys must match position IDs. An optional local appearance
    vector requires its own source-bound evidence and stable extractor ID.
    IDs and patches supplied by caller; this function never invents them.
    """
    if (frame.get('source_sha256')!=geometry.get('source_sha256') or
        frame.get('frame_size')!=geometry.get('frame_size') or
        geometry.get('view')!=frame.get('view') or geometry.get('phase')!=frame.get('phase')):
        raise ValueError('geometry/frame mismatch')
    out=[]
    for r in geometry['positions']:
        k=r['observation_id'];review=body_reviews.get(k,{})
        if review.get('source_sha256')!=frame['source_sha256']:review={}
        c=r.get('cell') or {}
        ok=(geometry.get('calibration_status')=='accepted' and geometry.get('owner_alignment')=='near_same_as_screen'
            and r.get('status')=='reviewed_point_mapped_under_calibration'
            and r.get('anchor_kind') in ('reviewed_contact','reviewed_occupied_hex_center')
            and r.get('point_status')=='reviewed_source_pixel' and r.get('deployment_rc') is not None
            and c.get('region')=='board')
        out.append({'body_id':k,'source_sha256':frame['source_sha256'],'geometry_verified':ok,
                    'cell':r.get('deployment_rc') if ok else None,'board_xy':r.get('board_plane_xy') if ok else None,
                    'point_error_hex':r.get('board_plane_error_bound') if ok else None,'bbox':r.get('bbox_xyxy_px'),
                    'body_review_verified':review.get('body_review_verified') is True,'body_review_id':review.get('body_review_id'),
                    'visible':review.get('visible'),'owner_id':review.get('owner_id'),'appearance':review.get('appearance'),
                    'appearance_evidence_id':review.get('appearance_evidence_id'),'appearance_model_id':review.get('appearance_model_id')})
    return out

class PanelBodyTracker:
    def __init__(self,lookup_name,policy=Policy()):
        self.lookup_name=lookup_name # exact uniquely verified patch catalog lookup, never fuzzy
        self.policy=policy;self.last=None;self.tracks={}
    def _valid_body(self,f,b):
        p=self.policy;cell=b.get('cell');box=b.get('bbox');dims=f.get('frame_size')
        return (b.get('source_sha256')==f['source_sha256'] and key(b.get('body_id')) and
                b.get('geometry_verified') is True and b.get('body_review_verified') is True and
                key(b.get('body_review_id')) and b.get('visible') is True and b.get('owner_id')==f['viewed_owner_id'] and
                isinstance(cell,(list,tuple)) and len(cell)==2 and all(type(v) is int for v in cell) and 0<=cell[0]<4 and 0<=cell[1]<7 and
                vector(b.get('board_xy'),2) and real(b.get('point_error_hex')) and
                0<=b['point_error_hex']<=p.max_point_error_hex and vector(box,4) and
                vector(dims,2) and 0<=box[0]<box[2]<=dims[0] and 0<=box[1]<box[3]<=dims[1])
    def _anchor(self,f,b,a):
        if (a.get('source_sha256')!=f['source_sha256'] or a.get('body_id')!=b['body_id'] or
            a.get('association_verified') is not True or a.get('printed_name_verified') is not True or
            a.get('association_kind') not in ('unambiguous_visible_selection','verified_continuous_click_selection') or
            not key(a.get('name_evidence_id')) or not key(a.get('association_evidence_id')) or
            not key(a.get('printed_name'))):return None
        ids=self.lookup_name(a['printed_name'])
        return next(iter(ids)) if len(ids)==1 else None
    def _link_cost(self,t,b):
        p=self.policy;prev=t['body']
        if prev.get('appearance_model_id')!=b.get('appearance_model_id') or not key(b.get('appearance_model_id')) or not key(prev.get('appearance_evidence_id')) or not key(b.get('appearance_evidence_id')):return None
        sim=cosine(prev.get('appearance'),b.get('appearance'))
        if sim is None or sim<p.min_appearance_cos:return None
        # Changed hex is not continuous body identity; drag, replacement and
        # purchase endpoints can look identical. Require a fresh direct anchor.
        if tuple(prev['cell'])!=tuple(b['cell']):return None
        step=dist(prev['board_xy'],b['board_xy'])+prev['point_error_hex']+b['point_error_hex']
        if step>p.max_step_hex:return None
        return .5*step/p.max_step_hex+.5*(1-sim)/(1-p.min_appearance_cos) if p.min_appearance_cos<1 else .5*step/p.max_step_hex
    def step(self,frame,bodies,anchors=()):
        if not digest(frame.get('source_sha256')):raise ValueError('missing exact raster hash')
        allids=[b.get('body_id') for b in bodies]
        if not all(key(k) for k in allids) or len(allids)!=len(set(allids)):raise ValueError('nonunique frame-local IDs')
        now=rational_time(frame);old=self.last;self.last=(frame.copy(),now)
        fresh={'canonical_id':None,'candidate_identity':None,'status':'unknown','score':None,'score_type':None,'anchor_evidence':[]}
        result={b['body_id']:dict(fresh,body_id=b['body_id'],source_sha256=frame['source_sha256'],reason='no_verified_same_frame_anchor_or_track') for b in bodies}
        def reset_reason():
            if not context_ok(frame):return 'unverified_or_unsupported_context'
            if frame.get('continuity_clear_verified') is not True or not key(frame.get('continuity_review_id')):return 'unverified_interval'
            if frame.get('camera_cut') is not False or frame.get('roster_change') is not False:return 'scene_or_roster_change'
            if old is None:return 'first_frame'
            prior,then=old
            if not context_ok(prior) or ctx(prior)!=ctx(frame):return 'source_segment_owner_camera_stage_patch_change'
            if prior['source_sha256']==frame['source_sha256']:return 'repeated_raster'
            if now is None or then is None:return 'timestamp_unknown'
            if now<=then:return 'nonmonotonic_timestamp'
            if float(now-then)>self.policy.max_gap_s:return 'observation_gap'
            return None
        why=reset_reason()
        if why:self.tracks.clear()
        if not context_ok(frame):
            for row in result.values():row['reason']=why
            return list(result.values())
        valid={b['body_id']:b for b in bodies if self._valid_body(frame,b)}
        duplicates=Counter(tuple(b['cell']) for b in valid.values())
        valid={k:b for k,b in valid.items() if duplicates[tuple(b['cell'])]==1}
        for k in result:
            if k not in valid:result[k]['reason']='unverified_body_or_conflicting_occupancy'
        associations={}
        for a in anchors:
            k=a.get('body_id')
            if k in valid:
                associations.setdefault(k,[]).append((self._anchor(frame,valid[k],a),a))
        new={}
        for k,aa in associations.items():
            # Even null+valid duplicate anchors conflict. No choosing favorable vote.
            if len(aa)!=1 or aa[0][0] is None:
                result[k]['reason']='ambiguous_or_unverified_direct_association';continue
            ident,a=aa[0]; ev=[a['name_evidence_id'],a['association_evidence_id'],valid[k]['body_review_id']]
            anchor_id=hashlib.sha256(json.dumps([frame['source_sha256'],k,ident,ev],separators=(',',':')).encode()).hexdigest()
            result[k].update(canonical_id=ident,candidate_identity=ident,status='source_visible_name_observation',reason='direct_verified_selection',anchor_evidence=ev,track_id=anchor_id)
            if now is not None and key(frame.get('continuity_review_id')):
                new[anchor_id]={'identity':ident,'body':valid[k],'anchor_at':now,'evidence':ev,'anchor_source':frame['source_sha256']}
        # Any direct association attempt blocks propagation for that body, including conflicts.
        candidates={k:b for k,b in valid.items() if k not in associations}
        edges={}; reverse={}
        for tid,t in self.tracks.items():
            if now is None or float(now-t['anchor_at'])>self.policy.max_anchor_age_s:continue
            for k,b in candidates.items():
                cost=self._link_cost(t,b)
                if cost is not None:edges.setdefault(tid,[]).append((cost,k));reverse.setdefault(k,[]).append((cost,tid))
        for tid,choices in edges.items():
            choices.sort();cost,k=choices[0];back=sorted(reverse[k]);m=self.policy.ambiguity_margin
            if back[0][1]!=tid or (len(choices)>1 and choices[1][0]-cost<m) or (len(back)>1 and back[1][0]-cost<m):
                result[k]['reason']='ambiguous_mutual_association';continue
            t=self.tracks[tid];new[tid]=dict(t,body=candidates[k])
            result[k].update(candidate_identity=t['identity'],status='unconfirmed_track_hypothesis',score=round(max(0,1-cost),6),score_type='heuristic_link_similarity_not_probability',reason='same_hex_verified_short_interval_and_appearance',anchor_evidence=t['evidence'],anchor_source_sha256=t['anchor_source'],track_id=tid,current_continuity_evidence_id=frame['continuity_review_id'])
        if why:
            for k,row in result.items():
                if row['status']=='unknown' and row['reason']=='no_verified_same_frame_anchor_or_track':row['reason']=why
        self.tracks=new # missing/ambiguous/occluded tracked targets expire immediately
        return list(result.values())
