"""Replay only the 44 legacy generated fixtures in a clean throwaway directory.
Does not edit checked-out files, contact the network, or touch real footage.
"""
import argparse,hashlib,os,subprocess,sys,tempfile
from pathlib import Path
COMMIT='bd0d37af862a8ea3cf5f4167caf58403f87e4aec'
QA='tft-vnext-train/modern-hud-qa/code/audit_contract.py'
QA_SHA='4c48d85e960bf005c36b705795bc1d802092406182986a2a78cb7d14076ac7fb'
PINS={
'evaluate_gate_v2.py':'686d5f03c7f7c90b7ce197365bba9e5f91080df1b5a2c619a5ae6042a6c49b47',
'evaluate_gate_v21.py':'471c6122b0e4ae409776af86bdb7295ad9ad1139d5cddc91ff96382539a8edc7',

'local_hud_benchmark.py':'d9770d625d50f856387c83cc25b492e70045a7c6cf09ed4431c61c2b826a0b84',
'local_hud_benchmark_v2.py':'c0209d757203667a463c3d4996a7cc96cef90af8eb8d2320f19767257488dd49',
'test_local_hud_benchmark.py':'2f516b7d976c5e3a7a190cd89e40c839b30d720cd3e82bb194cc586361df8cf2',
'test_local_hud_benchmark_v2.py':'dde202884645cc06b8ec925394c4eb95ebf9c34866a09783df1aba7bcc33974d',
}
def verified(data,pin):
    if hashlib.sha256(data).hexdigest()!=pin:raise ValueError('source hash mismatch; historical replay refused')
    return data

def replay(repo,archive=None):
    # Full git history is needed unless the caller provides the exact public source bytes.
    raw=archive.read_bytes() if archive else subprocess.check_output(['git','--no-replace-objects','-C',str(repo),'show',f'{COMMIT}:{QA}'])
    qa=verified(raw,QA_SHA)
    with tempfile.TemporaryDirectory(prefix='leopard-historical-fixtures-') as td:
        dst=Path(td);q=dst/QA;q.parent.mkdir(parents=True);q.write_bytes(qa)
        p=dst/'tft-progress';p.mkdir()
        for name,pin in PINS.items():(p/name).write_bytes(verified((repo/'tft-progress'/name).read_bytes(),pin))
        env=dict(os.environ);env.pop('PYTHONPATH',None);env['PYTHONNOUSERSITE']='1'
        subprocess.run([sys.executable,'-B','-m','unittest','-q','test_local_hud_benchmark','test_local_hud_benchmark_v2'],check=True,cwd=p,env=env)
if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--repo',type=Path,default=Path(__file__).resolve().parents[2]);parser.add_argument('--archived-contract',type=Path,help='Exact older source file for a shallow/non-git checkout; SHA-256 verified before use')
    a=parser.parse_args();replay(a.repo,a.archived_contract)
