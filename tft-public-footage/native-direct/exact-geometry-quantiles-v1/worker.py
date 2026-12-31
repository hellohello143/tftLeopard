"""Factory for a NEW dedicated CPU OCR worker; never install into a live service."""
import hashlib
import sys
from pathlib import Path
from types import FunctionType,SimpleNamespace

P=Path(__file__).resolve().parent.parent
PINS={'native720_stage_track_fallback.py':'09779cf1f2018b0ec8c2fd01988f7bfd5c4d941344ead069f1b2501a185ee71c','native720_exact_speed.py':'9b4c708bf49593e17ca3abad2c24fa3d2efdebbb9ff124dfeecbc3b60e53f20d','lowres_exact_geometry.py':'96c17daaa82a3aa885097449ac2e2c33e7fe36c3a5a4be79c476ad7048e0f4f0'}

def _bind(fn,**dependencies):
    # Isolated bindings for the explicitly named call path; do not edit frozen modules.
    return FunctionType(fn.__code__,dict(fn.__globals__,**dependencies),fn.__name__,fn.__defaults__,fn.__closure__)

def paired():
    for name,pin in PINS.items():
        if hashlib.sha256((P/name).read_bytes()).hexdigest()!=pin:
            raise RuntimeError('frozen source dependency mismatch: '+name)
    sys.path.insert(0,str(P))
    import native720_stage_track_fallback as track
    import native720_exact_speed as base
    from hud_roi_quantiles_v1 import candidate_boxes_exact
    track.configure()  # existing compact reader is a dedicated, single-policy startup
    b1=_bind(base.predict_fast_base_exact,candidate_boxes_fast=candidate_boxes_exact)
    b2=_bind(base.predict_coin_guarded_exact,predict_fast_base_exact=b1)
    b3=_bind(base.predict,predict_coin_guarded_exact=b2)
    props=_bind(track.proposals,candidate_boxes_fast=candidate_boxes_exact)
    fall=_bind(track.fallback,proposals=props)
    improved=_bind(track.predict,base=SimpleNamespace(predict=b3),fallback=fall)
    return track.predict,improved
