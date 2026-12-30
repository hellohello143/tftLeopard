#!/usr/bin/env python3
"""Fetch explicit public Riot Data Dragon metadata snapshots.
Only names, stable IDs, simple factual fields and asset URLs are exported; no artwork or descriptions.
"""
import argparse,concurrent.futures,hashlib,json,pathlib,urllib.request,urllib.parse
VERSIONS=("16.24.1","14.24.1")
BASE="https://ddragon.leagueoflegends.com/cdn"
def fetch(pair):
 version,kind=pair
 url=f"{BASE}/{version}/data/en_US/tft-{kind}.json"
 with urllib.request.urlopen(url,timeout=25) as r:
  raw=r.read()
 doc=json.loads(raw); res=[]; digest=hashlib.sha256(raw).hexdigest()
 def record(key,entry):
  row={"reference_id":f"dd:{version}/{kind}/{key}","cdn_version":version,"provider_reported_version":doc.get("version"),"kind":kind,"provider_key":key,"provider_id":entry.get("id",key),"name":entry.get("name"),"source_url":url,"source_sha256":digest,"scope":"static_reference_not_observation","locale":"en_US"}
  for k in ("tier","cost","queueType","requiredPlayerLevel","requiresPostCombatUnlock","fieldInCombat"):
   if k in entry and isinstance(entry[k],(str,int,float,bool)):row[k]=entry[k]
  if "conditions" in entry:
   row["conditions"]=[{k:c[k] for k in ("name","requiredValue") if k in c} for c in entry["conditions"]]
  im=entry.get("image",{})
  if im.get("group") and im.get("full"):
   row["image_url"]=f"{BASE}/{version}/img/{urllib.parse.quote(im['group'])}/{urllib.parse.quote(im['full'])}"
  if im.get("group") and im.get("icon"):
   row["icon_url"]=f"{BASE}/{version}/img/{urllib.parse.quote(im['group'])}/{urllib.parse.quote(im['icon'])}"
  return row
 if kind=="stage-round-data":
  for mode,entry in doc["data"].items():
   for stage,stage_def in entry["stages"].items():
    for rnd,round_def in stage_def["rounds"].items():
     row=record(f"{mode}/{stage}/{rnd}",round_def);row.update(mode=mode,stage=int(stage),round=int(rnd));res.append(row)
 else:
  for key,entry in doc["data"].items():res.append(record(key,entry))
 return {"url":url,"sha256":digest,"bytes":len(raw),"cdn_version":version,"provider_reported_version":doc.get("version"),"kind":kind,"rows":len(res)},res
def main():
 p=argparse.ArgumentParser();p.add_argument("--out",type=pathlib.Path,default=pathlib.Path(__file__).parent/"riot_static");a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True)
 common=("champion","trait","augments")
 pairs=[(v,k) for v in VERSIONS for k in (common+("encounters","queues","unlockable","stage-round-data") if v=="16.24.1" else common)]
 with concurrent.futures.ThreadPoolExecutor(max_workers=4) as ex:result=list(ex.map(fetch,pairs))
 rows=[r for meta,records in result for r in records];assert len({r["reference_id"] for r in rows})==len(rows)
 with (a.out/"entities.jsonl").open("w") as f:
  for r in rows:f.write(json.dumps(r,ensure_ascii=False,separators=(",",":"))+"\n")
 meta={"source_docs":"https://developer.riotgames.com/docs/tft","rights":"Riot Games provider metadata, factual derived rows and URL links; subject to legal and developer policies; not CC licensed by this project","row_count":len(rows),"sources":[m for m,rs in result],"notes":["CDN version is not the TFT public marketing patch number.","Provider catalogs may include inactive, tutorial, or earlier-generation IDs. Do not infer active availability without patch/rules/queue proof.","Only explicit provider fields are copied, no images fetched."]}
 (a.out/"manifest.json").write_text(json.dumps(meta,indent=2)+"\n");print(json.dumps(meta,indent=2))
if __name__=="__main__":main()
