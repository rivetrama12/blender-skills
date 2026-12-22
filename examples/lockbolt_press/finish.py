"""Synthesise the factory sound (synced to the choreography in forge.py), then grade + cut + encode.
usage: python finish.py FRAMES_DIR OUT.mp4 [--cold] [--section] [--collar]   (needs numpy, scipy, ffmpeg)
--section inserts the cutaway (section.py frames in s7/, labels.py overlays in s7lab/) between the pressing and the kick-out"""
import numpy as np, subprocess, sys, os
from scipy.signal import butter, sosfilt
from scipy.io import wavfile
SR=48000; FPS=24; COLD='--cold' in sys.argv; CLR='--collar' in sys.argv; COLD=COLD or CLR; SEC='--section' in sys.argv or CLR; LEN=[(1,72),(2,100),(3,78),(4,108 if COLD else 120)]+([(7,696 if CLR else 648)] if SEC else [])+[(5,84),(6,168 if CLR else 84)]
ST7=(0,120,204,264,384,456,576) if CLR else (0,108,192,252,360,444,552); E7=dict(seat=170,app=212,hit=248,f1=(264,378),f2=(390,448),dec=578,ret=582,kick=640) if CLR else dict(seat=145,app=194,hit=230,f1=(258,352),f2=(364,436),dec=550,ret=553,kick=600); st={};t=0
for s,n in LEN: st[s]=t/FPS; t+=n
DUR=t/FPS; T=np.arange(int(DUR*SR))/SR; g=np.random.default_rng(1); out=np.zeros((len(T),2))
def bp(x,lo,hi,o=2): return sosfilt(butter(o,[lo,min(hi,SR/2.1)],'band',fs=SR,output='sos'),x)
def noise(d): return g.normal(size=int(d*SR))
def at(shot,frame): return st[shot]+frame/FPS
def put(x,t0,vol=1.,pan=0.):
    i=int(t0*SR); x=x[:max(0,len(out)-i)]; out[i:i+len(x),0]+=x*vol*min(1,1-pan); out[i:i+len(x),1]+=x*vol*min(1,1+pan)
def env(n,a,d): t=np.arange(n)/SR; return np.minimum(1,t/a)*np.exp(-t/d)
def fade(x,a=.05,b=.1): n=len(x); a=int(a*SR); b=int(b*SR); x=x.copy(); x[:a]*=np.linspace(0,1,a); x[n-b:]*=np.linspace(1,0,b); return x
def norm(x): return x/np.abs(x).max()
def clang(f,d,parts=9,seed=0):
    r=np.random.default_rng(seed); t=np.arange(int(d*3*SR))/SR; return norm(sum(np.sin(2*np.pi*f*q*t+r.uniform(0,6))*np.exp(-t/(d/(1+.5*k)))/(1+.4*k) for k,q in enumerate(np.sort(r.uniform(1,7.5,parts)))))
# room tone + hydraulic pump, brighter in the wide shot, quieter over the finished parts
room=norm(bp(noise(DUR),40,420))*.10; pump=sum(a*np.sin(2*np.pi*f*T+.6*np.sin(2*np.pi*.23*T)) for f,a in((49.5,.5),(99,.35),(148.5,.18),(297,.12),(445.5,.07),(891,.025)))*(1+.12*bp(noise(DUR),2,14))
K=[(0,.45),(at(1,70),.5),(at(2,4),.9),(at(3,0),.7),(at(4,28),.8),(at(4,60),1.35),(at(4,95),1.3)]+([(at(7,6),.32),(at(7,E7['hit']+20),.34),(at(7,E7['f2'][1]),.75),(at(7,E7['dec']-5),.6),(at(7,E7['dec']+20),.32),(at(7,640),.34)] if SEC else [])+[(at(5,30),.75),(at(6,0),.7),(at(6,20),.35),(DUR,.3)]; lev=np.interp(T,*zip(*K)); put((room+pump*.055)*lev,0)
put(norm(bp(noise(DUR),200,2500))*.018,0,1,.3); put(norm(bp(noise(DUR),200,2500))*.018,0,1,-.3)
for t0,f,p in((3.6,420,-.7),(6.1,310,.8),(9.3,520,-.8),(19.6,380,.7),(21.2,300,-.6)): put(clang(f,.35,7,int(f)),t0,.022,p)   # distant work
# 1 induction whine rising with heat
if COLD:   # oil stream trickling onto the blank: many short rising 'bloop' resonances over a soft splash bed
    x=np.zeros(int(2.7*SR))
    for _ in range(230):
        i=int(g.uniform(0,2.45)*SR); m=int(g.uniform(.008,.035)*SR); tt=np.arange(m)/SR; x[i:i+m]+=np.sin(2*np.pi*(g.uniform(500,2600)*tt+g.uniform(4e3,2e4)*tt**2))*np.exp(-tt*g.uniform(90,260))*g.uniform(.1,1)
    put(fade(norm(x),.05,.3),at(1,8),.10); put(fade(norm(bp(noise(2.5),900,5000)),.2,.4),at(1,8),.022); put(clang(1500,.03,6,31),at(1,6),.07)
n=int(3.05*SR); t=np.arange(n)/SR; f=np.interp(t,[0,3],[2050,2320]); w=np.sin(2*np.pi*np.cumsum(f)/SR)*(1+.35*np.sin(2*np.pi*100*t)); hv=0. if COLD else 1.; put(fade(w+.35*np.sin(2*np.pi*100*t)*2,.4,.12),0,.03*hv); put(fade(norm(bp(noise(3),2500,7000)),.5,.2),0,.012*hv)
# 2 press opening + robot servo
x=noise(1.95); put(fade(norm(bp(x,300,2600))*np.hanning(len(x)),.02,.1),at(2,0),.13); 
n=int(3.1*SR); t=np.arange(n)/SR; sp=np.sin(np.pi*np.clip(t/3.1,0,1))**.7; put(np.sin(2*np.pi*np.cumsum(240+520*sp)/SR+1.2*np.sin(2*np.pi*np.cumsum(90+160*sp)/SR))*sp,at(2,6),.035,-.35)
# 3 billet seats, gripper opens, servo leaves
put(clang(900,.09,8,3),at(3,33),.20); put(norm(noise(.05))*env(int(.05*SR),.001,.01),at(3,33),.10); put(norm(bp(noise(.3),2500,11000))*env(int(.3*SR),.004,.07),at(3,38),.13); put(clang(1900,.03,6,5),at(3,44),.08)
n=int(1.1*SR); t=np.arange(n)/SR; sp=np.sin(np.pi*t/1.1); put(np.sin(2*np.pi*np.cumsum(260+480*sp)/SR)*sp,at(3,46),.03,-.4)
# 4 approach hiss, impact, upsetting groan, die-fill thump
n=int(1.25*SR); put(norm(bp(noise(1.25),500,4200))*np.linspace(.1,1,n)**2,at(4,0),.12)
ti=at(4,30); t=np.arange(int(1.2*SR))/SR; put(np.sin(2*np.pi*(46*t+16*(1-np.exp(-t*18))/3))*np.exp(-t/.28),ti,.65); put(clang(210,.5,12,8),ti,.30); put(norm(bp(noise(.2),800,9000))*env(int(.2*SR),.001,.035),ti,.35)
n=int(2.75*SR); t=np.arange(n)/SR; put(fade(norm(bp(noise(2.75),60,300))*(.5+.5*t/2.75)+.5*np.sin(2*np.pi*np.cumsum(58+22*t/2.75)/SR)+.18*np.sin(2*np.pi*np.cumsum(620+240*t/2.75+18*np.sin(2*np.pi*5*t))/SR)*(t/2.75)**2,.1,.25),ti+.05,.20)
crk=np.zeros(int(3.2*SR)); 
for _ in range(260): i=int(min(.999,g.beta(1,2.2))*(len(crk)-900)); crk[i:i+700]+=g.normal(size=700)*np.exp(-np.arange(700)/g.uniform(30,160))*g.uniform(.2,1)
put(norm(bp(crk,1800,14000)),ti,.035 if COLD else .16); put(norm(bp(noise(3.6),3000,12000))*env(int(3.6*SR),.15,1.4),ti,.012 if COLD else .09)                     # crackle + lube sizzle
if COLD:   # cold steel is far stiffer: loaded frame creaks, pump labours
    for q in (8,19,33,46,55): n=int(.35*SR); t=np.arange(n)/SR; f0=g.uniform(170,330); put(norm(np.sign(np.sin(2*np.pi*np.cumsum(38+20*t)/SR))*np.sin(2*np.pi*f0*t)+.5*np.sin(2*np.pi*f0*2.7*t))*np.hanning(n),at(4,30+q),.045,g.uniform(-.4,.4))
tc=at(4,92); t=np.arange(int(.9*SR))/SR; put(np.sin(2*np.pi*41*t)*np.exp(-t/.2),tc,.5); put(clang(160,.3,10,9),tc,.13)
# 5 decompression, return stroke, ejector
put(norm(bp(noise(1.),1500,12000))*env(SR,.005,.24),at(5,0),.30); x=noise(2.2); put(norm(bp(x,300,2400))*np.hanning(len(x)),at(5,2),.13); put(clang(520,.12,8,12),at(5,33),.13); put(norm(bp(noise(.9),200,1500))*np.hanning(int(.9*SR)),at(5,34),.08); put(norm(bp(noise(3.2),4000,12000))*env(int(3.2*SR),.05,1.2),at(5,4),.004 if COLD else .035)
if SEC:   # cutaway: same events, drier and quieter, timed to section.py
    put(clang(900,.09,8,3),at(7,E7['seat']),.13); put(norm(noise(.05))*env(int(.05*SR),.001,.01),at(7,E7['seat']),.05)
    n=int(1.5*SR); put(norm(bp(noise(1.5),400,3500))*np.linspace(.1,1,n)**2*fade(np.ones(n),.05,.05),at(7,E7['app']),.05)
    t=np.arange(int(1.2*SR))/SR; put(np.sin(2*np.pi*(50*t+14*(1-np.exp(-t*18))/3))*np.exp(-t/.22),at(7,E7['hit']),.34); put(clang(230,.35,12,8),at(7,E7['hit']),.13)
    for a,b,v,p in((*E7['f1'],.09,.5),(*E7['f2'],.15,2.)):      # metal flowing: rising groan while the die is moving
        d=(b-a)/FPS; n=int(d*SR); t=np.arange(n)/SR; u=t/d; put(fade((norm(bp(noise(d+.01)[:n],60,300))+.5*np.sin(2*np.pi*np.cumsum(56+26*u)/SR)+.18*np.sin(2*np.pi*np.cumsum(600+260*u)/SR)*u**2)*(.35+.65*u**p),.15,.2),at(7,a),v)
    t=np.arange(int(.9*SR))/SR; put(np.sin(2*np.pi*41*t)*np.exp(-t/.2),at(7,E7['f2'][1]),.32); put(clang(160,.3,10,9),at(7,E7['f2'][1]),.08)
    put(norm(bp(noise(1.),1500,12000))*env(SR,.005,.2),at(7,E7['dec']),.13); x=noise(1.8); put(norm(bp(x,300,2400))*np.hanning(len(x)),at(7,E7['ret']),.07); put(clang(520,.12,8,12),at(7,E7['kick']),.09); put(norm(bp(noise(1.4),200,1500))*np.hanning(int(1.4*SR)),at(7,E7['kick']+1),.05)
    for q in ST7: put(clang(1250,.05,4,44),at(7,q),.022)      # soft tick on each new step
if CLR: put(clang(1100,.07,7,14),at(3,66),.10)      # slug drops onto the kick-out pin
# 6 finished parts : light pin-on-steel ring
put(clang(2350,.35,8,21),at(6,3),.10,.2); put(clang(2900,.25,8,22),at(6,8),.05,.3)
for d,a in((.031,.18),(.047,.14),(.083,.10),(.131,.07),(.19,.045)):      # hall reflections
    k=int(d*SR); out[k:]+=out[:-k][:,::-1]*a
out=np.tanh(out*1.25)*.86; out[:int(.25*SR)]*=np.linspace(0,1,int(.25*SR))[:,None]; k=int(.8*SR); out[-k:]*=np.linspace(1,0,k)[:,None]
F,O=sys.argv[1:3]; os.makedirs(F,exist_ok=True); wavfile.write(f'{F}/audio.wav',SR,(out*32767).astype('i2'))
if '--audio' in sys.argv: sys.exit()
a=['ffmpeg','-v','error','-y']; 
for s,_ in LEN: a+=['-framerate','24','-i',f'{F}/s{s}/%04d.png']
a+=['-i',f'{F}/audio.wav']; NS=len(LEN)
if SEC: a+=['-framerate','24','-i',f'{F}/s7lab/%04d.png']
if CLR: a+=['-framerate','24','-i',f'{F}/s6lab/%04d.png']
fc=''
for i,(s,_) in enumerate(LEN):    # scale to 1080p, light temporal clean-up, bloom (halation) on the hot metal, contrast, vignette, grain
    if s==7:      # clean diagram look: no bloom or vignette, labels added after scaling so they stay sharp
        fc+=(f'[{NS+1}]format=yuva444p,setsar=1[lab];[{i}]scale=1920:1080:flags=lanczos:out_color_matrix=bt709:out_range=tv,format=yuv444p,setsar=1,hqdn3d=1:1:2:2,unsharp=5:5:0.4[c{i}];[c{i}][lab]overlay=format=yuv444:shortest=1,fade=in:0:8,fade=out:{dict(LEN)[7]-8}:8,format=yuv420p[v{i}];'); continue
    b={1:.30,2:.12,3:.30,4:.34,5:.30,6:.08}[s]*(.35 if COLD and s!=6 else 1); sat={6:.9,2:1.02}.get(s,1.0 if COLD else 1.06)
    fc+=(f'[{i}]scale=1920:1080:flags=lanczos:out_color_matrix=bt709,format=yuv444p10le,setsar=1,hqdn3d=1.2:1.2:1.2:1.2,unsharp=5:5:0.55,scale=in_color_matrix=bt709,format=gbrp,split[a{i}][h{i}];[h{i}]curves=all=\'0/0 0.55/0 0.85/0.6 1/1\',scale=480:270,gblur=sigma=11,scale=1920:1080,format=gbrp[g{i}];'
         f'[a{i}][g{i}]blend=all_mode=screen:all_opacity={b},scale=out_color_matrix=bt709:out_range=tv,format=yuv444p,eq=contrast=1.03:brightness=0.01:saturation={sat},vignette=PI/6,noise=alls=3:allf=t,format=yuv420p[{"n" if CLR and s==6 else "v"}{i}];')
    if CLR and s==6: fc+=f'[{NS+2}]format=yuva444p,setsar=1[lab6];[n{i}][lab6]overlay=format=yuv420:shortest=1,format=yuv420p[v{i}];'
fc+=''.join(f'[v{i}]' for i in range(NS))+f'concat=n={NS}:v=1:a=0,fade=in:0:8,fade=out:st={DUR-.7}:d=0.7[v]'
subprocess.run(a+['-filter_complex',fc,'-map','[v]','-map',f'{NS}:a','-c:v','libx264','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-color_range','tv','-crf','20','-maxrate','24M','-bufsize','48M','-preset','medium','-c:a','aac','-b:a','192k','-movflags','+faststart','-shortest',O],check=True); print('ok',O,round(DUR,2),'s')
