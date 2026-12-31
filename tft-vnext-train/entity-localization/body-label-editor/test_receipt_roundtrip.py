"""Generated original PNG -> JS native geometry -> existing receipt CLI, without browser."""
import hashlib
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from PIL import Image
ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT.parent/'body-training-contract-v2'))
import intake
import contract
RECEIPT=ROOT.parent/'body-review-receipts'/'review_receipts.py'

def write(path,data):
    path.write_text(json.dumps(data,indent=2)+'\n')
class Tests(unittest.TestCase):
    def test_real_image_headers_and_native_geometry_receipt(self):
        with tempfile.TemporaryDirectory() as tmp:
            base=Path(tmp);png=base/'original.png';jpg=base/'original.jpg';oriented=base/'rotated.jpg'
            image=Image.new('RGB',(160,96),(30,50,70));image.save(png);image.save(jpg)
            exif=image.getexif();exif[274]=6;image.save(oriented,exif=exif)
            manifest=intake.draft(base,[png.name],creator='fixture',recording='fixture-rec',match='fixture-game',duplicate_family='fixture-family',partition='train')
            mp=base/'intake.json';write(mp,manifest)
            script="""
const fs=require('node:fs'),crypto=require('node:crypto'),G=require('./geometry.js'),assert=require('node:assert/strict');
const [png,jpg,rotated,manifest]=process.argv.slice(1),bytes=fs.readFileSync(png);
const sha=crypto.createHash('sha256').update(bytes).digest('hex'),header=G.rasterHeader(bytes);
assert.deepEqual(header.size,[160,96]);assert.deepEqual(G.rasterHeader(fs.readFileSync(jpg)).size,[160,96]);
assert.throws(()=>G.rasterHeader(fs.readFileSync(rotated)),/metadata/);
assert.equal(G.matchSource(JSON.parse(fs.readFileSync(manifest)),sha,header.size),JSON.parse(fs.readFileSync(manifest)).sources[0].id);
const rect={left:17.5,top:-12.25,width:400,height:240},p=(x,y)=>G.point(rect.left+x*2.5,rect.top+y*2.5,rect,header.size);
let d=G.scene(G.make(header.size),'gameplay');d=G.put(d,'bodies',{bbox_xyxy_px:G.drag(p(40,20),p(70,74),header.size),kind:'visible_actor',visibility:'clear',zone_hint:'unknown'},header.size);
d=G.attest(d,header.size,true,false);process.stdout.write(JSON.stringify(G.draft(d,header.size)));
"""
            proc=subprocess.run(['node','-e',script,str(png),str(jpg),str(oriented),str(mp)],cwd=ROOT,capture_output=True,text=True)
            self.assertEqual(proc.returncode,0,proc.stderr);geometry=json.loads(proc.stdout)
            self.assertEqual(geometry['bodies'][0]['bbox_xyxy_px'],[40,20,70,74])
            draft=base/'geometry.json';write(draft,geometry);receipts=[]
            for who in ['fixture-a','fixture-b']:
                output=base/(who+'.json');args=[sys.executable,str(RECEIPT),str(mp),str(base),'record',manifest['sources'][0]['id'],who,str(draft),str(output)]
                p=subprocess.run(args,capture_output=True,text=True);self.assertEqual(p.returncode,0,p.stderr);receipts.append(output)
            merged=base/'merged.json';proof=base/'proof.json'
            args=[sys.executable,str(RECEIPT),str(mp),str(base),'merge','--pair',*map(str,receipts),'--adjudicator','fixture-c','--confirm-independent-review-and-adjudication',str(merged),str(proof)]
            p=subprocess.run(args,capture_output=True,text=True);self.assertEqual(p.returncode,0,p.stderr)
            out=json.loads(merged.read_text());r=json.loads(proof.read_text())
            self.assertEqual(hashlib.sha256(merged.read_bytes()).hexdigest(),r['reviewed_manifest_sha256'])
            self.assertEqual(out['sources'][0]['rights'],manifest['sources'][0]['rights'])
            with self.assertRaisesRegex(ValueError,'authorization'):contract.validate(out,base)
if __name__=='__main__':unittest.main()
