# -*- coding: utf-8 -*-
"""gen_schematic.py のデータから回路図プレビューSVGを描画する(簡易)"""
import math
import os
import re
from xml.sax.saxutils import escape

import gen_schematic as g

S = 3.0  # px per mm
W, H = 440, 305


def X(x):
    return x * S + 20


def Y(y):
    return (H - y) * S


out = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W*S+40}" height="{H*S+20}" '
       'font-family="Consolas, Meiryo, sans-serif" style="background:#fff">']
out.append(f'<rect width="100%" height="100%" fill="#fff"/>')


def line(x1, y1, x2, y2, c="#a00", w=1.2, dash=None):
    d = f' stroke-dasharray="{dash}"' if dash else ""
    out.append(f'<line x1="{X(x1):.1f}" y1="{Y(y1):.1f}" x2="{X(x2):.1f}" y2="{Y(y2):.1f}" stroke="{c}" stroke-width="{w}"{d}/>')


def text(x, y, s, size=1.778, c="#000", rot=0, anchor="start"):
    tr = f' transform="rotate({-rot} {X(x):.1f} {Y(y):.1f})"' if rot else ""
    out.append(f'<text x="{X(x):.1f}" y="{Y(y):.1f}" font-size="{size*S*1.1:.1f}" fill="{c}" '
               f'text-anchor="{anchor}"{tr}>{escape(s)}</text>')


for title, x1, y1, x2, y2, notes in g.SECTIONS:
    for a, b, c, d in ((x1, y1, x2, y1), (x2, y1, x2, y2), (x2, y2, x1, y2), (x1, y2, x1, y1)):
        line(a, b, c, d, "#888", 1, "6 4")
    text(x1 + 2.54, y2 - 6.35, title, 3.81, "#333")
    for i, n in enumerate(notes):
        text(x1 + 2.54, y1 + 2.54 + (len(notes) - 1 - i) * 3.81, n, 2.1, "#555")
text(0, 295, "E001 クリスマスツリー制御基板  ESP32-WROOM-32E / WS2812B / Speaker", 5.08, "#000")

wire_re = re.compile(r'<wire x1="([-\d.]+)" y1="([-\d.]+)" x2="([-\d.]+)" y2="([-\d.]+)" width="([\d.]+)" layer="94"(?: curve="([-\d.]+)")?/>')
circ_re = re.compile(r'<circle x="([-\d.]+)" y="([-\d.]+)" radius="([\d.]+)"')
txt_re = re.compile(r'<text x="([-\d.]+)" y="([-\d.]+)" size="([\d.]+)" layer="(\d+)"[^>]*>([^<]*)</text>')

for name, ds, device, value, px, py, pn, mpn, note in g.PARTS:
    sym = g.SYMS[g.DEVS[ds]["sym"]]
    for it in sym.items:
        m = wire_re.match(it)
        if m:
            x1, y1, x2, y2 = map(float, m.groups()[:4])
            if m.group(6):
                cx, cy, r = (x1 + x2) / 2, (y1 + y2) / 2, abs(x2 - x1) / 2
                out.append(f'<path d="M{X(px+x1):.1f},{Y(py+y1):.1f} A{r*S:.1f},{r*S:.1f} 0 0 1 {X(px+x2):.1f},{Y(py+y2):.1f}" fill="none" stroke="#a00" stroke-width="1.2"/>')
            else:
                line(px + x1, py + y1, px + x2, py + y2)
            continue
        m = circ_re.search(it)
        if m:
            cx, cy, r = map(float, m.groups())
            out.append(f'<circle cx="{X(px+cx):.1f}" cy="{Y(py+cy):.1f}" r="{r*S:.1f}" fill="none" stroke="#a00" stroke-width="1"/>')
            continue
        m = txt_re.match(it)
        if m:
            tx, ty, sz, layer, s = m.groups()
            s = s.replace("&gt;NAME", name).replace("&gt;VALUE", value)
            text(px + float(tx), py + float(ty), s, float(sz), "#666" if layer == "96" else "#000")
    for pin, (x, y, (ox, oy)) in sym.pins.items():
        x2, y2 = x - ox * 2.54, y - oy * 2.54
        line(px + x, py + y, px + x2, py + y2, "#a00", 1.2)
        if 'visible="off"' not in [i for i in sym.items if f'name="{escape(pin)}"' in i][0]:
            disp = pin.split("@")[0]
            if ox == -1:
                text(px + x2 + 0.8, py + y2 - 0.6, disp, 1.5, "#004", anchor="start")
            elif ox == 1:
                text(px + x2 - 0.8, py + y2 - 0.6, disp, 1.5, "#004", anchor="end")
            else:
                text(px + x2 + 0.6, py + y2 - oy * 1.8, disp, 1.3, "#004")

xml, nets = g.build()
for net, refs in nets.items():
    for part, pin, x, y, ox, oy in refs:
        x2, y2 = x + ox * 5.08, y + oy * 5.08
        line(x, y, x2, y2, "#080", 1.4)
        if ox == -1:
            text(x2, y2 + 0.4, net, 1.778, "#060", anchor="end")
        elif ox == 1:
            text(x2, y2 + 0.4, net, 1.778, "#060")
        else:
            text(x2 - 0.4, y2 + (0.4 if oy > 0 else -0.4), net, 1.778, "#060", rot=90,
                 anchor="start" if oy > 0 else "end")
out.append("</svg>")
with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "E001_preview.svg"), "w", encoding="utf-8") as fp:
    fp.write("\n".join(out))
print("ok")
