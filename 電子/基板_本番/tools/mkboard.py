"""回路図 .sch + 配置 (tools/layout.py の P) + mech.json から、配線プログラム用の board.json / geom.json を作る。
Fusion から書き出す代わり（Fusion の MOVE は部品の重なりを避けて勝手にずれるため、配置はここで決める）。
使い方: PCB_WORK=<work> python tools/mkboard.py <回路図.sch> [board_planned.json の出力先]
"""
import json, math, os, sys
import xml.etree.ElementTree as ET
SP = os.environ['PCB_WORK'].replace(chr(92), '/').rstrip('/') + '/'
HERE = os.path.dirname(os.path.abspath(__file__))
sch_path = sys.argv[1]
root = ET.parse(sch_path).getroot()
sch = root.find('drawing').find('schematic')
P = {}
exec(open(os.path.join(HERE, 'layout.py'), encoding='utf-8').read())
M = json.load(open(os.path.join(HERE, '..', 'mech.json'), encoding='utf-8'))

pk, devs = {}, {}
for lib in sch.find('libraries'):
    ln = lib.get('name')
    for p in lib.find('packages'):
        pk[p.get('name')] = p
    for ds in lib.find('devicesets'):
        for dv in ds.find('devices'):
            con = {}
            cs = dv.find('connects')
            if cs is not None:
                for c in cs:
                    con[(c.get('gate'), c.get('pin'))] = c.get('pad').split()
            devs[(ln, ds.get('name'), dv.get('name'))] = (dv.get('package'), con)
parts = {}
for p in sch.find('parts'):
    pkg, con = devs[(p.get('library'), p.get('deviceset'), p.get('device'))]
    if pkg:
        parts[p.get('name')] = (pkg, p.get('value') or '', con)
miss = sorted(set(parts) - set(P)); extra = sorted(set(P) - set(parts))
assert not miss and not extra, ('unplaced', miss, 'unknown', extra)

def tf(e, x, y):
    a = math.radians(e['a'])
    if e['m']: x = -x
    return e['x'] + x * math.cos(a) - y * math.sin(a), e['y'] + x * math.sin(a) + y * math.cos(a)

els = {}
for n, (pkg, val, con) in parts.items():
    x, y, a = P[n]
    els[n] = dict(x=x, y=y, a=a, m=0, pkg=pkg, val=val)
padxy = {}
for n, e in els.items():
    for s in pk[e['pkg']]:
        if s.tag in ('smd', 'pad'):
            padxy[(n, s.get('name'))] = tf(e, float(s.get('x')), float(s.get('y')))
classes = {c.get('number'): c.get('name') for c in sch.find('classes')}
sigs = {}
for sh in sch.find('sheets'):
    for net in sh.find('nets'):
        s = sigs.setdefault(net.get('name'), dict(nc=classes.get(net.get('class', '0'), 'default'), c=[]))
        for pr in net.iter('pinref'):
            if pr.get('part') not in parts:
                continue
            for pad in parts[pr.get('part')][2][(pr.get('gate'), pr.get('pin'))]:
                x, y = padxy[(pr.get('part'), pad)]
                c = dict(el=pr.get('part'), pin=pad, x=x, y=y)
                if c not in s['c']:
                    s['c'].append(c)
sigs = {k: v for k, v in sigs.items() if v['c']}
o = M['outline']
bw = [dict(l=20, x1=a[0], y1=a[1], x2=b[0], y2=b[1]) for a, b in zip(o, o[1:] + o[:1])]
holes = [dict(x=h['x'], y=h['y'], d=h['drill']) for h in M['holes']]
B = dict(els=els, sigs=sigs, bw=bw, rects=[], holes=holes)
json.dump(B, open(SP + 'board.json', 'w', encoding='utf-8'), ensure_ascii=False)
restr = []
for n, e in els.items():
    for h in pk[e['pkg']].findall('hole'):
        x, y = tf(e, float(h.get('x')), float(h.get('y')))
        restr.append(dict(k='hole', x=x, y=y, d=float(h.get('drill')), el=n))
    for r in pk[e['pkg']].findall('rectangle'):
        if r.get('layer') in ('41', '42', '43'):
            x1, y1 = tf(e, float(r.get('x1')), float(r.get('y1'))); x2, y2 = tf(e, float(r.get('x2')), float(r.get('y2')))
            restr.append(dict(k='rect', l=int(r.get('layer')), x1=min(x1, x2), y1=min(y1, y2), x2=max(x1, x2), y2=max(y1, y2), el=n))
    for w in pk[e['pkg']].findall('wire'):
        if w.get('layer') in ('41', '42', '43', '46'):
            x1, y1 = tf(e, float(w.get('x1')), float(w.get('y1'))); x2, y2 = tf(e, float(w.get('x2')), float(w.get('y2')))
            restr.append(dict(k='wire', l=int(w.get('layer')), x1=x1, y1=y1, x2=x2, y2=y2, w=float(w.get('width')), el=n))
for h in holes:
    restr.append(dict(k='hole', el=None, **h))
json.dump(dict(pads=[], restr=restr, vias=[], wires=[]), open(SP + 'geom.json', 'w', encoding='utf-8'), ensure_ascii=False)
if len(sys.argv) > 2:
    json.dump(B, open(sys.argv[2], 'w', encoding='utf-8'), ensure_ascii=False)
print('elements', len(els), 'signals', len(sigs), 'restr', len(restr))
