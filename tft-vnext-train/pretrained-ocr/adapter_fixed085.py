"""Predeclared exploratory 0.85 gate. Not selected on synthetic calibration; not production."""
from adapter import load
import adapter
from probe import candidate,accept
def predict_crop(crop,field):
 load();a=candidate(adapter._reader,crop,field);v,s,reason=accept(a,.85,2)
 return {'value':v,'score':s,'reason':reason,'score_type':'uncalibrated_CTC_agreement_exploratory_fixed_threshold','synthetic_threshold':.85,'attempts':a}
