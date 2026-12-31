import copy
import hashlib
import itertools
import json
import shutil
import subprocess
import tempfile
import unittest
from fractions import Fraction
from pathlib import Path
import review_brackets as rb


def dump(x):
    return json.dumps(x,sort_keys=True).encode()


def fixture(ticks=(0,90,95,100,170,195,200),tb=(1,1000)):
    idx={"schema_version":rb.INDEX,"asset_sha256":"f"*64,"basis":"generated_fixture_pts","rows":[]}
    for i,t in enumerate(ticks):
        row={"frame_id":f"f{i}","source_sha256":rb.digest(str(i).encode()),"pts":t,"time_base":list(tb),
             "frame_size":[8,8],"timestamp_reviewed":True,"timestamp_reviewer_id":"fixture",
             "context":{"reviewed":True,"reviewer_id":"fixture","view":"own","phase":"planning","segment_id":"s","camera_id":"c"}}
        if i:
            prior=idx["rows"][-1]
            row["interval"]={"state":"clear","camera_cut":False,"reviewed":True,"reviewer_id":"fixture",
                             "previous_frame_id":prior["frame_id"],"previous_source_sha256":prior["source_sha256"]}
        idx["rows"].append(row)
    rv={"schema_version":rb.SCHEMA,"asset_sha256":idx["asset_sha256"],"index_sha256":rb.digest(dump(idx)),
        "purpose":"generated_fixture","single_game_single_own_pov_reviewed":True,"reviewer_id":"fixture",
        "game_id":"g","own_pov_id":"p","development_only_not_held_out":True,"local_review_permitted":True,"readings":[]}
    return idx,rv


def put(idx,rv,i,value,field=rb.FIELDS[2],status="visible"):
    r=idx["rows"][i]
    rv["readings"].append({"frame_id":r["frame_id"],"source_sha256":r["source_sha256"],"field":field,"value":value,
                           "status":status,"reviewed_by_human":True,"reviewer_id":"fixture"})


def run(idx,rv,**kw):
    return rb.plan(dump(idx),dump(rv),**kw)


class TestBrackets(unittest.TestCase):
    def test_irregular_midpoint_not_ordinal(self):
        idx,rv=fixture((0,10,17,30,55,100))
        put(idx,rv,0,5);put(idx,rv,-1,10)
        q,a=run(idx,rv)
        self.assertEqual(q["requests"][0]["frame_id"],"f4")
        self.assertEqual(a["windows"][0]["max_subwindow_seconds_if_readable"],[11,200])
        self.assertNotIn("value",str(q))
        self.assertNotIn("left",str(q))

    def test_new_third_value_splits_both(self):
        idx,rv=fixture();put(idx,rv,0,10);put(idx,rv,-1,11);put(idx,rv,3,18)
        _,a=run(idx,rv)
        self.assertEqual([(x["left_value"],x["right_value"])for x in a["windows"]],[(10,18),(18,11)])
        self.assertTrue(all(x["event_count"] is None and x["exact_event_time"] is None for x in a["windows"]))

    def test_same_endpoints_make_no_claim(self):
        idx,rv=fixture();put(idx,rv,0,0);put(idx,rv,-1,0)
        self.assertEqual(run(idx,rv)[1]["windows"],[])

    def test_hidden_and_ambiguous_break_not_interpolate(self):
        for status in ("hidden","ambiguous"):
            idx,rv=fixture();put(idx,rv,0,10);put(idx,rv,-1,11);put(idx,rv,2,None,status=status)
            self.assertFalse(run(idx,rv)[1]["windows"])

    def test_adjacent_disagreement_remains_uncertain(self):
        idx,rv=fixture((0,10));put(idx,rv,0,0);put(idx,rv,1,1)
        q,a=run(idx,rv);self.assertFalse(q["requests"])
        self.assertEqual(a["windows"][0]["width_seconds"],[1,100])

    def test_tie_break_and_negative_pts(self):
        idx,rv=fixture((-5,-3,-1,1),(1,100));put(idx,rv,0,0);put(idx,rv,-1,1)
        self.assertEqual(run(idx,rv)[0]["requests"][0]["frame_id"],"f1")

    def test_field_coalescing_and_budget(self):
        idx,rv=fixture();put(idx,rv,0,"2-1",rb.FIELDS[0]);put(idx,rv,-1,"2-2",rb.FIELDS[0])
        put(idx,rv,0,10);put(idx,rv,-1,11);put(idx,rv,4,2,rb.FIELDS[1]);put(idx,rv,-1,3,rb.FIELDS[1])
        q,a=run(idx,rv,budget=1)
        self.assertEqual(len(a["windows"]),3);self.assertEqual(len(q["requests"]),1)
        self.assertEqual(q["requests"][0]["fields"],sorted([rb.FIELDS[0],rb.FIELDS[2]]))

    def test_bounds_exhaustive_discrete_ticks(self):
        for ticks in itertools.combinations(range(9),5):
            idx,rv=fixture(ticks);put(idx,rv,0,1);put(idx,rv,-1,2)
            q,a=run(idx,rv)
            best=min(max(t-ticks[0],ticks[-1]-t) for t in ticks[1:-1])
            self.assertEqual(Fraction(*a["windows"][0]["max_subwindow_seconds_if_readable"]),Fraction(best,1000))
            self.assertIn(q["requests"][0]["pts"],ticks[1:-1])

    def test_context_or_interval_break(self):
        for where,name,v in (("context","reviewed",False),("context","view","scout"),("context","phase","combat"),
                             ("context","camera_id","b"),("context","segment_id","z"),("interval","reviewed",False),
                             ("interval","previous_source_sha256","e"*64),("interval","previous_frame_id","wrong"),
                             ("interval","camera_cut",True),("interval","state","unknown")):
            idx,rv=fixture();idx["rows"][3][where][name]=v;rv["index_sha256"]=rb.digest(dump(idx))
            put(idx,rv,0,0);put(idx,rv,-1,1)
            self.assertFalse(run(idx,rv)[1]["windows"])

    def test_max_gap_vs_window_width(self):
        idx,rv=fixture((0,50,500,550));put(idx,rv,0,0);put(idx,rv,-1,1)
        self.assertFalse(run(idx,rv)[1]["windows"])

    def test_resolution_break(self):
        idx,rv=fixture();idx["rows"][2]["frame_size"]=[8,16];rv["index_sha256"]=rb.digest(dump(idx))
        put(idx,rv,0,0);put(idx,rv,-1,1);self.assertFalse(run(idx,rv)[1]["windows"])

    def test_no_unreviewed_or_boolean_values(self):
        idx,rv=fixture();put(idx,rv,0,True)
        with self.assertRaises(ValueError):run(idx,rv)
        rv["readings"][0].update(value=1,reviewed_by_human=False)
        with self.assertRaises(ValueError):run(idx,rv)

    def test_duplicate_or_mismatched_readings_rejected(self):
        idx,rv=fixture();put(idx,rv,0,0);put(idx,rv,0,1)
        with self.assertRaises(ValueError):run(idx,rv)
        rv["readings"].pop();rv["readings"][0]["source_sha256"]="e"*64
        with self.assertRaises(ValueError):run(idx,rv)

    def test_locked_or_unapproved_rejected(self):
        for k,v in (("purpose","locked"),("development_only_not_held_out",False),("local_review_permitted",False),
                    ("single_game_single_own_pov_reviewed",False),("index_sha256","c"*64),("asset_sha256","d"*64)):
            idx,rv=fixture();rv[k]=v
            with self.assertRaises(ValueError):run(idx,rv)

    def test_duplicate_pts_duplicate_keys_and_nonfinite_rejected(self):
        idx,rv=fixture((0,0))
        with self.assertRaises(ValueError):run(idx,rv)
        for x in (b'{"a":1,"a":2}',b'{"bad":NaN}'):
            with self.assertRaises(ValueError):rb.strict(x)

    @unittest.skipUnless(shutil.which("ffmpeg") and shutil.which("ffprobe"),"requires ffmpeg/ffprobe")
    def test_actual_generated_vfr_decode(self):
        # Create a silent VFR fixture, probe actual container PTS, decode actual
        # presentation-order RGB, bind per-frame raster digests and run both CLI modes.
        import sys
        with tempfile.TemporaryDirectory() as tmp:
            d=Path(tmp); vid=d/"fixture.mkv"
            subprocess.run(["ffmpeg","-v","error","-f","lavfi","-i","testsrc=size=32x24:rate=100:duration=0.06",
                "-vf",r"setpts=if(lt(N\,3)\,N\,3+3*(N-3))","-fps_mode","vfr","-c:v","ffv1",str(vid)],check=True)
            meta=json.loads(subprocess.check_output(["ffprobe","-v","error","-select_streams","v:0","-show_entries",
                "stream=time_base:frame=pts","-of","json",str(vid)]))
            pts=[r["pts"] for r in meta["frames"]];tb=list(map(int,meta["streams"][0]["time_base"].split("/")))
            self.assertGreater(len(set(b-a for a,b in zip(pts,pts[1:]))),1)
            rgb=subprocess.check_output(["ffmpeg","-v","error","-i",str(vid),"-map","0:v:0","-fps_mode","passthrough",
                "-f","rawvideo","-pix_fmt","rgb24","-"])
            n=32*24*3; self.assertEqual(len(rgb),n*len(pts))
            idx,rv=fixture(pts,tb)
            idx["asset_sha256"]=rv["asset_sha256"]=rb.digest(vid.read_bytes())
            for i,r in enumerate(idx["rows"]):
                # Scheduler's source_sha256 denotes an encoded raster. PPM is lossless.
                raster=b"P6\n32 24\n255\n"+rgb[i*n:(i+1)*n]
                r.update(source_sha256=rb.digest(raster),frame_size=[32,24],file=f"frame-{i}.ppm")
                (d/r["file"]).write_bytes(raster)
                if i:r["interval"]["previous_source_sha256"]=idx["rows"][i-1]["source_sha256"]
            rv["index_sha256"]=rb.digest(dump(idx));put(idx,rv,0,3);put(idx,rv,-1,4)
            a=d/"index.json";b=d/"reviews.json";a.write_bytes(dump(idx));b.write_bytes(dump(rv))
            cli=[sys.executable,str(Path(rb.__file__).resolve()),str(a),str(b)]
            q=json.loads(subprocess.check_output(cli));audit=json.loads(subprocess.check_output(cli+["--audit"]))
            expected=min(pts[1:-1],key=lambda t:(abs(2*t-pts[0]-pts[-1]),t))
            self.assertEqual(q["requests"][0]["pts"],expected)
            self.assertEqual(len(audit["windows"]),1)

if __name__=="__main__":
    unittest.main()
