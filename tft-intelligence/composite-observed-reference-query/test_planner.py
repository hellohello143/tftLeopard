import tempfile,unittest
from pathlib import Path
from planner import validate_batch,parse_request,batch,reference_coverage,private_write
from audit import questions,ref,request,SHA_A
class TestPlan(unittest.TestCase):
 def test_exact_duplicate_ids_and_wrong_slot_reject(self):
  r=request('x','offer',source_sha256=SHA_A,slot_index=1)
  for rows in ([r,r],[dict(r,slot_index=True)],[dict(r,source_sha256='bad')],[dict(r,kind=[])],[dict(r,source_sha256=SHA_A,field='other')]):
   with self.assertRaises(ValueError):validate_batch(rows)
  validate_batch(questions())
 def test_duplicate_json_fields_and_nonfinite_reject(self):
  for raw in ('[{"id":"x","id":"y"}]','[{"x":NaN}]'):
   with self.assertRaises(ValueError):parse_request(raw)
 def test_wrong_reference_type_no_fallback(self):
  for r in (ref('16.24'),dict(ref(),filters={'cost':True}),dict(ref(),filters={'name':''})):
   with self.assertRaises(ValueError):validate_batch([request('r','reference_coverage',reference=r)])
 def test_unsupported_locale_never_calls_static(self):
  class NoCall:
   def run(self,*a,**k):raise AssertionError('unsupported locale should not query')
  d=reference_coverage(NoCall(),ref(locale='ko_KR'),Path('missing'))
  self.assertEqual(d['status'],'unsupported_exact_reference_locale');self.assertIsNone(d['matching_definitions'])
 def test_private_flag_and_current_refusal_before_data_read(self):
  q=[request('q','as_of_current',source_sha256=SHA_A)]
  with self.assertRaises(ValueError):batch(q,Path('missing'),'',Path('missing'))
  r=batch(q,Path('missing'),'0'*64,Path('missing'),private_local=True)
  self.assertEqual(r['questions'][0]['status'],'refused_current_or_temporal_scope')
  self.assertEqual(r['read_counts']['claim_evidence_reads'] if 'claim_evidence_reads' in r['read_counts'] else 0,0)
  self.assertFalse(r['evidence_catalog'])
 def test_local_output_private_and_exclusive(self):
  with tempfile.TemporaryDirectory() as tmp:
   p=Path(tmp)/'local.json';private_write(p,{'x':None})
   self.assertEqual(p.stat().st_mode&0o777,0o600)
   with self.assertRaises(FileExistsError):private_write(p,{'new':False})
