import numpy as np, soundfile as sf, subprocess, sys, json
SR=44100; D=17.0
N=int(SR*D); L=np.zeros(N); Rr=np.zeros(N)
rng=np.random.default_rng(7)
def add(sig,t,pan=0.0,g=1.0):
    i=int(t*SR); n=min(len(sig),N-i)
    if n<=0:return
    L[i:i+n]+=sig[:n]*g*(1-max(0,pan)); Rr[i:i+n]+=sig[:n]*g*(1+min(0,pan))
def env(n,a=.005,r=.2):
    t=np.arange(n)/SR; return np.minimum(t/a,1)*np.exp(-t/r)
def lp(x,fc):
    a=np.exp(-2*np.pi*fc/SR); y=np.zeros_like(x); s=0
    for i in range(len(x)): s=(1-a)*x[i]+a*s; y[i]=s
    return y
def whoosh(dur=.7,f0=300,f1=6000,up=True):
    n=int(dur*SR); nz=rng.standard_normal(n); t=np.linspace(0,1,n)
    f=f0*(f1/f0)**(t if up else 1-t)
    out=np.zeros(n); y=0; 
    # swept one-pole lowpass noise
    a=np.exp(-2*np.pi*f/SR); s=0
    for i in range(n): s=(1-a[i])*nz[i]+a[i]*s; out[i]=s
    out=nz*0.35+ (nz-out)*0.9 if False else out*3
    e=np.sin(np.pi*t)**1.5; return out*e*0.5
def hit(f=55,dur=.55):
    n=int(dur*SR); t=np.arange(n)/SR
    fr=f+90*np.exp(-t*22); ph=2*np.pi*np.cumsum(fr)/SR
    return (np.sin(ph)*np.exp(-t*7)+0.25*np.sin(2*ph)*np.exp(-t*12))*0.9
def pop(f=900,dur=.14):
    n=int(dur*SR); t=np.arange(n)/SR
    ph=2*np.pi*np.cumsum(f*np.exp(-t*18)+180)/SR
    return np.sin(ph)*np.exp(-t*30)*0.6
def tick(dur=.12):
    n=int(dur*SR); nz=rng.standard_normal(n); step=24
    nz=np.repeat(nz[::step],step)[:n]; t=np.arange(n)/SR
    return nz*np.exp(-t*38)*0.28*np.sign(np.sin(2*np.pi*1800*t))
def boom(): 
    n=int(1.6*SR); t=np.arange(n)/SR
    return (np.sin(2*np.pi*42*t*(1+.4*np.exp(-t*5)))*np.exp(-t*2.3)*0.9)
beats=[(.6,'big'),(1.74,'big'),(3.92,'big'),(4.78,'big'),(5.98,'big'),(7.38,'big'),(8.6,'big'),(10.12,'big'),(11.18,'big'),(13.48,'hit')]
for k,(t,kind) in enumerate(beats):
    add(whoosh(.35,800,7000,True),t-.28,pan=(-.3 if k%2 else .3),g=.55)
    add(tick(),t,g=1.0)
    add(hit(60 if kind=='big' else 48),t,g=.75 if kind=='big' else 1.0)
    if k>=2 and k<9: add(pop(700+60*k),t+.14,pan=(.45 if k%2 else -.45),g=.9)
for t in (8.25,12.45): add(whoosh(.7,200,9000,True),t-.05,g=1.0)
add(whoosh(.5,400,5000,True),0.0,g=.5)
add(whoosh(.8,150,6000,True),14.75,g=.9); add(boom(),15.25,g=1.0)
add(tick(),.0,g=.6)
sfx=np.stack([L,Rr],1)
# soften and set level (~ -20 dBFS peaks under voice)
sfx=sfx/ (np.abs(sfx).max()+1e-9)*0.45
# voice = original audio of the clip, untouched
v,vsr=sf.read(sys.argv[1],dtype='float32')
if v.ndim==1: v=np.stack([v,v],1)
from math import gcd
if vsr!=SR:
    n=int(len(v)*SR/vsr); idx=np.linspace(0,len(v)-1,n); v=np.stack([np.interp(idx,np.arange(len(v)),v[:,c]) for c in (0,1)],1)
vo=np.zeros((N,2),dtype='float32'); vo[:min(len(v),N)]=v[:N]
# duck sfx under voice
env_v=np.abs(vo.mean(1)); k=int(.05*SR); env_s=np.convolve(env_v,np.ones(k)/k,'same'); env_s=np.minimum(1,env_s/0.08)
duck=1-0.45*env_s
mix=vo*1.0+sfx*duck[:,None]*0.55
mix=np.clip(mix,-1,1)
sf.write(sys.argv[2],mix,SR)
print('ok',len(mix)/SR)
