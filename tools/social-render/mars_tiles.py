# Stitches NASA Mars Trek (trek.nasa.gov) equirectangular WMTS tiles into one texture for mars.py.
# Usage: python3 mars_tiles.py <layer> <zoom> <jpg|png> <out>   (zoom z = 2^z rows x 2^(z+1) columns of 256 px tiles)
import sys, os, subprocess, concurrent.futures as cf
from PIL import Image
layer, z, ext, out = sys.argv[1], int(sys.argv[2]), sys.argv[3], sys.argv[4]
R, C = 2**z, 2**(z+1); d = f'tiles_{z}_{ext}'; os.makedirs(d, exist_ok=True)
U = f'https://trek.nasa.gov/tiles/Mars/EQ/{layer}/1.0.0/default/default028mm/{z}/{{r}}/{{c}}.{ext}'
def get(rc):
    r, c = rc; f = f'{d}/{r}_{c}.{ext}'
    if not os.path.exists(f) or os.path.getsize(f) == 0:
        subprocess.run(['curl', '-sf', '--retry', '3', '-o', f, U.format(r=r, c=c)], check=True)
    return f
with cf.ThreadPoolExecutor(16) as ex: list(ex.map(get, [(r, c) for r in range(R) for c in range(C)]))
im = Image.new('RGB' if ext == 'jpg' else 'L', (C * 256, R * 256))
for r in range(R):
    for c in range(C):
        t = Image.open(f'{d}/{r}_{c}.{ext}'); im.paste(t.convert(im.mode), (c * 256, r * 256))
im.save(out, quality=94) if ext == 'jpg' else im.save(out); print(out, im.size)
