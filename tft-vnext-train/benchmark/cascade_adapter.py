"""Exploratory dev cascade: faster fixed 0.90 PP gate then prior Tesseract fallback.
Does not cross-check accepted PP candidates; therefore not same risk as union/consensus.
"""
import sys
from pathlib import Path
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'pretrained-ocr'))
from adapter import predict_crop as pp
from tuned_adapter import predict_crop as fallback
def predict_crop(crop,field):
 a=pp(crop,field)
 if a['value'] is not None:return {**a,'reason':'pretrained_first_accept'}
 b=fallback(crop,field)
 return {**b,'reason':'dev_fallback_accept' if b['value'] is not None else 'both_readers_abstained'}
