"""Read-only, offline post-match roster corroboration. Never a source of labels."""
import argparse
import hashlib
import io
import json
import re
import sys
from collections import Counter
from pathlib import Path

from PIL import Image

SCHEMA = Path(__file__).resolve().parents[2] / 'tft-intelligence/workstreams/schema'
sys.path.insert(0, str(SCHEMA))
from match_import import (MAX_PAYLOAD_BYTES, MAX_RECEIPT_BYTES, positive_version,
                          read_exact_json, verify_receipt)

CAPTURE = 'tftleopard-terminal-capture/1'
REVIEW = 'tftleopard-terminal-cards/1'
LIMIT = 24


def check(ok, msg):
    if not ok:
        raise ValueError(msg)


def digest(data):
    return hashlib.sha256(data).hexdigest()


def keys(obj, names):
    check(type(obj) is dict and set(obj) == set(names.split()), 'unexpected document fields')


def bounded(path, limit):
    with Path(path).open('rb') as f:
        data = f.read(limit + 1)
    check(0 < len(data) <= limit, 'invalid artifact size')
    return data


def ident(key):
    return type(key) is str and bool(re.fullmatch(r'[a-zA-Z0-9_.:-]{1,160}', key))


def intersects(b, c):
    return b[0] < c[2] and c[0] < b[2] and b[1] < c[3] and c[1] < b[3]


def cards(review, png):
    keys(review, 'schema image_sha256 game_version scope namespace cards')
    check(review['schema'] == REVIEW and review['image_sha256'] == digest(png)
          and review['scope'] == 'manually_reviewed_terminal_result_cards'
          and review['namespace'] == 'reviewed_exact_match_v1_keys_no_aliasing', 'unbound or wrong review scope')
    with Image.open(io.BytesIO(png)) as im:
        check(im.format == 'PNG' and im.mode == 'RGB' and im.width * im.height <= 16777216
              and getattr(im, 'n_frames', 1) == 1 and not im.getexif(), 'expected bounded, single, unrotated RGB PNG')
        im.load()
        rows = review['cards']
        check(type(rows) is list and 0 < len(rows) <= LIMIT, 'bad review card count')
        boxes = []
        for row in rows:
            keys(row, 'box_xyxy roi_rgb_sha256 character_id tier visible_item_names')
            b = row['box_xyxy']
            check(type(b) is list and len(b) == 4 and all(type(v) is int for v in b)
                  and 0 <= b[0] < b[2] <= im.width and 0 <= b[1] < b[3] <= im.height, 'invalid card crop')
            check(not any(intersects(b, c) for c in boxes), 'reviewed cards overlap')
            boxes.append(b)
            check(row['roi_rgb_sha256'] == digest(im.crop(b).tobytes()), 'card crop does not match image bytes')
            check(ident(row['character_id']), 'each card requires an independently reviewed exact unit key')
            t = row['tier']; ns = row['visible_item_names']
            check(t is None or type(t) is int and 1 <= t <= 9, 'invalid visible tier')
            check(type(ns) is list and len(ns) <= 16 and all(map(ident, ns)), 'invalid visible named item keys')
    return rows


def relation(card, unit):
    missing = False
    for a, b in [('character_id', 'character_id'), ('tier', 'tier')]:
        if card[a] is not None:
            if unit.get(b) is None:
                missing = True
            elif unit[b] != card[a]:
                return None
    items = card['visible_item_names']
    if items:
        if unit.get('itemNames') is None:
            missing = True
        elif Counter(items) - Counter(unit['itemNames']):
            return None
    return 'source_missing' if missing else 'source_supports_all_reviewed_fields'


def maximum(graph, omit_left=None, omit_right=None):
    """Maximum matching cardinality; no chosen matching is ever emitted."""
    assigned = {}
    def augment(i, seen):
        for j in graph[i]:
            if j == omit_right or j in seen:
                continue
            seen.add(j)
            if j not in assigned or augment(assigned[j], seen):
                assigned[j] = i
                return True
        return False
    for i in range(len(graph)):
        if i != omit_left:
            augment(i, set())
    return len(assigned)


def compare(rows, units):
    relations = [[relation(r, u) for u in units] for r in rows]
    possible = [[j for j, x in enumerate(row) if x] for row in relations]
    supported = [[j for j in js if relations[i][j] == 'source_supports_all_reviewed_fields'] for i, js in enumerate(possible)]
    m = maximum(possible)
    summary = []
    for i, js in enumerate(possible):
        # Force i->j and solve the leftover graph. This removes locally possible
        # pairs that cannot occur in ANY maximum-cardinality global assignment.
        available = [{'terminal_unit_index': j, 'compatibility': relations[i][j]} for j in js
                     if 1 + maximum(possible, i, j) == m]
        summary.append({'review_card_index': i, 'alternatives_in_maximum_possible_assignments': available,
                        'may_remain_unassigned': maximum(possible, i) == m})
    return {'reviewed_card_count': len(rows), 'terminal_unit_count': len(units),
            'maximum_pairs_supported_on_all_reviewed_fields': maximum(supported),
            'maximum_pairs_not_contradicted_by_reported_fields': m,
            'minimum_reviewed_cards_without_a_distinct_compatible_row': len(rows) - m, 'cards': summary}


def resolve(doc, ptr):
    """RFC 6901 plain JSON pointers, never paths/URIs or dotted guesses."""
    check(type(ptr) is str and 1 <= len(ptr) <= 2048 and ptr.startswith('/'), 'bad capture pointer')
    for tok in ptr[1:].split('/'):
        check(not re.search(r'~(?![01])', tok), 'invalid JSON pointer escape')
        key = tok.replace('~1', '/').replace('~0', '~')
        if type(doc) is list:
            check(re.fullmatch(r'0|[1-9]\d{0,8}', key) and int(key) < len(doc), 'invalid capture index')
            doc = doc[int(key)]
        else:
            check(type(doc) is dict and key in doc, 'missing capture pointer')
            doc = doc[key]
    return doc


def audit(payload, receipt, image, review, capture, capture_evidence):
    ph, raw = read_exact_json(payload, MAX_PAYLOAD_BYTES)
    rh, rec = read_exact_json(receipt, MAX_RECEIPT_BYTES)
    check(type(rec) is dict, 'invalid receipt'); verify_receipt(rec, ph, rec.get('rights'))
    ch, cap = read_exact_json(capture, 65536)
    keys(cap, 'schema match_id_sha256 puuid_sha256 image_sha256 evidence_sha256 scope source image_local_analysis_rights game_version pointers')
    check(cap['schema'] == CAPTURE and cap['scope'] == 'same_completed_match_participant_terminal_result_screen'
          and cap['source'] == 'independent_capture_session_record_not_roster_inference'
          and cap['image_local_analysis_rights'] in ('own', 'permission', 'licensed'), 'unverified capture scope')
    eh, ev = read_exact_json(capture_evidence, 16 << 20)
    check(type(ev) is dict and not ('info' in ev and 'metadata' in ev), 'a Match-V1 response cannot supply independent capture evidence')
    pts = cap['pointers']; keys(pts, 'match participant frame_sha256 game_version phase')
    check(all(type(x) is str for x in pts.values()) and len(set(pts.values())) == 5, 'capture pointers must be distinct strings')
    check(len({x.rsplit('/', 1)[0] for x in pts.values()}) == 1, 'capture fields must share one session record')
    ek = {k: resolve(ev, ptr) for k, ptr in pts.items()}
    check(all(type(x) is str and x.strip() for x in ek.values()) and digest(ek['match'].encode()) == cap['match_id_sha256']
          and digest(ek['participant'].encode()) == cap['puuid_sha256'] and ek['frame_sha256'] == cap['image_sha256']
          and ek['game_version'] == cap['game_version'] and ek['phase'] == 'terminal_result_screen', 'capture-session fields do not bind to these exact artifacts')
    png = bounded(image, 32 << 20); ih = digest(png)
    vh, rv = read_exact_json(review, 1 << 20)
    check(eh == cap['evidence_sha256'] and ih == cap['image_sha256'] and eh not in (ph, rh, ch, ih, vh), 'missing independent evidence bytes or capture mismatch')
    rows = cards(rv, png)
    check(type(raw) is dict and type(raw.get('info')) is dict and type(raw.get('metadata')) is dict, 'bad match payload')
    meta, info = raw['metadata'], raw['info']
    check(positive_version(meta.get('data_version')) == '2', 'requires tested v2 unit fields')
    mid = meta.get('match_id'); patch = info.get('game_version')
    check(type(mid) is str and mid.strip() and digest(mid.encode()) == cap['match_id_sha256'], 'capture belongs to a different or unknown match')
    check(type(patch) is str and re.search(r'\d+\.\d+', patch) and patch == cap['game_version'] == rv['game_version'], 'missing or different build')
    ps = info.get('participants')
    check(type(ps) is list and 1 <= len(ps) <= 32 and all(type(p) is dict and type(p.get('puuid')) is str and p['puuid'].strip() for p in ps), 'participant key unavailable')
    ids = [p['puuid'] for p in ps]; mids = meta.get('participants')
    check(type(mids) is list and all(type(x) is str for x in mids) and len(set(ids)) == len(ids) and Counter(mids) == Counter(ids), 'participant lists disagree or contain repeats')
    pidx = [i for i, p in enumerate(ps) if digest(p['puuid'].encode()) == cap['puuid_sha256']]
    check(len(pidx) == 1, 'unknown participant')
    us = ps[pidx[0]].get('units')
    check(type(us) is list and len(us) <= LIMIT, 'terminal units missing/null/oversize')
    for u in us:
        check(type(u) is dict and (u.get('character_id') is None or ident(u['character_id'])), 'malformed terminal unit')
        check(u.get('tier') is None or type(u['tier']) is int and 1 <= u['tier'] <= 9, 'malformed terminal tier')
        ns = u.get('itemNames'); check(ns is None or type(ns) is list and len(ns) <= 16 and all(map(ident, ns)), 'malformed named items')
    report = compare(rows, us)
    return {'schema': 'tftleopard-terminal-roster-audit/1', 'access': 'private_retrospective_review_only',
            'identities_or_training_labels_emitted': False, 'timestamps_inferred': False,
            'scope_and_linkage_human_attested_not_authenticated': True,
            'evidence': {'match_payload_sha256': ph, 'match_receipt_sha256': rh, 'capture_record_sha256': ch,
                         'capture_evidence_sha256': eh, 'review_sha256': vh, 'encoded_image_sha256': ih,
                         'participants_units_pointer': f'/info/participants/{pidx[0]}/units', 'review_cards_pointer': '/cards'}, **report}


if __name__ == '__main__':
    a = argparse.ArgumentParser(description=__doc__)
    for key in ('payload', 'receipt', 'image', 'review', 'capture', 'capture-evidence'):
        a.add_argument('--' + key, type=Path, required=True)
    print(json.dumps(audit(**vars(a.parse_args())), indent=2))
