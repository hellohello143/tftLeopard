import sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent.parent))
import numpy as np
from scipy.ndimage import label,find_objects
from PIL import Image
from same_coin import one_lineage,eligible
def fields(v):
    out=[]
    for t in [100,150]:
        ids,n=label(v>=t,structure=np.ones((3,3),np.uint8));out.append((t,ids,find_objects(ids)))
    return out
class Tests(unittest.TestCase):
 def test_nested_same_component(self):
    p=np.zeros((10,12));p[2:7,3:9]=110;p[3:6,4:8]=200
    self.assertTrue(one_lineage(fields(p),[[3,2,9,7],[4,3,8,6]],(0,0)))
 def test_source_chroma_binding(self):
    p=np.zeros((10,12));p[2:7,3:9]=110;p[3:6,4:8]=200;rgb=np.stack([p+7,p+3,p],axis=-1).astype(np.int16)
    b=[[3,2,9,7],[4,3,8,6]];self.assertTrue(one_lineage(fields(p),b,(0,0),[[7.,3.],[7.,3.]],rgb))
    self.assertFalse(one_lineage(fields(p),b,(0,0),[[7.,3.],[8.,3.]],rgb))
 def test_distinct_coin(self):
    p=np.zeros((10,12));p[2:6,1:4]=120;p[3:6,7:10]=200
    self.assertFalse(one_lineage(fields(p),[[1,2,4,6],[7,3,10,6]],(0,0)))
 def test_bridge_rejected(self):
    p=np.zeros((10,12));p[2:7,2:10]=110;p[3:6,3:5]=200;p[3:6,7:9]=200
    self.assertFalse(one_lineage(fields(p),[[2,2,10,7],[3,3,5,6]],(0,0)))
 def test_all_witnesses_no_convenient_later_threshold(self):
    # Independent reviewer fixture: at the lowest threshold the filled
    # component contains two high children. A later ring-shaped component
    # has the same bbox but only the first high child. Selecting only that
    # later witness would incorrectly hide the earliest ambiguity.
    p=np.zeros((12,14));p[1:9,1:10]=110
    p[1,1:10]=130;p[8,1:10]=130;p[1:9,1]=130;p[1:9,9]=130
    p[2:4,2:4]=200;p[5:7,6:8]=200
    maps=[]
    for t in (100,125,180):
        ids,_=label(p>=t,structure=np.ones((3,3),np.uint8));maps.append((t,ids,find_objects(ids)))
    boxes=[[1,1,10,9],[2,2,4,4]]
    self.assertFalse(one_lineage(maps,boxes,(0,0)));self.assertTrue(one_lineage(maps[1:],boxes,(0,0)))
 def test_equal_mask_not_strict(self):
    p=np.zeros((10,12));p[2:7,3:9]=200
    self.assertFalse(one_lineage(fields(p),[[3,2,9,7],[3,2,9,7]],(0,0)))
 def test_wrong_bbox(self):
    p=np.zeros((10,12));p[2:7,3:9]=110;p[3:6,4:8]=200
    self.assertFalse(one_lineage(fields(p),[[3,2,9,7],[4,3,9,6]],(0,0)))
 def test_crop_mismatch_and_more_candidates(self):
    im=Image.new('RGB',(640,360));a=dict(roi=[1,2,3,4],guard_roi=[1,2,4,5],coin_roi=[0,0,1,1]);b=dict(a,roi=[1,2,4,4])
    self.assertFalse(eligible(im,(100,310),[a,b]));self.assertFalse(eligible(im,(100,310),[a,a,a]))
if __name__=='__main__':unittest.main()
