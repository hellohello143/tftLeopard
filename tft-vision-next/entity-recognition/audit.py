"""Offline descriptive audit. Never downloads images or resolves an entity from a name."""
from pathlib import Path
from collections import Counter, defaultdict
from statistics import median
import json, re, unicodedata, sys
HERE = Path(__file__).resolve().parent
BASE = Path(sys.argv[1]) if __name__ == '__main__' and len(sys.argv)>1 else HERE.parents[1]/'tft-intelligence'
def jl(p): return [json.loads(x) for x in (BASE/p).read_text().splitlines() if x.strip()]
def norm(s): return ''.join(c for c in unicodedata.normalize('NFKC',s).casefold() if c.isalnum())
def write(name,obj): (HERE/name).write_text(json.dumps(obj,indent=2,ensure_ascii=False)+'\n')
def audit():
    boxes=jl('reference/rf100/boxes.jsonl'); imgs=jl('reference/rf100/images.jsonl')
    entities=jl('reference/riot_static/entities.jsonl'); items=jl('workstreams/items/riot_items.jsonl')
    rows=[(e['cdn_version'],e['kind'],e['reference_id'],e['name'],e['provider_id']) for e in entities if e['kind'] in ('champion','augments','trait')]
    rows.extend((e['source_id'].split(':')[1],'item',e['ref'],e['display_name'],e['provider_item_id']) for e in items)
    assert len(rows)==len({r[2] for r in rows})
    byname=defaultdict(list)
    for v,k,ref,n,prov in rows:
        if n: byname[v,k,norm(n)].append(ref)
    rf=sorted({(b['class_id'],b['class_name']) for b in boxes})
    versions=sorted({r[0] for r in rows})
    cands=[]
    for i,name in rf:
        for v in versions:
            matches=byname[v,'champion',norm(name)]
            cands.append(dict(source_namespace='rf100/team-fight-tactics/1',source_class_id=i,source_class_name=name,source_game_patch=None,candidate_catalog_version=v,candidate_refs=matches,status='unresolved',basis='normalized_name_only',canonical_id=None,transfer_eligible=False))
    (HERE/'rf100_lookup_candidates.jsonl').write_text(''.join(json.dumps(x,sort_keys=True)+'\n' for x in cands))
    collisions=[dict(version=v,kind=k,normalized_name=n,refs=rs) for (v,k,n),rs in byname.items() if len(rs)>1]
    write('catalog_collisions.json',collisions)
    def bins(x): return '<16' if x<16 else '16..31' if x<32 else '32..63' if x<64 else '64+'
    def family(name):
        if re.search(r'^\d+_background',name): return 'number_background_prefix'
        if re.search(r'^picture_\d+_background',name):return 'picture_background_prefix'
        if name.startswith('League-of-Legends'):return 'client_filename_prefix'
        return 'other'
    count=Counter(x['class_name'] for x in boxes)
    stats=dict(ontology='metadata-only audit; no images evaluated, no legal clearance, no canonical ID assignments',
       rf100=dict(images=len(imgs),boxes=len(boxes),classes=len(rf),box_median_encoded_width_px=median(b['width']*640 for b in boxes),box_median_encoded_height_px=median(b['height']*640 for b in boxes), min_side_encoded_px_bins=dict(Counter(bins(min(b['width'],b['height'])*640) for b in boxes)),class_count_range=[min(count.values()),max(count.values())],test_labels_missing=sorted(set(count)-{b['class_name'] for b in boxes if b['source_split']=='test'}),filename_patterns=dict(Counter(family(i['source_image_path'].split('/')[-1]) for i in imgs)),game_patch_known=sum(i['game_patch'] is not None for i in imgs),with_match_id=sum(i['match_id'] is not None for i in imgs)),
       catalogs={v:{k:sum(r[0]==v and r[1]==k for r in rows) for k in ['champion','item','trait','augments']} for v in versions},same_normalized_name_multiple_refs={v:{k:sum(c['version']==v and c['kind']==k for c in collisions) for k in ['champion','item','trait','augments']} for v in versions},rf100_name_candidate_counts={v:dict(Counter('none' if len(x['candidate_refs'])==0 else 'one' if len(x['candidate_refs'])==1 else 'multiple' for x in cands if x['candidate_catalog_version']==v)) for v in versions},candidate_queries=len(cands),canonical_joins=0)
    write('audit.json',stats)
    print(json.dumps(stats,indent=2))
if __name__=='__main__': audit()
