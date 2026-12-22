# -*- coding: utf-8 -*-
"""なべ頭タッピングねじへの差し替え後の干渉チェック（Fusion 内部、読取のみ）。

AS001 の全部品を全体座標で比べる。ねじと柱の下穴（φ2.5）の重なりは、タッピングねじが
下穴を広げてねじ込む意図した重なりなので、別に分けて出す。
M007 が開いていれば、M006 と同じ位置（原点合わせ）に置いたとして台座・ねじと比べる。
"""
import adsk.core, adsk.fusion

TB = adsk.fusion.TemporaryBRepManager.get()
SCREW = 'なべ頭タッピンねじ_'


def _vol(a, b):
    if not a.boundingBox.intersects(b.boundingBox):
        return 0.0
    a = TB.copy(a)
    TB.booleanOperation(a, b, adsk.fusion.BooleanTypes.IntersectionBooleanType)
    return a.volume * 1000 if a.isValid else 0.0  # mm3


def _bodies(o):
    out = [TB.copy(b.createForAssemblyContext(o)) for b in o.component.bRepBodies if b.isSolid]
    for oo in o.component.allOccurrences:
        p = oo.createForAssemblyContext(o)
        out += [TB.copy(b.createForAssemblyContext(p)) for b in oo.component.bRepBodies if b.isSolid and b.isVisible]
    return out


def main():
    app = adsk.core.Application.get()
    docs = {d.name: d for d in app.documents}
    root = adsk.fusion.Design.cast(docs['AS001_クリスマスツリー'].products.itemByProductType('DesignProductType')).rootComponent
    parts = {o.name: _bodies(o) for o in root.occurrences if o.isLightBulbOn}
    names = list(parts)
    hits, intended = [], []
    for i in range(len(names)):
        for j in range(i + 1, len(names)):
            v = sum(_vol(a, b) for a in parts[names[i]] for b in parts[names[j]])
            if v > 1e-3:
                pair = (names[i], names[j], round(v, 3))
                screw = [n for n in pair[:2] if n.startswith(SCREW)]
                (intended if screw and any(n.startswith('M005') for n in pair[:2]) else hits).append(pair)
    print('部品数', len(names), '想定外の干渉', len(hits))
    for h in hits: print('  ', h)
    print('ねじと台座の柱（下穴への食い込み、意図した重なり）')
    for h in intended: print('  ', h)
    if 'M007_底蓋_単4電池4本' in docs:
        d = adsk.fusion.Design.cast(docs['M007_底蓋_単4電池4本'].products.itemByProductType('DesignProductType'))
        m007 = [TB.copy(b) for b in d.rootComponent.bRepBodies if b.isSolid]
        for n in names:
            if n.startswith(('M005', SCREW)):
                v = sum(_vol(a, b) for a in m007 for b in parts[n])
                print('M007 x', n, round(v, 3))
