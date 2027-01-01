import importlib
from pathlib import Path
import tempfile
import unittest
from native720_benchmark_runtime_preflight import audit, PACKAGE_NAMES, PRIVATE_PATH
class PreflightTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
        root=Path(self.tmp.name);self.base=root/'base';self.base.mkdir();self.ext=root/'external';self.ext.mkdir()
        for name in PACKAGE_NAMES:
            pkg=self.ext/name;pkg.mkdir();(pkg/'__init__.py').write_text('raise RuntimeError("must not import")')
    def test_external_passes_without_import(self):
        r=audit(self.base,[str(self.ext)])
        self.assertTrue(r['import_resolution_preflight_passed']);self.assertFalse(r['qualification'])
        self.assertEqual(set(r['package_resolution'].values()),{'external_origin'})
    def test_repo_local_private_deps_shadow_external(self):
        local=self.base/PRIVATE_PATH/'onnxruntime';local.mkdir(parents=True);(local/'__init__.py').write_text('raise RuntimeError("must not import")')
        importlib.invalidate_caches();r=audit(self.base,[str(self.ext)])
        self.assertEqual(r['package_resolution']['onnxruntime'],'inside_benchmark_base');self.assertFalse(r['import_resolution_preflight_passed'])
    def test_missing_is_not_ready(self):
        r=audit(self.base,[]);self.assertEqual(r['package_resolution']['PIL'],'missing');self.assertFalse(r['import_resolution_preflight_passed'])
if __name__=='__main__':unittest.main()
