"""Compact 2D/1D CNN-CTC, trained only on synthetic crops."""
from pathlib import Path
import sys,os
for k in ('OMP_NUM_THREADS','OPENBLAS_NUM_THREADS','MKL_NUM_THREADS'):os.environ[k]='1'
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'tft-vnext-train/entity-localization/supervised-body-detector/private/torch-deps'))
import torch
from torch import nn
import numpy as np
from generator import VOCAB,prep
class Head(nn.Module):
    def __init__(self):
        super().__init__()
        self.features=nn.Sequential(nn.Conv2d(1,8,3,padding=1),nn.ReLU(),nn.MaxPool2d((2,2)),nn.Conv2d(8,16,3,padding=1),nn.ReLU(),nn.MaxPool2d((2,1)),nn.Conv2d(16,24,3,padding=1),nn.ReLU())
        self.context=nn.Sequential(nn.Conv1d(24,24,3,padding=1),nn.ReLU(),nn.Conv1d(24,24,3,padding=2,dilation=2),nn.ReLU(),nn.Conv1d(24,len(VOCAB),1))
    def forward(self,x):return self.context(self.features(x).mean(2)).transpose(1,2)
def setup():
    torch.set_num_threads(1);torch.set_num_interop_threads(1);torch.manual_seed(5155);torch.use_deterministic_algorithms(True)
def save_npz(m,path):
    np.savez_compressed(path,**{k:v.detach().cpu().numpy() for k,v in m.state_dict().items()})
def restore(path):
    m=Head();p=np.load(path,allow_pickle=False);m.load_state_dict({k:torch.from_numpy(p[k]) for k in m.state_dict()});return m.eval()
