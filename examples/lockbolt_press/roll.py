"""Rolling the grooves of a 7/8 in brazier-head lockbolt pin on a two-spindle thread-rolling machine (pull | break-off | grip rolls).
usage: python roll.py --assets DIR --out DIR --shot 1..6 [--frames a-b] [--stills 1,2] [--res W] [--spp N] [--threads N] [--meta]
shot 4 is the cutaway; --meta writes the label positions (s4.json / s6.json). Needs bpy==5.3.1, numpy.
Materials, robot and factory come from forge.py, section helpers from section.py, groove shapes from roll_geo.py. Units: metres.
Pin frame: local z = s = distance from the bearing face, z -> world +Y; the two spindles lie left and right of it."""
import sys, os, json
HERE=os.path.dirname(os.path.abspath(__file__)); META='--meta' in sys.argv; sys.argv=[a for a in sys.argv if a!='--meta']+['--cold']
exec(open(f'{HERE}/forge.py').read().split('SL=press();')[0],globals())          # definitions only, builds nothing
sys.path.insert(0,HERE); import roll_geo as G
from mathutils.geometry import tessellate_polygon
from bpy_extras.object_utils import world_to_camera_view
LEN={1:100,2:84,3:112,4:640,5:88,6:150}[SHOT]; MM=1e-3; Y0=-.060; C=Vector((0,0,1.12)); AX=(-pi/2,0,0); NST=G.NST
M['mac']=paint('RollerWhite',(.20,.225,.24),.12,.34,.22); M['macd']=paint('RollerBlue',(.02,.085,.16),.22,.32,.25); M['roll']=steel('RollSteel',(.34,.34,.345),(.20,.27),.02,scale=20,bump=.004,oil=.6)
M['rside']=steel('RollSide',(.26,.26,.265),(.27,.33),.05,scale=12,bump=.006,oil=.4); M['arb']=steel('Arbor',(.30,.30,.305),(.24,.30),0,scale=20,bump=.005,oil=.5); M['blade']=steel('Blade',(.46,.46,.47),(.20,.28),0,scale=25,bump=.004,oil=.6)
M['wat']=M['oil']

# ------------------------------------------------ the pin: one height field r(s, angle), same topology for every roll position
_h=G.head(); _s1=np.r_[np.arange(G.SA+.0002,G.SE,.00011),G.SE]; SG=160; TH=np.arange(SG)*2*pi/SG
def pin_rows(d,turn):
    """(r, s) rows for the whole pin at the angles turn*2pi; d = how far the rolls stand off, None = blank"""
    if d is None: r=(G.R0-G.tailcut(_s1))[:,None]+0*turn; e=r+1.
    else: c=G.crest(d) if d<3.25*MM else (G.R0,)*2; r=G.shape(_s1[:,None],turn[None],d,c); e=G.env(_s1[:,None],turn[None])+d
    R=np.concatenate([np.repeat(_h[:,:1],len(turn),1),r,np.zeros((1,len(turn)))+1e-6]); Z=np.r_[_h[:,1],_s1,G.SE]; return R,Z,np.concatenate([np.full((len(_h),len(turn)),.42),np.clip(.42+(r+.00012-e)/.00015,.42,.88),np.full((1,len(turn)),.35)])
def make_pin(name='PIN',d=None,parent=None,wet=.4):
    R,Z,b=pin_rows(d,TH/2/pi); n=len(Z); me=bpy.data.meshes.new(name); co=pin_co(R,Z); k=np.arange(SG); q=(k+1)%SG; i=np.arange(n-1)[:,None]*SG; F=np.stack([i+k,i+q,i+SG+q,i+SG+k],-1).reshape(-1,4)
    me.from_pydata(co.tolist(),[],F.tolist())
    for a,t in(('rest','FLOAT_VECTOR'),('burn','FLOAT'),('wet','FLOAT')): me.attributes.new(a,t,'POINT')
    me.attributes['rest'].data.foreach_set('vector',co.ravel()); me.attributes['wet'].data.foreach_set('value',np.full(n*SG,wet,'f')); me.attributes['burn'].data.foreach_set('value',b.ravel().astype('f')); o=add(name,me,'cold',parent=parent,smooth=0); me.shade_smooth(); me.set_sharp_from_angle(angle=1.1); return o
def pin_co(R,Z): return np.stack([R*np.cos(TH),R*np.sin(TH),np.repeat(Z[:,None],SG,1)],-1).reshape(-1,3)
def set_pin(o,d):
    R,Z,b=pin_rows(d,TH/2/pi); o.data.vertices.foreach_set('co',pin_co(R,Z).ravel()); o.data.attributes['burn'].data.foreach_set('value',b.ravel().astype('f')); o.data.update()

# ------------------------------------------------ rolls
RBO=.035
ZONES=(('grip',G.GR),('centre',G.CR),('pull',G.PR))
def roll_mesh(side,zone,n=288,step=.00024,half=False,mats=None):
    """true groove surface: helical for grip and pull, plain ring for the centre roll"""
    a,b=dict(ZONES)[zone]; th=np.arange(n)*2*pi/n; ld=NST*dict(grip=G.PG,pull=G.PP).get(zone,0.); w=int(round(ld/step)); step=ld/w if w else step; m=int(np.ceil((b-a+ld)/step))+1      # rows follow the helix, clipped at the two faces
    s=np.clip(a+np.arange(m)[:,None]*step-ld*th[None]/2/pi,a,b); R=G.ROLL[side](s,th[None]); ch=np.minimum(np.minimum(s-a,b-s),.0008)
    if ld: R=np.minimum(R,G.CD-G.CAPR+.0045+ch)
    s=np.concatenate([s,s*0+b]); R=np.concatenate([R,R*0+RBO]); m0=np.concatenate([np.full((1,n),a),s]); R=np.concatenate([np.full((1,n),RBO),R]); R=R[:m+2]; Z=m0[:m+2]; v=np.stack([R*np.cos(th),R*np.sin(th),Z],-1).reshape(-1,3); k=np.arange(n-1); i=np.arange(m+1)[:,None]*n; F=np.stack([i+k,i+k+1,i+n+k+1,i+n+k],-1).reshape(-1,4)
    j=lambda x:np.where((x<=0)|(x>m),x,np.minimum(x+0,m)); up=lambda x: x if x==0 or x==m+1 else x-w if x-w>=1 else 1      # across the seam a row continues w rows lower
    F=np.concatenate([F,np.array([(x*n+n-1,up(x)*n,up(x+1)*n,(x+1)*n+n-1) for x in range(m+1)])]).tolist(); F=[tuple(dict.fromkeys(q)) for q in F]; F=[q for q in F if len(q)>2]
    me=bpy.data.meshes.new('roll_%s%d'%(zone,side)); me.from_pydata(v.tolist(),[],F); me.materials.append(M['roll']); me.materials.append(M['rside']); zc=v[:,2]; mi=[int(max(zc[list(q)])-min(zc[list(q)])<1e-7) for q in F]; me.polygons.foreach_set('material_index',mi); me.shade_smooth(); me.set_sharp_from_angle(angle=.55); return me
def spindle_set(side,parent):
    """arbor with the three rolls, spacers, nut; rotates about local z"""
    e=empty('SPN%d'%side,(0,0,0),parent)
    for z,_ in ZONES: inst('roll_'+z,roll_mesh(side,z),parent=e)
    cyl('arbor',.0349,.36,(0,0,.08),'arb',.001,96,e); lathe('spf',[(.035,-.0045),(.052,-.0045),(.0535,-.003),(.0535,.0118),(.052,.0130),(.035,.0130)],'arb',seg=96,parent=e); lathe('spb',[(.035,.1192),(.060,.1192),(.0615,.1205),(.0615,.146),(.035,.146)],'arb',seg=96,parent=e)
    box('key',(.008,.010,.10),(.0372,0,.066),'bolt',.0008,e)
    lathe('nut',[(0,-.102),(.018,-.102),(.0225,-.099),(.0225,-.0735),(.0349,-.0735)],'arb',seg=6,parent=e,smooth=20)
    for k in range(3): a=2*pi*k/3; cyl('fh',.0032,.002,(.045*math.cos(a),.045*math.sin(a),-.0045),'black',.0002,16,e)
    return e
def machine():
    """two opposed roll slides on a common bed; returns [(slide, spindle, sign)]"""
    F=empty('FRAME',C+Vector((0,Y0,0))); out=[]
    box('bed',(1.16,.92,.62),(0,.22,.44),'macd',.02); box('plinth',(1.08,.84,.12),(0,.22,.06),'black',.008); box('pan',(1.22,.98,.03),(0,.22,.765),'mach',.006); box('panl',(1.22,.02,.05),(0,-.27,.80),'macd',.006)
    for sx in(-1,1): box('pans',(.02,.98,.05),(sx*.61,.22,.80),'macd',.006)
    box('ways',(1.02,.10,.05),(0,.02,.80),'arb',.003); box('ways',(1.02,.10,.05),(0,.42,.80),'arb',.003)
    text('THREAD ROLLING  40 T',.055,(0,-.2415,.60),(pi/2,0,0),'white'); box('stripe',(1.10,.004,.02),(0,-.2405,.52),'white',0)
    for k in range(9): box('louver',(.30,.008,.010),(0,-.242,.24+k*.024),'black',.002,rot=(.5,0,0))
    for i,sx in enumerate((1,-1)):
        s=empty('SLD%d'%i,(0,0,0)); 
        box('foot',(.33,.60,.055),(sx*.222,.21,C.z-.268),'mac',.008,s); box('hs',(.300,.40,.34),(sx*.200,.330,C.z-.035),'mac',.022,s,seg=5); lathe('hsc',[(.036,-.006),(.074,-.006),(.078,-.002),(.078,.02)],'mach',(sx*G.CD,.130,C.z),96,s,AX)
        for k in range(6): a=2*pi*k/6+.3; cap_screw((sx*G.CD+.066*math.cos(a),.124,C.z+.066*math.sin(a)),.0052,s,(pi/2,0,0))
        box('fb',(.118,.050,.215),(sx*.098,-.109,C.z-.055),'mac',.012,s,seg=4); box('fbf',(.24,.085,.04),(sx*.165,-.10,C.z-.225),'mac',.008,s); lathe('fbc',[(.0232,.0),(.040,.0),(.043,.003),(.043,.012)],'mach',(sx*G.CD,-.1405,C.z),96,s,AX)
        for k in range(4): a=2*pi*k/4+.785; cap_screw((sx*G.CD+.0335*math.cos(a),-.1405,C.z+.0335*math.sin(a)),.004,s,(pi/2,0,0))
        cyl('hyd',.085,.20,(sx*.47,.30,C.z-.03),'macd',.012,64,s,(0,pi/2,0)); cyl('hydf',.10,.03,(sx*.375,.30,C.z-.03),'mach',.004,64,s,(0,pi/2,0)); cyl('hydc',.09,.03,(sx*.58,.30,C.z-.03),'mach',.004,64,s,(0,pi/2,0)); box('hydb',(.05,.24,.30),(sx*.565,.30,.92),'macd',.01)
        for k in range(8): a=2*pi*k/8; hexb('hb',.008,.012,(sx*.355,.30+.09*math.cos(a),C.z-.03+.09*math.sin(a)),parent=s,rot=(0,pi/2,0))
        tube('hh',[(sx*.50,.30,C.z+.05),(sx*.50,.30,C.z+.12),(sx*.52,.42,C.z+.16),(sx*.50,.62,C.z+.02),(sx*.45,.68,.85)],.012,'rubber'); cyl('mot',.095,.26,(sx*.20,.66,C.z),'macd',.012,48,s,AX)
        for k in range(14): a=2*pi*k/14; box('fin',(.005,.22,.018),(sx*.20+.10*math.sin(a),.66,C.z+.10*math.cos(a)),'macd',.001,s,(0,a,0))
        box('tag',(.12,.003,.035),(sx*.222,-.0915,C.z-.265),'black',.001,s); q=empty('AX%d'%i,(sx*G.CD,Y0,C.z),s); q.rotation_euler=AX; out.append((s,spindle_set(i,q),sx))
    # work-rest blade between the rolls
    box('blade',(.0070,.112,.075),(0,Y0+.066,C.z-G.R0-.0375),'blade',.0008); box('bladeh',(.034,.13,.07),(0,Y0+.066,C.z-.150),'arb',.003); box('bladeb',(.09,.16,.12),(0,Y0+.066,C.z-.245),'mach',.004)
    for k in(-.04,.04): cap_screw((0.017,Y0+.066+k,C.z-.150),.005,None,(0,pi/2,0))
    cyl('stop',.007,.10,(0,Y0+G.SE+.0508,C.z),'arb',.001,32,None,AX)
    # rear gantry with panel, lamp and splash roof
    for sx in(-1,1): box('post',(.05,.05,.95),(sx*.56,.66,1.25),'mac',.008)
    box('beam',(1.17,.06,.09),(0,.66,1.74),'mac',.01); box('beam2',(.05,.50,.05),(-.56,.42,1.74),'mac',.008); cyl('pole',.012,.14,(.45,.66,1.85),'alu')
    for k,m in enumerate(('redl','amber','green')): cyl('lamp',.030,.052,(.45,.66,1.94+k*.054),m,.004)
    p=empty('ctl',(.86,-.18,1.34)); p.rotation_euler=(0,0,.36); box('cp',(.36,.10,.50),(0,0,0),'macd',.014,p); box('cs',(.28,.004,.19),(0,-.051,.11),'screen',.002,p); tube('carm',[(.60,.10,.90),(.78,.0,.92),(.86,-.14,.96),(.86,-.17,1.12)],.024,'mac')
    for i in range(3):
        for k in range(24): u=k/23; box('gr',(.0085,.002,.004+.052*(ss(.1,.55,u)*(1-ss(.8,.95,u)))*(1-.18*i)),(-.12+u*.24,-.0535,.045+i*.0),'green' if i==0 else 'white',0,p) if i==0 else None
    for i in range(6):
        for j in range(3): box('kb',(.026,.008,.020),(-.10+i*.036,-.053,-.03-j*.032),'grey' if (i+j)%4 else 'white',.002,p)
    cyl('esb',.032,.012,(.11,-.055,-.18),'yellow',.002,32,p,(pi/2,0,0)); cyl('es',.021,.03,(.11,-.072,-.18),'red',.007,32,p,(pi/2,0,0)); cyl('go',.018,.02,(-.09,-.06,-.18),'green',.004,24,p,(pi/2,0,0))
    return out
NOZ=(Vector((-.030,.018,.118)),Vector((.028,.052,.124)))
def nozzles():
    """two oil pipes above the gap; returns [(tip, aim)]"""
    out=[]
    for i,(q,aim) in enumerate(zip(NOZ,(Vector((-.006,-.012,.016)),Vector((.006,.030,.016))))):
        t=C+q; a=C+aim; d=(a-t).normalized(); e=empty('nz%d'%i,t); e.rotation_euler=(-d).to_track_quat('Z','Y').to_euler(); cyl('nt',.0048,.022,(0,0,.004),'copper',.0006,24,e); cyl('nb',.0085,.018,(0,0,.022),'alu',.001,6,e); tube('np',[t-d*.03,t-d*.07,Vector((t.x*2.2,.12,C.z+.22)),Vector((t.x*2.2,.40,C.z+.26)),Vector((t.x*2.2,.63,1.70))],.0065,'rubber'); out.append((t+d*.008,a))
    return out
def inst(name,me,loc=(0,0,0),rot=(0,0,0),parent=None): o=bpy.data.objects.new(name,me); COL.objects.link(o); o.location=loc; o.rotation_euler=rot; o.parent=parent; return o

# ------------------------------------------------ oil
class Spray:
    """drops with drag, drawn as blobs stretched along their path"""
    n=0
    def __init__(s,f0,p,v,b,life,slow=.4):
        s.f0,s.p,s.v,s.b,s.life,s.slow=map(np.asarray,(f0,p,v,b,life,slow)); s.me=bpy.data.meshes.new('spray'); s.o=add('SPRAY',s.me,'wat',smooth=0); T=[(0,0,1)]
        for i in range(1,5): T+=[(math.sin(pi*i/5)*math.cos(2*pi*k/8),math.sin(pi*i/5)*math.sin(2*pi*k/8),math.cos(pi*i/5)) for k in range(8)]
        T.append((0,0,-1)); s.T=np.array(T); s.F=[(0,1+k,1+(k+1)%8) for k in range(8)]+[(1+8*i+k,9+8*i+k,9+8*i+(k+1)%8,1+8*i+(k+1)%8) for i in range(3) for k in range(8)]+[(33,25+(k+1)%8,25+k) for k in range(8)]
    def frame(s,f,stick=None):
        t=(f-s.f0)/24*s.slow; m=(t>=0)&(t<s.life); K=2.2; g=np.array((0,0,-9.8)); t=t[m][:,None]; e=np.exp(-K*t); v0,p0,b=s.v[m],s.p[m],s.b[m]; v=(v0-g/K)*e+g/K; p=p0+(v0-g/K)*(1-e)/K+g*t/K
        k=np.linalg.norm(p-np.array(cam.location),axis=1)>.13; p,v,b=p[k],v[k],b[k]; sp=np.linalg.norm(v,axis=1); d=v/np.maximum(sp,1e-6)[:,None]; x=np.cross(d,(.31,.87,.37)); x/=np.linalg.norm(x,axis=1)[:,None]; y=np.cross(d,x); L=b+np.minimum(sp*s.slow/24*.28,.010); W=b*(b/L)**.25
        V=p[:,None]+s.T[None,:,0:1]*(x*W[:,None])[:,None]+s.T[None,:,1:2]*(y*W[:,None])[:,None]+s.T[None,:,2:3]*(d*L[:,None])[:,None]
        if stick is not None: q,n,r=stick; x=np.cross(n,(.31,.87,.37)); x/=np.linalg.norm(x,axis=1)[:,None]; y=np.cross(n,x); V=np.concatenate([V,q[:,None]+s.T[None,:,0:1]*(x*r[:,None])[:,None]+s.T[None,:,1:2]*(y*r[:,None])[:,None]+s.T[None,:,2:3]*(n*r[:,None]*.5)[:,None]])
        s.me.clear_geometry(); s.me.from_pydata(V.reshape(-1,3).tolist(),[],[tuple(i+34*j for i in q) for j in range(len(V)) for q in s.F]); s.me.shade_smooth(); s.me.update()
class Jet:
    def __init__(s,r): s.r=r; s.me=bpy.data.meshes.new('jet'); s.o=add('JET',s.me,'wat',smooth=0)
    def frame(s,f,a,b,sag=.012,on=1.):
        n,m=46,12; a,b=Vector(a),Vector(b); d=(b-a).normalized(); x=d.orthogonal().normalized(); y=d.cross(x); V=[]
        for i in range(n):
            u=i/(n-1)*on; c=a.lerp(b,u)-Vector((0,0,sag*u*u)); rr=s.r*(1+.10*u+(.10+.30*u)*mnoise.noise((u*9-f*1.7,s.r*900,3))); off=(x*mnoise.noise((u*5-f*.9,7,s.r*500))+y*mnoise.noise((u*5-f*.9,2,s.r*500)))*s.r*.9*u
            V+=[tuple(c+off+(x*math.cos(2*pi*k/m)+y*math.sin(2*pi*k/m))*rr*(1+.13*u*math.sin(2*k*2*pi/m+u*14-f))) for k in range(m)]
        s.me.clear_geometry(); s.me.from_pydata(V,[],[(i*m+k,i*m+(k+1)%m,(i+1)*m+(k+1)%m,(i+1)*m+k) for i in range(n-1) for k in range(m)]+[tuple(range(m))[::-1],tuple(range(n*m-m,n*m))]); s.me.shade_smooth(); s.me.update()

# ------------------------------------------------ camera
cd=bpy.data.cameras.new('cam'); cam=bpy.data.objects.new('cam',cd); COL.objects.link(cam); S.camera=cam; cd.clip_start=.01; cd.clip_end=100; cd.dof.use_dof=SHOT!=4; cd.dof.aperture_blades=7; tgt=empty('focus'); cd.dof.focus_object=tgt
def look(p,t,lens,fst,f,shake=1.,focus=None):
    p,t=Vector(p),Vector(t); k=shake*(p-t).length*.0016; q=f*.045; nz=lambda a,b:mnoise.noise((a,b,0)); j=Vector((nz(q,1),nz(q,5),nz(q,9)))*k; j2=Vector((nz(q*4,2),0,nz(q*4,7)))*k*.25
    cam.location=p+j; cam.rotation_euler=(t+j*.4+j2-cam.location).to_track_quat('-Z','Y').to_euler(); cd.lens=lens; cd.dof.aperture_fstop=fst; tgt.location=Vector(focus) if focus else t
MOV=[cam,tgt]; UPD=lambda f:None; EXPO={1:.75,2:.55,3:.62,4:.45,5:.62,6:.45}[SHOT]
def slides(d):
    for s,_,sx in MC: s.location.x=sx*d
def turn(a):      # pin turns by a, both rolls the other way at 1/8 speed
    PH.rotation_euler=(-pi/2,0,0); PIN.rotation_euler.z=a
    for i,(_,e,_x) in enumerate(MC): e.rotation_euler.z=-a/NST
JAW=-.0055; GRIP=G.head()[:,0].max()-.0145+.00325
def place(P,h):      # P = jaw centre, h = hand direction (horizontal); the pin axis follows the hand
    PH.rotation_euler=Vector(h).to_track_quat('Z','Y').to_euler(); PH.location=Vector(P)-Vector(h)*JAW
if SHOT in(1,2,3,5):
    MC=machine(); NZ=nozzles(); world(); factory(); PH=empty('PART',C+Vector((0,Y0,0))); PH.rotation_euler=AX; PIN=make_pin('PIN',0. if SHOT==5 else None,PH,wet=-1. if SHOT==1 else .45); MOV+=[PH,PIN]+[x for m in MC for x in m[:2]]
    if SHOT in(1,2): RB=Vector((0,-1.22,0)); RO=robot(); MOV+=[RO[k] for k in('yaw','a','b','w','f1','f2')]; [setattr(RO[k],'scale',(1,1,.8)) for k in('f1','f2')]
    if SHOT==1: light('key',(-1.3,-2.6,3.3),(0,-.2,1.),1.6,120,(1,.95,.88),.5); light('rimR',(2.4,-.3,2.8),(.1,0,1.1),.5,60,(.75,.87,1),1.4); light('in',(.0,-.25,1.95),(0,0,1.1),.5,14,(.93,.97,1),.3)
    else:
        light('k',(-.45,-.55,1.75),C,.40,15,(1,.96,.90),.5); light('r',(.55,.35,1.60),C,.16,9,(.75,.87,1),.6); light('t',(.05,.10,1.85),C,.35,8,(.95,.97,1),.12); light('f',(.35,-.70,1.35),C,.35,5,(1,.97,.93),.35)
if SHOT==1:
    box('icab',(.55,.55,.72),(-1.02,-1.50,.36),'grey',.012); box('ictop',(.56,.56,.02),(-1.02,-1.50,.73),'mach',.004); box('rack',(.50,.50,.02),(-1.02,-1.50,.835),'dark',.003)
    for x in(-.22,.22):
        for y in(-.22,.22): cyl('rp',.01,.09,(-1.02+x,-1.50+y,.785),'mach',.001,16)
    for i in range(6):
        for j in range(6): inst('bl',PIN.data,(-1.22+i*.08,-1.70+j*.08,.846),(pi,0,i+j*2.))
    def rig(f):
        slides(G.OPEN); u=ss(-6,78,f); a=lerp(math.radians(180),math.radians(90),ss(0,.72,u)); rr=lerp(.98,.98,u)-.18*math.sin(pi*min(1,u*1.2)); rr=lerp(rr,1.22+Y0+JAW,ss(.74,1,u)); h=Vector((math.cos(a),math.sin(a),0)); z=lerp(1.02,C.z,ss(.1,.6,u))+.12*math.sin(pi*u)*(1-ss(.6,.9,u)); P=Vector((RB.x+rr*h.x,RB.y+rr*h.y,z)); pose(RO,P,GRIP); RO['w'].rotation_euler.x=pi/2; place(P,h)
        v=ss(-14,LEN+20,f); look((1.62-.42*v,-2.95+.42*v,1.98-.06*v),(.04-.05*v,-.42,1.10),31,2.8,f,1.2,(.0,-.35,1.15))
elif SHOT==2:
    def rig(f):
        slides(G.OPEN); y=lerp(-.150,0,ss(-8,34,f)); op=.010*ss(42,50,f); back=-.34*ss(50,78,f); P=C+Vector((0,Y0+JAW+y,.0004*(1-ss(30,40,f)))); h=Vector((0,1,0)); place(P,h); pose(RO,P+Vector((0,back,0)),GRIP+op); RO['w'].rotation_euler.x=pi/2
        u=ss(-12,LEN+10,f); look((.135-.04*u,-.330+.02*u,C.z+.330-.02*u),(.004,-.022,C.z-.004),58,4.5,f,1,(.0,-.03,C.z+.010))
elif SHOT==3:
    def dd(f): return lerp(G.OPEN,3.3*MM,ss(-10,14,f)) if f<14 else max(0.,lerp(3.3*MM,0,(f-14)/80))      # infeed
    J=[Jet(.0034),Jet(.0030)]; g=np.random.default_rng(5); n=2600; f0=g.uniform(-30,LEN,n); sd=g.choice([-1,1],n); a=g.uniform(-.5,.9,n); r=.0872; ax=g.uniform(-.045,.056,n); W=np.stack([sd*(G.CD-r*np.cos(a)),ax,C.z+r*np.sin(a)],-1); tg=np.stack([sd*np.sin(a),0*a,np.cos(a)],-1)*np.where(sd>0,-1,1)[:,None]; V=g.lognormal(math.log(.55),.5,n)[:,None]
    v=tg*V+np.stack([g.normal(0,.10,n),g.normal(0,.16,n),g.uniform(.0,.35,n)],-1); SPR=Spray(f0,W,v,np.minimum(.0015,g.lognormal(math.log(.00042),.5,n)),g.uniform(.10,.4,n))
    for o in(J[0].o,J[1].o,SPR.o): o.data.materials.clear(); o.data.materials.append(M['oil'])
    def rig(f):
        slides(dd(f)); turn(.62*f); u=ss(-15,LEN+12,f); look((.110-.04*u,-.215+.03*u,C.z+.300-.02*u),(.002,-.006,C.z-.002),70,5.6,f,1.1,(.0,-.010,C.z+.010))
    def UPD(f):
        set_pin(PIN,dd(f)); SPR.frame(f)
        for j,(t,q) in zip(J,NZ): j.frame(f,t,q,.004)
elif SHOT==5:
    g=np.random.default_rng(6); n=60; f0=g.uniform(-20,LEN,n); s=g.uniform(0,.11,n); p=np.stack([g.normal(0,.003,n),Y0+s,np.full(n,C.z-.0108)],-1); SPR=Spray(f0,p,np.zeros((n,3)),np.minimum(.0014,g.lognormal(math.log(.0008),.3,n)),np.full(n,.6),.45); SPR.o.data.materials.clear(); SPR.o.data.materials.append(M['oil'])
    m=260; th=g.uniform(.1*pi,.9*pi,m); s=g.uniform(.0,.117,m); rr=np.interp(s,_s1,G.shape(_s1,np.zeros_like(_s1),0.,G.crest(0.))); WS_=(np.stack([rr*np.cos(th),Y0+s,C.z+rr*np.sin(th)],-1),np.stack([np.cos(th),0*th,np.sin(th)],-1),np.minimum(.0012,g.lognormal(math.log(.0005),.5,m)))
    def rig(f): slides(lerp(0,G.OPEN*1.6,ss(4,44,f))); turn(1.1+1.6*(1-math.exp(-f/9))); u=ss(-10,LEN+10,f); look((.100-.02*u,-.215+.05*u,C.z+.270-.02*u),(.0,-.008+.006*u,C.z-.002),68,6.,f,1,(.0,-.012+.01*u,C.z+.010))
    def UPD(f): SPR.frame(f,WS_ if f>40 else None)
elif SHOT==6:
    world(); factory(); light('key',(-1.4,-2.2,3.3),(0,0,1.),1.4,95,(1,.95,.88),.5); light('t1',(TB.x-.7,TB.y+.55,1.55),TB,.25,12,(.8,.9,1),1.1); light('t2',(TB.x+.7,TB.y-.2,1.6),TB,.5,8,(1,.88,.72),.8)
    box('ttop',(1.0,.60,.03),(TB.x,TB.y,TB.z-.015),'mach',.004)
    for x in(-.45,.45):
        for y in(-.26,.26): box('tleg',(.05,.05,.83),(TB.x+x,TB.y+y,.415),'dark',.004)
    def lying(name,d,x,y,rz):      # rests on the head rim and the tail
        o=make_pin(name,d,wet=-1.); t=math.asin((.02025-.01095)/.1165); o.rotation_mode='YXZ'; m=Matrix.Rotation(rz,3,'Z')@Matrix.Rotation(pi/2+t,3,'Y')@Matrix.Rotation(.7,3,'Z'); o.rotation_mode='XYZ'; o.rotation_euler=m.to_euler(); o.location=(x,y,TB.z+.02025*math.cos(t)+.0002); return o
    FIN=lying('FIN',0.,TB.x-.062,TB.y-.215,.05); BLK=lying('BLK',None,TB.x-.074,TB.y-.145,.05)
    RS_=empty('RSET',(TB.x+.02,TB.y+.02,TB.z+.0002-G.GR[0])); [inst('rs_'+z,roll_mesh(0,z),parent=RS_) for z,_ in ZONES]; RS_.location.x+=.125; RS_.location.y-=.035; lathe('rcore',[(.0348,.0),(.0348,.105),(.0338,.106),(.027,.106),(.026,.105),(.026,0)],'arb',(RS_.location.x,RS_.location.y,TB.z+.0003),96)
    for i in range(7):
        for j in range(3): inst('fin',FIN.data,(TB.x-.36+i*.052+(j%2)*.026,TB.y-.005+j*.050,TB.z+.0136),(0,0,rng.uniform(0,6)))
    def rig(f): u=ss(-12,LEN+12,f); look((TB.x-.010+.040*u,TB.y-.600+.03*u,TB.z+.215-.03*u),(TB.x+.045+.004*u,TB.y-.165,TB.z+.022),50,8.,f,.8,(TB.x,TB.y-.205,TB.z+.018))
else:
    # ------------------------------------------------ cutaway: the plane through both spindle axes and the pin axis
    MF=dict(M); src=open(f'{HERE}/section.py').read(); cut=lambda a,b: src.split(a)[1].split(b)[0]
    exec(cut('# ------------------------------------------------ materials\n','rb=.0159 if A.collar'),globals()); M={**MF,**M}; exec(cut('# ------------------------------------------------ light, backdrop, camera\n','cd=bpy.data.cameras'),globals())
    M['pullC']=mat('PullCut',(.030,.115,.27),.42,.25,True); M['midC']=mat('MidCut',(.42,.17,.012),.42,.25,True); M['gripC']=mat('GripCut',(.015,.17,.15),.42,.25,True); M['newcut']=mat('Rolled',(.70,.69,.67),.22,1.)
    STG=[0,110,200,312,380,440,545,LEN]; SX=-.055; SP=empty('AXIS',(SX,0,0)); SP.rotation_euler=(0,pi/2,0); AXS=[]
    for i,sx in enumerate((1,-1)):
        e=empty('RS%d'%i,(sx*G.CD,0,0),SP); AXS.append((e,sx)); psi=pi if i==0 else 0.
        for z,(a,b) in ZONES:
            s=np.linspace(a,b,int((b-a)/.00016)); R=G.ROLL[i](s,psi); ch=np.clip(.0007-np.minimum(s-a,b-s),0,None)*(z!='centre'); R=R-ch; o_=(1 if i else -1)      # working side faces the pin
            v=[(o_*r,-.00002,q) for q,r in zip(s,R)]+[(o_*RBO,-.00002,q) for q in s]; n=len(s); f=[(k,k+1,n+k+1,n+k)[::-o_] for k in range(n-1)]; obj('cut_'+z,v,f,(z.replace('centre','mid')+'C',),parent=e)
            v=[(-o_*G.CD+o_*G.CAPR,-.00002,a),(-o_*G.CD+o_*G.CAPR,-.00002,b),(-o_*RBO,-.00002,b),(-o_*RBO,-.00002,a)]; obj('cutb',v,[(0,1,2,3)[::o_]],(z.replace('centre','mid')+'C',),parent=e)
            sg=192; th=np.linspace(0,pi,sg+1); st=np.linspace(a,b,int((b-a)/.0003)); Rk=G.ROLL[i](st[:,None],th[None])-(np.clip(.0007-np.minimum(st-a,b-st),0,None)*(z!='centre'))[:,None]; Rk=np.concatenate([np.full((1,sg+1),RBO),Rk,np.full((1,sg+1),RBO)]); zz=np.r_[a,st,b]; v=np.stack([Rk*np.cos(th),Rk*np.sin(th),np.repeat(zz[:,None],sg+1,1)],-1).reshape(-1,3); w=sg+1
            obj('skin_'+z,v.tolist(),[(p*w+k,p*w+k+1,p*w+w+k+1,p*w+w+k) for p in range(len(zz)-1) for k in range(sg)],('tool',),parent=e,smooth=50)
        half('arb',[(0,-.12),(.0346,-.12),(.0346,.26),(0,.26)],'ringC','tool',e); half('sf',[(.035,-.006),(.053,-.006),(.053,.0130),(.035,.0130)],'plateC','tool',e); half('sb',[(.035,.1193),(.061,.1193),(.061,.150),(.035,.150)],'plateC','tool',e)
    # pin: section faces with grain lines + rear skin; topology never changes
    SS=np.r_[np.linspace(-13.6*MM,-1e-6,60),np.linspace(1e-6,G.SA,50),np.arange(G.SA+.00015,G.SE,.00015),G.SE]; hr=G.head(); hs=hr[:,1]; HR=np.where(SS<0,np.interp(SS,hs[:np.argmax(hs>=0)],hr[:np.argmax(hs>=0),0]),0); ii=np.argmax(hr[:,1]>0)-1; HR=np.where((SS>0)&(SS<=G.SA),np.interp(SS,hr[ii:,1],hr[ii:,0]),HR); NU=34; U=np.sin(np.linspace(0,pi/2,NU)); TK=np.linspace(0,pi,97)
    def radius(d,turn):
        c=G.crest(d) if d<3.25*MM else (G.R0,)*2; r=G.shape(SS[:,None],turn[None],d,c); return np.where(SS[:,None]>G.SA,r,HR[:,None]),np.where(SS[:,None]>G.SA,G.env(SS[:,None],turn[None])+d,1.)
    vol=np.r_[0,np.cumsum((HR[1:]**2+HR[:-1]**2)/2*np.diff(SS))]/11.1e-3**2; zb=np.where(SS<0,vol-np.interp(0,SS,vol),SS); T_=np.where(SS<0,11.1*MM+(HR-11.1*MM)*np.clip(-SS/(8*MM),0,1)**1.0,np.where(SS<=G.SA,11.1*MM,0))
    n=len(SS); FQ=[(i*NU+k,i*NU+k+1,i*NU+NU+k+1,i*NU+NU+k) for i in range(n-1) for k in range(NU-1)]; W_=len(TK); SQ=[(i*W_+k,i*W_+k+1,i*W_+W_+k+1,i*W_+W_+k) for i in range(n-1) for k in range(W_-1)]; PINS=empty('PINS',(0,0,0),SP)
    FACE=[obj('face%d'%i,np.zeros((n*NU,3)).tolist(),[q[::sx] for q in FQ],('etch',),parent=PINS) for i,sx in enumerate((1,-1))]; SKN=obj('pskin',np.zeros((n*W_,3)).tolist(),SQ,('skin','newcut'),parent=PINS,smooth=0); SKN.data.shade_smooth(); [f_.data.attributes.new('rest','FLOAT_VECTOR','POINT') for f_ in FACE]; _last=[None]
    def work(d):
        if _last[0]==d: return
        _last[0]=d; r2,_=radius(d,np.array([0.,.5]))
        for i,sx in enumerate((1,-1)):
            r=r2[:,i:i+1]*U[None]; t=np.where(SS<=G.SA,np.maximum(T_,1e-6),1.)[:,None]; w=r2[:,i:i+1]; rz=np.where(SS[:,None]<=G.SA,r/t*11.1*MM,np.clip(r-(w-G.R0)*(r/w)**4,0,None)*1.0); me=FACE[i].data
            me.vertices.foreach_set('co',np.stack([sx*r,0*r-.00004,np.repeat(SS[:,None],NU,1)],-1).ravel()); me.attributes['rest'].data.foreach_set('vector',np.stack([rz,0*r,np.repeat(zb[:,None],NU,1)],-1).ravel()); me.update()
        R,e=radius(d,TK/2/pi); SKN.data.vertices.foreach_set('co',np.stack([R*np.cos(TK),R*np.sin(TK),np.repeat(SS[:,None],W_,1)],-1).ravel()); mi=(R>e-.0001)[:-1,:-1]; SKN.data.polygons.foreach_set('material_index',mi.ravel().astype(int)); SKN.data.update()
    def dd(f):
        if f<=200: return G.OPEN
        if f<=236: return lerp(G.OPEN,3.25*MM,ss(200,236,f))
        if f<=312: return lerp(3.25*MM,1.1*MM,(f-236)/76)
        if f<=440: return lerp(1.1*MM,0.,(f-312)/128)
        return G.OPEN*1.4*ss(548,592,f)
    KEYF=[(0,.80,.050),(104,.80,.050),(150,.60,.055),(196,.60,.055),(240,.30,.052),(306,.30,.052),(336,.36,.056),(376,.36,.056),(400,.235,.063),(436,.235,.063),(470,.56,.058),(545,.56,.058),(600,.50,.058),(640,.50,.058)]
    def cam_at(f):
        a,b=[(p,q) for p,q in zip(KEYF,KEYF[1:]) if p[0]<=f<=q[0]][0]; u=ss(a[0],b[0],f); d=math.exp(lerp(math.log(a[1]),math.log(b[1]),u)); s=lerp(a[2],b[2],u); T=Vector((SX+s,0,-.028*d)); az,el=.05,.13; cam.location=T+Vector((d*math.sin(az)*math.cos(el),-d*math.cos(az)*math.cos(el),d*math.sin(el))); cam.rotation_euler=(T-cam.location).to_track_quat('-Z','Y').to_euler(); cd.lens=85
    def rig(f):
        d=dd(f); work(min(dd(min(f,440)),d) if f<548 else 0.)
        for e,sx in AXS: e.location.x=sx*(G.CD+d)
        PINS.location.z=lerp(-.30,0,ss(6,60,f)); cam_at(f); return d
def camjson():
    out=[]
    for f in range(LEN):
        d=rig(f); bpy.context.view_layer.update(); e={}
        if SHOT==4:
            h=d if f<548 else 0.; c=G.crest(h) if h<3.25*MM else (G.R0,)*2; W=lambda r,s:Vector((SX+s,-.0001,-r)); q=PINS.location.z; k=round((.076-G.PR[0])/G.PP); sp=G.PR[0]+k*G.PP; rm=float(G.shape(np.array([G.SC]),0.,h,c)[0])      # r>0 is down on screen
            top=lambda s: float(G.shape(np.array([s]),.5,h,c)[0]); P=dict(head=W(-.012,-.007+q),shank=W(-.004,.030+q),roll1=W(-(G.CD+d-.080),.090),mid=W(-(G.CD+d-.080),G.SC),lmid=W(G.CD+d-.080,G.SC),roll2=W(-(G.CD+d-.080),.026),lroll=W(G.CD+d-.076,.090),
             tip=W(-(d+G.RN+.0008),G.SC),bot=W(rm,G.SC),gtip=W(-(d+G.RG+.0008),G.GR[0]+G.PG*6.5),ptip=W(-(d+G.RP+.0008),G.PR[0]+G.PP*5.5),crest=W(-c[1]+.0004,G.PR[0]+G.PP*3.),grain=W(-(top(G.PR[0]+G.PP*2.5)-.0022),G.PR[0]+G.PP*2.5),
             gA=W(.0111,G.GR[0]),gB=W(.0111,G.GR[1]),pA=W(.0111,G.PR[0]),pB=W(.0111,G.SE),nT=W(-rm,G.SC),nB=W(rm,G.SC),grg=W(-.0108,.030),prg=W(-.0108,.090),hT=W(-.02025,-.004),hB=W(.02025,-.004)); e=dict(brk=round(2e3*rm,3),gap=round(1e3*d,3),crest=round(2e3*c[1],3))
        else:
            O=bpy.data.objects; m=O['FIN'].matrix_world; b=O['BLK'].matrix_world; up=lambda m,s,r: m@Vector((0,0,s))+Vector((0,-.3*r,.95*r)); P=dict(blank=up(b,.060,.0107),fhead=up(m,-.008,.018),grip=up(m,.030,.0105),brk=up(m,G.SC,.0070),pull=up(m,.090,.0105),rg=RS_.matrix_world@Vector((-.02,-.0825,.030)),rm=RS_.matrix_world@Vector((-.02,-.0855,G.SC)),rp=RS_.matrix_world@Vector((-.02,-.0825,.092)))
        px={}
        for k,v in P.items(): c_=world_to_camera_view(S,cam,v); px[k]=(round(c_.x*1920,2),round((1-c_.y)*1080,2))
        out.append(dict(p=px,**e))
    json.dump(dict(part='roll',H0=0,d=0,stages=STG if SHOT==4 else [0,LEN],frames=out),open(f'{A.out}/s{SHOT}.json','w')); print('meta ok',SHOT)

# ------------------------------------------------ render
if SHOT!=4:
    for f in range(-1,LEN+2):
        rig(f)
        for o in MOV: o.keyframe_insert('location',frame=f); o.keyframe_insert('rotation_euler',frame=f)
        cd.keyframe_insert('lens',frame=f)
R=S.render; R.engine='CYCLES'; c=S.cycles; c.device='CPU'; c.samples=A.spp; c.use_adaptive_sampling=True; c.adaptive_threshold=.05 if SHOT!=4 else .04; c.adaptive_min_samples=6; c.use_denoising=True; c.denoiser='OPENIMAGEDENOISE'; c.denoising_input_passes='RGB_ALBEDO_NORMAL'; c.denoising_quality='HIGH'; c.denoising_prefilter='FAST'
c.max_bounces=3 if SHOT==4 else 4; c.diffuse_bounces=1 if SHOT==4 else 2; c.glossy_bounces=2 if SHOT==4 else 3; c.transmission_bounces=4; c.transparent_max_bounces=6; c.sample_clamp_indirect=4; c.blur_glossy=.6; c.caustics_reflective=c.caustics_refractive=False; c.use_light_tree=True
R.resolution_x=A.res; R.resolution_y=A.res*9//16; R.fps=24; R.use_persistent_data=True; R.use_motion_blur=SHOT!=4; R.motion_blur_shutter=.5; R.image_settings.file_format='PNG'
if A.threads: R.threads_mode='FIXED'; R.threads=A.threads
S.view_settings.view_transform='AgX'; S.view_settings.look='AgX - Punchy'; S.view_settings.exposure=EXPO; S.frame_start=0; S.frame_end=LEN-1; os.makedirs(f'{A.out}/s{SHOT}',exist_ok=True)
if META: camjson(); raise SystemExit
fr=[int(x) for x in A.stills.split(',')] if A.stills else range(LEN) if not A.frames else range(int(A.frames.split('-')[0]),int(A.frames.split('-')[1])+1)
import shutil; done={}
def key(): return tuple(round(x,6) for o in[cam,PINS]+[e for e,_ in AXS] for x in(*o.location,*o.rotation_euler))+(round(_last[0],8),)      # everything that moves in the cutaway
for f in fr:
    p=f'{A.out}/s{SHOT}/{f:04d}.png'
    if os.path.exists(p) and not A.stills: 
        if SHOT==4: rig(f); done[key()]=p
        continue
    t=time.time()
    if SHOT==4:
        rig(f); c.seed=f; k=key()
        if k in done: shutil.copy(done[k],p); continue      # nothing moved: reuse the frame
        done[k]=p
    else:
        S.frame_set(f); UPD(f)
    R.filepath=p; bpy.ops.render.render(write_still=True); print(f'@@ shot {SHOT} frame {f} {time.time()-t:.1f}s',flush=True)
