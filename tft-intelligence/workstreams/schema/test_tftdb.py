"""Run: python -m unittest -v test_tftdb.py. Uses only stdlib and local temporary files."""
from pathlib import Path
import hashlib,json,sqlite3,subprocess,sys,tempfile,unittest
from checks import parse,validate,Invalid
from contract import schema,ddl
D=Path(__file__).resolve().parent
def cmd(*a,ok=True):
    r=subprocess.run([sys.executable,str(D/"tftdb.py"),*map(str,a)],capture_output=True,text=True)
    if ok and r.returncode:raise AssertionError(r.stderr)
    return r
def obj(*a):return json.loads(cmd(*a).stdout)
class Contract(unittest.TestCase):
    def setUp(self):self.d=parse(D/"example/release.json")
    def bad(self,needle=None):
        with self.assertRaisesRegex(Invalid,needle or "."):validate(self.d)
    def test_generated_contract(self):
        self.assertEqual(schema(),parse(D/"release.schema.json"));self.assertEqual(ddl(),(D/"schema.sql").read_text());self.assertEqual(len(validate(self.d)),18)
    def test_unknown_is_not_zero(self):self.d["facts"][3]["value"]=0;self.bad("validity/value")
    def test_known_zero_is_valid(self):self.d["facts"][0]["value"]=0;validate(self.d)
    def test_bool_not_numeric_confidence(self):self.d["facts"][0]["confidence"]=True;self.bad("number")
    def test_no_unversioned_extra_column(self):self.d["games"][0]["player_handle"]="X";self.bad("extra")
    def test_broken_fk(self):self.d["events"][0]["actor_id"]="nope";self.bad("broken reference")
    def test_duplicate_sha_cross_split(self):
        self.d["split_groups"].append({"id":"different","partition":"test","reason":"test"})
        self.d["games"].append(dict(self.d["games"][0],id="g2",group_id="different",canonical_key="other"))
        self.d["evidence"].append(dict(self.d["evidence"][-1],id="another",game_id="g2"));self.bad("split groups")
    def test_canonical_match_cross_group(self):
        self.d["split_groups"].append({"id":"different","partition":"train","reason":"test"});self.d["games"].append(dict(self.d["games"][0],id="g2",group_id="different"));self.bad("split groups")
    def test_alias_equivalence_guard(self):
        self.d["split_groups"].append({"id":"other","partition":"test","reason":"test"});self.d["games"].append(dict(self.d["games"][0],id="g2",group_id="other",canonical_key="other"));self.d["equivalences"].append(dict(id="link",left_game_id="game-A",right_game_id="g2",reason="replay_or_mirror",note="Alternate POV."));self.bad("linked games")
    def test_ingress_rights(self):self.d["sources"][0]["rights"]="unknown";self.bad("unlicensed")
    def test_bbox_order(self):self.d["evidence"][0]["bbox"]=[.5,.3,.1,.9];self.bad("bbox")
    def test_cross_pov(self):self.d["facts"][0]["pov_id"]="pB";self.bad("POV source")
    def test_future_evidence(self):self.d["evidence"][0]["src_end_ms"]=101;self.bad("future evidence")
    def test_untimed_retrospective(self):
        self.d["facts"][-1].update(round_id=None,start_ms=None,end_ms=None);validate(self.d)
    def test_untimed_pov_denied(self):self.d["facts"][0].update(round_id=None,start_ms=None,end_ms=None);self.d["relations"]=[];self.bad("availability")
    def test_overconfident_unknown(self):self.d["facts"][3]["note"]=None;self.bad("reason")
    def test_provenance_cycle(self):
        self.d["lineage"].append(dict(id="loop",parent_fact_id="item-transition",child_fact_id="item-equip",operation="cycle"));self.bad("cycle")
    def test_derived_leaks(self):self.d["lineage"][0]["parent_fact_id"]="place";self.bad("dependency")
    def test_api_never_decision_input(self):
        self.d["facts"][-1].update(pov_id="pA",available_ms=900,access="pov");self.bad("postgame API")
    def test_api_uses_api(self):self.d["sources"][-1]["kind"]="manual";self.bad("API claim")
    def test_foreign_game_rejected(self):
        self.d["games"].append(dict(self.d["games"][0],id="g2",canonical_key="other"));self.d["entities"][0]["game_id"]="g2";self.bad("cross-game")
    def test_ambiguous_derivation_cannot_shed_provenance(self):
        self.d["lineage"]=[];self.bad("no traceable evidence")
    def test_range_round(self):self.d["facts"][0]["end_ms"]=1001;self.bad("round")
    def test_dimensions(self):self.d["evidence"][0]["bbox"]=[0,.1,.2,1.1];self.bad("range")
class CLI(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory(dir=D);self.addCleanup(self.temp.cleanup);self.tmp=Path(self.temp.name);self.db=self.tmp/"test.sqlite";obj("demo",self.db)
    def test_hash_roundtrip(self):self.assertEqual(obj("verify",self.db)["counts"]["facts"],8)
    def test_payload_hash_handles_integer_confidence(self):
        d=parse(D/"example/release.json");d["facts"][0]["confidence"]=1;p=self.tmp/"payload.json";p.write_text(json.dumps(d));nd=self.tmp/"int.sqlite";obj("build",p,nd);self.assertTrue(obj("verify",nd)["valid"])
    def test_state_conflict_is_not_silently_resolved(self):
        f=obj("state",self.db,"--game","game-A","--pov","pA","--at",100)["fields"];c=next(r for r in f if r["field"]=="economy.gold")
        self.assertTrue(c["disagreement"]);self.assertEqual({x["value"] for x in c["claims"]},{1,10})
    def test_asof_is_minimally_projected(self):
        state=cmd("state",self.db,"--game","game-A","--pov","pA","--at",100).stdout
        for forbidden in ["end_ms","placement","player-b","item.equip","evt-equip","api-final"]:self.assertNotIn(forbidden,state)
    def test_pre_observation(self):self.assertEqual(obj("state",self.db,"--game","game-A","--pov","pA","--at",99)["fields"],[])
    def test_no_stale_carry(self):self.assertEqual(obj("state",self.db,"--game","game-A","--pov","pA","--at",115)["fields"],[])
    def test_opponent_not_in_pov(self):self.assertEqual(obj("state",self.db,"--game","game-A","--pov","pA","--at",300)["fields"],[])
    def test_event_cutoff(self):
        for t,count in [(199,0),(200,1)]:self.assertEqual(len(obj("timeline",self.db,"--game","game-A","--pov","pA","--at",t)),count)
    def test_transitive_evidence(self):
        self.assertEqual({x["id"] for x in obj("evidence",self.db,"fact","item-transition")["evidence"]},{"frame-100","frame-200"})
        self.assertEqual(len(obj("evidence",self.db,"event","evt-equip")["evidence"]),3)
    def test_verify_files(self):
        self.assertEqual({x["status"] for x in obj("verify-sources",D/"example/release.json","--root",D/"example")["sources"]},{"match"})
        self.assertEqual(cmd("verify-sources",D/"example/release.json","--root",self.tmp,ok=False).returncode,2)
    def test_immutable_no_clobber(self):
        self.assertEqual(cmd("demo",self.db,ok=False).returncode,2)
        c=sqlite3.connect(self.db)
        try:
            for statement in ["update facts set value='77'","delete from events","insert into release_meta values ('x','x')"]:
                with self.assertRaisesRegex(sqlite3.DatabaseError,"immutable release"):c.execute(statement)
        finally:c.close()
    def test_synthetic_not_scorable(self):
        sp=self.tmp/"split.json";obj("assign-splits",D/"example/release.json","--out",sp,"--salt","demo");self.assertEqual(parse(sp)["split_groups"][0]["partition"],"unsplit")
    def test_import_no_identity_leak_and_no_fake_timeline(self):
        raw={"metadata":{"match_id":"SYNTH_M1","data_version":"2","participants":["SECRET"]},"info":{"game_version":"fixture.0","tft_set_number":8,"queue_id":1090,"participants":[{"puuid":"SECRET","riotIdGameName":"SECRET","placement":1,"units":[{"character_id":"demo:unit","tier":2,"itemNames":["demo:a","demo:a"],"items":[7,7]}],"augments":[],"traits":[]}]}}
        p=self.tmp/"input.json";p.write_text(json.dumps(raw));out=self.tmp/"import.json";obj("import-match",p,"--out",out,"--rights","own","--rights-note","Self-authored test fixture","--synthetic")
        d=parse(out);self.assertNotIn("SECRET",out.read_text());self.assertNotIn("SYNTH_M1",out.read_text());self.assertEqual(len(d["events"]),0)
        self.assertTrue(all(f["access"]=="retrospective" and f["start_ms"] is None for f in d["facts"]));self.assertTrue(all(x["dataset_class"]=="synthetic" for x in d["games"]))
        self.assertEqual(sum(x["kind"]=="item" for x in d["entities"]),2);self.assertEqual(len({x["id"] for x in d["entities"] if x["kind"]=="item"}),2)
        nd=self.tmp/"import.sqlite";obj("build",out,nd);obj("verify",nd)
        self.assertEqual(obj("state",nd,"--game",d["games"][0]["id"],"--pov",d["participants"][0]["id"],"--at",999999)["fields"],[])
        res=cmd("import-match",p,p,"--out",self.tmp/"dup","--rights","own","--rights-note","test","--synthetic",ok=False);self.assertIn("duplicate supplied match",res.stderr)
    def test_legacy_restriction(self):
        from match_import import convert
        p=self.tmp/"v1.json";p.write_text(json.dumps({"metadata":{"match_id":"demo-old","data_version":"1"},"info":{"game_version":"legacy","participants":[{"units":[{"character_id":"x","items":[999]}],"placement":1}]}}))
        d=convert([p],"own","Synthetic test",True);self.assertFalse(any(x["kind"]=="item" for x in d["entities"]))
    def test_incorrect_json_duplicates(self):
        p=self.tmp/"dup.json";p.write_text('{"schema_version":1,"schema_version":2}');self.assertIn("duplicate JSON key",cmd("validate",p,ok=False).stderr)
    def test_jsonl_export(self):
        rows=list(map(json.loads,cmd("export",self.db,"facts").stdout.splitlines()));self.assertEqual(len(rows),8);self.assertTrue(any(isinstance(x["value"],dict) for x in rows))
if __name__=="__main__":unittest.main()

