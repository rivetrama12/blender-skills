"""Join the pin and collar route films behind two title cards, without re-encoding the films.
usage: python join_films.py WORK_DIR PIN.mp4 PIN.wav PIN_STILL.png COLLAR.mp4 COLLAR.wav COLLAR_STILL.png OUT.mp4
The WAVs are the audio.wav files written by route_finish.py; sound is encoded once. Needs pillow, numpy, scipy, ffmpeg."""
import sys, os, subprocess
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
from scipy.io import wavfile
W,V1,A1,S1,V2,A2,S2,O=sys.argv[1:]; NF=72; SR=48000; os.makedirs(W,exist_ok=True)
def font(w,s): return ImageFont.truetype(f'/usr/share/fonts/opentype/inter/Inter-{w}.otf',s)
def card(n,still,part,title,line,steps):
    im=Image.open(still).convert('RGB').resize((1920,1080)).filter(ImageFilter.GaussianBlur(9)); im=Image.blend(im,Image.new('RGB',im.size,(8,12,18)),.72); d=ImageDraw.Draw(im)
    d.text((960,360),part,font=font('SemiBold',38),fill=(255,186,60),anchor='mm'); d.text((960,460),title,font=font('Bold',104),fill='white',anchor='mm'); d.line([(860,545),(1060,545)],fill=(255,186,60),width=4); d.text((960,600),line,font=font('Regular',38),fill=(205,214,224),anchor='mm'); d.text((960,672),steps,font=font('SemiBold',34),fill=(205,214,224),anchor='mm')
    im.save(f'{W}/card{n}.png'); p=f'{W}/card{n}.mp4'      # same encoder settings as route_finish.py, so the streams can be joined by copying
    subprocess.run(['ffmpeg','-v','error','-y','-loop','1','-framerate','24','-i',f'{W}/card{n}.png','-vf',f'scale=out_color_matrix=bt709:out_range=tv,format=yuv420p,setsar=1,fade=in:0:10,fade=out:{NF-10}:10','-frames:v',str(NF),'-c:v','libx264','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-color_range','tv','-crf','21','-maxrate','20M','-bufsize','40M','-preset','medium','-video_track_timescale','12288',p],check=True); return p
C=[card(1,S1,'PART 1 OF 2','The pin','7/8 in brazier-head lockbolt pin','Cut   \u2022   Cold forge   \u2022   Anneal   \u2022   Roll the grooves'),card(2,S2,'PART 2 OF 2','The collar','7/8 in flanged lockbolt collar','Cut   \u2022   Cold forge   \u2022   Drill out the slug   \u2022   Anneal')]
probe=lambda p,k: subprocess.run(['ffprobe','-v','error','-select_streams','v:0','-show_data_hash','md5','-show_entries',f'stream={k}','-of','csv=p=0',p],capture_output=True,text=True).stdout.strip()
P=[C[0],V1,C[1],V2]; X=[probe(p,'extradata_hash') for p in P]; assert len(set(X))==1,('encoder settings differ',X)
n=int(SR*NF/24); t=np.arange(n)/SR; tone=sum(a*np.sin(2*np.pi*f*t)*np.exp(-t/k) for f,a,k in((196,.5,1.),(294,.3,.8),(392,.2,.6),(98,.5,1.2)))*np.minimum(1,t/.02)*np.minimum(1,(3-t)/.3)*.10; tone=np.repeat((tone*32767).astype('i2')[:,None],2,1); au=[]
for a,v in((A1,V1),(A2,V2)):
    x=wavfile.read(a)[1]; m=int(probe(v,'nb_frames'))*SR//24; x=np.pad(x[:m],((0,max(0,m-len(x))),(0,0))); au+=[tone,x]      # sound length = picture length, so part 2 cannot drift
wavfile.write(f'{W}/all.wav',SR,np.concatenate(au)); open(f'{W}/list.txt','w').write(''.join(f"file '{os.path.abspath(p)}'\n" for p in P))
subprocess.run(['ffmpeg','-v','error','-y','-f','concat','-safe','0','-i',f'{W}/list.txt','-i',f'{W}/all.wav','-map','0:v','-map','1:a','-c:v','copy','-c:a','aac','-b:a','192k','-movflags','+faststart',O],check=True); print('ok',O)
