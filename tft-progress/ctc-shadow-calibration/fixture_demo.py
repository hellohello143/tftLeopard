"""Generated arithmetic fixture through exact byte-pinned CLI, no real data."""
from pathlib import Path
import json,sys,tempfile,subprocess
from protocol import *
from test_protocol import fixture
def blob(x):return (json.dumps(x,indent=2,allow_nan=False)+'\n').encode()
def demo():
    p,inv,cal,ev=fixture()
    review=dict(schema=SCHEMA,source_scope='generated_fixture_only',source_records_sha256=digest(inv['sources']),local_shadow_scope_authorized=True,identity_ancestry_independently_reviewed=True,split_leakage_and_prior_exposure_reviewed=True,upstream_review_evidence_sha256='d'*64,reviewer_id='synthetic_fixture_placeholder')
    review.update({k:p[k] for k in MODELS})
    p['inventory_review_sha256']=inv['inventory_review_sha256']=hash_bytes(blob(review));p['inventory_sha256']=hash_bytes(blob(inv))
    cal['source_inventory_sha256']=ev['source_inventory_sha256']=p['inventory_sha256']
    p['calibration_rows_sha256']=hash_bytes(blob(cal));p['locked_evaluation_rows_sha256']=hash_bytes(blob(ev))
    plan_sha=hash_bytes(blob(p))
    with tempfile.TemporaryDirectory() as d:
        d=Path(d)
        def write(n,x):f=d/n;f.write_bytes(blob(x));return str(f)
        path=write('plan.json',p);inventory=write('inventory.json',inv);rev=write('review.json',review);cp=write('cal.json',cal)
        common=[sys.executable,str(Path(__file__).parent/'protocol.py'),'--plan',path,'--expected-plan-sha256',plan_sha,'--inventory',inventory,'--inventory-review',rev]
        assert not (d/'eval.json').exists()
        lock=d/'lock.json';cmd=common+['fit','--rows',cp,'--out',str(lock)]
        lock_sha=subprocess.check_output(cmd,text=True).strip()
        assert not (d/'eval.json').exists()
        epath=write('eval.json',ev);out=d/'report.json'
        scored_sha=subprocess.check_output(common+['score','--rows',epath,'--lock',str(lock),'--expected-lock-sha256',lock_sha,'--out',str(out)],text=True).strip()
        l=read_pinned(lock,lock_sha);r=read_pinned(out,scored_sha)
        # A changed locked evaluation file and changed lock hash both fail before output.
        ev['rows'][0]['candidate_value']='different';write('eval.json',ev)
        tamper=subprocess.run(common+['score','--rows',epath,'--lock',str(lock),'--expected-lock-sha256',lock_sha,'--out',str(d/'tampered.json')],capture_output=True,text=True)
        assert tamper.returncode!=0 and not (d/'tampered.json').exists()
        result={'scope':'Generated arithmetic fixture through byte-pinned CLI only. No real data or external review.', 'fit_evaluation_file_absent':True,'tampered_eval_rejected':True,'calibration_selected_threshold':l['threshold'],'shadow_evaluation':r}
        return result
if __name__=='__main__':print(json.dumps(demo(),indent=2,allow_nan=False))
