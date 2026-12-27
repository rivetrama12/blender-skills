"""Sound + grade + cut for the full-route film.  usage: python route_finish.py ROUTE_DIR COLD_DIR ROLL_DIR OUT.mp4 [--audio]
ROUTE_DIR: frames of route.py + route_labels.py; COLD_DIR: forge.py --cold shots 2, 4; ROLL_DIR: roll.py shots 3, 4. Needs numpy, scipy, ffmpeg. All sound is synthesised.
collar film: python route_finish.py ROUTE_DIR PRESS_DIR CNC_DIR OUT.mp4 --collar [--audio]   (PRESS_DIR shots 2, 4, 7; CNC_DIR shots 3, 4)"""
import numpy as np, subprocess, sys, os
from scipy.signal import butter, sosfilt
from scipy.io import wavfile
HERE=os.path.dirname(os.path.abspath(__file__)); D,CD_,RD,O=sys.argv[1:5]; FPS=24; CLR='--collar' in sys.argv
_s=open(f'{HERE}/route_labels.py').read(); exec(_s[_s.index('ROLLF='):_s.index("if __name__==")])
SR=48000; st={}; t=0
for s,n,_ in SEQ: st[s]=t/FPS; t+=n
DUR=t/FPS; N=int(DUR*SR); T=np.arange(N)/SR; g=np.random.default_rng(2); out=np.zeros((N,2))
_r=open(f'{HERE}/roll_finish.py').read(); exec(_r[_r.index('def at('):_r.index('# hall and machine hum')]); exec(_r[_r.index('def rumble('):_r.index('rumble(at(3,12)')]); exec(_r[_r.index('def slide('):_r.index('slide(at(3,0)-.5')])
def rf(f): return at('rollsec',ROLLF.index(f))          # time of an original rolling-cutaway frame
for p in(-.3,.3): put(norm(bp(noise(DUR),40,400)),0,.085,p)
hum=sum(a*np.sin(2*np.pi*f*T) for f,a in((49.5,.5),(99,.4),(148.5,.15),(297,.1))); put(hum*lev((0,.8),(at('press',0),1.),*(((at('drill',0),1.),(at('furnace',0),.5)) if CLR else ((at('furnace',0),.5),(at('roll',0),1.))),(at('table',0),.35),(DUR,.25)),0,.035)
def thud(t0,v,f=62,d=.28):
    n=int(d*2*SR); t=np.arange(n)/SR; put(np.sin(2*np.pi*(f*t+18*(1-np.exp(-t*30))/30*3))*np.exp(-t/d*3.5),t0,v); x=noise(.10); put(norm(bp(x,300,3000))*env(.10,.001,.018),t0,v*.55)
# stage 1: feed rolls, stop click, shear, blank rolling down the chute
F0=5
for c in(0,1,2):
    b=c*60-F0
    if b+20>0 and b<118: servo(at('cut',max(0,b)),(20-max(0,-b))/24,150,190,.05,-.4)
    if c<2:
        put(clang(1500,.10,7,31),at('cut',b+19),.10,.2); q=at('cut',b+26); thud(q,.42); put(clang(420,.16,9,32),q,.20,.1); put(clang(980,.22,8,33+c),at('cut',b+33.5),.15,.1); x=noise(1.0); put(norm(bp(x,250,1700))*np.hanning(len(x))*(1+.6*np.sin(2*np.pi*13*np.arange(len(x))/SR)),at('cut',b+35),.08); put(clang(1250,.18,8,35+c),min(at('cut',b+58),at('cutsec',0)-.1),.13)
        x=norm(bp(noise(.5),2500,9000))*env(.5,.01,.12); put(x,at('cut',b+34),.05)
x=noise(2.2); put(norm(bp(x,500,2600))*np.hanning(len(x)),at('cutsec',6),.035); put(clang(1400,.12,7,31),at('cutsec',60),.09); slide(at('cutsec',84),1.1,.05); rumble(at('cutsec',112),at('cutsec',165),.10,((0,0),(.1,.3),(.95,1),(1,0))); thud(at('cutsec',165),.45); put(clang(420,.2,9,32),at('cutsec',165),.18); slide(at('cutsec',206),1.2,.05)
# stage 2: press
servo(at('press',4),2.0,220,520,.045,-.3); slide(at('press',0),1.4,.07)
b=at('head',30-HEADF[0]); slide(at('head',0),1.0,.09); put(clang(210,.14,8,51),b,.20); rumble(b,at('head',93-HEADF[0]),.26,((0,.1),(.4,.35),(.9,1),(.97,1),(1,.3))); thud(at('head',92-HEADF[0]),.30,48,.4)
h=lambda f:at('headsec',(f-96)/1.5)
if CLR: SF=lambda s,F,f: at(s,min(range(len(F)),key=lambda i:abs(F[i]-f))); h=lambda f:SF('coldsec',COLDF,{146:170,196:206,232:248,258:264,438:448,556:582,600:640}[f])
put(clang(1100,.14,8,3),h(146),.12); slide(h(196),1.0,.06); put(clang(210,.14,8,51),h(232),.12); rumble(h(258),h(438),.17,((0,.1),(.5,.4),(.9,1),(1,.4))); thud(h(438),.22,48,.4); slide(h(556),1.2,.06); slide(h(600),1.0,.04)
# stage 3: burner-free electric furnace: low roar, belt ticks
FE_=at('table' if CLR else 'roll',0)
w_=lev((0,0),(at('furnace',0)-.05,0),(at('furnace',0)+.3,1),(at('annsec',0),1),(at('annsec',0)+.4,.5),(FE_-.2,.45),(FE_+.05,0),(DUR,0))
for p in(-.4,.4): put(norm(bp(noise(DUR),70,520))*w_*(1+.25*np.interp(T,np.arange(0,DUR+1,.4),g.uniform(-1,1,len(np.arange(0,DUR+1,.4))))),0,.17,p)
put((np.sin(2*np.pi*100*T)+.5*np.sin(2*np.pi*200*T))*w_,0,.018)
q=at('furnace',0)+.2
while q<FE_-.3: put(clang(g.uniform(700,1500),.05,5,int(g.integers(9))),q,.045*g.uniform(.5,1)*(1 if q<at('annsec',0) else .5),g.uniform(-.4,.4)); q+=g.uniform(.28,.55)
# stage 4: rolling (pin) or CNC (collar)
if CLR:      # CNC: spindle, coolant, drilling, boring
    d_=lambda f:SF('cncsec',CNCF,f); X_=at('furnace',0); sp=lev((0,0),(at('drill',0)-.1,0),(at('drill',0)+.1,1),(at('cncsec',0),1),(at('cncsec',0)+.2,.4),(X_-.3,.3),(X_,0),(DUR,0)); ph=2*np.pi*48.3*T; put((np.sin(ph)*.6+.3*np.sin(3*ph+.3)+.22*np.sin(8*ph)+.10*np.sin(17*ph))*sp,0,.08)
    wet=lev((0,0),(at('drill',0)-.05,0),(at('drill',0)+.05,1),(at('cncsec',0)-.05,1),(at('cncsec',0)+.2,.1),(d_(190),.1),(d_(200),.3),(d_(350),.3),(d_(396),.1),(d_(478),.1),(d_(486),.26),(d_(556),.26),(d_(580),.05),(X_,0),(DUR,0))
    for p in(-.5,.5): put(norm(bp(noise(DUR),500,5200))*wet,0,.075,p)
    rumble(at('drill',42),at('cncsec',0)-.02,.24,((0,0),(.05,.6),(.9,1),(1,0))); rumble(d_(192),d_(344),.15,((0,0),(.05,.6),(.95,1),(1,0))); rumble(d_(482),d_(556),.08,((0,0),(.05,.7),(.95,1),(1,0)))
    for k in range(40): put(clang(g.uniform(2600,5200),.018,5,k),at('drill',46+k*1.2),.018*g.uniform(.3,1),g.uniform(-.2,.7)); put(clang(g.uniform(2600,5200),.015,5,90+k),d_(215+k*3.3),.007*g.uniform(.3,1),.3)
    put(clang(2700,.10,8,33),d_(346),.10,-.2); slide(d_(404),1.2,.05); slide(d_(570),1.2,.05)
else:
    sp=lev((0,0),(at('roll',0)-.1,0),(at('roll',0)+.1,1),(at('rollsec',0),1),(at('rollsec',0)+.2,.35),(at('table',0)-.3,.25),(at('table',0),0),(DUR,0)); ph=2*np.pi*31*T; put((np.sin(ph)*.6+.35*np.sin(3*ph+.3)+.25*np.sin(8*ph+.4*np.sin(ph/8))+.10*np.sin(17*ph))*sp,0,.08)
    wet=lev((0,0),(at('roll',0)-.05,0),(at('roll',0)+.05,1),(at('rollsec',0)-.05,1),(at('rollsec',0)+.2,.1),(rf(250),.22),(rf(546),.18),(at('table',0),0),(DUR,0))
    for p in(-.5,.5): put(norm(bp(noise(DUR),500,5200))*wet,0,.075,p)
    rumble(at('roll',12),at('rollsec',0)-.02,.30,((0,0),(.05,.35),(.8,1),(.96,1),(1,0))); rumble(rf(236),rf(548),.17,((0,0),(.02,.35),(.25,.45),(.65,1),(.95,.8),(1,0))); put(clang(160,.12,8,71),at('roll',14),.16); put(clang(190,.10,8,72),rf(236),.10); put(clang(170,.10,8,73),rf(312),.10); slide(rf(548),1.7,.05)
# stage chime and closing table
for s in(('cut','press','drill','furnace','table') if CLR else ('cut','press','furnace','roll','table')): put(clang(1250,.10,4,44),at(s,8),.030)
for k in range(4): put(clang(1650+130*k,.35,8,21+k),at('table',16+18*k),.07,(k-1.5)*.15)
for d,a in((.031,.16),(.047,.12),(.083,.09),(.131,.06)): k=int(d*SR); out[k:]+=out[:-k][:,::-1]*a
out=np.tanh(out*1.5)*.86; k=int(.25*SR); out[:k]*=np.linspace(0,1,k)[:,None]; k=int(.8*SR); out[-k:]*=np.linspace(1,0,k)[:,None]
wavfile.write(f'{D}/audio.wav',SR,(out*32767).astype('i2')); print('audio',round(DUR,2),'s')
if '--audio' in sys.argv: sys.exit()
SRC=dict(press=(f'{CD_}/s2',PRESSF),head=(f'{CD_}/s4',HEADF),**(dict(coldsec=(f'{CD_}/s7',COLDF),drill=(f'{RD}/s3',DRILLF),cncsec=(f'{RD}/s4',CNCF)) if CLR else {}),roll=(f'{RD}/s3',range(112)),rollsec=(f'{RD}/s4',ROLLF)); a=['ffmpeg','-v','error','-y']; dirs={}
for s,n,_ in SEQ:
    dirs[s]=f'{D}/{s}'
    if s in SRC:      # frames of the earlier films, renumbered through links
        q=f'{D}/seq_{s}'; os.makedirs(q,exist_ok=True); dirs[s]=q
        for i,f in enumerate(SRC[s][1]):
            l=f'{q}/{i:04d}.png'
            if os.path.lexists(l): os.unlink(l)
            os.symlink(os.path.abspath(f'{SRC[s][0]}/{f:04d}.png'),l)
    k=sum(os.path.exists(f'{dirs[s]}/{i:04d}.png') for i in range(n)); assert k==n,(s,k,n)
    a+=['-framerate','24','-i',f'{dirs[s]}/%04d.png']
for s,_,_ in SEQ: a+=['-framerate','24','-i',f'{D}/{s}lab/%04d.png']
a+=['-i',f'{D}/audio.wav']; NS=len(SEQ); fc=''
for i,(s,n,_) in enumerate(SEQ):
    lab=f'[{NS+i}]trim=end_frame={n},format=yuva444p,setsar=1[l{i}];'
    if s.endswith('sec'): fc+=lab+f'[{i}]trim=end_frame={n},scale=1920:1080:flags=lanczos:out_color_matrix=bt709:out_range=tv,format=yuv444p,setsar=1,hqdn3d=1:1:2:2,unsharp=5:5:0.4[c{i}];'
    else:
        sat={'table':.9}.get(s,1.); b=.05 if s in('press','table') else .10
        fc+=lab+(f'[{i}]trim=end_frame={n},scale=1920:1080:flags=lanczos:out_color_matrix=bt709,format=yuv444p10le,setsar=1,hqdn3d=1.2:1.2:1.2:1.2,unsharp=5:5:0.55,scale=in_color_matrix=bt709,format=gbrp,split[a{i}][h{i}];[h{i}]curves=all=\'0/0 0.55/0 0.85/0.6 1/1\',scale=480:270,gblur=sigma=11,scale=1920:1080,format=gbrp[g{i}];'
         f'[a{i}][g{i}]blend=all_mode=screen:all_opacity={b},scale=out_color_matrix=bt709:out_range=tv,format=yuv444p,eq=contrast=1.05:brightness=0.0:saturation={sat},vignette=PI/6,noise=alls=3:allf=t[c{i}];')
    fade=f',fade=in:0:8,fade=out:{n-8}:8' if s.endswith('sec') else ''
    fc+=f'[c{i}][l{i}]overlay=format=yuv444:shortest=1{fade},format=yuv420p[v{i}];'
fc+=''.join(f'[v{i}]' for i in range(NS))+f'concat=n={NS}:v=1:a=0,fade=in:0:8,fade=out:st={DUR-.7}:d=0.7[v]'
subprocess.run(a+['-filter_complex',fc,'-map','[v]','-map',f'{2*NS}:a','-c:v','libx264','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-color_range','tv','-crf','21','-maxrate','20M','-bufsize','40M','-preset','medium','-c:a','aac','-b:a','192k','-movflags','+faststart','-shortest',O],check=True); print('ok',O,round(DUR,2),'s')
