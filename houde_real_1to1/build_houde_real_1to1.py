import bpy
import bmesh
import math
import os
import random
from mathutils import Vector, Matrix

OUT_DIR = r"D:\blender\houde_real_1to1"
os.makedirs(OUT_DIR, exist_ok=True)
BLEND_PATH = os.path.join(OUT_DIR, "houde_real_1to1.blend")

# Start from a completely clean factory scene — ZERO fantasy/Souls elements
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene

# ---------------------------------------------------------------------------
# 1. Collections
# ---------------------------------------------------------------------------
def make_col(name):
    c = bpy.data.collections.new(name)
    scene.collection.children.link(c)
    return c

col_ground   = make_col("01_Site_Terrain_Roads_XingguoRd")
col_sports   = make_col("02_Sports_Track_Soccer_Courts")
col_core     = make_col("03_SouthGate_Confucius_Qiusuo")
col_west     = make_col("04_West_Central_Academic_Buildings")
col_east     = make_col("05_East_Complex_Bldg1_2_3")
col_foliage  = make_col("06_Campus_Trees_Hedges_Furniture")
col_cams     = make_col("07_Cameras_Sun")

# ---------------------------------------------------------------------------
# 2. Physical Daylight Nishita Sky + Sun (Real-World Sunny Afternoon in Ganzhou)
# ---------------------------------------------------------------------------
world = bpy.data.worlds.new("World_RealDaylight_Ganzhou")
scene.world = world
world.use_nodes = True
wnt = world.node_tree
wnt.nodes.clear()
w_out = wnt.nodes.new("ShaderNodeOutputWorld")
w_bg = wnt.nodes.new("ShaderNodeBackground")
w_sky = wnt.nodes.new("ShaderNodeTexSky")
w_sky.sky_type = "MULTIPLE_SCATTERING"
w_sky.sun_disc = True
w_sky.sun_elevation = math.radians(38.0)
w_sky.sun_rotation = math.radians(142.0)  # Warm SW afternoon sun illuminating South & West facades
w_sky.air_density = 1.15
w_bg.inputs["Strength"].default_value = 0.35
wnt.links.new(w_sky.outputs["Color"], w_bg.inputs["Color"])
wnt.links.new(w_bg.outputs["Background"], w_out.inputs["Surface"])

sun_data = bpy.data.lights.new("Sun_Ganzhou_Afternoon", type="SUN")
sun_data.energy = 3.8
sun_data.color = (1.0, 0.96, 0.90)
sun_data.angle = math.radians(0.8)
sun_obj = bpy.data.objects.new("Sun_Ganzhou_Afternoon", sun_data)
sun_obj.rotation_euler = (math.radians(50.0), math.radians(15.0), math.radians(-38.0))
col_cams.objects.link(sun_obj)

scene.view_settings.view_transform = "AgX"
try:
    scene.view_settings.look = "AgX - Base Contrast"
except Exception:
    pass
scene.view_settings.exposure = -0.35

# ---------------------------------------------------------------------------
# 3. Real-World Architectural PBR Materials
# ---------------------------------------------------------------------------
def pbr_mat(name, col_a, col_b=None, rough=0.55, metallic=0.0, bump_dist=0.008, noise_scale=16.0, coat=0.0):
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
            b.inputs["Strength"].default_value = 0.28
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

MAT_WALL_WHITE   = pbr_mat("Real_Wall_WhiteStucco", (0.76, 0.75, 0.72), (0.86, 0.85, 0.82), rough=0.68, bump_dist=0.008, noise_scale=18.0)
MAT_WALL_CREAM   = pbr_mat("Real_Wall_CreamStucco", (0.78, 0.75, 0.68), (0.87, 0.84, 0.77), rough=0.66, bump_dist=0.008, noise_scale=18.0)
MAT_STONE_GREY   = pbr_mat("Real_Stone_GraniteGrey", (0.36, 0.38, 0.41), (0.48, 0.50, 0.54), rough=0.58, bump_dist=0.012, noise_scale=22.0)
MAT_STONE_PLAZA  = pbr_mat("Real_Plaza_BlueGranite", (0.24, 0.27, 0.31), (0.36, 0.40, 0.45), rough=0.45, bump_dist=0.010, noise_scale=28.0)
MAT_ASPHALT      = pbr_mat("Real_Asphalt_Road", (0.11, 0.115, 0.125), (0.17, 0.175, 0.185), rough=0.72, bump_dist=0.014, noise_scale=42.0)
MAT_CONCRETE     = pbr_mat("Real_Concrete_Campus", (0.50, 0.51, 0.52), (0.60, 0.61, 0.62), rough=0.75, bump_dist=0.010, noise_scale=24.0)
MAT_GLASS_BLUE   = pbr_mat("Real_Glass_Architectural", (0.09, 0.16, 0.24), (0.14, 0.24, 0.34), rough=0.08, metallic=0.18, bump_dist=0.0, coat=0.8)
MAT_ALUM_DARK    = pbr_mat("Real_Aluminum_DarkFrame", (0.12, 0.13, 0.15), (0.18, 0.19, 0.22), rough=0.35, metallic=0.82, bump_dist=0.003)
MAT_ROOF_GREY    = pbr_mat("Real_Roof_WaterproofGrey", (0.34, 0.35, 0.37), (0.44, 0.45, 0.47), rough=0.78, bump_dist=0.012, noise_scale=14.0)
MAT_RED_BANNER   = pbr_mat("Real_Houde_RedBanner", (0.62, 0.08, 0.07), (0.72, 0.11, 0.09), rough=0.42, bump_dist=0.004)
MAT_GOLD_SIGN    = pbr_mat("Real_Houde_GoldSign", (0.82, 0.64, 0.20), (0.94, 0.78, 0.32), rough=0.25, metallic=0.88, bump_dist=0.003)
MAT_BRONZE       = pbr_mat("Real_Confucius_Bronze", (0.20, 0.15, 0.09), (0.32, 0.24, 0.14), rough=0.36, metallic=0.85, bump_dist=0.006)
MAT_TRACK_RED    = pbr_mat("Real_EPDM_RedTrack", (0.52, 0.15, 0.12), (0.62, 0.19, 0.15), rough=0.82, bump_dist=0.010, noise_scale=55.0)
MAT_TURF_GREEN   = pbr_mat("Real_Soccer_TurfGreen", (0.11, 0.34, 0.12), (0.17, 0.44, 0.17), rough=0.86, bump_dist=0.012, noise_scale=48.0)
MAT_COURT_BLUE   = pbr_mat("Real_Court_AcrylicBlue", (0.11, 0.26, 0.48), (0.16, 0.33, 0.56), rough=0.58, bump_dist=0.006, noise_scale=35.0)
MAT_COURT_GREEN  = pbr_mat("Real_Tennis_AcrylicGreen", (0.10, 0.36, 0.24), (0.15, 0.44, 0.30), rough=0.58, bump_dist=0.006, noise_scale=35.0)
MAT_LINE_WHITE   = pbr_mat("Real_Paint_WhiteLine", (0.90, 0.91, 0.92), None, rough=0.55)
MAT_GRASS_LAWN   = pbr_mat("Real_Campus_GrassLawn", (0.13, 0.32, 0.10), (0.21, 0.42, 0.14), rough=0.88, bump_dist=0.015, noise_scale=30.0)
MAT_TREE_LEAF    = pbr_mat("Real_Camphor_Foliage", (0.09, 0.26, 0.08), (0.19, 0.39, 0.13), rough=0.72, bump_dist=0.025, noise_scale=22.0)
MAT_TREE_BARK    = pbr_mat("Real_Tree_Bark", (0.18, 0.13, 0.09), (0.27, 0.20, 0.14), rough=0.85, bump_dist=0.018, noise_scale=26.0)
MAT_FIN_RED      = pbr_mat("Real_East1_FinRed", (0.75, 0.12, 0.12), None, rough=0.38)
MAT_FIN_BLUE     = pbr_mat("Real_East1_FinBlue", (0.10, 0.45, 0.78), None, rough=0.38)
MAT_FIN_GREEN    = pbr_mat("Real_East1_FinGreen", (0.18, 0.62, 0.26), None, rough=0.38)
MAT_FIN_YELLOW   = pbr_mat("Real_East1_FinYellow", (0.88, 0.68, 0.10), None, rough=0.38)
MAT_TEAL_TRIM    = pbr_mat("Real_East3_TealTrim", (0.14, 0.38, 0.42), (0.18, 0.45, 0.49), rough=0.45)
MAT_OCHRE_SOFFIT = pbr_mat("Real_East3_OchreSoffit", (0.68, 0.48, 0.22), (0.76, 0.56, 0.28), rough=0.52)

ALL_MATS = [
    MAT_WALL_WHITE,   # 0
    MAT_WALL_CREAM,   # 1
    MAT_STONE_GREY,   # 2
    MAT_STONE_PLAZA,  # 3
    MAT_ASPHALT,      # 4
    MAT_CONCRETE,     # 5
    MAT_GLASS_BLUE,   # 6
    MAT_ALUM_DARK,    # 7
    MAT_ROOF_GREY,    # 8
    MAT_RED_BANNER,   # 9
    MAT_GOLD_SIGN,    # 10
    MAT_BRONZE,       # 11
    MAT_TRACK_RED,    # 12
    MAT_TURF_GREEN,   # 13
    MAT_COURT_BLUE,   # 14
    MAT_COURT_GREEN,  # 15
    MAT_LINE_WHITE,   # 16
    MAT_GRASS_LAWN,   # 17
    MAT_TREE_LEAF,    # 18
    MAT_TREE_BARK,    # 19
    MAT_FIN_RED,      # 20
    MAT_FIN_BLUE,     # 21
    MAT_FIN_GREEN,    # 22
    MAT_FIN_YELLOW,   # 23
    MAT_TEAL_TRIM,    # 24
    MAT_OCHRE_SOFFIT, # 25
]

def finish_bm(bm, name, col):
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    for m in ALL_MATS:
        mesh.materials.append(m)
    obj = bpy.data.objects.new(name, mesh)
    col.objects.link(obj)
    return obj

def add_box(bm, x0, x1, y0, y1, z0, z1, mat_idx=0):
    if x1 <= x0 + 1e-4 or y1 <= y0 + 1e-4 or z1 <= z0 + 1e-4:
        return
    v = [
        bm.verts.new((x0, y0, z0)), bm.verts.new((x1, y0, z0)),
        bm.verts.new((x1, y1, z0)), bm.verts.new((x0, y1, z0)),
        bm.verts.new((x0, y0, z1)), bm.verts.new((x1, y0, z1)),
        bm.verts.new((x1, y1, z1)), bm.verts.new((x0, y1, z1)),
    ]
    for fv in [
        (v[0], v[3], v[2], v[1]),
        (v[4], v[5], v[6], v[7]),
        (v[0], v[1], v[5], v[4]),
        (v[1], v[2], v[6], v[5]),
        (v[2], v[3], v[7], v[6]),
        (v[3], v[0], v[4], v[7]),
    ]:
        try:
            f = bm.faces.new(fv)
            f.material_index = mat_idx
        except ValueError:
            pass

def add_poly_prism(bm, pts_2d, z0, z1, mat_side=0, mat_top=8):
    """Extrudes an exact 2D GIS polygon into a solid 3D prism."""
    pts = list(pts_2d)
    if len(pts) >= 2 and abs(pts[0][0]-pts[-1][0]) < 1e-3 and abs(pts[0][1]-pts[-1][1]) < 1e-3:
        pts = pts[:-1]
    if len(pts) < 3:
        return
    # Ensure CCW winding
    area = 0.0
    for i in range(len(pts)):
        x1, y1 = pts[i]
        x2, y2 = pts[(i + 1) % len(pts)]
        area += (x1 * y2 - x2 * y1)
    if area < 0:
        pts.reverse()

    vb = [bm.verts.new((x, y, z0)) for x, y in pts]
    vt = [bm.verts.new((x, y, z1)) for x, y in pts]
    try:
        ft = bm.faces.new(vt)
        ft.material_index = mat_top
    except ValueError:
        pass
    try:
        fb = bm.faces.new(list(reversed(vb)))
        fb.material_index = mat_side
    except ValueError:
        pass
    n = len(pts)
    for i in range(n):
        ni = (i + 1) % n
        try:
            fs = bm.faces.new((vb[i], vb[ni], vt[ni], vt[i]))
            fs.material_index = mat_side
        except ValueError:
            pass

def add_cyl(bm, cx, cy, z0, z1, r0, r1=None, segs=24, mat_idx=0):
    if r1 is None:
        r1 = r0
    vb = [bm.verts.new((cx + r0 * math.cos(2*math.pi*i/segs), cy + r0 * math.sin(2*math.pi*i/segs), z0)) for i in range(segs)]
    vt = [bm.verts.new((cx + r1 * math.cos(2*math.pi*i/segs), cy + r1 * math.sin(2*math.pi*i/segs), z1)) for i in range(segs)]
    for i in range(segs):
        ni = (i + 1) % segs
        f = bm.faces.new((vb[i], vb[ni], vt[ni], vt[i]))
        f.material_index = mat_idx
    ft = bm.faces.new(vt)
    ft.material_index = mat_idx

def add_oriented_box(bm, cx, cy, z0, z1, width_u, depth_v, normal_dir, mat_idx=0):
    d0, d1 = depth_v if isinstance(depth_v, (tuple, list)) else (0.0, depth_v)
    hu = width_u * 0.5
    if normal_dir == "S":
        add_box(bm, cx - hu, cx + hu, cy - d1, cy - d0, z0, z1, mat_idx)
    elif normal_dir == "N":
        add_box(bm, cx - hu, cx + hu, cy + d0, cy + d1, z0, z1, mat_idx)
    elif normal_dir == "W":
        add_box(bm, cx - d1, cx - d0, cy - hu, cy + hu, z0, z1, mat_idx)
    elif normal_dir == "E":
        add_box(bm, cx + d0, cx + d1, cy - hu, cy + hu, z0, z1, mat_idx)

def dress_real_facade(bm, u0, u1, fixed_c, z0, floors, fh, normal_dir,
                      wall_mat=1, bay_w=3.8, has_balcony=False, red_banner=False,
                      colorful_fins=False, vertical_slits=False):
    """High-detail real-world modern Chinese school facade dressing."""
    span = u1 - u0
    if span < 2.0:
        return
    n_bays = max(1, int(round(span / bay_w)))
    bw = span / n_bays
    top_z = z0 + floors * fh

    def pt(u):
        return (u, fixed_c) if normal_dir in ("S", "N") else (fixed_c, u)

    # 1F stone plinth
    cx, cy = pt(0.5 * (u0 + u1))
    add_oriented_box(bm, cx, cy, z0, z0 + 0.85, span + 0.16, (-0.04, 0.16), normal_dir, 2)

    # Floor slabs / open corridors
    for fl in range(1, floors + 1):
        fz = z0 + fl * fh
        if has_balcony and fl < floors:
            add_oriented_box(bm, cx, cy, fz - 0.18, fz + 0.06, span + 0.12, (-0.04, 0.85), normal_dir, wall_mat)
            add_oriented_box(bm, cx, cy, fz + 0.06, fz + 0.88, span + 0.08, (0.72, 0.86), normal_dir, wall_mat)
            add_oriented_box(bm, cx, cy, fz + 1.08, fz + 1.14, span, (0.76, 0.82), normal_dir, 7)
            if red_banner and fl == 1 and span > 12.0:
                add_oriented_box(bm, cx, cy, fz + 0.16, fz + 0.78, min(span - 3.0, 22.0), (0.85, 0.90), normal_dir, 9)
        elif fl < floors:
            add_oriented_box(bm, cx, cy, fz - 0.12, fz + 0.10, span + 0.14, (-0.04, 0.18), normal_dir, 2)

    # Parapet & roof coping
    add_oriented_box(bm, cx, cy, top_z, top_z + 1.05, span + 0.16, (-0.04, 0.22), normal_dir, wall_mat)
    add_oriented_box(bm, cx, cy, top_z + 1.05, top_z + 1.22, span + 0.28, (-0.06, 0.30), normal_dir, 2)

    # Vertical pilasters
    fin_mats = [20, 21, 22, 23]
    for i in range(n_bays + 1):
        pu = u0 + i * bw
        px, py = pt(pu)
        pd = 0.86 if has_balcony else (0.35 if vertical_slits else 0.22)
        pw = 0.42 if (i == 0 or i == n_bays) else 0.28
        add_oriented_box(bm, px, py, z0, top_z + 1.05, pw, (-0.04, pd), normal_dir, wall_mat)
        if colorful_fins and 0 < i < n_bays and i % 2 == 1:
            fm = fin_mats[(i // 2) % len(fin_mats)]
            fz_start = z0 + fh * (1 + (i % 2) * 0.4)
            fz_end = min(top_z - 0.5, fz_start + fh * 1.9)
            add_oriented_box(bm, px, py, fz_start, fz_end, 0.14, (pd - 0.02, pd + 0.32), normal_dir, fm)

    # Recessed windows + aluminum mullions
    for bi in range(n_bays):
        bu = u0 + (bi + 0.5) * bw
        bx, by = pt(bu)
        ww = min(bw - 0.52, 2.75)
        for fl in range(floors):
            fz = z0 + fl * fh
            wz0 = fz + (0.95 if fl > 0 else 0.90)
            wz1 = fz + fh - 0.45
            add_oriented_box(bm, bx, by, wz0, wz1, ww, (-0.02, 0.05), normal_dir, 6)
            add_oriented_box(bm, bx, by, wz0 - 0.08, wz0 + 0.02, ww + 0.16, (-0.02, 0.18), normal_dir, 2)
            # Aluminum frames
            add_oriented_box(bm, bx, by, wz0, wz0 + 0.06, ww + 0.04, (0.02, 0.11), normal_dir, 7)
            add_oriented_box(bm, bx, by, wz1 - 0.06, wz1, ww + 0.04, (0.02, 0.11), normal_dir, 7)
            add_oriented_box(bm, bx, by, wz0 + (wz1-wz0)*0.65, wz0 + (wz1-wz0)*0.65 + 0.05, ww, (0.02, 0.10), normal_dir, 7)
            for frac in (-0.48, -0.16, 0.16, 0.48):
                mx, my = pt(bu + frac * ww)
                add_oriented_box(bm, mx, my, wz0, wz1, 0.055, (0.02, 0.11), normal_dir, 7)


# ---------------------------------------------------------------------------
# 4. SITE GROUND, EXACT OSM CAMPUS BOUNDARY, XINGGUO ROAD & PARKING LAWNS
# ---------------------------------------------------------------------------
print("1. Building exact OSM campus ground, Xingguo Road & landscaped front courts...")
bm_site = bmesh.new()

# Surrounding urban ground plane (clean real-world flat terrain, ZERO cliffs!)
add_box(bm_site, -220.0, 220.0, -220.0, 260.0, -2.0, -0.15, mat_idx=5)

# Exact 13-vertex OSM Campus Ground Slab (Way 973982278)
CAMPUS_POLY = [
    [-102.92, 184.57], [-50.06, 182.91], [-27.9, 187.23], [63.74, 53.14],
    [72.33, 43.33], [75.6, 19.07], [83.89, -39.13], [98.15, -118.88],
    [90.62, -129.8], [-95.59, -132.25], [-102.86, -128.07], [-105.01, -122.12]
]
add_poly_prism(bm_site, CAMPUS_POLY, -0.15, 0.0, mat_side=2, mat_top=5)

# Xingguo Road (兴国路 — OSM Way 151370651, South of campus Y=[-158, -135])
add_box(bm_site, -180.0, 180.0, -158.0, -135.5, -0.15, -0.04, mat_idx=4)
# White lane markings on Xingguo Road
for lx in range(-160, 165, 12):
    add_box(bm_site, lx, lx + 5.5, -146.9, -146.6, -0.04, -0.02, mat_idx=16)
add_box(bm_site, -180.0, 180.0, -136.2, -135.9, -0.04, -0.02, mat_idx=16)
# Sidewalk along North edge of Xingguo Road
add_box(bm_site, -180.0, 180.0, -135.5, -131.5, -0.15, 0.08, mat_idx=2)

# Campus Perimeter Fence Wall along Xingguo Road (with South Gate opening X=[-52.0, -31.5])
add_box(bm_site, -102.5, -52.0, -132.4, -131.8, 0.0, 2.2, mat_idx=0)
add_box(bm_site, -31.5,   90.5, -132.4, -131.8, 0.0, 2.2, mat_idx=0)

# Main Blue-Grey Granite Entry Avenue (from South Gate Y=-132 to Confucius Plaza Y=-63, matching photo 1736501285860934.png!)
add_box(bm_site, -48.5, -35.0, -132.0, -63.0, 0.0, 0.06, mat_idx=3)
# Light granite axial runner strips along entry avenue
add_box(bm_site, -47.8, -46.9, -131.0, -82.0, 0.06, 0.075, mat_idx=0)
add_box(bm_site, -36.6, -35.7, -131.0, -82.0, 0.06, 0.075, mat_idx=0)

# Front West & East Real Parking/Lawn Courts (OSM Ways 973975665 & 973975664 — real school lawns & parking!)
add_box(bm_site, -100.5, -50.5, -122.0, -88.0, 0.0, 0.05, mat_idx=17)  # West front lawn
add_box(bm_site,  -95.0, -54.0, -118.0, -92.0, 0.05, 0.08, mat_idx=4)  # West parking pad
for px in range(-92, -55, 3):
    add_box(bm_site, px, px + 0.14, -117.0, -111.5, 0.08, 0.095, mat_idx=16)
    add_box(bm_site, px, px + 0.14, -98.5, -93.0, 0.08, 0.095, mat_idx=16)

add_box(bm_site, -33.5, 11.0, -121.0, -87.5, 0.0, 0.05, mat_idx=17)    # East front lawn
add_box(bm_site, -29.0,  7.0, -117.0, -91.5, 0.05, 0.08, mat_idx=4)    # East parking pad
for px in range(-26, 6, 3):
    add_box(bm_site, px, px + 0.14, -116.0, -110.5, 0.08, 0.095, mat_idx=16)
    add_box(bm_site, px, px + 0.14, -98.0, -92.5, 0.08, 0.095, mat_idx=16)

# Internal Campus Roads (Asphalt / Granite)
add_box(bm_site, -100.0, 26.0, -64.5, -58.0, 0.0, 0.05, mat_idx=3)    # Zone 1 Cross Avenue
add_box(bm_site, -100.0, 26.0,  -3.5,   4.0, 0.0, 0.05, mat_idx=4)    # Central Cloister Avenue
add_box(bm_site,   19.0, 26.0, -126.0, 45.0, 0.0, 0.05, mat_idx=4)    # East NS Campus Road

finish_bm(bm_site, "Real_Site_Terrain_Roads", col_ground)


# ---------------------------------------------------------------------------
# 5. SPORTS COMPLEX: EXACT OSM 400m TRACK, SOCCER PITCH, 3 BASKETBALL, 2 TENNIS
# ---------------------------------------------------------------------------
print("2. Building exact OSM 400m running track, soccer pitch, 3 basketball & 2 tennis courts...")
bm_sp = bmesh.new()

TRACK_OUTER = [
    [-16.19, 47.57], [-18.21, 44.93], [-22.24, 41.12], [-26.83, 38.02], [-31.88, 35.7],
    [-37.23, 34.23], [-42.75, 33.65], [-48.52, 34.02], [-54.15, 35.34], [-59.47, 37.6],
    [-64.34, 40.73], [-68.6, 44.63], [-68.55, 29.89], [-78.22, 29.76], [-77.15, 170.99],
    [-68.01, 170.99], [-67.44, 158.6], [-63.02, 162.46], [-57.99, 165.51], [-52.5, 167.65],
    [-46.74, 168.82], [-40.87, 168.97], [-35.43, 168.2], [-30.19, 166.57], [-25.28, 164.12],
    [-20.82, 160.91], [-16.95, 157.03], [-13.74, 152.58], [-11.28, 147.67], [-9.65, 142.42],
    [-8.89, 136.99], [-9.32, 29.31], [-16.1, 29.28]
]
TRACK_INNER = [
    [-66.44, 64.63], [-65.73, 60.17], [-64.24, 55.9], [-62.01, 51.99], [-59.13, 48.51],
    [-55.66, 45.62], [-51.73, 43.39], [-47.47, 41.89], [-43.02, 41.18], [-38.58, 41.27],
    [-34.22, 42.13], [-30.08, 43.75], [-26.29, 46.06], [-22.97, 49.01], [-20.21, 52.5],
    [-18.11, 56.42], [-16.73, 60.64], [-16.11, 65.04], [-16.71, 138.13], [-17.47, 142.86],
    [-19.1, 147.34], [-21.56, 151.45], [-24.75, 155.01], [-28.55, 157.92], [-32.84, 160.04],
    [-37.45, 161.32], [-42.21, 161.71], [-46.93, 161.2], [-51.47, 159.81], [-55.67, 157.6],
    [-59.38, 154.63], [-62.46, 151.03], [-64.82, 146.91], [-66.36, 142.42], [-67.03, 137.73]
]
add_poly_prism(bm_sp, TRACK_OUTER, 0.0, 0.06, mat_side=2, mat_top=12)
add_poly_prism(bm_sp, TRACK_INNER, 0.06, 0.10, mat_side=2, mat_top=13)

# Soccer pitch white markings (Way 803284890: X=[-66.5, -16.5], Y=[64.8, 137.9])
add_box(bm_sp, -64.5, -18.5, 66.0, 66.25, 0.10, 0.12, 16)
add_box(bm_sp, -64.5, -18.5, 136.5, 136.75, 0.10, 0.12, 16)
add_box(bm_sp, -64.5, -64.25, 66.0, 136.75, 0.10, 0.12, 16)
add_box(bm_sp, -18.75, -18.5, 66.0, 136.75, 0.10, 0.12, 16)
add_box(bm_sp, -64.5, -18.5, 101.25, 101.50, 0.10, 0.12, 16)
# Soccer goals
for gy in (65.8, 136.8):
    add_box(bm_sp, -45.2, -45.0, gy, gy + 0.2, 0.10, 2.55, 16)
    add_box(bm_sp, -38.0, -37.8, gy, gy + 0.2, 0.10, 2.55, 16)
    add_box(bm_sp, -45.2, -37.8, gy, gy + 0.2, 2.40, 2.58, 16)

# 3 West Basketball Courts (OSM Ways 973975683, 803284892, 973975682)
for (bx0, bx1, by0, by1) in [(-100.3, -85.2, 31.5, 59.5), (-99.4, -84.2, 64.4, 92.4), (-97.7, -82.6, 96.8, 124.8)]:
    add_box(bm_sp, bx0, bx1, by0, by1, 0.0, 0.06, 14)
    add_box(bm_sp, bx0 + 1.0, bx1 - 1.0, by0 + 1.0, by1 - 1.0, 0.06, 0.075, 12)
    add_box(bm_sp, bx0 + 1.4, bx1 - 1.4, by0 + 1.4, by1 - 1.4, 0.075, 0.09, 14)
    # Center line
    cy = 0.5 * (by0 + by1)
    cx = 0.5 * (bx0 + bx1)
    add_box(bm_sp, bx0 + 1.0, bx1 - 1.0, cy - 0.08, cy + 0.08, 0.09, 0.105, 16)
    # Basketball hoops at N & S ends
    for hy, dir_y in ((by0 + 1.2, 1.0), (by1 - 1.2, -1.0)):
        add_box(bm_sp, cx - 0.12, cx + 0.12, hy - 0.12, hy + 0.12, 0.08, 3.25, 7)
        add_box(bm_sp, cx - 0.90, cx + 0.90, hy + dir_y*0.65 - 0.05, hy + dir_y*0.65 + 0.05, 2.90, 3.95, 16)

# 2 East Tennis Courts (OSM Ways 803284891 & 973975681)
for (tx0, tx1, ty0, ty1) in [(7.7, 13.9, 81.7, 94.0), (16.7, 22.9, 81.8, 94.2)]:
    add_box(bm_sp, tx0 - 1.2, tx1 + 1.2, ty0 - 1.5, ty1 + 1.5, 0.0, 0.06, 15)
    add_box(bm_sp, tx0, tx1, ty0, ty1, 0.06, 0.075, 14)
    cy = 0.5 * (ty0 + ty1)
    add_box(bm_sp, tx0 - 0.2, tx1 + 0.2, cy - 0.04, cy + 0.04, 0.08, 1.05, 16)

finish_bm(bm_sp, "Real_Sports_Track_Courts", col_sports)


# ---------------------------------------------------------------------------
# 6. ICONIC LANDMARKS: SOUTH GATE, CONFUCIUS PLAZA & QIUSUO HALL (求索楼)
#    Photo-verified: 1616031772845329.jpg & 1736501285860934.png
# ---------------------------------------------------------------------------
print("3. Building photo-faithful South Gate, Confucius Plaza & 5F Qiusuo Hall...")
bm_core = bmesh.new()

# 6a. Real Houde South Gate (Slanted stone pylons with gold lettering & red couplet plaques + guardhouse)
# East Grand Pylon (right side in front photo)
add_box(bm_core, -34.8, -31.2, -133.2, -130.8, 0.0, 7.6, 0)
add_box(bm_core, -34.9, -31.1, -133.3, -130.7, 0.0, 1.4, 2)
add_box(bm_core, -36.6, -34.8, -133.0, -131.2, 0.0, 5.4, 0)
add_box(bm_core, -36.3, -35.1, -133.08, -132.98, 1.4, 4.9, 9)   # Red couplet plaque
add_box(bm_core, -33.6, -32.2, -133.28, -133.18, 2.0, 6.8, 10)  # Gold school name plaque
# West Pylon + Guardhouse (left side in front photo)
add_box(bm_core, -52.2, -48.8, -133.0, -131.2, 0.0, 5.6, 0)
add_box(bm_core, -51.6, -49.4, -133.08, -132.98, 1.4, 5.0, 9)   # Red couplet plaque
add_box(bm_core, -58.2, -52.2, -133.2, -129.0, 0.0, 3.4, 1)     # Guardhouse
add_box(bm_core, -57.6, -52.8, -133.25, -133.15, 1.0, 2.5, 6)   # Guardhouse glass
# Retractable stainless-steel gate bars
for gx in range(-48, -36, 1):
    add_box(bm_core, gx, gx + 0.08, -132.1, -131.9, 0.08, 1.75, 7)

# 6b. Real Circular Confucius Planter & Bronze Statue at (-41.72, -74.5)
add_cyl(bm_core, -41.72, -74.5, 0.06, 0.62, 4.85, 4.85, segs=40, mat_idx=2)
add_cyl(bm_core, -41.72, -74.5, 0.62, 0.85, 4.45, 4.45, segs=40, mat_idx=17)
add_cyl(bm_core, -41.72, -74.5, 0.85, 2.35, 1.45, 1.25, segs=32, mat_idx=2)
# Bronze Confucius figure (layered sculptural pedestal + robe + head)
add_cyl(bm_core, -41.72, -74.5, 2.35, 3.95, 0.72, 0.52, segs=24, mat_idx=11)
add_cyl(bm_core, -41.72, -74.5, 3.95, 4.75, 0.50, 0.36, segs=20, mat_idx=11)
add_cyl(bm_core, -41.72, -74.5, 4.75, 5.25, 0.24, 0.20, segs=18, mat_idx=11)

# 6c. Real 5F Qiusuo Hall (求索楼 — OSM Way 973975666: X=[-66.35, -17.10], Y=[-57.43, -43.85], 5F classical white!)
QX0, QX1, QY0, QY1 = -66.35, -17.10, -57.43, -43.85
Q_FH = 3.70  # 5 floors -> 18.5m
add_box(bm_core, QX0, QX1, QY0, QY1, 0.0, 5 * Q_FH, mat_idx=0)
add_box(bm_core, QX0 + 0.3, QX1 - 0.3, QY0 + 0.3, QY1 - 0.3, 5 * Q_FH, 5 * Q_FH + 0.25, mat_idx=8)
# Dress all 4 facades of Qiusuo Hall
dress_real_facade(bm_core, QX0, QX1, QY0, 0.0, 5, Q_FH, "S", wall_mat=0, bay_w=3.8, has_balcony=False)
dress_real_facade(bm_core, QX0, QX1, QY1, 0.0, 5, Q_FH, "N", wall_mat=0, bay_w=3.8, has_balcony=True)
dress_real_facade(bm_core, QY0, QY1, QX0, 0.0, 5, Q_FH, "W", wall_mat=0, bay_w=3.4)
dress_real_facade(bm_core, QY0, QY1, QX1, 0.0, 5, Q_FH, "E", wall_mat=0, bay_w=3.4)

# Iconic Qiusuo South Portico Canopy (4 classical columns + entrance canopy)
add_box(bm_core, -51.5, -31.9, QY0 - 5.2, QY0, 5.2, 6.2, mat_idx=0)
add_box(bm_core, -51.8, -31.6, QY0 - 5.4, QY0, 6.2, 6.55, mat_idx=2)
for col_x in (-50.2, -45.2, -38.2, -33.2):
    add_cyl(bm_core, col_x, QY0 - 4.4, 0.0, 5.2, 0.42, 0.36, segs=20, mat_idx=0)
    add_box(bm_core, col_x - 0.55, col_x + 0.55, QY0 - 4.95, QY0 - 3.85, 0.0, 0.55, 2)

# Iconic Qiusuo 5F Central Triangular Pediment + Red Motto Lettering Strip ("厚德博学 笃行致远")
ped_cx = -41.72
for step_i in range(8):
    w_step = 18.0 * (1.0 - step_i / 8.0)
    z_a = 5 * Q_FH + 1.0 + step_i * 0.45
    add_box(bm_core, ped_cx - w_step*0.5, ped_cx + w_step*0.5, QY0 - 0.45, QY0 + 0.65, z_a, z_a + 0.48, 0)
# Red motto signage bars on roof parapet left & right of pediment
add_box(bm_core, -62.5, -51.5, QY0 - 0.35, QY0 - 0.15, 5 * Q_FH + 1.25, 5 * Q_FH + 2.55, 9)
add_box(bm_core, -32.0, -21.0, QY0 - 0.35, QY0 - 0.15, 5 * Q_FH + 1.25, 5 * Q_FH + 2.55, 9)

finish_bm(bm_core, "Real_SouthGate_Confucius_Qiusuo", col_core)


# ---------------------------------------------------------------------------
# 7. WEST & CENTRAL ACADEMIC BUILDINGS (EXACT OSM POLYGONS + REAL PHOTOS)
# ---------------------------------------------------------------------------
print("4. Building exact OSM West & Central academic buildings...")
bm_west = bmesh.new()

# 7a. SW Academic Wing (OSM Way 973975668 — exact 11-vertex stepped 4F wing, H=15m)
SW_POLY = [[-98.99,-66.27],[-64.21,-66.71],[-64.26,-70.35],[-54.35,-70.49],[-54.47,-80.02],[-64.92,-79.88],[-64.86,-75.61],[-91.41,-75.26],[-91.45,-79.05],[-99.15,-78.95]]
add_poly_prism(bm_west, SW_POLY, 0.0, 15.0, mat_side=1, mat_top=8)
dress_real_facade(bm_west, -91.4, -64.9, -75.28, 0.0, 4, 3.72, "S", wall_mat=1, bay_w=3.8, has_balcony=True, red_banner=True)
dress_real_facade(bm_west, -64.9, -54.4, -80.02, 0.0, 4, 3.72, "S", wall_mat=1, bay_w=3.5)
dress_real_facade(bm_west, -99.1, -91.4, -79.05, 0.0, 4, 3.72, "S", wall_mat=1, bay_w=3.8)
dress_real_facade(bm_west, -99.0, -64.2, -66.27, 0.0, 4, 3.72, "N", wall_mat=1, bay_w=3.8, has_balcony=True)
dress_real_facade(bm_west, -80.0, -70.5, -54.35, 0.0, 4, 3.72, "E", wall_mat=1, bay_w=3.2)
add_box(bm_west, -63.0, -55.2, -79.2, -71.2, 15.0, 18.2, 1)  # Corner stair penthouse

# 7b. SE Academic Wing (OSM Way 973975667 — exact 11-vertex symmetric 4F wing, H=15m)
SE_POLY = [[17.53,-67.62],[-17.24,-67.17],[-17.29,-70.81],[-27.19,-70.69],[-27.32,-80.22],[-16.88,-80.35],[-16.82,-76.08],[9.73,-76.42],[9.69,-80.21],[17.37,-80.31]]
add_poly_prism(bm_west, SE_POLY, 0.0, 15.0, mat_side=1, mat_top=8)
dress_real_facade(bm_west, -16.8,  9.7, -76.25, 0.0, 4, 3.72, "S", wall_mat=1, bay_w=3.8, has_balcony=True, red_banner=True)
dress_real_facade(bm_west, -27.3, -16.8, -80.30, 0.0, 4, 3.72, "S", wall_mat=1, bay_w=3.5)
dress_real_facade(bm_west,   9.7,  17.4, -80.28, 0.0, 4, 3.72, "S", wall_mat=1, bay_w=3.8)
dress_real_facade(bm_west, -17.2,  17.5, -67.20, 0.0, 4, 3.72, "N", wall_mat=1, bay_w=3.8, has_balcony=True)
dress_real_facade(bm_west, -80.2, -70.7, -27.30, 0.0, 4, 3.72, "W", wall_mat=1, bay_w=3.2)
add_box(bm_west, -26.4, -18.2, -79.4, -71.4, 15.0, 18.2, 1)

# 7c. West Science / Arts Building (OSM Way 973975669: X=[-99.6, -73.1], Y=[-54.7, -30.2], 4F, H=15m)
add_box(bm_west, -99.6, -73.1, -54.7, -30.2, 0.0, 15.0, 1)
add_box(bm_west, -99.2, -73.5, -54.3, -30.6, 15.0, 15.2, 8)
dress_real_facade(bm_west, -54.7, -30.2, -73.1, 0.0, 4, 3.72, "E", wall_mat=1, bay_w=3.6)
dress_real_facade(bm_west, -99.6, -73.1, -54.7, 0.0, 4, 3.72, "S", wall_mat=1, bay_w=3.7, has_balcony=True)
dress_real_facade(bm_west, -99.6, -73.1, -30.2, 0.0, 4, 3.72, "N", wall_mat=1, bay_w=3.7)
dress_real_facade(bm_west, -54.7, -30.2, -99.6, 0.0, 4, 3.72, "W", wall_mat=1, bay_w=3.6)

# 7d. Twin North Academic/Dorm Wings (OSM Ways 973975671 & 973975670, H=15m, 4F)
for (tx0, tx1, ty0, ty1) in [(-85.9, -43.3, -18.3, -3.8), (-37.0, 5.7, -18.2, -3.7)]:
    add_box(bm_west, tx0, tx1, ty0, ty1, 0.0, 15.0, 1)
    add_box(bm_west, tx0 + 0.3, tx1 - 0.3, ty0 + 0.3, ty1 - 0.3, 15.0, 15.2, 8)
    dress_real_facade(bm_west, tx0, tx1, ty0, 0.0, 4, 3.72, "S", wall_mat=1, bay_w=3.6, has_balcony=True)
    dress_real_facade(bm_west, tx0, tx1, ty1, 0.0, 4, 3.72, "N", wall_mat=1, bay_w=3.6)
    dress_real_facade(bm_west, ty0, ty1, tx0, 0.0, 4, 3.72, "W", wall_mat=1, bay_w=3.6)
    dress_real_facade(bm_west, ty0, ty1, tx1, 0.0, 4, 3.72, "E", wall_mat=1, bay_w=3.6)

# 7e. 110m Long Cloister Building (OSM Way 973975672 — exact 7-vertex stepped footprint, H=11.4m / 3F)
LC_POLY = [[-101.76,18.89],[8.06,18.75],[8.04,4.33],[-19.14,4.36],[-19.14,7.41],[-101.77,7.51]]
add_poly_prism(bm_west, LC_POLY, 0.0, 11.4, mat_side=0, mat_top=8)
dress_real_facade(bm_west, -101.7, -19.2,  7.45, 0.0, 3, 3.75, "S", wall_mat=0, bay_w=3.9, has_balcony=True)
dress_real_facade(bm_west,  -19.2,   8.0,  4.35, 0.0, 3, 3.75, "S", wall_mat=0, bay_w=3.8)
dress_real_facade(bm_west, -101.7,   8.0, 18.82, 0.0, 3, 3.75, "N", wall_mat=0, bay_w=3.9, has_balcony=True, red_banner=True)

# 7f. Central-East Connector Hall (OSM Way 973975663 — exact 7-vertex L-shape)
CE_POLY = [[9.27,19.08],[8.17,-25.71],[23.75,-26.09],[24.38,-0.17],[18.37,-0.02],[18.83,18.85]]
add_poly_prism(bm_west, CE_POLY, 0.0, 14.8, mat_side=0, mat_top=8)
dress_real_facade(bm_west, -25.7, 19.0,  8.2, 0.0, 4, 3.68, "W", wall_mat=0, bay_w=3.8)
dress_real_facade(bm_west, -26.0, -0.2, 24.3, 0.0, 4, 3.68, "E", wall_mat=0, bay_w=3.8)

# 7g. NW Building beside Soccer Field & Basketball Courts (OSM Way 973975649: X=[-98.2, -83.7], Y=[151.9, 179.4])
add_box(bm_west, -98.2, -83.7, 151.9, 179.4, 0.0, 14.8, 0)
dress_real_facade(bm_west, 151.9, 179.4, -83.7, 0.0, 4, 3.68, "E", wall_mat=0, bay_w=3.5, has_balcony=True)
dress_real_facade(bm_west, -98.2, -83.7, 151.9, 0.0, 4, 3.68, "S", wall_mat=0, bay_w=3.6)
dress_real_facade(bm_west, -98.2, -83.7, 179.4, 0.0, 4, 3.68, "N", wall_mat=0, bay_w=3.6)
dress_real_facade(bm_west, 151.9, 179.4, -98.2, 0.0, 4, 3.68, "W", wall_mat=0, bay_w=3.5)

finish_bm(bm_west, "Real_West_Central_Buildings_OSM", col_west)


# ---------------------------------------------------------------------------
# 8. EAST COMPLEX (Bldg 1 Photo-Match + Bldg 2 Solid 1F Cafeteria + Bldg 3 Hollow Courtyard)
#    Cross-verified with OSM Way 973975661/973975662 & user real photos image_4984ba/49815b/49ea95!
# ---------------------------------------------------------------------------
print("5. Building photo-faithful East Bldg 1, East Bldg 2 (1F Cafeteria), and East Bldg 3...")
bm_east = bmesh.new()

# 8a. East Bldg 1 (North — Photo-matched crisp white vertical-slit + colorful vertical fins, 5F)
add_box(bm_east, 34.3, 72.8, 24.3, 40.0, 0.0, 18.6, 0)
add_box(bm_east,  3.6, 34.3, 28.7, 40.0, 0.0, 18.6, 0)
add_box(bm_east, 47.0, 68.5, 40.0, 46.5, 0.0, 18.6, 0)
dress_real_facade(bm_east, 34.3, 72.8, 24.3, 0.0, 5, 3.68, "S", wall_mat=0, bay_w=3.2, colorful_fins=True, vertical_slits=True)
dress_real_facade(bm_east,  3.6, 71.5, 40.0, 0.0, 5, 3.68, "N", wall_mat=0, bay_w=3.6, vertical_slits=True)
dress_real_facade(bm_east, 24.3, 40.0, 72.8, 0.0, 5, 3.68, "E", wall_mat=0, bay_w=3.2, colorful_fins=True, vertical_slits=True)

# Single White Open-Frame Multi-Story Sky-Corridor connecting East 1 <-> East 2 (exact match to image_4984ba.png & 49815b.png!)
add_box(bm_east, 34.3, 38.8, -0.6, 24.5, 0.0, 0.25, 3)
for fl in range(1, 5):
    fz = fl * 3.7
    add_box(bm_east, 34.3, 38.8, -0.6, 24.5, fz - 0.22, fz + 0.12, 0)
    add_box(bm_east, 38.5, 38.8, -0.6, 24.5, fz + 0.12, fz + 1.05, 0)
    add_box(bm_east, 34.3, 34.6, -0.6, 24.5, fz + 0.12, fz + 1.05, 0)
for py in (2.0, 8.5, 15.5, 22.0):
    add_box(bm_east, 34.3, 35.1, py - 0.4, py + 0.4, 0.0, 18.6, 0)
    add_box(bm_east, 38.0, 38.8, py - 0.4, py + 0.4, 0.0, 18.6, 0)
add_box(bm_east, 34.3, 38.8, -0.6, 24.5, 18.2, 18.8, 0)

# East 1<->2 Courtyard Green/Yellow Bulletin Boards (matching image_49815b.png)
for by in (0.6, 23.2):
    add_box(bm_east, 48.0, 68.0, by - 0.2, by + 0.2, 0.0, 2.55, 22)
    add_box(bm_east, 48.0, 68.0, by - 0.25, by + 0.25, 2.55, 2.72, 23)
    add_box(bm_east, 48.4, 67.6, by - 0.24, by + 0.24, 0.7, 2.2, 0)

# 8b. East Bldg 2 (Middle — Solid enclosed 5F building with full-span 1F Cafeteria glass storefront!)
# OSM footprint: X=[31.2, 77.7] (east wing to 81.2), Y=[-44.2, -0.6]
add_box(bm_east, 31.2, 77.7, -44.2, -0.6, 0.0, 18.6, 0)
add_box(bm_east, 77.7, 81.2, -44.2, -30.5, 0.0, 18.6, 0)
# 1F Panoramic Cafeteria Storefront Glazing + Entrance Canopy on West & North & South
add_box(bm_east, 31.0, 31.3, -42.0, -3.0, 0.4, 3.8, 6)
add_box(bm_east, 29.2, 31.2, -34.0, -12.0, 3.8, 4.2, 2)  # Cafeteria canopy
dress_real_facade(bm_east, 38.8, 77.6,  -0.6, 0.0, 5, 3.68, "N", wall_mat=0, bay_w=3.4, vertical_slits=True)
dress_real_facade(bm_east, 31.2, 81.2, -44.2, 0.0, 5, 3.68, "S", wall_mat=0, bay_w=3.6)
dress_real_facade(bm_east, -44.2, -0.6, 77.7, 0.0, 5, 3.68, "E", wall_mat=0, bay_w=3.6)
dress_real_facade(bm_east, -44.2, -0.6, 31.2, 3.8, 4, 3.68, "W", wall_mat=0, bay_w=3.6)

# 8c. East Bldg 3 (South — Exact hollow courtyard 4F building per OSM Way 973975661 + inner court 973975662!)
# Outer: X=[26.2, 83.6], Y=[-113.5, -70.6]; Inner Courtyard: X=[37.2, 73.1], Y=[-100.6, -83.2]
add_box(bm_east, 26.2, 83.6, -113.5, -100.6, 0.0, 15.8, 0)  # South bar
add_box(bm_east, 26.2, 83.6,  -83.2,  -70.6, 0.0, 15.8, 0)  # North bar
add_box(bm_east, 26.2, 37.2, -100.6,  -83.2, 0.0, 15.8, 0)  # West bar
add_box(bm_east, 73.1, 83.6, -100.6,  -83.2, 0.0, 15.8, 0)  # East bar
# Courtyard ground paving inside East Bldg 3
add_box(bm_east, 37.2, 73.1, -100.6, -83.2, 0.0, 0.08, 3)
# Iconic West Lobby with Teal Fascia & Ochre Soffit + North/South PolyBox Glass
add_box(bm_east, 25.0, 26.4, -100.5, -83.5, 3.8, 4.4, 24)
add_box(bm_east, 24.8, 26.4, -100.5, -83.5, 7.6, 8.1, 25)
dress_real_facade(bm_east, 26.2, 83.6,  -70.6, 0.0, 4, 3.85, "N", wall_mat=0, bay_w=3.8)
dress_real_facade(bm_east, 26.2, 83.6, -113.5, 0.0, 4, 3.85, "S", wall_mat=0, bay_w=3.8)
dress_real_facade(bm_east, -113.5, -70.6, 83.6, 0.0, 4, 3.85, "E", wall_mat=0, bay_w=3.8)
dress_real_facade(bm_east, -113.5, -70.6, 26.2, 0.0, 4, 3.85, "W", wall_mat=0, bay_w=3.8)

# Sky-corridor connecting East 2 <-> East 3 along X=[31.8, 36.2]
add_box(bm_east, 31.8, 36.2, -70.8, -44.0, 3.8, 15.6, 0)

finish_bm(bm_east, "Real_East_Complex_Bldg1_2_3", col_east)


# ---------------------------------------------------------------------------
# 9. REAL CAMPUS FOLIAGE (CAMPHOR TREES & TRIMMED AVENUE HEDGES)
# ---------------------------------------------------------------------------
print("6. Placing real-world campus camphor trees & trimmed entry hedges...")
bm_fol = bmesh.new()
rng_t = random.Random(2026)

# Trimmed boxwood hedges flanking the South Gate entry avenue (matching photo 1736501285860934.png)
add_box(bm_fol, -50.2, -48.6, -126.0, -85.0, 0.05, 1.15, 18)
add_box(bm_fol, -34.9, -33.3, -126.0, -85.0, 0.05, 1.15, 18)

def add_tree(bm, x, y, z=0.0, h=6.5, r=2.6):
    add_cyl(bm, x, y, z, z + h * 0.48, 0.22, 0.14, segs=10, mat_idx=19)
    # Multi-lobe organic rounded canopy using icospheres
    for dx, dy, dz, sr in [(0, 0, h*0.72, r), (r*0.45, 0.2, h*0.62, r*0.72), (-r*0.42, -0.3, h*0.65, r*0.75), (0.1, r*0.45, h*0.60, r*0.68)]:
        ret = bmesh.ops.create_icosphere(bm, subdivisions=2, radius=sr)
        for v in ret["verts"]:
            v.co.x = v.co.x * 1.05 + x + dx
            v.co.y = v.co.y * 1.05 + y + dy
            v.co.z = v.co.z * 0.78 + z + dz
            for f in v.link_faces:
                f.material_index = 18

tree_pts = [
    # South Avenue & Confucius Plaza framing trees
    (-51.5, -122.0), (-51.5, -110.0), (-51.5, -96.0), (-51.5, -86.0),
    (-32.0, -122.0), (-32.0, -110.0), (-32.0, -96.0), (-32.0, -86.0),
    (-50.0,  -69.0), (-33.0,  -69.0),
    # East 1<->2 Courtyard 2 signature trees (matching image_49815b.png!)
    (46.5, 5.5), (46.5, 17.5),
    # East 2<->3 Courtyard & East Road trees
    (27.5, -62.0), (27.5, -52.0), (52.0, -58.0), (68.0, -58.0),
    # West & Stadium Perimeter trees
    (-80.0, -61.0), (-68.0, -24.0), (-20.0, -24.0),
    (-81.0,  25.0), (-42.0,  25.0), (  2.0,  25.0),
    (-92.0, 134.0), (-92.0, 145.0), ( 10.0,  55.0), ( 18.0,  68.0),
    # Xingguo Road Street Trees
    (-88.0, -134.0), (-72.0, -134.0), (-18.0, -134.0), (4.0, -134.0), (28.0, -134.0), (54.0, -134.0),
]
for tx, ty in tree_pts:
    add_tree(bm_fol, tx, ty, 0.0, h=rng_t.uniform(5.8, 7.6), r=rng_t.uniform(2.2, 3.0))

finish_bm(bm_fol, "Real_Campus_Trees_And_Hedges", col_foliage)


# ---------------------------------------------------------------------------
# 10. Save 1:1 Real-World Replica .blend & Render 4 Daytime Showcase PNGs
# ---------------------------------------------------------------------------
bpy.ops.wm.save_as_mainfile(filepath=BLEND_PATH)
print(f"Saved 1:1 Real-World Campus Scene: {BLEND_PATH}")

def aim_cam(cam_obj, loc, tgt, lens=28.0):
    cam_obj.location = Vector(loc)
    cam_obj.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    cam_obj.data.lens = lens
    cam_obj.data.clip_end = 1500.0

cam_data = bpy.data.cameras.new("Cam_Real_Main")
cam_obj = bpy.data.objects.new("Cam_Real_Main", cam_data)
col_cams.objects.link(cam_obj)
scene.camera = cam_obj

scene.render.engine = "BLENDER_EEVEE"
scene.render.resolution_x = 1600
scene.render.resolution_y = 900
scene.render.resolution_percentage = 100
scene.render.image_settings.file_format = "PNG"

shots = [
    ("real_01_aerial_campus_overview.png",  (-125.0, -175.0, 135.0), (-15.0,  10.0,  6.0), 26.0),
    ("real_02_south_gate_qiusuo_plaza.png", ( -41.7, -148.0,   5.5), (-41.7, -55.0,  9.5), 26.0),
    ("real_03_east12_courtyard_photo.png",  (  72.0,   11.5,   3.2), ( 38.0,  12.0,  7.5), 24.0),
    ("real_04_stadium_west_campus.png",     ( -20.0,  188.0,  42.0), (-58.0,  55.0,  5.0), 26.0),
]

for fname, loc, tgt, lens in shots:
    aim_cam(cam_obj, loc, tgt, lens=lens)
    scene.render.filepath = os.path.join(OUT_DIR, fname)
    print(f"RENDERING REAL 1:1: {fname}")
    bpy.ops.render.render(write_still=True)

# Save camera in nice aerial view
aim_cam(cam_obj, (-125.0, -175.0, 135.0), (-15.0, 10.0, 6.0), 26.0)
bpy.ops.wm.save_as_mainfile(filepath=BLEND_PATH)
print("HOUDE_REAL_1TO1_DONE")
