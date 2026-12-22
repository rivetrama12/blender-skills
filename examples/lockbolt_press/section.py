"""Cutaway (sectional view) of the heading die + holding die for the cold-forging film: shot 7, 648 frames.
usage: python section.py --out DIR [--frames a-b] [--stills 1,2] [--res W] [--spp N] [--threads N]     renders DIR/s7/%04d.png
       python section.py --out DIR --meta                                                             writes DIR/s7.json for labels.py
Metal flow is a kinematic, exactly volume-preserving map (not FEM). Units: metres, die face at z=0. Needs bpy==5.3.1, numpy."""
import bpy, math, os, sys, json, argparse, shutil, time
import numpy as np
from mathutils import Vector
from mathutils.geometry import tessellate_polygon
from bpy_extras.object_utils import world_to_camera_view
ap=argparse.ArgumentParser(); ap.add_argument('--out',default='out'); ap.add_argument('--frames',default=''); ap.add_argument('--stills',default='')
ap.add_argument('--res',type=int,default=1280); ap.add_argument('--spp',type=int,default=16); ap.add_argument('--threads',type=int,default=0); ap.add_argument('--meta',action='store_true'); ap.add_argument('--collar',action='store_true',help='7/8 in collar preform instead of the pin head'); A=ap.parse_args()
A.out=os.path.abspath(A.out); LEN=696 if A.collar else 648; pi=math.pi
def ss(a,b,x): t=min(1,max(0,(x-a)/(b-a))); return t*t*t*(t*(6*t-15)+10)
def lerp(a,b,t): return a+(b-a)*t
bpy.ops.wm.read_factory_settings(use_empty=True); S=bpy.context.scene

# ------------------------------------------------ part geometry: same numbers as forge.py
R0=.011; RH=.020; GAP=.0015; CAV=.0125; RS=(RH**2+CAV**2)/(2*CAV); LS=.074
def cavr(z,face):
    h=np.asarray(z-face); out=np.full(h.shape,RH); q=h+RS-CAV; m=h>0; out[m]=np.sqrt(np.clip(RS**2-q[m]**2,0,None)); return np.minimum(out,RH)
_z=np.linspace(0,GAP+CAV,4000); VH=np.trapezoid(pi*cavr(_z,GAP)**2,_z); H0=VH/(pi*R0**2)
def side(face):
    """outer radius r(z) of the steel above the die for one heading-die position"""
    H=min(H0,face+CAV); z=np.linspace(0,H,1500); t=z/H; w=min(1,max(0,(H0-H)/(H0-GAP-CAV))); base=R0*(1+.42*w**.8*(4*t*(1-t))**.8); lim=cavr(z,face)
    if face+CAV>=H0 and face>H0: return z,base,H,w
    lo,hi=.6,4.
    for _ in range(40):
        k=(lo+hi)/2; r=np.minimum(base*k,lim)
        if np.trapezoid(pi*r*r,z)<VH: lo=k
        else: hi=k
    return z,r,H,w
NR=30; NL=70; NSH=40
def flow(face):
    """map (rho,s) of the straight blank -> (r,z) in the deformed head. Layers s=const start as flat discs and end as nested domes;
    inside each layer rho is placed by volume fraction, so every element keeps its volume."""
    z,ro,H,w=side(face); rc=lerp(R0,.72*RH,w); g=np.linspace(0,RH*1.02,900); beta=2.4*w
    rr=np.minimum(g,rc); dome=face+np.sqrt(RS**2-rr**2)-(RS-CAV); sl=rc/math.sqrt(RS**2-rc**2); ell=.006      # past the contact radius the layer leaves the dome smoothly
    dome=dome-sl*ell*(1-np.exp(-np.maximum(0,g-rc)/ell)); top=np.minimum(H,dome) if face<H0 else np.full_like(g,H)
    q=np.maximum(0,g-R0); B=beta*q*q/(q+.0025); J=top+B; I=np.r_[0,np.cumsum((J[1:]*g[1:]+J[:-1]*g[:-1])/2*np.diff(g))]
    lam=np.linspace(0,1,241); edge=np.zeros_like(lam)
    for i,l in enumerate(lam):
        zz=l*top-(1-l)*B; ok=(zz>=-1e-7)&(g<=np.interp(zz,z,ro)+4e-5); edge[i]=g[np.nonzero(ok)[0].max()] if ok.any() else R0
    edge[0]=R0; edge=np.convolve(np.pad(edge,3,'edge'),np.ones(7)/7,'valid'); Ie=np.interp(edge,g,I)
    V=np.r_[0,np.cumsum((Ie[1:]+Ie[:-1])/2*np.diff(lam))]; V/=V[-1]; L=np.interp(np.linspace(0,1,NL),V,lam)
    rho=np.linspace(0,1,NR); out=np.zeros((NL,NR,2))
    for i,l in enumerate(L):
        r=np.interp(rho**2*np.interp(l,lam,Ie),I,g); out[i,:,0]=r; out[i,:,1]=l*np.interp(r,g,top)-(1-l)*np.interp(r,g,B)
    b=np.linspace(1,0,8)[:,None]; out[:8,:,0]=lerp(out[:8,:,0],rho*R0*np.maximum(1,out[:8,-1:,0]/R0),b)      # match the undeformed shank at the die mouth
    return out,(z,ro,H,w)

# ------------------------------------------------ choreography
FC=H0-CAV+.0029       # heading-die face height at first touch
STAGES=[0,108,192,252,360,444,552,LEN]
def face(f):
    if f<=195: return .080
    if f<=230: return lerp(.080,FC,ss(195,230,f)**1.0)
    if f<=258: return FC
    if f<=352: return lerp(FC,.0078,(f-258)/94*.6+ss(258,352,f)*.4)
    if f<=364: return .0078
    if f<=436: return lerp(.0078,GAP,(f-364)/72*.5+ss(364,436,f)*.5)
    return lerp(GAP,.080,ss(554,596,f))
def lift(f): return .034*(1-ss(114,146,f)) if f<300 else .050*ss(600,636,f)
def pin_top(f): return -LS+(lift(f) if f>300 else 0)
def load(f):
    """illustrative press load 0..1: grows with contact area + work hardening, then spikes while the last corners fill"""
    h=face(f)
    if f<230 or f>=562: return 0.
    w=(FC-h)/(FC-GAP); L=.05+.33*w**.75+.62*w**9 if w>0 else .03
    return L*(1-ss(548,560,f))
def formed(f): return face(min(f,436))       # the steel keeps its shape when the heading die lifts
def zoom(f): return ss(196,250,f)-ss(556,604,f)
def key(f): return tuple(round(v,7) for v in(face(f),formed(f),lift(f),zoom(f),pin_top(f)))

if A.collar:
    sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))); import collar_geo as G
    STAGES=[0,120,204,264,384,456,576,LEN]
    def face(f):      # sleeve height above the die face (punch tip is G.C below it)
        if f<=208: return .085
        if f<=248: return lerp(.085,G.SCON,ss(208,248,f))
        if f<=264: return G.SCON
        if f<=378: return lerp(G.SCON,.0066,(f-264)/114*.7+ss(264,378,f)*.3)
        if f<=390: return .0066
        if f<=448: return lerp(.0066,G.SEND,(f-390)/58*.5+ss(390,448,f)*.5)
        return lerp(G.SEND,.085,ss(582,640,f))
    def sleeve(f): return max(G.SEND,face(f)-.0265) if f>448 else face(f)       # sleeve stays down and strips the collar off the punch
    def lift(f): return .046*(1-ss(128,170,f)) if f<400 else .0262*ss(640,676,f)
    def pin_top(f): return -G.ZB+(lift(f) if f>400 else 0)
    def formed(f): return face(min(f,448))
    def load(f):
        h=face(f)
        if f<248 or f>=580: return 0.
        a=min(1,(G.SCON-h)/(G.SCON-.0061)); b=max(0,(.0061-h)/(.0061-G.SEND)); return (.05+.30*min(1,a*6)+.17*a+.48*b**.8)*(1-ss(566,578,f))
    def zoom(f): return ss(206,258,f)-ss(584,640,f)
    def key(f): return tuple(round(v,7) for v in(face(f),sleeve(f),formed(f),lift(f),zoom(f),pin_top(f)))
# ------------------------------------------------ materials
def mat(name,col,rough=.4,metal=0.,cut=False,coat=0.):
    m=bpy.data.materials.new(name); m.use_nodes=True; t=m.node_tree; b=next(n for n in t.nodes if n.type=='BSDF_PRINCIPLED'); b.inputs['Metallic'].default_value=metal; b.inputs['Coat Weight'].default_value=coat
    tc=t.nodes.new('ShaderNodeTexCoord'); mp=t.nodes.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value=(900,900,40) if cut else (60,60,60); n=t.nodes.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value=1.; n.inputs['Detail'].default_value=4
    t.links.new(tc.outputs['Object'],mp.inputs[0]); t.links.new(mp.outputs[0],n.inputs['Vector'])
    r=t.nodes.new('ShaderNodeValToRGB'); r.color_ramp.elements[0].position=.3; r.color_ramp.elements[1].position=.7; r.color_ramp.elements[0].color=(*[c*.80 for c in col],1); r.color_ramp.elements[1].color=(*[min(1,c*1.12) for c in col],1)
    t.links.new(n.outputs[0],r.inputs[0]); t.links.new(r.outputs[0],b.inputs['Base Color']); b.inputs['Roughness'].default_value=rough; return m
M=dict(headC=mat('HeadCut',(.030,.115,.27),.42,.25,True),holdC=mat('HoldCut',(.015,.17,.15),.42,.25,True),ringC=mat('RingCut',(.085,.09,.10),.45,.4,True),sleeveC=mat('SleeveCut',(.13,.075,.26),.42,.25,True),plateC=mat('PlateCut',(.05,.053,.06),.5,.4,True),
       tool=mat('ToolSkin',(.33,.32,.31),.26,1.,False,.3),bore=mat('Bore',(.42,.41,.40),.2,1.),pin=mat('KO',(.74,.40,.075),.28,.9,True),skin=mat('BlankSkin',(.36,.36,.37),.36,.8))
def flow_mat():
    """macro-etched section: grain lines run along the blank, faint cross marks show how each slice is squeezed"""
    m=bpy.data.materials.new('Etched'); m.use_nodes=True; t=m.node_tree; N=t.nodes; b=next(n for n in N if n.type=='BSDF_PRINCIPLED'); L=t.links.new
    a=N.new('ShaderNodeAttribute'); a.attribute_name='rest'; sp=N.new('ShaderNodeSeparateXYZ'); L(a.outputs['Vector'],sp.inputs[0])
    def ma(op,x,y=0.):
        n=N.new('ShaderNodeMath'); n.operation=op
        for i,v in enumerate((x,y)):
            if hasattr(v,'links'): L(v,n.inputs[i])
            else: n.inputs[i].default_value=v
        return n.outputs[0]
    def line(x,per,w):          # 1 on thin lines spaced 'per'
        fr=ma('ABSOLUTE',ma('SUBTRACT',ma('FRACT',ma('DIVIDE',x,per)),.5)); r=N.new('ShaderNodeValToRGB'); r.color_ramp.elements[0].position=w; r.color_ramp.elements[0].color=(1,1,1,1); r.color_ramp.elements[1].position=w*1.9; r.color_ramp.elements[1].color=(0,0,0,1); L(fr,r.inputs[0]); return r.outputs[0]
    mp=N.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value=(2600,1,55); L(a.outputs['Vector'],mp.inputs[0]); n=N.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value=1; n.inputs['Detail'].default_value=3; L(mp.outputs[0],n.inputs['Vector'])
    wob=ma('ADD',sp.outputs[0],ma('MULTIPLY',ma('SUBTRACT',n.outputs[0],.5),.00016)); fib=line(wob,.00157,.085); cross=line(sp.outputs[2],.004,.022)
    r=N.new('ShaderNodeValToRGB'); e=r.color_ramp.elements; e[0].position=.33; e[0].color=(.34,.33,.31,1); e[1].position=.67; e[1].color=(.66,.64,.60,1); L(n.outputs[0],r.inputs[0])
    def mix(f,x,y):
        k=N.new('ShaderNodeMix'); k.data_type='RGBA'; L(f,k.inputs[0]); L(x,k.inputs[6]); k.inputs[7].default_value=(*y,1); return k.outputs[2]
    c=mix(ma('MULTIPLY',cross,.75),r.outputs[0],(.62,.16,.02)); c=mix(ma('MULTIPLY',fib,.88),c,(.045,.04,.04)); L(c,b.inputs['Base Color']); b.inputs['Metallic'].default_value=.25; b.inputs['Roughness'].default_value=.42; return m
M['etch']=flow_mat()

# ------------------------------------------------ geometry
def obj(name,v,f,mats,mi=None,parent=None,smooth=30):
    me=bpy.data.meshes.new(name); me.from_pydata(v,[],f)
    for k in mats: me.materials.append(M[k])
    if mi: me.polygons.foreach_set('material_index',mi)
    o=bpy.data.objects.new(name,me); S.collection.objects.link(o); o.parent=parent
    me.shade_smooth(); me.set_sharp_from_angle(angle=math.radians(smooth)); return o
def half(name,prof,cut,skin,parent=None,seg=72):
    """closed (r,z) profile revolved through the rear 180 deg, with the two section faces on the plane y=0"""
    n=len(prof); v=[(r*math.cos(pi*k/seg),r*math.sin(pi*k/seg),z) for k in range(seg+1) for r,z in prof]; f=[];mi=[]
    for k in range(seg):
        for i in range(n):
            a,b=k*n+i,k*n+(i+1)%n
            if prof[i][0]<1e-7 and prof[(i+1)%n][0]<1e-7: continue
            f.append((a,b,b+n,a+n)); mi.append(1)
    tri=tessellate_polygon([[Vector((r,z,0)) for r,z in prof]])
    for off,sx in((0,1),(1,-1)):
        o=len(v); v+=[(sx*r,-.00002,z) for r,z in prof]
        for a,b,c in tri:
            p=[prof[i] for i in(a,b,c)]; ar=(p[1][0]-p[0][0])*(p[2][1]-p[0][1])-(p[2][0]-p[0][0])*(p[1][1]-p[0][1]); q=(a,b,c) if ar*sx>0 else (a,c,b); f.append(tuple(o+i for i in q)); mi.append(0)
    return obj(name,v,f,(cut,skin),mi,parent)
def cap(r0,r1,z0,z1,b=.0008): return [(r0,z0),(r1-b,z0),(r1,z0+b),(r1,z1-b),(r1-b,z1),(r0,z1)]
rb=.0159 if A.collar else .0113
if not A.collar: half('holding',[(rb,-.128),(.0384,-.128),(.0384,-.0006),(.0378,0),(rb+.0012,0),(rb+.0004,-.0004),(rb,-.0014)],'holdC','bore')
if not A.collar: half('ring',[(.0388,-.128),(.075,-.128),(.075,-.003),(.072,0),(.0394,0),(.0388,-.0006)],'ringC','tool')
half('backer',cap(.0165 if A.collar else .0125,.092,-.170,-.1285),'plateC','tool')
SL=bpy.data.objects.new('SLIDE',None); S.collection.objects.link(SL)
cv=[(RH+.0007,0),(RH+.0001,.0004)]+[(RS*math.sin(a),RS*math.cos(a)-(RS-CAV)) for a in np.linspace(math.asin(RH/RS),0,40)[1:]]; cv[-1]=(0,CAV)
if not A.collar: half('heading',cv+[(0,.0985),(.038,.0985),(.038,.018),(.034,.004),(.0325,0)],'headC','tool',SL)
half('holder',cap(.0385,.092,.060,.135),'ringC','tool',SL)
if A.collar:      # inserts 1 : 1.76 : 2.9 : 4.7 of the 31.75 bore; punch 22.0 with 170 deg nose; stripper / flange sleeve around it
    half('holding',[(rb,-.128),(.0279,-.128),(.0279,-.0006),(.0273,0),(rb+.0010,0),(rb+.0003,-.0003),(rb,-.0010)],'holdC','bore'); half('ring',[(.0281,-.128),(.0459,-.128),(.0459,-.0006),(.0453,0),(.0287,0),(.0281,-.0006)],'ringC','tool'); half('ring2',[(.0461,-.128),(.075,-.128),(.075,-.003),(.072,0),(.0467,0),(.0461,-.0006)],'plateC','tool')
    nr_=np.linspace(0,G.RA,40); half('punch',[(float(r),float(G.nose(r))-G.C) for r in nr_]+[(G.RA,.150),(0,.150)],'headC','tool',SL)
    SV=bpy.data.objects.new('SLEEVE',None); S.collection.objects.link(SV); half('sleeve',[(.0111,0),(.0325,0),(.034,.004),(.038,.018),(.038,.150),(.0111,.150)],'sleeveC','tool',SV)
else: half('hbacker',cap(0,.0375,.099,.135),'plateC','tool',SL)
seg=64; pr=[(0,0),(.0154,0),(.01583,-.0005),(.01583,-.12)] if A.collar else [(0,0),(.0104,0),(.0109,-.0005),(.0109,-.12)]
KO=obj('kickout',[(r*math.cos(2*pi*k/seg),r*math.sin(2*pi*k/seg)*.999,z) for r,z in pr for k in range(seg)],[(i*seg+k,(i+1)*seg+k,(i+1)*seg+(k+1)%seg,i*seg+(k+1)%seg) for i in range(3) for k in range(seg)],('pin',))
# blank: etched section face (structured grid carrying material coordinates) + rear half skin
nr=NSH+NL; nc=2*NR-1; rho=np.linspace(0,1,NR); RHO=np.r_[-rho[:0:-1],rho]
zs=np.linspace(-LS,0,NSH,endpoint=False); s=np.linspace(0,1,NL); rest=np.zeros((nr,nc,3)); rest[...,0]=RHO*R0; rest[:NSH,:,2]=zs[:,None]; rest[NSH:,:,2]=(s*H0)[:,None]
FA=obj('blankface',np.zeros((nr*nc,3)).tolist(),[(i*nc+k,i*nc+k+1,(i+1)*nc+k+1,(i+1)*nc+k) for i in range(nr-1) for k in range(nc-1)],('etch',)); at=FA.data.attributes.new('rest','FLOAT_VECTOR','POINT'); at.data.foreach_set('vector',rest.ravel())
NO=170; SG=72; TH=np.linspace(0,pi,SG+1); SK=obj('blankskin',np.zeros((NO*(SG+1),3)).tolist(),[(i*(SG+1)+k,i*(SG+1)+k+1,(i+1)*(SG+1)+k+1,(i+1)*(SG+1)+k) for i in range(NO-1) for k in range(SG)],('skin',),smooth=40)
def set_blank(h,dz):
    g,(z,ro,H,w)=flow(h); co=np.zeros((nr,nc,3)); co[...,1]=-.00004; ch=np.minimum(1,1-.10*np.clip(1-(zs+LS)/.0012,0,1))[:,None]
    co[:NSH,:,0]=RHO*R0*ch; co[:NSH,:,2]=zs[:,None]; R=np.concatenate([-g[:,:0:-1,0],g[...,0]],1); Z=np.concatenate([g[:,:0:-1,1],g[...,1]],1); co[NSH:,:,0]=R; co[NSH:,:,2]=Z; co[...,2]+=dz
    FA.data.vertices.foreach_set('co',co.ravel()); FA.data.update()
    pr=np.r_[np.array([[0,-LS],[R0*.9,-LS],[R0,-LS+.0012],[R0,-.0002]]),np.c_[ro,z],[[0,H]]]; d=np.r_[0,np.cumsum(np.hypot(*np.diff(pr,axis=0).T))]; u=np.linspace(0,d[-1],NO); r=np.interp(u,d,pr[:,0]); zz=np.interp(u,d,pr[:,1])+dz
    v=np.stack([np.outer(r,np.cos(TH)),np.outer(r,np.sin(TH)),np.repeat(zz[:,None],SG+1,1)],-1); SK.data.vertices.foreach_set('co',v.ravel()); SK.data.update(); return H,w,float(ro.max())

if A.collar:
    for o in(FA,SK): o.hide_render=True
    def grids(s):
        q,B=G.blocks(s); out=[]
        for r,z in B: R0_,Z0_=G.trace(r,z,q); out.append((r,z-G.ZB,R0_,Z0_))
        return q,out
    q0,g0=grids(1.); FC2=[]
    for i,(r,z,_,_) in enumerate(g0):
        for sx in(1,-1):
            a,b=r.shape; fs=[(j*b+k,j*b+k+1,(j+1)*b+k+1,(j+1)*b+k)[::sx] for j in range(a-1) for k in range(b-1)]; o=obj('cf%d%d'%(i,sx),np.zeros((a*b,3)).tolist(),fs,('etch',)); o.data.attributes.new('rest','FLOAT_VECTOR','POINT'); FC2.append((i,sx,o))
    NC=sum(G.SEGN); CK=obj('collarskin',np.zeros((NC*(SG+1),3)).tolist(),[(i*(SG+1)+k,i*(SG+1)+k+1,(i+1)*(SG+1)+k+1,(i+1)*(SG+1)+k) for i in range(NC-1) for k in range(SG)],('skin',),smooth=40)
    def set_blank(s,dz):
        q,g=grids(s)
        for i,sx,o in FC2:
            r,z,R0_,Z0_=g[i]; n=r.size; o.data.vertices.foreach_set('co',np.stack([sx*r.ravel(),np.full(n,-.00004),z.ravel()+dz],-1).ravel()); o.data.attributes['rest'].data.foreach_set('vector',np.stack([sx*R0_.ravel(),np.zeros(n),Z0_.ravel()],-1).ravel()); o.data.update()
        r,z=G.outline(s); CK.data.vertices.foreach_set('co',np.stack([np.outer(r,np.cos(TH)),np.outer(r,np.sin(TH)),np.repeat(z[:,None]+dz,SG+1,1)],-1).ravel()); CK.data.update(); return q
# ------------------------------------------------ light, backdrop, camera
def light(loc,to,size,p,col,sy):
    l=bpy.data.lights.new('l','AREA'); l.energy=p; l.color=col; l.shape='RECTANGLE'; l.size=size; l.size_y=sy; o=bpy.data.objects.new('l',l); S.collection.objects.link(o); o.location=loc; o.rotation_euler=(Vector(to)-Vector(loc)).to_track_quat('-Z','Y').to_euler()
light((-.45,-.75,.55),(0,0,0),.45,6.5,(1,.96,.9),.45); light((.65,-.55,.20),(0,0,0),.15,3.2,(.75,.87,1),.6); light((0,-.30,.75),(0,.02,.02),.5,3.,(.95,.97,1),.2); light((-.5,.5,.35),(0,0,.05),.2,5,(.6,.8,1),.6); light((.5,.5,.35),(0,0,.05),.2,4,(1,.8,.6),.6)
w=bpy.data.worlds.new('W'); S.world=w; w.use_nodes=True; bg=next(n for n in w.node_tree.nodes if n.type=='BACKGROUND'); bg.inputs[0].default_value=(.5,.6,.75,1); bg.inputs[1].default_value=.10
bm=bpy.data.materials.new('Back'); bm.use_nodes=True; t=bm.node_tree; t.nodes.clear(); o_=t.nodes.new('ShaderNodeOutputMaterial'); e=t.nodes.new('ShaderNodeEmission'); tc=t.nodes.new('ShaderNodeTexCoord'); mp=t.nodes.new('ShaderNodeMapping'); mp.inputs['Location'].default_value=(-.5,-.5,0); gr=t.nodes.new('ShaderNodeTexGradient'); gr.gradient_type='SPHERICAL'; r=t.nodes.new('ShaderNodeValToRGB'); r.color_ramp.elements[0].color=(.012,.016,.022,1); r.color_ramp.elements[1].color=(.085,.105,.13,1); r.color_ramp.elements[0].position=.35
mp.vector_type='POINT'; t.links.new(tc.outputs['Generated'],mp.inputs[0]); t.links.new(mp.outputs[0],gr.inputs[0]); t.links.new(gr.outputs[0],r.inputs[0]); t.links.new(r.outputs[0],e.inputs[0]); t.links.new(e.outputs[0],o_.inputs[0]); M['back']=bm
B=obj('back',[(-1.5,.9,-1.),(1.5,.9,-1.),(1.5,.9,1.),(-1.5,.9,1.)],[(0,1,2,3)],('back',)); B.visible_diffuse=B.visible_glossy=B.visible_shadow=False
cd=bpy.data.cameras.new('cam'); cam=bpy.data.objects.new('cam',cd); S.collection.objects.link(cam); S.camera=cam; cd.lens=85; cd.clip_start=.01
def cam_at(q):
    d,T=(lerp(.90,.37,q),Vector((0,0,lerp(.018,.001,q)))) if A.collar else (lerp(1.12,.40,q),Vector((0,0,lerp(-.010,.006,q)))); az=lerp(-.10,-.05,q); el=lerp(.10,.075,q); cam.location=T+Vector((d*math.sin(az)*math.cos(el),-d*math.cos(az)*math.cos(el),d*math.sin(el))); cam.rotation_euler=(T-cam.location).to_track_quat('-Z','Y').to_euler()
def setup(f):
    h=face(f); SL.location.z=h; KO.location.z=pin_top(f)
    if A.collar: SV.location.z=sleeve(f)
    cam_at(zoom(f)); return h,set_blank(formed(f),lift(f))
R=S.render; R.engine='CYCLES'; c=S.cycles; c.device='CPU'; c.samples=A.spp; c.use_adaptive_sampling=True; c.adaptive_threshold=.04; c.adaptive_min_samples=6; c.use_denoising=True; c.denoiser='OPENIMAGEDENOISE'; c.denoising_input_passes='RGB_ALBEDO_NORMAL'
c.max_bounces=3; c.diffuse_bounces=1; c.glossy_bounces=2; c.sample_clamp_indirect=3; c.caustics_reflective=c.caustics_refractive=False
R.resolution_x=A.res; R.resolution_y=A.res*9//16; R.use_persistent_data=True; R.image_settings.file_format='PNG'
if A.threads: R.threads_mode='FIXED'; R.threads=A.threads
S.view_settings.view_transform='AgX'; S.view_settings.look='AgX - Punchy'; S.view_settings.exposure=.45
if A.meta:
    out=[]
    for f in range(LEN):
        h,st=setup(f); bpy.context.view_layer.update(); dz=lift(f)
        if A.collar:
            w,zt,rf=st['w'],st['zt'],st['rf']; b=-G.ZB+dz; tp=b+zt; ww=min(w,G.HS); sv=sleeve(f); ro=rf or G.RB
            P=dict(punch=(-.004,h+.012),punchlow=(-.004,h-G.C+.007),sleeve=(.026,sv+.016),sleeveL=(-.026,sv+.012),die=(-.0215,-.012),ring=(.037,-.018),ring2=(.060,-.018),pin=(.005,pin_top(f)-.010),slug=(.006,b+.009),flow=(.0125,b+ww*.62),wall=(.0134,b+zt*.86),flange=(ro-.0015,b+(G.ZB+zt)/2 if rf else tp),web=(.004,b+ww*.45),
                wT=(-G.RB,tp),wB=(-G.RB,b),webT=(0,b+ww),webB=(0,b),fL=(-ro,tp),fR=(ro,tp),bL=(-G.RB,b),bR=(G.RB,b),iL=(-G.RA,b+.013),iR=(G.RA,b+.013),done=(ro,tp-.002)); extra=dict(web=ww*1e3,height=zt*1e3,flange=2e3*ro)
        else:
            H,wd,rm=st; extra=dict(H=round(H*1e3,3),dia=round(2e3*rm,3)); P=dict(heading=(-.029,h+.030),cavity=(.011,h+.0085),holding=(-.026,-.022),bore=(rb,-.022),ring=(.058,-.030),pin=(0,pin_top(f)-.016),blank=(.003,dz-.030),blanktop=(R0,H+dz),
            diefaceL=(-R0,0),dtL=(-R0,H+dz),dbL=(-R0,dz),shankL=(-R0,-.012),shankR=(R0,-.012),wL=(-rm,min(H*.42,formed(f))+dz),wR=(rm,min(H*.42,formed(f))+dz),rim=(.0192,.0022),grain=(.0125,.0012+.003),top0=(0,H+dz),face=(.033,h),die=(.033,0),headL=(-RH,.0005+dz),headR=(RH,.0005+dz),htop=(-.0195,H+dz),hbot=(-.0195,dz))
        px={}
        for k,(x,z) in P.items(): q=world_to_camera_view(S,cam,Vector((x,-.0001,z))); px[k]=(round(q.x*1920,2),round((1-q.y)*1080,2))
        out.append(dict(p=px,face=round(h*1e3,3),load=round(load(f),4),**extra))
    os.makedirs(A.out,exist_ok=True); json.dump(dict(part='collar' if A.collar else 'pin',stages=STAGES,H0=H0*1e3,d=2e3*R0,frames=out),open(f'{A.out}/s7.json','w')); print('meta ok H0=%.2f'%(H0*1e3)); raise SystemExit
fr=[int(x) for x in A.stills.split(',')] if A.stills else range(LEN) if not A.frames else range(int(A.frames.split('-')[0]),int(A.frames.split('-')[1])+1)
os.makedirs(f'{A.out}/s7',exist_ok=True); done={}
for f in fr:
    p=f'{A.out}/s7/{f:04d}.png'; k=key(f)
    if os.path.exists(p) and not A.stills: done[k]=p; continue
    if k in done: shutil.copy(done[k],p); continue          # nothing moves in this frame: reuse it
    t=time.time(); setup(f); S.frame_set(0); c.seed=f; R.filepath=p; bpy.ops.render.render(write_still=True); done[k]=p; print(f'@@ section {f} {time.time()-t:.1f}s',flush=True)
