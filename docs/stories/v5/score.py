import numpy as np, soundfile as sf, json, sys
from scipy.signal import butter, sosfilt, resample_poly
SR=44100; rng=np.random.default_rng(7)
def m2f(m): return 440*2**((m-69)/12)
def env(n,a,r):
  e=np.ones(n); A=int(a*SR); R=int(r*SR); e[:A]=np.linspace(0,1,A) if A else 1; 
  if R: e[-R:]*=np.linspace(1,0,R)
  return e
def lp(x,f): return sosfilt(butter(2,f,'low',fs=SR,output='sos'),x)
def hp(x,f): return sosfilt(butter(2,f,'high',fs=SR,output='sos'),x)
def add(buf,x,t):
  i=int(t*SR); j=min(len(buf),i+len(x)); buf[i:j]+=x[:j-i]
def pad(notes,dur,amp=.05,bright=1800):
  n=int(dur*SR); t=np.arange(n)/SR; x=np.zeros(n)
  for m in notes:
    f=m2f(m)
    for d in (-.08,0,.08): x+=np.sin(2*np.pi*f*(1+d/100)*t)+.35*np.sin(2*np.pi*2*f*(1+d/100)*t)
  return lp(x,bright)*env(n,dur*.35,dur*.35)*amp/len(notes)
def pluck(m,dur=.9,amp=.12,dec=4.5):
  n=int(dur*SR); t=np.arange(n)/SR; f=m2f(m)
  return (np.sin(2*np.pi*f*t)+.3*np.sin(2*np.pi*2*f*t)+.1*np.sin(2*np.pi*3*f*t))*np.exp(-dec*t)*env(n,.004,.05)*amp
def piano(m,dur=3.5,amp=.16):
  n=int(dur*SR); t=np.arange(n)/SR; f=m2f(m); x=np.zeros(n)
  for k,(a,dk) in enumerate([(1,1.4),(.45,2.2),(.22,3.1),(.1,4.5),(.05,6)]):
    x+=a*np.sin(2*np.pi*f*(k+1)*(1+.0004*(k+1)**2)*t)*np.exp(-dk*t)
  return lp(x,5200)*env(n,.003,.3)*amp
def bassn(m,dur,amp=.13):
  n=int(dur*SR); t=np.arange(n)/SR; f=m2f(m)
  return lp(np.sin(2*np.pi*f*t)+.2*np.sin(2*np.pi*2*f*t),400)*env(n,.02,.15)*amp
def brush(amp=.035,dur=.18):
  n=int(dur*SR); return hp(rng.standard_normal(n),3500)*np.exp(-np.arange(n)/SR*28)*amp
def kick(amp=.22):
  n=int(.35*SR); t=np.arange(n)/SR; return np.sin(2*np.pi*(48+70*np.exp(-t*30))*t)*np.exp(-t*9)*amp
def pulse(m,dur,amp=.07):
  n=int(dur*SR); t=np.arange(n)/SR; f=m2f(m); saw=2*(t*f%1)-1
  return lp(saw,700)*np.exp(-t*9)*env(n,.003,.03)*amp

def desal(T):
  b=np.zeros(int((T+2)*SR)); beat=60/96; chords=[[60,64,67,71],[57,60,64,67],[53,57,60,64],[55,59,62,67]]  # Cmaj7 Am7 Fmaj7 G
  bars=int(T/(4*beat))+1
  for k in range(bars):
    c=chords[k%4]; t0=k*4*beat; add(b,pad(c,4*beat+1.2,.05+.012*min(k,4)),t0)
    if k>=1:
      for s in range(8): add(b,pluck(c[s%4]+12+(12 if s in(3,7) else 0),amp=.06+.012*min(k,4)),t0+s*beat/2)
    if k>=2: add(b,bassn(c[0]-24,2*beat),t0); add(b,bassn(c[0]-24+7,2*beat),t0+2*beat)
    if k>=2:
      for s in range(8): add(b,brush(.02+.015*(s%2)),t0+s*beat/2)
    if k>=4: add(b,kick(.13),t0); add(b,kick(.1),t0+2*beat)
  return b
def malaria(T):
  b=np.zeros(int((T+2)*SR)); beat=60/100; roots=[45,45,41,43]  # A A F G minor feel
  bars=int(T/(4*beat))+1
  for k in range(bars):
    r=roots[k%4]; t0=k*4*beat
    add(b,pad([r+12,r+15,r+19] if r!=41 else [53,57,60],4*beat+1.5,.05,900),t0)
    for s in range(8): add(b,pulse(r if s%4 else r-12+12,beat/2,.06+.01*(s%2)),t0+s*beat/2)
    if k>=1: add(b,kick(.12),t0)
    if k>=2:
      for s in (3,7): add(b,brush(.025,.08),t0+s*beat/2)
    if k%2==1: add(b,pluck(r+31,1.6,.035,2.2),t0+3*beat)
  return b
def lithium(T):
  b=np.zeros(int((T+4)*SR)); beat=60/68
  seq=[(0,[50,57,62]),(2,[69]),(4,[48,55,64]),(6,[67]),(7,[69]),(8,[46,53,62]),(10,[65]),(12,[45,52,61]),(14,[64]),(15,[62]),(16,[50,57,62,66])]
  # D minor: Dm, C, Bb, A, then D with F# (lift to the 'next' slide)
  for bt,ns in seq:
    for i,m in enumerate(ns): add(b,piano(m,4.5 if bt<16 else 6,.13 if m<60 else .10),bt*beat+i*.012)
  add(b,pad([62,66,69],T,.012,1200),0)
  return b

s=sys.argv[1]; L=json.load(open('v5/voicelen.json')); 
import re
html=open('v5/index.html').read(); a=html.index(f'{s}:'); nxt={'desal':'malaria:','malaria':'lithium:','lithium':'};'}[s]; blk=html[a:html.index(nxt,a+5)]
durs=[int(x)/1000 for x in re.findall(r'\{ d: (\d+)',blk)]; T=sum(durs)+.3
mus={'desal':desal,'malaria':malaria,'lithium':lithium}[s](T)[:int(T*SR)]
voice=np.zeros(len(mus))
if s in L:
  st=0
  for i,d in enumerate(durs):
    v,sr=sf.read(f'v5/{s}_{i}.wav'); v=resample_poly(v,SR,sr) if sr!=SR else v; add(voice,v*.95,st+.3); st+=d
  g=np.convolve(np.abs(voice)>.01,np.ones(int(.25*SR))/(.25*SR),'same'); duck=1-.45*np.clip(g*3,0,1)
  mus=mus*duck
mus=hp(mus,40)*env(len(mus),.6,1.4)
G={"desal":0.45,"malaria":1.4,"lithium":1.6}[s]; print("music rms",round((mus*G).std(),3),"voice rms",round(voice[voice!=0].std() if voice.any() else 0,3))
out=mus*G+voice; out/=max(1,np.abs(out).max()/.95)
sf.write(f'v5/mix_{s}.wav',np.stack([out,out],1),SR); print(s,round(T,2),durs)
