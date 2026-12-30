"""Rerun pre-existing dev-tuned OCR recipes over canonical outer ROI incl hidden.
Legacy level inner crop [15,0,30,19] relative to original [90,518,125,537].
No truth visibility gate. Recipes are still tuned on the known examples.
"""
import re,sys,collections
from pathlib import Path
root=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(root/'tft-cloud-test'));sys.path.insert(0,str(root/'tft-vision-next/ocr-specialist'))
from ocr_ensemble import recognize
from stage_diagnostic import ink,read,views
def predict_crop(crop,field):
 if field=='phase.round_raw':
  g=ink(crop);votes=collections.defaultdict(set);scores=collections.defaultdict(list)
  if g:
   for i,u in enumerate(views(g)):
    for psm in (7,8,13):
     v,s=read(u,'123456789-',psm)
     if re.fullmatch('[1-9]-[1-9]',v) and s is not None and s>=.65:votes[v].add(i);scores[v].append(s)
  value=next(iter(votes)) if len(votes)==1 and len(next(iter(votes.values())))>=2 else None
  return dict(value=value,score=max(scores[value]) if value else None,reason=None if value else 'no_unambiguous_stage_consensus')
 if field=='lobby.level':
  if crop.size!=(35,19):return dict(value=None,score=None,reason='unsupported_legacy_level_roi_size')
  crop=crop.crop((15,0,30,19))
 v,s,_=recognize(crop,field)
 return dict(value=int(v) if v is not None else None,score=s,reason=None if v is not None else 'no_unambiguous_consensus')
