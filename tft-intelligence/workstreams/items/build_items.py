#!/usr/bin/env python3
"""Rebuild locked reference rows. No runtime dependencies; no game client or API key."""
from pathlib import Path
from collections import defaultdict
import argparse, hashlib, json, re, urllib.request
HERE=Path(__file__).resolve().parent
def sig(b): return hashlib.sha256(b).hexdigest()
LOCKS={
    'dd:14.24.1': ('https://ddragon.leagueoflegends.com/cdn/14.24.1/data/en_US/tft-item.json','b6c6221664ce6b9fbc4e61b650a134a1c97bcd7e4d450e66a8aad0542f1dba01','.riot-14.24.1.json'),
    'dd:16.24.1': ('https://ddragon.leagueoflegends.com/cdn/16.24.1/data/en_US/tft-item.json','d78c80e49edcd1fc5fdf63858ea0ee0fceeec7ff1d638bca7c4683b514e0f5a9','.riot-16.24.1.json'),
    'cd:14.24':('https://raw.communitydragon.org/14.24/cdragon/tft/en_us.json','c1237ba2441f932a1b9761ce12887ad21089dffbd3a8004671cc9cb82dfd5bd3','.source-14.24.json'),
    'cd:16.24':('https://raw.communitydragon.org/16.24/cdragon/tft/en_us.json','caed07e9b1602557b8bce09ed2c80a29d67a1d3fa83c676d85592a52b11c3a9e','.source-16.24.json')
}
def enc(obj):return (json.dumps(obj,sort_keys=True,ensure_ascii=False,separators=(',',':'),allow_nan=False)+'\n').encode()
def write(out,filename,rows):
    b=b''.join(enc(i) for i in rows);(out/filename).write_bytes(b);return {'file':filename,'rows':len(rows),'bytes':len(b),'sha256':sig(b)}
def get(id,cache,online):
    url,sha,f=LOCKS[id]
    if (cache/f).exists(): b=(cache/f).read_bytes()
    elif online:
        with urllib.request.urlopen(url,timeout=100) as r:b=r.read()
    else:raise SystemExit(f'{f} unavailable; pass --fetch to retrieve locked sources.')
    if sig(b)!=sha:raise SystemExit(f'Refused mutated input: {id}; audit a new snapshot.')
    return json.loads(b),len(b)
def classes(id,name,ingredients):
    # Cover broad item-definition classes without claiming official type or live availability.
    tags=[];lid=id.lower();n=(name or '').lower()
    tests={
      'component':('_component_' in lid or bool(re.fullmatch(r'tft(?:tutorial)?_item_(?:bfsword|giantsbelt|chainvest|negatroncloak|recurvebow|needlesslylargerod|tearofthegoddess|sparringgloves|spatula|fryingpan)',lid))),
      'emblem':'emblem' in lid or ' emblem' in n,
      'radiant':'radiant' in lid or n.startswith('radiant '),
      'artifact':'_artifact_' in lid or '_item_ornn' in lid,
      'support':('support' in lid or 'support' in n),
      'consumable':('consumable' in lid or any(k in n for k in ('reforger','remover','duplicator','unforger','salvager'))),
      'armory_or_choice':('armory' in lid or 'anvil' in n or 'armory' in n),
      'combat_temporary_or_generated':('temporary' in lid or '_bound_' in lid),
      'tactician_equipment':n in {"tactician's cape","tactician's crown","tactician's shield"},
      'mechanic_specific':any(k in lid for k in ('_uniqueitem','_prismaticquestitem','_doodad_','_crime_','_zap_','_assist_','_setmechanic','_championitem_')),
      'has_listed_recipe':bool(ingredients),
      'internal_or_placeholder':any(k in lid for k in ('changeme','dummy','placeholder','_test')) or not name,
    }
    tags=[s for s,v in tests.items() if v]
    return tags or ['unclassified']
def build(cache,out,online):
    out.mkdir(parents=True,exist_ok=True); rr=[];cc=[];recipes=[];sets=[];bridges=[];src=[]
    for sid in LOCKS:
        provider,ver=sid.split(':');obj,nbytes=get(sid,cache,online)
        src.append(dict(source_id=sid,url=LOCKS[sid][0],raw_sha256=LOCKS[sid][1],bytes=nbytes,locale='en_US',source_version_field=obj.get('version'),version_path=ver))
        if provider=='dd':
            assert obj['type']=='tft-item'
            for key,val in sorted(obj['data'].items()):
                iid=val['id']; img=val.get('image',{}); group=img.get('group'); full=img.get('full'); tags=classes(iid,val.get('name'),[])
                rr.append(dict(ref=f'{sid}/{key}',source_id=sid,source_key=key,provider_item_id=iid,display_name=val.get('name') or None,icon_url=(f'https://ddragon.leagueoflegends.com/cdn/{ver}/img/{group}/{full}' if group and full else None),class_hints=tags))
        else:
            itemmap={v['apiName']:v for v in obj['items']}; assert len(itemmap)==len(obj['items'])
            member=defaultdict(set)
            for cfg in sorted(obj['setData'],key=lambda q:q['mutator']):
                mode=cfg['mutator']; sets.append(dict(source_id=sid,mutator=mode,set_number=cfg['number'],set_label=cfg.get('name'),n_unique_ids=len(set(cfg['items']))))
                for iid in cfg['items']:member[iid].add(mode)
            for iid in sorted(member):
                v=itemmap[iid];comp=v.get('composition',[]);assert all(q in member for q in comp)
                cc.append(dict(ref=f'{sid}/{iid}',source_id=sid,provider_item_id=iid,display_name=v.get('name') or None,source_mutators=sorted(member[iid]),class_hints=classes(iid,v.get('name'),comp),legacy_numeric_id=v.get('id'),unique_flag_from_source=v.get('unique'),associated_traits=v.get('associatedTraits'),incompatible_traits=v.get('incompatibleTraits'),reference_stat_values=v.get('effects',{})))
                if comp:
                    compatible=set.intersection(member[iid],*(member[c] for c in comp))
                    recipes.append(dict(source_id=sid,output_ref=f'{sid}/{iid}',input_refs=[f'{sid}/{q}' for q in comp],compatible_listing_mutators=sorted(compatible),evidence='source_composition_not_observed_combine'))
    for r in rr:
        corr='cd:'+r['source_id'].split(':')[1].rsplit('.',1)[0]; near=[c for c in cc if c['source_id']==corr and c['provider_item_id']==r['provider_item_id']]
        if near:
            assert len(near)==1; c=near[0]; bridges.append(dict(left_ref=r['ref'],right_ref=c['ref'],basis='exact_provider_id_same_version_family',name_agrees=r['display_name']==c['display_name'],usage='identifier_candidate_only_no_mechanics_transfer'))
    tables=[write(out,fn,rows) for fn,rows in [('riot_items.jsonl',rr),('community_item_definitions.jsonl',cc),('item_recipes.jsonl',recipes),('mutator_index.jsonl',sets),('provider_id_candidates.jsonl',bridges)]]
    manifest=dict(schema_version='1.0.0',sources=src,tables=tables,record_kind='reference_metadata_not_gameplay',rights='No game images, videos, or tooltip prose are bundled. Provider data remains subject to Riot and provider terms; not a grant to train or redistribute media.',notes=['source_id and exact source_key define identity','CD source mutators are co-listed configuration, not proof of live playability','CD 16.24 does not list live Set 19; do not transfer mechanics into Riot Set 19 without additional evidence','class_hints are lexical heuristics, not official categories; provider candidates are not aliases confirmed across sets'])
    (out/'items_manifest.json').write_text(json.dumps(manifest,indent=2,ensure_ascii=False)+'\n');return manifest
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--fetch',action='store_true',help='allow download of exact hash-locked public tables; no credential');p.add_argument('--out',type=Path,default=HERE);p.add_argument('--cache',type=Path,default=HERE);a=p.parse_args()
    print(json.dumps(build(a.cache,a.out,a.fetch)['tables'],indent=2))
