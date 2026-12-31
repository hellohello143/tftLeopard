import hashlib
import unittest
from PIL import Image
import audit

class AuditContracts(unittest.TestCase):
    def test_exact_coverage(self):
        self.assertEqual(audit.coverage([0,0,3,4],[0,0,3,4]),1.)
        self.assertEqual(audit.coverage([1,0,3,4],[0,0,3,4]),2/3)
        self.assertEqual(audit.coverage(None,[0,0,3,4]),0.)
    def test_strict_type(self):
        self.assertFalse(audit.same(True,1))
        self.assertFalse(audit.same(None,None))
        self.assertEqual(audit.verdict(None,0),'abstain')
        self.assertEqual(audit.verdict(0,0),'exact')
    def test_crop_integrity(self):
        im=Image.new('RGB',(6,5),(10,20,30))
        r={'tight_roi_xyxy':[1,1,3,3],'tight_roi_rgb_raw_sha256':hashlib.sha256(im.crop((1,1,3,3)).tobytes()).hexdigest()}
        audit.verify_crop(im,r,'tight')
        r['tight_roi_xyxy']=[0,0,8,8]
        with self.assertRaises(ValueError):audit.verify_crop(im,r,'tight')
    def test_null(self):
        im=Image.new('RGB',(1,1))
        audit.verify_crop(im,{'outer_roi_xyxy':None,'outer_roi_rgb_raw_sha256':None},'outer')
        with self.assertRaises(ValueError):audit.verify_crop(im,{'outer_roi_xyxy':None,'outer_roi_rgb_raw_sha256':'fake'},'outer')
if __name__=='__main__':unittest.main()
