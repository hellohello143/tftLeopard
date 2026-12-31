from pathlib import Path
import tempfile
import unittest
from replay import score_one, safe_source, FIELDS
class DiagnosticContract(unittest.TestCase):
    def pred(self,s,l,g):
        return {'fields':{f:{'value':v} for f,v in zip(FIELDS.values(),(s,l,g))}}
    def test_abstention_and_hidden(self):
        truth={'stage':{'status':'visible','value':'2-5'},'level':{'status':'hidden','value':None},'gold':{'status':'visible','value':5}}
        c,_=score_one(self.pred(None,None,5),truth)
        self.assertEqual(c,{'abstain':1,'hidden_withheld':1,'correct':1})
    def test_type_and_false_hidden(self):
        truth={'stage':{'status':'visible','value':'2-5'},'level':{'status':'hidden','value':None},'gold':{'status':'visible','value':1}}
        c,_=score_one(self.pred('2-4',7,True),truth)
        self.assertEqual(c,{'wrong':2,'hidden_false_candidate':1})
    def test_unsupported_never_correct(self):
        truth={k:{'status':'visible','value':v} for k,v in zip(FIELDS,('2-5',5,0))}
        c,_=score_one(self.pred(None,None,None),truth)
        self.assertEqual(c,{'abstain':3})
    def test_unknown_status_refused(self):
        truth={k:{'status':'unreviewed','value':None} for k in FIELDS}
        with self.assertRaises(ValueError):score_one(self.pred(None,None,None),truth)
    def test_safe_source_containment(self):
        with tempfile.TemporaryDirectory() as tmp:
            base=Path(tmp);p=base/'ok';p.write_text('generated')
            (base/'link').symlink_to(p)
            self.assertEqual(safe_source(base,'ok'),p)
            for x in ('../out','/tmp/out','link','missing'):
                with self.assertRaises(ValueError):safe_source(base,x)
if __name__=='__main__':unittest.main()
