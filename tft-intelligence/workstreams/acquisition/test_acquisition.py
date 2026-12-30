import datetime as dt, io, json, os, subprocess, sys, tempfile, unittest
from pathlib import Path
from unittest import mock
import ingest, discover

HERE=Path(__file__).resolve().parent
class TestIngest(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup);self.d=Path(self.tmp.name)
        self.db=self.d/"r.sqlite";self.m=self.d/"test.mp4";self.g=self.d/"grant.json";self.e=self.d/"proof.txt"
        subprocess.run(["ffmpeg","-hide_banner","-loglevel","error","-f","lavfi","-i","color=c=blue:size=96x64:rate=5:duration=1","-c:v","mpeg4","-an",str(self.m)],check=True)
        self.e.write_text("Test-only self-created silent color cards; no gameplay or third-party media.")
        self.grant={"schema_version":"1.0.0","grant_id":"grant1","source_id":"source1","family_key":"fixture:1","basis":"synthetic_fixture","dataset_class":"synthetic_fixture","evidence_ref":"proof1","media_sha256":ingest.hash_file(self.m),"evidence_sha256":ingest.hash_file(self.e),"completed_game":False,"expires_at":None,"scopes":{k:k=="analyze_local" for k in ingest.SCOPES}}
        self.save()
    def save(self):self.g.write_text(json.dumps(self.grant))
    def cli(self,*args):return subprocess.run([sys.executable,str(HERE/"ingest.py"),"--db",str(self.db),*map(str,args)],capture_output=True,text=True)
    def reg(self):return self.cli("register","--media",self.m,"--grant",self.g,"--evidence",self.e)
    def test_flow(self):
        self.assertEqual(json.loads(self.reg().stdout)["status"],"registered")
        self.assertEqual(json.loads(self.reg().stdout)["status"],"already_registered")
        self.assertEqual(self.cli("list","--scope","analyze_local").stdout,"")
        r=json.loads(self.cli("list","--scope","analyze_local","--include-fixtures").stdout);self.assertEqual(r["technical"]["width"],96);self.assertEqual(r["technical"]["duration_seconds"],1);self.assertNotIn(str(self.d),str(r));self.assertFalse(r["scopes"]["train"])
        self.assertEqual(self.cli("list","--scope","train","--include-fixtures").stdout,"")
        self.assertEqual(self.cli("revoke","grant1").returncode,0);self.assertEqual(self.reg().returncode,2)
        self.assertEqual(self.cli("list","--scope","analyze_local","--include-fixtures").stdout,"")
    def test_source_binding_and_expiry(self):
        original=self.grant["media_sha256"];self.grant["media_sha256"]="0"*64;self.save();self.assertEqual(self.reg().returncode,2)
        self.grant["media_sha256"]=original;self.grant["expires_at"]="2000-01-01T00:00:00Z";self.save();self.assertEqual(self.reg().returncode,2)
        self.grant["expires_at"]=None;self.grant["evidence_sha256"]="0"*64;self.save();self.assertEqual(self.reg().returncode,2)
    def test_batch_idempotence(self):
        batch=self.d/"batch.jsonl";batch.write_text((json.dumps({"media":"test.mp4","evidence":"proof.txt","grant":"grant.json"})+"\n")*2)
        o=self.cli("batch",batch);self.assertEqual([json.loads(s)["status"] for s in o.stdout.splitlines()],["registered","already_registered"])
    def test_rejects_stream_and_missing_permission(self):
        self.grant.update(dataset_class="real",basis="written_license");self.save();self.assertEqual(self.reg().returncode,2)
        self.grant["completed_game"]=True;self.grant["scopes"]["analyze_local"]=False;self.save();self.assertEqual(self.reg().returncode,2)
    def test_no_media_file_for_url(self):
        self.assertEqual(self.cli("register","--media","https://example.test/vod","--grant",self.g,"--evidence",self.e).returncode,2)
    def test_nonvideo_and_grant_conflict(self):
        good=self.grant["media_sha256"]; self.grant["media_sha256"]=ingest.hash_file(self.e);self.save()
        self.assertEqual(self.cli("register","--media",self.e,"--grant",self.g,"--evidence",self.e).returncode,2)
        self.grant["media_sha256"]=good;self.save();self.assertEqual(self.reg().returncode,0)
        self.grant["scopes"]["train"]=True;self.save();self.assertEqual(self.reg().returncode,2)
    def test_external_training_quarantine(self):
        record=json.loads((HERE/"reference"/"omni_tft_video_index.jsonl").read_text().splitlines()[0])
        self.grant["scopes"]["train"]=True;self.grant["family_key"]=record["parent_family_key"];self.save()
        self.assertIn("external benchmark overlap",self.reg().stderr)
        self.grant["family_key"]="other";self.grant["media_sha256"]=record["upstream_file_sha256"];self.save()
        self.assertIn("external benchmark overlap",self.reg().stderr)
class TestExternalScoring(unittest.TestCase):
    def test_denominators_and_validation(self):
        import external_eval as ex
        rows=[{"question_id":"q1","video_id":"v1","dimension":"E","answer":"A"},{"question_id":"q2","video_id":"v2","dimension":"T","answer":"B"}]
        ref={"v1":{"parent_family_key":"f1"},"v2":{"parent_family_key":"f2"}}
        s=ex.score(rows,[{"question_ref":"q1","choice":"A"}],ref)["overall"];self.assertEqual((s["accuracy_all"],s["accuracy_given_attempt"],s["coverage"]),(.5,1,.5))
        for pred in [[{"question_ref":"nope","choice":"A"}],[{"question_ref":"q1","choice":"X"}],[{"question_ref":"q1","choice":"A"}]*2]:
            with self.assertRaises(ValueError):ex.score(rows,pred,ref)
class TestDiscover(unittest.TestCase):
    @mock.patch.dict(os.environ,{"YOUTUBE_API_KEY":"test-only"})
    def test_youtube_metadata_only_pagination(self):
        def f(endpoint,q,headers):
            self.assertTrue(endpoint.endswith("/playlistItems"));self.assertEqual(q["part"],"contentDetails");v={"contentDetails":{"videoId":"abcdefghijk"}}
            return {"items":[v],"nextPageToken":"one"} if "pageToken" not in q else {"items":[v,{"contentDetails":{"videoId":"bcdefghijkl"}}]}
        rows=list(discover.discover("youtube","PL123",2,f));self.assertEqual(len(rows),2);self.assertTrue(all(x["rights_status"]=="unreviewed" and not x["media_fetched"] for x in rows))
    @mock.patch.dict(os.environ,{"TWITCH_CLIENT_ID":"test","TWITCH_ACCESS_TOKEN":"test"})
    def test_twitch_public_archive_only(self):
        def f(*args):return {"data":[{"id":"123","viewable":"public","type":"archive"},{"id":"456","viewable":"private","type":"archive"},{"id":"999","viewable":"public","type":"highlight"}]}
        rows=list(discover.discover("twitch","123",1,f));self.assertEqual([r["native_id"] for r in rows],["123"])
if __name__=="__main__":unittest.main()
