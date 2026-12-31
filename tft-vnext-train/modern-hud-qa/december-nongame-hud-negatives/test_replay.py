import unittest
from replay import earlier_stage
def sel(xs):
    vals={x['readback']['value'] for x in xs if x['eligible'] and x['readback']['value'] is not None}
    return next(iter(vals)) if len(vals)==1 else None
def record(value=None,guard=None,refused=False):
    a={'source':'generated_component_or_reviewed_geometry_hypothesis','eligible':True,'readback':{'value':value}}
    c={'source':'independent_complete_stage_ocr','readback':{'value':guard}}
    return {'status':'unsupported_source_viewport' if refused else 'research_candidate_only','source_route':{'eligible':not refused,'exact_1280_pixels':True,'source_viewport_xyxy':[0,0,1280,720]},'fields':{'phase.round_raw':{'value':guard,'attempts':[{'normalized_evidence':x} for x in [a,c]]}}}
class Contract(unittest.TestCase):
    def test_traces_reconstruct(self):
        self.assertIsNone(earlier_stage(record(),sel))
        self.assertEqual(earlier_stage(record('3-4'),sel),'3-4')
    def test_unsupported_not_a_negative_read(self):
        with self.assertRaises(ValueError):earlier_stage(record(refused=True),sel)
    def test_nonmatching_guarded_trace(self):
        z=record('3-4');z['fields']['phase.round_raw']['value']='3-4'
        with self.assertRaises(ValueError):earlier_stage(z,sel)
    def test_wrong_ambiguous_trace(self):
        z=record();z['fields']['phase.round_raw']['attempts'].append({'normalized_evidence':{}})
        with self.assertRaises(ValueError):earlier_stage(z,sel)
