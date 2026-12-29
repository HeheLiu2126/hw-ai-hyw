import bpy
import bmesh
import math
import os
import random
from mathutils import Vector

REAL_BLEND = r"D:\blender\houde_real_1to1\houde_real_1to1.blend"
OUT_DIR    = r"D:\blender\houde_real_1to1"

bpy.ops.wm.open_mainfile(filepath=REAL_BLEND)
scene = bpy.context.scene


# ---------------------------------------------------------------------------
# 1. Reset Target Collections
# ---------------------------------------------------------------------------
def reset_col(name):
    if name in bpy.data.collections:
        old = bpy.data.collections[name]
        for o in list(old.objects):
            bpy.data.objects.remove(o, do_unlink=True)
        bpy.data.collections.remove(old)
    c = bpy.data.collections.new(name)
    scene.collection.children.link(c)
    return c

col_e3_int = reset_col("05D_PhotoMatched_EastBldg3_InteriorCourtyard")
col_campus_det = reset_col("06B_PhotoMatched_Campus_RealDetails")


# ---------------------------------------------------------------------------
# 2. PBR Materials (Exact Match to User's 3 First-Hand Photos)
# ---------------------------------------------------------------------------
def pbr_mat(name, col_a, col_b=None, rough=0.55, metallic=0.0, bump_dist=0.008, noise_scale=18.0, coat=0.0):
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    if col_b is not None:
        tc = nt.nodes.new("ShaderNodeTexCoord")
        n = nt.nodes.new("ShaderNodeTexNoise")
        n.inputs["Scale"].default_value = noise_scale
        n.inputs["Detail"].default_value = 6.0
        nt.links.new(tc.outputs["Object"], n.inputs["Vector"])
        ramp = nt.nodes.new("ShaderNodeValToRGB")
        ramp.color_ramp.elements[0].position = 0.25
        ramp.color_ramp.elements[0].color = (*col_a, 1.0)
        ramp.color_ramp.elements[1].position = 0.78
        ramp.color_ramp.elements[1].color = (*col_b, 1.0)
        nt.links.new(n.outputs["Fac"], ramp.inputs["Fac"])
        nt.links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])
        if bump_dist > 0:
            b = nt.nodes.new("ShaderNodeBump")
            b.inputs["Strength"].default_value = 0.25
            b.inputs["Distance"].default_value = bump_dist
            nt.links.new(n.outputs["Fac"], b.inputs["Height"])
            nt.links.new(b.outputs["Normal"], bsdf.inputs["Normal"])
    else:
        bsdf.inputs["Base Color"].default_value = (*col_a, 1.0)

    bsdf.inputs["Roughness"].default_value = rough
    bsdf.inputs["Metallic"].default_value = metallic
    if "Coat Weight" in bsdf.inputs and coat > 0:
        bsdf.inputs["Coat Weight"].default_value = coat
    return mat

MAT_PURE_WHITE  = pbr_mat("RealPhoto_PureWhiteWall",    (0.84, 0.85, 0.86), (0.91, 0.92, 0.93), rough=0.62, bump_dist=0.005)
MAT_BLACK_RAIL  = pbr_mat("RealPhoto_BlackMetalRail",   (0.05, 0.055, 0.06), (0.09, 0.095, 0.10), rough=0.35, metallic=0.85, bump_dist=0.002)
MAT_STEEL_RAIL  = pbr_mat("RealPhoto_StainlessSteel",   (0.68, 0.70, 0.73), (0.82, 0.84, 0.86), rough=0.22, metallic=0.92, bump_dist=0.002)
MAT_COURT_DAMP  = pbr_mat("RealPhoto_CourtyardConcrete",(0.22, 0.23, 0.21), (0.34, 0.35, 0.32), rough=0.28, bump_dist=0.006, noise_scale=8.0, coat=0.35)
MAT_YELLOW_LINE = pbr_mat("RealPhoto_YellowCourtLine",  (0.85, 0.72, 0.14), None, rough=0.50)
MAT_WHITE_LINE  = pbr_mat("RealPhoto_WhiteCourtLine",   (0.92, 0.93, 0.94), None, rough=0.50)
MAT_RED_BANNER  = pbr_mat("RealPhoto_CrimsonBanner",    (0.66, 0.07, 0.06), (0.76, 0.10, 0.08), rough=0.45, bump_dist=0.003)
MAT_GOLD_TRIM   = pbr_mat("RealPhoto_BannerGoldBorder", (0.88, 0.68, 0.18), None, rough=0.32, metallic=0.55)
MAT_BENCH_BLUE  = pbr_mat("RealPhoto_StudentBenchBlue", (0.09, 0.28, 0.68), None, rough=0.42)
MAT_SHRUB_GREEN = pbr_mat("RealPhoto_CourtyardShrub",   (0.08, 0.24, 0.07), (0.16, 0.36, 0.11), rough=0.78, bump_dist=0.025, noise_scale=26.0)
MAT_GLASS_CLEAR = pbr_mat("RealPhoto_LobbyGlass",       (0.10, 0.17, 0.22), (0.15, 0.23, 0.29), rough=0.06, metallic=0.20, bump_dist=0.0, coat=0.9)
MAT_AC_WHITE    = pbr_mat("RealPhoto_AC_UnitWhite",     (0.80, 0.81, 0.82), (0.88, 0.88, 0.89), rough=0.48, bump_dist=0.003)
MAT_AC_GRILLE   = pbr_mat("RealPhoto_AC_FanGrille",     (0.09, 0.10, 0.11), None, rough=0.55)
MAT_ROOF_BLUE   = pbr_mat("RealPhoto_GymBlueArchRoof",  (0.10, 0.24, 0.44), (0.14, 0.31, 0.54), rough=0.42, metallic=0.35, bump_dist=0.008)
MAT_POT_TERR    = pbr_mat("RealPhoto_PlanterPot",       (0.45, 0.44, 0.42), None, rough=0.72)

MATS = [
    MAT_PURE_WHITE,  # 0
    MAT_BLACK_RAIL,  # 1
    MAT_STEEL_RAIL,  # 2
    MAT_COURT_DAMP,  # 3
    MAT_YELLOW_LINE, # 4
    MAT_WHITE_LINE,  # 5
    MAT_RED_BANNER,  # 6
    MAT_GOLD_TRIM,   # 7
    MAT_BENCH_BLUE,  # 8
    MAT_SHRUB_GREEN, # 9
    MAT_GLASS_CLEAR, # 10
    MAT_AC_WHITE,    # 11
    MAT_AC_GRILLE,   # 12
    MAT_ROOF_BLUE,   # 13
    MAT_POT_TERR,    # 14
]

def finish_bm(bm, name, col):
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    for m in MATS:
        mesh.materials.append(m)
    obj = bpy.data.objects.new(name, mesh)
    col.objects.link(obj)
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

def add_cyl(bm, cx, cy, z0, z1, r0, r1=None, segs=24, mi=0):
    if r1 is None:
        r1 = r0
    vb = [bm.verts.new((cx + r0*math.cos(2*math.pi*i/segs), cy + r0*math.sin(2*math.pi*i/segs), z0)) for i in range(segs)]
    vt = [bm.verts.new((cx + r1*math.cos(2*math.pi*i/segs), cy + r1*math.sin(2*math.pi*i/segs), z1)) for i in range(segs)]
    for i in range(segs):
        ni = (i + 1) % segs
        f = bm.faces.new((vb[i], vb[ni], vt[ni], vt[i]))
        f.material_index = mi
    ft = bm.faces.new(vt)
    ft.material_index = mi


# ---------------------------------------------------------------------------
# 3. EAST BLDG 3 INTERIOR COURTYARD (EXACT MATCH TO mmexport1798281966943 & 1798281969242)
#    Inner Courtyard Bounds: X=[38.0, 77.0], Y=[-103.5, -81.5] (39m x 22m)
# ---------------------------------------------------------------------------
print("1. Building East Bldg 3 Interior Courtyard (exact match to user's 2 interior photos)...")
bm_e3 = bmesh.new()

CX0, CX1 = 38.0, 77.0
CY0, CY1 = -103.5, -81.5
CMX = 0.5 * (CX0 + CX1)  # 57.5
CMY = 0.5 * (CY0 + CY1)  # -92.5

# 3a. Damp-reflective poured concrete courtyard floor + yellow badminton court lines
add_box(bm_e3, CX0 - 3.0, CX1 + 3.0, CY0 - 3.0, CY1 + 3.0, 0.0, 0.14, mi=3)
# Yellow painted court lines flanking the central shrub island
for cx_b in (46.5, 68.5):
    add_box(bm_e3, cx_b - 3.0, cx_b + 3.0, CMY - 6.5, CMY - 6.38, 0.14, 0.155, mi=4)
    add_box(bm_e3, cx_b - 3.0, cx_b + 3.0, CMY + 6.38, CMY + 6.5, 0.14, 0.155, mi=4)
    add_box(bm_e3, cx_b - 3.0, cx_b - 2.88, CMY - 6.5, CMY + 6.5, 0.14, 0.155, mi=4)
    add_box(bm_e3, cx_b + 2.88, cx_b + 3.0, CMY - 6.5, CMY + 6.5, 0.14, 0.155, mi=4)
    add_box(bm_e3, cx_b - 3.0, cx_b + 3.0, CMY - 0.06, CMY + 0.06, 0.14, 0.155, mi=4)

# 3b. Signature Central Circular/Oval White-Curbed Green Shrub Island (center of both photos!)
add_cyl(bm_e3, CMX, CMY, 0.14, 0.42, 3.15, 3.15, segs=32, mi=0)   # White curb ring
# Multi-lobe lush green mounded bush filling the circular planter
rng_s = random.Random(303)
for dx, dy, dz, sr in [
    (0.0, 0.0, 1.35, 2.35), (1.4, 0.4, 1.05, 1.45), (-1.4, -0.3, 1.05, 1.45),
    (0.3, 1.3, 1.00, 1.35), (-0.4, -1.3, 1.00, 1.35), (1.0, -1.0, 0.95, 1.25), (-1.0, 1.0, 0.95, 1.25),
]:
    ret = bmesh.ops.create_icosphere(bm_e3, subdivisions=2, radius=sr)
    for v in ret["verts"]:
        v.co.x = v.co.x * 1.08 + CMX + dx
        v.co.y = v.co.y * 0.95 + CMY + dy
        v.co.z = v.co.z * 0.62 + dz
        for f in v.link_faces:
            f.material_index = 9

# Small corner courtyard tree in NW inner corner (visible on left of mmexport1798281966943 & right of 1798281969242!)
add_box(bm_e3, CX0 + 0.6, CX0 + 2.8, CY1 - 2.8, CY1 - 0.6, 0.14, 0.65, mi=0)
add_cyl(bm_e3, CX0 + 1.7, CY1 - 1.7, 0.65, 2.4, 0.14, 0.09, segs=10, mi=14)
ret_ct = bmesh.ops.create_icosphere(bm_e3, subdivisions=2, radius=1.85)
for v in ret_ct["verts"]:
    v.co.x += CX0 + 1.7; v.co.y += CY1 - 1.7; v.co.z = v.co.z * 0.85 + 3.2
    for f in v.link_faces:
        f.material_index = 9

# 3c. 4-Story Pure White Courtyard Arcade Columns, Corridor Slabs & Black Vertical-Bar Metal Railings
FH = 3.75  # 4 floors -> 15.0m; 5F rooftop setback -> 18.2m
col_xs = [CX0, CX0 + 12.2, CX1 - 12.2, CX1]  # 3 wide bays along N & S
col_ys = [CY0, CY0 + 7.3,  CY1 - 7.3,  CY1]  # 3 bays along E & W

# White structural columns around courtyard perimeter (1F..4F)
for cx in col_xs:
    for cy in (CY0, CY1):
        add_box(bm_e3, cx - 0.42, cx + 0.42, cy - 0.42, cy + 0.42, 0.14, 4 * FH + 0.4, mi=0)
        # Potted green plant at base of each courtyard column!
        py_off = 0.85 if cy == CY0 else -0.85
        add_cyl(bm_e3, cx, cy + py_off, 0.14, 0.52, 0.24, 0.30, segs=12, mi=14)
        add_cyl(bm_e3, cx, cy + py_off, 0.52, 1.15, 0.38, 0.22, segs=10, mi=9)

for cy in col_ys[1:-1]:
    for cx in (CX0, CX1):
        add_box(bm_e3, cx - 0.42, cx + 0.42, cy - 0.42, cy + 0.42, 0.14, 4 * FH + 0.4, mi=0)
        px_off = 0.85 if cx == CX0 else -0.85
        add_cyl(bm_e3, cx + px_off, cy, 0.14, 0.52, 0.24, 0.30, segs=12, mi=14)
        add_cyl(bm_e3, cx + px_off, cy, 0.52, 1.15, 0.38, 0.22, segs=10, mi=9)

# Continuous 2F, 3F, 4F white corridor floor beams + black vertical-bar railings on all 4 inner sides!
def add_courtyard_railing_run(bm, p0, p1, z_slab, height=1.12, bar_step=0.22, mi_rail=1):
    x0, y0 = p0; x1, y1 = p1
    is_x = abs(x1 - x0) > abs(y1 - y0)
    if is_x:
        xa, xb = min(x0, x1), max(x0, x1)
        ym = 0.5 * (y0 + y1)
        # Top & bottom horizontal bars
        add_box(bm, xa, xb, ym - 0.04, ym + 0.04, z_slab + height - 0.05, z_slab + height, mi_rail)
        add_box(bm, xa, xb, ym - 0.03, ym + 0.03, z_slab + 0.12, z_slab + 0.16, mi_rail)
        n = max(2, int((xb - xa) / bar_step))
        for i in range(n + 1):
            bx = xa + i * (xb - xa) / n
            add_box(bm, bx - 0.014, bx + 0.014, ym - 0.014, ym + 0.014, z_slab + 0.14, z_slab + height - 0.04, mi_rail)
    else:
        ya, yb = min(y0, y1), max(y0, y1)
        xm = 0.5 * (x0 + x1)
        add_box(bm, xm - 0.04, xm + 0.04, ya, yb, z_slab + height - 0.05, z_slab + height, mi_rail)
        add_box(bm, xm - 0.03, xm + 0.03, ya, yb, z_slab + 0.12, z_slab + 0.16, mi_rail)
        n = max(2, int((yb - ya) / bar_step))
        for i in range(n + 1):
            by = ya + i * (yb - ya) / n
            add_box(bm, xm - 0.014, xm + 0.014, by - 0.014, by + 0.014, z_slab + 0.14, z_slab + height - 0.04, mi_rail)

for fl in (1, 2, 3):  # 2F, 3F, 4F open galleries
    fz = fl * FH
    # White fascia beams
    add_box(bm_e3, CX0 - 0.4, CX1 + 0.4, CY0 - 2.2, CY0 + 0.35, fz - 0.42, fz + 0.10, mi=0)
    add_box(bm_e3, CX0 - 0.4, CX1 + 0.4, CY1 - 0.35, CY1 + 2.2, fz - 0.42, fz + 0.10, mi=0)
    add_box(bm_e3, CX0 - 2.2, CX0 + 0.35, CY0, CY1, fz - 0.42, fz + 0.10, mi=0)
    add_box(bm_e3, CX1 - 0.35, CX1 + 2.2, CY0, CY1, fz - 0.42, fz + 0.10, mi=0)
    # Dark charcoal vertical-bar metal railings (exact match to photos!)
    add_courtyard_railing_run(bm_e3, (CX0 + 0.4, CY0 + 0.25), (CX1 - 0.4, CY0 + 0.25), fz + 0.10, height=1.10, bar_step=0.28, mi_rail=1)
    add_courtyard_railing_run(bm_e3, (CX0 + 0.4, CY1 - 0.25), (CX1 - 0.4, CY1 - 0.25), fz + 0.10, height=1.10, bar_step=0.28, mi_rail=1)
    add_courtyard_railing_run(bm_e3, (CX0 + 0.25, CY0 + 0.4), (CX0 + 0.25, CY1 - 0.4), fz + 0.10, height=1.10, bar_step=0.28, mi_rail=1)
    add_courtyard_railing_run(bm_e3, (CX1 - 0.25, CY0 + 0.4), (CX1 - 0.25, CY1 - 0.4), fz + 0.10, height=1.10, bar_step=0.28, mi_rail=1)

# 3d. 5F Rooftop Setback Level + Continuous Silver Stainless-Steel Safety Railing (top of both photos!)
fz5 = 4 * FH
add_box(bm_e3, CX0 - 0.4, CX1 + 0.4, CY0 - 2.2, CY0 + 0.38, fz5 - 0.45, fz5 + 0.35, mi=0)
add_box(bm_e3, CX0 - 0.4, CX1 + 0.4, CY1 - 0.38, CY1 + 2.2, fz5 - 0.45, fz5 + 0.35, mi=0)
add_box(bm_e3, CX0 - 2.2, CX0 + 0.38, CY0, CY1, fz5 - 0.45, fz5 + 0.35, mi=0)
add_box(bm_e3, CX1 - 0.38, CX1 + 2.2, CY0, CY1, fz5 - 0.45, fz5 + 0.35, mi=0)
# Tall silver stainless-steel terrace safety railing all around 5F terrace!
add_courtyard_railing_run(bm_e3, (CX0 + 0.2, CY0 + 0.22), (CX1 - 0.2, CY0 + 0.22), fz5 + 0.35, height=1.45, bar_step=0.26, mi_rail=2)
add_courtyard_railing_run(bm_e3, (CX0 + 0.2, CY1 - 0.22), (CX1 - 0.2, CY1 - 0.22), fz5 + 0.35, height=1.45, bar_step=0.26, mi_rail=2)
add_courtyard_railing_run(bm_e3, (CX0 + 0.22, CY0 + 0.2), (CX0 + 0.22, CY1 - 0.2), fz5 + 0.35, height=1.45, bar_step=0.26, mi_rail=2)
add_courtyard_railing_run(bm_e3, (CX1 - 0.22, CY0 + 0.2), (CX1 - 0.22, CY1 - 0.2), fz5 + 0.35, height=1.45, bar_step=0.26, mi_rail=2)

# 3e. Iconic Horizontal & Vertical Red Banners on Center Bay Columns & Beams (both photos!)
# Horizontal red banners on 3F & 4F middle bay (X=[col_xs[1], col_xs[2]]) on North & South facades
for fl_b in (2, 3):
    bz = fl_b * FH - 0.38
    add_box(bm_e3, col_xs[1] + 0.45, col_xs[2] - 0.45, CY1 - 0.44, CY1 - 0.36, bz, bz + 0.95, mi=6)
    add_box(bm_e3, col_xs[1] + 0.45, col_xs[2] - 0.45, CY0 + 0.36, CY0 + 0.44, bz, bz + 0.95, mi=6)
    # Gold border lines
    add_box(bm_e3, col_xs[1] + 0.45, col_xs[2] - 0.45, CY1 - 0.45, CY1 - 0.43, bz + 0.04, bz + 0.10, mi=7)
    add_box(bm_e3, col_xs[1] + 0.45, col_xs[2] - 0.45, CY0 + 0.43, CY0 + 0.45, bz + 0.04, bz + 0.10, mi=7)
# Vertical red pillar banners on the inner columns
for cx in (col_xs[1], col_xs[2]):
    add_box(bm_e3, cx - 0.28, cx + 0.28, CY1 - 0.46, CY1 - 0.40, 2.2, 12.6, mi=6)
    add_box(bm_e3, cx - 0.28, cx + 0.28, CY0 + 0.40, CY0 + 0.46, 2.2, 12.6, mi=6)
for cy in (col_ys[1], col_ys[2]):
    add_box(bm_e3, CX0 + 0.40, CX0 + 0.46, cy - 0.28, cy + 0.28, 2.2, 12.6, mi=6)
    add_box(bm_e3, CX1 - 0.46, CX1 - 0.40, cy - 0.28, cy + 0.28, 2.2, 12.6, mi=6)

# 3f. 1F West Full-Width Glass Entrance Hall (visible dead-center in mmexport1798281969242.jpg!)
add_box(bm_e3, CX0 - 0.15, CX0 + 0.10, col_ys[1] + 0.4, col_ys[2] - 0.4, 0.14, 3.35, mi=10)
for my in [col_ys[1] + 0.4 + k * (col_ys[2] - col_ys[1] - 0.8) / 5.0 for k in range(6)]:
    add_box(bm_e3, CX0 - 0.20, CX0 + 0.14, my - 0.05, my + 0.05, 0.14, 3.40, mi=1)
add_box(bm_e3, CX0 - 0.20, CX0 + 0.14, col_ys[1] + 0.4, col_ys[2] - 0.4, 2.35, 2.45, mi=1)

# Blue student benches along 1F N & S corridors
for bx in (42.5, 45.5, 55.5, 59.5, 69.5, 72.5):
    add_box(bm_e3, bx - 0.9, bx + 0.9, CY1 + 0.3, CY1 + 0.75, 0.45, 0.52, mi=8)
    add_box(bm_e3, bx - 0.9, bx + 0.9, CY0 - 0.75, CY0 - 0.3, 0.45, 0.52, mi=8)

finish_bm(bm_e3, "Real_EastBldg3_InteriorCourtyard_PhotoMatch", col_e3_int)


# ---------------------------------------------------------------------------
# 4. CAMPUS REALISM DETAILS FROM IMG_20260501_191436.jpg
#    - Exterior white AC outdoor units mounted under 2F-4F classroom windows
#    - White painted courtyard badminton courts between buildings
#    - Curved blue barrel-vault gymnasium roof accent on West Science/Sports Hall
# ---------------------------------------------------------------------------
print("2. Adding exterior AC units, courtyard badminton court markings & blue arched gym roof...")
bm_det = bmesh.new()

def add_ac_unit(bm, x, y, z, normal_dir="S"):
    """Adds a realistic white exterior split-AC outdoor condenser unit with dark fan grille."""
    if normal_dir == "S":
        add_box(bm, x - 0.42, x + 0.42, y - 0.36, y, z, z + 0.56, mi=11)
        add_box(bm, x - 0.30, x + 0.16, y - 0.38, y - 0.35, z + 0.08, z + 0.48, mi=12)
    elif normal_dir == "N":
        add_box(bm, x - 0.42, x + 0.42, y, y + 0.36, z, z + 0.56, mi=11)
        add_box(bm, x - 0.30, x + 0.16, y + 0.35, y + 0.38, z + 0.08, z + 0.48, mi=12)
    elif normal_dir == "E":
        add_box(bm, x, x + 0.36, y - 0.42, y + 0.42, z, z + 0.56, mi=11)
        add_box(bm, x + 0.35, x + 0.38, y - 0.30, y + 0.16, z + 0.08, z + 0.48, mi=12)

# Mount AC units neatly under 2F-4F classroom windows on Twin Buildings & SW/SE Wings (exact look of IMG_20260501_191436.jpg!)
for (tx0, tx1, ty_s, ty_n) in [(-85.0, -44.0, -18.35, -3.75), (-36.0, 5.0, -18.25, -3.65)]:
    for fl in (1, 2, 3):
        az = fl * 3.72 + 0.18
        ax = tx0 + 2.0
        while ax < tx1 - 1.5:
            add_ac_unit(bm_det, ax, ty_s, az, "S")
            add_ac_unit(bm_det, ax, ty_n, az, "N")
            ax += 3.6

for ax in range(-90, -65, 4):
    for fl in (1, 2, 3):
        add_ac_unit(bm_det, ax, -75.3, fl * 3.72 + 0.18, "S")

# White painted courtyard badminton courts between Twin Buildings and Central avenues (visible in bottom-left of IMG_20260501_191436.jpg!)
for (bcx, bcy) in [(-64.5, -27.5), (-18.0, -27.5), (-64.5, 0.2), (-18.0, 0.2)]:
    w, l = 6.1, 13.4
    z_l = 0.09
    add_box(bm_det, bcx - l*0.5, bcx + l*0.5, bcy - w*0.5, bcy - w*0.5 + 0.08, z_l, z_l + 0.02, mi=5)
    add_box(bm_det, bcx - l*0.5, bcx + l*0.5, bcy + w*0.5 - 0.08, bcy + w*0.5, z_l, z_l + 0.02, mi=5)
    add_box(bm_det, bcx - l*0.5, bcx - l*0.5 + 0.08, bcy - w*0.5, bcy + w*0.5, z_l, z_l + 0.02, mi=5)
    add_box(bm_det, bcx + l*0.5 - 0.08, bcx + l*0.5, bcy - w*0.5, bcy + w*0.5, z_l, z_l + 0.02, mi=5)
    add_box(bm_det, bcx - 0.04, bcx + 0.04, bcy - w*0.5, bcy + w*0.5, z_l, z_l + 0.02, mi=5)
    add_box(bm_det, bcx - l*0.5, bcx + l*0.5, bcy - 0.04, bcy + 0.04, z_l, z_l + 0.02, mi=5)

# Curved Blue Barrel-Vault Gymnasium Roof atop West Science/Sports Hall (Way 973975669, matching background of IMG_20260501_191436.jpg!)
gx0, gx1, gy0, gy1 = -99.4, -73.3, -54.5, -30.4
gz_base = 15.15
arch_segs = 14
arch_h = 3.6
for i in range(arch_segs):
    t0 = i / arch_segs
    t1 = (i + 1) / arch_segs
    y_a = gy0 + t0 * (gy1 - gy0)
    y_b = gy0 + t1 * (gy1 - gy0)
    z_a = gz_base + arch_h * math.sin(math.pi * t0)
    z_b = gz_base + arch_h * math.sin(math.pi * t1)
    v0 = bm_det.verts.new((gx0, y_a, z_a))
    v1 = bm_det.verts.new((gx1, y_a, z_a))
    v2 = bm_det.verts.new((gx1, y_b, z_b))
    v3 = bm_det.verts.new((gx0, y_b, z_b))
    f = bm_det.faces.new((v0, v1, v2, v3))
    f.material_index = 13

finish_bm(bm_det, "Real_Campus_ACUnits_Badminton_GymRoof", col_campus_det)


# ---------------------------------------------------------------------------
# 5. Save & Render 3 Exact Photo-Match Verification Views (1600x900)
# ---------------------------------------------------------------------------
bpy.ops.wm.save_as_mainfile(filepath=REAL_BLEND)
print(f"Saved upgraded 1:1 Real-World Campus with East 3 interior & campus details: {REAL_BLEND}")

def aim_cam(cam_obj, loc, tgt, lens=24.0):
    cam_obj.location = Vector(loc)
    cam_obj.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    cam_obj.data.lens = lens
    cam_obj.data.clip_start = 0.20
    cam_obj.data.clip_end = 1500.0

cam_obj = scene.camera
scene.render.engine = "BLENDER_EEVEE"
scene.render.resolution_x = 1600
scene.render.resolution_y = 900
scene.render.resolution_percentage = 100
scene.render.image_settings.file_format = "PNG"

shots = [
    ("real_07_east3_courtyard_high_angle.png", (73.5, -101.5, 13.5), (49.0, -86.0, 5.2), 20.0),
    ("real_08_east3_courtyard_axial.png",      (74.8,  -92.5,  6.2), (38.0, -92.5, 5.5), 22.0),
    ("real_09_campus_ac_badminton_balcony.png",(-52.0, -34.0, 11.5), (-72.0, -10.0, 7.5), 26.0),
]

for fname, loc, tgt, lens in shots:
    aim_cam(cam_obj, loc, tgt, lens=lens)
    scene.render.filepath = os.path.join(OUT_DIR, fname)
    print(f"RENDERING PHOTO-MATCH DETAIL: {fname}")
    bpy.ops.render.render(write_still=True)

aim_cam(cam_obj, (-125.0, -175.0, 135.0), (-15.0, 10.0, 6.0), 26.0)
bpy.ops.wm.save_as_mainfile(filepath=REAL_BLEND)
print("HOUDE_REAL_1TO1_EAST3_AND_CAMPUS_DETAILS_DONE")
