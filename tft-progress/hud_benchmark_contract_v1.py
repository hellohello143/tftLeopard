"""Immutable small source/value/ROI contract for local HUD benchmark V2.2.

The five primitives are extracted verbatim from the source QA contract;
the original full QA evaluator remains independently versioned.
"""
import re
FIELDS=("phase.round_raw","lobby.level","economy.gold")

def ensure(condition,message):
    if not condition: raise ValueError(message)
def valid_sha(s): return isinstance(s,str) and re.fullmatch(r"[a-f0-9]{64}",s) is not None
def value_valid(f,v):
    if v is None:return True
    if f==FIELDS[0]:return type(v) is str and re.fullmatch(r"[1-9][0-9]?-[1-9][0-9]?",v) is not None
    return type(v) is int and (1<=v<=20 if f==FIELDS[1] else 0<=v<=999999)
def roi_valid(v,w,h):
    return isinstance(v,(list,tuple)) and len(v)==4 and all(type(x) is int for x in v) and 0<=v[0]<v[2]<=w and 0<=v[1]<v[3]<=h
def exact_equal(a,b):return type(a) is type(b) and a==b
