import copy,unittest
from audit_contract import validate_and_score,FIELDS
H="a"*64;S="b"*64;M="c"*64;P="d"*64
def fixture():
    split={"rows":[{"source_sha256":H,"dimensions":[1280,720],"partition":"heldout"}]}
    ref={"rows":[{"source_sha256":H,"field":f,"partition":"heldout","status":"agreed_readable" if i!=2 else "agreed_hidden","reference_value":v} for i,(f,v) in enumerate(zip(FIELDS,("4-5",1,None)))]}
    source={"game_state":None,"fields":{f:{"value":v,"roi":[10,10,20,20] if v is not None else None} for f,v in zip(FIELDS,("4-5",None,None))}}
    arm={"predictions":{H:source},"timing":{"n":2,"p50_ms":1,"p95_nearest_rank_ms":2,"max_ms":2}}
    pred={"source_split_sha256":S,"predictor_sha256":M,"profile_sha256":P,"raw_media_exported":False,"source_count":1,"repeats":2,"runs":{"operational":arm,"diagnostic_all_fields":copy.deepcopy(arm)}}
    return split,ref,pred
def run(s,r,p):return validate_and_score(s,r,p,split_sha=S,model_sha=M,profile_sha=P,role="heldout")
class Contract(unittest.TestCase):
    def test_abstain_counts_as_miss(self):
        s,r,p=fixture();d=run(s,r,p)["reports"]["operational"];self.assertEqual(d["readable_exact_rate"],.5);self.assertEqual(d["counts"]["abstain"],1)
    def test_bool_not_int(self):
        s,r,p=fixture();p["runs"]["operational"]["predictions"][H]["fields"][FIELDS[1]]={"value":True,"roi":[1,1,5,5]}
        with self.assertRaises(ValueError):run(s,r,p)
    def test_denominator_slot_missing(self):
        s,r,p=fixture();r["rows"].pop()
        with self.assertRaises(ValueError):run(s,r,p)
    def test_duplicate_hash(self):
        s,r,p=fixture();s["rows"].append(s["rows"][0])
        with self.assertRaises(ValueError):run(s,r,p)
    def test_wrong_model(self):
        s,r,p=fixture();p["predictor_sha256"]="e"*64
        with self.assertRaises(ValueError):run(s,r,p)
    def test_candidate_promotion(self):
        s,r,p=fixture();p["runs"]["operational"]["predictions"][H]["game_state"]={"round":"4-5"}
        with self.assertRaises(ValueError):run(s,r,p)
    def test_missing_evidence(self):
        s,r,p=fixture();p["runs"]["operational"]["predictions"][H]["fields"][FIELDS[0]]["roi"]=[0,0,1400,5]
        with self.assertRaises(ValueError):run(s,r,p)
    def test_timing_denominator(self):
        s,r,p=fixture();p["runs"]["operational"]["timing"]["n"]=1
        with self.assertRaises(ValueError):run(s,r,p)
    def test_hidden_false_accept(self):
        s,r,p=fixture();p["runs"]["operational"]["predictions"][H]["fields"][FIELDS[2]]={"value":0,"roi":[1,1,5,5]}
        d=run(s,r,p)["reports"]["operational"];self.assertEqual(d["counts"]["hidden_false_accept"],1);self.assertEqual(d["accept_precision"],.5)

    def test_same_source_in_training_and_holdout(self):
        split, ref, pred = fixture()
        split["rows"].append(split["rows"][0] | {"partition": "train"})
        with self.assertRaisesRegex(ValueError, "duplicate source"):
            run(split, ref, pred)

    def test_counts_must_be_integers(self):
        split, ref, pred = fixture()
        with self.assertRaisesRegex(ValueError, "source count"):
            run(split, ref, pred | {"source_count": True})
        pred["runs"]["operational"]["timing"]["n"] = 2.0
        with self.assertRaisesRegex(ValueError, "timing denominator"):
            run(split, ref, pred)

    def test_unfiltered_reference_must_match_partition(self):
        split, ref, pred = fixture()
        ref["rows"][0]["partition"] = "train"
        with self.assertRaisesRegex(ValueError, "reference partition"):
            validate_and_score(split, ref, pred, split_sha=S, model_sha=M, profile_sha=P)


if __name__ == "__main__":
    unittest.main()
