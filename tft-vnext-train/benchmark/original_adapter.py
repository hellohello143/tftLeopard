"""Unmodified original OCR with legacy per-field grammar but no manual visibility gate."""
import re,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'tft-intelligence/workstreams/vision'))
from vision import ocr
PATTERNS={'phase.round_raw':r'[1-9]\s*-\s*[1-9]','lobby.level':r'(?:Lvl\.?\s*)?(?:[1-9]|10)','economy.gold':r'[0-9]{1,3}'}
def predict_crop(crop,field):
 candidate,score,reason=ocr(crop,{'pattern':PATTERNS[field],'min_score':.6,'lang':'eng'})
 value=None if candidate is None else re.sub(r'\s','',candidate) if field=='phase.round_raw' else int(re.search(r'\d+',candidate).group())
 return dict(value=value,score=score,reason=reason)
