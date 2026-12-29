import os
import math
import bpy
import bmesh
from mathutils import Vector, Matrix

BLEND_PATH = r"D:\blender\houde_real_1to1\houde_real_1to1.blend"
OUT_DIR = r"D:\blender\houde_real_1to1"

bpy.ops.wm.open_mainfile(filepath=BLEND_PATH)
scene = bpy.context.scene


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------
def get_or_create_collection(name):
    if name in bpy.data.collections:
        col = bpy.data.collections[name]
        for obj in list(col.objects):
            bpy.data.objects.remove(obj, do_unlink=True)
        return col
    col = bpy.data.collections.new(name)
    scene.collection.children.link(col)
    return col


def make_mat(name, color, roughness=0.55, metallic=0.0, emission=None, emission_strength=0.0):
    if name in bpy.data.materials:
        mat = bpy.data.materials[name]
    else:
        mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    if bsdf is None:
        nt.nodes.clear()
        bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
        out = nt.nodes.new("ShaderNodeOutputMaterial")
        nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    bsdf.inputs["Base Color"].default_value = (*color, 1.0)
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = metallic
    if emission is not None and "Emission Color" in bsdf.inputs:
        bsdf.inputs["Emission Color"].default_value = (*emission, 1.0)
        bsdf.inputs["Emission Strength"].default_value = emission_strength
    return mat


def find_chinese_font():
    candidates = [
        r"C:\Windows\Fonts\simhei.ttf",
        r"C:\Windows\Fonts\msyhbd.ttc",
        r"C:\Windows\Fonts\msyh.ttc",
        r"C:\Windows\Fonts\simkai.ttf",
        r"C:\Windows\Fonts\simsun.ttc",
    ]
    for path in candidates:
        if os.path.exists(path):
            try:
                return bpy.data.fonts.load(path, check_existing=True)
            except Exception:
                pass
    return None


def add_box(bm, cx, cy, cz, sx, sy, sz, mat_idx=0, rot_z=0.0):
    mat = Matrix.Translation((cx, cy, cz)) @ Matrix.Rotation(rot_z, 4, 'Z') @ Matrix.Diagonal((sx, sy, sz, 1.0))
    res = bmesh.ops.create_cube(bm, size=1.0, matrix=mat)
    verts = res["verts"]
    vset = set(verts)
    for f in bm.faces:
        if all(v in vset for v in f.verts):
            f.material_index = mat_idx


def add_cyl(bm, cx, cy, cz, radius, depth, segs=16, mat_idx=0, rot_x=0.0, rot_y=0.0, rot_z=0.0):
    mat = (
        Matrix.Translation((cx, cy, cz))
        @ Matrix.Rotation(rot_z, 4, 'Z')
        @ Matrix.Rotation(rot_y, 4, 'Y')
        @ Matrix.Rotation(rot_x, 4, 'X')
    )
    res = bmesh.ops.create_cone(
        bm, cap_ends=True, cap_tris=False, segments=segs,
        radius1=radius, radius2=radius, depth=depth, matrix=mat
    )
    vset = set(res["verts"])
    for f in bm.faces:
        if all(v in vset for v in f.verts):
            f.material_index = mat_idx


def add_sphere(bm, cx, cy, cz, rx, ry, rz, mat_idx=0, segs=10):
    mat = Matrix.Translation((cx, cy, cz)) @ Matrix.Diagonal((rx, ry, rz, 1.0))
    res = bmesh.ops.create_uvsphere(bm, u_segments=segs, v_segments=max(6, segs // 2), radius=1.0, matrix=mat)
    vset = set(res["verts"])
    for f in bm.faces:
        if all(v in vset for v in f.verts):
            f.material_index = mat_idx


def create_text_obj(name, text, loc, size, extrude, mat, col, rot=(math.pi / 2, 0.0, 0.0), font=None, space_char=1.15):
    curve = bpy.data.curves.new(name=name + "_Curve", type='FONT')
    curve.body = text
    curve.size = size
    curve.extrude = extrude
    curve.bevel_depth = min(0.015, extrude * 0.2)
    curve.align_x = 'CENTER'
    curve.align_y = 'CENTER'
    curve.space_character = space_char
    if font is not None:
        curve.font = font
    obj = bpy.data.objects.new(name, curve)
    obj.location = loc
    obj.rotation_euler = rot
    obj.data.materials.append(mat)
    col.objects.link(obj)
    return obj


# ---------------------------------------------------------------------------
# Materials (Daylight PBR calibrated to user's 3 real photos)
# ---------------------------------------------------------------------------
m_white_plaster = make_mat("Real_Photo_WhitePlaster", (0.91, 0.91, 0.89), roughness=0.62)
m_red_sign = make_mat("Real_Photo_RedSign3D", (0.76, 0.09, 0.09), roughness=0.35, metallic=0.15)
m_gold_sign = make_mat("Real_Photo_GoldSign3D", (0.78, 0.62, 0.22), roughness=0.28, metallic=0.82)
m_dark_text = make_mat("Real_Photo_DarkSignText", (0.14, 0.16, 0.19), roughness=0.35, metallic=0.35)
m_black_granite = make_mat("Real_Photo_BlackGranite", (0.045, 0.052, 0.055), roughness=0.16, metallic=0.05)
m_dark_step = make_mat("Real_Photo_DarkStepStone", (0.12, 0.13, 0.14), roughness=0.45)
m_rough_stone = make_mat("Real_Photo_RoughMasonryWall", (0.36, 0.34, 0.30), roughness=0.88)
m_blue_slate = make_mat("Real_Photo_BlueGreySlate", (0.30, 0.34, 0.37), roughness=0.58)
m_pebble_strip = make_mat("Real_Photo_PebbleStrip", (0.52, 0.48, 0.40), roughness=0.85)
m_shrub_green = make_mat("Real_Photo_ShrubGreen", (0.11, 0.27, 0.09), roughness=0.82)
m_flower_red = make_mat("Real_Photo_FlowerRed", (0.78, 0.12, 0.12), roughness=0.65)
m_flower_yellow = make_mat("Real_Photo_FlowerYellow", (0.88, 0.68, 0.12), roughness=0.65)
m_pot_white = make_mat("Real_Photo_PotWhite", (0.86, 0.86, 0.84), roughness=0.45)
m_wood_frame = make_mat("Real_Photo_BulletinWood", (0.28, 0.16, 0.09), roughness=0.55)
m_board_paper = make_mat("Real_Photo_BulletinPaper", (0.88, 0.90, 0.92), roughness=0.45)
m_dark_metal = make_mat("Real_Photo_DarkMetal", (0.14, 0.15, 0.16), roughness=0.38, metallic=0.72)
m_chrome = make_mat("Real_Photo_ChromePole", (0.80, 0.82, 0.85), roughness=0.18, metallic=0.92)
m_ac_white = make_mat("Real_Photo_ACUnit", (0.84, 0.85, 0.84), roughness=0.48)
m_ac_fan = make_mat("Real_Photo_ACFan", (0.16, 0.17, 0.18), roughness=0.55)
m_cyan_glass = make_mat("Real_Photo_CyanCanopyGlass", (0.08, 0.42, 0.48), roughness=0.15, metallic=0.1)
m_win_glass = make_mat("Real_Photo_WindowGlass", (0.14, 0.21, 0.26), roughness=0.12, metallic=0.15)
m_court_green = make_mat("Real_Photo_CourtGreen", (0.09, 0.46, 0.30), roughness=0.62)
m_court_red = make_mat("Real_Photo_CourtTerracotta", (0.64, 0.24, 0.17), roughness=0.65)
m_court_orange = make_mat("Real_Photo_CourtKeyOrange", (0.76, 0.34, 0.16), roughness=0.62)
m_court_line = make_mat("Real_Photo_CourtWhiteLine", (0.94, 0.94, 0.92), roughness=0.50)

cn_font = find_chinese_font()
print("Loaded Chinese font:", cn_font.filepath if cn_font else "None (fallback)")


# ===========================================================================
# 1. CONFUCIUS PLAZA & QIUSUO HALL 1:1 DETAILS (from image_3e9435 & 3e9413)
# ===========================================================================
print("1. Upgrading Confucius Plaza & Qiusuo Hall from real photos...")
col_cq = get_or_create_collection("03B_PhotoMatched_Confucius_Qiusuo_Details")

cq_mats = [
    m_white_plaster,  # 0
    m_red_sign,       # 1
    m_black_granite,  # 2
    m_dark_step,      # 3
    m_rough_stone,    # 4
    m_blue_slate,     # 5
    m_pebble_strip,   # 6
    m_shrub_green,    # 7
    m_flower_red,     # 8
    m_flower_yellow,  # 9
    m_pot_white,      # 10
    m_wood_frame,     # 11
    m_board_paper,    # 12
    m_dark_metal,     # 13
    m_ac_white,       # 14
    m_ac_fan,         # 15
    m_win_glass,      # 16
]

bm = bmesh.new()

# --- 1A. Qiusuo Hall Roofline Brackets + Central Red Medallions + Portico ---
# Houde_HP_Qiusuo_PhotoFacade is X=[-71.7, -11.8], Y=[-63.6, -58.4], Z=[0.1, 23.0]
# Center X = -41.75
cx_q = -41.75
y_q_front = -60.35

# Metal brackets supporting "厚德博学" (left) and "文化天下" (right) on roof parapet
for bx in [-56.0, -53.2, -50.4, -47.6, -35.8, -33.0, -30.2, -27.4]:
    add_box(bm, bx, y_q_front + 0.45, 20.55, 0.08, 0.85, 0.08, mat_idx=13)
    add_box(bm, bx, y_q_front + 0.15, 20.10, 0.08, 0.08, 1.05, mat_idx=13)

# Central vertical column of red circular medallions between central arches (image_3e9413)
for mz in [11.6, 14.3, 17.0, 19.6]:
    add_cyl(bm, cx_q, y_q_front - 0.12, mz, radius=0.42, depth=0.14, segs=18, mat_idx=1, rot_x=math.pi / 2)

# 1F Entrance Portico Lintel + Festive Red Banner + Glass Double Doors (image_3e9413)
add_box(bm, cx_q, -63.55, 4.75, 13.8, 1.25, 1.15, mat_idx=0)  # clean white fascia lintel
add_box(bm, cx_q, -63.40, 3.65, 9.6, 0.16, 0.52, mat_idx=1)   # red festive welcome banner
# 4 red lanterns hanging under the portico
for lx in [cx_q - 3.8, cx_q - 1.4, cx_q + 1.4, cx_q + 3.8]:
    add_sphere(bm, lx, -63.35, 3.15, 0.24, 0.24, 0.28, mat_idx=1, segs=10)
# Glass entrance doors & dark aluminum mullions
add_box(bm, cx_q, -62.10, 1.65, 8.8, 0.12, 3.1, mat_idx=16)
for mx in [-4.2, -2.1, 0.0, 2.1, 4.2]:
    add_box(bm, cx_q + mx, -62.15, 1.65, 0.12, 0.18, 3.15, mat_idx=13)

# White AC outdoor units mounted under Qiusuo Hall 1F-3F front windows (image_3e9435)
ac_xs = [-67.7, -62.7, -53.7, -49.2, -33.7, -29.2, -20.2, -15.2]
for ax in ac_xs:
    for az in [1.15, 4.55, 8.55]:
        add_box(bm, ax + 0.85, -60.48, az, 0.82, 0.34, 0.56, mat_idx=14)
        add_cyl(bm, ax + 0.72, -60.66, az, radius=0.20, depth=0.04, segs=12, mat_idx=15, rot_x=math.pi / 2)

# --- 1B. Confucius Plaza 1:1 Overhaul (image_3e9435 & image_3e9413) ---
# Existing Houde_HP_Confucius_Plaza center: X=-41.7, Y=-74.6
cx_c, cy_c = -41.7, -74.6

# Blue-grey slate plaza apron + pebble/cobble border strip (raised cleanly to Z=0.14 to prevent Z-fighting)
add_box(bm, cx_c, cy_c, 0.11, 22.0, 18.0, 0.08, mat_idx=5)
# Pebble/cobble decorative strips on east and west flanks of the slate apron (image_3e9413)
add_box(bm, cx_c + 6.4, cy_c - 1.5, 0.135, 1.15, 14.5, 0.05, mat_idx=6)
add_box(bm, cx_c - 6.4, cy_c - 1.5, 0.135, 1.15, 14.5, 0.05, mat_idx=6)

# Black polished granite pedestal cladding (clean crisp stepped monolith beneath bronze statue)
add_box(bm, cx_c, cy_c, 1.48, 3.10, 2.75, 2.55, mat_idx=2)
add_box(bm, cx_c, cy_c, 2.82, 3.28, 2.92, 0.16, mat_idx=2)
add_box(bm, cx_c, cy_c, 0.24, 3.55, 3.15, 0.24, mat_idx=2)

# 5 Dark-grey granite front steps leading south from the pedestal (image_3e9435)
for s in range(5):
    step_y = cy_c - 1.65 - s * 0.42
    step_z = 0.88 - s * 0.16
    add_box(bm, cx_c, step_y, step_z * 0.5 + 0.10, 2.95, 0.44, step_z, mat_idx=3)

# Natural rough stacked-stone curved planter retaining walls flanking the steps (image_3e9435 & 3e9413)
for side in (-1, 1):
    # Flanking curved stone segments
    for k in range(7):
        ang = math.radians(-18 + k * 24)
        rad = 4.35
        px = cx_c + side * (1.85 + math.sin(ang) * 2.55)
        py = cy_c - 1.55 + (1.0 - math.cos(ang)) * 1.45 - (0.35 if k < 2 else 0.0)
        # Keep clear of the center steps
        if abs(px - cx_c) < 1.75 and py < cy_c - 1.4:
            continue
        add_box(bm, px, py, 0.48, 1.18, 0.52, 0.72, mat_idx=4, rot_z=side * ang * 0.55)
    # Stone wing wall bordering the steps
    add_box(bm, cx_c + side * 1.68, cy_c - 2.55, 0.48, 0.36, 2.15, 0.72, mat_idx=4)
    # Lush trimmed green shrub mounds inside both planters
    for sx_off, sy_off, rx, ry, rz in [
        (2.85, -2.05, 1.15, 0.95, 0.58),
        (3.65, -1.25, 1.05, 0.90, 0.55),
        (2.65, -0.55, 0.95, 0.85, 0.52),
        (3.45,  0.45, 0.90, 0.85, 0.50),
    ]:
        add_sphere(bm, cx_c + side * sx_off, cy_c + sy_off, 0.95, rx, ry, rz, mat_idx=7, segs=10)

# Semicircular front ring of 22 white ceramic pots with red & yellow flowers (image_3e9413)
for i in range(22):
    ang = math.radians(-165 + i * (150.0 / 21.0))
    rad = 4.95
    fx = cx_c + math.cos(ang) * rad
    fy = cy_c + math.sin(ang) * rad - 0.35
    if abs(fx - cx_c) < 1.55 and fy < cy_c - 1.2:
        continue
    add_cyl(bm, fx, fy, 0.28, radius=0.17, depth=0.28, segs=10, mat_idx=10)
    f_mat = 8 if (i % 3 != 1) else 9
    add_sphere(bm, fx, fy, 0.48, 0.22, 0.22, 0.16, mat_idx=f_mat, segs=8)

# Flanking wooden-framed glass campus bulletin boards (宣传栏, image_3e9413)
bulletin_specs = [
    (cx_c - 9.2, cy_c - 1.8, 0.0),
    (cx_c - 9.2, cy_c + 2.4, 0.0),
    (cx_c + 9.2, cy_c - 1.8, 0.0),
    (cx_c + 9.2, cy_c + 2.4, 0.0),
]
for bx, by, rot in bulletin_specs:
    # Two vertical wood posts + pitched top hood + display board
    add_box(bm, bx, by - 1.35, 1.15, 0.14, 0.14, 2.2, mat_idx=11)
    add_box(bm, bx, by + 1.35, 1.15, 0.14, 0.14, 2.2, mat_idx=11)
    add_box(bm, bx, by, 2.28, 0.55, 3.05, 0.14, mat_idx=11)
    add_box(bm, bx, by, 1.42, 0.12, 2.62, 1.28, mat_idx=11)
    add_box(bm, bx, by, 1.42, 0.15, 2.44, 1.12, mat_idx=12)

# Dark vertical courtyard light bollards flanking the walkway (image_3e9413)
for side in (-1, 1):
    for ly in [cy_c - 5.5, cy_c - 1.5, cy_c + 3.2]:
        add_box(bm, cx_c + side * 7.5, ly, 1.35, 0.22, 0.22, 2.55, mat_idx=13)

mesh_cq = bpy.data.meshes.new("Real_Confucius_Qiusuo_PhotoDetails_Mesh")
bm.to_mesh(mesh_cq)
bm.free()
for m in cq_mats:
    mesh_cq.materials.append(m)
obj_cq = bpy.data.objects.new("Real_Confucius_Qiusuo_PhotoDetails", mesh_cq)
col_cq.objects.link(obj_cq)

# --- 1C. 3D Chinese Signage on Qiusuo Hall & Confucius Pedestal ---
create_text_obj(
    "Real_Qiusuo_RoofText_Left", "厚德博学",
    loc=(cx_q - 10.2, y_q_front - 0.08, 20.65), size=1.75, extrude=0.10,
    mat=m_red_sign, col=col_cq, font=cn_font, space_char=1.35
)
create_text_obj(
    "Real_Qiusuo_RoofText_Right", "文化天下",
    loc=(cx_q + 10.2, y_q_front - 0.08, 20.65), size=1.75, extrude=0.10,
    mat=m_red_sign, col=col_cq, font=cn_font, space_char=1.35
)
create_text_obj(
    "Real_Qiusuo_PorticoTitle", "赣州市厚德外国语学校",
    loc=(cx_q, -64.22, 4.72), size=0.82, extrude=0.05,
    mat=m_dark_text, col=col_cq, font=cn_font, space_char=1.18
)
create_text_obj(
    "Real_Confucius_PedestalText", "孔子",
    loc=(cx_c, cy_c - 1.42, 1.72), size=0.58, extrude=0.03,
    mat=m_gold_sign, col=col_cq, font=cn_font, space_char=2.1
)


# ===========================================================================
# 2. SHANGDE BUILDING (尚德楼) & GREEN/RED BASKETBALL COURTS (image_3e9491)
# ===========================================================================
print("2. Upgrading West Basketball Courts & NW Hall (尚德楼) from real photo...")
col_sd = get_or_create_collection("04B_PhotoMatched_Shangde_And_Courts")

sd_mats = [
    m_court_green,   # 0
    m_court_red,     # 1
    m_court_orange,  # 2
    m_court_line,    # 3
    m_dark_metal,    # 4
    m_win_glass,     # 5
    m_white_plaster, # 6
    m_cyan_glass,    # 7
    m_chrome,        # 8
    m_red_sign,      # 9
    m_shrub_green,   # 10
]

bm2 = bmesh.new()

# --- 2A. 3 West Basketball Courts with exact Green/Terracotta/Orange colorway ---
# OSM coords:
# 973975683: X=[-100.3, -85.2], Y=[31.5, 59.5]
# 803284892: X=[-99.4, -84.2],  Y=[64.4, 92.4]
# 973975682: X=[-97.7, -82.6],  Y=[96.8, 124.8]
courts = [
    (-92.75, 45.5, 15.1, 28.0),
    (-91.80, 78.4, 15.2, 28.0),
    (-90.15, 110.8, 15.1, 28.0),
]
z_court = 0.24  # cleanly above Real_Sports_Track_Courts (0.16) to eliminate Z-fighting
for cx, cy, cw, ch in courts:
    # Terracotta outer apron
    add_box(bm2, cx, cy, z_court - 0.015, cw + 2.4, ch + 2.8, 0.03, mat_idx=1)
    # Emerald-green main court surface
    add_box(bm2, cx, cy, z_court + 0.005, cw - 0.3, ch - 0.3, 0.025, mat_idx=0)
    # Orange-red painted keys at both ends (North & South)
    add_box(bm2, cx, cy - ch * 0.5 + 3.0, z_court + 0.018, 4.9, 5.8, 0.015, mat_idx=2)
    add_box(bm2, cx, cy + ch * 0.5 - 3.0, z_court + 0.018, 4.9, 5.8, 0.015, mat_idx=2)
    # Red center circle
    add_cyl(bm2, cx, cy, z_court + 0.018, radius=1.8, depth=0.015, segs=24, mat_idx=1)
    # Crisp white boundary & center lines
    add_box(bm2, cx, cy - ch * 0.5 + 0.15, z_court + 0.024, cw - 0.3, 0.12, 0.01, mat_idx=3)
    add_box(bm2, cx, cy + ch * 0.5 - 0.15, z_court + 0.024, cw - 0.3, 0.12, 0.01, mat_idx=3)
    add_box(bm2, cx - cw * 0.5 + 0.15, cy, z_court + 0.024, 0.12, ch - 0.3, 0.01, mat_idx=3)
    add_box(bm2, cx + cw * 0.5 - 0.15, cy, z_court + 0.024, 0.12, ch - 0.3, 0.01, mat_idx=3)
    add_box(bm2, cx, cy, z_court + 0.024, cw - 0.3, 0.12, 0.01, mat_idx=3)
    # Basketball hoop stanchions at both ends
    for end_dir in (-1, 1):
        hy = cy + end_dir * (ch * 0.5 + 0.55)
        add_box(bm2, cx, hy, 1.85, 0.22, 0.22, 3.3, mat_idx=4)
        add_box(bm2, cx, hy - end_dir * 0.65, 3.35, 0.16, 1.35, 0.16, mat_idx=4)
        add_box(bm2, cx, hy - end_dir * 1.32, 3.35, 1.80, 0.08, 1.05, mat_idx=5)
        add_cyl(bm2, cx, hy - end_dir * 1.62, 3.05, radius=0.23, depth=0.04, segs=14, mat_idx=2)

# --- 2B. Shangde Building (尚德楼) Facade Dress & Flag-Raising Stage ---
# NW Hall OSM 973975649: X=[-98.2, -83.7], Y=[151.9, 179.4] -> South facade faces the basketball courts at Y=151.9!
sx_c = -90.95
sy_front = 151.80

# White modern 4-story south facade overlay with projecting right parapet block
add_box(bm2, sx_c - 2.6, sy_front + 0.25, 8.2, 9.6, 0.65, 16.4, mat_idx=6)
add_box(bm2, sx_c + 4.4, sy_front - 0.25, 8.6, 5.8, 1.25, 17.2, mat_idx=6)

# 6 tall narrow vertical window slits on left section (2F-4F, matching image_3e9491)
for i in range(6):
    wx = sx_c - 6.6 + i * 1.45
    add_box(bm2, wx, sy_front - 0.08, 10.6, 0.62, 0.18, 8.2, mat_idx=5)
    add_box(bm2, wx, sy_front - 0.12, 10.6, 0.72, 0.08, 0.10, mat_idx=4)

# Recessed 1F/2F entrance hall with signature cyan-teal glass canopy
add_box(bm2, sx_c - 2.6, sy_front - 0.35, 4.45, 9.2, 1.35, 0.22, mat_idx=7)
add_box(bm2, sx_c - 2.6, sy_front + 0.10, 2.15, 8.4, 0.15, 4.2, mat_idx=5)
for px in [-6.4, -3.9, -1.3, 1.2]:
    add_box(bm2, sx_c + px, sy_front - 0.85, 2.2, 0.24, 0.24, 4.4, mat_idx=6)

# 2 tall vertical windows on projecting right block below "尚德楼"
for wx in [sx_c + 2.4, sx_c + 3.6]:
    add_box(bm2, wx, sy_front - 0.88, 10.4, 0.62, 0.16, 7.6, mat_idx=5)

# Flag-raising stage (升旗台) + flagpole + red flag right in front of Shangde Bldg (image_3e9491)
stage_x, stage_y = sx_c + 4.8, sy_front - 4.2
add_box(bm2, stage_x, stage_y, 0.35, 6.2, 3.6, 0.70, mat_idx=6)
add_box(bm2, stage_x, stage_y - 2.05, 0.18, 3.6, 0.65, 0.36, mat_idx=6)
add_cyl(bm2, stage_x, stage_y + 0.6, 7.6, radius=0.07, depth=14.2, segs=12, mat_idx=8)
add_box(bm2, stage_x + 1.05, stage_y + 0.6, 13.8, 2.0, 0.04, 1.3, mat_idx=9)
# Flanking trimmed shrubs beside flag stage
add_sphere(bm2, stage_x - 3.6, stage_y - 0.5, 0.65, 0.85, 0.85, 0.65, mat_idx=10, segs=10)
add_sphere(bm2, stage_x + 3.6, stage_y - 0.5, 0.65, 0.85, 0.85, 0.65, mat_idx=10, segs=10)

mesh_sd = bpy.data.meshes.new("Real_Shangde_Courts_Mesh")
bm2.to_mesh(mesh_sd)
bm2.free()
for m in sd_mats:
    mesh_sd.materials.append(m)
obj_sd = bpy.data.objects.new("Real_Shangde_And_BasketballCourts", mesh_sd)
col_sd.objects.link(obj_sd)

# 3D Golden "尚德楼" lettering on roof parapet
create_text_obj(
    "Real_Shangde_RoofTitle", "尚德楼",
    loc=(sx_c + 4.4, sy_front - 0.96, 15.85), size=1.35, extrude=0.08,
    mat=m_gold_sign, col=col_sd, font=cn_font, space_char=1.45
)

# Save updated blend before rendering
bpy.ops.wm.save_as_mainfile(filepath=BLEND_PATH)
print("Saved upgraded 1:1 campus blend:", BLEND_PATH)


# ===========================================================================
# 3. RENDER 2 PHOTO-MATCH VERIFICATION VIEWS
# ===========================================================================
def render_view(name, loc, target, lens=28.0, res_x=1440, res_y=900):
    cam_data = bpy.data.cameras.new(name + "_CamData")
    cam_data.lens = lens
    cam_data.clip_start = 0.25
    cam_data.clip_end = 1500.0
    cam_obj = bpy.data.objects.new(name + "_Cam", cam_data)
    scene.collection.objects.link(cam_obj)
    cam_obj.location = Vector(loc)
    direction = Vector(target) - Vector(loc)
    cam_obj.rotation_euler = direction.to_track_quat('-Z', 'Y').to_euler()
    scene.camera = cam_obj
    scene.render.resolution_x = res_x
    scene.render.resolution_y = res_y
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = 'PNG'
    out_path = os.path.join(OUT_DIR, name)
    scene.render.filepath = out_path
    print("RENDERING PHOTO MATCH:", name)
    bpy.ops.render.render(write_still=True)
    bpy.data.objects.remove(cam_obj, do_unlink=True)
    bpy.data.cameras.remove(cam_data, do_unlink=True)


render_view(
    "real_12_confucius_qiusuo_photo_match.png",
    loc=(-41.7, -91.5, 2.6),
    target=(-41.7, -60.5, 9.2),
    lens=26.0
)

render_view(
    "real_13_shangde_basketball_courts.png",
    loc=(-91.0, 82.0, 26.0),
    target=(-91.0, 146.0, 6.0),
    lens=28.0
)

bpy.ops.wm.save_as_mainfile(filepath=BLEND_PATH)
print("HOUDE_REAL_1TO1_CONFUCIUS_SHANGDE_DONE")
