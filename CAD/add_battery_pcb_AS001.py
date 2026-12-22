# -*- coding: utf-8 -*-
"""AS001_クリスマスツリー に P001_9V電池・E003 制御基板（3D PCB）・基板固定ボルト4本を入れる（Fusion 内部で実行）。"""
import adsk.core, adsk.fusion

M = 0.1
PCB_FILE_ID = 'urn:adsk.wipprod:dm.lineage:58hMtVrrRvefw5V6vUjh0Q'   # E003_クリスマスツリー制御基板（f3d）


def main():
    app = adsk.core.Application.get()
    doc = [d for d in app.documents if d.name.startswith('AS001_クリスマスツリー')][0]
    doc.activate()
    des = adsk.fusion.Design.cast(doc.products.itemByProductType('DesignProductType'))
    root = des.rootComponent
    occ = lambda p: [o for o in root.occurrences if o.name.startswith(p)]
    if occ('P001_9V電池') or occ('E003_'):
        raise RuntimeError('すでに入っています')
    folder = [f for f in doc.dataFile.parentFolder.dataFolders if f.name == '部品'][0]
    files = {f.name: f for f in folder.dataFiles}
    base = occ('M005_角型台座')[0]; lid = occ('M006_底蓋_9V電池')[0]
    bp = base.component.parentDesign.userParameters; lp = lid.component.parentDesign.userParameters
    vb = lambda n: bp.itemByName(n).value * 10; vl = lambda n: lp.itemByName(n).value * 10

    def mat(x, y, z, rot_from=None):
        m = rot_from.copy() if rot_from else adsk.core.Matrix3D.create()
        m.translation = adsk.core.Vector3D.create(x * M, y * M, z * M)
        return m

    # 電池：底蓋の上、リブの間。-Y 端を battery_y0 に、+Y 側が端子
    bat = root.occurrences.addByInsert(files['P001_9V電池'], mat(vl('battery_center_x'), vl('battery_y0'), 0), True)
    # 基板：E003 の 3D PCB は基板の左下の角が原点、下面 z=0
    pcb_file = app.data.findFileById(PCB_FILE_ID)
    pcb = root.occurrences.addByInsert(pcb_file, mat(vb('pcb_x0'), vb('pcb_y0'), vb('pcb_bottom_z')), True)
    # 基板固定ボルト：既存ボルトと同じ向き（頭が下）。頭の下面を基板の裏（銅箔 0.09 mm 分を見込む）に当てる
    old_bolt = sorted(occ('六角穴付ボルト_ISO4762_M3x6'), key=lambda o: o.name)[0]
    bolt_file = old_bolt.documentReference.dataFile
    rot = old_bolt.transform2.copy()
    ins = vb('pcb_hole_inset'); x0 = vb('pcb_x0'); y0 = vb('pcb_y0'); L = vb('pcb_length'); W = vb('pcb_width')
    zb = vb('pcb_bottom_z') - 0.09
    bolts = []
    for x, y in ((x0 + ins, y0 + ins), (x0 + L - ins, y0 + ins), (x0 + ins, y0 + W - ins), (x0 + L - ins, y0 + W - ins)):
        bolts.append(root.occurrences.addByInsert(bolt_file, mat(x, y, zb, rot), True))
    if des.snapshots.hasPendingSnapshot:
        des.snapshots.add()

    def abj(o1, o2, name):
        i = root.asBuiltJoints.createInput(o1, o2, None)
        i.setAsRigidJointMotion()
        j = root.asBuiltJoints.add(i); j.name = name
    abj(bat, lid, '電池_底蓋リブ_置き')
    abj(pcb, base, '基板_台座柱_ねじ固定')
    names = ['正面右', '背面右', '正面左', '背面左']
    for o, n in zip(bolts, names):
        abj(o, pcb, f'基板ボルト_{n}_基板_固定')
    print('inserted', bat.name, pcb.name, [b.name for b in bolts])
