import io,json,unittest,tempfile,zipfile
from pathlib import Path
from PIL import Image
from validate_coco_export import inspect_archive
def still():
    b=io.BytesIO();Image.new('RGB',(100,80),'gray').save(b,format='PNG');return b.getvalue()
def doc(x=10,width=100):
    return dict(images=[dict(id=1,file_name='sample.png',width=width,height=80)],categories=[dict(id=3,name='fictional marker')],annotations=[dict(id=10,image_id=1,category_id=3,bbox=[x,10,20,30],iscrowd=0)])
def make_zip(p,variants):
    with zipfile.ZipFile(p,'w') as z:
        for split,d in variants:
            z.writestr(split+'/_annotations.coco.json',json.dumps(d));z.writestr(split+'/sample.png',still())
class TestImport(unittest.TestCase):
    def test_cross_split_exact_duplicate_and_bboxes(self):
        with tempfile.TemporaryDirectory() as td:
            p=Path(td)/'input.zip';make_zip(p,[('train',doc()),('valid',doc())]);o=inspect_archive(p,'fixture','1','fixture')
            self.assertEqual(o['metadata']['verified_images'],2);self.assertEqual(o['metadata']['cross_split_exact_duplicate_groups'],1);self.assertEqual(o['metadata']['valid_boxes'],2)
            self.assertEqual(o['boxes'][0]['bbox_xyxy'],[10,10,30,40]);self.assertFalse(o['metadata']['auto_training_allowed']);self.assertFalse(o['boxes'][0]['production_eligible'])
    def test_out_of_bounds_rejected(self):
        with tempfile.TemporaryDirectory() as td:
            p=Path(td)/'input.zip';make_zip(p,[('train',doc(99))]);o=inspect_archive(p,'fixture','1','fixture')
            self.assertEqual(o['metadata']['valid_boxes'],0);self.assertEqual(o['errors'][0]['error'],'out_of_bounds_or_degenerate_bbox')
    def test_mismatched_dimensions(self):
        with tempfile.TemporaryDirectory() as td:
            p=Path(td)/'input.zip';make_zip(p,[('train',doc(width=99))]);o=inspect_archive(p,'fixture','1','fixture')
            self.assertEqual(o['metadata']['verified_images'],0)
    def test_unsafe_zip_member(self):
        with tempfile.TemporaryDirectory() as td:
            p=Path(td)/'input.zip'
            with zipfile.ZipFile(p,'w') as z:z.writestr('../unsafe.txt','bad')
            with self.assertRaises(ValueError):inspect_archive(p,'fixture','1','fixture')
if __name__=='__main__':unittest.main()
