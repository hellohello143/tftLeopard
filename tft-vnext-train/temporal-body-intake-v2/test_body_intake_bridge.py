import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from PIL import Image
import body_intake_bridge_v2 as x
from ingest import connect,register
from review_brackets import plan, SCHEMA,digest
sys.path.insert(0,str(x.ROOT/"temporal-frame-shards-v2"))
import frame_shards_v2 as shards

EDITOR=x.ROOT/"entity-localization"/"body-label-editor"
REVIEW=x.ROOT/"entity-localization"/"body-review-receipts"/"review_receipts.py"


@unittest.skipUnless(shutil.which("ffmpeg") and shutil.which("ffprobe"),"requires FFmpeg/FFprobe")
class TestBodyBridge(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp=tempfile.TemporaryDirectory();cls.root=Path(cls.tmp.name)
        cls.media=cls.root/"fixture.mkv";cls.db=cls.root/"grants.sqlite"
        # Original repeated-pixel silent VFR fixture, positive starting PTS.
        subprocess.run(["ffmpeg","-v","error","-f","lavfi","-i","color=red:size=32x24:rate=100:duration=0.06",
            "-vf",r"setpts=if(lt(N\,3)\,N\,3+3*(N-3))+50","-fps_mode","vfr","-c:v","ffv1",str(cls.media)],check=True)
        e=cls.root/"evidence.txt";e.write_bytes(b"local generated fixture only")
        g={"schema_version":"1.0.0","grant_id":"fixture","source_id":"fixture","basis":"synthetic_fixture","evidence_ref":"fixture",
            "evidence_sha256":digest(e.read_bytes()),"media_sha256":digest(cls.media.read_bytes()),"scopes":dict(analyze_local=True,train=False,evaluate=False,publish_labels=False,redistribute_media=False,use_audio=False),
            "expires_at":None,"completed_game":False,"dataset_class":"synthetic_fixture","family_key":"fixture"}
        gf=cls.root/"grant.json";gf.write_text(json.dumps(g))
        with connect(cls.db) as c:register(c,cls.media,gf,e)
        # One original native bridge export, one actual batched shard export.
        draft=cls.root/"draft.json";x.b.build_index(cls.media,cls.db,"fixture",draft,include_fixtures=True)
        p,q=cls.reviewed(draft,"native")
        cls.native=cls.root/"native";x.b.extract(cls.media,cls.db,"fixture",p,q,cls.native,include_fixtures=True)
        sh=cls.root/"shards";shards.build(cls.media,cls.db,"fixture",sh,include_fixtures=True,chunk_frames=3)
        pairs=[cls.reviewed(sh/f"chunk-{i:04d}.json",f"shard-{i}") for i in (0,1)]
        cls.batch=cls.root/"batch";shards.export(cls.media,cls.db,"fixture",sh/"manifest.json",pairs,cls.batch,include_fixtures=True)

    @classmethod
    def reviewed(cls,draft,name):
        idx=json.loads(draft.read_bytes())
        for i,r in enumerate(idx["rows"]):
            r.update(timestamp_reviewed=True,timestamp_reviewer_id="fixture",
                context={"reviewed":True,"reviewer_id":"fixture","segment_id":"seg","camera_id":"cam","phase":"planning","view":"own"})
            if i:
                prev=idx["rows"][i-1]
                r["interval"]={"reviewed":True,"reviewer_id":"fixture","state":"clear","camera_cut":False,
                    "previous_frame_id":prev["frame_id"],"previous_source_sha256":prev["source_sha256"]}
        idx["timestamp_review_complete"]=True
        p=cls.root/(name+"-reviewed.json");p.write_text(json.dumps(idx));raw=p.read_bytes()
        rv={"schema_version":SCHEMA,"asset_sha256":idx["asset_sha256"],"index_sha256":digest(raw),
            "purpose":"generated_fixture","single_game_single_own_pov_reviewed":True,"reviewer_id":"fixture",
            "game_id":"g","own_pov_id":"p","development_only_not_held_out":True,"local_review_permitted":True,"readings":[]}
        for r,value in [(idx["rows"][0],0),(idx["rows"][-1],1)]:
            rv["readings"].append({"frame_id":r["frame_id"],"source_sha256":r["source_sha256"],"field":"economy.gold",
                "value":value,"status":"visible","reviewed_by_human":True,"reviewer_id":"fixture"})
        q,_=plan(raw,json.dumps(rv).encode());queue=cls.root/(name+"-queue.json");queue.write_text(json.dumps(q))
        return p,queue
    @classmethod
    def tearDownClass(cls):cls.tmp.cleanup()
    def setUp(self):
        self.t=tempfile.TemporaryDirectory(dir=self.root);self.d=Path(self.t.name);self.out=self.d/"result"
        self.exp=self.d/"export";shutil.copytree(self.batch,self.exp)
    def tearDown(self):self.t.cleanup()
    def run_bridge(self,source=None,hash_=None,**kw):
        p=(source or self.exp)/"receipt.json"
        return x.create(p,hash_ or digest(p.read_bytes()),self.db,"fixture",self.out,creator="fixture",
            match="fixture-match",duplicate_family="fixture-family",include_fixtures=kw.get("include_fixtures",True))

    def test_native_and_shard_lossless_link_and_duplicate_dedup(self):
        info=self.run_bridge();self.assertEqual(info,{"occurrences":2,"diagnostic_unique_rasters":1,"training_admitted":0})
        self.check_links(self.exp,2)
    def test_single_native_receipt(self):
        info=self.run_bridge(self.native);self.assertEqual(info["occurrences"],1)
        self.check_links(self.native,1)

    def check_links(self,source,count):
        rr=json.loads((source/"receipt.json").read_bytes());link=json.loads((self.out/"link-receipt.json").read_bytes())
        intake=json.loads((self.out/"intake.json").read_bytes());row=intake["sources"][0]
        self.assertEqual(link["intake_sha256"],digest((self.out/"intake.json").read_bytes()))
        self.assertEqual(link["source_export_sha256"],digest((source/"receipt.json").read_bytes()))
        self.assertEqual((self.out/"source-export-receipt.json").read_bytes(),(source/"receipt.json").read_bytes())
        self.assertEqual(len(link["links"]),count);self.assertEqual(len(intake["sources"]),1)
        self.assertEqual(row["partition"],"diagnostic_only");self.assertFalse(row["rights"]["training_allowed"])
        self.assertEqual(row["review_status"],"unreviewed")
        self.assertEqual(row["video_group"],"video-sha256-"+digest(self.media.read_bytes()))
        probe=json.loads(subprocess.check_output(["ffprobe","-v","error","-select_streams","v:0",
            "-show_entries","stream=time_base:frame=pts","-of","json",str(self.media)]))
        pts=[p["pts"] for p in probe["frames"]]
        self.assertGreater(pts[0],0);self.assertGreater(len(set(y-x for x,y in zip(pts,pts[1:]))),1)
        tb=list(map(int,probe["streams"][0]["time_base"].split("/")))
        rgb=subprocess.check_output(["ffmpeg","-v","error","-i",str(self.media),"-map","0:v:0",
            "-fps_mode","passthrough","-f","rawvideo","-pix_fmt","rgb24","-"])
        n=32*24*3;self.assertEqual(len(rgb),n*len(pts))
        for z,r in zip(link["links"],rr["frames"]):
            self.assertEqual(z["original"],r)
            i=int(r["frame_id"][1:]);self.assertEqual(r["pts"],pts[i]);self.assertEqual(r["time_base"],tb)
            ppm=(source/r["file"]).read_bytes();w,h=r["frame_size"];header=f"P6\n{w} {h}\n255\n".encode()
            png=(self.out/z["png_file"]).read_bytes()
            self.assertEqual(digest(ppm),r["source_sha256"]);self.assertEqual(digest(png),z["png_sha256"])
            with Image.open(self.out/z["png_file"]) as im:
                self.assertEqual(im.tobytes(),ppm[len(header):])
                self.assertEqual(im.tobytes(),rgb[i*n:(i+1)*n])
                self.assertEqual(digest(im.tobytes()),z["native_rgb24_sha256"])
            self.assertEqual(z["intake_source_id"],row["id"])
        self.assertFalse(link["same_grant_as_original_export_asserted"])

    @unittest.skipUnless(shutil.which("node"),"requires Node")
    def test_real_editor_parser_and_review_receipt_roundtrip(self):
        self.run_bridge();mp=self.out/"intake.json";doc=json.loads(mp.read_bytes());src=doc["sources"][0]
        script="""
const fs=require('node:fs'),crypto=require('node:crypto'),G=require('./geometry.js'),assert=require('node:assert/strict');
const [p,m]=process.argv.slice(1),b=fs.readFileSync(p),doc=JSON.parse(fs.readFileSync(m)),head=G.rasterHeader(b);
assert.deepEqual(head.size,[32,24]);assert.equal(G.matchSource(doc,crypto.createHash('sha256').update(b).digest('hex'),head.size),doc.sources[0].id);
let d=G.scene(G.make(head.size),'gameplay');
d=G.put(d,'bodies',{bbox_xyxy_px:[2,2,12,12],kind:'visible_actor',visibility:'clear',zone_hint:'unknown'},head.size);
d=G.attest(d,head.size,true,false);process.stdout.write(JSON.stringify(G.draft(d,head.size)));
"""
        result=subprocess.check_output(["node","-e",script,str(self.out/src["file"]),str(mp)],cwd=EDITOR)
        geom=self.d/"generated-geometry.json";geom.write_bytes(result)
        pair=[]
        for who in ("fixture-a","fixture-b"):
            p=self.d/(who+".json")
            subprocess.run([sys.executable,str(REVIEW),str(mp),str(self.out),"record",src["id"],who,str(geom),str(p)],check=True,capture_output=True)
            pair.append(str(p))
        merged=self.d/"merged.json";proof=self.d/"adjudicated-receipt.json"
        subprocess.run([sys.executable,str(REVIEW),str(mp),str(self.out),"merge","--pair",*pair,"--adjudicator","fixture-c",
            "--confirm-independent-review-and-adjudication",str(merged),str(proof)],check=True,capture_output=True)
        d=json.loads(merged.read_bytes());self.assertEqual(d["sources"][0]["partition"],"diagnostic_only")
        self.assertEqual(d["sources"][0]["rights"],src["rights"])
        self.assertEqual(x.contract.validate(d,self.out)["diagnostic_only"]["body"],1)
        with self.assertRaisesRegex(ValueError,"diagnostic-only"):x.contract.coco(d,self.out,"diagnostic_only")
        # Switching to train without new rights cannot make the fixture admissible.
        d["sources"][0]["partition"]="train"
        with self.assertRaisesRegex(ValueError,"authorization"):x.contract.validate(d,self.out)

    def test_v1_receipt_rejected_even_with_current_digest(self):
        p=self.exp/"receipt.json";doc=json.loads(p.read_bytes())
        doc["schema_version"]="tftleopard-frame-shards/1"
        p.write_text(json.dumps(doc))
        with self.assertRaises(ValueError):self.run_bridge()
        self.assertFalse(self.out.exists())

    def test_ppm_bytes_and_receipt_tamper_rejected(self):
        r=json.loads((self.exp/"receipt.json").read_bytes());f=self.exp/r["frames"][0]["file"]
        f.write_bytes(f.read_bytes()+b"extra")
        with self.assertRaises(ValueError):self.run_bridge()
        self.assertFalse(self.out.exists())
        with self.assertRaises(ValueError):self.run_bridge(hash_="0"*64)
        self.assertFalse(self.out.exists())

    def test_aliased_path_and_noncanonical_rehashed_ppm_rejected(self):
        p=self.exp/"receipt.json";r=json.loads(p.read_bytes())
        original=r["frames"][0];f=self.exp/original["file"];original["file"]="../external.ppm"
        p.write_text(json.dumps(r))
        with self.assertRaises(ValueError):self.run_bridge()
        original["file"]=f"frames/{original['frame_id']}.ppm"
        f.write_bytes(f.read_bytes()+b"x");original["source_sha256"]=digest(f.read_bytes());p.write_text(json.dumps(r))
        with self.assertRaises(ValueError):self.run_bridge()
        self.assertFalse(self.out.exists())

    def test_fixture_permission_and_existing_path(self):
        with self.assertRaises(ValueError):self.run_bridge(include_fixtures=False)
        self.out.write_text("private existing")
        with self.assertRaises(ValueError):self.run_bridge()
        self.assertEqual(self.out.read_text(),"private existing")

    def test_receipt_asset_tamper_cannot_use_original_grant(self):
        p=self.exp/"receipt.json";r=json.loads(p.read_bytes());r["asset"]["asset_sha256"]="0"*64;p.write_text(json.dumps(r))
        with self.assertRaises(ValueError):self.run_bridge()
        self.assertFalse(self.out.exists())

if __name__=="__main__":unittest.main()
