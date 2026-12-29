"""Exact checks behind the method-gap survey (sympy; runs in seconds).

V(r) = r^-12 - 2 r^-6, f(t) = V(sqrt(t)) = t^-6 - 2 t^-3 (t = r^2).
1. f is not completely monotone (CM), and no constant shift f + c is CM.
2. Bernstein-type split f(t) = int_0^oo mu(s) e^{-s t} ds, mu(s) = s^5/120 - s^2,
   mu changes sign once at s0 = 120^(1/3); attractive CM part B has B(0) = 20.
3. V(r) < 0 for r > 2^(-1/6): no finite-range minorant W <= V exists.
   V_m(r) = r^-2m - 2 r^-m >= V(r) for m >= 6: steeper potentials lie above LJ.
   Goel family r^-(bs) - b r^-s: above LJ for b = 3/2, s = 12; crosses LJ for b = 3, s = 24.
   Well {V_m <= -1 + eps} = [(1+sqrt eps)^(-1/m), (1-sqrt eps)^(-1/m)].
"""
import sympy as sp

t, s, r, eps = sp.symbols("t s r epsilon", positive=True)
f = t**-6 - 2 * t**-3

print("1. complete monotonicity")
print("   f(2) =", f.subs(t, 2), "(< 0, but a CM function is >= 0)")
fp = sp.factor(sp.diff(f, t))
print("   f'(t) =", fp, "; f'(2) =", fp.subs(t, 2), "(> 0 for t > 1, CM needs f' <= 0)")

print("2. Bernstein split")
mu = s**5 / 120 - s**2
lap = sp.integrate(mu * sp.exp(-s * t), (s, 0, sp.oo))
print("   int mu e^{-st} ds - f =", sp.simplify(lap - f))
s0 = sp.Integer(120) ** sp.Rational(1, 3)
print("   mu(s0) =", sp.simplify(mu.subs(s, s0)), "; s0 =", s0, "=", sp.N(s0, 12))
B0 = sp.integrate(-mu, (s, 0, s0))
print("   B(0) = int_0^s0 (s^2 - s^5/120) ds =", sp.nsimplify(sp.simplify(B0)))

print("3. minorants and well widths")
V = r**-12 - 2 * r**-6
print("   V(r) * r^12 =", sp.expand(V * r**12), "; zero at r =", sp.N(2 ** sp.Rational(-1, 6), 12))
# V_m >= V_6: with x = r^-6, y = r^-m = x^(m/6), q(u) = u^2 - 2u is increasing on [1,oo) and
# decreasing on (0,1]; y >= x >= 1 for r <= 1 and 0 < y <= x < 1 for r > 1. Spot check:
for m in (6, 8, 12, 24):
    Vm = r ** (-2 * m) - 2 * r ** (-m)
    pts = [sp.Rational(k, 100) for k in range(60, 301, 7)]
    ok = all((Vm - V).subs(r, p) >= 0 for p in pts)
    lo = (1 + sp.sqrt(sp.Rational(1, 10))) ** sp.Rational(-1, m)
    hi = (1 - sp.sqrt(sp.Rational(1, 10))) ** sp.Rational(-1, m)
    print(f"   m={m:2d}: V_m''(1)={2*m*m:4d}, V_m>=V on 35 rational points: {ok}, "
          f"well(eps=0.1)=[{sp.N(lo, 8)}, {sp.N(hi, 8)}] width {sp.N(hi - lo, 6)}")
# Goel family W = r^-(b s) - b r^-s: b = 3/2, s = 12 also lies above LJ; b = 3, s = 24 crosses it
x = sp.symbols("x", positive=True)  # x = r^-6
d = sp.expand(x**3 - sp.Rational(3, 2) * x**2 - (x**2 - 2 * x))
print("   b=3/2,s=12: W - V =", d, "=", sp.factor(d), "; x[(x-5/4)^2+7/16] - (W-V) =",
      sp.expand(x * ((x - sp.Rational(5, 4))**2 + sp.Rational(7, 16)) - d))
W = r**-72 - 3 * r**-24
print("   b=3,s=24: (W-V)(1) =", (W - V).subs(r, 1), "; (W-V)(2) =", sp.N((W - V).subs(r, 2), 8))

print("4. Theil-type hypotheses (as restated in arXiv:1907.06105 sec. 1.4) at unit energy scale")
V2 = sp.diff(V, r, 2)
rz = sp.solve(sp.Eq(V2 * r**14, 0), r)
print("   V''(r) = 0 at r =", rz, "=", [sp.N(x, 10) for x in rz], "-> (i) V''>=1 on (1-a,1+a) needs a < 0.1088")
a = sp.symbols("a", positive=True)
astar = sp.nsolve(V.subs(r, 1 + a) + a, a, 0.33)
print("   (ii) V >= -a on [1+a,4/3] (V increasing for r>1) needs a >=", sp.N(astar, 10))
print("   V(1.1) =", sp.N(V.subs(r, sp.Rational(11, 10)), 8), "; V(4/3) =", sp.N(V.subs(r, sp.Rational(4, 3)), 8))

print("5. decay conditions on V'' (not finite range)")
c, lam = sp.symbols("c lambda", positive=True)
V2s = c * lam**2 * V2.subs(r, lam * r)  # second derivative of the rescaled c V(lambda r)
print("   Flatley-Theil (2.8) |V''| <= a r^-10 for r >= sqrt(7/2): lim r^10 |(cV(lam r))''| =",
      sp.limit(-r**10 * V2s, r, sp.oo), "-> fails for every a > 0, c > 0, lambda > 0")
g = -r**7 * V2  # = 84/r - 156/r^7 > 0 for r > 1.1087
rm = sp.solve(sp.diff(g, r), r)
gm = sp.nsimplify(sp.simplify(g.subs(r, rm[0])))
print("   Theil (iv) |V''| <= a r^-7 for r > 4/3 (unit scale): sup r^7|V''| at r =", rm, "value",
      gm, "=", sp.N(gm, 10), "; r^7|V''| -> ", sp.limit(g, r, sp.oo), "as r -> oo")
