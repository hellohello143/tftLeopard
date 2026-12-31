import unittest
from PIL import Image
from frame_reader import FrameReader

class CountingReader:
    def __init__(self):self.calls=0
    def read(self,im):
        self.calls+=1
        c=im.convert('RGB')
        return (str(c.size),float(sum(c.tobytes())))
class TestFrameReader(unittest.TestCase):
    def setUp(self):
        self.base=CountingReader();self.r=FrameReader(self.base)
        self.a=Image.new('RGB',(12,10),(13,13,13))
    def test_exact_repetition_rgb_equivalence(self):
        with self.r.scope(True) as s:
            a=self.r.read(self.a);b=self.r.read(self.a.copy());c=self.r.read(self.a.convert('L'))
            self.assertEqual(a,b);self.assertEqual(a,c)
        self.assertEqual((s.logical_reads,s.executed_reads,s.hits),(3,1,2))
    def test_different_size_or_pixels_never_alias(self):
        b=self.a.copy();b.putpixel((0,0),(14,12,13)) # identical sum, different bytes
        c=Image.new('RGB',(10,12),(13,13,13))
        with self.r.scope(True) as s:
            self.r.read(self.a);self.r.read(b);self.r.read(c)
        self.assertEqual((s.hits,s.executed_reads),(0,3))
    def test_no_cross_frame_cache_and_exception_cleanup(self):
        with self.assertRaises(ValueError):
            with self.r.scope(True):self.r.read(self.a);raise ValueError("outer failure")
        for enabled in [True,True,False]:
            with self.r.scope(enabled) as s:
                self.r.read(self.a);self.r.read(self.a)
            self.assertEqual(s.executed_reads,1 if enabled else 2)
        self.assertEqual(self.base.calls,5)
    def test_memory_bounds(self):
        r=FrameReader(self.base,max_entries=1,max_key_bytes=400,max_entry_bytes=380)
        b=Image.new('RGB',(12,10),(15,15,15));c=Image.new('RGB',(22,22))
        with r.scope(True) as s:
            r.read(self.a);r.read(self.a);r.read(b);r.read(b);r.read(c);r.read(c)
        self.assertEqual((s.logical_reads,s.executed_reads,s.hits,s.bypasses),(6,5,1,4))
    def test_outside_scope_is_uncached(self):
        self.r.read(self.a);self.r.read(self.a);self.assertEqual(self.base.calls,2)
    def test_nested_scope_refused(self):
        with self.r.scope(True):
            with self.assertRaises(RuntimeError):
                with self.r.scope(True):pass
    def test_reader_errors_not_cached(self):
        class ErrorReader:
            def __init__(self):self.calls=0
            def read(self,im):
                self.calls+=1
                if self.calls==1:raise ValueError("runtime")
                return ('ok',1.)
        e=ErrorReader();r=FrameReader(e)
        with r.scope(True) as s:
            with self.assertRaises(ValueError):r.read(self.a)
            self.assertEqual(r.read(self.a),('ok',1.));self.assertEqual(r.read(self.a),('ok',1.))
        self.assertEqual((s.executed_reads,s.hits),(2,1))
