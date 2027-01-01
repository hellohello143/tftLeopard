"""Optional single-calibration diagnostic replay scorer; no qualification."""
import re
from hud_score import score
SCHEMA = 'tft-vision/0.3.1'
SOURCE_CLASSES = ('authorized_gameplay', 'synthetic_fixture')
def score_profile(rows, truth, calibration_sha256, source_class):
    if not isinstance(calibration_sha256, str) or not re.fullmatch(r'[0-9a-f]{64}', calibration_sha256):
        raise ValueError('Explicit calibration SHA-256 required')
    if source_class not in SOURCE_CLASSES:
        raise ValueError('Explicit supported source class required')
    def stable_rows():
        for row in rows:
            if not isinstance(row, dict): raise ValueError('Expected a sample object')
            if row.get('calibration_sha256') != calibration_sha256: raise ValueError('Calibration profile mismatch')
            if row.get('schema_version') != SCHEMA: raise ValueError('Replay schema mismatch')
            if row.get('source_class') != source_class: raise ValueError('Replay source class mismatch')
            yield row
    return {**score(stable_rows(), truth), 'calibration_sha256': calibration_sha256, 'source_class': source_class, 'schema_version': SCHEMA, 'qualification': False}
