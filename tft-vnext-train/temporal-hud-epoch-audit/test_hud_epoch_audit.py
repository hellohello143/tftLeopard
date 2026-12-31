import unittest
from dataclasses import replace
from fractions import Fraction
from hud_epoch_audit import Audit, Observation, Occurrence, FIELDS, sha

A,G,E,M,P,L=(sha(x.encode()) for x in ("asset","grant","export","model","policy","layout"))
TB=Fraction(1,1000)
ROI=(1,1,3,3)

def make_audit():
    return Audit(asset_sha256=A,grant_sha256=G,export_sha256=E,model_sha256=M,policy_sha256=P,max_gap=Fraction(1,5))

def make_frame(i,pts,*,changed=False,outside=False,vis="verified_own_visible",view="verified_own",cut=False,shot="first",layout=L,readback=b"complete-output",tb=TB):
    pixels=bytearray([20]*(4*4*3))
    if changed:pixels[(4+1)*3]=21
    if outside:pixels[0]=17
    raw=bytes(pixels)
    obs=[]
    for f in FIELDS:
        decision=vis if f==FIELDS[0] else "unknown"
        kwargs=(ROI,layout,sha(f.encode()+readback),10_000) if decision=="verified_own_visible" else (None,None,None,None)
        roi,lay,value,elapsed=kwargs
        obs.append(Observation(f,decision,roi,lay,sha(f"{i}-{pts}-{f}".encode()),value,elapsed))
    return Occurrence(A,G,E,M,P,i,pts,tb,(4,4),raw,sha(raw),shot,cut,view,tuple(obs))

def first(a,f):return a.step(f)["decisions"][0]

class Tests(unittest.TestCase):
    def test_vfr_exact_repeat_outside_change_origin_retained(self):
        a=make_audit()
        x=first(a,make_frame(0,1100));y=first(a,make_frame(1,1151));z=first(a,make_frame(2,1267,outside=True))
        self.assertEqual(x["decision"],"fresh_epoch_start")
        for q in (y,z):
            self.assertEqual(q["decision"],"same_epoch_paired_match")
            self.assertEqual(q["origin_evidence"],x["origin_evidence"])
            self.assertFalse(q["new_independent_confirmation"])
        self.assertEqual(z["current_occurrence"]["pts"],1267)
        self.assertNotEqual(x["current_occurrence"]["native_rgb_sha256"],z["current_occurrence"]["native_rgb_sha256"])
        self.assertEqual(a.aggregate()["counts"]["hypothetical_matched_reuse_reads"],2)
        self.assertEqual(a.aggregate()["actual_reader_skips"],0)

    def test_change_revert_never_reuse_old_epoch(self):
        a=make_audit();x=first(a,make_frame(0,1100));y=first(a,make_frame(1,1126,changed=True));z=first(a,make_frame(2,1160))
        self.assertEqual([q["epoch"] for q in (x,y,z)],[1,2,3])
        self.assertEqual(x["crop_sha256"],z["crop_sha256"])
        self.assertEqual(z["origin_evidence"]["ordinal"],2)
        self.assertFalse(z["hypothetical_reuse_eligible"])

    def test_hidden_and_unknown_invalidate_no_current_value(self):
        a=make_audit();first(a,make_frame(0,1000))
        x=first(a,make_frame(1,1050,vis="hidden"))
        self.assertIsNone(x["origin_evidence"])
        y=first(a,make_frame(2,1100))
        self.assertEqual(y["epoch"],2);self.assertFalse(y["hypothetical_reuse_eligible"])
        first(a,make_frame(3,1140,vis="unknown",view="scout"))
        z=first(a,make_frame(4,1180))
        self.assertEqual(z["epoch"],3)
        self.assertEqual(z["reason"],"view_change")

    def test_source_gap_native_clock_gap_cut_layout(self):
        a=make_audit();first(a,make_frame(0,1000))
        for f,why in [(make_frame(2,1050),"source_ordinal_gap"),(make_frame(3,1500),"source_time_gap"),(make_frame(4,1550,cut=True),"shot_cut"),(make_frame(5,1600,shot="next"),"shot_cut"),(make_frame(6,1640,shot="next",layout=sha(b"other")),"roi_layout_or_crop_changed"),(make_frame(7,3400,tb=Fraction(1,2000),shot="next"),"source_clock_change")]:
            self.assertEqual(first(a,f)["reason"],why)

    def test_paired_mismatch_forbids_reuse_and_invalidates(self):
        a=make_audit();first(a,make_frame(0,1000));x=first(a,make_frame(1,1040,readback=b"different"))
        self.assertEqual(x["decision"],"same_pixels_readback_conflict")
        self.assertFalse(x["hypothetical_reuse_eligible"])
        y=first(a,make_frame(2,1081,readback=b"different"))
        self.assertEqual(y["origin_evidence"]["ordinal"],1)
        self.assertEqual(a.aggregate()["counts"]["same_pixels_readback_conflict"],1)

    def test_fail_closed_malformed_and_no_partial_mutation(self):
        a=make_audit();f=make_frame(0,1000);first(a,f);before=a.aggregate()
        nxt=make_frame(1,1050)
        bad_obs=replace(nxt.observations[0],roi=(1,1,5,3))
        claims=[f,replace(nxt,asset_sha256=G),replace(nxt,model_sha256=P),replace(nxt,native_rgb_sha256="0"*64),
                replace(nxt,observations=(bad_obs,)+nxt.observations[1:]),replace(nxt,view="scout"),
                replace(nxt,observations=nxt.observations[:-1]),replace(nxt,observations=(replace(nxt.observations[0],visibility="hidden"),)+nxt.observations[1:])]
        for q in claims:
            with self.assertRaises(ValueError):a.step(q)
            self.assertEqual(a.aggregate(),before)
        self.assertEqual(first(a,nxt)["decision"],"same_epoch_paired_match")

    def test_field_local_invalidation_not_cross_field(self):
        a=make_audit();f=make_frame(0,1000)
        obs=replace(f.observations[0],field=FIELDS[1],roi=(0,0,1,1))
        f=replace(f,observations=(f.observations[0],obs,f.observations[2]));a.step(f)
        g=make_frame(1,1050,changed=True)
        obs=replace(obs,context_review_sha256=sha(b"second-review"))
        g=replace(g,observations=(g.observations[0],obs,g.observations[2]))
        r=a.step(g)["decisions"]
        self.assertEqual(r[0]["decision"],"fresh_epoch_start")
        self.assertEqual(r[1]["decision"],"same_epoch_paired_match")

if __name__=="__main__":unittest.main()
