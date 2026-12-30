"""Independent tiny-heavy synthetic model using same legacy ROI semantics."""
from predictor import predict_with_model,HERE
def predict_crop(crop,field):
    return predict_with_model(crop,field,HERE/"tiny-variant")
