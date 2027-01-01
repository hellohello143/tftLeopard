"""Generated controls; no external pixels."""
import unittest
import numpy as np
from PIL import Image,ImageDraw
from lattice import discover_lattice

CFG=(.15,.08,.045)
class Lattice(unittest.TestCase):
    def test_flat(self):
        a=np.full((28,96,3),34,dtype=np.uint8)
        self.assertEqual(discover_lattice(a,[0,0,96,28],18,cfg=CFG),[])
    def test_transpose_and_candidate_scope(self):
        im=Image.new("RGB",(96,28),(20,25,30));d=ImageDraw.Draw(im)
        for x in (5,27,49,71):
            d.rectangle((x,5,x+17,22),fill=(41,63,82),outline=(200,180,151),width=2)
            d.ellipse((x+4,9,x+13,18),fill=(110,140,170))
        a=np.asarray(im);r=discover_lattice(a,[0,0,96,28],18,cfg=CFG)
        v=discover_lattice(a.transpose(1,0,2),[0,0,28,96],18,cfg=CFG)
        self.assertEqual(len(r),4)
        self.assertEqual([q["hint_xyxy"] for q in v],[[b["hint_xyxy"][1],b["hint_xyxy"][0],b["hint_xyxy"][3],b["hint_xyxy"][2]] for b in r])
        for q in r+v:
            self.assertFalse(q["geometry_verified"])
            self.assertEqual(q["slot_kind"],"unknown")
            self.assertEqual(q["owner_candidate_ids"],[])
            self.assertFalse(q["owner_relation_evidenced"])
    def test_tiny_roi_abstains(self):
        self.assertEqual(discover_lattice(np.zeros((5,20,3),dtype=np.uint8),[0,0,20,5],10,cfg=CFG),[])

if __name__=="__main__":unittest.main()

