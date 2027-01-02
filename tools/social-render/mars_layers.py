# Builds mars.py's nested Jezero textures from the regional Mars Trek downloads (mars_region.py). All NASA public domain.
# Usage: python3 mars_layers.py <tex dir>
# In:  viking_z7.jpg (Viking MDIM 2.1 colour, z7), ctx_jez_z10.png (MRO CTX Jezero mosaic, z10),
#      ctx6_z12.png (MRO CTX Jezero controlled 6 m mosaic, z12), mola_z5.png (MGS MOLA DEM, z5)
# Out: L_viking.png, L_ctx.png, L_ctx6.png (RGBA colour; alpha feathers the edges and masks no-data), L_mola.png (RGBA)
# v3: the blue-violet cast of the dark basalt is pulled toward grey-brown (unblue).
# CTX is greyscale, so its colour comes from the Viking mosaic underneath: brightness = CTX, colour (chroma) = the blurred layer beneath.
import sys, os, json
import numpy as np
from PIL import Image, ImageFilter
from scipy.ndimage import gaussian_filter
Image.MAX_IMAGE_PIXELS = None
D = sys.argv[1]
BOX = {  # lon0, lon1, lat0, lat1: the exact boxes the downloads were cropped to (README, mars_region.py)
    'viking': (67.45, 87.45, 8.44, 28.44), 'ctx': (75.16, 78.87, 15.91, 19.44),
    'ctx6': (77.161, 77.699, 18.212, 18.721), 'mola': (57.45, 97.45, -1.56, 38.44)}
def feather(shape, frac):
    h, w = shape; y = np.minimum(np.arange(h), np.arange(h)[::-1]) / (h * frac); x = np.minimum(np.arange(w), np.arange(w)[::-1]) / (w * frac)
    return np.clip(np.minimum.outer(y, x), 0, 1)
def resample(src, box_src, box_dst, size):
    """The part of src (covering box_src) that covers box_dst, at size (w, h)."""
    W, H = src.size; l0, l1, a0, a1 = box_src; m0, m1, b0, b1 = box_dst
    crop = ((m0 - l0) / (l1 - l0) * W, (a1 - b1) / (a1 - a0) * H, (m1 - l0) / (l1 - l0) * W, (a1 - b0) / (a1 - a0) * H)
    return src.transform(size, Image.EXTENT, crop, Image.BICUBIC)
def save(name, rgb, alpha):
    a = (np.clip(alpha, 0, 1) * 255).astype(np.uint8)[..., None]
    Image.fromarray(np.concatenate([np.clip(rgb, 0, 255).astype(np.uint8), a], -1), 'RGBA').save(os.path.join(D, name)); print(name, rgb.shape[1], rgb.shape[0])
def unblue(chroma, k):
    """v3: the Viking mosaic's processing shows the dark basalt as blue-violet (strongest round Syrtis and east of Jezero).
    Where a pixel's colour leans blue, pull it toward a dusty grey-brown (the region's own mean colour, partly neutral); k = how far."""
    cr, cb = chroma[..., 0], chroma[..., 2]
    warm = chroma[cr > cb * 1.1].mean(0); target = 0.3 + 0.7 * warm
    w = (np.clip((cb - cr + 0.16) / 0.25, 0, 1) * k)[..., None]
    return chroma * (1 - w) + target * w
vik = Image.open(os.path.join(D, 'viking_z7.jpg')).convert('RGB'); va = np.asarray(vik, np.float32)
vl = va.mean(-1, keepdims=True) + 1e-3; va = vl * unblue(va / vl, 0.7)
vik = Image.fromarray(np.clip(va, 0, 255).astype(np.uint8), 'RGB')
save('L_viking.png', va, feather(vik.size[::-1], 0.12))
def destripe(ga, valid, along=400, across=60):
    """Final pass: CTX mosaics are built from long, near-north-south image strips, each with its own brightness. Find the strips'
    angle, then remove the brightness offsets that stay constant along a strip (long blur along it) but step across it.
    A standard destriping step; it changes only brightness offsets, not the terrain's shapes."""
    from scipy.ndimage import rotate
    lg = np.log(np.clip(ga, 1, 255)); vf = valid.astype(np.float32); m0 = float(lg[valid].mean()); lg0 = np.where(valid, lg, m0)
    def score(a):
        r = rotate(lg0, a, reshape=False, order=1, mode='nearest')[::4, ::4]; col = r.mean(0)
        return float(np.abs(np.diff(col - gaussian_filter(col, 8))).mean())
    ang = max(np.arange(-12, 12.5, 0.5), key=score); print('strip angle', ang)
    r = rotate(lg0, ang, reshape=False, order=1, mode='nearest'); rv = rotate(vf, ang, reshape=False, order=1, mode='constant')
    def blur(x, sy, sx): return gaussian_filter(x * rv, (sy, sx)) / (gaussian_filter(rv, (sy, sx)) + 1e-4)
    col = blur(r, along, 0.01); off = col - blur(col, 0.01, across)              # what is constant along a strip, minus its smooth trend across
    off = rotate(off, -ang, reshape=False, order=1, mode='nearest')
    return np.where(valid, np.exp(lg - off), ga)
def colourise(grey_file, box, base_img, base_box, sigma, name, frac, level=0, strips=False, csoft=1.0):
    """Brightness from CTX (one gain for the window, matched to the base's mean), colour (chroma only) from the base, blurred.
    So the Viking mosaic's own bright/dark artefacts (its whitish crater rims) don't carry into the sharper layer."""
    g = Image.open(os.path.join(D, grey_file)).convert('L'); ga = np.asarray(g, np.float32)
    base = resample(base_img, base_box, box, g.size).filter(ImageFilter.GaussianBlur(sigma)); b = np.asarray(base, np.float32)
    lum = b.mean(-1, keepdims=True) + 1e-3; chroma = unblue(np.clip(b / lum, 0.55, 1.6), 1.0)
    chroma = 1 + (chroma - 1) * csoft                                # final pass: calmer colour blotches (the pink patches)
    valid = ga > 0.5
    if strips: ga = destripe(ga, valid)                                                 # (shadows clipped to 0 are filled back below; only large no-data areas are cut)
    if level:                                                        # v3: flatten the brightness steps between CTX strips (local mean -> regional mean)
        vf = valid.astype(np.float32)
        def vblur(x, s): return gaussian_filter(x * vf, s) / (gaussian_filter(vf, s) + 1e-4)
        ga = np.where(valid, ga * (np.clip(vblur(ga, level * 8), 1, 255) / np.clip(vblur(ga, level), 1, 255)) ** 0.8, ga)
    gain = lum[valid].mean() / max(ga[valid].mean(), 1e-3)
    rgb = ga[..., None] * gain * chroma
    nodata = np.asarray(Image.fromarray(valid.astype(np.uint8) * 255).filter(ImageFilter.MaxFilter(31)).filter(ImageFilter.MinFilter(41)).filter(ImageFilter.GaussianBlur(6)), np.float32) / 255
    save(name, rgb, feather(ga.shape, frac) * nodata)
    return Image.fromarray(np.clip(rgb, 0, 255).astype(np.uint8), 'RGB')
ctx = colourise('ctx_jez_z10.png', BOX['ctx'], vik, BOX['viking'], 60, 'L_ctx.png', 0.15, level=24, strips=True, csoft=0.6)
colourise('ctx6_z12.png', BOX['ctx6'], ctx, BOX['ctx'], 40, 'L_ctx6.png', 0.2, level=30)
m = np.asarray(Image.open(os.path.join(D, 'mola_z5.png')).convert('L').filter(ImageFilter.GaussianBlur(1.5)), np.float32)
save('L_mola.png', np.repeat(m[..., None], 3, -1), feather(m.shape, 0.12))
json.dump(BOX, open(os.path.join(D, 'L_boxes.json'), 'w'))
