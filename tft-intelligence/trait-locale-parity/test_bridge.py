import copy, unittest
from bridge import *
def row(i,n):return {'id':i,'name':n,'image':{'full':i+'.png','group':'trait'}}
def fixture():return {'en_US':{'A':row('A','one'),'B':row('B','two')},'ko_KR':{'A':row('A','하나'),'B':row('B','둘')}}
def q(t,value,key_type='provider_id',**kw): return resolve(t,kw.get('version',VERSION),kw.get('locale','en_US'),kw.get('kind','trait'),key_type,value)
class Test(unittest.TestCase):
    def test_real_aggregate(self):
        a,keys=audit(load());self.assertEqual(len(keys),50);self.assertEqual(a['cross_locale_field_status']['name'],{'equal':5,'different':45})
    def test_exact_key_and_translation(self):
        t=fixture();self.assertEqual(q(t,'one','exact_local_name')['target_name'],'하나')
        self.assertEqual(q(t,'One','exact_local_name')['status'],'unknown')
        self.assertEqual(q(t,'A')['provider_id'],'A')
        self.assertEqual(q(t,'하나','exact_local_name',locale='ko_KR')['target_name'],'one')
    def test_missing_versions_kinds_locales(self):
        for kw in ({'version':'16.24.2'},{'locale':'fr_FR'},{'kind':'champion'}):
            self.assertEqual(q(fixture(),'A',**kw)['reason'],'exact_snapshot_unavailable')
    def test_key_and_attribute_disagreement(self):
        t=fixture(); del t['ko_KR']['B']; self.assertEqual(audit(t)[0]['missing_keys']['ko_KR'],1)
        self.assertEqual(q(t,'B')['reason'],'cross_locale_pair_unverified')
        t['ko_KR']['A']['image']['full']='different.png';self.assertEqual(q(t,'A')['reason'],'cross_locale_pair_unverified')
    def test_invalid_null_missing(self):
        t=fixture();t['en_US']['A']['name']=None;del t['ko_KR']['A']['name'];t['en_US']['B']['image']={}
        a,_=audit(t); self.assertEqual(a['by_locale_field_status']['en_US']['name']['null'],1)
        self.assertEqual(a['by_locale_field_status']['ko_KR']['name']['missing'],1)
        self.assertEqual(a['by_locale_field_status']['en_US']['image']['invalid_value'],1)
        self.assertEqual(q(t,'two','exact_local_name')['reason'],'incomplete_namespace')
        t['en_US']['B']['image']=123
        self.assertEqual(audit(t)[0]['by_locale_field_status']['en_US']['image']['invalid_type'],1)
    def test_ambiguity(self):
        t=fixture();t['en_US']['B']['name']='one';self.assertEqual(q(t,'one','exact_local_name')['reason'],'ambiguous_exact_match')
        t=fixture();t['ko_KR']['B']['name']='하나';self.assertIsNone(q(t,'A')['target_name'])
        t['en_US']['B']['id']='A';self.assertEqual(q(t,'A')['reason'],'ambiguous_exact_match')
    def test_duplicate_json_and_wrong_endpoint(self):
        with self.assertRaises(ValueError):parse(b'{"type":"tft-trait","type":"tft-trait","version":"16.24.1","data":{}}')
        with self.assertRaises(ValueError):parse(b'{"type":"champion","version":"16.24.1","data":{}}')
if __name__=='__main__':unittest.main()
