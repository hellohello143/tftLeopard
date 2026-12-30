"""Local PP-OCRv6 medium selected synthetic calibration gate; not deployed."""
from medium_probe import Medium,candidate,accept
_reader=None
def load():
 global _reader
 if _reader is None:_reader=Medium()
def predict_crop(crop,field):
 load();a=candidate(_reader,crop,field);v,s,reason=accept(a,.50,2)
 return {'value':v,'score':s,'reason':reason,'score_type':'uncalibrated_min_mean_CTC_score_across_agreeing_preprocessing_views','synthetic_threshold':.50,'attempts':a}
