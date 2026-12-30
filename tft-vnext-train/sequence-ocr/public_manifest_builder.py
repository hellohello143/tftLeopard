"""List synthetic-safe artifacts for repo staging. Explicit allowlist; historical reports never enter it."""
from pathlib import Path
from hashlib import sha256
import json
here=Path(__file__).resolve().parent
safe=['train_ocr.py','predictor.py','tiny_variant.py','tiny_predictor.py','dual_model_predictor.py','strict_calibration.py','strict_predictor.py','strict_tiny_calibration.py','strict_tiny_predictor.py','agreement_predictor.py','audit_synthetic.py','exact_string_calibration_audit.py','test_api.py','evaluate_frames.py','public_manifest_builder.py','requirements-reference.txt','tesseract-version.txt','font_manifest.json','README.md','integration.md',
    'stage-weights.npz','numeric-weights.npz','stage-metrics.json','numeric-metrics.json','stage-synthetic-slices.json','numeric-synthetic-slices.json','strict-calibration.json','strict-tiny-calibration.json','exact-string-calibration-audit.json','train.log','tiny-train.log','validation-tests.log','tiny-variant/stage-weights.npz','tiny-variant/numeric-weights.npz','tiny-variant/stage-metrics.json','tiny-variant/numeric-metrics.json']
safe.extend('font-licenses/'+p.name for p in sorted((here/'font-licenses').glob('*.txt')))
if (here/'gold-variant/gold-metrics.json').is_file():
    safe.extend(['gold_specialist.py','gold_predictor.py','gold_agreement_predictor.py','gold-variant/numeric-weights.npz','gold-variant/gold-metrics.json','gold-train.log'])
files=[]
for f in sorted(safe):
    p=here/f
    if p.is_file():
        files.append({'path':f,'bytes':p.stat().st_size,'sha256':sha256(p.read_bytes()).hexdigest()})
report={'scope':'original procedural-font synthetic models/code and openly licensed font notices; no game image, font binary, source-specific historical prediction rows or private source manifest included','weights_license_context':'learned numeric arrays from locally licensed rendered glyphs only; see font_manifest and notices','files':files}
(here/'public-safe-manifest.json').write_text(json.dumps(report,indent=2)+'\n')
