"""Digitize Micromachines 14 (2023) 1844, Figs. 4-7 (MDPI HTML images g004-g007.png).
Usage: python -I digitize_check.py DIR   (DIR contains micromachines-14-01844-g00{4,5,6,7}.png from
https://mdpi-res.com/micromachines/micromachines-14-01844/article_deploy/html/images/)
Axis calibration: tick-mark pixel rows/cols found from inward ticks on each frame (full-resolution images).
Markers: colour mask -> binary erosion (KxK) to remove connecting lines -> blob centroids."""
import sys, os, numpy as np
from PIL import Image
from scipy import ndimage as ndi
D = sys.argv[1]
TS = [303, 333, 363, 393, 423, 453, 483]
# name: (file, L, R, T, B, ytick_px, ytick_val, xtick_px, xtick_val, K[, legend box x0,x1,y0,y1 excluded])
PANELS = {
 "4a_sigma": ("g004", 318, 2054, 50, 1375, [491, 743.5, 997, 1250.5], [800, 600, 400, 200], [400, 815, 1228.5, 1642], 13),
 "4b_S":     ("g004", 2447, 4228, 48, 1357, [225.5, 453, 679.5, 907, 1131.5], [0, -50, -100, -150, -200], [2529, 2955, 3380, 3805], 13, (2470, 3360, 60, 520)),
 "5b_PF":    ("g005", 2112, 3665, 20, 1208, [125.5, 396.5, 667.5, 938.5], [2.0, 1.5, 1.0, 0.5], [2184.5, 2555.5, 2926.5, 3296.5], 9),
 "6a_sigma": ("g006", 277, 1995, 60, 1371, [60, 496, 934.5], [600, 400, 200], [356.5, 766.5, 1177, 1587], 13),
 "6b_S":     ("g006", 2401, 4158, 43, 1392, [266.5, 548, 830.5, 1112], [0, -50, -100, -150], [2480.5, 2901, 3321.5, 3740], 13, (2730, 3630, 315, 960)),
 "7b_PF":    ("g007", 2455, 4298, 87, 1441, [317.5, 550.5, 783.5, 1016, 1249], [1.2, 0.9, 0.6, 0.3, 0.0], [2539.5, 2979, 3419.5, 3859], 13),
}
XV = [300, 350, 400, 450]
def masks(im):
    r, g, b = im[..., 0], im[..., 1], im[..., 2]
    return {"black": im.max(2) < 80, "red": (r > 180) & (g < 90) & (b < 90),
            "blue": (b > 180) & (r < 90) & (g < 90),
            "teal": (g > 90) & (b > 90) & (r < 80) & (abs(g - b) < 60) & (g < 200)}
def digitize(name):
    f, L, R, T, B, yp, yv, xp, K = PANELS[name][:9]
    im = np.asarray(Image.open(os.path.join(D, f"micromachines-14-01844-{f}.png")).convert("RGB")).astype(int)
    ay, by = np.polyfit(yp, yv, 1); ax, bx = np.polyfit(xp, XV, 1)
    sub = np.zeros(im.shape[:2], bool); sub[T + 12:B - 12, L + 12:R - 12] = True
    if len(PANELS[name]) > 9:
        x0, x1, y0, y1 = PANELS[name][9]; sub[y0:y1, x0:x1] = False
    out = {}
    for c, m in masks(im).items():
        lab, n = ndi.label(ndi.binary_erosion(m & sub, structure=np.ones((K, K))))
        for i in range(1, n + 1):
            ys, xs = np.where(lab == i)
            if len(ys) < 12: continue
            t = ax * xs.mean() + bx
            near = [T0 for T0 in TS if abs(t - T0) < 2.0]   # data columns only (legend/text excluded)
            if near: out.setdefault(c, {})[near[0]] = ay * ys.mean() + by
    return out, abs(ay)
res = {k: digitize(k) for k in PANELS}
for k, (d, px) in res.items():
    print(f"== {k}  (1 px = {px:.4g} units)")
    for c in d:
        print(f"  {c:5s} " + "  ".join(f"{T0}:{d[c][T0]:.4g}" if T0 in d[c] else f"{T0}:--" for T0 in TS))
p5, p7 = res["5b_PF"][0], res["7b_PF"][0]
print("\nNominal match: Fig5b red (Mg3.55Bi1.27Sb0.7Te0.03) / Fig7b black (same label)")
for T0 in (303, 423, 483):
    print(f"  {T0} K: {p5['red'][T0]:.4f} / {p7['black'][T0]:.4f} = {p5['red'][T0]/p7['black'][T0]:.3f}")
for pad in (10, 20):   # +-pad px half-width on each reading
    e5, e7 = pad * res["5b_PF"][1], pad * res["7b_PF"][1]
    hi303 = (p5['red'][303] + e5) / (p7['black'][303] - e7); lo423 = (p5['red'][423] - e5) / (p7['black'][423] + e7)
    print(f"  +-{pad}px: max ratio@303 = {hi303:.3f}, min ratio@423 = {lo423:.3f}, disjoint = {hi303 < lo423}")
print("\nSame marker: Fig5b black (Mg3.45...) / Fig7b black (Mg3.55...)")
print("  " + "  ".join(f"{T0}:{p5['black'][T0]/p7['black'][T0]:.4f}" for T0 in TS if T0 in p5['black'] and T0 in p7['black']))
s4, S4, s6, S6 = (res[k][0] for k in ("4a_sigma", "4b_S", "6a_sigma", "6b_S"))
print("\nFig4a black / Fig6a black sigma: " + "  ".join(f"{T0}:{s4['black'][T0]/s6['black'][T0]:.4f}" for T0 in TS if T0 in s4['black'] and T0 in s6['black']))
print("Fig4b black - Fig6b black S (uV/K): " + "  ".join(f"{T0}:{S4['black'][T0]-S6['black'][T0]:+.2f}" for T0 in TS if T0 in S4['black'] and T0 in S6['black']))
print("\nPF = sigma[S/cm]*S[uV/K]^2*1e-7 (mW m^-1 K^-2) at 423 K vs drawn PF:")
for lab, sg, sb, pf in (("Fig4 red  vs 5b red", s4['red'], S4['red'], p5['red']),
                        ("Fig4 black vs 5b black", s4['black'], S4['black'], p5['black']),
                        ("Fig6 black vs 7b black", s6['black'], S6['black'], p7['black'])):
    print(f"  {lab}: {sg[423]:.1f} * {abs(sb[423]):.1f}^2 * 1e-7 = {sg[423]*sb[423]**2*1e-7:.4f}  drawn {pf[423]:.4f}")