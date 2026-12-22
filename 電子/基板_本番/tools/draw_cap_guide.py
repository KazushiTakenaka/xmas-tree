"""手はんだの電解コンデンサ C1・C19 の位置と向きを示す図を .brd から描く。
使い方: python tools/draw_cap_guide.py E001_クリスマスツリー制御基板.brd 実装図_電解コンデンサ.png
"""
import math
import sys
import xml.etree.ElementTree as ET

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, Circle, FancyBboxPatch

plt.rcParams["font.family"] = "BIZ UDGothic"

brd, out = sys.argv[1], sys.argv[2]
root = ET.parse(brd).getroot()
pkgs = {}
for lib in root.iter("library"):
    for p in lib.iter("package"):
        pkgs[(lib.get("name"), p.get("name"))] = p


def tf(x, y, ex, ey, rot):
    mirror = rot.startswith("M")
    ang = float(rot.lstrip("MSR") or 0)
    if mirror:
        x = -x
    a = math.radians(ang)
    return ex + x * math.cos(a) - y * math.sin(a), ey + x * math.sin(a) + y * math.cos(a)


fig, ax = plt.subplots(figsize=(12, 10.5), dpi=130)
ax.set_facecolor("white")
# 基板外形
ax.add_patch(Rectangle((0, 0), 62, 50, fc="#1f6b3a", ec="black", lw=2))
for hx, hy in [(4, 4), (58, 4), (4, 46), (58, 46)]:
    ax.add_patch(Circle((hx, hy), 1.6, fc="white", ec="#c9a227", lw=2))

HAND = {"J1", "J2", "J4", "J5", "J7", "SW1", "SW2", "U4", "U5"}
CAPS = {"C1": ("100uF", "#ff8c00"), "C19": ("470uF", "#00b7ff")}

for e in root.iter("element"):
    name = e.get("name")
    ex, ey, rot = float(e.get("x")), float(e.get("y")), e.get("rot", "R0")
    pkg = pkgs.get((e.get("library"), e.get("package")))
    if pkg is None:
        continue
    cap = name in CAPS
    col = CAPS[name][1] if cap else ("#e8d08a" if name in HAND else "#b8b8b8")
    for s in pkg.iter("smd"):
        x, y = tf(float(s.get("x")), float(s.get("y")), ex, ey, rot)
        w, h = float(s.get("dx")), float(s.get("dy"))
        a = float((s.get("rot") or "R0").lstrip("R")) + float(rot.lstrip("MSR") or 0)
        if round(a) % 180 == 90:
            w, h = h, w
        ax.add_patch(Rectangle((x - w / 2, y - h / 2), w, h, fc=col, ec="none", alpha=0.6))
    for p in pkg.iter("pad"):
        x, y = tf(float(p.get("x")), float(p.get("y")), ex, ey, rot)
        d = float(p.get("diameter") or 1.6)
        lw = 3 if cap else 0.8
        if p.get("shape") == "square":
            ax.add_patch(Rectangle((x - d / 2, y - d / 2), d, d, fc=col, ec="white", lw=lw))
        else:
            ax.add_patch(Circle((x, y), d / 2, fc=col, ec="white", lw=lw))
        ax.add_patch(Circle((x, y), float(p.get("drill")) / 2, fc="black"))
    if cap:
        val, c = CAPS[name]
        ax.add_patch(Circle((ex, ey), 4.1, fc=c, ec="white", lw=3, alpha=0.35))
        # − 側の帯
        ax.add_patch(Rectangle((ex + 2.6, ey - 3.2), 1.0, 6.4, fc="white", alpha=0.8))
        ax.text(ex - 1.75, ey + 2.2, "+", color="white", fontsize=26, ha="center", va="center", weight="bold")
        ax.text(ex + 1.75, ey + 2.2, "−", color="white", fontsize=26, ha="center", va="center", weight="bold")
        ax.text(ex, ey - 2.4, f"{name} {val}", color="black", fontsize=13, ha="center", va="center", weight="bold",
                bbox=dict(boxstyle="round,pad=0.2", fc=c, ec="black"))
    elif name in HAND or name.startswith("J"):
        ax.text(ex, ey, name, color="black", fontsize=10, ha="center", va="center", weight="bold",
                bbox=dict(boxstyle="round,pad=0.15", fc="white", ec="none", alpha=0.8))

ax.text(31.5, -1.2, "J1 BAT 9V", ha="center", va="top", fontsize=11)
ax.text(41.5, -1.2, "J5 LED", ha="center", va="top", fontsize=11)
ax.text(23.0, -1.2, "J2 SW", ha="center", va="top", fontsize=11)

ax.set_xlim(-2, 64)
ax.set_ylim(-4, 52)
ax.set_aspect("equal")
ax.axis("off")
ax.set_title("E001 Rev5 手はんだの電解コンデンサ（表面から見た図）\n"
             "四角いパッド・「+」側 = 長い足（＋）／ 白い帯（−）は右側", fontsize=15)
fig.text(0.5, 0.0, linespacing=1.8, s=
         "C1 = 100uF 50V（φ8×11.5、背が高い）… J1（電池）の上　　C19 = 470uF 16V（φ8×9、背が低い）… J5（LED）の上\n"
         "黄色 = ほかの手はんだ部品、灰色 = JLCPCB 実装済み",
         ha="center", fontsize=12)
fig.savefig(out, bbox_inches="tight")
print("saved", out)
