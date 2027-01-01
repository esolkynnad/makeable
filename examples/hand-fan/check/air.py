"""uv run --no-project --python 3.12 --with numpy python air.py
rotor.py is the blade calculation the run with makeable wrote itself. Both fans at 100 turns a minute with the same losses, jet law and gear efficiency. Ranges instead of one number."""
import sys,numpy as np
sys.path.insert(0,".")
from rotor import rotor
rho=1.18;rng=np.random.default_rng(1);N=48;w=100*2*np.pi/60
grid=lambda s:(1/(.9*s/.94)-1)**2
def jet(v,A,x,ang):
    """mean speed over the widened jet with the same momentum, its width, and the speed in its centre (round jet, 6 diameters of core)"""
    r=np.sqrt(A/np.pi);R=r+x*np.tan(np.radians(ang));return v*r/R,2*R*1000,v*min(1,6.0*2*r/x)
# radial blower without makeable, sizes from its design.py
TH0=144.7;top=64+30*(450-TH0)/360;slope=30/(2*np.pi)/top;mouth=top+slope*104-37 ;r2,b2=.058,.0344
Ao=mouth*44e-6;so=(mouth-8*1.6)/mouth;ro=.0452;gi=.7*(1-12*2/(2*np.pi*30));Ai=np.pi*(ro**2-.009**2)
u=100/60*(61/17)**2*2*np.pi*r2
def radial(eta,kf,ang):
    K=kf*grid(so);Ki=kf*(grid(gi)+.5)*(Ao/Ai)**2;lo,hi=0,30
    for _ in range(50):
        v=(lo+hi)/2;Q=v*Ao;cu=u*(1-np.pi*np.sin(np.radians(35))/36)+Q/(2*np.pi*r2*b2*.9)/np.tan(np.radians(35))
        if eta*rho*u*cu>.5*rho*v*v*(1+K+Ki):lo=v
        else:hi=v
    return v,Q,rho*Q*u*cu+.15
out={"without":[],"with":[]}
for i in range(N):
    kf,ang,g=rng.uniform(.7,1.4),rng.uniform(7.5,10.5),rng.uniform(.75,.88)
    v,Q,P=radial(rng.uniform(.35,.60),kf,ang);out["without"].append((v,Q*1000,*jet(v,Ao,.3,ang),P/g,P/g/w/.050))
    f=rng.uniform(.70,1.0);K=kf*(grid(.67)+grid(.54))+.1
    v,Q,P,*_=rotor(1160,.0826,.021,11,46,62,.026,(1+K)/f-1,camber=5.5);out["with"].append((v,Q*1000,*jet(v,np.pi*(.0826**2-.021**2),.3,ang),P/g,P/g/w/.046))
print(f"nozzle without makeable {mouth:.0f} x 44 mm, open {so:.2f}, intake open {gi:.2f}, u2 {u:.1f} m/s")
n=("outlet m/s","flow l/s","face, mean m/s","jet width mm","face, centre m/s","crank power W","knob force N")
for k,a in out.items():
    a=np.array(a);print(k);[print(f"   {n[j]:20s} {np.percentile(a[:,j],10):6.1f} .. {np.median(a[:,j]):6.1f} .. {np.percentile(a[:,j],90):6.1f}") for j in range(7)]
