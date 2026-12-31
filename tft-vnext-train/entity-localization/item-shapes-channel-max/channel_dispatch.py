"""Explicit channel candidate gate; existing baseline and stride opt-in paths unchanged."""
from pathlib import Path
import sys
from PIL import Image
from item_shapes_channels import item_shapes_channels
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/'item-shapes-stride-transfer'))
from dispatch import item_shapes_dispatch,VALIDATED_RGB_SIZES

def item_shapes_channel_dispatch(image,cap=64,*,use_channels=False,use_stride=False):
    if use_channels is True and isinstance(image,Image.Image) and image.mode=='RGB' and image.size in VALIDATED_RGB_SIZES:
        return item_shapes_channels(image,cap)
    return item_shapes_dispatch(image,cap,use_stride=use_stride)
