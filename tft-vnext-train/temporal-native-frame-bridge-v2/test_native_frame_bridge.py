import copy
import json
import shutil
import subprocess
import tempfile
import unittest
from unittest.mock import patch
from pathlib import Path
import native_frame_bridge_v2 as b
from ingest import connect, register
from review_brackets import plan, SCHEMA, digest


@unittest.skipUnless(shutil.which("ffmpeg") and shutil.which("ffprobe"),"requires ffmpeg/ffprobe")
class TestBridge(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp=tempfile.TemporaryDirectory()
        cls.root=Path(cls.tmp.name)
        cls.media=cls.root/"fixture.mkv"
        subprocess.run(["ffmpeg","-v","error","-f","lavfi","-i","testsrc=size=32x24:rate=100:duration=0.06",
            "-vf",r"setpts=if(lt(N\,3)\,N\,3+3*(N-3))+50","-fps_mode","vfr","-c:v","ffv1",str(cls.media)],check=True)
        cls.meta=json.loads(subprocess.check_output(["ffprobe","-v","error","-select_streams","v:0","-show_entries",
            "stream=time_base:frame=pts","-of","json",str(cls.media)]))
        cls.db=cls.root/"registry.sqlite"
        e=cls.root/"evidence.txt";e.write_bytes(b"original generated fixture")
        g={"schema_version":"1.0.0","grant_id":"fixture","source_id":"fixture","basis":"synthetic_fixture",
            "evidence_ref":"fixture","evidence_sha256":digest(e.read_bytes()),"media_sha256":digest(cls.media.read_bytes()),
            "scopes":dict(analyze_local=True,train=False,evaluate=False,publish_labels=False,redistribute_media=False,use_audio=False),
            "expires_at":None,"completed_game":False,"dataset_class":"synthetic_fixture","family_key":"fixture"}
        gf=cls.root/"grant.json";gf.write_text(json.dumps(g))
        with connect(cls.db) as db:register(db,cls.media,gf,e)
        cls.draft=cls.root/"draft.json"
        b.build_index(cls.media,cls.db,"fixture",cls.draft,include_fixtures=True)
    @classmethod
    def tearDownClass(cls):cls.tmp.cleanup()

    def setUp(self):
        self.t=tempfile.TemporaryDirectory(dir=self.root);self.d=Path(self.t.name)
        self.idx=json.loads(self.draft.read_bytes())
        self.reviewed=self.d/"reviewed.json";self.queue=self.d/"queue.json";self.out=self.d/"export"
    def tearDown(self):self.t.cleanup()

    def reviewed_queue(self):
        for i,r in enumerate(self.idx["rows"]):
            r.update(timestamp_reviewed=True,timestamp_reviewer_id="fixture-review",
                context={"reviewed":True,"reviewer_id":"fixture-review","camera_id":"cam","segment_id":"seg","phase":"planning","view":"own"})
            if i:
                prev=self.idx["rows"][i-1]
                r["interval"]={"reviewed":True,"reviewer_id":"fixture-review","state":"clear","camera_cut":False,
                    "previous_frame_id":prev["frame_id"],"previous_source_sha256":prev["source_sha256"]}
        self.idx["timestamp_review_complete"]=True
        self.reviewed.write_text(json.dumps(self.idx))
        raw=self.reviewed.read_bytes()
        rv={"schema_version":SCHEMA,"asset_sha256":self.idx["asset_sha256"],"index_sha256":digest(raw),
            "purpose":"generated_fixture","single_game_single_own_pov_reviewed":True,"reviewer_id":"fixture-review",
            "game_id":"g","own_pov_id":"p","development_only_not_held_out":True,"local_review_permitted":True,"readings":[]}
        for r,value in ((self.idx["rows"][0],10),(self.idx["rows"][-1],11)):
            rv["readings"].append({"frame_id":r["frame_id"],"source_sha256":r["source_sha256"],"field":"economy.gold",
                "value":value,"status":"visible","reviewed_by_human":True,"reviewer_id":"fixture-review"})
        q,_=plan(raw,json.dumps(rv).encode())
        self.queue.write_text(json.dumps(q))
        return q
    def export(self,media=None,**kw):
        return b.extract(media or self.media,self.db,"fixture",self.reviewed,self.queue,self.out,include_fixtures=True,**kw)

    def test_frozen_decoder_source_is_receipt_exact_and_checked_before_decode(self):
        self.assertEqual(b.decoder_contract(), self.idx["decoder"]["decoder_source_sha256"])
        self.assertEqual(digest(b.FROZEN_DECODER.read_bytes()), b.DECODER_PIN)
        with tempfile.TemporaryDirectory() as td:
            edited = Path(td) / "different.py"
            edited.write_text("raise AssertionError('changed code must not execute')")
            with patch.object(b, "FROZEN_DECODER", edited):
                with self.assertRaisesRegex(ValueError, "frozen decoder/registry"):
                    next(b.decoded(Path("unused.mp4"), 1))

    def test_v1_draft_rejected_even_with_rebound_queue(self):
        self.reviewed_queue()
        self.idx["bridge_version"]="tftleopard-native-frame-bridge/1"
        self.reviewed.write_text(json.dumps(self.idx))
        q=json.loads(self.queue.read_bytes())
        q["index_sha256"]=digest(self.reviewed.read_bytes())
        self.queue.write_text(json.dumps(q))
        with self.assertRaisesRegex(ValueError,"index not bound"):
            self.export()
        self.assertFalse(self.out.exists())

    def test_actual_vfr_pts_and_native_digest_roundtrip(self):
        rows=self.idx["rows"]
        pts=[r["pts"] for r in self.meta["frames"]]
        tb=list(map(int,self.meta["streams"][0]["time_base"].split("/")))
        self.assertEqual([r["pts"] for r in rows],pts)
        self.assertGreater(pts[0],0)
        self.assertGreater(len(set(y-x for x,y in zip(pts,pts[1:]))),1)
        self.assertTrue(all(r["time_base"]==tb and r["frame_size"]==[32,24] and r["timestamp_reviewed"] is False for r in rows))
        q=self.reviewed_queue()
        self.assertEqual(self.export(),1)
        # Independent FFmpeg read of native decoded RGB; not bridge encoder.
        rgb=subprocess.check_output(["ffmpeg","-v","error","-i",str(self.media),"-map","0:v:0",
            "-fps_mode","passthrough","-f","rawvideo","-pix_fmt","rgb24","-"])
        n=32*24*3
        self.assertEqual(len(rgb),n*len(rows))
        target=q["requests"][0]
        i=next(i for i,r in enumerate(rows) if r["frame_id"]==target["frame_id"])
        data=(self.out/rows[i]["file"]).read_bytes()
        self.assertEqual(data,b"P6\n32 24\n255\n"+rgb[i*n:(i+1)*n])
        self.assertEqual(digest(data),target["source_sha256"])
        self.assertEqual(len(list((self.out/"frames").iterdir())),1)
        self.assertFalse(json.loads((self.out/"receipt.json").read_bytes())["gameplay_labels_produced"])

    def test_source_tamper_rolls_back(self):
        self.reviewed_queue();m=self.d/"edited.mkv";m.write_bytes(self.media.read_bytes()+b"x")
        with self.assertRaises(ValueError):self.export(m)
        self.assertFalse(self.out.exists())

    def test_request_and_index_tamper(self):
        q=self.reviewed_queue();q["requests"][0]["pts"]+=1;self.queue.write_text(json.dumps(q))
        with self.assertRaises(ValueError):self.export()
        self.assertFalse(self.out.exists())
        q=self.reviewed_queue();self.idx["rows"][0]["source_sha256"]="0"*64
        self.reviewed.write_text(json.dumps(self.idx));q["index_sha256"]=digest(self.reviewed.read_bytes())
        self.queue.write_text(json.dumps(q))
        with self.assertRaises(ValueError):self.export()
        self.assertFalse(self.out.exists())

    def test_unreviewed_draft_cannot_export(self):
        q=self.reviewed_queue();self.reviewed.write_bytes(self.draft.read_bytes())
        q["index_sha256"]=digest(self.reviewed.read_bytes());self.queue.write_text(json.dumps(q))
        with self.assertRaises(ValueError):self.export()
        self.assertFalse(self.out.exists())

    def test_duplicate_and_path_alias_rejected(self):
        q=self.reviewed_queue();q["requests"].append(q["requests"][0].copy())
        self.queue.write_text(json.dumps(q))
        with self.assertRaises(ValueError):self.export()
        q=self.reviewed_queue();self.idx["rows"][0]["file"]="../stray.ppm";self.reviewed.write_text(json.dumps(self.idx))
        q["index_sha256"]=digest(self.reviewed.read_bytes());self.queue.write_text(json.dumps(q))
        with self.assertRaises(ValueError):self.export()
        self.assertFalse(self.out.exists())

    def test_fixture_opt_in_budget_and_no_overwrite(self):
        with self.assertRaises(ValueError):b.build_index(self.media,self.db,"fixture",self.out)
        with self.assertRaises(ValueError):b.build_index(self.media,self.db,"fixture",self.out,include_fixtures=True,max_frames=2)
        self.assertFalse(self.out.exists())
        self.out.write_text("do not overwrite");self.reviewed_queue()
        with self.assertRaises(ValueError):self.export()
        self.assertEqual(self.out.read_text(),"do not overwrite")


if __name__=="__main__":unittest.main()
