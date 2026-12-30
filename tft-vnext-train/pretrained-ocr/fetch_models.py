"""Fetch only named registry-pinned Apache-2.0 OCR weights and verify file checksums."""
import pathlib,json,hashlib,urllib.request,argparse
p=argparse.ArgumentParser();p.add_argument('--medium',action='store_true');a=p.parse_args()
root=pathlib.Path(__file__).resolve().parent
for m in json.loads((root/'model-manifest.json').read_text())['models']:
 if 'medium' in m['name'] and not a.medium:continue
 f=root/m['name']
 if f.exists():b=f.read_bytes()
 else:
  with urllib.request.urlopen(m['source_url'],timeout=60) as r:b=r.read(m['bytes']+1)
 assert len(b)==m['bytes'] and hashlib.sha256(b).hexdigest()==m['sha256'],m['name']
 if not f.exists():f.write_bytes(b)
 print('verified',m['name'])
