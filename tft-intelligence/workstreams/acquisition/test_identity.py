import json
import sqlite3
import subprocess, sys, tempfile
from pathlib import Path
import ingest
HERE=Path(__file__).resolve().parent
import unittest

class TestIdentity(unittest.TestCase):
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
    def test_exact_asset_cannot_change_class_or_family(self):
        self.assertEqual(self.reg().returncode,0)
        base = dict(self.grant)
        self.grant.update(grant_id="grant2", scopes={**base["scopes"],"evaluate":True})
        self.save()
        self.assertEqual(self.reg().returncode,0)
        for i, edits in enumerate((
            {"dataset_class":"real","basis":"own_recording","completed_game":True},
            {"family_key":"different-family"},
        )):
            with self.subTest(edits=edits):
                self.grant = dict(base, grant_id="conflicting-grant"+str(i), **edits)
                # Contradictory metadata deliberately supplied to a generated fixture.
                self.save()
                ref = self.reg()
                self.assertEqual(ref.returncode,2,ref.stdout)
                self.assertIn("conflicting asset identity",ref.stderr)
                with sqlite3.connect(self.db) as c:
                    self.assertEqual(c.execute("SELECT count(*) FROM grantlog").fetchone(),(2,))

    def test_legacy_conflict_quarantined_even_if_revoked(self):
        self.assertEqual(self.reg().returncode,0)
        contradictory=dict(self.grant,grant_id="old-conflict",family_key="conflicting-family")
        with sqlite3.connect(self.db) as c:
            c.execute("INSERT INTO grantlog VALUES(?,?,?,?,?)",
                      ("old-conflict",self.grant["media_sha256"],json.dumps(contradictory),
                       "2000-01-01T00:00:00Z","2001-01-01T00:00:00Z"))
        self.assertEqual(self.cli("list","--scope","analyze_local","--include-fixtures").stdout,"")
