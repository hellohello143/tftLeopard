"""Generated raster/receipt tests; no third-party footage or actual model."""
import tempfile
import unittest
from pathlib import Path
from PIL import Image
from video_hud_bench import FIELDS, FIXTURE, sha, sha_file, write, score, read, native_probe


class ScoreTests(unittest.TestCase):
    def test_counts_roi_and_exact_pins(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td);sample=root/'sample';sample.mkdir()
            rows=[];truth=[];preds=[]
            for i in range(3):
                im=Image.new('RGB',(12,10),(10+i,21,40));fname=f'f{i:04d}.png';im.save(sample/fname)
                locator={'file':fname,'png_sha256':sha_file(sample/fname),'pts':i,'time_base':[1,1]}
                rows.append(locator|{'native_rgb_sha256':sha(im.tobytes()),'frame_size':[12,10],'pts_seconds':[i,1],'sample_weight_seconds':[1,1]})
                box=[0,0,5,5];h=sha(im.crop(box).tobytes())
                def readable(v):return {'status':'readable','value':v,'roi_xyxy_px':box,'roi_rgb_sha256':h}
                labels=dict(zip(FIELDS,[readable('2-3'),readable(4),{'status':'hidden' if i!=2 else 'unknown','value':None}]))
                values=dict(zip(FIELDS,[{'value':None if i==2 else '2-3'},{'value':4 if i!=1 else 3},{'value':7 if i==0 else None}]))
                truth.append(locator|{'fields':labels})
                preds.append(locator|{'fields':values,'latency_ms':i+1})
            receipt={'schema':'tftleopard-short-video-sample/1','scope':FIXTURE,'source_sha256':'0'*64,'actual_stream_probe':{},'requested_duration_seconds':3,'requested_cadence_ms':1000,'frame_sampling_and_png_export_wall_ms':12,'frames':rows}
            write(sample/'sample.json',receipt);s=sha_file(sample/'sample.json')
            labels={'schema':'tftleopard-short-video-blind-visual-review/1','sample_sha256':s,'frozen_before_predictions':True,'scope':FIXTURE,'rows':truth}
            write(root/'truth.json',labels);t=sha_file(root/'truth.json')
            pred={'sample_sha256':s,'pre_frozen_truth_sha256':t,'unsmoothed_independent_per_sample':True,'model_entry_sha256':'1'*64,'setup_ms':2,'prediction_loop_ms':6,'rows':preds}
            write(root/'pred.json',pred);p=sha_file(root/'pred.json')
            r=score(sample,s,root/'truth.json',t,root/'pred.json',p)
            c=r['sampled_field_counts']
            self.assertEqual(c[FIELDS[0]]['correct'],2);self.assertEqual(c[FIELDS[0]]['abstain_readable'],1)
            self.assertEqual(c[FIELDS[1]]['wrong'],1)
            self.assertEqual(c[FIELDS[2]]['hidden_emitted'],1);self.assertEqual(c[FIELDS[2]]['hidden_withheld'],1);self.assertEqual(c[FIELDS[2]]['unknown_withheld'],1)
            self.assertEqual(r['frames_all_readable_correct'],1)
            self.assertIsNone(r['sampled_field_end_to_end_readable_accuracy'][FIELDS[2]])
            self.assertEqual(r['full_loop_throughput_frames_per_second'],500)
            with self.assertRaises(ValueError):score(sample,s,root/'truth.json','f'*64,root/'pred.json',p)
            truth[0]['fields'][FIELDS[0]]['roi_rgb_sha256']='f'*64
            write(root/'tamper-truth.json',labels);new=sha_file(root/'tamper-truth.json')
            pred['pre_frozen_truth_sha256']=new;write(root/'tamper-pred.json',pred);newp=sha_file(root/'tamper-pred.json')
            with self.assertRaisesRegex(ValueError,'ROI digest'):score(sample,s,root/'tamper-truth.json',new,root/'tamper-pred.json',newp)
            (sample/'f0000.png').write_bytes(b'corrupt')
            with self.assertRaisesRegex(ValueError,'PNG byte mismatch'):score(sample,s,root/'truth.json',t,root/'pred.json',p)

if __name__=='__main__':unittest.main()
