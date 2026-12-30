import io,csv,zipfile,hashlib,json,pathlib,urllib.request
from inspect_kaggle import fetch,P
from import_matches import metadata
s='gyejr95/league-of-legends-tftteamfight-tacticschampion';v=2
mh,title,lic,mu=metadata(s,v)
raw,url=fetch(s,v);z=zipfile.ZipFile(io.BytesIO(raw))
manifest={'slug':s,'version':v,'license_declared':lic,'metadata_sha256':mh,'metadata_url':mu,'url':url,'archive_sha256':hashlib.sha256(raw).hexdigest(),'compressed_bytes':len(raw),'members':[]}
with (P/'companion-2020.jsonl').open('w') as out:
 for n in z.namelist():
  if not n.endswith('.csv'):continue
  b=z.read(n);rows=list(csv.DictReader(io.StringIO(b.decode('utf-8-sig'))))
  for i,r in enumerate(rows,1):
   out.write(json.dumps({'member':n,'record_no':i,'facts':r},separators=(',',':'))+'\n')
  manifest['members'].append({'member':n,'sha256':hashlib.sha256(b).hexdigest(),'bytes':len(b),'rows':len(rows)})
(P/'companion-2020-manifest.json').write_text(json.dumps(manifest,indent=2))
print(manifest['members'])
