import os,tempfile,unittest
from pathlib import Path
from snapshot import Builder,ident,snapshot,write_private
class TestSnapshot(unittest.TestCase):
 def make(self):
  b=Builder(private=False,label='generated slot query contract')
  s=b.still(sha='a'*64,locator='generated',group_key='g',width=100,height=50)
  p=b.subject(s,'screen','screen');r=ident('reviewer','generated')
  for local,value in [('indexed-slot-1',False),('indexed-slot-2',True),('unindexed-visible-record-1',None)]:
   sub=b.subject(s,'shop_slot',local,p);e=b.evidence(s,'visible_pixels','generated',local,[1,1,10,10],'b'*64,'generated_signal')
   b.claim(s,sub,'slot.occupied','manual_label','known' if value is not None else 'unknown','visible_pixels' if value is not None else 'unknown',value=value,reviewer=r,evidence=[e])
   q=b.subject(s,'hud_field',local+'#printed-name',sub)
   b.claim(s,q,'hud.text_raw','manual_label','unknown','unknown',reviewer=r,evidence=[e])
  return b.finish()
 def test_empty_unknown_and_index_distinct(self):
  q=snapshot(self.make(),'a'*64);self.assertEqual(q['absolute_slots_without_indexed_review'],[3,4,5])
  self.assertEqual([x['absolute_slot_index'] for x in q['reviewed_slot_records']],[1,2,None])
  self.assertEqual([x['fields']['slot.occupied']['value'] for x in q['reviewed_slot_records']],[False,True,None])
  self.assertEqual(len({x['fields']['printed-name']['claim_id'] for x in q['reviewed_slot_records']}),3)
 def test_exact_source_required(self):
  with self.assertRaises(ValueError):snapshot(self.make(),'f'*64)
 def test_private_output_exclusive_mode(self):
  with tempfile.TemporaryDirectory() as t:
   p=Path(t)/'out.json';write_private(p,{'example':None});self.assertEqual(os.stat(p).st_mode&0o777,0o600)
   with self.assertRaises(FileExistsError):write_private(p,{'other':1})
