"""
Step 2 of architect-grade rebuild for 赣州市厚德外国语学校（兴国路校区）:
Historic & Central Academic Wings + Clear-Span West Gymnasium — ALL true hollow shells
with real floor slabs, punched transparent windows, walkable corridors, stairwells,
and instanced classroom interiors (off-white sliding whiteboards, 86" LCD smartboard,
sky-blue paired desks, linear LED lights, taupe curtains).

Satellite & Photo Ground-Truth Anchors:
- Qiusuo Hall (求索楼): 4F (satellite + classroom_xx_b.png!), 5-bay deep recessed semicircular arched
  open loggias, flush cylindrical corner stairwell turrets, flat 1F portico + LED screen,
  clean clear-sky flat roofline carrying freestanding 3D red "厚德博学" / "文化天下" + hollow gable!
- SW ("行知") & SE ("至善") Wings: strictly symmetrical 4F open-corridor (外廊式) wings with
  rounded cantilevered INNER balcony heads & direct cream-parapet calligraphy (NO red billboards!)
- Twin 4F Wings + 110m 3F bright-cream-roof Cloister + cerulean-blue corrugated-roof CE Connector + Shangde
- West Gymnasium: authentic clear-span sports hall w/ solid lower walls, high clerestory windows,
  smooth 32-seg silver-white standing-seam arched roof, full indoor maple court & exposed steel trusses!
"""

import math
import os
import sys
import bpy
import bmesh
from mathutils import Vector, Matrix

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import arch_common as ac


def build_qiusuo_hall(bank):
    """4F Hero Qiusuo Hall (求索楼) strictly aligned to OSM Way 973975666."""
    col = ac.get_or_reset_collection("04A_Qiusuo_Hall")
    x0, x1, y0, y1 = ac.OSM_QIUSUO
    cx = 0.5 * (x0 + x1)

    # Core 5F hollow academic wing with instanced classrooms & north open corridor (real-world 5F towers 1 floor above 4F SW/SE wings!)
    _, n_cls = ac.build_academic_wing(
        "Qiusuo_Main_Shell", x0 + 2.8, x1 - 2.8, y0, y1, floors=5, col=col, bank=bank,
        orientation="EW", corridor_side="N", wall_mat_key="cream_wall", roof_mat_key="roof_dark",
        rail_style="concrete", window_frame_key="alum_bronze", classroom_bay=8.6,
        populate_classrooms=True, add_ac=True, gable_windows=False, open_west_corridor_end=True,
    )

    # South ceremonial 5-bay deep recessed semicircular-arched open loggia + flush rounded turrets + 1F portico!
    mats = [
        bank["cream_wall"],    # 0
        bank["trim_stone"],    # 1
        bank["charcoal"],      # 2
        bank["glass_clear"],   # 3
        bank["alum_dark"],     # 4
        bank["roof_dark"],     # 5
        bank["tex_qiusuo_qiu"],# 6
        bank["tex_qiusuo_suo"],# 7
        bank["tex_qiusuo_lou"],# 8
        bank["tex_qiusuo_led"],# 9
        bank["int_tile"],      # 10
        bank["plinth_dark"],   # 11
    ]
    bm = bmesh.new()
    uv = bm.loops.layers.uv.new("UVMap")
    z_top = ac.FLOOR_Z[5]  # 19.2m (5F true height!)

    # Flush semicircular cylindrical stairwell turrets flanking both ends (tucked cleanly behind parapet text!)
    for tx, sgn in ((x0 + 1.8, -1.0), (x1 - 1.8, 1.0)):
        ac.add_cyl(bm, tx, 0.5 * (y0 + y1), 0.0, z_top + 0.35, 2.35, 2.35, segs=24, mi=0)
        ac.add_cyl(bm, tx, 0.5 * (y0 + y1), z_top + 0.35, z_top + 0.48, 2.46, 2.46, segs=24, mi=1)
        for fi in range(1, 5):
            ac.add_cyl(bm, tx, 0.5 * (y0 + y1), ac.FLOOR_Z[fi] - 0.14, ac.FLOOR_Z[fi] + 0.08, 2.48, 2.48, segs=24, mi=1)
        # Internal dog-leg stairs inside cylindrical turret
        ac.build_stairwell_core(bm, tx, 0.5 * (y0 + y1), 0.0, 5, 0, 10, 4, 3, w=3.2, d=5.2)

    # South deep arched arcade loggia framing (depth 1.35m proud of main room wall!)
    ya, yb = y0 - 1.35, y0 + 0.05
    bay_centers = [cx - 14.0, cx - 7.0, cx, cx + 7.0, cx + 14.0]
    for fi in range(5):
        fz0 = ac.FLOOR_Z[fi]
        fz1 = ac.FLOOR_Z[fi + 1] - ac.SLAB_T
        ac.add_box(bm, cx - 18.2, cx + 18.2, ya, yb, fz0 - 0.18, fz0 + 0.04, mi=0)
        if fi >= 1:
            ac.add_box(bm, cx - 18.2, cx + 18.2, ya, ya + 0.22, fz0 + 0.04, fz0 + 1.04, mi=0)
            ac.add_box(bm, cx - 18.2, cx + 18.2, ya - 0.04, ya + 0.26, fz0 + 1.04, fz0 + 1.12, mi=1)
    # 6 arcade piers
    for px in [cx - 17.5, cx - 10.5, cx - 3.5, cx + 3.5, cx + 10.5, cx + 17.5]:
        ac.add_box(bm, px - 0.45, px + 0.45, ya, yb, 0.0, z_top + 0.85, mi=0)
    # Semicircular upper arch spandrels on 5F top loggia
    z_arch = ac.FLOOR_Z[4] + 1.45
    r_arch = 3.05
    for bc in bay_centers:
        for k in range(10):
            t0 = math.pi * (k / 10.0)
            t1 = math.pi * ((k + 1) / 10.0)
            x_a, x_b = bc - r_arch * math.cos(t0), bc - r_arch * math.cos(t1)
            z_a, z_b = z_arch + r_arch * math.sin(t0), z_arch + r_arch * math.sin(t1)
            z_cap = z_top + 0.85
            pts = [
                bm.verts.new((x_a, ya, z_a)), bm.verts.new((x_b, ya, z_b)),
                bm.verts.new((x_b, ya, z_cap)), bm.verts.new((x_a, ya, z_cap)),
            ]
            f = bm.faces.new(pts)
            f.material_index = 0
            # Inner thickness rim
            pts_in = [
                bm.verts.new((x_b, ya, z_b)), bm.verts.new((x_a, ya, z_a)),
                bm.verts.new((x_a, yb, z_a)), bm.verts.new((x_b, yb, z_b)),
            ]
            fi2 = bm.faces.new(pts_in)
            fi2.material_index = 1

    # Smooth hollow-framed white triangular pediment crowning the central bay (angled solid beams — NO voxels!)
    pg_w = 10.6
    pg_h = 3.15
    z_p0 = z_top + 0.85
    for side in (-1.0, 1.0):
        xe = cx + side * pg_w * 0.5
        p_out = [(xe, ya - 0.25, z_p0), (cx, ya - 0.25, z_p0 + pg_h), (cx, ya - 0.25, z_p0 + pg_h + 0.45), (xe, ya - 0.25, z_p0 + 0.45)]
        p_in = [(x, ya + 0.65, z) for (x, _, z) in p_out]
        vo = [bm.verts.new(p) for p in p_out]
        vi = [bm.verts.new(p) for p in p_in]
        bm.faces.new(vo).material_index = 0
        bm.faces.new(vi[::-1]).material_index = 0
        for k in range(4):
            kn = (k + 1) % 4
            bm.faces.new([vo[k], vo[kn], vi[kn], vi[k]]).material_index = 1 if k == 2 else 0
    ac.add_box(bm, cx - pg_w * 0.5 - 0.2, cx + pg_w * 0.5 + 0.2, ya - 0.28, ya + 0.68, z_p0 - 0.12, z_p0 + 0.22, mi=1)

    # Vertical "求 / 索 / 楼" bold crisp red characters lifted clear of Confucius statue!
    for pz, p_mi in ((16.6, 6), (12.8, 7), (9.0, 8)):
        ac.add_uv_quad(bm, uv, (cx - 0.78, ya - 0.14, pz - 0.72), (cx + 0.78, ya - 0.14, pz - 0.72), (cx + 0.78, ya - 0.14, pz + 0.72), (cx - 0.78, ya - 0.14, pz + 0.72), mi=p_mi)

    # 1F Flat-roofed ceremonial entrance portico + recessed glazed doors + LED screen ("博学 审问 慎思 明辨 笃行")
    ac.add_box(bm, cx - 8.2, cx + 8.2, y0 - 4.8, y0 + 0.1, 4.05, 4.95, mi=0)
    ac.add_box(bm, cx - 8.35, cx + 8.35, y0 - 4.95, y0 + 0.1, 4.78, 5.05, mi=2)
    for px in (cx - 7.4, cx - 3.0, cx + 3.0, cx + 7.4):
        ac.add_box(bm, px - 0.42, px + 0.42, y0 - 4.5, y0 - 3.7, 0.0, 4.05, mi=0)
        ac.add_box(bm, px - 0.50, px + 0.50, y0 - 4.6, y0 - 3.6, 0.0, 0.55, mi=11)
    # Glazed double entry doors
    ac.add_box(bm, cx - 3.4, cx + 3.4, y0 - 0.12, y0 + 0.08, 0.12, 3.65, mi=3)
    for mx in (-3.4, -1.7, 0.0, 1.7, 3.4):
        ac.add_box(bm, cx + mx - 0.04, cx + mx + 0.04, y0 - 0.16, y0 + 0.10, 0.12, 3.68, mi=4)
    # LED display lintel
    ac.add_uv_quad(bm, uv, (cx - 6.8, y0 - 4.98, 4.18), (cx + 6.8, y0 - 4.98, 4.18), (cx + 6.8, y0 - 4.98, 4.76), (cx - 6.8, y0 - 4.98, 4.76), mi=9)

    # Flush West Corridor Stairwell Bay strictly inside OSM_QIUSUO (parapet X=[x0, x0+2.80], stair flight 3.20m run ~38° slope)
    # Real headroom cutout leaves open shaft above stair flight + dark anti-slip nosings on all 12 grounded concrete steps!
    sw_x0, sw_join = x0, x0 + 2.80
    sw_y0, sw_y1 = y1 - ac.CORRIDOR_W, y1
    st_y0, st_y1 = sw_y0 + 0.04, sw_y1 - 1.02  # Leaves 1.02m north walkthrough bypass!
    for fi in range(5):
        fz0 = ac.FLOOR_Z[fi]
        fz1 = ac.FLOOR_Z[fi + 1]
        if fi == 0:
            # Ground-floor full slab
            ac.add_box(bm, sw_x0, sw_join, sw_y0, sw_y1, fz0 - 0.22, fz0, mi=10)
        else:
            # Upper landing slab ONLY on west landing + north walkthrough bypass (OPEN headroom cutout over stair run!)
            ac.add_box(bm, sw_x0, x0 + 1.25, sw_y0, sw_y1, fz0 - 0.22, fz0, mi=10)
            ac.add_box(bm, x0 + 1.25, sw_join, st_y1, sw_y1, fz0 - 0.22, fz0, mi=10)
            # Matching north parapet wall + coping + top steel handrail & posts flush with Qiusuo_Main_Shell (NO X overlap!)
            ac.add_box(bm, sw_x0, sw_join, sw_y1 - 0.20, sw_y1, fz0, fz0 + ac.PARAPET_H, mi=0)
            ac.add_box(bm, sw_x0 - 0.03, sw_join, sw_y1 - 0.23, sw_y1 + 0.03, fz0 + ac.PARAPET_H, fz0 + ac.PARAPET_H + 0.08, mi=1)
            ry_n = sw_y1 - 0.10
            ac.add_box(bm, sw_x0, sw_join, ry_n - 0.025, ry_n + 0.025, fz0 + ac.PARAPET_H + 0.26, fz0 + ac.PARAPET_H + 0.31, mi=4)
            for hpx in (sw_x0 + 0.15, sw_x0 + 1.40, sw_join - 0.15):
                ac.add_box(bm, hpx - 0.022, hpx + 0.022, ry_n - 0.022, ry_n + 0.022, fz0 + ac.PARAPET_H + 0.04, fz0 + ac.PARAPET_H + 0.28, mi=4)
        # Solid west backing wall with framed vertical stairwell window
        ac.add_punched_wall_segment(
            bm, sw_y0, sw_y1, sw_x0 + 0.24, sw_x0, fz0, fz1,
            [(sw_y0 + 0.38, sw_y1 - 0.38, fz0 + 1.05, fz1 - 0.45, "win")],
            False, 0, 4, 3, mi_sill=1,
        )
        # 12 solid grounded concrete steps (3.20m run -> realistic ~38° slope) + dark-grey anti-slip nosing strips!
        if fi < 4:
            n_st = 12
            xs, xe = x0 + 4.35, x0 + 1.15
            dx_st = (xs - xe) / n_st
            dz_st = (fz1 - fz0) / n_st
            for si in range(n_st):
                xa = xs - (si + 1) * dx_st
                xb = xs - si * dx_st + 0.01
                zt_st = fz0 + (si + 1) * dz_st
                ac.add_box(bm, xa, xb, st_y0, st_y1, fz0, zt_st, mi=10)
                # Crisp dark anti-slip nosing on front edge of every step
                ac.add_box(bm, xb - 0.055, xb + 0.005, st_y0, st_y1, zt_st - 0.015, zt_st + 0.018, mi=4)
            # Continuous sloped handrail + 4 grounded vertical balusters rising straight from tread tops
            y_r = st_y1 - 0.05
            for bi in (0, 3, 7, 11):
                bx_p = xs - (bi + 0.5) * dx_st
                bz_base = fz0 + (bi + 1) * dz_st
                ac.add_box(bm, bx_p - 0.022, bx_p + 0.022, y_r - 0.022, y_r + 0.022, bz_base, bz_base + 0.90, mi=4)
            p_rail0 = Vector((xs - 0.5 * dx_st, y_r, fz0 + dz_st + 0.90))
            p_rail1 = Vector((xe + 0.5 * dx_st, y_r, fz1 + 0.90))
            rv = p_rail1 - p_rail0
            rmid = 0.5 * (p_rail0 + p_rail1)
            ret_r = bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=8, radius1=0.032, radius2=0.032, depth=rv.length)
            bmesh.ops.transform(bm, matrix=Matrix.Translation(rmid) @ rv.to_track_quat("Z", "Y").to_matrix().to_4x4(), verts=ret_r["verts"])
            ac._set_faces_mat(bm, ret_r["verts"], 4, smooth=False)
    # Roof slab cap over stairwell bay at FLOOR_Z[5]
    ac.add_box(bm, sw_x0, sw_join, sw_y0, sw_y1, ac.FLOOR_Z[5] - 0.22, ac.FLOOR_Z[5], mi=5)
    ac.make_mesh_obj(bm, "Qiusuo_Arcade_Portico_Turrets", mats, col, cast_shadow=True)

    # Freestanding 3D red cutout motto letters directly atop flat 5F parapet (100% clear sky above SW/SE drums!)
    cn_font = ac.find_cn_font()
    ac.make_text_obj("Qiusuo_RoofText_Left", "厚德博学", (cx - 10.6, ya - 0.18, z_top + 1.95), 1.60, 0.14, bank["sign_red"], col, font=cn_font, space_char=1.25)
    ac.make_text_obj("Qiusuo_RoofText_Right", "文化天下", (cx + 10.6, ya - 0.18, z_top + 1.95), 1.60, 0.14, bank["sign_red"], col, font=cn_font, space_char=1.25)

    # Warm subtle interior AREA fill lights inside 2F showcase classroom for real_22 rendering
    # Classroom 2F bay center (index 2 of 5 rooms inside x0+2.8..x1-2.8)
    room_w = ((x1 - 2.8) - (x0 + 2.8)) / 5.0
    cls_cx = (x0 + 2.8) + 2.5 * room_w
    cls_cy = 0.5 * (y0 + (y1 - ac.CORRIDOR_W))
    for lx in (cls_cx - 2.0, cls_cx + 1.6):
        ld = bpy.data.lights.new("Light_Showcase_Classroom", type="AREA")
        ld.energy = 120.0
        ld.shape = "RECTANGLE"
        ld.size = 1.6
        ld.size_y = 2.8
        ld.color = (1.0, 0.98, 0.93)
        lo = bpy.data.objects.new("Light_Showcase_Classroom", ld)
        lo.location = (lx, cls_cy, ac.FLOOR_Z[1] + 3.42)
        col.objects.link(lo)

    return n_cls, (cls_cx, cls_cy, ac.FLOOR_Z[1])


def build_sw_se_wings(bank):
    """Strictly symmetrical 4F open-corridor SW ('行知') & SE ('至善') wings w/ rounded INNER heads!"""
    col = ac.get_or_reset_collection("04B_SW_SE_Wings_XingZhi_ZhiShan")
    total_cls = 0

    for label, box, inner_x, motto_key, ch_top, ch_bot in (
        ("SW_Wing_XingZhi", ac.OSM_SW_WING, ac.OSM_SW_WING[1], "tex_motto_sw", "行", "知"),
        ("SE_Wing_ZhiShan", ac.OSM_SE_WING, ac.OSM_SE_WING[0], "tex_motto_se", "至", "善"),
    ):
        x0, x1, y0, y1 = box
        _, n = ac.build_academic_wing(
            label, x0, x1, y0, y1, floors=4, col=col, bank=bank,
            orientation="EW", corridor_side="S", wall_mat_key="cream_wall", roof_mat_key="roof_dark",
            rail_style="concrete", window_frame_key="alum_bronze", classroom_bay=8.9,
            populate_classrooms=True, add_ac=True, gable_windows=True,
        )
        total_cls += n

        # Inner rounded cantilevered open-corridor head facing central Confucius axis!
        mats = [bank["cream_wall"], bank["trim_stone"], bank["alum_dark"], bank["int_tile"], bank[motto_key]]
        bm = bmesh.new()
        uv = bm.loops.layers.uv.new("UVMap")
        cy_h = 0.5 * (y0 + y1)
        r_head = 3.85
        z_top = ac.FLOOR_Z[4]
        ac.add_cyl(bm, inner_x, cy_h, 0.0, z_top + 0.85, r_head, r_head, segs=24, mi=0)
        ac.add_cyl(bm, inner_x, cy_h, z_top + 0.85, z_top + 0.98, r_head + 0.14, r_head + 0.14, segs=24, mi=1)
        for fi in range(1, 4):
            ac.add_cyl(bm, inner_x, cy_h, ac.FLOOR_Z[fi] - 0.15, ac.FLOOR_Z[fi] + 0.06, r_head + 0.20, r_head + 0.20, segs=24, mi=1)
        # Internal stairwell inside rounded head
        ac.build_stairwell_core(bm, inner_x, cy_h, 0.0, 4, 0, 3, 2, 2, w=4.0, d=6.2)

        # Direct dark-crimson calligraphy mounted cleanly on cream 2F & 3F parapet fascia (NO red billboards!)
        span = (x1 - x0) - 8.0
        mx0 = x0 + 4.0
        mx1 = x1 - 4.0
        mz0 = ac.FLOOR_Z[2] + 0.12
        mz1 = ac.FLOOR_Z[2] + ac.PARAPET_H - 0.04
        ac.add_uv_quad(bm, uv, (mx0, y0 - 0.04, mz0), (mx1, y0 - 0.04, mz0), (mx1, y0 - 0.04, mz1), (mx0, y0 - 0.04, mz1), mi=4)
        ac.make_mesh_obj(bm, f"{label}_Head_And_Motto", mats, col, cast_shadow=True)

        cn_font = ac.find_cn_font()
        sign_y = cy_h - r_head - 0.08
        ac.make_text_obj(f"{label}_Char_{ch_top}", ch_top, (inner_x, sign_y, ac.FLOOR_Z[3] + 1.8), 2.35, 0.10, bank["sign_red"], col, font=cn_font)
        ac.make_text_obj(f"{label}_Char_{ch_bot}", ch_bot, (inner_x, sign_y, ac.FLOOR_Z[2] + 1.8), 2.35, 0.10, bank["sign_red"], col, font=cn_font)

    return total_cls


def build_twin_cloister_connector_shangde(bank):
    col = ac.get_or_reset_collection("04C_TwinWings_Cloister_Connector_Shangde")
    total_cls = 0

    # Twin 4F Wings (OSM 973975671 & 973975670 — dark concrete roof, open south corridors)
    for label, box in (("Twin_Wing_West", ac.OSM_TWIN_W), ("Twin_Wing_East", ac.OSM_TWIN_E)):
        _, n = ac.build_academic_wing(
            label, box[0], box[1], box[2], box[3], floors=4, col=col, bank=bank,
            orientation="EW", corridor_side="S", wall_mat_key="cream_wall", roof_mat_key="roof_dark",
            rail_style="concrete", window_frame_key="alum_bronze", classroom_bay=8.6,
            populate_classrooms=True, add_ac=True,
        )
        total_cls += n

    # 110m Long 3F Cloister (OSM 973975672 — bright cream low-gable roof per satellite!)
    cx0, cx1, cy0, cy1 = ac.OSM_CLOISTER
    _, n = ac.build_academic_wing(
        "Long_Cloister_3F", cx0, cx1, cy0, cy1, floors=3, col=col, bank=bank,
        orientation="EW", corridor_side="S", wall_mat_key="cream_wall", roof_mat_key="roof_cream",
        rail_style="concrete", window_frame_key="alum_bronze", classroom_bay=9.1,
        populate_classrooms=True, add_ac=True,
    )
    total_cls += n

    # Subtle low-gable cream metal roof ridge atop 110m Cloister (satellite verified!)
    bm_cr = bmesh.new()
    ym = 0.5 * (cy0 + cy1)
    zt = ac.FLOOR_Z[3] + 0.2
    pts = [
        (cx0 + 0.3, cy0 + 0.3, zt), (cx1 - 0.3, cy0 + 0.3, zt),
        (cx1 - 0.3, ym, zt + 1.45), (cx0 + 0.3, ym, zt + 1.45),
        (cx1 - 0.3, cy1 - 0.3, zt), (cx0 + 0.3, cy1 - 0.3, zt),
    ]
    vs = [bm_cr.verts.new(p) for p in pts]
    bm_cr.faces.new([vs[0], vs[1], vs[2], vs[3]]).material_index = 0
    bm_cr.faces.new([vs[2], vs[4], vs[5], vs[3]]).material_index = 0
    ac.make_mesh_obj(bm_cr, "Long_Cloister_Cream_LowGable", [bank["roof_cream"]], col, cast_shadow=True)

    # Central-East 4F Connector Hall (OSM 973975663 — VIBRANT CERULEAN BLUE corrugated roof per satellite!)
    bx0, bx1, by0, by1 = ac.OSM_CE_CONN
    _, n = ac.build_academic_wing(
        "CE_Connector_4F", bx0, bx1, by0, by1, floors=4, col=col, bank=bank,
        orientation="NS", corridor_side="W", wall_mat_key="cream_wall", roof_mat_key="roof_blue_metal",
        rail_style="concrete", window_frame_key="alum_dark", classroom_bay=9.0,
        populate_classrooms=True, add_ac=True,
    )
    total_cls += n
    # Cerulean blue corrugated standing-seam arched roof over CE Connector
    bm_ce = bmesh.new()
    xm = 0.5 * (bx0 + bx1)
    zc = ac.FLOOR_Z[4] + 0.15
    segs = 18
    for i in range(segs):
        t0, t1 = i / segs, (i + 1) / segs
        xa = bx0 + 0.2 + t0 * (bx1 - bx0 - 0.4)
        xb = bx0 + 0.2 + t1 * (bx1 - bx0 - 0.4)
        za = zc + 1.85 * math.sin(math.pi * t0)
        zb = zc + 1.85 * math.sin(math.pi * t1)
        f = bm_ce.faces.new([bm_ce.verts.new((xa, by0 + 0.2, za)), bm_ce.verts.new((xb, by0 + 0.2, zb)), bm_ce.verts.new((xb, by1 - 0.2, zb)), bm_ce.verts.new((xa, by1 - 0.2, za))])
        f.material_index = 0
        f.smooth = True
    ac.make_mesh_obj(bm_ce, "CE_Connector_Cerulean_MetalRoof", [bank["roof_blue_metal"]], col, cast_shadow=True)

    # Covered pedestrian skybridges uniting Qiusuo <-> Twin Wings <-> Cloister (clean structural alignment!)
    bm_br = bmesh.new()
    for x_a, x_b, y_a, y_b in (
        (-56.0, -51.6, -43.85, -18.35),
        (-31.5, -27.1, -43.85, -18.20),
        (-67.0, -62.6, -3.81, 4.33),
        (-16.0, -11.6, -3.65, 4.33),
    ):
        for px in (x_a + 0.25, x_b - 0.25):
            for py in (y_a + 2.2, 0.5 * (y_a + y_b), y_b - 2.2):
                ac.add_box(bm_br, px - 0.22, px + 0.22, py - 0.22, py + 0.22, 0.0, ac.FLOOR_Z[3], mi=0)
        for fi in (1, 2, 3):
            fz = ac.FLOOR_Z[fi]
            ac.add_box(bm_br, x_a, x_b, y_a, y_b, fz - 0.20, fz + 0.02, mi=0)
            if fi < 3:
                ac.add_vertical_picket_railing(bm_br, (x_a + 0.12, y_a), (x_a + 0.12, y_b), fz + 0.02, height=1.08, step=0.35, mi=1)
                ac.add_vertical_picket_railing(bm_br, (x_b - 0.12, y_a), (x_b - 0.12, y_b), fz + 0.02, height=1.08, step=0.35, mi=1)
    ac.make_mesh_obj(bm_br, "Central_Connecting_Walkways", [bank["cream_wall"], bank["alum_dark"]], col, cast_shadow=True)

    # Shangde Building (尚德楼 — OSM Way 973975649, keeping verified photo real_13 4F hall + flagpole & cyan canopy!)
    sx0, sx1, sy0, sy1 = ac.OSM_SHANGDE
    _, n = ac.build_academic_wing(
        "Shangde_Hall_4F", sx0, sx1, sy0, sy1, floors=4, col=col, bank=bank,
        orientation="NS", corridor_side="E", wall_mat_key="east_white", roof_mat_key="roof_dark",
        rail_style="picket", window_frame_key="alum_dark", classroom_bay=9.1,
        populate_classrooms=True, add_ac=True,
    )
    total_cls += n
    bm_sd = bmesh.new()
    scx = 0.5 * (sx0 + sx1)
    # Granite entry steps + cyan-teal glass canopy on south facade facing basketball courts
    ac.add_box(bm_sd, scx - 4.8, scx + 4.8, sy0 - 2.6, sy0, 0.0, 0.24, mi=1)
    ac.add_box(bm_sd, scx - 4.4, scx + 4.4, sy0 - 1.9, sy0, 0.24, 0.44, mi=1)
    ac.add_box(bm_sd, scx - 4.6, scx + 4.6, sy0 - 2.4, sy0, 4.15, 4.35, mi=2)
    ac.add_box(bm_sd, scx - 4.7, scx + 4.7, sy0 - 2.5, sy0, 4.35, 4.48, mi=3)
    # Freestanding steel flagpole (replaces flat red wall sticker!)
    ac.add_cyl(bm_sd, scx + 6.2, sy0 - 4.5, 0.0, 12.2, 0.09, 0.05, segs=10, mi=4)
    ac.add_box(bm_sd, scx + 6.25, scx + 8.4, sy0 - 4.53, sy0 - 4.47, 10.6, 11.95, mi=5)
    ac.make_mesh_obj(bm_sd, "Shangde_Portico_And_Flagpole", [bank["east_white"], bank["trim_stone"], bank["glass_teal"], bank["alum_dark"], bank["steel_silver"], bank["sign_red"]], col, cast_shadow=True)
    ac.make_text_obj("Shangde_Roof_Title", "尚德楼", (scx + 3.2, sy0 - 0.12, ac.FLOOR_Z[4] + 1.5), 1.45, 0.08, bank["sign_gold"], col, font=ac.find_cn_font())

    return total_cls


def build_west_gymnasium(bank):
    """Authentic clear-span indoor sports hall (OSM Way 973975669): white/silver smooth standing-seam arch roof + maple court + steel trusses!"""
    col = ac.get_or_reset_collection("04D_West_Gymnasium")
    x0, x1, y0, y1 = ac.OSM_WEST_GYM
    z_parapet = 11.4
    arch_h = 3.8
    mats = [
        bank["cream_wall"],      # 0
        bank["trim_stone"],      # 1
        bank["roof_gym_silver"], # 2
        bank["glass_clear"],     # 3
        bank["alum_dark"],       # 4
        bank["int_maple"],       # 5
        bank["plinth_dark"],     # 6
        bank["steel_silver"],    # 7
        bank["sign_gold"],       # 8
    ]
    bm = bmesh.new()

    # Floor slab (indoor polished maple court inside!)
    ac.add_box(bm, x0, x1, y0, y1, -0.1, 0.16, mi=6)
    ac.add_box(bm, x0 + 0.6, x1 - 0.6, y0 + 0.6, y1 - 0.6, 0.16, 0.20, mi=5)

    # Solid impact-resistant lower walls (0..6.4m) + dark granite plinth + rhythmic pilasters + high clerestory glazing!
    wt = 0.36
    for side, wy, is_ns in (("S", y0, True), ("N", y1 - wt, True), ("W", x0, False), ("E", x1 - wt, False)):
        u0, u1 = (x0, x1) if is_ns else (y0, y1)
        ops = []
        if side in ("E", "S"):
            # Recessed glazed double entrance doors on East (courtyard) & South faces
            ops.append((0.5 * (u0 + u1) - 3.0, 0.5 * (u0 + u1) + 3.0, 0.2, 3.4, "door"))
        ac.add_punched_wall_segment(bm, u0, u1, wy, wy + wt, 0.0, 6.4, ops, is_ns, 0, 4, 3, mi_sill=1)
        # Base dark granite plinth strip
        if is_ns:
            ac.add_box(bm, u0, u1, wy - 0.08, wy + wt + 0.08, 0.0, 0.72, mi=6)
        else:
            ac.add_box(bm, wy - 0.08, wy + wt + 0.08, u0, u1, 0.0, 0.72, mi=6)
        # Upper clerestory translucent band (real window bays between columns!)
        n_b = 5
        bw = (u1 - u0) / n_b
        c_ops = [(u0 + i * bw + 0.55, u0 + (i + 1) * bw - 0.55, 6.7, 10.1, "win") for i in range(n_b)]
        ac.add_punched_wall_segment(bm, u0, u1, wy, wy + wt, 6.4, z_parapet, c_ops, is_ns, 0, 4, 3, mi_sill=1)
        # Structural exterior pilasters (stop cleanly flush under eave!)
        for i in range(n_b + 1):
            pu = u0 + i * bw
            if is_ns:
                ac.add_box(bm, pu - 0.32, pu + 0.32, wy - 0.22, wy + wt + 0.22, 0.0, z_parapet, mi=1)
            else:
                ac.add_box(bm, wy - 0.22, wy + wt + 0.22, pu - 0.32, pu + 0.32, 0.0, z_parapet, mi=1)

    # Flat East entrance lobby canopy
    cy_g = 0.5 * (y0 + y1)
    ac.add_box(bm, x1, x1 + 3.2, cy_g - 5.2, cy_g + 5.2, 4.15, 4.65, mi=0)
    ac.add_box(bm, x1, x1 + 3.3, cy_g - 5.3, cy_g + 5.3, 4.65, 4.82, mi=4)
    ac.add_box(bm, x1 + 2.5, x1 + 3.0, cy_g - 4.8, cy_g - 4.3, 0.0, 4.15, mi=1)
    ac.add_box(bm, x1 + 2.5, x1 + 3.0, cy_g + 4.3, cy_g + 4.8, 0.0, 4.15, mi=1)

    # Smooth 32-segment white/silver standing-seam arched barrel-vault roof extending cleanly past gables (ZERO dark seam!)
    segs = 32
    prev = None
    for i in range(segs + 1):
        t = i / segs
        yy = (y0 - 0.30) + t * ((y1 - y0) + 0.60)
        zz = z_parapet + arch_h * math.sin(math.pi * t)
        v_w = bm.verts.new((x0 - 0.45, yy, zz))
        v_e = bm.verts.new((x1 + 0.45, yy, zz))
        v_wb = bm.verts.new((x0 - 0.45, yy, zz - 0.32))
        v_eb = bm.verts.new((x1 + 0.45, yy, zz - 0.32))
        if prev is not None:
            f_top = bm.faces.new([prev[0], prev[1], v_e, v_w])
            f_top.material_index = 2
            f_top.smooth = True
            f_bot = bm.faces.new([v_wb, v_eb, prev[3], prev[2]])
            f_bot.material_index = 7
            f_bot.smooth = True
        prev = (v_w, v_e, v_wb, v_eb)
        # Seal W & E lunette ends cleanly with SOLID 0.36m thick gable walls (ZERO Z-fighting stripes!)
        if i < segs:
            t_n = (i + 1) / segs
            yn = (y0 - 0.02) + t_n * ((y1 - y0) + 0.04)
            zn = z_parapet + arch_h * math.sin(math.pi * t_n)
            ya_l = (y0 - 0.02) + t * ((y1 - y0) + 0.04)
            za_l = z_parapet + arch_h * math.sin(math.pi * t)
            for gx0, gx1 in ((x0, x0 + 0.36), (x1 - 0.36, x1)):
                ac.add_box(bm, gx0, gx1, ya_l, yn, z_parapet - 0.05, max(z_parapet + 0.02, 0.5 * (za_l + zn) - 0.08), mi=0)

    # Exposed interior arched steel roof trusses (5 bays)
    for ti in range(1, 5):
        tx = x0 + (x1 - x0) * (ti / 5.0)
        ac.add_box(bm, tx - 0.14, tx + 0.14, y0 + 0.4, y1 - 0.4, z_parapet - 0.45, z_parapet - 0.15, mi=7)

    # Indoor basketball court hoops
    cx_g = 0.5 * (x0 + x1)
    for sgn in (-1.0, 1.0):
        hy = cy_g + sgn * 9.8
        ac.add_box(bm, cx_g - 0.12, cx_g + 0.12, hy - 0.12, hy + 0.12, 0.2, 3.3, mi=4)
        ac.add_box(bm, cx_g - 0.9, cx_g + 0.9, hy - sgn * 0.72, hy - sgn * 0.64, 2.9, 3.9, mi=3)

    ac.make_mesh_obj(bm, "West_Gymnasium_ClearSpan", mats, col, cast_shadow=True)


def main():
    bpy.ops.wm.open_mainfile(filepath=ac.BLEND_PATH)
    bank = ac.get_material_bank()
    n_q, showcase_cls = build_qiusuo_hall(bank)
    n_swse = build_sw_se_wings(bank)
    n_tc = build_twin_cloister_connector_shangde(bank)
    build_west_gymnasium(bank)
    bpy.ops.wm.save_as_mainfile(filepath=ac.BLEND_PATH, compress=True)
    print(f"REBUILD_02_DONE | classrooms={n_q + n_swse + n_tc} | showcase_cls={showcase_cls}")


if __name__ == "__main__":
    main()
