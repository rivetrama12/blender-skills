"""Labels for the CNC film: python cnc_labels.py FRAMES_DIR [frame,frame,...]   reads s4.json + s6.json (cnc.py --meta), writes s4lab/ and s6lab/ (1920x1080 RGBA). Needs pillow."""
import sys, os, json
D=sys.argv[1]; J=json.load(open(f'{D}/s4.json')); Q=json.load(open(f'{D}/s6.json'))['frames']; F=J['frames']; ST=J['stages']
_src=open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'labels.py')).read(); exec('import json, sys, os'+_src.split('import json, sys, os',1)[1].split('D=sys.argv[1]')[0]); exec(_src[_src.index("FD='/usr"):_src.index('CAP=[')]); exec(_src[_src.index('def text(' if 'def text(' in _src else 'def label('):_src.index('def frame(i)')])
CAP=[('The slug to remove','The press left a 5 mm slug in the bore. A collet grips the body and spins the collar at 2,900 rpm.'),
 ('The drill moves in','A 20 mm drill enters the 22 mm bore. The drill stands still: on a lathe, the part does the turning.'),
 ('Drilling out the slug','The carbide inserts cut the slug into short chips, carried out by the flutes. Real time: about 2 seconds.'),
 ('Breakthrough','The outer insert breaks through first, so the last thin disc comes loose and drops into the spindle.'),
 ('A small ring is left','The drill is narrower than the bore, so about 1 mm of slug stays on the wall all round.'),
 ('Boring to size','The boring bar cuts a small chamfer, clears the ring and opens the whole bore from 22.0 to 22.6 mm.'),
 ('Slug gone, bore finished','The bore is now open from end to end. The light cut barely touches the forged grain lines.')]
LAB=[('Slug','5 mm thick, blocks the bore',AM,'slug',420,250,'L',8,108),('Collet','grips the body, 31.75 mm',TE,'collet',760,120,'R',24,108),('Collar','forged grain lines shown',W,'collar',1130,250,'R',40,108),('Drill','20 mm, two carbide inserts',BL,'drill',1330,690,'R',58,186),
 ('Collar spins','2,900 rpm, drawn still here',W,'flange',1130,250,'R',120,186),
 ('Cutting insert','carbide, gold coated',AM,'insert',560,200,'L',206,322),('Chips','carried out along the flutes',W,'chips',1400,760,'R',232,322),
 ('Last thin disc','drops into the spindle',AM,'wafer',430,250,'L',348,398),
 ('Ring left behind','about 1 mm on the wall',AM,'ring',520,200,'L',422,470),
 ('Boring bar','one insert, light cut',BL,'bar',1400,760,'R',484,560),('Chamfer','0.5 mm at the mouth',W,'cham',1330,190,'R',500,560),
 ('Machined bore','smooth and open',BL,'skinT',560,190,'L',606,700)]
def frame(i):
    m=F[i]; p=m['p']; im=Image.new('RGBA',(1920,1080),(0,0,0,0)); dr=ImageDraw.Draw(im); im.paste(Image.new('RGBA',(1920,190),(8,12,18,215)),(0,890)); dr.line([(0,890),(1920,890)],fill=(*AM,255),width=3)
    k=max(j for j in range(7) if i>=ST[j]); a=win(i,ST[k]-(99 if k==0 else 0),ST[k+1]+(99 if k==6 else 0),8)
    dr.ellipse([70,930,170,1030],fill=(*AM,255)); dr.text((120,980),str(k+1),font=font('Bold',56),fill=(10,14,20,255),anchor='mm'); dr.text((205,922),CAP[k][0],font=f_t,fill=(*W,int(255*a))); dr.text((205,986),CAP[k][1],font=f_b,fill=(*G,int(255*a)))
    for j in range(7):
        x0=70+j*255; t=min(1,max(0,(i-ST[j])/(ST[j+1]-ST[j]))); dr.rectangle([x0,1054,x0+245,1060],fill=(70,80,92,255))
        if t>0: dr.rectangle([x0,1054,x0+245*t,1060],fill=(*AM,255))
    text(dr,(70,48),'INSIDE THE COLLET',f_n,W,1); text(dr,(70,88),'Sectional view, 7/8 in collar',f_s,G,1)
    v=win(i,196,396,12)
    if v>0:      # slug left, drawn to the real tool position
        x0,x1,y0,y1=1812,1846,170,560; text(dr,(1868,72),'Slug left',f_h,W,v,'ra'); text(dr,(1868,108),'%.1f mm'%m['left'],f_h,AM,v,'ra'); dr.rounded_rectangle([x0-4,y0-4,x1+4,y1+4],8,fill=(10,14,20,int(190*v)),outline=(*G,int(220*v)),width=2); q=m['left']/5
        if q>0: dr.rectangle([x0,y1-(y1-y0)*q,x1,y1],fill=(*AM,int(255*v)))
    a=win(i,612,700)
    if a>0: vb=(p['bT'],p['bB']); arrow(dr,vb[0],vb[1],W,a); text(dr,(vb[0][0]-16,(vb[0][1]+vb[1][1])/2),'22.6 mm',f_d,W,a,'rm'); y=p['L0'][1]+70; hdim(dr,y,p['L0'],p['L1'],'',a,W); text(dr,((p['L0'][0]+p['L1'][0])/2,y+12),'26.8 mm',f_d,W,a,'mt')
    for L in LAB:
        a=win(i,L[7],L[8])
        if a>0: label(dr,L,p,a)
    return im
def closing(i):
    m=Q[i]['p']; im=Image.new('RGBA',(1920,1080),(0,0,0,0)); dr=ImageDraw.Draw(im); a=sm((i-10)/14); c=lambda q:int(q*a); im.paste(Image.new('RGBA',(1920,190),(8,12,18,c(215))),(0,890)); dr.line([(0,890),(1920,890)],fill=(*AM,c(255)),width=3)
    dr.text((70,922),'Slug removed',font=f_t,fill=(*W,c(255))); dr.text((70,986),'The bore is open and finished to 22.6 mm. Next: deburr, anneal, coat and wax.',font=f_b,fill=(*G,c(255)))
    for L in CL:
        q=win(i,L[7],L[8])
        if q>0: label(dr,L,m,q)
    return im
CL=[('Before','5 mm slug still in',AM,'web',225,470,'L',24,999),('After','bored right through',W,'bore',1080,280,'R',38,999),('Finished','94 g',BL,'fin',1700,300,'R',52,999),('The slug','now chips and one thin disc',AM,'wafer',1130,800,'R',66,999)]
def job(a): (frame if a[0]==4 else closing)(a[1]).save(f'{D}/s{a[0]}lab/{a[1]:04d}.png',compress_level=1)
if __name__=='__main__':
    for s in(4,6): os.makedirs(f'{D}/s{s}lab',exist_ok=True)
    if len(sys.argv)>2: T=[tuple(map(int,x.split(':'))) for x in sys.argv[2].split(',')]
    else: T=[(4,i) for i in range(len(F))]+[(6,i) for i in range(len(Q))]
    from multiprocessing import Pool
    with Pool(4) as q: q.map(job,T,8)
    print('labels ok',len(T))
