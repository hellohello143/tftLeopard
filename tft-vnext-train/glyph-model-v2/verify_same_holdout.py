import subprocess,os,json
from pathlib import Path
base=Path(__file__).resolve().parent.parent
check='''import hashlib,json
from IMPORT import sequence_set
h=hashlib.sha256();n=0
for f,y,im in sequence_set("test",320):
 h.update(json.dumps([f,y,im.size],separators=(",",":")).encode());h.update(im.tobytes());n+=1
print(json.dumps({"count":n,"rgb_label_sha256":h.hexdigest()}))'''
r={}
for path,mod in [('glyph-model','train_glyphs'),('glyph-model-v2','synthetic'),('glyph-retrieval','synthetic')]:
 p=subprocess.check_output(['python','-B','-c',check.replace('IMPORT',mod)],cwd=base/path,env={**os.environ,'OPENBLAS_NUM_THREADS':'1','OMP_NUM_THREADS':'1'})
 r[path]=json.loads(p)
assert len(r)==3 and r['glyph-model']==r['glyph-model-v2']==r['glyph-retrieval']
print(json.dumps(r,indent=2))
