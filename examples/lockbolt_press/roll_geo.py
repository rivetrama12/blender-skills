"""Groove rolling of a 7/8 in brazier-head lockbolt blank: pure geometry (numpy only), shared by roll.py. Units: metres.
s = distance from the bearing face of the head towards the tail. Each spindle carries three rolls:
  grip roll (helical) | centre roll (annular, larger, makes the break-off groove) | pull roll (helical)
Head from the LB22.2 job, 21.5 mm roll blank and zone lengths from the ERSB28-08 job; groove forms are illustrative.
The free crest is solved so that every zone keeps its volume at every roll position. Kinematic, not FEM.  python roll_geo.py = self test"""
import numpy as np
MM=1e-3; RS=11.1*MM; R0=10.75*MM; SA,SB,SE=12.9*MM,46.5*MM,117.6*MM; SC=51.*MM      # grip radius, roll-blank radius, zones, break-off centre
PG,PP=3.0*MM,3.6*MM; NST=8; CD=(NST+1)*10.6*MM                                     # pitches, starts on the rolls, final centre distance (8:1 pitch diameters)
RG,RP,RN=10.05*MM,9.90*MM,7.5*MM; CAPR=11.45*MM; OPEN=14*MM
GR=(13.3*MM,46.4*MM); CR=(46.6*MM,55.4*MM); PR=(55.6*MM,119*MM)                    # axial extent of the grip, centre and pull rolls
def vee(d,root,a,k): return root-a+np.sqrt(a*a+(d*k)**2)                            # V with a rounded root
def env(s,turn=0.):
    """pin radius that the fully closed rolls leave room for; turn = angle round the pin / 2 pi (right-hand helix)"""
    s,turn=np.broadcast_arrays(np.asarray(s,float),np.asarray(turn,float)); per=lambda s0,P:(s-s0-P*turn+P/2)%P-P/2; o=np.full(s.shape,CAPR)
    g=(s>=GR[0])&(s<=GR[1]); p=s>=PR[0]; o=np.where(g,vee(per(GR[0],PG),RG,.45*MM,1.75),o); o=np.where(p,vee(per(PR[0],PP),RP,.50*MM,3.0),o)
    o=np.where((s>=CR[0])&(s<=CR[1]),vee(s-SC,RN,1.2*MM,1.73),o); o=np.where(g,np.maximum(o,RG+np.clip(GR[0]+1.2*MM-s,0,None)*1.2),o)          # lead-in chamfer
    return np.minimum(o,CAPR)
def tailcut(s): return np.clip(s-(SE-2.6*MM),0,None)*.85          # end chamfer of the blank
def shape(s,turn,d,c):
    """rolled radius for rolls standing d outside their end position; c=(crest grip zone, crest break-off + pull zone)"""
    top=np.where(s<SB,c[0],c[1])-tailcut(s); e=env(s,turn)+d; k=.10*MM; h=np.clip(.5+.5*(top-e)/k,0,1); return e*h+top*(1-h)-k*h*(1-h)*(e<top+k)
_t=np.linspace(0,1,24,endpoint=False)[:,None]
def crest(d):
    """free-crest radii that keep the volume of the blank"""
    out=[]
    for i,(a,b) in enumerate(((SA+.2*MM,SB),(SB,SE))):
        s=np.linspace(a,b,1400)[None]; V=np.trapezoid((R0-tailcut(s[0]))**2,s[0]); lo,hi=R0-.2*MM,R0+1.5*MM
        for _ in range(34):
            m=(lo+hi)/2; c=(m,m); v=np.trapezoid(shape(s,_t,d,c)**2,s[0],axis=1).mean(); lo,hi=(m,hi) if v<V else (lo,m)
        out.append(m)
    return tuple(out)
def head():
    """(r,s) from the crown centre to the start of the roll zone"""
    a=np.linspace(np.arcsin(7.75/23.5),np.arctan2(15.75,10.617),22); b=np.linspace(np.arctan2(15.75,10.617),np.pi/2+.471,16); zc=8.584
    P=[(0,-13.6),(4,-13.6)]+[(23.5*np.sin(t),zc-23.5*np.cos(t)) for t in a]+[(15.75+4.5*np.sin(t),-2.042-4.5*np.cos(t)) for t in b[1:]]; r=P[-1][0]; P[-1]=(r,0.)
    P+=[(16.,0.),(13.1,0.)]+[(13.1-2*np.sin(t),2-2*np.cos(t)) for t in np.linspace(0,np.pi/2,9)[1:]]+[(11.1,6.),(11.1,11.6)]; return np.array(P)*MM
ROLL=(lambda s,psi:CD-env(s,-NST*psi/2/np.pi), lambda s,psi:CD-env(s,.5-NST*psi/2/np.pi))      # working radius of the roll at pin angle 0 and at pin angle pi
if __name__=='__main__':
    s=np.linspace(SA,SE,3000)
    for d in(4.,3.25,2.,1.1,.5,0.):
        c=crest(d*MM); print('gap +%.2f  crest grip %.2f pull %.2f  break-off %.2f'%(d,2e3*c[0],2e3*c[1],2e3*shape(np.array([SC]),0,d*MM,c)[0]))
    c=crest(0); r=shape(s,0,0,c); print('roots grip %.2f pull %.2f'%(2e3*r[(s<SB)&(s>.02)].min(),2e3*r[(s>.06)&(s<.11)].min()),'grooves',round((GR[1]-GR[0])/PG,1),round((SE-PR[0])/PP,1),'roll fill margin %.2f mm'%(1e3*(CAPR-max(c))))
    print('roll dia grip %.1f centre %.1f pull %.1f  pitch %.1f'%tuple(2e3*(CD-x) for x in(RG,RN,RP,10.6*MM)))
    for a in(0.,1.3,4.):      # pin turned by a, rolls by -a/8: both must keep meshing
        b=-a/NST; e=max(np.abs(CD-ROLL[0](s,np.pi-b)-env(s,-a/2/np.pi)).max(),np.abs(CD-ROLL[1](s,-b)-env(s,.5-a/2/np.pi)).max()); print('mesh error at pin angle %.1f: %.4f um'%(a,e*1e6))
    p=head(); V=np.trapezoid(np.pi*p[:,0]**2,p[:,1])+np.pi*RS**2*(SA-.0116)+np.pi*np.trapezoid((R0-tailcut(s))**2,s); print('head dia %.2f, blank mass %.0f g'%(2e3*p[:,0].max(),V*7850*1e3))
