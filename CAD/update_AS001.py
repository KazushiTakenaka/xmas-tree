# -*- coding: utf-8 -*-
"""AS001_クリスマスツリー の台座・底蓋を M005_角型台座 / M006_底蓋_9V電池 に差し替える（Fusion 内部で実行）。"""
import adsk.core, adsk.fusion

M = 0.1  # mm -> cm


def _occ(root, prefix):
    r = [o for o in root.occurrences if o.name.startswith(prefix)]
    return r


def main():
    app = adsk.core.Application.get()
    des = adsk.fusion.Design.cast(app.activeProduct)
    assert app.activeDocument.name.startswith('AS001_クリスマスツリー')
    root = des.rootComponent
    folder = [f for f in app.activeDocument.dataFile.parentFolder.dataFolders if f.name == '部品'][0]
    files = {f.name: f for f in folder.dataFiles}

    # 1. 古い台座・底蓋に関わる現状固定ジョイントを削除（星と外殻の間は残す）
    for j in list(root.asBuiltJoints):
        if j.name != '星_外殻タブ_差し込み固定':
            j.deleteMe()
    # 2. 古い台座・底蓋を外す（M002/M003 のファイル自体は残す）
    for o in _occ(root, 'M002_台座') + _occ(root, 'M003_底蓋'):
        o.deleteMe()

    # 3. 新しい台座と底蓋を、原点どうしを合わせてリンク挿入
    I = adsk.core.Matrix3D.create()
    base = root.occurrences.addByInsert(files['M005_角型台座'], I, True)
    lid = root.occurrences.addByInsert(files['M006_底蓋_9V電池'], adsk.core.Matrix3D.create(), True)
    base.isGrounded = True

    bp = base.component.parentDesign.userParameters
    v = lambda n: bp.itemByName(n).value * 10
    base_h, sock = v('base_height'), v('shell_socket_depth')
    lx = v('base_inner_length') / 2 - v('lid_boss_inset'); ly = v('base_inner_width') / 2 - v('lid_boss_inset')

    # 4. 外殻と星を新しい高さへ（外殻の下端＝溝の底）
    shell = _occ(root, 'M001_ツリー外殻')[0]; star = _occ(root, 'M004_星')[0]
    dz = (base_h - sock) - shell.transform2.translation.z * 10
    for o in (shell, star):
        t = o.transform2; tr = t.translation
        t.translation = adsk.core.Vector3D.create(tr.x, tr.y, tr.z + dz * M)
        o.transform2 = t
    # 5. ボルト3本を底蓋の座ぐりへ（向き・高さ z=-1 は今のまま。座ぐりの底 = -3 + 2）
    bolts = sorted(_occ(root, '六角穴付ボルト_ISO4762_M3x6'), key=lambda o: o.name)
    for o, (x, y) in zip(bolts, [(-lx, -ly), (-lx, ly), (lx, ly)]):
        t = o.transform2; tr = t.translation
        t.translation = adsk.core.Vector3D.create(x * M, y * M, tr.z)
        o.transform2 = t
    if des.snapshots.hasPendingSnapshot:
        des.snapshots.add()

    # 6. 現状固定ジョイント
    def abj(o1, o2, name):
        i = root.asBuiltJoints.createInput(o1, o2, None)
        i.setAsRigidJointMotion()
        j = root.asBuiltJoints.add(i); j.name = name
        return j
    abj(shell, base, '外殻_台座_差し込み固定')
    abj(lid, base, '底蓋_台座_ボルト固定')
    for k, o in enumerate(bolts, 1):
        abj(o, lid, f'ボルト{k}_底蓋_座ぐり固定')
    print('dz', round(dz, 3), 'bolts', [(o.name, [round(c * 10, 2) for c in o.transform2.translation.asArray()]) for o in bolts])
