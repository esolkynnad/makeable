"""uv run --no-project --python 3.12 --with build123d python mass.py .. after both design.py files have run
Same mass model for both: 1.8 mm walls solid, the rest 15 % infill, PETG 1.27 g/cm3. Steel 7.85. Lewis bending at the first gear pair with 100 N on the knob."""
import sys,glob,os;from build123d import import_step
for n in ("without","with"):
    s=v=st=0;np_=nb=0
    for f in glob.glob(f"{sys.argv[1]}/{n}/parts/*.step"):
        b=os.path.basename(f);p=import_step(f);V=p.volume/1000
        if b.split("_")[0] in ("bearing","screw","nut","locknut","thin","pin","rod","washer"):st+=V*7.85;nb+=1;continue
        w=min(V,p.area/100*.18);v+=V;s+=(w+.15*(V-w))*1.27;np_+=1
    print(f"{n}: {np_} printed {v:.0f} cm3, solid {v*1.27:.0f} g, as printed {s:.0f} g, bought {nb} parts {st:.0f} g, in the hand {s+st:.0f} g")
L=lambda F,R,r,b,m,Y:F*R/r/(b*m*Y)
print("tooth root at 100 N on the knob: without",round(L(100,50,30.5,9,1,.303)),"MPa, with",round(L(100,46,47.5,8,1.25,.314)),"MPa")
