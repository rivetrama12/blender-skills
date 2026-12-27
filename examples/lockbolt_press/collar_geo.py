"""Single-stroke cold forging of a 7/8 in (22.2 mm pin) flanged lockbolt collar PREFORM: geometry + metal flow. Units: metres, die face z=0.
Op: backward can extrusion (22.0 punch in a 31.75 die) + flange pressed out under a sleeve; a 5 mm web stays in for a later pierce.
Flow = kinematically admissible velocity field (stream function), traced backwards; an illustration, not FEM."""
import math, numpy as np
pi=math.pi; MM=1e-3
RB=15.875*MM; RA=11.*MM; RF=18.9*MM; ZB=22.35*MM; TF=4.45*MM; WEB=5.*MM      # die bore r, punch r, flange r, body length, flange, web
C=ZB+TF-WEB; A0=pi*RB**2; AA=pi*RA**2; AW=A0-AA
def nose(r):
    """rise of the punch nose above its tip: 170 deg included cone + 1.5 mm corner radius"""
    c=1.5*MM; r=np.asarray(r,float); q=np.maximum(0,r-(RA-c)); return r*math.tan(math.radians(5))+c-np.sqrt(np.maximum(0,c*c-q*q))
NA=float(nose(RA)); _r=np.linspace(0,RA,1501); _n=nose(_r)
def _nv(w,zt): return np.trapezoid(2*pi*_r*np.minimum(w+_n,zt),_r)
VOL=A0*ZB+pi*RF**2*TF-AA*C+(_nv(WEB,9)-AA*WEB); HS=VOL/A0        # preform volume -> slug height in the die
SEND=TF; SCON=HS+C-ZB                                             # sleeve height above die face: end of stroke, first touch
def state(s):
    """sleeve height s above die face -> dict(w web, zt wall top above die floor, rf flange radius or None)"""
    w=s+ZB-C
    if w>=HS: return dict(w=w,zt=HS,rf=None,slug=True)
    lo,hi=0.,.05
    for _ in range(45):
        m=(lo+hi)/2
        if _nv(w,m)+AW*m<VOL: lo=m
        else: hi=m
    if lo<=w+C: return dict(w=w,zt=lo,rf=None,slug=False)
    zt=w+C; a=(VOL-_nv(w,9)-AW*ZB)/(zt-ZB); return dict(w=w,zt=zt,rf=math.sqrt(a/pi+RA**2),slug=False)
def _corner(z,z0,z1,c):   # pull-in of a free edge near z0/z1
    d=np.minimum(z-z0,z1-z); return np.where(d<c,c-np.sqrt(np.maximum(0,c*c-(c-np.clip(d,0,c))**2)),0)
SEGN=(14,60,22,50,40)
def outline(s):
    """surface profile (r,z above die FACE) with fixed point roles: bottom, outer wall, rim, inner wall, bore floor"""
    q=state(s); w,zt,rf=q['w'],q['zt'],q['rf']; nb,no,nr,ni,nf=SEGN; c=.7*MM
    r1=np.linspace(0,RB-c,nb); z1=np.zeros(nb)
    if rf is None: z2=np.linspace(0,zt,no); r2=RB-_corner(z2,0,zt,c)
    else:
        k=no-24; zz=np.linspace(0,ZB,k); f=np.linspace(0,1,24); z2=np.r_[zz,ZB+np.clip((f-.3)/.7,0,1)*(zt-ZB)]
        r2=np.r_[RB-_corner(zz,0,9,c),np.where(f<.3,RB+(rf-c-RB)*f/.3,rf-_corner(z2[k:],ZB,zt,min(c,(zt-ZB)*.45)))]
    ri=RA; r3=np.linspace(r2[-1],ri+(.3*MM if not q['slug'] else 0),nr); z3=np.full(nr,zt); zi=min(w+NA,zt) if not q['slug'] else zt
    r4=np.full(ni,ri); z4=np.linspace(zt,zi,ni); r5=np.linspace(ri,0,nf); z5=np.minimum(w+nose(r5),zt) if not q['slug'] else np.full(nf,zt)
    return np.r_[r1,r2,r3,r4,r5],np.r_[z1,z2,z3,z4,z5]-ZB
def rest_coords():
    r,z=outline(1.); nb,no,nr,ni,nf=SEGN; k=nb+no+nr; z=z.copy(); r=r.copy(); z[k:k+ni]-=np.linspace(0,ZB,ni); return r,z   # bore wall gets its own unstretched texture strip
# ------------------------------------------------ interior flow
def _phi(r,e):
    x=-r*r/2; y=-RA**2*(RB**2-r*r)/(2*(RB**2-RA**2)); f=np.clip((r/RA)**2*(RB**2-r*r)/(RB**2-RA**2),0,1); return (x+y+np.sqrt((x-y)**2+(e*f)**2))/2
def _psi(r,z,w):
    D=min(w,14*MM); t=np.clip((z-(w-D))/D,0,1); return t*_phi(np.clip(r,0,RB),(.05+4.5*np.clip(1-z/w,0,1))*1e-6*3)
def _vel(r,z,w,flange,top,zb):
    """velocity per unit punch travel (down)"""
    h=2e-6; rr=np.maximum(r,1e-5); vin=RA**2/(RB**2-RA**2)
    a=(_psi(rr+h,z,w)-_psi(rr-h,z,w))/(2*h*rr); b=-(_psi(rr,np.minimum(z+h,w),w)-_psi(rr,z-h,w))/((np.minimum(z+h,w)-(z-h))*rr); b=np.where(r<1e-5,0,b)
    wall=z>=w; vz=np.where(wall,vin,a); vr=np.where(wall,0,b)
    if flange:
        f=z>zb; H=max(top-zb,1e-4); xi=np.clip((z-zb)/H,0,1); sm=.8*MM; v=vin/(1+np.exp(np.clip((rr-RB)/sm*4,-40,40)))
        g=(np.minimum(rr,RB)**2-RA**2)/2*vin; vz=np.where(f,v*(1-xi)-xi,vz); vr=np.where(f,((rr**2-RA**2)/2+g)/(H*rr),vr)
    return vr,vz
def trace(r,z,q,N=170):
    """current position (z above die floor) -> position in the undeformed slug"""
    if q['slug']: return r.copy(),z.copy()
    w,zt=q['w'],q['zt']; ne=min(w+NA,zt)-w; n=np.minimum(w+nose(np.minimum(r,RA)),zt)-w; zm=np.where(z<=w+n,z*w/(w+n),z-ne)      # flatten the nose
    zm=np.where((z>w+n)&(zm<w),w,zm); hm=(zt-ne) if q['rf'] is None else ZB-ne
    h0=(A0*w+AW*(hm-w))/A0 if q['rf'] is None else (A0*w+AW*(ZB-ne-w)+pi*(q['rf']**2-RA**2)*(zt-ZB))/A0; r=r.copy(); zb=ZB-ne; cs=C-ne; dw=(h0-w)/N
    for i in range(N):
        wi=w+(i+.5)*dw; top=wi+A0*(h0-wi)/AW; fl=q['rf'] is not None and top>wi+cs; vr,vz=_vel(r,zm,wi,fl,wi+cs,zb); r1=np.clip(r-vr*dw/2,0,None); z1=np.clip(zm-vz*dw/2,0,None)
        vr,vz=_vel(r1,z1,wi,fl,wi+cs,zb); r=np.clip(r-vr*dw,0,None); zm=np.clip(zm-vz*dw,0,None); wn=w+(i+1)*dw; r=np.where(zm<=zb,np.minimum(r,RB),r); zm=np.where((r<RA)&(zm>wn),wn,zm)
    return np.minimum(r,RB),np.minimum(zm,h0)*HS/h0
def blocks(s):
    """section face as three structured (r,z) grids (z above die floor): floor+web, wall, flange"""
    q=state(s); w,zt,rf=q['w'],q['zt'],q['rf']; t=np.r_[np.linspace(0,.9,34),np.linspace(.9,1,10)[1:]]*RA; rr=np.r_[t,np.linspace(RA,RB,24)[1:]]; e=min(ZB,zt) if rf else zt
    top=np.minimum(w+nose(np.minimum(rr,RA)),zt) if not q['slug'] else np.full(len(rr),HS); u=np.linspace(0,1,46)[:,None]; B=[(np.repeat(rr[None],46,0),u*top[None])]
    r=np.linspace(RA,RB,24); z=np.linspace(min(top[-1],e),e,64)[:,None]; B.append((np.repeat(r[None],64,0),np.repeat(z,24,1)))
    z=np.linspace(e,zt if rf else e,20); ro=(rf-_corner(z,ZB,zt,min(.7*MM,(zt-ZB)*.45))) if rf else np.full(20,RB); v=np.linspace(0,1,40)[None]; B.append((RA+(ro[:,None]-RA)*v,np.repeat(z[:,None],40,1))); return q,B
if __name__=='__main__':
    print('volume %.0f mm3, slug height %.2f mm, sleeve touch s=%.2f mm, C=%.2f'%(VOL*1e9,HS*1e3,SCON*1e3,C*1e3))
    for s in np.linspace(SCON,SEND,9):
        q,B=blocks(s); v=0; m=0
        for r,z in B:
            R0,Z0=trace(r,z,q); f=lambda r,z: (2*pi*(r[:-1,:-1]+r[1:,1:]+r[1:,:-1]+r[:-1,1:])/4)*np.abs((r[1:,1:]-r[:-1,:-1])*(z[1:,:-1]-z[:-1,1:])-(r[1:,:-1]-r[:-1,1:])*(z[1:,1:]-z[:-1,:-1]))/2
            v+=f(r,z).sum(); m+=f(R0,Z0).sum()
        print('s %.2f web %.2f walltop above face %.2f flange %s | volume/target %.4f  traced-back/target %.4f'%(s*1e3,q['w']*1e3,(q['zt']-ZB)*1e3,'%.2f'%(2e3*q['rf']) if q['rf'] else '-',v/VOL,m/VOL))
