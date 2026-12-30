"""Retrieve pinned Riot Korean trait names into PRIVATE local cache, never publish."""
from pathlib import Path
import hashlib,json,urllib.request
R=Path(__file__).resolve().parent
target=R/'private/official-traits-ko_KR-16.24.1.json'
expected='3471810607a699273a1c7b6abc7b0572ab207a7b84075ffb064f2c6dfd5b355a'
if __name__=='__main__':
 if target.exists():
  assert hashlib.sha256(target.read_bytes()).hexdigest()==expected
 else:
  url='https://ddragon.leagueoflegends.com/cdn/16.24.1/data/ko_KR/tft-trait.json'
  data=urllib.request.urlopen(url,timeout=20).read()
  assert hashlib.sha256(data).hexdigest()==expected and len(json.loads(data)['data'])==50
  target.parent.mkdir(exist_ok=True)
  with target.open('xb') as f:f.write(data)
 print('Pinned local trait localization verified')
