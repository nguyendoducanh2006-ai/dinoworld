"""Authored, traversable Sculk Abyss architecture matching the winding cavern-ruins vista."""
import math
from generate_expansion import ROOT, rid, write
from generate_paleo_sites import _save_template, structure, write_preview_sheet
import export_ancient_structures as bb


class Masonry:
    def __init__(self, w, d, max_h=64):
        self.width = w
        self.depth = d
        self.max_h = max_h
        self.cells = {}

    def put(self, x, y, z, b="deepslate_bricks", props=None):
        if 0 <= x < self.width and 0 <= z < self.depth and 0 <= y < self.max_h:
            if ":" not in b:
                b = "minecraft:" + b
            self.cells[x, y, z] = (b, props, None)

    def box(self, x0, y0, z0, x1, y1, z1, b="deepslate_bricks", props=None):
        for x in range(min(x0, x1), max(x0, x1) + 1):
            for y in range(min(y0, y1), max(y0, y1) + 1):
                for z in range(min(z0, z1), max(z0, z1) + 1):
                    self.put(x, y, z, b, props)

    def clear(self, h=42, y0=17):
        self.box(0, y0, 0, self.width - 1, h, self.depth - 1, "air")

    def stone(self, x, y, z):
        h = (x * 13 + z * 7 + y * 5) % 19
        if h < 3:
            return "cracked_deepslate_bricks"
        if (x + z) % 6 == 0:
            return "deepslate_tiles"
        return "deepslate_bricks"

    def floor(self, x0, z0, x1, z1, y=16):
        self.box(x0, y - 2, z0, x1, y - 1, z1, "cobbled_deepslate")
        for x in range(x0, x1 + 1):
            for z in range(z0, z1 + 1):
                self.put(x, y, z, self.stone(x, y, z))

    def pillar(self, x, z, h=20, y=17, bone_base=True, hang_lantern=False, sculk_side="south"):
        self.box(x - 2, y - 1, z - 2, x + 2, y, z + 2, "polished_deepslate")
        if bone_base:
            for dx in (-2, 2):
                for dz in (-2, -1, 0, 1, 2):
                    self.put(x + dx, y, z + dz, "bone_block", {"axis": "y"})
            for dz in (-2, 2):
                for dx in (-1, 0, 1):
                    self.put(x + dx, y, z + dz, "bone_block", {"axis": "y"})
        self.box(x - 1, 0, z - 1, x + 1, y + h, z + 1, "deepslate_bricks")
        for yy in range(y + 4, y + h, 5):
            self.box(x - 2, yy, z - 2, x + 2, yy, z + 2, "chiseled_deepslate")
        self.box(x - 2, y + h, z - 2, x + 2, y + h + 1, z + 2, "polished_deepslate")
        self.put(x, y + h + 2, z, "soul_lantern")
        sx, sz = {"south": (0, 1), "north": (0, -1), "east": (1, 0), "west": (-1, 0)}.get(sculk_side, (0, 1))
        for yy in range(y + 1, y + h):
            if yy % 2 == 0 or yy % 3 == 0:
                self.put(x + sx, yy, z + sz, "sculk")
        if hang_lantern:
            self.put(x + sx * 2, y + h - 1, z + sz * 2, "polished_deepslate")
            self.put(x + sx * 2, y + h - 2, z + sz * 2, "chain", {"axis": "y"})
            self.put(x + sx * 2, y + h - 3, z + sz * 2, "soul_lantern", {"hanging": "true"})

    def light(self, x, z, y=17, with_bone=False):
        if with_bone:
            self.put(x, y, z, "bone_block", {"axis": "y"})
            self.put(x, y + 1, z, "chiseled_deepslate")
            self.put(x, y + 2, z, "soul_lantern")
        else:
            self.put(x, y, z, "chiseled_deepslate")
            self.put(x, y + 1, z, "soul_lantern")

    def sculk(self, x, z, y=16):
        self.put(x, y, z, "sculk")
        if (x + z) % 7 == 0:
            self.put(x, y + 1, z, "sculk_sensor")

    def rail(self, x0, z0, x1, z1, y=17):
        if x0 == x1:
            for z in range(min(z0, z1), max(z0, z1) + 1):
                self.put(x0, y, z, "deepslate_tile_wall")
        else:
            for x in range(min(x0, x1), max(x0, x1) + 1):
                self.put(x, y, z0, "deepslate_tile_wall")

    def rib(self, bx, by, bz, dx_dir, dz_dir, height=7, lean=3):
        """Sweeping curved bone rib spire rising and arching inward."""
        for step in range(height + 1):
            t = step / max(1, height)
            cx = round(bx + dx_dir * lean * (t ** 1.6))
            cz = round(bz + dz_dir * lean * (t ** 1.6))
            cy = by + step
            axis = "y" if t < 0.65 else ("x" if abs(dx_dir) >= abs(dz_dir) else "z")
            self.put(cx, cy, cz, "bone_block", {"axis": axis})
            if step <= 1:
                self.put(cx - (1 if dz_dir else 0), cy, cz - (1 if dx_dir else 0), "bone_block", {"axis": "y"})

    def arch_span(self, x0, y0, z0, x1, z1, top_y, thickness=1, b="polished_deepslate", rib_sculk=True):
        """Build a stone arch spanning from (x0,z0) to (x1,z1) cresting at top_y."""
        steps = max(abs(x1 - x0), abs(z1 - z0), 1) * 2
        height = max(2, top_y - y0)
        for s in range(steps + 1):
            t = s / steps
            cx = round(x0 + (x1 - x0) * t)
            cz = round(z0 + (z1 - z0) * t)
            arc_y = round(y0 + height * math.sin(math.pi * t))
            for ty in range(arc_y, min(top_y + 2, arc_y + thickness + 1)):
                for ox in (-1, 0) if abs(z1 - z0) >= abs(x1 - x0) else (0,):
                    for oz in (-1, 0) if abs(x1 - x0) > abs(z1 - z0) else (0,):
                        mat = "sculk" if (rib_sculk and ty == arc_y and s % 4 == 0) else b
                        self.put(cx + ox, ty, cz + oz, mat)
            self.put(cx, top_y + 1, cz, "chiseled_deepslate" if s % 2 == 0 else "deepslate_bricks")

    def stalactite(self, cx, cz, top_y, length=7, rad=2):
        """Hanging cavern stalactite cluster with eerie sculk streaks."""
        for dx in range(-rad, rad + 1):
            for dz in range(-rad, rad + 1):
                d = math.hypot(dx, dz)
                if d > rad + 0.35:
                    continue
                drop = max(1, round(length * (1.0 - d / (rad + 1.0))))
                for dy in range(drop):
                    y = top_y - dy
                    mat = "sculk" if (dy == drop - 1 and (cx + cz + dx) % 3 == 0) else ("cobbled_deepslate" if dy % 2 else "deepslate")
                    self.put(cx + dx, y, cz + dz, mat)

    def spire(self, cx, cz, y0, height=6, rad=2):
        """Jagged dark cavern stalagmite spire rising from the ravine floor."""
        for dy in range(height + 1):
            t = dy / max(1, height)
            cur_r = rad * (1.0 - t * 0.9)
            for dx in range(-rad, rad + 1):
                for dz in range(-rad, rad + 1):
                    if math.hypot(dx, dz) <= cur_r:
                        mat = "sculk" if (dy >= height - 1 and (cx + cz) % 2 == 0) else ("cobbled_deepslate" if (dx + dy + dz) % 2 else "deepslate")
                        self.put(cx + dx, y0 + dy, cz + dz, mat)
        self.put(cx, y0 + height + 1, cz, "sculk" if (cx + cz) % 3 == 0 else "cobbled_deepslate")

    def glow_crack(self, x, z, y0, y1, axis="x"):
        """Vertical jagged glowing cyan sculk fissure carved into cliff walls & piers."""
        for yy in range(y0, y1 + 1):
            wiggle = ((yy * 3 + x + z) % 3) - 1
            px = x + (wiggle if axis == "x" else 0)
            pz = z + (wiggle if axis == "z" else 0)
            self.put(px, yy, pz, "sea_lantern" if yy % 3 == 1 else "cyan_stained_glass")
            for o in (-1, 1):
                sx = px + (o if axis == "x" else 0)
                sz = pz + (o if axis == "z" else 0)
                if (yy + o) % 2 == 0:
                    self.put(sx, yy, sz, "sculk")

    def colonnade(self, x0, z0, axis, bays, bay_span, y_base, height=9, broken_end=False):
        """Multi-bay ruined colonnade arcade with arched bays, broken parapets & soul lanterns."""
        top_y = y_base + height
        span_positions = [i * bay_span for i in range(bays + 1)]
        for idx, off in enumerate(span_positions):
            px = x0 + (off if axis == "x" else 0)
            pz = z0 + (off if axis == "z" else 0)
            is_broken = broken_end and idx == bays
            col_top = top_y - 3 if is_broken else top_y
            self.box(px - 1, y_base - 1, pz - 1, px + 1, y_base, pz + 1, "polished_deepslate")
            self.box(px, y_base, pz, px, col_top, pz, "deepslate_bricks")
            for yy in range(y_base + 3, col_top, 4):
                self.put(px, yy, pz, "chiseled_deepslate")
            if not is_broken:
                self.box(px - 1, col_top, pz - 1, px + 1, col_top, pz + 1, "polished_deepslate")
                if axis == "z":
                    self.put(px, col_top + 1, pz, "chiseled_deepslate")
                if idx % 2 == 0:
                    self.put(px, col_top + 2, pz, "soul_lantern")
        # Entablature lintel & arched bay haunches connecting adjacent columns
        for b_idx in range(bays):
            if broken_end and b_idx == bays - 1:
                continue
            start = span_positions[b_idx]
            end = span_positions[b_idx + 1]
            for s in range(start + 1, end):
                bx = x0 + (s if axis == "x" else 0)
                bz = z0 + (s if axis == "z" else 0)
                self.put(bx, top_y, bz, "polished_deepslate")
                self.put(bx, top_y + 1, bz, "chiseled_deepslate" if s % 2 == 0 else "deepslate_bricks")
                if (s - start) in (1, bay_span - 1):
                    self.put(bx, top_y - 1, bz, "polished_deepslate")
                if not (broken_end and b_idx == bays - 2 and s > (start + end) // 2):
                    if s % 2 == 1:
                        self.put(bx, top_y + 2, bz, "deepslate_tile_wall")
            mid = (start + end) // 2
            if b_idx % 2 == 0:
                mx = x0 + (mid if axis == "x" else 0)
                mz = z0 + (mid if axis == "z" else 0)
                self.put(mx, top_y - 1, mz, "chain", {"axis": "y"})
                self.put(mx, top_y - 2, mz, "soul_lantern", {"hanging": "true"})

    def twin_gate(self, x, z, y_base, height=9, axis="x"):
        """Ruined twin-pillar gateway with bone bases, carved lintel & hanging soul lantern."""
        d = 2
        for s in (-d, d):
            px = x + (s if axis == "x" else 0)
            pz = z + (s if axis == "z" else 0)
            self.box(px - 1, y_base - 1, pz - 1, px + 1, y_base, pz + 1, "polished_deepslate")
            self.put(px, y_base, pz, "bone_block", {"axis": "y"})
            self.box(px, y_base + 1, pz, px, y_base + height, pz, "deepslate_bricks")
            self.put(px, y_base + 4, pz, "chiseled_deepslate")
            self.box(px - 1, y_base + height, pz - 1, px + 1, y_base + height, pz + 1, "polished_deepslate")
            self.put(px, y_base + height + 2, pz, "soul_lantern")
        for s in range(-d + 1, d):
            lx = x + (s if axis == "x" else 0)
            lz = z + (s if axis == "z" else 0)
            self.put(lx, y_base + height, lz, "polished_deepslate")
            self.put(lx, y_base + height + 1, lz, "chiseled_deepslate" if s == 0 else "deepslate_bricks")
            if abs(s) == 1:
                self.put(lx, y_base + height - 1, lz, "polished_deepslate")
        self.put(x, y_base + height - 1, z, "chain", {"axis": "y"})
        self.put(x, y_base + height - 2, z, "soul_lantern", {"hanging": "true"})


def arrival():
    """Fortified 22x8 Ancient City gatehouse + South vista framing ruins, bones & stalactites."""
    r = Masonry(49, 49)
    r.clear(45)
    r.floor(0, 0, 48, 48)

    # North beacon pillars behind portal + gatehouse
    for x, z, side in [(5, 5, "south"), (43, 5, "south")]:
        r.pillar(x, z, h=22, bone_base=True, hang_lantern=True, sculk_side=side)

    # Perimeter walls (open wide center x=19..29 at South z=48 for unobstructed bridge vista)
    r.rail(0, 0, 48, 0)
    r.rail(0, 0, 0, 48)
    r.rail(48, 0, 48, 48)
    r.rail(0, 48, 18, 48)
    r.rail(30, 48, 48, 48)
    for x in (19, 29):
        r.light(x, 48, with_bone=True)

    # Left foreground ruined archway & hanging soul lantern framing the portal exit vista
    r.box(4, 17, 36, 12, 20, 47, "cobbled_deepslate")
    r.box(5, 21, 38, 11, 28, 45, "deepslate_bricks")
    r.pillar(8, 40, h=15, y=21, bone_base=True, hang_lantern=False, sculk_side="east")
    r.box(8, 33, 40, 15, 34, 42, "polished_deepslate")
    r.put(14, 32, 41, "chain", {"axis": "y"})
    r.put(14, 31, 41, "soul_lantern", {"hanging": "true"})
    r.put(12, 21, 39, "sculk_sensor")
    r.put(13, 17, 43, "sculk_sensor")
    # Jagged tapered rock overhang crowning left ruin pillar (no boxy cube slab)
    r.stalactite(8, 40, 45, length=8, rad=3)
    r.stalactite(12, 43, 45, length=6, rad=2)

    # Right foreground crag terrace + curving skeletal ribs & sculk sensors
    r.box(36, 17, 36, 46, 19, 47, "cobbled_deepslate")
    r.pillar(40, 40, h=14, y=19, bone_base=True, hang_lantern=True, sculk_side="west")
    for rz, h in [(38, 6), (41, 7), (44, 5)]:
        r.rib(41, 20, rz, -1, 0, height=h, lean=3)
    r.put(35, 17, 42, "sculk_sensor")
    r.put(37, 20, 39, "sculk_sensor")
    r.stalactite(40, 40, 45, length=8, rad=3)
    r.stalactite(37, 44, 45, length=6, rad=2)

    # Raise chasm floor (y=5..8, world y=53..56) close beneath the South bridge throat (z=33..48) + add dark spires & bone ribs
    for cx_cut in (range(13, 22), range(27, 36)):
        for x in cx_cut:
            for z in range(33, 49):
                r.box(x, 9, z, x, 16, z, "air")
                floor_h = 6 + ((x * 5 + z * 3) % 3)
                r.box(x, 5, z, x, floor_h, z, "cobbled_deepslate" if (x + z) % 2 else "deepslate")
                if (x * 7 + z) % 4 == 0:
                    r.put(x, floor_h, z, "sculk")
    for sx, sz, sh in [(15, 37, 5), (18, 43, 6), (30, 38, 5), (33, 45, 6)]:
        r.spire(sx, sz, 7, height=sh, rad=1)
    r.rib(14, 17, 35, 1, 0, height=5, lean=2)
    r.rib(15, 17, 38, 1, 0, height=6, lean=2)
    # Support South causeway piers cleanly at z=34..48 with glowing cyan cracks
    for x in (21, 27):
        for z in (36, 44):
            r.box(x, 5, z - 1, x, 16, z + 1, "polished_deepslate")
            r.glow_crack(x, z, 7, 14, axis="z")
            r.light(x, z, with_bone=True)

    # Grand crenellated gatehouse fortress wall wrapping the 22x8 Ancient City frame (z=6..10)
    r.box(7, 17, 6, 12, 29, 9, "deepslate_bricks")
    r.box(36, 17, 6, 41, 29, 9, "deepslate_bricks")
    r.box(12, 24, 6, 36, 29, 9, "deepslate_bricks")
    r.box(10, 25, 10, 38, 25, 10, "chiseled_deepslate")
    for x in range(7, 42):
        if x % 3 != 0:
            r.box(x, 30, 6, x, 31, 10, "polished_deepslate")
        else:
            r.put(x, 30, 8, "soul_lantern")

    # Carved pilasters + horned-Sculk banner motifs flanking the portal
    for px in (9, 36):
        r.box(px, 17, 7, px + 3, 31, 10, "polished_deepslate")
        r.box(px, 17, 10, px + 3, 18, 10, "bone_block", {"axis": "x"})
        r.light(px + 1, 10, y=31, with_bone=False)
        r.box(px + 1, 19, 10, px + 2, 25, 10, "obsidian")
        r.put(px + 1, 22, 10, "cyan_stained_glass")
        r.put(px + 2, 22, 10, "cyan_stained_glass")
        r.put(px + 1, 23, 10, "sea_lantern")
        r.put(px + 2, 23, 10, "sea_lantern")

    # Real 22x8 Ancient City portal frame (x=13..34, y=16..23, z=8), 20x6 gate interior strictly untouched
    for x in range(22):
        for y in range(8):
            if x in (0, 21) or y in (0, 7):
                r.put(13 + x, 16 + y, 8, "reinforced_deepslate")
            else:
                r.put(13 + x, 16 + y, 8, "dinoworld:deep_dark_gate", {"axis": "x"})
    r.box(14, 17, 9, 33, 22, 11, "air")

    # Sculpted curved bone ribcages flanking the portal court
    for rz, h in [(12, 7), (15, 8), (18, 6)]:
        r.rib(4, 17, rz, 1, 0, height=h, lean=3)
        r.rib(44, 17, rz, -1, 0, height=h, lean=3)

    # Sloped 4-Scarab Relic Dais centered in front of the portal (z=13..18)
    r.box(20, 17, 13, 28, 17, 18, "polished_deepslate")
    r.box(21, 18, 13, 27, 18, 17, "chiseled_deepslate")
    r.box(22, 19, 14, 26, 19, 16, "deepslate_tiles")
    for x in range(21, 28):
        r.put(x, 18, 18, "deepslate_brick_stairs", {"facing": "north", "half": "bottom", "shape": "straight", "waterlogged": "false"})
    r.put(22, 20, 14, "gold_block")
    r.put(26, 20, 14, "blue_ice")
    r.put(22, 19, 17, "blue_ice")
    r.put(26, 19, 17, "gold_block")
    for x, z in [(20, 13), (28, 13), (20, 18), (28, 18)]:
        r.light(x, z, y=18)

    # Atmospheric sculk patches along outer court edges
    for x in range(2, 47):
        for z in range(2, 36):
            in_avenue = (22 <= z <= 28) or (20 <= x <= 28 and z >= 12)
            in_portal = 12 <= x <= 36 and 6 <= z <= 12
            if not in_avenue and not in_portal and (x * 7 + z * 3) % 5 < 2:
                r.sculk(x, z)

    # Ceremonial gray_wool avenues connecting portal <-> entry (24,17,24) <-> South bridge & West/East precincts
    for x in range(49):
        for z in range(23, 28):
            r.put(x, 16, z, "gray_wool")
            r.put(x, 17, z, "air")
    for z in range(9, 49):
        for x in range(22, 27):
            if not (13 <= z <= 18):
                r.put(x, 16, z, "gray_wool")
    for z in range(12, 23):
        for x in (18, 19, 29, 30):
            r.put(x, 16, z, "gray_wool")
            r.put(x, 17, z, "air")
    for x in (19, 29):
        r.light(x, 30, with_bone=True)
    return r


def _bridge_cx(z):
    if z <= 2 or z >= 68:
        return 32
    return round(32 + 12 * math.sin(2.0 * math.pi * (z - 2) / 66.0))


def _bridge_deck_y(z):
    if z < 30:
        return 16
    if z < 50:
        return 17
    if z < 68:
        return 18
    # Grand staircase climb (+8 blocks over z=68..79) arriving cleanly at world y=74 (walkable 75)
    return (19, 20, 21, 21, 22, 23, 24, 24, 25, 26, 26, 26)[z - 68]


def bridge():
    """Winding S-curved viaduct (y=16->26) over close spiked ravines, packed densely on both sides with colonnades, ribs & cyan fissures."""
    r = Masonry(65, 80, max_h=46)
    # Clear sightline corridor (y=10..43) so natural noise never seals the bridge; total grid <= 65*46*80 = 239,200 (<250k)
    r.clear(43, y0=10)

    # 1) Raised cavern ravine floor (y=5..8 -> world y=53..56, just 8-11 blocks under deck) + layered stepped flank terraces
    for z in range(80):
        cx = _bridge_cx(z)
        ravine_cross = abs((z % 18) - 9) <= 1
        for x in range(65):
            dist = abs(x - cx)
            wave = round(1.5 * math.sin(z * 0.22 + x * 0.14))
            if dist <= 5:
                top_y = 6 + ((x * 5 + z * 3) % 3)
            elif dist <= 11:
                top_y = (7 if ravine_cross else 11) + (wave if wave > 0 else 0)
            elif dist <= 20:
                top_y = (11 if ravine_cross else 15) + wave
            else:
                top_y = 18 + wave + min(3, (dist - 20) // 4)
            for yy in range(5, top_y + 1):
                if dist in (6, 12, 21) and yy >= top_y - 4:
                    mat = "polished_deepslate" if yy == top_y else "deepslate_bricks"
                else:
                    mat = "cobbled_deepslate" if (x + yy + z) % 3 == 0 else "deepslate"
                r.put(x, yy, z, mat)
            if (x * 11 + z * 7) % 13 < 4:
                r.sculk(x, z, y=top_y)

    # Glowing vertical cyan sculk cracks carved into inner & mid cliff faces facing the bridge
    for z in range(5, 76, 7):
        cx = _bridge_cx(z)
        for sign in (-1, 1):
            if 2 <= cx + sign * 6 <= 62:
                r.glow_crack(cx + sign * 6, z, 7, 12, axis="z")
            if 2 <= cx + sign * 12 <= 62:
                r.glow_crack(cx + sign * 12, z + 2, 10, 15, axis="z")

    # 2) Jagged dark stalagmite spires rising out of the close ravine floor under & beside the arches
    for z in range(5, 73, 4):
        cx = _bridge_cx(z)
        deck_y = _bridge_deck_y(z)
        for off in (-8, -4, 4, 8, -14, 14):
            sx = cx + off
            sz = min(78, z + ((abs(off) + z) % 3) - 1)
            if not (2 <= sx <= 62):
                continue
            d_road = abs(sx - _bridge_cx(sz))
            max_h = max(3, min(7, deck_y - 8)) if d_road <= 4 else (5 + (sx + sz) % 4)
            if (sx * 5 + sz * 3) % 2 == 0:
                r.spire(sx, sz, 7 if d_road <= 5 else 10, height=max_h, rad=1 if d_road <= 6 else 2)

    # 3) Densely packed multi-bay ruined colonnade arcades & twin-pillar gates along BOTH flanks of the winding S-curve
    colonnades = [
        # West flank - 1st bend (wide side)
        (6, 5, "z", 4, 5, 19, 10, False),
        (17, 7, "z", 4, 4, 14, 9, True),
        (11, 27, "z", 3, 4, 16, 9, False),
        # East flank - 1st bend
        (55, 6, "z", 4, 4, 16, 9, True),
        # East flank - 2nd bend (wide foreground flanking vista matching reference)
        (40, 36, "z", 4, 4, 15, 9, False),
        (54, 36, "z", 4, 5, 20, 11, True),
        (33, 55, "z", 2, 4, 13, 8, False),
        # West flank - 2nd bend
        (7, 37, "z", 4, 5, 17, 10, True),
        # Pre-staircase twin guardian colonnades
        (12, 66, "z", 2, 4, 18, 9, False),
        (52, 66, "z", 2, 4, 18, 9, False),
    ]
    for x0, z0, axis, bays, bay_span, y_b, h, broken in colonnades:
        r.colonnade(x0, z0, axis, bays, bay_span, y_b, h, broken_end=broken)

    twin_gates = [
        (26, 22, 14, 9, "z"),
        (18, 32, 13, 8, "z"),
        (52, 26, 14, 9, "z"),
        (34, 43, 14, 9, "z"),
        (48, 59, 18, 10, "z"),
        (8, 60, 16, 9, "z"),
    ]
    for gx, gz, gy, gh, ax in twin_gates:
        r.twin_gate(gx, gz, gy, height=gh, axis=ax)

    # 4) Dense white curving bone_block ribcage clusters along both flanks of the road (13 clusters)
    rib_clusters = [
        (22, 13, (9, 12, 15, 18), (1, 0), 6),
        (11, 19, (22, 25, 28), (1, 0), 7),
        (24, 13, (29, 32, 35), (1, 0), 6),
        (52, 15, (10, 13, 16), (-1, 0), 7),
        (56, 17, (28, 31, 34), (-1, 0), 6),
        (36, 14, (35, 38, 41), (-1, 0), 6),
        (46, 17, (43, 46, 49, 52), (-1, 0), 8),
        (41, 15, (55, 58, 61), (-1, 0), 7),
        (53, 20, (59, 62, 65), (-1, 0), 7),
        (12, 15, (40, 43, 46), (1, 0), 6),
        (8, 17, (54, 57, 60), (1, 0), 7),
        (19, 17, (68, 71, 74), (1, 0), 6),
        (45, 17, (68, 71, 74), (-1, 0), 6),
    ]
    for rbx, rby, z_list, (rdx, rdz), h in rib_clusters:
        for k, rbz in enumerate(z_list):
            r.rib(rbx, rby, rbz, rdx, rdz, height=h + (k % 2), lean=3)

    # 5) Slender jagged cavern rock spires (replacing boxy square towers) flanking the outer canyon
    for ox, oz, side in [(3, 24, 1), (61, 24, -1), (3, 56, 1), (61, 56, -1)]:
        for yy in range(5, 44):
            rad = 2 if (yy < 15 or yy > 37) else 1
            for dx in range(-rad, rad + 1):
                for dz in range(-rad, rad + 1):
                    if abs(dx) + abs(dz) <= rad + 1:
                        mat = "sculk" if (yy % 5 == 0 and abs(dx) + abs(dz) == rad + 1) else ("cobbled_deepslate" if (yy + dx + dz) % 2 else "deepslate")
                        r.put(ox + dx, yy, oz + dz, mat)
        r.stalactite(ox + 2 * side, oz - 2, 44, length=6, rad=2)
        r.stalactite(ox + 3 * side, oz + 2, 44, length=5, rad=2)

    # 6) Winding S-curve viaduct arches, piers & clear walkable deck / Grand Staircase (drawn LAST so nothing blocks road)
    pier_zs = {2, 14, 27, 40, 53, 66, 77}
    for z in range(80):
        cx = _bridge_cx(z)
        deck_y = _bridge_deck_y(z)
        if z < 68:
            r.box(cx - 2, deck_y + 1, z, cx + 2, deck_y + 8, z, "air")
        else:
            r.box(26, deck_y + 1, z, 38, deck_y + 9, z, "air")

        near_pier = min(abs(z - pz) for pz in pier_zs) <= 1
        if near_pier:
            for side in (-3, 3):
                px = cx + side
                r.box(px - 1, 5, z, px + 1, deck_y - 1, z, "polished_deepslate")
                for yy in range(7, deck_y - 1):
                    if yy % 2 == 1:
                        r.put(px + (1 if side < 0 else -1), yy, z, "sculk")
            r.box(cx - 2, deck_y - 3, z, cx + 2, deck_y - 1, z, "deepslate_bricks")
            if z in pier_zs:
                r.glow_crack(cx, z, 6, deck_y - 3, axis="x")
        else:
            nearest = min(pier_zs, key=lambda pz: abs(z - pz))
            dist = abs(z - nearest)
            arch_under = max(9, deck_y - 7 + round(5 * math.cos(min(1.0, dist / 6.5) * math.pi * 0.5)))
            for x in range(cx - 3, cx + 4):
                mat = "chiseled_deepslate" if abs(x - cx) == 3 else "cobbled_deepslate"
                r.box(x, arch_under, z, x, deck_y - 1, z, mat)

        # Winding deck OR wide monumental grand staircase (z=68..79)
        if z < 68:
            r.floor(cx - 3, z, cx + 3, z, y=deck_y)
            for x in range(cx - 1, cx + 2):
                r.put(x, deck_y, z, "gray_wool")
            if z in (30, 50):
                for x in range(cx - 2, cx + 3):
                    r.put(x, deck_y, z, "deepslate_tile_stairs", {"facing": "south", "half": "bottom", "shape": "straight", "waterlogged": "false"})
            for px in (cx - 3, cx + 3):
                r.put(px, deck_y + 1, z, "deepslate_tile_wall")
            if z % 10 == 4:
                for px in (cx - 3, cx + 3):
                    r.put(px, deck_y + 1, z, "bone_block", {"axis": "y"})
                    r.put(px, deck_y + 2, z, "chiseled_deepslate")
                    r.put(px, deck_y + 3, z, "soul_lantern")
            elif z % 9 == 0:
                r.put(cx + (2 if z % 2 == 0 else -2), deck_y + 1, z, "sculk_sensor")
                r.put(cx + (-2 if z % 2 == 0 else 2), deck_y, z, "sculk")
        else:
            # 13-block-wide Grand Citadel Staircase (x=26..38) ascending y=18 -> 26
            r.box(25, 5, z, 39, deck_y - 2, z, "cobbled_deepslate")
            r.floor(25, z, 39, z, y=deck_y)
            is_riser = z in (68, 69, 70, 72, 73, 74, 76, 77)
            for x in range(26, 39):
                if is_riser:
                    r.put(x, deck_y, z, "deepslate_tile_stairs", {"facing": "south", "half": "bottom", "shape": "straight", "waterlogged": "false"})
                elif 29 <= x <= 35:
                    r.put(x, deck_y, z, "gray_wool")
            for px in (25, 39):
                r.put(px, deck_y + 1, z, "polished_deepslate")
                if z % 2 == 1:
                    r.put(px, deck_y + 2, z, "chiseled_deepslate")
                    r.put(px, deck_y + 3, z, "soul_lantern")
                else:
                    r.put(px, deck_y + 2, z, "deepslate_tile_wall")
    return r


def arena():
    """Octagonal Sculk Final Arena with monumental front temple facade, bone inlays, gothic throne & giant ribcages."""
    r = Masonry(77, 77)

    def inside(x, z, rad):
        a, b = abs(x - 38), abs(z - 38)
        return max(a, b) <= rad and a + b <= int(rad * 1.45)

    for x in range(77):
        for z in range(77):
            if inside(x, z, 38) or (31 <= x <= 45 and z < 16):
                r.box(x, 17, z, x, 53, z, "air")
                r.floor(x, z, x, z, y=16)

    for x in range(77):
        for z in range(77):
            if not inside(x, z, 38):
                continue
            a, b = abs(x - 38), abs(z - 38)
            in_center_oct = max(a, b) <= 6 and a + b <= 9
            on_center_ring = (max(a, b) == 7 and a + b <= 10) or (a + b == 10 and max(a, b) <= 7)
            on_outer_bone_ring = inside(x, z, 28) and not inside(x, z, 26)
            if in_center_oct:
                r.put(x, 16, z, "sculk_catalyst" if (a == 0 and b == 0) else "sculk")
            elif on_center_ring or on_outer_bone_ring:
                r.put(x, 16, z, "bone_block", {"axis": "y"})
            elif inside(x, z, 26) and (x == 38 or z == 38 or abs(x - 38) == abs(z - 38)):
                r.put(x, 16, z, "sculk" if (x + z) % 4 != 0 else "deepslate_tiles")

            if not inside(x, z, 36) and not (33 <= x <= 43 and z < 12):
                r.put(x, 17, z, "deepslate_tile_wall")
            if not inside(x, z, 29) and not (abs(x - 38) <= 6 and z < 38):
                y = 17 + max(0, (max(a, b) - 29) // 2)
                r.box(x, 17, z, x, y, z, "polished_deepslate")
                if y >= 20 and (x + z) % 6 == 0:
                    r.put(x, y, z, "sculk")

    # Monumental Citadel Front Entrance Gate (z=0..8) matching reference cathedral silhouette:
    # 1) Lower retaining bastion wall (y=4..16) with 4 recessed glowing cyan sculk/energy waterfalls
    r.box(4, 4, 1, 72, 16, 6, "deepslate_bricks")
    r.box(4, 16, 0, 72, 16, 6, "polished_deepslate")
    for wx in (14, 24, 52, 62):
        r.box(wx - 1, 4, 0, wx - 1, 16, 2, "polished_deepslate")
        r.box(wx + 1, 4, 0, wx + 1, 16, 2, "polished_deepslate")
        for yy in range(4, 17):
            r.put(wx, yy, 1, "sea_lantern" if yy % 2 == 0 else "cyan_stained_glass")
            r.put(wx, yy, 2, "sculk")
    # Preserve bridge throat floor flush at y=16
    r.floor(32, 0, 44, 17, y=16)
    for z in range(0, 29):
        for x in range(36, 41):
            r.put(x, 16, z, "gray_wool")

    # 2) Pyramidal stepped temple mountain shoulders + battlements (x=2..74, z=4..7)
    for gx in range(2, 75):
        dx = abs(gx - 38)
        shoulder_top = max(21, 48 - int(dx * 0.72))
        if dx > 5:
            r.box(gx, 17, 4, gx, shoulder_top, 7, "polished_deepslate" if gx % 4 == 0 else "deepslate_bricks")
            if (gx + shoulder_top) % 3 == 0:
                r.put(gx, shoulder_top + 1, 4, "deepslate_tile_wall")
            for yy in range(19, shoulder_top - 1, 5):
                if (gx * 5 + yy) % 7 == 0:
                    r.put(gx, yy, 4, "sculk")

    # 3) Giant semicircular pale-rimmed cathedral arch (x=23..53) + jagged organ-pipe spire crown (y=44..56)
    for gx in range(23, 54):
        dx = abs(gx - 38)
        arch_y = 26 + round(17.0 * math.sqrt(max(0.0, 1.0 - (dx / 15.0) ** 2)))
        # Crisp 2-block pale stone rim (bone_block / polished_diorite) curving overhead
        for ry in (arch_y, arch_y + 1):
            mat = "bone_block" if ry == arch_y else "polished_diorite"
            props = {"axis": "x"} if mat == "bone_block" else None
            r.box(gx, ry, 2, gx, ry, 4, mat, props)
        # Jagged gothic organ-pipe spire crown rising above the pale arch rim
        spire_h = 5 + max(0, 8 - dx // 2) + (3 if dx in (0, 3, 6, 10, 14) else 0)
        for yy in range(arch_y + 2, min(57, arch_y + spire_h)):
            r.box(gx, yy, 3, gx, yy, 6, "polished_deepslate" if dx % 2 == 0 else "deepslate_bricks")
        # Open walkable entrance mouth (x=33..43, y=17..23) + glowing cyan glass veil & massive branching horned-Sculk tree sigil above (y=23..42)
        in_mouth = dx <= 5
        for gy in range(17, arch_y):
            if in_mouth and gy <= 23:
                r.box(gx, gy, 0, gx, gy, 9, "air")
            else:
                r.box(gx, gy, 0, gx, gy, 4, "air")
                r.put(gx, gy, 5, "cyan_stained_glass")
                r.box(gx, gy, 6, gx, gy, 8, "air")
                horned = (
                    (dx <= 1 and 23 <= gy <= 32)
                    or (gy == 32 and dx <= 4)
                    or (dx == 4 and 32 <= gy <= 39)
                    or (dx == 5 and gy == 37)
                    or (gy == 35 and 6 <= dx <= 9)
                    or (dx == 9 and 35 <= gy <= 40)
                    or (dx == 2 and 34 <= gy <= 39)
                )
                if horned:
                    r.put(gx, gy, 5, "sea_lantern")
                elif gy == 24 and dx <= 8:
                    r.put(gx, gy, 5, "sea_lantern" if dx % 2 == 0 else "cyan_stained_glass")

    # 4) Inner twin glowing spire towers (x=19..22 & 54..57) + Middle paired columns (x=9..12 & 64..67) + Outer paired columns (x=2..5 & 71..74)
    for tx in (20, 56):
        r.box(tx - 2, 17, 2, tx + 2, 46, 6, "deepslate_bricks")
        r.box(tx - 2, 46, 2, tx + 2, 48, 6, "polished_deepslate")
        r.put(tx - 2, 49, 2, "polished_deepslate")
        r.put(tx + 2, 49, 2, "polished_deepslate")
        for gy in range(20, 46):
            r.put(tx, gy, 2, "sea_lantern" if gy % 2 == 0 else "cyan_stained_glass")
            r.put(tx, gy, 3, "sea_lantern")
    for mx, h in [(10, 39), (66, 39), (3, 31), (73, 31)]:
        r.box(mx - 1, 17, 2, mx + 1, h, 4, "polished_deepslate")
        r.box(mx - 2, h, 1, mx + 2, h + 1, 5, "chiseled_deepslate")
        r.put(mx, h + 2, 3, "soul_lantern")

    # 5) Four glowing cyan soul-fire brazier pedestals flanking staircase top & side terraces
    for bx in (28, 48, 14, 62):
        r.box(bx - 1, 17, 1, bx + 1, 19, 3, "chiseled_deepslate")
        r.put(bx, 20, 2, "sea_lantern")
        r.put(bx - 1, 20, 2, "soul_soil")
        r.put(bx - 1, 21, 2, "soul_fire")
        r.put(bx + 1, 20, 2, "soul_soil")
        r.put(bx + 1, 21, 2, "soul_fire")
        r.put(bx, 20, 1, "sculk_sensor")
        r.put(bx, 20, 3, "soul_fire")

    # 4 low bone-trimmed tactical cover pedestals OUTSIDE the 27x27 (x/z 25..51) clear square
    for cx, cz in [(20, 20), (56, 20), (20, 56), (56, 56)]:
        r.box(cx - 1, 17, cz - 1, cx + 1, 18, cz + 1, "polished_deepslate")
        r.put(cx, 18, cz, "bone_block", {"axis": "y"})
        r.put(cx, 19, cz, "soul_lantern")

    # 8 Grand Octagon Columns with bone plinths + hanging soul lanterns + connecting gothic stone arches
    cols = [
        (15, 7, "south"), (61, 7, "south"),
        (7, 25, "east"), (69, 25, "west"),
        (7, 51, "east"), (69, 51, "west"),
        (15, 69, "north"), (61, 69, "north"),
    ]
    for cx, cz, side in cols:
        r.pillar(cx, cz, h=25, bone_base=True, hang_lantern=True, sculk_side=side)
    for i, j in [(0, 2), (2, 4), (4, 6), (1, 3), (3, 5), (5, 7)]:
        x0, z0, _ = cols[i]
        x1, z1, _ = cols[j]
        r.arch_span(x0, 35, z0, x1, z1, top_y=43, thickness=2)

    # Empty Carved Stone Throne & Monumental Pointed Gothic Spire (z=61..75; NO boss/spawner)
    for step in range(4):
        r.box(31, 17 + step, 62 + step, 45, 17 + step, 74, "polished_deepslate")
        r.put(30, 18 + step, 62 + step, "bone_block", {"axis": "y"})
        r.put(46, 18 + step, 62 + step, "bone_block", {"axis": "y"})
    for sx in range(33, 44):
        for s in range(4):
            r.put(sx, 17 + s, 61 + s, "deepslate_tile_stairs", {"facing": "south", "half": "bottom", "shape": "straight", "waterlogged": "false"})

    r.box(36, 21, 67, 40, 21, 70, "chiseled_deepslate")
    r.box(36, 22, 68, 36, 23, 70, "polished_deepslate")
    r.box(40, 22, 68, 40, 23, 70, "polished_deepslate")
    r.box(37, 22, 70, 39, 26, 70, "chiseled_deepslate")
    r.put(38, 27, 70, "bone_block", {"axis": "y"})

    for tx in (29, 47):
        r.pillar(tx, 71, h=26, y=21, bone_base=True, hang_lantern=False, sculk_side="north")
    for gx in range(30, 47):
        dx = abs(gx - 38)
        arch_top = 49 - int(dx * 1.4)
        for gy in range(21, arch_top + 1):
            is_frame = dx >= 7 or gy >= arch_top - 2
            if is_frame:
                r.box(gx, gy, 71, gx, gy, 74, "polished_deepslate" if gy % 3 == 0 else "deepslate_bricks")
            else:
                r.put(gx, gy, 74, "deepslate_bricks" if gy % 2 == 0 else "polished_deepslate")
                r.put(gx, gy, 73, "obsidian")
                horned = (
                    (dx == 0 and 27 <= gy <= 35)
                    or (gy == 33 and dx <= 4)
                    or (dx == 4 and 33 <= gy <= 39)
                    or (dx == 2 and 35 <= gy <= 41)
                )
                r.put(gx, gy, 72, "sea_lantern" if horned else "cyan_stained_glass")

    for k, (rx_off, rz, h) in enumerate([(22, 57, 10), (24, 60, 12), (26, 63, 13), (27, 66, 11)]):
        r.rib(rx_off, 18 + k, rz, 1, 0, height=h, lean=5)
        r.rib(76 - rx_off, 18 + k, rz, -1, 0, height=h, lean=5)

    for bx in (30, 46):
        r.box(bx - 1, 20, 66, bx + 1, 21, 68, "chiseled_deepslate")
        r.put(bx, 22, 67, "soul_soil")
        r.put(bx, 23, 67, "soul_fire")
    return r


def precinct():
    """Multi-level overgrown Sculk ruins with broken arches, hanging soul lanterns and giant ribcages."""
    r = Masonry(45, 45)
    r.clear(42)
    r.floor(0, 0, 44, 44)

    quads = [(3, 3, 18, 18, 17), (26, 3, 41, 18, 18), (3, 26, 18, 41, 18), (26, 26, 41, 41, 17)]
    for x0, z0, x1, z1, top_y in quads:
        r.box(x0 + 1, 17, z0 + 1, x1 - 1, top_y, z1 - 1, "cobbled_deepslate")
        for x in range(x0 + 1, x1):
            for z in range(z0 + 1, z1):
                r.put(x, top_y, z, r.stone(x, top_y, z))

    pillars = [(5, 5, 22), (16, 5, 19), (28, 5, 24), (39, 5, 21), (5, 39, 15), (16, 39, 20), (39, 39, 22), (28, 28, 17)]
    for x, z, h in pillars:
        r.pillar(x, z, h=h, bone_base=True, hang_lantern=(h >= 20))
    r.arch_span(5, 31, 5, 16, 5, top_y=36, thickness=1)
    r.arch_span(28, 33, 5, 39, 5, top_y=39, thickness=1)
    r.arch_span(5, 27, 5, 5, 39, top_y=32, thickness=1)
    r.box(17, 34, 4, 27, 35, 6, "deepslate_bricks")
    r.put(22, 33, 5, "chain", {"axis": "y"})
    r.put(22, 32, 5, "soul_lantern", {"hanging": "true"})

    for z_off, h in [(31, 7), (34, 8), (37, 6)]:
        r.rib(7, 19, z_off, 1, 0, height=h, lean=4)
    for x_off, h in [(31, 7), (34, 8), (37, 6)]:
        r.rib(x_off, 18, 9, 0, 1, height=h, lean=4)

    for x in range(45):
        for z in range(45):
            if not (19 <= x <= 25 or 19 <= z <= 25) and (x * 17 + z * 11) % 19 < 5:
                r.sculk(x, z, y=18 if (x > 25 and z < 19) or (x < 19 and z > 25) else 17)

    for x in range(45):
        for z in range(20, 25):
            r.put(x, 16, z, "gray_wool")
            r.put(x, 17, z, "air")
            r.put(x, 18, z, "air")
    for z in range(45):
        for x in range(20, 25):
            r.put(x, 16, z, "gray_wool")
            r.put(x, 17, z, "air")
            r.put(x, 18, z, "air")
    for x, z in [(17, 17), (27, 17), (17, 27), (27, 27)]:
        r.light(x, z, y=18, with_bone=True)
    return r


def canopy():
    """Vaulted organic cavern roof with dense stalactites, pale dripstone spires & glowing cyan sculk pockets."""
    r = Masonry(75, 44, max_h=40)
    cx = 37
    # 1) Sculpted concave cavern crust (no bulk air fill -> ~55k solid blocks, world y=96..135)
    for x in range(75):
        dist = abs(x - cx) / 37.0
        for z in range(44):
            arch_lift = round(14.0 * math.sqrt(max(0.0, 1.0 - dist * dist)))
            noise = round(1.8 * math.sin(x * 0.28 + z * 0.19) + 1.4 * math.cos(x * 0.15 - z * 0.31))
            base_y = max(16, min(34, 18 + arch_lift + noise))
            for y in range(base_y, 38):
                mat = "cobbled_deepslate" if (x * 7 + y * 5 + z * 3) % 5 == 0 else "deepslate"
                if dist > 0.72 and y == base_y and (x + z) % 4 == 0:
                    mat = "sculk"
                r.put(x, y, z, mat)
                # Subtle cyan glow pockets tucked into upper dark flanks
                if dist > 0.62 and y in (base_y, base_y + 1) and (x * 11 + z * 7) % 29 == 0:
                    r.put(x, base_y + 1, z, "sea_lantern")
                    r.put(x, base_y, z, "cyan_stained_glass")

    # 2) Varied hanging stalactite clusters across wings & central vault (center tips >= y=21 -> world y>=117)
    def hang(sx, sz, length, rad, pale=False):
        for dx in range(-rad, rad + 1):
            for dz in range(-rad, rad + 1):
                d = math.hypot(dx, dz)
                if d > rad + 0.3:
                    continue
                px, pz = sx + dx, sz + dz
                if not (0 <= px < 75 and 0 <= pz < 44):
                    continue
                dist = abs(px - cx) / 37.0
                top_start = max(17, min(33, 18 + round(14.0 * math.sqrt(max(0.0, 1.0 - dist * dist)))))
                drop = max(2, round(length * (1.0 - d / (rad + 0.85))))
                min_allowed = 23 if abs(px - cx) <= 18 else 2
                bottom_y = max(min_allowed, top_start - drop)
                for yy in range(bottom_y, top_start + 1):
                    if pale:
                        mat = "dripstone_block" if (yy + dx) % 3 else ("andesite" if yy % 2 else "tuff")
                    else:
                        mat = "tuff" if yy % 4 == 0 else ("cobbled_deepslate" if (px + yy + pz) % 3 == 0 else "deepslate")
                        if abs(px - cx) > 20 and yy <= bottom_y + 2 and (px * 5 + pz * 3 + yy) % 7 == 0:
                            mat = "sculk"
                    r.put(px, yy, pz, mat)
                if dx == 0 and dz == 0 and bottom_y >= 2:
                    r.put(px, bottom_y - 1, pz, "pointed_dripstone", {"vertical_direction": "down", "thickness": "tip", "waterlogged": "false"})

    # Heavy left & right flanking fang clusters (framing top-left and top-right edges + mid-wings without smooth gaps)
    flanks = [
        (5, 8, 16, 3, False), (11, 16, 14, 3, False), (7, 27, 17, 4, False), (14, 35, 13, 3, False),
        (17, 10, 11, 2, False), (18, 24, 12, 2, False), (9, 39, 14, 3, False),
        (14, 5, 12, 2, False), (15, 19, 12, 2, False), (13, 29, 13, 3, False), (19, 34, 11, 2, False),
        (69, 9, 16, 3, True), (63, 17, 14, 3, True), (67, 28, 17, 4, False), (60, 36, 13, 3, True),
        (57, 11, 11, 2, True), (56, 25, 12, 2, False), (65, 39, 14, 3, False),
        (60, 5, 12, 2, False), (59, 20, 12, 2, True), (61, 30, 13, 3, False), (55, 35, 11, 2, True),
    ]
    for sx, sz, l, rad, pale in flanks:
        hang(sx, sz, l, rad, pale=pale)

    # Central vaulted stalactite teeth arching above y=115 (framing center top without clipping y=114 temple)
    arch_teeth = [
        (23, 6, 9, 2, False), (29, 14, 8, 2, False), (37, 9, 7, 2, False), (45, 15, 8, 2, True), (51, 7, 10, 2, False),
        (26, 26, 9, 2, False), (33, 23, 8, 2, False), (41, 25, 8, 2, True), (49, 28, 9, 2, False),
        (24, 38, 8, 2, False), (35, 36, 7, 2, False), (44, 39, 8, 2, True), (52, 35, 9, 2, False),
        (22, 18, 8, 2, False), (52, 18, 8, 2, False), (28, 34, 7, 2, False), (46, 32, 8, 2, True),
    ]
    for sx, sz, l, rad, pale in arch_teeth:
        hang(sx, sz, l, rad, pale=pale)
    return r


BUILDERS = {
    "sculk_arrival_court": arrival,
    "sculk_processional_bridge": bridge,
    "sculk_final_arena": arena,
    "sculk_ruined_precinct": precinct,
    "sculk_stalactite_canopy": canopy,
}
PLACEMENTS = [
    ("sculk_arrival_court", [-24, 48, -24]),
    ("sculk_processional_bridge", [-32, 48, 25]),
    ("sculk_final_arena", [-38, 58, 105]),
    ("sculk_ruined_precinct", [-69, 48, -21]),
    ("sculk_ruined_precinct", [25, 48, -21]),
    ("sculk_stalactite_canopy", [-37, 95, -18]),
    ("sculk_stalactite_canopy", [-37, 95, 26]),
    ("sculk_stalactite_canopy", [-37, 95, 70]),
]


def generate():
    dest = ROOT / "models/deep_dark_realm"
    dest.mkdir(parents=True, exist_ok=True)
    bb.DEST = dest
    manifest = {}
    cards = []
    for name, fn in BUILDERS.items():
        r = fn()
        assert len(r.cells) < 250000, f"{name} exceeded 250k cell limit: {len(r.cells)}"
        obj = _save_template(name, r.cells)
        count = bb.export(name, r)
        manifest[name] = {"size": obj["size"], "blocks": len(r.cells), "preview_cubes": count}
        cards.append((name.replace("sculk_", "").replace("_", " ").title(), " x ".join(map(str, obj["size"])), obj))
    write(dest / "manifest.json", manifest)
    write(
        ROOT / "src/main/resources/dinoworld/deep_dark_realm.json",
        {
            "entry": [0, 65, 0],
            "returnGate": [0, 65, -16],
            "arenaCenter": [0, 75, 143],
            "structures": [{"template": n, "origin": p} for n, p in PLACEMENTS],
        },
    )
    structure(
        "sculk_ruined_precinct",
        "sculk_ruined_precinct",
        [rid("sculk_hollows")],
        9,
        731884,
        "none",
        38,
        None,
        spawn_overrides={"monster": {"bounding_box": "full", "spawns": []}},
        step="underground_structures",
    )
    write_preview_sheet(
        cards,
        str(dest / "structures_preview.png"),
        "DINOWORLD - SCULK ABYSS",
        "Winding S-curve viaduct, flanking ruins, bone ribcages & temple facade",
    )
    print("Generated 5 Sculk templates (incl. stalactite canopy), 8 linked hub placements, scattered ruins and Blockbench sources.")


if __name__ == "__main__":
    generate()
