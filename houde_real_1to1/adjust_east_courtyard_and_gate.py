import bpy
import bmesh
import os
from mathutils import Vector

REAL_BLEND = r"D:\blender\houde_real_1to1\houde_real_1to1.blend"
OUT_DIR    = r"D:\blender\houde_real_1to1"

bpy.ops.wm.open_mainfile(filepath=REAL_BLEND)
scene = bpy.context.scene


# ---------------------------------------------------------------------------
# 1. Enlarge the Circled Courtyard Space ("这里大一点")
#    - Shift East Bldg 1 northward by +7.0m (opens up the courtyard between
#      Central-East Connector Hall, East Bldg 1, Sky-Corridor, and East Bldg 2!)
#    - Shift the Sky-Corridor +2.5m East and stretch it cleanly across the wider courtyard
#    - Adjust the East 1<->2 trees, north bulletin boards & courtyard paving to match
# ---------------------------------------------------------------------------
DY_E1 = 7.0    # Push East Bldg 1 north by +7.0m to make the circled courtyard much roomier
DX_COR = 2.5   # Shift Sky-Corridor slightly East (+2.5m) to widen the West courtyard gap

col_e1 = bpy.data.collections.get("05A_PhotoMatched_EastBldg1_And_Junction")
if col_e1:
    for obj in col_e1.objects:
        n = obj.name
        # 1a. East Bldg 1 main building meshes -> move North by +DY_E1
        if n.startswith("HP_East1_EastBlk_") or n.startswith("HP_East1_WestNave_") or n.startswith("HP_East1_CleanRoof"):
            obj.location.y += DY_E1

        # 1b. White Open-Frame Sky-Corridor -> shift slightly East (+DX_COR) & scale Y to bridge the wider courtyard cleanly
        elif n.startswith("HP_East1_PhotoCorridor_West_"):
            obj.location.x += DX_COR
            # Stretch vertices north of Y=2.0 smoothly so south anchor at Y=-3.3 stays locked to East Bldg 2
            # while north end reaches Y=22.8 + DY_E1 = 29.8 cleanly into East Bldg 1!
            if obj.type == "MESH":
                me = obj.data
                for v in me.vertices:
                    wy = (obj.matrix_world @ v.co).y
                    if wy > -2.5:
                        t = max(0.0, min(1.0, (wy - (-2.5)) / (22.8 - (-2.5))))
                        v.co.y += DY_E1 * t
                me.update()

        # 1c. Courtyard Trees & North Bulletin Boards -> spread proportionally in the enlarged courtyard
        elif n in ("HP_East12_TreePlanters", "HP_East12_TreeTrunks", "HP_East12_TreeCanopies"):
            obj.location.x += DX_COR
            # Spread north tree further north into the larger courtyard
            if obj.type == "MESH":
                for v in obj.data.vertices:
                    if v.co.y > 9.5:
                        v.co.y += DY_E1 * 0.72
                    else:
                        v.co.y += DY_E1 * 0.22
                obj.data.update()

        elif n.startswith("HP_East12_Bulletin"):
            if obj.type == "MESH":
                for v in obj.data.vertices:
                    if v.co.y > 10.0:
                        v.co.y += DY_E1
                obj.data.update()

        # 1d. Rebuild/adjust courtyard paving & base hedge so there is zero Z-fighting and full coverage
        elif n == "Real_East12_CourtyardPaving_Hedge":
            bpy.data.objects.remove(obj, do_unlink=True)

# Clean, raised courtyard paving + East Bldg 1 base hedge (eliminates viewport Z-fighting stripes)
bm_pave = bmesh.new()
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

# Expanded courtyard granite paving covering both West and East of the sky-corridor
add_box(bm_pave, 24.5, 79.5, -0.5, 20.5 + DY_E1, 0.0, 0.16, 1)
# Base green hedge along shifted East Bldg 1 south facade
add_box(bm_pave, 41.5, 73.2, 19.5 + DY_E1, 20.6 + DY_E1, 0.16, 0.80, 0)
bmesh.ops.recalc_face_normals(bm_pave, faces=bm_pave.faces)
p_mesh = bpy.data.meshes.new("Real_East12_CourtyardPaving_Hedge")
bm_pave.to_mesh(p_mesh)
bm_pave.free()
if "Real_Camphor_Foliage" in bpy.data.materials:
    p_mesh.materials.append(bpy.data.materials["Real_Camphor_Foliage"])
if "Real_Stone_GraniteGrey" in bpy.data.materials:
    p_mesh.materials.append(bpy.data.materials["Real_Stone_GraniteGrey"])
col_e1.objects.link(bpy.data.objects.new("Real_East12_CourtyardPaving_Hedge", p_mesh))


# ---------------------------------------------------------------------------
# 2. Shift East Bldg 2 Main Entrance Southward ("东二号楼的大门往南偏一点")
#    - Inspect & shift the protruding West entrance canopy vertices on
#      HP_EastBldg2_RoofAndCanopy_Granite southward by -7.5m, AND build a crisp
#      architectural main entrance portico, glazed double doors, and steps at
#      Y = [-36.5, -26.5] (clearly shifted south on East Bldg 2's West facade!)
# ---------------------------------------------------------------------------
col_e2 = bpy.data.collections.get("05B_PhotoMatched_EastBldg2_Cafeteria")
if col_e2:
    # Remove old gate if re-running
    for old_n in ["Real_EastBldg2_MainGate_SouthShifted"]:
        if old_n in bpy.data.objects:
            bpy.data.objects.remove(bpy.data.objects[old_n], do_unlink=True)

    # Shift the protruding West canopy vertices (X < 30.2) on HP_EastBldg2_RoofAndCanopy_Granite southward by -7.5m
    canopy_obj = bpy.data.objects.get("HP_EastBldg2_RoofAndCanopy_Granite")
    if canopy_obj and canopy_obj.type == "MESH":
        me = canopy_obj.data
        shifted = 0
        for v in me.vertices:
            wco = canopy_obj.matrix_world @ v.co
            # Protruding West entrance canopy (X < 30.3 and Z < 6.5)
            if wco.x < 30.3 and wco.z < 6.5:
                v.co.y -= 7.5
                shifted += 1
        me.update()
        print(f"Shifted {shifted} West entrance canopy vertices on East Bldg 2 southward by -7.5m.")

    # Add a crisp, photo-accurate South-shifted Main Entrance Portico & Steps on East Bldg 2's West facade (Y=[-36.5, -26.5])
    bm_gate = bmesh.new()
    # Entry granite steps (3-step podium)
    add_box(bm_gate, 26.8, 30.5, -36.8, -26.2, 0.00, 0.22, 1)
    add_box(bm_gate, 27.6, 30.5, -36.2, -26.8, 0.22, 0.42, 1)
    # Overhanging modern white/stone entrance canopy (Z=4.2..4.85)
    add_box(bm_gate, 26.6, 30.6, -36.8, -26.2, 4.25, 4.88, 0)
    add_box(bm_gate, 26.5, 30.6, -36.9, -26.1, 4.78, 4.96, 1)
    # Twin square architectural portico columns
    add_box(bm_gate, 27.0, 27.7, -36.1, -35.4, 0.42, 4.25, 0)
    add_box(bm_gate, 27.0, 27.7, -27.6, -26.9, 0.42, 4.25, 0)
    # Recessed dark-framed panoramic glass main entrance doors
    add_box(bm_gate, 30.15, 30.45, -35.2, -27.8, 0.42, 4.15, 2)
    add_box(bm_gate, 30.08, 30.22, -35.3, -27.7, 3.85, 4.20, 3)  # Top transom frame
    for dy_m in (-35.2, -33.35, -31.5, -29.65, -27.8):
        add_box(bm_gate, 30.08, 30.22, dy_m - 0.06, dy_m + 0.06, 0.42, 4.15, 3)

    bmesh.ops.recalc_face_normals(bm_gate, faces=bm_gate.faces)
    g_mesh = bpy.data.meshes.new("Real_EastBldg2_MainGate_SouthShifted")
    bm_gate.to_mesh(g_mesh)
    bm_gate.free()
    for mname in ("Real_Wall_WhiteStucco", "Real_Stone_GraniteGrey", "Real_Glass_Architectural", "Real_Aluminum_DarkFrame"):
        if mname in bpy.data.materials:
            g_mesh.materials.append(bpy.data.materials[mname])
    col_e2.objects.link(bpy.data.objects.new("Real_EastBldg2_MainGate_SouthShifted", g_mesh))


# ---------------------------------------------------------------------------
# 3. Bonus Fix: Eliminate Viewport Z-Fighting Stripes on Sports Track & Courts
# ---------------------------------------------------------------------------
sp_obj = bpy.data.objects.get("Real_Sports_Track_Courts")
if sp_obj:
    sp_obj.location.z = 0.16


# ---------------------------------------------------------------------------
# 4. Save & Render Updated Verification Views (1600x900)
# ---------------------------------------------------------------------------
bpy.ops.wm.save_as_mainfile(filepath=REAL_BLEND)
print(f"Saved adjusted 1:1 Real-World Campus: {REAL_BLEND}")

def aim_cam(cam_obj, loc, tgt, lens=26.0):
    cam_obj.location = Vector(loc)
    cam_obj.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    cam_obj.data.lens = lens
    cam_obj.data.clip_start = 0.25
    cam_obj.data.clip_end = 1500.0

cam_obj = scene.camera
scene.render.engine = "BLENDER_EEVEE"
scene.render.resolution_x = 1600
scene.render.resolution_y = 900
scene.render.resolution_percentage = 100
scene.render.image_settings.file_format = "PNG"

shots = [
    ("real_06_east_courtyard_and_gate_fixed.png", (-12.0, -78.0, 62.0), (42.0, -4.0, 6.0), 28.0),
    ("real_03_east12_courtyard_photo.png",        ( 72.0,  13.0,  3.2), (40.0, 13.0, 7.5), 24.0),
]
for fname, loc, tgt, lens in shots:
    aim_cam(cam_obj, loc, tgt, lens=lens)
    scene.render.filepath = os.path.join(OUT_DIR, fname)
    print(f"RENDERING ADJUSTED REAL 1:1: {fname}")
    bpy.ops.render.render(write_still=True)

aim_cam(cam_obj, (-12.0, -78.0, 62.0), (42.0, -4.0, 6.0), 28.0)
bpy.ops.wm.save_as_mainfile(filepath=REAL_BLEND)
print("HOUDE_REAL_1TO1_ADJUST_DONE")
