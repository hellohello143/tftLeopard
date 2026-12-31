import hashlib
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from PIL import Image
import vision


class CalibratedFields(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.asset = 'a' * 64
        self.image = Image.new('RGB', (80, 60), (20, 30, 40))
        self.icon = Image.new('RGB', (6, 6))
        for y in range(6):
            for x in range(6):
                self.icon.putpixel((x, y), (x * 40, y * 40, 100))
        self.icon.save(self.root / 'icon.png')
        self.pin = vision.sha(self.root / 'icon.png')
        self.field = dict(field='item', kind='template',
                          rect=[.25, .25, .325, .35],
                          templates={'sword': 'icon.png'},
                          template_sha256={'sword': self.pin})
        self.profile = dict(asset_sha256=self.asset, source_class='authorized_gameplay',
                            frame_size=[80, 60], segments=[
                                dict(start_us=0, end_us=100, viewport=[0, 0, 1, 1],
                                     fields=[self.field])])

    def read(self):
        path = self.root / 'profile.json'
        path.write_text(json.dumps(self.profile))
        return vision.read_profile(path, self.asset)

    def prepared(self):
        return self.read()['segments'][0]['fields'][0]

    def test_source_and_reference_pins(self):
        self.assertEqual(self.prepared()['_template_hashes']['sword'], self.pin)
        with self.assertRaisesRegex(ValueError, 'source digest'):
            vision.read_profile(self.root / 'profile.json', 'b' * 64)
        del self.field['template_sha256']
        with self.assertRaisesRegex(ValueError, 'hash-pinned'):
            self.read()

    def test_cached_reference_conflicting_pin(self):
        other = dict(self.field, field='other', template_sha256={'sword': '0' * 64})
        self.profile['segments'][0]['fields'].append(other)
        with self.assertRaisesRegex(ValueError, 'digest mismatch'):
            self.read()

    def test_board_expansion_and_duplicate(self):
        segment = self.profile['segments'][0]
        segment['board_grid'] = dict(prefix='board', rows=2, cols=3,
                                     corners=[[.1,.1],[.9,.1],[.9,.9],[.1,.9]])
        fields = self.read()['segments'][0]['fields']
        self.assertEqual([f['field'] for f in fields[1:]],
                         [f'board.r{r}.c{c}' for r in range(2) for c in range(3)])
        segment['fields'].append(dict(field='board.r0.c0', kind='region', rect=[0,0,.1,.1]))
        with self.assertRaisesRegex(ValueError, 'Duplicate field'):
            self.read()

    def test_ocr_routing(self):
        self.profile['segments'][0]['fields'] = [
            dict(field='gold', kind='ocr', rect=[0,0,.2,.2], preprocess='native'),
            dict(field='hp', kind='ocr', rect=[0,0,.2,.2], preprocess='hud')]
        fields = self.read()['segments'][0]['fields']
        with patch.object(vision, 'ocr', return_value=('42', .9, None)) as native, \
             patch('hud_ocr.read_hud', return_value=('43', .8, None)) as hud:
            a, b = [vision.observe_field(self.image, [0,0,80,60], [], f) for f in fields]
        self.assertEqual((a['method'], a['value']), ('ocr', '42'))
        self.assertEqual((b['method'], b['value']), ('ocr_hud', '43'))
        native.assert_called_once()
        hud.assert_called_once()

    def test_moved_template_evidence(self):
        self.field['search_radius_px'] = 4
        field = self.prepared()
        box = vision.pix(field['rect'], [0,0,80,60])
        self.assertEqual(box, [20,15,26,21])
        moved = [23,13,29,19]
        self.image.paste(self.icon, tuple(moved[:2]))
        obs = vision.observe_field(self.image, [0,0,80,60], [], field)
        window = [16,11,30,25]
        self.assertEqual(obs['value'], 'sword')
        self.assertEqual(obs['bbox_xyxy_px'], moved)
        self.assertEqual(obs['search_window_xyxy_px'], window)
        self.assertEqual(obs['roi_rgb_sha256'], vision.evidence_box(self.image, moved)[1])
        self.assertEqual(obs['search_rgb_sha256'], vision.evidence_box(self.image, window)[1])

    def test_masked_window_and_outside_viewport(self):
        self.field['search_radius_px'] = 4
        field = self.prepared()
        obs = vision.observe_field(self.image, [0,0,80,60], [[16,11,19,14]], field)
        self.assertEqual(obs['reason'], 'search_window_occluded')
        self.assertIsNone(obs['value'])
        obs = vision.observe_field(self.image, [0,0,80,60], [[20,15,22,17]], field)
        self.assertEqual(obs['reason'], 'declared_occlusion')
        field['rect'] = [0,0,.1,.1]
        obs = vision.observe_field(self.image, [0,0,80,60], [], field)
        self.assertEqual(obs['reason'], 'search_outside_viewport')

    def test_radius_validation(self):
        for radius in (-1, 13, 1.5, True):
            with self.subTest(radius=radius):
                self.field['search_radius_px'] = radius
                with self.assertRaisesRegex(ValueError, 'radius'):
                    self.read()
        self.profile['segments'][0]['fields'] = [
            dict(field='gold', kind='ocr', rect=[0,0,.1,.1], search_radius_px=1)]
        with self.assertRaisesRegex(ValueError, 'radius'):
            self.read()

    def test_fixed_crop_rejects_flat_background_and_zero_margin_ties(self):
        field = self.prepared()
        field["_templates"] = [("solid", Image.new("RGB", (6, 6), (20, 30, 40)))]
        obs = vision.observe_field(self.image, [0, 0, 80, 60], [], field)
        self.assertEqual((obs["reason"], obs["value"]), ("ambiguous_templates", None))
        self.image.paste(self.icon, (20, 15))
        field["_templates"] = [("a", self.icon), ("b", self.icon)]
        field["min_margin"] = 0
        obs = vision.observe_field(self.image, [0, 0, 80, 60], [], field)
        self.assertEqual((obs["reason"], obs["value"]), ("ambiguous_templates", None))

    def test_unavailable_outputs(self):
        field = dict(field='cell', kind='region', rect=[0,0,.1,.1])
        obs = vision.observe_field(self.image, [0,0,80,60], [], field)
        self.assertEqual((obs['status'], obs['value'], obs['reason']),
                         ('unknown', None, 'detector_not_installed'))
        field.update(kind='ocr')
        with patch.object(vision, 'ocr', return_value=(None, None, 'ocr_engine_unavailable')):
            obs = vision.observe_field(self.image, [0,0,80,60], [], field)
        self.assertEqual((obs['status'], obs['value'], obs['reason']),
                         ('unknown', None, 'ocr_engine_unavailable'))


if __name__ == '__main__':
    unittest.main()
