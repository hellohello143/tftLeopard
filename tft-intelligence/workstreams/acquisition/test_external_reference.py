import contextlib,io,json,sys,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
import external_eval as ex

class ExternalReference(unittest.TestCase):
    def test_duplicate_video_cannot_change_cluster_assignment(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td);sub=root/"reference";sub.mkdir()
            index=sub/"omni_tft_video_index.jsonl"
            rows=[dict(external_video_id="fixture-a",parent_family_key="fixture-family-a"),
                  dict(external_video_id="fixture-b",parent_family_key="fixture-family-b")]
            predictions=root/"pred.jsonl";predictions.write_text('{"question_ref":"q1","choice":"A"}\n')
            questions=[dict(question_id="q1",video_id="fixture-a",dimension="test",answer="A"),
                       dict(question_id="q2",video_id="fixture-b",dimension="test",answer="A")]
            def write(records):
                index.write_text("".join(json.dumps(r)+"\n" for r in records))
            with patch.object(ex,"HERE",root),patch.object(ex,"dataset",return_value=questions),patch.object(sys,"argv",["external_eval.py","score",str(predictions)]):
                write(rows)
                with contextlib.redirect_stdout(io.StringIO()) as out:
                    ex.main()
                self.assertEqual(json.loads(out.getvalue())["reference_parent_upload_groups"],2)
                write(rows+[dict(rows[1],parent_family_key="fixture-family-a")])
                with contextlib.redirect_stdout(io.StringIO()) as out:
                    with self.assertRaisesRegex(ValueError,"duplicate external video reference"):
                        ex.main()
                self.assertEqual(out.getvalue(),"")
