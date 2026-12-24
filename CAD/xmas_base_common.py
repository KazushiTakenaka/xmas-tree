# -*- coding: utf-8 -*-
"""クリスマスツリー 角型台座・底蓋の共通ヘルパー（Fusion 内部で実行する）。"""
import os, sys, json, math
# Mac・Windows 共通：ホームフォルダの ~/.claude/skills にあるスキルを使う
SKILL = os.path.join(os.path.expanduser('~'), '.claude', 'skills', 'fusion-design', 'scripts')
if SKILL not in sys.path:
    sys.path.insert(0, SKILL)
import adsk.core, adsk.fusion
from fusion_parts import core as c
from fusion_parts.holes import native_hole

F = adsk.fusion
JOIN = F.FeatureOperations.JoinFeatureOperation
CUT = F.FeatureOperations.CutFeatureOperation
NEWB = F.FeatureOperations.NewBodyFeatureOperation
POS = F.ExtentDirections.PositiveExtentDirection
NEG = F.ExtentDirections.NegativeExtentDirection


def P(comp, name, expr, comment, unit='mm', fav=False):
    return c.parameter(comp, name, expr, unit, comment, fav)


def projected_axes(s):
    """スケッチ上の水平・垂直の基準線（原点軸の投影）を返す。"""
    comp = s.parentComponent
    h = v = None
    for ax in (comp.xConstructionAxis, comp.yConstructionAxis, comp.zConstructionAxis):
        try:
            res = s.project(ax)
        except Exception:
            continue
        for e in res:
            ln = adsk.fusion.SketchLine.cast(e)
            if not ln:
                continue
            g = ln.geometry
            dx = abs(g.endPoint.x - g.startPoint.x); dy = abs(g.endPoint.y - g.startPoint.y)
            if dx > 1e-9 and dy < 1e-9 and h is None:
                h = ln
            elif dy > 1e-9 and dx < 1e-9 and v is None:
                v = ln
            else:
                ln.deleteMe()
    return h, v


def rounded_rect(s, w, h, r, cx='0 mm', cy='0 mm'):
    """角を丸めた長方形。中心が原点なら軸対称、そうでなければ軸からのオフセット寸法で拘束。"""
    comp = s.parentComponent
    W, H, R, CX, CY = [c.evaluate(comp, e) for e in (w, h, r, cx, cy)]
    gc = s.geometricConstraints
    lines = s.sketchCurves.sketchLines.addTwoPointRectangle(c.point(CX - W / 2, CY - H / 2), c.point(CX + W / 2, CY + H / 2))
    ls = [lines.item(i) for i in range(4)]
    hor = [l for l in ls if abs(l.geometry.startPoint.y - l.geometry.endPoint.y) < 1e-9]
    ver = [l for l in ls if abs(l.geometry.startPoint.x - l.geometry.endPoint.x) < 1e-9]
    for l in hor: gc.addHorizontal(l)
    for l in ver: gc.addVertical(l)
    bottom, top = sorted(hor, key=lambda l: l.geometry.startPoint.y)
    left, right = sorted(ver, key=lambda l: l.geometry.startPoint.x)
    arcs = []
    for a, b in ((bottom, right), (right, top), (top, left), (left, bottom)):
        # 共有する角の点を探す
        pa = [a.startSketchPoint, a.endSketchPoint]; pb = [b.startSketchPoint, b.endSketchPoint]
        corner = None
        for p in pa:
            for q in pb:
                if p == q or p.geometry.distanceTo(q.geometry) < 1e-9:
                    corner = p.geometry
        def near(line):
            g = line.geometry; m = g.startPoint if g.startPoint.distanceTo(corner) > g.endPoint.distanceTo(corner) else g.endPoint
            # 角から少し線上に入った点
            t = 0.1 / max(1e-9, g.startPoint.distanceTo(g.endPoint))
            return adsk.core.Point3D.create(corner.x + (m.x - corner.x) * t, corner.y + (m.y - corner.y) * t, 0)
        arc = s.sketchCurves.sketchArcs.addFillet(a, near(a), b, near(b), R / 10)
        arcs.append(arc)
    for arc in arcs[1:]:
        gc.addEqual(arcs[0], arc)
    d = s.sketchDimensions.addRadialDimension(arcs[0], c.point(CX + W / 2 + 3, CY + H / 2 + 3), True)
    d.parameter.expression = r
    sd = s.sketchDimensions
    sd.addOffsetDimension(left, right, c.point(CX, CY - H / 2 - 6), True).parameter.expression = w
    sd.addOffsetDimension(bottom, top, c.point(CX + W / 2 + 6, CY), True).parameter.expression = h
    hax, vax = projected_axes(s)
    if abs(CX) < 1e-9:
        gc.addSymmetry(left, right, vax)
    else:
        sd.addOffsetDimension(vax, right if CX > 0 else left, c.point(CX / 2, CY + H / 2 + 8), True).parameter.expression = \
            f'abs({cx}) + {w}/2'
    if abs(CY) < 1e-9:
        gc.addSymmetry(bottom, top, hax)
    else:
        sd.addOffsetDimension(hax, top if CY > 0 else bottom, c.point(CX + W / 2 + 10, CY / 2), True).parameter.expression = \
            f'abs({cy}) + {h}/2'
    if not s.isFullyConstrained:
        raise RuntimeError('角丸長方形が完全拘束ではありません: ' + s.name)
    return arcs


class Reg:
    """スケッチ内で、同じ座標を持つ点を寸法ではなく整列拘束でつなぐための記録。
    Fusion は同じ X の2点に原点からの水平寸法を別々に付けると過剰拘束と判定するため。"""
    def __init__(self):
        self.seen = {0: [], 1: []}

    def place(self, s, p, axis, expr, v):
        gc = s.geometricConstraints
        if abs(v) < 1e-8:
            (gc.addVerticalPoints if axis == 0 else gc.addHorizontalPoints)(s.originPoint, p)
            return
        for vv, q in self.seen[axis]:
            if abs(vv - v) < 1e-7:
                (gc.addVerticalPoints if axis == 0 else gc.addHorizontalPoints)(q, p)
                return
        k = s.sketchDimensions.count
        label = c.point(v / 2, -10 - k * 2) if axis == 0 else c.point(60 + k * 2, v / 2)
        c.distance(s, s.originPoint, p, axis == 0, expr if v > 0 else f'-({expr})', label)
        self.seen[axis].append((v, p))


def circle(s, reg, x, y, d):
    comp = s.parentComponent
    xx, yy, dd = [c.evaluate(comp, e) for e in (x, y, d)]
    q = s.sketchCurves.sketchCircles.addByCenterRadius(c.point(xx, yy), dd / 20)
    if abs(xx) + abs(yy) < 1e-8:
        s.geometricConstraints.addCoincident(q.centerSketchPoint, s.originPoint)
    else:
        reg.place(s, q.centerSketchPoint, 0, x, xx)
        reg.place(s, q.centerSketchPoint, 1, y, yy)
    s.sketchDimensions.addDiameterDimension(q, c.point(xx + dd / 2 + 4, yy + 4), True).parameter.expression = d
    return q


def poly(s, coords, reg=None):
    """c.polygon と同じ拘束の付け方で、1つのスケッチに複数の多角形を描けるようにしたもの。"""
    reg = reg or Reg()
    comp = s.parentComponent
    xy = [(c.evaluate(comp, x), c.evaluate(comp, y)) for x, y in coords]
    gc = s.geometricConstraints
    pts = [s.sketchPoints.add(c.point(x, y)) for x, y in xy]
    groups = [list(range(len(pts))), list(range(len(pts)))]
    def root(a, i):
        while a[i] != i: i = a[i]
        return i
    for i, p in enumerate(pts):
        j = (i + 1) % len(pts)
        line = s.sketchCurves.sketchLines.addByTwoPoints(p, pts[j])
        for axis in (0, 1):
            if abs(xy[i][axis] - xy[j][axis]) < 1e-7:
                (gc.addVertical if axis == 0 else gc.addHorizontal)(line)
                groups[axis][root(groups[axis], j)] = root(groups[axis], i)
    for axis in (0, 1):
        seen = set()
        for i, p in enumerate(pts):
            g = root(groups[axis], i)
            if g in seen: continue
            seen.add(g)
            reg.place(s, p, axis, coords[i][axis], xy[i][axis])


def sketch_map(s):
    """モデル座標の2軸（例: Y,Z）を、スケッチの (x, y) にどう対応させるかを調べる。"""
    o = s.modelToSketchSpace(adsk.core.Point3D.create(0, 0, 0))
    res = {}
    for name, v in (('X', (1, 0, 0)), ('Y', (0, 1, 0)), ('Z', (0, 0, 1))):
        p = s.modelToSketchSpace(adsk.core.Point3D.create(*v))
        dx, dy = p.x - o.x, p.y - o.y
        if abs(dx) > 0.5: res[name] = ('x', 1 if dx > 0 else -1)
        elif abs(dy) > 0.5: res[name] = ('y', 1 if dy > 0 else -1)
    return res


def to_sketch(m, a_name, a_expr, b_name, b_expr):
    """モデル軸 a, b の式を、スケッチ (x, y) の式へ並べ替える。"""
    out = {}
    for name, expr in ((a_name, a_expr), (b_name, b_expr)):
        axis, sign = m[name]
        out[axis] = f'({expr})' if sign > 0 else f'-({expr})'
    return out['x'], out['y']


def profiles(s):
    return c.collection([s.profiles.item(i) for i in range(s.profiles.count)])


def extrude(comp, prof, length, op, name, direction=POS, bodies=None):
    i = comp.features.extrudeFeatures.createInput(prof, op)
    i.setOneSideExtent(F.DistanceExtentDefinition.create(c.value(length)), direction)
    if op in (CUT, JOIN):
        i.participantBodies = list(bodies or comp.bRepBodies)
    r = comp.features.extrudeFeatures.add(i); r.name = name
    if r.healthState != F.FeatureHealthStates.HealthyFeatureHealthState:
        raise RuntimeError(name + ': ' + r.errorOrWarningMessage)
    return r


def hide_sketches(comp):
    for s in comp.sketches: s.isVisible = False
    for p in comp.constructionPlanes: p.isLightBulbOn = False
