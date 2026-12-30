"""Prospective 640-only conservative panel transfer.

Old paired development OCR gave 0/3 exact literals: intentionally abstain
literal/name-to-reference corroboration at native 640. Independently reviewed
complete portrait, header, and item-group visibility remain separate gates.
No body association/identity, unit-star tier or equipment ownership.
"""
import json
from shop_evidence_cascade import ROOT,ReferenceMatcher
from panel640_visible_evidence_candidate import panel640_candidates
class PortraitOnly:
 def __init__(self):
  self.matcher=ReferenceMatcher(json.loads((ROOT/'catalog.json').read_text()),ROOT/'private')
  self.th=json.loads((ROOT/'PUBLIC-REFERENCE-AGGREGATE.json').read_text())['threshold']
 def candidate(self,*args):raise RuntimeError('640 literal route prohibited')
def guarded_panel640(im,source_sha256,reviewed,locale,engine,competitors=(),competitor_set_complete_reviewed=False):
 r=reviewed.copy() if isinstance(reviewed,dict) else reviewed
 if isinstance(r,dict):r['literal_name_visibility']='unknown'
 out=panel640_candidates(im,source_sha256,r,locale,engine,competitors,competitor_set_complete_reviewed)
 lit=out['panel_literal']
 if lit.get('literal_text_candidate') is not None or lit.get('corroborated_reference_candidate') is not None:raise ValueError('640 literal guard breached')
 lit['literal_status']='not_attempted_640_resolution_guard'
 return out
