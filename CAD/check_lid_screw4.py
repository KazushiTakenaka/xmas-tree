# -*- coding: utf-8 -*-
"""4本目の底蓋ネジの追加後の干渉チェック（Fusion 内部、読取のみ）。

AS001 の M005/M006 は原点合わせ（単位変換）で配置されているので、開いている M005/M006/M007 の
最新形状（未保存でも可）を AS001 の他の部品と同じ座標で比べられる。
"""
import adsk.core, adsk.fusion

TB = adsk.fusion.TemporaryBRepManager.get()


def _design(app, name):
    d = [x for x in app.documents if x.name == name][0]
    return adsk.fusion.Design.cast(d.products.itemByProductType('DesignProductType'))


def _solids(comp):
    return [TB.copy(b) for b in comp.bRepBodies if b.isSolid and b.isVisible]


def _vol(a, b):
    a = TB.copy(a)
    if not a.boundingBox.intersects(b.boundingBox):
        return 0.0
    TB.booleanOperation(a, b, adsk.fusion.BooleanTypes.IntersectionBooleanType)
    return a.volume * 1000 if a.isValid else 0.0  # mm3


def main():
    app = adsk.core.Application.get()
    root = _design(app, 'AS001_クリスマスツリー').rootComponent
    parts = {
        'M005_角型台座': _solids(_design(app, 'M005_角型台座').rootComponent),
        'M006_底蓋_9V電池': _solids(_design(app, 'M006_底蓋_9V電池').rootComponent),
    }
    m007 = _solids(_design(app, 'M007_底蓋_単4電池4本').rootComponent)
    # AS001 の他の部品（M005/M006 以外）を全体座標でコピー
    for o in root.occurrences:
        if o.name.startswith(('M005', 'M006')) or not o.isLightBulbOn:
            continue
        bodies = []
        for b in o.component.bRepBodies:
            if b.isSolid: bodies.append(TB.copy(b.createForAssemblyContext(o)))
        for oo in o.component.allOccurrences:
            p = oo.createForAssemblyContext(o)
            for b in oo.component.bRepBodies:
                if b.isSolid and b.isVisible: bodies.append(TB.copy(b.createForAssemblyContext(p)))
        parts[o.name] = bodies
    names = list(parts)
    hits = []
    for i in range(len(names)):
        for j in range(i + 1, len(names)):
            v = sum(_vol(a, b) for a in parts[names[i]] for b in parts[names[j]])
            if v > 1e-3:
                hits.append((names[i], names[j], round(v, 3)))
    print('部品数', len(names), '干渉', len(hits))
    for h in hits: print('  ', h)
    # M007（AS001 には入っていない）は台座・単4の想定外形・ボルトとの関係を見る
    base = parts['M005_角型台座']
    print('M007 x M005', round(sum(_vol(a, b) for a in m007 for b in base), 3))
    bolt4 = [n for n in names if n.endswith(':8')]
    for n in bolt4:
        print('M007 x', n, round(sum(_vol(a, b) for a in m007 for b in parts[n]), 3))
