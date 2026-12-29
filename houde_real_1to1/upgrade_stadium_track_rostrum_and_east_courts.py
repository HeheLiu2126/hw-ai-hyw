"""
升级赣州市厚德外国语学校（兴国路校区）田径场、主席台看台、足球场、东西球场与全场围网高杆灯。

特点：
- 使用相对路径解析 houde_real_1to1.blend（支持 HOUDE_BLEND_PATH 环境变量覆盖）
- 严格幂等：仅重置集合 02B_PhotoMatched_Stadium_Rostrum_And_Courts
- 所有坐标均对齐 widen_west_courtyards_and_passages.py 之后的真实世界 AABB 与 Z 高程
- 适配 Blender 5.2 Principled BSDF，自动压缩保存 (compress=True)
"""

import math
import os
import bpy
import bmesh
from mathutils import Vector, Matrix

HERE = os.path.dirname(os.path.abspath(__file__))
BLEND_PATH = os.environ.get("HOUDE_BLEND_PATH", os.path.join(HERE, "houde_real_1to1.blend"))
TEX_DIR = os.environ.get("HOUDE_TEX_DIR", r"E:\hw-ai-hyw-project\temp\textures")
COL_NAME = "02B_PhotoMatched_Stadium_Rostrum_And_Courts"


# ---------------------------------------------------------------------------
# 1. Collection, Material, Texture & Font Helpers
# ---------------------------------------------------------------------------
def get_or_reset_collection(name):
    if name in bpy.data.collections:
        col = bpy.data.collections[name]
        for obj in list(col.objects):
            bpy.data.objects.remove(obj, do_unlink=True)
        return col
    col = bpy.data.collections.new(name)
    bpy.context.scene.collection.children.link(col)
    return col


def get_or_make_pbr(name, col_a, col_b=None, rough=0.55, metallic=0.0, coat=0.0, bump_dist=0.006, noise_scale=24.0):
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
        tex_coord = nt.nodes.new("ShaderNodeTexCoord")
        noise = nt.nodes.new("ShaderNodeTexNoise")
        noise.inputs["Scale"].default_value = noise_scale
        noise.inputs["Detail"].default_value = 6.0
        ramp = nt.nodes.new("ShaderNodeValToRGB")
        ramp.color_ramp.elements[0].position = 0.28
        ramp.color_ramp.elements[0].color = (*col_a, 1.0)
        ramp.color_ramp.elements[1].position = 0.72
        ramp.color_ramp.elements[1].color = (*col_b, 1.0)
        nt.links.new(tex_coord.outputs["Object"], noise.inputs["Vector"])
        nt.links.new(noise.outputs["Fac"], ramp.inputs["Fac"])
        nt.links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])
        if bump_dist > 0.0:
            bump = nt.nodes.new("ShaderNodeBump")
            bump.inputs["Strength"].default_value = 0.22
            bump.inputs["Distance"].default_value = bump_dist
            nt.links.new(noise.outputs["Fac"], bump.inputs["Height"])
            nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    else:
        bsdf.inputs["Base Color"].default_value = (*col_a, 1.0)
    return mat


def make_image_mat(name, img_filename, fallback_col=(0.68, 0.09, 0.09), rough=0.45):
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
        r"C:\Windows\Fonts\msyh.ttc",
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
    mat = Matrix.Translation((cx, cy, cz)) @ Matrix.Diagonal((sx, sy, sz, 1.0))
    bmesh.ops.transform(bm, matrix=mat, verts=ret["verts"])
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
    ret = bmesh.ops.create_cone(
        bm, cap_ends=True, cap_tris=False, segments=segs, radius1=r0, radius2=r1, depth=h
    )
    bmesh.ops.transform(bm, matrix=Matrix.Translation((cx, cy, (z0 + z1) * 0.5)), verts=ret["verts"])
    vset = set(ret["verts"])
    for f in bm.faces:
        if all(v in vset for v in f.verts):
            f.material_index = mi


def add_strip(bm, p0, p1, width, z0, z1, mi=0):
    dx, dy = p1[0] - p0[0], p1[1] - p0[1]
    length = math.hypot(dx, dy)
    if length < 1e-4:
        return
    nx, ny = -dy / length * (width * 0.5), dx / length * (width * 0.5)
    pts = [
        (p0[0] + nx, p0[1] + ny),
        (p1[0] + nx, p1[1] + ny),
        (p1[0] - nx, p1[1] - ny),
        (p0[0] - nx, p0[1] - ny),
    ]
    vb = [bm.verts.new((x, y, z0)) for x, y in pts]
    vt = [bm.verts.new((x, y, z1)) for x, y in pts]
    f_bot = bm.faces.new(vb[::-1]); f_bot.material_index = mi
    f_top = bm.faces.new(vt); f_top.material_index = mi
    for i in range(4):
        j = (i + 1) % 4
        fs = bm.faces.new([vb[i], vb[j], vt[j], vt[i]])
        fs.material_index = mi


def add_arc_ribbon(bm, cx, cy, r, ang0, ang1, width, z0, z1, segs=32, mi=0):
    r0, r1 = r - width * 0.5, r + width * 0.5
    prev = None
    for i in range(segs + 1):
        t = ang0 + (ang1 - ang0) * (i / segs)
        ca, sa = math.cos(t), math.sin(t)
        v_in_b = bm.verts.new((cx + r0 * ca, cy + r0 * sa, z0))
        v_out_b = bm.verts.new((cx + r1 * ca, cy + r1 * sa, z0))
        v_in_t = bm.verts.new((cx + r0 * ca, cy + r0 * sa, z1))
        v_out_t = bm.verts.new((cx + r1 * ca, cy + r1 * sa, z1))
        if prev is not None:
            pib, pob, pit, pot = prev
            f_top = bm.faces.new([pit, pot, v_out_t, v_in_t]); f_top.material_index = mi
            f_out = bm.faces.new([pob, v_out_b, v_out_t, pot]); f_out.material_index = mi
            f_in = bm.faces.new([v_in_b, pib, pit, v_in_t]); f_in.material_index = mi
        prev = (v_in_b, v_out_b, v_in_t, v_out_t)


def add_stadium_oval_line(bm, cx, cy, half_straight, radius, width, z0, z1, segs=28, mi=0):
    # East & West straights
    add_strip(bm, (cx - radius, cy - half_straight), (cx - radius, cy + half_straight), width, z0, z1, mi)
    add_strip(bm, (cx + radius, cy - half_straight), (cx + radius, cy + half_straight), width, z0, z1, mi)
    # North & South semicircles
    add_arc_ribbon(bm, cx, cy + half_straight, radius, 0.0, math.pi, width, z0, z1, segs, mi)
    add_arc_ribbon(bm, cx, cy - half_straight, radius, math.pi, 2.0 * math.pi, width, z0, z1, segs, mi)


def add_uv_quad(bm, uv_layer, p00, p10, p11, p01, mi=0):
    v0 = bm.verts.new(p00)
    v1 = bm.verts.new(p10)
    v2 = bm.verts.new(p11)
    v3 = bm.verts.new(p01)
    f = bm.faces.new([v0, v1, v2, v3])
    f.material_index = mi
    uvs = [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)]
    for loop, uv in zip(f.loops, uvs):
        loop[uv_layer].uv = uv


def make_transparent_mesh_mat(name, color, alpha=0.28, rough=0.55):
    if name in bpy.data.materials:
        mat = bpy.data.materials[name]
    else:
        mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    if hasattr(mat, "surface_render_method"):
        mat.surface_render_method = "BLENDED"
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    mix = nt.nodes.new("ShaderNodeMixShader")
    mix.inputs["Fac"].default_value = alpha
    transp = nt.nodes.new("ShaderNodeBsdfTransparent")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = (*color, 1.0)
    bsdf.inputs["Roughness"].default_value = rough
    nt.links.new(transp.outputs["BSDF"], mix.inputs[1])
    nt.links.new(bsdf.outputs["BSDF"], mix.inputs[2])
    nt.links.new(mix.outputs["Shader"], out.inputs["Surface"])
    return mat


def add_fence_run(bm, p0, p1, z_base, height=3.8, post_step=3.2, mi_post=4, mi_mesh=5):
    dx, dy = p1[0] - p0[0], p1[1] - p0[1]
    length = math.hypot(dx, dy)
    if length < 0.4:
        return
    n_posts = max(2, int(round(length / post_step)) + 1)
    for i in range(n_posts):
        t = i / (n_posts - 1)
        px, py = p0[0] + dx * t, p0[1] + dy * t
        add_cyl(bm, px, py, z_base, z_base + height, 0.055, 0.055, segs=8, mi=mi_post)
    # Horizontal top, mid, bottom rails
    for rz in (z_base + 0.12, z_base + height * 0.5, z_base + height - 0.06):
        add_strip(bm, p0, p1, 0.055, rz - 0.03, rz + 0.03, mi_post)
    # Translucent dark-green powder-coated mesh panel
    add_strip(bm, p0, p1, 0.02, z_base + 0.12, z_base + height - 0.06, mi_mesh)


# ---------------------------------------------------------------------------
# 2. Build Stadium, Track, Soccer Field, Rostrum, East Tennis Courts & Fencing
# ---------------------------------------------------------------------------
def main():
    bpy.ops.wm.open_mainfile(filepath=BLEND_PATH)
    col = get_or_reset_collection(COL_NAME)

    # Calibrated daylight PBR materials
    m_white_line = get_or_make_pbr("Real_Stadium_WhiteLine", (0.94, 0.94, 0.92), None, rough=0.48)
    m_curb_conc = get_or_make_pbr("Real_Stadium_CurbConcrete", (0.72, 0.72, 0.70), (0.80, 0.80, 0.77), rough=0.72, noise_scale=18.0)
    m_track_rich = get_or_make_pbr("Real_Stadium_TrackEPDM_Rich", (0.58, 0.16, 0.13), (0.67, 0.21, 0.17), rough=0.80, bump_dist=0.008, noise_scale=46.0)
    m_turf_dark = get_or_make_pbr("Real_Stadium_TurfStripeDark", (0.09, 0.30, 0.11), (0.12, 0.35, 0.13), rough=0.88, bump_dist=0.010, noise_scale=38.0)
    m_fence_post = get_or_make_pbr("Real_Sports_FenceGreenSteel", (0.08, 0.26, 0.16), (0.11, 0.32, 0.20), rough=0.42, metallic=0.65)
    m_fence_mesh = make_transparent_mesh_mat("Real_Sports_FenceMesh", (0.08, 0.28, 0.16), alpha=0.24, rough=0.55)
    m_rostrum_wall = get_or_make_pbr("Real_Rostrum_CreamWall", (0.84, 0.81, 0.75), (0.90, 0.87, 0.81), rough=0.62, noise_scale=16.0)
    m_rostrum_canopy = get_or_make_pbr("Real_Rostrum_CanopyRoof", (0.90, 0.91, 0.93), (0.95, 0.96, 0.97), rough=0.35, metallic=0.25)
    m_steel_dark = get_or_make_pbr("Real_Stadium_DarkSteel", (0.15, 0.17, 0.19), None, rough=0.36, metallic=0.85)
    m_seat_red = get_or_make_pbr("Real_Bleacher_SeatRed", (0.68, 0.13, 0.12), None, rough=0.48)
    m_seat_blue = get_or_make_pbr("Real_Bleacher_SeatBlue", (0.11, 0.31, 0.58), None, rough=0.48)
    m_tennis_apron = get_or_make_pbr("Real_Tennis_ApronGreen", (0.11, 0.38, 0.25), (0.14, 0.44, 0.29), rough=0.62, noise_scale=30.0)
    m_tennis_court = get_or_make_pbr("Real_Tennis_CourtBlue", (0.12, 0.33, 0.56), (0.16, 0.39, 0.63), rough=0.58, noise_scale=30.0)
    m_sand_pit = get_or_make_pbr("Real_LongJump_Sand", (0.74, 0.66, 0.48), (0.82, 0.74, 0.56), rough=0.92, bump_dist=0.015, noise_scale=42.0)
    m_net_white = make_transparent_mesh_mat("Real_Goal_NetMesh", (0.92, 0.93, 0.94), alpha=0.28, rough=0.70)
    m_banner_tex = make_image_mat("Real_Rostrum_BannerTex", "tex_rostrum_banner.png", fallback_col=(0.68, 0.09, 0.11), rough=0.40)
    m_track_banner = make_image_mat("Real_Track_SportsBannerTex", "tex_track_fence_banner.png", fallback_col=(0.72, 0.08, 0.10), rough=0.44)
    m_lamp_glow = get_or_make_pbr("Real_Floodlight_Lens", (0.96, 0.96, 0.90), None, rough=0.15)
    m_court_key = get_or_make_pbr("Real_BBall_OrangePaint", (0.76, 0.35, 0.15), None, rough=0.60)
    m_gold_accent = get_or_make_pbr("Real_Stadium_GoldAccent", (0.82, 0.63, 0.20), None, rough=0.28, metallic=0.82)

    mats = [
        m_white_line,      # 0
        m_curb_conc,       # 1
        m_track_rich,      # 2
        m_turf_dark,       # 3
        m_fence_post,      # 4
        m_fence_mesh,      # 5
        m_rostrum_wall,    # 6
        m_rostrum_canopy,  # 7
        m_steel_dark,      # 8
        m_seat_red,        # 9
        m_seat_blue,       # 10
        m_tennis_apron,    # 11
        m_tennis_court,    # 12
        m_sand_pit,        # 13
        m_net_white,       # 14
        m_banner_tex,      # 15
        m_lamp_glow,       # 16
        m_court_key,       # 17
        m_gold_accent,     # 18
        m_track_banner,    # 19
    ]

    # Upgrade legacy flat track EPDM color to rich realistic terracotta-red
    legacy_track_mat = bpy.data.materials.get("Real_EPDM_RedTrack")
    if legacy_track_mat and legacy_track_mat.use_nodes:
        for node in legacy_track_mat.node_tree.nodes:
            if node.type == "VALTORGB":
                node.color_ramp.elements[0].color = (0.52, 0.14, 0.11, 1.0)
                node.color_ramp.elements[1].color = (0.64, 0.19, 0.15, 1.0)

    # -----------------------------------------------------------------------
    # A. 400m Track 8-Lane Markings, Curbs, Long-Jump Pit & Rich Turf Stripes
    #    Live AABB: Track outer X=[-78.22,-8.89], Y=[29.28,170.99], Z=0.22
    #               Track inner X=[-67.03,-16.11], Y=[41.18,161.71], Z=0.26
    # -----------------------------------------------------------------------
    bm_tr = bmesh.new()
    tcx, tcy = -41.58, 101.45
    half_str = 36.45
    r_inner = 25.25
    lane_w = 0.90

    # Clean convex EPDM oval track ribbon + West sprint straight surface (heals concave TRACK_OUTER tear!)
    add_stadium_oval_line(bm_tr, tcx, tcy, half_str, r_inner + 3.60, 7.40, 0.218, 0.230, segs=36, mi=2)
    add_box(bm_tr, -74.28, -66.80, 29.8, 170.8, 0.218, 0.230, mi=2)

    # Inner concrete drainage curb
    add_stadium_oval_line(bm_tr, tcx, tcy, half_str, r_inner - 0.14, 0.24, 0.22, 0.285, segs=36, mi=1)
    # 8 white running track lane lines cleanly above healed EPDM surface (Z=0.231..0.245)
    for lane in range(9):
        rr = r_inner + lane * lane_w
        lw = 0.08 if lane in (0, 8) else 0.055
        add_stadium_oval_line(bm_tr, tcx, tcy, half_str, rr, lw, 0.231, 0.245, segs=36, mi=0)

    # Finish line & 100m start line along West straightaway
    x_w0 = tcx - r_inner - 8 * lane_w
    x_w1 = tcx - r_inner
    add_strip(bm_tr, (x_w0, tcy - half_str + 4.0), (x_w1, tcy - half_str + 4.0), 0.18, 0.232, 0.247, mi=0)
    # Staggered start ticks
    for lane in range(8):
        lx0 = tcx - r_inner - (lane + 0.85) * lane_w
        lx1 = tcx - r_inner - (lane + 0.15) * lane_w
        sy = tcy - half_str + 16.0 + lane * 1.9
        add_strip(bm_tr, (lx0, sy), (lx1, sy), 0.09, 0.232, 0.247, mi=0)
        add_strip(bm_tr, (lx0, tcy + half_str - 4.0), (lx1, tcy + half_str - 4.0), 0.10, 0.232, 0.247, mi=0)

    # Long-jump sand pit & run-up lane clearly raised strictly SOUTH of soccer endline (sy0=66.1)
    add_box(bm_tr, -54.8, -50.8, 46.5, 54.1, 0.26, 0.34, mi=1)       # Outer concrete border curb
    add_box(bm_tr, -54.4, -51.2, 46.9, 53.7, 0.26, 0.315, mi=13)     # Sand pit
    add_box(bm_tr, -53.55, -52.05, 54.1, 62.4, 0.26, 0.300, mi=2)    # Red EPDM takeoff runway
    add_box(bm_tr, -53.55, -52.05, 54.1, 54.45, 0.26, 0.312, mi=0)   # White takeoff board

    # Alternating dark mowed turf stripes inside the soccer pitch (X=[-64.5,-18.5], Y=[66.0,136.75])
    scx, scy = -41.5, 101.35
    sx0, sx1 = -64.4, -18.6
    sy0, sy1 = 66.1, 136.6
    n_stripes = 10
    st_h = (sy1 - sy0) / n_stripes
    for i in range(0, n_stripes, 2):
        ya = sy0 + i * st_h
        add_box(bm_tr, sx0 + 0.1, sx1 - 0.1, ya, ya + st_h, 0.26, 0.269, mi=3)

    # Complete FIFA-style soccer pitch white lines cleanly at Z=0.271..0.282
    lz0, lz1 = 0.269, 0.283
    lw = 0.16
    # Outer touchlines & goal lines
    add_strip(bm_tr, (sx0, sy0), (sx1, sy0), lw, lz0, lz1, mi=0)
    add_strip(bm_tr, (sx0, sy1), (sx1, sy1), lw, lz0, lz1, mi=0)
    add_strip(bm_tr, (sx0, sy0), (sx0, sy1), lw, lz0, lz1, mi=0)
    add_strip(bm_tr, (sx1, sy0), (sx1, sy1), lw, lz0, lz1, mi=0)
    # Halfway line + center circle + center spot
    add_strip(bm_tr, (sx0, scy), (sx1, scy), lw, lz0, lz1, mi=0)
    add_arc_ribbon(bm_tr, scx, scy, 7.6, 0.0, 2.0 * math.pi, lw, lz0, lz1, segs=40, mi=0)
    add_cyl(bm_tr, scx, scy, lz0, lz1, 0.32, 0.32, segs=16, mi=0)

    # North & South penalty boxes (12.0m INSIDE pitch), 6-yard boxes (4.5m INSIDE), penalty spots (8.5m INSIDE), arcs
    for sign in (-1, 1):
        gy = sy0 if sign == -1 else sy1
        # sign=-1 (South goal, gy=66.1) -> inward is +Y (gy - sign*d = gy + d)
        # sign=+1 (North goal, gy=136.6) -> inward is -Y (gy - sign*d = gy - d)
        py_in = gy - sign * 12.0
        add_strip(bm_tr, (scx - 14.5, gy), (scx - 14.5, py_in), lw, lz0, lz1, mi=0)
        add_strip(bm_tr, (scx + 14.5, gy), (scx + 14.5, py_in), lw, lz0, lz1, mi=0)
        add_strip(bm_tr, (scx - 14.5, py_in), (scx + 14.5, py_in), lw, lz0, lz1, mi=0)
        # 6-yard goal area
        by_in = gy - sign * 4.5
        add_strip(bm_tr, (scx - 6.8, gy), (scx - 6.8, by_in), lw, lz0, lz1, mi=0)
        add_strip(bm_tr, (scx + 6.8, gy), (scx + 6.8, by_in), lw, lz0, lz1, mi=0)
        add_strip(bm_tr, (scx - 6.8, by_in), (scx + 6.8, by_in), lw, lz0, lz1, mi=0)
        # Penalty spot + arc facing inward
        spot_y = gy - sign * 8.5
        add_cyl(bm_tr, scx, spot_y, lz0, lz1, 0.25, 0.25, segs=12, mi=0)
        a0, a1 = (0.55, math.pi - 0.55) if sign == -1 else (math.pi + 0.55, 2.0 * math.pi - 0.55)
        add_arc_ribbon(bm_tr, scx, spot_y, 6.2, a0, a1, lw, lz0, lz1, segs=24, mi=0)
        # 3D Soccer Goal Frames & Net Panels
        gw_half, gh, gd = 3.66, 2.44, 1.7
        back_y = gy + sign * gd
        add_cyl(bm_tr, scx - gw_half, gy, 0.26, 0.26 + gh, 0.06, 0.06, segs=10, mi=0)
        add_cyl(bm_tr, scx + gw_half, gy, 0.26, 0.26 + gh, 0.06, 0.06, segs=10, mi=0)
        add_strip(bm_tr, (scx - gw_half, gy), (scx + gw_half, gy), 0.12, 0.26 + gh - 0.06, 0.26 + gh + 0.06, mi=0)
        # Rear stanchions
        add_cyl(bm_tr, scx - gw_half, back_y, 0.26, 0.26 + gh - 0.2, 0.04, 0.04, segs=8, mi=0)
        add_cyl(bm_tr, scx + gw_half, back_y, 0.26, 0.26 + gh - 0.2, 0.04, 0.04, segs=8, mi=0)
        add_strip(bm_tr, (scx - gw_half, back_y), (scx + gw_half, back_y), 0.06, 0.26, 0.34, mi=0)
        add_strip(bm_tr, (scx - gw_half, back_y), (scx + gw_half, back_y), 0.06, 0.26 + gh - 0.22, 0.26 + gh - 0.16, mi=0)
        # Translucent net panels (back, left, right, top)
        add_strip(bm_tr, (scx - gw_half, back_y), (scx + gw_half, back_y), 0.03, 0.28, 0.26 + gh - 0.18, mi=14)
        add_strip(bm_tr, (scx - gw_half, gy), (scx - gw_half, back_y), 0.03, 0.28, 0.26 + gh - 0.18, mi=14)
        add_strip(bm_tr, (scx + gw_half, gy), (scx + gw_half, back_y), 0.03, 0.28, 0.26 + gh - 0.18, mi=14)
        add_box(bm_tr, scx - gw_half, scx + gw_half, min(gy, back_y), max(gy, back_y), 0.26 + gh - 0.22, 0.26 + gh - 0.19, mi=14)

    # Corner arcs & flags
    for cx_c, cy_c, a0, a1 in [
        (sx0, sy0, 0.0, math.pi * 0.5),
        (sx1, sy0, math.pi * 0.5, math.pi),
        (sx1, sy1, math.pi, math.pi * 1.5),
        (sx0, sy1, math.pi * 1.5, 2.0 * math.pi),
    ]:
        add_arc_ribbon(bm_tr, cx_c, cy_c, 1.0, a0, a1, lw, lz0, lz1, segs=12, mi=0)
        add_cyl(bm_tr, cx_c, cy_c, 0.26, 1.76, 0.025, 0.025, segs=8, mi=18)
        add_box(bm_tr, cx_c, cx_c + 0.36, cy_c - 0.015, cy_c + 0.015, 1.48, 1.74, mi=9)

    make_mesh_obj(bm_tr, "Real_Stadium_TrackLanes_Soccer_Goals", mats, col)

    # -----------------------------------------------------------------------
    # B. Douyin-Verified 兴国路校区 Track Perimeter Fencing, Sports-Meet Banners & Modest Campus Dais
    #    (Douyin 7141211755551706375 / 7160608758366883085 / 7160983250800872741 confirm:
    #     NO giant 5-tier covered concrete grandstand — open 400m track ringed by tall dark-green mesh
    #     fencing with long red sports-meet banners along the West straightaway!)
    # -----------------------------------------------------------------------
    bm_rs = bmesh.new()
    uv_rs = bm_rs.loops.layers.uv.new("UVMap")

    # Continuous tall dark-green/black sports perimeter fence enclosing 400m track
    add_fence_run(bm_rs, (-78.6, 29.8), (-78.6, 171.2), 0.14, height=3.8, post_step=4.5)  # West fence
    add_fence_run(bm_rs, (-78.6, 171.2), (-8.2, 171.2), 0.14, height=3.8, post_step=4.8)  # North fence
    add_fence_run(bm_rs, (-8.2, 29.8), (-8.2, 96.0), 0.14, height=3.8, post_step=4.8)     # East south
    add_fence_run(bm_rs, (-8.2, 108.0), (-8.2, 171.2), 0.14, height=3.8, post_step=4.8)   # East north
    add_fence_run(bm_rs, (-78.6, 29.8), (-46.5, 29.8), 0.14, height=3.8, post_step=4.8)   # South west
    add_fence_run(bm_rs, (-36.5, 29.8), (-8.2, 29.8), 0.14, height=3.8, post_step=4.8)    # South east

    # Long red sports-meet banners hung on the West track fence (facing East onto the track!)
    for by0, by1 in ((64.0, 92.0), (108.0, 136.0)):
        add_uv_quad(
            bm_rs, uv_rs,
            (-78.42, by0, 1.35),
            (-78.42, by1, 1.35),
            (-78.42, by1, 3.05),
            (-78.42, by0, 3.05),
            mi=19,
        )
        add_box(bm_rs, -78.52, -78.43, by0, by1, 1.32, 3.08, mi=9)

    # Modest open-air campus flag-raising / sports-meet dais on East straight edge (X=[-8.1, -3.5], Y=[95.5, 108.5])
    add_box(bm_rs, -8.0, -3.4, 95.5, 108.5, 0.0, 0.72, mi=1)
    add_box(bm_rs, -7.2, -3.6, 97.0, 107.0, 0.72, 1.15, mi=6)
    add_box(bm_rs, -6.9, -6.0, 98.5, 105.5, 1.15, 1.92, mi=9)  # Red-draped announcer table
    add_box(bm_rs, -3.85, -3.4, 96.5, 107.5, 0.72, 4.15, mi=6) # Clean modest backdrop wall
    add_box(bm_rs, -3.95, -3.35, 96.4, 107.6, 4.15, 4.35, mi=8)
    add_uv_quad(
        bm_rs, uv_rs,
        (-3.88, 107.2, 2.55),
        (-3.88, 96.8, 2.55),
        (-3.88, 96.8, 3.85),
        (-3.88, 107.2, 3.85),
        mi=15,
    )
    # 3 slim flagpoles flanking the dais (red, blue, gold)
    for i, (fy, f_mi) in enumerate(((91.0, 10), (93.2, 9), (95.4, 18))):
        fh = 12.2 if i == 1 else 10.4
        add_cyl(bm_rs, -5.8, fy, 0.14, fh, 0.075, 0.04, segs=10, mi=7)
        add_cyl(bm_rs, -5.8, fy, 0.14, 0.62, 0.34, 0.28, segs=12, mi=1)
        fw = 1.70 if i == 1 else 1.40
        fhg = 1.10 if i == 1 else 0.90
        add_strip(bm_rs, (-5.85, fy), (-5.85 - fw * 0.55, fy + 0.14), 0.03, fh - fhg - 0.25, fh - 0.25, f_mi)
        add_strip(bm_rs, (-5.85 - fw * 0.55, fy + 0.14), (-5.85 - fw, fy - 0.06), 0.03, fh - fhg - 0.28, fh - 0.28, f_mi)

    make_mesh_obj(bm_rs, "Real_Stadium_Rostrum_And_Bleachers", mats, col)

    # -----------------------------------------------------------------------
    # C. East Tennis Courts Upgrade (2 courts, OSM 803284891 & 973975681)
    #    Live AABBs: [6.5,15.1]x[80.2,95.5] & [15.5,24.1]x[80.3,95.7], Z=0.235
    # -----------------------------------------------------------------------
    bm_tc = bmesh.new()
    courts = [
        (6.5, 15.1, 80.2, 95.5),
        (15.5, 24.1, 80.3, 95.7),
    ]
    for (x0, x1, y0, y1) in courts:
        # Outer green apron cleanly raised above Z=0.235
        add_box(bm_tc, x0, x1, y0, y1, 0.22, 0.260, mi=11)
        # Inner blue playing court
        ix0, ix1, iy0, iy1 = x0 + 1.15, x1 - 1.15, y0 + 1.45, y1 - 1.45
        add_box(bm_tc, ix0, ix1, iy0, iy1, 0.260, 0.272, mi=12)
        # Tennis lines (Z=0.272..0.285)
        tl0, tl1, tlw = 0.272, 0.285, 0.06
        cx_t, cy_t = (ix0 + ix1) * 0.5, (iy0 + iy1) * 0.5
        # Baselines & doubles sidelines
        add_strip(bm_tc, (ix0, iy0), (ix1, iy0), tlw, tl0, tl1, mi=0)
        add_strip(bm_tc, (ix0, iy1), (ix1, iy1), tlw, tl0, tl1, mi=0)
        add_strip(bm_tc, (ix0, iy0), (ix0, iy1), tlw, tl0, tl1, mi=0)
        add_strip(bm_tc, (ix1, iy0), (ix1, iy1), tlw, tl0, tl1, mi=0)
        # Singles sidelines
        add_strip(bm_tc, (ix0 + 0.72, iy0), (ix0 + 0.72, iy1), tlw, tl0, tl1, mi=0)
        add_strip(bm_tc, (ix1 - 0.72, iy0), (ix1 - 0.72, iy1), tlw, tl0, tl1, mi=0)
        # Service lines & center service line
        s_off = (iy1 - iy0) * 0.24
        add_strip(bm_tc, (ix0 + 0.72, iy0 + s_off), (ix1 - 0.72, iy0 + s_off), tlw, tl0, tl1, mi=0)
        add_strip(bm_tc, (ix0 + 0.72, iy1 - s_off), (ix1 - 0.72, iy1 - s_off), tlw, tl0, tl1, mi=0)
        add_strip(bm_tc, (cx_t, iy0 + s_off), (cx_t, iy1 - s_off), tlw, tl0, tl1, mi=0)
        # Net posts + tensioned net mesh
        add_cyl(bm_tc, ix0 - 0.45, cy_t, 0.26, 1.32, 0.045, 0.045, segs=8, mi=4)
        add_cyl(bm_tc, ix1 + 0.45, cy_t, 0.26, 1.32, 0.045, 0.045, segs=8, mi=4)
        add_strip(bm_tc, (ix0 - 0.42, cy_t), (ix1 + 0.42, cy_t), 0.025, 0.34, 1.18, mi=14)
        add_strip(bm_tc, (ix0 - 0.42, cy_t), (ix1 + 0.42, cy_t), 0.055, 1.18, 1.24, mi=0)

    # Full-height green chain-link enclosure around the 2 East Tennis Courts (closed gate frame on West!)
    add_fence_run(bm_tc, (6.0, 79.6), (24.6, 79.6), 0.18, height=3.8, post_step=3.1)
    add_fence_run(bm_tc, (6.0, 96.3), (24.6, 96.3), 0.18, height=3.8, post_step=3.1)
    add_fence_run(bm_tc, (6.0, 79.6), (6.0, 86.4), 0.18, height=3.8, post_step=3.4)
    add_fence_run(bm_tc, (6.0, 89.0), (6.0, 96.3), 0.18, height=3.8, post_step=3.6)
    # Framed double gate portal spanning the 2.6m tennis entrance opening
    add_strip(bm_tc, (6.0, 86.4), (6.0, 89.0), 0.10, 3.88, 3.98, 4)
    add_fence_run(bm_tc, (6.0, 86.4), (6.0, 89.0), 0.18, height=2.6, post_step=1.3)
    add_fence_run(bm_tc, (24.6, 79.6), (24.6, 96.3), 0.18, height=3.8, post_step=3.3)

    # -----------------------------------------------------------------------
    # D. West Basketball Courts Polish (3-pt arcs, free-throw circles, fencing)
    #    Live AABBs: [-100.3,-85.2]x[31.5,59.5], [-99.4,-84.2]x[64.4,92.4], [-97.7,-82.6]x[96.8,124.8]
    # -----------------------------------------------------------------------
    bb_courts = [
        (-100.3, -85.2, 31.5, 59.5),
        (-99.4, -84.2, 64.4, 92.4),
        (-97.7, -82.6, 96.8, 124.8),
    ]
    bz0, bz1 = 0.268, 0.285
    for (bx0, bx1, by0, by1) in bb_courts:
        bcx, bcy = (bx0 + bx1) * 0.5, (by0 + by1) * 0.5
        # Free-throw circles + 3-point arcs cleanly above Z=0.2655
        add_arc_ribbon(bm_tc, bcx, bcy, 1.8, 0.0, 2.0 * math.pi, 0.06, bz0, bz1, segs=24, mi=0)
        for sign in (-1, 1):
            gy = by0 + 1.8 if sign == -1 else by1 - 1.8
            ft_y = gy - sign * (-4.9)
            a0, a1 = (0.0, math.pi) if sign == -1 else (math.pi, 2.0 * math.pi)
            add_arc_ribbon(bm_tc, bcx, ft_y, 1.75, a0, a1, 0.055, bz0, bz1, segs=18, mi=0)
            # 3-pt arc
            add_arc_ribbon(bm_tc, bcx, gy - sign * (-1.2), 5.6, a0 + 0.14, a1 - 0.14, 0.06, bz0, bz1, segs=28, mi=0)
            # Blue steel hoop stanchion pole (verified in Douyin 7434471770222103847!) + backboard + orange rim
            pole_y = gy + sign * 0.45
            hy = gy - sign * (-0.55)
            add_cyl(bm_tc, bcx, pole_y, 0.26, 3.62, 0.10, 0.09, segs=10, mi=10)
            add_strip(bm_tc, (bcx, pole_y), (bcx, hy), 0.12, 3.30, 3.44, 10)
            add_box(bm_tc, bcx - 0.92, bcx + 0.92, hy - 0.04, hy + 0.04, 3.05, 4.10, mi=7)
            add_box(bm_tc, bcx - 0.30, bcx + 0.30, hy - 0.06, hy + 0.06, 3.12, 3.55, mi=17)
            add_cyl(bm_tc, bcx, hy - sign * (-0.36), 3.02, 3.08, 0.24, 0.24, segs=12, mi=17)

    # Sports perimeter mesh fencing around West Basketball zone (with gate openings facing East)
    add_fence_run(bm_tc, (-101.2, 30.2), (-101.2, 126.2), 0.14, height=3.8, post_step=4.0)
    add_fence_run(bm_tc, (-101.2, 30.2), (-84.2, 30.2), 0.14, height=3.8, post_step=4.2)
    add_fence_run(bm_tc, (-101.2, 126.2), (-81.8, 126.2), 0.14, height=3.8, post_step=4.2)
    # East side segments leaving wide walkway entrances per court
    add_fence_run(bm_tc, (-84.2, 30.2), (-84.2, 42.5), 0.14, height=3.8, post_step=4.0)
    add_fence_run(bm_tc, (-83.5, 48.5), (-83.5, 75.5), 0.14, height=3.8, post_step=4.0)
    add_fence_run(bm_tc, (-82.0, 81.5), (-82.0, 108.0), 0.14, height=3.8, post_step=4.0)
    add_fence_run(bm_tc, (-81.8, 114.0), (-81.8, 126.2), 0.14, height=3.8, post_step=4.0)

    # 6 Tall Stadium Floodlight Masts strictly OUTSIDE fence lines (fixes pole piercing tennis fence!)
    for lx, ly in (
        (-80.2, 56.0), (-80.2, 102.0), (-80.2, 148.0),
        (-3.2, 56.0),  (-3.2, 148.0),  (27.0, 88.0),
    ):
        add_cyl(bm_tc, lx, ly, 0.0, 15.2, 0.24, 0.11, segs=10, mi=8)
        add_cyl(bm_tc, lx, ly, 0.0, 0.75, 0.42, 0.36, segs=10, mi=1)
        # Crossbar & dual luminaire bank facing inward toward track
        sx_dir = 1.0 if lx < -42.0 else -1.0
        add_box(bm_tc, lx - 0.12, lx + 0.12, ly - 1.45, ly + 1.45, 14.8, 15.35, mi=8)
        for dy_l in (-1.0, -0.35, 0.35, 1.0):
            add_box(bm_tc, lx + sx_dir * 0.12, lx + sx_dir * 0.48, ly + dy_l - 0.22, ly + dy_l + 0.22, 14.65, 15.28, mi=16)

    make_mesh_obj(bm_tc, "Real_EastTennis_Courts_And_SportsFencing", mats, col)

    # -----------------------------------------------------------------------
    # E. Polish Shangde Bldg (尚德楼) NW Ground Apron & Subtle Architectural Trim
    #    Live AABB: X=[-98.2,-83.7], Y=[151.9,179.4], H=14.8m
    # -----------------------------------------------------------------------
    bm_sd = bmesh.new()
    # Clean granite apron extending South toward basketball courts and East toward track
    add_box(bm_sd, -101.8, -79.2, 126.4, 181.2, 0.02, 0.135, mi=1)
    # Roof parapet coping band on Shangde East/North/West facades
    add_box(bm_sd, -98.45, -83.45, 151.7, 179.6, 14.8, 15.35, mi=6)
    add_box(bm_sd, -98.55, -83.35, 151.6, 179.7, 15.35, 15.52, mi=8)
    make_mesh_obj(bm_sd, "Real_Shangde_Apron_And_Coping", mats, col)

    bpy.ops.wm.save_as_mainfile(filepath=BLEND_PATH, compress=True)
    print(f"UPGRADE_STADIUM_DONE -> {BLEND_PATH}")


if __name__ == "__main__":
    main()
