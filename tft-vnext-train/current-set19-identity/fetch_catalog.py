"""Fetch documented Riot Data Dragon Set19 static references for local postgame prototyping.
No raw assets or pixel-derived weights should be included in public source packages."""
from __future__ import annotations
import argparse, collections, concurrent.futures, datetime, hashlib, io, json
from pathlib import Path
from urllib.request import urlopen
from PIL import Image
BASE='https://ddragon.leagueoflegends.com'
PATCH='16.24.1'
PRIOR='16.23.1'
MAX=3_000_000
def load(url,max_bytes=MAX):
    with urlopen(url, timeout=20) as f:
        b=f.read(max_bytes+1)
        if len(b)>max_bytes: raise RuntimeError('bounded size exceeded')
        return b
def sha(b): return hashlib.sha256(b).hexdigest()
def dump(path,obj): path.write_text(json.dumps(obj,indent=2,ensure_ascii=False,sort_keys=True)+'\n')
def main():
    p=argparse.ArgumentParser(); p.add_argument('--output',type=Path,default=Path(__file__).parent); p.add_argument('--workers',type=int,default=4); args=p.parse_args()
    root=args.output; private=root/'private'; private.mkdir(parents=True,exist_ok=True)
    versions=json.loads(load(BASE+'/api/versions.json')); realms=json.loads(load(BASE+'/realms/na.json'))
    assert versions[0]==PATCH and realms['v']==PATCH
    urls={v:f'{BASE}/cdn/{v}/data/en_US/tft-champion.json' for v in [PATCH,PRIOR]}
    raw={v:load(urls[v]) for v in urls}; data={v:json.loads(b)['data'] for v,b in raw.items()}
    assert len(data[PATCH])==94 and all(k==x['id'] for k,x in data[PATCH].items())
    for v,b in raw.items(): (private/f'official-champions-{v}.json').write_bytes(b)
    jobs=[]
    for ident,r in data[PATCH].items():
        for kind in ('icon','full'):
            name=r['image'][kind]; assert Path(name).name==name and name.endswith('.png')
            jobs.append((ident,kind,name))
    def fetch(job):
        ident,kind,name=job; url=f'{BASE}/cdn/{PATCH}/img/tft-champion/{name}'; path=private/name
        for attempt in range(3):
            try:
                b=path.read_bytes() if path.exists() else load(url)
                im=Image.open(io.BytesIO(b)); im.load(); assert im.format=='PNG'; assert max(im.size)<4000
                if not path.exists(): path.write_bytes(b)
                return {'id':ident,'kind':kind,'file':name,'source_url':url,'bytes':len(b),'sha256':sha(b),'width':im.width,'height':im.height,'mode':im.mode}
            except Exception as exc:
                if path.exists(): raise
                if attempt==2: return {'id':ident,'kind':kind,'file':name,'source_url':url,'error':str(exc)}
    with concurrent.futures.ThreadPoolExecutor(max_workers=min(args.workers,6)) as pool: assets=list(pool.map(fetch,jobs))
    byid=collections.defaultdict(dict)
    for a in assets: byid[a['id']][a['kind']]=a
    names=collections.defaultdict(list)
    for ident,d in data[PATCH].items(): names[d['name']].append(ident)
    rows=[]
    for ident,d in sorted(data[PATCH].items()):
        refs=byid[ident]
        rows.append({'canonical_id':ident,'display_name_en_US':d['name'],'tier':d['tier'],'cost':d['cost'],'same_name_ids':sorted(names[d['name']]),'icon':refs['icon'],'splash':refs['full']})
    diff={k:{'prior':data[PRIOR].get(k),'current':data[PATCH].get(k)} for k in sorted(set(data[PATCH])|set(data[PRIOR])) if data[PATCH].get(k)!=data[PRIOR].get(k)}
    duplicates=collections.defaultdict(list)
    for a in assets:
        if 'sha256' in a: duplicates[(a['kind'],a['sha256'])].append(a['id'])
    report={'data_dragon_version':PATCH,'previous_version':PRIOR,'live_set':19,'game_patch':'19.2','patch_reference':'https://teamfighttactics.leagueoflegends.com/en-us/news/game-updates/teamfight-tactics-patch-19-2/','developer_reference':'https://developer.riotgames.com/docs/tft','regional_version_na':realms['v'],'latest_version':versions[0],'metadata_sources':{v:{'url':urls[v],'sha256':sha(raw[v]),'count':len(data[v])} for v in urls},'catalog_entries':len(rows),'unique_display_names':len(names),'same_name_groups':{n:ids for n,ids in names.items() if len(ids)>1},'changes_from_previous':diff,'reference_assets':len(assets),'valid_reference_assets':sum('sha256' in x for x in assets),'asset_bytes':sum(x.get('bytes',0) for x in assets),'identical_asset_groups':[{'kind':k[0],'ids':v} for k,v in duplicates.items() if len(v)>1],'scope':'Official two-dimensional visual references; no board sprite or game-frame images. No training-license assertion. Local post-game reference matching only; source art retained privately; raw files not redistributed.','rows':rows}
    dump(root/'catalog.json',report)
    print(json.dumps({k:v for k,v in report.items() if k not in ('rows','changes_from_previous')})); print('metadata changes',len(diff))
if __name__=='__main__': main()
