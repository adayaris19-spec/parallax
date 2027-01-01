# Stitches a lon/lat box of NASA Mars Trek (trek.nasa.gov) equirectangular WMTS tiles into one image, cropped to the box.
# Usage: python3 mars_region.py <layer> <zoom> <jpg|png> <lon0> <lon1> <lat0> <lat1> <out>
# Zoom z = 2^z rows x 2^(z+1) columns of 256 px tiles over the globe (lon -180..180 left to right, lat 90..-90 top to bottom).
# Tiles the layer doesn't serve (outside a regional mosaic) are left black. The box is exact, so mars.py can map it by lon/lat.
import sys, os, subprocess, concurrent.futures as cf
from PIL import Image
layer, z, ext = sys.argv[1], int(sys.argv[2]), sys.argv[3]
lon0, lon1, lat0, lat1 = map(float, sys.argv[4:8]); out = sys.argv[8]
ppd = 2 ** (z + 1) * 256 / 360.0                                  # pixels per degree at this zoom
x0, x1 = (lon0 + 180) * ppd, (lon1 + 180) * ppd; y0, y1 = (90 - lat1) * ppd, (90 - lat0) * ppd
c0, c1, r0, r1 = int(x0 // 256), int(x1 // 256), int(y0 // 256), int(y1 // 256)
d = f'tiles_{layer[:40]}_{z}'; os.makedirs(d, exist_ok=True)
U = f'https://trek.nasa.gov/tiles/Mars/EQ/{layer}/1.0.0/default/default028mm/{z}/{{r}}/{{c}}.{ext}'
def get(rc):
    r, c = rc; f = f'{d}/{r}_{c}.{ext}'
    if not os.path.exists(f):
        p = subprocess.run(['curl', '-s', '--retry', '3', '-w', '%{http_code}', '-o', f + '.part', U.format(r=r, c=c)], capture_output=True, text=True)
        if p.stdout.strip() == '200': os.replace(f + '.part', f)
        else:
            open(f, 'wb').close()                                        # empty = not served here
            if os.path.exists(f + '.part'): os.remove(f + '.part')
    return f
jobs = [(r, c) for r in range(r0, r1 + 1) for c in range(c0, c1 + 1)]
with cf.ThreadPoolExecutor(16) as ex: list(ex.map(get, jobs))
mode = 'RGB' if ext == 'jpg' else 'RGBA'
im = Image.new(mode, ((c1 - c0 + 1) * 256, (r1 - r0 + 1) * 256))
miss = 0
for r, c in jobs:
    f = f'{d}/{r}_{c}.{ext}'
    if os.path.getsize(f) == 0: miss += 1; continue
    im.paste(Image.open(f).convert(mode), ((c - c0) * 256, (r - r0) * 256))
box = (round(x0 - c0 * 256), round(y0 - r0 * 256), round(x1 - c0 * 256), round(y1 - r0 * 256))
im = im.crop(box); im.save(out, quality=94) if ext == 'jpg' else im.save(out)
print(out, im.size, f'{len(jobs)} tiles, {miss} not served')
