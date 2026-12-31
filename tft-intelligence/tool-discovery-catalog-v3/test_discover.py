import json,shutil,tempfile,unittest
from discover import *
class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.doc=load()
    def tool(self,id):return next(t for t in self.doc['tools'] if t['id']==id)
    def test_metadata_only_never_emits_argv(self):
        d=discover(self.doc);self.assertEqual(len(d['tools']),5)
        self.assertTrue(all(t['source_check']['status']=='not_verified' and t['descriptive_command'] is None for t in d['tools']))
        r=self.tool('recipe-index-opt-in')['example_route']
        self.assertIsNone(discover(self.doc,route=r)['tools'][0]['descriptive_command'])
    def test_each_real_source_and_example_route(self):
        for t in self.doc['tools']:
            d=discover(self.doc,tool_id=t['id'],route=t['example_route'],verify_sources=True)
            x=d['tools'][0];self.assertEqual(x['source_check']['status'],'source_pins_match')
            self.assertEqual(x['descriptive_command']['argv'][2],t['runtime_entrypoint'])
            self.assertFalse(x['descriptive_command']['automatically_executed']);self.assertFalse(d['runtime_inputs_verified'])
    def test_tailoring_does_not_advertise_wrong_input(self):
        t=self.tool('static-semantic-query');r=next(r for r in t['coordinates'] if r['version']=='14.24.1' and r['kind']=='item')
        x=discover(self.doc,route=r,verify_sources=True)['tools'][0]['descriptive_command']['stdin_example']
        self.assertEqual(x['kind'],'item');self.assertEqual(x['version'],'14.24.1');self.assertEqual(x['filters'],{})
        t=self.tool('trait-locale-parity');r=next(r for r in t['coordinates'] if r['locale']=='ko_KR')
        self.assertEqual(discover(self.doc,route=r,verify_sources=True)['tools'][0]['descriptive_command']['stdin_example']['locale'],'ko_KR')
    def test_wrong_scope_and_live_unknown(self):
        r=self.tool('recipe-index-opt-in')['example_route']
        for k,v in [('scope','live_game'),('provider','DataDragon'),('version','16.24.1'),('locale','ko_KR'),('kind','champion')]:
            z=discover(self.doc,route=r|{k:v},verify_sources=True)
            self.assertEqual(z['route_status'],'unsupported_exact_route');self.assertEqual(z['tools'],[])
        with self.assertRaises(ValueError):discover(self.doc,route=r|{'extra':True})
    def copy(self,r,path):
        p=r/path;p.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(ROOT/path,p)
    def test_missing_and_changed_source_dependency_masks_command(self):
        t=self.tool('recipe-index-opt-in')
        with tempfile.TemporaryDirectory() as td:
            root=Path(td)
            for pin in self.doc['base_source_pins']:self.copy(root,pin['path'])
            for pin in t['manifest_pins']:
                self.copy(root,pin['path']);parent=str(PurePosixPath(pin['path']).parent)
                m=parse((ROOT/pin['path']).read_bytes())
                for r in m['files']:self.copy(root,parent+'/'+r['path'])
            d=load(root)
            r=t['example_route']
            self.assertEqual(discover(d,root,route=r,verify_sources=True)['tools'][0]['source_check']['status'],'source_pins_match')
            dep=root/'tft-intelligence/recipe-graph-audit/audit.py'
            dep.write_bytes(dep.read_bytes()+b'\n')
            z=discover(d,root,route=r,verify_sources=True)['tools'][0]
            self.assertIsNone(z['descriptive_command']);self.assertEqual(z['source_check']['status'],'source_missing_or_changed')
            dep.unlink();self.assertIsNone(discover(d,root,route=r,verify_sources=True)['tools'][0]['descriptive_command'])
    def test_changed_base_and_registry_refuse(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td)
            for pin in self.doc['base_source_pins']:self.copy(root,pin['path'])
            base=root/'tft-intelligence/AGENT_GUIDE.md';base.write_bytes(base.read_bytes()+b'\n')
            with self.assertRaises(ValueError):load(root)
            changed=root/'extension.json';changed.write_bytes((HERE/'extension.json').read_bytes()+b'\n')
            with self.assertRaises(ValueError):load(ROOT,changed)
    def test_no_private_path_reads(self):
        self.assertFalse(allowed_path('tft-intelligence/reference/riot_static/entities.jsonl'))
        self.assertFalse(allowed_path('tft-intelligence/catalog.sqlite'))
        self.assertFalse(allowed_path('tft-intelligence/recipe-index-opt-in/../private.json'))
        with self.assertRaises(ValueError):read_file(ROOT,'tft-intelligence/catalog.sqlite')
if __name__=='__main__':unittest.main()
