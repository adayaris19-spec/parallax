# Cloud mask from NASA Blue Marble (with clouds, earth_cl.jpg 8k), for whatif.py's shadow-only cloud deck.
# Cloud = bright and unsaturated in earth_cl; polar ice (bright in the cloud-free earth_nc.jpg) is taken out of the mask.
# Usage: python3 tools/social-render/clouds.py <tex dir>   -> writes clouds_mask.png and earth_surf.jpg there
import sys, os
import numpy as np
from PIL import Image
Image.MAX_IMAGE_PIXELS = None
d = sys.argv[1]
a = np.asarray(Image.open(os.path.join(d, 'earth_cl.jpg')).convert('RGB')).astype(np.float32) / 255
nc = np.asarray(Image.open(os.path.join(d, 'earth_nc.jpg')).convert('RGB').resize((a.shape[1], a.shape[0]), Image.BICUBIC)).astype(np.float32) / 255
mn, mx = a.min(2), a.max(2); sat = (mx - mn) / (mx + 1e-4)
m = (np.clip((mn - 0.28) / 0.4, 0, 1) * np.clip(1 - (sat - 0.12) / 0.25, 0, 1)) ** 0.9
k = np.clip(m * 1.4, 0, 1)[..., None]
Image.fromarray(((a * (1 - k) + nc * k) * 255).astype(np.uint8)).save(os.path.join(d, 'earth_surf.jpg'), quality=92)
ice = np.clip((nc.min(2) - 0.45) / 0.25, 0, 1)
Image.fromarray((np.clip(m - ice * 1.2, 0, 1) * 255).astype(np.uint8)).save(os.path.join(d, 'clouds_mask.png'))
