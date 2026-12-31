"""Opt-in precision check for the specific source640 V2 whole-label reader."""
from __future__ import annotations
from copy import copy
from PIL import Image
FIELD = 'lobby.level'
REASON = 'explicit_own_level_prefix_and_source_complete_digit'

def verify(im, result, read, parse):
    """Never mutate baseline records. Only newly examined conflict can veto a value."""
    f = result['fields'][FIELD]
    audit = {'new_reads': 0, 'third_agrees': 0, 'third_unparsed': 0, 'third_conflicts': 0}
    if f.get('value') is None or f.get('reason') != REASON:
        return result, audit
    seen = set()
    for a in f.get('attempts', ()):
        rb = a['readback']
        if a.get('source') != REASON or rb.get('value') != f['value']:
            continue
        views = rb['whole_label_views']
        if len(views) != 2:
            continue  # V2 has already seen all three when not taking the two-view exit.
        proposed = (views[0]['prefix'], views[0]['value'])
        if not (proposed[1] == f['value'] and
                all((v['prefix'], v['value']) == proposed and v['score'] >= .85 for v in views)):
            raise ValueError('unexpected early-exit evidence; wrong baseline version?')
        box = tuple(a['label_roi'])
        if box in seen:
            continue
        seen.add(box)
        c = im.crop(box)
        raw, _ = read(c.resize((c.width*2, c.height*2), Image.Resampling.BICUBIC))
        observed = parse(raw)
        audit['new_reads'] += 1
        key = 'third_unparsed' if observed is None else 'third_agrees' if observed == proposed else 'third_conflicts'
        audit[key] += 1
    if not audit['third_conflicts']:
        return result, audit
    out = copy(result); out['fields'] = dict(result['fields'])
    out['fields'][FIELD] = dict(f, value=None, roi=None, reason='conflicting_third_complete_level_label')
    return out,audit
