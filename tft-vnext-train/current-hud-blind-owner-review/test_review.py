import json,re,subprocess,tempfile,unittest
from pathlib import Path
from PIL import Image
from review import *
def fixture(root):
    h=helper();src=root/'input';src.mkdir();frames=[]
    for n in range(2):
        p=src/f'{n}.png';Image.new('RGB',(40,30),(22+n,42,64)).save(p)
        frames.append(dict(file=p.name,sha256=sha(p.read_bytes()),player_viewport_xyxy=[0,0,40,30],requested_playback_ms=1000+n*1000,observed_playback_ms=1000+n*1000,observed_uncertainty_ms=0,display_confirmed_settled=True))
    m=dict(scope=h.SCOPE,kind='timestamped_screenshots',rights=dict(authorized_local_visual_source=True,private_diagnostic=True,training=False,qualifying_evaluation=False,redistribution=False),
           game=dict(platform='global_pc',set=19,capture_date='2026-12-28',patch=None,patch_status='unknown'),route='as_delivered',declared_source_family='generated-fixture-no-gameplay',frames=frames)
    p=root/'manifest.json';p.write_bytes(serialize(m));directory=root/'samples';tag=h.prepare(p,src,directory)['sample_sha256']
    return directory,tag
def draft(directory,tag,reviewer,path,raw='00'):
    h=helper();d,_=h.load_samples(directory,tag)
    frames=[]
    for r in d['frames']:
        fields={f:dict(status='hidden',raw_literal=None,value=None,roi_xyxy=None,reason='generated fixture hidden') for f in h.FIELDS}
        fields['economy.gold']=dict(status='readable',raw_literal=raw,value=int(raw),roi_xyxy=[2,3,8,9],reason='fictional generated test literal')
        frames.append(dict(occurrence_id=r['occurrence_id'],fields=fields))
    path.write_bytes(serialize(dict(schema='current_visual_manual_review_v1',sample_sha256=tag,reviewer=reviewer,frames=frames)))
class Tests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.base=Path(self.tmp.name);self.d,self.tag=fixture(self.base);self.r=self.base/'owner'
    def tearDown(self):self.tmp.cleanup()
    def start(self,name='one'):
        return make(self.d,self.tag,name,self.r)['session_sha256']
    def review(self,name,raw='00'):
        s=self.start(name);p=self.base/(name+'.json');draft(self.d,self.tag,name,p,raw)
        return freeze(self.d,self.tag,name,self.r,s,p)
    def test_blank_private_page_and_distinct_replicas(self):
        self.start('one');self.start('two')
        for alias in ('one','two'):
            p=self.r/('reviewer-'+alias+'.html');page=p.read_text()
            z=json.loads(re.search(r'<script id="payload" type="application/json">(.*?)</script>',page,re.S)[1])
            self.assertEqual(z['reviewer'],alias);self.assertNotIn('labels',z);self.assertEqual(z['frames'][0]['full_raster_size'],[40,30])
            self.assertEqual(z['frames'][0]['analysis_size'],[40,30]);self.assertIn("connect-src 'none'",page)
            self.assertEqual(p.stat().st_mode&0o777,0o600)
        with self.assertRaises(ValueError):self.start('one')
    def test_zero_preserves_raw_literal_existing_frozen_contract(self):
        res=self.review('one');p=self.r/'reviewer-one-frozen.json';g=json.loads(p.read_text())
        z=g['frames'][0]['fields']['economy.gold'];self.assertEqual(z['raw_literal'],'00');self.assertEqual(z['value'],0)
        with Image.open(self.d/'f000.png') as im:self.assertEqual(z['roi_rgb_sha256'],sha(im.crop((2,3,8,9)).tobytes()))
        helper().validate_frozen(self.d,self.tag,p,res['truth_sha256'])
        self.assertFalse(res['qualifying_review'])
    def test_nonreadable_null_never_means_zero(self):
        s=self.start();p=self.base/'draft.json';draft(self.d,self.tag,'one',p)
        g=json.loads(p.read_text());g['frames'][0]['fields']['lobby.level']['value']=0;p.write_bytes(serialize(g))
        with self.assertRaises(ValueError):freeze(self.d,self.tag,'one',self.r,s,p)
    def test_wrong_raw_and_roi_and_reviewer_rejected(self):
        s=self.start();p=self.base/'draft.json';draft(self.d,self.tag,'one',p)
        z=json.loads(p.read_text());v=z['frames'][0]['fields']['economy.gold'];v['raw_literal']=''
        p.write_bytes(serialize(z))
        with self.assertRaises(ValueError):freeze(self.d,self.tag,'one',self.r,s,p)
        v['raw_literal']='01';p.write_bytes(serialize(z))
        with self.assertRaises(ValueError):freeze(self.d,self.tag,'one',self.r,s,p)
        v['raw_literal']='00';v['roi_xyxy']=[-1,2,3,4];p.write_bytes(serialize(z))
        with self.assertRaises(ValueError):freeze(self.d,self.tag,'one',self.r,s,p)
        draft(self.d,self.tag,'bad',p)
        with self.assertRaises(ValueError):freeze(self.d,self.tag,'one',self.r,s,p)
    def test_tampered_session_or_sample_rejected(self):
        s=self.start();p=self.base/'draft.json';draft(self.d,self.tag,'one',p)
        with self.assertRaises(ValueError):freeze(self.d,self.tag,'one',self.r,'0'*64,p)
        f=self.d/'f000.png';f.write_bytes(f.read_bytes()+b' ')
        with self.assertRaises(ValueError):freeze(self.d,self.tag,'one',self.r,s,p)
    def test_blind_comparison_disagreement_and_append_only(self):
        a=self.review('one','00');b=self.review('two','0')
        left=self.r/'reviewer-one-frozen.json';right=self.r/'reviewer-two-frozen.json'
        args=(self.d,self.tag,left,a['truth_sha256'],right,b['truth_sha256'])
        z=compare(*args,'three',self.r)
        self.assertEqual(z['fields_compared'],6);self.assertEqual(z['exact_agreements'],4)
        self.assertFalse(z['qualification'])
        with self.assertRaises(ValueError):compare(*args,'one',self.r)
        with self.assertRaises(FileExistsError):compare(*args,'three',self.r)
    def test_js_contract_and_syntax(self):
        p=HERE/'contract.js'
        script="const c=require("+json.dumps(str(p))+''');const assert=require('node:assert/strict');
assert.equal(c.typed('economy.gold','00'),0);assert.throws(()=>c.typed('economy.gold',''));
assert.throws(()=>c.typed('economy.gold',' 0'));assert.equal(c.typed('phase.round_raw','4-2'),'4-2');
assert.deepEqual(c.drag([9.5,8.4],[1.2,2.2],10,9),[1,2,10,9]);
assert.equal(c.box([0,0,10.5,9],10,9),false);
assert.equal(c.nonReadable('occluded','partial').value,null);assert.throws(()=>c.nonReadable('empty','guess'));
'''
        q=subprocess.run(['node','-e',script],capture_output=True,text=True);self.assertEqual(q.returncode,0,q.stderr)
        html=(HERE/'template.html').read_text().replace('@@CONTRACT@@',p.read_text())
        s=re.search(r'<script>(.*?)</script>',html,re.S)[1]
        q=subprocess.run(['node','--check','-'],input=s,capture_output=True,text=True);self.assertEqual(q.returncode,0,q.stderr)
if __name__=='__main__':unittest.main()
