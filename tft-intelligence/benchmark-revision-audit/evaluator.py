"""Scalar exact opportunity scoring. Unknown/hidden values never become empty."""
from collections import Counter
import math
STATUSES=('readable','hidden','occluded','unreadable','ambiguous','unknown','not_applicable')
TYPES=('string','integer','boolean')
def need(ok,msg):
    if not ok:raise ValueError(msg)
def typed(v,typ):
    return (type(v) is str and 0<len(v)<=512 and bool(v.strip())) if typ=='string' else type(v) is int if typ=='integer' else type(v) is bool if typ=='boolean' else False
def classify(label,prediction,in_universe,typ):
    status=label['status'];need(status in STATUSES,'invalid label state')
    if status=='readable':need(typed(label['value'],typ),'invalid label literal')
    else:need(label['value'] is None,'nonreadable label has value')
    if not in_universe:
        need(prediction is None,'prediction outside its declared universe')
        return 'readable_out_of_run_scope' if status=='readable' else status+'__out_of_run_scope'
    if prediction is None:p='missing_prediction';value=None
    else:
        p=prediction['status'];value=prediction['value'];need(p in ('candidate','abstain','unavailable'),'invalid prediction state')
        need(typed(value,typ) if p=='candidate' else value is None,'invalid prediction literal')
    if status=='readable':
        if p=='candidate':return 'correct' if type(value) is type(label['value']) and value==label['value'] else 'wrong'
        return 'readable_'+p
    return status+'__'+p
def summarize(outcomes):
    c=Counter(outcomes);readable=c['correct']+c['wrong']+sum(c['readable_'+p] for p in ('out_of_run_scope','missing_prediction','abstain','unavailable'))
    outside=c['readable_out_of_run_scope'];inside=readable-outside
    return {'opportunities':sum(c.values()),'readable_total':readable,'readable_in_run_scope':inside,'readable_out_of_run_scope':outside,
            'correct':c['correct'],'wrong':c['wrong'],'readable_abstain':c['readable_abstain'],'readable_unavailable':c['readable_unavailable'],
            'readable_missing_prediction':c['readable_missing_prediction'],
            'exact_accuracy_full_readable':c['correct']/readable if readable and not outside else None,
            'exact_accuracy_readable_in_run_scope':c['correct']/inside if inside else None,
            'outcomes':dict(sorted(c.items()))}
