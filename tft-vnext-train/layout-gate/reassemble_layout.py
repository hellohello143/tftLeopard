"""Reconstruct original synthetic checkpoint from transport parts, with exact SHA-256 checks."""
import hashlib,json,os
from pathlib import Path
ROOT=Path(__file__).resolve().parent
def main():
 parts=ROOT/'checkpoint-parts';m=json.loads((parts/'manifest.json').read_text())
 target=ROOT/m['model_file'];tmp=target.with_name(target.name+'.temporary')
 digest=hashlib.sha256();n=0
 try:
  with tmp.open('wb') as out:
   for part in m['parts']:
    data=(parts/part['path']).read_bytes()
    if len(data)!=part['bytes'] or hashlib.sha256(data).hexdigest()!=part['sha256']:raise ValueError('part mismatch')
    digest.update(data);out.write(data);n+=len(data)
  if n!=m['bytes'] or digest.hexdigest()!=m['sha256']:raise ValueError('full checkpoint mismatch')
  os.replace(tmp,target)
 finally:
  if tmp.exists():tmp.unlink()
 print('Verified',m['sha256'],target.name)
if __name__=='__main__':main()
