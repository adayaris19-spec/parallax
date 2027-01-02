# Fetch the real Jezero ground for the Mars Reel (v3) from USGS Astrogeology's Mars 2020 landing-site data
# (public, free; plain GeoTIFFs on asc-pds-services S3, mosaic/mars2020_trn/). Only the needed windows are read, by HTTP range.
#   - HiRISE orthomosaic, 25 cm/px (JEZ_hirise_soc_006 ... first): 200 m x 200 m round the landing site -> h25.npy (uint8)
#   - HiRISE DTM, 1 m/px (JEZ_hirise_soc_006 DTM ... blend40): the same 200 m window -> h1dtm.npy (float32, metres)
#   - CTX DTM, 20 m/px (JEZ_ctx_B_soc_008 DTM): the whole file, about 30 km square -> ctxdtm.npy (float32, metres) + box
# Both are in Mars 2000 sphere equirectangular metres (R = 3396190 m, true scale at the equator), so lon = x / R, lat = y / R.
# Usage: python3 -I tools/social-render/mars_hirise.py <tex dir>     (needs: pip install rasterio)
import sys, math, json, os
import numpy as np, rasterio
from rasterio.windows import Window
TEX = sys.argv[1]
R = 3396190.0; LAT, LON = 18.4447, 77.4508                      # Perseverance's landing site (Octavia E. Butler Landing)
S3 = '/vsicurl/https://asc-pds-services.s3.us-west-2.amazonaws.com/mosaic/mars2020_trn/'
x, y = R * math.radians(LON), R * math.radians(LAT)
HALF = 100.0                                                    # metres each side
meta = {'lat': LAT, 'lon': LON, 'half_m': HALF}
for name, f, px in (('h25', 'HiRISE/JEZ_hirise_soc_006_orthoMosaic_25cm_Eqc_latTs0_lon0_first.tif', 0.25),
                    ('h1dtm', 'HiRISE/JEZ_hirise_soc_006_DTM_MOLAtopography_DeltaGeoid_1m_Eqc_latTs0_lon0_blend40.tif', 1.0)):
    s = rasterio.open(S3 + f); c, r = ~s.transform * (x, y); n = int(2 * HALF / px)
    a = s.read(1, window=Window(int(round(c - n / 2)), int(round(r - n / 2)), n, n))   # row 0 = north
    np.save(os.path.join(TEX, name + '.npy'), a); print(name, a.shape, a.dtype, float(a.min()), float(a.max()))
s = rasterio.open(S3 + 'CTX/JEZ_ctx_B_soc_008_DTM_MOLAtopography_DeltaGeoid_20m_Eqc_latTs0_lon0.tif')
a = s.read(1).astype(np.float32); a[a < -1e30] = np.nan; b = s.bounds
np.save(os.path.join(TEX, 'ctxdtm.npy'), a)
meta['ctxdtm_box'] = [math.degrees(b.left / R), math.degrees(b.right / R), math.degrees(b.bottom / R), math.degrees(b.top / R)]
print('ctxdtm', a.shape, np.nanmin(a), np.nanmax(a), meta['ctxdtm_box'])
json.dump(meta, open(os.path.join(TEX, 'hirise.json'), 'w'))
