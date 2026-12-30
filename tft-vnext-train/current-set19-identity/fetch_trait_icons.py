"""Fetch ordinary public, pinned Riot reference icons for local-only study."""
import json, hashlib,urllib.request,concurrent.futures
from pathlib import Path
from PIL import Image
R=Path(__file__).resolve().parent
out=R/'private/riot-trait-icons';out.mkdir(exist_ok=True)
data=json.loads((R/'private/official-traits-16.24.1.json').read_text())['data'].values()
def fetch(x):
 n=x['image']['full'];assert Path(n).name==n
 p=out/n;url='https://ddragon.leagueoflegends.com/cdn/16.24.1/img/tft-trait/'+n
 try:
  if not p.exists():
   b=urllib.request.urlopen(url,timeout=12).read()
   p.open('xb').write(b)
  with Image.open(p)as im:im.verify()
  return {'official_id':x['id'],'file':n,'sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'url':url}
 except Exception as e:return {'official_id':x['id'],'error':str(e)}
with concurrent.futures.ThreadPoolExecutor(max_workers=8) as ex:rows=list(ex.map(fetch,data))
with (out/'manifest.json').open('x') as f:json.dump(rows,f,indent=2)
print('valid',sum('sha256' in x for x in rows),'/',len(rows))
