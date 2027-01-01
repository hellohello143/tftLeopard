"""Generated view-consistency normalization tests."""
import unittest
import normalize

def fixture(observed, mapped):
    mapping = {"source_sha256":"a"*64,"calibration_sha256":"b"*64,
        "dataset_class":"synthetic","rights":"own","rights_note":"generated",
        "rights_reviewed":True,"locator":"generated.mkv","canonical_game_key":"generated-role-check",
        "patch":{"set_id":"fixture","game_version":"synthetic","queue":"fixture","locale":"en"},
        "split_group":"generated","clock_definition":"elapsed",
        "spans":[{"segment_id":"span","alignment":"confirmed","view":mapped,
                  "pov_seat":1 if mapped=="player" else None,"src_start_ms":0,"src_end_ms":1000,
                  "game_start_ms":0,"game_end_ms":1000}]}
    row = {"schema_version":"tft-vision/0.3.1","asset_sha256":"a"*64,
        "calibration_sha256":"b"*64,"source_class":"synthetic_fixture","elapsed_us":0,
        "frame_size":[100,100],"pts":0,"time_base":"1/1000","segment_id":"span",
        "view":observed,"observations":[{"field":"gold","status":"machine_candidate","value":"42",
        "reason":None,"method":"ocr","raw_score":.99,"bbox_xyxy_px":[10,10,20,20],"roi_rgb_sha256":"c"*64}]}
    return row, mapping

def build(row, mapping):
    return normalize.build([row],mapping,"d"*64,"e"*64)

class ViewConsistency(unittest.TestCase):
    def test_known_conflicts(self):
        for observed in ("player","broadcast","postgame"):
            for mapped in ("player","broadcast","postgame"):
                if observed != mapped:
                    with self.subTest(observed=observed,mapped=mapped), self.assertRaisesRegex(ValueError,"view conflicts"):
                        build(*fixture(observed,mapped))
    def test_compatible_and_legacy(self):
        for observed,mapped in (("player","player"),("broadcast","broadcast"),("postgame","postgame"),
                                ("broadcast","unknown"),("synthetic_test_panel","unknown"),("unknown","unknown")):
            with self.subTest(observed=observed,mapped=mapped):
                result=build(*fixture(observed,mapped))
                self.assertEqual(len(result["facts"]),1)
                self.assertEqual(result["facts"][0]["access"],"retrospective")
    def test_no_observations(self):
        row,mapping=fixture("broadcast","player")
        row["observations"]=[]
        result=build(row,mapping)
        self.assertEqual(result["facts"],[])
        self.assertEqual(result["evidence"],[])
if __name__=="__main__":
    unittest.main()
