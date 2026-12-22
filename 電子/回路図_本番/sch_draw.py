# -*- coding: utf-8 -*-
"""回路図を「線でつなぐ」ための作図エンジン。gen_main_sch.py から使う。
- 座標は G（2.54mm）単位。部品の配置・配線（折れ線）・GND▼・電源記号・タグを登録する
- check() で、図形としてのつながりを union-find で求め、circuit.py の接続定義と1本ずつ照合する
- emit() で EAGLE 9.6 形式の .sch を出す。preview() で matplotlib の確認画像を出す
"""
import math, re
import xml.etree.ElementTree as ET
from xml.sax.saxutils import escape

G = 2.54
EPS = 1e-6

def f(v):
    v = round(v, 4)
    return ("%.4f" % v).rstrip("0").rstrip(".") if abs(v) > 1e-9 else "0"

def q(s):
    return escape(s, {'"': "&quot;"})

def key(p):
    return (round(p[0], 4), round(p[1], 4))

def xform(px, py, rot):
    """EAGLE instance transform: optional mirror (x -> -x) then CCW rotation."""
    m = re.match(r"(M?)R(\d+)", rot or "R0")
    if m.group(1):
        px = -px
    a = int(m.group(2)) % 360
    c, s = {0: (1, 0), 90: (0, 1), 180: (-1, 0), 270: (0, -1)}[a]
    return (px * c - py * s, px * s + py * c)

OUT = {"R0": (-1, 0), "R90": (0, -1), "R180": (1, 0), "R270": (0, 1)}   # pin rot -> outward direction


class Libs:
    """シンボル形状（ピン座標・図形）をライブラリ XML から読む。"""
    def __init__(self, lib_elements):
        self.el = {}
        self.pins = {}     # (lib, symbol) -> {pin: (x, y, rot, length, visible)}  mm
        self.sym_of = {}   # (lib, deviceset) -> (gate, symbol)
        self.sym_el = {}
        for lib in lib_elements:
            ln = lib.get("name")
            self.el[ln] = lib
            for s in lib.find("symbols"):
                self.sym_el[(ln, s.get("name"))] = s
                self.pins[(ln, s.get("name"))] = {p.get("name"): (float(p.get("x")), float(p.get("y")), p.get("rot", "R0"),
                                                                   p.get("length", "long"), p.get("visible", "both"))
                                                  for p in s.findall("pin")}
            for d in lib.find("devicesets"):
                g = d.find("gates/gate")
                self.sym_of[(ln, d.get("name"))] = (g.get("name"), g.get("symbol"))


class Sheet:
    def __init__(self, name, title):
        self.name, self.title = name, title
        self.inst = {}      # part -> (x, y, rot)  G
        self.wires = []     # [(p1, p2)]  G
        self.sup = []       # [(partname, net, x, y)]
        self.tags = []      # [(net, x, y, dir)]
        self.txt = {}       # part -> [(attr, x, y, size, align, rot)]
        self.frames = []    # (x1, y1, x2, y2, title)
        self.notes = []     # (x, y, text, size)
        self.nc = []        # (x, y) NC marks
        self.junctions = []


class Drawing:
    def __init__(self, libs, parts, conn, nc, supply_lib, lib_of):
        self.L = libs
        self.parts = {p["name"]: p for p in parts}
        self.conn, self.ncset = conn, nc
        self.supply_lib = supply_lib
        self.lib_of = lib_of          # circuit lib name -> real lib name
        self.sheets = []
        self.S = None
        self.supcount = {}
        self.supparts = []            # (name, net)
        self.frame_origin = None      # (x, y) G: sheet frame (for tag cross-references)

    # ------------------------------------------------------------ registration
    def sheet(self, name, title):
        self.S = Sheet(name, title)
        self.sheets.append(self.S)
        return self.S

    def _sym(self, part):
        p = self.parts[part]
        return (self.lib_of[p["lib"]],) + self.L.sym_of[(self.lib_of[p["lib"]], p["ds"])]

    def place(self, part, x, y, rot="R0", txt=None):
        assert part in self.parts, part
        assert all(part not in s.inst for s in self.sheets), "placed twice: " + part
        assert self.parts[part]["sheet"] == self.S.name, (part, self.parts[part]["sheet"], self.S.name)
        self.S.inst[part] = (x, y, rot)
        if txt is not None:
            self.S.txt[part] = txt

    def pin(self, ref):
        """'U1.VBUS' -> ((x, y) G, outward dir)"""
        part, pn = ref.split(".", 1)
        x, y, rot = self.S.inst[part]
        lib, gate, sym = self._sym(part)
        px, py, prot, _, _ = self.L.pins[(lib, sym)][pn]
        dx, dy = xform(px / G, py / G, rot)
        ox, oy = xform(*OUT[prot], rot)
        return (x + dx, y + dy), (round(ox), round(oy))

    def pt(self, a):
        return self.pin(a)[0] if isinstance(a, str) else a

    def w(self, *pts):
        """折れ線。点は 'U1.VBUS'（ピン）、(x, y)、('h', x)（水平移動）、('v', y)（垂直移動）。"""
        cur = None
        out = []
        for a in pts:
            if isinstance(a, tuple) and len(a) == 2 and a[0] in ("h", "v"):
                p = (a[1], cur[1]) if a[0] == "h" else (cur[0], a[1])
            else:
                p = self.pt(a)
            out.append(p)
            cur = p
        for a, b in zip(out, out[1:]):
            if key(a) == key(b):
                continue
            assert abs(a[0] - b[0]) < EPS or abs(a[1] - b[1]) < EPS, "diagonal wire %s %s" % (a, b)
            self.S.wires.append((a, b))
        return cur

    def _supply(self, net, x, y):
        pre = "GND" if net == "GND" else "PWR"
        self.supcount[pre] = self.supcount.get(pre, 0) + 1
        name = "%s%d" % (pre, self.supcount[pre])
        self.S.sup.append((name, net, x, y))
        self.supparts.append((name, net))

    def gnd(self, a, d=1):
        """GND▼。a がピンなら外向きに d だけ線を出して▼を付ける。"""
        if isinstance(a, str):
            p, (ox, oy) = self.pin(a)
            assert oy != 1, "GND on an upward pin: " + a
            e = (p[0] + ox * d, p[1] + oy * d)
            self.w(p, e)
        else:
            e = a
        self._supply("GND", *e)

    def pwr(self, net, a, d=1):
        if isinstance(a, str):
            p, (ox, oy) = self.pin(a)
            assert oy != -1, "power symbol on a downward pin: " + a
            e = (p[0] + ox * d, p[1] + oy * d)
            self.w(p, e)
        else:
            e = a
        self._supply(net, *e)

    def tag(self, net, a, d=2, dirn=None):
        """タグ（シート間/ブロック間の接続ラベル）。a がピンなら外向きに d だけ線を出す。"""
        if isinstance(a, str):
            p, (ox, oy) = self.pin(a)
            e = (p[0] + ox * d, p[1] + oy * d)
            self.w(p, e)
            dirn = dirn or {(1, 0): "R", (-1, 0): "L", (0, 1): "U", (0, -1): "D"}[(ox, oy)]
        else:
            e = a
        assert dirn in "RLUD"
        self.S.tags.append((net, e[0], e[1], dirn))

    def ncmark(self, ref):
        self.S.nc.append(self.pin(ref)[0])

    def frame(self, x1, y1, x2, y2, title):
        self.S.frames.append((x1, y1, x2, y2, title))

    def note(self, x, y, text, size=1.778):
        self.S.notes.append((x, y, text, size))

    # ------------------------------------------------------------ geometry / check
    def _split(self, S):
        """T字（線の途中に他の線の端・ピン・記号が乗っている）を分割する。"""
        pois = set()
        for a, b in S.wires:
            pois.add(key(a)); pois.add(key(b))
        for part in S.inst:
            for pn in self._pins_of(part):
                pois.add(key(self.pin_on(S, part, pn)))
        for (_, _, x, y) in S.sup:
            pois.add(key((x, y)))
        for (_, x, y, _) in S.tags:
            pois.add(key((x, y)))
        out = []
        for a, b in S.wires:
            pts = [a, b]
            for p in pois:
                if self._inside(p, a, b):
                    pts.append(p)
            if abs(a[0] - b[0]) < EPS:
                pts.sort(key=lambda p: p[1])
            else:
                pts.sort(key=lambda p: p[0])
            for c, d in zip(pts, pts[1:]):
                if key(c) != key(d):
                    out.append((c, d))
        return out

    @staticmethod
    def _inside(p, a, b):
        if abs(a[0] - b[0]) < EPS and abs(p[0] - a[0]) < EPS:
            lo, hi = sorted((a[1], b[1]))
            return lo + EPS < p[1] < hi - EPS
        if abs(a[1] - b[1]) < EPS and abs(p[1] - a[1]) < EPS:
            lo, hi = sorted((a[0], b[0]))
            return lo + EPS < p[0] < hi - EPS
        return False

    def _pins_of(self, part):
        lib, gate, sym = self._sym(part)
        return list(self.L.pins[(lib, sym)])

    def pin_on(self, S, part, pn):
        x, y, rot = S.inst[part]
        lib, gate, sym = self._sym(part)
        px, py = self.L.pins[(lib, sym)][pn][:2]
        dx, dy = xform(px / G, py / G, rot)
        return (x + dx, y + dy)

    def check(self):
        errs, warns = [], []
        placed = {p for S in self.sheets for p in S.inst}
        for p in self.parts:
            if p not in placed:
                errs.append("not placed: " + p)
        comps_by_net = {}
        self.comps = {}
        for S in self.sheets:
            S.segs = self._split(S)
            parent = {}
            def find(k):
                while parent.setdefault(k, k) != k:
                    parent[k] = parent[parent[k]]
                    k = parent[k]
                return k
            def union(a, b):
                parent[find(a)] = find(b)
            for a, b in S.segs:
                union(key(a), key(b))
            # overlapping collinear wires
            for i, (a, b) in enumerate(S.segs):
                for c, d in S.segs[i + 1:]:
                    if self._overlap(a, b, c, d):
                        errs.append("%s: overlapping wires %s-%s / %s-%s" % (S.name, a, b, c, d))
            at = {}   # point -> list of items
            def add(p, item):
                at.setdefault(key(p), []).append(item)
                find(key(p))
            for part in S.inst:
                for pn in self._pins_of(part):
                    add(self.pin_on(S, part, pn), ("pin", part, pn))
            for (name, net, x, y) in S.sup:
                add((x, y), ("sup", name, net))
            for (net, x, y, d) in S.tags:
                add((x, y), ("tag", net))
            ends = {}
            for a, b in S.segs:
                for p in (a, b):
                    ends[key(p)] = ends.get(key(p), 0) + 1
            for (net, x, y, d) in S.tags:
                if key((x, y)) not in ends:
                    errs.append("%s: tag %s not on a wire end (%s, %s)" % (S.name, net, x, y))
            groups = {}
            for k in set(list(at) + list(ends)):
                groups.setdefault(find(k), []).append(k)
            S.junctions = []
            for k in ends:
                npins = len([i for i in at.get(k, []) if i[0] in ("pin", "sup")])
                if ends[k] + npins >= 3 and ends[k] >= 2:
                    S.junctions.append(k)
                if ends[k] == 1 and not at.get(k):
                    errs.append("%s: dangling wire end at %s" % (S.name, k))
            for g, pts in groups.items():
                items = [i for k in pts for i in at.get(k, [])]
                nwire = sum(ends.get(k, 0) for k in pts)
                pins = [i for i in items if i[0] == "pin"]
                nets = set()
                for i in items:
                    if i[0] == "pin":
                        if (i[1], i[2]) in self.ncset:
                            if nwire or len(items) > 1:
                                errs.append("%s: NC pin %s.%s is connected" % (S.name, i[1], i[2]))
                            continue
                        if (i[1], i[2]) not in self.conn:
                            errs.append("%s: pin without net %s.%s" % (S.name, i[1], i[2]))
                            continue
                        nets.add(self.conn[(i[1], i[2])])
                    else:
                        nets.add(i[2] if i[0] == "sup" else i[1])
                real = [i for i in items if not (i[0] == "pin" and (i[1], i[2]) in self.ncset)]
                if not real:
                    continue
                if len(nets) != 1:
                    errs.append("%s: net conflict %s at %s" % (S.name, sorted(nets), sorted(pts)[:3]))
                    continue
                net = nets.pop()
                if nwire == 0 and len(real) == 1:
                    i = real[0]
                    if i[0] == "pin":
                        errs.append("%s: unwired pin %s.%s (%s)" % (S.name, i[1], i[2], net))
                    else:
                        errs.append("%s: floating %s %s" % (S.name, i[0], net))
                    continue
                c = dict(sheet=S, net=net, pts=pts, items=items, has_ref=any(i[0] in ("sup", "tag") for i in items))
                comps_by_net.setdefault(net, []).append(c)
        for net, cs in comps_by_net.items():
            if len(cs) > 1:
                for c in cs:
                    if not c["has_ref"]:
                        errs.append("net %s split into %d pieces; piece on %s %s has no tag/supply symbol"
                                    % (net, len(cs), c["sheet"].name, [i[1] + "." + i[2] for i in c["items"] if i[0] == "pin"][:4]))
            elif any(i[0] == "tag" for i in cs[0]["items"]):
                warns.append("tag %s used but the net is in one piece" % net)
        # every connected pin must be in a component
        seen = {(i[1], i[2]) for cs in comps_by_net.values() for c in cs for i in c["items"] if i[0] == "pin"}
        for (part, pn), net in self.conn.items():
            if (part, pn) not in seen and part in placed:
                errs.append("pin not wired: %s.%s (%s)" % (part, pn, net))
        # nets: compare membership
        want = {}
        for (part, pn), net in self.conn.items():
            want.setdefault(net, set()).add((part, pn))
        for net, members in want.items():
            got = {(i[1], i[2]) for c in comps_by_net.get(net, []) for i in c["items"] if i[0] == "pin"}
            if got != members:
                errs.append("net %s mismatch: missing %s extra %s" % (net, sorted(members - got), sorted(got - members)))
        self.comps = comps_by_net
        # wires through IC bodies
        for S in self.sheets:
            for part in S.inst:
                bb = self.body_box(S, part)
                if bb is None:
                    continue
                for a, b in S.segs:
                    if self._cross_box(a, b, bb):
                        warns.append("%s: wire %s-%s crosses %s" % (S.name, a, b, part))
        return errs, warns

    @staticmethod
    def _overlap(a, b, c, d):
        if abs(a[0] - b[0]) < EPS and abs(c[0] - d[0]) < EPS and abs(a[0] - c[0]) < EPS:
            lo1, hi1 = sorted((a[1], b[1])); lo2, hi2 = sorted((c[1], d[1]))
            return min(hi1, hi2) - max(lo1, lo2) > EPS
        if abs(a[1] - b[1]) < EPS and abs(c[1] - d[1]) < EPS and abs(a[1] - c[1]) < EPS:
            lo1, hi1 = sorted((a[0], b[0])); lo2, hi2 = sorted((c[0], d[0]))
            return min(hi1, hi2) - max(lo1, lo2) > EPS
        return False

    def body_box(self, S, part):
        """IC の本体矩形（G）。受動部品は None。"""
        p = self.parts[part]
        lib, gate, sym = self._sym(part)
        if lib != self.lib_of["hutzper_pcb"]:
            return None
        x, y, rot = S.inst[part]
        el = self.L.sym_el[(lib, sym)]
        xs, ys = [], []
        for wv in el.findall("wire"):
            if wv.get("layer") == "94":
                for (px, py) in ((float(wv.get("x1")), float(wv.get("y1"))), (float(wv.get("x2")), float(wv.get("y2")))):
                    dx, dy = xform(px / G, py / G, rot)
                    xs.append(x + dx); ys.append(y + dy)
        return (min(xs), min(ys), max(xs), max(ys))

    @staticmethod
    def _cross_box(a, b, bb):
        x1, y1, x2, y2 = bb
        if abs(a[0] - b[0]) < EPS:
            x = a[0]; lo, hi = sorted((a[1], b[1]))
            return x1 + EPS < x < x2 - EPS and min(hi, y2) - max(lo, y1) > EPS
        y = a[1]; lo, hi = sorted((a[0], b[0]))
        return y1 + EPS < y < y2 - EPS and min(hi, x2) - max(lo, x1) > EPS

    # ------------------------------------------------------------ text positions
    def texts_for(self, S, part):
        """NAME/VALUE の位置 [(attr, x, y, size, align)] G。"""
        if part in S.txt and S.txt[part] is not None and S.txt[part] != "auto":
            t = S.txt[part]
            if isinstance(t, tuple) and len(t) == 2 and isinstance(t[0], str):
                return self._auto(S, part, t[0], t[1])
            return t
        return self._auto(S, part, None, None)

    def _auto(self, S, part, side, extra):
        x, y, rot = S.inst[part]
        p = self.parts[part]
        lib, gate, sym = self._sym(part)
        if lib == self.lib_of["hutzper_pcb"]:
            bb = self.body_box(S, part)
            cx = (bb[0] + bb[2]) / 2
            cy = (bb[1] + bb[3]) / 2 if extra is None else extra
            return [("NAME", cx, cy + 0.4, 1.778, "bottom-center"), ("VALUE", cx, cy - 0.4, 1.778, "top-center")]
        npins = len(self.L.pins[(lib, sym)])
        vertical = rot in ("R90", "R270", "MR90", "MR270")
        if p["ds"] in ("PMOS", "NMOS"):
            side = side or "r"
            if side == "l":
                return [("NAME", x - 1.5, y + 0.3, 1.778, "bottom-right"), ("VALUE", x - 1.5, y - 0.3, 1.778, "top-right")]
            return [("NAME", x + 0.8, y + 0.3, 1.778, "bottom-left"), ("VALUE", x + 0.8, y - 0.3, 1.778, "top-left")]
        if p["ds"] == "TP":
            side = side or "r"
            if side == "l":
                return [("NAME", x - 0.8, y + 0.1, 1.524, "bottom-right"), ("VALUE", x - 0.8, y - 0.1, 1.524, "top-right")]
            if side == "u":
                return [("NAME", x, y + 1.6, 1.524, "bottom-center")]
            return [("NAME", x + 0.8, y + 0.1, 1.524, "bottom-left"), ("VALUE", x + 0.8, y - 0.1, 1.524, "top-left")]
        if p["ds"].startswith("CONN"):
            bb = None
            n = npins
            if rot == "MR0":
                return [("NAME", x - 2, y + 1.5, 1.778, "bottom-left"), ("VALUE", x - 2, y - (n - 1) * 2 - 1.5, 1.778, "top-left")]
            return [("NAME", x, y + 1.5, 1.778, "bottom-left"), ("VALUE", x, y - (n - 1) * 2 - 1.5, 1.778, "top-left")]
        if vertical:
            side = side or "r"
            if side == "l":
                return [("NAME", x - 1.0, y + 0.15, 1.778, "bottom-right"), ("VALUE", x - 1.0, y - 0.15, 1.524, "top-right")]
            return [("NAME", x + 1.0, y + 0.15, 1.778, "bottom-left"), ("VALUE", x + 1.0, y - 0.15, 1.524, "top-left")]
        side = side or "u"
        if side == "d":
            return [("NAME", x, y - 1.0, 1.778, "top-center"), ("VALUE", x, y - 1.9, 1.524, "top-center")]
        return [("NAME", x, y + 1.9, 1.778, "bottom-center"), ("VALUE", x, y + 1.0, 1.524, "bottom-center")]


# ================================================================== output
LAYERS = [(1, "Top", 4), (2, "Route2", 16), (15, "Route15", 16), (16, "Bottom", 1), (17, "Pads", 2), (18, "Vias", 2),
          (19, "Unrouted", 6), (20, "Dimension", 24), (21, "tPlace", 7), (22, "bPlace", 7), (25, "tNames", 7),
          (26, "bNames", 7), (27, "tValues", 7), (28, "bValues", 7), (29, "tStop", 7), (30, "bStop", 7),
          (31, "tCream", 7), (32, "bCream", 7), (39, "tKeepout", 4), (40, "bKeepout", 1), (41, "tRestrict", 4),
          (42, "bRestrict", 1), (43, "vRestrict", 2), (44, "Drills", 7), (45, "Holes", 7), (46, "Milling", 3),
          (47, "Measures", 7), (48, "Document", 7), (49, "Reference", 7), (51, "tDocu", 7), (52, "bDocu", 7),
          (91, "Nets", 2), (92, "Busses", 1), (93, "Pins", 2), (94, "Symbols", 4), (95, "Names", 7),
          (96, "Values", 7), (97, "Info", 7), (98, "Guide", 6)]

TAGROT = {"R": "R0", "L": "R180", "U": "R90", "D": "R270"}


def emit(D, path, lib_xml, power_nets, description):
    o = ['<?xml version="1.0" encoding="utf-8"?>', '<!DOCTYPE eagle SYSTEM "eagle.dtd">', '<eagle version="9.6.2">', '<drawing>',
         '<settings>\n<setting alwaysvectorfont="no"/>\n<setting verticaltext="up"/>\n</settings>',
         '<grid distance="0.1" unitdist="inch" unit="inch" style="lines" multiple="1" display="no" altdistance="0.01" altunitdist="inch" altunit="inch"/>',
         '<layers>']
    for num, nm, col in LAYERS:
        o.append('<layer number="%d" name="%s" color="%d" fill="1" visible="%s" active="yes"/>' % (num, nm, col, "no" if num == 93 else "yes"))
    o.append('</layers>')
    o.append('<schematic xreflabel="%F%N/%S.%C%R" xrefpart="/%S.%C%R">')
    o.append('<description>%s</description>' % q(description))
    o.append('<libraries>')
    o += lib_xml
    o.append('</libraries>')
    o.append('<attributes>\n</attributes>\n<variantdefs>\n</variantdefs>')
    o.append('<classes>\n<class number="0" name="default" width="0" drill="0">\n</class>\n'
             '<class number="1" name="power" width="0.8" drill="0">\n</class>\n</classes>')
    o.append('<parts>')
    for name, p in D.parts.items():
        o.append('<part name="%s" library="%s" deviceset="%s" device="%s" value="%s">'
                 % (q(name), D.lib_of[p["lib"]], q(p["ds"]), q(p["dev"]), q(p["value"])))
        if p["desc"]:
            o.append('<attribute name="NOTE" value="%s"/>' % q(p["desc"]))
        o.append('</part>')
    for name, net in D.supparts:
        o.append('<part name="%s" library="%s" deviceset="%s" device=""/>' % (q(name), D.supply_lib, q(net)))
    for i, S in enumerate(D.sheets):
        if D.frame_origin is not None:
            o.append('<part name="FRAME%d" library="%s" deviceset="FRAME" device=""/>' % (i + 1, D.supply_lib))
    o.append('</parts>\n<sheets>')
    for S in D.sheets:
        o.append('<sheet>\n<description>%s</description>\n<plain>' % q(S.name))
        for (x, y, t, size) in S.notes:
            o.append('<text x="%s" y="%s" size="%s" layer="97">%s</text>' % (f(x * G), f(y * G), f(size), q(t)))
        for (x1, y1, x2, y2, title) in S.frames:
            X1, Y1, X2, Y2 = x1 * G, y1 * G, x2 * G, y2 * G
            for (a, b, c, d) in ((X1, Y1, X2, Y1), (X2, Y1, X2, Y2), (X2, Y2, X1, Y2), (X1, Y2, X1, Y1)):
                o.append('<wire x1="%s" y1="%s" x2="%s" y2="%s" width="0.254" layer="97" style="shortdash"/>' % (f(a), f(b), f(c), f(d)))
            o.append('<text x="%s" y="%s" size="2.54" layer="97">%s</text>' % (f(X1 + G), f(Y2 - 1.6 * G), q(title)))
        for (x, y) in S.nc:
            X, Y, r = x * G, y * G, 0.8
            o.append('<wire x1="%s" y1="%s" x2="%s" y2="%s" width="0.1524" layer="94"/>' % (f(X - r), f(Y - r), f(X + r), f(Y + r)))
            o.append('<wire x1="%s" y1="%s" x2="%s" y2="%s" width="0.1524" layer="94"/>' % (f(X - r), f(Y + r), f(X + r), f(Y - r)))
        o.append('</plain>\n<instances>')
        for part, (x, y, rot) in S.inst.items():
            lib, gate, sym = D._sym(part)
            ra = '' if rot == "R0" else ' rot="%s"' % rot
            o.append('<instance part="%s" gate="%s" x="%s" y="%s"%s smashed="yes">' % (q(part), gate, f(x * G), f(y * G), ra))
            for (attr, tx, ty, size, align) in D.texts_for(S, part):
                o.append('<attribute name="%s" x="%s" y="%s" size="%s" layer="%d" align="%s"/>'
                         % (attr, f(tx * G), f(ty * G), f(size), 95 if attr == "NAME" else 96, align))
            o.append('</instance>')
        for (name, net, x, y) in S.sup:
            o.append('<instance part="%s" gate="G$1" x="%s" y="%s"/>' % (q(name), f(x * G), f(y * G)))
        if D.frame_origin is not None:
            o.append('<instance part="FRAME%d" gate="G$1" x="%s" y="%s"/>' % (D.sheets.index(S) + 1, f(D.frame_origin[0] * G), f(D.frame_origin[1] * G)))
        o.append('</instances>\n<busses>\n</busses>\n<nets>')
        bynet = {}
        for net, cs in D.comps.items():
            for c in cs:
                if c["sheet"] is S:
                    bynet.setdefault(net, []).append(c)
        jset = set(S.junctions)
        tagat = {key((x, y)): (net, d) for (net, x, y, d) in S.tags}
        for net in sorted(bynet):
            o.append('<net name="%s" class="%d">' % (q(net), 1 if net in power_nets else 0))
            for c in bynet[net]:
                pts = set(c["pts"])
                o.append('<segment>')
                for i in c["items"]:
                    if i[0] == "pin":
                        if (i[1], i[2]) in D.ncset:
                            continue
                        lib, gate, sym = D._sym(i[1])
                        o.append('<pinref part="%s" gate="%s" pin="%s"/>' % (q(i[1]), gate, q(i[2])))
                    elif i[0] == "sup":
                        o.append('<pinref part="%s" gate="G$1" pin="%s"/>' % (q(i[1]), q(i[2])))
                for a, b in S.segs:
                    if key(a) in pts:
                        o.append('<wire x1="%s" y1="%s" x2="%s" y2="%s" width="0.1524" layer="91"/>'
                                 % (f(a[0] * G), f(a[1] * G), f(b[0] * G), f(b[1] * G)))
                for k in pts:
                    if k in jset:
                        o.append('<junction x="%s" y="%s"/>' % (f(k[0] * G), f(k[1] * G)))
                    if k in tagat:
                        tn, d = tagat[k]
                        o.append('<label x="%s" y="%s" size="1.778" layer="95" rot="%s" xref="yes"/>'
                                 % (f(k[0] * G), f(k[1] * G), TAGROT[d]))
                o.append('</segment>')
            o.append('</net>')
        o.append('</nets>\n</sheet>')
    o.append('</sheets>\n</schematic>\n</drawing>\n</eagle>')
    with open(path, "w", encoding="utf-8", newline="\n") as fh:
        fh.write("\n".join(o))


# ================================================================== preview (matplotlib)
def preview(D, prefix, dpi=110):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.patches import Polygon, Circle
    files = []
    for n, S in enumerate(D.sheets):
        xs = [p[0] for s in S.segs for p in s] + [fr[0] for fr in S.frames] + [fr[2] for fr in S.frames]
        ys = [p[1] for s in S.segs for p in s] + [fr[1] for fr in S.frames] + [fr[3] for fr in S.frames] + [nt[1] for nt in S.notes]
        x0, x1, y0, y1 = min(xs) - 4, max(xs) + 4, min(ys) - 4, max(ys) + 4
        fig = plt.figure(figsize=((x1 - x0) / 7.0, (y1 - y0) / 7.0))
        ax = fig.add_axes([0, 0, 1, 1])
        ax.set_xlim(x0, x1); ax.set_ylim(y0, y1); ax.set_aspect("equal"); ax.axis("off")
        fs = 72 / 7.0 / G   # points per mm at this scale
        def T(s, x, y, size, ha="left", va="bottom", rot=0, color="k"):
            ax.text(x, y, s, fontsize=size * fs * 1.25, ha=ha, va=va, rotation=rot, color=color, family="DejaVu Sans Mono")
        def draw_sym(lib, sym, x, y, rot, color="#a33"):
            el = D.L.sym_el[(lib, sym)]
            tr = lambda px, py: (lambda d: (x + d[0], y + d[1]))(xform(px / G, py / G, rot))
            for wv in el.findall("wire"):
                a = tr(float(wv.get("x1")), float(wv.get("y1"))); b = tr(float(wv.get("x2")), float(wv.get("y2")))
                if wv.get("curve"):
                    cx, cy = (a[0] + b[0]) / 2, (a[1] + b[1]) / 2
                    ax.add_patch(Circle((cx, cy), math.hypot(a[0] - b[0], a[1] - b[1]) / 2, fill=False, color=color, lw=0.8))
                else:
                    ax.plot([a[0], b[0]], [a[1], b[1]], color=color, lw=max(0.5, float(wv.get("width")) * 3))
            for c in el.findall("circle"):
                ax.add_patch(Circle(tr(float(c.get("x")), float(c.get("y"))), float(c.get("radius")) / G, fill=False, color=color, lw=0.8))
            for pg in el.findall("polygon"):
                ax.add_patch(Polygon([tr(float(v.get("x")), float(v.get("y"))) for v in pg.findall("vertex")], closed=True, color=color))
            for t in el.findall("text"):
                if t.text and not t.text.startswith(">"):
                    px, py = tr(float(t.get("x")), float(t.get("y")))
                    ha = "center" if "center" in (t.get("align") or "") else "left"
                    T(t.text, px, py, float(t.get("size")), ha=ha, color=color)
            for pn, (px, py, prot, ln, vis) in D.L.pins[(lib, sym)].items():
                L = {"point": 0, "short": 1, "middle": 2, "long": 3}[ln]
                a = tr(px, py)
                o = xform(*OUT[prot], rot)
                b = (a[0] - o[0] * L, a[1] - o[1] * L)
                ax.plot([a[0], b[0]], [a[1], b[1]], color=color, lw=0.8)
                if vis in ("pin", "both"):
                    o = (round(o[0]), round(o[1]))
                    if o == (-1, 0):
                        T(pn, b[0] + 0.4, b[1], 1.4, va="center")
                    elif o == (1, 0):
                        T(pn, b[0] - 0.4, b[1], 1.4, ha="right", va="center")
                    elif o == (0, 1):
                        T(pn, b[0], b[1] - 0.4, 1.4, ha="center", va="top", rot=90)
                    else:
                        T(pn, b[0], b[1] + 0.4, 1.4, ha="center", va="bottom", rot=90)
        for part, (x, y, rot) in S.inst.items():
            lib, gate, sym = D._sym(part)
            draw_sym(lib, sym, x, y, rot)
            for (attr, tx, ty, size, align) in D.texts_for(S, part):
                va, ha = align.split("-") if "-" in align else ("bottom", "left")
                txt = part if attr == "NAME" else D.parts[part]["value"]
                T(txt, tx, ty, size, ha=ha, va=va, color="#333" if attr == "NAME" else "#555")
        for (name, net, x, y) in S.sup:
            draw_sym(D.supply_lib, net, x, y, "R0", color="#226")
        for a, b in S.segs:
            ax.plot([a[0], b[0]], [a[1], b[1]], color="#080", lw=1.0)
        for k in S.junctions:
            ax.add_patch(Circle(k, 0.3, color="#080"))
        for (x, y) in S.nc:
            ax.plot([x - .3, x + .3], [y - .3, y + .3], color="b", lw=.8); ax.plot([x - .3, x + .3], [y + .3, y - .3], color="b", lw=.8)
        for (net, x, y, d) in S.tags:
            w = len(net) * 0.75 + 1.2
            h = 0.6
            if d in "RL":
                s = 1 if d == "R" else -1
                pts = [(x, y), (x + s * 0.6, y + h), (x + s * w, y + h), (x + s * w, y - h), (x + s * 0.6, y - h)]
                ax.add_patch(Polygon(pts, closed=True, fill=False, color="#06c", lw=0.8))
                T(net, x + s * (w / 2 + 0.3), y, 1.6, ha="center", va="center", color="#06c")
            else:
                s = 1 if d == "U" else -1
                pts = [(x, y), (x + h, y + s * 0.6), (x + h, y + s * w), (x - h, y + s * w), (x - h, y + s * 0.6)]
                ax.add_patch(Polygon(pts, closed=True, fill=False, color="#06c", lw=0.8))
                T(net, x, y + s * (w / 2 + 0.3), 1.6, ha="center", va="center", rot=90, color="#06c")
        for (x1_, y1_, x2_, y2_, title) in S.frames:
            ax.plot([x1_, x2_, x2_, x1_, x1_], [y1_, y1_, y2_, y2_, y1_], color="#888", lw=0.6, ls="--")
            T(title, x1_ + 1, y2_ - 1.6, 2.54, color="#666")
        for (x, y, t, size) in S.notes:
            T(t, x, y, size, color="#666")
        fn = "%s%d.png" % (prefix, n + 1)
        fig.savefig(fn, dpi=dpi)
        plt.close(fig)
        files.append(fn)
    return files
