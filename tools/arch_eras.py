"""Distinct architectural builders for the 7 era vaults, sanctuaries, lost valley, and arrival shrines."""
import math

AIR = "minecraft:air"


def _stair(r, x, y, z, block, facing, half="bottom"):
    r.put(x, y, z, block, {
        "facing": facing,
        "half": half,
        "shape": "straight",
        "waterlogged": "false",
    })


def _slab(r, x, y, z, block, stype="bottom"):
    r.put(x, y, z, block, {"type": stype, "waterlogged": "false"})


def _ensure_support(r, x, y_top, z, block="stone_bricks"):
    for y in range(y_top - 1, -1, -1):
        if r.cells.get((x, y, z), (AIR,))[0] != AIR:
            break
        r.put(x, y, z, block)


def _oct_dist(dx, dz):
    adx, adz = abs(dx), abs(dz)
    return max(adx, adz, (adx + adz) * 0.7071)


def _organic_tree(r, x, y, z, height, log_block, leaves_block, trunk_r=1, canopy_r=6):
    """Build a buttressed giant prehistoric tree anchored cleanly into terrain."""
    for dx in range(-trunk_r, trunk_r + 1):
        for dz in range(-trunk_r, trunk_r + 1):
            if dx * dx + dz * dz <= trunk_r * trunk_r + 0.5:
                _ensure_support(r, x + dx, y, z + dz, log_block)
                r.box(x + dx, y, z + dz, x + dx, y + height, z + dz, log_block, {"axis": "y"})
    # Flared root buttresses
    for bdx, bdz in ((1, 0), (-1, 0), (0, 1), (0, -1), (1, 1), (-1, -1)):
        for step in range(1, trunk_r + 4):
            rx = x + bdx * step
            rz = z + bdz * step
            ry = y + max(0, 3 - step)
            _ensure_support(r, rx, ry, rz, log_block)
            r.box(rx, y, rz, rx, ry, rz, log_block, {"axis": "y"})
    # Tiered conical prehistoric foliage whorls
    tiers = [
        (height - 9, canopy_r),
        (height - 5, max(3, canopy_r - 1)),
        (height - 1, max(2, canopy_r - 2)),
        (height + 3, max(1, canopy_r - 4)),
    ]
    for dy, rad in tiers:
        for dx in range(-rad, rad + 1):
            for dz in range(-rad, rad + 1):
                d2 = dx * dx + dz * dz
                if d2 <= rad * rad + 0.5 and (dx + dz + dy) % 7 != 0:
                    r.put(x + dx, y + dy, z + dz, leaves_block,
                          {"distance": "1", "persistent": "true", "waterlogged": "false"})
    r.put(x, y + height + 5, z, leaves_block,
          {"distance": "1", "persistent": "true", "waterlogged": "false"})


# ---------------------------------------------------------------------------
# 1. Mesozoic DNA Vault (56x56, warm)
# ---------------------------------------------------------------------------

def build_mesozoic_vault(r):
    """Sunken octagonal relic vault inside a deep water moat with 4 stone bridges and a lotus skylight cupola."""
    w, d = r.width, r.depth
    cx, cz = w // 2, d // 2

    # Outer octagonal stone terrace (y=6) stepping down cleanly to y=2 at outer perimeter
    for x in range(1, w - 1):
        for z in range(1, d - 1):
            od = _oct_dist(x - cx, z - cz)
            if od >= 20.5:
                edge_dist = min(x - 1, w - 2 - x, z - 1, d - 2 - z)
                top_y = min(6, 2 + edge_dist)
                r.box(x, 0, z, x, top_y, z)
                r.clear(x, top_y + 1, z, x, 24, z)
                if top_y == 6 and (x % 5 == 0 or z % 5 == 0):
                    r.put(x, top_y, z, "chiseled_stone_bricks")
                if 20.5 <= od <= 21.5 and abs(x - cx) > 3 and abs(z - cz) > 3:
                    r.put(x, 7, z, "stone_brick_wall")
            elif 13.5 < od < 20.5:
                # Deep sunken water moat (water y=2..5 over mossy floor y=0..1)
                r.box(x, 0, z, x, 1, z, "mossy_cobblestone")
                r.box(x, 2, z, x, 5, z, "water")
                r.clear(x, 6, z, x, 24, z)
            else:
                # Sunken octagonal inner relic vault floor at y=3
                r.box(x, 0, z, x, 3, z)
                r.clear(x, 4, z, x, 38, z)
                if int(od) % 4 == 0:
                    r.put(x, 3, z, "chiseled_stone_bricks")
                if 11.8 <= od <= 13.5 and abs(x - cx) > 2 and abs(z - cz) > 2:
                    # Octagonal relic vault drum wall rising to gallery at y=13
                    for y in range(4, 14):
                        win = (6 <= y <= 10) and ((abs(x - cx) + abs(z - cz)) % 4 == 0)
                        b = "yellow_stained_glass" if win else ("chiseled_stone_bricks" if y in (4, 9, 13) else r.stone(x, y, z))
                        r.put(x, y, z, b)

    # 4 Cardinal arched stone bridges crossing the moat & stepping down into the sunken vault
    for axis, sign in (("z", 1), ("z", -1), ("x", 1), ("x", -1)):
        for s in range(11, 22):
            dist = s
            arch_y = 6 if dist >= 16 else (7 if dist >= 14 else (6 if dist == 13 else (5 if dist == 12 else 4)))
            for u in range(-2, 3):
                px = cx + (u if axis == "z" else sign * dist)
                pz = cz + (sign * dist if axis == "z" else u)
                if abs(u) == 2 and 14 <= dist <= 20:
                    r.box(px, 1, pz, px, arch_y, pz, "stone_bricks")
                    r.put(px, arch_y + 1, pz, "stone_brick_wall")
                    if dist in (15, 19):
                        r.lantern(px, arch_y + 2, pz)
                else:
                    r.box(px, 1, pz, px, arch_y, pz, "polished_andesite" if abs(u) <= 1 else "stone_bricks")
                    r.clear(px, arch_y + 1, pz, px, 12, pz)
        r.routes.append([cx + (sign * 21 if axis == "x" else 0), 7, cz + (sign * 21 if axis == "z" else 0)])

    # 4 Diagonal flying-arch piers out of the moat supporting the upper gallery corners
    for sx in (-1, 1):
        for sz in (-1, 1):
            px, pz = cx + sx * 12, cz + sz * 12
            r.box(px - 1, 1, pz - 1, px + 1, 16, pz + 1, "chiseled_stone_bricks")
            r.lantern(px + sx, 17, pz + sz)
            for k in range(1, 6):
                bx, bz = cx + sx * (12 + k), cz + sz * (12 + k)
                r.box(bx, 1, bz, bx, 6 + (6 - k), bz, "mossy_stone_bricks")

    # Interior octagonal gallery ring (y=13..15) & 8 tall relic columns
    for angle_i in range(8):
        ang = angle_i * math.pi / 4.0
        col_x = cx + int(round(9.0 * math.cos(ang)))
        col_z = cz + int(round(9.0 * math.sin(ang)))
        r.box(col_x, 4, col_z, col_x, 14, col_z, "chiseled_stone_bricks")
        r.lantern(col_x, 9, col_z)

    # Lotus-shaped skylight cupola arching from y=14 to y=36 over the sunken vault
    for x in range(cx - 14, cx + 15):
        for z in range(cz - 14, cz + 15):
            od = _oct_dist(x - cx, z - cz)
            if 10.5 <= od <= 13.5:
                r.box(x, 14, z, x, 16, z, "chiseled_stone_bricks")
                if (x + z) % 3 == 0:
                    r.put(x, 17, z, "stone_brick_wall")

    # 8 curving lotus petals blooming outward at y=18..23 then closing toward y=35
    for petal in range(8):
        ang = petal * math.pi / 4.0
        ca, sa = math.cos(ang), math.sin(ang)
        perp_x, perp_z = -sa, ca
        for t in range(20):
            prog = t / 19.0
            y = 16 + t
            # Curve outward slightly at base (radius 13 -> 14.5), then inward to apex (radius 1.5)
            rad = 12.2 + 2.6 * math.sin(prog * math.pi * 0.75) - 11.2 * (prog ** 1.55)
            half_span = max(0, int(round(3.2 * math.sin(prog * math.pi))))
            for u in range(-half_span, half_span + 1):
                px = cx + int(round(rad * ca + u * perp_x))
                pz = cz + int(round(rad * sa + u * perp_z))
                is_rib = abs(u) == half_span or u == 0
                b = "honey_block" if (u == 0 and t % 4 == 0) else ("chiseled_stone_bricks" if is_rib else "yellow_stained_glass")
                r.put(px, y, pz, b)
                if t == 19 and abs(u) == 0:
                    r.lantern(px, y + 1, pz)

    # Glowing lotus crown finial
    r.box(cx - 1, 34, cz - 1, cx + 1, 36, cz + 1, "honey_block")
    r.put(cx, 35, cz, "shroomlight")
    r.put(cx, 37, cz, "shroomlight")
    r.lantern(cx, 38, cz)

    # Central sunken relic pedestal & DNA Analyzer + 4 diagonal vault chests
    r.box(cx - 2, 4, cz - 2, cx + 2, 4, cz + 2, "polished_andesite")
    r.put(cx, 3, cz, "shroomlight")
    r.put(cx, 4, cz, "chiseled_stone_bricks")
    r.put(cx, 5, cz, "dinoworld:dna_analyzer", {"facing": "south"})
    for sx in (-1, 1):
        for sz in (-1, 1):
            r.put(cx + sx * 2, 5, cz + sz * 2, "yellow_stained_glass")
            ch_x, ch_z = cx + sx * 6, cz + sz * 6
            r.chest(ch_x, 4, ch_z)
    for tx, tz in ((cx, cz + 4), (cx, cz - 4), (cx + 4, cz), (cx - 4, cz)):
        r.put(tx, 4, tz, "dinoworld:ancient_trap_plate")


# ---------------------------------------------------------------------------
# 2. Glacial DNA Outpost (56x56, ice)
# ---------------------------------------------------------------------------

def build_glacial_outpost(r):
    """Steep A-frame Nordic timber-and-slate longhouse paired with one asymmetric ice-beacon spire."""
    w, d = r.width, r.depth

    # Walkable snow-and-slate plateau with gentle perimeter steps
    for x in range(1, w - 1):
        for z in range(1, d - 1):
            edge_dist = min(x - 1, w - 2 - x, z - 1, d - 2 - z)
            top_y = min(4, 2 + edge_dist)
            for y in range(top_y + 1):
                b = "polished_deepslate" if y == top_y and 6 <= x <= 49 and 10 <= z <= 48 else ("snow_block" if y == top_y else "cobbled_deepslate")
                r.put(x, y, z, b)
            r.clear(x, top_y + 1, z, x, 22, z)

    # --- LEFT/WEST: Steep A-Frame Nordic Longhouse (x=7..29, z=11..45) ---
    lx0, lx1 = 7, 29
    lz0, lz1 = 11, 45
    lcx = (lx0 + lx1) // 2  # 18
    half_span = (lx1 - lx0) // 2 + 2  # 13

    # Raised slate & spruce floor at y=5 + south timber entry steps
    r.box(lx0, 4, lz0, lx1, 5, lz1, "polished_deepslate")
    r.box(lx0 + 1, 5, lz0 + 1, lx1 - 1, 5, lz1 - 1, "spruce_planks")
    for s in range(3):
        sz = lz1 + 3 - s
        r.box(lcx - 3, 4, sz, lcx + 3, 4 + (s // 2), sz, "spruce_planks")
        for ux in range(lcx - 2, lcx + 3):
            _stair(r, ux, 4 + s // 1, sz, "spruce_stairs", "north")
    r.clear(lcx - 2, 5, lz1, lcx + 2, 10, lz1 + 4)

    # Steep A-frame roof rising from eaves (y=5) to ridge beam (y=24)
    for z in range(lz0 - 1, lz1 + 2):
        is_truss = (z - lz0) % 5 == 0
        for dy in range(19):
            y = 5 + dy
            inset = (dy * 12) // 18
            x_left = (lx0 - 1) + inset
            x_right = (lx1 + 1) - inset
            # Clear interior A-frame volume
            if x_left + 1 <= x_right - 1 and lz0 + 1 <= z <= lz1 - 1:
                r.clear(x_left + 1, y, z, x_right - 1, y, z)
            # Outer slate roof shell
            r.put(x_left, y, z, "deepslate_tiles")
            r.put(x_right, y, z, "deepslate_tiles")
            r.put(x_left + 1, y, z, "dark_oak_log" if is_truss else "polished_deepslate",
                  {"axis": "z"} if is_truss else None)
            r.put(x_right - 1, y, z, "dark_oak_log" if is_truss else "polished_deepslate",
                  {"axis": "z"} if is_truss else None)
            if y % 3 == 0 and x_left > 1:
                r.put(x_left - 1, y, z, "snow_block" if not is_truss else "dark_oak_planks")
                r.put(x_right + 1, y, z, "snow_block" if not is_truss else "dark_oak_planks")
        # Ridge beam & Norse dragon-prow finials at front/back gables
        r.put(lcx, 24, z, "dark_oak_log", {"axis": "z"})
        r.put(lcx, 25, z, "deepslate_tiles")

    for gz in (lz0 - 2, lz1 + 2):
        dir_z = -1 if gz < lz0 else 1
        r.box(lcx, 24, gz, lcx, 27, gz, "dark_oak_planks")
        r.put(lcx, 28, gz + dir_z, "dark_oak_planks")
        r.lantern(lcx, 27, gz + dir_z, hanging=True)

    # Gable end walls (timber & stained glass) + south grand entrance + east side doorway to spire
    for gz in (lz0, lz1):
        for dy in range(18):
            y = 6 + dy
            inset = (dy * 12) // 18
            xa, xb = lx0 + 1 + inset, lx1 - 1 - inset
            for x in range(xa, xb + 1):
                if gz == lz1 and abs(x - lcx) <= 2 and y <= 10:
                    r.put(x, y, gz, AIR)
                elif abs(x - lcx) <= 1 and 12 <= y <= 16:
                    r.put(x, y, gz, "light_blue_stained_glass")
                elif x in (xa, xb) or y in (11, 17):
                    r.put(x, y, gz, "dark_oak_planks")
                else:
                    r.put(x, y, gz, "spruce_planks")

    # East side doorway & timber gallery connecting to the Ice-Beacon Spire (z=18..22)
    r.clear(lx1 - 2, 6, 18, lx1 + 8, 10, 22)
    r.box(lx1 - 1, 5, 17, lx1 + 8, 5, 23, "spruce_planks")
    for z in (17, 23):
        r.box(lx1, 6, z, lx1 + 7, 6, z, "spruce_fence")
    r.box(lx1 - 1, 10, 17, lx1 + 7, 11, 23, "deepslate_tiles")

    # Interior hearth, Archaeology Analyzer, and 4 accessible chests
    r.box(lcx - 1, 5, 28, lcx + 1, 5, 31, "cobbled_deepslate")
    r.put(lcx, 6, 29, "campfire", {"lit": "true", "signal_fire": "false", "waterlogged": "false", "facing": "south"})
    r.box(lcx - 1, 5, 14, lcx + 1, 5, 16, "polished_deepslate")
    r.put(lcx, 6, 15, "dinoworld:archaeology_analyzer", {"facing": "south"})
    for bx in (lcx - 2, lcx + 2):
        r.put(bx, 6, 15, "bookshelf")
    for cx_ch, cz_ch in ((12, 16), (24, 16), (11, 35), (25, 35)):
        r.chest(cx_ch, 6, cz_ch)
    r.put(lcx, 6, lz1 - 3, "dinoworld:ancient_trap_plate")
    r.put(lcx - 4, 6, 20, "dinoworld:ancient_trap_plate")
    r.lantern(lcx - 3, 9, 43)
    r.lantern(lcx + 3, 9, 43)

    # --- RIGHT/EAST: ONE Tall Asymmetric Ice-Beacon Spire (center at 42, 20, rising to y=51) ---
    sx, sz = 42, 20
    # Heavy hexagonal/octagonal slate bastion base (y=5..13)
    for x in range(sx - 6, sx + 7):
        for z in range(sz - 6, sz + 7):
            od = _oct_dist(x - sx, z - sz)
            if od <= 6.2:
                r.box(x, 4, z, x, 13, z, "polished_deepslate" if od > 4.8 else "deepslate_tiles")
                if od <= 4.3:
                    r.clear(x, 6, z, x, 12, z)
    r.clear(sx - 6, 6, 18, sx - 3, 10, 22)

    # Asymmetric crystalline ice-beacon spire (y=13..50)
    for y in range(13, 51):
        prog = (y - 13) / 37.0
        rad = max(0.8, 5.2 * (1.0 - prog * 0.85))
        tilt_x = 1.6 * math.sin(prog * math.pi * 0.6)
        for x in range(sx - 6, sx + 8):
            for z in range(sz - 6, sz + 7):
                dist = math.hypot(x - (sx + tilt_x), z - sz)
                if dist <= rad:
                    collar = y in (14, 22, 31, 39)
                    if 40 <= y <= 46 and dist <= 1.6:
                        b = "sea_lantern" if y in (41, 43, 45) else "light_blue_stained_glass"
                    elif collar and dist >= rad - 1.2:
                        b = "deepslate_tiles"
                    elif dist >= rad - 1.1:
                        b = "blue_ice" if (x + y + z) % 2 == 0 else "packed_ice"
                    else:
                        b = "dinoworld:ancient_glacier_ice" if y < 40 else "blue_ice"
                    r.put(x, y, z, b)
        if y in (15, 23, 32, 40):
            for ox, oz in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                lx = int(round(sx + tilt_x + ox * (rad + 1.0)))
                lz = int(round(sz + oz * (rad + 1.0)))
                r.put(lx, y, lz, "polished_deepslate")
                r.lantern(lx, y + 1, lz)
    r.put(sx + 1, 51, sz, "soul_lantern", {"hanging": "false", "waterlogged": "false"})


# ---------------------------------------------------------------------------
# 3. Prehistoric Sanctuary Island (80x80, warm)
# ---------------------------------------------------------------------------

def _catenary_bridge(r, x0, y0, z0, x1, y1, z1, dip=2):
    """Build a walkable rope-and-plank skybridge with fence railings and orthogonal step continuity."""
    steps = max(abs(x1 - x0), abs(z1 - z0))
    if steps == 0:
        return
    prev_x, prev_y, prev_z = x0, y0, z0
    for i in range(steps + 1):
        t = i / steps
        x = int(round(x0 + (x1 - x0) * t))
        z = int(round(z0 + (z1 - z0) * t))
        target_y = int(round(y0 + (y1 - y0) * t - dip * math.sin(t * math.pi)))
        # Clamp vertical delta to +-1 per step for guaranteed BFS walkability
        y = max(prev_y - 1, min(prev_y + 1, target_y))
        perp = (0, 1) if abs(x1 - x0) >= abs(z1 - z0) else (1, 0)
        centers = [(x, z)]
        if i > 0 and x != prev_x and z != prev_z:
            centers.insert(0, (x, prev_z))
        for cx_step, cz_step in centers:
            for u in (-1, 0, 1):
                bx, bz = cx_step + perp[0] * u, cz_step + perp[1] * u
                r.put(bx, y, bz, "spruce_planks" if u == 0 else "oak_planks")
                r.clear(bx, y + 1, bz, bx, y + 4, bz)
            for side in (-2, 2):
                sx, sz = cx_step + perp[0] * side, cz_step + perp[1] * side
                # Keep deck entry/exit ends clear of fence obstructions
                if 2 < i < steps - 2:
                    r.put(sx, y, sz, "dark_oak_planks")
                    r.put(sx, y + 1, sz, "spruce_fence")
                    r.clear(sx, y + 2, sz, sx, y + 4, sz)
                    if i % 6 == 0:
                        r.put(sx, y + 2, sz, "spruce_fence")
                        r.lantern(sx, y + 3, sz)
                else:
                    r.put(sx, y, sz, "oak_planks")
                    r.clear(sx, y + 1, sz, sx, y + 4, sz)
        prev_x, prev_y, prev_z = x, y, z


def _treehouse_deck(r, cx, cz, y, rad=6, chest_offset=None):
    """Circular elevated timber treehouse deck wrapped around a giant metasequoia trunk."""
    for dx in range(-rad, rad + 1):
        for dz in range(-rad, rad + 1):
            dist = math.hypot(dx, dz)
            if 1.8 <= dist <= rad + 0.3:
                r.put(cx + dx, y, cz + dz, "spruce_planks" if dist < rad - 0.8 else "dark_oak_planks")
                r.clear(cx + dx, y + 1, cz + dz, cx + dx, y + 5, cz + dz)
                if dist >= rad - 0.7 and (abs(dx) > 3 and abs(dz) > 3):
                    r.put(cx + dx, y + 1, cz + dz, "spruce_fence")
                # Support diagonal knee braces under platform
                if 3.2 <= dist <= 4.5 and (dx == 0 or dz == 0 or abs(dx) == abs(dz)):
                    r.box(cx + dx, y - 2, cz + dz, cx + dx, y - 1, cz + dz, "oak_planks")
    # Corner canopy roof posts & open-air pitched timber awning
    for px, pz in ((-rad + 2, -rad + 2), (rad - 2, -rad + 2), (-rad + 2, rad - 2), (rad - 2, rad - 2)):
        r.box(cx + px, y + 1, cz + pz, cx + px, y + 4, cz + pz, "spruce_fence")
    for dx in range(-rad + 1, rad):
        for dz in range(-rad + 1, rad):
            dist = math.hypot(dx, dz)
            if 2.2 <= dist <= rad - 0.5:
                ry = y + 5 + max(0, int((rad - dist) * 0.6))
                r.put(cx + dx, ry, cz + dz, "oak_planks" if int(dist) % 2 else "spruce_planks")
    r.lantern(cx - rad + 2, y + 2, cz)
    r.lantern(cx + rad - 2, y + 2, cz)
    if chest_offset:
        r.chest(cx + chest_offset[0], y + 1, cz + chest_offset[1])


def _spiral_trunk_stair(r, tx, tz, y_start, y_end, rad=7):
    """Wrap a walkable timber spiral staircase around the outer rim of a treehouse deck."""
    steps = (y_end - y_start) * 3 + 3
    prev_x, prev_z = None, None
    for i in range(steps):
        ang = i * 0.22
        y = min(y_end, y_start + i // 3)
        px = tx + int(round(rad * math.cos(ang)))
        pz = tz + int(round(rad * math.sin(ang)))
        for dx in (-1, 0, 1):
            for dz in (-1, 0, 1):
                sx, sz = px + dx, pz + dz
                if math.hypot(sx - tx, sz - tz) >= rad - 1.5:
                    r.put(sx, y, sz, "spruce_planks")
                    r.clear(sx, y + 1, sz, sx, y + 4, sz)
        if prev_x is not None and abs(px - prev_x) == 1 and abs(pz - prev_z) == 1:
            r.put(px, y, prev_z, "spruce_planks")
            r.clear(px, y + 1, prev_z, px, y + 4, prev_z)
        prev_x, prev_z = px, pz
    # Connect top of outer spiral directly into the deck edge (dist <= 6)
    ux = tx + int(round((rad - 1.5) * math.cos(steps * 0.22)))
    uz = tz + int(round((rad - 1.5) * math.sin(steps * 0.22)))
    r.box(min(px, ux) - 1, y_end, min(pz, uz) - 1, max(px, ux) + 1, y_end, max(pz, uz) + 1, "spruce_planks")
    r.clear(min(px, ux) - 1, y_end + 1, min(pz, uz) - 1, max(px, ux) + 1, y_end + 4, max(pz, uz) + 1)


def build_sanctuary_island(r):
    """Crescent-shaped tropical lagoon atoll with turquoise bay, giant metasequoia treehouses & rope skybridges."""
    w, d = r.width, r.depth
    cx, cz = 40, 42

    # 1. Crescent atoll & central turquoise bay
    for x in range(1, w - 1):
        for z in range(1, d - 1):
            dx, dz = x - cx, z - cz
            dist = math.hypot(dx, dz)
            ang = math.atan2(dz, dx)  # south-east bay opening around ang in [0.22*pi, 0.72*pi]
            bay_open = 0.20 * math.pi < ang < 0.74 * math.pi
            ripple = 1.4 * math.sin(x * 0.22) + 1.2 * math.cos(z * 0.19)
            in_crescent = (15.5 + ripple <= dist <= 34.5 + ripple) and not bay_open
            if in_crescent:
                ridge = 1.0 - abs(dist - 25.0) / 10.5
                h = max(3, int(3 + ridge * 5.0 + 0.6 * math.sin(x * 0.3 + z * 0.2)))
                for y in range(h + 1):
                    if y < h - 1:
                        b = "stone" if y < 2 else "sand"
                    elif y == h:
                        b = "grass_block" if h >= 5 else "sand"
                    else:
                        b = "dirt" if h >= 5 else "sand"
                    r.put(x, y, z, b)
                if h >= 5 and (x * 17 + z * 31) % 29 == 0:
                    r.put(x, h + 1, z, "dinoworld:fern_meadow" if (x + z) % 2 else "dinoworld:dicksonia")
            else:
                # Turquoise shallow lagoon & sandy perimeter shoal (walkable at y=2!)
                r.box(x, 0, z, x, 1, z, "sand" if dist > 12 else "prismarine_bricks")
                r.put(x, 2, z, "water")
                if dist < 13 and (x * 7 + z * 11) % 23 == 0:
                    r.put(x, 2, z, "dinoworld:ancient_kelp")

    # 2. Four giant metasequoia trees anchored around the crescent ridge
    trees = [
        (16, 6, 44, 28, 2, 7),  # Tree A (West cape)
        (26, 7, 17, 34, 2, 8),  # Tree B (North-West crown)
        (54, 7, 18, 31, 2, 7),  # Tree C (North-East ridge)
        (63, 6, 45, 26, 2, 7),  # Tree D (East cape)
    ]
    for tx, ty, tz, th, tr, cr in trees:
        _organic_tree(r, tx, ty, tz, th, "dinoworld:metasequoia_log", "dinoworld:metasequoia_leaves",
                      trunk_r=tr, canopy_r=cr)

    # 3. Walkable spiral staircases on Tree A and Tree D hugging outer rim of decks
    _spiral_trunk_stair(r, 16, 44, 6, 16, rad=7)
    _spiral_trunk_stair(r, 63, 45, 6, 16, rad=7)

    # 4. Elevated wooden treehouse decks + 2 chests
    _treehouse_deck(r, 16, 44, 16, rad=6)
    _treehouse_deck(r, 26, 17, 20, rad=7, chest_offset=(-4, 0))
    _treehouse_deck(r, 54, 18, 19, rad=7, chest_offset=(4, 0))
    _treehouse_deck(r, 63, 45, 16, rad=6)
    r.put(12, 17, 44, "dinoworld:wild_dino_nest", {"harvested": "false"})
    r.put(67, 17, 45, "dinoworld:wild_dino_nest", {"harvested": "false"})

    # Re-clear landing gaps where spiral staircases meet Tree A and Tree D decks
    for tx, tz in ((16, 44), (63, 45)):
        ang = ((16 - 6) * 3 + 3) * 0.22
        lx, lz = tx + int(round(6.2 * math.cos(ang))), tz + int(round(6.2 * math.sin(ang)))
        r.box(lx - 1, 16, lz - 1, lx + 1, 16, lz + 1, "spruce_planks")
        r.clear(lx - 1, 17, lz - 1, lx + 1, 20, lz + 1)

    # 5. Rope skybridges linking the canopy village & spanning across the turquoise bay
    _catenary_bridge(r, 17, 16, 39, 25, 20, 22, dip=2)
    _catenary_bridge(r, 31, 20, 17, 49, 19, 18, dip=2)
    _catenary_bridge(r, 56, 19, 23, 62, 16, 40, dip=2)
    _catenary_bridge(r, 21, 16, 44, 58, 16, 45, dip=3)


# ---------------------------------------------------------------------------
# 4. Prehistoric Lost Valley (80x80, warm)
# ---------------------------------------------------------------------------

def build_lost_valley(r):
    """U-shaped towering canyon cliffs (y~38..48) with cascading waterfall, plunge pool & cliff dwellings."""
    w, d = r.width, r.depth
    cx = w // 2  # 40

    # 1. U-shaped canyon terrain opening South (x=24..56, z=43..78 is valley floor y=3..4)
    for x in range(1, w - 1):
        for z in range(1, d - 1):
            edge_dist = min(x - 1, w - 2 - x, z - 1, d - 2 - z)
            # Distance inward from U-canyon inner rim (mouth open at z > 52)
            dx = abs(x - cx)
            in_basin_x = dx < 16
            in_basin_z = z > 22
            if in_basin_x and in_basin_z:
                cliff_h = 3
            else:
                # Distance to the canyon bowl edge
                d_to_bowl = max(0.0, 16.0 - dx if z > 22 else math.hypot(max(0.0, 16.0 - dx), 22.0 - z))
                if z > 55 and dx < 22:
                    d_to_bowl = max(0.0, dx - 16.0) * max(0.0, (74.0 - z) / 22.0)
                else:
                    d_to_bowl = max(16.0 - min(dx, 16.0), 0.0)
                    # Compute ridge height along West (x<24), North (z<24), East (x>56)
                    in_u = (x < 25) or (z < 24) or (x > 55)
                    if in_u:
                        u_core = min(
                            1.0,
                            max(
                                (25 - x) / 8.0 if x < 25 else 0.0,
                                (24 - z) / 8.0 if z < 24 else 0.0,
                                (x - 55) / 8.0 if x > 55 else 0.0,
                            ),
                        )
                        noise = 3.2 * math.sin(x * 0.16) + 2.8 * math.cos(z * 0.18)
                        outer_crag = int(2.0 * math.sin(x * 0.37 + z * 0.29))
                        raw_h = int(42 * u_core + noise)
                        # Taper down on the outer back/sides with craggy ledges so perimeter stays walkable
                        cliff_h = min(47, max(3, min(raw_h, 3 + edge_dist * 4 + max(0, outer_crag))))
                    else:
                        cliff_h = 3
            # Carve waterfall gorge notch on North headwall (x=37..43, z=10..22)
            if 37 <= x <= 43 and 10 <= z <= 22:
                cliff_h = min(cliff_h, 38 if z <= 14 else (25 if z <= 18 else 12))

            if cliff_h <= 3:
                # Canyon bottom & plunge pool
                pool_d = math.hypot(x - cx, z - 31)
                if pool_d <= 10.5:
                    r.box(x, 0, z, x, 1, z, "mossy_cobblestone")
                    r.box(x, 2, z, x, 3, z, "water")
                else:
                    r.box(x, 0, z, x, 3, z, "dirt" if (x + z) % 3 else "mossy_cobblestone")
                    r.put(x, 3, z, "grass_block" if (x * 5 + z * 3) % 7 else "mossy_cobblestone")
            else:
                # Stratified sedimentary canyon cliff column
                for y in range(cliff_h + 1):
                    if y == cliff_h:
                        b = "grass_block" if cliff_h >= 28 else "mossy_cobblestone"
                    elif y % 9 in (0, 1):
                        b = "terracotta"
                    elif y % 9 in (4, 5):
                        b = "red_sandstone"
                    elif (x + y + z) % 7 == 0:
                        b = "andesite"
                    else:
                        b = "stone"
                    r.put(x, y, z, b)

    # 2. Cascading waterfall from North cliff notch (y=39) into plunge pool (y=3)
    for x in range(38, 43):
        r.box(x, 3, 14, x, 39, 15, "water")
        r.box(x, 3, 16, x, 26, 17, "water")
        r.box(x, 3, 18, x, 13, 21, "water")
    r.box(37, 36, 10, 43, 38, 13, "water")

    # 3. Rim Metasequoia trees perched atop the towering canyon cliffs
    for tx, ty, tz in ((12, 43, 14), (66, 43, 16), (11, 41, 46), (68, 41, 48)):
        _organic_tree(r, tx, ty, tz, 14, "dinoworld:metasequoia_log", "dinoworld:metasequoia_leaves",
                      trunk_r=1, canopy_r=5)

    # 4. Canyon floor expedition campfire & timber pier
    r.box(cx - 4, 3, 47, cx + 4, 3, 55, "cobblestone")
    r.put(cx, 4, 51, "campfire", {"lit": "true", "signal_fire": "false", "waterlogged": "false", "facing": "north"})
    r.box(cx - 3, 4, 49, cx - 2, 4, 49, "dinoworld:metasequoia_log", {"axis": "x"})
    r.box(cx + 2, 4, 49, cx + 3, 4, 49, "dinoworld:metasequoia_log", {"axis": "x"})
    r.lantern(cx - 4, 5, 51)
    r.lantern(cx + 4, 5, 51)

    # 5. Multi-level cliffside cave dwellings & wooden switchback stairs + waterfall bridge
    # West Level-1 cave & porch (y=11, x=15..25, z=32..46)
    r.clear(16, 12, 33, 25, 17, 45)
    r.box(16, 11, 33, 25, 11, 45, "spruce_planks")
    r.box(25, 12, 33, 25, 12, 45, "spruce_fence")
    r.box(24, 4, 34, 24, 10, 34, "dinoworld:metasequoia_log", {"axis": "y"})
    r.box(24, 4, 44, 24, 10, 44, "dinoworld:metasequoia_log", {"axis": "y"})
    r.lantern(25, 13, 39)
    r.chest(18, 12, 39)

    # West timber stairs climbing from canyon floor (y=4, z=54) up to Level-1 porch (y=11, z=46)
    for s in range(8):
        sy = 4 + s
        sz = 53 - s
        r.box(25, 3, sz, 27, sy, sz, "spruce_planks")
        r.clear(25, sy + 1, sz, 27, sy + 4, sz)
        _stair(r, 26, sy, sz, "spruce_stairs", "north")
        r.put(27, sy + 1, sz, "spruce_fence")

    # West mid-stairs (y=11 -> y=20) climbing along West cliff face toward waterfall bridge
    for s in range(10):
        sy = 11 + s
        sz = 33 - s
        r.box(24, 10, sz, 26, sy, sz, "spruce_planks")
        r.clear(24, sy + 1, sz, 26, sy + 4, sz)
        _stair(r, 25, sy, sz, "spruce_stairs", "north")
        r.put(26, sy + 1, sz, "spruce_fence")

    # Elevated cliff-to-cliff wooden bridge crossing directly in front of the cascading waterfall (y=20, z=22..24)
    r.box(24, 20, 22, 56, 20, 24, "spruce_planks")
    r.clear(24, 21, 22, 56, 25, 24)
    r.box(24, 21, 24, 56, 21, 24, "spruce_fence")
    for px in range(26, 56, 7):
        r.box(px, 21, 22, px, 24, 22, "dinoworld:metasequoia_log", {"axis": "y"})
        r.lantern(px, 24, 23, hanging=True)

    # East Level-2 cliffside cave dwelling (y=20, x=55..64, z=24..39)
    r.clear(55, 21, 24, 63, 26, 38)
    r.box(55, 20, 24, 63, 20, 38, "spruce_planks")
    r.box(55, 21, 24, 55, 21, 38, "spruce_fence")
    r.box(56, 4, 25, 56, 19, 25, "dinoworld:metasequoia_log", {"axis": "y"})
    r.box(56, 4, 37, 56, 19, 37, "dinoworld:metasequoia_log", {"axis": "y"})
    r.lantern(55, 22, 31)
    r.chest(61, 21, 31)

    # High Level-3 East cliff lookout ledge (y=29, x=55..62, z=40..50)
    for s in range(9):
        sy = 21 + s
        sz = 38 + s
        r.box(55, 19, sz, 57, sy, sz, "spruce_planks")
        r.clear(55, sy + 1, sz, 57, sy + 4, sz)
        _stair(r, 56, sy, sz, "spruce_stairs", "south")
    r.clear(56, 30, 47, 63, 35, 54)
    r.box(56, 29, 47, 63, 29, 54, "oak_planks")
    r.box(56, 30, 47, 56, 30, 54, "spruce_fence")
    r.lantern(57, 31, 50)
    r.put(59, 30, 50, "dinoworld:wild_dino_nest", {"harvested": "false"})
    r.put(21, 12, 43, "dinoworld:wild_dino_nest", {"harvested": "false"})


# ---------------------------------------------------------------------------
# 5. Glacial Sanctuary Island (80x80, ice)
# ---------------------------------------------------------------------------

def _glacier_fin(r, bx, bz, height, lean_x, lean_z, radius=5):
    """Sculpt a dramatic jagged diagonal blue-ice glacier fin thrusting out of the sea."""
    for dy in range(height):
        prog = dy / max(1, height - 1)
        cx = bx + lean_x * dy
        cz = bz + lean_z * dy
        rad_x = max(1.0, radius * (1.0 - prog * 0.78))
        rad_z = max(1.0, (radius * 0.65) * (1.0 - prog * 0.72))
        for dx in range(-int(rad_x) - 1, int(rad_x) + 2):
            for dz in range(-int(rad_z) - 1, int(rad_z) + 2):
                if (dx / rad_x) ** 2 + (dz / rad_z) ** 2 <= 1.0:
                    px, pz = int(round(cx + dx)), int(round(cz + dz))
                    b = "blue_ice" if (dy + abs(dx)) % 3 == 0 else ("dinoworld:ancient_glacier_ice" if dy % 2 == 0 else "packed_ice")
                    r.put(px, 2 + dy, pz, b)
                    if dy < 3:
                        _ensure_support(r, px, 2, pz, "packed_ice")


def build_glacial_island(r):
    """Fractured drift-ice archipelago with diagonal blue_ice glacier fins & frozen expedition shipwreck."""
    w, d = r.width, r.depth

    # 1. Fractured icy sea & floating ice floes (walkable everywhere across perimeter at y=2!)
    for x in range(1, w - 1):
        for z in range(1, d - 1):
            r.box(x, 0, z, x, 1, z, "stone")
            floe_wave = math.sin(x * 0.14 + z * 0.08) + math.cos(z * 0.15 - x * 0.09)
            if floe_wave > 0.72 and min(x, w - 1 - x, z, d - 1 - z) > 4:
                r.put(x, 2, z, "packed_ice" if (x + z) % 3 else "snow_block")
            else:
                r.put(x, 2, z, "water")

    # 2. Four fractured permafrost & snow archipelago islets
    islets = [
        (18, 22, 11, 5),
        (60, 20, 12, 6),
        (19, 60, 11, 5),
        (59, 61, 10, 5),
        (40, 39, 14, 4),  # Central ice reef supporting the wedged shipwreck
    ]
    for ix, iz, irad, ih in islets:
        for dx in range(-irad, irad + 1):
            for dz in range(-irad, irad + 1):
                dist = math.hypot(dx, dz) + 1.5 * math.sin((ix + dx) * 0.35 + (iz + dz) * 0.25)
                if dist <= irad:
                    h = max(2, int(2 + (1.0 - dist / irad) * ih))
                    for y in range(2, h + 1):
                        b = "snow_block" if y == h else ("dinoworld:permafrost_dirt" if y == h - 1 else "packed_ice")
                        r.put(ix + dx, y, iz + dz, b)

    # Sparse frost-hardy wollemia pines on outer islets (snow-dusted tops)
    for tx, ty, tz in ((15, 6, 20), (63, 7, 19), (16, 6, 61)):
        _organic_tree(r, tx, ty, tz, 13, "dinoworld:wollemia_log", "dinoworld:wollemia_leaves",
                      trunk_r=1, canopy_r=4)
        r.put(tx, ty + 18, tz, "snow_block")

    # 3. Jagged diagonal blue-ice glacier fins framing the shipwreck (leaving SE camera view clear)
    _glacier_fin(r, 15, 33, 35, 0.35, 0.22, radius=7)
    _glacier_fin(r, 56, 22, 44, -0.25, 0.32, radius=8)
    _glacier_fin(r, 54, 60, 26, 0.28, -0.24, radius=5)
    _glacier_fin(r, 27, 15, 30, 0.22, 0.28, radius=6)
    _glacier_fin(r, 64, 46, 30, -0.32, -0.20, radius=6)

    # 4. Frozen expedition wooden & stone shipwreck wedged across the central reef (x=26..54, z=33..45)
    sx0, sx1 = 26, 54
    szc = 39
    for x in range(sx0, sx1 + 1):
        t = (x - sx0) / (sx1 - sx0)  # 0=stern, 1=bow
        keel_y = 4 + int(3 * (t ** 1.6))  # Bow rises higher wedged onto ice
        half_w = max(1, int(round(5.5 * math.sin(max(0.08, min(0.95, t)) * math.pi))))
        deck_y = keel_y + 4 + (2 if t < 0.22 else 0)
        for dz in range(-half_w, half_w + 1):
            pz = szc + dz
            _ensure_support(r, x, keel_y, pz, "packed_ice")
            for y in range(keel_y, deck_y + 1):
                is_hull = abs(dz) >= half_w - 1 or y == keel_y or y == deck_y
                if is_hull:
                    if y == keel_y and abs(dz) <= 1:
                        b = "stone_bricks"
                    elif y == deck_y:
                        b = "spruce_planks" if (x + dz) % 3 else "dark_oak_planks"
                    else:
                        b = "dinoworld:wollemia_log" if x % 5 == 0 else "dark_oak_planks"
                    r.put(x, y, pz, b)
                else:
                    r.put(x, y, pz, AIR)
            r.clear(x, deck_y + 1, pz, x, deck_y + 5, pz)
            if abs(dz) == half_w:
                r.put(x, deck_y + 1, pz, "spruce_fence" if x % 2 else "dark_oak_planks")

    # Stern cabin enclosure (x=27..33, z=36..42, deck at y=10) + doorway facing East along deck
    for x in range(27, 34):
        for z in range(36, 43):
            r.put(x, 10, z, "spruce_planks")
            if x in (27, 33) or z in (36, 42):
                for y in range(11, 15):
                    r.put(x, y, z, "dark_oak_planks" if y == 14 else "spruce_planks")
            else:
                r.clear(x, 11, z, x, 14, z)
            r.put(x, 15, z, "dark_oak_planks")
    r.clear(33, 11, 38, 33, 13, 40)
    r.lantern(32, 12, 37)

    # Two broken timber masts with frost-rimmed tattered sails
    for mx, m_base, m_h in ((38, 9, 21), (47, 10, 17)):
        r.box(mx, m_base, szc, mx, m_base + m_h, szc, "dinoworld:wollemia_log", {"axis": "y"})
        yard_y = m_base + m_h - 6
        r.box(mx, yard_y, szc - 5, mx, yard_y, szc + 5, "dinoworld:wollemia_log", {"axis": "z"})
        for dz in range(-5, 6):
            for dy in range(1, 6):
                if (mx + dz + dy) % 5 != 0:
                    b = "packed_ice" if dy == 1 else ("light_gray_wool" if (dz + dy) % 3 == 0 else "white_wool")
                    r.put(mx + 1, yard_y - dy, szc + dz, b)

    # Walkable timber gangway from south ice reef (y=4, z=48) flush onto ship mid-deck (y=8, z=43)
    for s in range(5):
        sy = 4 + s
        sz = 48 - s
        r.box(38, 3, sz, 40, sy, sz, "spruce_planks")
        r.clear(38, sy + 1, sz, 40, sy + 4, sz)
        _stair(r, 39, sy, sz, "spruce_stairs", "north")
        r.put(40, sy + 1, sz, "spruce_fence")
    r.box(38, 8, 42, 40, 8, 43, "spruce_planks")
    r.clear(38, 9, 42, 40, 12, 44)
    # Stepped transition from mid-deck (y=8 at x=36) -> y=9 (x=35) -> stern cabin (y=10 at x=33..34)
    r.box(36, 8, 38, 37, 8, 41, "spruce_planks")
    r.clear(36, 9, 38, 37, 13, 41)
    r.box(35, 9, 38, 35, 9, 40, "spruce_planks")
    r.clear(35, 10, 38, 35, 13, 40)
    r.box(33, 10, 38, 34, 10, 40, "spruce_planks")
    r.clear(33, 11, 38, 34, 14, 40)
    # Cargo hold (floor y=5 at x=37..45, z=37..41) with descending stairs at x=42..45 (from y=8 deck!)
    r.box(37, 5, 37, 45, 5, 41, "spruce_planks")
    r.clear(37, 6, 37, 45, 7, 41)
    # Keep port & starboard deck walkways (z=37, z=41) solid at y=8 and open hatch at x=41..45, z=38..40
    r.clear(41, 6, 38, 45, 11, 40)
    r.box(45, 8, 38, 46, 8, 40, "spruce_planks")
    for s in range(4):
        sx_step = 42 + s
        sy_step = 5 + s
        r.box(sx_step, 5, 38, sx_step, sy_step, 40, "spruce_planks")
        r.clear(sx_step, sy_step + 1, 38, sx_step, sy_step + 4, 40)

    # Expedition camp lantern & crates beside the hull + 2 reachable chests
    r.put(37, 4, 51, "soul_lantern", {"hanging": "false", "waterlogged": "false"})
    r.put(41, 4, 51, "soul_lantern", {"hanging": "false", "waterlogged": "false"})
    r.put(36, 9, 41, "dinoworld:wild_dino_nest", {"harvested": "false"})
    r.chest(29, 11, 39)  # Stern captain's cabin chest
    r.chest(39, 6, 39)   # Cargo hold chest


# ---------------------------------------------------------------------------
# 6. Mesozoic Arrival Shrine (25x25, warm)
# ---------------------------------------------------------------------------

def build_mesozoic_arrival(r):
    """2-tier curving Torii gate sanctuary entangled in giant prehistoric roots around clear arrival dais."""
    w, d = r.width, r.depth

    # Ground base (y=0..2), stepped outer rim, central mossy arrival floor
    for x in range(w):
        for z in range(d):
            if 1 <= x <= w - 2 and 1 <= z <= d - 2:
                r.box(x, 0, z, x, 2, z, "mossy_stone_bricks" if (x + z) % 3 else "stone_bricks")
            else:
                r.box(x, 0, z, x, 1, z, "mossy_cobblestone")
    r.clear(0, 3, 0, w - 1, 24, d - 1)

    # Central sanctuary floor inlay (strictly y <= 2)
    r.box(8, 2, 7, 17, 2, 18, "mossy_stone_bricks")
    r.ring(9, 2, 8, 16, 17, "chiseled_stone_bricks")

    # Twin 2-Tier Curving Torii Gates (North gate at z=6..7, South gate at z=18..19)
    # Pillars sit at x=6..7 and x=18..19 (completely outside x=10..16, z=9..16!)
    for gz in (6, 18):
        for px in (6, 18):
            r.box(px, 3, gz, px + 1, 16, gz + 1, "dinoworld:metasequoia_log", {"axis": "y"})
            r.box(px - 1, 3, gz - 1, px + 2, 4, gz + 2, "mossy_stone_bricks")
        # Tier-1 lower crossbar (y=12..13, well above y=3..9 clearance!)
        r.box(4, 12, gz, 21, 13, gz + 1, "red_terracotta")
        r.box(5, 13, gz, 20, 13, gz + 1, "mossy_stone_bricks")
        # Central strut between tiers
        r.box(12, 14, gz, 13, 16, gz + 1, "oak_wood", {"axis": "y"})
        # Tier-2 upturned curving top Kasagi lintel (y=17..19)
        for x in range(2, 24):
            curve = max(0, (abs(x - 12) - 5) // 2)
            y_beam = 17 + curve
            r.box(x, y_beam, gz, x, y_beam + 1, gz + 1, "dark_oak_planks" if y_beam > 17 else "red_terracotta")
        r.lantern(6, 11, gz + (2 if gz < 12 else -1), hanging=True)
        r.lantern(19, 11, gz + (2 if gz < 12 else -1), hanging=True)

    # Giant prehistoric roots wrapping along East & West flanks (x=2..8 and x=18..22) and arching overhead
    for side_x, sign in ((4, 1), (20, -1)):
        for t in range(16):
            z = 4 + t
            y_root = 3 + int(7.5 * math.sin(t / 15.0 * math.pi))
            rx = side_x + int(round(1.8 * math.sin(t * 0.6) * sign))
            r.box(rx, 3, z, rx + 1, min(14, y_root + 1), z, "stripped_spruce_log" if t % 2 else "oak_wood", {"axis": "z"})
            if t % 4 == 0:
                r.put(rx, min(15, y_root + 2), z, "dinoworld:metasequoia_leaves",
                      {"distance": "1", "persistent": "true", "waterlogged": "false"})
        # Overhead root-arch connecting West & East Torii canopies at y=15..17
        for u in range(19):
            x = 3 + u
            arch_y = 15 + int(round(3.0 * math.sin(u / 18.0 * math.pi)))
            r.box(x, arch_y, 12, x, arch_y + 1, 13, "jungle_log" if u % 3 == 0 else "dark_oak_log", {"axis": "x"})
            if u % 3 == 0:
                r.put(x, arch_y + 2, 12, "dinoworld:metasequoia_leaves",
                      {"distance": "1", "persistent": "true", "waterlogged": "false"})

    # Keep central arrival pad & portal bay strictly AIR
    r.clear(10, 3, 9, 16, 9, 16)


# ---------------------------------------------------------------------------
# 7. Glacial Arrival Shrine (25x25, ice)
# ---------------------------------------------------------------------------

def build_glacial_arrival(r):
    """Tilted crown of sharp blue_ice/packed_ice crystal spikes arching around frost portal dais."""
    w, d = r.width, r.depth
    cx, cz = 12, 12

    # Frost stone dais base (y=0..2), leaving perimeter walkable
    for x in range(w):
        for z in range(d):
            dist = math.hypot(x - cx, z - cz)
            if dist <= 11.5:
                r.box(x, 0, z, x, 2, z, "stone_bricks" if dist <= 8.5 else "polished_deepslate")
                if dist <= 5.5 and (x + z) % 2 == 0:
                    r.put(x, 2, z, "quartz_bricks")
            else:
                r.box(x, 0, z, x, 1, z, "snow_block")
    r.clear(0, 3, 0, w - 1, 35, d - 1)

    # 7 tilted crystal ice spikes forming an open flaring crown around the dais (leaving SE view open!)
    spikes = [
        (4, 5, 29, 0.22, 0.20),
        (20, 4, 27, -0.18, 0.22),
        (4, 20, 26, 0.20, -0.18),
        (3, 12, 24, 0.24, 0.0),
        (21, 11, 23, -0.22, 0.05),
        (12, 3, 30, 0.04, 0.24),
        (15, 21, 15, -0.12, -0.18),
    ]
    for bx, bz, height, lean_x, lean_z in spikes:
        # Stone brick & deepslate socket base
        r.box(bx - 1, 2, bz - 1, bx + 1, 4, bz + 1, "stone_bricks")
        r.put(bx, 5, bz, "polished_deepslate")
        for dy in range(height):
            prog = dy / max(1, height - 1)
            px = int(round(bx + lean_x * dy))
            pz = int(round(bz + lean_z * dy))
            rad = 1.65 * (1.0 - prog * 0.85)
            for dx in range(-2, 3):
                for dz in range(-2, 3):
                    if math.hypot(dx, dz) <= rad:
                        tx, tz = px + dx, pz + dz
                        # Never encroach into the portal airbox x=10..16, y=3..9, z=9..16
                        if 10 <= tx <= 16 and 9 <= tz <= 16 and (3 + dy) <= 10:
                            continue
                        b = "blue_ice" if (dy + dx + dz) % 2 == 0 else "packed_ice"
                        r.put(tx, 3 + dy, tz, b)
        # Soul lantern accent perched near each crystal spire base
        lx = bx + (2 if bx < cx else -2)
        lz = bz + (2 if bz < cz else -2)
        if not (10 <= lx <= 16 and 9 <= lz <= 16):
            r.put(lx, 3, lz, "stone_brick_wall")
            r.lantern(lx, 4, lz)

    # Low SE entry lantern pillars framing the open crystal crown
    for px, pz in ((19, 19), (9, 20)):
        r.box(px, 3, pz, px, 5, pz, "stone_bricks")
        r.put(px, 6, pz, "blue_ice")
        r.lantern(px, 7, pz)

    # Glowing frost rune accents in the dais floor & strictly clear portal bay
    for fx, fz in ((9, 8), (16, 8), (9, 17), (16, 17)):
        r.put(fx, 2, fz, "sea_lantern")
    r.clear(10, 3, 9, 16, 9, 16)
