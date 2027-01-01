import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
import vision

@unittest.skipUnless(shutil.which('ffmpeg') and shutil.which('ffprobe'), 'FFmpeg tools required')
class DecodeCorruption(unittest.TestCase):
    def test_corrupt_h264_output_not_published(self):
        if 'libx264' not in subprocess.check_output(['ffmpeg','-encoders'],text=True):
            self.skipTest('libx264 unavailable')
        with tempfile.TemporaryDirectory() as td:
            p=Path(td)
            valid=p/'valid.mp4'
            subprocess.run(['ffmpeg','-v','error','-f','lavfi','-i','testsrc2=s=96x64:r=10:d=1',
                            '-c:v','libx264','-threads','1','-g','30','-an',str(valid)],check=True)
            packets=json.loads(subprocess.check_output(['ffprobe','-v','error','-show_packets','-of','json',str(valid)]))['packets']
            packet=packets[3]
            data=bytearray(valid.read_bytes())
            offset,size=int(packet['pos']),int(packet['size'])
            data[offset+size//2:offset+size]=b'\xff'*(size-size//2)
            corrupt=p/'corrupt.mp4'
            corrupt.write_bytes(data)
            cmd=[sys.executable,vision.__file__]
            output=p/'valid.jsonl'
            proc=subprocess.run(cmd+[str(valid),'--interval','.05','--out',str(output)],capture_output=True)
            self.assertEqual(proc.returncode,0,proc.stderr)
            self.assertEqual(len(output.read_text().splitlines()),10)
            bad=p/'bad.jsonl'
            proc=subprocess.run(cmd+[str(corrupt),'--interval','.05','--out',str(bad)],capture_output=True)
            self.assertNotEqual(proc.returncode,0)
            self.assertFalse(bad.exists())
