import bpy
import bmesh
import math
import os
from mathutils import Vector

REAL_BLEND = r"D:\blender\houde_real_1to1\houde_real_1to1.blend"
SRC_BLEND  = r"D:\blender\houde_souls_level\houde_souls_level.blend"
OUT_DIR    = r"D:\blender\houde_real_1to1"

bpy.ops.wm.open_mainfile(filepath=REAL_BLEND)
scene = bpy.context.scene


# ---------------------------------------------------------------------------
# 1. Remove Simplified Core & East Placeholder Meshes in houde_real_1to1.blend
# ---------------------------------------------------------------------------
for obj_name in ["Real_SouthGate_Confucius_Qiusuo", "Real_East_Complex_Bldg1_2_3"]:
    if obj_name in bpy.data.objects:
        bpy.data.objects.remove(bpy.data.objects[obj_name], do_unlink=True)

def reset_col(name):
    if name in bpy.data.collections:
        old = bpy.data.collections[name]
        for o in list(old.objects):
            bpy.data.objects.remove(o, do_unlink=True)
        bpy.data.collections.remove(old)
    c = bpy.data.collections.new(name)
    scene.collection.children.link(c)
    return c

col_photo_core  = reset_col("03_PhotoMatched_SouthGate_Confucius_Qiusuo")
col_photo_east1 = reset_col("05A_PhotoMatched_EastBldg1_And_Junction")
col_photo_east2 = reset_col("05B_PhotoMatched_EastBldg2_Cafeteria")
col_photo_east3 = reset_col("05C_PhotoMatched_EastBldg3_Original")


# ---------------------------------------------------------------------------
# 2. Append Exact Photo-Matched High-Poly Objects from houde_souls_level.blend
#    (Zero Souls/fantasy objects — ONLY real-world photo-matched buildings!)
# ---------------------------------------------------------------------------
def append_collection_objects(src_col_name, target_col, z_shift, exclude_keywords=()):
    appended = []
    with bpy.data.libraries.load(SRC_BLEND, link=False) as (data_from, data_to):
        if src_col_name in data_from.collections:
            data_to.collections = [src_col_name]
    if src_col_name in bpy.data.collections:
        src_col = bpy.data.collections[src_col_name]
        for o in list(src_col.objects):
            if o.type != "MESH" or o.hide_viewport:
                bpy.data.objects.remove(o, do_unlink=True)
                continue
            if any(k.lower() in o.name.lower() for k in exclude_keywords):
                bpy.data.objects.remove(o, do_unlink=True)
                continue
            # Move to target_col
            for c in list(o.users_collection):
                c.objects.unlink(o)
            target_col.objects.link(o)
            o.location.z += z_shift
            appended.append(o)
        bpy.data.collections.remove(src_col)
    print(f"Appended {len(appended)} photo-matched objects from '{src_col_name}' (dZ={z_shift:+.2f}m)")
    return appended


def append_prefix_objects(prefix, target_col, z_shift):
    appended = []
    with bpy.data.libraries.load(SRC_BLEND, link=False) as (data_from, data_to):
        data_to.objects = [n for n in data_from.objects if n.startswith(prefix)]
    for o in data_to.objects:
        if o is None:
            continue
        if o.type != "MESH" or o.hide_viewport:
            bpy.data.objects.remove(o, do_unlink=True)
            continue
        target_col.objects.link(o)
        o.location.z += z_shift
        appended.append(o)
    print(f"Appended {len(appended)} photo-matched objects with prefix '{prefix}' (dZ={z_shift:+.2f}m)")
    return appended


# 2a. South Gate, Circular Confucius Planter + Bronze Statue, and 5F Qiusuo Hall (photo-faithful!)
core_objs = append_collection_objects(
    "Houde_Photo_HighPoly_Arch", col_photo_core, z_shift=-0.77,
    exclude_keywords=("Clock", "Carriage", "Blood", "Lamp", "Torch", "Swamp", "Coffin")
)

# Also build Qiusuo Hall rear body slab behind the high-poly front facade so it's solid from aerial/north views
bm_qbody = bmesh.new()
def add_box(bm, x0, x1, y0, y1, z0, z1, mi=0):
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

# Solid white rear volume of Qiusuo Hall matching OSM Way 973975666 behind the high-poly South facade
add_box(bm_qbody, -71.5, -12.0, -58.8, -42.5, 0.0, 19.6, 0)
add_box(bm_qbody, -71.1, -12.4, -58.4, -42.9, 19.6, 19.85, 1)
bmesh.ops.recalc_face_normals(bm_qbody, faces=bm_qbody.faces)
q_mesh = bpy.data.meshes.new("Real_Qiusuo_SolidBody_PhotoSupport")
bm_qbody.to_mesh(q_mesh)
bm_qbody.free()
if "Real_Wall_WhiteStucco" in bpy.data.materials:
    q_mesh.materials.append(bpy.data.materials["Real_Wall_WhiteStucco"])
if "Real_Roof_WaterproofGrey" in bpy.data.materials:
    q_mesh.materials.append(bpy.data.materials["Real_Roof_WaterproofGrey"])
q_obj = bpy.data.objects.new("Real_Qiusuo_SolidBody_PhotoSupport", q_mesh)
col_photo_core.objects.link(q_obj)

# 2b. East Bldg 1 (image_4984ba.png) & East 1<->2 Junction (image_49815b.png)
e1_objs = append_collection_objects("Houde_EastBldg1_PhotoMatch", col_photo_east1, z_shift=-2.50)
e12_objs = append_collection_objects("Houde_East12_Junction_PhotoMatch", col_photo_east1, z_shift=-2.50)

# 2c. East Bldg 2 Solid Enclosed Building with 1F Cafeteria (image_49e9a0.jpg)
e2_objs = append_collection_objects("Houde_EastBldg2_Cafeteria_Solid", col_photo_east2, z_shift=-2.48)
# Also add solid clean white core body for East Bldg 2 (X=[30.2, 79.4], Y=[-44.2, -3.0], Z=[0.0, 19.8]) so it's 100% enclosed in real daylight!
bm_e2 = bmesh.new()
add_box(bm_e2, 30.4, 79.2, -44.0, -3.0, 0.0, 19.6, 0)
add_box(bm_e2, 30.8, 78.8, -43.6, -3.4, 19.6, 19.85, 1)
bmesh.ops.recalc_face_normals(bm_e2, faces=bm_e2.faces)
e2_mesh = bpy.data.meshes.new("Real_EastBldg2_SolidCore")
bm_e2.to_mesh(e2_mesh)
bm_e2.free()
if "Real_Wall_WhiteStucco" in bpy.data.materials:
    e2_mesh.materials.append(bpy.data.materials["Real_Wall_WhiteStucco"])
if "Real_Roof_WaterproofGrey" in bpy.data.materials:
    e2_mesh.materials.append(bpy.data.materials["Real_Roof_WaterproofGrey"])
e2_core_obj = bpy.data.objects.new("Real_EastBldg2_SolidCore", e2_mesh)
col_photo_east2.objects.link(e2_core_obj)

# 2d. East Bldg 3 Original Architecture (image_49ea95.jpg — all 286 HoudeEastBldg3_* objects!)
e3_objs = append_prefix_objects("HoudeEastBldg3_", col_photo_east3, z_shift=-2.45)

# Add East Bldg 1 base greenery hedge strip & granite courtyard paving matching image_4984ba.png & image_49815b.png
bm_e1_land = bmesh.new()
add_box(bm_e1_land, 38.5, 73.2, 19.5, 20.6, 0.0, 0.65, 0)   # Base green hedge along East Bldg 1 south facade
add_box(bm_e1_land, 34.0, 79.5, -0.5, 20.5, 0.0, 0.05, 1)   # Crisp light-grey granite courtyard tiles in East 1<->2
bmesh.ops.recalc_face_normals(bm_e1_land, faces=bm_e1_land.faces)
e1l_mesh = bpy.data.meshes.new("Real_East12_CourtyardPaving_Hedge")
bm_e1_land.to_mesh(e1l_mesh)
bm_e1_land.free()
if "Real_Camphor_Foliage" in bpy.data.materials:
    e1l_mesh.materials.append(bpy.data.materials["Real_Camphor_Foliage"])
if "Real_Stone_GraniteGrey" in bpy.data.materials:
    e1l_mesh.materials.append(bpy.data.materials["Real_Stone_GraniteGrey"])
col_photo_east1.objects.link(bpy.data.objects.new("Real_East12_CourtyardPaving_Hedge", e1l_mesh))


# ---------------------------------------------------------------------------
# 3. Daylight PBR Conversion Pass for All Appended Photo-Matched Materials
#    (Removes Bloodborne night-glow emission & lifts dark night stucco to real daylight!)
# ---------------------------------------------------------------------------
print("Converting appended photo-matched materials to realistic sunny daylight PBR...")
appended_all = core_objs + e1_objs + e12_objs + e2_objs + e3_objs
seen_mats = set()

for obj in appended_all:
    if not obj.data or not obj.data.materials:
        continue
    for mat in obj.data.materials:
        if mat is None or mat.name in seen_mats:
            continue
        seen_mats.add(mat.name)
        if not mat.use_nodes or not mat.node_tree:
            continue
        mname = mat.name.lower()

        for node in mat.node_tree.nodes:
            if node.type == "BSDF_PRINCIPLED":
                # Turn off night-time interior window emission so daytime glass looks real & reflective
                if "Emission Strength" in node.inputs:
                    node.inputs["Emission Strength"].default_value = 0.0

                if "glass" in mname or "win" in mname:
                    node.inputs["Base Color"].default_value = (0.10, 0.17, 0.25, 1.0)
                    node.inputs["Roughness"].default_value = 0.07
                    node.inputs["Metallic"].default_value = 0.22
                elif "white" in mname or "stucco" in mname or "plaster" in mname or "wall" in mname or "cream" in mname:
                    c = node.inputs["Base Color"].default_value
                    # Lift night-darkened white walls to authentic sunlit architectural white/cream
                    if (c[0] + c[1] + c[2]) / 3.0 < 0.55:
                        node.inputs["Base Color"].default_value = (0.82, 0.81, 0.78, 1.0)
                    node.inputs["Roughness"].default_value = 0.65
                elif "canopy" in mname or "leaf" in mname or "foliage" in mname or "tree" in mname:
                    node.inputs["Base Color"].default_value = (0.13, 0.34, 0.11, 1.0)
                    node.inputs["Roughness"].default_value = 0.74
                elif "bulletin" in mname and "green" in mname:
                    node.inputs["Base Color"].default_value = (0.09, 0.48, 0.22, 1.0)
                elif "bulletin" in mname and "yellow" in mname:
                    node.inputs["Base Color"].default_value = (0.88, 0.68, 0.10, 1.0)
            elif node.type == "VALTORGB":
                # Also lift dark stucco color ramps
                if any(k in mname for k in ("white", "stucco", "plaster", "cream")):
                    for el in node.color_ramp.elements:
                        c = el.color
                        if (c[0] + c[1] + c[2]) / 3.0 < 0.55:
                            el.color = (min(0.88, c[0] * 1.9 + 0.25), min(0.87, c[1] * 1.9 + 0.25), min(0.84, c[2] * 1.9 + 0.24), 1.0)

print(f"Daylight-calibrated {len(seen_mats)} appended materials.")


# ---------------------------------------------------------------------------
# 4. Save Upgraded 1:1 Real-World Replica & Render 4 Photo-Angle Daylight Shots
# ---------------------------------------------------------------------------
bpy.ops.wm.save_as_mainfile(filepath=REAL_BLEND)
print(f"Saved photo-faithful upgraded 1:1 Real-World Campus: {REAL_BLEND}")

def aim_cam(cam_obj, loc, tgt, lens=26.0):
    cam_obj.location = Vector(loc)
    cam_obj.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    cam_obj.data.lens = lens
    cam_obj.data.clip_end = 1500.0

cam_obj = scene.camera
if cam_obj is None:
    cd = bpy.data.cameras.new("Cam_Real_Main")
    cam_obj = bpy.data.objects.new("Cam_Real_Main", cd)
    scene.collection.objects.link(cam_obj)
    scene.camera = cam_obj

scene.render.engine = "BLENDER_EEVEE"
scene.render.resolution_x = 1600
scene.render.resolution_y = 900
scene.render.resolution_percentage = 100
scene.render.image_settings.file_format = "PNG"

shots = [
    ("real_01_aerial_campus_overview.png",  (-125.0, -175.0, 135.0), (-15.0,  10.0,  6.0), 26.0),
    ("real_02_south_gate_qiusuo_plaza.png", ( -41.7, -148.0,   5.2), (-41.7, -58.0,  9.0), 26.0),
    ("real_03_east12_courtyard_photo.png",  (  72.0,    9.5,   3.0), ( 38.0,  10.0,  7.5), 24.0),
    ("real_05_east1_photo_angle.png",       (  66.0,    3.2,   2.4), ( 48.0,  22.0,  9.5), 22.0),
]

for fname, loc, tgt, lens in shots:
    aim_cam(cam_obj, loc, tgt, lens=lens)
    scene.render.filepath = os.path.join(OUT_DIR, fname)
    print(f"RENDERING PHOTO-FAITHFUL REAL 1:1: {fname}")
    bpy.ops.render.render(write_still=True)

aim_cam(cam_obj, (-125.0, -175.0, 135.0), (-15.0, 10.0, 6.0), 26.0)
bpy.ops.wm.save_as_mainfile(filepath=REAL_BLEND)
print("HOUDE_REAL_1TO1_PHOTO_UPGRADE_DONE")
