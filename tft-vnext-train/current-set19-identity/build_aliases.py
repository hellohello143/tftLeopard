"""Patch-pinned language names for the same canonical Set19 IDs. No image bytes."""
import collections,concurrent.futures,json
from pathlib import Path
from fetch_catalog import BASE,PATCH,load,sha,dump
root=Path(__file__).resolve().parent
en=json.loads((root/'private'/f'official-champions-{PATCH}.json').read_text())['data']
locales=['en_US','vi_VN','ko_KR','zh_CN','ja_JP','fr_FR','de_DE','es_ES','pt_BR']
def get(locale): 
    u=f'{BASE}/cdn/{PATCH}/data/{locale}/tft-champion.json'
    try:
        b=load(u);raw=json.loads(b);data=raw['data'];assert raw['version']==PATCH
        assert set(data)==set(en)
        return locale,{'url':u,'sha256':sha(b),'names':{k:x['name'] for k,x in data.items()}}
    except Exception as e: return locale,{'url':u,'error':str(e)}
with concurrent.futures.ThreadPoolExecutor(max_workers=3) as p: source=dict(p.map(get,locales))
rows={k:{locale:s['names'][k] for locale,s in source.items() if 'names'in s} for k in sorted(en)}
source_manifest={locale:{k:v for k,v in s.items() if k!='names'} for locale,s in source.items()}
dump(root/'PATCH-LANGUAGE-ALIASES.json',{'version':PATCH,'set':19,'scope':'factual localization metadata; exact names may map to multiple form IDs, never conflate forms','sources':source_manifest,'rows':rows})
print(json.dumps({'localized_ids':len(rows),'locales_ok':[k for k,v in source.items() if 'names'in v],'errors':{k:v for k,v in source.items() if 'error'in v}},indent=2))
