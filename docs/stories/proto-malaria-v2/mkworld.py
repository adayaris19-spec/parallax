from global_land_mask import globe
import numpy as np, json
L0,L1,A0,A1,S,K=-20,150,-40,45,0.5,2.4
pts=[]
for la in np.arange(A1,A0-1e-9,-S):
  for lo in np.arange(L0,L1+1e-9,S):
    if globe.is_land(la,lo): pts.append((round((lo-L0)*K,2),round((A1-la)*K,2)))
d=''.join(f'M{x} {y}h0' for x,y in pts)
json.dump({'d':d,'w':(L1-L0)*K,'h':(A1-A0)*K,'n':len(pts)},open('mal2/world.json','w')); print(len(pts),len(d))
