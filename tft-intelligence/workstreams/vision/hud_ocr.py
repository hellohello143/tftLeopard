"""Opt-in contrast normalization for single-line HUD OCR."""
import numpy as np
from PIL import Image


def read_hud(crop, conf, reader):
    """Read native and contrast-normalized crops, abstaining on disagreement."""
    if crop.width < 2 or crop.height < 2:
        return None, None, 'flat_hud'
    rgb = np.asarray(crop.convert('RGB'), dtype=np.float32)
    if float(np.max(np.ptp(rgb, axis=(0, 1)))) < 3:
        return None, None, 'flat_hud'
    gray = np.asarray(crop.convert('L'), dtype=np.float32)
    # Choose the channel with the strongest robust contrast, including luminance.
    candidates = [gray, *rgb.transpose(2, 0, 1)]

    def spread(a):
        low, high = np.percentile(a, [1, 99])
        return float(high - low)

    plane = max(candidates, key=spread)
    lo, hi = np.percentile(plane, [1, 99])
    if hi - lo < 3:
        return None, None, 'flat_hud'
    border = np.concatenate((plane[0], plane[-1], plane[:, 0], plane[:, -1]))
    norm = np.clip((plane - lo) / (hi - lo), 0, 1)
    if np.median(border) < (lo + hi) / 2:
        norm = 1 - norm
    enhanced = Image.fromarray(np.rint(norm * 255).astype('uint8'))
    native = reader(crop, conf)
    if np.array_equal(gray, np.asarray(enhanced)):
        return native
    processed = reader(enhanced, conf)
    a, sa, ra = native
    b, sb, rb = processed
    if a is not None and b is not None:
        if a != b:
            return None, None, 'conflicting_ocr'
        return a, max(s for s in (sa, sb) if s is not None), None
    if a is not None:
        return native
    if b is not None:
        return processed
    return None, sb if sb is not None else sa, rb or ra or 'no_legible_token'


def read_light_hud(crop, conf, reader):
    """Read pale digits on dark panels without turning coloured icons into strokes.

    A neutral, bright text core must be present before increasing contrast.
    Keep anti-aliased edges via the weakest RGB channel. Gold coin highlights
    have a much weaker blue channel than the adjacent white digits.
    """
    rgb = np.asarray(crop.convert("RGB"), dtype=np.int16)
    weakest = rgb.min(axis=2)
    core = (weakest >= 155) & (rgb.max(axis=2) - weakest < 65)
    if (core.sum() < 10 or core.mean() > .38
            or np.median(np.asarray(crop.convert("L"))) > 100):
        return None, None, "light_text_not_supported"
    ink = np.clip((weakest.astype(float) - 100) * 1.85, 0, 255)
    return reader(Image.fromarray(np.uint8(255 - ink)), conf)
