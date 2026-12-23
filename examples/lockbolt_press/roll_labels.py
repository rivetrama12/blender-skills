"""Labels for the groove-rolling film: python roll_labels.py FRAMES_DIR [frame,frame,...]   reads s4.json + s6.json (roll.py --meta), writes s4lab/ and s6lab/ (1920x1080 RGBA). Needs pillow."""
import sys, os, json
D=sys.argv[1]; J=json.load(open(f'{D}/s4.json')); Q=json.load(open(f'{D}/s6.json'))['frames']; F=J['frames']; ST=J['stages']
_src=open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'labels.py')).read(); exec('import json, sys, os'+_src.split('import json, sys, os',1)[1].split('D=sys.argv[1]')[0]); exec(_src[_src.index("FD='/usr"):_src.index('CAP=[')]); exec(_src[_src.index('def text(' if 'def text(' in _src else 'def label('):_src.index('def frame(i)')])
CAP=[('The blank','A 7/8 in pin with a brazier head. The part to be rolled is 21.5 mm. This is a thread rolling machine: nothing is cut.'),
 ('Three rolls on each spindle','Pull roll and grip roll have helical grooves. The larger centre roll between them makes the break-off groove.'),
 ('The centre roll bites first','It is about 5 mm larger across, so it touches first and presses the break-off groove as the pin turns.'),
 ('The helical rolls press in','Now all three rolls press at once, from both sides. The pin turns 8 times for each turn of the rolls.'),
 ('Steel flows, no chips','Steel pushed out of the grooves rises between the roll teeth. The grain lines bend but are not cut.'),
 ('Full depth','The rolls hold their position for a few turns to make the pin round. Real time: about 2 seconds in all.'),
 ('Grooves finished','The rolls open. The grip grooves, break-off groove and pull grooves were all made in one pass.')]
LAB=[('Brazier head','40.5 mm wide, 13.6 mm high',W,'head',430,230,'L',66,108),('Roll blank','21.5 mm, plain steel',W,'shank',1330,640,'R',72,108),
 ('Pull roll','helical, 3.6 mm pitch',BL,'roll1',1400,60,'R',122,198),('Centre roll','no helix, makes the break-off groove',AM,'lmid',520,600,'L',136,198),('Grip roll','helical, 3.0 mm pitch',TE,'roll2',420,190,'L',150,198),('Same three rolls','on the second spindle',W,'lroll',1500,650,'R',164,198),
 ('First contact','centre roll only',AM,'tip',860,50,'L',238,308),('Still clear','helical rolls not touching yet',BL,'ptip',1400,50,'R',250,308),
 ('Grip grooves start','11 grooves',TE,'gtip',790,50,'L',324,374),('Pull grooves start','17 grooves',BL,'ptip',1400,50,'R',334,374),
 ('Crest rises','into the space in the roll',BL,'crest',1400,60,'R',392,440),('Grain lines','follow the groove',W,'grain',1400,720,'R',400,440)]
def frame(i):
    m=F[i]; p=m['p']; im=Image.new('RGBA',(1920,1080),(0,0,0,0)); dr=ImageDraw.Draw(im); im.paste(Image.new('RGBA',(1920,190),(8,12,18,225)),(0,890)); dr.line([(0,890),(1920,890)],fill=(*AM,255),width=3)
    k=max(j for j in range(7) if i>=ST[j]); a=win(i,ST[k]-(99 if k==0 else 0),ST[k+1]+(99 if k==6 else 0),8)
    dr.ellipse([70,930,170,1030],fill=(*AM,255)); dr.text((120,980),str(k+1),font=font('Bold',56),fill=(10,14,20,255),anchor='mm'); dr.text((205,922),CAP[k][0],font=f_t,fill=(*W,int(255*a))); dr.text((205,986),CAP[k][1],font=f_b,fill=(*G,int(255*a)))
    for j in range(7):
        x0=70+j*255; t=min(1,max(0,(i-ST[j])/(ST[j+1]-ST[j]))); dr.rectangle([x0,1054,x0+245,1060],fill=(70,80,92,255))
        if t>0: dr.rectangle([x0,1054,x0+245*t,1060],fill=(*AM,255))
    v=win(i,206,546,12)
    if v>0:      # break-off diameter, from the real roll position
        x0,y0=70,760; dr.rounded_rectangle([x0-20,y0-20,x0+410,y0+100],12,fill=(10,14,20,int(215*v)),outline=(*G,int(150*v)),width=2); text(dr,(x0,y0-6),'Break-off groove',f_s,G,v); text(dr,(x0+390,y0-10),'%.1f mm'%m['brk'],f_h,AM,v,'ra'); q=(m['brk']-15.)/6.5; dr.rectangle([x0,y0+34,x0+390,y0+44],fill=(70,80,92,int(255*v))); dr.rectangle([x0,y0+34,x0+390*(1-q),y0+44],fill=(*AM,int(255*v))); text(dr,(x0,y0+56),'21.5 blank',f_s,G,v); text(dr,(x0+390,y0+56),'15.0 done',f_s,G,v,'ra')
    a=win(i,456,700)
    if a>0:
        q=win(i,456,544)
        if q>0: text(dr,(1850,46),'Rolls held at full depth',f_h,AM,q,'ra')
        q=win(i,592,700)
        if q>0:
            y=max(p['gA'][1],p['pA'][1])+70
            for l,r_,t,c in(('gA','gB','grip grooves  33 mm',TE),('pA','pB','pull grooves  62 mm',BL)): hdim(dr,y,p[l],p[r_],'',q,c); text(dr,((p[l][0]+p[r_][0])/2,y+12),t,f_d,c,q,'mt')
            label(dr,('Break-off groove','15.0 mm, snaps here when installed',AM,'nT',1010,170,'R',0,0),p,q); arrow(dr,(p['hT'][0]-90,p['hT'][1]),(p['hB'][0]-90,p['hB'][1]),W,q); text(dr,(p['hT'][0]-106,(p['hT'][1]+p['hB'][1])/2),'40.5 mm',f_d,W,q,'rm')
    for L in LAB:
        a=win(i,L[7],L[8])
        if a>0: label(dr,L,p,a)
    text(dr,(70,48),'BETWEEN THE ROLLS',f_n,W,1); text(dr,(70,88),'Sectional view, drawn still',f_s,G,1)
    return im
def closing(i):
    m=Q[i]['p']; im=Image.new('RGBA',(1920,1080),(0,0,0,0)); dr=ImageDraw.Draw(im); a=sm((i-10)/14); c=lambda q:int(q*a); im.paste(Image.new('RGBA',(1920,190),(8,12,18,c(215))),(0,890)); dr.line([(0,890),(1920,890)],fill=(*AM,c(255)),width=3)
    dr.text((70,922),'Rolled, not cut',font=f_t,fill=(*W,c(255))); dr.text((70,986),'Pull, break-off and grip grooves made together on a thread rolling machine.',font=f_b,fill=(*G,c(255)))
    for L in CL:
        q=win(i,L[7],L[8])
        if q>0: label(dr,L,m,q)
    return im
CL=[('Blank','before rolling',W,'blank',330,250,'L',22,999),('Grip grooves','hold the collar',TE,'grip',520,770,'L',36,999),('Break-off groove','pintail snaps off here',AM,'brk',930,790,'R',50,999),('Pull grooves','the tool pulls here',BL,'pull',1250,660,'R',64,999),('Pull roll','',BL,'rp',1650,120,'R',78,999),('Centre roll','',AM,'rm',1650,210,'R',84,999),('Grip roll','',TE,'rg',1650,300,'R',90,999)]
def job(a): (frame if a[0]==4 else closing)(a[1]).save(f'{D}/s{a[0]}lab/{a[1]:04d}.png',compress_level=1)
if __name__=='__main__':
    for s in(4,6): os.makedirs(f'{D}/s{s}lab',exist_ok=True)
    if len(sys.argv)>2: T=[tuple(map(int,x.split(':'))) for x in sys.argv[2].split(',')]
    else: T=[(4,i) for i in range(len(F))]+[(6,i) for i in range(len(Q))]
    from multiprocessing import Pool
    with Pool(4) as q: q.map(job,T,8)
    print('labels ok',len(T))
