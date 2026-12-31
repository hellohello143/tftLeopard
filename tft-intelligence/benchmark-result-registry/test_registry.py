import json,tempfile,unittest
from pathlib import Path
from registry import HERE,ROOT,aggregate,load_one,parse,select,sha,hud,timing,safe_path
class Tests(unittest.TestCase):
 def test_actual_selected_public_aggregates(self):
  pins=parse((HERE/"PINNED-AGGREGATES.json").read_bytes());rows=aggregate(ROOT,pins)
  self.assertEqual(len(rows),11)
  self.assertEqual(rows,json.loads((HERE/"REGISTRY.json").read_text())["records"])
  self.assertFalse(select(rows,evidence="actual_current_live"))
  self.assertFalse(any(r["qualified"] or r["production_default_promoted"] for r in rows))
  h=select(rows,id="historical_video_hud")[0]["arms"]["frozen_native720"]["hud"]
  self.assertEqual((h["visible_fields"],h["correct_fields"],h["wrong_accepted_fields"],h["abstained_visible_fields"]),(36,0,12,24))
  self.assertFalse(select(rows,evidence="live_listing_capture_unverified"))
  pre=select(rows,id="prelaunch_editorial_resize")[0]
  self.assertEqual(pre["arms"]["transformed"]["hud"]["hidden_false_accepts"],0)
  gen=select(rows,id="generated_resolution_matched_identity")[0]
  self.assertEqual(gen["arms"]["matched"]["identity"]["hard_unknown_false_accepted"],2)
  grad=select(rows,id="generated_gradient_palette_identity")[0]
  self.assertEqual(grad["arms"]["palette_gradient"]["identity"]["known_correct_accepted"],9)
 def test_conjunctive_filters(self):
  rows=aggregate(ROOT,parse((HERE/"PINNED-AGGREGATES.json").read_bytes()))
  a=select(rows,evidence="generated",family="body_detection")
  self.assertEqual([r["id"] for r in a],["generated_body_common","generated_body_crowd"])
  self.assertEqual(select(rows,id="generated_body_common",evidence="historical_real_video"),[])
 def test_pin_allowlist_and_tamper(self):
  with tempfile.TemporaryDirectory() as td:
   root=Path(td);raw=b'{"scope":"generated-only"}';a=root/"aggregate.json";a.write_bytes(raw)
   m=root/"PUBLIC-FILES.json";mb=json.dumps({"files":[{"path":"aggregate.json","bytes":len(raw),"sha256":sha(raw)}]}).encode();m.write_bytes(mb)
   p={"manifest_path":"PUBLIC-FILES.json","manifest_sha256":sha(mb),"manifest_bytes":len(mb),"aggregate_relative_path":"aggregate.json","aggregate_sha256":sha(raw),"aggregate_bytes":len(raw)}
   self.assertEqual(load_one(root,p)["scope"],"generated-only")
   a.write_bytes(b'{"scope":"changed"}')
   with self.assertRaises(ValueError):load_one(root,p)
   with self.assertRaises(ValueError):load_one(root,p|{"aggregate_relative_path":"private/aggregate.json"})
 def test_no_metadata_unsafe_paths(self):
  for path in ("../aggregate.json","/tmp/a.json","private/a.json","a/../b.json","a//b.json","a.py"):
   with self.assertRaises(ValueError):safe_path(ROOT,path)
 def test_denominator_and_unit_validation(self):
  with self.assertRaises(ValueError):hud(2,1,1,1,0,0)
  with self.assertRaises(ValueError):hud(2,2,0,0,1,2)
  with self.assertRaises(ValueError):timing(3,5,2,"invalid")
if __name__=="__main__":unittest.main()
