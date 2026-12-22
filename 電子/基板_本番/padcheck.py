import itertools, os, sys
sys.path.insert(0, os.path.expanduser('~/.claude/skills/fusion-pcb-haisen/scripts'))
from shapely.geometry import Point, box
from geom import load
B, G, pads = load()
def shp(p):
    if p['t'] == 'pad' and p.get('shape', 'round') == 'round':
        return Point(p['x'], p['y']).buffer(p['w'] / 2)
    return box(p['x'] - p['w'] / 2, p['y'] - p['h'] / 2, p['x'] + p['w'] / 2, p['y'] + p['h'] / 2)
P = [(p, shp(p)) for p in pads if not p.get('pseudo')]
bad = []
for (a, ga), (b, gb) in itertools.combinations(P, 2):
    if a['el'] == b['el']: continue
    la = (1, 16) if a['t'] == 'pad' else (a['layer'],); lb = (1, 16) if b['t'] == 'pad' else (b['layer'],)
    if not set(la) & set(lb): continue
    if a['sig'] and a['sig'] == b['sig']: continue
    d = ga.distance(gb)
    if d < 0.2: bad.append((round(d, 3), '%s.%s(%s)' % (a['el'], a['pin'], a['sig']), '%s.%s(%s)' % (b['el'], b['pin'], b['sig'])))
for h in B.get('holes', []):
    pass
print('pad-pad < 0.2mm:', len(bad))
for x in sorted(bad): print(' ', x)
