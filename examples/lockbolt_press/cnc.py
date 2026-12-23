"""CNC turning of the cold-forged 7/8 in collar preform: drill out the 5 mm web (the slug), then bore 22.0 -> 22.6 mm.
usage: python cnc.py --assets DIR --out DIR --shot 1..6 [--frames a-b] [--stills 1,2] [--res W] [--spp N] [--threads N] [--meta]
shot 4 is the cutaway; --meta writes the label positions (s4.json / s6.json) instead of rendering. Needs bpy==5.3.1, numpy.
Materials, robot, factory and section helpers come from forge.py / section.py, the preform from collar_geo.py. Units: metres.
Part frame: local z = spindle axis, z=0 under the flange, tools come from +z. World: spindle axis = +X."""
import sys, os, json
HERE=os.path.dirname(os.path.abspath(__file__)); META='--meta' in sys.argv; sys.argv=[a for a in sys.argv if a!='--meta']+['--collar']
exec(open(f'{HERE}/forge.py').read().split('SL=press();')[0],globals())          # definitions only, builds nothing
from mathutils.geometry import tessellate_polygon
from bpy_extras.object_utils import world_to_camera_view
LEN={1:100,2:84,3:96,4:640,5:84,6:144}[SHOT]; MM=1e-3; ZB,TF,RA,RBO,WEB=G.ZB,G.TF,G.RA,G.RB,G.WEB
RD=10*MM; RF_=11.3*MM; CH=.5*MM; LEAD=.4*MM        # drill radius, finished bore radius, mouth chamfer, how far the outer insert leads
C=Vector((0,0,1.15)) if SHOT!=4 else Vector((0,0,0)); AX=(0,pi/2,0)
M['cnc']=paint('CncWhite',(.60,.62,.63),.12,.30,.22); M['cncd']=paint('CncDark',(.03,.04,.055),.2,.32,.2)
M['sheet']=steel('Sheet',(.20,.21,.22) if SHOT!=1 else (.42,.43,.44),(.24,.36),.05,scale=.6,stretch=(1,1,.05),bump=.02,oil=.5); M['bored']=steel('Bored',(.74,.73,.71),(.24,.28),0,scale=60,stretch=(.02,.02,1),bump=.003,oil=.2)
M['collet']=steel('Collet',(.27,.27,.275),(.27,.31),0,scale=20,bump=.006,oil=.5); M['chuck']=steel('Chuck',(.22,.22,.225),(.29,.34),.03,scale=9,bump=.006,oil=.4); M['spun']=steel('Spun',(.20,.20,.205),(.16,.28),.0,scale=45,stretch=(.01,.01,1),bump=.01,oil=.7)
M['tin']=steel('TiN',(.86,.58,.17),(.18,.30),.02,scale=30,bump=.02); M['bar']=steel('Bar',(.25,.25,.26),(.25,.29),0,scale=30,bump=.006,oil=.5); M['chip']=steel('Chip',(.66,.62,.56),(.14,.34),.03,scale=60,bump=.1)
M['sawn']=steel('Sawn',(.50,.49,.47),(.30,.40),.0,scale=30,stretch=(.05,1,1),bump=.05)
def water():
    m=N('Coolant'); m.set(Base_Color=(.93,.97,.96,1),Roughness=.03,IOR=1.33,Transmission_Weight=1.); return m.m
M['wat']=water()
led=plain('Led',(1,1,1),.5,0,14,(.93,.97,1))

# ------------------------------------------------ workpiece: everything is cut from the mouth side, so the bore is a height field top(r)
def top(r,zd=9.,zb=9.):
    """upper surface of the steel at radius r (part frame) with the drill tip at zd and the boring insert at zb"""
    r=np.asarray(r,float); t=np.where(r<RA-1e-9,-ZB+WEB+G.nose(np.minimum(r,RA)),TF); t=np.where(r<=RD+1e-9,np.minimum(t,zd+LEAD*(1-r/RD)),t)
    t=np.where(r<=RF_+1e-9,np.minimum(t,zb),t); return np.where((r>RF_)&(r<RF_+CH),np.minimum(t,np.maximum(zb,TF-CH+(r-RF_))),t)
_o=G.outline(G.SEND); _k=sum(G.SEGN[:3]); SKIN=(_o[0][:_k],_o[1][:_k])      # bottom, body, flange, rim
def finished(name='FIN',parent=None,wet=-1.):
    """machined collar: forged skin outside, bored surface inside"""
    R,Z=SKIN; k=[(RF_+.0002,-ZB)]+[(r,z) for r,z in zip(R,Z) if (r>RF_+.0004 or z>-.02) and r>RF_+CH]+[(RF_+CH,TF)]
    o=lathe(name,k,'cold',seg=128,parent=parent,smooth=50); me=o.data; n=len(me.vertices); co=np.zeros(n*3); me.vertices.foreach_get('co',co); co=co.reshape(-1,3)
    for a,t in(('rest','FLOAT_VECTOR'),('burn','FLOAT'),('wet','FLOAT')): me.attributes.new(a,t,'POINT')
    me.attributes['rest'].data.foreach_set('vector',co.ravel()); me.attributes['burn'].data.foreach_set('value',np.where(co[:,2]>-.0002,.80,.50).astype('f')); me.attributes['wet'].data.foreach_set('value',np.full(n,wet,'f'))
    lathe(name+'b',[(RF_+CH,TF),(RF_,TF-CH),(RF_,-ZB+.0002),(RF_+.0002,-ZB)],'bored',seg=128,parent=o,smooth=20); return o
def halfpart(name,prof,loc,rz):
    """closed (r,z) section revolved 180 deg with a sawn face; prof runs along the outside then the inside"""
    n=len(prof); sg=96; ax=prof[0][0]<1e-7; v=[(r*math.cos(pi*k/sg),r*math.sin(pi*k/sg),z) for k in range(sg+1) for r,z in prof]; f=[(k*n+i,k*n+(i+1)%n,(k+1)*n+(i+1)%n,(k+1)*n+i) for k in range(sg) for i in range(n-(1 if ax else 0))]
    me=bpy.data.meshes.new(name); me.from_pydata(v,[],f); h=add(name,me,'pin',loc,(0,0,rz),smooth=35); V=[];F=[]
    P=[p for i,p in enumerate(prof) if i==0 or math.hypot(p[0]-prof[i-1][0],p[1]-prof[i-1][1])>1e-6]
    for sx in(1,-1):
        o=len(V); V+=[(sx*r,-.00005,z) for r,z in P]; F+=[tuple(o+i for i in t) for t in tessellate_polygon([[Vector((sx*r,z,0)) for r,z in P]])]
    fm=bpy.data.meshes.new(name+'cut'); fm.from_pydata(V,[],F); add(name+'cut',fm,'sawn',parent=h,smooth=0); return h

# ------------------------------------------------ tools: cutting point at local z=0, body towards +z
def drill(parent):
    """20 mm indexable drill, two inserts, two helical flutes"""
    n=120; zs=np.r_[np.linspace(.0012,.058,60),np.linspace(.059,.066,8)]; v=[]; core=4.2*MM; rb=9.75*MM
    for z in zs:
        run=1-ss(.054,.066,z)
        for k in range(n):
            a=2*pi*k/n; q=(a%pi)/pi; u=(q-.06)/.46; notch=(math.sin(pi*u)**.55 if 0<u<1 else 0)*run; r=rb-(rb-core)*notch; b=a+9.*z; v.append((r*math.cos(b),r*math.sin(b),z))
    f=[(i*n+k,i*n+(k+1)%n,(i+1)*n+(k+1)%n,(i+1)*n+k) for i in range(len(zs)-1) for k in range(n)]; f+=[(len(v),(k+1)%n,k) for k in range(n)]; v.append((0,0,.0012))
    me=bpy.data.meshes.new('drill'); me.from_pydata(v,[],f); add('drill',me,'bar',parent=parent,smooth=38)
    lathe('dflange',[(.0098,.064),(.0165,.066),(.0172,.067),(.0172,.074),(.0125,.075),(.0125,.09)],'bar',seg=64,parent=parent)
    for a,rc in((.06*pi,7.35*MM),(1.06*pi,2.7*MM)):
        d=Vector((math.cos(a),math.sin(a),0)); t=Vector((-d.y,d.x,0)); p=d*rc+t*.0006
        box('ins',(5.3*MM,2.4*MM,5.3*MM),(p.x,p.y,2.65*MM+(0 if rc>.005 else .0002)),'tin',.0004,parent,(0,0,a)); q=p+t*.0013; cyl('torx',.0013,.0004,(q.x,q.y,.0029),'black',.0001,16,parent,(pi/2,0,a))
def boring(parent):
    """16 mm boring bar; insert corner at local -x (world up), rake face at centre height facing the operator"""
    x0=-(RF_-.0092); rb=.008; D=[(x0+rb*math.cos(pi*k/24),rb*math.sin(pi*k/24)) for k in range(25)]; n=len(D)
    v=[(x,y,z) for z in(.0012,.014) for x,y in D]; f=[(i,(i+1)%n,n+(i+1)%n,n+i) for i in range(n)]+[tuple(range(n))[::-1],tuple(range(n,2*n))]
    me=bpy.data.meshes.new('bhead'); me.from_pydata(v,[],f); add('bhead',me,'bar',parent=parent,smooth=30); cyl('bbar',rb,.066,(x0,0,.047),'bar',.0006,64,parent)
    a=math.radians(5); l=6.4*MM; t=np.array((-RF_,0.)); e1=np.array((math.cos(a),math.sin(a)))*l; e2=np.array((math.sin(a),math.cos(a)))*l; Q=[t,t+e1,t+e1+e2,t+e2]; P=[]
    for i,p in enumerate(Q):      # rounded corners
        A_,B_=Q[i-1],Q[(i+1)%4]; r=.0005; u,w=(A_-p)/np.linalg.norm(A_-p),(B_-p)/np.linalg.norm(B_-p); P+=[p+u*r,p+(u+w)*r*.33,p+w*r]
    m=len(P); v=[(p[0],y,p[1]) for y in(-.0004,.0022) for p in P]; f=[(i,(i+1)%m,m+(i+1)%m,m+i) for i in range(m)]+[tuple(range(m)),tuple(range(m,2*m))[::-1]]
    me=bpy.data.meshes.new('bins'); me.from_pydata(v,[],f); me.update(); add('bins',me,'tin',parent=parent,smooth=30); c=(Q[0]+Q[2])/2; cyl('bscrew',.0017,.0006,(c[0],-.0005,c[1]),'black',.0002,18,parent,(pi/2,0,0))
def chip_mesh(i):
    """comma / 6-9 chips: a curled ribbon"""
    g=np.random.default_rng(50+i); w=g.uniform(1.3,2.8)*MM; t=.13*MM; turns=g.uniform(.6,2.3); r0=g.uniform(1.2,2.3)*MM; pitch=g.uniform(1.2,3.)*MM; n=int(26*turns)+6; v=[]
    for k in range(n):
        a=2*pi*turns*k/(n-1); r=r0*(1+.35*k/n); ta=t*min(1,(n-1-k)/4+.15)*min(1,k/3+.2); jag=.12*MM*g.normal()
        for rr,zz in((r-ta,0),(r+ta,0),(r+ta,w+jag),(r-ta,w+jag)): v.append((rr*math.cos(a),rr*math.sin(a),zz+pitch*a/2/pi-w/2))
    f=[(4*k+j,4*k+(j+1)%4,4*k+4+(j+1)%4,4*k+4+j) for k in range(n-1) for j in range(4)]+[(0,3,2,1),(4*n-4,4*n-3,4*n-2,4*n-1)]
    me=bpy.data.meshes.new('chip%d'%i); me.from_pydata(v,[],f); me.materials.append(M['chip']); me.shade_smooth(); me.set_sharp_from_angle(angle=.7); return me
def inst(name,me,loc=(0,0,0),rot=(0,0,0),parent=None): o=bpy.data.objects.new(name,me); COL.objects.link(o); o.location=loc; o.rotation_euler=rot; o.parent=parent; return o
def disc_mesh():      # the last of the slug: a 20 mm wafer, 0.4 mm thick in the middle
    r=RD-.0001; return lathe('wafer',[(0,-LEAD/2),(r,-LEAD/2),(r,-LEAD/2+.00004),(0,LEAD/2)],'bored',seg=64,smooth=30)

# ------------------------------------------------ machine
def spindle(sp,spin):
    """collet chuck, part frame; slots vanish at speed"""
    m='spun' if spin else 'collet'
    lathe('collet',[(.0162,-.030),(.0162,-.0014),(.0168,-.0008),(.0290,-.0008),(.0300,-.0018),(.0300,-.012)],m,seg=128,parent=sp)
    if spin: lathe('slotblur',[(.0170,-.00075),(.0286,-.00075)],'bolt',seg=96,parent=sp).hide_render=True
    else:
        for k in range(3): a=2*pi*k/3+.5; box('slot',(.0135,.0016,.012),(.02325*math.cos(a),.02325*math.sin(a),-.0066),'black',0,sp,(0,0,a))
        for k in range(3): a=2*pi*k/3+1.55; cyl('ch',.0022,.004,(.0238*math.cos(a),.0238*math.sin(a),-.0026),'black',.0002,20,sp)
    lathe('chbody',[(.0303,-.010),(.0303,-.005),(.0312,-.004),(.046,-.004),(.064,-.018),(.066,-.021),(.066,-.070),(.064,-.072),(.085,-.072),(.087,-.074),(.087,-.105),(.085,-.107),(.05,-.107)],m if spin else 'chuck',seg=128,parent=sp)
    if not spin:
        for k in range(6): a=2*pi*k/6+.2; cap_screw((.0755*math.cos(a),.0755*math.sin(a),-.072),.0052,sp)
        for k in range(3): a=2*pi*k/3; cyl('key',.004,.003,(.0655*math.cos(a),.0655*math.sin(a),-.045),'black',.0003,20,sp,(0,pi/2,a))
    else: lathe('boltblur',[(.0702,-.0712),(.0808,-.0712)],'bolt',seg=96,parent=sp)
    lathe('snose',[(.05,-.110),(.112,-.110),(.115,-.113),(.115,-.150),(.150,-.152),(.153,-.155),(.153,-.175)],'mach',seg=96,parent=FX)
    for k in range(8): a=2*pi*k/8+.3; cap_screw((.134*math.cos(a),.134*math.sin(a),-.152),.007,FX)
TR=.165; TL=.135; A0=-pi/4      # turret tool circle, tool stick-out, station angle at the spindle
def turret():
    t=empty('TUR'); t.rotation_euler=AX; lathe('tdisc',[(.03,.002),(.200,.002),(.208,.010),(.208,.088),(.200,.096),(.10,.096),(.10,.30)],'mach',seg=12,parent=t,smooth=20); cyl('thub',.055,.02,(0,0,-.006),'tool',.004,64,t)
    for k in range(6): a=2*pi*k/6; cap_screw((.04*math.cos(a),.04*math.sin(a),-.016),.005,t,(pi,0,0))
    for k in range(12):
        a=A0+2*pi*k/12; e=empty('st%d'%k,(TR*math.cos(a),TR*math.sin(a),0),t); e.rotation_euler=(0,0,0)
        box('tblk',(.062,.066,.052),(0,0,-.024),'tool',.004,e,(0,0,a)); cyl('tcol',.024,.02,(0,0,-.056),'bar',.002,48,e)
        for s in(-1,1): u=Vector((math.cos(a+pi/2),math.sin(a+pi/2)))*s*.026; cap_screw((u.x,u.y,-.050),.0042,e,(pi,0,0))
        q=empty('tip%d'%k,(0,0,-TL),e)
        if k==(1 if SHOT==5 else 0): drill(q); q.rotation_euler=(0,0,-2.35); cyl('dsh',.0125,.03,(0,0,.085),'bar',.001,48,q)
        elif k==(0 if SHOT==5 else 1): boring(q); cyl('bsh',.008,.03,(-.0021,0,.085),'bar',.001,48,q)
        elif k in(3,8,10): cyl('spare',.006,.07,(0,0,.055),'bar',.001,32,q); lathe('spt',[(0,.012),(.006,.0155),(.006,.02)],'tin',seg=32,parent=q)
        elif k in(5,6): cyl('spare',.008,.06,(0,0,.055),'bar',.001,32,q)
        else: cyl('plug',.018,.006,(0,0,TL-.068),'black',.001,32,q)
    return t
def tur_at(t,tip):      # put the active cutting point at part-frame z = tip on the spindle axis
    t.location=C+Vector((tip+TL,TR*math.sin(pi/4),TR*math.sin(pi/4)))
def interior():
    """spindle wall, back wall, telescopic way covers, LED bars"""
    x0,x1=-.175,.95; box('lw',(.02,1.15,1.05),(x0-.01,.05,1.22),'sheet',.002); box('bw',(x1-x0,.02,1.05),((x0+x1)/2,.60,1.22),'sheet',.002); box('rw',(.02,1.15,1.05),(x1,.05,1.22),'sheet',.002); box('roof',(x1-x0,1.15,.02),((x0+x1)/2,.05,1.74),'sheet',.002)
    for i in range(6): box('way',(.20,.95,.012),(x0+.10+i*.185,.08,.86+.004*i),'sheet',.002,rot=(.62,0,0)); 
    for i in range(6): box('wlip',(.010,.95,.018),(x0+.198+i*.185,.08,.866+.004*i),'rubber',.002,rot=(.62,0,0))
    for z in(1.62,): box('led',(.7,.03,.02),(.35,.55,z),led,.004)
    for i in range(3): tube('chose',[(.0+i*.05,.585,1.70),(.02+i*.05,.575,1.55),(.06+i*.04,.57,1.45),(.2+i*.03,.56,1.42)],.008,'rubber')
def exterior():
    """enclosure of the turning centre, door slid open to the right"""
    x0,x1,yf=-.95,1.25,-.62; D0,D1,Z0_,Z1_=-.34,.50,.82,1.70
    box('cbase',(x1-x0,1.35,.62),((x0+x1)/2,.055,.40),'cncd',.02); box('plinth',(x1-x0-.1,1.2,.09),((x0+x1)/2,.055,.045),'black',.006)
    box('fl',(D0-x0,.06,1.24),((x0+D0)/2,yf+.03,1.33),'cnc',.018); box('fr',(x1-D1,.05,1.24),((x1+D1)/2,yf+.055,1.33),'cnc',.018); box('ft',(D1-D0+.02,.06,.25),((D0+D1)/2,yf+.03,1.825),'cnc',.012); box('fb',(D1-D0+.02,.06,.12),((D0+D1)/2,yf+.03,.76),'cnc',.012)
    box('cl',(.03,1.30,1.24),(x0+.015,.055,1.33),'cnc',.01); box('cr',(.03,1.30,1.24),(x1-.015,.055,1.33),'cnc',.01); box('cb',(x1-x0,.03,1.24),((x0+x1)/2,.70,1.33),'cnc',.01); box('ct',(x1-x0,1.32,.03),((x0+x1)/2,.05,1.95),'cnc',.01)
    box('jl',(.02,.46,.86),(D0-.01,yf+.27,1.26),'sheet',.002); box('jr',(.02,.46,.86),(D1+.01,yf+.27,1.26),'sheet',.002); box('sill',(D1-D0,.46,.02),((D0+D1)/2,yf+.27,.815),'sheet',.002)
    box('accent',(D0-x0-.02,.012,.10),((x0+D0)/2,yf-.004,1.80),'cncd',.003); text('CNC TURNING CENTER',.040,((x0+D0)/2,yf-.0115,1.80),(pi/2,0,0),'white'); box('rail',(x1-x0-.1,.03,.03),((x0+x1)/2,yf-.02,.70),'chrome',.004); box('rail2',(x1-D0-.05,.03,.03),((x1+D0)/2,yf-.02,1.925),'chrome',.004)
    d=empty('DOOR',(D1+.38,yf-.045,1.26)); w,h=.80,1.06
    for s in(-1,1): box('dv',(.11,.045,h),(s*(w/2-.055),0,0),'cnc',.012,d); box('dh',(w-.21,.041,.15),(0,0,s*(h/2-.075)),'cnc',.012,d)
    g=N('Pane'); g.set(Base_Color=(.05,.07,.08,1),Roughness=.06,Alpha=.55); box('pane',(w-.2,.012,h-.28),(0,0,0),g.m,.002,d); box('gask',(w-.19,.02,.012),(0,-.016,h/2-.153),'rubber',.002,d); box('gask',(w-.19,.02,.012),(0,-.016,-h/2+.153),'rubber',.002,d); tube('handle',[(-w/2+.05,-.03,-.16),(-w/2+.05,-.075,-.13),(-w/2+.05,-.075,.13),(-w/2+.05,-.03,.16)],.011,'chrome',d)
    p=empty('ctl',(1.42,-.80,1.42)); p.rotation_euler=(0,0,.38); box('cp',(.42,.10,.62),(0,0,0),'cncd',.014,p); box('cs',(.33,.004,.24),(0,-.051,.14),'screen',.002,p); tube('carm',[(1.2,-.4,1.90),(1.32,-.55,1.92),(1.42,-.76,1.90),(1.42,-.78,1.72)],.025,'cnc')
    for i in range(7): box('ln',(.09+.03*((i*5)%4),.002,.009),(-.09+.015*((i*5)%4),-.054,.22-i*.026),'green' if i==2 else 'white',0,p)
    for i in range(8):
        for j in range(4): box('key',(.026,.008,.020),(-.14+i*.036,-.053,-.04-j*.032),'grey' if (i+j)%5 else 'white',.002,p)
    cyl('esb',.034,.012,(.13,-.055,-.23),'yellow',.002,32,p,(pi/2,0,0)); cyl('es',.022,.03,(.13,-.072,-.23),'red',.007,32,p,(pi/2,0,0)); cyl('ovr',.024,.022,(-.10,-.062,-.23),'black',.004,24,p,(pi/2,0,0)); cyl('ovr',.024,.022,(.0,-.062,-.23),'black',.004,24,p,(pi/2,0,0))
    cyl('pole',.012,.16,(.95,-.35,2.03),'alu')
    for k,m in enumerate(('redl','amber','green')): cyl('lamp',.032,.055,(.95,-.35,2.13+k*.057),m,.004)

# ------------------------------------------------ coolant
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
def wet_spots(n,seed=3):
    """standing drops on collet face, chuck cone and flange -> (pos, normal, radius) world"""
    g=np.random.default_rng(seed); P=[];Q=[];R=[]
    for _ in range(n):
        a=g.uniform(0,2*pi); w=g.random(); 
        if w<.40: r=g.uniform(.0195,.029); z,nr,nz=-.0008,0,1
        elif w<.8: r=g.uniform(.031,.046); z,nr,nz=-.004,0,1
        else: r=g.uniform(.0123,.0183); z,nr,nz=TF,0,1
        P.append((C.x+z,r*math.sin(a),C.z-r*math.cos(a))); Q.append((nz,nr,0)); R.append(min(.0022,g.lognormal(math.log(.0008),.5)))
    return np.array(P),np.array(Q,float),np.array(R)

# ------------------------------------------------ closing tray
def closing():
    box('ttop',(.86,.56,.03),(TB.x,TB.y,TB.z-.015),'mach',.004)
    for x in(-.4,.4):
        for y in(-.25,.25): box('tleg',(.05,.05,.83),(TB.x+x,TB.y+y,.415),'dark',.004)
    box('nest',(.56,.36,.012),(TB.x,TB.y+.075,TB.z+.006),'dark',.003); o=finished(); b=o.children[0]; 
    for i in range(10):
        for j in range(6): p=(TB.x-.2475+i*.055,TB.y-.0625+j*.055,TB.z+.012+ZB); r=(0,0,rng.uniform(0,6)); inst('fin',o.data,p,r); inst('finb',b.data,p,r)
    t=math.asin((G.RF-RBO)/ZB); o.rotation_euler=(pi/2-t,0,.30); o.location=(TB.x+.058,TB.y-.165,TB.z+G.RF)
    R,Z=G.outline(G.SEND); halfpart('hpre',list(zip(R.tolist(),Z.tolist())),(TB.x-.078,TB.y-.170,TB.z+ZB),.16)
    k=[(RF_+.0002,-ZB)]+[(float(r),float(z)) for r,z in zip(*SKIN) if (r>RF_+.0004 or z>-.02) and r>RF_+CH]+[(RF_+CH,TF),(RF_,TF-CH),(RF_,-ZB+.0002)]; halfpart('hfin',k,(TB.x-.012,TB.y-.170,TB.z+ZB),.05)
    d=disc_mesh(); d.location=(TB.x-.022,TB.y-.214,TB.z+.0036); d.rotation_euler=(.34,-.06,0); inst('prop',chip_mesh(3),(TB.x-.022,TB.y-.207,TB.z+.0028),(1.5,0,.3)); ch=[chip_mesh(i) for i in range(14)]; g=np.random.default_rng(8)
    for i in range(80): r=abs(g.normal(0,.0105)); a=g.uniform(0,2*pi); inst('ch',ch[i%14],(TB.x-.070+r*1.3*math.cos(a),TB.y-.212+r*.75*math.sin(a),TB.z+.0019+max(0,.0055*(1-r/.011))*g.random()),tuple(g.uniform(0,6,3))).scale=(1.15,)*3

# ------------------------------------------------ camera
cd=bpy.data.cameras.new('cam'); cam=bpy.data.objects.new('cam',cd); COL.objects.link(cam); S.camera=cam; cd.clip_start=.01; cd.clip_end=100; cd.dof.use_dof=SHOT!=4; cd.dof.aperture_blades=7; tgt=empty('focus'); cd.dof.focus_object=tgt
def look(p,t,lens,fst,f,shake=1.,focus=None):
    p,t=Vector(p),Vector(t); k=shake*(p-t).length*.0016; q=f*.045; nz=lambda a,b:mnoise.noise((a,b,0)); j=Vector((nz(q,1),nz(q,5),nz(q,9)))*k; j2=Vector((nz(q*4,2),0,nz(q*4,7)))*k*.25
    cam.location=p+j; cam.rotation_euler=(t+j*.4+j2-cam.location).to_track_quat('-Z','Y').to_euler(); cd.lens=lens; cd.dof.aperture_fstop=fst; tgt.location=Vector(focus) if focus else t
MOV=[cam,tgt]; UPD=lambda f:None; EXPO={1:.55,2:.45,3:.50,4:.45,5:.45,6:.45}[SHOT]
def handpose(P,grip):      # hand level, pointing +Y, rolled so the part axis lies along the spindle
    RB.x=P.x; RO['yaw'].location.x=P.x; pose(RO,P,grip); RO['w'].rotation_euler.x=pi/2
if SHOT in(1,2,3,5):
    FX=empty('FIX',C); FX.rotation_euler=AX; SPN=empty('SPN',C); SPN.rotation_euler=AX; spindle(SPN,SHOT==3); interior(); TU=turret(); world(); MOV.append(TU); bpy.data.worlds['W'].node_tree.nodes['Background'].inputs[1].default_value=.45 if SHOT==1 else .16
    if SHOT==1: exterior()
    if SHOT in(1,2):
        RB=Vector((0,-1.22,0)); RO=robot(); MOV+=[RO[k] for k in('yaw','a','b','w','f1','f2')]
        [setattr(RO[k],'scale',(1,1,.5)) for k in('f1','f2')]; PH=empty('PART'); PH.rotation_euler=AX; MOV.append(PH); BI=make_billet(); set_billet(BI,G.SEND,0,0,front=-1. if SHOT==2 else 1.,shank=.38); BI.parent=PH
    if SHOT==3: BI=make_billet(); set_billet(BI,G.SEND,0,0,front=-1.,shank=.38); BI.parent=SPN
    if SHOT==5: finished(parent=SPN,wet=.4)
    if SHOT!=1:
        light('k',(.25,-.75,1.75),C,.35,12,(1,.97,.93),.6); light('r',(-.05,.45,1.55),C,.10,5,(.75,.87,1),.7); light('s',(.55,-.35,1.20),C,.05,4.5,(1,.96,.9),.35); light('up',(.12,-.38,.95),C,.25,2.2,(.8,.9,1),.15); light('face',(.62,-.42,1.42),C,.22,9,(1,.98,.95),.30); light('bore',(.60,-.10,1.13),C,.10,2.2,(.85,.93,1),.10); light('wall',(.45,.05,1.68),(.25,.6,1.15),.5,1.0,(.9,.95,1),.2)
    else: light('in',(.25,-.15,1.70),(.05,.1,1.05),.6,34,(.93,.97,1),.25); light('key',(-1.2,-2.6,3.4),(0,-.4,1.),1.6,120,(1,.95,.88),.5); light('rimR',(2.6,-.6,2.8),(.3,-.5,1.2),.5,60,(.75,.87,1),1.6)
GRP=.0077; GZ=.0034
if SHOT==1:
    factory()
    box('icab',(.55,.55,.80),(-1.02,-1.50,.40),'grey',.012); box('ictop',(.56,.56,.02),(-1.02,-1.50,.81),'mach',.004); pre=BI.data
    for i in range(6):
        for j in range(6): inst('pp',pre,(-1.22+i*.08,-1.70+j*.08,.82+ZB),(0,0,i+j*2.))
    def rig(f):
        u=ss(-6,74,f); a=lerp(math.radians(186),math.radians(90),ss(0,.78,u)); rr=lerp(1.0,1.22,ss(.45,1,u))-.30*math.sin(pi*min(1,u*1.15)); z=lerp(.97,C.z,ss(.1,.8,u))+.10*math.sin(pi*u); P=Vector((RB.x+rr*math.cos(a),RB.y+rr*math.sin(a),z)); P.x+=.055*ss(.6,1,u)
        pose(RO,P,GRP); RO['w'].rotation_euler.x=pi/2*ss(.05,.6,u); h=Vector((math.cos(a),math.sin(a),0)); ax=Vector((0,0,1)).lerp(Vector((h.y,-h.x,0)),0); q=RO['w'].rotation_euler.x      # part axis follows the wrist roll
        ax=Vector((h.y*math.sin(q),-h.x*math.sin(q),math.cos(q))); PH.rotation_euler=ax.to_track_quat('Z','Y').to_euler(); PH.location=P-ax*GZ; tur_at(TU,.42); v=ss(-14,LEN+20,f); look((2.05-.62*v,-3.35+.50*v,1.72-.06*v),(.10-.06*v,-.55,1.20),30,2.8,f,1.2,(.0,-.55,1.2))
elif SHOT==2:
    def rig(f):
        x=lerp(.060,.034,ss(-6,20,f)); x=lerp(x,0,ss(20,40,f)); op=.010*ss(46,54,f); back=-.34*ss(54,80,f); PH.location=C+Vector((x,0,0)); handpose(C+Vector((x+GZ+.012*ss(50,58,f),back,0)),GRP+op); tur_at(TU,.42)
        u=ss(-12,LEN+10,f); look((.285-.045*u,-.205-.03*u,C.z+.115-.02*u),(.004,-.004,C.z+.002),58,4.,f,1,(.004,-.012,C.z+.010))
elif SHOT==3:
    def tip(f): return lerp(.075,-.004,ss(0,26,f)) if f<30 else lerp(-.004,-.0155,(f-30)/12) if f<42 else lerp(-.0155,-.0222,(f-42)/54)
    n=5200; g=np.random.default_rng(5); f0=g.uniform(-30,LEN,n); a=g.uniform(0,2*pi,n); rad=g.choice([.0189,.030,.012],n,p=[.55,.25,.20]); V=g.lognormal(math.log(1.7),.45,n); er=np.stack([0*a,np.cos(a),np.sin(a)],-1); et=np.stack([0*a,np.sin(a),-np.cos(a)],-1)      # thrown tangentially off the spinning rim
    ax=np.where(rad<.013,g.uniform(.3,1.6,n),g.normal(.10,.16,n)); v=et*V[:,None]*np.where(rad<.013,.25,1.)[:,None]+er*(V*g.uniform(.05,.45,n))[:,None]; v[:,0]+=ax; p=np.array(C)+er*rad[:,None]; p[:,0]+=np.where(rad<.013,TF,np.where(rad<.02,g.uniform(0,TF,n),-.002)); k=f0<28; b=np.minimum(.0017,g.lognormal(math.log(.00040),.55,n))
    SPR=Spray(f0,p,v,b,g.uniform(.12,.5,n)); J=[Jet(.0033),Jet(.0027)]; ch=[chip_mesh(i) for i in range(12)]; CH_=[]
    for i in range(70):
        o=inst('fc',ch[i%12]); o.scale=(1.15,)*3; CH_.append((o,44+i*.72+g.uniform(0,1),g.uniform(0,2*pi),Vector((g.uniform(.5,1.3),0,0)),g.uniform(.2,.8),g.uniform(-9,9,3))); MOV.append(o)
    NZ=[]; 
    for i,(y,z) in enumerate(((-.040,.030),(-.006,.052))): e=empty('nz%d'%i,(0,0,0)); NZ.append((e,y,z)); MOV.append(e); cyl('nb',.007,.022,(0,0,.011),'alu',.001,24,e); cyl('nt',.0044,.014,(0,0,-.004),'copper',.0005,24,e); tube('nh',[(0,0,.02),(0,0,.04),(-.02,.03,.07),(-.05,.06,.075)],.0055,'rubber',e)
    SMK=Smoke(cam,(.02,.05,C.z-.06),(.34,.34),4,.05,.2)
    def rig(f):
        t=tip(f); tur_at(TU,t); u=ss(-15,LEN+12,f); look((.150-.045*u,-.335+.030*u,C.z+.125-.030*u),(.020-.010*u,0,C.z+.004),56,4.5,f,1.3,(.010,-.016,C.z+.004))
        for e,y,z in NZ: e.location=C+Vector((.060+max(t,-.004)*.6,y*1.15,z*1.25)); e.rotation_euler=(e.location-(C+Vector((TF,0,0)))).to_track_quat('Z','Y').to_euler()
        for o,b0,a,v0,r0,w in CH_:
            t_=(f-b0)/24*.45; o.hide_render=t_<0
            if t_>=0: d=Vector((0,math.cos(a),math.sin(a))); K=1.6; e=math.exp(-K*t_); q=C+Vector((TF-.004,0,0))+d*.0085+(v0+d*r0)*((1-e)/K)+Vector((0,0,-9.8))*(t_/K-(1-e)/K/K); o.location=q; o.rotation_euler=tuple(w*t_*9)
            else: o.location=C
    def UPD(f):
        SPR.frame(f)
        for j,(e,y,z) in zip(J,NZ): d=(C+Vector((TF,0,0))-e.location).normalized(); j.frame(f,e.location+d*.011,C+Vector((TF-.0005,y*.33,z*.33)),.003)
        SMK.frame(f*.03,.10)
elif SHOT==5:
    g=np.random.default_rng(6); n=60; f0=g.uniform(-20,LEN,n); a=g.normal(0,.5,n); r=.0189; p=np.stack([g.uniform(0,TF,n),r*np.sin(a),C.z-r*np.cos(a)],-1); SPR=Spray(f0,p,np.zeros((n,3)),np.minimum(.0014,g.lognormal(math.log(.0008),.3,n)),np.full(n,.6),.45); WS_=wet_spots(260)
    def rig(f):
        tur_at(TU,lerp(-ZB-.0012,.30,ss(4,58,f))); TU.location.z-=.0006; u=ss(-10,LEN+10,f); look((.150+.075*u,-.300+.075*u,C.z+.105-.045*u),(.006,0,C.z+.001),62,4.5,f,1,(TF,-.008,C.z+.008))
    def UPD(f): SPR.frame(f,WS_)
elif SHOT==6:
    world(); factory(); closing(); light('key',(-1.4,-2.2,3.3),(0,0,1.),1.4,95,(1,.95,.88),.5); light('t1',(TB.x-.7,TB.y+.55,1.55),TB,.25,12,(.8,.9,1),1.1); light('t2',(TB.x+.7,TB.y-.2,1.6),TB,.5,8,(1,.88,.72),.8)
    def rig(f): u=ss(-12,LEN+12,f); look((TB.x-.055+.050*u,TB.y-.480+.02*u,TB.z+.130-.02*u),(TB.x-.010+.004*u,TB.y-.176,TB.z+.004),46,5.6,f,.8,(TB.x-.01,TB.y-.180,TB.z+.018))
else:
    # ------------------------------------------------ cutaway
    MF=dict(M); src=open(f'{HERE}/section.py').read(); cut=lambda a,b: src.split(a)[1].split(b)[0]
    exec(cut('# ------------------------------------------------ materials\n','rb=.0159 if A.collar'),globals()); M={**MF,**M}; exec(cut('# ------------------------------------------------ light, backdrop, camera\n','cd=bpy.data.cameras'),globals())
    M['newcut']=mat('NewCut',(.74,.73,.70),.18,1.); M['bodyC']=mat('BodyCut',(.10,.105,.115),.45,.4,True)
    STG=[0,112,190,330,398,462,566,LEN]; SP=empty('AXIS'); SP.rotation_euler=AX
    half('collet',[(.0160,-.052),(.0160,-.0014),(.0166,-.0008),(.0290,-.0008),(.0300,-.0018),(.0300,-.020),(.0245,-.052)],'holdC','bore',SP); half('chuck',[(.0252,-.054),(.0303,-.021),(.0303,-.005),(.0312,-.004),(.046,-.004),(.062,-.017),(.062,-.085),(.0252,-.085)],'bodyC','tool',SP); half('draw',[(.0165,-.085),(.0165,-.0535),(.0245,-.0535),(.0245,-.085)],'plateC','tool',SP)
    TD=empty('TD',(0,0,.1),SP); drill(TD); TD.rotation_euler=(0,0,-2.35); cyl('dsh',.022,.05,(0,0,.112),'tool',.002,64,TD); TBR=empty('TB',(0,0,.1),SP); boring(TBR); cyl('bsh',.018,.04,(-.0021,0,.10),'tool',.002,64,TBR)
    WAF=disc_mesh(); WAF.parent=SP; ch=[chip_mesh(i) for i in range(12)]; CHD=[(inst('cd',ch[i%12],parent=SP),200+i*2.05,i%2,rng.uniform(-.25,.25),tuple(rng.uniform(0,6,3)),rng.uniform(-3,3,3)) for i in range(64)]; CHB=[(inst('cb',ch[i%12],parent=SP),470+i*3.1,rng.uniform(-1,1),tuple(rng.uniform(0,6,3)),rng.uniform(-3,3,3)) for i in range(30)]
    ZT=-.0160
    def zd(f):
        if f<=190: return lerp(.036,ZT,ss(118,184,f))
        if f<=350: return ZT+(-ZB-.0012-ZT)*(f-190)/160
        return lerp(-ZB-.0012,.22,ss(402,462,f))
    FB=190+160*(-ZB-ZT)/(-ZB-.0012-ZT)      # outer insert breaks through
    def zb(f):
        if f<=478: return lerp(.25,.0075,ss(430,476,f))
        if f<=556: return lerp(.0075,-ZB-.0010,(f-478)/78)
        return lerp(-ZB-.0010,.16,ss(566,612,f))
    q0=G.state(G.SEND)
    FACE=[obj('face%d'%i,[(0,0,0)]*3,[(0,1,2)],('etch',),parent=SP) for i in(0,1)]; SKN=obj('skin',[(0,0,0)]*3,[(0,1,2)],('skin','newcut'),parent=SP)
    rc=np.unique(np.r_[np.linspace(0,RD,40),RD+2e-7,np.linspace(RD,RA-2e-7,7)[1:],RA,np.linspace(RA,RF_,4)[1:],RF_+2e-7,np.linspace(RF_,RF_+CH,5)[1:],np.linspace(RF_+CH,RBO,22)[1:]]); nz_=48
    def work(dd,bb):
        """rebuild section faces (with forged grain lines) and rear skin for tool positions dd, bb"""
        t=top(rc,dd,bb); bot=-ZB+np.maximum(0,.0007-np.sqrt(np.maximum(0,.0007**2-np.maximum(0,rc-(RBO-.0007))**2))); t1=np.minimum(t,np.where(rc>RBO-1e-9,0,TF)); u=np.linspace(0,1,nz_)[:,None]; r=np.repeat(rc[None],nz_,0); z=bot+u*np.maximum(0,t-bot); ok=(t-bot)>2e-6
        zf=np.linspace(0,TF,14); rfl=np.linspace(0,1,16)[None]*(G.RF-RBO)+RBO; r2=np.repeat(rfl,14,0); c=.0007; e=np.minimum(zf,TF-zf); pull=np.where(e<c,c-np.sqrt(np.maximum(0,c*c-(c-np.clip(e,0,c))**2)),0)[:,None]; r2=np.minimum(r2,G.RF-pull); z2=np.repeat(zf[:,None],16,1)
        n1=len(rc); V=[];W_=[];F1=[]
        for (rr,zz,okc) in((r,z,ok),(r2,z2,np.ones(16,bool))):
            o=len(V); a,b=rr.shape; R0_,Z0_=G.trace(rr.ravel(),np.clip(zz.ravel()+ZB,0,None),q0); V+=np.stack([rr.ravel(),np.full(rr.size,-.00004),zz.ravel()],-1).tolist(); W_+=np.stack([R0_,0*R0_,Z0_],-1).tolist(); F1+=[(o+j*b+k,o+j*b+k+1,o+(j+1)*b+k+1,o+(j+1)*b+k) for j in range(a-1) for k in range(b-1) if okc[k] and okc[k+1]]
        V=np.array(V); W_=np.array(W_)
        for i,sx in enumerate((1,-1)):
            me=FACE[i].data; me.clear_geometry(); me.from_pydata((V*(sx,1,1)).tolist(),[],[q[::sx] for q in F1]); a=me.attributes.get('rest') or me.attributes.new('rest','FLOAT_VECTOR','POINT'); a.data.foreach_set('vector',(W_*(sx,1,1)).ravel()); me.update()
        i0=int(np.nonzero(ok)[0].min()); inner=[(rc[k],t[k]) for k in range(len(rc)-1,i0-1,-1)]; new=[bool(rc[k]<=RF_+CH and t[k]<float(top(rc[k]))-1e-7) for k in range(len(rc)-1,i0-1,-1)]
        out=[(r_,z_) for r_,z_ in zip(*SKIN) if r_>rc[i0]+1e-6 and not(z_>TF-1e-6 and r_<RBO)]; prof=[(rc[i0],-ZB)]+out+inner+[(rc[i0],-ZB)]; nw=[False]*(1+len(out))+new+[True]; m=len(prof); sg=72; v=[(a_*math.cos(pi*k/sg),a_*math.sin(pi*k/sg),b_) for k in range(sg+1) for a_,b_ in prof]
        me=SKN.data; me.clear_geometry(); f_=[(k*m+i,k*m+i+1,(k+1)*m+i+1,(k+1)*m+i) for k in range(sg) for i in range(m-1)]; me.from_pydata(v,[],f_); me.polygons.foreach_set('material_index',[1 if nw[i+1] else 0 for k in range(sg) for i in range(m-1)]); me.shade_smooth(); me.set_sharp_from_angle(angle=.6); me.update(); return float(rc[i0])
    def zoom(f): return ss(176,224,f)-ss(398,440,f)*.55+ss(470,500,f)*.25-ss(564,606,f)*.12
    def cam_at(q):
        d=lerp(.60,.33,q); T=Vector((lerp(.012,-.006,q),0,lerp(-.011,-.0085,q))); az,el=lerp(.16,.10,q),lerp(.17,.13,q); cam.location=T+Vector((d*math.sin(az)*math.cos(el),-d*math.cos(az)*math.cos(el),d*math.sin(el))); cam.rotation_euler=(T-cam.location).to_track_quat('-Z','Y').to_euler(); cd.lens=85
    def rig(f):
        a,b=zd(f),zb(f); dm=min(zd(x) for x in range(0,min(f,350)+1)) if f<350 else -ZB-.0012; bm=9. if f<478 else min(b,zb(min(f,556))); thru=f>=FB
        work(-9. if thru else dm,(-9. if f>=556 else bm)); TD.location.z=a; TBR.location=(.0012*ss(558,564,f),0,b); TD.hide_render=False
        WAF.hide_render=not thru; u=(f-FB)/24*.55; fall=min(.0062,.5*9.8*(max(0,u-.05)*.30)**2*3); s_=min(1,fall/.0062); WAF.location=(fall,0,-ZB-LEAD/2-.0002-.0115*(1-math.exp(-max(0,u)*3.2))); WAF.rotation_euler=(-1.0*min(1,max(0,u)*1.6),.35*s_,0)
        for o,b0,fl,j,r0,w in CHD:        # up the flutes of the (still) drill, out of the mouth, then down
            t=(f-b0)/24; z0=max(-ZB,zd(min(b0,350)))+.004; z=z0+.030*t; o.hide_render=t<0 or b0>FB+2; ang=-2.35+(.29*pi+(0 if fl else pi))+9.*(z-a)+j; rr=.0072; d=max(0,z-TF-.002); o.location=(rr*math.cos(ang)+(d*22)**2*.02,rr*math.sin(ang),min(z,TF+.03)); o.rotation_euler=tuple(np.array(r0)+w*t*2); o.scale=(.85,)*3
            if d>.035: o.hide_render=True
        for o,b0,j,r0,w in CHB:
            t=(f-b0)/24; z0=zb(min(max(b0,478),556))+.002; z=z0+.020*t; o.hide_render=t<0 or b0<481 or b0>556 or t>2.2; o.location=(-.0085+min(.0165,t*t*.05),-.002+.003*j,z); o.rotation_euler=tuple(np.array(r0)+w*t*2); o.scale=(.6,)*3
        cam_at(zoom(f)); return dm,bm
def camjson():
    out=[]
    for f in range(LEN):
        if SHOT==4:
            dm,bm=rig(f); bpy.context.view_layer.update(); a,b=zd(f),zb(f); W=lambda r,z:Vector((z,-.0001,-r)); left=min(WEB,max(0.,dm+ZB)) if f<FB else 0.      # r>0 is down on screen
            P=dict(slug=W(.004,-ZB+max(left,.0012)*.5),collar=W(.0135,-.006),flange=W(.0172,.002),collet=W(-.0225,-.012),chuck=W(-.045,-.030),drill=W(-.004,a+.030),insert=W(-.0035,a+.003),chips=W(.004,a+.018),bar=W(-.004,b+.030),bins=W(-.0098,b+.003),ring=W(-.0105,-ZB+.003),wafer=SP.matrix_world@Vector((WAF.location.x-.006,-.0002,WAF.location.z)),skinT=W(-.0112,-.008),
             sT=W(0,-ZB+WEB),sB=W(0,-ZB),sL=W(0,-ZB+left),bT=W(-RF_,-.006),bB=W(RF_,-.006),b0=W(-RA,-.006),b1=W(RA,-.006),L0=W(G.RF,-ZB),L1=W(G.RF,TF),cham=W(-(RF_+.0003),TF-.0002)); e=dict(left=round(left*1e3,3),through=f>=FB)
        else:
            rig(f); bpy.context.view_layer.update(); O=bpy.data.objects; P=dict(web=O['hpre'].matrix_world@Vector((.003,0,-ZB+.0028)),bore=O['hfin'].matrix_world@Vector((.004,.0105,-.012)),chips=Vector((TB.x-.075,TB.y-.226,TB.z+.005)),wafer=O['wafer'].matrix_world@Vector((.004,-.002,.0002)),fin=O['FIN'].matrix_world@Vector((.0145,0,TF))); e={}
        px={}
        for k,v in P.items(): c_=world_to_camera_view(S,cam,v); px[k]=(round(c_.x*1920,2),round((1-c_.y)*1080,2))
        out.append(dict(p=px,**e))
    json.dump(dict(part='collar',H0=0,d=0,stages=STG if SHOT==4 else [0,LEN],frames=out),open(f'{A.out}/s{SHOT}.json','w')); print('meta ok',SHOT)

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
def key():      # everything that moves in the cutaway
    return tuple(round(x,6) for o in[cam,TD,TBR,WAF]+[q[0] for q in CHD+CHB if not q[0].hide_render] for x in(*o.location,*o.rotation_euler))+(WAF.hide_render,)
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
        if SHOT==3:
            for o,b0,*_ in CH_: o.hide_render=f<b0+1
    R.filepath=p; bpy.ops.render.render(write_still=True); print(f'@@ shot {SHOT} frame {f} {time.time()-t:.1f}s',flush=True)
