# -*- coding: utf-8 -*-
"""JLCPCB 実装（SMT）用の BOM と CPL（実装位置）を作る。

使い方: python gen_jlc_bom.py <出力フォルダ> [基板.brd]
  入力: circuit.py（部品）、jlc_parts.py（LCSC 番号）、
        基板の .brd（省略時は ../基板_本番/E001_クリスマスツリー制御基板.brd）。部品の位置・向き・パッケージを読む
  出力: E001_JLC_BOM.xlsx / .csv、E001_JLC_CPL.xlsx / .csv（JLCPCB の見本 Sample-BOM_JLCSMT / JLCSMT_Sample_CPL1 と同じ列）
全部品が表面（Top）にある前提（裏返しの部品があれば止まる）。
"""
import csv
import math
import os
import re
import sys
from collections import OrderedDict

import xml.etree.ElementTree as ET

import openpyxl

import circuit as C
from jlc_parts import jlc

outdir = sys.argv[1]
BRD = sys.argv[2] if len(sys.argv) > 2 else os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                                         "..", "基板_本番", "E001_クリスマスツリー制御基板.brd")


def natural(ref):
    m = re.match(r"([A-Z]+)(\d+)", ref)
    return (m.group(1), int(m.group(2)))


def body_center(pkg):
    """パッケージ座標での部品本体の中心。本体の外形（tDocu、層 51）の範囲の中心。無ければパッドの範囲の中心"""
    xs, ys = [], []
    for w in pkg.findall("wire"):
        if w.get("layer") == "51":
            xs += [float(w.get("x1")), float(w.get("x2"))]
            ys += [float(w.get("y1")), float(w.get("y2"))]
    if not xs:
        for c in pkg:
            if c.tag in ("smd", "pad"):
                xs.append(float(c.get("x")))
                ys.append(float(c.get("y")))
    return (min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2


# 部品の位置は基板（.brd）から読む。JLCPCB は部品本体の中心を使う
# （Fusion の実装位置ファイルはパッドの範囲の中心なので、ESP32・USB-C で本体の中心とずれる。2026-11-27 確認）
board = ET.parse(BRD).getroot().find("drawing/board")
pkgs = {(lb.get("name"), p.get("name")): p for lb in board.find("libraries") for p in lb.find("packages")}
pos = {}
for e in board.find("elements"):
    rot_s = e.get("rot", "R0")
    assert "M" not in rot_s, ("裏面の部品", e.get("name"))
    rot = float(rot_s.lstrip("R"))
    dx, dy = body_center(pkgs[(e.get("library"), e.get("package"))])
    a = math.radians(rot)
    pos[e.get("name")] = (float(e.get("x")) + dx * math.cos(a) - dy * math.sin(a),
                          float(e.get("y")) + dx * math.sin(a) + dy * math.cos(a), rot, e.get("package"))

groups = OrderedDict()
cpl = []
hand = []
for p in C.parts:
    if p["lib"] == "xmas_supply" or p["name"].startswith(("GND", "PWR", "FRAME")):
        continue
    ref = p["name"]
    j = jlc(p)
    if j is None:
        hand.append(ref)
        continue
    code, mpn, kind, stock = j
    assert ref in pos, ("基板に無い部品", ref)
    x, y, rot, pkg = pos[ref]
    comment = p["value"] if p["ds"] in ("R", "C", "L") else mpn.split("（")[0]
    g = groups.setdefault((code, pkg), dict(comment=comment, pkg=pkg, code=code, refs=[]))
    g["refs"].append(ref)
    cpl.append((ref, x, y, rot))

bom_rows = [["Comment", "Designator", "Footprint", "JLCPCB Part #（optional）"]]
for g in sorted(groups.values(), key=lambda g: natural(sorted(g["refs"], key=natural)[0])):
    bom_rows.append([g["comment"], ",".join(sorted(g["refs"], key=natural)), g["pkg"], g["code"]])
cpl_rows = [["Designator", "Mid X", "Mid Y", "Layer", "Rotation"]]
for ref, x, y, rot in sorted(cpl, key=lambda r: natural(r[0])):
    cpl_rows.append([ref, "%.4fmm" % x, "%.4fmm" % y, "Top", int(round(rot)) % 360])


def write(name, rows):
    with open(os.path.join(outdir, name + ".csv"), "w", newline="", encoding="utf-8-sig") as f:
        csv.writer(f).writerows(rows)
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Sheet1"
    for r in rows:
        ws.append(r)
    wb.save(os.path.join(outdir, name + ".xlsx"))


write("E001_JLC_BOM", bom_rows)
write("E001_JLC_CPL", cpl_rows)
print("BOM", len(bom_rows) - 1, "lines,", len(cpl), "parts; hand-solder:", " ".join(sorted(hand, key=natural)))
