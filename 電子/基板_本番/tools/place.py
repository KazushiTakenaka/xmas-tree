# placement proposal: writes board.json (from board_orig.json) and draws place.png
import json, os, sys, math
SP = os.environ['PCB_WORK'].rstrip('/') + '/'
sys.path.insert(0, os.path.expanduser('~/.claude/skills/fusion-pcb-haisen/scripts'))
BW, BH, CH = 62.0, 50.0, 15.0
OUT = [(0, 0), (BW, 0), (BW, BH), (0, BH)]
CH = 0.0
HOLES = [(4, 4, 3.2), (58, 4, 3.2), (4, 46, 3.2), (58, 46, 3.2)]   # (x, y, drill)
P = {}
exec(open(SP + 'tools/layout.py', encoding='utf-8').read())
B = json.load(open(SP + 'board_orig.json', encoding='utf-8'))
miss = [k for k in B['els'] if k not in P]
if miss: print('unplaced', miss)
for k, (x, y, a) in P.items():
    B['els'][k].update(x=x, y=y, a=a)
# move contact coords too (not used by geom, informative)
B['bw'] = [dict(l=20, x1=a[0], y1=a[1], x2=b[0], y2=b[1]) for a, b in zip(OUT, OUT[1:] + OUT[:1])]
B['holes'] = [dict(x=x, y=y, d=d) for x, y, d in HOLES]
json.dump(B, open(SP + 'board.json', 'w', encoding='utf-8'), ensure_ascii=False)
from geom import load
B, G, pads = load()
import matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, Circle, Polygon
import xml.etree.ElementTree as ET
bb = {}
for f in json.load(open(SP + 'cfg.json'))['pkg_files']:
    for p in ET.parse(f).getroot().iter('package'):
        xs = []; ys = []
        for e in p:
            if e.tag == 'smd':
                x, y, dx, dy = [float(e.get(k)) for k in ('x', 'y', 'dx', 'dy')]
                xs += [x - dx/2, x + dx/2]; ys += [y - dy/2, y + dy/2]
            elif e.tag == 'pad':
                x, y = float(e.get('x')), float(e.get('y')); d = float(e.get('diameter') or 1.6)
                xs += [x - d/2, x + d/2]; ys += [y - d/2, y + d/2]
            elif e.tag == 'wire' and e.get('layer') in ('21', '51'):
                xs += [float(e.get('x1')), float(e.get('x2'))]; ys += [float(e.get('y1')), float(e.get('y2'))]
            elif e.tag == 'circle' and e.get('layer') in ('21', '51'):
                x, y, r = float(e.get('x')), float(e.get('y')), float(e.get('radius')); xs += [x-r, x+r]; ys += [y-r, y+r]
        bb[p.get('name')] = (min(xs), min(ys), max(xs), max(ys))
fig, ax = plt.subplots(figsize=(14, 11.5))
ax.add_patch(Polygon(OUT, fill=False, ec='k', lw=1.5))
ax.add_patch(Circle((BW/2, BH/2), 33, fill=False, ec='gray', ls='--'))
for x, y, d in HOLES: ax.add_patch(Circle((x, y), d/2, fc='k')); ax.add_patch(Circle((x, y), 3.5, fill=False, ec='k', ls=':'))
boxes = {}
for n, e in B['els'].items():
    if e['pkg'] not in bb: continue
    x1, y1, x2, y2 = bb[e['pkg']]
    a = math.radians(e['a']); pts = []
    for (px, py) in ((x1, y1), (x2, y1), (x2, y2), (x1, y2)):
        pts.append((e['x'] + px*math.cos(a) - py*math.sin(a), e['y'] + px*math.sin(a) + py*math.cos(a)))
    xs = [p[0] for p in pts]; ys = [p[1] for p in pts]
    boxes[n] = (min(xs), min(ys), max(xs), max(ys))
    ax.add_patch(Rectangle((min(xs), min(ys)), max(xs)-min(xs), max(ys)-min(ys), fill=False, ec='tab:blue', lw=0.8))
    ax.text(e['x'], e['y'], n, ha='center', va='center', fontsize=7, color='navy', weight='bold')
col = {}
import itertools
for p in pads:
    c = 'gray' if p['sig'] is None else ('green' if p['sig'] == 'GND' else ('red' if p['sig'] in ('VIN','+5V','+3V3','BAT+','BAT_SW','USB_VBUS') else 'orange'))
    ax.add_patch(Rectangle((p['x']-p['w']/2, p['y']-p['h']/2), p['w'], p['h'], fc=c, ec='none', alpha=0.7))
# airwires: MST per net (not GND)
nets = {}
for p in pads:
    if p['sig'] and p['sig'] != 'GND': nets.setdefault(p['sig'], []).append((p['x'], p['y']))
tot = 0
for n, pts in nets.items():
    if len(pts) < 2: continue
    inT = [pts[0]]; rest = pts[1:]
    while rest:
        d, i, j = min((math.dist(a, b), i, j) for i, a in enumerate(inT) for j, b in enumerate(rest))
        a, b = inT[i], rest[j]; tot += d
        ax.plot([a[0], b[0]], [a[1], b[1]], color='m', lw=0.5)
        inT.append(b); rest.pop(j)
# overlap check
ov = []
for a, b in itertools.combinations(boxes, 2):
    A, Bq = boxes[a], boxes[b]
    if A[0] < Bq[2] - 0.05 and Bq[0] < A[2] - 0.05 and A[1] < Bq[3] - 0.05 and Bq[1] < A[3] - 0.05: ov.append((a, b))
out = []
for n, (x1, y1, x2, y2) in boxes.items():
    for (px, py) in ((x1, y1), (x2, y1), (x2, y2), (x1, y2)):
        if n == 'U5' and py > BH: continue
        if px < 0.3 or px > BW-0.3 or py < 0.3 or py > BH-0.3 or px+py < CH+0.4 or (BW-px)+py < CH+0.4 or px+(BH-py) < CH+0.4 or (BW-px)+(BH-py) < CH+0.4:
            out.append(n); break
hov = [n for n, (x1, y1, x2, y2) in boxes.items() for (hx, hy, _) in HOLES if x1 - 3.5 < hx < x2 + 3.5 and y1 - 3.5 < hy < y2 + 3.5 and math.hypot(max(x1 - hx, 0, hx - x2), max(y1 - hy, 0, hy - y2)) < 3.5]
print('hole keepout', hov)
print('overlaps', ov); print('outside', out); print('airwire length %.0f mm' % tot)
ax.set_xlim(-3, BW+3); ax.set_ylim(-3, BH+8); ax.set_aspect('equal'); ax.grid(alpha=0.2)
ax.set_xticks(range(0, 63, 5)); ax.set_yticks(range(0, 56, 5))
plt.tight_layout(); plt.savefig(SP + 'place.png', dpi=80)
