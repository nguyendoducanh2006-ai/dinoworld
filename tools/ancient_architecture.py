"""Deterministic multi-story ancient masonry, built in Minecraft blocks at world scale."""
import math
import random

AIR = "minecraft:air"
PROFILES = {
    "abandoned_research_station": (64, 56, "cloister", "warm"),
    "fossil_excavation_ruins": (64, 64, "excavation", "warm"),
    "prehistoric_volcano": (80, 80, "volcano", "volcanic"),
    "meteor_impact_crater": (72, 72, "crater", "volcanic"),
    "frozen_mammoth_cavern": (68, 64, "cavern", "ice"),
    "sunken_marine_lab": (64, 64, "marine", "marine"),
    "ancient_amber_ziggurat": (72, 72, "ziggurat", "warm"),
    "ruined_aviary_biodome": (64, 64, "aviary", "warm"),
    "jurassic_gate_outpost": (72, 48, "gate", "warm"),
    "mesozoic_dna_vault": (56, 56, "vault", "warm"),
    "glacial_dna_outpost": (56, 56, "vault", "ice"),
    "prehistoric_sanctuary_island": (80, 80, "island", "warm"),
    "prehistoric_lost_valley": (80, 80, "valley", "warm"),
    "glacial_sanctuary_island": (80, 80, "island", "ice"),
    "tyrant_ancient_arena": (65, 65, "arena", "volcanic"),
    "mammoth_ancient_arena": (65, 65, "arena", "ice"),
    "mesozoic_arrival_shrine": (25, 25, "arrival", "warm"),
    "glacial_arrival_shrine": (25, 25, "arrival", "ice"),
    "deep_dark_fossil_sanctum": (56, 56, "sculk_sanctum", "sculk"),
    "ancient_city_hybrid_vault": (64, 64, "ancient_city_vault", "sculk"),
    "nether_soul_graveyard": (60, 60, "nether_graveyard", "nether_soul"),
    "nether_basalt_forge": (56, 56, "nether_forge", "volcanic"),
    "end_chrono_observatory": (64, 64, "end_observatory", "end"),
}

PALETTES = {
    "warm": {
        "trim": "chiseled_stone_bricks",
        "accent": "polished_andesite",
        "dark": "dark_oak_planks",
        "glass": "yellow_stained_glass",
        "glow": "lantern",
        "beacon": "shroomlight",
        "wall": "stone_brick_wall",
        "slab": "stone_brick_slab",
        "stairs": "stone_brick_stairs",
        "crown": "honey_block",
    },
    "volcanic": {
        "trim": "chiseled_polished_blackstone",
        "accent": "gilded_blackstone",
        "dark": "obsidian",
        "glass": "orange_stained_glass",
        "glow": "lantern",
        "beacon": "shroomlight",
        "wall": "polished_blackstone_brick_wall",
        "slab": "polished_blackstone_brick_slab",
        "stairs": "polished_blackstone_brick_stairs",
        "crown": "magma_block",
    },
    "ice": {
        "trim": "quartz_bricks",
        "accent": "polished_deepslate",
        "dark": "blue_ice",
        "glass": "light_blue_stained_glass",
        "glow": "soul_lantern",
        "beacon": "sea_lantern",
        "wall": "stone_brick_wall",
        "slab": "stone_brick_slab",
        "stairs": "stone_brick_stairs",
        "crown": "packed_ice",
    },
    "marine": {
        "trim": "dark_prismarine",
        "accent": "prismarine_bricks",
        "dark": "dark_prismarine",
        "glass": "cyan_stained_glass",
        "glow": "sea_lantern",
        "beacon": "sea_lantern",
        "wall": "prismarine_wall",
        "slab": "prismarine_brick_slab",
        "stairs": "prismarine_brick_stairs",
        "crown": "sea_lantern",
    },
    "sculk": {
        "trim": "polished_deepslate",
        "accent": "sculk",
        "dark": "reinforced_deepslate",
        "glass": "cyan_stained_glass",
        "glow": "soul_lantern",
        "beacon": "sculk_catalyst",
        "wall": "deepslate_tile_wall",
        "slab": "deepslate_tile_slab",
        "stairs": "deepslate_tile_stairs",
        "crown": "amethyst_block",
    },
    "nether_soul": {
        "trim": "polished_blackstone_bricks",
        "accent": "bone_block",
        "dark": "red_nether_bricks",
        "glass": "light_blue_stained_glass",
        "glow": "soul_lantern",
        "beacon": "soul_lantern",
        "wall": "nether_brick_wall",
        "slab": "nether_brick_slab",
        "stairs": "nether_brick_stairs",
        "crown": "bone_block",
    },
    "end": {
        "trim": "purpur_pillar",
        "accent": "purpur_block",
        "dark": "obsidian",
        "glass": "magenta_stained_glass",
        "glow": "sea_lantern",
        "beacon": "sea_lantern",
        "wall": "end_stone_brick_wall",
        "slab": "end_stone_brick_slab",
        "stairs": "end_stone_brick_stairs",
        "crown": "amethyst_block",
    },
}


class Ruin:
    def __init__(self, name):
        self.name = name
        self.width, self.depth, self.layout, self.climate = PROFILES[name]
        self.pal = PALETTES[self.climate]
        self.cells = {}
        self.rng = random.Random("ancient-v3:" + name)
        self.routes = []
        self.chests = []

    def put(self, x, y, z, block, props=None, nbt=None):
        if 0 <= x < self.width and 0 <= z < self.depth and 0 <= y < 64:
            if ":" not in block:
                block = "minecraft:" + block
            self.cells[x, y, z] = (block, props, nbt)

    def stone(self, x, y, z):
        noise = math.sin(x * .31 + z * .27) + math.cos(z * .43 - y * .23)
        if self.climate == "volcanic":
            return "cracked_polished_blackstone_bricks" if (x + 2 * y + z) % 7 < 2 else "polished_blackstone_bricks"
        if self.climate == "marine":
            return "prismarine_bricks" if (x + y + z) % 4 else "prismarine"
        if self.climate == "sculk":
            if noise > .72:
                return "sculk"
            return "deepslate_tiles" if (x + 2 * y + z) % 5 < 2 else "deepslate_bricks"
        if self.climate == "nether_soul":
            return "cracked_nether_bricks" if (x + y + z) % 5 < 2 else "nether_bricks"
        if self.climate == "end":
            return "purpur_block" if (x + 2 * y + z) % 7 == 0 else "end_stone_bricks"
        if self.climate == "ice":
            return "cracked_stone_bricks" if (x + y + z) % 5 < 2 else "stone_bricks"
        if noise > .65:
            return "mossy_stone_bricks" if (x + y + z) % 3 else "mossy_cobblestone"
        return "cracked_stone_bricks" if (x + 2 * y + z) % 7 < 2 else "stone_bricks"

    def box(self, x0, y0, z0, x1, y1, z1, block=None, props=None):
        xa, xb = min(x0, x1), max(x0, x1)
        ya, yb = min(y0, y1), max(y0, y1)
        za, zb = min(z0, z1), max(z0, z1)
        for x in range(xa, xb + 1):
            for y in range(ya, yb + 1):
                for z in range(za, zb + 1):
                    self.put(x, y, z, block or self.stone(x, y, z), props)

    def clear(self, x0, y0, z0, x1, y1, z1):
        self.box(x0, y0, z0, x1, y1, z1, AIR)

    def ring(self, x0, y, z0, x1, z1, block=None, props=None):
        for x in range(x0, x1 + 1):
            self.put(x, y, z0, block or self.stone(x, y, z0), props)
            self.put(x, y, z1, block or self.stone(x, y, z1), props)
        for z in range(z0 + 1, z1):
            self.put(x0, y, z, block or self.stone(x0, y, z), props)
            self.put(x1, y, z, block or self.stone(x1, y, z), props)

    def slab(self, x, y, z, stype="bottom"):
        self.put(x, y, z, self.pal["slab"], {"type": stype, "waterlogged": "false"})

    def stairs(self, x, y, z, facing, half="bottom"):
        self.put(x, y, z, self.pal["stairs"], {
            "facing": facing, "half": half, "shape": "straight", "waterlogged": "false"
        })

    def lantern(self, x, y, z, hanging=False):
        b = self.pal["glow"]
        if b == "sea_lantern":
            self.put(x, y, z, b)
        else:
            self.put(x, y, z, b, {"hanging": "true" if hanging else "false", "waterlogged": "false"})

    def floor(self, x0, z0, x1, z1, y=2, clear_h=20):
        self.box(x0, 0, z0, x1, y, z1)
        if clear_h > 0:
            self.clear(x0, y + 1, z0, x1, min(63, y + clear_h), z1)
        for x in range(x0, x1 + 1):
            for z in range(z0, z1 + 1):
                if x % 6 == 0 or z % 6 == 0:
                    self.put(x, y, z, self.pal["trim"])

    def stair_flight(self, x0, y0, z0, length, width=3, axis="z", direction=1, parapet=True):
        """Walkable monumental staircase with stone base, smooth stairs and solid headroom."""
        half_w = width // 2
        opp = {"z": {1: "south", -1: "north"}, "x": {1: "east", -1: "west"}}[axis][direction]
        for s in range(length):
            sy = y0 + s
            if axis == "z":
                sz = z0 + s * direction
                self.box(x0 - half_w, max(0, y0 - 1), sz, x0 + half_w, sy, sz)
                self.clear(x0 - half_w, sy + 1, sz, x0 + half_w, sy + 4, sz)
                for u in range(-half_w, half_w + 1):
                    self.stairs(x0 + u, sy, sz, opp)
                if parapet:
                    for side in (-half_w - 1, half_w + 1):
                        self.box(x0 + side, max(0, y0 - 1), sz, x0 + side, sy + 1, sz, self.pal["trim"])
                        self.put(x0 + side, sy + 2, sz, self.pal["wall"])
            else:
                sx = x0 + s * direction
                self.box(sx, max(0, y0 - 1), z0 - half_w, sx, sy, z0 + half_w)
                self.clear(sx, sy + 1, z0 - half_w, sx, sy + 4, z0 + half_w)
                for u in range(-half_w, half_w + 1):
                    self.stairs(sx, sy, z0 + u, opp)
                if parapet:
                    for side in (-half_w - 1, half_w + 1):
                        self.box(sx, max(0, y0 - 1), z0 + side, sx, sy + 1, z0 + side, self.pal["trim"])
                        self.put(sx, sy + 2, z0 + side, self.pal["wall"])

    def column(self, x, y, z, height, broken=False):
        for px in range(x - 1, x + 2):
            for pz in range(z - 1, z + 2):
                if self.cells.get((px, y - 1, pz), (AIR,))[0] == AIR:
                    self.box(px, 0, pz, px, y - 1, pz)
        self.box(x - 1, y, z - 1, x + 1, y, z + 1, self.pal["trim"])
        h = max(4, height - 4) if broken else height
        self.box(x, y + 1, z, x, y + h, z)
        for k in range(4, h, 4):
            self.box(x - 1, y + k, z - 1, x + 1, y + k, z + 1, self.pal["trim"])
        if not broken:
            self.box(x - 1, y + h, z - 1, x + 1, y + h, z + 1, self.pal["trim"])
            self.box(x - 2, y + h + 1, z - 2, x + 2, y + h + 1, z + 2,
                     self.pal["slab"], {"type": "bottom", "waterlogged": "false"})
        else:
            self.box(x + 2, y, z + 1, x + 4, y + 1, z + 2, "mossy_cobblestone" if self.climate == "warm" else self.pal["accent"])

    def arch(self, x, y, z, width=9, height=10, axis="x"):
        def p(u, v, b, depth=1):
            for d in range(depth):
                self.put(x + u if axis == "x" else x + d, y + v, z + d if axis == "x" else z + u, b)

        for u in range(width):
            rise = min(u, width - 1 - u, 3)
            for v in range(height):
                if u < 2 or u >= width - 2 or v >= height - 1 - rise:
                    p(u, v, self.stone(x + u, y + v, z), 2)
                else:
                    p(u, v, AIR, 2)
        for u in range(-1, width + 1):
            p(u, height, self.pal["trim"], 3)
        for u in range(0, width, 2):
            p(u, height + 1, self.pal["wall"])
        self.routes.append([x + width // 2, y, z + 1] if axis == "x" else [x + 1, y, z + width // 2])

    def _crown_cap(self, x0, z0, x1, z1, y0, crown="prang"):
        """Articulate tower/temple roofs with spires, lotus tiers, domes or battlements."""
        cx, cz = (x0 + x1) // 2, (z0 + z1) // 2
        w, d = x1 - x0 + 1, z1 - z0 + 1
        span = min(w, d)
        # Projecting cornice under crown
        self.ring(x0 - 1, y0, z0 - 1, x1 + 1, z1 + 1, self.pal["trim"])
        if crown == "prang":
            # Angkor Wat style horizontally banded tapering lotus tower
            steps = min(7, max(4, span // 2))
            cy = y0 + 1
            for t in range(steps):
                ins = (t * max(1, span // 2 - 1)) // steps
                self.box(x0 + ins, cy, z0 + ins, x1 - ins, cy + 1, z1 - ins)
                self.ring(x0 + ins, cy + 1, z0 + ins, x1 - ins, z1 - ins, self.pal["trim"])
                for px in (x0 + ins, x1 - ins):
                    for pz in (z0 + ins, z1 - ins):
                        self.put(px, cy + 2, pz, self.pal["wall"])
                cy += 2
            self.box(cx, cy, cz, cx, cy + 3, cz, self.pal["crown"])
            self.put(cx, cy + 4, cz, self.pal["beacon"])
        elif crown == "needle":
            # Frostspire / Gothic stacked needle spire + 4 corner pinnacles
            for px in (x0, x1):
                for pz in (z0, z1):
                    self.box(px, y0 + 1, pz, px, y0 + 4, pz, self.pal["dark"])
                    self.put(px, y0 + 5, pz, self.pal["wall"])
                    self.lantern(px, y0 + 6, pz)
            cy = y0 + 1
            r = max(2, span // 2)
            while r >= 1 and cy < 61:
                self.box(cx - r, cy, cz - r, cx + r, cy + 1, cz + r,
                         self.pal["dark"] if r % 2 else self.pal["trim"])
                r -= 1
                cy += 2
            self.box(cx, cy, cz, cx, min(61, cy + 4), cz, self.pal["dark"])
            self.lantern(cx, min(62, cy + 5), cz)
        elif crown == "dome":
            # Ribbed dome with translucent glass panels and top lantern cupola
            rad = max(3, span // 2)
            dome_h = min(rad, max(4, 59 - y0))
            for dy in range(dome_h):
                rr = math.sqrt(max(0.2, 1.0 - (dy / max(1, dome_h)) ** 2)) * rad
                for x in range(cx - rad, cx + rad + 1):
                    for z in range(cz - rad, cz + rad + 1):
                        dist = math.hypot(x - cx, z - cz)
                        if rr - 1.3 <= dist <= rr + 0.4:
                            rib = abs(x - cx) <= 1 or abs(z - cz) <= 1 or abs(abs(x - cx) - abs(z - cz)) <= 1
                            b = self.pal["trim"] if rib else self.pal["glass"]
                            self.put(x, y0 + 1 + dy, z, b)
            cy = min(60, y0 + 1 + dome_h)
            self.box(cx - 1, cy, cz - 1, cx + 1, cy + 1, cz + 1, self.pal["trim"])
            self.put(cx, cy + 2, cz, self.pal["beacon"])
            self.lantern(cx, min(63, cy + 3), cz)
        elif crown == "pagoda":
            # Curved overhanging multi-eave roof tiers
            cy = y0 + 1
            for eave in range(4):
                overhang = 2 - eave
                xa, xb = x0 - overhang, x1 + overhang
                za, zb = z0 - overhang, z1 + overhang
                if xb - xa < 2 or zb - za < 2 or cy > 59:
                    break
                self.ring(xa, cy, za, xb, zb, self.pal["trim"])
                self.box(xa + 1, cy + 1, za + 1, xb - 1, cy + 1, zb - 1)
                for px in (xa, xb):
                    for pz in (za, zb):
                        self.put(px, cy + 1, pz, self.pal["wall"])
                cy += 2
            self.box(cx - 1, cy, cz - 1, cx + 1, cy + 1, cz + 1, self.pal["trim"])
            self.put(cx, min(62, cy + 2), cz, self.pal["beacon"])
        else:
            # Battlement + 4 corner bartizans + glowing braziers
            self.ring(x0 - 1, y0 + 1, z0 - 1, x1 + 1, z1 + 1, self.pal["trim"])
            for x in range(x0 - 1, x1 + 2, 2):
                self.put(x, y0 + 2, z0 - 1, self.pal["wall"])
                self.put(x, y0 + 2, z1 + 1, self.pal["wall"])
            for z in range(z0 - 1, z1 + 2, 2):
                self.put(x0 - 1, y0 + 2, z, self.pal["wall"])
                self.put(x1 + 1, y0 + 2, z, self.pal["wall"])
            for px in (x0 - 1, x1 + 1):
                for pz in (z0 - 1, z1 + 1):
                    self.box(px - 1, y0, pz - 1, px + 1, y0 + 3, pz + 1, self.pal["trim"])
                    self.put(px, y0 + 4, pz, self.pal["accent"])
                    self.lantern(px, y0 + 5, pz)

    def tiered_tower(self, x, z, w, d, y0=3, stories=3, floor_h=7, crown="prang", broken=False):
        """Stacked multi-story tower with flared plinth, stringcourses, arched bays & crown."""
        # Ground anchor plinth (keep interior walkable at y0!)
        for px in range(x - 1, x + w + 1):
            for pz in range(z - 1, z + d + 1):
                if self.cells.get((px, y0 - 1, pz), (AIR,))[0] == AIR:
                    self.box(px, 0, pz, px, y0 - 1, pz)
        cy = y0
        cur_x0, cur_z0, cur_x1, cur_z1 = x, z, x + w - 1, z + d - 1
        for st in range(stories):
            if broken and st == stories - 1:
                self.ring(cur_x0, cy, cur_z0, cur_x1, cur_z1, self.pal["trim"])
                for h in range(1, max(3, floor_h // 2)):
                    for xx in range(cur_x0, cur_x1 + 1):
                        if (xx + st) % 3 != 0:
                            self.put(xx, cy + h, cur_z0, self.stone(xx, cy + h, cur_z0))
                            self.put(xx, cy + h, cur_z1, self.stone(xx, cy + h, cur_z1))
                cy += max(3, floor_h // 2)
                break
            # Story floor slab + clear interior
            self.box(cur_x0, cy - 1, cur_z0, cur_x1, cy - 1, cur_z1)
            self.clear(cur_x0 + 1, cy, cur_z0 + 1, cur_x1 - 1, cy + floor_h - 1, cur_z1 - 1)
            # Outer walls + recessed arched windows / ground doorways
            for h in range(floor_h):
                self.ring(cur_x0, cy + h, cur_z0, cur_x1, cur_z1)
            if st == 0:
                # Outer flared skirt on ground level (leaving cardinal doorways open)
                self.ring(cur_x0 - 1, cy, cur_z0 - 1, cur_x1 + 1, cur_z1 + 1, self.pal["trim"])
                self.ring(cur_x0 - 1, cy + 1, cur_z0 - 1, cur_x1 + 1, cur_z1 + 1, self.pal["trim"])
            mid_x, mid_z = (cur_x0 + cur_x1) // 2, (cur_z0 + cur_z1) // 2
            for dx in range(-1, 2):
                if cur_x0 + 2 <= mid_x + dx <= cur_x1 - 2:
                    for h in range(1 if st > 0 else 0, floor_h - 2):
                        b = self.pal["glass"] if (st > 0 and h > 1) else AIR
                        self.put(mid_x + dx, cy + h, cur_z0, b)
                        self.put(mid_x + dx, cy + h, cur_z1, b)
                        if st == 0 and h <= 2:
                            self.put(mid_x + dx, cy + h, cur_z0 - 1, AIR)
                            self.put(mid_x + dx, cy + h, cur_z1 + 1, AIR)
            for dz in range(-1, 2):
                if cur_z0 + 2 <= mid_z + dz <= cur_z1 - 2:
                    for h in range(1 if st > 0 else 0, floor_h - 2):
                        b = self.pal["glass"] if st > 0 else AIR
                        self.put(cur_x0, cy + h, mid_z + dz, b)
                        self.put(cur_x1, cy + h, mid_z + dz, b)
                        if st == 0 and h <= 2:
                            self.put(cur_x0 - 1, cy + h, mid_z + dz, AIR)
                            self.put(cur_x1 + 1, cy + h, mid_z + dz, AIR)
            # Corner pilasters (wall depth)
            for px in (cur_x0 - 1, cur_x1 + 1):
                for pz in (cur_z0 - 1, cur_z1 + 1):
                    self.box(px, cy, pz, px, cy + floor_h - 1, pz, self.pal["trim"])
            # Projecting cornice separating stories
            self.ring(cur_x0 - 1, cy + floor_h, cur_z0 - 1, cur_x1 + 1, cur_z1 + 1, self.pal["trim"])
            # Interior floor ceiling
            self.box(cur_x0, cy + floor_h, cur_z0, cur_x1, cy + floor_h, cur_z1)
            if st > 0:
                self.lantern(cur_x0 - 1, cy + floor_h + 1, cur_z0 - 1)
                self.lantern(cur_x1 + 1, cy + floor_h + 1, cur_z1 + 1)
            cy += floor_h + 1
            if cur_x1 - cur_x0 >= 8 and cur_z1 - cur_z0 >= 8:
                cur_x0 += 1
                cur_z0 += 1
                cur_x1 -= 1
                cur_z1 -= 1
        if not broken:
            self._crown_cap(cur_x0, cur_z0, cur_x1, cur_z1, cy - 1, crown=crown)
        return cy

    def tiered_temple(self, x, z, w, d, y0=3, stories=3, story_h=7, crown="prang", stairs_side="south"):
        """Grand multi-story terraced temple with outer galleries, internal access stairs and crown."""
        self.floor(x, z, x + w - 1, z + d - 1, y0 - 1, clear_h=stories * story_h + 18)
        cx, cz = x + w // 2, z + d // 2
        cy = y0
        for st in range(stories):
            ins = st * 4
            xa, xb = x + ins, x + w - 1 - ins
            za, zb = z + ins, z + d - 1 - ins
            if xb - xa < 8 or zb - za < 8:
                break
            sh = max(5, story_h - st)
            # Outer colonnade / walkable terrace perimeter on upper tiers
            self.box(xa, cy - 1, za, xb, cy - 1, zb)
            self.clear(xa, cy, za, xb, cy + sh - 1, zb)
            # Colonnade pillars every 4 blocks around story perimeter
            for px in range(xa, xb + 1, 4):
                self.box(px, cy, za, px, cy + sh - 1, za, self.pal["trim"])
                self.box(px, cy, zb, px, cy + sh - 1, zb, self.pal["trim"])
            for pz in range(za, zb + 1, 4):
                self.box(xa, cy, pz, xa, cy + sh - 1, pz, self.pal["trim"])
                self.box(xb, cy, pz, xb, cy + sh - 1, pz, self.pal["trim"])
            # Inner chamber walls recessed by 2 blocks for deep shadow relief
            ia, ib = xa + 2, xb - 2
            ja, jb = za + 2, zb - 2
            if ib - ia >= 4 and jb - ja >= 4:
                for h in range(sh):
                    self.ring(ia, cy + h, ja, ib, jb)
                # Cardinal grand doors / glowing arched windows
                for h in range(0, min(5, sh - 1)):
                    self.clear(cx - 1, cy + h, ja, cx + 1, cy + h, ja)
                    self.clear(cx - 1, cy + h, jb, cx + 1, cy + h, jb)
                    self.clear(ia, cy + h, cz - 1, ia, cy + h, cz + 1)
                    self.clear(ib, cy + h, cz - 1, ib, cy + h, cz + 1)
                if st > 0:
                    for ux in range(ia + 3, ib - 2, 4):
                        for h in (2, 3):
                            self.put(ux, cy + h, ja, self.pal["glass"])
                            self.put(ux, cy + h, jb, self.pal["glass"])
            # Projecting cornice & roof slab for next tier
            self.ring(xa - 1, cy + sh, za - 1, xb + 1, zb + 1, self.pal["trim"])
            for px in range(xa - 1, xb + 2, 3):
                self.put(px, cy + sh + 1, za - 1, self.pal["wall"])
                self.put(px, cy + sh + 1, zb + 1, self.pal["wall"])
            self.box(ia, cy + sh, ja, ib, cy + sh, jb)
            if st == 0:
                self.lantern(cx - 2, cy + 3, jb + 1)
                self.lantern(cx + 2, cy + 3, jb + 1)
            # Connect ground/terrace up to story 2 terrace cleanly along exterior axis
            if st < stories - 1 and stairs_side == "south":
                next_zb = z + d - 1 - (st + 1) * 4
                step_len = sh + 1
                self.stair_flight(cx, cy, zb + 2, step_len, width=3, axis="z", direction=-1, parapet=True)
                # Ensure doorway/terrace landing connects seamlessly
                self.box(cx - 2, cy + sh, next_zb, cx + 2, cy + sh, zb - 1)
                self.clear(cx - 2, cy + sh + 1, next_zb, cx + 2, cy + sh + 5, zb + 1)
            cy += sh + 1
        # Final crown on top story
        top_ins = max(0, (stories - 1) * 4) + 2
        if x + top_ins + 4 <= x + w - 1 - top_ins:
            self._crown_cap(x + top_ins, z + top_ins, x + w - 1 - top_ins, z + d - 1 - top_ins, cy - 1, crown=crown)
        return cy

    def skybridge(self, x0, z0, x1, z1, y, width=5):
        """Elevated arched walkway connecting upper stories of adjacent towers."""
        hw = width // 2
        if abs(x1 - x0) >= abs(z1 - z0):
            xa, xb = min(x0, x1), max(x0, x1)
            zc = (z0 + z1) // 2
            self.box(xa, y, zc - hw, xb, y, zc + hw, self.pal["accent"])
            self.clear(xa, y + 1, zc - hw, xb, y + 5, zc + hw)
            for s in (-hw, hw):
                self.box(xa, y + 1, zc + s, xb, y + 1, zc + s, self.pal["wall"])
            for x in range(xa, xb + 1, 4):
                self.box(x, y - 3, zc - hw, x, y - 1, zc - hw, self.pal["trim"])
                self.box(x, y - 3, zc + hw, x, y - 1, zc + hw, self.pal["trim"])
                self.lantern(x, y + 2, zc - hw)
                self.lantern(x, y + 2, zc + hw)
        else:
            za, zb = min(z0, z1), max(z0, z1)
            xc = (x0 + x1) // 2
            self.box(xc - hw, y, za, xc + hw, y, zb, self.pal["accent"])
            self.clear(xc - hw, y + 1, za, xc + hw, y + 5, zb)
            for s in (-hw, hw):
                self.box(xc + s, y + 1, za, xc + s, y + 1, zb, self.pal["wall"])
            for z in range(za, zb + 1, 4):
                self.box(xc - hw, y - 3, z, xc - hw, y - 1, z, self.pal["trim"])
                self.box(xc + hw, y - 3, z, xc + hw, y - 1, z, self.pal["trim"])
                self.lantern(xc - hw, y + 2, z)
                self.lantern(xc + hw, y + 2, z)

    def hall(self, x, z, w, d, y=3, height=10):
        self.floor(x, z, x + w - 1, z + d - 1, y - 1, clear_h=height + 12)
        for px in (x, x + w - 1):
            self.box(px, y, z, px, y + height, z + d - 1)
        for pz in (z, z + d - 1):
            self.box(x, y, pz, x + w - 1, y + height, pz)
        for pz in (z, z + d - 1):
            self.clear(x + w // 2 - 2, y, pz, x + w // 2 + 2, y + 6, pz)
        for layer in range(4):
            self.box(x + layer, y + height + layer, z - 1, x + w - 1 - layer, y + height + layer, z + d)
        self.chest(x + 3, y, z + 3)

    def chest(self, x, y, z):
        if self.name.endswith("_arena") or self.name.endswith("_shrine"):
            return
        self.put(x, y, z, "chest", {"facing": "south", "type": "single", "waterlogged": "false"},
                 {"id": "minecraft:chest", "LootTable": "dinoworld:chests/" + self.name})
        self.put(x, y + 1, z, AIR)
        self.chests.append([x, y, z])

    def tree(self, x, y, z, height=16):
        cold = self.climate == "ice"
        log = "dinoworld:wollemia_log" if cold else "dinoworld:metasequoia_log"
        leaves = "dinoworld:wollemia_leaves" if cold else "dinoworld:metasequoia_leaves"
        for px in (x, x + 1):
            for pz in (z, z + 1):
                if self.cells.get((px, y - 1, pz), (AIR,))[0] == AIR:
                    self.box(px, 0, pz, px, y - 1, pz, "mossy_cobblestone")
        self.box(x, y, z, x + 1, y + height, z + 1, log, {"axis": "y"})
        for dx, dz in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            for step in range(1, 7):
                self.box(x + dx * step, y + max(0, 3 - step // 2), z + dz * step,
                         x + dx * step + 1, y + max(0, 3 - step // 2) + 1, z + dz * step + 1,
                         log, {"axis": "x" if dx else "z"})
        for dy, r in ((height - 4, 6), (height - 1, 5), (height + 2, 3)):
            for dx in range(-r, r + 1):
                for dz in range(-r, r + 1):
                    if dx * dx + dz * dz < r * r:
                        self.put(x + dx, y + dy, z + dz, leaves,
                                 {"distance": "1", "persistent": "true", "waterlogged": "false"})

    def weather(self):
        for (x, y, z), (b, p, n) in list(self.cells.items()):
            if n or y < 3 or self.cells.get((x, y + 1, z), (AIR,))[0] != AIR:
                continue
            if b.endswith(("stone_bricks", "cobblestone")) and self.rng.random() < .06:
                self.put(x, y + 1, z, "snow" if self.climate == "ice" else "moss_carpet")
        if self.climate == "warm":
            for (x, y, z), (b, props, nbt) in list(self.cells.items()):
                if y < 6 or not b.endswith("stone_bricks") or (x * 13 + z * 7 + y) % 53:
                    continue
                for dx, dz, face in ((0, 1, "north"), (0, -1, "south"), (1, 0, "west"), (-1, 0, "east")):
                    if self.cells.get((x + dx, y, z + dz), (AIR,))[0] != AIR:
                        continue
                    for drop in range(4):
                        if self.cells.get((x + dx, y - drop, z + dz), (AIR,))[0] != AIR:
                            break
                        if self.cells.get((x, y - drop, z), (AIR,))[0] == AIR:
                            break
                        self.put(x + dx, y - drop, z + dz, "vine", {face: "true"})
                    break
        for x, y, z in self.routes:
            self.clear(x - 1, y, z, x + 1, y + 2, z)
        self.chests = [list(p) for p, b in self.cells.items() if b[0] == "minecraft:chest"]
        for x, y, z in self.chests:
            self.clear(x, y + 1, z, x, y + 2, z)


# ---------------------------------------------------------------------------
# Multi-Story Structure Builders (all 18 layouts distinct & multi-tiered)
# ---------------------------------------------------------------------------

def courtyard(r):
    """3-story Monastery / DNA Vault / Glacial Outpost with twin flank towers, skybridges & upper galleries."""
    w, d = r.width, r.depth
    ice = r.climate == "ice"
    r.floor(2, 2, w - 3, d - 3, y=2, clear_h=22)
    # Grand entry gateway + outer reflecting pool
    r.arch(w // 2 - 5, 3, d - 6, 11, 12)
    r.box(w // 2 - 3, 2, d - 18, w // 2 + 3, 2, d - 12, "blue_ice" if ice else "water")
    r.box(w // 2 - 4, 1, d - 19, w // 2 + 4, 1, d - 11, "packed_ice" if ice else "mossy_cobblestone")
    # 3-story stepped central temple/fortress
    tw = min(30, w - 18)
    td = min(24, d - 22)
    tx, tz = w // 2 - tw // 2, 6
    crown = "needle" if ice else "prang"
    r.tiered_temple(tx, tz, tw, td, y0=3, stories=3, story_h=7, crown=crown, stairs_side="south")
    # Flanking 3-story corner bastion towers connected by 2nd-floor skybridges
    top_l = r.tiered_tower(4, d - 22, 9, 9, y0=3, stories=3 if not ice else 3, floor_h=6,
                           crown="needle" if ice else "battlement")
    r.tiered_tower(w - 13, d - 22, 9, 9, y0=3, stories=3, floor_h=6,
                   crown="needle" if ice else "pagoda")
    r.skybridge(13, d - 18, w - 13, d - 18, y=10, width=5)
    # Perimeter colonnades linking front towers to central sanctum
    for x in (6, w - 7):
        for z in range(10, d - 22, 7):
            r.column(x, 3, z, 11, broken=(z // 7 + x) % 5 == 0)
    # Accessible staircases from courtyard into upper tower walkways
    r.stair_flight(8, 3, d - 9, 7, width=3, axis="z", direction=-1)
    r.stair_flight(w - 9, 3, d - 9, 7, width=3, axis="z", direction=-1)
    r.tree(6, 3, 7, 16)
    if r.name == "abandoned_research_station":
        for i, m in enumerate(["dna_analyzer", "archaeology_analyzer", "egg_incubator", "food_synthesizer"]):
            r.put(w // 2 - 6 + i * 4, 3, tz + td // 2, "dinoworld:" + m, {"facing": "south"})
        r.chest(w // 2 - 4, 3, tz + 4)
        r.chest(w // 2 + 4, 3, tz + 4)
        r.chest(8, 3, d - 18)
        r.chest(w - 9, 3, d - 18)
    else:
        # mesozoic_dna_vault / glacial_dna_outpost
        r.put(w // 2, 3, tz + td // 2, "dinoworld:archaeology_analyzer" if ice else "dinoworld:dna_analyzer", {"facing": "south"})
        for cx, cz in ((w // 2 - 4, tz + 4), (w // 2 + 4, tz + 4), (8, d - 18), (w - 9, d - 18)):
            r.chest(cx, 3, cz)


def ziggurat(r):
    """Angkor Wat 5-tower Temple-Mountain: 7-stepped pyramid + 4 corner prangs + glowing amber central spire."""
    w, d = r.width, r.depth
    r.floor(2, 2, w - 3, d - 3, y=2, clear_h=22)
    # 7 terraced masonry tiers rising to y=23
    for tier in range(7):
        ins = 5 + tier * 3
        r.box(ins, 3 + tier * 3, ins, w - 1 - ins, 5 + tier * 3, d - 1 - ins)
        r.ring(ins, 5 + tier * 3, ins, w - 1 - ins, d - 1 - ins, r.pal["trim"])
    # 4 monumental staircases slicing all 4 faces of the ziggurat
    r.stair_flight(w // 2, 3, d - 4, 21, width=5, axis="z", direction=-1)
    r.stair_flight(w // 2, 3, 3, 21, width=5, axis="z", direction=1)
    r.stair_flight(3, 3, d // 2, 21, width=5, axis="x", direction=1)
    r.stair_flight(w - 4, 3, d // 2, 21, width=5, axis="x", direction=-1)
    # Summit Angkor central Prang tower (y=24..57) + Amber heart
    r.tiered_tower(w // 2 - 6, d // 2 - 6, 13, 13, y0=22, stories=3, floor_h=6, crown="prang")
    r.clear(w // 2 - 3, 24, d // 2 - 3, w // 2 + 3, 28, d // 2 + 3)
    for dy in range(25, 31):
        r.put(w // 2, dy, d // 2, "shroomlight" if dy == 26 else "honey_block")
    r.box(w // 2 - 1, 25, d // 2 - 1, w // 2 + 1, 27, d // 2 + 1, "honey_block")
    r.put(w // 2, 26, d // 2, "shroomlight")
    # 4 Corner Quincunx Prang towers on middle terrace (y=14..38)
    for cx, cz in ((13, 13), (w - 22, 13), (13, d - 22), (w - 22, d - 22)):
        r.tiered_tower(cx, cz, 9, 9, y0=12, stories=2, floor_h=5, crown="prang")
    # Lower crypt entrances flanking North & South stairs (keeps all 4 exterior stairs intact)
    r.clear(w // 2 - 8, 3, 3, w // 2 - 4, 7, 20)
    r.clear(w // 2 + 4, 3, 3, w // 2 + 8, 7, 20)
    r.clear(14, 3, 14, w - 15, 7, 20)
    r.clear(14, 3, 14, 20, 7, d // 2 + 2)
    r.chest(w // 2 - 4, 3, 16)
    r.chest(w // 2 + 4, 3, 16)
    r.chest(16, 3, d // 2 - 4)
    r.arch(w // 2 - 10, 3, 3, 8, 8)
    r.tree(7, 3, d - 13, 17)
    r.tree(w - 11, 3, 7, 17)


def fossil(r):
    """Terraced 3-level paleontological pit overlooked by a 3-story cantilevered Archive Tower & gantry."""
    w, d = r.width, r.depth
    r.floor(2, 2, w - 3, d - 3, y=7, clear_h=18)
    for level in range(3):
        r.clear(10 + level * 4, 2 + level * 2, 12 + level * 4, w - 11 - level * 4, 10, d - 11 - level * 4)
    r.stair_flight(w // 2, 2, d - 14, 6, width=5, axis="z", direction=1)
    # Massive articulated skeleton & fossil ore seams in deep pit
    for x in range(18, w - 17):
        r.put(x, 3, d // 2 + 2, "bone_block", {"axis": "x"})
        if x % 4 == 0:
            for sign in (-1, 1):
                for k in range(1, 7):
                    r.put(x, 3 + (k // 3), d // 2 + 2 + sign * k, "bone_block", {"axis": "z"})
    r.box(15, 3, d // 2, 18, 6, d // 2 + 4, "bone_block")
    r.clear(14, 4, d // 2 + 1, 16, 5, d // 2 + 3)
    for x in range(16, w - 15, 4):
        r.put(x, 2, d // 2 - 7, "dinoworld:mesozoic_fossil_ore")
    # 3-story Archive Tower on North terrace with cantilevered crane arm over pit
    r.tiered_tower(5, 4, 15, 15, y0=8, stories=3, floor_h=7, crown="pagoda")
    r.box(12, 28, 12, 12, 33, 28, r.pal["dark"])
    r.box(11, 20, 26, 13, 27, 26, "iron_bars")
    r.tiered_tower(w - 16, 5, 11, 11, y0=8, stories=2, floor_h=7, crown="battlement", broken=True)
    r.skybridge(19, 11, w - 16, 11, y=16, width=5)
    r.arch(w // 2 - 5, 8, d - 7, 11, 12)
    for x in (6, w - 7):
        for z in (26, 40, 52):
            r.column(x, 8, z, 11, broken=(z == 40))
    r.chest(11, 8, 9)
    r.chest(w - 11, 8, 9)
    r.put(22, 8, 10, "campfire", {"lit": "true", "signal_fire": "false", "waterlogged": "false", "facing": "north"})


def mountain(r):
    """Volcanic Citadel (3-story fortress on volcano slope) or Crater Observatory (3-story ribbed dome)."""
    w, d = r.width, r.depth
    cx, cz = w // 2, d // 2
    volcano = r.layout == "volcano"
    for x in range(w):
        for z in range(d):
            dx, dz = x - cx, z - cz
            dist = math.hypot(dx, dz)
            if dist > w / 2 - 2:
                continue
            ripple = 1.4 * math.sin(x * .37) + 1.1 * math.cos(z * .27)
            h = max(1, int((w / 2 - 2 - dist) * .85 + ripple)) if volcano else max(2, int(4 + 8 * math.exp(-((dist - 21) / 6) ** 2) + ripple))
            if volcano and dist < 8:
                h = 24
            for y in range(h + 1):
                b = "dinoworld:volcanic_basalt" if volcano else "tuff"
                if y == h:
                    b = "blackstone" if volcano else "mossy_cobblestone"
                if volcano and y == h and (dist < 7 or abs(dx - 5 * math.sin(z * .12)) < 1.6 and dz > 0):
                    b = "lava"
                if not volcano and dist < 5 and y == h:
                    b = "dinoworld:meteorite_rock"
                r.put(x, y, z, b)
    if volcano:
        # Multi-story Obsidian/Blackstone Citadel terrace overlooking crater
        r.floor(6, d - 28, 28, d - 8, y=7, clear_h=48)
        r.tiered_temple(7, d - 27, 20, 18, y0=8, stories=3, story_h=7, crown="battlement", stairs_side="south")
        r.tiered_tower(4, d - 20, 9, 9, y0=8, stories=3, floor_h=7, crown="needle")
        r.skybridge(18, d - 18, 29, d - 27, y=17, width=5)
        r.stair_flight(16, 1, d - 1, 7, width=5, axis="z", direction=-1)
        r.box(cx - 2, 24, cz - 2, cx + 2, 24, cz + 2, "lava")
        r.put(17, 8, d - 18, "gilded_blackstone")
        r.chest(11, 8, d - 22)
        r.chest(22, 8, d - 22)
    else:
        # Impact Crater + 3-story Ribbed Astral Observatory Dome on South-West rim
        r.floor(6, d - 27, 27, d - 8, y=7, clear_h=48)
        r.tiered_tower(8, d - 26, 17, 17, y0=8, stories=3, floor_h=7, crown="dome")
        r.tiered_tower(24, d - 20, 8, 8, y0=8, stories=2, floor_h=6, crown="needle")
        r.stair_flight(16, 1, d - 1, 7, width=5, axis="z", direction=-1)
        r.box(cx - 2, 3, cz - 2, cx + 2, 8, cz + 2, "amethyst_block")
        r.put(cx, 9, cz, "crying_obsidian")
        r.put(cx, 2, cz, "ancient_debris")
        r.chest(11, 8, d - 22)
        r.chest(22, 8, d - 22)
    for x in (cx - 15, cx + 15):
        for z in (cz - 16, cz + 16):
            r.column(x, 12, z, 11, broken=True)


def cavern(r):
    """Frostspire Cathedral & Ribbed Mammoth Vault: multi-tiered ice nave + 5 Gothic spires."""
    w, d = r.width, r.depth
    r.floor(1, 1, w - 2, d - 2, y=2, clear_h=22)
    # Ribbed Cathedral Ice Nave dome shell (y=3..32)
    for x in range(4, w - 4):
        for z in range(4, d - 4):
            radial = ((x - w / 2) / (w / 2 - 5)) ** 2 + ((z - d / 2) / (d / 2 - 5)) ** 2
            roof = 10 + int(22 * math.sqrt(max(0, 1 - radial)))
            if radial > 1:
                continue
            if abs(x - w // 2) < 5 and z > d // 2:
                continue
            rib = (x % 8 == 0 or z % 8 == 0)
            for y in range(max(3, roof - 2), roof + 1):
                b = "quartz_bricks" if rib else ("dinoworld:ancient_glacier_ice" if (x + z) % 4 else "packed_ice")
                r.put(x, y, z, b)
            if radial > .85:
                r.box(x, 3, z, x, roof, z, "packed_ice")
    r.arch(w // 2 - 7, 3, d - 9, 15, 16)
    # Central Frostspire rising out of the cathedral dome + 4 corner Gothic ice spires
    r.tiered_tower(w // 2 - 5, d // 2 - 5, 11, 11, y0=28, stories=2, floor_h=6, crown="needle")
    for cx, cz in ((6, 6), (w - 15, 6), (6, d - 15), (w - 15, d - 15)):
        r.tiered_tower(cx, cz, 9, 9, y0=3, stories=3, floor_h=7, crown="needle")
    # 2nd-story interior viewing balcony around giant mammoth effigy
    for x in (13, w - 14):
        for z in range(14, d - 13, 8):
            r.column(x, 3, z, 11)
    # Giant mammoth effigy with ivory tusks
    r.box(w // 2 - 5, 4, d // 2 - 7, w // 2 + 5, 11, d // 2 + 6, "brown_wool")
    for x in (w // 2 - 4, w // 2 + 4):
        for z in (d // 2 - 5, d // 2 + 4):
            r.box(x, 3, z, x + 1, 6, z + 1, "bone_block")
    r.box(w // 2 - 3, 7, d // 2 + 6, w // 2 + 3, 13, d // 2 + 10, "brown_wool")
    for sign in (-1, 1):
        for k in range(8):
            r.put(w // 2 + sign * (3 + k // 3), 7 + max(0, k - 4), d // 2 + 10 + k, "bone_block", {"axis": "z"})
    r.box(8, 3, 15, 11, 5, 18, "dinoworld:ice_age_fossil_ore")
    r.chest(w // 2 - 10, 3, d // 2)
    r.chest(w // 2 + 10, 3, d // 2)


def marine(r):
    """3-story Atlantis Cathedral: sealed dry lower lab (y=3..24) + upper clerestory drum, flying buttresses & tall dome spire (y=25..55)."""
    w, d = r.width, r.depth
    r.floor(2, 2, w - 3, d - 3, y=2, clear_h=22)
    # 1. Sealed Lower Dry Basilica & Airlock strictly inside x=16..48, y=2..28, z=13..59
    r.box(17, 3, 14, 47, 23, 44, "prismarine_bricks")
    r.clear(18, 3, 15, 46, 20, 43)
    # Solid watertight ceiling cap y=21..25 (never breachable by water flood check!)
    r.box(16, 21, 13, 48, 25, 45, "dark_prismarine")
    # Decorative interior columns & stained glass windows on Story 1
    for x in (17, 47):
        for z in range(18, 41, 6):
            r.box(x, 7, z, x, 13, z + 1, "cyan_stained_glass")
    for x in range(20, 46, 6):
        for z in (18, 40):
            r.column(x, 3, z, 15)
    # Sealed airlock corridor (z=45..58) with twin iron doors
    r.clear(30, 3, 44, 34, 7, 58)
    r.box(28, 3, 45, 28, 9, 59, "dark_prismarine")
    r.box(36, 3, 45, 36, 9, 59, "dark_prismarine")
    r.box(28, 9, 45, 36, 9, 59, "dark_prismarine")
    for z in (46, 57):
        for x in range(29, 36):
            r.box(x, 3, z, x, 8, z, "glass")
    for z in (57, 46):
        r.put(32, 3, z, "iron_door", {"half": "lower", "facing": "north", "hinge": "left", "open": "false", "powered": "false"})
        r.put(32, 4, z, "iron_door", {"half": "upper", "facing": "north", "hinge": "left", "open": "false", "powered": "false"})
    for z in (56, 58, 45, 47):
        r.put(32, 3, z, "stone_pressure_plate", {"powered": "false"})
    # 2. Exterior Flying Buttresses & 4 Tall Atlantis Corner Spires (strictly outside x=16..48, z=13..45)
    for px, pz in ((5, 6), (51, 6), (5, 46), (51, 46)):
        r.tiered_tower(px, pz, 8, 8, y0=3, stories=3, floor_h=7, crown="needle")
    for x in (15, 49):
        for z in range(16, 44, 6):
            r.box(x, 3, z, x, 24, z + 1, "dark_prismarine")
            r.put(x, 25, z, "sea_lantern")
    # High exterior flying arches linking corner spires to upper rotunda
    r.skybridge(13, 10, 51, 10, y=24, width=3)
    r.skybridge(13, 48, 51, 48, y=24, width=3)
    # 3. Story 2 & 3 Upper Clerestory Rotunda + Ribbed Atlantis Dome & Spire (y=26..56, perched safely atop solid y=21..25 ceiling!)
    r.tiered_tower(21, 18, 23, 23, y0=25, stories=2, floor_h=6, crown="dome")
    # Sea kelp gardens + lower lab stations & accessible dry chests
    for x in (6, 56):
        for z in (16, 28, 40):
            r.put(x, 3, z, "dinoworld:ancient_kelp")
    for x in (23, 41):
        for z in (22, 35):
            r.put(x, 20, z, "sea_lantern")
    r.put(26, 3, 22, "dinoworld:dna_analyzer", {"facing": "south"})
    r.chest(24, 3, 20)
    r.chest(40, 3, 20)


def aviary(r):
    """3-story Aviary Biodome: 2-tier arched sanctuary surrounding a soaring central metasequoia + dome ribs."""
    w, d = r.width, r.depth
    r.floor(2, 2, w - 3, d - 3, y=2, clear_h=22)
    r.arch(w // 2 - 5, 3, d - 6, 11, 12)
    # Massive central prehistoric perch tree rising through center
    r.tree(w // 2 - 1, 3, d // 2 - 1, 26)
    # Circular 2-story arched gallery + ribbed dome frame wrapping the biodome (radius ~ 21..23)
    cx, cz = w // 2, d // 2
    for x in range(w):
        for z in range(d):
            dist = math.hypot(x - cx, z - cz)
            if 20.5 <= dist <= 23.0:
                if abs(x - cx) <= 3 and z > cz:
                    continue
                for y in range(3, 18):
                    bay = (int(math.atan2(z - cz, x - cx) * 8) % 2 == 0)
                    if bay or y in (3, 9, 10, 16, 17):
                        r.put(x, y, z, r.pal["trim"] if y in (9, 17) else r.stone(x, y, z))
            # Arched overhead biodome ribs meeting at y=42
            if 5.0 <= dist <= 22.0 and (abs(x - cx) <= 1 or abs(z - cz) <= 1 or abs(abs(x - cx) - abs(z - cz)) <= 1):
                ry = 18 + int(22 * math.sqrt(max(0.0, 1.0 - (dist / 22.0) ** 2)))
                r.box(x, ry - 1, z, x, ry, z, r.pal["trim"])
    r.box(cx - 3, 39, cz - 3, cx + 3, 41, cz + 3, r.pal["trim"])
    r.put(cx, 42, cz, r.pal["beacon"])
    # 4 corner 3-story Aviary watchtowers + upper perch balconies
    for tx, tz in ((5, 5), (w - 14, 5), (5, d - 14), (w - 14, d - 14)):
        r.tiered_tower(tx, tz, 9, 9, y0=3, stories=3, floor_h=6, crown="pagoda")
    r.skybridge(14, 9, w - 14, 9, y=10, width=5)
    r.put(cx - 6, 3, cz + 14, "dinoworld:egg_incubator", {"facing": "south"})
    for chest_pos in ((cx - 10, 3, cz - 8), (cx + 10, 3, cz - 8), (cx - 10, 3, cz + 8), (cx + 10, 3, cz + 8)):
        r.chest(*chest_pos)


def gate(r):
    """Jurassic Gate Twin 3-Story Fortified Bastions connected by a 2-tier Elevated Skybridge Gatehouse."""
    w, d = r.width, r.depth
    r.floor(2, 2, w - 3, d - 3, y=2, clear_h=22)
    # Twin massive 3-story Gate Bastion Towers (West & East)
    r.tiered_tower(5, 11, 18, 22, y0=3, stories=3, floor_h=8, crown="pagoda")
    r.tiered_tower(w - 23, 11, 18, 22, y0=3, stories=3, floor_h=8, crown="pagoda")
    # Flanking smaller outer watch turrets
    r.tiered_tower(4, 3, 8, 8, y0=3, stories=2, floor_h=6, crown="battlement")
    r.tiered_tower(w - 12, 3, 8, 8, y0=3, stories=2, floor_h=6, crown="battlement")
    # Grand double archways across center + 2nd & 3rd floor gatehouse skybridges
    r.arch(w // 2 - 8, 3, d // 2 - 3, 17, 17)
    r.arch(w // 2 - 8, 3, d // 2 + 2, 17, 17)
    r.skybridge(22, d // 2 - 2, w - 22, d // 2 - 2, y=21, width=7)
    r.box(w // 2 - 7, 22, d // 2 - 5, w // 2 + 7, 27, d // 2 + 1, r.pal["trim"])
    r.clear(w // 2 - 5, 22, d // 2 - 4, w // 2 + 5, 26, d // 2)
    r._crown_cap(w // 2 - 6, d // 2 - 4, w // 2 + 6, d // 2 + 2, 28, crown="prang")
    # Accessible courtyard chests & feeder/water trough
    r.put(w // 2 - 5, 3, 10, "dinoworld:feeder", {"facing": "south"})
    r.box(w // 2 + 3, 2, 9, w // 2 + 7, 2, 12, "water")
    r.chest(w // 2 - 8, 3, 14)
    r.chest(w // 2 + 8, 3, 14)
    r.tree(w - 10, 3, d - 11, 16)


def island(r):
    """Sanctuary Island / Lost Valley crowned with a 3-story Monumental Temple, corner towers & grand stairs."""
    w, d = r.width, r.depth
    ice = r.climate == "ice"
    for x in range(w):
        for z in range(d):
            dist = math.hypot((x - w / 2) * .95, z - d / 2)
            if dist > w / 2 - 1:
                continue
            h = max(1, min(10, int((w / 2 - dist) * .5)))
            for y in range(h + 1):
                b = "stone" if y < h - 2 else "dirt"
                if y == h:
                    b = "snow_block" if ice else "grass_block"
                r.put(x, y, z, b)
    # Clear upper plateau and erect 3-story temple complex
    r.tiered_temple(24, 16, 32, 26, y0=11, stories=3, story_h=7, crown="needle" if ice else "prang")
    r.tiered_tower(12, 32, 10, 10, y0=11, stories=2, floor_h=6, crown="needle" if ice else "pagoda")
    r.tiered_tower(w - 22, 32, 10, 10, y0=11, stories=2, floor_h=6, crown="needle" if ice else "pagoda")
    r.arch(w // 2 - 6, 11, 56, 13, 14)
    # Monumental South landing staircase from island shore to upper courtyard
    r.stair_flight(w // 2, 1, d - 3, 11, width=7, axis="z", direction=-1)
    r.box(34, 10, 47, 45, 10, 54, "blue_ice" if ice else "water")
    for x, z in ((14, 18), (61, 16), (17, 61), (62, 60)):
        r.tree(x, 8, z, 17)
    if r.layout == "valley":
        for x in range(4, 12):
            for z in range(10, d - 10):
                h = int(21 + 5 * math.sin(z * .16))
                r.box(x, 1, z, x, h, z, "mossy_cobblestone")
        r.put(32, 11, 44, "campfire", {"lit": "true", "signal_fire": "false", "waterlogged": "false", "facing": "north"})
    r.chest(w // 2 - 5, 11, 24)
    r.chest(w // 2 + 5, 11, 24)


def arena(r):
    """3-Tier Colosseum Arena with concentric arcade galleries, 4 corner 3-story bastion towers & grand gates."""
    c = 32
    ice = r.climate == "ice"
    # Solid combat floor (x=18..46, z=18..46 strictly clear y=3..11!)
    for x in range(65):
        for z in range(65):
            dist = math.hypot(x - c, z - c)
            if dist > 32:
                continue
            r.box(x, 0, z, x, 2, z)
            r.clear(x, 3, z, x, 58, z)
            if dist < 21 and (x % 8 == 0 or z % 8 == 0):
                r.put(x, 2, z, r.pal["trim"])
            # 3 stacked Colosseum arcade tiers around r=23.5..31.5 (leaving N/S/E/W axial gates open)
            if 23.5 <= dist <= 31.5 and abs(x - c) > 4 and abs(z - c) > 4:
                ang = math.atan2(z - c, x - c)
                bay_open = abs(math.sin(ang * 12)) < 0.45
                # Tier 1 setback: outer 24..31, Tier 2: 25..31, Tier 3: 26..30
                for tier_idx, (rmin, y0, th) in enumerate(((24.0, 3, 7), (25.2, 11, 7), (26.4, 19, 7))):
                    if dist >= rmin:
                        for y in range(y0, y0 + th):
                            if not bay_open or y >= y0 + th - 2 or dist >= rmin + 3.2:
                                r.put(x, y, z, r.pal["trim"] if y == y0 + th - 1 else r.stone(x, y, z))
                        # Stringcourse belt cornice + upper parapet
                        if rmin <= dist <= rmin + 1.1:
                            r.put(x, y0 + th, z, r.pal["accent"] if tier_idx == 1 else r.pal["trim"])
                # Stepped cavea spectator seating facing inward (23.5 <= dist < 25)
                if dist < 25.0:
                    r.box(x, 3, z, x, 4 + int((dist - 23.5) * 2), z, r.pal["trim"])
    # 4 Grand 2-Story Corner Colosseum Bastion Towers
    for cx, cz in ((6, 6), (50, 6), (6, 50), (50, 50)):
        r.tiered_tower(cx, cz, 9, 9, y0=3, stories=3, floor_h=8,
                       crown="needle" if ice else "battlement")
    # 4 Cardinal Monumental Arched Gateways
    r.arch(26, 3, 57, 13, 18)
    r.arch(26, 3, 5, 13, 18)
    for x in (6, 56):
        r.arch(x, 3, 26, 13, 18, axis="z")
    r.put(c, 2, c, "dinoworld:ancient_glacier_ice" if ice else "dinoworld:volcanic_basalt")


def arrival(r):
    """Multi-story Temple Gate Arrival Shrine keeping central spawn pad & 4x5 portal bay unobstructed."""
    ice = r.climate == "ice"
    r.floor(1, 1, 23, 23, y=2, clear_h=18)
    # 4 towering 3-story corner pillars rising above y=12..34
    for px, pz in ((3, 3), (18, 3), (3, 18), (18, 18)):
        r.tiered_tower(px, pz, 4, 4, y0=3, stories=2, floor_h=5, crown="needle" if ice else "pagoda")
    # Elevated 2nd & 3rd tier perimeter galleries/roofs arching OVER the 4x5 portal volume (y >= 11!)
    r.box(4, 11, 4, 20, 12, 20, r.pal["trim"])
    r.clear(6, 11, 6, 18, 12, 18)
    r._crown_cap(5, 5, 19, 19, 12, crown="needle" if ice else "pagoda")
    # Ground arrival pad & portal corridor strictly clear
    r.arch(8, 3, 2, 9, 8)
    r.arch(8, 3, 21, 9, 8)
    r.box(8, 2, 7, 16, 2, 17, r.pal["trim"])
    for x, z in ((5, 12), (20, 12)):
        r.put(x, 3, z, r.pal["trim"])
        r.lantern(x, 4, z)
    r.clear(9, 3, 8, 17, 10, 17)


from arch_overworld import (
    build_research_station,
    build_fossil_excavation,
    build_amber_ziggurat,
    build_aviary_biodome,
    build_jurassic_gate,
)
from arch_elemental import (
    build_volcano,
    build_crater,
    build_mammoth_cavern,
    build_marine_lab,
)
from arch_eras import (
    build_mesozoic_vault,
    build_glacial_outpost,
    build_sanctuary_island,
    build_lost_valley,
    build_glacial_island,
    build_mesozoic_arrival,
    build_glacial_arrival,
)
from arch_deepdark import (
    build_deep_dark_sanctum,
    build_ancient_city_vault,
)
from arch_dimensions import (
    build_nether_graveyard,
    build_nether_forge,
    build_end_observatory,
)

BUILDERS = {
    "abandoned_research_station": build_research_station,
    "fossil_excavation_ruins": build_fossil_excavation,
    "prehistoric_volcano": build_volcano,
    "meteor_impact_crater": build_crater,
    "frozen_mammoth_cavern": build_mammoth_cavern,
    "sunken_marine_lab": build_marine_lab,
    "ancient_amber_ziggurat": build_amber_ziggurat,
    "ruined_aviary_biodome": build_aviary_biodome,
    "jurassic_gate_outpost": build_jurassic_gate,
    "mesozoic_dna_vault": build_mesozoic_vault,
    "glacial_dna_outpost": build_glacial_outpost,
    "prehistoric_sanctuary_island": build_sanctuary_island,
    "prehistoric_lost_valley": build_lost_valley,
    "glacial_sanctuary_island": build_glacial_island,
    "tyrant_ancient_arena": arena,
    "mammoth_ancient_arena": arena,
    "mesozoic_arrival_shrine": build_mesozoic_arrival,
    "glacial_arrival_shrine": build_glacial_arrival,
    "deep_dark_fossil_sanctum": build_deep_dark_sanctum,
    "ancient_city_hybrid_vault": build_ancient_city_vault,
    "nether_soul_graveyard": build_nether_graveyard,
    "nether_basalt_forge": build_nether_forge,
    "end_chrono_observatory": build_end_observatory,
}


def build(name):
    r = Ruin(name)
    BUILDERS[name](r)
    r.weather()
    return r
