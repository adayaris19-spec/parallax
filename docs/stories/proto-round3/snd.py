import json, numpy as np, soundfile as sf
from scipy.signal import butter, sosfilt
SR=48000; rng=np.random.default_rng(3); import sys; NAME=sys.argv[1]; d=json.load(open(f'ev_{NAME}.json')); T=d['end']+1.0
out=np.zeros(int(T*SR))
def add(x,t):
  i=int(t*SR); j=min(len(out),i+len(x)); out[i:j]+=x[:j-i]
def tone(f,dur,g,typ='sine',at=0,f2=None):
  n=int((dur+.05)*SR); t=np.arange(n)/SR
  fr=f*np.ones(n) if not f2 else f*np.exp(np.log(f2/f)*np.clip(t/dur,0,1))
  ph=2*np.pi*np.cumsum(fr)/SR
  w=np.sin(ph) if typ=='sine' else (2/np.pi)*np.arcsin(np.sin(ph))
  e=np.where(t<.006,t/.006*g,g*np.exp(np.log(1e-4/g)*np.clip((t-.006)/(dur-.006),0,1)))
  return np.pad(w*e,(int(at*SR),0))
def noise(dur,g,f,q):
  n=int(dur*SR); x=rng.uniform(-1,1,n)*(1-np.arange(n)/n)**2
  bw=f/q; lo=max(20,f-bw/2); hi=min(SR/2-100,f+bw/2)
  return sosfilt(butter(2,[lo,hi],'band',fs=SR,output='sos'),x)*g*2.2
def mix(*xs):
  L=max(len(x) for x in xs); y=np.zeros(L)
  for x in xs: y[:len(x)]+=x
  return y
def fly(dur=1.5,g=.16,f0=350,f1=1800,q=.9):
  n=int(dur*SR); x=rng.uniform(-1,1,n)*np.sin(np.pi*np.arange(n)/n); y=np.zeros(n); B=48; L=n//B; w=np.hanning(2*L)
  for b in range(B):
    f=f0*(f1/f0)**(b/(B-1)); bw=f/q; lo=max(20,f-bw/2); hi=min(SR/2-100,f+bw/2)
    i0=max(0,b*L-L//2); seg=x[i0:i0+2*L]; ys=sosfilt(butter(2,[lo,hi],'band',fs=SR,output='sos'),seg)*w[:len(seg)]
    y[i0:i0+len(ys)]+=ys
  return y*g*1.6
S={'air':lambda:noise(.16,.22,3200,.8),'tick':lambda:tone(2600,.03,.05),
 'hit':lambda:mix(tone(587.3,1.1,.1),tone(880,.9,.055),tone(1174.7,.5,.022),tone(70,.28,.2,'sine',0,42)),
 'low':lambda:mix(tone(110,2.6,.085),tone(164.8,2.4,.05)),'fly':lambda:fly(),'rise':lambda:tone(330,.7,.05,'tri',0,990),'thud':lambda:mix(tone(98,.6,.16,'sine',0,55),noise(.25,.08,900,.7)),
 'draw':lambda:tone(320,.5,.04,'tri',0,960),'mark':lambda:mix(tone(1318.5,.35,.05),tone(1975.5,.25,.02)),
 'tog':lambda:mix(tone(1800,.025,.05),tone(2400,.025,.04,'sine',.05))}
for t,k in d['ev']: add(S[k](),t/1000)
# faint room tone so silence isn't dead: low A drone + air, ~-38 dB
n=len(out); t=np.arange(n)/SR
pad=(np.sin(2*np.pi*55*t)*.5+np.sin(2*np.pi*82.4*t)*.3+np.sin(2*np.pi*110*t+np.sin(2*np.pi*.07*t))*.2)*.012
pad+=sosfilt(butter(2,[300,1400],'band',fs=SR,output='sos'),rng.standard_normal(n))*.003
fade=np.clip(t/2.5,0,1)*np.clip((T-t)/1.5,0,1); out+=pad*fade
# small room reverb: a few taps
rev=np.zeros_like(out)
for dl,g in [(.031,.22),(.047,.18),(.071,.14),(.113,.1),(.167,.07)]: rev[int(dl*SR):]+=out[:-int(dl*SR)]*g
out=out+sosfilt(butter(2,3500,'low',fs=SR,output='sos'),rev)
out/=max(1,np.abs(out).max()/.9)
sf.write(f'mix_{NAME}.wav',np.stack([out,out],1),SR); print(round(T,2))
