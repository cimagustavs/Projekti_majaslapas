"""The kagus logo as a signed distance field, so the shader can melt liquid into its exact shape.

Reads marketing/brand/kagus-logo-tumss-fons.png (white mark on dark), crops to the mark plus a margin,
halves the resolution and stores the signed distance (inside negative) as 16 bits split over red (high byte) and green (low byte); 8 bits left contour "scratches" on the chrome:
    value = 0.5 - d / (2 * RANGE),  d in texels of the stored image, clamped to +-RANGE.
    python3 logo_sdf.py   ->  assets/logo-sdf.png  (and prints the size the shader needs)
"""
import numpy as np
from PIL import Image
from scipy import ndimage

RANGE = 160
src = np.asarray(Image.open('../brand/kagus-logo-tumss-fons.png').convert('L'), float) / 255
mask = src > 0.5
ys, xs = np.nonzero(mask)
pad = 140
y0, y1, x0, x1 = ys.min() - pad, ys.max() + pad, xs.min() - pad, xs.max() + pad
m = np.pad(mask, pad)[y0 + pad:y1 + pad, x0 + pad:x1 + pad]
# distance at full resolution, smoothed (a binary mask's stair-steps otherwise show as streaks along each
# stroke's ridge), then averaged down to half size; distances become half-resolution texels
d = (ndimage.distance_transform_edt(~m) - ndimage.distance_transform_edt(m)) / 2
d = ndimage.gaussian_filter(d, 2.0)
h, w = d.shape[0] // 2, d.shape[1] // 2
d = d[:2 * h, :2 * w].reshape(h, 2, w, 2).mean((1, 3))
m = d < 0
v = np.clip(0.5 - d / (2 * RANGE), 0, 1)
v16 = (v * 65535).round().astype(np.uint32)
rgb = np.stack([v16 >> 8, v16 & 255, np.zeros_like(v16)], -1).astype(np.uint8)
Image.fromarray(rgb, 'RGB').save('assets/logo-sdf.png')
mh, mw = m.shape
ys, xs = np.nonzero(m)
print(f'texture {mw}x{mh}; mark bbox x {xs.min()}-{xs.max()}, y {ys.min()}-{ys.max()}; RANGE {RANGE}')
