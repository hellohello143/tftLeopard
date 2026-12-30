"""Fixed per-field experiment: tiny stage/level; gold requires tiny and wider gold agreement."""
from tiny_predictor import predict_crop as tiny_predict
from gold_predictor import predict_crop as gold_predict
def predict_crop(crop,field):
    t=tiny_predict(crop,field)
    if field!='economy.gold':return t
    g=gold_predict(crop,field)
    agree=t['value'] is not None and t['value']==g['value']
    return {**t,'value':t['value'] if agree else None,'score':min(t['score'],g['score']),
            'reason':'accepted_gold_agreement' if agree else 'gold_model_disagreement_or_abstention',
            'tiny_value':t['value'],'tiny_score':t['score'],'tiny_reason':t['reason'],'tiny_raw':t['raw_sequence'],
            'gold_value':g['value'],'gold_score':g['score'],'gold_reason':g['reason'],'gold_raw':g['raw_sequence'],
            'score_type':'minimum of two synthetic-only gold slot scores, not TFT calibrated'}
