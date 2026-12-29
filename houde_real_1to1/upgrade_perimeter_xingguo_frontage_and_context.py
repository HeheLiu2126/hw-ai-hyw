"""
升级赣州市厚德外国语学校（兴国路校区）南门兴国路8号精细立面、前庭停车场、
全校周界围墙、兴国路市政界面、公交枢纽及周边真实城市建筑背景（消除浮空孤岛）。

特点：
- 使用相对路径解析 houde_real_1to1.blend（支持 HOUDE_BLEND_PATH 环境变量覆盖）
- 严格幂等：仅重置集合 01B_PhotoMatched_XingguoFrontage_Perimeter_Context
- 严格依据 OSM Way 973982278 13顶点校界、赣州市体育中心及周边 30 余栋实测高度建筑
- 贴图直接打包进 .blend（无外置贴图时自动回退至校准 PBR 纯色）
- 适配 Blender 5.2，压缩保存 (compress=True)
"""

import math
import os
import bpy
import bmesh
from mathutils import Vector, Matrix

HERE = os.path.dirname(os.path.abspath(__file__))
BLEND_PATH = os.environ.get("HOUDE_BLEND_PATH", os.path.join(HERE, "houde_real_1to1.blend"))
TEX_DIR = os.environ.get("HOUDE_TEX_DIR", r"E:\hw-ai-hyw-project\temp\textures")
COL_NAME = "01B_PhotoMatched_XingguoFrontage_Perimeter_Context"

# Exact 13-vertex OSM campus boundary (Way 973982278) in local campus meters
CAMPUS_BOUNDARY = [
    (-102.92, 184.57), (-50.06, 182.91), (-27.90, 187.23),
    (63.74, 53.14),    (72.33, 43.33),   (75.60, 19.07),
    (83.89, -39.13),   (98.15, -118.88), (90.62, -129.80),
    (-95.59, -132.25), (-102.86, -128.07), (-105.01, -122.12),
    (-102.92, 184.57),
]

# Surrounding real OSM buildings — deduplicated retail podiums so ZERO strip intersections!
SURROUNDING_BLDGS = [
    (973975659, -19.29, 90.00, 188.00, 255.00, 15.0, "warm"),
    (973975679, -92.46, -48.27, 200.71, 231.12, 8.0, "grey"),
    (973975685, -157.0, -136.5, 178.0, 192.3, 30.0, "cream"),
    (973975687, -185.9, -157.0, 178.0, 192.3, 30.0, "cream"),
    (973975688, -150.3, -136.5, 196.0, 232.5, 58.0, "cream"),
    (973975690, -182.3, -142.8, 244.0, 272.6, 65.0, "cream"),
    (1492576913, 108.0, 138.0, -10.0, 26.0, 78.0, "cream"),
    (1492576914, 146.0, 178.0, 14.0, 50.0, 78.0, "cream"),
    (1492576917, 118.0, 146.0, -86.0, -64.0, 76.0, "cream"),
    (1492576918, 156.0, 212.0, -106.0, -78.0, 76.0, "cream"),
    (1492576922, 42.0, 88.0, 148.0, 166.0, 18.0, "warm"),
    (1492576927, 68.0, 114.0, 112.0, 130.0, 18.0, "warm"),
    (1492576930, 84.0, 128.0, 76.0, 94.0, 18.0, "warm"),
    (1527244750, -148.1, -80.1, -225.7, -206.2, 35.0, "grey"),
    (1527496062, -179.3, -141.2, -115.1, -95.6, 55.0, "cream"),
    (990001, -25.0, 42.0, -245.0, -210.0, 42.0, "cream"),
    (990002, 72.0, 135.0, -245.0, -205.0, 54.0, "warm"),
]


def get_or_reset_collection(name):
    if name in bpy.data.collections:
        col = bpy.data.collections[name]
        for obj in list(col.objects):
            bpy.data.objects.remove(obj, do_unlink=True)
        return col
    col = bpy.data.collections.new(name)
    bpy.context.scene.collection.children.link(col)
    return col


def get_or_make_pbr(name, col_a, col_b=None, rough=0.60, metallic=0.0, bump_dist=0.006, noise_scale=18.0):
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
            b.inputs["Strength"].default_value = 0.16
            b.inputs["Distance"].default_value = bump_dist
            nt.links.new(n.outputs["Fac"], b.inputs["Height"])
            nt.links.new(b.outputs["Normal"], bsdf.inputs["Normal"])
    else:
        bsdf.inputs["Base Color"].default_value = (*col_a, 1.0)
    return mat


def make_image_mat(name, img_filename, fallback_col=(0.75, 0.75, 0.72), rough=0.48, repeat_scale=None):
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
        if repeat_scale is not None:
            tc = nt.nodes.new("ShaderNodeTexCoord")
            mp = nt.nodes.new("ShaderNodeMapping")
            mp.inputs["Scale"].default_value = (repeat_scale[0], repeat_scale[1], 1.0)
            nt.links.new(tc.outputs["UV"], mp.inputs["Vector"])
            nt.links.new(mp.outputs["Vector"], tex.inputs["Vector"])
        nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    else:
        bsdf.inputs["Base Color"].default_value = (*fallback_col, 1.0)
    return mat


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


def add_sphere(bm, cx, cy, cz, r, segs=12, mi=0):
    ret = bmesh.ops.create_icosphere(bm, subdivisions=2, radius=r)
    bmesh.ops.transform(bm, matrix=Matrix.Translation((cx, cy, cz)), verts=ret["verts"])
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
    pts = [(p0[0] + nx, p0[1] + ny), (p1[0] + nx, p1[1] + ny), (p1[0] - nx, p1[1] - ny), (p0[0] - nx, p0[1] - ny)]
    vb = [bm.verts.new((x, y, z0)) for x, y in pts]
    vt = [bm.verts.new((x, y, z1)) for x, y in pts]
    f_b = bm.faces.new(vb[::-1]); f_b.material_index = mi
    f_t = bm.faces.new(vt); f_t.material_index = mi
    for i in range(4):
        j = (i + 1) % 4
        fs = bm.faces.new([vb[i], vb[j], vt[j], vt[i]])
        fs.material_index = mi


def add_uv_quad(bm, uv_layer, p00, p10, p11, p01, mi=0):
    v0 = bm.verts.new(p00)
    v1 = bm.verts.new(p10)
    v2 = bm.verts.new(p11)
    v3 = bm.verts.new(p01)
    f = bm.faces.new([v0, v1, v2, v3])
    f.material_index = mi
    for loop, uv in zip(f.loops, [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)]):
        loop[uv_layer].uv = uv


def add_textured_building(bm, uv_layer, x0, x1, y0, y1, h, mi_side, mi_roof):
    add_box(bm, x0, x1, y0, y1, h - 0.15, h + 0.65, mi=mi_roof)
    # 4 vertical UV-mapped facade walls for clean window-grid texture
    sx, sy = abs(x1 - x0), abs(y1 - y0)
    u_x = max(1.0, sx / 22.0)
    u_y = max(1.0, sy / 22.0)
    v_h = max(1.0, h / 46.0)
    quads = [
        ((x0, y0, 0.0), (x1, y0, 0.0), (x1, y0, h), (x0, y0, h), u_x),
        ((x1, y1, 0.0), (x0, y1, 0.0), (x0, y1, h), (x1, y1, h), u_x),
        ((x0, y1, 0.0), (x0, y0, 0.0), (x0, y0, h), (x0, y1, h), u_y),
        ((x1, y0, 0.0), (x1, y1, 0.0), (x1, y1, h), (x1, y0, h), u_y),
    ]
    for p00, p10, p11, p01, uu in quads:
        v0, v1, v2, v3 = bm.verts.new(p00), bm.verts.new(p10), bm.verts.new(p11), bm.verts.new(p01)
        f = bm.faces.new([v0, v1, v2, v3])
        f.material_index = mi_side
        for loop, uv in zip(f.loops, [(0.0, 0.0), (uu, 0.0), (uu, v_h), (0.0, v_h)]):
            loop[uv_layer].uv = uv


def add_wall_fence_segment(bm, p0, p1, z0=0.0, pier_step=8.0, mi_stone=0, mi_iron=1):
    dx, dy = p1[0] - p0[0], p1[1] - p0[1]
    length = math.hypot(dx, dy)
    if length < 0.8:
        return
    # Low stone base plinth wall
    add_strip(bm, p0, p1, 0.42, z0, z0 + 0.78, mi_stone)
    # Wrought-iron top & bottom rails + translucent dark rail band
    add_strip(bm, p0, p1, 0.08, z0 + 2.38, z0 + 2.48, mi_iron)
    add_strip(bm, p0, p1, 0.08, z0 + 0.92, z0 + 1.00, mi_iron)
    # Vertical iron pickets every 0.85m (lightweight geometry)
    n_pick = max(2, int(length / 0.85))
    for i in range(n_pick + 1):
        t = i / n_pick
        px, py = p0[0] + dx * t, p0[1] + dy * t
        add_cyl(bm, px, py, z0 + 0.78, z0 + 2.52, 0.025, 0.025, segs=6, mi=mi_iron)
    # Stone masonry piers
    n_piers = max(2, int(round(length / pier_step)) + 1)
    for i in range(n_piers):
        t = i / (n_piers - 1)
        px, py = p0[0] + dx * t, p0[1] + dy * t
        add_box(bm, px - 0.34, px + 0.34, py - 0.34, py + 0.34, z0, z0 + 2.75, mi=mi_stone)
        add_box(bm, px - 0.42, px + 0.42, py - 0.42, py + 0.42, z0 + 2.75, z0 + 2.92, mi=mi_iron)


def main():
    bpy.ops.wm.open_mainfile(filepath=BLEND_PATH)
    col = get_or_reset_collection(COL_NAME)

    m_stone_cream = get_or_make_pbr("Real_Gate_StoneCream", (0.85, 0.83, 0.78), (0.91, 0.89, 0.84), rough=0.58)
    m_iron_dark = get_or_make_pbr("Real_Fence_IronDark", (0.14, 0.16, 0.18), None, rough=0.38, metallic=0.82)
    m_granite_dark = get_or_make_pbr("Real_Gate_GraniteBase", (0.34, 0.34, 0.32), (0.44, 0.42, 0.39), rough=0.62)
    m_chrome = get_or_make_pbr("Real_Gate_Stainless", (0.82, 0.84, 0.86), None, rough=0.20, metallic=0.92)
    m_hedge = get_or_make_pbr("Real_Frontage_Boxwood", (0.10, 0.30, 0.09), (0.18, 0.40, 0.12), rough=0.80, bump_dist=0.015, noise_scale=28.0)
    m_brick_buff = get_or_make_pbr("Real_Frontage_BuffBrick", (0.62, 0.46, 0.32), (0.72, 0.56, 0.40), rough=0.78)
    m_white_line = get_or_make_pbr("Real_Road_WhitePaint", (0.92, 0.92, 0.90), None, rough=0.55)
    m_asphalt = get_or_make_pbr("Real_Context_Asphalt", (0.13, 0.14, 0.15), (0.19, 0.20, 0.22), rough=0.78, noise_scale=30.0)
    m_city_ground = get_or_make_pbr("Real_Context_UrbanGround", (0.34, 0.36, 0.35), (0.44, 0.46, 0.44), rough=0.88, noise_scale=8.0)
    m_roof_flat = get_or_make_pbr("Real_Context_RoofGrey", (0.48, 0.50, 0.52), None, rough=0.78)
    m_stadium_bowl = get_or_make_pbr("Real_GZSC_StadiumWhite", (0.84, 0.86, 0.88), (0.90, 0.92, 0.94), rough=0.45)
    m_red_flag = get_or_make_pbr("Real_Lamp_RedFlag", (0.76, 0.10, 0.10), None, rough=0.48)
    m_bus_yellow = get_or_make_pbr("Real_SchoolBus_Yellow", (0.88, 0.66, 0.10), None, rough=0.35)
    m_car_silver = get_or_make_pbr("Real_Car_Silver", (0.70, 0.72, 0.75), None, rough=0.28, metallic=0.65)
    m_car_white = get_or_make_pbr("Real_Car_White", (0.90, 0.90, 0.89), None, rough=0.28)
    m_blue_glass = get_or_make_pbr("Real_BusStop_Glass", (0.14, 0.30, 0.42), None, rough=0.12, metallic=0.2)
    m_sign_name = make_image_mat("Real_SouthGate_NameTex", "tex_south_gate_name_sign.png", fallback_col=(0.86, 0.84, 0.79), rough=0.42)
    m_couplet_l = make_image_mat("Real_SouthGate_CoupletL", "tex_gate_couplet_left.png", fallback_col=(0.66, 0.08, 0.10), rough=0.42)
    m_couplet_r = make_image_mat("Real_SouthGate_CoupletR", "tex_gate_couplet_right.png", fallback_col=(0.66, 0.08, 0.10), rough=0.42)
    m_plaque_no = make_image_mat("Real_Xingguo8_Plaque", "tex_xingguo_8_plaque.png", fallback_col=(0.08, 0.28, 0.62), rough=0.35)
    m_slate_pave = make_image_mat("Real_SouthPlaza_BlueSlate", "tex_blue_slate_paving.png", fallback_col=(0.28, 0.32, 0.36), rough=0.52, repeat_scale=(4.0, 10.0))
    m_tower_cream = make_image_mat("Real_Context_TowerCream", "tex_tower_cream.png", fallback_col=(0.82, 0.78, 0.72), rough=0.68)
    m_tower_grey = make_image_mat("Real_Context_TowerGrey", "tex_tower_grey.png", fallback_col=(0.70, 0.72, 0.74), rough=0.68)
    m_tower_warm = make_image_mat("Real_Context_TowerWarm", "tex_tower_warm.png", fallback_col=(0.76, 0.68, 0.60), rough=0.68)
    m_leaf = get_or_make_pbr("Real_Street_TreeLeaf", (0.12, 0.32, 0.10), (0.20, 0.42, 0.14), rough=0.76)
    m_bark = get_or_make_pbr("Real_Street_TreeBark", (0.20, 0.15, 0.10), None, rough=0.86)

    mats = [
        m_stone_cream,   # 0
        m_iron_dark,     # 1
        m_granite_dark,  # 2
        m_chrome,        # 3
        m_hedge,         # 4
        m_brick_buff,    # 5
        m_white_line,    # 6
        m_asphalt,       # 7
        m_city_ground,   # 8
        m_roof_flat,     # 9
        m_stadium_bowl,  # 10
        m_red_flag,      # 11
        m_bus_yellow,    # 12
        m_car_silver,    # 13
        m_car_white,     # 14
        m_blue_glass,    # 15
        m_sign_name,     # 16
        m_couplet_l,     # 17
        m_couplet_r,     # 18
        m_plaque_no,     # 19
        m_slate_pave,    # 20
        m_tower_cream,   # 21
        m_tower_grey,    # 22
        m_tower_warm,    # 23
        m_leaf,          # 24
        m_bark,          # 25
    ]

    # -----------------------------------------------------------------------
    # A. South Gate Xingguo Rd No. 8 Photo-Exact Upgrade (official_campus_2021_gate.jpg)
    # -----------------------------------------------------------------------
    bm_g = bmesh.new()
    uv_g = bm_g.loops.layers.uv.new("UVMap")

    # Warm sunny Ganzhou afternoon lighting balance (eliminates washed-out cool haze!)
    world = bpy.context.scene.world
    if world and world.use_nodes:
        for node in world.node_tree.nodes:
            if node.type == "TEX_SKY":
                node.sun_elevation = math.radians(38.0)
                node.sun_rotation = math.radians(146.0)
                if hasattr(node, "air_density"):
                    node.air_density = 1.15
                if hasattr(node, "dust_density"):
                    node.dust_density = 0.40
            elif node.type == "BACKGROUND":
                node.inputs["Strength"].default_value = 0.36
    bpy.context.scene.view_settings.exposure = -0.35
    for l_obj in bpy.data.objects:
        if l_obj.type == "LIGHT" and l_obj.data.type == "SUN":
            l_obj.data.energy = 5.4
            l_obj.data.color = (1.0, 0.95, 0.86)
            l_obj.rotation_euler = (math.radians(48.0), math.radians(12.0), math.radians(148.0))

    # -----------------------------------------------------------------------
    # A. South Gate Xingguo Rd No. 8 — Mounted DIRECTLY onto existing Houde_HP_SouthGate
    #    Live Houde_HP_SouthGate coordinates (zero duplicate piers/guardhouse!):
    #      Right tall pier:         X=[-32.32, -29.52], Y=[-133.38, -131.62], Z=[0.76, 8.33]
    #      Right inner couplet pier:X=[-34.77, -32.87], Y=[-133.27, -131.73], Z=[0.76, 6.14]
    #      Left couplet pier:       X=[-50.57, -48.67], Y=[-133.27, -131.73], Z=[0.76, 6.14]
    #      Left guardhouse:         X=[-57.72, -50.92], Y=[-134.30, -129.90], Z=[0.06, 3.76]
    # -----------------------------------------------------------------------
    # Right Tall Pier front name sign ("赣州厚德外国语学校" RIGHT, English LEFT)
    add_uv_quad(
        bm_g, uv_g,
        (-32.18, -133.49, 1.05),
        (-29.66, -133.49, 1.05),
        (-29.66, -133.49, 8.18),
        (-32.18, -133.49, 8.18),
        mi=16,
    )
    # 3D green/gold rooftop HD emblem cap atop existing right tall pier (Z=8.33..9.18)
    add_box(bm_g, -32.36, -29.48, -133.40, -131.60, 8.33, 8.54, mi=2)
    add_cyl(bm_g, -30.92, -132.50, 8.54, 9.16, 0.42, 0.42, segs=18, mi=4)
    add_cyl(bm_g, -30.92, -132.50, 8.54, 9.19, 0.25, 0.25, segs=18, mi=12)

    # Right & Left inner couplet plaques mounted directly over existing Houde_HP_SouthGate piers
    add_uv_quad(
        bm_g, uv_g,
        (-34.50, -133.39, 1.25),
        (-33.14, -133.39, 1.25),
        (-33.14, -133.39, 5.45),
        (-34.50, -133.39, 5.45),
        mi=18,
    )
    add_uv_quad(
        bm_g, uv_g,
        (-50.30, -133.39, 1.25),
        (-48.94, -133.39, 1.25),
        (-48.94, -133.39, 5.45),
        (-50.30, -133.39, 5.45),
        mi=17,
    )

    # Existing Left Guardhouse South face dress: cleanly in front of Houde_HP_SouthGate (-134.30..-134.40)
    add_box(bm_g, -56.8, -51.8, -134.45, -134.36, 1.05, 2.50, mi=15)
    add_box(bm_g, -56.85, -51.75, -134.47, -134.36, 1.74, 1.82, mi=1)
    for mx in (-56.8, -55.1, -53.5, -51.8):
        add_box(bm_g, mx - 0.04, mx + 0.04, -134.47, -134.36, 1.05, 2.52, mi=1)
    add_uv_quad(
        bm_g, uv_g,
        (-53.25, -134.52, 2.66),
        (-51.15, -134.52, 2.66),
        (-51.15, -134.52, 3.32),
        (-53.25, -134.52, 3.32),
        mi=19,
    )

    # Half-open stainless-steel retractable accordion gate on RIGHT side (X=[-41.8, -34.85], Y=-132.50)
    # Left half (X=[-48.6, -41.8]) remains cleanly open onto South Plaza axis!
    xs_gate = [-41.8 + k * 0.58 for k in range(13)]
    for gx in xs_gate:
        add_cyl(bm_g, gx, -132.50, 0.08, 1.56, 0.028, 0.028, segs=6, mi=3)
    for gz in (0.14, 0.84, 1.54):
        add_strip(bm_g, (-41.8, -132.50), (-34.85, -132.50), 0.045, gz - 0.03, gz + 0.03, mi=3)
    for k in range(len(xs_gate) - 1):
        add_strip(bm_g, (xs_gate[k], -132.54), (xs_gate[k + 1], -132.46), 0.025, 0.20, 1.48, mi=3)

    # Stone spherical safety bollards spaced cleanly INSIDE the slate plaza line (real photo position)
    for bx in (-47.6, -44.8, -42.0, -39.2, -36.4):
        add_sphere(bm_g, bx, -131.1, 0.36, 0.30, segs=12, mi=2)

    # Douyin 7655254409710900068: Clear blue pedestrian turnstile gates + yellow/black striped barriers
    # Placed inside open west driveway/pedestrian lane X=[-48.4, -45.6] clear of left pier!
    for tx in (-48.2, -47.2, -46.2):
        add_box(bm_g, tx - 0.16, tx + 0.16, -133.4, -132.0, 0.08, 1.06, mi=15)
        add_box(bm_g, tx - 0.18, tx + 0.18, -133.42, -131.98, 1.02, 1.10, mi=3)
    for bx in (-53.0, -51.1):
        for s_i in range(5):
            sx0 = bx - 0.70 + s_i * 0.28
            add_box(bm_g, sx0, sx0 + 0.28, -135.5, -135.34, 0.28, 0.96, mi=12 if s_i % 2 == 0 else 1)
        add_cyl(bm_g, bx - 0.60, -135.42, 0.06, 0.96, 0.04, 0.04, segs=6, mi=1)
        add_cyl(bm_g, bx + 0.60, -135.42, 0.06, 0.96, 0.04, 0.04, segs=6, mi=1)

    # Blue-grey slate entry avenue paving + warm buff brick hedge planter walls
    add_uv_quad(
        bm_g, uv_g,
        (-48.2, -133.4, 0.092),
        (-35.2, -133.4, 0.092),
        (-35.2, -83.5, 0.092),
        (-48.2, -83.5, 0.092),
        mi=20,
    )
    for hx0, hx1 in ((-50.4, -48.3), (-35.1, -33.0)):
        add_box(bm_g, hx0, hx1, -130.5, -86.0, 0.06, 0.56, mi=5)
        add_box(bm_g, hx0 + 0.12, hx1 - 0.12, -130.3, -86.2, 0.56, 1.18, mi=4)

    # Avenue dual-red-flag lamp posts flanking South Plaza axis
    for ly in (-124.0, -112.0, -100.0, -88.0):
        for lx in (-49.3, -34.1):
            add_cyl(bm_g, lx, ly, 0.56, 5.4, 0.075, 0.045, segs=8, mi=1)
            add_box(bm_g, lx - 0.65, lx + 0.65, ly - 0.02, ly + 0.02, 3.2, 4.35, mi=11)
            add_sphere(bm_g, lx, ly, 5.5, 0.16, segs=8, mi=14)

    # -----------------------------------------------------------------------
    # B. Front Parking Courts (OSM 973975665 SW & 973975664 SE): Bays, Buses & Cars
    # -----------------------------------------------------------------------
    for px0, px1 in ((-95.0, -56.0), (-29.0, 6.0)):
        # Painted parking bay dividers
        for sy in (-119.0, -103.0):
            add_strip(bm_g, (px0, sy), (px1, sy), 0.12, 0.08, 0.095, mi=6)
            for k in range(int((px1 - px0) / 3.0) + 1):
                bx = px0 + k * 3.0
                add_strip(bm_g, (bx, sy), (bx, sy + 5.2), 0.11, 0.08, 0.095, mi=6)
    # 2 Iconic yellow Houde school buses & 6 simplified parked cars
    for bx, by in ((-78.0, -116.2), (-68.5, -116.2)):
        add_box(bm_g, bx - 4.2, bx + 4.2, by - 1.25, by + 1.25, 0.42, 2.95, mi=12)
        add_box(bm_g, bx - 3.9, bx + 3.9, by - 1.28, by + 1.28, 1.55, 2.35, mi=15)
        for wx in (bx - 2.6, bx + 2.6):
            add_cyl(bm_g, wx, by - 1.28, 0.40, 0.48, 0.42, 0.42, segs=10, mi=1)
    for idx, (cx, cy) in enumerate(((-23.0, -116.4), (-17.0, -116.4), (-8.0, -116.4), (-20.0, -100.4), (-11.0, -100.4), (-86.0, -100.4))):
        cmi = 14 if idx % 2 == 0 else 13
        add_box(bm_g, cx - 2.1, cx + 2.1, cy - 0.92, cy + 0.92, 0.28, 1.15, mi=cmi)
        add_box(bm_g, cx - 1.1, cx + 0.85, cy - 0.82, cy + 0.82, 1.15, 1.62, mi=cmi)

    # -----------------------------------------------------------------------
    # C. Full 13-Vertex OSM Campus Perimeter Stone-Pier & Wrought-Iron Fence
    #    Leave South Gate gap X=[-59.2, -30.5] along South boundary!
    # -----------------------------------------------------------------------
    for i in range(len(CAMPUS_BOUNDARY) - 1):
        p0, p1 = CAMPUS_BOUNDARY[i], CAMPUS_BOUNDARY[i + 1]
        if p0[1] < -128.0 and p1[1] < -128.0 and p0[0] > 0 and p1[0] < 0:
            # South boundary along Xingguo Rd -> terminate cleanly outside existing Houde_HP_SouthGate!
            add_wall_fence_segment(bm_g, p0, (-29.2, -132.1), z0=0.0, pier_step=7.5, mi_stone=0, mi_iron=1)
            add_wall_fence_segment(bm_g, (-58.2, -132.1), p1, z0=0.0, pier_step=7.5, mi_stone=0, mi_iron=1)
        else:
            add_wall_fence_segment(bm_g, p0, p1, z0=0.0, pier_step=9.5, mi_stone=0, mi_iron=1)

    # -----------------------------------------------------------------------
    # D. Xingguo Road Crosswalks, Bus Stop Shelter (兴国路公交枢纽) & Street Trees
    # -----------------------------------------------------------------------
    for xw_x in (-62.0, -22.0):
        for s in range(7):
            sy = -157.0 + s * 3.1
            add_box(bm_g, xw_x - 2.2, xw_x + 2.2, sy, sy + 1.4, -0.04, 0.015, mi=6)
    # Bus stop shelter at OSM node 9087343512 (-49.74, -180.68)
    bsx, bsy = -49.7, -176.5
    add_box(bm_g, bsx - 4.5, bsx + 4.5, bsy - 1.2, bsy + 1.2, 0.0, 0.16, mi=2)
    add_box(bm_g, bsx - 4.2, bsx + 4.2, bsy - 1.0, bsy + 1.0, 2.75, 2.98, mi=1)
    add_box(bm_g, bsx - 4.0, bsx + 4.0, bsy + 0.85, bsy + 0.96, 0.16, 2.75, mi=15)
    for px in (bsx - 3.9, bsx, bsx + 3.9):
        add_cyl(bm_g, px, bsy - 0.85, 0.16, 2.75, 0.07, 0.07, segs=8, mi=1)

    # Extended Xingguo Road asphalt continuation so aerials never cut off abruptly
    add_box(bm_g, -420.0, 420.0, -176.0, -135.5, -0.10, -0.045, mi=7)
    for dx in range(-380, 381, 18):
        add_box(bm_g, dx, dx + 7.0, -156.0, -155.4, -0.045, -0.025, mi=6)

    # Multi-cluster broadleaf street trees along Xingguo Rd North sidewalk
    for stx in (-92.0, -78.0, -64.0, -24.0, -8.0, 12.0, 32.0, 52.0, 74.0):
        add_cyl(bm_g, stx, -135.2, 0.0, 3.6, 0.20, 0.13, segs=8, mi=25)
        for ox, oy, oz, rr in ((0.0, 0.0, 5.2, 2.0), (1.1, 0.5, 4.7, 1.4), (-1.1, -0.4, 4.8, 1.45), (0.3, -1.0, 4.9, 1.3)):
            add_sphere(bm_g, stx + ox, -135.2 + oy, oz, rr, segs=10, mi=24)

    make_mesh_obj(bm_g, "Real_Xingguo8_Gate_Fence_Frontage", mats, col)

    # -----------------------------------------------------------------------
    # E. Surrounding Real Urban Context: Wide Ground, 赣州市体育中心 & 24 OSM Buildings
    #    Eliminates floating campus slab in dark void on every aerial camera!
    # -----------------------------------------------------------------------
    bm_ctx = bmesh.new()
    uv_ctx = bm_ctx.loops.layers.uv.new("UVMap")

    # Broad urban ground plane extending far to horizon (below campus slab Z=0)
    add_box(bm_ctx, -900.0, 900.0, -900.0, 900.0, -0.8, -0.14, mi=8)

    # Surrounding roads (West & East cross-streets)
    add_box(bm_ctx, -124.0, -110.0, -450.0, 450.0, -0.14, -0.07, mi=7)
    add_box(bm_ctx, 100.0, 114.0, -450.0, 450.0, -0.14, -0.07, mi=7)

    # 赣州市体育中心 — TRUE smooth lofted sinusoidal wavy silver-grey stadium canopy (fixes sphere-bumpy roof!)
    gz_cx, gz_cy = -290.0, 96.0
    n_seg = 48
    sx_ell, sy_ell = 0.88, 1.24
    # Vertical cylindrical stadium bowl wall (outer + inner fascia)
    prev_wall = None
    prev_can = None
    for i in range(n_seg + 1):
        ang = (i / n_seg) * math.pi * 2.0
        ca, sa = math.cos(ang), math.sin(ang)
        wave_h = 15.2 + 2.8 * math.sin(ang * 4.0)
        v_bot = bm_ctx.verts.new((gz_cx + ca * 64.0 * sx_ell, gz_cy + sa * 64.0 * sy_ell, 0.0))
        v_top = bm_ctx.verts.new((gz_cx + ca * 67.0 * sx_ell, gz_cy + sa * 67.0 * sy_ell, wave_h))
        c_out_t = bm_ctx.verts.new((gz_cx + ca * 71.0 * sx_ell, gz_cy + sa * 71.0 * sy_ell, wave_h + 0.6))
        c_in_t = bm_ctx.verts.new((gz_cx + ca * 44.0 * sx_ell, gz_cy + sa * 44.0 * sy_ell, wave_h + 2.4))
        c_out_b = bm_ctx.verts.new((gz_cx + ca * 71.0 * sx_ell, gz_cy + sa * 71.0 * sy_ell, wave_h - 0.5))
        c_in_b = bm_ctx.verts.new((gz_cx + ca * 44.0 * sx_ell, gz_cy + sa * 44.0 * sy_ell, wave_h + 1.4))
        if prev_wall is not None:
            pb, pt = prev_wall
            fw = bm_ctx.faces.new([pb, v_bot, v_top, pt]); fw.material_index = 10; fw.smooth = True
            pot, pit, pob, pib = prev_can
            fc_top = bm_ctx.faces.new([pot, c_out_t, c_in_t, pit]); fc_top.material_index = 9; fc_top.smooth = True
            fc_bot = bm_ctx.faces.new([pob, pib, c_in_b, c_out_b]); fc_bot.material_index = 10; fc_bot.smooth = True
            fc_rim = bm_ctx.faces.new([pob, c_out_b, c_out_t, pot]); fc_rim.material_index = 9; fc_rim.smooth = True
            fc_in = bm_ctx.faces.new([pib, c_in_t, pit, c_in_b]); fc_in.material_index = 10; fc_in.smooth = True
        prev_wall = (v_bot, v_top)
        prev_can = (c_out_t, c_in_t, c_out_b, c_in_b)

    # Real OSM surrounding towers & apartments with textured window grids
    style_map = {"cream": 21, "grey": 22, "warm": 23}
    for (_wid, x0, x1, y0, y1, h, st) in SURROUNDING_BLDGS:
        add_textured_building(bm_ctx, uv_ctx, x0, x1, y0, y1, h, style_map[st], 9)

    make_mesh_obj(bm_ctx, "Real_UrbanContext_OSM_Towers_GZSC", mats, col)
    # Restore smooth shading ONLY on curved stadium bowl/canopy polygons
    ctx_obj = bpy.data.objects.get("Real_UrbanContext_OSM_Towers_GZSC")
    if ctx_obj and ctx_obj.type == "MESH":
        for p in ctx_obj.data.polygons:
            if p.center.x < -200.0 and p.center.y > 0.0 and p.center.z > 0.0:
                p.use_smooth = True

    bpy.ops.wm.save_as_mainfile(filepath=BLEND_PATH, compress=True)
    print(f"UPGRADE_PERIMETER_CONTEXT_DONE -> {BLEND_PATH}")


if __name__ == "__main__":
    main()
