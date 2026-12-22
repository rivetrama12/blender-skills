"""Hot- or cold-heading (--cold) of a lockbolt pin blank on a hydraulic press - procedural Blender film.
usage: python forge.py --assets DIR --out DIR --shot N [--frames a-b] [--step k] [--res W] [--spp N] [--cold]
Needs `pip install bpy==5.3.1` and the CC0 assets from fetch_assets.py. Units: metres."""
import bpy, bmesh, math, os, sys, argparse, random, time
import numpy as np
from mathutils import Vector, Matrix, noise as mnoise
ap=argparse.ArgumentParser()
ap.add_argument('--assets',default='.');ap.add_argument('--out',default='out');ap.add_argument('--shot',type=int,default=2)
ap.add_argument('--frames',default='');ap.add_argument('--step',type=int,default=1);ap.add_argument('--res',type=int,default=1280)
ap.add_argument('--spp',type=int,default=48);ap.add_argument('--stills',default='');ap.add_argument('--threads',type=int,default=0)
ap.add_argument('--cold',action='store_true',help='room-temperature heading: phosphated, oiled blank, no coil/glow/sparks'); ap.add_argument('--collar',action='store_true',help='cold-forge a 7/8 in collar preform instead of the pin head')
A=ap.parse_args(); COL_=A.collar; A.cold=A.cold or COL_; COLD=A.cold; A.assets=os.path.abspath(A.assets); A.out=os.path.abspath(A.out)
SHOT=A.shot; LEN={1:72,2:100,3:78,4:108 if A.cold else 120,5:84,6:168 if COL_ else 84}[SHOT]
random.seed(4); rng=np.random.default_rng(4)
bpy.ops.wm.read_factory_settings(use_empty=True)
S=bpy.context.scene; pi=math.pi
def ss(a,b,x): t=min(1,max(0,(x-a)/(b-a))); return t*t*t*(t*(6*t-15)+10)
def lerp(a,b,t): return a+(b-a)*t

# ---------------------------------------------------------------- materials
def noise_img(beta,seed,n=1024,cells=12):
    """tileable fBm baked to an image: ~2x cheaper on CPU than an 8-octave noise node"""
    g=np.random.default_rng(seed); k=np.hypot(np.fft.fftfreq(n)[:,None],np.fft.fftfreq(n)[None])*n; k[0,0]=1
    amp=np.where(k<cells*.35,0,np.maximum(k,cells)**-beta); a=np.fft.ifft2(np.fft.fft2(g.normal(size=(n,n)))*amp).real; a=np.clip(.5+.115*a/a.std(),0,1)
    im=bpy.data.images.new(f'fbm{beta}',n,n,float_buffer=True,is_data=True); p=np.ones((n,n,4),'f'); p[...,:3]=a[...,None]; im.pixels.foreach_set(p.ravel()); im.pack(); return im
FBM={k:noise_img(b,i) for i,(k,b) in enumerate(((.6,1.85),(.7,1.6)))}
class N:
    def __init__(s,name):
        s.m=bpy.data.materials.new(name); s.m.use_nodes=True; s.t=s.m.node_tree
        s.b=next(n for n in s.t.nodes if n.type=='BSDF_PRINCIPLED'); s.o=next(n for n in s.t.nodes if n.type=='OUTPUT_MATERIAL')
    def n(s,k,**kw):
        x=s.t.nodes.new('ShaderNode'+k)
        for a,v in kw.items(): setattr(x,a,v)
        return x
    def l(s,a,b): s.t.links.new(a,b)
    def set(s,**kw):
        for k,v in kw.items(): s.b.inputs[k.replace('_',' ')].default_value=v
    def ramp(s,src,stops):
        r=s.n('ValToRGB'); e=r.color_ramp.elements
        while len(e)<len(stops): e.new(.5)
        for q,(p,c) in zip(e,stops): q.position=p; q.color=(c,c,c,1) if not isinstance(c,tuple) else (*c,1)
        s.l(src,r.inputs[0]); return r.outputs[0]
    def noise(s,scale,detail=5,vec=None,rough=.6,stretch=None):
        if vec is None:
            i=s.n('TexImage',projection='BOX'); i.projection_blend=.3; i.image=FBM[.7 if rough>.65 else .6]; mp=s.n('Mapping'); q=stretch or (1,1,1); mp.inputs['Scale'].default_value=tuple(scale/12*x for x in q)
            s.k=getattr(s,'k',0)+1; mp.inputs['Location'].default_value=(.37*s.k,.61*s.k,.13*s.k)
            s.l(s.n('TexCoord').outputs['Object'],mp.inputs[0]); s.l(mp.outputs[0],i.inputs[0]); return i.outputs[0]
        n=s.n('TexNoise'); n.inputs['Scale'].default_value=scale; n.inputs['Detail'].default_value=detail; n.inputs['Roughness'].default_value=rough
        if stretch: m=s.n('Mapping'); m.inputs['Scale'].default_value=stretch; s.l(vec,m.inputs[0]); vec=m.outputs[0]
        s.l(vec,n.inputs['Vector']); return n.outputs[0]
    def mix(s,f,a,b,mode='MIX'):
        m=s.n('Mix',data_type='RGBA',blend_type=mode)
        for i,v in ((0,f),(6,a),(7,b)):
            if hasattr(v,'links'): s.l(v,m.inputs[i])
            else: m.inputs[i].default_value=(*v,1) if isinstance(v,tuple) else v
        return m.outputs[2]
    def math(s,op,a,b=0.):
        m=s.n('Math',operation=op)
        for i,v in enumerate((a,b)):
            if hasattr(v,'links'): s.l(v,m.inputs[i])
            else: m.inputs[i].default_value=v
        return m.outputs[0]
    def bump(s,h,str_=.2,dist=.001):
        b=s.n('Bump'); b.inputs['Strength'].default_value=str_; b.inputs['Distance'].default_value=dist
        s.l(h,b.inputs['Height']); s.l(b.outputs[0],s.b.inputs['Normal'])

def tex(m,name,ch,scale,data=False):
    i=m.n('TexImage',projection='BOX'); i.projection_blend=.25
    i.image=bpy.data.images.load(f'{A.assets}/tex/{name}/{ch}.jpg',check_existing=True)
    if data: i.image.colorspace_settings.name='Non-Color'
    mp=m.n('Mapping'); mp.inputs['Scale'].default_value=(scale,)*3
    m.l(m.n('TexCoord').outputs['Object'],mp.inputs[0]); m.l(mp.outputs[0],i.inputs[0]); return i.outputs[0]

def paint(name,col,wear=.5,rough=.38,grime=.6):
    m=N(name); n1=m.noise(3,8); n2=m.noise(26,8)
    # chipped edges: bevel-normal difference broken up by noise
    ed=0.
    if SHOT==2:
        bv=m.n('Bevel',samples=2); bv.inputs['Radius'].default_value=.006
        g=m.n('NewGeometry'); d=m.n('VectorMath',operation='DOT_PRODUCT'); m.l(bv.outputs[0],d.inputs[0]); m.l(g.outputs['Normal'],d.inputs[1]); ed=m.math('SUBTRACT',1,d.outputs['Value'])
    e=m.math('ADD',ed,m.math('MULTIPLY',m.math('SUBTRACT',n2,.62),.35))
    chip=m.ramp(e,[(.05,0.),(.09,wear)])
    spots=m.ramp(m.noise(9,10,rough=.75),[(.68,0.),(.70,wear)])
    chip=m.math('MAXIMUM',chip,spots)
    dirt=m.ramp(n1,[(.35,0.),(.75,grime)])
    streak=m.ramp(m.noise(14,6,stretch=(1,1,.08)),[(.5,0.),(.8,grime*.7)])
    dirt=m.math('MAXIMUM',dirt,streak)
    c=m.mix(dirt,col,tuple(x*.28+.008 for x in col)); c=m.mix(chip,c,(.16,.13,.11))
    m.l(c,m.b.inputs['Base Color']); m.l(m.math('MULTIPLY',chip,.85),m.b.inputs['Metallic'])
    r=m.math('ADD',m.math('MULTIPLY',dirt,.3),rough); m.l(m.math('ADD',r,m.math('MULTIPLY',m.math('SUBTRACT',n2,.5),.25)),m.b.inputs['Roughness'])
    m.bump(m.math('SUBTRACT',m.noise(240,2),m.math('MULTIPLY',chip,1.5)),.12,.0006); return m.m
def steel(name,col=(.42,.41,.40),r=(.22,.5),oxide=.0,scale=1,stretch=None,bump=.1,oil=0):
    m=N(name); n1=m.noise(22*scale,8,stretch=stretch); n2=m.noise(160*scale,4,stretch=stretch)
    blot=m.math('MAXIMUM',m.ramp(m.noise(11*scale,8,rough=.7),[(.36,0.),(.80,oxide)]),m.ramp(m.noise(47*scale,8,rough=.7),[(.60,0.),(.74,oxide*.8)]))
    c=m.mix(blot,col,(.055,.042,.036)); m.l(c,m.b.inputs['Base Color'])
    m.l(m.math('SUBTRACT',1,m.math('MULTIPLY',blot,.45)),m.b.inputs['Metallic'])
    m.l(m.math('ADD',m.ramp(n1,[(.3,r[0]),(.7,r[1])]),m.math('MULTIPLY',blot,.2)),m.b.inputs['Roughness'])
    m.bump(m.math('ADD',n2,n1),bump,.0005); m.b.inputs['Coat Weight'].default_value=oil; m.b.inputs['Coat Roughness'].default_value=.15
    return m.m
def plain(name,col,rough=.5,metal=0.,emit=0.,ecol=None):
    m=N(name); m.set(Base_Color=(*col,1),Roughness=rough,Metallic=metal)
    if emit: m.set(Emission_Color=(*(ecol or col),1),Emission_Strength=emit)
    return m.m
M=dict(
 blue=paint('PressBlue',(.018,.075,.17)), grey=paint('Grey',(.30,.31,.31),.4), orange=paint('RobotOrange',(.72,.13,.012),.25,.32,.35),
 yellow=paint('Yellow',(.75,.42,.02),.5), dark=paint('DarkGrey',(.035,.037,.04),.5),
 chrome=steel('Chrome',(.62,.62,.61),(.05,.13),0,bump=.02,oil=.3), mach=steel('Machined',(.36,.35,.34),(.2,.42),.55),
 bolt=steel('BlackBolt',(.09,.085,.08),(.3,.5),.4), tool=steel('ToolSteel',(.17,.165,.16),(.26,.46),.7,scale=6,bump=.25),
 die=steel('DieFace',(.19,.18,.17),(.2,.42),.75,scale=14,bump=.3,oil=.7 if COLD else .15), alu=steel('Alu',(.55,.55,.55),(.25,.4),.12),
 rubber=plain('Rubber',(.012,.012,.013),.45), copper=steel('Copper',(.72,.30,.17),(.16,.4),.35,scale=5),
 ceramic=plain('Ceramic',(.52,.48,.42),.85), glass=plain('Dial',(.75,.75,.72),.12), red=plain('Red',(.5,.012,.01),.3),
 green=plain('LampG',(.02,.5,.08),.3,0,5), amber=plain('LampA',(.5,.18,.01),.3), redl=plain('LampR',(.4,.01,.01),.3),
 white=plain('Label',(.6,.6,.57),.5), black=plain('Black',(.01,.01,.011),.4), screen=plain('Screen',(.01,.03,.05),.15,0,1.2,(.05,.25,.4)))
if COLD:   # ground, oiled tooling: no baked-on scale
    M['tool']=steel('ToolSteelC',(.15,.15,.15),(.27,.38),.12,scale=6,bump=.05,oil=.3); M['die']=steel('DieFaceC',(.21,.205,.20),(.23,.265),.03,scale=14,bump=.002,oil=.5); M['punch']=steel('PunchC',(.13,.128,.125),(.23,.32),.08,scale=75,stretch=(.02,.02,1),bump=.06,oil=.35)
# finished pin: phosphate/oil steel
M['pin']=steel('PinSteel',(.40,.39,.37),(.17,.32),.22,scale=12,bump=.08,oil=.25)
M['collar']=steel('Collar',(.62,.56,.40),(.2,.34),.12,scale=10,bump=.06)
def stripes():
    m=N('Hazard'); tc=m.n('TexCoord'); w=m.n('TexWave',bands_direction='DIAGONAL'); w.inputs['Scale'].default_value=5.; m.l(tc.outputs['Object'],w.inputs[0])
    c=m.mix(m.ramp(w.outputs[1],[(.49,0.),(.51,1.)]),(.012,.012,.012),(.70,.40,.02)); c=m.mix(m.ramp(m.noise(18,8,rough=.7),[(.5,0.),(.75,.75)]),c,(.07,.06,.05))
    m.l(c,m.b.inputs['Base Color']); m.set(Roughness=.5); return m.m
M['haz']=stripes()

# ---------------------------------------------------------------- geometry helpers
COL=S.collection
def add(name,me,mat,loc=(0,0,0),rot=(0,0,0),parent=None,smooth=40):
    o=bpy.data.objects.new(name,me); COL.objects.link(o); o.location=loc; o.rotation_euler=rot
    if mat: me.materials.clear(); me.materials.append(M[mat] if isinstance(mat,str) else mat)
    if smooth: me.shade_smooth(); me.set_sharp_from_angle(angle=math.radians(smooth))
    if parent: o.parent=parent
    return o
def box(name,size,loc,mat,bev=.006,parent=None,rot=(0,0,0),seg=3):
    bm=bmesh.new(); bmesh.ops.create_cube(bm,size=1); bmesh.ops.scale(bm,vec=size,verts=bm.verts)
    if bev: bmesh.ops.bevel(bm,geom=bm.edges[:],offset=min(bev,min(size)*.45),segments=seg,profile=.5,affect='EDGES')
    me=bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); return add(name,me,mat,loc,rot,parent,35)
def lathe(name,prof,mat,loc=(0,0,0),seg=64,parent=None,rot=(0,0,0),smooth=35,bev=0):
    """prof: [(r,z)...] ; r=0 collapses to a pole"""
    v=[];f=[];idx=[]
    for r,z in prof:
        if r<1e-7: idx.append([len(v)]*seg); v.append((0,0,z))
        else: idx.append(list(range(len(v),len(v)+seg))); v+=[(r*math.cos(2*pi*k/seg),r*math.sin(2*pi*k/seg),z) for k in range(seg)]
    for a,b in zip(idx,idx[1:]):
        for k in range(seg):
            q=[a[k],a[(k+1)%seg],b[(k+1)%seg],b[k]]; q=list(dict.fromkeys(q))
            if len(q)>2: f.append(q)
    me=bpy.data.meshes.new(name); me.from_pydata(v,[],f); me.update(); return add(name,me,mat,loc,rot,parent,smooth)
def cyl(name,r,h,loc,mat,bev=.003,seg=48,parent=None,rot=(0,0,0)):
    b=min(bev,r*.4,h*.4); c=[(0,-h/2),(r-b,-h/2),(r-b*.3,-h/2+b*.3),(r,-h/2+b),(r,h/2-b),(r-b*.3,h/2-b*.3),(r-b,h/2),(0,h/2)]
    return lathe(name,c,mat,loc,seg,parent,rot)
def hexb(name,r,h,loc,mat='bolt',parent=None,rot=(0,0,0)): return cyl(name,r,h,loc,mat,.0015,6,parent,rot)
def tube(name,pts,r,mat,parent=None,cyc=False,res=12):
    c=bpy.data.curves.new(name,'CURVE'); c.dimensions='3D'; c.bevel_depth=r; c.bevel_resolution=4; c.resolution_u=res
    s=c.splines.new('NURBS'); s.points.add(len(pts)-1); s.order_u=4; s.use_endpoint_u=not cyc; s.use_cyclic_u=cyc
    for p,q in zip(s.points,pts): p.co=(*q,1)
    o=bpy.data.objects.new(name,c); COL.objects.link(o); c.materials.append(M[mat]); o.parent=parent; return o
def text(s,size,loc,rot,mat,parent=None,ext=.0008):
    c=bpy.data.curves.new(s,'FONT'); c.body=s; c.size=size; c.extrude=ext; c.align_x='CENTER'; c.align_y='CENTER'
    try: c.font=bpy.data.fonts.load('/usr/share/fonts/opentype/inter/Inter-Bold.otf',check_existing=True)
    except Exception: pass
    c.materials.append(M[mat]); o=bpy.data.objects.new(s,c); COL.objects.link(o); o.location=loc; o.rotation_euler=rot; o.parent=parent; return o
def empty(name,loc=(0,0,0),parent=None):
    o=bpy.data.objects.new(name,None); COL.objects.link(o); o.location=loc; o.parent=parent; return o
def cap_screw(loc,r=.009,parent=None,rot=(0,0,0)):
    return lathe('capscrew',[(0,.004),(r*.5,.004),(r*.5,r*1.1),(r*.9,r*1.1),(r,r),(r,0)],'bolt',loc,18,parent,rot)

# ---------------------------------------------------------------- PRESS
DZ=.98                       # die face height
R0=.011; RH=.020; GAP=.0015; CAV=.0125; RS=(RH**2+CAV**2)/(2*CAV)   # shank r, head r, closing gap, cavity depth, crown sphere radius
if COL_:
    sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))); import collar_geo as G
    RH=G.RF; GAP=G.SEND
def press():
    box('base',(1.0,.80,.66),(0,0,.42),'blue',.012); box('plinth',(1.1,.9,.09),(0,0,.045),'dark',.008)
    box('panel',(.62,.012,.40),(0,-.405,.44),'grey',.005)
    for x in(-.28,.28):
        for z in(.27,.61): cap_screw((x,-.411,z),.008,rot=(pi/2,0,0))
    for i in range(9): box('louver',(.4,.008,.012),(0,-.414,.34+i*.022),'dark',.002,rot=(.5,0,0))
    for x in(-.5,.5):
        for y in(-.4,.4): hexb('anchor',.022,.025,(x,y,.10)); cyl('w',.03,.005,(x,y,.092),'mach',.001)
    # bolster with T-slots
    for i,(y,w) in enumerate(((-.31,.13),(-.155,.13),(0,.13),(.155,.13),(.31,.13))): box('bolster',(.96,w,.08),(0,y,.79),'mach',.003)
    box('bolster_low',(.96,.75,.05),(0,0,.765),'mach',.003)
    # die holder + clamps
    lathe('dieholder',[(.176,.83),(.176,.905),(.170,.911),(.120,.911),(.120,.932),(.116,.936),(.0755,.936),(.0755,.9)],'tool',seg=96)
    for k in range(8): a=2*pi*k/8+.2; cap_screw((.146*math.cos(a),.146*math.sin(a),.911),.010)
    for k in range(6): a=2*pi*k/6+.5; cap_screw((.099*math.cos(a),.099*math.sin(a),.936),.0065)
    for sx in(-1,1):
        box('clamp',(.13,.05,.026),(sx*.225,0,.925),'mach',.004); hexb('cn',.018,.022,(sx*.235,0,.949)); cyl('stud',.009,.06,(sx*.235,0,.965),'bolt'); box('heel',(.04,.05,.085),(sx*.275,0,.872),'bolt',.003)
    rb=.0159 if COL_ else .0113
    lathe('die',[(.075,.9),(.075,DZ-.003),(.072,DZ)]+([(.0467,DZ),(.0462,DZ-.0006),(.0458,DZ-.0006),(.0453,DZ),(.0287,DZ),(.0282,DZ-.0006),(.0278,DZ-.0006),(.0273,DZ)] if COL_ else [(.040,DZ),(.0395,DZ-.0006),(.0385,DZ-.0006),(.038,DZ)])+[(rb+.0012,DZ),(rb+.0004,DZ-.0004),(rb,DZ-.0014),(rb,.88)],'die',seg=128)
    # columns
    for x in(-.40,.40):
        for y in(-.28,.28):
            cyl('col',.045,1.30,(x,y,1.45),'chrome',.002,64); cyl('colcollar',.068,.05,(x,y,.853),'mach',.005); hexb('colnut',.075,.07,(x,y,2.43),'mach')
    # crown + cylinder
    box('crown',(1.02,.80,.34),(0,0,2.22),'blue',.014); box('crownlip',(1.06,.84,.03),(0,0,2.06),'blue',.005)
    cyl('mainCyl',.21,.42,(0,0,2.6),'blue',.01,96); cyl('cylflange',.25,.05,(0,0,2.42),'mach',.006,96); cyl('cylcap',.23,.05,(0,0,2.83),'mach',.006,96)
    for k in range(12): a=2*pi*k/12; hexb('cb',.015,.02,(.228*math.cos(a),.228*math.sin(a),2.455))
    text('HYDRAULIC PRESS',.07,(0,-.402,2.27),(pi/2,0,0),'white'); text('500 T  ·  COLD FORGING' if COL_ else '500 T  ·  COLD HEADING' if COLD else '160 T  ·  HOT HEADING',.034,(0,-.402,2.185),(pi/2,0,0),'white')
    # gauge
    cyl('gauge',.055,.03,(-.40,-.415,2.22),'chrome',.004,48,rot=(pi/2,0,0)); cyl('gface',.049,.002,(-.40,-.431,2.22),'glass',.0002,48,rot=(pi/2,0,0))
    for k in range(11): a=-.75*pi*(k/5-1); box('tick',(.002,.001,.008),(-.40+.041*math.sin(a),-.4325,2.22+.041*math.cos(a)),'black',0,rot=(0,a,0))
    # lamp stack
    cyl('pole',.01,.2,(.42,-.3,2.49),'alu')
    for k,m in enumerate(('green','amber','redl')): cyl('lamp',.028,.05,(.42,-.3,2.6+k*.052),m,.004)
    # hydraulics
    box('manifold',(.2,.12,.16),(.32,.18,2.47),'mach',.005)
    for k in range(3): box('valve',(.05,.16,.05),(.26+k*.06,.18,2.575),'dark',.004); cyl('sol',.02,.05,(.26+k*.06,.08,2.575),'black',.003,24,rot=(pi/2,0,0))
    for k in range(4):
        y=.05+k*.09; tube('hose',[(.42,y,2.47),(.62,y,2.48),(.78,y+.02,2.3),(.80,y+.05,1.7),(.80,y+.08,1.0),(.82,y+.1,.52),(1.0,y+.1,.44),(1.13,y+.1,.45)],.017,'rubber')
        cyl('fit',.022,.05,(.445,y,2.47),'chrome',.003,24,rot=(0,pi/2,0))
    tube('pipe',[(.30,-.36,2.42),(.30,-.36,2.55),(.22,-.2,2.72),(.18,-.1,2.72)],.012,'chrome')
    # power unit
    box('tank',(.62,.8,.6),(1.42,.35,.36),'grey',.012); cyl('motor',.15,.42,(1.42,.32,.84),'blue',.012,48,rot=(pi/2,0,0))
    for k in range(16): a=2*pi*k/16; box('fin',(.006,.34,.03),(1.42+.16*math.sin(a),.32,.84+.16*math.cos(a)),'blue',.001,rot=(0,a,0))
    cyl('fan',.155,.09,(1.42,.07,.84),'dark',.01,48,rot=(pi/2,0,0)); cyl('acc',.07,.55,(1.62,.65,.95),'red',.03,32)
    # pendant panel
    tube('arm',[(.5,-.36,1.98),(.72,-.40,1.98),(.86,-.44,1.98),(.86,-.44,1.9),(.86,-.44,1.62)],.018,'grey')
    p=empty('panel',(.86,-.46,1.42)); p.rotation_euler=(0,0,.25); box('hmi',(.30,.12,.40),(0,0,0),'grey',.012,p); box('scr',(.22,.004,.14),(0,-.061,.09),'screen',.002,p)
    for k in range(5): box('bar',(.02,.002,.02+.015*((k*7)%5)),(-.075+k*.037,-.0635,.06+.0075*((k*7)%5)),'green',0,p)
    for k,m in enumerate(('green','amber','white')): cyl('btn',.013,.02,(-.08+k*.05,-.065,-.05),m,.003,24,p,(pi/2,0,0))
    cyl('esb',.03,.012,(.085,-.062,-.09),'yellow',.002,32,p,(pi/2,0,0)); cyl('es',.02,.03,(.085,-.08,-.09),'red',.007,32,p,(pi/2,0,0))
    # slide (moving)
    s=empty('SLIDE',(0,0,DZ+.30))        # origin = punch face plane
    zb=.205
    box('slide',(1.0,.74,.17),(0,0,zb+.085),'blue',.012,s); box('hz',(.70,.004,.05),(0,-.3725,zb+.04),'haz',0,s)
    text('SWL 500 T' if COLD else 'SWL 160 T',.03,(0,-.371,zb+.115),(pi/2,0,0),'white',s)
    for x in(-.40,.40):
        for y in(-.28,.28):
            lathe('bush',[(.0455,zb-.05),(.066,zb-.05),(.069,zb-.047),(.069,zb+.22),(.066,zb+.223),(.0455,zb+.223)],'mach',(x,y,0),64,s)
            lathe('wiper',[(.0452,zb-.058),(.054,zb-.058),(.056,zb-.05)],'rubber',(x,y,0),48,s)
    cyl('ram',.11,1.2,(0,0,zb+.17+.6),'chrome',.003,96,s); cyl('ramfl',.16,.04,(0,0,zb+.19),'mach',.005,64,s)
    for k in range(8): a=2*pi*k/8; hexb('rb',.014,.018,(.135*math.cos(a),.135*math.sin(a),zb+.218),parent=s)
    cyl('pplate',.17,.045,(0,0,zb-.0225),'tool',.004,96,s); lathe('pholder',[(.105,zb-.045),(.105,.100),(.099,.094),(.0385,.094)],'tool',seg=96,parent=s)
    for k in range(6): a=2*pi*k/6+.3; cap_screw((.072*math.cos(a),.072*math.sin(a),.094),.0085,s,(pi,0,0)); 
    for k in range(6): a=2*pi*k/6; cap_screw((.138*math.cos(a),.138*math.sin(a),zb-.045),.010,s,(pi,0,0))
    if COL_:   # extrusion punch fixed to the slide; flange/stripper sleeve slides on it
        rr=np.linspace(0,G.RA,24); lathe('punch',[(float(r),float(G.nose(r))-G.C) for r in rr]+[(G.RA,.1)],'punch',seg=128,parent=s)
        global SLV; SLV=empty('SLEEVE',(0,0,0),s); lathe('sleeve',[(.0111,.135),(.038,.135),(.038,.018),(.034,.004),(.0325,0),(.0113,0),(.0111,.0003)],'punch',seg=128,parent=SLV)
    pr=[(.038,.1),(.038,.018),(.034,.004),(.0325,0),(RH+.0007,0),(RH+.0001,.0004)]
    for k in range(1,25): a=k/24*math.asin(RH/RS); a=math.asin(RH/RS)-a; pr.append((RS*math.sin(a),RS*math.cos(a)-(RS-CAV)))
    pr=[(r,z) for r,z in pr]; pr[-1]=(0,CAV)
    if not COL_: lathe('punch',pr,'punch' if COLD else 'die',seg=128,parent=s)
    # lube nozzles
    for sx in(-1,1):
        tube('lube',[(sx*.30,.16,.88),(sx*.30,.16,1.02),(sx*.25,.14,1.07),(sx*.19,.105,1.05)],.006,'copper'); cyl('noz',.009,.03,(sx*.18,.10,1.045),'chrome',.002,16,rot=(0,sx*1.1,0))
    return s

# ---------------------------------------------------------------- ROBOT
RB=Vector((-1.30,-.10,0)); L1,L2,SH=.62,.64,.86; GL=.27
def robot():
    r={}; box('rped',(.42,.42,.30),(RB.x,RB.y,.15),'dark',.01); cyl('rbase',.19,.16,(RB.x,RB.y,.38),'orange',.012,64)
    y=r['yaw']=empty('Ryaw',(RB.x,RB.y,0)); cyl('turret',.175,.2,(0,0,.56),'orange',.03,64,y); box('shl',(.24,.30,.34),(0,0,.76),'orange',.05,y,seg=5)
    cyl('m1',.075,.16,(-.16,-.06,.72),'black',.012,32,y)
    a=r['a']=empty('Ra',(0,0,SH),y)
    cyl('j1',.105,.36,(0,0,0),'orange',.02,48,a,(pi/2,0,0)); cyl('j1c',.075,.38,(0,0,0),'dark',.008,48,a,(pi/2,0,0))
    box('ua',(.15,.14,L1),(0,-.02,L1/2),'orange',.045,a,seg=5); box('ua2',(.10,.145,L1*.55),(0,-.02,L1/2),'dark',.03,a,seg=4)
    text('R-1100',.045,(0,-.0935,L1*.5),(pi/2,-pi/2,0),'white',a)
    b=r['b']=empty('Rb',(0,0,L1),a)
    cyl('j2',.088,.28,(0,0,0),'orange',.02,48,b,(pi/2,0,0)); cyl('j2c',.06,.30,(0,0,0),'dark',.006,48,b,(pi/2,0,0)); cyl('m2',.055,.16,(0,.06,-.11),'black',.01,32,b)
    box('fa',(.115,.115,L2*.75),(0,0,L2*.42),'orange',.04,b,seg=5); cyl('fa2',.048,.3,(0,0,L2*.80),'orange',.01,48,b)
    tube('dress',[(.02,.12,-.05),(-.10,.12,.1),(-.12,.05,.3),(-.09,.0,.5),(-.06,0,L2)],.014,'rubber',b)
    w=r['w']=empty('Rw',(0,0,L2),b); cyl('j3',.055,.13,(0,0,0),'orange',.012,40,w,(pi/2,0,0))
    h=r['h']=w      # tool frame: +X points at the part
    cyl('fl',.036,.05,(.055,0,0),'mach',.004,40,h,(0,pi/2,0)); box('gb',(.075,.10,.055),(.115,0,0),'alu',.006,h); box('gb2',(.03,.105,.02),(.115,0,0),'black',.002,h)
    for k in(-.03,.03):
        for q in(-.015,.015): cap_screw((.115+q*1.5,k,.0275),.0045,h)
    for sy,n in((1,'f1'),(-1,'f2')):
        f=r[n]=empty(n,(0,0,0),h); box('car',(.03,.03,.05),(.160,sy*.026,0),'mach',.003,f); box('fing',(.105,.009,.016),(GL-.05,sy*.0175,0),'tool',.0015,f)
        box('pad',(.022,.0065,.010),(GL,sy*.0145,0),'tool',.001,f)
        cap_screw((.160,sy*.041,0),.004,f,(-sy*pi/2,0,0))
    return r
def pose(r,P,grip):
    """P = world position of the part axis at the jaw centre; hand stays level"""
    d=Vector((P.x-RB.x,P.y-RB.y)); yaw=math.atan2(d.y,d.x); q=d.length-GL; z=P.z-SH; D=min(math.hypot(q,z),L1+L2-1e-4)
    el=math.atan2(z,q); c=math.acos((L1*L1+D*D-L2*L2)/(2*L1*D)); th1=el+c
    ex,ez=L1*math.cos(th1),L1*math.sin(th1); th2=math.atan2(z-ez,q-ex)
    r['yaw'].rotation_euler=(0,0,yaw); r['a'].rotation_euler=(0,pi/2-th1,0); r['b'].rotation_euler=(0,th1-th2,0); r['w'].rotation_euler=(0,th2-pi/2,0)
    for n,s in(('f1',1),('f2',-1)): r[n].location.y=s*grip

# ---------------------------------------------------------------- BILLET : volume-constant upsetting into the punch cavity
def cavr(z,face):
    h=z-face; h=np.asarray(h); out=np.full(h.shape,RH)
    q=h+RS-CAV; m=h>0; out[m]=np.sqrt(np.clip(RS**2-q[m]**2,0,None)); return np.minimum(out,RH)
_z=np.linspace(0,GAP+CAV,4000); VH=np.trapezoid(pi*cavr(_z,GAP)**2,_z); H0=VH/(pi*R0**2); LS=.074
def outline(face,NP=150):
    """(r,z) of the free billet above the die for a given punch-face height."""
    H=min(H0,face+CAV); z=np.linspace(0,H,1500); t=z/H; w=min(1,max(0,(H0-H)/(H0-GAP-CAV)))
    edge=.0008; rnd=np.where(z>H-edge,-(edge-np.sqrt(np.clip(edge**2-(z-H+edge)**2,0,None))),0)
    base=R0*(1+.42*w**.8*(4*t*(1-t))**.8)
    lim=cavr(z,face)
    if face>H0: r=base+rnd
    else:
        lo,hi=.6,4.
        for _ in range(40):
            k=(lo+hi)/2; r=np.minimum(base*k+rnd,lim)
            if np.trapezoid(pi*r*r,z)<VH: lo=k
            else: hi=k
    r=np.maximum(r,0); R=np.r_[r,0]; Z=np.r_[z,H]; s=np.r_[0,np.cumsum(np.hypot(np.diff(R),np.diff(Z)))]
    u=np.linspace(0,s[-1],NP); return np.interp(u,s,R),np.interp(u,s,Z)
SEG=160; NP=150; NB=36
shz=np.linspace(-LS,0,NB,endpoint=False); shr=np.full(NB,R0); shr[0]=0; shz[1]=-LS; shr[1]=R0-.0012; shz[2]=-LS+.0012
r0,z0=outline(1.); REST=(np.r_[shr,r0],np.r_[shz,z0]); th=np.arange(SEG)*2*pi/SEG; CT,ST=np.cos(th),np.sin(th)
WOB=np.array([mnoise.noise((math.cos(a)*1.4,math.sin(a)*1.4,3)) for a in th])
RUNS=np.array([.45*math.sin(2*a+.6)+.38*math.sin(5*a+1.9)+.14*math.sin(9*a+.4) for a in th])   # broad, rounded oil runs
FING=np.array([mnoise.noise((math.cos(a)*3.2,math.sin(a)*3.2,8))+.18*mnoise.noise((math.cos(a)*7,math.sin(a)*7,2)) for a in th])
def glow(m,K):
    """temperature [K] -> colour of incandescent steel as a camera records it"""
    return m.ramp(m.math('DIVIDE',m.math('SUBTRACT',K,800),900),[(0.,(1.,.02,.0)),(.35,(1.,.105,.001)),(.62,(1.,.21,.004)),(.80,(1.,.36,.018)),(1.,(1.,.58,.12))])
def billet_mat():
    m=N('HotSteel'); rest=m.n('Attribute',attribute_name='rest').outputs['Vector']; T=m.n('Attribute',attribute_name='temp').outputs['Fac']
    brk=m.n('Attribute',attribute_name='brk').outputs['Fac']
    n1=m.noise(260,9,rest,.68); n2=m.noise(900,6,rest); vor=m.n('TexVoronoi',feature='DISTANCE_TO_EDGE'); vor.inputs['Scale'].default_value=230
    dv=m.n('VectorMath',operation='ADD'); nn=m.n('TexNoise'); nn.inputs['Scale'].default_value=300; m.l(rest,nn.inputs['Vector']); sc=m.n('VectorMath',operation='SCALE'); sc.inputs['Scale'].default_value=.004; m.l(nn.outputs[1],sc.inputs[0]); m.l(rest,dv.inputs[0]); m.l(sc.outputs[0],dv.inputs[1]); m.l(dv.outputs[0],vor.inputs['Vector'])
    crack=m.math('SUBTRACT',1,m.ramp(vor.outputs[0],[(.0,0.),(.045,1.)]))          # glowing cracks between scale plates
    thr=m.math('ADD',n1,m.math('SUBTRACT',.055,m.math('MULTIPLY',brk,.075)))                                # scale spalls as strain grows
    scale=m.math('SUBTRACT',m.ramp(thr,[(.47,0.),(.56,1.)]),crack); scale=m.math('MAXIMUM',scale,0)
    K=m.math('ADD',m.math('SUBTRACT',T,m.math('MULTIPLY',scale,250)),m.math('ADD',m.math('MULTIPLY',m.math('SUBTRACT',n2,.5),90),m.math('MULTIPLY',m.math('SUBTRACT',m.noise(75,4,rest),.5),330)))
    bb=glow(m,K); st=m.math('MULTIPLY',m.math('POWER',m.math('DIVIDE',K,1400),9),2.1)
    m.l(bb,m.b.inputs['Emission Color']); m.l(st,m.b.inputs['Emission Strength'])
    m.l(m.mix(scale,(.17,.15,.14),(.035,.03,.028)),m.b.inputs['Base Color']); m.set(Metallic=.35); m.l(m.math('ADD',.45,m.math('MULTIPLY',scale,.3)),m.b.inputs['Roughness'])
    m.bump(m.math('ADD',m.math('MULTIPLY',scale,.8),m.math('MULTIPLY',n2,.5)),.55,.0004); return m.m
def oil_mat():
    m=N('Oil'); m.set(Base_Color=(.92,.80,.55,1),Roughness=.03,IOR=1.47,Transmission_Weight=1.); return m.m
def cold_mat():
    """grey zinc-phosphate coat that burnishes to bright steel where the metal has flowed, under a film of forming oil"""
    m=N('ColdSteel'); at=lambda n:m.n('Attribute',attribute_name=n); rest=at('rest').outputs['Vector']; burn=at('burn').outputs['Fac']; wet=m.ramp(at('wet').outputs['Fac'],[(0.,0.),(1.,1.)])   # signed distance to the oil front, clamped here so the edge stays smooth between mesh rows
    n1=m.noise(420,8,rest,.68); n2=m.noise(1500,5,rest); n3=m.noise(90,5,rest); st=m.noise(240,6,rest,.6,(1,1,.10))
    b=m.math('ADD',m.math('MULTIPLY',burn,1.55),m.math('MULTIPLY',m.math('SUBTRACT',m.math('ADD',n1,st),1.),1.5)); b=m.ramp(b,[(.30,0.),(.85,1.)])
    ph=m.mix(m.ramp(n2,[(.35,0.),(.65,1.)]),(.150,.153,.162),(.270,.274,.284)); ph=m.mix(m.ramp(n3,[(.35,0.),(.75,.6)]),ph,(.115,.114,.117))
    c=m.mix(b,ph,(.50,.485,.465)); c=m.mix(m.math('MULTIPLY',wet,m.math('SUBTRACT',.80,m.math('MULTIPLY',b,.74))),c,(.022,.020,.017)); m.l(c,m.b.inputs['Base Color'])
    m.l(m.math('ADD',.35,m.math('MULTIPLY',b,.65)),m.b.inputs['Metallic'])
    m.l(m.math('ADD',m.math('SUBTRACT',.60,m.math('MULTIPLY',b,.38)),m.math('MULTIPLY',m.math('SUBTRACT',st,.5),.22)),m.b.inputs['Roughness'])
    m.l(wet,m.b.inputs['Coat Weight']); m.set(Coat_Roughness=.06,Coat_IOR=1.47)
    m.bump(m.math('ADD',m.math('MULTIPLY',n2,m.math('SUBTRACT',1.,m.math('MULTIPLY',b,.8))),m.math('MULTIPLY',st,.35)),.35,.0002); return m.m
if COLD: M['oil']=oil_mat(); M['cold']=cold_mat()
if COL_:
    H0=G.HS-G.ZB; LS=G.ZB; NB=36; NP=sum(G.SEGN)-NB; REST=G.rest_coords(); _st=np.cumsum(G.SEGN)      # slug top sits below the die face
def make_billet():
    n=NB+NP; v=np.zeros((n*SEG,3)); f=[(i*SEG+k,i*SEG+(k+1)%SEG,(i+1)*SEG+(k+1)%SEG,(i+1)*SEG+k) for i in range(n-1) for k in range(SEG)]
    me=bpy.data.meshes.new('billet'); me.from_pydata(v.tolist(),[],f)
    for a,t in(('rest','FLOAT_VECTOR'),('temp','FLOAT'),('brk','FLOAT'),('burn','FLOAT'),('wet','FLOAT')): me.attributes.new(a,t,'POINT')
    R,Z=REST; me.attributes['rest'].data.foreach_set('vector',np.stack([np.outer(R,CT),np.outer(R,ST),np.repeat(Z[:,None],SEG,1)],-1).ravel())
    o=add('BILLET',me,M['cold'] if COLD else billet_mat(),smooth=0); me.shade_smooth(); return o
def set_billet(o,face,Thot,Tsh,chill=0.,crown=0.,front=-1.,shank=0.):
    if COL_:
        R,Z=G.outline(face); q=G.state(face); co=np.stack([R[:,None]*CT,R[:,None]*ST,np.repeat(Z[:,None],SEG,1)],-1); me=o.data; me.vertices.foreach_set('co',co.ravel()); i=np.arange(len(R)); u=min(1,max(0,(G.HS-q['w'])/(G.HS-G.WEB)))
        sq=0 if q['rf'] is None else min(1,(q['rf']-G.RB)/(G.RF-G.RB)); b=np.where(i<_st[0],.55,np.where(i<_st[1],np.where(Z>-.0002,.75*sq,.75*min(1,u*4)*(shank if shank else 1)),np.where(i<_st[2],.55 if u==0 else .35+.6*sq,1.05 if u>0 else .5)))
        me.attributes['burn'].data.foreach_set('value',np.repeat(b[:,None],SEG,1).ravel().astype('f')); run=min(1,max(0,(H0-front)/.02)); me.attributes['wet'].data.foreach_set('value',((co[...,2]-front-(.001+.003*run)*RUNS)/.0015).ravel().astype('f')); me.update(); return
    r,z=outline(face); w=min(1,max(0,(H0+.0 - (min(H0,face+CAV)))/(H0-GAP-CAV)))
    r=r*1.0; wob=1+.035*math.sin(pi*w)*WOB            # slight natural eccentricity mid-stroke, vanishes when die-filled
    R=np.r_[shr,r]; Z=np.r_[shz,z]; Wm=np.ones((NB+NP,SEG)); Wm[NB:]=wob
    co=np.stack([R[:,None]*CT*Wm,R[:,None]*ST*Wm,np.repeat(Z[:,None],SEG,1)],-1); me=o.data; me.vertices.foreach_set('co',co.ravel())
    x=np.clip((Z+.046)/.042,0,1); x=x*x*(3-2*x); T=Tsh+(Thot-Tsh)*x
    T-=chill*np.exp(-np.abs(Z)/.0025)*1.0            # die-chilled underside
    T-=crown*np.clip((Z-.002)/.012,0,1)*np.clip(1.15-R/RH,0,1); T=np.repeat(T[:,None],SEG,1)+14*WOB; me.attributes['temp'].data.foreach_set('value',T.ravel().astype('f'))
    me.attributes['brk'].data.foreach_set('value',np.repeat(np.where(Z>0,w,0)[:,None],SEG,1).ravel().astype('f'))
    if COLD:   # burnish: surface growth + die contact; sheared end is bright from the start; oil runs down as a ragged front
        cut=.62*np.clip((REST[1]-H0+.0012)/.0008,0,1)*(REST[0]<R0-.0006); b=np.where(Z>0,np.clip((R/R0-1)/.55,0,1)*.9+.25*w,shank); b=np.maximum(b,np.maximum(cut,np.where(REST[1]>.6*H0,w*.95,0)))
        me.attributes['burn'].data.foreach_set('value',np.repeat(b[:,None],SEG,1).ravel().astype('f'))
        run=min(1,max(0,(H0-front)/.05)); zz=co[...,2]-front-(.003+.0065*run)*RUNS; me.attributes['wet'].data.foreach_set('value',(zz/.0022).ravel().astype('f'))
    me.update()

# ---------------------------------------------------------------- scale / sparks : ballistic with drag + bounce, drawn as tapered streaks
class Sparks:
    def __init__(s,bursts,T0=1500):
        s.p=[]
        for f0,n,v,zz in bursts:
            for _ in range(n):
                a=rng.uniform(0,2*pi); sp=v*rng.lognormal(0,.5); up=rng.uniform(-.05,.75); sz=rng.lognormal(math.log(.00024),.45)
                s.p.append((f0+rng.uniform(0,2.5),Vector((RH*.8*math.cos(a),RH*.8*math.sin(a),DZ+zz)),Vector((sp*math.cos(a),sp*math.sin(a),sp*up+.1)),sz,rng.uniform(.25,.95),rng.uniform(1300,1650)))
        s.me=bpy.data.meshes.new('sparks'); m=N('Spark'); at=m.n('Attribute',attribute_name='temp').outputs['Fac']; m.l(glow(m,at),m.b.inputs['Emission Color'])
        m.l(m.math('MULTIPLY',m.math('POWER',m.math('DIVIDE',at,1400),10),16),m.b.inputs['Emission Strength']); m.set(Base_Color=(.03,.03,.03,1)); s.o=add('SPARKS',s.me,m.m,smooth=0)
    def path(s,p,v,t,slow):
        p=p.copy(); v=v.copy(); dt=.004; g=Vector((0,0,-9.8)); k=0
        while k*dt<t:
            v+=(g-v*3.2)*dt; p+=v*dt; k+=1
            rr=math.hypot(p.x,p.y); fl=DZ if rr<.073 else (.937 if rr<.119 else (.912 if rr<.175 else .83))
            if p.z<fl+.0006 and v.z<0: p.z=fl+.0006; v.z*=-.35; v.x*=.6; v.y*=.6
        return p,v
    def frame(s,f,slow):
        V=[];F=[];T=[]
        for f0,p,v,sz,life,T0 in s.p:
            t=(f-f0)/24*slow
            if t<0 or t>life+.3: continue
            q,vv=s.path(p,v,t,slow); 
            if (q-cam.location).length<.24: continue
            d=vv.normalized() if vv.length>1e-3 else Vector((1,0,0)); L=max(sz*1.3,vv.length*slow/24*.45)
            x=d.orthogonal().normalized(); y=d.cross(x); b=len(V)
            V+=[q+d*sz]+[q+(x*math.cos(a)+y*math.sin(a))*sz for a in(0,pi/2,pi,3*pi/2)]+[q-d*L]
            F+=[(b,b+1+k,b+1+(k+1)%4) for k in range(4)]+[(b+5,b+1+(k+1)%4,b+1+k) for k in range(4)]; tt=T0-(T0-650)*min(1,t/life)**.8; T+=[tt]*5+[tt-120]
        s.me.clear_geometry(); s.me.from_pydata([tuple(q) for q in V],[],F); a=s.me.attributes.get('temp') or s.me.attributes.new('temp','FLOAT','POINT')
        if T: a.data.foreach_set('value',np.array(T,'f'))
        s.me.update()

class Drops:
    """forming oil squeezed out of the die gap: ballistic, sticks where it lands"""
    def __init__(s,bursts):
        s.p=[]
        for f0,n,v,zz in bursts:
            for _ in range(n):
                a=rng.uniform(0,2*pi); sp=v*rng.lognormal(0,.45); s.p.append((f0+rng.uniform(0,3),Vector((RH*.75*math.cos(a),RH*.75*math.sin(a),DZ+zz)),Vector((sp*math.cos(a),sp*math.sin(a),sp*rng.uniform(.0,.7)+.05)),min(.0008,rng.lognormal(math.log(.00024),.45))))
        s.me=bpy.data.meshes.new('drops'); s.o=add('DROPS',s.me,'oil',smooth=0)
        s.st=[(rng.uniform(.025,.071),rng.uniform(0,2*pi),min(.0016,rng.lognormal(math.log(.0006),.5))) for _ in range(60)]
    def blob(s,V,F,q,d,a,b):   # ellipsoid: half-length a along d, radius b
        x=d.orthogonal().normalized(); y=d.cross(x); o=len(V); V.append(q+d*a)
        for i in range(1,6):
            t=pi*i/6; V+=[q+d*a*math.cos(t)+(x*math.cos(k*pi/6)+y*math.sin(k*pi/6))*b*math.sin(t) for k in range(12)]
        V.append(q-d*a); F+=[(o,o+1+k,o+1+(k+1)%12) for k in range(12)]+[(o+1+12*i+k,o+13+12*i+k,o+13+12*i+(k+1)%12,o+1+12*i+(k+1)%12) for i in range(4) for k in range(12)]+[(o+61,o+49+(k+1)%12,o+49+k) for k in range(12)]
    def frame(s,f,slow):
        V=[];F=[];up=Vector((0,0,1))
        for r,a,b in s.st: s.blob(V,F,Vector((r*math.cos(a),r*math.sin(a),DZ)),up,b*.42,b)
        for f0,p,v,b in s.p:
            t=(f-f0)/24*slow
            if t<0: continue
            q,vv=p.copy(),v.copy(); land=False; k=0
            while k*.003<t:
                vv+=(Vector((0,0,-9.8))-vv*2.5)*.003; q+=vv*.003; k+=1; rr=math.hypot(q.x,q.y); fl=DZ if rr<.073 else (.937 if rr<.119 else (.912 if rr<.175 else .83))
                if q.z<fl: q.z=fl; land=True; break
            if (q-cam.location).length<.20: continue
            if land: s.blob(V,F,q,up,b*.7,b*1.35)
            else: s.blob(V,F,q,vv.normalized(),b+vv.length*slow/24*.12,b)
        s.me.clear_geometry(); s.me.from_pydata([tuple(q) for q in V],[],F); s.me.shade_smooth(); s.me.update()

# ---------------------------------------------------------------- smoke cards (animated noise, camera facing)
class Smoke:
    def __init__(s,cam,center,size,n,spread,dens):
        s.cards=[]; m=N('Smoke'); t=m.t; tc=m.n('TexCoord'); oi=m.n('ObjectInfo'); s.v=m.n('Value'); s.amt=m.n('Value'); s.amt.outputs[0].default_value=dens
        mp=m.n('Mapping'); cb=m.n('CombineXYZ'); m.l(m.math('MULTIPLY',s.v.outputs[0],-1.),cb.inputs[1]); m.l(m.math('MULTIPLY',oi.outputs['Random'],37.),cb.inputs[2]); m.l(m.math('MULTIPLY',oi.outputs['Random'],11.),cb.inputs[0])
        m.l(tc.outputs['UV'],mp.inputs[0]); m.l(cb.outputs[0],mp.inputs['Location']); mp.inputs['Scale'].default_value=(1.6,.9,1)
        nz=m.n('TexNoise'); nz.inputs['Scale'].default_value=2.2; nz.inputs['Detail'].default_value=7; nz.inputs['Distortion'].default_value=.9; nz.inputs['Roughness'].default_value=.55; m.l(mp.outputs[0],nz.inputs['Vector'])
        a=m.ramp(nz.outputs[0],[(.40,0.),(.72,1.)]); sp=m.n('SeparateXYZ'); m.l(tc.outputs['UV'],sp.inputs[0]); X=m.math('ABSOLUTE',m.math('SUBTRACT',sp.outputs[0],.5))
        fx=m.ramp(X,[(.08,1.),(.46,0.)]); fy=m.ramp(sp.outputs[1],[(.0,0.),(.18,1.),(.45,.6),(.98,0.)])
        al=m.math('MULTIPLY',m.math('MULTIPLY',a,m.math('MULTIPLY',fx,fy)),s.amt.outputs[0])
        em=m.n('Emission'); tr=m.n('BsdfTransparent'); mx=m.n('MixShader'); m.l(al,mx.inputs[0]); m.l(tr.outputs[0],mx.inputs[1]); m.l(em.outputs[0],mx.inputs[2]); m.l(mx.outputs[0],m.o.inputs[0])
        m.l(m.ramp(sp.outputs[1],[(.0,(.34,.34,.34) if COLD else (.62,.33,.17)),(.35,(.36,.34,.33)),(1.,(.30,.32,.34))]),em.inputs[0]); em.inputs[1].default_value=1.
        for i in range(n):
            me=bpy.data.meshes.new('card'); w,h=size; me.from_pydata([(-w/2,0,0),(w/2,0,0),(w/2,h,0),(-w/2,h,0)],[],[(0,1,2,3)]); uv=me.uv_layers.new(); uv.data.foreach_set('uv',[0,0,1,0,1,1,0,1])
            o=add('smoke%d'%i,me,m.m,smooth=0); o.visible_shadow=o.visible_diffuse=o.visible_glossy=False
            o.location=Vector(center)+Vector((rng.uniform(-1,1)*spread,(i/(max(1,n-1))-.5)*2*spread,0)); s.cards.append(o)
        s.cam=cam
    def frame(s,t,amt):
        s.v.outputs[0].default_value=t; s.amt.outputs[0].default_value=amt
        d=s.cam.matrix_world.translation
        for o in s.cards: v=d-o.location; o.rotation_euler=(pi/2,0,math.atan2(v.x,-v.y))

# ---------------------------------------------------------------- INDUCTION STATION / FINISHED PARTS
CO=Vector((-.72,-1.02,1.02))      # coil station: billet origin
def coil():
    box('icab',(.46,.46,.86),(CO.x,CO.y,.43),'grey',.012); box('ictop',(.40,.40,.02),(CO.x,CO.y,.87),'ceramic',.004)
    box('icdoor',(.36,.008,.6),(CO.x,CO.y-.233,.42),'dark',.004); text('INDUCTION  25 kW',.026,(CO.x,CO.y-.2385,.62),(pi/2,0,0),'white')
    cyl('stand',.03,.05,(CO.x,CO.y,.905),'ceramic',.004); cyl('stand2',.016,.03,(CO.x,CO.y,CO.z-LS-.015),'ceramic',.002)
    n=5; pts=[]; rr=.0225; z0=CO.z-.036; pit=.0115
    for k in range(n*24+1): a=2*pi*k/24; pts.append((CO.x+rr*math.cos(a),CO.y+rr*math.sin(a),z0+pit*k/24))
    lead=lambda z,x0:[(CO.x+.12,CO.y+x0*1.5,z),(CO.x+.075,CO.y+x0,z),(CO.x+.045,CO.y+x0*.5,z)]
    pts=[(CO.x+.20,CO.y-.02,z0),(CO.x+.14,CO.y-.02,z0),(CO.x+.06,CO.y-.018,z0),(CO.x+.03,CO.y-.012,z0)]+pts+[(CO.x+.03,CO.y+.012,z0+n*pit),(CO.x+.06,CO.y+.018,z0+n*pit),(CO.x+.14,CO.y+.02,z0+n*pit),(CO.x+.20,CO.y+.02,z0+n*pit)]
    tube('coil',pts,.0042,'copper',res=4)
    box('cterm',(.08,.12,.14),(CO.x+.215,CO.y,CO.z-.01),'dark',.006); box('ctb',(.02,.05,.03),(CO.x+.168,CO.y,CO.z+.02),'copper',.002)
    box('ctleg',(.04,.08,.16),(CO.x+.215,CO.y,.95),'mach',.003)
    for q in(-.045,.045):
        for z in(-.06,.04): cap_screw((CO.x+.175,CO.y+q,CO.z+z),.005,rot=(0,-pi/2,0))
def oiler():
    """rack of phosphated blanks; the front one is flooded with forming oil"""
    box('icab',(.46,.46,.86),(CO.x,CO.y,.43),'grey',.012); box('ictop',(.44,.44,.02),(CO.x,CO.y,.87),'mach',.004)
    box('icdoor',(.36,.008,.6),(CO.x,CO.y-.233,.42),'dark',.004); text('BLANK FEED  ·  OIL',.026,(CO.x,CO.y-.2385,.62),(pi/2,0,0),'white')
    zp=CO.z-(LS-.003 if COL_ else .040); nr_=.0048 if COL_ else 0; box('rack',(.40,.26,.014),(CO.x,CO.y+.075,zp-.007),'mach',.002)
    for sx in(-1,1):
        for sy in(-.03,.18): cyl('rleg',.012,zp-.014-.88,(CO.x+sx*.18,CO.y+sy,(zp-.014+.88)/2),'chrome',.001,24)
    var={}
    for w in(0,1):
        o=make_billet(); set_billet(o,1.,0,0,front=-1. if w else 1.); var[w]=o.data; o.hide_render=True; o.hide_viewport=True
    for i in range(-4,5):
        for j in range(4):
            x,y=CO.x+i*.043,CO.y+j*.052; lathe('nest',[(r_+nr_,z_) for r_,z_ in((.0113,zp),(.0145,zp),(.0145,zp+.0022),(.0139,zp+.0028),(.0118,zp+.0028),(.0113,zp+.002),(.0113,zp))],'bolt',(x,y,0),48)
            if (i,j)==(0,0): cyl('hole',.0112+nr_,.0004,(x,y,zp),'black',0,32); continue
            q=bpy.data.objects.new('blank',var[1 if (i<0 and j==0) else 0]); COL.objects.link(q); q.location=(x,y,CO.z+rng.uniform(-.0006,.0006)); q.rotation_euler=(rng.normal(0,.006),rng.normal(0,.006),rng.uniform(0,6))
    if SHOT!=1: return None
    z=CO.z+(.022 if COL_ else .052); tube('oilpipe',[(CO.x+.13,CO.y+.05,z+.07),(CO.x+.06,CO.y+.03,z+.075),(CO.x+.012,CO.y+.004,z+.066),(CO.x,CO.y,z+.045),(CO.x,CO.y,z+.012)],.0055,'copper')
    lathe('oiltip',[(.0022,z),(.0042,z),(.0062,z+.008),(.0075,z+.009),(.0075,z+.020),(.0022,z+.020)],'chrome',(CO.x,CO.y,0),32)
    h=z-CO.z-H0; e=lathe('stream',[(.0021*(1-.35*k/20)+.0022*max(0,(k-18)/2)**2,-h*k/20) for k in range(21)],'oil',(CO.x,CO.y,z+.0005),24)
    d=lathe('puddle',[(.0113+nr_,.0009),(.016+nr_,.0010),(.0205+nr_*.6,.0007),(.022+nr_*.6,0)],'oil',(CO.x,CO.y,zp+.0002),64); return e,d
def pinprof():
    """finished pin, head at the bottom (z=0 crown apex .. tail up)"""
    p=[]; a0=math.asin(RH/RS)
    for k in range(20): a=a0*k/19; p.append((RS*math.sin(a),RS-RS*math.cos(a)))
    z=CAV; p+=[(RH,z+.0012),(RH-.0004,z+.0016),(R0+.0012,z+.0016),(R0+.0004,z+.002),(R0,z+.0028)]
    z=.045; p+=[(R0,z),(R0-.0005,z+.0006)]; z+=.001
    for k in range(9):   # annular (non-helical) locking grooves
        p+=[(R0-.0013,z+.0007),(R0-.0013,z+.0013),(R0-.0003,z+.0022),(R0-.0003,z+.0026)]; z+=.003
    p+=[(R0-.0026,z+.001),(R0-.0032,z+.0022),(R0-.0032,z+.003),(R0-.0008,z+.0048)]; z+=.0055      # breakneck
    for k in range(7): p+=[(R0-.0018,z+.0008),(R0-.0018,z+.0016),(R0-.0008,z+.0024),(R0-.0008,z+.003)]; z+=.0034   # pintail pull grooves
    p+=[(R0-.0009,z+.002),(R0-.0025,z+.0036),(0,z+.0036)]; return p
TB=Vector((.55,-1.25,.86))
def parts_collar():
    """tray of semi-finished collars; in front one lying on its side and one sawn in half to show the web"""
    box('ttop',(.86,.56,.03),(TB.x,TB.y,TB.z-.015),'mach',.004)
    for x in(-.4,.4):
        for y in(-.25,.25): box('tleg',(.05,.05,.83),(TB.x+x,TB.y+y,.415),'dark',.004)
    box('nest',(.56,.36,.012),(TB.x,TB.y+.06,TB.z+.006),'dark',.003); o=make_billet(); set_billet(o,GAP,0,0,front=-1.,shank=1.); o.hide_render=True; me=o.data
    for i in range(10):
        for j in range(6): q=bpy.data.objects.new('pre',me); COL.objects.link(q); q.location=(TB.x-.2475+i*.055,TB.y-.0775+j*.055,TB.z+.012+G.ZB); q.rotation_euler=(0,0,rng.uniform(0,6))
    q=bpy.data.objects.new('lying',me); COL.objects.link(q); t=math.asin((G.RF-G.RB)/G.ZB); q.rotation_euler=(pi/2-t,0,-.42); q.location=(TB.x-.062,TB.y-.172,TB.z+G.RF)      # bore faces the camera
    R,Z=G.outline(GAP); n=len(R); sg=96; v=[(r*math.cos(pi*k/sg),r*math.sin(pi*k/sg),z) for k in range(sg+1) for r,z in zip(R,Z)]; f=[(k*n+i,k*n+i+1,(k+1)*n+i+1,(k+1)*n+i) for k in range(sg) for i in range(n-1)]
    hm=bpy.data.meshes.new('half'); hm.from_pydata(v,[],f); h=add('half',hm,'pin',(TB.x+.012,TB.y-.172,TB.z+G.ZB),(0,0,.10),smooth=40)
    from mathutils.geometry import tessellate_polygon
    P=[Vector((r,0,z)) for r,z in zip(R,Z)]; P=[p for i,p in enumerate(P) if i==0 or (p-P[i-1]).length>1e-6]; L=P+[Vector((-p.x,0,p.z)) for p in P[::-1][1:-1]]; T=tessellate_polygon([[Vector((p.x,p.z,0)) for p in L]])
    fm=bpy.data.meshes.new('cut'); fm.from_pydata([tuple(p) for p in L],[],[tuple(t_) for t_ in T]); m=steel('SawnFace',(.50,.49,.47),(.30,.40),.0,scale=30,stretch=(.05,1,1),bump=.05); add('cut',fm,m,(0,-.00005,0),parent=h,smooth=0)
def parts():
    box('ttop',(.86,.56,.03),(TB.x,TB.y,TB.z-.015),'mach',.004)
    for x in(-.4,.4):
        for y in(-.25,.25): box('tleg',(.05,.05,.83),(TB.x+x,TB.y+y,.415),'dark',.004)
    o=lathe('pin',pinprof(),'pin',seg=128,smooth=32); o.hide_render=True; me=o.data
    # nest plate the crowns sit in
    box('nest',(.56,.36,.012),(TB.x,TB.y+.06,TB.z+.006),'dark',.003)
    for i in range(10):
        for j in range(6):
            q=bpy.data.objects.new('pin',me); COL.objects.link(q); q.location=(TB.x-.2475+i*.055,TB.y-.0775+j*.055,TB.z+.012); q.rotation_euler=(rng.normal(0,.008),rng.normal(0,.008),rng.uniform(0,6))
    # front: one lying, one with its collar next to it
    q=bpy.data.objects.new('pinL',me); COL.objects.link(q)
    tilt=math.asin((RH-R0)/.075); q.rotation_euler=(0,pi/2+tilt,-.42); q.location=(TB.x-.06,TB.y-.165,TB.z+RH-.0008)
    ro,ri=.0163,.0114; cp=[(ri,.001),(ri+.001,0),(ro+.006,0),(ro+.0066,.0007),(ro+.0066,.0028),(ro+.006,.0035),(ro+.0005,.0042),(ro,.0055),(ro-.0006,.0235),(ro-.0016,.0245),(ri+.001,.0245),(ri,.0235),(ri,.001)]
    c=lathe('collar',cp,'collar',(TB.x+.075,TB.y-.205,TB.z+.0001),96); d=bpy.data.objects.new('c2',c.data); COL.objects.link(d); d.location=(TB.x+.118,TB.y-.178,TB.z+.0001)
    e=bpy.data.objects.new('c3',c.data); COL.objects.link(e); e.location=(TB.x-.115,TB.y-.215,TB.z+.0229); e.rotation_euler=(pi/2,0,.6)

# ---------------------------------------------------------------- FACTORY: HDRI hall, floor lit for real with projected photo albedo
HDR='industrial_workshop_foundry'; HROT=math.radians(10); WS={2:.45,6:.4}.get(A.shot,.22)
def world():
    w=bpy.data.worlds.new('W'); S.world=w; w.use_nodes=True; t=w.node_tree; bg=next(n for n in t.nodes if n.type=='BACKGROUND')
    img=bpy.data.images.load(f'{A.assets}/tex/{HDR}.hdr'); e=t.nodes.new('ShaderNodeTexEnvironment'); e.image=img; m=t.nodes.new('ShaderNodeMapping'); m.inputs['Rotation'].default_value=(0,0,HROT); c=t.nodes.new('ShaderNodeTexCoord')
    t.links.new(c.outputs['Generated'],m.inputs[0]); t.links.new(m.outputs[0],e.inputs[0]); t.links.new(e.outputs[0],bg.inputs[0]); bg.inputs[1].default_value=WS
    f=N('Floor'); g=f.n('NewGeometry'); s=f.n('VectorMath',operation='SUBTRACT'); s.inputs[1].default_value=(.4,-1.6,1.65); f.l(g.outputs['Position'],s.inputs[0])
    mp=f.n('Mapping'); mp.inputs['Rotation'].default_value=(0,0,HROT); f.l(s.outputs[0],mp.inputs[0]); en=f.n('TexEnvironment'); en.image=img; f.l(mp.outputs[0],en.inputs[0])
    sc=f.mix(1.,en.outputs[0],(.55,.55,.55),'MULTIPLY'); d=tex(f,'concrete_floor_worn_001','Diffuse',.5); lum=f.n('RGBToBW'); f.l(d,lum.inputs[0])
    grime=f.ramp(f.noise(1.3,9,rough=.7),[(.4,1.),(.7,.45)]); cc=f.n('CombineColor'); mm=f.math('MULTIPLY',grime,f.ramp(lum.outputs[0],[(.1,.55),(.6,1.15)]))
    for i in range(3): f.l(mm,cc.inputs[i])
    f.l(f.mix(1.,sc,cc.outputs[0],'MULTIPLY'),f.b.inputs['Base Color']); f.l(f.ramp(f.noise(2.2,9,rough=.7),[(.35,.16),(.7,.5)]),f.b.inputs['Roughness'])
    bm=bmesh.new(); bmesh.ops.create_circle(bm,cap_ends=True,radius=11,segments=96); me=bpy.data.meshes.new('floor'); bm.to_mesh(me); bm.free(); add('floor',me,f.m,smooth=0)
def light(name,loc,target,size,power,col=(1,1,1),sy=None):
    l=bpy.data.lights.new(name,'AREA'); l.energy=power; l.color=col; l.size=size
    if sy: l.shape='RECTANGLE'; l.size_y=sy
    o=bpy.data.objects.new(name,l); COL.objects.link(o); o.location=loc; o.rotation_euler=(Vector(target)-Vector(loc)).to_track_quat('-Z','Y').to_euler(); return o
def prop(n,loc,rz=0,scale=1):
    before=set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath=f'{A.assets}/mdl/{n}/{n}.gltf'); new=[o for o in bpy.data.objects if o not in before]
    e=empty(n); 
    for o in new:
        if o.parent is None: o.parent=e
    e.location=loc; e.rotation_euler=(0,0,rz); e.scale=(scale,)*3; return e
def factory():
    prop('metal_tool_chest',(1.9,-.55,0),-1.2); prop('barrel_03',(-2.2,1.5,0),.4); prop('barrel_03',(-1.55,1.75,0),2.1)
    prop('old_drill_press',(2.6,1.9,0),-.5); prop('utility_box_01',(-.75,1.9,.9),0)
    # guard fence behind the robot
    for i in range(5):
        x=-2.6+i*.8; box('post',(.05,.05,1.9),(x,1.15,.95),'yellow',.004)
        if i<4:
            for z in(.15,1.85): box('rail',(.75,.025,.025),(x+.4,1.15,z),'yellow',.002)
            for k in range(14): cyl('wire',.0022,1.7,(x+.06+k*.052,1.15,1.0),'black',0,6)
            for k in range(17): cyl('wire',.0022,.75,(x+.4,1.15,.2+k*.1),'black',0,6,rot=(0,pi/2,0))
SL=press(); BI=make_billet(); world()
RO=robot() if SHOT in(2,3,5) else None
OIL=None
if SHOT in(1,2):
    if COLD: OIL=oiler()
    else: coil()
if SHOT==6: parts_collar() if COL_ else parts()
if COL_ and SHOT in(4,5): cyl('kopin',.0157,.09,(0,0,-LS-.045),'chrome',.0006,64,BI)
if SHOT in(1,2,6): factory()
# lights: overhead softboxes like high-bay LED strips, cool rim, warm practical
light('key',(-1.4,-2.2,3.3),(0,0,1.),1.4,95,(1,.95,.88),.5); light('rimL',(-1.9,1.6,2.4),(0,0,1.05),.5,70,(.62,.78,1),1.4); light('rimR',(1.9,1.3,2.6),(0,0,1.05),.4,60,(.75,.87,1),1.6)
if SHOT in(3,4,5): light('macro',(.34,-.52,1.42),(0,0,.98),.22,3.2 if SHOT!=5 else 1.8,(.9,.95,1),.5); light('macro2',(-.6,-.35,1.25),(0,0,.98),.08,1.6,(.75,.86,1),.6)
if SHOT==1: light('m1',(CO.x-.45,CO.y-.35,1.4),CO,.3,3.,(.8,.9,1),.6); light('m2',(CO.x+.5,CO.y+.4,1.35),CO,.2,4,(.7,.82,1),.6)
if SHOT==6: light('t1',(TB.x-.7,TB.y+.55,1.55),TB,.25,12,(.8,.9,1),1.1); light('t2',(TB.x+.7,TB.y-.2,1.6),TB,.5,8,(1,.88,.72),.8)

if COLD:   # no incandescence to light the scene: add a low raking strip and a soft top fill
    if SHOT in(3,4,5): light('strip',(-.30,-.30,DZ+.10),(0,0,DZ+.012),.03,1.1,(1,.96,.9),.30); light('front',(.16,-.55,DZ+.16),(0,0,DZ+.01),.22,1.6,(1,.97,.93),.10)
    if SHOT==4: light('gap',(-.16,-.60,DZ+.05),(0,0,DZ+.004),.50,9.,(1,.97,.93),.09); light('gapR',(.42,-.16,DZ+.03),(0,0,DZ+.006),.05,2.2,(.82,.9,1),.03)
    if SHOT==1: light('m3',(CO.x-.1,CO.y-.5,1.25),CO,.35,2.2,(1,.96,.9),.12)

# ---------------------------------------------------------------- camera + choreography
cd=bpy.data.cameras.new('cam'); cam=bpy.data.objects.new('cam',cd); COL.objects.link(cam); S.camera=cam; cd.clip_start=.01; cd.clip_end=100; cd.dof.use_dof=True; cd.dof.aperture_blades=7
tgt=empty('focus'); cd.dof.focus_object=tgt
def look(p,t,lens,fst,f,shake=1.,focus=None,roll=0):
    p,t=Vector(p),Vector(t); k=shake*(p-t).length*.0016; q=f*.045
    j=Vector((mnoise.noise((q,1,0)),mnoise.noise((q,5,0)),mnoise.noise((q,9,0))))*k; j2=Vector((mnoise.noise((q*4,2,0)),0,mnoise.noise((q*4,7,0))))*k*.25
    cam.location=p+j; cam.rotation_euler=(t+j*.4+j2-cam.location).to_track_quat('-Z','Y').to_euler(); cd.lens=lens; cd.dof.aperture_fstop=fst; tgt.location=Vector(focus) if focus else t
DIE=Vector((0,0,DZ)); JAW=-.0075 if COL_ else .013; FT=G.SCON if COL_ else H0-CAV+.0029; GR=.0048 if COL_ else 0      # slide height at first touch, extra jaw opening
def face_press(f):        # shot 4 punch-face height above die
    f0=30.; 
    if f<f0: return lerp(.115,FT,(max(0,f)/f0)**1.15)       # fast approach -> touch
    u=ss(0,1,(f-f0)/62)*.55+min(1,(f-f0)/62)*.45; return lerp(FT,GAP,min(1,u))
sp=sm=None
if COLD and SHOT in(3,4,5): sp=Drops({3:[],4:[(30,34,.40,.022)]+[(36+i*4,5,.30,.010*(1-i/16)) for i in range(13)]+[(86,34,.55,.0015)],5:[(-40,60,.45,.004),(3,8,.2,.006)]}[SHOT])
elif SHOT==4: sp=Sparks([(30,90,1.0,.022),(33,40,.8,.018)]+[(38+i*3,16,.75,.012*(1-i/20)) for i in range(17)]+[(86,60,1.1,.003)])
if SHOT==5 and not COLD: sp=Sparks([(4,26,.45,.006),(12,10,.3,.006)])
def rig(f):
    """rigid motion (keyframed for motion blur)"""
    if SHOT==1:
        SL.location.z=DZ+.3; BI.location=CO; u=ss(-20,LEN+10,f)
        if COL_: look((CO.x-.115+.08*u,CO.y-.215+.02*u,CO.z+.050-.015*u),(CO.x+.004,CO.y,CO.z-.010),50,3.6,f,1,(CO.x,CO.y-.015,CO.z-.010)); return
        if COLD: look((CO.x-.13+.09*u,CO.y-.27+.02*u,CO.z+.075-.02*u),(CO.x+.004,CO.y,CO.z+.004),50,3.6,f,1,(CO.x,CO.y-.010,CO.z)); return
        look((CO.x-.10+.09*u,CO.y-.235+.02*u,CO.z+.085-.02*u),(CO.x+.012,CO.y,CO.z-.006),58,3.2,f,1,(CO.x,CO.y-.009,CO.z-.0))
    elif SHOT==2:
        # slide returns up from the previous stroke while robot swings a glowing blank in
        SL.location.z=DZ+lerp(.06,.30,ss(0,46,f)); u=ss(6,82,f)
        a=CO+Vector((0,0,.11)); b=DIE+Vector((0,0,.085)); ang0=math.atan2(a.y-RB.y,a.x-RB.x); ang1=math.atan2(b.y-RB.y,b.x-RB.x); r0_=(a-RB).xy.length; r1_=(b-RB).xy.length
        an=lerp(ang0,ang1,ss(0,.62,u)); rr=lerp(r0_-.38*math.sin(pi*min(1,u*1.2)),r1_,ss(.45,1,u)) ; P=Vector((RB.x+rr*math.cos(an),RB.y+rr*math.sin(an),lerp(a.z,b.z,u)+.05*math.sin(pi*u))); BI.location=P
        pose(RO,P+Vector((0,0,JAW)),GR); v=ss(-10,LEN+30,f); look((1.55-.5*v,-3.15+.55*v,1.42),(-.12+.08*v,-.1,1.31),29,2.8,f,1.2,(0,0,1.1) if f>60 else tuple(Vector((P.x,P.y,P.z)).lerp(Vector((0,0,1.1)),ss(30,60,f))))
    elif SHOT==3:
        SL.location.z=DZ+.30; dz=lerp(.062,.0178,ss(2,34,f)) if COL_ else lerp(.082,0,ss(2,34,f)); BI.location=DIE+Vector((0,0,dz*(1-ss(50,66,f)) if COL_ else dz)); out=ss(46,72,f); op=.011*ss(38,45,f)+GR
        pose(RO,DIE+Vector((-.42*out,0,dz+JAW+.05*ss(56,74,f))),op); u=ss(-15,LEN+10,f)
        look((.20-.05*u,-.40+.05*u,DZ+.135-.03*u),(-.012,0,DZ+.027-.008*u),62,4.0,f,1,(0,-.008,DZ+.012+dz*.4))
    elif SHOT==4:
        SL.location.z=DZ+face_press(f); BI.location=DIE; u=f/LEN; cz=.026 if COLD else .052; k=.0011*math.exp(-max(0,f-31)/5)*math.sin((f-31)*2.4)*(f>31)
        look((-.115+.05*u,-.315+.035*u,DZ+cz-.006*u),(0,0,DZ+.0145-.003*u+k),75,4.5,f,.8,(0,-.013,DZ+.008))
    elif SHOT==5:
        SL.location.z=DZ+GAP+.27*ss(2,52,f); BI.location=DIE+Vector((0,0,(.0262 if COL_ else .046)*ss(34,58,f))); pose(RO,DIE+Vector((-.42*(1-ss(50,80,f)),0,.0135 if COL_ else .046-.010+.012)),.013)
        for n,s_ in(('f1',1),('f2',-1)): RO[n].location.y=s_*(.013+GR)
        if COL_: SLV.location.z=-min(.27*ss(2,52,f),.0265)
        u=ss(0,LEN,f); look((.17-.10*u,-.30-.02*u,DZ+.10+.02*u),(0,0,DZ+.012+.022*u),66,4.0,f,1,(0,-.014,DZ+.012+.034*u))
    else:
        c=f/LEN; SL.location.z=DZ+lerp(.02,.29,ss(20,80,f)); BI.location=DIE; u=ss(-12,LEN+12,f)
        if COL_: look((TB.x-.105+.085*u,TB.y-.425+.02*u,TB.z+.105-.02*u),(TB.x-.020+.004*u,TB.y-.135,TB.z+.021),46,5.0,f,.8,(TB.x-.01,TB.y-.178,TB.z+.02)); return
        look((TB.x-.20+.23*u,TB.y-.50+.035*u,TB.z+.175-.045*u),(TB.x-.02+.015*u,TB.y-.10,TB.z+.050),40,3.6,f,.8,(TB.x-.03,TB.y-.17,TB.z+.025))
MOV=[cam,tgt,SL,BI]+([SLV] if COL_ else [])+([RO[k] for k in('yaw','a','b','w','f1','f2')] if RO else [])
for f in range(-1,LEN+2):
    rig(f)
    for o in MOV: o.keyframe_insert('location',frame=f); o.keyframe_insert('rotation_euler',frame=f)
    cd.keyframe_insert('lens',frame=f)
if SHOT in(3,4,5): sm=Smoke(cam,(0,.02,DZ-.004),(.30,.36) if SHOT!=5 else (.26,.36),4,.03,.3)
if SHOT==1 and not COLD: sm=Smoke(cam,(CO.x,CO.y+.01,CO.z+.01),(.09,.22),3,.008,.2)
def state(f):
    if COLD:
        face,front,sh={4:face_press(f),5:GAP,6:GAP}.get(SHOT,1.),-1.,.0
        if SHOT==1:
            front=lerp(H0+(.004 if COL_ else .012),-LS-.007 if COL_ else -.075,min(1,max(0,(f-12)/50))**.8); e,d=OIL; k=min(1,max(0,(f-7)/5)); e.hide_render=f<7 or f>64; e.scale=(1,1,max(.01,k)); u=ss(38,72,f); d.hide_render=f<38; d.scale=(1+.35*(u-1)*.5,)*2+(1,)
        if SHOT==5: sh=.38
        if SHOT==6: sh=.38
        if sp: sp.frame(f,.42)
        if sm: sm.frame(f*.014,{4:.03+.13*ss(30,60,f),5:.14*(1-ss(20,84,f))}.get(SHOT,.0))
        set_billet(BI,face,0,0,front=front,shank=sh); return
    face=1.; Th=1480; Ts=620; ch=0; br=0
    if SHOT==1:
        u=ss(-14,74,f); Th=lerp(800,1490,u); Ts=lerp(320,640,u)
        sm.frame(f*.012,.35*u)
    elif SHOT==2: Th=1490
    elif SHOT==3: Th=1475-f*.35; sm.frame(f*.014,.28*ss(20,45,f))
    elif SHOT==4:
        face=face_press(f); Th=1450-22*ss(30,95,f)+12*math.sin(pi*ss(30,92,f)); ch=170*ss(30,95,f); sp.frame(f,.42); sm.frame(f*.016,.2+.65*ss(29,44,f)*(1-.3*ss(90,120,f)))
    elif SHOT==5: face=GAP; Th=1425-f*.7; Ts=700; ch=150-40*ss(0,84,f); br=150-60*ss(0,84,f); sp.frame(f+3,.6); sm.frame(f*.02,.75*(1-.65*ss(20,84,f)))
    else: face=GAP; Th=1420
    set_billet(BI,face,Th,Ts,ch,br)

# ---------------------------------------------------------------- render
S.render.engine='CYCLES'; c=S.cycles; c.device='CPU'; c.samples=A.spp; c.adaptive_threshold=.05; c.use_adaptive_sampling=True; c.adaptive_min_samples=6; c.use_denoising=True; c.denoiser='OPENIMAGEDENOISE'; c.denoising_input_passes='RGB_ALBEDO_NORMAL'
try: c.denoising_quality='HIGH' ; c.denoising_prefilter='FAST'
except Exception as e: print(e)
c.max_bounces=4; c.diffuse_bounces=2; c.glossy_bounces=3; c.transparent_max_bounces=6; c.sample_clamp_indirect=4; c.sample_clamp_direct=0; c.blur_glossy=.6; c.caustics_reflective=c.caustics_refractive=False; c.use_light_tree=True
R=S.render; R.resolution_x=A.res; R.resolution_y=A.res*9//16; R.fps=24; R.use_persistent_data=True; R.use_motion_blur=True; R.motion_blur_shutter=.5
if A.threads: R.threads_mode='FIXED'; R.threads=A.threads
R.image_settings.file_format='PNG'; R.image_settings.color_depth='8'
S.view_settings.view_transform='AgX'; S.view_settings.look='AgX - Punchy'; S.view_settings.exposure={1:.35,2:.55,3:.25,4:.25,5:.25,6:.35}[SHOT]+(.25 if COLD and SHOT in(1,3,4,5) else 0)
S.frame_start=0; S.frame_end=LEN-1
R.resolution_percentage=100
fr=[int(x) for x in A.stills.split(',')] if A.stills else range(*( [0,LEN,A.step] if not A.frames else [int(A.frames.split('-')[0]),int(A.frames.split('-')[1])+1,A.step]))
os.makedirs(f'{A.out}/s{SHOT}',exist_ok=True)
if COL_ and SHOT==6:      # screen positions for the closing labels
    import json; from bpy_extras.object_utils import world_to_camera_view as wcv
    h=bpy.data.objects['half']; l_=bpy.data.objects['lying']; o=[]
    for f in range(LEN):
        S.frame_set(f); P=dict(web=h.matrix_world@Vector((.003,0,-G.ZB+.0028)),flange=h.matrix_world@Vector((G.RF-.002,0,G.TF*.5)),bore=l_.matrix_world@Vector((0,-.006,G.TF-.002))); o.append({k:[round(q,2) for q in(lambda c:(c.x*1920,(1-c.y)*1080))(wcv(S,cam,v))] for k,v in P.items()})
    json.dump(o,open(f'{A.out}/s6.json','w'))
for f in fr:
    p=f'{A.out}/s{SHOT}/{f:04d}.png'
    if os.path.exists(p) and not A.stills: continue
    t=time.time(); S.frame_set(f); state(f); R.filepath=p; bpy.ops.render.render(write_still=True); print(f'@@ shot {SHOT} frame {f} {time.time()-t:.1f}s',flush=True)
