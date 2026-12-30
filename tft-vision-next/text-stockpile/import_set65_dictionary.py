import hashlib,json,io,zipfile,pathlib
from inspect_kaggle import fetch,P
raw,url=fetch('cmsc320tftproject/cmsc320-tft-challenger-dataset-set-65',3)
h=hashlib.sha256(raw).hexdigest();z=zipfile.ZipFile(io.BytesIO(raw));rows=[];sources=[]
for n in z.namelist():
 if not n.endswith('.json'):continue
 b=z.read(n);x=json.loads(b)
 assert isinstance(x,dict) and all(isinstance(k,str) and isinstance(v,str) and len(k)<200 and len(v)<200 for k,v in x.items())
 rows.extend({'member':n,'source_key':k,'value':v} for k,v in x.items())
 sources.append({'member':n,'size':len(b),'sha256':hashlib.sha256(b).hexdigest(),'rows':len(x)})
(P/'set65-dictionaries.jsonl').write_text(''.join(json.dumps(r,ensure_ascii=False,separators=(',',':'))+'\n' for r in rows))
(P/'set65-dictionaries-manifest.json').write_text(json.dumps({'archive_url':url,'source_version':3,'archive_sha256':h,'publisher_license':'CC0','members':sources,'rows':len(rows)},indent=2))
print(sources,len(rows))
