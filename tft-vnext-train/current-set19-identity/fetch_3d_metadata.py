"""Retrieve only the two documented patch-pinned metadata files for catalog mapping.
No model/texture/audio/video bytes; bounded JSON, cache existing metadata."""
import gzip,json,urllib.request,hashlib
from pathlib import Path
ROOT=Path(__file__).resolve().parent; private=ROOT/'private';private.mkdir(exist_ok=True)
SOURCES={
 'models-19.2.json':'https://static.communitydragon.org/tft/19.2/cdragon/models/models.json',
 'cdragon-champions-19.2.json':'https://static.communitydragon.org/tft/19.2/cdragon/champions/en_us.json',
}
for name,u in SOURCES.items():
    path=private/name
    if path.exists():b=path.read_bytes()
    else:
        req=urllib.request.Request(u,headers={'User-Agent':'tftLeopard offline postgame reference research (https://github.com/hellohello143/tftLeopard)','Accept-Encoding':'gzip'})
        with urllib.request.urlopen(req,timeout=45) as f:
            b=f.read(15_000_001);assert len(b)<=15_000_000
            if f.headers.get('Content-Encoding')=='gzip':b=gzip.decompress(b)
        assert len(b)<20_000_000
    d=json.loads(b)
    if name.startswith('models'):assert d['version']=='19.2' and d['game']=='tft'
    else:assert d['set']==19 and len(d['champions'])==94
    path.write_bytes(b)
    print(name,len(b),hashlib.sha256(b).hexdigest())
