"""Original generated silent VFR integration tests for the draft/export bridge."""
import json
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path
import frame_shards_v2 as s
from ingest import connect,register
from review_brackets import plan,SCHEMA,digest


@unittest.skipUnless(shutil.which("ffmpeg") and shutil.which("ffprobe"),"requires FFmpeg/FFprobe")
class TestShards(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.t=tempfile.TemporaryDirectory();cls.root=Path(cls.t.name)
        cls.media=cls.root/"fixture.mkv"
        subprocess.run(["ffmpeg","-v","error","-f","lavfi","-i","testsrc=size=32x24:rate=100:duration=0.09",
            "-vf",r"setpts=if(lt(N\,3)\,N\,3+3*(N-3))+50","-fps_mode","vfr","-c:v","ffv1",str(cls.media)],check=True)
        cls.db=cls.root/"grants.sqlite";e=cls.root/"receipt.txt";e.write_bytes(b"original generated fixture")
        g={"schema_version":"1.0.0","grant_id":"fixture","source_id":"fixture","basis":"synthetic_fixture","evidence_ref":"fixture",
            "evidence_sha256":digest(e.read_bytes()),"media_sha256":digest(cls.media.read_bytes()),
            "scopes":dict(analyze_local=True,train=False,evaluate=False,publish_labels=False,redistribute_media=False,use_audio=False),
            "expires_at":None,"completed_game":False,"dataset_class":"synthetic_fixture","family_key":"fixture"}
        f=cls.root/"grant.json";f.write_text(json.dumps(g))
        with connect(cls.db) as db:register(db,cls.media,f,e)
        cls.shards=cls.root/"shards"
        cls.build_count=s.build(cls.media,cls.db,"fixture",cls.shards,include_fixtures=True,chunk_frames=3,max_total=9)
    @classmethod
    def tearDownClass(cls):cls.t.cleanup()

    def setUp(self):
        self.td=tempfile.TemporaryDirectory(dir=self.root);self.d=Path(self.td.name)
        self.sh=self.d/"shards";shutil.copytree(self.shards,self.sh)
        self.m=self.sh/"manifest.json";self.out=self.d/"export"
    def tearDown(self):self.td.cleanup()

    def select(self,i):
        idx=json.loads((self.sh/(s.chunk_id(i)+".json")).read_bytes())
        for j,r in enumerate(idx["rows"]):
            r.update(timestamp_reviewed=True,timestamp_reviewer_id="fixture",
                context={"reviewed":True,"reviewer_id":"fixture","segment_id":"seg","camera_id":"cam","phase":"planning","view":"own"})
            if j:
                prev=idx["rows"][j-1]
                r["interval"]={"reviewed":True,"reviewer_id":"fixture","state":"clear","camera_cut":False,
                    "previous_frame_id":prev["frame_id"],"previous_source_sha256":prev["source_sha256"]}
        idx["timestamp_review_complete"]=True
        reviewed=self.d/f"reviewed-{i}.json";reviewed.write_text(json.dumps(idx));raw=reviewed.read_bytes()
        rv={"schema_version":SCHEMA,"asset_sha256":idx["asset_sha256"],"index_sha256":digest(raw),
            "purpose":"generated_fixture","single_game_single_own_pov_reviewed":True,"reviewer_id":"fixture",
            "game_id":"g","own_pov_id":"p","development_only_not_held_out":True,"local_review_permitted":True,"readings":[]}
        for r,value in ((idx["rows"][0],0),(idx["rows"][-1],1)):
            rv["readings"].append({"frame_id":r["frame_id"],"source_sha256":r["source_sha256"],"field":"economy.gold",
                "value":value,"status":"visible","reviewed_by_human":True,"reviewer_id":"fixture"})
        q,a=plan(raw,json.dumps(rv).encode())
        self.assertEqual(len(a["windows"]),1)
        queue=self.d/f"queue-{i}.json";queue.write_text(json.dumps(q))
        return reviewed,queue

    def export(self,pairs,*,media=None,include_fixtures=True):
        return s.export(media or self.media,self.db,"fixture",self.m,pairs,self.out,include_fixtures=include_fixtures)

    def test_actual_vfr_multichunk_batch(self):
        self.assertEqual(self.build_count,(9,3))
        m=json.loads(self.m.read_bytes())
        self.assertEqual(m["scope"],"complete_returned_decoder_stream_only")
        rows=[]
        for e in m["chunks"]:
            raw=(self.sh/e["file"]).read_bytes()
            self.assertEqual(digest(raw),e["draft_sha256"])
            ix=json.loads(raw);self.assertFalse(ix["timestamp_review_complete"])
            self.assertTrue(all(r["timestamp_reviewed"] is False for r in ix["rows"]))
            self.assertEqual(s.locator_hash(ix["rows"]),e["locator_sha256"]);rows.extend(ix["rows"])
        self.assertEqual([r["frame_id"] for r in rows],[f"f{i:08d}"for i in range(9)])
        probe=json.loads(subprocess.check_output(["ffprobe","-v","error","-select_streams","v:0",
            "-show_entries","stream=time_base:frame=pts","-of","json",str(self.media)]))
        pts=[r["pts"]for r in probe["frames"]]
        self.assertGreater(pts[0],0);self.assertGreater(len(set(y-x for x,y in zip(pts,pts[1:]))),1)
        self.assertEqual([r["pts"]for r in rows],pts)
        tb=list(map(int,probe["streams"][0]["time_base"].split("/")))
        self.assertTrue(all(r["time_base"]==tb and r["frame_size"]==[32,24]for r in rows))
        pairs=[self.select(2),self.select(0)] # out-of-order input still native presentation output order
        self.assertEqual(self.export(pairs),2)
        result=json.loads((self.out/"receipt.json").read_bytes())
        self.assertEqual(result["frame_count_verified"],9);self.assertEqual(len(result["selections"]),2)
        rgb=subprocess.check_output(["ffmpeg","-v","error","-i",str(self.media),"-map","0:v:0",
            "-fps_mode","passthrough","-f","rawvideo","-pix_fmt","rgb24","-"])
        self.assertEqual(len(rgb),9*32*24*3)
        wanted=sorted(q["frame_id"] for _,queue in pairs for q in json.loads(queue.read_bytes())["requests"])
        self.assertEqual([r["frame_id"] for r in result["frames"]],wanted)
        n=32*24*3
        for r in result["frames"]:
            i=int(r["frame_id"][1:]);data=(self.out/r["file"]).read_bytes()
            self.assertEqual(data,b"P6\n32 24\n255\n"+rgb[i*n:(i+1)*n])
            self.assertEqual(digest(data),r["source_sha256"])
        self.assertEqual(len(list((self.out/"frames").iterdir())),2)

    def test_unselected_middle_chunk_tamper_fails_batch(self):
        p=self.select(0)
        mid=self.sh/"chunk-0001.json";raw=bytearray(mid.read_bytes());raw[-1:]=b" "
        mid.write_bytes(raw)
        with self.assertRaises(ValueError):self.export([p])
        self.assertFalse(self.out.exists())

    def test_master_aliased_or_noncontiguous_chunk_rejected(self):
        p=self.select(0);m=json.loads(self.m.read_bytes());m["chunks"][1]["first_ordinal"]+=1
        self.m.write_text(json.dumps(m))
        with self.assertRaises(ValueError):self.export([p])
        self.assertFalse(self.out.exists())

    def test_repin_altered_reviewed_locator_rejected(self):
        p,q=self.select(0);ri=json.loads(p.read_bytes());ri["rows"][0]["source_sha256"]="0"*64
        p.write_text(json.dumps(ri));qu=json.loads(q.read_bytes());qu["index_sha256"]=digest(p.read_bytes())
        q.write_text(json.dumps(qu))
        with self.assertRaises(ValueError):self.export([(p,q)])
        self.assertFalse(self.out.exists())

    def test_duplicate_chunks_and_unreviewed_rejected(self):
        p=self.select(0)
        with self.assertRaises(ValueError):self.export([p,p])
        ri,q=p;ri.write_bytes((self.sh/"chunk-0000.json").read_bytes());qu=json.loads(q.read_bytes())
        qu["index_sha256"]=digest(ri.read_bytes());q.write_text(json.dumps(qu))
        with self.assertRaises(ValueError):self.export([p])
        self.assertFalse(self.out.exists())

    def test_budget_and_source_tamper_fixtures_opt_in(self):
        with self.assertRaises(ValueError):s.build(self.media,self.db,"fixture",self.out,include_fixtures=True,chunk_frames=3,max_total=8)
        self.assertFalse(self.out.exists())
        p=self.select(0);bad=self.d/"bad.mkv";bad.write_bytes(self.media.read_bytes()+b"extra")
        with self.assertRaises(ValueError):self.export([p],media=bad)
        with self.assertRaises(ValueError):self.export([p],include_fixtures=False)
        self.assertFalse(self.out.exists())

    def test_even_rehashed_unselected_master_locator_cannot_change_native_source(self):
        p=self.select(0);m=json.loads(self.m.read_bytes());e=m["chunks"][1]
        mid=self.sh/e["file"];ix=json.loads(mid.read_bytes());ix["rows"][0]["source_sha256"]="0"*64
        mid.write_text(json.dumps(ix));e["draft_sha256"]=digest(mid.read_bytes());e["locator_sha256"]=s.locator_hash(ix["rows"])
        self.m.write_text(json.dumps(m))
        with self.assertRaises(ValueError):self.export([p])
        self.assertFalse(self.out.exists())

if __name__=="__main__":unittest.main()
