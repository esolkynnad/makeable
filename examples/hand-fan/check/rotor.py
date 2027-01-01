"""Blade-element + radial-equilibrium-lite estimate for the hand fan. Same method for all concepts."""
import numpy as np
rho,nu=1.18,1.55e-5
def rotor(rpm,Rt,Rh,N,beta_t,beta_h,ax,K,lmax=99,camber=8,block=0.0,hubv=None):
    """finds mean axial speed v where blade pressure = jet dynamic + losses. beta = chord angle from rotor plane, ax = axial depth.
    K = loss coefficients of guards etc. returns v, Q, shaft power"""
    r=np.linspace(Rh,Rt,25)[:-1]; dr=r[1]-r[0]; r=r+dr/2
    w=rpm*2*np.pi/60; U=w*r
    beta=np.radians(beta_h+(beta_t-beta_h)*(r-Rh)/(Rt-Rh))
    chord=np.minimum(ax/np.sin(beta),lmax)
    A=np.pi*(Rt**2-Rh**2); g=None
    def solve(v):
        ct=np.zeros_like(r)
        for _ in range(300):
            Wt=U-ct/2; W=np.hypot(v,Wt); phi=np.arctan2(v,Wt)
            sol=N*chord/(2*np.pi*r)
            a=np.degrees(beta-phi)
            k=1/(1+0.55*sol)               # cascade interference, weakens lift slope at high solidity
            cl=np.clip(k*2*np.pi*0.8*np.radians(a+camber),-0.8,1.15)
            cd=0.05+0.0*a+0.0012*np.maximum(abs(a)-5,0)**1.8
            Fth=0.5*rho*W**2*N*chord*(cl*np.sin(phi)+cd*np.cos(phi))   # per m radius
            Fax=0.5*rho*W**2*N*chord*(cl*np.cos(phi)-cd*np.sin(phi))
            new=Fth/(2*np.pi*r*rho*v); ct=ct+0.1*(new-ct)
        dp=Fax/(2*np.pi*r)
        tip=0.90                            # tip gap loss
        pm=tip*np.sum(dp*2*np.pi*r*dr)/A
        T=np.sum(Fth*r*dr)
        return pm-0.5*rho*v**2*(1+K)- .25*rho*np.sum(ct**2*r*dr)/np.sum(r*dr)*0, T*w, ct, np.degrees(beta-phi) , cl
    lo,hi=0.3,12
    for _ in range(40):
        m=(lo+hi)/2
        if solve(m)[0]>0: lo=m
        else: hi=m
    e,P,ct,a,cl=solve(lo)
    return lo,lo*A,P,ct,a,cl
def face(v0,Rt,x=0.30,ang=8.5):
    """mean speed over the whole jet at distance x, momentum conserved, half angle of spread"""
    return v0*Rt/(Rt+x*np.tan(np.radians(ang)))
if __name__=="__main__":
    for bt,bh in((45,62),(40,60),(35,58),(30,55)):
        for rpm in (600,750,900,1050,1200):
            v,Q,P,ct,a,cl=rotor(rpm,.082,.021,9,bt,bh,.024,1.1)
            print(bt,bh,rpm,f"v0={v:.2f} Q={Q*1000:.0f}l/s P={P:.2f}W eff={(0.5*rho*v*v*2.1*Q/P):.2f} face={face(v,.082):.2f} aoa tip {a[-1]:.0f} mid {a[12]:.0f} hub {a[0]:.0f} cl {cl[12]:.2f} swirl {ct[-1]:.1f}")
