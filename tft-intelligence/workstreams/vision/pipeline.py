#!/usr/bin/env python3
"""End-to-end grant-gated local analysis. Never fetch, distribute pixels, or enable decision training."""
import argparse, hashlib,json,os,sqlite3,sys,tempfile
from pathlib import Path
from vision import decode,jsonout,sha
from normalize import build as normalize
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'acquisition'))
from ingest import allowed
from tftdb import build as dbbuild, open_db, inspect, evidence, js

def checkgrant(registry,grant_id,source_sha,fixtures):
    p=Path(registry).resolve()
    if not p.is_file():raise ValueError('Expected an existing private rights registry')
    with sqlite3.connect(p.as_uri()+'?mode=ro',uri=True) as conn:
        found=[g for g in allowed(conn,'analyze_local',fixtures) if g['grant_id']==grant_id and g['asset_id']=='sha256:'+source_sha]
    if len(found)!=1:raise ValueError('No active, unexpired, matching grant with analyze_local permission')
    return found[0]
def run(media,registry,grant_id,profile,mapping,out,interval,allow_fixtures):
    if out.exists():raise ValueError('Output already exists')
    asset=sha(media);g=checkgrant(registry,grant_id,asset,allow_fixtures)
    m=json.loads(mapping.read_text());p=json.loads(profile.read_text())
    require=lambda x,y:None if x else (_ for _ in ()).throw(ValueError(y))
    require(g['family_key']==m.get('split_group'),'Canonical split group must equal reviewed family_key')
    cls='synthetic' if g['dataset_class']=='synthetic_fixture' else 'real'
    require(cls==m.get('dataset_class') and p.get('source_class')==('synthetic_fixture' if cls=='synthetic' else 'authorized_gameplay'),'Grant, profile and mapped dataset classes differ')
    require(m.get('source_sha256')==asset and p.get('asset_sha256')==asset and m.get('calibration_sha256')==sha(profile),'Source/profile/mapping digest mismatch')
    # Match FFmpeg -map 0:V:0 to acquisition's first playable video (excluding attached stills).
    with tempfile.TemporaryDirectory(dir=out.parent) as temp:
        dest=Path(temp)/'complete'; dest.mkdir()
        obs=dest/'observations.jsonl';n=0
        with obs.open('x') as f:
            for row in decode(media,profile,interval):f.write(jsonout(row)+'\n');n+=1
        if not n:raise ValueError('No decoded frames')
        with obs.open() as f:d=normalize((json.loads(l) for l in f),m,sha(mapping),sha(obs))
        (dest/'release.json').write_text(js(d)+'\n')
        result=dbbuild(d,dest/'release.sqlite');db=open_db(dest/'release.sqlite')
        try:
            info=inspect(db);peek=evidence(db,'fact',d['facts'][0]['id']) if d['facts'] else None
        finally:db.close()
        checkgrant(registry,grant_id,asset,allow_fixtures)
        if sha(media)!=asset:raise ValueError('Source changed during extraction')
        report=dict(version='grant-gated-pipeline/1',grant_id=grant_id,source_id=g['source_id'],asset_sha256=asset,grant_scopes=g['scopes'],dataset_class=cls,source_media_copied=False,training_or_public_release=False,decoded_samples=n,counts=result['counts'],database_sha256=result['database_sha256'],coverage=info['coverage'],first_fact_evidence=peek)
        (dest/'verification.json').write_text(json.dumps(report,indent=2)+'\n');dest.rename(out)
    return report
def main():
    a=argparse.ArgumentParser(description=__doc__)
    for k in ('media','registry','profile','mapping','out'):a.add_argument('--'+k,type=Path,required=True)
    a.add_argument('--grant-id',required=True);a.add_argument('--interval',type=float,default=1.);a.add_argument('--include-fixtures',action='store_true');v=a.parse_args()
    r=run(v.media,v.registry,v.grant_id,v.profile,v.mapping,v.out,v.interval,v.include_fixtures)
    print(json.dumps({k:r[k] for k in ['decoded_samples','dataset_class','source_media_copied','training_or_public_release','counts']}))
if __name__=='__main__':main()
