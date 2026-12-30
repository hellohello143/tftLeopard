"""Golden-specific experimental hybrid; stage/level retain frozen tiny-heavy models."""
from predictor import predict_with_model,HERE
from tiny_predictor import predict_crop as tiny_predict
def predict_crop(crop,field):
    return predict_with_model(crop,field,HERE/'gold-variant') if field=='economy.gold' else tiny_predict(crop,field)
