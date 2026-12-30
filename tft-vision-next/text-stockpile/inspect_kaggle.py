import urllib.request,zipfile,io,json,hashlib,pathlib,concurrent.futures
P=pathlib.Path(__file__).parent
S=[('gyejr95/tft-match-data',2,'ranked2020'),('teckmengwong/team-fight-tactics-matches',26,'ranked2022'),('riosjoaop/tft-teamfight-tatics-current-set-catalogue',3,'catalogue2024')]
def fetch(s,v):
 url=f'https://www.kaggle.com/api/v1/datasets/download/{s}?datasetVersionNumber={v}'
 req=urllib.request.Request(url,headers={'User-Agent':'kaggle-api/1.7.4'})
 with urllib.request.urlopen(req,timeout=60) as r:
  raw=r.read(180_000_001)
 if len(raw)>180_000_000:raise ValueError('zip exceeds 180MB')
 return raw,url
def one(x):
 s,v,n=x
 try:
  raw,url=fetch(s,v);z=zipfile.ZipFile(io.BytesIO(raw))
  print(n,len(raw),hashlib.sha256(raw).hexdigest(),[(m.filename,m.file_size) for m in z.infolist()],flush=True)
  for m in z.infolist():
   if m.filename.lower().endswith('.csv'):
    with z.open(m) as f:print(n,m.filename,'header',f.readline().decode('utf8','replace')[:1800],flush=True)
   elif m.filename.lower().endswith('.json'):
    # key shape only, no player IDs
    with z.open(m) as f: print(n,m.filename,'json size',m.file_size,flush=True)
 except Exception as e:print(n,type(e).__name__,str(e),flush=True)
if __name__=='__main__':
 with concurrent.futures.ThreadPoolExecutor(2) as ex:list(ex.map(one,S))
