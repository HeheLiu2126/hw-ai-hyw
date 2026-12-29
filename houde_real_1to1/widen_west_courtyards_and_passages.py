import os
import math
import bpy
import bmesh
from mathutils import Vector

BLEND_PATH = r"D:\blender\houde_real_1to1\houde_real_1to1.blend"
OUT_DIR = r"D:\blender\houde_real_1to1"

bpy.ops.wm.open_mainfile(filepath=BLEND_PATH)
scene = bpy.context.scene

CX_QIUSUO = -41.75
SX_QIUSUO = 0.86
DY_QIUSUO = 5.5


def transform_mesh_verts(obj, predicate_fn, transform_fn):
    """Apply transform_fn(world_co) -> new_world_co to vertices matching predicate_fn(world_co)."""
    if obj is None or obj.type != 'MESH':
        return 0
    mw = obj.matrix_world.copy()
    mwi = mw.inverted()
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    moved = 0
    for v in bm.verts:
        w = mw @ v.co
        if predicate_fn(w):
            nw = transform_fn(w)
            v.co = mwi @ nw
            moved += 1
    if moved > 0:
        bm.normal_update()
        bm.to_mesh(obj.data)
        obj.data.update()
    bm.free()
    return moved


def transform_mesh_islands(obj, rules):
    """
    Separate connected mesh islands (or vertex clusters) by island centroid so every
    sub-element of a building moves cleanly as a rigid piece without tearing faces.
    rules: list of (predicate(cx, cy, cz, minx, maxx, miny, maxy), transform_fn(w))
    """
    if obj is None or obj.type != 'MESH':
        return {}
    mw = obj.matrix_world.copy()
    mwi = mw.inverted()
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    bm.verts.ensure_lookup_table()
    visited = set()
    counts = {i: 0 for i in range(len(rules))}

    for start_v in bm.verts:
        if start_v.index in visited:
            continue
        # BFS connected component
        comp = []
        queue = [start_v]
        visited.add(start_v.index)
        while queue:
            cur = queue.pop()
            comp.append(cur)
            for e in cur.link_edges:
                other = e.other_vert(cur)
                if other.index not in visited:
                    visited.add(other.index)
                    queue.append(other)

        wcoords = [mw @ v.co for v in comp]
        xs = [p.x for p in wcoords]
        ys = [p.y for p in wcoords]
        zs = [p.z for p in wcoords]
        cx = 0.5 * (min(xs) + max(xs))
        cy = 0.5 * (min(ys) + max(ys))
        cz = 0.5 * (min(zs) + max(zs))

        for idx, (pred, tf) in enumerate(rules):
            if pred(cx, cy, cz, min(xs), max(xs), min(ys), max(ys)):
                for v, w in zip(comp, wcoords):
                    v.co = mwi @ tf(w)
                counts[idx] += len(comp)
                break

    bm.normal_update()
    bm.to_mesh(obj.data)
    obj.data.update()
    bm.free()
    return counts


# ---------------------------------------------------------------------------
# 1. Transform West/Central OSM Buildings (Real_West_Central_Buildings_OSM)
# ---------------------------------------------------------------------------
print("1. Widening passages in Real_West_Central_Buildings_OSM...")
west_obj = bpy.data.objects.get("Real_West_Central_Buildings_OSM")
west_rules = [
    # 0: 110m Long Cloister (973975672): X=[-101.8, 8.1], Y=[4.3, 18.9] -> +5.5m North
    (
        lambda cx, cy, cz, x0, x1, y0, y1: x1 < 8.3 and 2.5 <= cy <= 21.0,
        lambda w: Vector((w.x, w.y + 5.5, w.z)),
    ),
    # 1: Twin Academic Wings (973975671 & 973975670): X=[-85.9, 5.7], Y=[-18.4, -3.6] -> -4.5m South
    (
        lambda cx, cy, cz, x0, x1, y0, y1: x1 < 7.5 and -20.5 <= cy <= -2.0,
        lambda w: Vector((w.x, w.y - 4.5, w.z)),
    ),
    # 2: West Sports Hall / Gym (973975669): X=[-99.6, -73.1], Y=[-54.8, -30.2] -> -4.0m West, +2.0m North
    (
        lambda cx, cy, cz, x0, x1, y0, y1: x1 < -71.5 and -56.5 <= cy <= -28.0,
        lambda w: Vector((w.x - 4.0, w.y + 2.0, w.z)),
    ),
    # 3: SW Wing (973975668): X=[-99.2, -54.4], Y=[-80.0, -66.3] -> -4.5m West, -2.5m South
    (
        lambda cx, cy, cz, x0, x1, y0, y1: cx < -50.0 and -82.0 <= cy <= -64.0,
        lambda w: Vector((w.x - 4.5, w.y - 2.5, w.z)),
    ),
    # 4: SE Wing (973975667): X=[-27.3, 17.5], Y=[-80.3, -67.2] -> +4.5m East, -2.5m South
    (
        lambda cx, cy, cz, x0, x1, y0, y1: -30.0 <= cx <= 20.0 and -82.0 <= cy <= -64.0,
        lambda w: Vector((w.x + 4.5, w.y - 2.5, w.z)),
    ),
]
west_counts = transform_mesh_islands(west_obj, west_rules)
print("   Moved OSM building verts by zone:", west_counts)


# ---------------------------------------------------------------------------
# 2. Transform Qiusuo Hall (Facade, Solid Body, 24 Windows, Signage & Details)
# ---------------------------------------------------------------------------
print("2. Adjusting Qiusuo Hall (width 0.86x around X=-41.75, +5.5m North)...")
q_tf = lambda w: Vector((CX_QIUSUO + (w.x - CX_QIUSUO) * SX_QIUSUO, w.y + DY_QIUSUO, w.z))

col_03 = bpy.data.collections.get("03_PhotoMatched_SouthGate_Confucius_Qiusuo")
if col_03:
    for obj in col_03.objects:
        if any(k in obj.name for k in ["Qiusuo_PhotoFacade", "QiusuoWin_", "Qiusuo_SolidBody"]):
            n = transform_mesh_verts(obj, lambda w: True, q_tf)

# Qiusuo portion inside Real_Confucius_Qiusuo_PhotoDetails (y > -66.0 keeps Confucius Plaza anchored)
cq_det = bpy.data.objects.get("Real_Confucius_Qiusuo_PhotoDetails")
if cq_det:
    cq_rules = [
        (lambda cx, cy, cz, x0, x1, y0, y1: cy > -65.5, q_tf),
    ]
    c_cq = transform_mesh_islands(cq_det, cq_rules)
    print("   Moved Qiusuo detail verts:", c_cq)

# 3D Text objects on Qiusuo Hall
for tname in ["Real_Qiusuo_RoofText_Left", "Real_Qiusuo_RoofText_Right", "Real_Qiusuo_PorticoTitle"]:
    tobj = bpy.data.objects.get(tname)
    if tobj:
        tobj.location.x = CX_QIUSUO + (tobj.location.x - CX_QIUSUO) * SX_QIUSUO
        tobj.location.y += DY_QIUSUO

# Qiusuo East Gable inside Real_QiusuoEastGable_Badminton_Skyline
gable_obj = bpy.data.objects.get("Real_QiusuoEastGable_Badminton_Skyline")
if gable_obj:
    # Qiusuo east edge moved from -11.8 to CX_QIUSUO + (-11.8 - CX_QIUSUO)*0.86 = -16.0 (dx = -4.2)
    dx_gable = (CX_QIUSUO + (-11.8 - CX_QIUSUO) * SX_QIUSUO) - (-11.8)
    gable_rules = [
        (
            lambda cx, cy, cz, x0, x1, y0, y1: -20.0 <= cx <= -7.0 and -62.0 <= cy <= -40.0,
            lambda w: Vector((w.x + dx_gable, w.y + DY_QIUSUO, w.z)),
        ),
    ]
    c_gb = transform_mesh_islands(gable_obj, gable_rules)
    print("   Moved Qiusuo East Gable verts:", c_gb)


# ---------------------------------------------------------------------------
# 3. Sync Blue Barrel-Vault Gym Roof & Campus AC Units (06B)
# ---------------------------------------------------------------------------
print("3. Syncing Gym blue barrel-vault roof & West/South AC units...")
det_obj = bpy.data.objects.get("Real_Campus_ACUnits_Badminton_GymRoof")
if det_obj:
    det_rules = [
        # Gym blue barrel-vault roof + gym ACs
        (
            lambda cx, cy, cz, x0, x1, y0, y1: x1 < -71.0 and -56.5 <= cy <= -28.0,
            lambda w: Vector((w.x - 4.0, w.y + 2.0, w.z)),
        ),
        # Long Cloister ACs
        (
            lambda cx, cy, cz, x0, x1, y0, y1: x1 < 8.5 and 1.0 <= cy <= 20.0,
            lambda w: Vector((w.x, w.y + 5.5, w.z)),
        ),
        # Twin Wings ACs
        (
            lambda cx, cy, cz, x0, x1, y0, y1: x1 < 7.5 and -21.5 <= cy <= -1.5,
            lambda w: Vector((w.x, w.y - 4.5, w.z)),
        ),
        # SW Wing ACs
        (
            lambda cx, cy, cz, x0, x1, y0, y1: cx < -50.0 and -82.0 <= cy <= -64.0,
            lambda w: Vector((w.x - 4.5, w.y - 2.5, w.z)),
        ),
        # SE Wing ACs
        (
            lambda cx, cy, cz, x0, x1, y0, y1: -30.0 <= cx <= 20.0 and -82.0 <= cy <= -64.0,
            lambda w: Vector((w.x + 4.5, w.y - 2.5, w.z)),
        ),
    ]
    c_det = transform_mesh_islands(det_obj, det_rules)
    print("   Synced Gym roof & AC verts:", c_det)

bpy.ops.wm.save_as_mainfile(filepath=BLEND_PATH)
print("Saved widened 1:1 campus blend:", BLEND_PATH)


# ---------------------------------------------------------------------------
# 4. Render Matching High-Angle Overview (same angle as image_3e8890.jpg)
# ---------------------------------------------------------------------------
cam_data = bpy.data.cameras.new("Widened_Overview_CamData")
cam_data.lens = 28.0
cam_data.clip_start = 0.25
cam_data.clip_end = 1500.0
cam_obj = bpy.data.objects.new("Widened_Overview_Cam", cam_data)
scene.collection.objects.link(cam_obj)
cam_obj.location = Vector((-135.0, -105.0, 145.0))
direction = Vector((-25.0, -30.0, 4.0)) - cam_obj.location
cam_obj.rotation_euler = direction.to_track_quat('-Z', 'Y').to_euler()
scene.camera = cam_obj
scene.render.resolution_x = 1440
scene.render.resolution_y = 960
scene.render.resolution_percentage = 100
scene.render.image_settings.file_format = 'PNG'
out_path = os.path.join(OUT_DIR, "real_14_widened_courtyards_overview.png")
scene.render.filepath = out_path
print("RENDERING WIDENED OVERVIEW: real_14_widened_courtyards_overview.png")
bpy.ops.render.render(write_still=True)

bpy.data.objects.remove(cam_obj, do_unlink=True)
bpy.data.cameras.remove(cam_data, do_unlink=True)
bpy.ops.wm.save_as_mainfile(filepath=BLEND_PATH)
print("HOUDE_REAL_1TO1_WIDEN_DONE")
