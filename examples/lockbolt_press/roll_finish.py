"""Sound + grade + cut for the groove-rolling film.  usage: python roll_finish.py FRAMES_DIR OUT.mp4 [--audio]   (needs numpy, scipy, ffmpeg)
Order: 1 robot loads, 2 blank slides between the rolls, 3 rolling under oil, 4 cutaway, 5 rolls open, 6 table. Sound is synthesised and timed to roll.py."""
import numpy as np, subprocess, sys
from scipy.signal import butter, sosfilt
from scipy.io import wavfile
SR=48000; FPS=24; LEN=[(1,100),(2,84),(3,112),(4,640),(5,88),(6,150)]; st={}; t=0
for s,n in LEN: st[s]=t/FPS; t+=n
DUR=t/FPS; N=int(DUR*SR); T=np.arange(N)/SR; g=np.random.default_rng(2); out=np.zeros((N,2))
def at(s,f): return st[s]+f/FPS
def bp(x,lo,hi): return sosfilt(butter(2,[lo,hi],'band',fs=SR,output='sos'),x)
def noise(d): return g.normal(size=int(d*SR))
def norm(x): return x/np.abs(x).max()
def put(x,t0,vol,pan=0.):
    i=int(t0*SR); x=x[:max(0,N-i)]; out[i:i+len(x),0]+=x*vol*min(1,1-pan); out[i:i+len(x),1]+=x*vol*min(1,1+pan)
def env(d,a,k): t=np.arange(int(d*SR))/SR; return np.minimum(1,t/a)*np.exp(-t/k)
def clang(f,d,parts=8,seed=0): r=np.random.default_rng(seed); t=np.arange(int(d*3*SR))/SR; return norm(sum(np.sin(2*np.pi*f*q*t+r.uniform(0,6))*np.exp(-t/(d/(1+.5*k)))/(1+.4*k) for k,q in enumerate(np.sort(r.uniform(1,7.5,parts)))))
def lev(*K): return np.interp(T,*zip(*K))          # level curve over the whole film
def servo(t0,d,f0,df,v,pan=0.): n=int(d*SR); t=np.arange(n)/SR; sp=np.sin(np.pi*t/d)**.7; put(np.sin(2*np.pi*np.cumsum(f0+df*sp)/SR+1.2*np.sin(2*np.pi*np.cumsum(90+160*sp)/SR))*sp,t0,v,pan)
# hall and machine hum
for p in(-.3,.3): put(norm(bp(noise(DUR),40,400)),0,.085,p)
hum=sum(a*np.sin(2*np.pi*f*T) for f,a in((49.5,.5),(99,.4),(148.5,.15),(297,.1))); put(hum*lev((0,.6),(at(3,0),1.),(at(5,0),.8),(at(6,0),.35),(DUR,.25)),0,.035)
# spindles and gearbox: slow, heavy, always turning; hydraulic pump
sp=lev((0,.25),(at(3,0)-.1,.3),(at(3,0)+.1,1),(at(4,0)-.05,1),(at(4,0)+.2,.35),(at(5,0),.5),(at(5,30),.2),(DUR,.05)); f=lev((0,1),(at(5,0),1),(at(5,34),.55),(DUR,.55)); ph=2*np.pi*np.cumsum(31*f)/SR
put((np.sin(ph)*.6+.35*np.sin(3*ph+.3)+.25*np.sin(8*ph+.4*np.sin(ph/8))+.10*np.sin(17*ph))*sp,0,.08)
wet=lev((0,0),(at(3,0)-.05,0),(at(3,0)+.05,1),(at(4,0)-.05,1),(at(4,0)+.2,.05),(at(4,230),.06),(at(4,250),.22),(at(4,530),.22),(at(4,560),.05),(at(5,0),.12),(at(5,40),.03),(at(6,0),0),(DUR,0))
for p in(-.5,.5): x=norm(bp(noise(DUR),500,5200)); put(x*wet,0,.075,p)
# rolling: low rumble pressed at the pin's turning rate, growing with depth, no cutting hiss
def rumble(a,b,v,lv):
    d=b-a; n=int(d*SR); t=np.arange(n)/SR; e=np.interp(t/d,*zip(*lv)); am=1+.45*np.sin(2*np.pi*10*t)+.25*np.sin(2*np.pi*20*t+1); x=norm(bp(noise(d+.01)[:n],60,420))*am*.8+.30*np.sin(2*np.pi*92*t+.9*np.sin(2*np.pi*10*t))*am+.10*norm(bp(noise(d+.01)[:n],900,2600))*am; put(x*e,a,v)
rumble(at(3,12),at(4,0)-.02,.30,((0,0),(.05,.35),(.8,1),(.96,1),(1,0))); rumble(at(4,236),at(4,548),.17,((0,0),(.02,.35),(.25,.45),(.65,1),(.95,.8),(1,0)))
put(clang(160,.12,8,71),at(3,14),.16); put(clang(190,.10,8,72),at(4,236),.10); put(clang(170,.10,8,73),at(4,312),.10)
# robot, blank sliding on the blade, grippers
servo(at(1,2),3.3,240,520,.045,-.3); servo(at(2,2),1.3,220,280,.035,-.3); servo(at(2,51),1.1,260,480,.035,-.4)
x=noise(1.2); put(norm(bp(x,1500,5200))*np.hanning(len(x)),at(2,4),.05); put(clang(1150,.14,8,3),at(2,34),.16); put(norm(noise(.05))*env(.05,.001,.01),at(2,42),.10); put(norm(bp(noise(.3),2000,11000))*env(.3,.004,.07),at(2,42),.10)
# slides: closing and opening
def slide(t0,d,v): x=noise(d); put(norm(bp(x,120,900))*np.hanning(len(x)),t0,v); servo(t0,d,90,120,v*.5)
slide(at(3,0)-.5,.9,.08); slide(at(4,200),1.5,.05); slide(at(4,548),1.7,.05); slide(at(5,4),1.6,.09)
for q in(0,110,200,312,380,440,545): put(clang(1250,.05,4,44),at(4,q),.022)
for k in range(11): m=int(.05*SR); tt=np.arange(m)/SR; put(np.sin(2*np.pi*(g.uniform(500,1200)*tt+7e3*tt**2))*np.exp(-tt*110),at(5,24+k*5.6+g.uniform(0,3)),.04*g.uniform(.4,1),g.uniform(-.3,.3))      # oil drips
put(clang(1650,.40,8,21),at(6,4),.10,.2); put(clang(2050,.22,7,25),at(6,10),.05,-.2)
for d,a in((.031,.16),(.047,.12),(.083,.09),(.131,.06)): k=int(d*SR); out[k:]+=out[:-k][:,::-1]*a
out=np.tanh(out*1.5)*.86; k=int(.25*SR); out[:k]*=np.linspace(0,1,k)[:,None]; k=int(.8*SR); out[-k:]*=np.linspace(1,0,k)[:,None]
F,O=sys.argv[1:3]; wavfile.write(f'{F}/audio.wav',SR,(out*32767).astype('i2')); print('audio',round(DUR,2),'s')
if '--audio' in sys.argv: sys.exit()
a=['ffmpeg','-v','error','-y']
for s,_ in LEN: a+=['-framerate','24','-i',f'{F}/s{s}/%04d.png']
a+=['-i',f'{F}/audio.wav','-framerate','24','-i',f'{F}/s4lab/%04d.png','-framerate','24','-i',f'{F}/s6lab/%04d.png']; NS=len(LEN); fc=''
for i,(s,n) in enumerate(LEN):
    if s==4: fc+=(f'[{NS+1}]format=yuva444p,setsar=1[lab4];[{i}]scale=1920:1080:flags=lanczos:out_color_matrix=bt709:out_range=tv,format=yuv444p,setsar=1,hqdn3d=1:1:2:2,unsharp=5:5:0.4[c{i}];[c{i}][lab4]overlay=format=yuv444:shortest=1,fade=in:0:8,fade=out:{n-8}:8,format=yuv420p[v{i}];'); continue
    sat={6:.9,1:1.02}.get(s,1.); b=.05 if s in(1,6) else .10
    fc+=(f'[{i}]scale=1920:1080:flags=lanczos:out_color_matrix=bt709,format=yuv444p10le,setsar=1,hqdn3d=1.2:1.2:1.2:1.2,unsharp=5:5:0.55,scale=in_color_matrix=bt709,format=gbrp,split[a{i}][h{i}];[h{i}]curves=all=\'0/0 0.55/0 0.85/0.6 1/1\',scale=480:270,gblur=sigma=11,scale=1920:1080,format=gbrp[g{i}];'
         f'[a{i}][g{i}]blend=all_mode=screen:all_opacity={b},scale=out_color_matrix=bt709:out_range=tv,format=yuv444p,eq=contrast=1.05:brightness=0.0:saturation={sat},vignette=PI/6,noise=alls=3:allf=t,format=yuv420p[{"n" if s==6 else "v"}{i}];')
    if s==6: fc+=f'[{NS+2}]format=yuva444p,setsar=1[lab6];[n{i}][lab6]overlay=format=yuv420:shortest=1,format=yuv420p[v{i}];'
fc+=''.join(f'[v{i}]' for i in range(NS))+f'concat=n={NS}:v=1:a=0,fade=in:0:8,fade=out:st={DUR-.7}:d=0.7[v]'
subprocess.run(a+['-filter_complex',fc,'-map','[v]','-map',f'{NS}:a','-c:v','libx264','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-color_range','tv','-crf','20','-maxrate','24M','-bufsize','48M','-preset','medium','-c:a','aac','-b:a','192k','-movflags','+faststart','-shortest',O],check=True); print('ok',O,round(DUR,2),'s')
