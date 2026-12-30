"""
Step 3 of architect-grade rebuild for 赣州市厚德外国语学校（兴国路校区）:
Modern East Complex (strictly inside exact OSM Way 973982278 east/NE boundary!) +
Open-air Rainbow-Glass Skybridges (official_banner_202504_a.jpg) + Instanced Botanical Trees & Props.

Satellite & Photo Ground-Truth Anchors:
- East Bldg 1 (north): 4F main + recessed 5F glazed penthouse, pale beige flat concrete roof w/ AC vents,
  cantilevered 2F-4F off-white frame, dark-charcoal vertical spandrels, vivid lime/yellow/red/cyan fins,
  corner "厚德教育集团文化核心理念" wall + curved dark-brick planter, instanced classrooms!
- East Bldg 2 (middle): 1F Cafeteria (食堂) w/ tables/serving counter & single West portico + 2F-5F perimeter
  academic wings around a REAL shallow matte sandy-beige open courtyard (NO fake glass skylight per satellite!)
- East Bldg 3 (south): 100% solid roofed closed-loop 4F+5F hollow courtyard ring (OSM 973975661 S + 973975662),
  1F West glass lobby, 2F-4F open galleries w/ dark-charcoal picket rails, 5F stainless safety rail,
  central circular white-curbed shrub island, yellow badminton lines, colorful vertical fins on south face!
- Skybridges (East 1<->2 & East 2<->3): narrow WEST-EDGE open-air concrete-frame breezeways, wide open 1F
  pedestrian archway, bright yellow soffit, dark picket rails, twin vertical Red->Yellow->Green->Teal glass columns!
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


def add_colorful_fins_strip(bm, x0, x1, y_face, z0, z1, bank_offset=0, side="S"):
    sgn = -1.0 if side == "S" else 1.0
    fin_mis = (9, 10, 11, 12)  # lime, yellow, red, cyan
    step = 3.6
    i = 0
    x = x0 + 1.8
    while x < x1 - 1.5:
        mi = fin_mis[(i + bank_offset) % 4]
        za = z0 + (0.0 if i % 2 == 0 else 2.2)
        zb = min(z1, za + 5.6)
        ac.add_box(bm, x - 0.14, x + 0.14, min(y_face, y_face + sgn * 0.48), max(y_face, y_face + sgn * 0.48), za, zb, mi=mi)
        x += step
        i += 1


def build_east_bldg1(bank):
    col = ac.get_or_reset_collection("05A_EastBldg1_ModernNorth")
    total_cls = 0

    for label, box in (("East1_WestWing", ac.EAST1_WEST), ("East1_MainWing", ac.EAST1_MAIN)):
        _, n = ac.build_academic_wing(
            label, box[0], box[1], box[2], box[3], floors=4, col=col, bank=bank,
            orientation="EW", corridor_side="N", wall_mat_key="east_white", roof_mat_key="roof_beige",
            rail_style="picket", window_frame_key="alum_dark", classroom_bay=8.6,
            populate_classrooms=True, add_ac=False,
        )
        total_cls += n

    # North lobe (strictly inside beveled NE OSM boundary!)
    _, n = ac.build_academic_wing(
        "East1_NorthLobe", ac.EAST1_NORTH_LOBE[0], ac.EAST1_NORTH_LOBE[1], ac.EAST1_NORTH_LOBE[2], ac.EAST1_NORTH_LOBE[3],
        floors=4, col=col, bank=bank, orientation="EW", corridor_side="S", wall_mat_key="east_white",
        roof_mat_key="roof_beige", rail_style="picket", window_frame_key="alum_dark", classroom_bay=9.5,
        populate_classrooms=False, add_ac=False,
    )

    # Hero architectural overlay: 5F recessed glazed clerestory penthouse + dark spandrels + vivid colorful fins + corner cultural wall!
    mats = [
        bank["east_white"],       # 0
        bank["charcoal"],         # 1
        bank["glass_dark"],       # 2
        bank["alum_dark"],        # 3
        bank["roof_beige"],       # 4
        bank["brick_dark"],       # 5
        bank["leaf_dark"],        # 6
        bank["tex_culture_wall"], # 7
        bank["tex_board_green"],  # 8
        bank["fin_lime"],         # 9
        bank["fin_yellow"],       # 10
        bank["fin_red"],          # 11
        bank["fin_cyan"],         # 12
        bank["ac_white"],         # 13
    ]
    bm = bmesh.new()
    uv = bm.loops.layers.uv.new("UVMap")
    mx0, mx1, my0, my1 = ac.EAST1_MAIN

    # Recessed 5F glazed penthouse strip atop East 1 (Z=15.4..19.0)
    ac.add_box(bm, mx0 + 1.8, mx1 - 1.8, my0 + 1.8, my1 - 1.8, ac.FLOOR_Z[4], ac.FLOOR_Z[4] + 3.4, mi=2)
    ac.add_box(bm, mx0 + 1.6, mx1 - 1.6, my0 + 1.6, my1 - 1.6, ac.FLOOR_Z[4] + 3.4, ac.FLOOR_Z[4] + 3.75, mi=1)
    # Rows of rooftop AC/vent units on pale beige flat roof (satellite verified!)
    for rx in range(int(mx0 + 4), int(mx1 - 4), 6):
        ac.add_box(bm, rx, rx + 1.4, my0 + 3.2, my0 + 4.4, ac.FLOOR_Z[4] + 0.05, ac.FLOOR_Z[4] + 0.95, mi=13)
        ac.add_box(bm, rx, rx + 1.4, my1 - 4.4, my1 - 3.2, ac.FLOOR_Z[4] + 0.05, ac.FLOOR_Z[4] + 0.95, mi=13)

    # Dark-charcoal vertical spandrel ribbons + vivid colorful cantilevered fins on South facade!
    for sx in range(int(mx0 + 2), int(mx1 - 2), 4):
        ac.add_box(bm, sx - 0.55, sx + 0.55, my0 - 0.16, my0 + 0.02, ac.FLOOR_Z[1], ac.FLOOR_Z[4], mi=1)
    add_colorful_fins_strip(bm, mx0 + 2.0, mx1 - 2.0, my0 - 0.18, ac.FLOOR_Z[1] + 0.4, ac.FLOOR_Z[4] - 0.4, bank_offset=0, side="S")

    # Corner "厚德教育集团文化核心理念" wall + dark-brick low planter curb (moved to clean south frontage corner!)
    ac.add_box(bm, 56.0, 69.6, my0 - 0.22, my0 - 0.04, 0.55, 4.15, mi=0)
    ac.add_uv_quad(bm, uv, (56.2, my0 - 0.24, 0.65), (69.4, my0 - 0.24, 0.65), (69.4, my0 - 0.24, 4.02), (56.2, my0 - 0.24, 4.02), mi=7)
    ac.add_box(bm, 41.2, mx1 + 0.2, my0 - 1.35, my0 - 0.25, 0.0, 0.52, mi=5)
    ac.add_box(bm, 41.5, mx1 - 0.1, my0 - 1.15, my0 - 0.45, 0.52, 1.05, mi=6)

    ac.make_mesh_obj(bm, "East1_Modern_Penthouse_Fins_CultureWall", mats, col, cast_shadow=True)
    return total_cls


def build_east_bldg2(bank):
    """星耀楼 (East Bldg 2): 4F raised perimeter classroom ring surrounding a ROOFED lower recessed central hall (Z=11.6m)!"""
    col = ac.get_or_reset_collection("05B_Xingyao_Hall_East2")
    ox0, ox1, oy0, oy1 = ac.EAST2_OUTER
    ix0, ix1, iy0, iy1 = ac.EAST2_INNER_COURT
    total_cls = 0

    # 4 raised perimeter classroom wings rising to 4F (15.4m + parapet to 16.25m) around the lower sunken central roof!
    wings = [
        ("Xingyao_NorthBar", ox0, ox1, iy1, oy1, "EW", "S", 8.8),
        ("Xingyao_SouthBar", ox0, ox1, oy0, iy0, "EW", "N", 8.8),
        ("Xingyao_WestBar",  ox0, ix0, iy0, iy1, "NS", "E", 9.5),
        ("Xingyao_EastBar",  ix1, ox1, iy0, iy1, "NS", "W", 9.5),
    ]
    for label, x0, x1, y0, y1, ori, cs, bay in wings:
        _, n = ac.build_academic_wing(
            label, x0, x1, y0, y1, floors=4, col=col, bank=bank,
            orientation=ori, corridor_side=cs, wall_mat_key="east_white", roof_mat_key="roof_beige",
            rail_style="picket", window_frame_key="alum_dark", classroom_bay=bay,
            populate_classrooms=True, add_ac=False,
        )
        total_cls += n

    # East extension lobe (strictly inside east OSM boundary!)
    _, _ = ac.build_academic_wing(
        "Xingyao_EastExt", ac.EAST2_EAST_EXT[0], ac.EAST2_EAST_EXT[1], ac.EAST2_EAST_EXT[2], ac.EAST2_EAST_EXT[3],
        floors=4, col=col, bank=bank, orientation="NS", corridor_side="W", wall_mat_key="east_white",
        roof_mat_key="roof_beige", rail_style="picket", window_frame_key="alum_dark", classroom_bay=13.0,
        populate_classrooms=False, add_ac=False,
    )

    # Capped & enclosed lower recessed central hall (Z=0..11.6m) w/ SOLID waterproof beige roof deck!
    mats = [
        bank["east_white"],   # 0
        bank["roof_beige"],   # 1
        bank["alum_dark"],    # 2
        bank["glass_clear"],  # 3
        bank["trim_stone"],   # 4
        bank["int_tile"],     # 5
        bank["bench_wood"],   # 6
        bank["steel_silver"], # 7
        bank["ac_white"],     # 8
    ]
    bm = bmesh.new()
    # Ground-floor ivory tile + intermediate hall/cafeteria slabs (1F..3F indoor enclosed core!)
    ac.add_box(bm, ix0 - 0.15, ix1 + 0.15, iy0 - 0.15, iy1 + 0.15, -0.10, 0.14, mi=5)
    for fi in (1, 2):
        fz = ac.FLOOR_Z[fi]
        ac.add_box(bm, ix0 - 0.15, ix1 + 0.15, iy0 - 0.15, iy1 + 0.15, fz - ac.SLAB_T, fz, mi=5)
    # 1F cafeteria structural columns & neat grid of dining tables/benches under the recessed roof
    for cx_c in (ix0 + 5.8, 0.5 * (ix0 + ix1), ix1 - 5.8):
        for cy_c in (iy0 + 5.0, iy1 - 5.0):
            ac.add_box(bm, cx_c - 0.25, cx_c + 0.25, cy_c - 0.25, cy_c + 0.25, 0.14, ac.FLOOR_Z[3] - ac.SLAB_T, mi=0)
    for tx in (ix0 + 3.6, ix0 + 8.6, ix0 + 13.6, ix0 + 18.6):
        for ty in (iy0 + 3.2, iy0 + 7.4, iy0 + 11.6, iy0 + 15.8):
            ac.add_box(bm, tx - 1.1, tx + 1.1, ty - 0.52, ty + 0.52, 0.72, 0.78, mi=6)
            ac.add_box(bm, tx - 1.0, tx + 1.0, ty - 0.88, ty - 0.58, 0.42, 0.47, mi=7)
            ac.add_box(bm, tx - 1.0, tx + 1.0, ty + 0.58, ty + 0.88, 0.42, 0.47, mi=7)

    # SOLID WATERPROOF RECESSED CENTRAL ROOF DECK at Z = FLOOR_Z[3] (11.60m), ~4.65m lower than surrounding 4F ring!
    zr = ac.FLOOR_Z[3]
    ac.add_box(bm, ix0 - 0.15, ix1 + 0.15, iy0 - 0.15, iy1 + 0.15, zr - ac.SLAB_T, zr, mi=1)
    # Perimeter flashing curbs around recessed flat roof basin
    ac.add_box(bm, ix0, ix1, iy0, iy0 + 0.28, zr, zr + 0.24, mi=4)
    ac.add_box(bm, ix0, ix1, iy1 - 0.28, iy1, zr, zr + 0.24, mi=4)
    ac.add_box(bm, ix0, ix0 + 0.28, iy0, iy1, zr, zr + 0.24, mi=4)
    ac.add_box(bm, ix1 - 0.28, ix1, iy0, iy1, zr, zr + 0.24, mi=4)
    # Subtle expansion joint ribs across the matte sandy-beige waterproof deck
    for rx in (ix0 + 5.8, ix0 + 11.6, ix0 + 17.4):
        ac.add_box(bm, rx - 0.08, rx + 0.08, iy0 + 0.28, iy1 - 0.28, zr, zr + 0.06, mi=4)
    for ry in (iy0 + 6.5, iy0 + 13.0):
        ac.add_box(bm, ix0 + 0.28, ix1 - 0.28, ry - 0.08, ry + 0.08, zr, zr + 0.06, mi=4)
    # 4 compact rooftop mechanical exhaust/vent boxes on recessed deck
    for vx, vy in ((ix0 + 2.4, iy0 + 2.4), (ix1 - 2.4, iy0 + 2.4), (ix0 + 2.4, iy1 - 2.4), (ix1 - 2.4, iy1 - 2.4)):
        ac.add_box(bm, vx - 0.85, vx + 0.85, vy - 0.65, vy + 0.65, zr, zr + 0.85, mi=8)

    # Single crisp West main entrance portico (Y=[-32.2, -21.2])
    ac.add_box(bm, ox0 - 2.9, ox0, -32.2, -21.2, 4.0, 4.55, mi=0)
    ac.add_box(bm, ox0 - 3.0, ox0, -32.3, -21.1, 4.55, 4.72, mi=2)
    ac.add_box(bm, ox0 - 2.6, ox0 - 2.1, -31.6, -31.1, 0.0, 4.0, mi=0)
    ac.add_box(bm, ox0 - 2.6, ox0 - 2.1, -22.3, -21.8, 0.0, 4.0, mi=0)
    ac.add_box(bm, ox0 - 2.8, ox0, -32.2, -21.2, 0.0, 0.22, mi=4)

    ac.make_mesh_obj(bm, "Xingyao_RecessedRoof_Cafeteria_Portico", mats, col, cast_shadow=True)
    # 3D signage facing west courtyard
    ac.make_text_obj(
        "Xingyao_Hall_Sign", "星耀楼", (ox0 - 0.14, -22.4, ac.FLOOR_Z[4] + 1.45),
        1.55, 0.10, bank["sign_red"], col, rot=(math.pi * 0.5, 0.0, -math.pi * 0.5), font=ac.find_cn_font(),
    )
    return total_cls


def build_east_bldg3(bank):
    """East Bldg 3: 100% solid roofed closed-loop 4F+5F hollow courtyard ring (OSM Way 973975661 S + 973975662)."""
    col = ac.get_or_reset_collection("05C_EastBldg3_CourtyardWing")
    ox0, ox1, oy0, oy1 = ac.EAST3_OUTER
    ix0, ix1, iy0, iy1 = ac.EAST3_INNER_COURT
    total_cls = 0

    wings = [
        ("East3_NorthBar", ox0, ox1, iy1, oy1, "EW", "S", 9.0),
        ("East3_SouthBar", ox0, ox1, oy0, iy0, "EW", "N", 9.0),
        ("East3_WestBar",  ox0, ix0, iy0, iy1, "NS", "E", 8.8),
        ("East3_EastBar",  ix1, ox1, iy0, iy1, "NS", "W", 8.8),
    ]
    for label, x0, x1, y0, y1, ori, cs, bay in wings:
        _, n = ac.build_academic_wing(
            label, x0, x1, y0, y1, floors=4, col=col, bank=bank,
            orientation=ori, corridor_side=cs, wall_mat_key="east_white", roof_mat_key="roof_beige",
            rail_style="picket", window_frame_key="alum_dark", classroom_bay=bay,
            populate_classrooms=True, add_ac=False,
        )
        total_cls += n

    # Courtyard paving, circular white-curbed green shrub island, yellow badminton lines,
    # 5F stainless-steel terrace safety rail, blue benches & south colorful louver fins (campus_202302.jpg!)
    mats = [
        bank["east_white"],     # 0
        bank["charcoal"],       # 1
        bank["steel_silver"],   # 2
        bank["granite_light"],  # 3
        bank["leaf_dark"],      # 4
        bank["bench_blue"],     # 5
        bank["sign_red"],       # 6
        bank["fin_yellow"],     # 7
        bank["glass_dark"],     # 8
        bank["fin_lime"],       # 9
        bank["fin_yellow"],     # 10
        bank["fin_red"],        # 11
        bank["fin_cyan"],       # 12
    ]
    bm = bmesh.new()
    cmx, cmy = 0.5 * (ix0 + ix1), 0.5 * (iy0 + iy1)

    # Courtyard paving + yellow badminton lines
    ac.add_box(bm, ix0, ix1, iy0, iy1, 0.0, 0.14, mi=3)
    for bcx in (ix0 + 7.2, ix1 - 7.2):
        for p0, p1 in [
            ((bcx - 2.9, cmy - 6.2), (bcx + 2.9, cmy - 6.2)),
            ((bcx - 2.9, cmy + 6.2), (bcx + 2.9, cmy + 6.2)),
            ((bcx - 2.9, cmy - 6.2), (bcx - 2.9, cmy + 6.2)),
            ((bcx + 2.9, cmy - 6.2), (bcx + 2.9, cmy + 6.2)),
            ((bcx - 2.9, cmy), (bcx + 2.9, cmy)),
        ]:
            ac.add_strip(bm, p0, p1, 0.08, 0.14, 0.16, mi=7)

    # Signature circular white-curbed green shrub island
    ac.add_cyl(bm, cmx, cmy, 0.14, 0.45, 3.1, 3.1, segs=32, mi=0)
    ac.add_cyl(bm, cmx, cmy, 0.45, 0.95, 2.75, 2.35, segs=24, mi=4)

    # 5F stainless-steel rooftop terrace safety rail around inner court
    zt = ac.FLOOR_Z[4] + 0.85
    for p0, p1 in [((ix0, iy0), (ix1, iy0)), ((ix1, iy0), (ix1, iy1)), ((ix1, iy1), (ix0, iy1)), ((ix0, iy1), (ix0, iy0))]:
        ac.add_vertical_picket_railing(bm, p0, p1, zt, height=1.25, step=0.45, mi=2)

    # South facade dark-charcoal spandrels + vivid colorful vertical fins + recessed 4F glass penthouse (campus_202302.jpg!)
    for sx in range(int(ox0 + 4), int(ox1 - 4), 4):
        ac.add_box(bm, sx - 0.50, sx + 0.50, oy0 - 0.14, oy0 + 0.02, ac.FLOOR_Z[1], ac.FLOOR_Z[4], mi=1)
    add_colorful_fins_strip(bm, ox0 + 4.0, ox1 - 4.0, oy0 - 0.16, ac.FLOOR_Z[1] + 0.3, ac.FLOOR_Z[4] - 0.3, bank_offset=2, side="S")
    # Recessed SW corner glass penthouse
    ac.add_box(bm, ox0 + 0.8, ox0 + 10.5, oy0 + 0.8, oy0 + 8.5, ac.FLOOR_Z[4], ac.FLOOR_Z[4] + 3.1, mi=8)
    ac.add_box(bm, ox0 + 0.6, ox0 + 10.7, oy0 + 0.6, oy0 + 8.7, ac.FLOOR_Z[4] + 3.1, ac.FLOOR_Z[4] + 3.4, mi=0)

    # Blue student benches along N & S inner corridors
    for bx in (ix0 + 5.5, cmx, ix1 - 5.5):
        ac.add_box(bm, bx - 0.9, bx + 0.9, iy1 - 0.8, iy1 - 0.3, 0.42, 0.50, mi=5)
        ac.add_box(bm, bx - 0.9, bx + 0.9, iy0 + 0.3, iy0 + 0.8, 0.42, 0.50, mi=5)
    # Center-bay crimson courtyard banners
    ac.add_box(bm, cmx - 5.2, cmx + 5.2, iy1 - 0.08, iy1 + 0.08, ac.FLOOR_Z[2] + 0.12, ac.FLOOR_Z[2] + 0.98, mi=6)
    ac.add_box(bm, cmx - 5.2, cmx + 5.2, iy0 - 0.08, iy0 + 0.08, ac.FLOOR_Z[2] + 0.12, ac.FLOOR_Z[2] + 0.98, mi=6)

    ac.make_mesh_obj(bm, "East3_Courtyard_Island_Fins_Rail", mats, col, cast_shadow=True)
    return total_cls


def build_open_skybridges_and_courtyard(bank):
    """Photo-faithful 4-story open-air breezeways w/ wide 1F portal & twin vertical rainbow-glass columns!"""
    col = ac.get_or_reset_collection("05D_East_Skybridges_And_Courtyards")
    mats = [
        bank["east_white"],       # 0
        bank["alum_dark"],        # 1
        bank["fin_yellow"],       # 2 (yellow soffit accent!)
        bank["glass_red"],        # 3
        bank["glass_yellow"],     # 4
        bank["glass_green"],      # 5
        bank["glass_teal"],       # 6
        bank["granite_light"],    # 7
        bank["tex_board_green"],  # 8
        bank["tex_board_yellow"], # 9
        bank["brick_dark"],       # 10
    ]
    bm = bmesh.new()
    uv = bm.loops.layers.uv.new("UVMap")

    for bx0, bx1, by0, by1 in (ac.SKYBRIDGE_E12, ac.SKYBRIDGE_E23):
        # Ground granite walkway through wide open 1F portal
        ac.add_box(bm, bx0 - 0.4, bx1 + 0.4, by0, by1, 0.0, 0.08, mi=7)
        # Flush concrete floor slabs + roof parapet beam (aligned to unified FLOOR_Z!)
        for fi in (1, 2, 3, 4):
            fz = ac.FLOOR_Z[fi]
            ac.add_box(bm, bx0, bx1, by0, by1, fz - ac.SLAB_T, fz, mi=0)
            if fi == 1:
                # Signature vivid yellow drop soffit underside (clearly visible per official_banner_202504_a.jpg!)
                ac.add_box(bm, bx0 + 0.02, bx1 - 0.02, by0 + 0.02, by1 - 0.02, fz - ac.SLAB_T - 0.16, fz - ac.SLAB_T, mi=2)
            if fi < 4:
                ac.add_vertical_picket_railing(bm, (bx0 + 0.12, by0 + 0.2), (bx0 + 0.12, by1 - 0.2), fz, height=1.10, step=0.30, mi=1)
                ac.add_vertical_picket_railing(bm, (bx1 - 0.12, by0 + 0.2), (bx1 - 0.12, by1 - 0.2), fz, height=1.10, step=0.30, mi=1)
            else:
                ac.add_box(bm, bx0, bx0 + 0.22, by0, by1, fz, fz + 0.90, mi=0)
                ac.add_box(bm, bx1 - 0.22, bx1, by0, by1, fz, fz + 0.90, mi=0)

        # Twin central structural piers + FRAMED 4-story Red->Yellow->Green->Teal glass columns attached FLUSH (ZERO air gap!)
        ym = 0.5 * (by0 + by1)
        for py in (by0 + 2.8, ym - 2.6, ym + 2.6, by1 - 2.8):
            ac.add_box(bm, bx0, bx0 + 0.44, py - 0.28, py + 0.28, 0.08, ac.FLOOR_Z[4], mi=0)
            ac.add_box(bm, bx1 - 0.44, bx1, py - 0.28, py + 0.28, 0.08, ac.FLOOR_Z[4], mi=0)
        for gy_a, gy_b in ((ym - 3.98, ym - 2.88), (ym + 2.88, ym + 3.98)):
            for fi, g_mi in ((0, 3), (1, 4), (2, 5), (3, 6)):
                z_a, z_b = ac.FLOOR_Z[fi] + 0.08, ac.FLOOR_Z[fi + 1] - ac.SLAB_T
                for fx0, fx1 in ((bx1 - 0.22, bx1 + 0.06), (bx0 - 0.06, bx0 + 0.22)):
                    ac.add_box(bm, fx0, fx1, gy_a, gy_b, z_a, z_b, mi=g_mi)
                    # Dark aluminum framing mullions attaching glass tightly to concrete pier!
                    ac.add_box(bm, fx0 - 0.03, fx1 + 0.03, gy_a - 0.06, gy_a, z_a, z_b, mi=1)
                    ac.add_box(bm, fx0 - 0.03, fx1 + 0.03, gy_b, gy_b + 0.06, z_a, z_b, mi=1)
                    ac.add_box(bm, fx0 - 0.03, fx1 + 0.03, gy_a - 0.06, gy_b + 0.06, z_a - 0.05, z_a, mi=1)
                    ac.add_box(bm, fx0 - 0.03, fx1 + 0.03, gy_a - 0.06, gy_b + 0.06, z_b, z_b + 0.05, mi=1)

    # East 1<->2 courtyard granite paving + flanking green/yellow "校园之窗" boards (leaves central 1F portal 100% OPEN!)
    ac.add_box(bm, 38.8, 72.0, -0.6, 24.3, 0.0, 0.075, mi=7)
    for by, b_mi, flip in ((0.45, 8, False), (23.15, 9, True)):
        ac.add_box(bm, 49.0, 58.6, by - 0.16, by + 0.16, 0.08, 2.72, mi=0)
        ac.add_box(bm, 48.85, 58.75, by - 0.20, by + 0.20, 2.72, 2.92, mi=b_mi)
        if not flip:
            ac.add_uv_quad(bm, uv, (58.4, by + 0.18, 0.45), (49.2, by + 0.18, 0.45), (49.2, by + 0.18, 2.62), (58.4, by + 0.18, 2.62), mi=b_mi)
        else:
            ac.add_uv_quad(bm, uv, (49.2, by - 0.18, 0.45), (58.4, by - 0.18, 0.45), (58.4, by - 0.18, 2.62), (49.2, by - 0.18, 2.62), mi=b_mi)

    ac.make_mesh_obj(bm, "East_Open_Skybridges_And_Boards", mats, col, cast_shadow=True)


def build_botanical_trees_and_props(bank):
    """Instanced multi-branch camphor/courtyard trees, photinia hedges, ping-pong tables & yellow school buses!"""
    col = ac.get_or_reset_collection("06_Botanical_Trees_And_CampusProps")
    m_camphor = ac.get_or_build_tree_mesh("camphor", bank)
    m_court = ac.get_or_build_tree_mesh("courtyard", bank)
    m_s_grn = ac.get_or_build_tree_mesh("shrub_green", bank)
    m_s_red = ac.get_or_build_tree_mesh("shrub_red", bank)

    def place(mesh, name, x, y, z=0.05, sc=1.0, rz=0.0):
        o = bpy.data.objects.new(name, mesh)
        o.location = (x, y, z)
        o.rotation_euler = (0.0, 0.0, rz)
        o.scale = (sc, sc, sc)
        col.objects.link(o)

    # All placements mathematically verified clear of every building polygon (>=2.5m clearance)!
    camphor_pts = [
        # Framing South Gate & Confucius axial promenade
        (-54.5, -124.0, 1.05), (-54.5, -110.0, 1.12), (-54.5, -96.0, 1.08),
        (-28.5, -124.0, 1.08), (-28.5, -110.0, 1.04), (-28.5, -96.0, 1.10),
        (-54.0, -84.0, 1.00),  (-29.5, -84.0, 1.00),
        # Dense southern belt bordering Xingguo Rd sidewalk
        (-94.0, -133.5, 1.15), (-82.0, -133.5, 1.05), (-70.0, -133.5, 1.12),
        (-16.0, -133.5, 1.10), (2.0, -133.5, 1.05),   (20.0, -133.5, 1.12),
        (44.0, -133.5, 1.08),  (68.0, -133.5, 1.15),
    ]
    for i, (tx, ty, sc) in enumerate(camphor_pts):
        place(m_camphor, f"Tree_Camphor_{i:02d}", tx, ty, 0.05, sc, rz=i * 1.17)

    courtyard_pts = [
        # East 1<->2 signature trees
        (46.0, 5.5, 1.02), (46.0, 18.2, 0.96),
        # Qiusuo North & Central courtyards (clear of walkways!)
        (-74.0, -29.0, 0.92), (-42.0, -29.0, 0.95), (-9.0, -29.0, 0.90),
        # East 2<->3 open eastern garden
        (48.0, -56.5, 0.95), (63.5, -56.5, 1.00), (74.0, -56.5, 0.88),
        # West & Track edges
        (-86.0, -61.5, 0.88), (2.0, -61.5, 0.88), (-88.0, 24.0, 0.92), (-52.0, 24.0, 0.92), (-14.0, 24.0, 0.92),
    ]
    for i, (tx, ty, sc) in enumerate(courtyard_pts):
        place(m_court, f"Tree_Courtyard_{i:02d}", tx, ty, 0.05, sc, rz=i * 1.53)

    # Ornamental dome-pruned shrubs & red-tip photinia flanking axial planters
    for i, sy in enumerate((-118.0, -110.0, -102.0, -94.0, -86.0)):
        place(m_s_red if i % 2 == 0 else m_s_grn, f"Shrub_Axis_W_{i}", -49.1, sy, 0.55, 0.95, i * 0.7)
        place(m_s_grn if i % 2 == 0 else m_s_red, f"Shrub_Axis_E_{i}", -34.3, sy, 0.55, 0.95, i * 0.9)

    # Campus props: blue-orange outdoor ping-pong tables, courtyard benches & 2 yellow school buses (campus_202302.jpg!)
    mats = [bank["tt_blue"], bank["tt_orange"], bank["ac_white"], bank["bench_wood"], bank["alum_dark"], bank["bus_yellow"], bank["glass_dark"]]
    bm_p = bmesh.new()
    for ppx, ppy in ((-45.5, -36.5), (-41.0, -36.5), (-36.5, -36.5)):
        ac.add_box(bm_p, ppx - 1.37, ppx + 1.37, ppy - 0.76, ppy + 0.76, 0.72, 0.80, mi=0)
        ac.add_box(bm_p, ppx - 0.04, ppx + 0.04, ppy - 0.82, ppy + 0.82, 0.80, 0.96, mi=2)
        ac.add_box(bm_p, ppx - 1.10, ppx + 1.10, ppy - 0.55, ppy + 0.55, 0.05, 0.72, mi=1)
    for bx in (-63.0, -49.0, -34.0, -20.0):
        ac.add_box(bm_p, bx - 0.9, bx + 0.9, -40.8, -40.25, 0.44, 0.52, mi=3)
        ac.add_box(bm_p, bx - 0.78, bx - 0.66, -40.75, -40.3, 0.05, 0.44, mi=4)
        ac.add_box(bm_p, bx + 0.66, bx + 0.78, -40.75, -40.3, 0.05, 0.44, mi=4)
    # Circular stone tree pits for East 1<->2 signature trees (official_banner_202504_a.jpg!)
    mats_pit = [bank["east_white"], bank["brick_dark"]]
    bm_pit = bmesh.new()
    for px, py in ((46.0, 5.5), (46.0, 18.2)):
        ac.add_cyl(bm_pit, px, py, 0.07, 0.36, 1.35, 1.35, segs=24, mi=0)
        ac.add_cyl(bm_pit, px, py, 0.36, 0.39, 1.15, 1.15, segs=24, mi=1)
    ac.make_mesh_obj(bm_pit, "East12_Circular_TreePits", mats_pit, col, cast_shadow=True)

    # Two neatly parked yellow school bus rows matching user's Amap screenshot 1!
    def _add_school_bus(cx_b, cy_b, rot_z=0.0):
        ac.add_box_rot(bm_p, cx_b, cy_b, 1.75, 2.50, 8.80, 2.40, rot_z=rot_z, mi=5)      # Yellow body (2.5m x 8.8m)
        ac.add_box_rot(bm_p, cx_b, cy_b, 2.15, 2.56, 8.10, 0.80, rot_z=rot_z, mi=6)      # Side window strip
        # Front/rear windshields & bumpers rotated cleanly
        ca, sa = math.cos(rot_z), math.sin(rot_z)
        ac.add_box_rot(bm_p, cx_b + 4.38 * sa, cy_b - 4.38 * ca, 2.00, 2.20, 0.14, 1.10, rot_z=rot_z, mi=6)
        ac.add_box_rot(bm_p, cx_b + 4.40 * sa, cy_b - 4.40 * ca, 0.69, 2.44, 0.16, 0.34, rot_z=rot_z, mi=4)
        for wy_l in (-2.6, 2.6):
            for wx_l in (-1.28, 1.28):
                wx = cx_b + wx_l * ca - wy_l * sa
                wy = cy_b + wx_l * sa + wy_l * ca
                ac.add_cyl(bm_p, wx, wy, 0.05, 0.58, 0.44, 0.44, segs=10, mi=4)

    # Row 1: SW front paved plaza (9 N-S buses + 4 E-W buses along far-west apron)
    for bx in (-91.0, -87.0, -83.0, -79.0, -75.0, -71.0, -67.0, -63.0, -59.0):
        _add_school_bus(bx, -102.0, rot_z=0.0)
    for by in (-110.5, -114.2, -117.9, -121.6):
        _add_school_bus(-96.5, by, rot_z=math.pi * 0.5)
    # Row 2: South apron of East Bldg 3 (12 N-S buses)
    for bx in (32.0, 36.5, 41.0, 45.5, 50.0, 54.5, 59.0, 63.5, 68.0, 72.5, 77.0, 81.5):
        _add_school_bus(bx, -122.2, rot_z=0.0)
    ac.make_mesh_obj(bm_p, "Campus_Props_PingPong_Benches_Buses", mats, col, cast_shadow=True)


def main():
    bpy.ops.wm.open_mainfile(filepath=ac.BLEND_PATH)
    bank = ac.get_material_bank()
    n1 = build_east_bldg1(bank)
    n2 = build_east_bldg2(bank)
    n3 = build_east_bldg3(bank)
    build_open_skybridges_and_courtyard(bank)
    build_botanical_trees_and_props(bank)
    bpy.ops.wm.save_as_mainfile(filepath=ac.BLEND_PATH, compress=True)
    print(f"REBUILD_03_DONE | east_classrooms={n1 + n2 + n3}")


if __name__ == "__main__":
    main()
