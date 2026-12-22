"""On-screen labels, dimensions, captions and load bar for the cutaway shot.
usage: python labels.py FRAMES_DIR [frame,frame,...]     reads s7.json, writes s7lab/%04d.png (1920x1080 RGBA). Needs pillow."""
import json, sys, os
from PIL import Image, ImageDraw, ImageFont
D=sys.argv[1]; J=json.load(open(f'{D}/s7.json')); F=J['frames']; ST=J['stages']; H0=J['H0']; d0=J['d']
FD='/usr/share/fonts/opentype/inter/'
def font(w,s):
    try: return ImageFont.truetype(f'{FD}Inter-{w}.otf',s)
    except OSError: return ImageFont.truetype('DejaVuSans-Bold.ttf' if 'Bold' in w else 'DejaVuSans.ttf',s)
f_l,f_s,f_t,f_b,f_n,f_h,f_d=font('SemiBold',32),font('Regular',24),font('Bold',44),font('Regular',31),font('Bold',30),font('SemiBold',26),font('SemiBold',30)
W=(255,255,255); G=(196,206,216); AM=(255,186,60); BL=(120,190,255); TE=(90,225,200); RG=(200,205,212)
def sm(x): x=min(1,max(0,x)); return x*x*(3-2*x)
CAP=[('The tools','Both dies are shown cut in half. The holding die supports the shank and the heading die shapes the head.'),
 ('The blank seats','The oiled blank drops in and rests on the kick-out pin. %.0f mm stays above the die to become the head.'%H0),
 ('First contact','The heading die comes down and its cavity centres the blank. The steel is at room temperature.'),
 ('Upsetting','The steel gets shorter and wider. The holding die keeps the shank straight, so only the top spreads.'),
 ('The cavity fills','Steel flows out to the rim and takes the shape of the dome. The load climbs steeply as the last corners fill.'),
 ('Head formed','The grain lines bend from the shank into the head without being cut. This helps make a forged head strong.'),
 ('Kick-out','The heading die lifts, then the pin pushes the headed lockbolt blank up and out of the holding die.')]
# text, sub-text, colour, anchor, text x (edge nearest the part), text y, side, first frame, last frame
LAB=[('Heading die','shapes the head',BL,'heading',560,250,'L',8,112),('Dome cavity','40 mm across',BL,'cavity',1330,200,'R',22,112),('Blank','22 mm steel bar, not heated',W,'blank',1330,390,'R',36,112),
 ('Holding die','supports the shank',TE,'holding',560,610,'L',50,186),('Stress ring','squeezes the die to help stop cracks',RG,'ring',1330,600,'R',64,186),('Kick-out pin','backs the blank, then ejects it',AM,'pin',1330,790,'R',78,186),
 ('Lines on the steel','drawn on to show how it moves',W,'blank',1330,390,'R',122,190),
 ('Heading die','moving down',BL,'heading',420,200,'L',206,252),('Holding die','fixed',TE,'holding',420,800,'L',206,252),
 ('Steel bulges here','free to spread',W,'wR',1420,400,'R',268,352),('Shank stays 22 mm','held by the bore',TE,'shankR',1420,800,'R',282,360),
 ('Last corner to fill','the rim fills at peak load',AM,'rim',1420,430,'R',372,440),
 ('Unbroken grain flow','lines turn from shank into head',AM,'grain',1420,430,'R',462,544),
 ('Kick-out pin','pushes up',AM,'pin',1330,790,'R',600,700),('Finished head','40 mm wide, 14 mm high',W,'headR',1330,330,'R',588,700)]
def rnd(x,y): return (x*2,y*2)
def text(dr,xy,t,f,col,a,anchor='la'):
    x,y=xy; dr.text((x+2,y+2),t,font=f,fill=(0,0,0,int(170*a)),anchor=anchor); dr.text((x,y),t,font=f,fill=(*col,int(255*a)),anchor=anchor)
def label(dr,L,p,a):
    t,sub,col,an,x,y,side,_,_=L; q=p[an]; s=1 if side=='L' else -1; ax='ra' if side=='L' else 'la'
    text(dr,(x,y),t,f_l,col,a,ax); text(dr,(x,y+40),sub,f_s,G,a,ax); y0=y+20; e=(x+s*70,y0); g=sm(a)
    tip=(e[0]+(q[0]-e[0])*g,e[1]+(q[1]-e[1])*g); c=(*col,int(255*a))
    dr.line([(x+s*14,y0),e,tip],fill=(0,0,0,int(130*a)),width=7,joint='curve'); dr.line([(x+s*14,y0),e,tip],fill=c,width=3,joint='curve')
    dr.ellipse([tip[0]-7,tip[1]-7,tip[0]+7,tip[1]+7],fill=c,outline=(0,0,0,int(200*a)),width=2)
def arrow(dr,p,q,col,a,w=3):
    dx,dy=q[0]-p[0],q[1]-p[1]; n=max(1e-6,(dx*dx+dy*dy)**.5); ux,uy=dx/n,dy/n; c=(*col,int(255*a)); dr.line([p,q],fill=(0,0,0,int(140*a)),width=w+4); dr.line([p,q],fill=c,width=w)
    for r,s in((p,1),(q,-1)): dr.polygon([r,(r[0]+s*14*ux-6*uy,r[1]+s*14*uy+6*ux),(r[0]+s*14*ux+6*uy,r[1]+s*14*uy-6*ux)],fill=c)
def vdim(dr,x,top,bot,t,a,col=AM):
    for q in(top,bot): dr.line([(x-10,q[1]),(q[0]-4,q[1])],fill=(*col,int(200*a)),width=2)
    arrow(dr,(x,top[1]),(x,bot[1]),col,a); text(dr,(x-20,(top[1]+bot[1])/2),t,f_d,col,a,'rm')
def hdim(dr,y,l,r,t,a,col=AM):
    for q in(l,r): dr.line([(q[0],y),(q[0],q[1])],fill=(*col,int(200*a)),width=2)
    arrow(dr,(l[0],y),(r[0],y),col,a); text(dr,((l[0]+r[0])/2,y-12),t,f_d,col,a,'mb')
def win(i,a,b,r=10): return sm((i-a)/r)*sm((b-i)/r)
def frame(i):
    m=F[i]; p=m['p']; im=Image.new('RGBA',(1920,1080),(0,0,0,0)); dr=ImageDraw.Draw(im)
    pan=Image.new('RGBA',(1920,190),(8,12,18,215)); im.paste(pan,(0,890)); dr.line([(0,890),(1920,890)],fill=(*AM,255),width=3)
    k=max(j for j in range(7) if i>=ST[j]); a=win(i,ST[k]-(99 if k==0 else 0),ST[k+1]+(99 if k==6 else 0),8)
    dr.ellipse([70,930,170,1030],fill=(*AM,255)); dr.text((120,980),str(k+1),font=font('Bold',56),fill=(10,14,20,255),anchor='mm')
    dr.text((205,922),CAP[k][0],font=f_t,fill=(*W,int(255*a))); dr.text((205,986),CAP[k][1],font=f_b,fill=(*G,int(255*a)))
    for j in range(7):       # step progress
        x0=70+j*255; t=min(1,max(0,(i-ST[j])/(ST[j+1]-ST[j]))); dr.rectangle([x0,1054,x0+245,1060],fill=(70,80,92,255)); 
        if t>0: dr.rectangle([x0,1054,x0+245*t,1060],fill=(*AM,255))
    text(dr,(70,48),'INSIDE THE DIES',f_n,W,1); text(dr,(70,88),'Sectional view, cold heading',f_s,G,1)
    # load bar
    v=sm((i-200)/14)*sm((578-i)/14)
    if v>0:
        x0,x1,y0,y1=1812,1846,170,560; text(dr,(1868,72),'Press load',f_h,W,v,'ra'); text(dr,(1868,108),'illustrative',f_s,G,v,'ra'); dr.rounded_rectangle([x0-4,y0-4,x1+4,y1+4],8,fill=(10,14,20,int(190*v)),outline=(*G,int(220*v)),width=2)
        q=m['load']; n=30
        for j in range(n):
            if (j+.5)/n<=q: u=j/n; c=(int(90+165*min(1,u*1.6)),int(215-150*max(0,u-.35)/.65),int(120-80*u)); yb=y1-(y1-y0)*j/n; dr.rectangle([x0,yb-(y1-y0)/n+3,x1,yb],fill=(*c,int(255*v)))
    # dimensions
    a=win(i,146,192)
    if a>0: vdim(dr,p['dtL'][0]-56,p['dtL'],p['diefaceL'],'%.0f mm'%H0,a)
    a=win(i,232,444)
    if a>0: vdim(dr,p['headL'][0]-330,p['dtL'],p['diefaceL'],'height %.1f mm'%m['H'],a,W)
    a=win(i,262,444)
    if a>0: text(dr,(p['headL'][0]-350,p['diefaceL'][1]-190),'width %.1f mm'%m['dia'],f_d,W,a,'rm')
    a=win(i,452,548)
    if a>0: hdim(dr,p['htop'][1]-70,p['headL'],p['headR'],'40 mm',a); vdim(dr,p['headL'][0]-330,p['htop'],p['hbot'],'14 mm',a)
    for L in LAB:
        a=win(i,L[7],L[8])
        if a>0: label(dr,L,p,a)
    return im
if __name__=='__main__':
    os.makedirs(f'{D}/s7lab',exist_ok=True); fr=[int(x) for x in sys.argv[2].split(',')] if len(sys.argv)>2 else range(len(F))
    if len(sys.argv)>2:
        for i in fr: frame(i).save(f'{D}/s7lab/{i:04d}.png',compress_level=1)
    else:
        from multiprocessing import Pool
        def job(i): frame(i).save(f'{D}/s7lab/{i:04d}.png',compress_level=1)
        with Pool(4) as q: q.map(job,fr,8)
    print('labels ok',len(fr))
