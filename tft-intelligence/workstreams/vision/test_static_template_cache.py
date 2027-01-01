import io, tempfile, unittest
from pathlib import Path
from unittest.mock import patch
from PIL import Image
from vision import decode, jsonout, read_profile, sha, observe_field

class StaticTemplateCacheTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        fixture = Path(__file__).resolve().parent / 'fixture'
        if all((fixture/n).is_file() for n in ('fixture.mkv','calibration.json','shape_square.png','shape_triangle.png')):
            cls.fixture=fixture
        else:
            from make_fixture import generate
            tmp=tempfile.TemporaryDirectory();cls.addClassCleanup(tmp.cleanup)
            cls.fixture=Path(tmp.name);generate(cls.fixture)
    def inputs(self):
        video=self.fixture/'fixture.mkv'; profile=self.fixture/'calibration.json'
        return video,profile,sha(video)
    @staticmethod
    def static_fields(profile):
        return [next(f for f in s['fields'] if f['kind']=='template') for s in profile['segments']]
    def test_actual_generated_video_decode_exact(self):
        video,profile,_=self.inputs()
        baseline=list(map(jsonout,decode(video,profile,.1)))
        cached=list(map(jsonout,decode(video,profile,.1,cache_static_templates=True)))
        self.assertGreater(len(baseline),0)
        self.assertEqual(baseline,cached)
    def test_exact_roi_read_when_reference_cap_reached(self):
        _,path,digest=self.inputs()
        base=read_profile(path,digest)
        with patch('vision.STATIC_TEMPLATE_CACHE_LIMIT',1):
            enabled=read_profile(path,digest,cache_static_templates=True)
        old=self.static_fields(base);new=self.static_fields(enabled)
        self.assertNotIn('_templates32',old[0])
        self.assertIs(new[0]['_templates32'][0],new[1]['_templates32'][0])
        self.assertFalse(new[0]['_templates32'][0].flags.writeable)
        self.assertIsNone(new[0]['_templates32'][1])
        viewport=[0,20,640,380]
        with Image.open(self.fixture/'shape_square.png') as icon:
            rgb=Image.new('RGB',(640,400),(15,27,41))
            rgb.paste(icon.convert('RGB'),(448,74))
        self.assertEqual(observe_field(rgb,viewport,[],old[0]),observe_field(rgb,viewport,[],new[0]))
    def test_each_profile_load_re_reads_reference_bytes(self):
        _,path,digest=self.inputs()
        before=self.static_fields(read_profile(path,digest,cache_static_templates=True))[0]
        original=Path.read_bytes
        buf=io.BytesIO()
        Image.new('RGB',(15,20),(250,0,0)).save(buf,format='PNG')
        name='shape_triangle.png'
        def replace(p):
            return buf.getvalue() if p.name==name else original(p)
        with patch.object(Path,'read_bytes',replace):
            after=self.static_fields(read_profile(path,digest,cache_static_templates=True))[0]
        self.assertNotEqual(before['_template_hashes']['shape_triangle'],after['_template_hashes']['shape_triangle'])
        self.assertFalse((before['_templates32'][0]==after['_templates32'][0]).all())

if __name__=='__main__': unittest.main()
