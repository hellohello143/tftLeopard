"""Pure optional candidate-sidecar adapter, not a rights checker or gameplay fact API.
Caller must already have verified a matching completed-game analyze_local grant and provenance.
This optimization has only been parity-tested on 640×640 RGB; unsupported sizes are refused.
"""
import hashlib
from pathlib import Path
import re, math
import numpy as np
from optimized_proposals_v2 import detect_hybrid
def candidate_sidecar(rgb,model,threshold,*,source_sha256,source_rgb_sha256,model_sha256,profile_sha256):
    for h in (source_sha256,source_rgb_sha256,model_sha256,profile_sha256):
        if not isinstance(h,str) or not re.fullmatch('[a-f0-9]{64}',h):raise ValueError('missing evidence SHA256')
    if not isinstance(rgb,np.ndarray) or rgb.shape!=(640,640,3) or rgb.dtype!=np.uint8:raise ValueError('unvalidated native geometry; expected reviewed 640x640 RGB')
    if hashlib.sha256(b'RGB:640x640:'+rgb.tobytes()).hexdigest()!=source_rgb_sha256:raise ValueError('frame hash mismatch')
    if not isinstance(threshold,(float,int)) or not math.isfinite(threshold) or not 0<=threshold<=1:raise ValueError('invalid marker score threshold')
    rows=detect_hybrid(rgb,model,threshold)
    impl=Path(__file__).with_name('optimized_proposals_v2.py')
    return dict(schema='experimental_entity_candidates/1',source_sha256=source_sha256,source_rgb_sha256=source_rgb_sha256,profile_sha256=profile_sha256,model_sha256=model_sha256,implementation_sha256=hashlib.sha256(impl.read_bytes()).hexdigest(),source_dimensions=[640,640],mode='frozen_v2_learned_marker_heuristic_body_optimized',raw_score_type='frozen synthetic marker score, not real confidence of identity',candidate_list_complete=False,candidate_only=True,confirmed_gameplay=False,retrospective_only=True,training_or_publication_authorized=False,candidates=rows)
