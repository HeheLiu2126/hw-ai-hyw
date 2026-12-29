import bpy
import bmesh
import math
import os
from mathutils import Vector

REAL_BLEND = r"D:\blender\houde_real_1to1\houde_real_1to1.blend"
OUT_DIR    = r"D:\blender\houde_real_1to1"

bpy.ops.wm.open_mainfile(filepath=REAL_BLEND)
scene = bpy.context.scene


# ---------------------------------------------------------------------------
# 1. Reset Target Collection
# ---------------------------------------------------------------------------
COL_NAME = "05E_PhotoMatched_East23_Corridor_And_View"
if COL_NAME in bpy.data.collections:
    old = bpy.data.collections[COL_NAME]
    for o in list(old.objects):
        bpy.data.objects.remove(o, do_unlink=True)
    bpy.data.collections.remove(old)
col_e23 = bpy.data.collections.new(COL_NAME)
scene.collection.children.link(col_e23)


# ---------------------------------------------------------------------------
# 2. Reuse / Create Exact Real-World PBR Materials
# ---------------------------------------------------------------------------
def get_or_make_mat(name, col, rough=0.55, metallic=0.0):
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    if bsdf:
        bsdf.inputs["Base Color"].default_value = (*col, 1.0)
        bsdf.inputs["Roughness"].default_value = rough
        bsdf.inputs["Metallic"].default_value = metallic
    return mat

M_WHITE   = get_or_make_mat("RealPhoto_PureWhiteWall",    (0.86, 0.87, 0.88), rough=0.62)
M_GREY_R  = get_or_make_mat("RealPhoto_CorridorGreyRail", (0.28, 0.30, 0.33), rough=0.35, metallic=0.82)
M_DARK_F  = get_or_make_mat("Real_Aluminum_DarkFrame",    (0.12, 0.13, 0.15), rough=0.35, metallic=0.82)
M_GLASS   = get_or_make_mat("Real_Glass_Architectural",   (0.10, 0.17, 0.25), rough=0.07, metallic=0.20)
M_GRANITE = get_or_make_mat("Real_Stone_GraniteGrey",     (0.38, 0.40, 0.43), rough=0.55)
M_LINE_W  = get_or_make_mat("RealPhoto_WhiteCourtLine",   (0.92, 0.93, 0.94), rough=0.50)
M_MURAL_G = get_or_make_mat("RealPhoto_MuralGreenAccent", (0.22, 0.50, 0.24), rough=0.60)
M_SKYLINE = get_or_make_mat("RealPhoto_DistantSkyline",   (0.62, 0.58, 0.54), rough=0.72)

MATS = [M_WHITE, M_GREY_R, M_DARK_F, M_GLASS, M_GRANITE, M_LINE_W, M_MURAL_G, M_SKYLINE]


def finish_bm(bm, name):
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    for m in MATS:
        mesh.materials.append(m)
    obj = bpy.data.objects.new(name, mesh)
    col_e23.objects.link(obj)
    return obj


def add_box(bm, x0, x1, y0, y1, z0, z1, mi=0):
    if x1 <= x0 + 1e-4 or y1 <= y0 + 1e-4 or z1 <= z0 + 1e-4:
        return
    v = [
        bm.verts.new((x0, y0, z0)), bm.verts.new((x1, y0, z0)),
        bm.verts.new((x1, y1, z0)), bm.verts.new((x0, y1, z0)),
        bm.verts.new((x0, y0, z1)), bm.verts.new((x1, y0, z1)),
        bm.verts.new((x1, y1, z1)), bm.verts.new((x0, y1, z1)),
    ]
    for fv in [(v[0],v[3],v[2],v[1]), (v[4],v[5],v[6],v[7]),
               (v[0],v[1],v[5],v[4]), (v[1],v[2],v[6],v[5]),
               (v[2],v[3],v[7],v[6]), (v[3],v[0],v[4],v[7])]:
        try:
            f = bm.faces.new(fv); f.material_index = mi
        except ValueError:
            pass


# ---------------------------------------------------------------------------
# 3. EAST 2 <-> EAST 3 MULTI-STORY OPEN SKY-CORRIDOR (EXACT RED CIRCLE IN image_3e9c31.jpg!)
#    Matches OSM Way 973975661 bridge (X=[31.6, 36.6], Y=[-70.8, -44.0])
#    + Foreground tubular dark-grey vertical-bar railing from IMG_20260501_191436.jpg!
# ---------------------------------------------------------------------------
print("1. Building East 2 <-> East 3 multi-story open sky-corridor...")
bm_cor = bmesh.new()

CX0, CX1 = 31.6, 36.6
CY0, CY1 = -70.8, -43.8
FH = 3.75  # Aligns with East Bldg 2 & East Bldg 3 2F, 3F, 4F, Roof

# Ground-level granite walkway beneath the corridor
add_box(bm_cor, CX0 - 0.5, CX1 + 0.5, CY0, CY1, 0.0, 0.14, mi=4)

# Structural white columns flanking West & East edges of the corridor (4 spans)
for py in (-70.2, -61.5, -52.8, -44.2):
    add_box(bm_cor, CX0, CX0 + 0.55, py - 0.35, py + 0.35, 0.14, 4 * FH + 0.6, mi=0)
    add_box(bm_cor, CX1 - 0.55, CX1, py - 0.35, py + 0.35, 0.14, 4 * FH + 0.6, mi=0)

# 2F, 3F, 4F open corridor deck slabs + tubular dark-grey vertical-bar railings (IMG_20260501_191436.jpg foreground!)
for fl in (1, 2, 3):
    fz = fl * FH
    # White concrete corridor deck slab & edge fascia beam
    add_box(bm_cor, CX0, CX1, CY0, CY1, fz - 0.38, fz + 0.10, mi=0)
    # West & East tubular grey metal railings (exact style of IMG_20260501_191436.jpg!)
    for rx in (CX0 + 0.12, CX1 - 0.12):
        # Thick round-profile top handrail & mid-rail + bottom rail
        add_box(bm_cor, rx - 0.045, rx + 0.045, CY0 + 0.3, CY1 - 0.3, fz + 1.15, fz + 1.24, mi=1)
        add_box(bm_cor, rx - 0.032, rx + 0.032, CY0 + 0.3, CY1 - 0.3, fz + 0.85, fz + 0.91, mi=1)
        add_box(bm_cor, rx - 0.030, rx + 0.030, CY0 + 0.3, CY1 - 0.3, fz + 0.18, fz + 0.23, mi=1)
        # Vertical balustrade bars every 0.22m
        n_bars = int((CY1 - CY0 - 0.8) / 0.22)
        for bi in range(n_bars + 1):
            by = CY0 + 0.4 + bi * (CY1 - CY0 - 0.8) / n_bars
            add_box(bm_cor, rx - 0.014, rx + 0.014, by - 0.014, by + 0.014, fz + 0.20, fz + 1.18, mi=1)
        # Heavy vertical end-posts every 3.5m
        for py_post in range(-69, -44, 4):
            add_box(bm_cor, rx - 0.04, rx + 0.04, py_post - 0.04, py_post + 0.04, fz + 0.10, fz + 1.26, mi=1)

# Corridor Roof Slab & Parapet
fz_roof = 4 * FH
add_box(bm_cor, CX0 - 0.15, CX1 + 0.15, CY0, CY1, fz_roof - 0.25, fz_roof + 0.25, mi=0)
add_box(bm_cor, CX0 - 0.15, CX0 + 0.18, CY0, CY1, fz_roof + 0.25, fz_roof + 0.95, mi=0)
add_box(bm_cor, CX1 - 0.18, CX1 + 0.15, CY0, CY1, fz_roof + 0.25, fz_roof + 0.95, mi=0)

finish_bm(bm_cor, "Real_East23_SkyCorridor_PhotoMatch")


# ---------------------------------------------------------------------------
# 4. DRESS EAST BLDG 2 SOUTH & WEST FACADES (Fixes blank wall in red circle of image_3e9c31.jpg!)
# ---------------------------------------------------------------------------
print("2. Dressing East Bldg 2 South & West facades with 2F-5F windows & mullions...")
bm_e2f = bmesh.new()

# South Facade of East Bldg 2 (Y = -44.05, X = [37.0, 79.0], 2F..5F)
for fl in (1, 2, 3, 4):
    fz = fl * 3.85
    # Horizontal spandrel trim band
    add_box(bm_e2f, 36.8, 79.2, -44.22, -43.98, fz - 0.18, fz + 0.08, mi=4)
    # 11 rhythmic recessed classroom windows
    n_bays = 11
    bw = (78.2 - 37.6) / n_bays
    for bi in range(n_bays):
        bx0 = 37.6 + bi * bw + 0.35
        bx1 = 37.6 + (bi + 1) * bw - 0.35
        wz0, wz1 = fz + 0.85, fz + 3.25
        add_box(bm_e2f, bx0, bx1, -44.08, -44.00, wz0, wz1, mi=3)
        add_box(bm_e2f, bx0 - 0.08, bx1 + 0.08, -44.18, -44.00, wz0 - 0.10, wz0 + 0.02, mi=4)
        # Dark aluminum frames & mullions
        add_box(bm_e2f, bx0, bx1, -44.14, -44.06, wz0, wz0 + 0.06, mi=2)
        add_box(bm_e2f, bx0, bx1, -44.14, -44.06, wz1 - 0.06, wz1, mi=2)
        for frac in (0.0, 0.33, 0.67, 1.0):
            mx = bx0 + frac * (bx1 - bx0)
            add_box(bm_e2f, mx - 0.035, mx + 0.035, -44.14, -44.06, wz0, wz1, mi=2)

# West Facade of East Bldg 2 (X = 30.35, Y = [-43.5, -3.5], 2F..5F)
for fl in (1, 2, 3, 4):
    fz = fl * 3.85
    add_box(bm_e2f, 30.18, 30.42, -43.8, -3.2, fz - 0.18, fz + 0.08, mi=4)
    n_bays = 10
    bw = (-4.0 - (-43.0)) / n_bays
    for bi in range(n_bays):
        by0 = -43.0 + bi * bw + 0.35
        by1 = -43.0 + (bi + 1) * bw - 0.35
        wz0, wz1 = fz + 0.85, fz + 3.25
        add_box(bm_e2f, 30.30, 30.38, by0, by1, wz0, wz1, mi=3)
        add_box(bm_e2f, 30.22, 30.38, by0 - 0.08, by1 + 0.08, wz0 - 0.10, wz0 + 0.02, mi=4)
        for frac in (0.0, 0.5, 1.0):
            my = by0 + frac * (by1 - by0)
            add_box(bm_e2f, 30.24, 30.32, my - 0.035, my + 0.035, wz0, wz1, mi=2)

finish_bm(bm_e2f, "Real_EastBldg2_SouthWest_FacadeDress")


# ---------------------------------------------------------------------------
# 5. QIUSUO EAST GABLE MURAL + STEPPED STAIR TOWER + PLAZA BADMINTON COURTS
#    + DISTANT FORTUNE PLAZA TWIN TOWERS (Matches IMG_20260501_191436.jpg!)
# ---------------------------------------------------------------------------
print("3. Adding Qiusuo East Gable details, East 2<->3 plaza badminton courts & Fortune Plaza skyline...")
bm_view = bmesh.new()

# Qiusuo East Gable End (X = -12.0, Y = [-58.8, -42.5]) — visible dead-center-left in IMG_20260501_191436.jpg!
# Stepped white rooftop stair tower & upper roof terrace railing
add_box(bm_view, -19.5, -12.1, -54.5, -45.5, 19.6, 25.4, mi=0)
add_box(bm_view, -12.15, -11.95, -53.2, -50.8, 20.6, 23.2, mi=2)  # Stairwell opening
# Mural accent panel on 2F East gable wall
add_box(bm_view, -12.02, -11.92, -56.5, -44.5, 4.2, 8.8, mi=0)
add_box(bm_view, -11.94, -11.88, -48.5, -44.8, 4.4, 8.2, mi=6)    # Green tree mural silhouette
# Two square windows on 3F East gable
for wy in (-54.2, -47.2):
    add_box(bm_view, -12.02, -11.90, wy - 1.1, wy + 1.1, 10.6, 12.9, mi=3)
    add_box(bm_view, -11.94, -11.86, wy - 1.15, wy + 1.15, 10.55, 10.65, mi=2)
    add_box(bm_view, -11.94, -11.86, wy - 1.15, wy + 1.15, 12.85, 12.95, mi=2)

# White painted badminton courts on the real plaza directly below the East 2<->3 sky-corridor!
for (bcx, bcy) in [(10.5, -55.5), (10.5, -47.5), (22.0, -55.5)]:
    w, l = 6.1, 13.4
    z_l = 0.08
    add_box(bm_view, bcx - l*0.5, bcx + l*0.5, bcy - w*0.5, bcy - w*0.5 + 0.08, z_l, z_l + 0.025, mi=5)
    add_box(bm_view, bcx - l*0.5, bcx + l*0.5, bcy + w*0.5 - 0.08, bcy + w*0.5, z_l, z_l + 0.025, mi=5)
    add_box(bm_view, bcx - l*0.5, bcx - l*0.5 + 0.08, bcy - w*0.5, bcy + w*0.5, z_l, z_l + 0.025, mi=5)
    add_box(bm_view, bcx + l*0.5 - 0.08, bcx + l*0.5, bcy - w*0.5, bcy + w*0.5, z_l, z_l + 0.025, mi=5)
    add_box(bm_view, bcx - 0.04, bcx + 0.04, bcy - w*0.5, bcy + w*0.5, z_l, z_l + 0.025, mi=5)

# Distant Zhangjiang New District Skyline (Fortune Plaza Twin Towers "财富广场" WSW of campus, visible on left of IMG_20260501_191436.jpg!)
add_box(bm_view, -285.0, -258.0, -142.0, -118.0, -0.2, 118.0, mi=7)  # Fortune Plaza Tower A
add_box(bm_view, -285.0, -258.0, -108.0,  -84.0, -0.2, 138.0, mi=7)  # Fortune Plaza Tower B (taller right twin)
add_box(bm_view, -250.0, -220.0,  -15.0,   18.0, -0.2,  82.0, mi=7)  # Distant mid-horizon high-rise

finish_bm(bm_view, "Real_QiusuoEastGable_Badminton_Skyline")


# ---------------------------------------------------------------------------
# 6. Save & Render Exact Photo-Match Camera Shot from the East 2<->3 Sky-Corridor!
# ---------------------------------------------------------------------------
bpy.ops.wm.save_as_mainfile(filepath=REAL_BLEND)
print(f"Saved 1:1 Real-World Campus with East 2<->3 sky-corridor: {REAL_BLEND}")

def aim_cam(cam_obj, loc, tgt, lens=24.0):
    cam_obj.location = Vector(loc)
    cam_obj.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    cam_obj.data.lens = lens
    cam_obj.data.clip_start = 0.15
    cam_obj.data.clip_end = 1500.0

cam_obj = scene.camera
scene.render.engine = "BLENDER_EEVEE"
scene.render.resolution_x = 1600
scene.render.resolution_y = 900
scene.render.resolution_percentage = 100
scene.render.image_settings.file_format = "PNG"

shots = [
    # Exact spot on 3F East 2<->3 sky-corridor looking WNW matching IMG_20260501_191436.jpg!
    ("real_10_east23_corridor_photo_match.png", (32.4, -56.5, 9.2), (-25.0, -34.0, 11.5), 24.0),
    # Overview verifying the red-circled East 2<->3 corridor & dressed East Bldg 2 South facade
    ("real_11_east23_corridor_overview.png",    ( 6.0, -105.0, 48.0), (42.0, -52.0, 8.0), 28.0),
]

for fname, loc, tgt, lens in shots:
    aim_cam(cam_obj, loc, tgt, lens=lens)
    scene.render.filepath = os.path.join(OUT_DIR, fname)
    print(f"RENDERING EAST 2<->3 CORRIDOR MATCH: {fname}")
    bpy.ops.render.render(write_still=True)

aim_cam(cam_obj, (-125.0, -175.0, 135.0), (-15.0, 10.0, 6.0), 26.0)
bpy.ops.wm.save_as_mainfile(filepath=REAL_BLEND)
print("HOUDE_REAL_1TO1_EAST23_CORRIDOR_DONE")
