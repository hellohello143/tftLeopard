import shutil
import unittest
from unittest.mock import Mock

from PIL import Image, ImageDraw, ImageFont
from hud_ocr import read_hud, read_light_hud


def sample(text, bg, fg):
    im = Image.new('RGB', (150, 52), bg)
    font = ImageFont.truetype('DejaVuSans-Bold.ttf', 34)
    ImageDraw.Draw(im).text((10, 1), text, font=font, fill=fg)
    return im


class HudTests(unittest.TestCase):
    def test_flat(self):
        reader = Mock()
        self.assertEqual(read_hud(Image.new('RGB', (50, 20), 'black'), {}, reader),
                         (None, None, 'flat_hud'))
        reader.assert_not_called()

    def test_light_reader_requires_pale_text_on_dark_panel(self):
        reader = Mock()
        for bg, fg in [((30, 30, 30), (46, 46, 46)), ((30, 30, 30), (232, 188, 78)),
                       ((215, 215, 215), (255, 255, 255))]:
            result = read_light_hud(sample("8", bg, fg), {}, reader)
            self.assertEqual(result, (None, None, "light_text_not_supported"))
        reader.assert_not_called()

    def test_light_reader_suppresses_coloured_icon_and_preserves_zero(self):
        crop = sample("0", (18, 24, 28), (250, 250, 250))
        ImageDraw.Draw(crop).rectangle([0, 8, 5, 24], fill=(234, 183, 77))
        reader = Mock(return_value=("0", .91, None))
        conf = {"pattern": "[0-9]+"}
        self.assertEqual(read_light_hud(crop, conf, reader), ("0", .91, None))
        filtered, config = reader.call_args.args
        self.assertIs(config, conf)
        self.assertEqual(filtered.getpixel((2, 10)), 255)
        self.assertEqual(filtered.getextrema(), (0, 255))

    def test_disagreement(self):
        reader = Mock(side_effect=[('0', .9, None), ('8', .8, None)])
        self.assertEqual(read_hud(sample('8', (20, 20, 20), (50, 50, 50)), {}, reader),
                         (None, None, 'conflicting_ocr'))
        self.assertEqual(reader.call_count, 2)

    def test_zero_and_abstention(self):
        im = sample('0', (20, 20, 20), (50, 50, 50))
        reader = Mock(side_effect=[(None, None, 'no_legible_token'), ('0', .8, None)])
        self.assertEqual(read_hud(im, {}, reader), ('0', .8, None))
        reader = Mock(side_effect=[(None, None, 'no_legible_token')] * 2)
        self.assertIsNone(read_hud(im, {}, reader)[0])

    @unittest.skipUnless(shutil.which('tesseract'), 'tesseract unavailable')
    def test_real_sweep(self):
        from vision import ocr
        cases = [
            ('0', (240, 240, 240), (10, 10, 10)),
            ('0', (20, 20, 20), (65, 65, 65)),
            ('18', (35, 65, 95), (65, 95, 125)),
            ('42', (120, 90, 50), (145, 115, 75)),
            ('7', (10, 10, 10), (220, 220, 220)),
        ]
        conf = {'pattern': '[0-9]+', 'min_score': .60}
        baseline_hits = enhanced_hits = 0
        for expected, bg, fg in cases:
            im = sample(expected, bg, fg)
            baseline = ocr(im, conf)
            enhanced = read_hud(im, conf, ocr)
            baseline_hits += baseline[0] == expected
            enhanced_hits += enhanced[0] == expected
            self.assertIn(enhanced[0], (None, expected))
            print(f'{expected} {bg}: native={baseline} hud={enhanced}')
        print(f'correct native={baseline_hits}/{len(cases)} hud={enhanced_hits}/{len(cases)}')
        self.assertGreaterEqual(enhanced_hits, baseline_hits)
        self.assertGreaterEqual(enhanced_hits, 3)


if __name__ == '__main__':
    unittest.main()
