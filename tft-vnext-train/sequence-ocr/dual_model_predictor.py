"""Fixed agreement of broad and tiny-heavy independently trained checkpoints."""
from predictor import predict_crop as broad_predict
from tiny_predictor import predict_crop as tiny_predict
def predict_crop(crop,field):
    b=broad_predict(crop,field); t=tiny_predict(crop,field)
    agree=b['value'] is not None and b['value']==t['value']
    return {**b,'value':b['value'] if agree else None,'score':min(b['score'],t['score']),
            'reason':'accepted_model_agreement' if agree else 'model_disagreement_or_abstention',
            'broad_candidate':b['value'],'broad_score':b['score'],'broad_reason':b['reason'],'broad_raw':b['raw_sequence'],
            'tiny_candidate':t['value'],'tiny_score':t['score'],'tiny_reason':t['reason'],'tiny_raw':t['raw_sequence'],
            'score_type':'minimum of two synthetic-only slot scores, not a TFT probability'}
