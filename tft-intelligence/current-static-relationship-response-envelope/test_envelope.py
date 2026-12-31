import unittest
from envelope import legacy,envelope,parse
class Tests(unittest.TestCase):
 def setUp(self):
  self.query=legacy().query;self.data=({},{},{},{},{},{},[],[],[])
  self.q=dict(scope='DataDragon',version='16.24.1',locale='en_US',kind='champion',provider_id='SYN_A')
 def call(self,q):return envelope(self.data,q,legacy_query=self.query)
 def test_wrong_locale(self):
  a=self.q|{'locale':'ko_KR'};b=self.q|{'locale':'fr_FR'}
  x,y=self.call(a),self.call(b);self.assertNotEqual(x,y);self.assertEqual(x['result'],y['result'])
  self.assertEqual(x['requested_coordinates']['locale'],'ko_KR');self.assertEqual(x['result'],self.query(self.data,**a))
 def test_distinct_id(self):
  a=self.call(self.q);b=self.call(self.q|{'provider_id':'SYN_B'})
  self.assertEqual(a['result'],b['result']);self.assertNotEqual(a,b);self.assertEqual(b['requested_coordinates']['provider_id'],'SYN_B')
 def test_wrong_version_scope(self):
  for q in (self.q|{'version':'16.24.2'},self.q|{'scope':'CommunityDragon'}):
   x=self.call(q);self.assertEqual(x['result'],self.query(self.data,**q));self.assertEqual(x['result']['reason'],'exact_snapshot_unavailable');self.assertIsNone(x['result']['relationships']);self.assertFalse(x['result']['verified_live']);self.assertTrue(x['coordinates_are_request_not_verified_source_truth'])
 def test_malformed(self):
  for q in ({},self.q|{'locale':False},self.q|{'provider_id':' '},self.q|{'scope':'X'*101},self.q|{'kind':'x\n'},self.q|{'extra':True}):
   with self.assertRaises(ValueError):self.call(q)
 def test_parser(self):
  for b in (b'{"locale":"x","locale":"y"}',b'{"x":NaN}',b' '*8193,b'\xff'):
   with self.assertRaises(ValueError):parse(b)
 def test_nested_legacy_candidate_not_promoted(self):
  q=self.q|{'kind':'item'};data=({},{},{},{},{'ref':{'provider_item_id':'SYN_A'}},{},[],[],[])
  x=envelope(data,q,legacy_query=self.query);self.assertEqual(x['result'],self.query(data,**q));self.assertIn('external_candidate',x['result']);self.assertIsNone(x['result']['relationships']);self.assertFalse(x['result']['verified_live'])

 def test_exec_exact_checked_bytes(self):
  import tempfile
  from pathlib import Path
  from unittest.mock import patch
  import envelope as e
  original=e.LEGACY.read_bytes()
  with tempfile.TemporaryDirectory() as td:
   path=Path(td)/'relationships.py';path.write_bytes(original)
   real=Path.read_bytes
   def read_then_replace(p):
    b=real(p)
    if p==path:p.write_bytes(b'# changed after check\n')
    return b
   with patch.object(e,'LEGACY',path),patch.object(Path,'read_bytes',read_then_replace):
    self.assertTrue(callable(e.legacy().query))
 def test_unpaired_surrogate_and_valid_unicode(self):
  import json
  with self.assertRaises(ValueError):parse(json.dumps(self.q|{'provider_id':chr(0xd800)}).encode('ascii'))
  q=self.q|{'provider_id':'고양이🐈'}
  self.assertEqual(parse(json.dumps(q).encode('ascii')),q)
