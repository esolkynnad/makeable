# /// script
# requires-python = ">=3.11,<3.13"
# dependencies = ["build123d>=0.8","shapely"]
# ///
"""Hand strap from TPU, two pieces. Foot inside the shell, studs and holes outside. Prints flat, foot and studs up. Worn and folded pose for pictures."""
from math import *
from build123d import *
from shapely.geometry import LineString
YB, ZW, T, W = 33.6, -172., 1.5, 20.          # back plane of the shell, wheel axis, thickness, width (slot is 23 x 2.6)
FW, FH, PL = 28., 6.5, 3.2                    # foot: width, height, distance foot to back plane
ST, PI = (50, 62), 6.                         # studs, pitch of the holes
def box(x0,x1,y0,y1,z0,z1): return Pos((x0+x1)/2,(y0+y1)/2,(z0+z1)/2)*Box(x1-x0,y1-y0,z1-z0)
def base(L):
    b=extrude(Plane.XY*Pos(L/2,0)*RectangleRounded(L,W,4),T)+box(0,8,-W/2,W/2,0,T)
    b+=box(0,T,-FW/2,FW/2,0,FH+T)
    return b+extrude(Plane.XZ.offset(-W/2)*make_face(Polyline((T,T),(T+1.2,T),(T,T+1.2),close=True)),W,dir=(0,-1,0)) 
def stud(): return Cylinder(1.9,T+.3,align=(Align.CENTER,Align.CENTER,Align.MIN))+Pos(0,0,T+.2)*Cone(1.9,3.0,1.1,align=(Align.CENTER,Align.CENTER,Align.MIN))+Pos(0,0,T+1.3)*Cone(3.0,2.2,.7,align=(Align.CENTER,Align.CENTER,Align.MIN))
s0=PL
B=base(s0+72)
for s in ST: B+=Pos(s0+s,0,T-.01)*stud()
A=base(s0+104)
for k in range(11): A-=Pos(s0+37+PI*k,0,0)*Cylinder(2.05,9)
for n,o in(("strap_b",B),("strap_a",A)):
    q=o.bounding_box(); o=Pos(-q.center().X,-q.center().Y,-q.min.Z)*o; export_stl(o,f"build/prt/{n}.stl",.03,.2); print(n,len(o.solids()),o.is_valid,[round(v,1) for v in q.size],round(o.volume*1.22/1000,1),"g")
# --- poses, in the plane of the strap: x along, y away from the shell
def pose(mid,h,f):
    c=Spline((-47,YB-PL),(-47,YB),(-36,YB+h*.8),(0,YB+h),(36,YB+h*.8),(47,YB),(47,YB-PL)) if h>5 else Polyline((-47,YB-PL),(-47,YB+.1),(-44,YB+h),(44,YB+h),(47,YB+.1),(47,YB-PL))
    P=[tuple(c@(i/240))[:2] for i in range(241)]; L=c.length; print("length between feet",round(L-2*PL,1))
    def over(a,b,end):                                                                       # upper layer, comes down to the slot behind the end of the lower one
        up,lo=[],[]
        for i in range(241):
            t=i/240
            if a<=t<=b:
                v=c%t; n=(-v.Y,v.X) if i<240 else (-(c%.999).Y,(c%.999).X); n=n if n[1]*1>0 or abs(n[1])<.5 and n[0]*P[i][0]>0 else (-n[0],-n[1]); o=(T+.05)*max(0,min(1,(end+.07-t)/.07))
                up.append((P[i][0]+n[0]*(o+T/2),P[i][1]+n[1]*(o+T/2))); lo.append((P[i][0]+n[0]*(o-T/2),P[i][1]+n[1]*(o-T/2)))
        g=LineString(up+lo[::-1]+up[:1]); from shapely.geometry import Polygon; g=Polygon(up+lo[::-1]).buffer(0); g=max(getattr(g,'geoms',[g]),key=lambda q:q.area)
        return extrude(make_face(Polyline(*list(g.exterior.coords)[:-1],close=True)),W/2,both=True)
    def band(a,b,off):
        q=LineString([P[i] for i in range(241) if a<=i/240<=b]); q=q if off==0 else q.offset_curve(off); g=q.buffer(T/2,cap_style=2); r=list(g.exterior.coords)[:-1]
        return extrude(make_face(Polyline(*r,close=True)),W/2,both=True)
    def foot(s): return box(min(s*46.2,s*(47.75+FH-.5)),max(s*46.2,s*(47.75+FH-.5)),YB-PL-T,YB-PL,-FW/2,FW/2)
    fb=(s0+72)/L; fa=1-(s0+104)/L
    fa=max(fa,.06)
    b=band(0,min(fb,.94),0)+foot(-1); a=over(fa,1,min(fb,.8))+foot(1)
    for s in ST:
        t=(s0+s)/L; p=c@t; v=c%t; n=Vector(-v.Y,v.X,0); 
        if n.Y<0: n=-n
        pl=Plane(origin=Vector(p.X,p.Y,0)+n*(T/2-T+.3),z_dir=n); b+=pl*stud(); a-=pl*Cylinder(2.05,12)
    place=Pos(0,0,ZW-5)*Rot(0,45,0)
    for k,o in(("a",a),("b",b)):
        o=place*o; yield k,(Pos(0,30.2,-102)*Rot(180,0,0)*Pos(0,-30.2,102)*o if f else o)
for k,o in pose(0,30,False): print("worn",k,len(o.solids()),o.is_valid); export_step(o,f"parts/strap_{dict(a=1,b=2)[k]}.step"); export_stl(o,f"build/stl/strap_{k}.stl",.05,.25)
for k,o in pose(0,.9,True): print("folded",k,len(o.solids())); export_stl(o,f"build/fold/strap_{k}.stl",.05,.25)
