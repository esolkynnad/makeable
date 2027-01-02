"""Same mass model for both fans: 1.6 mm of every wall solid, the rest 15 % filled, PETG 1.27 g/cm3, steel 7.85. Plus size and number of parts."""
import sys,glob,os,re
from build123d import import_step,Compound
steel=re.compile(r"^(kauf|screw|nut|bearing|pin|shaft|magnet)|_(screw|nut|pin|washer_steel)(_\d+)?\.step$")
for d in sys.argv[1:]:
    v=s=st=0;n=b=0;lo=[1e9]*3;hi=[-1e9]*3
    for f in sorted(glob.glob(d+"/*.step")):
        p=import_step(f);V=p.volume/1000;q=p.bounding_box();lo=[min(a,x) for a,x in zip(lo,q.min)];hi=[max(a,x) for a,x in zip(hi,q.max)]
        if steel.search(os.path.basename(f)): st+=V*7.85;b+=1;continue
        w=min(V,p.area/100*.16);v+=V;s+=(w+.15*(V-w))*1.27;n+=1
    print(d,f"{n} own, {b} bought | printed {v:.0f} cm3, solid {v*1.27:.0f} g, as printed {s:.0f} g, bought {st:.0f} g | {[round(b-a) for a,b in zip(lo,hi)]} mm",flush=True)
