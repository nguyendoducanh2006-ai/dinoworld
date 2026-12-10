"""Five distinct overworld multi-story/complex ruin builders for DinoWorld."""
import math

AIR = "minecraft:air"


def _set_slab(r, x, y, z, block, stype="bottom"):
    r.put(x, y, z, block, {"type": stype, "waterlogged": "false"})


def _set_stairs(r, x, y, z, block, facing, half="bottom"):
    r.put(x, y, z, block, {
        "facing": facing, "half": half, "shape": "straight", "waterlogged": "false"
    })


def _solid_column(r, x, y0, y1, z, block=None):
    for y in range(y0, y1 + 1):
        r.put(x, y, z, block or r.stone(x, y, z))


def _ensure_support(r, x, y_below, z, block=None):
    if r.cells.get((x, y_below, z), (AIR,))[0] == AIR:
        r.box(x, 0, z, x, y_below, z, block)


def _stepped_ramp(r, x0, y0, z0, length, width=3, axis="z", direction=1,
                  stair_block="stone_brick_stairs", base_block=None, rail_block=None):
    """Build a BFS-walkable staircase (dy=1 per block) with solid headroom."""
    hw = width // 2
    opp = {"z": {1: "south", -1: "north"}, "x": {1: "east", -1: "west"}}[axis][direction]
    for s in range(length):
        sy = y0 + s
        if axis == "z":
            sz = z0 + s * direction
            for u in range(-hw, hw + 1):
                r.box(x0 + u, max(0, y0 - 1), sz, x0 + u, sy, sz, base_block)
                r.clear(x0 + u, sy + 1, sz, x0 + u, sy + 4, sz)
                _set_stairs(r, x0 + u, sy, sz, stair_block, opp)
            if rail_block:
                for side in (-hw - 1, hw + 1):
                    r.box(x0 + side, max(0, y0 - 1), sz, x0 + side, sy + 1, sz, base_block)
                    r.put(x0 + side, sy + 2, sz, rail_block)
        else:
            sx = x0 + s * direction
            for u in range(-hw, hw + 1):
                r.box(sx, max(0, y0 - 1), z0 + u, sx, sy, z0 + u, base_block)
                r.clear(sx, sy + 1, z0 + u, sx, sy + 4, z0 + u)
                _set_stairs(r, sx, sy, z0 + u, stair_block, opp)
            if rail_block:
                for side in (-hw - 1, hw + 1):
                    r.box(sx, max(0, y0 - 1), z0 + side, sx, sy + 1, z0 + side, base_block)
                    r.put(sx, sy + 2, z0 + side, rail_block)


# ---------------------------------------------------------------------------
# 1. Abandoned Research Station (64x56, warm)
#    L-shaped Victorian glass-and-iron greenhouse + 1 tall round clock/chimney
#    tower + ruined stone aqueduct arcade over a botanical water pool.
# ---------------------------------------------------------------------------

def _conservatory_wing(r, x0, z0, x1, z1, base_y=3, ridge_axis="x", ridge_h=12):
    """Vaulted Victorian greenhouse wing with stone plinth, iron ribs and lime/white glass."""
    r.box(x0, 0, z0, x1, base_y - 1, z1)
    r.clear(x0, base_y, z0, x1, base_y + ridge_h + 6, z1)
    for x in range(x0, x1 + 1):
        for z in range(z0, z1 + 1):
            if (x + z) % 5 == 0:
                r.put(x, base_y - 1, z, "polished_andesite")
    # Low stone brick perimeter dwarf walls (y = base_y .. base_y + 2)
    for h in range(3):
        r.ring(x0, base_y + h, z0, x1, z1, "stone_bricks" if h < 2 else "chiseled_stone_bricks")

    span = (z1 - z0) if ridge_axis == "x" else (x1 - x0)
    half_span = span / 2.0
    mid = (z0 + z1) / 2.0 if ridge_axis == "x" else (x0 + x1) / 2.0

    # Arched glass & iron-bar greenhouse vault
    for x in range(x0, x1 + 1):
        for z in range(z0, z1 + 1):
            u = abs((z if ridge_axis == "x" else x) - mid)
            along = x if ridge_axis == "x" else z
            on_end = (x in (x0, x1)) if ridge_axis == "x" else (z in (z0, z1))
            is_rib = (along % 5 == 0) or on_end

            # Vertical glazed wall y = base_y+3 .. base_y+6 on outer edges
            if u >= half_span - 0.6:
                for y in range(base_y + 3, base_y + 7):
                    if is_rib:
                        r.put(x, y, z, "stone_bricks" if y < base_y + 6 else "chiseled_stone_bricks")
                    else:
                        b = "iron_bars" if y == base_y + 4 else ("lime_stained_glass" if (along + y) % 3 == 0 else "white_stained_glass")
                        r.put(x, y, z, b)

            # Curved barrel vault roof rising from base_y+7 to base_y+7+ridge_h
            norm = min(1.0, u / max(1.0, half_span))
            roof_y = base_y + 7 + int(round((ridge_h - 4) * math.sqrt(max(0.0, 1.0 - norm * norm))))
            if u >= half_span - 0.6 or True:
                if is_rib:
                    r.put(x, roof_y, z, "oxidized_cut_copper" if norm < 0.25 else "stone_bricks")
                    if norm < 0.9:
                        r.put(x, roof_y - 1, z, "iron_bars")
                else:
                    glass = "lime_stained_glass" if ((x + z) % 4 == 0) else "white_stained_glass"
                    r.put(x, roof_y, z, glass)
                if on_end:
                    for y in range(base_y + 3, roof_y):
                        is_arch_glass = u < half_span - 1.5 and y < roof_y - 1
                        r.put(x, y, z, ("lime_stained_glass" if (along + y) % 3 == 0 else "white_stained_glass") if (is_arch_glass and not is_rib) else ("iron_bars" if (along % 2 == 0 and y >= base_y + 6) else "stone_bricks"))

            # Raised clerestory monitor ridge along the crown
            if u <= 2.2:
                mon_y = base_y + 7 + (ridge_h - 4) + 3
                if abs(u - 2.0) < 0.7:
                    r.put(x, mon_y - 2, z, "iron_bars" if along % 2 else "lime_stained_glass")
                    r.put(x, mon_y - 1, z, "oxidized_cut_copper")
                if u <= 1.2:
                    r.put(x, mon_y, z, "oxidized_cut_copper")
                    if along % 6 == 0 and u < 0.6:
                        r.put(x, mon_y + 1, z, "lightning_rod" if False else "stone_brick_wall")


def build_research_station(r):
    """L-shaped Victorian glasshouse + 1 tall round clock/chimney tower + ruined aqueduct over pool."""
    w, d = r.width, r.depth  # 64 x 56
    r.floor(2, 2, w - 3, d - 3, y=2, clear_h=16)

    # 1. L-Shaped Greenhouse: Wing A (North, x=5..44, z=5..23) + Wing B (West, x=5..23, z=21..48)
    _conservatory_wing(r, 5, 5, 43, 23, base_y=3, ridge_axis="x", ridge_h=12)
    _conservatory_wing(r, 5, 22, 23, 47, base_y=3, ridge_axis="z", ridge_h=11)

    # Open the L-junction interior cleanly so both wings merge into one grand hall
    r.clear(6, 3, 6, 22, 16, 46)
    r.clear(6, 3, 6, 42, 16, 22)
    # Grand doorways into Wing A (South wall facing courtyard) & Wing B (East wall & South gable)
    r.clear(29, 3, 23, 33, 7, 23)
    r.clear(23, 3, 33, 23, 7, 37)
    r.clear(12, 3, 47, 16, 7, 47)
    r.clear(5, 3, 12, 5, 7, 16)

    # Restore ridge ribs cleanly above the junction
    for x in range(7, 22):
        r.put(x, 18, 14, "oxidized_cut_copper")
    for z in range(14, 24):
        r.put(14, 18, z, "oxidized_cut_copper")

    # 2. Second-story Iron-Bar & Oak Mezzanine Catwalk inside Wing A (y = 10)
    r.box(8, 9, 7, 39, 9, 11, "dark_oak_planks")
    r.box(8, 9, 11, 12, 9, 35, "dark_oak_planks")
    r.clear(8, 10, 7, 39, 13, 11)
    r.clear(8, 10, 11, 12, 13, 35)
    for x in range(13, 40):
        r.put(x, 10, 11, "iron_bars")
        if x % 6 == 0:
            r.box(x, 3, 11, x, 9, 11, "iron_bars")
            r.lantern(x, 8, 11, hanging=True)
    for z in range(12, 36):
        r.put(12, 10, z, "iron_bars")
        if z % 6 == 0:
            r.box(12, 3, z, 12, 9, z, "iron_bars")
            r.lantern(12, 8, z, hanging=True)
    r.clear(14, 10, 11, 16, 12, 11)  # landing gap
    # Staircase up from Wing A ground floor (y=3) to mezzanine (y=10)
    _stepped_ramp(r, 27, 3, 10, 7, width=3, axis="x", direction=1,
                  stair_block="dark_oak_stairs", base_block="stone_bricks", rail_block="iron_bars")
    r.box(34, 9, 8, 37, 9, 11, "dark_oak_planks")
    r.clear(34, 10, 8, 37, 13, 11)

    # 3. Botanical Planters & Research Machinery inside the L-Greenhouse
    # Raised specimen planter in Wing B with small metasequoia sapling
    r.box(15, 3, 27, 20, 3, 32, "stone_bricks")
    r.box(16, 3, 28, 19, 3, 31, "grass_block")
    r.box(17, 4, 29, 18, 10, 30, "dinoworld:metasequoia_log", {"axis": "y"})
    for dy, rad in ((8, 3), (10, 2), (12, 1)):
        for dx in range(-rad, rad + 1):
            for dz in range(-rad, rad + 1):
                if dx * dx + dz * dz <= rad * rad:
                    r.put(17 + dx, dy, 29 + dz, "dinoworld:metasequoia_leaves",
                          {"distance": "1", "persistent": "true", "waterlogged": "false"})
    # Irrigation trough & greenery along Wing B
    r.box(17, 2, 36, 19, 2, 43, "water")
    r.box(16, 3, 36, 16, 3, 43, "moss_block")
    r.put(16, 4, 38, "azalea_leaves", {"distance": "1", "persistent": "true", "waterlogged": "false"})
    r.put(16, 4, 41, "oak_leaves", {"distance": "1", "persistent": "true", "waterlogged": "false"})

    # All 4 required DinoWorld lab machines on stone lab plinths in Wing A + Paleontologist Field Desk
    machines = [
        (20, 3, 16, "dinoworld:dna_analyzer"),
        (25, 3, 16, "dinoworld:archaeology_analyzer"),
        (30, 3, 16, "dinoworld:egg_incubator"),
        (35, 3, 16, "dinoworld:food_synthesizer"),
    ]
    for mx, my, mz, mb in machines:
        r.put(mx, my, mz - 1, "polished_andesite")
        r.put(mx, my, mz, mb, {"facing": "south"})
        r.lantern(mx, my + 1, mz - 1)
    r.put(22, 3, 16, "dinoworld:paleontologist_desk", {"facing": "south"})

    # 4. ONE Tall Round Victorian Clock & Chimney Tower (at East wing end: center x=50, z=15)
    tcx, tcz = 50, 15
    for y in range(3, 38):
        rad = 5.4 if y < 14 else (4.8 if y < 26 else 4.3)
        for x in range(tcx - 6, tcx + 7):
            for z in range(tcz - 6, tcz + 7):
                dist = math.hypot(x - tcx, z - tcz)
                if dist <= rad:
                    if dist >= rad - 1.3:
                        if y in (13, 25, 36):
                            r.put(x, y, z, "chiseled_stone_bricks")
                        elif y in (8, 9, 19, 20) and (abs(x - tcx) <= 1 or abs(z - tcz) <= 1):
                            r.put(x, y, z, "white_stained_glass")
                        else:
                            r.put(x, y, z, r.stone(x, y, z))
                    else:
                        r.put(x, y, z, AIR)
        if y in (13, 25):
            for x in range(tcx - 4, tcx + 5):
                for z in range(tcz - 4, tcz + 5):
                    if math.hypot(x - tcx, z - tcz) <= rad - 1.1:
                        r.put(x, y, z, "dark_oak_planks")
    # Clock faces on all 4 cardinal sides (y = 29..34)
    for dx, dz, axis in ((0, -4, "x"), (0, 4, "x"), (-4, 0, "z"), (4, 0, "z")):
        for u in range(-2, 3):
            for v in range(-2, 3):
                if abs(u) + abs(v) <= 3:
                    cx = tcx + (u if axis == "x" else dx)
                    cz = tcz + (dz if axis == "x" else u)
                    cy = 31 + v
                    if abs(u) == 0 and abs(v) == 0:
                        r.put(cx, cy, cz, "shroomlight")
                    elif (u == 0 and v >= 0) or (v == 0 and u >= 0):
                        r.put(cx, cy, cz, "polished_andesite")
                    else:
                        r.put(cx, cy, cz, "white_concrete")
    # Conical copper spire (y = 38..49) + side industrial brick chimney flue rising to y = 51
    for dy in range(11):
        cr = max(0.5, 4.5 * (1.0 - dy / 11.0))
        for x in range(tcx - 5, tcx + 6):
            for z in range(tcz - 5, tcz + 6):
                if math.hypot(x - tcx, z - tcz) <= cr:
                    r.put(x, 38 + dy, z, "oxidized_cut_copper" if dy % 2 == 0 else "cut_copper")
    r.put(tcx, 49, tcz, "shroomlight")
    # Chimney flue attached to East side of tower
    r.box(tcx + 4, 3, tcz - 1, tcx + 6, 46, tcz + 1, "terracotta")
    r.ring(tcx + 3, 47, tcz - 2, tcx + 7, tcz + 2, "chiseled_stone_bricks")
    r.clear(tcx + 5, 45, tcz, tcx + 5, 48, tcz)
    r.put(tcx + 5, 46, tcz, "campfire", {"lit": "true", "signal_fire": "true", "waterlogged": "false", "facing": "north"})

    # Ground doorway linking Wing A & Courtyard into Clock Tower base
    r.clear(tcx - 5, 3, tcz - 1, tcx - 3, 6, tcz + 1)
    r.clear(tcx - 1, 3, tcz + 3, tcx + 1, 6, tcz + 6)
    r.clear(42, 3, 14, 46, 6, 16)

    # 5. Ruined Stone Aqueduct Arcade over Botanical Water Pool (South-East Courtyard)
    # Water basin (x=28..57, z=31..49)
    r.box(27, 1, 30, 58, 1, 50, "mossy_cobblestone")
    r.box(28, 2, 31, 57, 2, 49, "water")
    r.ring(27, 2, 30, 58, 50, "stone_bricks")
    # Flagstone walkway bridges over edges
    r.box(27, 2, 30, 58, 2, 31, "stone_bricks")
    r.box(27, 2, 49, 58, 2, 50, "stone_bricks")

    # Aqueduct arcade spanning z=38..41, x=25..59, broken at x=40..44 so water spills into pool!
    for x in range(25, 60):
        broken_gap = (40 <= x <= 44)
        if broken_gap:
            if x in (40, 44):
                r.box(x, 3, 38, x, 9, 41, "mossy_stone_bricks")
            # Cascading waterfall into pool
            r.box(41, 3, 39, 43, 12, 40, "water")
            continue
        is_pier = (x % 7 == 4)
        if is_pier:
            r.box(x - 1, 2, 38, x + 1, 11, 41, "stone_bricks")
        else:
            # Arch soffit
            dist_pier = min(abs((x - 4) % 7), 7 - abs((x - 4) % 7))
            arch_top = 8 + min(3, dist_pier)
            for y in range(arch_top, 13):
                r.box(x, y, 38, x, y, 41, "mossy_stone_bricks" if (x + y) % 5 == 0 else "stone_bricks")
        # Aqueduct water channel on top (y=13..14)
        r.put(x, 13, 38, "chiseled_stone_bricks")
        r.put(x, 13, 41, "chiseled_stone_bricks")
        r.box(x, 13, 39, x, 13, 40, "water")
        if x % 2 == 0:
            r.put(x, 14, 38, "stone_brick_wall")
            r.put(x, 14, 41, "stone_brick_wall")

    # 6. 4 Reachable Loot Chests (Wing A ground, Mezzanine y=10, Wing B, Clock Tower base)
    r.chest(18, 3, 19)
    r.chest(10, 10, 9)
    r.chest(10, 3, 38)
    r.chest(tcx, 3, tcz)


# ---------------------------------------------------------------------------
# 2. Fossil Excavation Ruins (64x64, warm)
#    Asymmetric 3-level stepped quarry pit + wooden/chain A-frame gantry crane
#    straddling giant articulated skeleton + striped wool archaeologist camp tent.
# ---------------------------------------------------------------------------

def build_fossil_excavation(r):
    """Asymmetric 3-level quarry pit + A-frame gantry crane + skeleton + striped field tent."""
    w, d = r.width, r.depth  # 64 x 64

    # Level 3 upper quarry rim at y = 11 across the footprint, then carve asymmetric terraces!
    r.floor(2, 2, w - 3, d - 3, y=11, clear_h=14)
    # Textured sedimentary rim surface (natural organic patches, no modulo striping)
    for x in range(2, w - 2):
        for z in range(2, d - 2):
            n = math.sin(x * 0.21 + 0.5) + math.cos(z * 0.19 - 0.3) + 0.5 * math.sin((x + z) * 0.15)
            b = "grass_block" if n > 0.9 else ("coarse_dirt" if n > -0.2 else ("sandstone" if n > -1.1 else "gravel"))
            r.put(x, 11, z, b)

    # Asymmetric Level 2 mid-bench (y = 7): organic stepped contour
    for x in range(10, 56):
        for z in range(16, 55):
            # Asymmetric scoop: cut deeper on South-East, preserve NW tent plateau
            edge = ((x - 35) / 23.0) ** 2 + ((z - 37) / 20.0) ** 2 + 0.14 * math.sin(x * 0.23 + z * 0.19)
            if edge <= 1.05:
                r.clear(x, 8, z, x, 13, z)
                r.put(x, 7, z, "sandstone" if (x + z) % 3 else "smooth_sandstone")
                # Exposed cliff strata along wall faces
                for y in range(8, 12):
                    if y == 9:
                        r.put(x, y, z, r.cells[(x, y, z)][0])  # air stays air
    # Apply strata bands on Level 2 cliff edges
    for x in range(9, 57):
        for z in range(15, 56):
            if r.cells.get((x, 8, z), (AIR,))[0] == AIR:
                for dx, dz in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                    if r.cells.get((x + dx, 11, z + dz), (AIR,))[0] != AIR:
                        r.put(x + dx, 9, z + dz, "terracotta")
                        r.put(x + dx, 10, z + dz, "sandstone")

    # Asymmetric Level 1 deep fossil pit (y = 2 floor, walkable at y = 3)
    for x in range(16, 51):
        for z in range(21, 50):
            edge = ((x - 34) / 18.0) ** 2 + ((z - 36) / 14.5) ** 2 + 0.12 * math.cos(x * 0.29 - z * 0.21)
            if edge <= 0.98:
                r.clear(x, 3, z, x, 9, z)
                b = "coarse_dirt" if (x * 3 + z * 5) % 7 < 3 else ("sandstone" if (x + z) % 4 else "stone")
                r.put(x, 2, z, b)
                if (x + z) % 17 == 0 and edge > 0.45:
                    r.put(x, 2, z, "dinoworld:mesozoic_fossil_ore")

    # Embedded Mesozoic Fossil Ore veins along the quarry cut walls
    for fx, fy, fz in ((19, 4, 29), (25, 3, 23), (38, 4, 22), (46, 5, 34), (42, 3, 47), (27, 4, 46)):
        r.box(fx, fy, fz, fx + 1, fy + 1, fz + 1, "dinoworld:mesozoic_fossil_ore")

    # Walkable Quarry Stairs connecting Rim (y=11) -> Mid-Bench (y=7) -> Deep Pit (y=2)
    # East Rim -> Mid-Bench: x=54..50 going West at z=34..36 (y=11 down to y=7)
    _stepped_ramp(r, 54, 8, 35, 4, width=3, axis="x", direction=-1,
                  stair_block="spruce_stairs", base_block="spruce_planks", rail_block="spruce_fence")
    r.clear(49, 8, 33, 55, 13, 37)
    for s in range(4):
        sy = 11 - s
        sx = 54 - s
        r.box(sx, 7, 34, sx, sy, 36, "spruce_planks")
        r.clear(sx, sy + 1, 34, sx, sy + 5, 36)
        _set_stairs(r, sx, sy, 34, "spruce_stairs", "east")
        _set_stairs(r, sx, sy, 35, "spruce_stairs", "east")
        _set_stairs(r, sx, sy, 36, "spruce_stairs", "east")
    # Ensure solid landing at x=50, y=7, z=34..36
    r.box(48, 7, 34, 50, 7, 36, "spruce_planks")
    r.clear(48, 8, 34, 50, 12, 36)

    # South-East Mid-Bench (y=7) -> Deep Pit (y=2): z=48..44 going North at x=42..44 (clear of gantry at x=37)
    for s in range(5):
        sy = 7 - s
        sz = 49 - s
        r.box(42, 2, sz, 44, sy, sz, "spruce_planks")
        r.clear(42, sy + 1, sz, 44, sy + 5, sz)
        for ux in (42, 43, 44):
            _set_stairs(r, ux, sy, sz, "spruce_stairs", "south")
    r.box(42, 2, 43, 44, 2, 44, "spruce_planks")
    r.clear(42, 3, 43, 44, 8, 44)
    # Clear path from East stairs (x=50,z=35) along Mid-Bench to South-East stairs (x=43,z=50)
    for z in range(35, 51):
        r.box(48, 7, z, 50, 7, z, "spruce_planks")
        r.clear(48, 8, z, 50, 11, z)
    for x in range(42, 50):
        r.box(x, 7, 50, x, 7, 51, "spruce_planks")
        r.clear(x, 8, 50, x, 11, 51)

    # North-West Rim -> Mid-Bench stair (so tent camp is directly connected to the pit!)
    for s in range(4):
        sy = 11 - s
        sz = 16 + s
        r.box(21, 7, sz, 23, sy, sz, "spruce_planks")
        r.clear(21, sy + 1, sz, 23, sy + 5, sz)
        for ux in (21, 22, 23):
            _set_stairs(r, ux, sy, sz, "spruce_stairs", "north")
    r.box(21, 7, 20, 23, 7, 22, "spruce_planks")
    r.clear(21, 8, 20, 23, 12, 22)

    # 2. Giant Articulated Bone Skeleton in the Deep Pit (x=20..46, z=28..40, y=3..9)
    # Spine sweeping gently in an S-curve
    for i, x in enumerate(range(22, 46)):
        cz = 34 + int(round(1.8 * math.sin(i * 0.25)))
        cy = 4 + (1 if 5 <= i <= 14 else 0)
        r.put(x, cy, cz, "bone_block", {"axis": "x"})
        if x % 3 == 0 and 24 <= x <= 38:
            # Sweeping ribcage
            for side in (-1, 1):
                for k in range(1, 6):
                    ry = cy + (1 if k <= 2 else (2 if k == 3 else (1 if k == 4 else 0)))
                    r.put(x, ry, cz + side * k, "bone_block", {"axis": "z"})
                r.put(x, cy + 3, cz + side * 2, "bone_block", {"axis": "y"})
    # Massive T-Rex / Sauropod Skull at West end (x=19..23, z=32..36, y=3..7)
    r.box(19, 3, 32, 23, 6, 36, "bone_block", {"axis": "x"})
    r.clear(19, 4, 33, 21, 4, 35)  # gaping jaw
    r.put(20, 5, 32, AIR)           # eye socket
    r.put(20, 5, 36, AIR)
    r.put(21, 7, 33, "bone_block", {"axis": "y"})
    r.put(21, 7, 35, "bone_block", {"axis": "y"})
    # Hind pelvis & femur struts (x=39..41)
    for side in (-1, 1):
        r.box(39, 3, 34 + side * 2, 40, 5, 34 + side * 4, "bone_block", {"axis": "y"})

    # 3. Wooden & Chain A-Frame Gantry Crane Straddling the Skeleton
    # Two straddling A-frames at x=31 and x=37, legs anchored on North (z=18) & South (z=50) mid-benches (y=8..26)
    for gx in (31, 37):
        for t in range(19):
            ly = 8 + t
            lz_n = 18 + int(round(t * 15.0 / 18.0))
            lz_s = 50 - int(round(t * 15.0 / 18.0))
            r.put(gx, ly, lz_n, "stripped_spruce_log", {"axis": "y"})
            r.put(gx, ly, lz_s, "stripped_spruce_log", {"axis": "y"})
            if t % 4 == 2:
                # Cross-brace between legs
                for bz in range(lz_n, lz_s + 1):
                    if t >= 12:
                        r.put(gx, ly, bz, "spruce_fence")
        r.box(gx, 8, 18, gx, 9, 18, "stone_bricks")
        r.box(gx, 8, 50, gx, 9, 50, "stone_bricks")
    # Overhead gantry bridge beam spanning across x=22..44 at y=26..27, z=33..35
    r.box(22, 26, 33, 44, 27, 35, "dark_oak_planks")
    r.box(22, 27, 34, 44, 27, 34, "iron_block")
    # Trolley & hanging chains lifting a fossil crate above the ribcage
    r.box(33, 25, 33, 35, 28, 35, "polished_andesite")
    for cx, cz in ((33, 33), (35, 35)):
        for cy in range(13, 25):
            r.put(cx, cy, cz, "chain", {"axis": "y"})
    r.box(32, 11, 33, 36, 13, 35, "oak_planks")
    r.put(34, 14, 34, "bone_block", {"axis": "y"})
    r.lantern(31, 25, 34, hanging=True)
    r.lantern(37, 25, 34, hanging=True)

    # 4. Striped Wool & Spruce-Fence Archaeologist Field Camp Tent on NW Upper Rim (x=6..19, z=5..16, y=12)
    tx0, tz0, tx1, tz1 = 6, 5, 19, 15
    r.box(tx0, 11, tz0, tx1, 11, tz1, "spruce_planks")
    r.clear(tx0, 12, tz0, tx1, 20, tz1)
    # Spruce fence corner posts & ridge pole
    for px in (tx0, tx1):
        for pz in (tz0, tz1):
            r.box(px, 12, pz, px, 15, pz, "spruce_fence")
    r.box(tx0, 18, 10, tx1, 18, 10, "stripped_spruce_log", {"axis": "x"})
    # Pitched striped canvas tent roof (white_wool + orange_wool stripes)
    for x in range(tx0, tx1 + 1):
        stripe = "orange_wool" if (x // 2) % 2 == 0 else "white_wool"
        for step in range(6):
            ry = 14 + step
            r.put(x, ry, tz0 + step, stripe)
            r.put(x, ry, tz1 - step, stripe)
        # Side canvas curtains on North & West walls
        for y in range(12, 15):
            r.put(x, y, tz0, stripe)
    for z in range(tz0 + 1, tz1):
        stripe = "orange_wool" if (z // 2) % 2 == 0 else "white_wool"
        for y in range(12, 14):
            r.put(tx0, y, z, stripe)
    # Tent interior camp gear + outside campfire + paleontologist desk & wild nest
    r.put(8, 12, 7, "crafting_table")
    r.put(9, 12, 7, "bookshelf")
    r.put(10, 12, 7, "dinoworld:paleontologist_desk", {"facing": "south"})
    r.put(11, 12, 7, "lectern", {"facing": "south", "has_book": "false", "powered": "false"})
    r.put(15, 12, 7, "barrel", {"facing": "up", "open": "false"})
    r.put(17, 12, 13, "lantern", {"hanging": "false", "waterlogged": "false"})
    r.put(22, 12, 11, "campfire", {"lit": "true", "signal_fire": "false", "waterlogged": "false", "facing": "north"})
    r.box(24, 12, 10, 25, 12, 11, "hay_block")
    r.put(26, 12, 10, "dinoworld:wild_dino_nest", {"harvested": "false"})

    # 5. 2 Reachable Loot Chests (one in field tent on upper rim, one beside skull in deep pit)
    r.chest(13, 12, 7)
    r.chest(25, 3, 39)


# ---------------------------------------------------------------------------
# 3. Ancient Amber Ziggurat (72x72, warm)
#    Maya/Angkor stepped pyramid + 4 grand snake-balustrade staircases +
#    golden amber waterfalls down 2 terraces + open sunlit colonnade + crypts.
# ---------------------------------------------------------------------------

def build_amber_ziggurat(r):
    """Stepped Maya/Angkor ziggurat with amber waterfalls, snake stairs, open altar & crypts."""
    w, d = r.width, r.depth  # 72 x 72
    cx, cz = w // 2, d // 2  # 36, 36
    r.floor(2, 2, w - 3, d - 3, y=2, clear_h=16)

    # 1. 6 Monumental Stepped Pyramid Tiers rising from y=3 to y=26
    for tier in range(6):
        ins = 6 + tier * 4  # 6, 10, 14, 18, 22, 26 -> top platform x=26..45, z=26..45
        y0 = 3 + tier * 4
        y1 = y0 + 3
        r.box(ins, y0, ins, w - 1 - ins, y1, d - 1 - ins)
        r.ring(ins, y1, ins, w - 1 - ins, d - 1 - ins, "chiseled_stone_bricks")
        r.ring(ins, y0 + 1, ins, w - 1 - ins, d - 1 - ins, "sandstone")
        # Clear air directly above each setback terrace
        if tier > 0:
            prev_ins = 6 + (tier - 1) * 4
            r.clear(prev_ins, y0, prev_ins, ins - 1, y0 + 5, d - 1 - prev_ins)
            r.clear(w - ins, y0, prev_ins, w - 1 - prev_ins, y0 + 5, d - 1 - prev_ins)
            r.clear(ins, y0, prev_ins, w - 1 - ins, y0 + 5, ins - 1)
            r.clear(ins, y0, d - ins, w - 1 - ins, y0 + 5, d - 1 - prev_ins)
    r.clear(24, 27, 24, 47, 45, 47)

    # 2. Accessible Lower Cross-Shaped Crypts beneath the pyramid (y=3..7)
    # North-South & East-West crypt halls + flanking entrances beside North/South stairs
    r.clear(cx - 10, 3, 5, cx - 5, 7, 24)
    r.clear(cx + 5, 3, 5, cx + 10, 7, 24)
    r.clear(cx - 12, 3, 18, cx + 12, 7, 23)  # North crypt gallery
    r.clear(18, 3, cz - 10, 23, 7, cz + 10)  # West crypt gallery
    r.clear(48, 3, cz - 10, 53, 7, cz + 10)  # East crypt gallery
    r.clear(18, 3, 18, 23, 7, 23)            # NW junction
    r.clear(48, 3, 18, 53, 7, 23)            # NE junction
    # Crypt arches, chiseled pillars & lantern niches
    for px in (cx - 10, cx - 5, cx + 5, cx + 10):
        r.put(px, 6, 7, "chiseled_stone_bricks")
        r.lantern(px, 5, 6)
    for lx, lz in ((20, 20), (51, 20), (20, 36), (51, 36), (cx, 20)):
        r.put(lx, 3, lz, "chiseled_stone_bricks")
        r.lantern(lx, 4, lz)

    # 3. 4 Grand Staircases with Carved Stone Snake Balustrades (N, S, E, W)
    # Stairs rise smoothly from y=3 at outer base (offset 30..31 from center) to y=27 at summit edge (offset 10)
    def build_snake_stair(axis, sign):
        for s in range(25):
            sy = 3 + s
            dist_from_edge = 5 + s  # 5..29 -> stops right on top terrace (26..45)
            coord = dist_from_edge if sign == 1 else (w - 1 - dist_from_edge)
            opp = {"z": {1: "north", -1: "south"}, "x": {1: "west", -1: "east"}}[axis][sign]
            for u in range(-2, 3):
                sx = (cx + u) if axis == "z" else coord
                sz = coord if axis == "z" else (cz + u)
                r.box(sx, 2, sz, sx, sy, sz)
                r.clear(sx, sy + 1, sz, sx, sy + 5, sz)
                _set_stairs(r, sx, sy, sz, "stone_brick_stairs", opp)
            # Carved stone snake balustrades on u = -3 and +3
            for side in (-3, 3):
                bx = (cx + side) if axis == "z" else coord
                bz = coord if axis == "z" else (cz + side)
                r.box(bx, 2, bz, bx, sy + 1, bz, "mossy_stone_bricks" if s % 3 == 0 else "chiseled_stone_bricks")
                if s % 2 == 0:
                    r.put(bx, sy + 2, bz, "stone_brick_wall")
            # Carved serpent head at the foot of each balustrade (s == 0..2)
            if s == 0:
                for side in (-3, 3):
                    hx = (cx + side) if axis == "z" else (coord - sign)
                    hz = (coord - sign) if axis == "z" else (cz + side)
                    r.box(hx, 3, hz, hx, 5, hz, "chiseled_stone_bricks")
                    r.put(hx, 4, hz, "shroomlight")  # glowing serpent eye
                    fx = (cx + side) if axis == "z" else (coord - 2 * sign)
                    fz = (coord - 2 * sign) if axis == "z" else (cz + side)
                    r.put(fx, 3, fz, "bone_block", {"axis": "y"})
                    r.put(fx, 5, fz, "chiseled_stone_bricks")

    build_snake_stair("z", 1)
    build_snake_stair("z", -1)
    build_snake_stair("x", 1)
    build_snake_stair("x", -1)

    # 4. Flowing Golden Amber Waterfalls down TWO Terraces (East-SE & South-SE faces, clearly exterior!)
    #    Tier 3 outer edge is ins=18 -> w-1-18 = 53 (top y=18), Tier 2 is 57 (y=14), Tier 1 is 61 (y=10), Tier 0 is 65 (y=6)
    def amber_waterfall(axis_flow, fixed_coord):
        # Cascade visibly down outer faces of Tiers 3, 2, 1, 0 (y=19 -> y=3)
        for step in range(4):
            y_top = 19 - step * 4
            y_bot = 15 - step * 4
            outer = 54 + step * 4  # 54, 58, 62, 66 — strictly OUTSIDE the stone tier faces!
            for y in range(y_bot, y_top + 1):
                for u in range(-2, 3):
                    px = outer if axis_flow == "x" else (fixed_coord + u)
                    pz = (fixed_coord + u) if axis_flow == "x" else outer
                    if abs(u) <= 1 and (y + abs(u)) % 2 == 0:
                        r.put(px, y, pz, "shroomlight")
                    elif abs(u) <= 1:
                        r.put(px, y, pz, "honey_block")
                    else:
                        r.put(px, y, pz, "orange_stained_glass")
            # Horizontal glowing amber stream across the terrace step below
            if step < 3:
                for d_out in range(4):
                    for u in range(-2, 3):
                        px = (outer + d_out) if axis_flow == "x" else (fixed_coord + u)
                        pz = (fixed_coord + u) if axis_flow == "x" else (outer + d_out)
                        r.put(px, y_bot, pz, "shroomlight" if u == 0 else ("honey_block" if abs(u) == 1 else "orange_stained_glass"))
        # Carved spout mouth at Tier 3 crest (outer - 1 = 53, y=19..20)
        for u in range(-2, 3):
            px = 53 if axis_flow == "x" else (fixed_coord + u)
            pz = (fixed_coord + u) if axis_flow == "x" else 53
            r.put(px, 19, pz, "honey_block" if abs(u) <= 1 else "chiseled_stone_bricks")
            r.put(px, 20, pz, "shroomlight" if u == 0 else "chiseled_stone_bricks")

    amber_waterfall("x", 48)  # East-South-East cascade (x=53..66, z=46..50)
    amber_waterfall("z", 48)  # South-East-South cascade (x=46..50, z=53..66)
    # Base amber catch-pool basins at y=2..3
    r.box(63, 2, 44, 68, 2, 52, "honey_block")
    r.box(64, 2, 45, 67, 2, 51, "shroomlight")
    r.box(44, 2, 63, 52, 2, 68, "honey_block")
    r.box(45, 2, 64, 51, 2, 67, "shroomlight")

    # 5. Open Sunlit Altar Colonnade on Summit (y = 27..41) — NO boxy enclosed room!
    # 12 tall carved sandstone & stone-brick columns ringing the sunlit plaza (28..43)
    col_coords = [
        (28, 28), (33, 28), (38, 28), (43, 28),
        (28, 43), (33, 43), (38, 43), (43, 43),
        (28, 33), (28, 38), (43, 33), (43, 38),
    ]
    for px, pz in col_coords:
        r.box(px, 27, pz, px, 27, pz, "chiseled_stone_bricks")
        for py in range(28, 36):
            r.put(px, py, pz, "smooth_sandstone" if py % 3 else "chiseled_stone_bricks")
        r.put(px, 36, pz, "chiseled_stone_bricks")
    # Open-sky lintel beam frame (center stays completely open to sunlight!)
    r.ring(28, 37, 28, 43, 43, "sandstone")
    r.ring(27, 38, 27, 44, 44, "chiseled_stone_bricks")
    # Ruined broken lintel gaps on South-West corner & corner acroteria finials
    r.clear(28, 37, 40, 31, 38, 44)
    for px, pz in ((28, 28), (43, 28), (28, 43), (43, 43)):
        r.put(px, 39, pz, "honey_block")
        r.put(px, 40, pz, "shroomlight")
    # Central Sunlit Amber Altar (cx=36, cz=36, y=27..35)
    r.box(cx - 2, 27, cz - 2, cx + 2, 28, cz + 2, "smooth_sandstone")
    r.box(cx - 1, 29, cz - 1, cx + 1, 29, cz + 1, "chiseled_stone_bricks")
    r.box(cx - 1, 31, cz - 1, cx + 1, 33, cz + 1, "orange_stained_glass")
    r.put(cx, 32, cz, "shroomlight")
    r.put(cx, 34, cz, "honey_block")
    r.put(cx, 30, cz, "honey_block")

    # 6. Jungle Canopy Framing at Base Corners + 3 Reachable Chests (2 crypts + 1 altar)
    r.tree(7, 3, 7, 15)
    r.tree(w - 11, 3, d - 11, 15)
    r.chest(19, 3, 20)    # West crypt
    r.chest(52, 3, 20)    # East crypt
    r.chest(cx - 4, 27, cz)  # Sunlit summit altar colonnade
    r.put(cx - 3, 27, cz + 2, "dinoworld:ancient_trap_plate")
    r.put(cx + 3, 27, cz - 2, "dinoworld:ancient_trap_plate")
    r.put(22, 3, 22, "dinoworld:ancient_trap_plate")


# ---------------------------------------------------------------------------
# 4. Ruined Aviary Biodome (64x64, warm)
#    Geodesic hemispherical dome of oxidized_cut_copper / cut_copper ribs +
#    translucent glass panels enclosing a massive metasequoia + spiral walkway.
#    NO square corner towers!
# ---------------------------------------------------------------------------

def build_aviary_biodome(r):
    """Geodesic copper-ribbed hemispherical biodome + giant metasequoia + spiral sky-walkway."""
    w, d = r.width, r.depth  # 64 x 64
    cx, cz = w // 2, d // 2  # 32, 32
    r.floor(2, 2, w - 3, d - 3, y=2, clear_h=12)

    # Circular mossy sanctuary floor & stone foundation ring (radius 25)
    R = 25.0
    for x in range(w):
        for z in range(d):
            dist = math.hypot(x - cx, z - cz)
            if dist <= R + 1.5:
                r.box(x, 0, z, x, 2, z, "moss_block" if (dist < R - 2 and (x * 5 + z * 3) % 7 < 3) else r.stone(x, 2, z))
                if abs(dist - R) <= 1.2:
                    r.put(x, 2, z, "oxidized_cut_copper")
                    r.put(x, 3, z, "chiseled_stone_bricks")

    # 1. Geodesic Hemispherical Dome (base y=3, apex y=38, radius R=25)
    #    12 meridional ribs + 4 latitude rings + diagonal geodesic bracing
    dome_h = 34.0
    for x in range(4, w - 4):
        for z in range(4, d - 4):
            dx, dz = x - cx, z - cz
            dist = math.hypot(dx, dz)
            if dist > R + 0.6:
                continue
            ang = math.atan2(dz, dx)
            # Ruined breach on North-East upper quadrant so sky & branches break through!
            breach = (0.2 < ang < 1.15 and 9.0 < dist < 19.0)
            # Wide ground arch openings at South (z > cz) & North (z < cz)
            door_gap = (abs(dx) <= 4 and dist >= R - 2.0)

            y_surf = 3 + int(round(dome_h * math.sqrt(max(0.0, 1.0 - (dist / R) ** 2))))
            for y in range(3, y_surf + 1):
                # Shell condition: distance in 3D sphere metric
                r3d = math.hypot(dist, (y - 3) * (R / dome_h))
                if R - 1.1 <= r3d <= R + 0.5:
                    if door_gap and y <= 10:
                        continue
                    if breach and (y + int(dist)) % 3 != 0:
                        continue
                    # Geodesic rib network: 12 meridians, 4 latitude belts, diagonal spirals
                    meridian = abs(math.sin(ang * 6.0)) < 0.16
                    latitude = y in (4, 11, 19, 27, 33)
                    diag = abs(math.sin(ang * 3.0 + y * 0.25)) < 0.13
                    if meridian or latitude:
                        b = "oxidized_cut_copper" if (y + int(dist)) % 2 == 0 else "cut_copper"
                    elif diag:
                        b = "cut_copper"
                    elif y <= 6:
                        b = "stone_bricks"
                    else:
                        b = "light_blue_stained_glass" if (x + y + z) % 5 == 0 else "glass"
                    r.put(x, y, z, b)

    # Top oculus copper cupola lantern ring at apex (y = 36..41)
    r.ring(cx - 3, 37, cz - 3, cx + 3, cz + 3, "oxidized_cut_copper")
    r.ring(cx - 2, 38, cz - 2, cx + 2, cz + 2, "cut_copper")
    r.box(cx - 1, 39, cz - 1, cx + 1, 39, cz + 1, "shroomlight")
    r.put(cx, 40, cz, "oxidized_cut_copper")

    # 2. Massive Central Metasequoia Perch Tree (y = 3..35) with flaring roots & layered canopy
    for y in range(3, 33):
        tr = 2 if y < 10 else 1
        for dx in range(-1, tr):
            for dz in range(-1, tr):
                r.put(cx + dx, y, cz + dz, "dinoworld:metasequoia_log", {"axis": "y"})
    # Buttress roots reaching outward
    for dx, dz in ((1, 0), (-1, 0), (0, 1), (0, -1), (1, 1), (-1, -1)):
        for s in range(1, 6):
            ry = 3 + max(0, 4 - s)
            r.box(cx + dx * s, 3, cz + dz * s, cx + dx * s, ry, cz + dz * s, "dinoworld:metasequoia_log", {"axis": "y"})
    # Sweeping upper limbs & canopy clusters (keeping walkway at r=8..13 clear!)
    for ly, lrad in ((26, 11), (29, 9), (32, 7), (35, 4)):
        for dx in range(-lrad, lrad + 1):
            for dz in range(-lrad, lrad + 1):
                if dx * dx + dz * dz <= lrad * lrad and (dx + dz + ly) % 5 != 0:
                    r.put(cx + dx, ly, cz + dz, "dinoworld:metasequoia_leaves",
                          {"distance": "1", "persistent": "true", "waterlogged": "false"})
    # Major branches out into canopy & through NE breach
    for b_ang, by in ((0.4, 24), (2.1, 22), (3.8, 25), (5.2, 23)):
        for s in range(2, 13):
            bx = cx + int(round(math.cos(b_ang) * s))
            bz = cz + int(round(math.sin(b_ang) * s))
            r.put(bx, by + s // 4, bz, "dinoworld:metasequoia_log", {"axis": "x"})

    # 3. Interior Spiral Sky-Walkway & Two Perch Rings (strictly 4-connected walkable!)
    #    Turn 1: rad=8.5, y=2..14 (non-overlapping with Perch Ring 1 at rad=11.5..15.5)
    #    Perch Ring 1: rad=11.5..15.5 at y=14 (bridged cleanly at ang=0)
    #    Turn 2: rad=12.5, y=14..23 rising above Perch Ring 1 (ang=0.5*pi..2.0*pi)
    #    Perch Ring 2: rad=6.0..10.0 at y=23 (bridged cleanly at ang=2.0*pi)
    def carve_spiral(n_steps, ang0, ang1, rad, y0, y1):
        for i in range(n_steps + 1):
            t = i / n_steps
            ang = ang0 + t * (ang1 - ang0)
            sy = int(round(y0 + t * (y1 - y0)))
            px_c = cx + math.cos(ang) * rad
            pz_c = cz + math.sin(ang) * rad
            for dx in range(-2, 3):
                for dz in range(-2, 3):
                    px = int(round(px_c)) + dx
                    pz = int(round(pz_c)) + dz
                    if math.hypot(px - px_c, pz - pz_c) <= 1.7:
                        r.put(px, sy, pz, "spruce_planks")
                        r.clear(px, sy + 1, pz, px, sy + 4, pz)
            # Copper support bracket every ~18 steps (only once clear above starting deck)
            if i % 18 == 0 and sy >= y0 + 4:
                sx, sz = int(round(px_c)), int(round(pz_c))
                r.put(sx, sy - 1, sz, "cut_copper")
                r.lantern(sx, sy + 3, sz, hanging=True)

    # Entry causeway on ground connecting South entrance (z=57) to spiral start (ang=0 at cx+8.5, cz)
    r.box(cx - 2, 2, cz + 8, cx + 2, 2, d - 3, "stone_bricks")
    r.clear(cx - 2, 3, cz + 8, cx + 2, 7, d - 3)
    for x in range(cx - 11, cx + 12):
        for z in range(cz - 11, cz + 12):
            if 7.5 <= math.hypot(x - cx, z - cz) <= 10.5:
                r.put(x, 2, z, "spruce_planks" if (x + z) % 2 else "stone_bricks")
                r.clear(x, 3, z, x, 6, z)

    # Spiral Turn 1: rad = 8.5, ang = 0 -> 2*pi, y = 2 -> 14
    carve_spiral(240, 0.0, 2.0 * math.pi, 8.5, 2, 14)

    # Perch Ring 1 at y = 14 (radius 11.5..15.5) + bridge from Turn 1 end at ang=2*pi (East)
    for x in range(cx - 16, cx + 17):
        for z in range(cz - 16, cz + 17):
            dist = math.hypot(x - cx, z - cz)
            if 11.5 <= dist <= 15.5:
                r.put(x, 14, z, "spruce_planks" if dist < 14.5 else "cut_copper")
                r.clear(x, 15, z, x, 18, z)
                if dist >= 14.7 and (x + z) % 3 == 0:
                    r.put(x, 15, z, "spruce_fence")
    r.box(cx + 8, 14, cz - 2, cx + 13, 14, cz + 2, "spruce_planks")
    r.clear(cx + 8, 15, cz - 2, cx + 13, 18, cz + 2)
    r.box(cx - 15, 15, cz + 2, cx - 13, 15, cz + 4, "hay_block")

    # Spiral Turn 2: rad = 12.5, ang = 0.5*pi (South) -> 2.0*pi (East), y = 14 -> 23
    carve_spiral(220, 0.5 * math.pi, 2.0 * math.pi, 12.5, 14, 23)

    # Perch Ring 2 at y = 23 (radius 6.0..10.0) + bridge from Turn 2 end at ang=2*pi (East)
    for x in range(cx - 11, cx + 12):
        for z in range(cz - 11, cz + 12):
            dist = math.hypot(x - cx, z - cz)
            if 6.0 <= dist <= 10.0:
                r.put(x, 23, z, "spruce_planks" if dist < 9.3 else "oxidized_cut_copper")
                r.clear(x, 24, z, x, 27, z)
                if dist >= 9.3 and (x + z) % 3 == 0:
                    r.put(x, 24, z, "spruce_fence")
    r.box(cx + 7, 23, cz - 2, cx + 14, 23, cz + 2, "spruce_planks")
    r.clear(cx + 7, 24, cz - 2, cx + 14, 27, cz + 2)
    r.box(cx - 9, 24, cz - 1, cx - 7, 24, cz + 1, "hay_block")

    # 4. Required Incubator + 4 Reachable Chests (2 ground, 1 Perch Ring 1, 1 Perch Ring 2)
    r.put(cx - 5, 3, cz + 16, "dinoworld:egg_incubator", {"facing": "south"})
    r.lantern(cx - 5, 4, cz + 15)
    r.chest(cx - 8, 3, cz + 15)   # Ground West alcove
    r.chest(cx + 8, 3, cz + 15)   # Ground East alcove
    r.chest(cx - 13, 15, cz)      # Perch Ring 1 (y=15 on y=14 deck)
    r.chest(cx + 8, 24, cz)       # Perch Ring 2 (y=24 on y=23 deck)
    r.put(cx - 14, 15, cz + 3, "dinoworld:wild_dino_nest", {"harvested": "false"})
    r.put(cx - 8, 24, cz, "dinoworld:wild_dino_nest", {"harvested": "false"})


# ---------------------------------------------------------------------------
# 5. Jurassic Gate Outpost (72x48, warm)
#    Egyptian/Jurassic battered megalithic pylons (trapezoidal tapering
#    towers tilted inward with height, sandstone/stone contrast, flaming
#    brazier bowls on top) flanking an arched gate + elevated barbican.
# ---------------------------------------------------------------------------

def build_jurassic_gate(r):
    """Twin battered trapezoidal megalithic pylons + flaming braziers + giant arch & barbican."""
    w, d = r.width, r.depth  # 72 x 48
    cx, cz = w // 2, d // 2  # 36, 24
    r.floor(2, 2, w - 3, d - 3, y=2, clear_h=14)

    # Flagged basalt/sandstone/stone approach road straight through the central gate
    for z in range(2, d - 2):
        for x in range(cx - 5, cx + 6):
            b = "chiseled_stone_bricks" if abs(x - cx) == 5 else ("polished_andesite" if (x + z) % 4 == 0 else "smooth_stone")
            r.put(x, 2, z, b)

    # 1. Twin Battered Trapezoidal Megalithic Pylons (West & East)
    #    Base footprint: 18 wide x 20 deep, tapering inward every 5 vertical blocks to y = 35!
    def build_battered_pylon(px_center, pz_center):
        base_hw, base_hd = 9, 10
        top_y = 35
        for y in range(3, top_y + 1):
            inset = (y - 3) // 6  # steps inward 0..5 blocks -> smooth trapezoidal batter!
            hw = base_hw - inset
            hd = base_hd - inset
            x0, x1 = px_center - hw, px_center + hw
            z0, z1 = pz_center - hd, pz_center + hd

            is_band = (y in (3, 4, 15, 27, 34, 35))
            for x in range(x0, x1 + 1):
                for z in range(z0, z1 + 1):
                    on_edge = (x in (x0, x1)) or (z in (z0, z1))
                    if on_edge:
                        # Recessed Egyptian/Jurassic vertical pilasters on corners & mid-faces
                        on_corner = (abs(x - px_center) >= hw - 1) and (abs(z - pz_center) >= hd - 1)
                        if is_band or on_corner:
                            b = "chiseled_stone_bricks" if y in (3, 15, 27, 35) else "stone_bricks"
                        elif (x == px_center or z == pz_center) and (y % 4 == 0):
                            b = "chiseled_sandstone"
                        elif y in (20, 21) and (abs(x - px_center) <= 1 or abs(z - pz_center) <= 1):
                            b = "red_sandstone"
                        else:
                            b = "smooth_sandstone" if (x + y + z) % 3 else "sandstone"
                        r.put(x, y, z, b)
                    elif y in (3, 21, 34, 35):
                        r.put(x, y, z, "stone_bricks" if y == 3 else "smooth_sandstone")
                    else:
                        r.put(x, y, z, AIR)

        # Cavetto projecting cornice crown at y = 35..36
        top_ins = (top_y - 3) // 6
        r.ring(px_center - (base_hw - top_ins) - 1, 35, pz_center - (base_hd - top_ins) - 1,
               px_center + (base_hw - top_ins) + 1, pz_center + (base_hd - top_ins) + 1, "chiseled_stone_bricks")

        # Two Flaming Megalithic Brazier Bowls atop each Pylon (North & South crest, y=36..41)
        for bz_off in (-3, 3):
            bz = pz_center + bz_off
            r.box(px_center - 2, 36, bz - 2, px_center + 2, 36, bz + 2, "chiseled_stone_bricks")
            r.ring(px_center - 2, 37, bz - 2, px_center + 2, bz + 2, "red_sandstone")
            r.box(px_center - 1, 37, bz - 1, px_center + 1, 37, bz + 1, "netherrack")
            r.box(px_center - 1, 38, bz - 1, px_center + 1, 38, bz + 1, "campfire",
                  {"lit": "true", "signal_fire": "true", "waterlogged": "false", "facing": "north"})
            r.put(px_center, 37, bz, "magma_block")
            r.put(px_center, 38, bz, "shroomlight")

        # Ground chamber doorways facing the inner courtyard road & North approach
        r.clear(px_center - 2, 3, pz_center - base_hd, px_center + 2, 7, pz_center - base_hd + 2)
        r.clear(px_center - 2, 3, pz_center + base_hd - 2, px_center + 2, 7, pz_center + base_hd)
        r.lantern(px_center - 2, 6, pz_center - base_hd - 1)
        r.lantern(px_center + 2, 6, pz_center - base_hd - 1)

    build_battered_pylon(17, cz)
    build_battered_pylon(55, cz)

    # 2. Monumental Arched Gatehouse & Elevated Barbican Walkway between Pylons (x=25..47, z=18..30)
    #    Thick stone arch rising to y = 20, barbican parapet deck at y = 22..26
    for x in range(25, 48):
        dx = abs(x - cx)
        arch_h = 17 - int((dx * dx) * 0.08)  # wide grand parabolic arch opening!
        for z in range(19, 30):
            for y in range(3, 23):
                if dx >= 7 or y >= arch_h:
                    if z in (19, 29) and y == arch_h:
                        r.put(x, y, z, "chiseled_stone_bricks")
                    elif z in (19, 29) and (y % 5 == 0):
                        r.put(x, y, z, "chiseled_sandstone")
                    elif y == 22:
                        r.put(x, y, z, "stone_bricks")
                    else:
                        r.put(x, y, z, "sandstone" if (x + y + z) % 3 else "smooth_sandstone")
                else:
                    r.put(x, y, z, AIR)
        # Hanging iron-bar portcullis teeth at the crown of the gate
        if dx < 6 and x % 2 == 0:
            for y in range(arch_h - 3, arch_h):
                r.put(x, y, 24, "iron_bars")
        # Elevated barbican battlements (y = 23..25)
        r.clear(x, 23, 20, x, 27, 28)
        for bz in (19, 29):
            r.put(x, 23, bz, "chiseled_stone_bricks")
            if x % 2 == 0:
                r.put(x, 24, bz, "stone_brick_wall")
            if x % 6 == 0:
                r.lantern(x, 25, bz)

    # Open doorways from the Elevated Barbican (y=22) directly into both Pylons' 2nd floor!
    r.clear(22, 23, 21, 27, 26, 27)
    r.clear(45, 23, 21, 50, 26, 27)

    # Exterior monumental stone stair ascending along the North courtyard side of the East Pylon up to the Barbican!
    # Rises from ground (x=47, z=10, y=3) -> South-West along z=10..21? No, let's go straight South along x=47?
    # Wait: let's build a clean stone staircase at x=28..30 or along the inner face:
    # From courtyard (x=55, z=4 -> z=14? wait pylon starts at z=14)
    # Better: Inside the East Pylon (x=50..60, z=17..29), climb cleanly from y=3 to y=22!
    # Wait: 19 blocks rise fits easily inside East Pylon in an L-turn:
    # Flight 1: z=29 -> z=19 at x=57..59 (y=3..13)
    _stepped_ramp(r, 58, 3, 28, 10, width=3, axis="z", direction=-1,
                  stair_block="stone_brick_stairs", base_block="stone_bricks", rail_block=None)
    r.box(50, 12, 17, 60, 12, 19, "stone_bricks")
    r.clear(50, 13, 17, 60, 16, 19)
    # Flight 2: x=56 -> x=47 at z=17..19 (y=13..22) leading onto the Barbican landing!
    _stepped_ramp(r, 56, 13, 18, 10, width=3, axis="x", direction=-1,
                  stair_block="stone_brick_stairs", base_block="stone_bricks", rail_block=None)
    r.box(45, 22, 17, 46, 22, 23, "stone_bricks")
    r.clear(45, 23, 17, 47, 27, 23)
    # Ensure East Pylon South entrance at x=57..59, z=34 connects straight to Flight 1
    r.clear(56, 3, 28, 60, 7, 35)
    r.box(56, 2, 28, 60, 2, 35, "stone_bricks")

    # 3. Courtyard Paddock, Gate Bollards, Feeder & Foliage
    for bx in (cx - 7, cx + 7):
        for bz in (6, 11, 37, 42):
            r.box(bx, 3, bz, bx, 5, bz, "chiseled_stone_bricks")
            r.lantern(bx, 6, bz)
    r.put(cx - 8, 3, 9, "dinoworld:feeder", {"facing": "south"})
    r.box(cx - 12, 2, 8, cx - 10, 2, 10, "water")
    r.ring(cx - 13, 3, 7, cx - 9, 11, "spruce_fence")
    r.put(cx - 12, 3, 10, "hay_block")
    r.tree(7, 3, d - 10, 15)

    # 4. 2 Reachable Loot Chests (1 inside West Pylon ground chamber, 1 up on the Elevated Barbican!)
    r.chest(17, 3, cz)
    r.chest(cx, 23, cz)
