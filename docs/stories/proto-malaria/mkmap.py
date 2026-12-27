from global_land_mask import globe
from matplotlib.path import Path
import numpy as np, json
L0,L1,A0,A1,S,PX=17,43,-14,8,0.25,22   # lon range, lat range, step, px per degree
rw=Path([(29.6,-1.05),(30.47,-1.06),(30.85,-1.6),(30.9,-2.35),(30.55,-2.4),(29.95,-2.84),(29.4,-2.8),(29.0,-2.75),(28.86,-2.4),(29.15,-1.7),(29.35,-1.5)])
land,red=[],[]
for la in np.arange(A1,A0-1e-9,-S):
  for lo in np.arange(L0,L1+1e-9,S):
    if globe.is_land(la,lo):
      x=round((lo-L0)*PX,1); y=round((A1-la)*PX,1)
      (red if rw.contains_point((lo,la)) else land).append((x,y))
W=(L1-L0)*PX; H=(A1-A0)*PX
d=lambda pts:''.join(f'M{x},{y}h0' for x,y in pts)
json.dump({'w':W,'h':H,'land':d(land),'red':d(red),'eq':(A1-0)*PX,'rw':[round((29.9-L0)*PX,1),round((A1+1.95)*PX,1)],'n':[len(land),len(red)]},open('mal/map.json','w'))
print(W,H,len(land),len(red))
