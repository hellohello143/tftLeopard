"""Opt-in source-bound visible-text capability advisory; no model invocation or default change."""
import hashlib,importlib.util,re
from pathlib import Path
HERE=Path(__file__).resolve().parent
PRIOR=HERE.parent/'wave3-dictionary-capability/audit.py'
PIN='73e15162898440e73e7397fdeba7fe6e9e078422869617a5d1f0f4a8c68c4668'
FIELDS={'shop_name','shop_price','stage','level','gold','level_label'}
SIG=('source_sha256','roi_sha256','review_receipt_sha256')
STATES={'visible_literal','visible_canonical_numeric','hidden','occluded_partial','unreadable','unknown'}
MODELS={'ppocrv6_tiny','ppocrv6_medium','ppocrv5_mobile','tesseract_eng_lexical_only'}
def load_prior():
    if hashlib.sha256(PRIOR.read_bytes()).hexdigest()!=PIN:raise ValueError('dictionary source not pinned')
    s=importlib.util.spec_from_file_location('wave3_dict',PRIOR);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
def valid_digest(v):return isinstance(v,str) and re.fullmatch('[0-9a-f]{64}',v) is not None
def scripts(s):
    # Only observed Unicode literal content, NEVER source locale or a guessed language.
    return {'hangul':any('\u1100'<=c<='\u11ff' or '\u3130'<=c<='\u318f' or '\uac00'<=c<='\ud7af' for c in s),
            'thai':any('\u0e00'<=c<='\u0e7f' for c in s),
            'ascii_numeric_punctuation_only':all(c in '0123456789-., ' for c in s)}
def base(status,field=None):
    return {'status':status,'field':field,'visible_text':None,'model_dictionary_support':{},'default_policy_unchanged':True,'selected_model':None,'accepted_identity_or_game_state':None,'language_from_script_or_numeric':None}
def assess(evidence,binding,models):
    """No caller assertion is treated as authenticated. Caller must provide the
    separate verified source/ROI/review receipt commitments; this compares exact
    values. Actual review trust, image ownership and pixel binding occur outside
    this advisory. Never use predictions or locale hints as the reference.
    Returned visible text is private, pass-through only; do not export rows.
    """
    if not isinstance(evidence,dict) or not isinstance(binding,dict):return base('invalid_or_unbound_evidence')
    if set(evidence)!=set(SIG)|{'schema','field','visibility','text'} or set(binding)!=set(SIG):return base('invalid_or_unbound_evidence')
    if evidence['schema']!='independently_reviewed_visible_text_v1' or evidence['field'] not in FIELDS or evidence['visibility'] not in STATES:return base('invalid_or_unbound_evidence')
    f=evidence['field'];v=evidence['visibility'];s=evidence['text']
    if not all(valid_digest(evidence[k]) and evidence[k]==binding[k] for k in SIG):return base('invalid_or_unbound_evidence')
    if v not in ('visible_literal','visible_canonical_numeric'):
        return base('unavailable_visible_evidence',f) if s is None else base('invalid_or_unbound_evidence',f)
    if type(s) is not str or not s or s.isspace() or len(s)>256:return base('invalid_or_unbound_evidence',f)
    if v=='visible_canonical_numeric':
        # Format check only: this is a reviewed numeric representation,
        # not a grammar/threshold/accepted field policy and no range imputation.
        pat='[0-9]+-[0-9]+' if f=='stage' else '[0-9]+' if f in {'level','gold','shop_price'} else None
        if pat is None or not re.fullmatch(pat,s):return base('invalid_or_unbound_evidence',f)
    if not isinstance(models,dict) or set(models)!=MODELS:raise ValueError('exact audited registry required')
    previous=load_prior()
    support={k:previous.tesseract_lexical(s,d) if k.startswith('tesseract') else previous.segmentable(s,d) for k,d in models.items()}
    default='tesseract_eng_lexical_only' if f=='shop_name' else 'ppocrv6_tiny'
    # A representable dictionary is NOT eligibility, confidence, legal script
    # proof, new recognizer activation or factual output. Existing path unchanged.
    status='default_dictionary_can_represent' if support[default] else 'alternative_dictionary_can_represent_not_validated' if any(support.values()) else 'unsupported_visible_literal_by_local_inventory'
    z=base(status,f)
    z.update(visible_text=s,model_dictionary_support=support,reference_kind=v,observed_script_tokens=scripts(s))
    return z
def audited_models():
    return load_prior().get_models()

def route_reviewed(evidence,binding):
    """Production-facing research entry: load only exact local audited metadata.
    No inference or fallback execution, ever. Caller may reuse a verified
    registry inside its own bounded batch using assess (testable primitive).
    """
    return assess(evidence,binding,audited_models())
