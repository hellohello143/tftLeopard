import subprocess
import unittest
from unittest.mock import patch

from PIL import Image

import vision


class NativeOcrResponseTests(unittest.TestCase):
    def run_response(self, payload):
        completed = subprocess.CompletedProcess([], 0, stdout=payload)
        with patch.object(vision.subprocess, "run", return_value=completed):
            image = Image.new("RGB", (12, 8))
            observation = vision.observe_field(
                image, (0, 0, 12, 8), [], {"field": "gold", "kind": "ocr", "rect": [0, 0, 1, 1]}
            )
        vision.jsonout(observation)
        return observation

    def test_invalid_responses_fail_closed(self):
        for payload in (
            b"level\ttext\tconf\n5\t42\tNaN\n",
            b"",
            b"lev\ttext\tconf\n5\t42\t99\n",
            b"level\ttext\tconf\tconf\n5\t42\t98\t99\n",
            b"level\ttext\tconf\n6\t42\t99\n",
            b"level\ttext\tconf\n5\t42\t99\textra\n",
            b"level\ttext\tconf\n5\t42\t101\n",
            b"level\ttext\tconf\n5\t42\t-1\n",
            b"level\ttext\tconf\n5\t42\n",
            b"level\ttext\tconf\n5\t\xff\t99\n",
        ):
            with self.subTest(payload=payload):
                result = self.run_response(payload)
                self.assertEqual(result["status"], "unknown")
                self.assertIsNone(result["raw_score"])
                self.assertEqual(result["reason"], "ocr_engine_error")

    def test_valid_word_and_nonword_rows(self):
        result = self.run_response(b"level\ttext\tconf\n1\t\t-1\n5\t42\t98.5\n")
        self.assertEqual((result["status"], result["value"], result["raw_score"]),
                         ("machine_candidate", "42", 0.985))


    def test_profile_errors_are_not_engine_errors(self):
        completed = subprocess.CompletedProcess([], 0, stdout=b"level\ttext\tconf\n5\t42\t98.5\n")
        with patch.object(vision.subprocess, "run", return_value=completed):
            image = Image.new("RGB", (12, 8))
            with self.assertRaises(TypeError):
                vision.ocr(image, {"min_score": "wrong-type"})
