"""回路図 .sch + 配置（board.json）+ 配線コマンド（cmds_rN.txt）から EAGLE 9.6 形式の .brd を作る。

Fusion で部品を MOVE すると重なりを避けて勝手にずれるため、配置と配線を入れた .brd を
回路図と一緒に Electron.importSchAndBrd で取り込む。

使い方:
  python gen_brd.py <回路図.sch> <board.json> <cmds_rN.txt> <出力.brd>
"""
import json
import re
import sys
import xml.etree.ElementTree as ET

sch_path, board_json, cmds_path, out_path = sys.argv[1:5]
mech_path = sys.argv[5] if len(sys.argv) > 5 else None

root = ET.parse(sch_path).getroot()
drawing = root.find('drawing')
sch = drawing.find('schematic')
B = json.load(open(board_json, encoding='utf-8'))

# 外形・取付穴（mech.json があれば board.json の外形を置き換える）
#   {"outline": [[x, y], ...], "holes": [{"x":, "y":, "drill":, "keepout":}]}
holes = []
if mech_path:
    M = json.load(open(mech_path, encoding='utf-8'))
    o = M['outline']
    B['bw'] = [dict(x1=a[0], y1=a[1], x2=b[0], y2=b[1]) for a, b in zip(o, o[1:] + o[:1])]
    holes = M.get('holes', [])

# ---- 部品 → パッケージ、ピン → パッド
devs = {}   # (lib, deviceset, device) -> (package, {(gate,pin): [pads]})
pkgs = {}   # lib -> {package name: element}
for lib in sch.find('libraries'):
    ln = lib.get('name')
    pkgs[ln] = {p.get('name'): p for p in lib.find('packages')}
    for ds in lib.find('devicesets'):
        for dv in ds.find('devices'):
            con = {}
            cs = dv.find('connects')
            if cs is not None:
                for c in cs:
                    con[(c.get('gate'), c.get('pin'))] = c.get('pad').split()
            devs[(ln, ds.get('name'), dv.get('name'))] = (dv.get('package'), con)

parts = {}
part_attrs = {}   # 部品名 -> [(属性名, 値)]。回路図と同じものを基板にも書かないと Fusion の同期が切れる
for p in sch.find('parts'):
    pkg, con = devs[(p.get('library'), p.get('deviceset'), p.get('device'))]
    if pkg:
        parts[p.get('name')] = (p.get('library'), pkg, p.get('value') or '', con)
        part_attrs[p.get('name')] = [(a.get('name'), a.get('value') or '') for a in p.findall('attribute')]

missing = set(parts) - set(B['els'])
extra = set(B['els']) - set(parts)
assert not missing and not extra, (missing, extra)

# ---- ネット → contactref
nets = {}   # name -> [class, set((el, pad))]
for sh in sch.find('sheets'):
    for n in sh.find('nets'):
        e = nets.setdefault(n.get('name'), [n.get('class', '0'), set()])
        for pr in n.iter('pinref'):
            pn = pr.get('part')
            if pn in parts:
                for pad in parts[pn][3][(pr.get('gate'), pr.get('pin'))]:
                    e[1].add((pn, pad))
classes = {c.get('number'): c.get('name') for c in sch.find('classes')}

# ---- 配線コマンドを読む
wires, vias = {}, {}
layer, drill = 1, 0.3
num = r'(-?[\d.]+)'
for ln in open(cmds_path, encoding='utf-8'):
    ln = ln.strip()
    if ln.startswith('LAYER '):
        layer = int(ln.split()[1])
    elif ln.startswith('CHANGE DRILL'):
        drill = float(ln.split()[2])
    elif ln.startswith('WIRE '):
        m = re.match(r"WIRE '([^']+)' ([\d.]+) (.*)", ln)
        pts = [(float(a), float(b)) for a, b in re.findall(r'\(' + num + ' ' + num + r'\)', m.group(3))]
        for a, b in zip(pts, pts[1:]):
            wires.setdefault(m.group(1), []).append((a, b, float(m.group(2)), layer))
    elif ln.startswith('VIA '):
        m = re.match(r"VIA '([^']+)' ([\d.]+) \S+ \S+ \(" + num + ' ' + num + r'\)', ln)
        vias.setdefault(m.group(1), []).append((float(m.group(3)), float(m.group(4)), float(m.group(2)), drill))

unknown = (set(wires) | set(vias)) - set(nets)
assert not unknown, unknown


def split_t_junctions(ws, vs):
    """配線の途中に、同じ層の別の配線の端やビアが乗っている所（T 字）で配線を分ける。

    Fusion は配線の端どうし・パッド・ビアでしかつながりを数えないため、途中に乗っているだけだと
    銅箔はつながっていてもエアワイヤが出る。
    """
    eps = 1e-3
    out = list(ws)
    while True:
        pts = {}
        for (a, b, wd, ly) in out:
            pts.setdefault(ly, set()).update((a, b))
        for (x, y, dia, dr) in vs:
            for ly in (1, 16):
                pts.setdefault(ly, set()).add((x, y))
        changed = False
        new = []
        for (a, b, wd, ly) in out:
            dx, dy = b[0] - a[0], b[1] - a[1]
            L2 = dx * dx + dy * dy
            cut = None
            for p in pts.get(ly, ()):
                if L2 == 0:
                    break
                t = ((p[0] - a[0]) * dx + (p[1] - a[1]) * dy) / L2
                if t <= 0 or t >= 1:
                    continue
                qx, qy = a[0] + t * dx, a[1] + t * dy
                if abs(qx - p[0]) < eps and abs(qy - p[1]) < eps \
                        and max(abs(p[0] - a[0]), abs(p[1] - a[1])) > eps \
                        and max(abs(p[0] - b[0]), abs(p[1] - b[1])) > eps:
                    cut = p
                    break
            if cut:
                new += [(a, cut, wd, ly), (cut, b, wd, ly)]
                changed = True
            else:
                new.append((a, b, wd, ly))
        out = new
        if not changed:
            return out


n_split = 0
for name in list(wires):
    before = len(wires[name])
    wires[name] = split_t_junctions(wires[name], vias.get(name, []))
    n_split += len(wires[name]) - before

# ---- .brd を組み立てる
f = lambda v: ('%.4f' % v).rstrip('0').rstrip('.')
eagle = ET.Element('eagle', version=root.get('version', '9.6.2'))
d = ET.SubElement(eagle, 'drawing')
d.append(drawing.find('settings'))
d.append(drawing.find('grid'))
d.append(drawing.find('layers'))
board = ET.SubElement(d, 'board')

plain = ET.SubElement(board, 'plain')
for w in B['bw']:
    ET.SubElement(plain, 'wire', x1=f(w['x1']), y1=f(w['y1']), x2=f(w['x2']), y2=f(w['y2']), width='0', layer='20')
for h in holes:
    ET.SubElement(plain, 'hole', x=f(h['x']), y=f(h['y']), drill=f(h['drill']))
    # ネジ頭とワッシャの範囲は銅箔・ビアを置かない（41 表禁止、42 裏禁止、43 ビア禁止）
    r = h['keepout'] / 2
    for ly in ('41', '42', '43'):
        ET.SubElement(plain, 'circle', x=f(h['x']), y=f(h['y']), radius=f(r / 2), width=f(r), layer=ly)

libs = ET.SubElement(board, 'libraries')
used = {}
for name, (lib, pkg, val, con) in parts.items():
    used.setdefault(lib, set()).add(pkg)
for lib, ps in sorted(used.items()):
    le = ET.SubElement(libs, 'library', name=lib)
    pe = ET.SubElement(le, 'packages')
    for p in sorted(ps):
        pe.append(pkgs[lib][p])

ET.SubElement(board, 'attributes')
ET.SubElement(board, 'variantdefs')
cl = ET.SubElement(board, 'classes')
for c in sch.find('classes'):
    ce = ET.SubElement(cl, 'class', number=c.get('number'), name=c.get('name'),
                       width=c.get('width', '0'), drill=c.get('drill', '0'))
    ET.SubElement(ce, 'clearance', **{'class': c.get('number'), 'value': '0.2'})

# 設計ルール（一般的な基板メーカーの 2 層標準。Fusion の既定のままだと
# ドリル 0.35mm・ランド幅 8mil・外形から 40mil で、0.3mm ビアや端の部品が全部エラーになる）
DR = {
    'layerSetup': '(1*16)',
    'mdWireWire': '0.2mm', 'mdWirePad': '0.2mm', 'mdWireVia': '0.2mm',
    'mdPadPad': '0.2mm', 'mdPadVia': '0.2mm', 'mdViaVia': '0.2mm',
    'mdSmdPad': '0.2mm', 'mdSmdVia': '0.2mm', 'mdSmdSmd': '0.2mm',
    'mdCopperDimension': '0.25mm', 'mdDrill': '0.25mm',
    'msWidth': '0.15mm', 'msDrill': '0.3mm', 'msMicroVia': '0.3mm',
    'rvPadTop': '0.25', 'rvPadInner': '0.25', 'rvPadBottom': '0.25',
    'rvViaOuter': '0.25', 'rvViaInner': '0.25',
    'rlMinPadTop': '0.15mm', 'rlMaxPadTop': '0.5mm', 'rlMinPadInner': '0.15mm', 'rlMaxPadInner': '0.5mm',
    'rlMinPadBottom': '0.15mm', 'rlMaxPadBottom': '0.5mm',
    'rlMinViaOuter': '0.15mm', 'rlMaxViaOuter': '0.5mm', 'rlMinViaInner': '0.15mm', 'rlMaxViaInner': '0.5mm',
}
dre = ET.SubElement(board, 'designrules', name='E001 2layer')
ET.SubElement(dre, 'description', language='en').text = '2 layers, 0.2mm clearance, 0.3mm via drill, 0.15mm annular ring'
for k, v in DR.items():
    ET.SubElement(dre, 'param', name=k, value=v)

els = ET.SubElement(board, 'elements')
for name in sorted(parts):
    lib, pkg, val, con = parts[name]
    e = B['els'][name]
    rot = ('M' if e.get('m') else '') + 'R%d' % (round(e['a']) % 360)
    ee = ET.SubElement(els, 'element', name=name, library=lib, package=pkg, value=val,
                       x=f(e['x']), y=f(e['y']), rot=rot)
    for an, av in part_attrs[name]:
        ET.SubElement(ee, 'attribute', name=an, value=av, x=f(e['x']), y=f(e['y']),
                      size='1.27', layer='27', display='off')

sigs = ET.SubElement(board, 'signals')
outline = []
for w in B['bw']:
    outline.append((w['x1'], w['y1']))
for name in sorted(nets):
    cls, refs = nets[name]
    if not refs:
        continue
    s = ET.SubElement(sigs, 'signal', name=name, **{'class': cls})
    for el, pad in sorted(refs):
        ET.SubElement(s, 'contactref', element=el, pad=pad)
    for (a, b, wd, ly) in wires.get(name, []):
        ET.SubElement(s, 'wire', x1=f(a[0]), y1=f(a[1]), x2=f(b[0]), y2=f(b[1]), width=f(wd), layer=str(ly))
    for (x, y, dia, dr) in vias.get(name, []):
        ET.SubElement(s, 'via', x=f(x), y=f(y), extent='1-16', drill=f(dr), diameter=f(dia))
    if name == 'GND':
        # 表裏の GND ベタ（塗りは Fusion で ratsnest を実行して作る）
        for ly in ('1', '16'):
            pg = ET.SubElement(s, 'polygon', width='0.3', layer=ly, isolate='0.3', rank='1')
            for (x, y) in outline:
                ET.SubElement(pg, 'vertex', x=f(x), y=f(y))

ET.indent(eagle)
with open(out_path, 'w', encoding='utf-8') as fo:
    fo.write('<?xml version="1.0" encoding="utf-8"?>\n<!DOCTYPE eagle SYSTEM "eagle.dtd">\n')
    fo.write(ET.tostring(eagle, encoding='unicode'))
nw = sum(len(v) for v in wires.values()); nv = sum(len(v) for v in vias.values())
na = sum(len(v) for v in part_attrs.values())
print('elements', len(parts), 'signals', len(sigs), 'wires', nw, 'vias', nv,
      'T-junction splits', n_split, 'attributes', na)
