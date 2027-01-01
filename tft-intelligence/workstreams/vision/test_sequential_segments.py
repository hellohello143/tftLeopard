import unittest
from pathlib import Path
from fractions import Fraction
from unittest.mock import patch
from PIL import Image
import vision

class SequentialSegmentTests(unittest.TestCase):
    def setUp(self):
        self.segments=[dict(start_us=a,end_us=b,view='synthetic',segment_id=str(i),
                            viewport=[0.,0.,1.,1.],fields=[])
                       for i,(a,b) in enumerate([(5,9),(10,20),(20,25),(30,40),(100,110)])]
    def test_cursor_boundaries_gaps_and_skips(self):
        for times in ([0,5,5,8,9,10,20,25,30,39,40,100,109,110,999],
                      [15,21,91,105,999], [0,100,999]):
            lookup=vision._sequential_segments(self.segments)
            for us in times:
                expected=next((s for s in self.segments if s['start_us']<=us<s['end_us']),None)
                self.assertIs(lookup(us),expected)
        self.assertIsNone(vision._sequential_segments([])(200))
    def decode(self,times,enable):
        frame=Image.new('RGB',(64,64),(23,31,42))
        wrong=Image.new('RGB',(32,32))
        frames=[(10+t,Fraction(1,1000000),wrong if i==3 else frame)
                for i,t in enumerate(times)]
        profile=dict(segments=self.segments,frame_size=[64,64],source_class='synthetic_fixture',
                     _cal_sha='f'*64)
        with patch.object(vision,'sha',return_value='b'*64),patch.object(vision,'read_profile',return_value=profile),patch.object(vision,'samples',return_value=iter(frames)):
            return list(map(vision.jsonout,vision.decode(Path('synthetic.mkv'),Path('synthetic.json'),1.,sequential_segments=enable)))
    def test_decode_exact_with_gaps_and_resolution_mismatch(self):
        times=[0,6,9,11,20,25,39,100,109,111]
        rows=self.decode(times,False)
        self.assertEqual(rows,self.decode(times,True))
        self.assertIn('"calibration_status":"resolution_mismatch"',rows[3])
        self.assertIn('"calibration_status":"no_matching_reviewed_interval"',rows[0])
    def test_nonmonotonic_decode_rejected_by_both(self):
        for times in ([0,10,9],[0,10,10]):
            for enable in (False,True):
                with self.assertRaisesRegex(ValueError,'Non-increasing presentation'):
                    self.decode(times,enable)

if __name__=='__main__':
    unittest.main()
