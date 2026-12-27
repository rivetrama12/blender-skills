"""On-screen labels, dimensions, captions and load bar for the cutaway shot.
usage: python labels.py FRAMES_DIR [frame,frame,...] | FRAMES_DIR --closing (collar end shot, s6.json -> s6lab/)
           reads s7.json, writes s7lab/%04d.png (1920x1080 RGBA). Needs pillow."""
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
VI=(190,160,255); COLLAR=J.get('part')=='collar'
if COLLAR:
    CAP=[('The tools','Everything is cut in half: a punch inside a sleeve above, a die inside two stress rings below.'),
     ('The slug drops in','A short slug of soft 1010 steel, 31.5 mm x 18.8 mm and 115 g, sits on the kick-out pin. It is not heated.'),
     ('First contact','The sleeve is still open. Only the punch nose touches the slug, right in the centre.'),
     ('Backward extrusion','The die wall and pin block the steel, so it flows up around the punch and forms the collar wall.'),
     ('The flange forms','The rising wall meets the sleeve. The last 1.9 mm of stroke presses it outwards into the flange.'),
     ('The part stops here','One press, one stroke: a 5 mm web stays in the bore. A part former would pierce it at a later station.'),
     ('Strip and kick-out','The sleeve holds the collar down while the punch pulls out. Then the pin lifts it out of the die.')]
    LAB=[('Punch','22 mm, makes the bore',BL,'punch',560,190,'L',8,122),('Sleeve','forms the flange, strips the part',VI,'sleeve',1330,200,'R',20,122),('Slug','31.5 mm bar, cut to 18.8 mm',W,'slug',1330,420,'R',34,122),
     ('Die','31.75 mm bore',TE,'die',560,690,'L',48,200),('Two stress rings','help stop the die cracking',RG,'ring',1330,640,'R',62,200),('Kick-out pin','die floor, then ejector',AM,'pin',1330,790,'R',76,200),
     ('Lines on the steel','drawn on to show how it moves',W,'slug',1330,420,'R',172,206),
     ('Punch','moving down',BL,'punchlow',430,160,'L',222,264),('Sleeve','has not touched yet',VI,'sleeve',1400,160,'R',226,264),
     ('Steel turns the corner','and flows up',AM,'flow',1400,640,'R',282,384),('Wall rises','as the punch goes down',W,'wall',1400,440,'R',300,384),
     ('Flange spreads','squeezed between sleeve and die',AM,'flange',1400,300,'R',394,456),
     ('Web left in','pierced later in a second press',AM,'web',1400,730,'R',466,570),
     ('Sleeve stays down','strips the collar off the punch',VI,'sleeve',1330,180,'R',588,622),('Kick-out pin','pushes up',AM,'pin',1330,790,'R',648,760),('Collar preform','not finished: web still in',W,'done',1330,470,'R',652,760)]
def dims(dr,i,m,p):
    a=win(i,250,456)
    if a>0:
        x=p['wT'][0]-300; vdim(dr,x,p['wT'],p['wB'],'height %.1f mm'%m['height'],a,W); text(dr,(x-20,(p['wT'][1]+p['wB'][1])/2+44),'web %.1f mm'%m['web'],f_d,AM,a,'rm')
    a=win(i,392,456)
    if a>0: text(dr,(p['wT'][0]-320,(p['wT'][1]+p['wB'][1])/2-44),'flange %.1f mm'%m['flange'],f_d,W,a,'rm')
    a=win(i,464,574)
    if a>0:
        vdim(dr,p['fL'][0]-300,p['fL'],p['bL'],'26.8 mm',a,W); hdim(dr,p['fL'][1]-60,p['fL'],p['fR'],'flange 37.8 mm',a,W); vdim(dr,p['webT'][0]-60,p['webT'],p['webB'],'5 mm',a)
        y=p['iL'][1]; arrow(dr,(p['iL'][0],y),(p['iR'][0],y),W,a); text(dr,((p['iL'][0]+p['iR'][0])/2,y-12),'bore 22.0 mm',f_d,W,a,'mb')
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
    text(dr,(70,48),'INSIDE THE DIES',f_n,W,1); text(dr,(70,88),'Sectional view, 7/8 in collar' if COLLAR else 'Sectional view, cold heading',f_s,G,1)
    # load bar
    v=sm((i-(212 if COLLAR else 200))/14)*sm(((594 if COLLAR else 578)-i)/14)
    if v>0:
        x0,x1,y0,y1=1812,1846,170,560; text(dr,(1868,72),'Press load',f_h,W,v,'ra'); text(dr,(1868,108),'illustrative',f_s,G,v,'ra'); dr.rounded_rectangle([x0-4,y0-4,x1+4,y1+4],8,fill=(10,14,20,int(190*v)),outline=(*G,int(220*v)),width=2)
        q=m['load']; n=30
        for j in range(n):
            if (j+.5)/n<=q: u=j/n; c=(int(90+165*min(1,u*1.6)),int(215-150*max(0,u-.35)/.65),int(120-80*u)); yb=y1-(y1-y0)*j/n; dr.rectangle([x0,yb-(y1-y0)/n+3,x1,yb],fill=(*c,int(255*v)))
    # dimensions
    if COLLAR: dims(dr,i,m,p)
    else:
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
def closing(i,m):
    im=Image.new('RGBA',(1920,1080),(0,0,0,0)); dr=ImageDraw.Draw(im); a=sm((i-14)/14); c=lambda q:int(q*a)
    im.paste(Image.new('RGBA',(1920,190),(8,12,18,c(215))),(0,890)); dr.line([(0,890),(1920,890)],fill=(*AM,c(255)),width=3)
    dr.text((70,922),'Semi-finished collar',font=f_t,fill=(*W,c(255))); dr.text((70,986),'Next, on other machines: pierce the web, finish the bore to 22.6 mm, anneal, coat and wax.',font=f_b,fill=(*G,c(255)))
    for L in(('Web still in','5 mm, sawn in half to show it',AM,'web',1540,790,'R',30,999),('Flange','37.8 mm across',W,'flange',1540,500,'R',44,999),('Blind bore','22.0 mm, not finished',BL,'bore',300,560,'L',58,999)):
        q=win(i,L[7],L[8])
        if q>0: label(dr,L,m,q)
    return im
if __name__=='__main__':
    if '--closing' in sys.argv:
        Q=json.load(open(f'{D}/s6.json')); os.makedirs(f'{D}/s6lab',exist_ok=True)
        for i,m in enumerate(Q): closing(i,m).save(f'{D}/s6lab/{i:04d}.png',compress_level=1)
        print('closing labels ok',len(Q)); sys.exit()
    os.makedirs(f'{D}/s7lab',exist_ok=True); fr=[int(x) for x in sys.argv[2].split(',')] if len(sys.argv)>2 else range(len(F))
    if len(sys.argv)>2:
        for i in fr: frame(i).save(f'{D}/s7lab/{i:04d}.png',compress_level=1)
    else:
        from multiprocessing import Pool
        def job(i): frame(i).save(f'{D}/s7lab/{i:04d}.png',compress_level=1)
        with Pool(4) as q: q.map(job,fr,8)
    print('labels ok',len(fr))
