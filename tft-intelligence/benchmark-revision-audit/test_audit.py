import json,tempfile,unittest
from pathlib import Path
from audit import *
S='generated_contract_fixture'
def put(root,name,d):
    p=root/name
    b=(json.dumps(d,indent=2)+'\n').encode()
    with p.open('xb') as f:f.write(b)
    return dict(path=name,sha256=sha(b))
def opp(k,typ='integer',group='generated-a',split='generated_fixture'):
    s=sha(('fictional-raster-'+k).encode());o=dict(source_sha256=s,occurrence_id='sample-'+k,field='value',value_type=typ,group_id=group,split=split)
    return o|{'opportunity_id':opportunity_id(s,o['occurrence_id'],o['field'],typ)}
def member(root,name,oo):return put(root,name,dict(schema='scalar_benchmark_membership_v1',scope=S,opportunities=oo))
def lab(root,name,p,rows):
    return put(root,name,dict(schema='scalar_benchmark_labels_v1',scope=S,membership_sha256=p['sha256'],
          rows=[dict(opportunity_id=o['opportunity_id'],status=s,value=v,evidence_sha256=sha((o['opportunity_id']+s+str(v)).encode()) if s=='readable' else None) for o,s,v in rows]))
def pred(root,name,p,run,rows):
    return put(root,name,dict(schema='scalar_benchmark_predictions_v1',scope=S,prediction_universe_sha256=p['sha256'],prediction_run_id=run,
          rows=[dict(opportunity_id=o['opportunity_id'],status=s,value=v) for o,s,v in rows]))
def rev(root,name,ident,parent,kind,m,l,u,p):
    return put(root,name,dict(schema='scalar_benchmark_revision_v1',scope=S,revision_id=ident,parent_revision_sha256=parent,change_kind=kind,
           change_reason='generated contract example only',evaluator_sha256=sha((HERE/'evaluator.py').read_bytes()),membership=m,labels=l,prediction_universe=u,predictions=p))
def fixture(root):
    a,b,c,d,e,f,g=(opp(x) for x in 'abcdefg')
    oldm=member(root,'m-old.json',[a,b,c,d,f,g]);newm=member(root,'m-new.json',[a,b,c,e,f,g])
    oldl=lab(root,'l-old.json',oldm,[(a,'readable',1),(b,'unreadable',None),(c,'readable',3),(d,'readable',4),(f,'readable',0),(g,'readable',7)])
    newl=lab(root,'l-new.json',newm,[(a,'readable',2),(b,'readable',2),(c,'occluded',None),(e,'readable',9),(f,'readable',0),(g,'readable',7)])
    u=member(root,'u-old.json',[a,b,c,d,f,g])
    p=pred(root,'p-old.json',u,'run-one',[(a,'candidate',1),(b,'candidate',2),(c,'abstain',None),(d,'candidate',8),(g,'unavailable',None)])
    old=rev(root,'old.json','revision-one',None,'baseline',oldm,oldl,u,p)
    new=rev(root,'new.json','revision-two',old['sha256'],'label_or_membership_revision',newm,newl,u,p)
    nu=member(root,'u-new.json',[a,b,c,e,f,g]);np=pred(root,'p-new.json',nu,'run-two',[(a,'candidate',2),(b,'candidate',2),(c,'candidate',3),(e,'candidate',9),(f,'candidate',0),(g,'candidate',7)])
    updated=rev(root,'updated.json','revision-three',new['sha256'],'prediction_run_revision',newm,newl,nu,np)
    return old,new,updated
class Tests(unittest.TestCase):
    def setUp(self): self.tmp=tempfile.TemporaryDirectory();self.root=Path(self.tmp.name);self.old,self.new,self.updated=fixture(self.root)
    def tearDown(self):self.tmp.cleanup()
    def test_label_revision_immutable_raw_predictions_and_denominators(self):
        z=audit(self.root,self.old,self.new)
        self.assertTrue(z['immutable_raw_predictions_reused']);self.assertEqual(z['membership'],dict(old=6,new=6,common=5,added=1,removed=1,added_readable=1,removed_readable=1,both_readable_common=3))
        a=z['full_own_revision']['old'];b=z['full_own_revision']['new']
        self.assertEqual(a['readable_total'],5);self.assertEqual(a['correct'],1);self.assertEqual(a['readable_missing_prediction'],1);self.assertEqual(a['readable_unavailable'],1);self.assertEqual(a['readable_abstain'],1)
        self.assertEqual(a['outcomes']['unreadable__candidate'],1)
        self.assertEqual(b['readable_out_of_run_scope'],1);self.assertIsNone(b['exact_accuracy_full_readable']);self.assertEqual(b['readable_in_run_scope'],4)
        c=z['paired_scoring_matrix']['common_membership'];self.assertEqual(c['old_labels__old_predictions'],c['old_labels__new_predictions'])
        self.assertEqual(z['label_changes']['both_readable_typed_literal_changes'],1)
        self.assertFalse(z['qualification'])
    def test_prediction_revision_matrix_same_labels(self):
        z=audit(self.root,self.new,self.updated)
        self.assertFalse(z['immutable_raw_predictions_reused']);self.assertTrue(z['same_artifact_digests']['labels'])
        a=z['paired_scoring_matrix']['both_readable_common'];self.assertEqual(a['old_labels__new_predictions']['exact_accuracy_full_readable'],1.0)
        self.assertIsNone(a['old_labels__old_predictions']['exact_accuracy_full_readable'])
        self.assertEqual(a['old_labels__new_predictions'],a['new_labels__new_predictions'])
    def test_reject_prediction_mutation_in_label_revision(self):
        d=read(self.root,self.updated);new=read(self.root,self.new)
        new['predictions']=d['predictions'];new['prediction_universe']=d['prediction_universe'];bad=put(self.root,'bad.json',new)
        with self.assertRaises(ValueError):audit(self.root,self.old,bad)
    def test_reject_prediction_run_id_reuse(self):
        d=read(self.root,self.updated);p=read(self.root,d['predictions']);p['prediction_run_id']='run-one';d['predictions']=put(self.root,'bad-p.json',p)
        bad=put(self.root,'bad-rev.json',d)
        with self.assertRaises(ValueError):audit(self.root,self.new,bad)
    def test_changed_membership_label_pin_evaluator_and_ancestry(self):
        for k,v in [('evaluator_sha256','0'*64),('parent_revision_sha256','0'*64)]:
            d=read(self.root,self.new);d[k]=v;bad=put(self.root,k+'.json',d)
            with self.assertRaises(ValueError):audit(self.root,self.old,bad)
        d=read(self.root,self.old);p=self.root/d['labels']['path'];p.write_bytes(p.read_bytes()+b' ')
        with self.assertRaises(ValueError):audit(self.root,self.old,self.new)
    def test_unknown_is_not_empty_type_strict_and_missing_scope(self):
        self.assertEqual(ev.classify({'status':'unreadable','value':None},{'status':'candidate','value':0},True,'integer'),'unreadable__candidate')
        self.assertEqual(ev.classify({'status':'readable','value':0},None,True,'integer'),'readable_missing_prediction')
        self.assertEqual(ev.classify({'status':'readable','value':0},None,False,'integer'),'readable_out_of_run_scope')
        with self.assertRaises(ValueError):ev.classify({'status':'readable','value':0},{'status':'candidate','value':False},True,'integer')
        with self.assertRaises(ValueError):ev.classify({'status':'unknown','value':0},None,True,'integer')
    def test_group_split_and_stable_id_refusal(self):
        o=opp('a');bad=o|{'opportunity_id':'0'*64}
        with self.assertRaises(ValueError):universe(dict(schema='scalar_benchmark_membership_v1',scope=S,opportunities=[bad]),S)
        with self.assertRaises(ValueError):universe(dict(schema='scalar_benchmark_membership_v1',scope=S,opportunities=[o,o]),S)
        with self.assertRaises(ValueError):check_group_consistency([{'a':o},{'b':o|{'split':'heldout_diagnostic'}}])
    def test_exclusive_report_and_path_denial(self):
        p=self.root/'result.json';z=audit(self.root,self.old,self.new);write_exclusive(p,z)
        with self.assertRaises(FileExistsError):write_exclusive(p,z)
        with self.assertRaises(ValueError):safe(self.root,'../outside.json')
        with self.assertRaises(ValueError):parse('{"a":1,"a":2}')
if __name__=='__main__':unittest.main()
