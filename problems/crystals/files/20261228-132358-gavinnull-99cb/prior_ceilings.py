"""Recompute two existing ceilings from their JSON certificates with exact fractions.

Usage: python3 prior_ceilings.py  (run from the repository root)
Only arithmetic on the stored measures; the positivity checks F >= 0 are not redone
(they are certified in 627b and 13c8 / lj-r36-fft-check).
Ceilings are printed rounded up (toward +infinity), so they remain valid upper bounds.
"""
import json
from decimal import Decimal, getcontext
from fractions import Fraction as Q

getcontext().prec = 40
FILES = "problems/crystals/files/"


def up(q, d):
    """Decimal string of q rounded up to d places."""
    n = -((-q.numerator * 10 ** d) // q.denominator)
    s = "-" if n < 0 else ""
    n = abs(n)
    return "%s%d.%0*d" % (s, n // 10 ** d, d, n % 10 ** d)


# 627b: nu = sum w_i sigma_{r_i} + (tau/4pi) 1{|x|>=R}; ceiling = lam*(A12 - 2*A6)/2
c = json.load(open(FILES + "20261226-111958-gavinnull-627b/cap_K10_r1.044.json"))
R, tau, lam, rcap = Q(c["R"]), Q(c["tau"]), Q(c["lam"]), Q(c["cap_radius"])
shells = [(Q(r), Q(w)) for r, w in c["shells"]]
A = lambda n: sum(w * r ** -n for r, w in shells) + tau * R ** (3 - n) / (n - 3)
mass = sum(w for r, w in shells if r <= rcap)
print("627b K=10: mass(|x|<=%s) = %s, K = %s" % (rcap, mass, c["K"]))
print("627b K=10: ceiling <= %s" % up(lam * (A(12) - 2 * A(6)) / 2, 15))
m14 = lam * sum(w for r, w in shells if r <= Q(14, 10))
nxt = min(r for r, w in shells if r > Q(14, 10) and w > 0)
print("627b K=10: lam*mass(|x|<=1.4) = %s = %s, next shell at %s"
      % (m14, up(m14, 6), float(nxt)))
# masses of all four 627b certificates within r <= 261/250 (hypothesis (b) with K0 = 9)
for name in ["K10_r1.044", "K12_r1.05", "K12_r1.2", "K12_r1.3"]:
    c = json.load(open(FILES + "20261226-111958-gavinnull-627b/cap_%s.json" % name))
    print("627b %s: mass(|x|<=261/250) = %s"
          % (name, sum(Q(w) for r, w in c["shells"] if Q(r) <= Q(261, 250))))

# 13c8 R36: shells + ramps rho_j on [b_j-h, b_j] (radial density 2r/h) + D 1{|x|>=R}
c = json.load(open(FILES + "20261227-031208-gavinnull-13c8/cert-R36.json"))
R, D, lam, h = Q(c["R"]), Q(c["D"]), Q(c["lam"]), Q(c["h"])
shells = list(zip(map(Q, c["radii"]), map(Q, c["weights"])))
ramps = list(zip(map(Q, c["ramp_ends"]), map(Q, c["ramp_coef"])))
def A(n):
    s = sum(w * r ** -n for r, w in shells)
    s += sum(a * (2 / h) * (b ** (2 - n) - (b - h) ** (2 - n)) / (2 - n) for b, a in ramps)
    return s + D * R ** (3 - n) / (n - 3)
A6, A12 = A(6), A(12)
supp = min([r for r, w in shells if w > 0] + [b - h for b, a in ramps if a > 0])
scale = (Decimal(A12.numerator * A6.denominator) / Decimal(A12.denominator * A6.numerator)) ** (Decimal(1) / 6)
Estar = -lam * A6 ** 2 / (2 * A12)
eta = Q(29999, 10 ** 12)  # margin used in lj-r36-fft-check
print("R36: min support = %s, scale c = %.15f, c*min support = %.15f"
      % (supp, scale, scale * Decimal(supp.numerator) / supp.denominator))
print("R36: E*/(1-eta) <= %s" % up(Estar / (1 - eta), 12))
# E(c) = lam (A12 c^-12 - 2 A6 c^-6)/2 (lj-r36-fft-check); c = 1/supp puts the support at |x| >= 1
cs = 1 / supp
Ec = lam * (A12 * cs ** -12 - 2 * A6 * cs ** -6) / 2
print("R36: c = %s, c*min support = %s, E(c)/(1-eta) <= %s" % (cs, cs * supp, up(Ec / (1 - eta), 9)))
