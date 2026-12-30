"""Broad checkpoint plus strictly synthetic 1% nominal error threshold."""
import json
from functools import lru_cache
from predictor import predict_with_model,HERE,FIELDS
@lru_cache(maxsize=1)
def rules():return json.loads((HERE/"strict-calibration.json").read_text())
def predict_crop(crop,field):
    return predict_with_model(crop,field,HERE,rules()[FIELDS[field]]["strict_threshold"])
