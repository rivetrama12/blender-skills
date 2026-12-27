"""Full route of the 7/8 in brazier-head lockbolt pin: blank cutting -> cold heading -> annealing -> groove rolling. New shots only;
route_finish.py joins them with frames of the cold-heading (forge.py) and groove-rolling (roll.py) films.
usage: python route.py --assets DIR --out DIR --shot cut|cutsec|headsec|furnace|annsec|table [--frames a-b] [--stills 1,2] [--res W] [--spp N] [--threads N] [--meta] [--collar]
cutsec, headsec, annsec are labelled sectional views; --meta writes DIR/<shot>.json for route_labels.py. Metal flow is kinematic, not FEM.
--collar: the same route shots for the 7/8 in flanged collar (cut, cutsec, furnace, annsec, table; slug 31.5 mm, shapes from collar_geo.py / cnc.py).
Bar 21.5 mm (= roll blank), blank length from constant volume with roll_geo.py. Needs bpy==5.3.1, numpy. Units: metres."""
import sys, os, json, argparse, time, shutil
import numpy as np
HERE=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,HERE); import roll_geo as G
ap=argparse.ArgumentParser(); [ap.add_argument('--'+k,default=v) for k,v in(('assets','.'),('out','out'),('shot','cut'),('frames',''),('stills',''))]; [ap.add_argument('--'+k,type=int,default=v) for k,v in(('res',1280),('spp',8),('threads',0))]; ap.add_argument('--meta',action='store_true'); ap.add_argument('--collar',action='store_true'); B_=ap.parse_args()
NAME=B_.shot; NF=dict(cut=120,cutsec=264,headsec=368,furnace=110,annsec=300,table=150)[NAME]; B_.out=os.path.abspath(B_.out)
_p=G.head(); _s=np.linspace(G.SA,G.SE,3000); VOL=np.trapezoid(np.pi*_p[:,0]**2,_p[:,1])+np.pi*G.RS**2*(G.SA-.0116)+np.pi*np.trapezoid((G.R0-G.tailcut(_s))**2,_s); BL_=VOL/(np.pi*G.R0**2)      # blank length for equal volume
CO_=B_.collar; RBAR=G.R0
if CO_: import collar_geo as CG; RBAR=.01575; VOL=CG.VOL; BL_=VOL/(np.pi*RBAR**2)
FR=[int(x) for x in B_.stills.split(',')] if B_.stills else range(NF) if not B_.frames else range(int(B_.frames.split('-')[0]),int(B_.frames.split('-')[1])+1)
def loop(setup,key=None):
    os.makedirs(f'{B_.out}/{NAME}',exist_ok=True); done={}
    for i in FR:
        p=f'{B_.out}/{NAME}/{i:04d}.png'; k=key(i) if key else i
        if os.path.exists(p) and not B_.stills: done[k]=p; continue
        if k in done: shutil.copy(done[k],p); continue
        t=time.time(); setup(i); S.cycles.seed=i; S.render.filepath=p; bpy.ops.render.render(write_still=True); done[k]=p; print(f'@@ {NAME} {i} {time.time()-t:.1f}s',flush=True)

if NAME=='headsec':
    # ------------------------------------------------ section.py with this pin's numbers: 21.5 mm bar, bore opens to 22.2 mm for the grip
    src=open(f'{HERE}/section.py').read()
    def sub(a,b,n=1):
        global src; assert src.count(a)>=1,a; src=src.replace(a,b) if n==0 else src.replace(a,b,n)
    sub("R0=.011; RH=.020; GAP=.0015; CAV=.0125;","R0=.01075; RG_=.0111; RH=.02025; GAP=.0015; CAV=.0121;"); sub("RS=(RH**2+CAV**2)/(2*CAV); LS=.074","RS=.0235; OFF=.010084; LS=.1176"); sub("q=h+RS-CAV","q=h+OFF"); sub("dome=face+np.sqrt(RS**2-rr**2)-(RS-CAV)","dome=np.minimum(face+CAV,face+np.sqrt(RS**2-rr**2)-OFF)"); sub("RS*math.cos(a)-(RS-CAV)) for a in np.linspace(math.asin(RH/RS),0,40)[1:]]; cv[-1]=(0,CAV)","RS*math.cos(a)-OFF) for a in np.linspace(math.asin(RH/RS),math.asin(.00775/RS),40)]; cv[-1]=(.00775,CAV); cv.append((0,CAV))"); sub("FC=H0-CAV+.0029","FC=H0-CAV+.0015")
    sub("H0=VH/(pi*R0**2)","VX=pi*(RG_**2-R0**2)*.0129; H0=(VH+VX)/(pi*R0**2)\nfill=lambda w:ss(.02,.35,w)\nRb=lambda w:lerp(R0,RG_,fill(w))")
    sub("base=R0*(1+.42","base=Rb(w)*(1+.42"); sub("np.trapezoid(pi*r*r,z)<VH:","np.trapezoid(pi*r*r,z)<VH+VX*(1-fill(w)):"); sub("z,ro,H,w=side(face); rc=","z,ro,H,w=side(face); R0=Rb(w); rc=")
    sub("'holding',[(rb,-.128),(.0384,-.128),(.0384,-.0006),(.0378,0),(rb+.0012,0),(rb+.0004,-.0004),(rb,-.0014)]","'holding',[(.0108,-.128),(.0384,-.128),(.0384,-.0006),(.0378,0),(.0124,0),(.0116,-.0004),(.0112,-.0014),(.0112,-.0129),(.0108,-.0141)]")
    sub("[(0,0),(.0104,0),(.0109,-.0005),(.0109,-.12)]","[(0,0),(.0101,0),(.0106,-.0005),(.0106,-.12)]")
    sub("co[:NSH,:,0]=RHO*R0*ch","sr=lerp(R0,Rb(w),np.clip((zs+.0155)/.0026,0,1))[:,None]; co[:NSH,:,0]=RHO*sr*ch"); sub("[R0,-LS+.0012],[R0,-.0002]","[R0,-LS+.0012],[R0,-.0145],[Rb(w),-.0129],[Rb(w),-.0002]"); sub("NO=170","NO=240"); sub("NSH=40","NSH=64")
    sub("d,T=(lerp(.90,.37,q),Vector((0,0,lerp(.018,.001,q)))) if A.collar else (lerp(1.12,.40,q),Vector((0,0,lerp(-.010,.006,q))))","d,T=(lerp(1.28,.42,q),Vector((0,0,lerp(-.052,.004,q))))")
    fm='[96+i*1.5 for i in range(368)]'; sub("for f in range(LEN):\n        h,st=setup(f)","for f in "+fm+":\n        h,st=setup(f)"); sub("s7.json","headsec.json",0); sub("stages=STAGES","stages=[0,64,176,232,368]"); src=src.split("fr=[int(x) for x in A.stills")[0]
    sys.argv=['section.py','--out',B_.out,'--res',str(B_.res),'--spp',str(B_.spp),'--threads',str(B_.threads)]+(['--meta'] if B_.meta else [])
    exec(src,globals()); F_=lambda i:96+i*1.5; loop(lambda i:setup(F_(i)),lambda i:key(F_(i))); raise SystemExit

# ------------------------------------------------ definitions of the earlier films (materials, robot-free machine parts, factory, pin mesh)
BASE=dict(cut=1,cutsec=4,furnace=1,annsec=4,table=6)[NAME]; sys.argv=['roll.py','--assets',B_.assets,'--out',B_.out,'--shot',str(BASE),'--res',str(B_.res),'--spp',str(B_.spp),'--threads',str(B_.threads)]
exec(open(f'{HERE}/roll.py').read().replace("os.path.abspath(__file__)",repr(f'{HERE}/roll.py')).split('# ------------------------------------------------ camera')[0],globals())
SEC=NAME.endswith('sec'); cd=bpy.data.cameras.new('cam'); cam=bpy.data.objects.new('cam',cd); COL.objects.link(cam); S.camera=cam; cd.clip_start=.01; cd.clip_end=100; cd.dof.use_dof=not SEC; cd.dof.aperture_blades=7; tgt=empty('focus'); cd.dof.focus_object=tgt; MOV=[cam,tgt]; UPD=lambda f:None
def look(p,t,lens,fst,f,shake=1.,focus=None):
    p,t=Vector(p),Vector(t); k=shake*(p-t).length*.0016; q=f*.045; nz=lambda a,b:mnoise.noise((a,b,0)); j=Vector((nz(q,1),nz(q,5),nz(q,9)))*k; j2=Vector((nz(q*4,2),0,nz(q*4,7)))*k*.25
    cam.location=p+j; cam.rotation_euler=(t+j*.4+j2-cam.location).to_track_quat('-Z','Y').to_euler(); cd.lens=lens; cd.dof.aperture_fstop=fst; tgt.location=Vector(focus) if focus else t
M['bar']=steel('BarSteel',(.43,.425,.41),(.22,.36),.10,scale=14,stretch=(1,1,.05),bump=.04,oil=.15); M['cutf']=steel('CutFace',(.50,.49,.47),(.34,.48),.0,scale=30,bump=.10); RB_=RBAR; M['plate']=steel('Plate',(.27,.272,.28),(.30,.44),.10,scale=5,bump=.03,oil=.1)
def rod(name,L,parent=None):      # sheared bar piece: local z = 0..L, flat ends in their own colour
    o=lathe(name,[(0,0),(RB_,0),(RB_,L),(0,L)],'bar',seg=96,parent=parent,smooth=30); o.data.materials.append(M['cutf']); o.data.polygons.foreach_set('material_index',[int(abs(p.normal.z)>.9) for p in o.data.polygons]); return o
def prism(name,poly,x0,x1,mat,loc=(0,0,0),parent=None):
    """polygon in the y-z plane extruded along x"""
    n=len(poly); v=[(x,y,z) for x in(x0,x1) for y,z in poly]; t=tessellate_polygon([[Vector((y,z,0)) for y,z in poly]]); f=[tuple(q) for q in t]+[tuple(i+n for i in q[::-1]) for q in t]+[(i,(i+1)%n,n+(i+1)%n,n+i) for i in range(n)]
    me=bpy.data.meshes.new(name); me.from_pydata(v,[],f); b=bmesh.new(); b.from_mesh(me); bmesh.ops.recalc_face_normals(b,faces=b.faces); b.to_mesh(me); b.free(); return add(name,me,mat,loc,parent=parent,smooth=35)
AXX=(0,pi/2,0)      # local z -> world +x
if CO_:      # collar parts: machined collar and sawn halves from cnc.py, in their own namespace because G means collar_geo there
    CN=dict(globals()); CN['G']=CG; _c=open(f'{HERE}/cnc.py').read(); CN.update(ZB=CG.ZB,TF=CG.TF,RA=CG.RA,RBO=CG.RB,WEB=CG.WEB,MM=1e-3); _l=lambda k: next(l for l in _c.split('\n') if l.startswith(k))
    exec(_l('RD=')+'\n'+_l("M['sawn']"),CN); M['bored']=steel('Bored',(.74,.73,.71),(.24,.28),0,scale=60,stretch=(.02,.02,1),bump=.003,oil=.2); exec(_c[_c.index('_o=G.outline(G.SEND)'):_c.index('# ------------------------------------------------ tools')],CN)
    dd=lambda L: [q for i,q in enumerate(L) if i==0 or abs(q[0]-L[i-1][0])+abs(q[1]-L[i-1][1])>2e-6]; PRE=dd([(float(a),float(b)) for a,b in zip(*CG.outline(CG.SEND))]); RFB,CHB=CN['RF_'],CN['CH']; _S=[(float(a),float(b)) for a,b in zip(*CN['SKIN'])]      # preform and machined section outlines (r,z)
    FINP=[(RFB,-CG.ZB)]+[q for q in _S if (q[0]>RFB+.0004 or q[1]>-.02) and q[0]>RFB+CHB]+[(RFB+CHB,CG.TF),(RFB,CG.TF-CHB)]; FINP=dd(FINP)
CX,CW=(.0185,.044) if CO_ else (.088,.182); KNX=.0165 if CO_ else .022
def glowmat(name,base,K,rough=.5,metal=.3,gain=1.,bumpy=0.):
    """K(m) returns the temperature socket [K]; adds incandescence to a plain surface"""
    m=N(name); m.set(Base_Color=(*base,1),Roughness=rough,Metallic=metal); k=K(m); m.l(glow(m,k),m.b.inputs['Emission Color']); m.l(m.math('MULTIPLY',m.math('POWER',m.math('DIVIDE',k,973.),9),gain),m.b.inputs['Emission Strength'])
    if bumpy: m.bump(m.noise(20,6),bumpy,.004)
    return m.m
def ptemp(axis,pts,k0=293.):
    """piecewise temperature [K] along a world axis"""
    a,b=pts[0][0],pts[-1][0]
    def K(m):
        s=m.n('SeparateXYZ'); m.l(m.n('NewGeometry').outputs['Position'],s.inputs[0]); r=m.ramp(m.math('DIVIDE',m.math('SUBTRACT',s.outputs[axis],a),b-a),[((x-a)/(b-a),(k-273.)/1000) for x,k in pts]); return m.math('ADD',m.math('MULTIPLY',r,1000),273)
    return K

if NAME=='cut':
    WS=.30; world(); factory(); Z=1.0; TT=.33; tn=math.tan(TT); EXPO=.60
    box('cbed',(1.05,.92,.66),(-.06,.0,.37),'macd',.02); box('plinth',(.98,.84,.08),(-.06,0,.04),'black',.006); box('ctab',(1.08,.95,.035),(-.06,0,.7175),'plate',.004); text('BAR SHEAR  40 T',.05,(-.06,-.4615,.60),(pi/2,0,0),'white')
    box('col',(.30,.20,.68),(.02,.30,1.07),'mac',.02); box('head',(.26,.50,.20),(.03,.15,1.44),'mac',.02,seg=5); cyl('cyl',.075,.26,(.03,.0,1.66),'macd',.01,64); cyl('cylf',.095,.025,(.03,0,1.55),'mach',.004,64)
    for k in range(8): a=2*pi*k/8; hexb('hb',.008,.012,(.03+.084*math.cos(a),.084*math.sin(a),1.568))
    for x in(-.055,.105): box('gib',(.030,.10,.24),(x,.055,1.235),'arb',.003)
    box('ped',(.092,.17,.21),(-.053,0,.838),'mac',.006); box('qh',(.085,.17,.15),(-.0525,0,Z),'tool',.004); lathe('quill',[(RB_+.0004,-.011),(RB_+.0004,-.0006),(RB_+.001,0),(.031,0),(.032,-.001),(.032,-.011)],'die',(0,0,Z),96,rot=AXX)
    for y in(-1,1):
        for z in(-1,1): cap_screw((-.010,y*.060,Z+z*.052),.007,None,(0,pi/2,0))
    RAM=empty('RAM',(0,0,Z)); n_=28; rn=RB_+.0003; kp=[(-.036,.075),(-.036,.002),(-.034,0),(-rn,0)]+[(-rn*math.cos(pi*k/n_),rn*math.sin(pi*k/n_)) for k in range(1,n_)]+[(rn,0),(.034,0),(.036,.002),(.036,.075)]; prism('knife',kp,.0009,KNX,'blade',parent=RAM)
    box('kh',(.058,.10,.13),(.030,0,.138),'tool',.004,RAM); box('kh2',(.012,.082,.024 if CO_ else .05),(KNX+.0055,0,.061 if CO_ else .050),'tool',.002,RAM); cyl('rod',.034,.34,(.03,0,.36),'chrome',.002,64,RAM)
    for y in(-.024,.024): cap_screw((KNX+.0115,y,.061 if CO_ else .050),.0055,RAM,(0,pi/2,0)); cap_screw((.059,y*1.3,.12),.0065,RAM,(0,pi/2,0)); cap_screw((.059,y*1.3,.165),.0065,RAM,(0,pi/2,0))
    # length stop, chute, shelf
    cyl('stop',.009,.085,(BL_+.0435,0,Z),'arb',.001,48,None,AXX); hexb('stopn',.014,.012,(BL_+.052,0,Z),'bolt',None,AXX); box('stopb',(.026,.30,.055),(BL_+.074,.13,Z),'mac',.005); box('stopa',(.12,.05,.055),(BL_+.022,.275,Z),'mac',.005)
    ch=empty('CH',(CX,-.105,.880)); ch.rotation_euler=(TT,0,0); box('chute',(CW,.34,.004),(0,0,-.002),'plate',.001,ch)
    for x in(-CW/2-.0015,CW/2+.0015): box('lip',(.003,.34,.024),(x,0,.008),'mach',.001,ch)
    YE=-.105-.17*math.cos(TT); ZE=.880-.17*math.sin(TT); box('shelf',(CW+.018,.185,.006),(CX,YE-.0915,ZE-.003),'plate',.001); box('shl',(CW+.018,.006,.030),(CX,YE-.186,ZE+.010),'mach',.002)
    for x in(CX-CW/2+.003,CX+CW/2-.003): box('shs',(.012,.02,ZE-.74),(x,YE-.12,(ZE+.735)/2-.003),'arb',.002); box('shs',(.012,.02,.86-.74),(x,-.055,.80),'arb',.002)
    # feed and straightening rolls
    box('fp',(.36,.03,.28),(-.34,.075,Z),'mac',.008); box('fpb',(.36,.12,.15),(-.34,.10,.81),'mac',.008); FRL=[]; KW=1.45 if CO_ else 1.
    for x in(-.20,-.32,-.44):
        for sz in(-1,1):
            e=empty('fr',(x,0,Z+sz*(.040+RB_-.004))); r=lathe('froll',[(a_,b_*KW) for a_,b_ in [(.012,-.019),(.042,-.019),(.044,-.017),(.044,-.0125),(.0385,-.006),(.0375,0),(.0385,.006),(.044,.0125),(.044,.017),(.042,.019),(.012,.019)]],'arb',seg=96,parent=e,rot=(pi/2,0,0)); cyl('fs',.012,.11,(0,.025,0),'bolt',.001,32,e,(pi/2,0,0)); hexb('fn',.015,.010,(0,-.019*KW-.005,0),'bolt',e,(pi/2,0,0)); FRL.append((e,sz))
            for k in range(4): a=2*pi*k/4; cyl('fh',.0045,.002,(.027*math.cos(a),-.019*KW+.0005,.027*math.sin(a)),'black',.0002,20,e,(pi/2,0,0))
    for k in range(3): cyl('bk',.022,.05,(-1.0-.45*k,0,Z-.022-RB_),'arb',.003,32,None,(pi/2,0,0)); box('bks',(.05,.05,.90),(-1.0-.45*k,.0,.47),'mac',.005)
    # material: pieces that will be cut + the rest of the bar, all moving with one feed
    PCS=[rod('piece%d'%k,BL_) for k in range(2)]; BAR=rod('BAR',2.6); [setattr(o,'rotation_euler',AXX) for o in PCS+[BAR]]; P_=60; F0=5
    REST=[inst('cutp',PCS[0].data,((.0008 if CO_ else .088-BL_/2)+rng.uniform(-.0015 if CO_ else -.004,.004),YE-.1825+RB_+.0002+k*2*RB_*1.004,ZE+RB_),AXX) for k in range(3)]; [(setattr(o,'rotation_mode','ZYX'),setattr(o,'rotation_euler',(rng.uniform(0,6),pi/2,0))) for o in REST]
    MOV+=PCS+[BAR,RAM]+[e for e,_ in FRL]
    def feed(f): g=(f+F0)/P_; c=math.floor(g); return BL_*(c+ss(0,20/P_,g-c))
    def knife(f): h=(f+F0)%P_; return .021 if h<23 else lerp(.021,0,((h-23)/3)**1.4) if h<26 else lerp(0,-.030,(h-26)/4) if h<30 else -.030 if h<33 else lerp(-.030,.021,ss(33,46,h))
    def piece(n,f):
        """(x of the rear end, y, z, roll angle) of piece n"""
        x=feed(f)-(n+1)*BL_; t=f-(n*P_+30-F0); tc=f-(n*P_+26-F0)
        if tc<=0: return x,0.,Z,0.
        x=0.; 
        if t<=0: return x+.0002*tc,0.,Z+knife(f),0.
        x+=.0008; SL_=.5; ts=t/24*SL_; z0=Z-.030; surf=lambda y:.880+(y+.105)*tn+RB_/math.cos(TT); zc=surf(0.); v0=.09; tf=(-v0+math.sqrt(v0*v0+2*9.8*(z0-zc)))/9.8
        if ts<tf: return x,0.,z0-v0*ts-4.9*ts*ts,0.
        a=2/3*9.8*math.sin(TT); u=ts-tf; vs=.18; s=vs*u+a*u*u/2; Ls=(0-YE)/math.cos(TT)
        if s<Ls: return x,-s*math.cos(TT),max(surf(-s*math.cos(TT)),ZE+RB_),s/RB_
        te=(-vs+math.sqrt(vs*vs+2*a*Ls))/a; q=(vs+a*te)*.92*(u-te); yr=YE-.1825+RB_+.0002+(3+n)*2*RB_*1.004; y=max(yr,YE-q); return x,y,ZE+RB_,(Ls+YE-y)/RB_
    def rig(f):
        RAM.location.z=Z+knife(f); BAR.location=(feed(f)-2*BL_-2.6,0,Z)
        for n,o in enumerate(PCS): x,y,z,a=piece(n,f); o.location=(x,y,z); o.rotation_mode='ZYX'; o.rotation_euler=(a,pi/2,0)
        for e,sz in FRL: e.rotation_euler=(0,sz*feed(f)/.0385,0)
        u=ss(-20,NF+20,f)
        if CO_: look((.30-.08*u,-.66+.06*u,1.25-.02*u),(-.008,-.055,.914),42,4.,f,1,(.02,-.03,.965)); return
        look((.47-.10*u,-.95+.08*u,1.38-.03*u),(.058,-.085,.925),37,4.,f,1,(.05,-.02,.985))
    light('key',(-1.4,-2.2,3.3),(0,0,1.),1.4,95,(1,.95,.88),.5); light('k',(-.55,-.75,1.75),(0,0,1),.45,16,(1,.96,.90),.5); light('r',(.75,.30,1.65),(.05,0,1),.20,12,(.75,.87,1),.7); light('f',(.55,-.80,1.35),(.05,0,.95),.35,6,(1,.97,.93),.35)
elif NAME=='furnace':
    WS=.26; world(); factory(); Z=1.0; EXPO=.62; W_=.25; HT=.125; D_=2.4; K=ptemp(1,[(-.05,420.),(.18,700.),(.55,930.),(1.0,973.),(2.4,985.)]); KP=ptemp(1,[(-.02,300.),(.12,480.),(.42,800.),(.75,935.),(1.2,973.)])
    M['wall']=glowmat('Refractory',(.42,.36,.30),K,.9,0.,1.05,.5)
    old=M['cold'].copy(); old.name='PinHot'; hotk=1.15; m=N.__new__(N); m.m=old; m.t=old.node_tree; m.b=next(n for n in m.t.nodes if n.type=='BSDF_PRINCIPLED'); k=KP(m); m.l(glow(m,k),m.b.inputs['Emission Color']); m.l(m.math('MULTIPLY',m.math('POWER',m.math('DIVIDE',k,973.),9),1.15),m.b.inputs['Emission Strength']); M['pinhot']=old
    M['mesh']=glowmat('Belt',(.20,.18,.165),KP,.42,.9,.75)
    y1=D_; box('fl',(.34,D_,.62),(-W_-.17,y1/2,Z+.02),'mac',.02); box('fr',(.34,D_,.62),(W_+.17,y1/2,Z+.02),'mac',.02); box('ft',(2*W_+.02,D_,.30),(0,y1/2,Z+HT+.20),'mac',.0); box('fb',(2*W_+.02,D_,.26),(0,y1/2,Z-.20),'mac',.0); box('fbase',(1.18,D_,.62),(0,y1/2+.05,.36),'macd',.015); box('ffoot',(1.10,D_-.1,.08),(0,y1/2+.05,.04),'black',.006)
    # opening frame, lining, hood
    for sx in(-1,1): box('lin',(.05,D_,HT+.08),(sx*(W_-.005),y1/2+.004,Z+HT/2-.02),'wall',0); box('fj',(.045,.035,HT+.12),(sx*(W_+.012),-.012,Z+HT/2-.01),'arb',.006)
    box('lint',(2*W_,D_,.05),(0,y1/2+.004,Z+HT+.025),'wall',0); box('linb',(2*W_,D_,.05),(0,y1/2+.004,Z-.065),'wall',0); box('endw',(2*W_,.02,.4),(0,D_-.02,Z),'wall',0); box('fjt',(2*W_+.07,.035,.045),(0,-.012,Z+HT+.028),'arb',.006)
    for i in range(7): cyl('el',.011,2*W_,(0,.30+i*.27,Z+HT-.012),'wall',.0,20,None,AXX)
    box('hood',(2*W_+.16,.16,.02),(0,-.075,Z+HT+.10),'mach',.004,rot=(-.35,0,0)); box('sign',(.62,.010,.085),(0,-.006,Z+HT+.235),'macd',.004); text('ANNEALING FURNACE',.044,(0,-.0125,Z+HT+.235),(pi/2,0,0),'white')
    q=empty('dsp',(W_+.17,-.012,Z+.16)); box('db',(.20,.03,.15),(0,0,0),'dark',.006,q); box('ds',(.165,.004,.105),(0,-.016,0),'black',.002,q); M['led']=plain('Led',(.02,.02,.02),.4,0.,3.2,(1.,.16,.02)); M['led2']=plain('Led2',(.02,.02,.02),.4,0.,1.6,(.10,.75,.35)); text('700 \u00b0C',.040,(0,-.0195,.018),(pi/2,0,0),'led',q); text('N2  ATMOSPHERE',.0135,(0,-.0195,-.030),(pi/2,0,0),'led2',q)
    for i,mm_ in enumerate(('green','amber','redl')): cyl('lp',.011,.016,(W_+.11+i*.06,-.020,Z+.045),mm_,.003,24,None,(pi/2,0,0))
    for sx in(-1,1):
        for z in(-.20,.24):
            for y_ in(0,): cap_screw((sx*(W_+.31),-.001,Z+z),.009,None,(pi/2,0,0))
    # conveyor in front of the mouth
    YF=-.92
    for sx in(-1,1): box('rail',(.028,-YF,.075),(sx*(W_-.002),YF/2-.03,Z-.045),'mac',.004); [box('cleg',(.05,.05,.92),(sx*(W_-.002),y_,.46),'mac',.004) for y_ in(-.84,-.28)]
    cyl('drum',.052,2*W_-.05,(0,YF,Z-.075),'arb',.002,64,None,AXX)
    BELT=empty('BELT',(0,0,Z)); P_=.0127; wv=.215; nr=int((2.3-YF)/P_); V=[];Fc=[]
    def wire(pts,r,m=6):
        b=len(V)
        for i,p in enumerate(pts):
            d=(np.array(pts[min(i+1,len(pts)-1)])-np.array(pts[max(i-1,0)])); d=d/np.linalg.norm(d); x=np.cross(d,(0,0,1.)); x/=max(1e-9,np.linalg.norm(x)); y=np.cross(d,x)
            for k_ in range(m): a=2*pi*k_/m; V.append(tuple(np.array(p)+(x*math.cos(a)+y*math.sin(a))*r))
        Fc.extend((b+i*m+k_,b+i*m+(k_+1)%m,b+(i+1)*m+(k_+1)%m,b+(i+1)*m+k_) for i in range(len(pts)-1) for k_ in range(m))
    nx=34; dx=2*wv/nx      # one pitch: cross rod + flattened spiral; repeated by an array
    wire([(-wv,0,-.0030),(wv,0,-.0030)],.0013); wire([(-wv+i*dx/2,(-.0015 if i%2 else P_+.0015),-.0030+(.0017 if i%4<2 else -.0017)) for i in range(2*nx+1)],.00105)
    me=bpy.data.meshes.new('beltp'); me.from_pydata(V,[],Fc); bo=add('beltm',me,'mesh',(0,YF,0),parent=BELT,smooth=60); ar=bo.modifiers.new('a','ARRAY'); ar.use_relative_offset=False; ar.use_constant_offset=True; ar.constant_offset_displace=(0,P_,0); ar.count=nr+24
    VB=.0028
    if CO_:
        PINS_=empty('PINSB',(0,0,Z)); o0=CN['finished']('FH'); ob=next(o for o in bpy.data.objects if o.name.startswith('FHb')); M['borehot']=glowmat('BoreHot',(.42,.41,.40),KP,.34,1.,1.15)
        for o,mm_ in((o0,'pinhot'),(ob,'borehot')): o.data.materials.clear(); o.data.materials.append(M[mm_]); o.hide_render=True
        for r_ in range(56):
            for c_ in range(6):
                l=((c_-2.5+(.25 if r_%2 else -.25))*.064+rng.normal(0,.0015),YF+.02+r_*.049+rng.normal(0,.0015),CG.TF-.0002); a=(pi,0,rng.uniform(0,6)); [inst('ch',o.data,l,a,PINS_) for o in(o0,ob)]
    else:
      PH0=make_pin('PH0',None,wet=-1.); PH0.data.materials.clear(); PH0.data.materials.append(M['pinhot']); PH0.hide_render=True; tl=math.asin((.02025-.01075)/.1165); PINS_=empty('PINSB',(0,0,Z))
      for r_ in range(44):
          for c_ in range(3):
              fl=(r_+c_)%2; o=inst('ph',PH0.data,parent=PINS_); mt=Matrix.Rotation(rng.normal(pi if fl else 0,.03),3,'Z')@Matrix.Rotation(pi/2+tl,3,'Y')@Matrix.Rotation(rng.uniform(0,6),3,'Z'); o.rotation_euler=mt.to_euler(); sg_=-1 if fl else 1; o.location=((c_-1)*.140-sg_*.052,YF+.02+r_*.060+rng.normal(0,.002),.02025*math.cos(tl)-.0002)
    VB=.0028; MOV+=[BELT,PINS_]
    def rig(f):
        PINS_.location.y=VB*f-.12; BELT.location.y=(VB*f)-.16; u=ss(-15,NF+15,f)
        if CO_: look((.33-.09*u,-.95+.16*u,Z+.42-.06*u),(.055,-.03,Z+.035),34,4.5,f,1,(.0,-.10,Z+.02)); return
        look((.37-.10*u,-1.10+.20*u,Z+.46-.07*u),(.015,.02,Z+.045),34,4.5,f,1,(.0,-.03,Z+.02))
    light('key',(-1.4,-2.2,3.3),(0,0,1.),1.4,80,(1,.95,.88),.5); light('in',(0,.55,Z+.10),(0,-.3,Z),.40,5.,(1.,.20,.03),.06); light('k',(-.8,-1.1,1.9),(0,-.2,1),.4,12,(1,.96,.90),.5); light('r',(.9,-.6,1.7),(0,-.2,1),.25,7,(.75,.87,1),.6)
elif NAME=='table':
    WS=.40; world(); factory(); EXPO=.45; light('key',(-1.4,-2.2,3.3),(0,0,1.),1.4,95,(1,.95,.88),.5); light('t1',(TB.x-.7,TB.y+.55,1.55),TB,.25,12,(.8,.9,1),1.1); light('t2',(TB.x+.7,TB.y-.2,1.6),TB,.5,8,(1,.88,.72),.8)
    box('ttop',(1.0,.60,.03),(TB.x,TB.y,TB.z-.015),'plate',.004); [box('tleg',(.05,.05,.83),(TB.x+x,TB.y+y,.415),'dark',.004) for x in(-.45,.45) for y in(-.26,.26)]
    M['anne']=steel('Annealed',(.24,.235,.235),(.42,.56),.10,scale=12,bump=.06)
    if CO_:
        X_=[TB.x+dx for dx in(-.1125,-.0375,.0375,.1125)]; YT=TB.y-.135; CUT=rod('CUT',BL_); CUT.location=(X_[0],YT+.004,TB.z+.0002); HP=CN['halfpart']; HP('HPre',PRE,(X_[1],YT+.004,TB.z+CG.ZB+.0002),.10); HP('HFin',FINP,(X_[2],YT+.004,TB.z+CG.ZB+.0002),-.06)
        for n_ in('HPre','HFin'): b=bmesh.new(); m_=bpy.data.objects[n_].data; b.from_mesh(m_); bmesh.ops.remove_doubles(b,verts=b.verts,dist=1e-7); b.to_mesh(m_); b.free()      # one vertex on the axis
        FA=CN['finished']('FA'); fb=next(o for o in bpy.data.objects if o.name.startswith('FAb')); [(o.data.materials.clear(),o.data.materials.append(M['anne'])) for o in(FA,fb)]; t=math.asin((CG.RF-CG.RB)/CG.ZB); FA.rotation_euler=(pi/2-t,0,-.42); FA.location=(X_[3],YT-.004,TB.z+CG.RF)
        for i in range(11):
            for j in range(4): l=(TB.x-.30+i*.056+(j%2)*.028,TB.y+.010+j*.052,TB.z+CG.TF); a=(pi,0,rng.uniform(0,6)); [inst('fin',o.data,l,a) for o in(FA,fb)]
        def rig(f): u=ss(-12,NF+12,f); look((TB.x-.030+.055*u,TB.y-.660+.02*u,TB.z+.270-.02*u),(TB.x,TB.y-.135,TB.z-.010),66,9.,f,.8,(TB.x,YT-.01,TB.z+.018))
    def lying(name,d,x,y,rz,mat=None):
        o=make_pin(name,d,wet=-1.); t=math.asin((.02025-(.01095 if d==0. else .01075))/.1165); m=Matrix.Rotation(rz,3,'Z')@Matrix.Rotation(pi/2+t,3,'Y')@Matrix.Rotation(.7,3,'Z'); o.rotation_euler=m.to_euler(); o.location=(x,y,TB.z+.02025*math.cos(t)+.0002)
        if mat: o.data.materials.clear(); o.data.materials.append(M[mat])
        return o
    if not CO_:
        X0=TB.x-.075; Y=[TB.y-.055+dy for dy in(0,-.052,-.107,-.162)]; CUT=rod('CUT',BL_); CUT.rotation_euler=(Matrix.Rotation(.05,3,'Z')@Matrix.Rotation(pi/2,3,'Y')@Matrix.Rotation(.4,3,'Z')).to_euler(); CUT.location=(X0-.022,Y[0],TB.z+RB_+.0002); FO=lying('FO',None,X0,Y[1],.05); AN=lying('AN',None,X0,Y[2],.05,'anne'); FI=lying('FI',0.,X0,Y[3],.05)
        for i in range(9):
            for j in range(3): inst('fin',FI.data,(TB.x-.36+i*.052+(j%2)*.026,TB.y+.065+j*.050,TB.z+.0136),(0,0,rng.uniform(0,6)))
        RS_=empty('RSET',(TB.x+.255,TB.y+.055,TB.z+.0002-G.GR[0])); [inst('rs_'+z,roll_mesh(0,z),parent=RS_) for z,_ in ZONES]; lathe('rcore',[(.0348,.0),(.0348,.105),(.0338,.106),(.027,.106),(.026,.105),(.026,0)],'arb',(RS_.location.x,RS_.location.y,TB.z+.0003),96)
        def rig(f): u=ss(-12,NF+12,f); look((TB.x-.010+.045*u,TB.y-.640+.03*u,TB.z+.330-.03*u),(TB.x+.028+.004*u,TB.y-.128,TB.z+.000),58,9.,f,.8,(TB.x,TB.y-.13,TB.z+.018))
else:
    # ------------------------------------------------ shared by the two flat sections
    MF=dict(M); src=open(f'{HERE}/section.py').read(); cutx=lambda a,b: src.split(a)[1].split(b)[0]; exec(cutx('# ------------------------------------------------ materials\n','rb=.0159 if A.collar'),globals()); M={**MF,**M}; exec(cutx('# ------------------------------------------------ light, backdrop, camera\n','cd=bpy.data.cameras'),globals()); EXPO=.45
    def slab(name,x0,x1,z0,z1,cut_,parent=None,depth=.05,b=.0006,skin_='tool'):
        """block cut by the picture plane y=0"""
        P=[(x0+b,z0),(x1-b,z0),(x1,z0+b),(x1,z1-b),(x1-b,z1),(x0+b,z1),(x0,z1-b),(x0,z0+b)]; n=8; v=[(x,y,z) for y in(-.00002,depth) for x,z in P]; return obj(name,v,[tuple(range(8)),tuple(range(8,16))[::-1]]+[(i,n+i,n+(i+1)%n,(i+1)%n) for i in range(n)],(cut_,skin_),[0]+[1]*9,parent)
    def cam_xz(x,z,w,az=.04,el=.10):      # frame width w at the picture plane
        cd.lens=85; d=w*85/36; T=Vector((x,0,z)); cam.location=T+Vector((d*math.sin(az)*math.cos(el),-d*math.cos(az)*math.cos(el),d*math.sin(el))); cam.rotation_euler=(T-cam.location).to_track_quat('-Z','Y').to_euler()
if NAME=='cutsec':
    CL_=.0009; R=RB_; DF=.0092 if CO_ else .0062; DN=.037 if CO_ else .026; STG=[0,78,150,196,NF]; KN=empty('KN'); PD=empty('PD'); BARE=empty('BARE'); NZ_=61
    slab('q1',-.060,0,R+.0002,.046,'holdC'); slab('q2',-.060,0,-.046,-R-.0002,'holdC'); slab('h1',-.075,-.0606,R+.004,.062,'plateC'); slab('h2',-.075,-.0606,-.062,-R-.004,'plateC'); slab('h3',-.060,-.002,.0466,.062,'plateC'); slab('h4',-.060,-.002,-.062,-.0466,'plateC')
    slab('kn',CL_,.0165 if CO_ else .026,R,.060,'headC',KN); slab('kh',.0045,.060,.0606,.150,'ringC',KN); slab('pad',.002,.0165 if CO_ else .022,-.040,-R-.0001,'sleeveC',PD); slab('pad2',.006,.0145 if CO_ else .018,-.150,-.0406,'ringC',PD); slab('stop',BL_,BL_+.045,-.010,.010,'pin')
    z_=R*np.sin(np.linspace(-pi/2,pi/2,NZ_)); ph_=np.linspace(0,pi,49); XL=-np.r_[np.geomspace(.00012,.32,80)[::-1],0.]; XR=np.r_[0.,np.geomspace(.00012,BL_,90)]
    def defo(x,z,d,left):
        """displacement of the bar near the shear plane for a knife that has sunk d into it"""
        q=np.clip((z+R)/(2*R),0,1); core=np.sin(pi*q)**.8; dd_=min(d,DF); roll=min(dd_*.5,.0010); a=core*dd_*.5+(1-core)*np.where(left,q,1-q)*roll; w=.0016+.0022*core; e=np.exp(-np.abs(x)/w); xb=CL_*q+.00016*core*np.sin(z*2100)*(dd_/DF)
        return x+xb*np.exp(-np.abs(x)/.004), z-(a*e if left else d-a*e)
    PCE={}
    for nm,X in(('L',XL),('R',XR)):
        n=len(X); f_=[(i*NZ_+k,(i+1)*NZ_+k,(i+1)*NZ_+k+1,i*NZ_+k+1) for i in range(n-1) for k in range(NZ_-1)]; fo=obj('face'+nm,np.zeros((n*NZ_,3)).tolist(),f_,('etch',),smooth=60); r_=np.stack([np.tile(z_,n),np.zeros(n*NZ_),np.repeat(X,NZ_)],-1); fo.data.attributes.new('rest','FLOAT_VECTOR','POINT').data.foreach_set('vector',r_.ravel().astype('f'))
        m_=len(ph_); f_=[(i*m_+k,(i+1)*m_+k,(i+1)*m_+k+1,i*m_+k+1) for i in range(n-1) for k in range(m_-1)]; sk=obj('skin'+nm,np.zeros((n*m_,3)).tolist(),f_,('skin',)); sk.data.shade_smooth()
        i0=0 if nm=='R' else n-1; ef=obj('end'+nm,np.zeros((2*m_,3)).tolist(),[(k,k+1,m_+k+1,m_+k) for k in range(m_-1)],('skin',)); PCE[nm]=(X,fo,sk,ef,i0)
    def bar(d,feed_,gap=0.):
        for nm,(X,fo,sk,ef,i0) in PCE.items():
            left=nm=='L'; ox=feed_-BL_+(gap if not left else 0.); D_=d if feed_>=BL_-1e-9 else 0.; x,z=np.repeat(X,NZ_),np.tile(z_,len(X)); u,v=defo(x,z,D_,left); u=np.where(D_>0,u,x); co=np.stack([u+ox,np.full(u.size,-.00004),v],-1); fo.data.vertices.foreach_set('co',co.ravel()); fo.data.update()
            m_=len(ph_); x,z,y=np.repeat(X,m_),np.tile(R*np.cos(ph_),len(X)),np.tile(R*np.sin(ph_),len(X)); u,v=defo(x,z,D_,left); u=np.where(D_>0,u,x); co=np.stack([u+ox,y,v],-1); sk.data.vertices.foreach_set('co',co.ravel()); sk.data.update(); c_=co.reshape(len(X),m_,3)[i0]; ef.data.vertices.foreach_set('co',np.concatenate([c_,c_*(1,0,1)]).ravel()); ef.data.update()
    # until the bar has reached the stop the left piece must reach back far enough: the bar slides in from the left behind the quill
    def dk(f):      # knife sink: <0 above the bar
        if f<=84: return -.016
        if f<=112: return lerp(-.016,0,ss(84,112,f))
        if f<=166: return DF*(f-112)/54
        return lerp(DF,DN,ss(164,184,f)) if f<186 else DN
    def st(f): d=dk(f); return d,lerp(BL_*.30,BL_,ss(6,60,f)),.0012*ss(168,190,f)
    def kz(f): return -dk(f) if f<206 else lerp(-DN,.016,ss(206,236,f))
    KF=[(0,.040,-.012,.36),(70,.040,-.012,.36),(108,.006,-.007,.120),(160,.004,-.007,.105),(176,.004,-.008,.110),(216,.045,-.020,.36),(NF,.045,-.020,.36)]
    if CO_: KF=[(0,.012,-.020,.30),(70,.012,-.020,.30),(108,.0065,-.007,.130),(160,.0065,-.007,.125),(176,.008,-.0135,.156),(216,.012,-.026,.30),(NF,.012,-.026,.30)]
    def setup(i):
        d,fe,g=st(i); bar(max(0,d),fe,g); KN.location.z=kz(i); PD.location.z=-max(0,d); a,b=[(p,q) for p,q in zip(KF,KF[1:]) if p[0]<=i<=q[0]][0]; u=ss(a[0],b[0],i); cam_xz(lerp(a[1],b[1],u),lerp(a[2],b[2],u),math.exp(lerp(math.log(a[3]),math.log(b[3]),u)))
        return d,fe
    def keyf(i): return tuple(round(x,7) for x in(*st(i),kz(i)))+(() if i<70 or i>216 else (i,))
    def points(i,s):
        d=max(0,s[0]); x0=s[1]-BL_; Z_=lambda x,z:(x,z); return dict(bar=((-.045 if CO_ else x0+.055),.004-(0 if CO_ else d)),knife=(.010 if CO_ else .013,kz(i)+R+.022),quill=(-.030,.030),pad=(.010 if CO_ else .012,(-.030 if CO_ else -.026)-d),stop=(BL_+.018,.004),edge=(CL_,kz(i)+R),edge2=(0,-R),zone=(.0004,-d/2),face=((.0016,.004-d) if CO_ else (.0006,R*.3-d*.5)),eL=(0,-R-d),eR=(BL_,-R-d),tL=(BL_*.62,R-d),bL=(BL_*.62,-R-d),burn=(0,R-.002)),dict(sink=round(1e3*min(d,DF),2),brk=int(i>165))
elif NAME=='annsec':
    STG=[0,104,188,NF]; X0,X1=-.72,.74; TP=[(X0-.02,293.),(X0+.10,430.),(-.36,850.),(-.24,962.),(.20,973.),(.30,935.),(.52,640.),(X1,360.)]; KA=ptemp(0,TP)
    pin_=glowmat('PinT',(.20,.20,.207),KA,.45,.5,.38); M['pinT']=pin_; M['muf']=glowmat('Muffle',(.10,.095,.09),KA,.8,0.,.16,.2); M['insC']=mat('InsCut',(.17,.115,.06),.8,0.,True); M['jackC']=mat('JackCut',(.02,.075,.19),.42,.25,True); M['coolw']=mat('Water',(.02,.22,.42),.2,0.); M['elem']=plain('Elem',(.1,.03,.01),.5,0.,2.6,(1.,.17,.02)); M['shell']=mat('Shell',(.06,.065,.072),.5,.4,True)
    XH=.255
    for s_ in(1,-1):
        z0,z1=(.058,.140) if s_>0 else (-.140,-.052); slab('ins',X0,XH,z0,z1,'insC',depth=.10); slab('sh',X0,XH,*((.1405,.150) if s_>0 else (-.150,-.1405)),'shell',depth=.10)
        a,b=(.058,.110) if s_>0 else (-.104,-.052); slab('jk',XH+.001,X1,a,b,'jackC',depth=.10); slab('wt',XH+.014,X1-.013,a+.012,b-.012,'coolw',None,.004);
        for k in range(9): x=X0+.10+k*.095; o=lathe('el',[(0,-.02),(.0085,-.02),(.0085,.05),(0,.05)],'elem',(x,0,(.072 if s_>0 else -.066)),32,rot=(-pi/2,0,0)); ho=lathe('eh',[(.0125,0),(.0128,-.0003)],'black',(x,-.0004,(.072 if s_>0 else -.066)),32,rot=(-pi/2,0,0)); q=lathe('ehd',[(0,0),(.0125,0)],'black',(x,-.0006,(.072 if s_>0 else -.066)),32,rot=(-pi/2,0,0)); o.location.y=-.002
    for o in bpy.data.objects:
        if o.name.startswith('wt'): o.location.y=-.0006
    B2=obj('rear',[(X0,.05,-.056),(X1,.05,-.056),(X1,.05,.060),(X0,.05,.060)],[(0,1,2,3)],('muf',))
    # belt links, rollers, pins
    LK=empty('LK'); P2=.0150; zb=-.0245; lk=lathe('lk',[(0,-.004),(.0026,-.004),(.0026,.05),(0,.05)],'tool',(0,0,zb),16,rot=(-pi/2,0,0),parent=LK); lk.hide_render=True
    for k in range(-62,66): inst('lk',lk.data,(k*P2,0,zb),(-pi/2,0,0),LK)
    box('strand',(1.92,.04,.0016),(.01,.022,zb),'tool',0)
    for x in(X0-.17,X1+.19): lathe('dr',[(0,-.006),(.030,-.006),(.031,-.005),(.031,.05),(0,.05)],'tool',(x,0,zb-.034),64,rot=(-pi/2,0,0))
    pr=G.head()[1:]; prof=[(0,-.0136)]+[(float(a),float(b)) for a,b in pr]+[(G.R0,G.SA+.001),(G.R0,G.SE-.0026),(G.R0-.0022,G.SE),(0,G.SE)]; pm=lathe('pp',prof,'pinT',seg=64); pm.hide_render=True; tl=math.asin((.02025-.01075)/.1165); PG_=empty('PG'); SPC=.205
    if CO_:
        ho_=CN['halfpart']('hc',[(a,-b) for a,b in FINP[::-1]],(0,0,0),0.); hm=[o for o in bpy.data.objects if o.name.startswith('hc')]; M['pinF']=glowmat('PinF',(.42,.42,.43),KA,.5,.25,.38)
        for o in hm: o.data.materials.clear(); o.data.materials.append(M['pinF' if 'cut' in o.name else 'pinT']); o.hide_render=True
        for k in range(-16,17):
            for o in hm: q=inst('hq',o.data,(k*.125,0 if 'cut' in o.name else .0003,zb+.0026+CG.TF*2.2),(0,0,0),PG_); q.scale=(2.2,2.2,2.2)
    else:
      for k in range(-9,10): inst('pp',pm.data,(k*SPC-.052,0,zb+.0026+.02025*math.cos(tl)),(0,pi/2+tl,0),PG_)
    def hx(i): return lerp(-.86,.86,i/(NF-1))
    KT=lambda x: float(np.interp(x,[a for a,_ in TP],[b for _,b in TP]))-273.
    light((-.6,-1.6,1.4),(0,0,0),1.0,15,(1,.96,.9),.8); light((1.0,-1.4,.5),(0,0,0),.4,6,(.75,.87,1),.9)
    def setup(i): x=hx(i); PG_.location.x=x; LK.location.x=((x+.86)%P2); cam_xz(.012,.084,1.66,.0,.04); return x
    keyf=None
    def points(i,x): return dict(pin=((x,.042) if CO_ else (x+.01,.010)),top=(x,.022),h0=(X0,.150),h1=(-.24,.150),h2=(XH-.03,.150),h3=(X1,.110),el=(X0+.10+2*.095,-.066),belt=(.62,zb),ins=(-.10,-.120),jack=(.50,.085),mouth=(X0,.0)),dict(T=round(KT(x),1),x=round(x,4))
if B_.meta:
    if SEC:
        o_=[]
        for i in range(NF):
            s=setup(i); bpy.context.view_layer.update(); P,ex=points(i,s); px={}
            for k,(x,z) in P.items(): c_=world_to_camera_view(S,cam,Vector((x,-.0001,z))); px[k]=(round(c_.x*1920,2),round((1-c_.y)*1080,2))
            o_.append(dict(p=px,**ex))
    else:
        STG=[0,NF]; o_=[]
        for i in range(NF):
            rig(i); bpy.context.view_layer.update(); P={}
            if NAME=='table':
                up=lambda m,s,r: m@Vector((0,0,s))+Vector((0,-.2*r,.97*r)); P=dict(('p%d'%k,Vector((x,YT-.02,TB.z))) for k,x in enumerate(X_)) if CO_ else dict(cut=up(CUT.matrix_world,BL_-.014,RB_),forge=up(FO.matrix_world,.104,.0107),ann=up(AN.matrix_world,.104,.0107),roll=up(FI.matrix_world,.104,.0107))
            px={}
            for k,v in P.items(): c_=world_to_camera_view(S,cam,v); px[k]=(round(c_.x*1920,2),round((1-c_.y)*1080,2))
            o_.append(dict(p=px))
    os.makedirs(B_.out,exist_ok=True); json.dump(dict(stages=STG,blank=BL_*1e3,mass=VOL*7.85e6,frames=o_),open(f'{B_.out}/{NAME}.json','w')); print('meta ok',NAME,'blank %.1f mm, %.0f g'%(BL_*1e3,VOL*7.85e6)); raise SystemExit

# ------------------------------------------------ render
R_=S.render; R_.engine='CYCLES'; c=S.cycles; c.device='CPU'; c.samples=B_.spp; c.use_adaptive_sampling=True; c.adaptive_threshold=.04 if SEC else .05; c.adaptive_min_samples=6; c.use_denoising=True; c.denoiser='OPENIMAGEDENOISE'; c.denoising_input_passes='RGB_ALBEDO_NORMAL'; c.denoising_quality='HIGH'; c.denoising_prefilter='FAST'
c.max_bounces=3 if SEC else 4; c.diffuse_bounces=1 if SEC else 2; c.glossy_bounces=2 if SEC else 3; c.transmission_bounces=4; c.transparent_max_bounces=6; c.sample_clamp_indirect=4; c.blur_glossy=.6; c.caustics_reflective=c.caustics_refractive=False; c.use_light_tree=True
R_.resolution_x=B_.res; R_.resolution_y=B_.res*9//16; R_.fps=24; R_.use_persistent_data=True; R_.use_motion_blur=not SEC; R_.motion_blur_shutter=.5; R_.image_settings.file_format='PNG'
if B_.threads: R_.threads_mode='FIXED'; R_.threads=B_.threads
S.view_settings.view_transform='AgX'; S.view_settings.look='AgX - Punchy'; S.view_settings.exposure=EXPO; S.frame_start=0; S.frame_end=NF-1
if not SEC:
    for f in range(-1,NF+2):
        rig(f)
        for o in MOV: o.keyframe_insert('location',frame=f); o.keyframe_insert('rotation_euler',frame=f)
    def setup(i): S.frame_set(i)
    loop(setup)
else: loop(setup,keyf)
