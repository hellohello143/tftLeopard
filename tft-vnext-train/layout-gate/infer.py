"""Run frozen research gate on one local, authorized image; JSON proposals only."""
import argparse, hashlib,json
from pathlib import Path
from PIL import Image
import joblib
from model import candidate
P=Path(__file__).resolve().parent
if __name__=='__main__':
 ap=argparse.ArgumentParser(description=__doc__)
 ap.add_argument('image',type=Path)
 a=ap.parse_args()
 manifest=json.loads((P/'manifest.json').read_text());weight=P/'layout-gate.joblib'
 if hashlib.sha256(weight.read_bytes()).hexdigest()!=manifest['weights_sha256']:raise SystemExit('model hash mismatch')
 # Only load the locally supplied checksum-bound project model. Joblib is Python serialization.
 model=joblib.load(weight)
 with Image.open(a.image) as img:
  w,h=img.size
  out=candidate(model,img)
 print(json.dumps({'mode':'synthetic_research_candidate_only','dimensions':[w,h],'model_sha256':manifest['weights_sha256'],'inference':out},indent=2))
