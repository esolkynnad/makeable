"""Shared formulas. SI units inside, mm outside. Every concept uses these.
Width of the stream = where it still has half its speed. Full speed reaches a narrower core."""
from math import pi, sqrt
RHO, X, PETG = 1.17, 0.30, 1270          # air at 30 C, distance to the face, kg/m3
def at_face(v, dj, core):                # speed on the axis after 30 cm; core = length of the undisturbed core in jet diameters
    return v*min(1, core*dj/X)
def rotor(D, hub, v, rpm, sol, sigma, cd, zeta, drag_mNm):
    """Shaft power of a rotor that makes a jet of area sigma*disc with speed v. sigma 0.5 free rotor, 1 long duct."""
    R, rh = D/2, hub/2
    A = pi*(R*R-rh*rh); Aj = sigma*A; Q = Aj*v; w = rpm*2*pi/60
    jet = .5*RHO*Aj*v**3*1.20                                   # 20 % for uneven flow and tip losses, induced factor of small rotors
    guard = zeta*.5*RHO*(sigma*v)**2*Q                         # both guards sit where air has the speed sigma*v
    head = (jet+guard)/(RHO*Q)
    vt = head/(w*.7*R); swirl = .5*RHO*Q*vt**2
    bc = sol*pi*R                                              # blades x chord
    prof = RHO*bc*cd*w**3*R**4/8
    cl = (RHO*Q*v+zeta*.5*RHO*(sigma*v)**2*A)/(RHO*bc*w**2*R**3/6)
    bear = drag_mNm/1000*w
    return dict(P=jet+guard+swirl+prof+bear, jet=jet, guard=guard, swirl=swirl, prof=prof, bear=bear, cl=cl, tip=w*R,
                dj=2*sqrt(Aj/pi), Re=.75*w*R*bc/5/1.6e-5, torque=(jet+guard+swirl+prof+bear)/w,
                fm=(RHO*Aj*v*v)**1.5/sqrt(2*RHO*pi*R*R)/(jet+swirl+prof))
def wrist(P, rpm, r, h):                 # largest moment at the holding fist: crank force x (distance fist to crank axis + crank radius)
    return P/(rpm*2*pi/60)/r*(h+r)
# zeta .34: two guards with 0.45 together in straight flow; the rear one sits in the flared inlet (area x 1.4), so its half counts only about half.
