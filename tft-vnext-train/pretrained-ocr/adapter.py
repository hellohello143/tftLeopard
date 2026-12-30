"""Local public PP-OCRv6 Tiny ONNX candidate adapter. Fixed synthetic-cal threshold only."""
from probe import Reader,candidate,accept,roi_hash
_reader=None
def load():
 global _reader
 if _reader is None:_reader=Reader()
def predict_crop(crop,field):
 load();a=candidate(_reader,crop,field);v,s,reason=accept(a,.90,2)
 return {'value':v,'score':s,'reason':reason,'score_type':'uncalibrated_min_mean_CTC_score_across_agreeing_preprocessing_views','synthetic_threshold':.90,'attempts':a}
