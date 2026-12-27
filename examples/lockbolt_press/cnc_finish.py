"""Sound + grade + cut for the CNC film.  usage: python cnc_finish.py FRAMES_DIR OUT.mp4 [--audio]   (needs numpy, scipy, ffmpeg)
Order: 1 robot loads, 2 collet grips, 3 drilling under coolant, 4 cutaway, 5 finished bore, 6 tray. Sound is synthesised and timed to cnc.py."""
import numpy as np, subprocess, sys
from scipy.signal import butter, sosfilt
from scipy.io import wavfile
SR=48000; FPS=24; LEN=[(1,100),(2,84),(3,96),(4,640),(5,84),(6,144)]; st={}; t=0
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
# spindle at 2,900 rpm (48.3 Hz) and coolant: full in the close-up, softer in the cutaway, winding down as shot 5 starts
sp=lev((0,0),(at(3,0)-.12,0),(at(3,0)+.05,1),(at(4,0)-.05,1),(at(4,0)+.15,.45),(at(4,630),.45),(at(5,0),.35),(at(5,30),0),(DUR,0)); f=48.3*lev((0,1),(at(5,0),1),(at(5,34),.12),(DUR,.12)); ph=2*np.pi*np.cumsum(f)/SR
put((np.sin(ph)*.5+.35*np.sin(6*ph+.3)+.22*np.sin(12*ph)+.12*np.sin(23*ph+np.sin(ph))+.07*np.sin(37*ph))*sp,0,.075)
wet=lev((0,0),(at(3,0)-.05,0),(at(3,0)+.05,1),(at(4,0)-.05,1),(at(4,0)+.2,.10),(at(4,180),.10),(at(4,196),.34),(at(4,350),.34),(at(4,400),.12),(at(4,470),.12),(at(4,482),.30),(at(4,556),.30),(at(4,580),.06),(at(5,0),.22),(at(5,40),.05),(at(6,0),0),(DUR,0))
for p in(-.5,.5): x=norm(bp(noise(DUR),900,9000)); m=1+.35*bp(noise(DUR),3,30)/.03*.03; put(x*m*wet,0,.12,p)
# cutting: hiss + chatter tones at insert load, rising as the slug thins
def cut(a,b,v,f0):
    d=b-a; n=int(d*SR); t=np.arange(n)/SR; u=t/d; e=np.minimum(1,t/.06)*np.minimum(1,(d-t)/.05); am=1+.5*np.sin(2*np.pi*48.3*t); x=norm(bp(noise(d+.01)[:n],1200,7000))*.6*am+.22*np.sin(2*np.pi*np.cumsum(f0*(1+.10*u))/SR+.8*np.sin(2*np.pi*48.3*t))*am+.10*np.sin(2*np.pi*np.cumsum(f0*2.76*(1+.08*u))/SR)*am; put(x*e,a,v,.05)
cut(at(3,42),at(4,0)-.02,.24,640); cut(at(4,192),at(4,344),.13,640); cut(at(4,482),at(4,556),.09,1450)
for k in range(46): put(clang(g.uniform(2600,5200),.018,5,k),at(3,48+k),.018*g.uniform(.3,1),g.uniform(-.2,.7))          # chips on sheet metal
for k in range(40): put(clang(g.uniform(2600,5200),.015,5,90+k),at(4,215+k*3.3),.007*g.uniform(.3,1),.3)
# robot, loading, clamping
servo(at(1,2),3.2,240,520,.045,-.3); servo(at(2,16),1.0,220,260,.03,-.3); servo(at(2,54),1.1,260,480,.035,-.4)
x=noise(1.2); put(norm(bp(x,300,2400))*np.hanning(len(x)),at(1,84),.03)
put(clang(820,.10,8,3),at(2,38),.20); put(norm(noise(.05))*env(.05,.001,.01),at(2,38),.10); put(clang(240,.16,10,8),at(2,43),.22); put(norm(bp(noise(.35),2000,11000))*env(.35,.004,.08),at(2,45),.13); put(clang(1900,.03,6,5),at(2,49),.07)
# spindle run-up under the end of the loading shot
n=int(.95*SR); u=np.linspace(0,1,n); put(np.sin(2*np.pi*np.cumsum(20+270*u**1.4)/SR)*u**1.5,at(3,0)-.95,.10)
# cutaway: disc breaks out and rings, soft tick at each step
put(clang(2700,.10,8,33),at(4,346),.10,-.2); put(clang(3100,.07,8,34),at(4,358),.06,-.2)
for q in(0,112,190,330,398,462,566): put(clang(1250,.05,4,44),at(4,q),.022)
for q in(120,404,434,570): x=noise(1.3); put(norm(bp(x,250,1700))*np.hanning(len(x)),at(4,q),.03,.3)
servo(at(5,3),2.2,180,240,.03,.4)
for k in range(13): m=int(.05*SR); tt=np.arange(m)/SR; put(np.sin(2*np.pi*(g.uniform(700,1700)*tt+9e3*tt**2))*np.exp(-tt*110),at(5,14+k*5.2+g.uniform(0,3)),.045*g.uniform(.4,1),g.uniform(-.3,.3))      # drips
put(clang(2350,.35,8,21),at(6,4),.10,.3); put(clang(3300,.12,7,25),at(6,9),.04,-.2)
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
