"""Generated contract fixtures only. No model loading, media fetching or actual diagnostic."""
import json,tempfile,unittest
from pathlib import Path
from PIL import Image
from diagnostic import SCOPE,FIELDS,admit,prepare,freeze,validate_frozen,score_status,sha_file,read,write
def manifest(frames):
    return {'scope':SCOPE,'kind':'timestamped_screenshots','rights':{'authorized_local_visual_source':True,'private_diagnostic':True,'training':False,'qualifying_evaluation':False,'redistribution':False},'game':{'platform':'global_pc','set':19,'capture_date':'2026-12-28','patch':None,'patch_status':'unknown'},'route':'as_delivered','declared_source_family':'fictional-contract-fixture','frames':frames}
def fake(base):
    frames=[]
    # Plain solid raster is not gameplay, used only to exercise exact receipt contracts.
    for n in range(2):
        p=base/f'{n}.png';Image.new('RGB',(40,30),(32,64,80)).save(p)
        frames.append({'file':p.name,'sha256':sha_file(p),'player_viewport_xyxy':[0,0,40,30],'requested_playback_ms':1000+n*1000,'observed_playback_ms':1000+n*1000,'observed_uncertainty_ms':500,'display_confirmed_settled':True})
    return frames
class Contract(unittest.TestCase):
    def test_epistemic_and_typed_outcomes(self):
        self.assertEqual(score_status(FIELDS[2],{'status':'readable','value':1},None),'abstain_readable')
        self.assertEqual(score_status(FIELDS[2],{'status':'readable','value':1},True),'wrong')
        self.assertEqual(score_status(FIELDS[2],{'status':'hidden','value':None},4),'hidden_candidate')
        self.assertEqual(score_status(FIELDS[2],{'status':'occluded','value':None},None),'occluded_withheld')
    def test_scope_refusals(self):
        for field,value in [('capture_date','2020-10-01'),('platform','mobile'),('set',18)]:
            m=manifest([]);m['game'][field]=value
            with self.assertRaises(ValueError):admit(m)
        m=manifest([]);m['rights']['training']=True
        with self.assertRaises(ValueError):admit(m)
    def test_timestamps_and_rgb(self):
        with tempfile.TemporaryDirectory() as td:
            b=Path(td);m=manifest(fake(b));p=b/'manifest.json';write(p,m);out=b/'samples'
            s=prepare(p,b,out);r=read(out/'samples.json')
            self.assertEqual(s['sample_count'],2)
            self.assertEqual(r['frames'][0]['analysis_rgb_sha256'],r['frames'][1]['analysis_rgb_sha256'])
            self.assertNotEqual(r['frames'][0]['occurrence_id'],r['frames'][1]['occurrence_id'])
            self.assertEqual(r['frames'][0]['clock']['kind'],'displayed_playback_clock_not_pts')
            self.assertNotIn('pts',r['frames'][0]['clock'])
    def test_clock_ad_and_source_fail_closed(self):
        for edit in ('duplicate_clock','buffer','bad_sha','bad_viewport'):
            with tempfile.TemporaryDirectory() as td:
                b=Path(td);m=manifest(fake(b));r=m['frames'][1]
                if edit=='duplicate_clock':r['observed_playback_ms']=1000
                elif edit=='buffer':r['display_confirmed_settled']=False
                elif edit=='bad_sha':r['sha256']='0'*64
                else:r['player_viewport_xyxy']=[0,0,100,100]
                p=b/'manifest.json';write(p,m)
                with self.assertRaises(ValueError):prepare(p,b,b/'out')
    def test_freeze_and_no_posthoc_relabel(self):
        with tempfile.TemporaryDirectory() as td:
            b=Path(td);m=manifest(fake(b));p=b/'manifest.json';write(p,m);out=b/'samples';s=prepare(p,b,out)
            review=read(out/'review-template.json');review['reviewer']='fictional-reviewer'
            for r in review['frames']:
                for f in FIELDS:r['fields'][f]={'status':'hidden','value':None,'roi_xyxy':None,'reason':'generated fixture'}
                r['fields'][FIELDS[2]]={'status':'readable','value':5,'roi_xyxy':[1,1,8,8],'reason':'generated fixture hypothetical'}
            rp=b/'review.json';write(rp,review);fp=b/'frozen.json'
            f=freeze(out,s['sample_sha256'],rp,fp)
            validate_frozen(out,s['sample_sha256'],fp,f['truth_sha256'])
            z=read(fp);z['frames'][0]['fields'][FIELDS[2]]['value']=9
            fp.write_text(json.dumps(z))
            with self.assertRaises(ValueError):validate_frozen(out,s['sample_sha256'],fp,f['truth_sha256'])
    def test_unreviewed_blocked(self):
        with tempfile.TemporaryDirectory() as td:
            b=Path(td);p=b/'manifest.json';write(p,manifest(fake(b)));out=b/'samples';s=prepare(p,b,out)
            review=read(out/'review-template.json');review['reviewer']='fictional';rp=b/'review.json';write(rp,review)
            with self.assertRaises(ValueError):freeze(out,s['sample_sha256'],rp,b/'frozen.json')
if __name__=='__main__':unittest.main()
