"""生成した .brd の簡易検査（2026-11-25 追加）
1. 別ネットの銅（パッド・配線・ビア）どうしの間隔が 0.2mm 未満の所
2. ネットごとのつながり（パッドがいくつの島に分かれているか。GND はベタでつなぐので除外）

使い方: uv run -q --with shapely python tools/brdcheck.py E001_クリスマスツリー制御基板.brd
"""
import math
import sys
import xml.etree.ElementTree as ET

from shapely.geometry import LineString, Point, box
from shapely.strtree import STRtree

CLEAR = 0.2
EPS = 1e-3

r = ET.parse(sys.argv[1]).getroot()
pk = {(L.get('name'), p.get('name')): p for L in r.iter('library') for p in L.iter('package')}
net = {}
for s in r.iter('signal'):
    for c in s.findall('contactref'):
        net[(c.get('element'), c.get('pad'))] = s.get('name')


def pads(e):
    p = pk[(e.get('library'), e.get('package'))]
    ex, ey = float(e.get('x')), float(e.get('y'))
    a = math.radians(float(e.get('rot', 'R0').replace('M', '').replace('R', '') or 0))
    for c in p:
        if c.tag not in ('smd', 'pad'):
            continue
        x, y = float(c.get('x')), float(c.get('y'))
        X = ex + x * math.cos(a) - y * math.sin(a)
        Y = ey + x * math.sin(a) + y * math.cos(a)
        if c.tag == 'smd':
            dx, dy = float(c.get('dx')), float(c.get('dy'))
            if round(math.degrees(a)) % 180 == 90:
                dx, dy = dy, dx
            yield c.get('name'), box(X - dx / 2, Y - dy / 2, X + dx / 2, Y + dy / 2), (1,)
        else:
            yield c.get('name'), Point(X, Y).buffer(float(c.get('diameter') or 1.6) / 2), (1, 16)


items = []
for e in r.iter('element'):
    for pn, g, ly in pads(e):
        items.append((net.get((e.get('name'), pn)), g, ly, '%s.%s' % (e.get('name'), pn), 'pad'))
for s in r.iter('signal'):
    for w in s.findall('wire'):
        if w.get('layer') not in ('1', '16'):
            continue
        pts = [(float(w.get('x1')), float(w.get('y1'))), (float(w.get('x2')), float(w.get('y2')))]
        items.append((s.get('name'), LineString(pts).buffer(float(w.get('width')) / 2), (int(w.get('layer')),),
                      'wire', pts))
    for v in s.findall('via'):
        items.append((s.get('name'), Point(float(v.get('x')), float(v.get('y'))).buffer(float(v.get('diameter')) / 2),
                      (1, 16), 'via', 'via'))

# 1. 間隔
tree = STRtree([i[1] for i in items])
bad = []
for i, it in enumerate(items):
    for j in tree.query(it[1].buffer(CLEAR)):
        if j <= i:
            continue
        jt = items[j]
        if it[0] and it[0] == jt[0]:
            continue
        if not set(it[2]) & set(jt[2]):
            continue
        d = it[1].distance(jt[1])
        if d < CLEAR - 1e-6:
            bad.append((round(d, 3), it[0], it[3], jt[0], jt[3]))
print('clearance < %.1fmm: %d' % (CLEAR, len(bad)))
for b in sorted(bad)[:30]:
    print('  ', b)

# 2. つながり（配線の端・ビア・パッドで判定。配線の途中は数えない＝Fusion と同じ）
islands = {}
for s in r.iter('signal'):
    name = s.get('name')
    nodes = [it for it in items if it[0] == name]
    par = list(range(len(nodes)))

    def f(i):
        while par[i] != i:
            par[i] = par[par[i]]
            i = par[i]
        return i

    for i, a in enumerate(nodes):
        for j in range(i + 1, len(nodes)):
            b = nodes[j]
            if not set(a[2]) & set(b[2]):
                continue
            if a[3] == 'wire' and b[3] == 'wire':
                if any(abs(p[0] - q[0]) < EPS and abs(p[1] - q[1]) < EPS for p in a[4] for q in b[4]):
                    par[f(i)] = f(j)
            elif a[3] == 'wire' or b[3] == 'wire':
                W, O = (a, b) if a[3] == 'wire' else (b, a)
                if any(O[1].buffer(EPS).contains(Point(*p)) for p in W[4]):
                    par[f(i)] = f(j)
    roots = {f(i) for i, n in enumerate(nodes) if n[4] == 'pad'}
    if len(roots) > 1:
        islands[name] = len(roots)
print('nets split into islands (GND は ベタでつなぐ):', islands)
