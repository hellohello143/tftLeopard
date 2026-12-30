"""Non-pickle inference using verified numerical NPZ arrays. Does not load joblib at runtime."""
import numpy as np
import json
from pathlib import Path
import glyph_model as gm
ROOT=Path(__file__).resolve().parent

def softmax(z):
    a=z-z.max(axis=1,keepdims=True)
    e=np.exp(a);return e/e.sum(axis=1,keepdims=True)
class Linear:
    def __init__(self,a,b):self.a=a;self.b=b
    def decision_function(self,x):return x@self.a.T+self.b
class Logistic(Linear):
    def __init__(self,a,b,classes):
        super().__init__(a,b);self.classes_=classes
    def predict_proba(self,x):
        z=self.decision_function(x)
        if z.shape[1]==1:
            p=1/(1+np.exp(-np.clip(z[:,0],-700.,700.)));return np.c_[1-p,p]
        return softmax(z)
class MLP:
    def __init__(self,layers):self.layers=layers
    def predict_proba(self,x):
        for i,(a,b) in enumerate(self.layers):
            x=x@a+b
            if i<len(self.layers)-1:x=np.maximum(x,0)
        return softmax(x)
def load(path=ROOT/"weights.npz"):
    with np.load(path,allow_pickle=False) as z:
        metadata=json.loads(str(z["metadata"]))
        w={"classifier":Linear(z["linear_coef"],z["linear_intercept"]),
           "calibrator":Logistic(z["cal_coef"],z["cal_intercept"],z["cal_classes"]),
           "thresholds":{k:float('inf') if v is None else v for k,v in metadata["thresholds"].items()}}
        if metadata.get("mlp_layers",0):
            w["mlp"]=MLP([(z[f"mlp_coef_{i}"],z[f"mlp_intercept_{i}"]) for i in range(metadata["mlp_layers"])])
        if metadata.get("length_fields"):
            w["length_heads"]={f:Logistic(z[f"len_{i}_coef"],z[f"len_{i}_intercept"],z[f"len_{i}_classes"]) for i,f in enumerate(metadata["length_fields"])}
    return w
_CACHE=None
def predict_crop(crop,field):
    global _CACHE
    if _CACHE is None:_CACHE=load()
    d=gm.infer_raw(crop,field,_CACHE)
    if d["value"] is not None and d["score"]<_CACHE["thresholds"].get(field,float("inf")):d={**d,"value":None,"reason":"below_synthetic_calibrated_acceptance_threshold"}
    return d
