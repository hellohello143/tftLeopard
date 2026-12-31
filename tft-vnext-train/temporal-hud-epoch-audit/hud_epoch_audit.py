"""Offline audit of hypothetical causal exact-crop HUD reuse; no model mutation.

A paired baseline is performed elsewhere on every occurrence. This module audits
the exact inputs and complete baseline readback digests; it does not skip reads,
create confidence, predict game state, infer timestamps, or qualify a model.
"""
from __future__ import annotations
from dataclasses import dataclass
from fractions import Fraction
import hashlib

FIELDS = ("phase.round_raw", "lobby.level", "economy.gold")
MAX_PIXELS = 4096 * 2160
MAX_CROP_BYTES = 1_000_000
MAX_GAP_SECONDS = Fraction(2, 1)

def need(ok, message):
    if not ok:
        raise ValueError(message)

def sha(raw):
    return hashlib.sha256(raw).hexdigest()

def digest(value):
    return isinstance(value, str) and len(value) == 64 and all(c in '0123456789abcdef' for c in value)

@dataclass(frozen=True)
class Observation:
    field: str
    visibility: str # independently context-reviewed: verified_own_visible / hidden / unknown
    roi: tuple[int, int, int, int] | None
    layout_context_sha256: str | None # stable semantic layout token; not review receipt
    context_review_sha256: str # independent per-occurrence private review commitment
    baseline_readback_sha256: str | None # complete deterministic output, including abstention
    baseline_elapsed_ns: int | None

@dataclass(frozen=True)
class Occurrence:
    asset_sha256: str
    grant_sha256: str
    export_sha256: str
    model_sha256: str
    policy_sha256: str
    ordinal: int # predeclared source-native decoded occurrence index, not selected-row index
    pts: int
    time_base: Fraction
    size: tuple[int, int]
    rgb: bytes # canonical source-native RGB, not an interpolated/resized frame
    native_rgb_sha256: str
    shot_id: str
    cut: bool
    view: str # verified_own / scout / replay / unknown
    observations: tuple[Observation, ...]

@dataclass(frozen=True)
class Anchor:
    epoch: int
    roi: tuple[int, int, int, int]
    layout: str
    origin_ordinal: int
    origin_pts: int
    origin_time_base: Fraction
    origin_native_rgb_sha256: str
    origin_context_review_sha256: str
    crop: bytes
    baseline: str

class Audit:
    def __init__(self, *, asset_sha256, grant_sha256, export_sha256,
                 model_sha256, policy_sha256, max_gap:Fraction):
        need(all(digest(x) for x in (asset_sha256,grant_sha256,export_sha256,model_sha256,policy_sha256)), "invalid scope digest")
        need(type(max_gap) is Fraction and 0<max_gap<=MAX_GAP_SECONDS, "invalid declared gap")
        self.asset = asset_sha256
        self.grant = grant_sha256
        self.export = export_sha256
        self.model = model_sha256
        self.policy = policy_sha256
        self.max_gap = max_gap
        self.last = None
        self.anchors = {}
        self.epochs = dict.fromkeys(FIELDS, 0)
        self.counts = dict.fromkeys(("occurrences", "reviewed_visible", "withheld_context", "fresh_epoch_start",
                                    "same_epoch_paired_match", "same_pixels_readback_conflict",
                                    "paired_baseline_reads", "hypothetical_matched_reuse_reads",
                                    "hypothetical_matched_reader_elapsed_ns"), 0)

    @staticmethod
    def crop(frame, box):
        need(isinstance(box,tuple) and len(box)==4 and all(type(v) is int for v in box),"bad ROI")
        W,H=frame.size; l,t,r,b=box
        need(0<=l<r<=W and 0<=t<b<=H and (r-l)*(b-t)*3<=MAX_CROP_BYTES,"ROI out of bounds")
        return b''.join(frame.rgb[(y*W+l)*3:(y*W+r)*3] for y in range(t,b))

    def step(self, frame:Occurrence):
        # Validate complete input before mutating epoch/counter state.
        need(type(frame) is Occurrence,"invalid occurrence type")
        need((frame.asset_sha256,frame.grant_sha256,frame.export_sha256)==(self.asset,self.grant,self.export),"different asset/grant/export")
        need((frame.model_sha256,frame.policy_sha256)==(self.model,self.policy),"different model/policy")
        need(type(frame.ordinal) is int and frame.ordinal>=0 and type(frame.pts) is int and type(frame.time_base) is Fraction and frame.time_base>0,"invalid native locator")
        need(isinstance(frame.size,tuple) and len(frame.size)==2 and all(type(v) is int and v>0 for v in frame.size),"invalid native shape")
        W,H=frame.size;need(W*H<=MAX_PIXELS and type(frame.rgb) is bytes and len(frame.rgb)==W*H*3 and sha(frame.rgb)==frame.native_rgb_sha256,"stale native RGB or oversize")
        need(type(frame.shot_id) is str and 0<len(frame.shot_id)<=256 and type(frame.cut) is bool and frame.view in ("verified_own","scout","replay","unknown"),"invalid view context")
        need(type(frame.observations) is tuple and len(frame.observations)==len(FIELDS) and all(type(o) is Observation for o in frame.observations) and set(o.field for o in frame.observations)==set(FIELDS),"must include exactly one review per field")
        crops={}
        for o in frame.observations:
            need(o.visibility in ("verified_own_visible","hidden","unknown") and digest(o.context_review_sha256),"invalid visibility review commitment")
            if o.visibility=="verified_own_visible":
                need(frame.view=="verified_own" and digest(o.layout_context_sha256),"visible claim in unverified view/layout")
                need(digest(o.baseline_readback_sha256) and type(o.baseline_elapsed_ns) is int and o.baseline_elapsed_ns>=0,"missing complete paired baseline read")
                crops[o.field]=self.crop(frame,o.roi)
            else:
                need(o.roi is None and o.layout_context_sha256 is None and o.baseline_readback_sha256 is None and o.baseline_elapsed_ns is None,"withheld context must have no crop or baseline claim")
        current=frame.pts*frame.time_base
        barrier=None
        if self.last is not None:
            last_ord,last_time,last_shot,last_view,last_size,last_tb=self.last
            need(frame.ordinal>last_ord and current>last_time,"duplicate/reordered native occurrence")
            if frame.ordinal!=last_ord+1:barrier="source_ordinal_gap"
            elif current-last_time>self.max_gap:barrier="source_time_gap"
            elif frame.time_base!=last_tb:barrier="source_clock_change"
            elif frame.cut or frame.shot_id!=last_shot:barrier="shot_cut"
            elif frame.view!=last_view:barrier="view_change"
            elif frame.size!=last_size:barrier="native_shape_change"
        else:barrier="first_occurrence"
        anchors={} if barrier else dict(self.anchors)
        epochs=dict(self.epochs);counts=dict(self.counts);counts["occurrences"]+=1
        decisions=[]
        for o in frame.observations:
            f=o.field;previous=anchors.get(f)
            locator={"ordinal":frame.ordinal,"pts":frame.pts,"time_base":[frame.time_base.numerator,frame.time_base.denominator],
                     "native_rgb_sha256":frame.native_rgb_sha256,"context_review_sha256":o.context_review_sha256}
            if f not in crops:
                anchors.pop(f,None);counts["withheld_context"]+=1
                decisions.append({"field":f,"decision":"context_withheld_invalidated","reason":o.visibility,
                                  "origin_evidence":None,"current_occurrence":locator,"new_independent_confirmation":False})
                continue
            raw=crops[f];counts["reviewed_visible"]+=1;counts["paired_baseline_reads"]+=1
            same=previous is not None and previous.roi==o.roi and previous.layout==o.layout_context_sha256 and previous.crop==raw
            def new_anchor():
                epochs[f]+=1;anchors[f]=Anchor(epochs[f],o.roi,o.layout_context_sha256,
                    frame.ordinal,frame.pts,frame.time_base,frame.native_rgb_sha256,o.context_review_sha256,raw,o.baseline_readback_sha256)
            if same and previous.baseline==o.baseline_readback_sha256:
                decision="same_epoch_paired_match";reason="exact_bytes_roi_layout_and_readback"
                counts[decision]+=1;counts["hypothetical_matched_reuse_reads"]+=1
                counts["hypothetical_matched_reader_elapsed_ns"]+=o.baseline_elapsed_ns
            elif same:
                decision="same_pixels_readback_conflict";reason="paired_baseline_disagreed_reuse_forbidden"
                counts[decision]+=1;new_anchor()
            else:
                decision="fresh_epoch_start";reason=barrier or ("prior_context_missing" if previous is None else "roi_layout_or_crop_changed")
                counts[decision]+=1;new_anchor()
            anchor=anchors[f]
            origin={"ordinal":anchor.origin_ordinal,"pts":anchor.origin_pts,
                    "time_base":[anchor.origin_time_base.numerator,anchor.origin_time_base.denominator],
                    "native_rgb_sha256":anchor.origin_native_rgb_sha256,
                    "context_review_sha256":anchor.origin_context_review_sha256}
            decisions.append({"field":f,"decision":decision,"reason":reason,"epoch":anchor.epoch,
                              "crop_sha256":sha(raw),"origin_evidence":origin,"current_occurrence":locator,
                              "new_independent_confirmation":False,
                              "hypothetical_reuse_eligible":decision=="same_epoch_paired_match"})
        self.anchors=anchors;self.epochs=epochs;self.counts=counts
        self.last=(frame.ordinal,current,frame.shot_id,frame.view,frame.size,frame.time_base)
        return {"scope":"private_paired_hypothesis_only","barrier":barrier,"decisions":decisions}

    def aggregate(self):
        return {"schema":"tftleopard-hud-epoch-audit/1","scope":"paired_replay_hypothetical_reuse_no_game_state",
                "counts":dict(self.counts),"actual_reader_skips":0,
                "cache_timing_measured":False,"new_independent_confirmation_claimed":False,
                "current_game_state_produced":False,"qualification_claimed":False}
