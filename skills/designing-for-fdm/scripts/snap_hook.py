# /// script
# requires-python = ">=3.11,<3.14"
# dependencies = ["numpy", "scipy", "gmsh", "scikit-fem"]
# ///
"""Snap hook: 2D FEM (plane stress) with the notch effect at the root. Units N, mm, MPa.
The hook stands upright on a plate (printed upright). Outside, the plate falls away at 45 degrees.
uv run snap_hook.py [--length 14.8 --root 1.8 ...]   help: --help"""
import argparse, numpy as np, gmsh
from skfem import *
from skfem.models.elasticity import linear_elasticity
from skfem.helpers import grad
p=argparse.ArgumentParser(formatter_class=argparse.ArgumentDefaultsHelpFormatter)
A=lambda n,d,h,t=float: p.add_argument("--"+n,type=t,default=d,help=h)
A("length",14.8,"plate surface to tip of the nose"); A("plate",2.7,"plate thickness"); A("width",6,"hook width")
A("root",1.8,"thickness at the root"); A("tip",1.0,"thickness at the nose"); A("snap",.5,"deflection while snapping")
A("gap",.25,"air between hook and wall, per side"); A("r_outer",1.5,"outer root radius (0 = sharp)"); A("r_inner",1.5,"inner root radius, above 0")
A("count",6,"number of hooks",int); A("ramp_in",20,"insertion ramp in degrees"); A("ramp_out",45,"release ramp in degrees"); A("friction",.3,"friction coefficient")
A("tol",.15,"extra deflection in the worst case"); A("rest",0,"deflection left when closed (sustained load)")
A("modulus",1711,"Young's modulus, default PETG"); A("strength",19,"strength across the layers, default PETG"); A("nu",.38,"Poisson ratio")
A("curve",0,"outer radius of a hook that is curved in section, 0 = straight"); A("mesh",.06,"mesh size at the root")
a=p.parse_args(); K=a.plate; R=30.; ZN=K+a.length; hb=a.snap+a.gap; E,NU=a.modulus,a.nu
def build_mesh():
    gmsh.initialize(); gmsh.option.setNumber("General.Terminal",0); g=gmsh.model.geo; h=a.mesh
    P=lambda x,z,s=.25: g.addPoint(x,z,0,s)
    ru=R-a.root; tl=.41421*a.r_outer; zt=ZN+(hb+.2)/np.tan(np.radians(30)); L=[]
    first=q=P(R-8,0)
    def line(n):
        nonlocal q; L.append(g.addLine(q,n)); q=n
    def arc(c,n):
        nonlocal q; L.append(g.addCircleArc(q,c,n)); q=n
    line(P(R+K,0))
    if a.r_outer>0:
        line(P(R+tl/2**.5,K-tl/2**.5,h)); arc(P(R+a.r_outer,K+tl),P(R,K+tl,h))
    else: line(P(R,K,h))
    for x,z,s in((R,ZN-hb,.25),(R+hb,ZN,.1),(R-.2,zt,.25),(R-a.tip,zt,.25),(R-a.tip,ZN,.25),(ru,K+a.r_inner,h)): line(P(x,z,s))
    arc(P(ru-a.r_inner,K+a.r_inner),P(ru-a.r_inner,K,h)); line(P(R-8,K)); L.append(g.addLine(q,first))
    g.addPlaneSurface([g.addCurveLoop(L)]); g.synchronize(); gmsh.model.mesh.generate(2)
    tg,co,_=gmsh.model.mesh.getNodes(); co=co.reshape(-1,3)[:,:2]
    tr=gmsh.model.mesh.getElementsByType(2)[1].reshape(-1,3).astype(int); gmsh.finalize()
    i=np.zeros(int(tg.max())+1,int); i[tg.astype(int)]=np.arange(len(tg)); tr=i[tr]
    u=np.unique(tr); m=np.zeros(len(co),int); m[u]=np.arange(len(u))
    return MeshTri(np.ascontiguousarray(co[u].T),np.ascontiguousarray(m[tr].T))
m=build_mesh(); B=Basis(m,ElementVector(ElementTriP2()))
M=linear_elasticity(E*NU/(1-NU**2),E/2/(1+NU)).assemble(B)
n=np.argmin(np.hypot(m.p[0]-R-hb,m.p[1]-ZN)); dx,dz=B.nodal_dofs[:,n]; D=B.get_dofs(lambda x:x[1]<1e-9).all()
U=[]
for d in(dx,dz):
    f=np.zeros(B.N); f[d]=1; U.append(solve(*condense(M,f,D=D)))
def curve_factor():        # surcharge for hooks curved in section (edge distance curved/flat)
    if a.curve<=0: return 1.
    r=np.linspace(a.curve-a.root,a.curve,201); w=np.linspace(-1,1,401)*np.arcsin(a.width/2/a.curve)
    X,W=np.meshgrid(r,w,indexing="ij"); x=X*np.cos(W); xs=(x*X).sum()/X.sum(); return max(a.curve-xs,xs-x.min())/(a.root/2)
C=curve_factor(); q=lambda w:(a.friction+np.tan(np.radians(w)))/(1-a.friction*np.tan(np.radians(w)))
X=B.global_coordinates().value; ok=(X[1]>.45*K)&(X[1]<K+.55*a.length); force={}; sig=0
for name,ax,w in(("in",-1,a.ramp_in),("out",1,a.ramp_out)):
    u=-U[0]+ax*q(w)*U[1]; g=grad(B.interpolate(u))
    s=np.where(ok,E/(1-NU**2)*(g[1,1]+NU*g[0,0]),-1e9).max()/-u[dx]*C
    sig=max(sig,s); force[name]=a.count*a.width/-u[dx]*q(w)      # per mm of deflection
def row(t,d,target):
    s=sig*d; sf=a.strength/s
    print(f"{t:22} deflection={d:.2f} mm  stress={s:5.1f} MPa  strain={100*s/E:.2f} %  safety={sf:.2f} (target {target}) {'OK' if sf>=target else 'TOO LOW'}")
row("normal",a.snap,2); row("worst case",a.snap+a.tol,1.5)
if a.rest>0: row("sustained, closed",a.rest,3)
print(f"Push in about {force['in']*a.snap:.0f} N, release about {force['out']*a.snap:.0f} N (all {a.count} hooks)")
if a.r_outer==0: print("Warning: sharp edge, the stress depends on the mesh and is rather higher.")
