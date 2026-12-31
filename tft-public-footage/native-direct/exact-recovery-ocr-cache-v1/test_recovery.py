import unittest
from PIL import Image
from recovery_reader import RecoveryReader,wrap_brighten
class Dummy:
    def read(self,im):return str(im.convert('RGB').getpixel((0,0))),1.
class TestRecovery(unittest.TestCase):
    def setUp(self):
        self.r=RecoveryReader(Dummy())
        self.a=Image.new('RGB',(16,10),(5,9,11))
    def test_disabled_until_successful_transform(self):
        recover=wrap_brighten(lambda x:x.copy(),self.r)
        with self.r.scope(False) as s:
            self.r.read(self.a);self.r.read(self.a)
            self.assertEqual(s.executed_reads,2)
            self.assertEqual(self.r._active.get().values,{})
            x=recover(self.a)
            self.r.read(x);self.r.read(x)
        self.assertEqual((s.logical_reads,s.executed_reads,s.hits),(4,3,1))
    def test_no_recovery_no_cache(self):
        for _ in range(2):
            with self.r.scope(False) as s:
                self.r.read(self.a);self.r.read(self.a)
            self.assertEqual((s.executed_reads,s.hits),(2,0))
    def test_failed_transform_keeps_cache_disabled(self):
        def fail(x):raise ValueError("bad")
        with self.r.scope(False) as s:
            with self.assertRaises(ValueError):wrap_brighten(fail,self.r)(self.a)
            self.r.read(self.a);self.r.read(self.a)
        self.assertEqual((s.executed_reads,s.hits),(2,0))
    def test_second_transform_keeps_recovery_cache_and_reset(self):
        recover=wrap_brighten(lambda x:x.copy(),self.r)
        with self.r.scope(False) as s:
            self.r.read(recover(self.a));self.r.read(recover(self.a))
        self.assertEqual((s.executed_reads,s.hits),(1,1))
        with self.r.scope(False) as q:
            self.r.read(self.a);self.r.read(self.a)
        self.assertEqual((q.executed_reads,q.hits),(2,0))
    def test_original_pass_does_not_compute_rgb_cache_key(self):
        class Sentinel:
            size=(16,10)
            width,height=size
            def convert(self,mode):raise AssertionError("read attempted to compute cache key")
        class OpaqueReader:
            def read(self,im):return ("ok",1.)
        r=RecoveryReader(OpaqueReader())
        with r.scope(False) as s:
            r.read(Sentinel());r.read(Sentinel())
        self.assertEqual((s.executed_reads,s.hits),(2,0))
    def test_outside_scope_refused(self):
        with self.assertRaises(RuntimeError):self.r.begin_recovery()
