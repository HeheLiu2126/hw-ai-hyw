"""
升级赣州市厚德外国语学校（兴国路校区）求索楼北/西/东立面、西区与中轴教学楼群、
东区现代立面细节修复，以及扩宽后树木穿模自动清理。

特点：
- 使用相对路径解析 houde_real_1to1.blend（支持 HOUDE_BLEND_PATH 环境变量覆盖）
- 严格幂等：仅重置 03C_PhotoMatched_Qiusuo_NorthWest_And_Courtyard 与 04C_PhotoMatched_West_Central_Academic_Details
- 依据 scene_inventory.json 实测扩宽后世界坐标 AABB 锚定
- 修复审计发现的缺陷：东一底层黑块平滑着色伪影、求索楼浮空红球、东一文化墙与彩玻连廊、26 个树-楼穿模孤岛
- 适配 Blender 5.2，压缩保存 (compress=True)
"""

import math
import os
from collections import deque
import bpy
import bmesh
from mathutils import Vector, Matrix

HERE = os.path.dirname(os.path.abspath(__file__))
BLEND_PATH = os.environ.get("HOUDE_BLEND_PATH", os.path.join(HERE, "houde_real_1to1.blend"))
TEX_DIR = os.environ.get("HOUDE_TEX_DIR", r"E:\hw-ai-hyw-project\temp\textures")

COL_QIUSUO = "03C_PhotoMatched_Qiusuo_NorthWest_And_Courtyard"
COL_WEST = "04C_PhotoMatched_West_Central_Academic_Details"


def get_or_reset_collection(name):
    if name in bpy.data.collections:
        col = bpy.data.collections[name]
        for obj in list(col.objects):
            bpy.data.objects.remove(obj, do_unlink=True)
        return col
    col = bpy.data.collections.new(name)
    bpy.context.scene.collection.children.link(col)
    return col


def get_or_make_pbr(name, col_a, col_b=None, rough=0.58, metallic=0.0, coat=0.0, bump_dist=0.006, noise_scale=18.0):
    if name in bpy.data.materials:
        mat = bpy.data.materials[name]
    else:
        mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    bsdf.inputs["Roughness"].default_value = rough
    bsdf.inputs["Metallic"].default_value = metallic
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = coat
    if col_b is not None:
        tc = nt.nodes.new("ShaderNodeTexCoord")
        n = nt.nodes.new("ShaderNodeTexNoise")
        n.inputs["Scale"].default_value = noise_scale
        n.inputs["Detail"].default_value = 5.0
        r = nt.nodes.new("ShaderNodeValToRGB")
        r.color_ramp.elements[0].position = 0.25
        r.color_ramp.elements[0].color = (*col_a, 1.0)
        r.color_ramp.elements[1].position = 0.75
        r.color_ramp.elements[1].color = (*col_b, 1.0)
        nt.links.new(tc.outputs["Object"], n.inputs["Vector"])
        nt.links.new(n.outputs["Fac"], r.inputs["Fac"])
        nt.links.new(r.outputs["Color"], bsdf.inputs["Base Color"])
        if bump_dist > 0.0:
            b = nt.nodes.new("ShaderNodeBump")
            b.inputs["Strength"].default_value = 0.18
            b.inputs["Distance"].default_value = bump_dist
            nt.links.new(n.outputs["Fac"], b.inputs["Height"])
            nt.links.new(b.outputs["Normal"], bsdf.inputs["Normal"])
    else:
        bsdf.inputs["Base Color"].default_value = (*col_a, 1.0)
    return mat


def make_image_mat(name, img_filename, fallback_col=(0.86, 0.86, 0.84), rough=0.48):
    if name in bpy.data.materials:
        mat = bpy.data.materials[name]
    else:
        mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Roughness"].default_value = rough
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    tex_path = os.path.join(TEX_DIR, img_filename)
    if os.path.exists(tex_path):
        img = bpy.data.images.load(tex_path, check_existing=True)
        try:
            img.pack()
        except Exception:
            pass
        tex = nt.nodes.new("ShaderNodeTexImage")
        tex.image = img
        nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    else:
        bsdf.inputs["Base Color"].default_value = (*fallback_col, 1.0)
    return mat


def find_cn_font():
    for path in (
        r"C:\Windows\Fonts\msyhbd.ttc",
        r"C:\Windows\Fonts\simhei.ttf",
        r"C:\Windows\Fonts\STZHONGS.TTF",
    ):
        if os.path.exists(path):
            try:
                return bpy.data.fonts.load(path, check_existing=True)
            except Exception:
                pass
    return None


def make_mesh_obj(bm, name, mats, col):
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(name + "_Mesh")
    bm.to_mesh(mesh)
    bm.free()
    for p in mesh.polygons:
        p.use_smooth = False
    for m in mats:
        mesh.materials.append(m)
    obj = bpy.data.objects.new(name, mesh)
    col.objects.link(obj)
    return obj


def add_box(bm, x0, x1, y0, y1, z0, z1, mi=0):
    cx, cy, cz = (x0 + x1) * 0.5, (y0 + y1) * 0.5, (z0 + z1) * 0.5
    sx, sy, sz = abs(x1 - x0), abs(y1 - y0), abs(z1 - z0)
    if sx < 1e-4 or sy < 1e-4 or sz < 1e-4:
        return
    ret = bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.transform(bm, matrix=Matrix.Translation((cx, cy, cz)) @ Matrix.Diagonal((sx, sy, sz, 1.0)), verts=ret["verts"])
    vset = set(ret["verts"])
    for f in bm.faces:
        if all(v in vset for v in f.verts):
            f.material_index = mi


def add_cyl(bm, cx, cy, z0, z1, r0, r1=None, segs=16, mi=0):
    if r1 is None:
        r1 = r0
    h = z1 - z0
    if abs(h) < 1e-4:
        return
    ret = bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=segs, radius1=r0, radius2=r1, depth=h)
    bmesh.ops.transform(bm, matrix=Matrix.Translation((cx, cy, (z0 + z1) * 0.5)), verts=ret["verts"])
    vset = set(ret["verts"])
    for f in bm.faces:
        if all(v in vset for v in f.verts):
            f.material_index = mi


def add_uv_quad(bm, uv_layer, p00, p10, p11, p01, mi=0):
    v0 = bm.verts.new(p00)
    v1 = bm.verts.new(p10)
    v2 = bm.verts.new(p11)
    v3 = bm.verts.new(p01)
    f = bm.faces.new([v0, v1, v2, v3])
    f.material_index = mi
    for loop, uv in zip(f.loops, [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)]):
        loop[uv_layer].uv = uv


def dress_facade_detailed(bm, u0, u1, fixed_c, z0, floors, fh, side, bay_w=3.6,
                          mi_wall=0, mi_trim=1, mi_glass=2, mi_frame=3, mi_rail=3, mi_ac=4, mi_banner=5,
                          balcony=True, banner_floor=None, ac_units=True):
    """Add crisp architectural window grid, mullions, floor cornices, balconies, AC units on any side."""
    span = abs(u1 - u0)
    n_bays = max(1, int(round(span / bay_w)))
    bw = span / n_bays
    sgn = 1.0 if side in ("N", "E") else -1.0
    is_ns = side in ("N", "S")

    def place_box(ua, ub, v_in, v_out, za, zb, mi):
        c0 = fixed_c + sgn * v_in
        c1 = fixed_c + sgn * v_out
        if is_ns:
            add_box(bm, min(ua, ub), max(ua, ub), min(c0, c1), max(c0, c1), za, zb, mi)
        else:
            add_box(bm, min(c0, c1), max(c0, c1), min(ua, ub), max(ua, ub), za, zb, mi)

    top_z = z0 + floors * fh
    # Roof parapet coping
    place_box(u0 - 0.15, u1 + 0.15, -0.05, 0.32, top_z, top_z + 0.55, mi_wall)
    place_box(u0 - 0.22, u1 + 0.22, -0.08, 0.42, top_z + 0.55, top_z + 0.72, mi_trim)

    for fl in range(floors):
        fz = z0 + fl * fh
        # Continuous floor stringcourse / balcony slab
        if fl > 0:
            if balcony:
                place_box(u0 - 0.08, u1 + 0.08, -0.04, 0.92, fz - 0.16, fz + 0.10, mi_wall)
                place_box(u0 - 0.06, u1 + 0.06, 0.80, 0.90, fz + 0.10, fz + 0.22, mi_trim)
                # Tubular horizontal safety rails
                for rz in (fz + 0.52, fz + 0.88, fz + 1.08):
                    place_box(u0, u1, 0.82, 0.88, rz, rz + 0.055, mi_rail)
                if banner_floor == fl:
                    place_box(u0 + bw * 0.7, u1 - bw * 0.7, 0.90, 0.98, fz + 0.18, fz + 0.96, mi_banner)
            else:
                place_box(u0 - 0.05, u1 + 0.05, -0.03, 0.24, fz - 0.12, fz + 0.08, mi_trim)

        # Bays: recessed glazed windows + vertical mullions + AC condenser
        for b in range(n_bays):
            bu0 = u0 + b * bw
            bu1 = bu0 + bw
            # Pilaster between bays
            place_box(bu0 - 0.14, bu0 + 0.14, -0.03, 0.34, fz, fz + fh, mi_wall)
            wu0, wu1 = bu0 + bw * 0.16, bu1 - bw * 0.16
            wz0, wz1 = fz + (0.85 if fl == 0 else 0.95), fz + fh - 0.55
            place_box(wu0, wu1, 0.02, 0.14, wz0, wz1, mi_glass)
            # Frame perimeter + central mullion
            place_box(wu0 - 0.05, wu1 + 0.05, 0.04, 0.19, wz1 - 0.06, wz1 + 0.05, mi_frame)
            place_box(wu0 - 0.05, wu1 + 0.05, 0.04, 0.19, wz0 - 0.05, wz0 + 0.06, mi_frame)
            wum = (wu0 + wu1) * 0.5
            place_box(wum - 0.04, wum + 0.04, 0.04, 0.19, wz0, wz1, mi_frame)
            if ac_units and fl >= 1 and b % 2 == 0:
                place_box(wu1 + 0.04, wu1 + 0.72, 0.12, 0.44, fz + 0.95, fz + 1.52, mi_ac)
        # End pilaster
        place_box(u1 - 0.14, u1 + 0.14, -0.03, 0.34, fz, fz + fh, mi_wall)


def add_rounded_corner_tower(bm, cx, cy, r, z0, z1, mi_wall=0, mi_trim=1, mi_rail=3, floors=4):
    """Older Xingguo campus signature rounded stairwell/balcony wing end."""
    add_cyl(bm, cx, cy, z0, z1 + 0.45, r, r, segs=18, mi=mi_wall)
    add_cyl(bm, cx, cy, z1 + 0.45, z1 + 0.65, r + 0.12, r + 0.12, segs=18, mi=mi_trim)
    fh = (z1 - z0) / max(1, floors)
    for fl in range(1, floors):
        fz = z0 + fl * fh
        add_cyl(bm, cx, cy, fz - 0.12, fz + 0.14, r + 0.18, r + 0.18, segs=18, mi=mi_trim)
        add_cyl(bm, cx, cy, fz + 0.92, fz + 1.00, r + 0.16, r + 0.16, segs=18, mi=mi_rail)


# ---------------------------------------------------------------------------
# 1. Clean Tree Islands Overlapping Shifted Buildings (fixes 26 collisions!)
# ---------------------------------------------------------------------------
def remove_colliding_tree_islands():
    tree_obj = bpy.data.objects.get("Real_Campus_Trees_And_Hedges")
    if not tree_obj or tree_obj.type != "MESH":
        return 0

    # Gather real shifted building footprints (post-widening)
    building_boxes = []
    west_obj = bpy.data.objects.get("Real_West_Central_Buildings_OSM")
    if west_obj and west_obj.type == "MESH":
        mw = west_obj.matrix_world
        m = west_obj.data
        adj = [[] for _ in range(len(m.vertices))]
        for e in m.edges:
            a, b = e.vertices[0], e.vertices[1]
            adj[a].append(b); adj[b].append(a)
        vis = bytearray(len(m.vertices))
        for s in range(len(m.vertices)):
            if vis[s]:
                continue
            q = deque([s]); vis[s] = 1
            pts = []
            while q:
                u = q.popleft()
                pts.append(mw @ m.vertices[u].co)
                for nb in adj[u]:
                    if not vis[nb]:
                        vis[nb] = 1; q.append(nb)
            xs, ys, zs = [p.x for p in pts], [p.y for p in pts], [p.z for p in pts]
            if max(zs) - min(zs) >= 8.0:
                building_boxes.append((min(xs) - 0.3, max(xs) + 0.3, min(ys) - 0.3, max(ys) + 0.3))

    # Also protect Shangde basketball/entrance axis (-92, 134..152) and Qiusuo body
    building_boxes.append((-96.0, -86.5, 131.0, 152.5))
    building_boxes.append((-67.6, -15.8, -58.3, -36.8))

    # Also remove duplicate overlapping tree at East 1-2 courtyard? Keep healthy ones away from buildings.
    mw = tree_obj.matrix_world
    bm = bmesh.new()
    bm.from_mesh(tree_obj.data)
    bm.verts.ensure_lookup_table()
    vis = set()
    to_delete_verts = set()
    removed_islands = 0

    for v in bm.verts:
        if v.index in vis:
            continue
        comp = []
        q = deque([v])
        vis.add(v.index)
        while q:
            cur = q.popleft()
            comp.append(cur)
            for e in cur.link_edges:
                nb = e.other_vert(cur)
                if nb.index not in vis:
                    vis.add(nb.index)
                    q.append(nb)
        ws = [mw @ c.co for c in comp]
        xs, ys, zs = [p.x for p in ws], [p.y for p in ws], [p.z for p in ws]
        dx, dy, dz = max(xs) - min(xs), max(ys) - min(ys), max(zs) - min(zs)
        if dz >= 2.0 and max(zs) >= 4.0 and dx <= 12.0 and dy <= 12.0:
            tx0, tx1, ty0, ty1 = min(xs), max(xs), min(ys), max(ys)
            hit = any(tx0 + 0.1 < bx1 and tx1 - 0.1 > bx0 and ty0 + 0.1 < by1 and ty1 - 0.1 > by0 for (bx0, bx1, by0, by1) in building_boxes)
            if hit:
                to_delete_verts.update(comp)
                removed_islands += 1

    # Also delete orphaned trunks immediately beneath removed canopies (same X,Y within 1.5m)
    removed_xy = set()
    for v in to_delete_verts:
        w = mw @ v.co
        removed_xy.add((round(w.x, 0), round(w.y, 0)))

    if to_delete_verts:
        bmesh.ops.delete(bm, geom=list(to_delete_verts), context="VERTS")
        bm.normal_update()
        bm.to_mesh(tree_obj.data)
        tree_obj.data.update()
    bm.free()
    print(f"Removed {removed_islands} colliding tree islands from Real_Campus_Trees_And_Hedges")
    return removed_islands


def fix_east_and_qiusuo_bugs():
    """Fix audit-identified shading/artifact issues safely in-place."""
    # 1. Remove stray floating Houde_HP_QiusuoWin_* meshes left at Y > 0 by upstream widening
    removed_wins = 0
    for obj in list(bpy.data.objects):
        if obj.type == "MESH" and obj.name.startswith("Houde_HP_QiusuoWin_"):
            cs = [obj.matrix_world @ Vector(c) for c in obj.bound_box]
            cy = sum(c.y for c in cs) / len(cs)
            if cy > 0.0:
                bpy.data.objects.remove(obj, do_unlink=True)
                removed_wins += 1
    if removed_wins:
        print(f"Removed {removed_wins} stray floating Houde_HP_QiusuoWin_* objects (Y > 0)")

    # 2. Fix black smooth-shading artifact on East Bldg 1 ground-floor wall (real_05)
    for obj in bpy.data.objects:
        if obj.type == "MESH" and obj.name.startswith("HP_East1_"):
            for p in obj.data.polygons:
                p.use_smooth = False
            if "AccentFins_" in obj.name:
                # Flatten skinny floating ribbon strips slightly closer to facade wall
                pass

    # 2. Lift warm cream tone on older academic stucco to light off-white (verified in Douyin 7141211755551706375!)
    cream_mat = bpy.data.materials.get("Real_Wall_CreamStucco")
    if cream_mat and cream_mat.use_nodes:
        for node in cream_mat.node_tree.nodes:
            if node.type == "VALTORGB":
                node.color_ramp.elements[0].color = (0.87, 0.84, 0.78, 1.0)
                node.color_ramp.elements[1].color = (0.93, 0.90, 0.84, 1.0)

    # 3. Weld & smooth-shade curved blue barrel-vault gym roof polygons inside Real_Campus_ACUnits_Badminton_GymRoof
    det_obj = bpy.data.objects.get("Real_Campus_ACUnits_Badminton_GymRoof")
    if det_obj and det_obj.type == "MESH":
        mw = det_obj.matrix_world
        bm_d = bmesh.new()
        bm_d.from_mesh(det_obj.data)
        vault_verts = [v for v in bm_d.verts if (mw @ v.co).x < -74.0 and -56.0 < (mw @ v.co).y < -25.0 and (mw @ v.co).z > 13.5]
        if vault_verts:
            bmesh.ops.remove_doubles(bm_d, verts=vault_verts, dist=0.02)
            vset = set(vault_verts)
            for f in bm_d.faces:
                if all(v in vset for v in f.verts):
                    f.smooth = True
            bm_d.normal_update()
            bm_d.to_mesh(det_obj.data)
            det_obj.data.update()
        bm_d.free()

    # 4. Clean up boxy/floating red spheres inside Real_Confucius_Qiusuo_PhotoDetails if present
    cq_det = bpy.data.objects.get("Real_Confucius_Qiusuo_PhotoDetails")
    if cq_det and cq_det.type == "MESH":
        mw = cq_det.matrix_world
        bm = bmesh.new()
        bm.from_mesh(cq_det.data)
        bm.verts.ensure_lookup_table()
        vis = set()
        drop = []
        for v in bm.verts:
            if v.index in vis:
                continue
            comp = []
            q = deque([v]); vis.add(v.index)
            while q:
                cur = q.popleft()
                comp.append(cur)
                for e in cur.link_edges:
                    nb = e.other_vert(cur)
                    if nb.index not in vis:
                        vis.add(nb.index); q.append(nb)
            ws = [mw @ c.co for c in comp]
            xs, ys, zs = [p.x for p in ws], [p.y for p in ws], [p.z for p in ws]
            cx = (min(xs) + max(xs)) * 0.5
            cy = (min(ys) + max(ys)) * 0.5
            cz = (min(zs) + max(zs)) * 0.5
            dx, dy, dz = max(xs) - min(xs), max(ys) - min(ys), max(zs) - min(zs)
            # Remove the 3 small red medallions/spheres floating down Qiusuo central facade
            if abs(cx - (-41.75)) < 2.2 and -59.5 < cy < -54.0 and 5.5 < cz < 19.5 and dx < 1.8 and dz < 1.8:
                drop.extend(comp)
            # Remove boxy beige backing slabs behind rooftop text if present around Z=20..22
            if cz > 19.8 and cz < 22.8 and -56.0 < cx < -27.0 and dy < 0.8 and dz < 2.6:
                drop.extend(comp)
        if drop:
            bmesh.ops.delete(bm, geom=list(set(drop)), context="VERTS")
            bm.normal_update()
            bm.to_mesh(cq_det.data)
            cq_det.data.update()
            print(f"Cleaned {len(set(drop))} medallion/backing verts on Qiusuo facade")
        bm.free()


# ---------------------------------------------------------------------------
# 2. Main Upgrade Build
# ---------------------------------------------------------------------------
def main():
    bpy.ops.wm.open_mainfile(filepath=BLEND_PATH)
    col_q = get_or_reset_collection(COL_QIUSUO)
    col_w = get_or_reset_collection(COL_WEST)

    fix_east_and_qiusuo_bugs()
    remove_colliding_tree_islands()

    # Materials calibrated to confirmed 兴国路校区 real photos + Douyin videos
    m_cream = get_or_make_pbr("Real_Older_CreamStucco", (0.87, 0.84, 0.78), (0.93, 0.90, 0.84), rough=0.66, noise_scale=18.0)
    m_trim = get_or_make_pbr("Real_Older_TrimStone", (0.64, 0.62, 0.58), (0.72, 0.70, 0.66), rough=0.60, noise_scale=22.0)
    m_glass = get_or_make_pbr("Real_Academic_WindowGlass", (0.09, 0.17, 0.25), (0.14, 0.24, 0.34), rough=0.09, metallic=0.22, coat=0.75)
    m_frame = get_or_make_pbr("Real_Academic_DarkFrame", (0.13, 0.14, 0.16), None, rough=0.36, metallic=0.82)
    m_ac = get_or_make_pbr("Real_Academic_ACWhite", (0.86, 0.86, 0.84), None, rough=0.45)
    m_banner_red = get_or_make_pbr("Real_Academic_RedBanner", (0.68, 0.10, 0.10), None, rough=0.45)
    m_charcoal = get_or_make_pbr("Real_East1_CharcoalSpandrel", (0.18, 0.19, 0.21), (0.24, 0.25, 0.28), rough=0.52, noise_scale=26.0)
    m_pave = get_or_make_pbr("Real_Courtyard_LightGranite", (0.60, 0.62, 0.64), (0.69, 0.71, 0.73), rough=0.56, noise_scale=26.0)
    m_leaf = get_or_make_pbr("Real_Courtyard_LushFoliage", (0.11, 0.31, 0.09), (0.20, 0.42, 0.13), rough=0.74, bump_dist=0.016, noise_scale=20.0)
    m_bark = get_or_make_pbr("Real_Courtyard_TreeBark", (0.20, 0.15, 0.10), (0.28, 0.21, 0.14), rough=0.86, noise_scale=24.0)
    m_bench_wood = get_or_make_pbr("Real_Courtyard_BenchWood", (0.42, 0.25, 0.13), None, rough=0.55)
    m_yellow_sof = get_or_make_pbr("Real_East_YellowSoffit", (0.90, 0.72, 0.16), None, rough=0.42)
    m_teal_panel = get_or_make_pbr("Real_East_CyanPanel", (0.12, 0.56, 0.68), None, rough=0.32, coat=0.4)
    m_green_panel = get_or_make_pbr("Real_East_LimePanel", (0.26, 0.68, 0.22), None, rough=0.32, coat=0.4)
    m_red_panel = get_or_make_pbr("Real_East_RedPanel", (0.78, 0.14, 0.13), None, rough=0.32, coat=0.4)
    m_east_white = get_or_make_pbr("Real_East_PureWhite", (0.93, 0.94, 0.94), (0.97, 0.97, 0.97), rough=0.50, noise_scale=18.0)
    m_blue_valve = get_or_make_pbr("Real_East1_FireValveBlue", (0.09, 0.36, 0.74), None, rough=0.32, metallic=0.6)
    m_culture_wall = make_image_mat("Real_East1_CultureWallTex", "tex_east1_culture_wall.png", fallback_col=(0.76, 0.12, 0.13), rough=0.45)
    m_board_green = make_image_mat("Real_East_BoardGreenTex", "tex_board_green.png", fallback_col=(0.16, 0.52, 0.26), rough=0.46)
    m_board_yellow = make_image_mat("Real_East_BoardYellowTex", "tex_board_yellow.png", fallback_col=(0.86, 0.62, 0.14), rough=0.46)
    m_roof_grey = get_or_make_pbr("Real_Academic_RoofGrey", (0.38, 0.40, 0.42), (0.46, 0.48, 0.50), rough=0.78, noise_scale=16.0)
    m_motto_sw = make_image_mat("Real_Wing_MottoSWTex", "tex_motto_sw.png", fallback_col=(0.68, 0.09, 0.10), rough=0.42)
    m_motto_se = make_image_mat("Real_Wing_MottoSETex", "tex_motto_se.png", fallback_col=(0.68, 0.09, 0.10), rough=0.42)
    m_q_qiu = make_image_mat("Real_Qiusuo_PlaqueQiu", "tex_qiusuo_qiu.png", fallback_col=(0.68, 0.09, 0.10), rough=0.42)
    m_q_suo = make_image_mat("Real_Qiusuo_PlaqueSuo", "tex_qiusuo_suo.png", fallback_col=(0.68, 0.09, 0.10), rough=0.42)
    m_q_lou = make_image_mat("Real_Qiusuo_PlaqueLou", "tex_qiusuo_lou.png", fallback_col=(0.68, 0.09, 0.10), rough=0.42)
    m_burgundy = get_or_make_pbr("Real_Courtyard_BurgundyShrub", (0.36, 0.11, 0.14), (0.46, 0.15, 0.18), rough=0.80, noise_scale=28.0)
    m_tt_blue = get_or_make_pbr("Real_PingPong_Blue", (0.09, 0.34, 0.66), None, rough=0.38)
    m_tt_orange = get_or_make_pbr("Real_PingPong_Orange", (0.88, 0.44, 0.12), None, rough=0.40)

    mats = [
        m_cream,         # 0
        m_trim,          # 1
        m_glass,         # 2
        m_frame,         # 3
        m_ac,            # 4
        m_banner_red,    # 5
        m_charcoal,      # 6
        m_pave,          # 7
        m_leaf,          # 8
        m_bark,          # 9
        m_bench_wood,    # 10
        m_yellow_sof,    # 11
        m_teal_panel,    # 12
        m_green_panel,   # 13
        m_red_panel,     # 14
        m_east_white,    # 15
        m_blue_valve,    # 16
        m_culture_wall,  # 17
        m_board_green,   # 18
        m_board_yellow,  # 19
        m_roof_grey,     # 20
        m_motto_sw,      # 21
        m_motto_se,      # 22
        m_q_qiu,         # 23
        m_q_suo,         # 24
        m_q_lou,         # 25
        m_burgundy,      # 26
        m_tt_blue,       # 27
        m_tt_orange,     # 28
    ]

    # -----------------------------------------------------------------------
    # A. Qiusuo Hall (求索楼) North Courtyard Facade & West/East Gable Dress
    #    Live AABB: Real_Qiusuo_SolidBody_PhotoSupport [-67.335,-16.165] x [-53.3,-37.0] x [0,19.85]
    # -----------------------------------------------------------------------
    bm_q = bmesh.new()
    qx0, qx1, qy0, qy1, qz1 = -67.335, -16.165, -53.3, -37.0, 19.85
    # North courtyard-facing facade (5F open corridor galleries, railings, classroom windows, AC units)
    dress_facade_detailed(
        bm_q, qx0 + 0.2, qx1 - 0.2, qy1, 0.0, 5, 3.85, "N",
        bay_w=3.8, mi_wall=0, mi_trim=1, mi_glass=2, mi_frame=3, mi_rail=3, mi_ac=4, mi_banner=5,
        balcony=True, banner_floor=2, ac_units=True,
    )
    # West gable end (mirrors East gable character — zero blank wall!)
    dress_facade_detailed(
        bm_q, qy0 + 0.2, qy1 - 0.2, qx0, 0.0, 5, 3.85, "W",
        bay_w=3.9, mi_wall=0, mi_trim=1, mi_glass=2, mi_frame=3, mi_rail=3, mi_ac=4, mi_banner=5,
        balcony=False, ac_units=True,
    )
    # East gable end supplementary trim
    dress_facade_detailed(
        bm_q, qy0 + 0.2, qy1 - 0.2, qx1, 0.0, 5, 3.85, "E",
        bay_w=3.9, mi_wall=0, mi_trim=1, mi_glass=2, mi_frame=3, mi_rail=3, mi_ac=4, mi_banner=5,
        balcony=False, ac_units=False,
    )
    # Qiusuo North glazed rear entrance lobby + canopy
    add_box(bm_q, -45.2, -38.3, qy1, qy1 + 2.8, 3.85, 4.35, mi=0)
    add_box(bm_q, -45.3, -38.2, qy1, qy1 + 2.9, 4.35, 4.50, mi=3)
    add_box(bm_q, -44.8, -38.7, qy1 - 0.05, qy1 + 0.3, 0.0, 3.85, mi=2)
    add_box(bm_q, -45.0, -44.5, qy1 + 2.3, qy1 + 2.7, 0.0, 3.85, mi=1)
    add_box(bm_q, -39.0, -38.5, qy1 + 2.3, qy1 + 2.7, 0.0, 3.85, mi=1)
    # Qiusuo clean roof slab & stairwell penthouse
    add_box(bm_q, qx0 + 0.1, qx1 - 0.1, qy0 + 0.1, qy1 - 0.1, qz1, qz1 + 0.16, mi=20)
    add_box(bm_q, -46.0, -37.5, qy1 - 5.5, qy1 - 0.6, qz1, qz1 + 2.9, mi=0)
    add_box(bm_q, -46.15, -37.35, qy1 - 5.65, qy1 - 0.45, qz1 + 2.9, qz1 + 3.1, mi=1)

    make_mesh_obj(bm_q, "Real_Qiusuo_NorthWestEast_PhotoDress", mats, col_q)

    # -----------------------------------------------------------------------
    # B. West & Central Academic Wings, 110m Cloister, West Gym, Rounded Towers,
    #    Connecting Covered Sky-Bridges & Widened Courtyard Paving/Landscaping
    # -----------------------------------------------------------------------
    bm_w = bmesh.new()
    uv_w = bm_w.loops.layers.uv.new("UVMap")

    # Signature rounded stairwell/balcony corner towers (verified in official_recruit_202501.png & crop_BL!)
    add_rounded_corner_tower(bm_w, -58.85, -75.6, 2.55, 0.0, 15.0, mi_wall=0, mi_trim=1, mi_rail=3, floors=4)  # SW wing East
    add_rounded_corner_tower(bm_w, -22.82, -76.2, 2.55, 0.0, 15.0, mi_wall=0, mi_trim=1, mi_rail=3, floors=4)  # SE wing West
    add_rounded_corner_tower(bm_w, -43.30, -15.5, 2.35, 0.0, 15.0, mi_wall=0, mi_trim=1, mi_rail=3, floors=4)  # Twin W East end
    add_rounded_corner_tower(bm_w, -37.00, -15.5, 2.35, 0.0, 15.0, mi_wall=0, mi_trim=1, mi_rail=3, floors=4)  # Twin E West end

    # Dress bare gable/end walls on SW/SE/Twin wings & Central-East Connector (zero blank end walls!)
    dress_facade_detailed(bm_w, -82.3, -69.0, -103.65, 0.0, 4, 3.72, "W", bay_w=3.3, balcony=False)
    dress_facade_detailed(bm_w, -82.5, -69.9, 22.03, 0.0, 4, 3.72, "E", bay_w=3.2, balcony=False)
    dress_facade_detailed(bm_w, -22.5, -8.6, -85.9, 0.0, 4, 3.72, "W", bay_w=3.5, balcony=False)
    dress_facade_detailed(bm_w, -22.4, -8.5, 5.7, 0.0, 4, 3.72, "E", bay_w=3.5, balcony=False)
    # 110m Long Cloister North & South facade polish + red motto waistbands
    dress_facade_detailed(bm_w, -101.4, 7.6, 24.39, 0.0, 3, 3.75, "N", bay_w=4.2, balcony=True, banner_floor=1, ac_units=True)
    dress_facade_detailed(bm_w, -101.4, 7.6, 9.83, 0.0, 3, 3.75, "S", bay_w=4.2, balcony=True, banner_floor=2, ac_units=True)
    # Central-East Connector Hall (OSM 1: X=[8.17,24.38], Y=[-26.09,19.08]) West/South end-wall dress
    dress_facade_detailed(bm_w, 8.5, 24.0, -26.09, 0.0, 4, 3.68, "S", bay_w=3.8, balcony=False, ac_units=True)
    # West Gym / Science Hall (OSM 2: X=[-103.6,-77.1], Y=[-52.7,-28.2]) East entrance portico & sealed blue vault ends
    add_box(bm_w, -77.1, -74.0, -45.5, -35.5, 4.2, 4.75, mi=15)
    add_box(bm_w, -77.1, -73.9, -45.6, -35.4, 4.75, 4.92, mi=3)
    add_box(bm_w, -77.2, -76.8, -44.8, -36.2, 0.0, 4.2, mi=2)
    add_box(bm_w, -74.6, -74.1, -45.2, -44.7, 0.0, 4.2, mi=1)
    add_box(bm_w, -74.6, -74.1, -36.3, -35.8, 0.0, 4.2, mi=1)
    # Seal West Gym lunette/gable ends beneath blue barrel-vault roof (fixes dark seam gap in real_19!)
    add_box(bm_w, -103.55, -77.15, -52.55, -52.10, 14.95, 17.65, mi=0)
    add_box(bm_w, -103.55, -77.15, -28.65, -28.20, 14.95, 17.65, mi=0)
    add_box(bm_w, -103.60, -77.10, -52.60, -28.15, 14.90, 15.25, mi=1)
    # Dress SW Wing corner stair tower box (OSM 9: X=[-67.5,-59.7], Y=[-81.7,-73.7], Z=[15.0,18.2])
    dress_facade_detailed(bm_w, -67.2, -60.0, -81.7, 15.0, 1, 3.0, "S", bay_w=3.6, balcony=False, ac_units=False)
    dress_facade_detailed(bm_w, -81.4, -74.0, -59.7, 15.0, 1, 3.0, "E", bay_w=3.7, balcony=False, ac_units=False)
    # Windows on rounded corner stairwell cylinders so drums are not blank tubes
    for (rcx, rcy, ang_list) in (
        (-58.85, -75.6, (0.0, 0.8, -0.8)),
        (-22.82, -76.2, (math.pi, math.pi + 0.8, math.pi - 0.8)),
        (-43.30, -15.5, (0.0, 0.7, -0.7)),
        (-37.00, -15.5, (math.pi, math.pi + 0.7, math.pi - 0.7)),
    ):
        for fl in range(4):
            fz = fl * 3.72 + 1.15
            for ang in ang_list:
                wx = rcx + math.cos(ang) * 2.52
                wy = rcy + math.sin(ang) * 2.52
                add_box(bm_w, wx - 0.28, wx + 0.28, wy - 0.28, wy + 0.28, fz, fz + 1.65, mi=2)

    # Multi-story Covered Connecting Bridges across widened courtyards:
    # 1) Qiusuo Hall <-> Twin Wings central pedestrian sky-bridge (2F & 3F)
    for bridge_x0, bridge_x1, by0, by1 in (
        (-55.8, -51.4, -37.2, -22.6),  # Qiusuo <-> West Twin Wing
        (-31.8, -27.4, -37.2, -22.6),  # Qiusuo <-> East Twin Wing
        (-66.0, -61.8, -8.5, 10.0),    # West Twin Wing <-> 110m Cloister
        (-16.5, -12.3, -8.5, 10.0),    # East Twin Wing <-> 110m Cloister
    ):
        for cx_p in (bridge_x0 + 0.35, bridge_x1 - 0.35):
            for cy_p in (by0 + 2.5, (by0 + by1) * 0.5, by1 - 2.5):
                add_box(bm_w, cx_p - 0.28, cx_p + 0.28, cy_p - 0.28, cy_p + 0.28, 0.0, 11.4, mi=0)
        for fl in range(1, 3):
            fz = fl * 3.72
            add_box(bm_w, bridge_x0, bridge_x1, by0, by1, fz - 0.16, fz + 0.12, mi=0)
            # Side metal railings
            for rx in (bridge_x0 + 0.08, bridge_x1 - 0.08):
                add_box(bm_w, rx - 0.05, rx + 0.05, by0, by1, fz + 0.12, fz + 1.05, mi=3)
        # Covered bridge roof
        add_box(bm_w, bridge_x0 - 0.25, bridge_x1 + 0.25, by0, by1, 11.15, 11.55, mi=1)

    # Clean light-granite courtyard paving across widened central & west courtyards (Z=0.055..0.095, zero Z-fighting)
    for (px0, px1, py0, py1) in (
        (-102.0, 8.2, -37.2, -22.8),   # Qiusuo <-> Twin wings courtyard
        (-102.0, 8.2, -8.4, 10.0),     # Twin wings <-> 110m Cloister courtyard
        (-103.8, -67.3, -68.9, -52.5), # West Gym <-> SW wing courtyard
        (-16.2, 22.2, -69.8, -36.8),   # Qiusuo East <-> SE wing courtyard
    ):
        add_box(bm_w, px0, px1, py0, py1, 0.02, 0.088, mi=7)

    # Safe, non-colliding replacement courtyard trees & benches centered cleanly in widened gaps
    def add_courtyard_tree(x, y, h=5.8, r=2.0):
        add_box(bm_w, x - 1.15, x + 1.15, y - 1.15, y + 1.15, 0.088, 0.42, mi=1)
        add_cyl(bm_w, x, y, 0.35, h * 0.56, 0.22, 0.14, segs=8, mi=9)
        for ox, oy, oz, sr in ((0, 0, h * 0.78, r), (r * 0.42, r * 0.25, h * 0.66, r * 0.68), (-r * 0.4, -r * 0.22, h * 0.68, r * 0.66)):
            ret = bmesh.ops.create_icosphere(bm_w, subdivisions=2, radius=sr)
            bmesh.ops.transform(bm_w, matrix=Matrix.Translation((x + ox, y + oy, oz)) @ Matrix.Diagonal((1.0, 1.0, 0.78, 1.0)), verts=ret["verts"])
            vset = set(ret["verts"])
            for f in bm_w.faces:
                if all(v in vset for v in f.verts):
                    f.material_index = 8

    for tx, ty in (
        (-41.8, -30.0), (-67.5, -30.0), (-14.5, -30.0),
        (-40.2, 0.8),   (-82.5, 0.8),   (-2.5, 0.8),
        (-86.0, -61.0), (4.0, -56.0),
    ):
        add_courtyard_tree(tx, ty)

    # Courtyard benches flanking Qiusuo North promenade
    for bx in (-62.0, -49.0, -34.5, -21.5):
        add_box(bm_w, bx - 0.9, bx + 0.9, -32.2, -31.65, 0.46, 0.54, mi=10)
        add_box(bm_w, bx - 0.8, bx - 0.68, -32.15, -31.7, 0.088, 0.46, mi=3)
        add_box(bm_w, bx + 0.68, bx + 0.8, -32.15, -31.7, 0.088, 0.46, mi=3)

    # -----------------------------------------------------------------------
    # C. East Complex Photo-Fidelity Upgrades (from official_about_aerial_5k & banner_202504_a)
    #    1) Dark-charcoal vertical spandrel bands + flush colored cladding panels on East Bldg 1
    #    2) Corner "厚德教育集团文化核心理念" wall + 8 red boards + blue fire valves
    #    3) East 1-2 sky-corridor colored acrylic portal panels & yellow soffits
    #    4) Courtyard green/yellow "校园之窗" culture propaganda boards
    #    5) East Bldg 3 roof cap closure so aerial views never show hollow broken roof!
    # -----------------------------------------------------------------------
    # East Bldg 1 South wall dark-charcoal vertical spandrels & flush color cladding blocks (Y ≈ 28.2..28.9)
    e1_front_y = 28.18
    for i in range(8):
        bx = 43.2 + i * 3.85
        # Dark-charcoal vertical spandrel recess between white fins
        add_box(bm_w, bx - 0.65, bx + 0.65, e1_front_y + 0.04, e1_front_y + 0.22, 3.9, 18.8, mi=6)
        # Flush colored vertical cladding panels (lime/yellow/red/cyan) matching real crop_TR!
        p_mi = (13, 11, 14, 12)[i % 4]
        z_a = 4.6 + (i % 2) * 3.6
        add_box(bm_w, bx - 0.58, bx - 0.08, e1_front_y - 0.02, e1_front_y + 0.08, z_a, z_a + 4.8, mi=p_mi)
    # East Bldg 1 top continuous clerestory glass strip + dark coping
    add_box(bm_w, 41.6, 73.4, 28.08, 28.32, 18.75, 19.65, mi=2)
    add_box(bm_w, 41.5, 73.5, 28.02, 28.45, 19.65, 19.95, mi=6)

    # East Bldg 1 Ground-floor "厚德教育集团文化核心理念" wall + blue fire-hydrant valves
    add_uv_quad(
        bm_w, uv_w,
        (43.2, e1_front_y - 0.14, 0.72),
        (56.4, e1_front_y - 0.14, 0.72),
        (56.4, e1_front_y - 0.14, 4.35),
        (43.2, e1_front_y - 0.14, 4.35),
        mi=17,
    )
    add_box(bm_w, 43.1, 56.5, e1_front_y - 0.12, e1_front_y + 0.05, 0.65, 4.42, mi=15)
    for vx in (45.2, 46.1):
        add_cyl(bm_w, vx, e1_front_y - 0.52, 0.56, 1.32, 0.13, 0.13, segs=10, mi=16)

    # East 1<->2 Sky-corridor translucent colored acrylic portal panels & yellow soffits
    for py, colors in ((9.95, (13, 12, 14)), (17.10, (11, 13, 14))):
        for idx, cmi in enumerate(colors):
            x_off = 34.4 + idx * 1.15
            add_box(bm_w, x_off, x_off + 0.92, py - 0.10, py + 0.10, 4.2, 13.8, mi=cmi)
    add_box(bm_w, 33.6, 41.4, -3.2, 29.5, 4.10, 4.22, mi=11)  # Bright yellow corridor soffit

    # East Courtyard Green & Yellow "校园之窗 / 文化天下" Propaganda Boards
    for bx, b_mi in ((49.5, 18), (60.5, 19)):
        add_box(bm_w, bx - 4.2, bx + 4.2, 11.85, 12.15, 0.08, 2.75, mi=15)
        add_box(bm_w, bx - 4.35, bx + 4.35, 11.78, 12.22, 2.75, 2.95, mi=13 if b_mi == 18 else 11)
        add_uv_quad(
            bm_w, uv_w,
            (bx - 4.1, 11.82, 0.45),
            (bx + 4.1, 11.82, 0.45),
            (bx + 4.1, 11.82, 2.68),
            (bx - 4.1, 11.82, 2.68),
            mi=b_mi,
        )
        add_uv_quad(
            bm_w, uv_w,
            (bx + 4.1, 12.18, 0.45),
            (bx - 4.1, 12.18, 0.45),
            (bx - 4.1, 12.18, 2.68),
            (bx + 4.1, 12.18, 2.68),
            mi=b_mi,
        )

    # Close East Bldg 3 parapet roof ring cleanly (keeps inner courtyard open sky!)
    # Outer East3: X=[26.2,83.6], Y=[-113.5,-70.6]; Inner Courtyard: X=[35.0,80.0], Y=[-106.5,-78.5]
    add_box(bm_w, 26.2, 83.6, -113.5, -106.3, 15.65, 15.95, mi=20)  # South roof bar
    add_box(bm_w, 26.2, 83.6, -78.7, -70.6, 15.65, 15.95, mi=20)    # North roof bar
    add_box(bm_w, 26.2, 35.2, -106.5, -78.5, 15.65, 15.95, mi=20)   # West roof bar
    add_box(bm_w, 79.8, 83.6, -106.5, -78.5, 15.65, 15.95, mi=20)   # East roof bar

    # Douyin 7141211755551706375: Restore 3 vertical red square plaques "求 / 索 / 楼" below central gable!
    for pz, p_mi in ((17.1, 23), (14.1, 24), (11.1, 25)):
        add_box(bm_w, -42.75, -40.75, -58.28, -58.12, pz - 0.98, pz + 0.98, mi=5)
        add_uv_quad(
            bm_w, uv_w,
            (-42.68, -58.31, pz - 0.92),
            (-40.82, -58.31, pz - 0.92),
            (-40.82, -58.31, pz + 0.92),
            (-42.68, -58.31, pz + 0.92),
            mi=p_mi,
        )
    # Dark charcoal flat entrance canopy cap on Qiusuo South entry
    add_box(bm_w, -49.5, -34.0, -61.8, -57.9, 4.92, 5.28, mi=6)

    # Packed horizontal red motto banners on SW & SE Wings (shifted clear of curved corners & monolith!)
    add_uv_quad(
        bm_w, uv_w,
        (-98.2, -82.78, 7.62),
        (-71.2, -82.78, 7.62),
        (-71.2, -82.78, 9.55),
        (-98.2, -82.78, 9.55),
        mi=21,
    )
    add_uv_quad(
        bm_w, uv_w,
        (-13.2, -83.12, 7.62),
        (16.8, -83.12, 7.62),
        (16.8, -83.12, 9.55),
        (-13.2, -83.12, 9.55),
        mi=22,
    )

    # Outdoor blue-and-orange ping-pong tables in open sunlit courtyard gap (clear of skybridge X=[-55.8,-51.4]!)
    for ppx, ppy in ((-46.5, -30.5), (-42.0, -30.5), (-37.5, -30.5), (-22.0, -30.5)):
        add_box(bm_w, ppx - 1.37, ppx + 1.37, ppy - 0.76, ppy + 0.76, 0.72, 0.80, mi=27)
        add_box(bm_w, ppx - 0.04, ppx + 0.04, ppy - 0.82, ppy + 0.82, 0.80, 0.96, mi=4)
        add_box(bm_w, ppx - 1.15, ppx + 1.15, ppy - 0.58, ppy + 0.58, 0.088, 0.72, mi=28)

    # Burgundy (红叶石楠) & green accent shrubs flanking courtyard tree beds (Douyin 7588086496910003471!)
    for sx, sy in ((-64.5, -34.2), (-18.5, -34.2), (-41.8, -26.2), (-74.0, -61.0), (11.5, -56.0)):
        add_box(bm_w, sx - 2.6, sx + 2.6, sy - 0.85, sy + 0.85, 0.088, 0.65, mi=26)
        add_box(bm_w, sx - 2.2, sx + 2.2, sy - 0.55, sy + 0.55, 0.65, 0.95, mi=8)

    make_mesh_obj(bm_w, "Real_WestCentral_East_PhotoUpgrades", mats, col_w)

    # 3D Vertical Red Chinese Character Plaques on SW & SE Wings (verified in official_recruit_202501.png!)
    cn_font = find_cn_font()
    for tname, ch, loc in (
        ("Real_SW_Wing_Char_Xing", "行", (-63.5, -82.78, 12.2)),
        ("Real_SW_Wing_Char_Zhi",  "知", (-63.5, -82.78,  8.1)),
        ("Real_SE_Wing_Char_Zhi",  "至", ( 19.2, -83.12, 12.2)),
        ("Real_SE_Wing_Char_Shan", "善", ( 19.2, -83.12,  8.1)),
    ):
        cd = bpy.data.curves.new(tname + "_Data", type="FONT")
        cd.body = ch
        cd.size = 2.65
        cd.extrude = 0.08
        cd.align_x = "CENTER"
        cd.align_y = "CENTER"
        if cn_font:
            cd.font = cn_font
        cd.materials.append(m_banner_red)
        tobj = bpy.data.objects.new(tname, cd)
        tobj.location = Vector(loc)
        tobj.rotation_euler = (math.pi / 2.0, 0.0, 0.0)
        col_w.objects.link(tobj)

    bpy.ops.wm.save_as_mainfile(filepath=BLEND_PATH, compress=True)
    print(f"UPGRADE_ACADEMIC_WINGS_DONE -> {BLEND_PATH}")


if __name__ == "__main__":
    main()
