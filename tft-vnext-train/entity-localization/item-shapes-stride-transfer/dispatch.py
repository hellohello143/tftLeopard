"""Opt-in wrapper for exact stride item shape route; default and unsupported input use prior."""
from pathlib import Path
import sys
from PIL import Image
P=Path(__file__).resolve().parent
sys.path[:0]=[str(P.parent/'item-shapes-stride'),str(P.parent/'fast-region-proposals')]
from item_shapes_stride import item_shapes_stride
from item_shapes import item_shapes

VALIDATED_RGB_SIZES={(640,360),(1024,576),(1280,720),(2560,1440)}

def item_shapes_dispatch(image,cap=64,*,use_stride=False):
    # The original API is PIL image based; non-RGB or unverified raster contracts
    # preserve the exact existing conversion / validation and exception behavior.
    if use_stride is True and isinstance(image,Image.Image) and image.mode=='RGB' and image.size in VALIDATED_RGB_SIZES:
        return item_shapes_stride(image,cap)
    return item_shapes(image,cap)
