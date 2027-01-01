import json,pathlib,subprocess,sys,tempfile,unittest
from agent_catalog import build,CatalogInputMissing
HERE=pathlib.Path(__file__).resolve().parent
class CatalogSourceRootTest(unittest.TestCase):
 def test_complete_and_missing_input(self):
  with tempfile.TemporaryDirectory() as td:
   root=pathlib.Path(td);sources=root/'sources';sources.mkdir()
   out=root/'catalog.sqlite';out.write_bytes(b'preserved')
   def call():
    return subprocess.run([sys.executable,'-O',str(HERE/'agent_catalog.py'),'--db',str(out),'build','--source-root',str(sources)],capture_output=True,text=True)
   bad=call();self.assertEqual(bad.returncode,2);self.assertIn('Missing catalog input workstreams/ontology/fields.json',bad.stderr);self.assertIn('--source-root',bad.stderr);self.assertEqual(bad.stdout,'');self.assertEqual(out.read_bytes(),b'preserved');self.assertEqual(list(root.glob('*.sqlite')),[out])
   files={'workstreams/ontology/fields.json':json.dumps([{'field_id':'fixture.field'}]),'workstreams/items/item_event_ontology.json':json.dumps({'event_types':[{'id':'fixture.event'}]})}
   for n in ('riot_items','community_item_definitions','item_recipes','mutator_index','patch_19_2_item_changes'):files['workstreams/items/'+n+'.jsonl']=''
   files['reference/riot_static/entities.jsonl']=''
   for n in ('omni_tft_video_index','omni_tft_evidence_locators'):files['workstreams/acquisition/reference/'+n+'.jsonl']=''
   for rel,body in files.items():
    p=sources/rel;p.parent.mkdir(parents=True,exist_ok=True);p.write_text(body)
   good=call();self.assertEqual(good.returncode,0,good.stderr);self.assertEqual(json.loads(good.stdout),{'field':1,'item_event':1})
   before=out.read_bytes()
   (sources/'workstreams/items/riot_items.jsonl').write_text('{invalid\n')
   with self.assertRaises(json.JSONDecodeError):build(out,sources)
   self.assertEqual(out.read_bytes(),before);self.assertEqual(list(root.glob('*.sqlite')),[out])
if __name__=='__main__':unittest.main()
