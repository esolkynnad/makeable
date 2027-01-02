"""Both fans with the same formulas (air.py): what the crank needs for the same breeze, and at the crank speed each design asks for. Ranges: 80 % of the results when the uncertain values vary."""
import random,statistics
from air import rotor
from math import pi
random.seed(1);N=4000
FANS={"without":dict(D=.148,hub=.028,sol=5*.035/(pi*.074),ratio=(47/13)**2,eta=(.65,.85),r=.045,arm=.178,crank=100,drag=(.03,.25)),
      "with":dict(D=.1656,hub=.024,sol=5*.027/(pi*.0828),ratio=10.67,eta=(.80,.93),r=.040,arm=.056,crank=85,drag=(.02,.18))}
def q(a): a=sorted(a);return f"{a[len(a)//10]:.2f} to {a[-len(a)//10]:.2f} (middle {a[len(a)//2]:.2f})"
for n,f in FANS.items():
    sol=f["sol"] or .36;out={"same breeze":[], "force same breeze":[],"own speed v":[],"own speed W":[],"own N":[],"wrist same breeze":[],"rpm":[],"width":[]}
    for _ in range(N):
        u=lambda a,b:random.uniform(a,b);cd,sg,et,dr,ze,cl=u(.04,.075),u(.85,1),u(*f["eta"]),u(*f["drag"]),u(.3,.6),u(.5,.8)
        def at(v):                                                       # crank speed at which these blades, at lift cl, give the speed v
            lo,hi=5,600
            for _ in range(40):
                m=(lo+hi)/2;c=rotor(f["D"],f["hub"],v,m*f["ratio"],sol,sg,cd,ze,dr)
                lo,hi=(m,hi) if c["cl"]>cl else (lo,m)
            return hi,rotor(f["D"],f["hub"],v,hi*f["ratio"],sol,sg,cd,ze,dr)
        k,c=at(2.);P=c["P"]/et;out["same breeze"].append(P);out["force same breeze"].append(P/(k*2*pi/60)/f["r"]);out["wrist same breeze"].append(P/(k*2*pi/60)/f["r"]*f["arm"]);out["rpm"].append(k);out["width"].append(c["dj"]*1000)
        v=2*f["crank"]/k;c=rotor(f["D"],f["hub"],v,f["crank"]*f["ratio"],sol,sg,cd,ze,dr);P=c["P"]/et;out["own speed v"].append(v);out["own speed W"].append(P);out["own N"].append(P/(f["crank"]*2*pi/60)/f["r"])
    print(n);[print("  ",a,q(b)) for a,b in out.items()]
