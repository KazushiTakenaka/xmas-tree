"""手はんだの U4（FT231XS、SSOP-20）の位置と 1 番ピンの向きを示す図を .brd から描く。
使い方: python tools/draw_u4_guide.py E001_クリスマスツリー制御基板.brd 実装図_U4.png
"""
import math
import sys
import xml.etree.ElementTree as ET

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, Circle, Polygon

plt.rcParams["font.family"] = "BIZ UDGothic"

brd, out = sys.argv[1], sys.argv[2]
root = ET.parse(brd).getroot()
pkgs = {}
for lib in root.iter("library"):
    for p in lib.iter("package"):
        pkgs[(lib.get("name"), p.get("name"))] = p
TARGET = "U4"


def tf(x, y, ex, ey, rot):
    ang = float(rot.lstrip("MSR") or 0)
    if rot.startswith("M"):
        x = -x
    a = math.radians(ang)
    return ex + x * math.cos(a) - y * math.sin(a), ey + x * math.sin(a) + y * math.cos(a)


def draw_board(ax, zoom):
    ax.add_patch(Rectangle((0, 0), 62, 50, fc="#1f6b3a", ec="black", lw=2))
    for hx, hy in [(4, 4), (58, 4), (4, 46), (58, 46)]:
        ax.add_patch(Circle((hx, hy), 1.6, fc="white", ec="#c9a227", lw=2))
    for e in root.iter("element"):
        name = e.get("name")
        ex, ey, rot = float(e.get("x")), float(e.get("y")), e.get("rot", "R0")
        pkg = pkgs.get((e.get("library"), e.get("package")))
        if pkg is None:
            continue
        tgt = name == TARGET
        col = "#ffb000" if tgt else "#b8b8b8"
        ang = float(rot.lstrip("MSR") or 0)
        for s in pkg.iter("smd"):
            x, y = tf(float(s.get("x")), float(s.get("y")), ex, ey, rot)
            w, h = float(s.get("dx")), float(s.get("dy"))
            a = float((s.get("rot") or "R0").lstrip("R")) + ang
            if round(a) % 180 == 90:
                w, h = h, w
            ax.add_patch(Rectangle((x - w / 2, y - h / 2), w, h, fc=col, ec="none", alpha=1 if tgt else 0.6))
            if tgt and zoom:
                n = int(s.get("name"))
                # パッドの外側に番号
                dx = -1.25 if x < ex else 1.25
                ax.text(x + dx, y, str(n), ha="center", va="center", fontsize=11,
                        color="#ff3030" if n == 1 else "white", weight="bold")
        for p in pkg.iter("pad"):
            x, y = tf(float(p.get("x")), float(p.get("y")), ex, ey, rot)
            d = float(p.get("diameter") or 1.6)
            if p.get("shape") == "square":
                ax.add_patch(Rectangle((x - d / 2, y - d / 2), d, d, fc=col, ec="none"))
            else:
                ax.add_patch(Circle((x, y), d / 2, fc=col, ec="none"))
            ax.add_patch(Circle((x, y), float(p.get("drill")) / 2, fc="black"))
        if zoom and not tgt and 38 < ex < 58 and 30 < ey < 50:
            ax.text(ex, ey + 0.9, name, ha="center", va="bottom", fontsize=8, color="white")
        if tgt:
            # 基板のシルクの 1 番の丸
            for c in pkg.iter("circle"):
                if c.get("layer") == "21":
                    cx, cy = tf(float(c.get("x")), float(c.get("y")), ex, ey, rot)
                    ax.add_patch(Circle((cx, cy), float(c.get("radius")) + 0.05, fc="none", ec="white", lw=2.5))
                    if zoom:
                        ax.annotate("基板の白い丸（1 番の印）\nIC の丸いくぼみをここに", (cx, cy), (cx - 3.2, cy + 3.8), color="white",
                                    fontsize=11, ha="center",
                                    arrowprops=dict(arrowstyle="->", color="white", lw=1.5))
            if zoom:
                # IC 本体（半透明）と、IC の 1 番の印（くぼみ）
                corners = [tf(x, y, ex, ey, rot) for x, y in
                           [(-4.33, -1.955), (4.33, -1.955), (4.33, 1.955), (-4.33, 1.955)]]
                ax.add_patch(Polygon(corners, fc="none", ec="white", lw=1.2, ls="--"))
                ax.text(ex, ey, "IC 本体の位置", ha="center", va="center", fontsize=10,
                        color="white", rotation=90)
                p1 = tf(-2.8575, -2.7, ex, ey, rot)
                ax.annotate("1 番ピン", p1, (p1[0] - 2.6, p1[1] - 1.6), color="#ff5050", fontsize=13,
                            weight="bold", ha="right", va="center",
                            arrowprops=dict(arrowstyle="->", color="#ff5050", lw=2))
            else:
                ax.add_patch(Rectangle((ex - 3.2, ey - 5.6), 6.4, 11.2, fc="none", ec="#ff3030", lw=2.5))
                ax.text(ex - 3.8, ey, "U4", ha="right", va="center", color="#ff3030", fontsize=14, weight="bold")


fig, (a1, a2) = plt.subplots(1, 2, figsize=(16, 9), dpi=130, gridspec_kw=dict(width_ratios=[1, 1.15]))
draw_board(a1, False)
a1.set_xlim(-1, 63); a1.set_ylim(-4, 51)
a1.text(31.5, -1.2, "下の辺: J2 SW ・ J1 BAT ・ J5 LED", ha="center", va="top", fontsize=11)
a1.text(62.5, 27, "USB-C →", ha="left", va="center", fontsize=11)
a1.set_title("基板全体（表面から）。赤い枠が U4", fontsize=13)
draw_board(a2, True)
a2.set_xlim(38, 58); a2.set_ylim(31, 48.5)
a2.set_title("U4 の拡大（表面から）", fontsize=13)
for a in (a1, a2):
    a.set_aspect("equal"); a.axis("off")
fig.suptitle("E001 Rev5 手はんだの U4（FT231XS、SSOP-20・0.635mm ピッチ）", fontsize=16)
fig.text(0.5, 0.02, linespacing=1.8, ha="center", fontsize=12, s=
         "IC の 1 番の印（丸いくぼみ）を、基板の白い丸のある左上に合わせる。IC は縦向きで、1〜10 番が左の列（上から下）、11〜20 番が右の列（下から上）\n"
         "1 か所だけ先に留めて位置を確かめてから、残りをはんだ付けする。ブリッジはフラックスと吸い取り線で取る。付けたら FT_PROG で自己給電（0mA）に書き換える")
fig.savefig(out, bbox_inches="tight")
print("saved", out)
