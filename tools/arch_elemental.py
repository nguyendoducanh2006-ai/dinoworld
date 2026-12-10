"""Distinct, multi-story elemental & marine ancient architecture builders."""
import math

from ancient_architecture import AIR


def _clamp_box(r, x0, y0, z0, x1, y1, z1, block, props=None):
    xa, xb = max(0, min(x0, x1)), min(r.width - 1, max(x0, x1))
    ya, yb = max(0, min(y0, y1)), min(62, max(y0, y1))
    za, zb = max(0, min(z0, z1)), min(r.depth - 1, max(z0, z1))
    if xa <= xb and ya <= yb and za <= zb:
        r.box(xa, ya, za, xb, yb, zb, block, props)


def _stepped_path(r, waypoints, width=3, block="polished_blackstone_bricks",
                  trim_block="gilded_blackstone", rail_block=None, headroom=4, lantern_every=7):
    """Carve and pave a guaranteed 4-connected BFS-walkable stepped path along 3D waypoints."""
    hw = width // 2
    steps = []
    for i in range(len(waypoints) - 1):
        x0, y0, z0 = waypoints[i]
        x1, y1, z1 = waypoints[i + 1]
        dx = x1 - x0
        dz = z1 - z0
        total_h = abs(dx) + abs(dz)
        if total_h == 0:
            continue
        cx, cz = x0, z0
        step_idx = 0
        # Interleave X and Z cardinal steps so path stays smooth and diagonal-safe
        while cx != x1 or cz != z1:
            rem_x = abs(x1 - cx)
            rem_z = abs(z1 - cz)
            if rem_x >= rem_z and cx != x1:
                cx += 1 if x1 > cx else -1
            elif cz != z1:
                cz += 1 if z1 > cz else -1
            step_idx += 1
            cy = round(y0 + (y1 - y0) * (step_idx / total_h))
            steps.append((cx, cy, cz))

    if not steps:
        return
    # Clamp height delta between consecutive cardinal steps to at most 1
    smoothed = [waypoints[0]]
    for sx, sy, sz in steps:
        py = smoothed[-1][1]
        if sy > py + 1:
            sy = py + 1
        elif sy < py - 1:
            sy = py - 1
        smoothed.append((sx, sy, sz))

    for idx, (px, py, pz) in enumerate(smoothed):
        for ox in range(-hw, hw + 1):
            for oz in range(-hw, hw + 1):
                wx, wz = px + ox, pz + oz
                if not (0 <= wx < r.width and 0 <= wz < r.depth):
                    continue
                is_edge = (abs(ox) == hw or abs(oz) == hw) and hw >= 1
                surf = trim_block if (trim_block and is_edge and idx % 4 == 0) else block
                # Support column beneath walkway down to at least y=0
                _clamp_box(r, wx, max(0, py - 4), wz, wx, py - 1, wz, block)
                r.put(wx, py, wz, surf)
                for hy in range(1, headroom + 1):
                    if py + hy < 63:
                        r.put(wx, py + hy, wz, AIR)
        if rail_block and idx % lantern_every == 0:
            rx, rz = px - hw - 1, pz
            if 0 <= rx < r.width and 0 <= rz < r.depth and py + 2 < 63:
                _clamp_box(r, rx, max(0, py - 3), rz, rx, py, rz, block)
                r.put(rx, py + 1, rz, rail_block)
                r.lantern(rx, py + 2, rz)


def _diagonal_spike(r, x0, y0, z0, vx, vy, vz, length, r0, r1,
                    core_block, shell_block, accent_block=None, facet_seed=0):
    """Build a jagged faceted diagonal crystal or ice spike."""
    norm = math.sqrt(vx * vx + vy * vy + vz * vz)
    ux, uy, uz = vx / norm, vy / norm, vz / norm
    steps = int(length * 2.5) + 1
    for s in range(steps):
        t = (s / max(1, steps - 1)) * length
        cx = x0 + ux * t
        cy = y0 + uy * t
        cz = z0 + uz * t
        rad = r0 + (r1 - r0) * (t / max(1.0, length))
        if rad < 0.45:
            continue
        ir = int(math.ceil(rad)) + 1
        for x in range(int(cx) - ir, int(cx) + ir + 1):
            for y in range(int(cy) - ir, int(cy) + ir + 1):
                for z in range(int(cz) - ir, int(cz) + ir + 1):
                    if not (0 <= x < r.width and 0 <= z < r.depth and 0 <= y < 63):
                        continue
                    dx, dy, dz = x - cx, y - cy, z - cz
                    # Faceted diamond/hexagonal cross-section
                    oct_d = max(abs(dx), abs(dz), (abs(dx) + abs(dz)) * 0.72)
                    d3 = math.sqrt(oct_d * oct_d + dy * dy * 0.7)
                    flute = 0.25 * math.sin(math.atan2(dz, dx) * 3.0 + facet_seed + t * 0.15)
                    eff = rad + flute
                    if d3 <= eff:
                        if d3 <= eff - 1.15:
                            b = core_block
                        elif accent_block and ((x + y * 2 + z + facet_seed) % 7 == 0):
                            b = accent_block
                        else:
                            b = shell_block
                        r.put(x, y, z, b)


# ---------------------------------------------------------------------------
# 1. Prehistoric Volcano (80x80, volcanic)
# ---------------------------------------------------------------------------

def build_volcano(r):
    """Jagged asymmetric volcanic caldera split by a glowing lava fissure,
    crossed by a catenary basalt suspension bridge to a cantilevered obsidian forge."""
    w, d = r.width, r.depth  # 80 x 80
    cx, cz = 38, 36

    # 1. Asymmetric jagged volcanic caldera terrain + magma lake + SE/NW lava fissure
    for x in range(w):
        for z in range(d):
            dx, dz = x - cx, z - cz
            dist = math.hypot(dx, dz)
            # Organic outer basalt skirt (no square picture frame!)
            edge_dist = min(x, w - 1 - x, z, d - 1 - z)
            if edge_dist < 2 or dist >= 38.5:
                if edge_dist >= 1 and dist < 44.0 + 3.0 * math.sin(math.atan2(dz, dx) * 5.0):
                    _clamp_box(r, x, 0, z, x, 2, z, "dinoworld:volcanic_basalt")
                elif x <= 5 or x >= w - 6 or z <= 5 or z >= d - 6:
                    _clamp_box(r, x, 0, z, x, 2, z, "dinoworld:volcanic_basalt")
                continue

            ang = math.atan2(dz, dx)
            # 6 jagged radial mountain ribs + high-frequency crags
            ridge = (
                4.2 * math.sin(ang * 5.0 + 0.5)
                + 2.4 * math.cos(ang * 9.0 - 0.9)
                + 1.5 * math.sin(x * 0.31) * math.cos(z * 0.27)
            )
            # Strong asymmetry: NW peak towers to y~52, East cliff ~34, SW gentle slope ~22
            asym = -7.0 * (dx / 38.0) - 9.0 * (dz / 38.0)
            if dx > 8 and abs(dz) < 16:
                asym += 5.5  # East cliff anchor for cantilevered forge

            # Caldera profile: outer slope rising to sharp rim at dist~18, plunging inside
            if dist >= 18.0:
                outer = max(0.0, (38.5 - dist) / 20.5)
                h = int(2 + (outer ** 1.1) * (31.0 + asym + ridge))
            else:
                inner = dist / 18.0
                rim_h = 33.0 + asym + ridge
                h = int(11 + (inner ** 1.8) * max(4.0, rim_h - 11.0))

            # Diagonal glowing lava fissure slicing NW -> center -> SE breach + open bridge chasm
            fissure_curve = (dx * 0.86 - dz * 0.50) + 2.6 * math.sin(z * 0.16)
            in_chasm_band = (10 <= z <= 75) and (15 <= x <= 62) and abs(fissure_curve) < 4.3
            in_bridge_gap = (24 <= x <= 52) and (29 <= z <= 47)
            in_caldera_pool = dist < 13.5

            if in_caldera_pool or in_chasm_band or in_bridge_gap:
                # Carve deep glowing magma floor so suspension bridge visibly spans an abyss
                pool_y = 12 if dist < 17 else max(3, int(12 - (dist - 17) * 0.5))
                if in_bridge_gap and dist >= 15:
                    pool_y = min(pool_y, 10)
                _clamp_box(r, x, 0, z, x, max(1, pool_y - 2), z, "obsidian")
                for ly in range(max(2, pool_y - 1), pool_y + 1):
                    r.put(x, ly, z, "magma_block" if (x + z) % 5 == 0 else "minecraft:lava")
                continue

            h = max(2, min(55, h))
            for y in range(h + 1):
                if y < h - 3:
                    b = "dinoworld:volcanic_basalt"
                elif y < h:
                    b = "blackstone" if (x + y + z) % 4 else "dinoworld:volcanic_basalt"
                else:
                    if h > 40 and (x + z) % 4 == 0:
                        b = "obsidian"
                    elif h > 28 and (x * 3 + z) % 7 == 0:
                        b = "magma_block"
                    else:
                        b = "dinoworld:volcanic_basalt" if (x + z) % 3 else "blackstone"
                r.put(x, y, z, b)

    # 2. Vertical Lava Fall pouring down the high NW inner caldera wall into magma lake
    for y in range(15, 39):
        for lx in range(28, 31):
            lz = 23 + (38 - y) // 8
            r.put(lx, y, lz, "minecraft:lava")
            r.put(lx, y, lz - 1, "obsidian")
    _clamp_box(r, 27, 37, 21, 31, 40, 23, "gilded_blackstone")
    r.put(29, 39, 22, "minecraft:lava")

    # 3. West Cliff Bastion (bridgehead citadel, x=14..23, z=33..45, floor y=22)
    _clamp_box(r, 14, 10, 33, 23, 22, 45, "dinoworld:volcanic_basalt")
    r.ring(14, 22, 33, 23, 45, "gilded_blackstone")
    r.clear(15, 23, 34, 22, 30, 44)
    # Bastion walls + upper crenellated watchtower
    for y in range(23, 31):
        r.ring(14, y, 33, 23, 45, "gilded_blackstone" if y in (26, 30) else "polished_blackstone_bricks")
    # Open doorways: South (from causeway) & East (onto suspension bridge)
    r.clear(17, 23, 44, 20, 27, 46)
    r.clear(22, 23, 37, 24, 28, 41)
    # Upper bastion lookout & jagged obsidian crown (y=31..46)
    _clamp_box(r, 15, 31, 34, 22, 31, 44, "polished_blackstone_bricks")
    for y in range(32, 38):
        r.ring(15, y, 34, 22, 44, "obsidian" if y == 37 else "cracked_polished_blackstone_bricks")
    for px in (15, 22):
        for pz in (34, 44):
            _clamp_box(r, px, 38, pz, px, 43, pz, "obsidian")
            r.put(px, 44, pz, "gilded_blackstone")
            r.lantern(px, 45, pz)
    r.put(18, 24, 34, "shroomlight")
    r.chest(18, 23, 38)

    # 4. Walkable South-West Stepped Basalt Causeway climbing from perimeter to West Bastion doorway
    _stepped_path(
        r,
        [(14, 2, 75), (15, 6, 65), (16, 12, 56), (18, 18, 49), (18, 22, 45), (18, 22, 43)],
        width=3,
        block="dinoworld:volcanic_basalt",
        trim_block="gilded_blackstone",
        rail_block="polished_blackstone_brick_wall",
        headroom=5,
        lantern_every=6,
    )

    # 5. Basalt Suspension Bridge spanning across the magma chasm (x=24..52, z=37..41)
    # Twin tall basalt/gilded-blackstone pylons at West (x=24) & East (x=52)
    for px in (24, 52):
        for pz in (36, 42):
            _clamp_box(r, px - 1, 13, pz - 1, px + 1, 36, pz + 1, "dinoworld:volcanic_basalt")
            r.put(px, 37, pz, "gilded_blackstone")
            r.put(px, 38, pz, "shroomlight")
            r.lantern(px, 39, pz)
        # Crossbar lintel overhead at y=33
        _clamp_box(r, px, 32, 37, px, 33, 41, "gilded_blackstone")

    # Catenary bridge deck (max 1 block step per X, cleared headroom)
    for x in range(24, 53):
        t = (x - 24) / 28.0
        y_deck = round(22 - 2.5 * math.sin(math.pi * t))
        # Deck & stone support curb
        _clamp_box(r, x, y_deck - 1, 37, x, y_deck - 1, 41, "polished_blackstone_bricks")
        for z in range(38, 41):
            b = "gilded_blackstone" if x % 5 == 0 and z in (38, 40) else "dinoworld:volcanic_basalt"
            r.put(x, y_deck, z, b)
        r.put(x, y_deck, 37, "polished_blackstone_bricks")
        r.put(x, y_deck, 41, "polished_blackstone_bricks")
        r.put(x, y_deck + 1, 37, "polished_blackstone_brick_wall")
        r.put(x, y_deck + 1, 41, "polished_blackstone_brick_wall")
        r.clear(x, y_deck + 1, 38, x, y_deck + 5, 40)

        # Catenary suspension cables & vertical iron-bar hangers
        y_cable = round(36 - 11.0 * math.sin(math.pi * t))
        for z in (36, 42):
            r.put(x, y_cable, z, "chain" if x % 2 else "iron_bars")
            if x % 4 == 0:
                for hy in range(y_deck + 2, y_cable):
                    r.put(x, hy, z, "chain")
                r.lantern(x, y_deck + 2, 37 if z == 36 else 41)

    # 6. Cantilevered Obsidian Forge clinging off the East cliff wall (x=50..66, z=28..45)
    # Heavy diagonal cantilever struts under the overhanging forge deck
    for sz in (30, 35, 40, 44):
        for step in range(9):
            sx = 60 - step
            sy = 14 + step
            _clamp_box(r, sx, sy, sz, sx + 1, sy + 1, sz, "obsidian" if step % 2 else "gilded_blackstone")

    # Forge platform & arched chamber (y=22..33)
    _clamp_box(r, 51, 21, 29, 65, 22, 44, "obsidian")
    r.ring(51, 22, 29, 65, 44, "gilded_blackstone")
    r.clear(52, 23, 30, 64, 32, 43)
    for y in range(23, 33):
        r.ring(52, y, 30, 64, 43, "crying_obsidian" if y in (27, 32) else "obsidian")
    # Open West bridge portal into Forge
    r.clear(51, 23, 37, 53, 28, 41)
    # Side viewing embrasures over the chasm
    for z in (33, 41):
        r.clear(52, 25, z, 52, 27, z)
    # Glowing lava crucible & anvil hearth inside Forge
    _clamp_box(r, 59, 22, 33, 62, 22, 36, "magma_block")
    _clamp_box(r, 60, 23, 34, 61, 23, 35, "minecraft:lava")
    r.ring(59, 23, 33, 62, 36, "iron_bars")
    r.put(58, 23, 38, "blast_furnace", {"facing": "west", "lit": "true"})
    r.put(58, 23, 36, "anvil", {"facing": "north"})

    # Crooked volcanic obsidian smokestack rising off Forge roof (y=33..54)
    _clamp_box(r, 52, 33, 30, 64, 33, 43, "obsidian")
    r.ring(51, 33, 29, 65, 44, "gilded_blackstone")
    for y in range(34, 54):
        ox = (y - 34) // 6
        rx0, rz0 = 58 + ox // 2, 32
        r.ring(rx0, y, rz0, rx0 + 4, rz0 + 4, "obsidian" if y % 3 else "dinoworld:volcanic_basalt")
        if y in (36, 44, 51):
            r.put(rx0 + 2, y, rz0 + 2, "shroomlight")
    r.put(61, 53, 34, "minecraft:lava")

    # Forge Chest 2 (reachable straight off suspension bridge!)
    r.chest(56, 23, 40)


# ---------------------------------------------------------------------------
# 2. Meteor Impact Crater (72x72, volcanic)
# ---------------------------------------------------------------------------

def build_crater(r):
    """Blasted impact crater with a massive diagonally-tilted amethyst/obsidian meteor shard,
    broken Stonehenge megalith ring, and asymmetric cantilevered rim observatory."""
    w, d = r.width, r.depth  # 72 x 72
    cx, cz = 35, 35

    # 1. Crater bowl + asymmetric ejecta rim + radial meteorite streaks
    for x in range(w):
        for z in range(d):
            dx, dz = x - cx, z - cz
            dist = math.hypot(dx, dz)
            edge_dist = min(x, w - 1 - x, z, d - 1 - z)
            if edge_dist < 1:
                continue
            if dist >= 35.0:
                if dist < 41.0 + 3.0 * math.sin(math.atan2(dz, dx) * 6.0) or edge_dist <= 5:
                    _clamp_box(r, x, 0, z, x, 2, z, "tuff" if (x + z) % 3 else "deepslate")
                continue

            ang = math.atan2(dz, dx)
            # Lower rim on South-East/South so isometric camera looks cleanly inside
            rim_bias = 3.5 if dz < 0 else -2.5
            if dx > 10 and dz < -4:
                rim_bias += 3.0  # Higher NE rim for observatory anchor
            rim_wave = 1.6 * math.sin(ang * 7.0) + 1.1 * math.cos(x * 0.25 + z * 0.21)
            rim_peak = 9.0 + rim_bias + rim_wave
            rim_bump = rim_peak * math.exp(-((dist - 24.5) / 5.2) ** 2)
            bowl = 2.0 + rim_bump
            if dist < 21.0:
                bowl = max(2.0, min(bowl, 2.0 + ((dist / 21.0) ** 1.6) * 7.0))
            h = max(2, min(20, int(bowl)))

            # Radial ejecta & crystal fracture rays
            ray = abs(math.sin(ang * 6.0 + 0.3)) < 0.14
            for y in range(h + 1):
                if y < h - 1:
                    b = "deepslate"
                elif y == h:
                    if dist < 11.5 and (x + z) % 5 == 0:
                        b = "amethyst_block"
                    elif ray and dist < 29:
                        b = "dinoworld:meteorite_rock"
                    elif dist < 14 and (x * 3 + z * 5) % 11 == 0:
                        b = "crying_obsidian"
                    else:
                        b = "tuff" if (x + z) % 3 else "basalt"
                else:
                    b = "dinoworld:meteorite_rock" if ray else "deepslate"
                r.put(x, y, z, b)

    # 2. Walkable South crater approach path over rim down into the basin
    _stepped_path(
        r,
        [(35, 3, 67), (35, 5, 59), (35, 6, 54), (35, 4, 47), (35, 3, 41)],
        width=3,
        block="polished_blackstone_bricks",
        trim_block="tuff",
        rail_block=None,
        headroom=5,
    )

    # 3. Massive Diagonally-Tilted Amethyst / Obsidian Meteor Shard piercing center
    # Main giant tilted shard leaning NW (-X, -Z) up to y ~ 47
    _diagonal_spike(
        r, cx, 2, cz, -0.42, 1.0, -0.28,
        length=45.0, r0=4.7, r1=0.75,
        core_block="amethyst_block",
        shell_block="obsidian",
        accent_block="crying_obsidian",
        facet_seed=1,
    )
    # Exposed glowing amethyst & shroomlight crystal ribs along the meteor shard
    _diagonal_spike(
        r, cx + 1, 5, cz + 1, -0.42, 1.0, -0.28,
        length=30.0, r0=2.3, r1=0.5,
        core_block="shroomlight",
        shell_block="amethyst_block",
        accent_block="purple_stained_glass",
        facet_seed=3,
    )
    # 3 secondary explosive splinter shards
    for vx, vy, vz, ln, r_base in (
        (0.55, 1.0, -0.25, 17.0, 2.2),
        (-0.22, 1.0, 0.56, 15.0, 2.0),
        (0.32, 1.0, 0.44, 13.0, 1.9),
    ):
        _diagonal_spike(
            r, cx, 3, cz, vx, vy, vz,
            length=ln, r0=r_base, r1=0.45,
            core_block="amethyst_block",
            shell_block="dinoworld:meteorite_rock",
            accent_block="crying_obsidian",
            facet_seed=int(ln),
        )
    # Impact crater collar with embedded ancient_debris & scorched meteorite_rock (after spikes)
    for dx in range(-6, 7):
        for dz in range(-6, 7):
            dd = math.hypot(dx, dz)
            if 4.2 <= dd <= 6.2:
                r.put(cx + dx, 2, cz + dz, "ancient_debris" if (dx * 3 + dz * 5) % 4 == 0 else "dinoworld:meteorite_rock")
                if (dx + dz) % 3 == 0:
                    r.put(cx + dx, 3, cz + dz, "crying_obsidian" if (dx + dz) % 2 else "ancient_debris")

    # 4. Broken Stonehenge-like Megalith Ring (radius ~ 16.5 around crater)
    ring_r = 16.5
    for idx in range(8):
        ang = idx * (math.pi / 4.0) + 0.18
        mx = int(round(cx + math.cos(ang) * ring_r))
        mz = int(round(cz + math.sin(ang) * ring_r))
        # Find local ground y
        gy = 3
        for ty in range(18, 1, -1):
            if r.cells.get((mx, ty, mz), (AIR,))[0] != AIR:
                gy = ty
                break
        # Tangent vector for trilithon twin piers
        tx, tz = -math.sin(ang), math.cos(ang)
        p1x, p1z = int(round(mx - tx * 2.2)), int(round(mz - tz * 2.2))
        p2x, p2z = int(round(mx + tx * 2.2)), int(round(mz + tz * 2.2))

        if idx in (0, 2, 4, 6):
            # Standing intact trilithon arch
            mh = 9 if idx % 4 == 0 else 8
            for px, pz in ((p1x, p1z), (p2x, p2z)):
                _clamp_box(r, px - 1, gy - 1, pz - 1, px + 1, gy + mh, pz + 1, "deepslate_bricks")
                r.put(px, gy + mh, pz, "gilded_blackstone")
            # Horizontal stone lintel across top
            for s in range(-3, 4):
                lx = int(round(mx + tx * s))
                lz = int(round(mz + tz * s))
                _clamp_box(r, lx - 1, gy + mh + 1, lz - 1, lx + 1, gy + mh + 2, lz + 1, "polished_basalt")
                if abs(s) == 3:
                    r.lantern(lx, gy + mh + 3, lz)
        else:
            # Broken/snapped pillar + fallen tilted lintel on crater floor
            _clamp_box(r, p1x - 1, gy - 1, p1z - 1, p1x + 1, gy + 5, p1z + 1, "deepslate_bricks")
            r.put(p1x, gy + 6, p1z, "cracked_polished_blackstone_bricks")
            _clamp_box(r, p2x - 1, gy - 1, p2z - 1, p2x + 1, gy + 2, p2z + 1, "tuff")
            # Fallen broken stone slab leaning inward
            for k in range(5):
                fx = int(round(p2x - math.cos(ang) * k))
                fz = int(round(p2z - math.sin(ang) * k))
                fy = gy + max(0, 2 - k // 2)
                _clamp_box(r, fx, fy, fz, fx + 1, fy + 1, fz + 1, "polished_basalt")

    # 5. Asymmetric Cantilevered Rim Observatory (North-East Rim, x=46..64, z=9..26)
    # Solid rim anchorage plinth (x=49..62, z=10..22, y=9..20)
    _clamp_box(r, 49, 9, 10, 62, 20, 22, "deepslate_bricks")
    # Cantilevered observation deck jutting over crater abyss (x=40..62, z=14..24, y=21)
    for step in range(8):
        sx = 49 - step
        sy = 14 + step
        _clamp_box(r, sx, sy, 15, sx + 1, sy + 1, 16, "oxidized_copper")
        _clamp_box(r, sx, sy, 22, sx + 1, sy + 1, 23, "oxidized_copper")
    _clamp_box(r, 40, 21, 14, 62, 21, 24, "polished_blackstone_bricks")
    r.clear(40, 22, 14, 62, 29, 24)
    # Railing around cantilevered balcony
    r.ring(40, 22, 14, 50, 24, "polished_blackstone_brick_wall")
    r.clear(49, 22, 15, 51, 26, 23)  # Open from rotunda onto deck
    r.lantern(40, 23, 14)
    r.lantern(40, 23, 24)

    # Octagonal Astronomical Rotunda (center 56, 16, y=22..33) + Slotted Copper Dome (y=34..43)
    ox, oz = 56, 16
    for y in range(22, 34):
        for x in range(ox - 6, ox + 7):
            for z in range(oz - 6, oz + 7):
                od = max(abs(x - ox), abs(z - oz), (abs(x - ox) + abs(z - oz)) * 0.72)
                if 5.2 <= od <= 6.5:
                    # Leave staircase entrance open on South/West
                    if (z >= oz + 4 and abs(x - ox) <= 2 and y <= 26) or (x <= ox - 5 and abs(z - oz) <= 2 and y <= 26):
                        continue
                    if 25 <= y <= 29 and (abs(x - ox) <= 1 or abs(z - oz) <= 1):
                        r.put(x, y, z, "cyan_stained_glass")
                    else:
                        r.put(x, y, z, "oxidized_copper" if y in (22, 28, 33) else "deepslate_bricks")
    # Slotted Observatory Dome (open slit on SW side facing meteor shard!)
    for dy in range(10):
        rr = 6.2 * math.sqrt(max(0.0, 1.0 - (dy / 10.0) ** 2))
        for x in range(ox - 6, ox + 7):
            for z in range(oz - 6, oz + 7):
                dd = math.hypot(x - ox, z - oz)
                if rr - 1.3 <= dd <= rr + 0.5:
                    # Open dome slit toward (-X, +Z) facing the meteor
                    if (x - ox) < 0 and (z - oz) > -1 and abs((x - ox) + (z - oz)) <= 3:
                        continue
                    r.put(x, 34 + dy, z, "copper_block" if dy % 3 == 0 else "oxidized_copper")
    # Giant Brass/Copper Telescope barrel aiming toward the meteor shard (starts above y=26!)
    _diagonal_spike(
        r, ox, 28, oz, -0.75, 0.55, 0.72,
        length=14.0, r0=1.2, r1=1.45,
        core_block="amethyst_block",
        shell_block="copper_block",
        accent_block="oxidized_copper",
        facet_seed=9,
    )

    # Approach staircases carved cleanly up onto the y=21 observatory deck
    _stepped_path(
        r,
        [(43, 4, 30), (49, 10, 26), (55, 16, 24), (56, 21, 20)],
        width=3,
        block="deepslate_bricks",
        trim_block="oxidized_copper",
        rail_block="polished_blackstone_brick_wall",
        headroom=5,
        lantern_every=5,
    )
    _stepped_path(
        r,
        [(67, 3, 18), (64, 10, 18), (61, 16, 18), (59, 21, 18)],
        width=3,
        block="deepslate_bricks",
        trim_block="oxidized_copper",
        rail_block=None,
        headroom=5,
    )
    r.clear(ox - 4, 22, oz - 4, ox + 4, 26, oz + 4)

    # 6. Two reachable chests
    # Chest 1: Relic plinth beside meteor base on crater floor
    _clamp_box(r, 38, 2, 40, 40, 3, 42, "crying_obsidian")
    r.put(38, 4, 42, "amethyst_block")
    r.chest(39, 4, 41)
    # Chest 2: Inside Cantilevered Rim Observatory upper deck
    r.chest(54, 22, 16)


# ---------------------------------------------------------------------------
# 3. Frozen Mammoth Cavern (68x64, ice)
# ---------------------------------------------------------------------------

def build_mammoth_cavern(r):
    """Jagged asymmetric glacial ravine formed by diagonal tilted blue-ice spikes
    and overhanging ice ribs with hanging icicles framing a giant woolly mammoth effigy."""
    w, d = r.width, r.depth  # 68 x 64

    def ravine_cx(z):
        return 33.0 - 0.14 * (z - 32.0) + 2.0 * math.sin(z * 0.11)

    # 1. Asymmetric glacial canyon cliffs & snow/ice cavern floor
    for x in range(w):
        for z in range(d):
            rcx = ravine_cx(z)
            dx = x - rcx
            adx = abs(dx)

            # Ravine width widens at South mouth (z > 46) for clear entrance & camera view
            mouth_flare = max(0.0, (z - 42.0) * 0.45)
            half_floor = 11.5 + mouth_flare
            if adx <= half_floor:
                # Walkable ravine floor (y=2..3)
                _clamp_box(r, x, 0, z, x, 2, z, "packed_ice")
                fy = 3 if (x + z) % 7 == 0 and adx > 7 else 2
                if fy == 3:
                    r.put(x, 3, z, "snow_block")
                elif (x * 3 + z * 5) % 13 == 0:
                    r.put(x, 2, z, "dinoworld:ancient_glacier_ice")
                continue

            # Outer perimeter skirt walkable at y=2..3
            if x <= 4 or x >= w - 5 or z <= 4 or z >= d - 5:
                _clamp_box(r, x, 0, z, x, 2, z, "snow_block")
                continue

            # Asymmetric jagged canyon cliffs rising steeply on both flanks, tapering smoothly at outer edges
            wall_t = min(1.0, (adx - half_floor) / 14.0)
            ridge_noise = 2.8 * math.sin(z * 0.24 + dx * 0.15) + 1.8 * math.cos(x * 0.31)
            # East cliff is taller & steeper than West cliff
            max_h = (36.0 if dx > 0 else 29.0) + ridge_noise
            # Smoothly slope outer edges down toward perimeter instead of flat-sliced cliff ends
            outer_fade = min(
                1.0,
                max(0.0, (x - 4.0) / 8.0),
                max(0.0, (w - 5.0 - x) / 8.0),
                max(0.0, (z - 4.0) / 8.0),
                max(0.0, (d - 5.0 - z) / 10.0),
            )
            south_fade = max(0.2, 1.0 - max(0.0, (z - 42.0) / 16.0))
            h = int(2 + (wall_t ** 0.72) * max_h * south_fade * outer_fade)
            h = max(2, min(40, h))

            # Carve East expedition ledge at x=43..50, z=20..36, y=7
            if 43 <= x <= 50 and 20 <= z <= 36:
                _clamp_box(r, x, 0, z, x, 6, z, "packed_ice")
                r.put(x, 7, z, "spruce_planks")
                continue

            for y in range(h + 1):
                if y < 6 and (x + y * 3 + z) % 11 == 0:
                    b = "dinoworld:ice_age_fossil_ore"
                elif y < h - 3:
                    b = "deepslate" if y < 8 and (x + z) % 3 else "packed_ice"
                elif y < h:
                    b = "dinoworld:ancient_glacier_ice" if (x + y + z) % 3 else "blue_ice"
                else:
                    b = "snow_block" if h < 22 or (x + z) % 2 == 0 else "blue_ice"
                r.put(x, y, z, b)

    # 2. Diagonal Tilted Blue-Ice / Packed-Ice Spikes erupting from cliff rims (asymmetric!)
    spikes = [
        # West cliff spikes leaning inward/upward over the ravine
        (13, 14, 15, 0.58, 1.0, 0.12, 34.0, 4.2, 0.7, 1),
        (11, 12, 27, 0.65, 1.0, -0.10, 38.0, 4.5, 0.65, 2),
        (14, 10, 40, 0.55, 1.0, -0.18, 29.0, 3.8, 0.65, 3),
        (19, 14, 8, 0.35, 1.0, 0.40, 31.0, 3.6, 0.6, 4),
        # East cliff spikes towering higher & jaggedly tilted
        (55, 15, 14, -0.60, 1.0, 0.15, 40.0, 4.6, 0.7, 5),
        (56, 16, 26, -0.68, 1.0, -0.08, 42.0, 4.8, 0.7, 6),
        (53, 14, 38, -0.58, 1.0, -0.22, 35.0, 4.1, 0.65, 7),
        (48, 12, 48, -0.45, 1.0, -0.35, 25.0, 3.4, 0.6, 8),
        (47, 15, 9, -0.38, 1.0, 0.35, 33.0, 3.7, 0.6, 9),
    ]
    for sx, sy, sz, vx, vy, vz, ln, rb, rt, seed in spikes:
        _diagonal_spike(
            r, sx, sy, sz, vx, vy, vz, ln, rb, rt,
            core_block="blue_ice",
            shell_block="dinoworld:ancient_glacier_ice",
            accent_block="packed_ice",
            facet_seed=seed,
        )

    # 3. Natural Overhanging Ice Ribs + Hanging Icicles arching high over the ravine
    ribs = [
        (16, 33, 2, 1.4),
        (23, 36, -1, 1.6),
        (31, 38, 1, 1.5),
        (39, 34, 0, 1.4),
        (46, 31, -2, 1.2),
    ]
    for rz, peak_y, skew_z, thick in ribs:
        rcx = ravine_cx(rz)
        for rx in range(int(rcx - 16), int(rcx + 17)):
            t = (rx - rcx) / 16.0
            # Broken gap in the 4th rib for wild natural asymmetry
            if rz == 39 and -3 <= rx - rcx <= 2:
                continue
            arch_y = int(peak_y - (t * t) * 12.0 + math.sin(rx * 0.4) * 1.1)
            az = int(round(rz + skew_z * t))
            if not (0 <= rx < w and 0 <= az < d):
                continue
            for oy in range(int(thick + 1)):
                for oz in range(-1, 2):
                    if 0 <= az + oz < d and arch_y + oy < 62:
                        b = "blue_ice" if oy == 0 else "dinoworld:ancient_glacier_ice"
                        r.put(rx, arch_y + oy, az + oz, b)
            # Hanging icicles beneath the ice rib (kept y >= 24 so mammoth is clear!)
            if (rx * 5 + rz * 3) % 4 == 0:
                icicle_len = 3 + ((rx * 7 + rz) % 6)
                for dy in range(1, icicle_len + 1):
                    iy = arch_y - dy
                    if iy >= 23:
                        ib = "light_blue_stained_glass" if dy == icicle_len else ("ice" if dy > icicle_len - 2 else "packed_ice")
                        r.put(rx, iy, az, ib)
                if (rx + rz) % 8 == 0 and arch_y - 2 >= 24:
                    r.put(rx, arch_y - 1, az + 1, "soul_lantern", {"hanging": "true", "waterlogged": "false"})

    # 4. Giant Woolly Mammoth Effigy framed at center of ravine (x~32, z~29, facing South)
    mx, mz = 32, 28
    # Carved ancient glacier ice plinth at y=3 (keeping walkway clear around it)
    for x in range(mx - 8, mx + 9):
        for z in range(mz - 9, mz + 16):
            if math.hypot((x - mx) * 0.9, (z - mz - 2) * 0.7) <= 8.8:
                r.put(x, 3, z, "dinoworld:ancient_glacier_ice")

    # 4 heavy pillar legs (y=4..10)
    for lx in (mx - 4, mx + 3):
        for lz in (mz - 5, mz + 4):
            _clamp_box(r, lx - 1, 4, lz - 1, lx + 1, 10, lz + 1, "brown_wool")
            _clamp_box(r, lx - 1, 4, lz + 1, lx + 1, 4, lz + 1, "bone_block")

    # Massive hunched shaggy torso (ellipsoid with fossil ribcage exposure on West flank)
    for x in range(mx - 6, mx + 7):
        for y in range(8, 19):
            for z in range(mz - 7, mz + 7):
                # Sloping woolly shoulder hump
                shoulder_lift = max(0.0, (z - mz) * 0.25)
                ny = (y - (12.5 + shoulder_lift)) / 4.8
                nx = (x - mx) / 5.4
                nz = (z - mz) / 6.8
                if nx * nx + ny * ny + nz * nz <= 1.0:
                    # Exposed fossil ribcage on West side
                    if x <= mx - 4 and 10 <= y <= 14 and (z - mz) % 2 == 0:
                        b = "bone_block"
                    else:
                        b = "dark_oak_wood" if (x + y * 2 + z) % 7 == 0 else "brown_wool"
                    r.put(x, y, z, b)

    # High domed shaggy head & flapping ears (z = mz+6 .. mz+12)
    for x in range(mx - 4, mx + 5):
        for y in range(12, 23):
            for z in range(mz + 5, mz + 12):
                nx = (x - mx) / 3.8
                ny = (y - 16.8) / 4.8
                nz = (z - (mz + 8)) / 3.4
                if nx * nx + ny * ny + nz * nz <= 1.0:
                    r.put(x, y, z, "brown_wool")
    # Ears
    for sign in (-1, 1):
        _clamp_box(r, mx + sign * 4, 13, mz + 6, mx + sign * 5, 18, mz + 8, "brown_wool")
        r.put(mx + sign * 3, 16, mz + 11, "soul_lantern", {"hanging": "false", "waterlogged": "false"})

    # Long curving trunk sweeping down & curling up at tip
    trunk_pts = [
        (mx, 14, mz + 12), (mx, 12, mz + 13), (mx, 10, mz + 14),
        (mx, 8, mz + 15), (mx, 6, mz + 16), (mx, 6, mz + 17), (mx, 8, mz + 18),
    ]
    for tx, ty, tz in trunk_pts:
        _clamp_box(r, tx - 1, ty, tz, tx + 1, ty + 1, tz + 1, "brown_wool")

    # Twin colossal curved ivory tusks (sweeping out, down, forward, and skyward!)
    for sign in (-1, 1):
        for k in range(18):
            t = k / 17.0
            tx = int(round(mx + sign * (2.5 + 4.8 * math.sin(t * math.pi * 0.72))))
            ty = int(round(13.0 - 4.0 * math.sin(t * math.pi * 0.6) + 9.5 * (t ** 2.2)))
            tz = int(round(mz + 11 + k * 0.52))
            rad = 1 if k < 12 else 0
            b = "quartz_block" if k >= 14 else "bone_block"
            _clamp_box(r, tx - rad, ty - rad, tz, tx + rad, ty + rad, tz + rad, b)

    # Exposed ice-age fossil ore cluster near feet
    _clamp_box(r, 23, 3, 35, 25, 5, 37, "dinoworld:ice_age_fossil_ore")
    r.put(24, 6, 36, "soul_lantern")

    # 5. East wooden expedition staircase & campsite + 2 reachable chests
    _stepped_path(
        r,
        [(41, 3, 40), (43, 5, 37), (45, 7, 34)],
        width=3,
        block="spruce_planks",
        trim_block="oak_log",
        rail_block="spruce_fence",
        headroom=5,
    )
    # Clear East ledge platform headroom & add expedition campfire
    r.clear(43, 8, 20, 50, 14, 36)
    r.put(47, 8, 31, "soul_campfire", {"lit": "true", "signal_fire": "false", "waterlogged": "false", "facing": "west"})

    # Chest 1: Ravine floor beside mammoth front-left tusk
    r.chest(24, 4, 39)
    # Chest 2: East wooden expedition ledge overlooking mammoth
    r.chest(46, 8, 25)


# ---------------------------------------------------------------------------
# 4. Sunken Marine Lab (64x64, marine)
# ---------------------------------------------------------------------------

def build_marine_lab(r):
    """Octagonal stepped Atlantis temple & tall asymmetric lighthouse tower (y~54)
    + external kelp aqueduct arches, keeping lower dry chamber strictly sealed
    inside 16<=x<=48, 2<=y<=28, 13<=z<=59."""
    w, d = r.width, r.depth  # 64 x 64
    cx, cz = 32, 30

    # 1. Solid prismarine foundation y=0..2 across entire footprint (guarantees y=2 floor!)
    r.floor(2, 2, w - 3, d - 3, y=2, clear_h=0)
    # Perimeter walkway ring stays clear above y=2; carve shallow outer kelp pools around flanks
    for x, z_range in ((6, range(14, 48)), (7, range(14, 48)), (56, range(14, 48)), (57, range(14, 48))):
        for z in z_range:
            r.put(x, 2, z, "water")
            r.put(x, 1, z, "prismarine")

    # 2. Sealed Lower Dry Octagonal Atlantis Lab (strictly inside 17<=x<=47, 3<=y<=25, 14<=z<=45)
    # Two-block-thick octagonal hull prevents any 6-neighbor diagonal flood leak!
    for x in range(17, 48):
        for z in range(15, 46):
            dx, dz = abs(x - cx), abs(z - cz)
            if dx <= 15 and dz <= 15 and (dx + dz) <= 22:
                inner = (dx <= 12 and dz <= 12 and (dx + dz) <= 18)
                # Floor y=2 is already solid; seal ceiling y=21..25 solidly!
                for y in range(21, 26):
                    r.put(x, y, z, "dark_prismarine" if y in (21, 25) else "prismarine_bricks")
                if inner:
                    r.clear(x, 3, z, x, 20, z)
                else:
                    # 3-thick octagonal walls (y=3..20) with outer cyan stained glass lancet ribs
                    outer_face = (dx == 15 or dz == 15 or (dx + dz) == 22)
                    for y in range(3, 21):
                        if outer_face and 7 <= y <= 14 and (x + z) % 4 == 0:
                            b = "cyan_stained_glass"
                        elif y in (3, 11, 20):
                            b = "dark_prismarine"
                        else:
                            b = "prismarine_bricks"
                        r.put(x, y, z, b)

    # Decorative dry interior pillars & glowing sea_lantern chandeliers (keeping (32,8,28) AIR!)
    for px in (25, 39):
        for pz in (23, 37):
            _clamp_box(r, px, 3, pz, px, 20, pz, "dark_prismarine")
            r.put(px, 12, pz, "sea_lantern")
            r.put(px, 20, pz, "sea_lantern")

    # 3. Sealed Airlock Corridor (z=43..59, x=28..36) with twin iron_door airlocks at z=46 and z=57
    r.clear(30, 3, 42, 34, 7, 58)
    _clamp_box(r, 28, 3, 45, 29, 9, 59, "dark_prismarine")
    _clamp_box(r, 35, 3, 45, 36, 9, 59, "dark_prismarine")
    _clamp_box(r, 28, 8, 45, 36, 9, 59, "dark_prismarine")
    # Solid glass & prismarine bulkheads sealing z=46 and z=57 across entire corridor
    for z in (46, 57):
        _clamp_box(r, 29, 3, z, 35, 8, z, "cyan_stained_glass")
        r.put(32, 3, z, "iron_door",
              {"half": "lower", "facing": "north", "hinge": "left", "open": "false", "powered": "false"})
        r.put(32, 4, z, "iron_door",
              {"half": "upper", "facing": "north", "hinge": "left", "open": "false", "powered": "false"})
        r.put(31, 5, z, "sea_lantern")
        r.put(33, 5, z, "sea_lantern")
    for pz in (45, 47, 56, 58):
        r.put(32, 3, pz, "stone_pressure_plate", {"powered": "false"})
    # Ensure South plaza outside airlock (z=58..61) is clear & walkable from perimeter
    r.clear(29, 3, 58, 35, 8, 61)
    r.put(29, 3, 59, "sea_lantern")
    r.put(35, 3, 59, "sea_lantern")

    # Dry chamber lab equipment & 2 reachable chests
    r.put(27, 3, 22, "dinoworld:dna_analyzer", {"facing": "south"})
    r.put(37, 3, 22, "quartz_block")
    r.put(37, 4, 22, "sea_lantern")
    r.chest(25, 3, 21)
    r.chest(39, 3, 21)

    # 4. Upper Stepped Octagonal Atlantis Temple Tiers (perched safely atop y=25 ceiling!)
    for tier_y, tier_h, rad, wall_r in ((26, 8, 11, 8), (34, 7, 7, 5)):
        for x in range(cx - rad, cx + rad + 1):
            for z in range(cz - rad, cz + rad + 1):
                dx, dz = abs(x - cx), abs(z - cz)
                if dx <= rad and dz <= rad and (dx + dz) <= int(rad * 1.45):
                    # Terrace floor & cornice
                    r.put(x, tier_y, z, "dark_prismarine" if (dx == rad or dz == rad or dx + dz >= int(rad * 1.45) - 1) else "prismarine_bricks")
                    # Outer colonnade pillars every 3 blocks
                    if (dx == rad or dz == rad or dx + dz == int(rad * 1.45)) and (x + z) % 3 == 0:
                        _clamp_box(r, x, tier_y + 1, z, x, tier_y + tier_h - 1, z, "prismarine_bricks")
                        r.put(x, tier_y + tier_h, z, "sea_lantern" if (x + z) % 6 == 0 else "dark_prismarine")
                    # Recessed inner glowing sanctuary drum
                    if dx <= wall_r and dz <= wall_r and (dx + dz) <= int(wall_r * 1.45):
                        on_drum = (dx == wall_r or dz == wall_r or dx + dz >= int(wall_r * 1.45) - 1)
                        if on_drum:
                            for y in range(tier_y + 1, tier_y + tier_h):
                                b = "cyan_stained_glass" if (tier_y + 2 <= y <= tier_y + tier_h - 2 and (x + z) % 2) else "prismarine_bricks"
                                r.put(x, y, z, b)
                        r.put(x, tier_y + tier_h, z, "dark_prismarine")

    # Stepped Octagonal Atlantis Pyramid Crown (y=41..47)
    for step in range(6):
        sr = 5 - step
        sy = 41 + step
        for x in range(cx - sr, cx + sr + 1):
            for z in range(cz - sr, cz + sr + 1):
                dx, dz = abs(x - cx), abs(z - cz)
                if dx <= sr and dz <= sr and (dx + dz) <= int(sr * 1.45) + 1:
                    r.put(x, sy, z, "sea_lantern" if step == 5 else ("dark_prismarine" if step % 2 == 0 else "prismarine_bricks"))
    r.put(cx, 47, cz, "sea_lantern")

    # 5. Tall Asymmetric Atlantis Lighthouse Tower on NE flank (center (53, 12), y=3..55)
    # Placed on NE flank so its soaring spire separates cleanly from the central octagonal temple!
    lx, lz = 53, 12
    for y in range(3, 45):
        # Taper from radius 5 at base to radius 3 above y=26
        rad = 5 if y < 14 else (4 if y < 28 else 3)
        for x in range(lx - rad, lx + rad + 1):
            for z in range(lz - rad, lz + rad + 1):
                dx, dz = abs(x - lx), abs(z - lz)
                if dx <= rad and dz <= rad and (dx + dz) <= int(rad * 1.45) + 1:
                    # Keep strictly outside 16<=x<=48, 13<=z<=59 dry bounds!
                    if x <= 48 and z >= 13:
                        continue
                    on_shell = (dx == rad or dz == rad or dx + dz >= int(rad * 1.45))
                    if on_shell:
                        # Spiral sea_lantern stripe climbing the lighthouse!
                        ang_band = int((math.atan2(z - lz, x - lx) + math.pi) * 2.5)
                        if (y + ang_band) % 7 == 0:
                            b = "sea_lantern"
                        elif y % 8 == 0:
                            b = "dark_prismarine"
                        else:
                            b = "prismarine_bricks"
                        r.put(x, y, z, b)
                    elif y % 8 == 0:
                        r.put(x, y, z, "dark_prismarine")
    # Lighthouse projecting gallery & blazing beacon lantern room (y=45..55)
    _clamp_box(r, lx - 4, 45, lz - 4, lx + 4, 45, lz + 4, "dark_prismarine")
    r.ring(lx - 4, 46, lz - 4, lx + 4, lz + 4, "prismarine_wall")
    for y in range(46, 51):
        r.ring(lx - 2, y, lz - 2, lx + 2, lz + 2, "cyan_stained_glass")
        _clamp_box(r, lx - 1, y, lz - 1, lx + 1, y, lz + 1, "shroomlight" if y in (47, 49) else "sea_lantern")
    _clamp_box(r, lx - 3, 51, lz - 3, lx + 3, 51, lz + 3, "dark_prismarine")
    _clamp_box(r, lx - 2, 52, lz - 2, lx + 2, 52, lz + 2, "prismarine_bricks")
    _clamp_box(r, lx - 1, 53, lz - 1, lx + 1, 53, lz + 1, "dark_prismarine")
    _clamp_box(r, lx, 54, lz, lx, 55, lz, "sea_lantern")

    # High arched skybridge linking Lighthouse (53,12) to Upper Temple terrace (y=26)
    _clamp_box(r, 40, 25, 16, 51, 25, 20, "dark_prismarine")
    r.skybridge(39, 18, 51, 16, y=26, width=3)

    # 6. External Kelp Aqueduct Arches (East flank x=53..57, z=20..52 & SW flank x=8..24, z=49..53)
    # East Aqueduct carrying elevated water channel at y=16 out from lighthouse flank
    for z in range(20, 53):
        # Arched masonry supports every 8 blocks
        in_pier = (z - 20) % 8 <= 1
        for x in (53, 57):
            if in_pier:
                _clamp_box(r, x, 3, z, x, 15, z, "dark_prismarine")
            else:
                # Arch spandrels near top
                arch_d = min((z - 20) % 8, 8 - ((z - 20) % 8))
                if arch_d <= 3:
                    _clamp_box(r, x, 12 + arch_d, z, x, 15, z, "prismarine_bricks")
        # Aqueduct water trough at y=15..17
        _clamp_box(r, 53, 15, z, 57, 15, z, "dark_prismarine")
        _clamp_box(r, 54, 16, z, 56, 16, z, "water")
        r.put(53, 16, z, "prismarine_bricks")
        r.put(57, 16, z, "prismarine_bricks")
        r.put(53, 17, z, "prismarine_wall" if z % 2 == 0 else AIR)
        r.put(57, 17, z, "prismarine_wall" if z % 2 == 0 else AIR)
        if z % 8 == 0:
            r.put(53, 17, z, "sea_lantern")
            r.put(57, 17, z, "sea_lantern")

    # South-West Aqueduct Spur (x=8..25, z=50..54, y=14)
    for x in range(8, 25):
        in_pier = (x - 8) % 8 <= 1
        for z in (50, 54):
            if in_pier:
                _clamp_box(r, x, 3, z, x, 13, z, "dark_prismarine")
            else:
                arch_d = min((x - 8) % 8, 8 - ((x - 8) % 8))
                if arch_d <= 3:
                    _clamp_box(r, x, 10 + arch_d, z, x, 13, z, "prismarine_bricks")
        _clamp_box(r, x, 13, 50, x, 13, 54, "dark_prismarine")
        _clamp_box(r, x, 14, 51, x, 14, 53, "water")
        r.put(x, 14, 50, "prismarine_bricks")
        r.put(x, 14, 54, "prismarine_bricks")

    # Lush external ancient_kelp groves under & beside the aqueducts
    kelp_spots = [
        (6, 16, 4), (7, 22, 5), (6, 28, 4), (7, 35, 5), (6, 42, 4),
        (56, 15, 5), (57, 21, 4), (56, 29, 5), (57, 36, 4), (56, 44, 5),
        (11, 52, 4), (19, 52, 4),
    ]
    for kx, kz, kh in kelp_spots:
        for ky in range(3, 3 + kh):
            r.put(kx, ky, kz, "dinoworld:ancient_kelp")
        r.put(kx + (1 if kx < 32 else -1), 3, kz, "sea_lantern")
