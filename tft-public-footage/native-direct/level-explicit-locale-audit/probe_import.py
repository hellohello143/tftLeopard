import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[3]/'tft-vnext-train/pretrained-ocr/private_deps'))
import onnxruntime as ort
