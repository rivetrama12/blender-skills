"""Labels for the full-route film: python route_labels.py ROUTE_DIR ROLL_DIR [name:frame,...]
reads the route.py --meta files and ROLL_DIR/s4.json, writes ROUTE_DIR/<shot>lab/%04d.png (1920x1080 RGBA). Needs pillow, numpy.
collar film: python route_labels.py ROUTE_DIR PRESS_DIR CNC_DIR --collar [name:frame,...]   (route.py --collar, forge.py + section.py --collar, cnc.py; their labels are reused)"""
import sys, os, json
import numpy as np
CLR='--collar' in sys.argv; ARG=[a for a in sys.argv[1:] if a!='--collar']; D,RD=ARG[:2]; PD=RD; RD=ARG[2] if CLR else RD; LIST=ARG[3 if CLR else 2:3+CLR]; HERE=os.path.dirname(os.path.abspath(__file__)); _s=open(f'{HERE}/labels.py').read()
exec('from PIL import Image, ImageDraw, ImageFont\n'+_s[_s.index("FD='/usr"):_s.index('CAP=[')]); exec(_s[_s.index('def text('):_s.index('def frame(i)')])
ROLLF=list(range(196,440))+list(range(440,545,2))+list(range(545,640))          # frames taken from the rolling cutaway
PRESSF,HEADF=list(range(36,96)),list(range(4,108))                              # and from the cold-heading film (shots 2 and 4)
SEQ=[('cut',120,1),('cutsec',264,1),('press',len(PRESSF),2),('head',len(HEADF),2),('headsec',368,2),('furnace',110,3),('annsec',300,3),('roll',112,4),('rollsec',len(ROLLF),4),('table',150,0)]
STAGE=['Cut the blank','Cold forge','Anneal','Roll the grooves']
if CLR:      # collar: frames taken from the pressing film (PRESS_DIR) and the CNC film (CNC_DIR); steps of 2 shorten the slow parts
    R_=lambda *k: list(range(*k)); PRESSF,HEADF=R_(40,100),R_(2,106); COLDF=R_(40,120)+R_(120,250,2)+R_(250,540)+R_(540,640,2)+R_(640,696); DRILLF=R_(0,96); CNCF=R_(60,112)+R_(112,190,2)+R_(190,400)+R_(400,482,2)+R_(482,640)
    SEQ=[('cut',120,1),('cutsec',264,1),('press',len(PRESSF),2),('head',len(HEADF),2),('coldsec',len(COLDF),2),('drill',len(DRILLF),3),('cncsec',len(CNCF),3),('furnace',110,4),('annsec',300,4),('table',150,0)]; STAGE=['Cut the slug','Cold forge','Drill out the slug','Anneal']
if __name__=='__main__':
    J={n:json.load(open(f'{D}/{n}.json')) for n in(('cutsec','annsec','table') if CLR else ('cutsec','headsec','annsec','table'))}
    if CLR: J['headsec']=dict(H0=0)
    else: J['rollsec']=json.load(open(f'{RD}/s4.json'))
    BL_=J['cutsec']['blank']; MS=J['cutsec']['mass']; H0=J['headsec']['H0']; VI=(190,160,255)
    # (first frame, title, line)
    CAP=dict(cut=[(0,'Blank cutting','Rollers straighten a 21.5 mm steel bar and push it up to a stop. A shear knife cuts one blank per stroke.')],
     cutsec=[(0,'The stop sets the length','The bar slides through the fixed die until it meets the stop. Every blank is %.0f mm long and weighs %.0f g.'%(BL_,MS)),(78,'The knife shears the bar','The knife pushes down and the fixed die holds the bar. The steel slides between the two edges.'),(150,'The steel snaps through','After about a third of the way the rest breaks off at once. Shearing leaves no chips and wastes no steel.'),(196,'Blank ready','The knife goes back up, the bar feeds again, and the blank goes to the press.')],
     press=[(0,'Cold forging','The blank is coated, oiled and placed in a 500 T hydraulic press. The steel is at room temperature.')],head=[(0,'Cold forging','One stroke of the press spreads the top of the blank into the head.')],
     headsec=[(0,'The blank drops in','It rests on the kick-out pin. %.0f mm stays above the die to become the head.'%H0),(64,'One stroke forms the head','The steel gets shorter and wider. The shank also swells to 22.2 mm in the top of the bore, for the grip.'),(176,'The dome fills','Steel flows out to the rim. The load climbs steeply as the last corners fill.'),(232,'Head formed','The grain lines bend from shank into head without being cut. Then the kick-out pin lifts the part out.')],
     furnace=[(0,'Annealing','Cold forging makes the steel hard. The pins ride a mesh belt through a furnace that makes it soft again.')],
     annsec=[(0,'Heat up','Electric elements heat the pins. Nitrogen in the furnace keeps the surface from scaling.'),(104,'Hold at about 700 \u00b0C','New, even grains replace the squashed ones, and the steel turns soft again.'),(188,'Slow cooling','The pins cool inside the furnace, away from air. They come out clean, soft and ready to roll.')],
     roll=[(0,'Groove rolling','Two sets of rolls squeeze the turning pin on a thread rolling machine. Nothing is cut.')],
     rollsec=[(0,'The centre roll bites first','It is about 5 mm larger across, so it starts the break-off groove before the other rolls touch.'),(312,'The helical rolls press in','They form the grip and pull grooves. Steel rises between the roll teeth, so there are no chips.'),(440,'Full depth','The rolls hold their position for a few turns to make the pin round.'),(545,'Grooves finished','The rolls open. All the grooves were made in one pass.')],
     table=[(0,'From bar to finished pin','Four stages: cut, cold forge, anneal, roll. No steel is cut away as chips at any stage.')])
    HEAD=dict(cutsec='INSIDE THE SHEAR',headsec='INSIDE THE DIES',annsec='INSIDE THE FURNACE',rollsec='BETWEEN THE ROLLS')
    L=dict(cutsec=[('Steel bar','21.5 mm',W,'bar',420,330,'L',8,72),('Fixed die','holds the bar',TE,'quill',420,190,'L',20,72),('Shear knife','moves down',BL,'knife',1240,150,'R',30,72),('Length stop','sets %.0f mm'%BL_,AM,'stop',1500,230,'R',42,72),('Support pad','keeps the cut square',VI,'pad',1180,760,'R',50,76),
       ('Knife edge','',BL,'edge',1240,150,'R',118,150),('Die edge','',TE,'edge2',620,740,'L',126,150),('Lines bend here','the steel is being sheared',W,'zone',1330,790,'R',134,162),('Break','',AM,'face',1240,300,'R',172,196)],
     headsec=[('Heading die','shapes the head',BL,'heading',560,200,'L',8,62),('Blank','not heated',W,'blank',1330,330,'R',14,62),('Holding die','supports the shank',TE,'holding',560,560,'L',22,62),('Stress ring','helps stop the die cracking',RG,'ring',1330,560,'R',30,62),('Kick-out pin','',AM,'pin',1330,770,'R',38,62),
       ('Steel bulges here','free to spread',W,'wR',1420,400,'R',118,172),('Shank held straight','by the bore',TE,'shankR',1420,780,'R',128,176),('Last corner to fill','peak load',AM,'rim',1420,430,'R',186,228),('Unbroken grain flow','from shank into head',AM,'grain',1420,430,'R',244,298),('Kick-out pin','pushes up',AM,'pin',1330,790,'R',334,400),('Headed pin','40.5 mm wide, 13.6 mm high',W,'headR',1330,330,'R',326,400)],
     annsec=[('Heating elements','',AM,'el',560,840,'R',14,100),('Insulation','',RG,'ins',1000,840,'R',24,100),('Cooling jacket','water cooled',BL,'jack',1560,806,'R',196,290)],
     rollsec=[('First contact','centre roll only',AM,'tip',860,50,'L',238,308),('Still clear','helical rolls not touching yet',BL,'ptip',1400,50,'R',250,308),('Grip roll','helical, 11 grooves',TE,'gtip',790,50,'L',324,374),('Pull roll','helical, 17 grooves',BL,'ptip',1400,50,'R',334,374),('Crest rises','into the space in the roll',BL,'crest',1400,60,'R',392,440)],
     table=[('1  Cut blank','%.0f mm x 21.5 mm'%BL_,W,'cut',1190,300,'R',16,999),('2  Cold forged','brazier head, 40.5 mm',TE,'forge',1190,410,'R',34,999),('3  Annealed','soft again',AM,'ann',1190,520,'R',52,999),('4  Rolled','grip, break-off and pull grooves',BL,'roll',1190,630,'R',70,999)])
    if CLR:
        def sub_(f,arg,a,b,end,rep=()):      # label code of an earlier film without its own caption panel
            q=open(f'{HERE}/{f}').read(); i_,j_=q.index(a),q.index(b); q=q[:i_]+q[j_:]
            for x,y in rep: assert x in q,x; q=q.replace(x,y)
            ns={'__name__':f,'__file__':f'{HERE}/{f}'}; old=sys.argv; sys.argv=[f,arg]; exec(q.split(end)[0],ns); sys.argv=old; return ns
        NP=sub_('labels.py',PD,"    pan=Image.new('RGBA'","    text(dr,(70,48),'INSIDE THE DIES'","if __name__=='__main__'",[('pierced later in a second press','drilled out next, on the CNC')]); NC=sub_('cnc_labels.py',RD," im.paste(Image.new('RGBA',(1920,190),(8,12,18,215))","    text(dr,(70,48),'INSIDE THE COLLET'","def job(a)")
        C1,C2=NP['CAP'],NC['CAP']; C1[5]=('The part stops here','One press, one stroke. A 5 mm web stays in the bore, and the CNC removes it next.'); FIX=('cut','cutsec','press','head','furnace','annsec','table')
        CAP=dict(cut=[(0,'Slug cutting','Rollers straighten a 31.5 mm bar of soft 1010 steel. A shear knife cuts one short slug per stroke.')],
         cutsec=[(0,'The stop sets the length','The bar slides through the fixed die until it meets the stop. Every slug is %.1f mm long and weighs %.0f g.'%(BL_,MS)),(78,'The knife shears the bar','The knife pushes down and the fixed die holds the bar. The steel slides between the two edges.'),(150,'The steel snaps through','After about a third of the way the rest breaks off at once. Shearing leaves no chips.'),(196,'Slug ready','The slug is coated and oiled, then it goes to the press.')],
         press=[(0,'Cold forging','A robot places the slug in the 500 T hydraulic press. The steel is at room temperature.')],head=[(0,'Cold forging','One stroke of the punch pushes the steel up into a cup and presses out the flange.')],
         drill=[(0,'Drilling out the slug','The press left a 5 mm slug in the bore. A CNC lathe spins the collar and a drill cuts the slug out.')],
         furnace=[(0,'Annealing','Cold forging made the steel hard. The collars ride a mesh belt through a furnace that makes them soft again.')],
         annsec=[(0,'Heat up','Electric elements heat the collars. Nitrogen in the furnace keeps the surface from scaling.'),(104,'Hold at about 700 \u00b0C','New, even grains replace the squashed ones, and the steel turns soft again.'),(188,'Slow cooling','A collar must be soft so that it can be squeezed into the pin grooves when the lockbolt is installed.')],
         table=[(0,'From bar to finished collar','Four stages: cut, cold forge, drill out the slug, anneal.')])
        CAP['coldsec']=[(q,*c) for q,c in zip(NP['ST'],C1)]; CAP['cncsec']=[(q,*c) for q,c in zip(NC['ST'],C2)]; SRCF=dict(coldsec=COLDF,cncsec=CNCF)
        L['cutsec']=[('Steel bar','31.5 mm',W,'bar',370,640,'L',8,72),('Fixed die','holds the bar',TE,'quill',420,190,'L',20,72),('Shear knife','moves down',BL,'knife',1240,110,'R',30,72),('Length stop','sets %.1f mm'%BL_,AM,'stop',1500,250,'R',42,72),('Support pad','keeps the cut square',VI,'pad',1240,720,'R',50,76),
         ('Knife edge','',BL,'edge',1240,110,'R',118,150),('Die edge','',TE,'edge2',620,740,'L',126,150),('Lines bend here','the steel is being sheared',W,'zone',1330,700,'R',134,162),('Break','',AM,'face',1330,640,'R',172,196),('Slug','%.1f mm long, 31.5 mm across, %.0f g'%(BL_,MS),W,'slug',1330,560,'R',222,400)]; L['table']=[]
    TOT={k:sum(n for _,n,g in SEQ if g==k) for k in(1,2,3,4)}; OFF={}; acc={}
    for n_,k,g in SEQ: OFF[n_]=acc.get(g,0); acc[g]=acc.get(g,0)+k
    # grain structure: squashed cells, then new equiaxed ones growing from seeds
    g=np.random.default_rng(3); GN=280; yy,xx=np.mgrid[0:GN,0:GN].astype(float); a=g.uniform(-60,GN+60,(150,2)); od=np.stack([((xx-p[0]+.35*(yy-p[1]))*.42)**2+((yy-p[1])*1.9)**2 for p in a]); OLD=od.argmin(0); b=g.uniform(-15,GN+15,(95,2)); t0=g.uniform(0,.55,95); ar=np.stack([np.hypot(xx-p[0],yy-p[1])/75+t for p,t in zip(b,t0)]); NEW=ar.argmin(0); AR=ar.min(0); AR=AR/AR.max(); shO=g.uniform(95,165,150); shN=g.uniform(150,225,95); YY=np.hypot(xx-GN/2,yy-GN/2)
    def grains(q):
        m=AR<q; lab_=np.where(m,NEW+1000,OLD); im=np.where(m,shN[NEW],shO[OLD])+3*np.sin(yy*1.3+xx*.4)*~m; e=(lab_!=np.roll(lab_,1,0))|(lab_!=np.roll(lab_,1,1)); im=np.where(e,28,im); c=np.stack([im*1.0,im*.97,im*.90],-1); return Image.fromarray(np.clip(np.concatenate([c,np.where(YY<GN/2-1,255,0)[...,None]],-1),0,255).astype('u1'),'RGBA')
    PX=[(f['p']['top'][0],f['T']) for f in J['annsec']['frames']]; TY=lambda T: 420-(T-20)*245/680
    def panel(dr,im,n,i,i0,g_,a):
        c=lambda q:int(q*a); im.paste(Image.new('RGBA',(1920,190),(8,12,18,c(225))),(0,890)); dr.line([(0,890),(1920,890)],fill=(*AM,c(255)),width=3); K=CAP[n]; k=max(j for j,q in enumerate(K) if i>=q[0]); e=K[k+1][0] if k+1<len(K) else 10**6; v=a*(sm((i-K[k][0])/8) if k else 1)*sm((e-i)/8); x=205
        if g_: dr.ellipse([70,922,164,1016],fill=(*AM,c(255))); dr.text((117,969),str(g_),font=font('Bold',54),fill=(10,14,20,c(255)),anchor='mm')
        else: x=70
        dr.text((x,914),K[k][1],font=f_t,fill=(*W,int(255*v))); dr.text((x,972),K[k][2],font=f_b,fill=(*G,int(255*v)))
        for j in range(4):
            x0=70+j*448; t=1. if not g_ or j<g_-1 else 0. if j>g_-1 else (OFF[n]+i0)/TOT[g_]; dr.rectangle([x0,1060,x0+436,1066],fill=(70,80,92,c(255))); on=j==g_-1 or not g_; dr.text((x0,1054),STAGE[j],font=font('SemiBold',22),fill=(*(AM if on else G),c(255 if on else 150)),anchor='ls')
            if t>0: dr.rectangle([x0,1060,x0+436*t,1066],fill=(*AM,c(255)))
    def frame(n,i0):
        im=Image.new('RGBA',(1920,1080),(0,0,0,0)) if not(CLR and n in SRCF) else (NP if n=='coldsec' else NC)['frame'](SRCF[n][i0]); dr=ImageDraw.Draw(im); g_=dict((a,c) for a,_,c in SEQ)[n]; i=ROLLF[i0] if n=='rollsec' else SRCF[n][i0] if CLR and n in SRCF else i0; panel(dr,im,n,i,i0,g_,sm((i0-6)/12) if n in('cut','table') else 1.)
        if n not in J: return im
        m=J[n]['frames'][i]; p=m['p']
        if n in HEAD: text(dr,(70,48),HEAD[n],f_n,W,1); text(dr,(70,88),'Sectional view, not to scale' if n=='annsec' else 'Sectional view, drawn still' if n=='rollsec' else 'Sectional view',f_s,G,1)
        if n=='cutsec':
            a=win(i,112,172)
            if a>0: text(dr,(1850,46),'Knife depth',f_h,W,a,'ra'); text(dr,(1850,80),'%.1f mm of %s'%(m['sink'],'31.5' if CLR else '21.5'),f_l,AM,a,'ra')
            if CLR: p=dict(p,slug=((p['eL'][0]+p['eR'][0])/2,(p['tL'][1]+p['bL'][1])/2))
            a=win(i,222,400) if not CLR else 0
            if a>0: hdim(dr,p['eL'][1]+80,p['eL'],p['eR'],'',a); text(dr,((p['eL'][0]+p['eR'][0])/2+60,p['eL'][1]+92),'%.0f mm'%BL_,f_d,AM,a,'mt'); text(dr,(p['tL'][0],p['tL'][1]-14),'21.5 mm bar, %.0f g'%MS,f_d,W,a,'mb')
        if n=='headsec':
            a=win(i,36,62)
            if a>0: vdim(dr,p['dtL'][0]-56,p['dtL'],p['diefaceL'],'%.0f mm'%H0,a)
            a=win(i,98,228)
            if a>0: vdim(dr,p['headL'][0]-330,p['dtL'],p['diefaceL'],'height %.1f mm'%m['H'],a,W); text(dr,(p['headL'][0]-350,p['diefaceL'][1]+30),'width %.1f mm'%m['dia'],f_d,W,a,'rm')
            a=win(i,240,300)
            if a>0: hdim(dr,p['htop'][1]-70,p['headL'],p['headR'],'40.5 mm',a); vdim(dr,p['headL'][0]-330,p['htop'],p['hbot'],'13.6 mm',a)
        if n=='annsec':
            a=sm(i/12); xs=[q[0] for q in PX]
            for T,t in((20,'20 \u00b0C'),(700,'700 \u00b0C')):
                for x in range(150,1420,22): dr.line([(x,TY(T)),(x+10,TY(T))],fill=(*G,int(90*a)),width=2)
                text(dr,(138,TY(T)),t,f_s,G,a,'rm')
            pts=[(x,TY(T)) for x,T in PX if 160<x<1500]; dr.line(pts,fill=(130,145,160,int(190*a)),width=3,joint='curve'); q=[(x,TY(T)) for x,T in PX[:i+1] if 160<x<1500]
            if len(q)>1: dr.line(q,fill=(*AM,255),width=6,joint='curve')
            hx,ht=PX[i]
            if 160<hx<1500: dr.line([(hx,TY(ht)+12),(hx,p['pin'][1]-20)],fill=(*AM,150),width=2); dr.ellipse([hx-10,TY(ht)-10,hx+10,TY(ht)+10],fill=(*AM,255)); text(dr,(hx+18,TY(ht)-16) if hx<900 else (hx+24,TY(ht)-22),'%d \u00b0C'%(round(m['T']/5)*5),f_l,AM,a,'ls')
            q=sm((i-96)/84); q=min(1.02,.02+q) if i>96 else 0; g0=grains(q); cx,cy=1690,220; im.alpha_composite(g0,(cx-140,cy-140)); dr.ellipse([cx-141,cy-141,cx+141,cy+141],outline=(*W,255),width=4); text(dr,(cx,cy+154),'Grains in the wall' if CLR else 'Grains in the head',f_h,W,1,'ma'); text(dr,(cx,cy+188),'squashed and hard' if i<100 else 'new grains growing' if i<180 else 'even and soft',f_s,AM,1,'ma')
        if n=='rollsec':
            v=win(i,206,546,12)
            if v>0: x0,y0=70,760; dr.rounded_rectangle([x0-20,y0-20,x0+410,y0+100],12,fill=(10,14,20,int(215*v)),outline=(*G,int(150*v)),width=2); text(dr,(x0,y0-6),'Break-off groove',f_s,G,v); text(dr,(x0+390,y0-10),'%.1f mm'%m['brk'],f_h,AM,v,'ra'); q=(m['brk']-15.)/6.5; dr.rectangle([x0,y0+34,x0+390,y0+44],fill=(70,80,92,int(255*v))); dr.rectangle([x0,y0+34,x0+390*(1-q),y0+44],fill=(*AM,int(255*v))); text(dr,(x0,y0+56),'21.5 blank',f_s,G,v); text(dr,(x0+390,y0+56),'15.0 done',f_s,G,v,'ra')
            q=win(i,592,700)
            if q>0:
                y=max(p['gA'][1],p['pA'][1])+70
                for l,r_,t,c in(('gA','gB','grip grooves  33 mm',TE),('pA','pB','pull grooves  62 mm',BL)): hdim(dr,y,p[l],p[r_],'',q,c); text(dr,((p[l][0]+p[r_][0])/2,y+12),t,f_d,c,q,'mt')
                label(dr,('Break-off groove','15.0 mm, snaps here when installed',AM,'nT',1010,170,'R',0,0),p,q)
        if n=='table' and CLR:
            for k,(t,s1,s2,c) in enumerate((('1  Cut slug','%.1f x 31.5 mm'%BL_,'%.0f g'%MS,W),('2  Cold forged','cut open to show','the slug left inside',TE),('3  Slug drilled out','cut open, bore','now 22.6 mm',AM),('4  Annealed','finished collar','soft, 94 g',BL))):
                a=win(i,16+18*k,999); x,y=p['p%d'%k]; b_=Image.new('RGBA',im.size,(0,0,0,0)); ImageDraw.Draw(b_).rounded_rectangle([x-165,y+38,x+165,y+166],12,fill=(10,14,20,int(190*a))); im.alpha_composite(b_); text(dr,(x,y+52),t,f_l,c,a,'ma'); text(dr,(x,y+94),s1,f_s,G,a,'ma'); text(dr,(x,y+124),s2,f_s,G,a,'ma')
        for l in L.get(n,[]):
            a=win(i,l[7],l[8])
            if a>0: label(dr,l,p,a)
        return im
    def job(a): frame(*a).save(f'{D}/{a[0]}lab/{a[1]:04d}.png',compress_level=1)
    T=[(n,i) for n,k,_ in SEQ for i in range(k)] if not LIST else [(x.split(':')[0],int(x.split(':')[1])) for x in LIST[0].split(',')]
    for n,_,_ in SEQ: os.makedirs(f'{D}/{n}lab',exist_ok=True)
    from multiprocessing import Pool
    with Pool(4) as q: q.map(job,T,8)
    print('labels ok',len(T))
