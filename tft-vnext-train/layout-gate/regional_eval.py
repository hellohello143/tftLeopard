"""Historical exploratory replay of independently trained second arm; no calibration."""
from pathlib import Path
import argparse,hashlib,json,joblib
import historical
from regional import regional_candidate
P=Path(__file__).resolve().parent
if __name__=='__main__':
 arg=argparse.ArgumentParser();arg.add_argument('--diagnostics',type=Path,required=True);a=arg.parse_args()
 m=json.loads((P/'regional/manifest.json').read_text())
 bp=P/'layout-gate.joblib'
 if hashlib.sha256(bp.read_bytes()).hexdigest()!=m['base_weight_sha256']:raise ValueError('base hash mismatch')
 base=joblib.load(bp)
 historical.candidate=lambda model,image:regional_candidate(base,model,image)
 result=historical.evaluation(a.diagnostics,P/'regional/regional-gate.joblib',m['regional_weight_sha256'])
 result['status']='exploratory historical replay after original arm transfer failure; historical results not used for fit or threshold selection'
 result['base_weight_sha256']=m['base_weight_sha256']
 (P/'regional/historical-results.json').write_text(json.dumps(result,indent=2)+"\n")
 print(json.dumps({k:v['all'] for k,v in result['summary'].items()},indent=2))
