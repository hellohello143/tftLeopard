"""Explicit optional SAT route gate, previous paths unchanged."""
from pathlib import Path
import sys
from PIL import Image
from item_shapes_sat import item_shapes_sat
sys.path[:0]=[str(Path(__file__).resolve().parent.parent/'item-shapes-channel-max'),str(Path(__file__).resolve().parent.parent/'item-shapes-stride-transfer')]
from channel_dispatch import item_shapes_channel_dispatch
from dispatch import VALIDATED_RGB_SIZES

def item_shapes_sat_dispatch(image,cap=64,*,use_sat=False,use_channels=False,use_stride=False):
    if use_sat is True and isinstance(image,Image.Image) and image.mode=='RGB' and image.size in VALIDATED_RGB_SIZES:
        return item_shapes_sat(image,cap)
    return item_shapes_channel_dispatch(image,cap,use_channels=use_channels,use_stride=use_stride)
