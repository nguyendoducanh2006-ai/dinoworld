"""Generate 9 redesigned prehistoric structures (.nbt), 10 chest loot tables, structure worldgen & 3D isometric previews."""
import argparse
import gzip
import math
import random
import struct
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
from generate_expansion import DATA, OUT, loot, rid, write

SITES = [
    "abandoned_research_station",
    "fossil_excavation_ruins",
    "prehistoric_volcano",
    "meteor_impact_crater",
    "frozen_mammoth_cavern",
    "sunken_marine_lab",
    "ancient_amber_ziggurat",
    "ruined_aviary_biodome",
    "jurassic_gate_outpost",
    "mesozoic_dna_vault",
    "glacial_dna_outpost",
    "prehistoric_sanctuary_island",
    "prehistoric_lost_valley",
    "glacial_sanctuary_island",
]


def utf(s: str) -> bytes:
    b = s.encode("utf-8")
    return struct.pack(">H", len(b)) + b


def kind(v) -> int:
    return {int: 3, str: 8, list: 9, dict: 10}[type(v)]


def encode(v) -> bytes:
    if isinstance(v, int):
        return struct.pack(">i", v)
    if isinstance(v, str):
        return utf(v)
    if isinstance(v, list):
        elem_kind = kind(v[0]) if v else 0
        return bytes([elem_kind]) + struct.pack(">i", len(v)) + b"".join(encode(x) for x in v)
    return b"".join(bytes([kind(x)]) + utf(k) + encode(x) for k, x in v.items()) + b"\0"


def _canon_block(block_id: str, props: dict | None = None):
    if not props:
        return (block_id, ())
    return (block_id, tuple(sorted((str(k), str(v)) for k, v in props.items())))


def _save_template(name: str, cells: dict):
    max_x = max(x for x, y, z in cells) + 1
    max_y = max(y for x, y, z in cells) + 1
    max_z = max(z for x, y, z in cells) + 1
    assert max_x <= 48 and max_y <= 48 and max_z <= 48, f"{name} exceeds 48^3: {(max_x, max_y, max_z)}"

    palette = []
    pal_index = {}
    blocks = []
    for (x, y, z), (b, props, nbt) in sorted(cells.items()):
        key = _canon_block(b, props)
        idx = pal_index.get(key)
        if idx is None:
            idx = len(palette)
            pal_index[key] = idx
            entry_pal = {"Name": b}
            if props:
                entry_pal["Properties"] = {str(k): str(v) for k, v in sorted(props.items())}
            palette.append(entry_pal)
        entry = {"pos": [x, y, z], "state": idx}
        if nbt:
            entry["nbt"] = nbt
        blocks.append(entry)

    obj = {
        "DataVersion": 3955,
        "size": [max_x, max_y, max_z],
        "palette": palette,
        "blocks": blocks,
        "entities": [],
    }
    path = DATA / f"structure/{name}.nbt"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(gzip.compress(b"\x0a\x00\x00" + encode(obj), mtime=0))
    return obj


# ==============================================================================
# 1. ABANDONED RESEARCH STATION (Overgrown Jurassic Lab + Radio Tower, 26x22x22)
# ==============================================================================
def build_abandoned_research_station() -> dict:
    cells = {}
    rng = random.Random("dinoworld:abandoned_research_station")

    def put(x, y, z, b, props=None, nbt=None):
        if x < 0 or y < 0 or z < 0:
            return
        cells[(x, y, z)] = (b, props, nbt)

    def air(x0, y0, z0, x1, y1, z1):
        for x in range(x0, x1 + 1):
            for y in range(y0, y1 + 1):
                for z in range(z0, z1 + 1):
                    put(x, y, z, "minecraft:air")

    def chest(x, y, z, facing="south"):
        put(
            x, y, z, "minecraft:chest",
            {"facing": facing, "type": "single", "waterlogged": "false"},
            {"id": "minecraft:chest", "LootTable": rid("chests/abandoned_research_station")},
        )

    air(2, 1, 3, 17, 10, 18)
    air(6, 1, 19, 13, 6, 21)
    air(18, 1, 8, 25, 6, 18)

    for x in range(1, 26):
        for z in range(2, 22):
            in_hall = 2 <= x <= 17 and 3 <= z <= 18
            in_paddock = 18 <= x <= 25 and 8 <= z <= 18
            in_tower_pad = 19 <= x <= 24 and 2 <= z <= 7
            in_apron = 6 <= x <= 13 and 19 <= z <= 21
            if in_hall:
                if x in (2, 17) or z in (3, 18):
                    put(x, 0, z, "minecraft:polished_deepslate")
                elif rng.random() < 0.14:
                    put(x, 0, z, rng.choice(["minecraft:moss_block", "minecraft:mossy_cobblestone", "minecraft:cracked_stone_bricks"]))
                    if rng.random() < 0.55 and 3 <= x <= 16 and 4 <= z <= 17:
                        put(x, 1, z, rng.choice(["minecraft:fern", "minecraft:short_grass"]))
                else:
                    put(x, 0, z, "minecraft:polished_andesite" if (x + z) % 2 == 0 else "minecraft:smooth_stone")
            elif in_apron:
                if z == 19 and 8 <= x <= 11:
                    put(x, 0, z, "minecraft:yellow_concrete" if x % 2 == 0 else "minecraft:black_concrete")
                else:
                    put(x, 0, z, rng.choice(["minecraft:polished_andesite", "minecraft:gravel", "minecraft:cobblestone"]))
            elif in_tower_pad:
                put(x, 0, z, "minecraft:polished_deepslate" if (x in (19, 24) or z in (2, 7)) else "minecraft:cobbled_deepslate")
            elif in_paddock:
                put(x, 0, z, rng.choice(["minecraft:coarse_dirt", rid("prehistoric_mud"), "minecraft:grass_block"]))

    col_x = {2, 7, 12, 17}
    col_z = {3, 8, 13, 18}
    for x in range(2, 18):
        for z in range(3, 19):
            if not (x in (2, 17) or z in (3, 18)):
                continue
            if z == 18 and 8 <= x <= 11:
                continue
            is_east_door = (x == 17 and 11 <= z <= 13)
            for y in range(1, 7):
                if is_east_door and y <= 3:
                    continue
                if x in col_x and z in col_z:
                    put(x, y, z, "minecraft:polished_deepslate" if y in (1, 6) else rng.choice(["minecraft:stone_bricks", "minecraft:mossy_stone_bricks"]))
                    continue
                if x in col_x or z in col_z:
                    put(x, y, z, "minecraft:polished_deepslate" if y in (1, 6) else "minecraft:stone_bricks")
                    continue
                if 2 <= y <= 4 and not (z == 3 and 5 <= x <= 14):
                    if rng.random() < 0.16:
                        put(x, y, z, "minecraft:air")
                    elif rng.random() < 0.62:
                        put(x, y, z, "minecraft:iron_bars" if (x + z) % 2 == 0 else "minecraft:tinted_glass")
                    else:
                        put(x, y, z, rng.choice(["minecraft:cracked_stone_bricks", "minecraft:mossy_stone_bricks"]))
                elif y == 5 and (x == 2 or z == 3):
                    put(x, y, z, "minecraft:cyan_terracotta" if (x + z) % 2 == 0 else "minecraft:oxidized_cut_copper")
                else:
                    put(x, y, z, rng.choice(["minecraft:stone_bricks", "minecraft:mossy_stone_bricks", "minecraft:cracked_stone_bricks"]))

    for x in range(7, 13):
        put(x, 5, 18, "minecraft:yellow_concrete" if x % 2 == 0 else "minecraft:black_concrete")
        put(x, 6, 18, "minecraft:polished_deepslate")
    for x in range(6, 14):
        for z in (19, 20):
            put(x, 5, z, "minecraft:oxidized_cut_copper_slab", {"type": "bottom", "waterlogged": "false"})
    for px, pz in ((7, 20), (12, 20)):
        for y in range(1, 5):
            put(px, y, pz, "minecraft:polished_deepslate")

    for x in range(1, 19):
        for z in range(2, 20):
            if (x in (1, 18) or z in (2, 19)) and not (z == 19 and 6 <= x <= 13):
                if rng.random() > 0.12:
                    put(x, 7, z, "minecraft:oxidized_cut_copper_slab", {"type": "bottom", "waterlogged": "false"})
            if not (2 <= x <= 17 and 3 <= z <= 18):
                continue
            dx = abs(x - 9.5)
            ry = 10 if dx <= 2.5 else (9 if dx <= 4.5 else (8 if dx <= 6.5 else 7))
            is_truss = z in (3, 7, 11, 15, 18) or x in (2, 17)
            if is_truss:
                b = "minecraft:oxidized_cut_copper" if ry == 10 else "minecraft:polished_deepslate"
                put(x, ry, z, b)
                if ry == 10 and rng.random() < 0.45:
                    put(x, 11, z, "minecraft:moss_carpet")
            else:
                if rng.random() < 0.35:
                    put(x, ry, z, "minecraft:air")
                else:
                    put(x, ry, z, "minecraft:cyan_stained_glass" if dx <= 4.5 else "minecraft:glass")

    for lx, lz in ((9, 7), (9, 15)):
        put(lx, 9, lz, "minecraft:chain", {"axis": "y", "waterlogged": "false"})
        put(lx, 8, lz, "minecraft:chain", {"axis": "y", "waterlogged": "false"})
        put(lx, 7, lz, "minecraft:lantern", {"hanging": "true", "waterlogged": "false"})

    for x in range(4, 16):
        put(x, 1, 4, "minecraft:smooth_stone_slab", {"type": "top", "waterlogged": "false"})
    for x, machine in [(5, "dna_analyzer"), (7, "archaeology_analyzer"), (9, "egg_incubator"), (11, "food_synthesizer")]:
        put(x, 2, 4, rid(machine), {"facing": "south"})
    put(13, 2, 4, "minecraft:brewing_stand")
    for x in (14, 15):
        for y in (1, 2, 3):
            put(x, y, 4, "minecraft:bookshelf")
    chest(4, 1, 5, "south")
    put(15, 1, 16, "minecraft:barrel", {"facing": "up", "open": "false"})
    put(14, 1, 16, "minecraft:barrel", {"facing": "up", "open": "false"})
    chest(3, 1, 16, "east")
    put(9, 1, 13, "minecraft:lectern", {"facing": "south", "has_book": "false", "powered": "false"})

    for tx in (5, 14):
        put(tx, 1, 10, "minecraft:iron_block")
        put(tx, 2, 10, "minecraft:sea_lantern")
        put(tx, 3, 10, "minecraft:cyan_stained_glass")
        put(tx, 4, 10, "minecraft:cyan_stained_glass")
        put(tx, 5, 10, "minecraft:iron_block")
        put(tx, 6, 10, "minecraft:iron_trapdoor", {"facing": "south", "half": "bottom", "open": "false", "powered": "false", "waterlogged": "false"})

    for wx, wy, wz in ((3, 6, 4), (16, 6, 4), (3, 6, 17), (16, 6, 17)):
        put(wx, wy, wz, "minecraft:cobweb")
    for vx, vy, vz in ((4, 7, 19), (15, 7, 19), (1, 7, 10), (1, 6, 10), (1, 5, 10), (8, 10, 8), (11, 10, 12)):
        if cells.get((vx, vy, vz), (None,))[0] in (None, "minecraft:air"):
            put(vx, vy, vz, "minecraft:azalea_leaves" if vy >= 9 else "minecraft:vine",
                {"distance": "1", "persistent": "true", "waterlogged": "false"} if vy >= 9
                else {"up": "false", "north": "false", "south": "true", "east": "false", "west": "false"})
    for lx, ly, lz in ((2, 8, 5), (3, 8, 5), (2, 8, 6), (16, 8, 15), (17, 8, 16), (6, 10, 17), (7, 10, 17)):
        put(lx, ly, lz, "minecraft:oak_leaves", {"distance": "1", "persistent": "true", "waterlogged": "false"})
        put(lx, ly + 1, lz, "minecraft:moss_carpet")

    for x in range(18, 26):
        for z in range(8, 19):
            if not (x == 25 or z in (8, 18)):
                continue
            if (z == 18 and 21 <= x <= 23) or (x == 25 and 14 <= z <= 16):
                if rng.random() < 0.45:
                    put(x, 1, z, "minecraft:mossy_cobblestone")
                continue
            put(x, 1, z, "minecraft:stone_bricks")
            put(x, 2, z, "minecraft:polished_deepslate" if (x + z) % 3 == 0 else "minecraft:mossy_stone_bricks")
            for y in (3, 4):
                put(x, y, z, "minecraft:polished_deepslate" if (x, z) in ((25, 8), (25, 18), (18, 18)) else "minecraft:iron_bars")
    put(20, 1, 12, rid("feeder"), {"facing": "south"})
    for x in range(21, 24):
        put(x, 0, 15, "minecraft:water")
    put(22, 1, 10, "minecraft:fern")

    for x in range(19, 25):
        for z in range(2, 8):
            if x in (19, 24) or z in (2, 7):
                for y in range(1, 5):
                    if x == 19 and z in (4, 5) and y <= 2:
                        continue
                    put(x, y, z, "minecraft:polished_deepslate" if y in (1, 4) else "minecraft:cracked_stone_bricks")
            put(x, 5, z, "minecraft:polished_deepslate")
    chest(22, 1, 4, "west")
    for y in range(1, 15):
        put(23, y, 4, "minecraft:ladder", {"facing": "west", "waterlogged": "false"})
    for y in range(6, 19):
        col = "minecraft:red_terracotta" if ((y - 6) // 2) % 2 == 0 else "minecraft:white_concrete"
        for cx, cz in ((20, 3), (23, 3), (20, 6), (23, 6)):
            put(cx, y, cz, col)
        if y % 3 == 0:
            for bx in (21, 22):
                put(bx, y, 3, "minecraft:iron_bars")
                put(bx, y, 6, "minecraft:iron_bars")
            for bz in (4, 5):
                put(20, y, bz, "minecraft:iron_bars")
                put(23, y, bz, "minecraft:iron_bars")
    for x in range(19, 25):
        for z in range(2, 8):
            if 20 <= x <= 23 and 3 <= z <= 6:
                put(x, 14, z, "minecraft:smooth_stone_slab", {"type": "top", "waterlogged": "false"})
            else:
                put(x, 14, z, "minecraft:oxidized_cut_copper")
                put(x, 15, z, "minecraft:iron_bars")
    put(21, 15, 2, "minecraft:lantern", {"hanging": "false", "waterlogged": "false"})
    for dy in range(18, 20):
        for cx, cz in ((21, 4), (22, 5)):
            put(cx, dy, cz, "minecraft:iron_bars")
    put(21, 19, 4, "minecraft:shroomlight")
    put(21, 20, 4, "minecraft:lightning_rod", {"facing": "up", "powered": "false", "waterlogged": "false"})
    put(22, 20, 5, "minecraft:iron_bars")
    put(22, 21, 5, "minecraft:lightning_rod", {"facing": "up", "powered": "false", "waterlogged": "false"})

    return _save_template("abandoned_research_station", cells)


# ==============================================================================
# 2. FOSSIL EXCAVATION RUINS (Terraced Quarry + 3D Dinosaur Skeleton + Crane + Tents, 29x19x27)
# ==============================================================================
def build_fossil_excavation_ruins() -> dict:
    cells = {}
    rng = random.Random("dinoworld:fossil_excavation_ruins")

    def put(x, y, z, b, props=None, nbt=None):
        if x < 0 or y < 0 or z < 0:
            return
        cells[(x, y, z)] = (b, props, nbt)

    def chest(x, y, z, facing="south"):
        put(
            x, y, z, "minecraft:chest",
            {"facing": facing, "type": "single", "waterlogged": "false"},
            {"id": "minecraft:chest", "LootTable": rid("chests/fossil_excavation_ruins")},
        )

    W, D = 29, 27
    for x in range(1, W - 1):
        for z in range(1, D - 1):
            for y in range(1, 18):
                put(x, y, z, "minecraft:air")

    for x in range(W):
        for z in range(D):
            in_deep = 6 <= x <= 23 and 9 <= z <= 19 and not (x in (6, 23) and z in (9, 19))
            in_mid = 4 <= x <= 25 and 7 <= z <= 21 and not (x in (4, 25) and z in (7, 21))
            top_y = 1 if in_deep else (2 if in_mid else 3)

            for y in range(top_y + 1):
                if y == 0:
                    put(x, y, z, "minecraft:stone" if rng.random() > 0.08 else rid("mesozoic_fossil_ore"))
                elif y == 1:
                    if top_y == 1:
                        r = rng.random()
                        b = rid("mesozoic_fossil_ore") if r < 0.08 else ("minecraft:gravel" if r < 0.48 else ("minecraft:andesite" if r < 0.78 else "minecraft:coarse_dirt"))
                        put(x, y, z, b)
                    else:
                        put(x, y, z, "minecraft:stone" if rng.random() > 0.25 else "minecraft:sandstone")
                elif y == 2:
                    if top_y == 2:
                        put(x, y, z, rng.choice(["minecraft:smooth_sandstone", "minecraft:sandstone", "minecraft:terracotta", "minecraft:coarse_dirt"]))
                    else:
                        put(x, y, z, rng.choice(["minecraft:sandstone", "minecraft:terracotta", "minecraft:coarse_dirt"]))
                else:
                    put(x, y, z, "minecraft:coarse_dirt" if rng.random() < 0.45 else "minecraft:grass_block")

            is_rim_fence = top_y == 3 and (
                (z in (6, 22) and 4 <= x <= 25 and x % 2 == 0)
                or (x in (3, 26) and 7 <= z <= 21 and z % 2 == 1)
            )
            if is_rim_fence and not (x == 3 and 12 <= z <= 15):
                put(x, 4, z, "minecraft:spruce_fence")
                if (x in (3, 26) and z in (8, 20)) or (z in (6, 22) and x in (14,)):
                    put(x, 5, z, "minecraft:lantern", {"hanging": "false", "waterlogged": "false"})

    for dx, y, width_z in [(4, 3, range(12, 16)), (5, 2, range(12, 16)), (6, 1, range(12, 16))]:
        for z in width_z:
            put(dx, y, z, "minecraft:spruce_stairs", {"facing": "west", "half": "bottom", "shape": "straight", "waterlogged": "false"})
    put(23, 2, 14, "minecraft:ladder", {"facing": "west", "waterlogged": "false"})
    put(23, 3, 14, "minecraft:ladder", {"facing": "west", "waterlogged": "false"})

    for x in range(7, 11):
        put(x, 2, 14, "minecraft:bone_block", {"axis": "x"})
    put(10, 3, 14, "minecraft:bone_block", {"axis": "y"})
    put(9, 4, 14, "minecraft:bone_block", {"axis": "x"})
    put(8, 4, 14, "minecraft:smooth_quartz_stairs", {"facing": "east", "half": "top", "shape": "straight", "waterlogged": "false"})
    put(7, 3, 14, "minecraft:smooth_quartz_slab", {"type": "bottom", "waterlogged": "false"})
    put(8, 3, 14, "minecraft:air")
    put(9, 3, 13, "minecraft:bone_block", {"axis": "z"})
    put(9, 3, 15, "minecraft:bone_block", {"axis": "z"})
    spine_pts = [(11, 3, 14), (12, 4, 14), (13, 4, 14), (14, 4, 13), (15, 4, 13), (16, 4, 13), (17, 4, 14), (18, 3, 14), (19, 3, 14)]
    for i, (sx, sy, sz) in enumerate(spine_pts):
        put(sx, sy, sz, "minecraft:bone_block", {"axis": "x"})
        if i % 2 == 1:
            put(sx, sy + 1, sz, "minecraft:smooth_quartz_slab", {"type": "bottom", "waterlogged": "false"})
    for rx, rsz in [(12, 14), (13, 14), (14, 13), (15, 13), (16, 13)]:
        for dz in (-1, 1):
            put(rx, 4, rsz + dz, "minecraft:bone_block", {"axis": "z"})
            put(rx, 3, rsz + 2 * dz, "minecraft:bone_block", {"axis": "y"})
            put(rx, 2, rsz + 2 * dz, "minecraft:smooth_quartz_stairs",
                {"facing": "south" if dz < 0 else "north", "half": "bottom", "shape": "straight", "waterlogged": "false"})
    for pz in (12, 16):
        put(18, 2, pz, "minecraft:bone_block", {"axis": "y"})
        put(18, 3, pz + (-1 if pz < 14 else 1), "minecraft:smooth_quartz_stairs",
            {"facing": "south" if pz < 14 else "north", "half": "top", "shape": "straight", "waterlogged": "false"})
    for tx, ty, tz, tb in [
        (20, 3, 15, ("minecraft:bone_block", {"axis": "x"})),
        (21, 2, 15, ("minecraft:bone_block", {"axis": "x"})),
        (22, 2, 16, ("minecraft:smooth_quartz_stairs", {"facing": "west", "half": "bottom", "shape": "straight", "waterlogged": "false"})),
        (23, 2, 16, ("minecraft:smooth_quartz_slab", {"type": "bottom", "waterlogged": "false"})),
    ]:
        put(tx, ty, tz, tb[0], tb[1])

    for cx, cz in ((22, 5), (25, 5), (22, 8), (25, 8)):
        for y in range(4, 16):
            put(cx, y, cz, "minecraft:stripped_spruce_log", {"axis": "y"})
    for y in (7, 11, 14):
        for x in range(22, 26):
            for z in range(5, 9):
                put(x, y, z, "minecraft:spruce_trapdoor" if 23 <= x <= 24 and 6 <= z <= 7 else "minecraft:spruce_planks",
                    {"facing": "north", "half": "top", "open": "false", "powered": "false", "waterlogged": "false"} if 23 <= x <= 24 and 6 <= z <= 7 else None)
    for y in range(4, 14):
        put(24, y, 5, "minecraft:ladder", {"facing": "north", "waterlogged": "false"})
    for bx in (26, 27):
        put(bx, 15, 6, "minecraft:stripped_spruce_log", {"axis": "x"})
        put(bx, 15, 7, "minecraft:stripped_spruce_log", {"axis": "x"})
        put(bx, 14, 6, "minecraft:cobblestone")
        put(bx, 14, 7, "minecraft:mossy_cobblestone")
    jib_pts = [(22, 15, 7), (21, 15, 8), (20, 15, 9), (19, 16, 10), (18, 16, 10), (17, 16, 11), (16, 16, 12), (15, 16, 13)]
    for jx, jy, jz in jib_pts:
        put(jx, jy, jz, "minecraft:stripped_spruce_log", {"axis": "x"})
        put(jx, jy + 1, jz, "minecraft:spruce_slab", {"type": "bottom", "waterlogged": "false"})
    put(23, 17, 7, "minecraft:spruce_fence")
    put(23, 18, 7, "minecraft:lantern", {"hanging": "false", "waterlogged": "false"})
    for cy in range(10, 16):
        put(15, cy, 13, "minecraft:chain", {"axis": "y", "waterlogged": "false"})
    for dx in (-1, 0):
        for dz in (-1, 0):
            put(15 + dx, 8, 13 + dz, "minecraft:spruce_slab", {"type": "top", "waterlogged": "false"})
    put(15, 9, 13, rid("mesozoic_fossil_ore"))
    put(14, 9, 13, "minecraft:oak_planks")
    put(15, 9, 12, "minecraft:barrel", {"facing": "up", "open": "false"})
    put(14, 9, 12, "minecraft:spruce_fence")
    put(14, 8, 12, "minecraft:lantern", {"hanging": "true", "waterlogged": "false"})

    for x in range(2, 10):
        for z in range(1, 6):
            put(x, 3, z, "minecraft:coarse_dirt")
    for px, pz in ((2, 1), (9, 1), (2, 5), (9, 5)):
        for y in (4, 5):
            put(px, y, pz, "minecraft:spruce_fence")
    for x in range(2, 10):
        for z in range(1, 6):
            ty = 7 if z == 3 else 6
            col = "minecraft:white_wool" if x % 2 == 0 else "minecraft:light_gray_wool"
            put(x, ty, z, col)
    put(5, 4, 2, "minecraft:lectern", {"facing": "south", "has_book": "false", "powered": "false"})
    put(7, 4, 2, "minecraft:crafting_table")
    put(8, 4, 2, "minecraft:barrel", {"facing": "up", "open": "false"})
    put(3, 4, 4, "minecraft:decorated_pot")
    chest(3, 4, 2, "south")
    put(5, 6, 3, "minecraft:lantern", {"hanging": "true", "waterlogged": "false"})

    for px, pz in ((2, 22), (8, 22), (2, 25), (8, 25)):
        for y in (4, 5):
            put(px, y, pz, "minecraft:spruce_fence")
    for x in range(2, 9):
        for z in range(22, 26):
            put(x, 6, z, "minecraft:orange_wool" if (x + z) % 2 == 0 else "minecraft:white_wool")
    put(3, 4, 24, "minecraft:barrel", {"facing": "up", "open": "false"})
    put(4, 4, 24, rid("mesozoic_fossil_ore"))
    chest(6, 4, 24, "north")
    put(10, 4, 23, "minecraft:campfire", {"facing": "north", "lit": "true", "signal_fire": "false", "waterlogged": "false"})
    put(10, 4, 21, "minecraft:stripped_oak_log", {"axis": "x"})
    put(12, 4, 23, "minecraft:stripped_oak_log", {"axis": "z"})

    return _save_template("fossil_excavation_ruins", cells)


# ==============================================================================
# 3. PREHISTORIC VOLCANO (Jagged Multi-Peak Caldera + Lava Cascades + Shrine, 38x28x38)
# ==============================================================================
def build_prehistoric_volcano() -> dict:
    cells = {}
    rng = random.Random("dinoworld:prehistoric_volcano")
    S = 39
    mid = S // 2

    def put(x, y, z, b, props=None, nbt=None):
        if x < 0 or y < 0 or z < 0:
            return
        cells[(x, y, z)] = (b, props, nbt)

    def chest(x, y, z, facing="south"):
        put(
            x, y, z, "minecraft:chest",
            {"facing": facing, "type": "single", "waterlogged": "false"},
            {"id": "minecraft:chest", "LootTable": rid("chests/prehistoric_volcano")},
        )

    for x in range(1, S - 1):
        for z in range(1, S - 1):
            if math.hypot(x - mid, z - mid) <= 12.0:
                for y in range(14, 28):
                    put(x, y, z, "minecraft:air")

    lava_angles = [1.55, -0.35, 2.75]
    for x in range(S):
        for z in range(S):
            dx, dz = x - mid, z - mid
            r = math.hypot(dx, dz)
            if r > 18.4:
                continue
            ang = math.atan2(dz, dx)
            ridge = 1.0 + 0.17 * math.sin(3 * ang + 0.8) + 0.11 * math.cos(5 * ang - 1.2)
            south_dip = 0.34 * max(0.0, math.cos(ang - 1.55)) ** 3
            rim_r = 8.4
            outer_h = (18.4 - r) * 1.92 * (ridge - south_dip)
            if r <= rim_r - 1.2:
                target_h = int(10 + 1.8 * (r / rim_r))
            elif r < rim_r + 1.4:
                target_h = min(26, max(15, int(23.5 * (ridge - south_dip) - abs(r - rim_r) * 1.4)))
            else:
                target_h = max(1, int(outer_h))

            ang_dist = min(abs((ang - la + math.pi) % (2 * math.pi) - math.pi) for la in lava_angles)
            in_channel = 6.8 <= r <= 16.5 and ang_dist * r < 1.15
            is_caldera_lake = r <= 7.2

            for y in range(target_h + 1):
                top = (y == target_h)
                if is_caldera_lake and y >= 11:
                    continue
                if in_channel and top:
                    put(x, y, z, "minecraft:magma_block" if y > 2 else "minecraft:obsidian")
                    put(x, y + 1, z, "minecraft:lava")
                    continue
                if y <= 5:
                    b = rng.choice(["minecraft:cobbled_deepslate", "minecraft:tuff", "minecraft:andesite", rid("volcanic_basalt")])
                elif y <= 14:
                    b = rid("volcanic_basalt") if rng.random() < 0.65 else rng.choice(["minecraft:basalt", "minecraft:blackstone"])
                elif y <= 20:
                    b = "minecraft:blackstone" if rng.random() < 0.72 else "minecraft:basalt"
                else:
                    b = rng.choice(["minecraft:obsidian", "minecraft:blackstone", "minecraft:crying_obsidian"])
                if top and r > 10.5 and rng.random() < 0.28 and not in_channel:
                    b = rid("volcanic_ash")
                if top and 6.2 < r < 9.5 and rng.random() < 0.25:
                    b = "minecraft:magma_block"
                put(x, y, z, b)

            if is_caldera_lake:
                put(x, 10, z, "minecraft:obsidian" if rng.random() > 0.35 else "minecraft:magma_block")
                put(x, 11, z, "minecraft:lava")
                put(x, 12, z, "minecraft:lava")

    for vx, vz in ((13, 14), (25, 14), (14, 24), (24, 24)):
        col_ys = [y for (cx, y, cz), (b, _, _) in cells.items() if cx == vx and cz == vz and b != "minecraft:air"]
        if col_ys:
            ty = max(col_ys)
            put(vx, ty, vz, "minecraft:obsidian")
            put(vx, ty + 1, vz, "minecraft:campfire", {"facing": "north", "lit": "true", "signal_fire": "true", "waterlogged": "false"})

    for x in range(24, 30):
        for z in range(22, 28):
            put(x, 12, z, "minecraft:polished_blackstone_bricks")
            for y in range(13, 18):
                put(x, y, z, "minecraft:air")
    for px, pz in ((24, 22), (29, 22), (24, 27), (29, 27)):
        for y in range(13, 18):
            put(px, y, pz, "minecraft:gilded_blackstone" if y in (13, 17) else "minecraft:cracked_polished_blackstone_bricks")
    for x in range(25, 29):
        put(x, 17, 22, "minecraft:polished_blackstone_brick_slab", {"type": "bottom", "waterlogged": "false"})
        put(x, 17, 27, "minecraft:polished_blackstone_brick_slab", {"type": "bottom", "waterlogged": "false"})
    put(27, 13, 23, "minecraft:chiseled_polished_blackstone")
    put(26, 13, 23, "minecraft:gilded_blackstone")
    put(27, 14, 23, "minecraft:soul_lantern", {"hanging": "false", "waterlogged": "false"})
    chest(26, 13, 25, "north")

    return _save_template("prehistoric_volcano", cells)


# ==============================================================================
# 4. METEOR IMPACT CRATER (Oblique Bowl + Faceted Meteor Core + Rim Camp, 34x15x34)
# ==============================================================================
def build_meteor_impact_crater() -> dict:
    cells = {}
    rng = random.Random("dinoworld:meteor_impact_crater")
    S = 35
    mid = S // 2

    def put(x, y, z, b, props=None, nbt=None):
        if x < 0 or y < 0 or z < 0:
            return
        cells[(x, y, z)] = (b, props, nbt)

    def chest(x, y, z, facing="east"):
        put(
            x, y, z, "minecraft:chest",
            {"facing": facing, "type": "single", "waterlogged": "false"},
            {"id": "minecraft:chest", "LootTable": rid("chests/meteor_impact_crater")},
        )

    for x in range(S):
        for z in range(S):
            dx, dz = x - mid, z - mid
            r = math.hypot(dx, dz)
            if r <= 15.0:
                for y in range(1, 15):
                    put(x, y, z, "minecraft:air")

            in_gouge = x < 17 and abs(dz) <= 4.2 - 0.08 * x and 4.0 < r <= 15.0
            if r > 16.5:
                continue

            if in_gouge:
                top_y = max(1, int(4 - (x / 6.0)))
            elif r <= 9.5:
                top_y = max(1, int(1 + (r / 9.5) ** 2 * 4.5))
            elif r <= 13.5:
                east_push = 2.0 if dx > 0 else 0.6
                top_y = int(5.5 + east_push * (1.0 - abs(r - 11.2) / 2.6))
            else:
                top_y = 4

            ang = math.atan2(dz, dx)
            is_fracture = r <= 15.5 and abs(math.sin(4 * ang)) < 0.18
            for y in range(top_y + 1):
                top = (y == top_y)
                if r <= 8.5 and top:
                    b = "minecraft:basalt" if is_fracture else rng.choice(["minecraft:blackstone", "minecraft:cobbled_deepslate", rid("volcanic_ash"), "minecraft:magma_block"])
                elif is_fracture and top:
                    b = rng.choice(["minecraft:basalt", "minecraft:polished_deepslate", "minecraft:blackstone"])
                elif top:
                    b = rng.choice(["minecraft:andesite", "minecraft:tuff", "minecraft:coarse_dirt", "minecraft:gravel"]) if r > 9.5 else "minecraft:blackstone"
                else:
                    b = "minecraft:deepslate" if y <= 1 else "minecraft:stone"
                put(x, y, z, b)

    cx, cy, cz = 20, 4, 17
    for x in range(cx - 4, cx + 5):
        for y in range(1, 9):
            for z in range(cz - 4, cz + 5):
                lx = (x - cx) - (y - cy) * 0.35
                ly = (y - cy) * 1.1
                lz = (z - cz)
                d = math.sqrt((lx / 3.8) ** 2 + (ly / 3.5) ** 2 + (lz / 3.6) ** 2)
                if d <= 1.0:
                    core_dist = abs(x - cx) + abs(y - cy) + abs(z - cz)
                    if core_dist <= 1:
                        put(x, y, z, "minecraft:ancient_debris")
                    elif (x + y + z) % 4 == 0:
                        put(x, y, z, rng.choice(["minecraft:amethyst_block", "minecraft:shroomlight", "minecraft:gilded_blackstone"]))
                    elif d > 0.78 and rng.random() < 0.45:
                        put(x, y, z, rng.choice(["minecraft:obsidian", "minecraft:crying_obsidian"]))
                    else:
                        put(x, y, z, rid("meteorite_rock"))

    for sx, sy, sz in ((11, 3, 17), (12, 4, 16), (10, 2, 18), (27, 7, 13), (26, 7, 22)):
        put(sx, sy, sz, "minecraft:obsidian")
        put(sx, sy + 1, sz, "minecraft:crying_obsidian" if sx < 15 else rid("meteorite_rock"))
    for kx, ky0, ky1, kz in ((21, 7, 10, 16), (18, 6, 8, 18), (22, 6, 9, 19)):
        for y in range(ky0, ky1 + 1):
            put(kx, y, kz, "minecraft:amethyst_block" if y < ky1 else "minecraft:shroomlight")

    for x in range(5, 11):
        for z in range(24, 30):
            if x in (5, 10) and z in (24, 29):
                for y in range(4, 9):
                    put(x, y, z, "minecraft:stripped_spruce_log", {"axis": "y"})
            put(x, 6, z, "minecraft:spruce_planks")
            if x in (5, 10) or z in (24, 29):
                put(x, 7, z, "minecraft:spruce_fence")
            put(x, 9, z, "minecraft:orange_wool" if (x + z) % 2 == 0 else "minecraft:white_wool")
    put(8, 7, 26, "minecraft:lectern", {"facing": "east", "has_book": "false", "powered": "false"})
    put(6, 7, 28, "minecraft:barrel", {"facing": "up", "open": "false"})
    chest(6, 7, 25, "east")
    put(9, 8, 25, "minecraft:lantern", {"hanging": "true", "waterlogged": "false"})

    return _save_template("meteor_impact_crater", cells)


# ==============================================================================
# 5. FROZEN MAMMOTH CAVERN (Glacial Grotto + Mammoth in Ice + Polar Camp)
# ==============================================================================
def build_frozen_mammoth_cavern() -> dict:
    cells = {}
    rng = random.Random("dinoworld:frozen_mammoth_cavern")

    def put(x, y, z, b, props=None, nbt=None):
        if x < 0 or y < 0 or z < 0:
            return
        cells[(x, y, z)] = (b, props, nbt)

    def chest(x, y, z, facing="south"):
        put(
            x, y, z, "minecraft:chest",
            {"facing": facing, "type": "single", "waterlogged": "false"},
            {"id": "minecraft:chest", "LootTable": rid("chests/frozen_mammoth_cavern")},
        )

    W, D = 33, 29
    # Clear cavern & forecourt air
    for x in range(2, W - 2):
        for z in range(11, D - 1):
            for y in range(2, 20):
                put(x, y, z, "minecraft:air")

    # Terrain base (y=0..1, start_y=-1 -> surrounding snow at y=1)
    for x in range(W):
        for z in range(D):
            d_edge = min(x, z, W - 1 - x, D - 1 - z)
            if d_edge == 0 and rng.random() < 0.3:
                continue
            put(x, 0, z, "minecraft:deepslate" if rng.random() > 0.1 else rid("permafrost_ice_age_fossil_ore"))
            if 17 <= z <= 19 and 3 <= x <= 29:
                # Recessed frozen meltwater river
                put(x, 0, z, "minecraft:sea_lantern" if x % 5 == 0 else "minecraft:blue_ice")
                put(x, 1, z, "minecraft:packed_ice" if rng.random() < 0.25 else "minecraft:ice")
            elif 4 <= x <= 28 and 3 <= z <= 16:
                put(x, 1, z, rng.choice(["minecraft:calcite", "minecraft:cobbled_deepslate", rid("permafrost_dirt"), rid("ice_age_fossil_ore") if rng.random() < 0.12 else "minecraft:packed_ice"]))
            else:
                put(x, 1, z, "minecraft:snow_block" if rng.random() < 0.72 else rid("permafrost_dirt"))

    # Vaulted Glacier Cliff & Cavern Shell (z=1..15) opening toward SE/South
    for x in range(2, 31):
        for z in range(1, 16):
            # Inside cavern arch radius
            dx = abs(x - 16)
            roof_h = max(6, int(19 - (dx * dx) * 0.065 - (z * 0.38)))
            in_cave = (dx <= 10.5 - max(0, 7 - z) * 0.6) and z >= 7
            cave_ceil = max(4, int(11.5 - (dx * dx) * 0.08 + (z - 7) * 0.25))
            if in_cave:
                for y in range(2, cave_ceil):
                    put(x, y, z, "minecraft:air")
                # Stalactites hanging from glacier arch mouth
                if z in (12, 13, 14) and dx <= 8 and (x + z) % 3 == 0:
                    drop = 2 if dx > 4 else 3
                    for dy in range(1, drop + 1):
                        put(x, cave_ceil - dy, z, "minecraft:blue_ice" if dy == drop else "minecraft:packed_ice")
                for y in range(cave_ceil, roof_h + 1):
                    top = (y == roof_h)
                    b = "minecraft:snow_block" if top else (rid("ancient_glacier_ice") if (x + y) % 4 == 0 else ("minecraft:blue_ice" if y <= cave_ceil + 1 else "minecraft:packed_ice"))
                    put(x, y, z, b)
            elif dx <= 14.5:
                for y in range(2, roof_h + 1):
                    top = (y == roof_h)
                    if y <= 3 and z >= 12:
                        b = "minecraft:cobbled_deepslate" if rng.random() < 0.6 else rid("ice_age_fossil_ore")
                    elif top:
                        b = "minecraft:snow_block" if rng.random() < 0.8 else "minecraft:calcite"
                    else:
                        b = "minecraft:packed_ice" if (x + z + y) % 3 else "minecraft:blue_ice"
                    put(x, y, z, b)

    # Mammoth Frozen Behind Translucent Ice Curtain (torso z=4..6, ice glass z=7..8, tusks out to z=10)
    for mx in range(13, 20):
        for my in range(2, 8):
            for mz in range(4, 7):
                if (mx - 16) ** 2 / 12.0 + (my - 4.5) ** 2 / 7.5 <= 1.0:
                    put(mx, my, mz, "minecraft:brown_wool" if my >= 4 else "minecraft:brown_terracotta")
    put(16, 2, 3, "minecraft:sea_lantern")
    put(15, 5, 3, "minecraft:sea_lantern")
    put(17, 5, 3, "minecraft:sea_lantern")
    # Translucent glacier ice window sealing the mammoth
    for x in range(11, 22):
        for y in range(2, 9):
            if abs(x - 16) + max(0, y - 5) <= 7:
                put(x, y, 7, "minecraft:ice" if (x + y) % 2 == 0 else "minecraft:light_blue_stained_glass")
    # Sweeping giant ivory tusks jutting through the ice wall into the cavern!
    for tx in (14, 18):
        put(tx, 3, 7, "minecraft:bone_block", {"axis": "z"})
        put(tx, 3, 8, "minecraft:bone_block", {"axis": "z"})
        put(tx, 4, 9, "minecraft:bone_block", {"axis": "z"})
        put(tx, 5, 10, "minecraft:smooth_quartz_stairs", {"facing": "north", "half": "top", "shape": "straight", "waterlogged": "false"})

    # Arch Timber Bridge over Frozen Stream (x=14..18, z=16..20)
    for x in range(14, 19):
        for z in range(16, 21):
            is_edge = x in (14, 18)
            if z in (16, 20):
                put(x, 2, z, "minecraft:cobbled_deepslate")
            else:
                put(x, 3 if not is_edge else 2, z, "minecraft:spruce_planks" if not is_edge else "minecraft:stripped_spruce_log",
                    None if not is_edge else {"axis": "z"})
            if is_edge and z in (16, 18, 20):
                put(x, 3 if z != 18 else 4, z, "minecraft:spruce_fence")
                if z == 18:
                    put(x, 5, z, "minecraft:lantern", {"hanging": "false", "waterlogged": "false"})

    # Polar Camp & Timber Gantry inside mouth & forecourt
    for px, pz in ((11, 22), (19, 22), (11, 26), (19, 26)):
        for y in range(2, 6):
            put(px, y, pz, "minecraft:stripped_spruce_log", {"axis": "y"})
    for x in range(11, 20):
        for z in range(22, 27):
            put(x, 6, z, "minecraft:cyan_wool" if (x + z) % 2 == 0 else "minecraft:white_wool")
    put(13, 2, 23, rid("archaeology_analyzer"), {"facing": "south"})
    put(15, 2, 23, "minecraft:lectern", {"facing": "south", "has_book": "false", "powered": "false"})
    put(17, 2, 23, "minecraft:barrel", {"facing": "up", "open": "false"})
    chest(12, 2, 25, "east")
    chest(16, 2, 11, "south")  # Chest beside frozen mammoth altar
    put(15, 5, 24, "minecraft:lantern", {"hanging": "true", "waterlogged": "false"})
    put(22, 2, 23, "minecraft:campfire", {"facing": "north", "lit": "true", "signal_fire": "false", "waterlogged": "false"})
    put(21, 2, 21, "minecraft:stripped_spruce_log", {"axis": "x"})
    put(24, 2, 23, "minecraft:stripped_spruce_log", {"axis": "z"})
    put(8, 2, 12, "minecraft:lantern", {"hanging": "false", "waterlogged": "false"})
    put(24, 2, 12, "minecraft:lantern", {"hanging": "false", "waterlogged": "false"})

    return _save_template("frozen_mammoth_cavern", cells)


# ==============================================================================
# 6. SUNKEN MARINE LAB (Underwater Geodesic Dome + Glass Tunnel + Flooded Pod)
# ==============================================================================
def build_sunken_marine_lab() -> dict:
    cells = {}
    rng = random.Random("dinoworld:sunken_marine_lab")

    def put(x, y, z, b, props=None, nbt=None):
        if x < 0 or y < 0 or z < 0:
            return
        cells[(x, y, z)] = (b, props, nbt)

    def chest(x, y, z, facing="south"):
        put(
            x, y, z, "minecraft:chest",
            {"facing": facing, "type": "single", "waterlogged": "false"},
            {"id": "minecraft:chest", "LootTable": rid("chests/sunken_marine_lab")},
        )

    # Central Geodesic Dome at cx=11, cz=12, radius=9.5, floor y=2, dome top y=12, spire y=17
    cx, cz, R = 11, 12, 9.5
    for x in range(1, 22):
        for z in range(2, 23):
            r = math.hypot(x - cx, z - cz)
            if r > R + 0.8:
                continue
            # Foundation plinth y=0..2
            put(x, 0, z, "minecraft:polished_deepslate")
            put(x, 1, z, "minecraft:prismarine_bricks" if r > R - 1.2 else "minecraft:polished_deepslate")
            if abs(x - cx) <= 1 or abs(z - cz) <= 1:
                put(x, 2, z, "minecraft:sea_lantern" if (x + z) % 2 == 0 else "minecraft:smooth_quartz_slab",
                    None if (x + z) % 2 == 0 else {"type": "double", "waterlogged": "false"})
            elif r <= R - 0.6:
                put(x, 2, z, "minecraft:spruce_planks" if (x + z) % 3 else "minecraft:dark_prismarine")
            else:
                put(x, 2, z, "minecraft:prismarine_bricks")

            # Hollow dome hemisphere y=3..12
            if r <= R:
                max_h = int(2 + math.sqrt(max(0.0, R * R - r * r)))
                for y in range(3, max_h + 1):
                    is_shell = (r >= R - 1.15) or (y == max_h) or (math.hypot(r, y - 2) >= R - 0.9)
                    if is_shell:
                        on_rib = (abs(x - cx) <= 0.6 or abs(z - cz) <= 0.6) or (abs(abs(x - cx) - abs(z - cz)) <= 0.6)
                        if y == 3:
                            b = "minecraft:prismarine_bricks"
                        elif on_rib or y >= 11:
                            b = "minecraft:polished_deepslate" if y % 3 else "minecraft:quartz_block"
                        else:
                            b = "minecraft:light_blue_stained_glass" if (x + y + z) % 2 == 0 else "minecraft:glass"
                        put(x, y, z, b)
                    else:
                        put(x, y, z, "minecraft:air")

    # Dome Summit Antenna Mast
    put(cx, 12, cz, "minecraft:sea_lantern")
    for y in range(13, 16):
        put(cx, y, cz, "minecraft:iron_bars")
    put(cx, 16, cz, "minecraft:sea_lantern")
    put(cx, 17, cz, "minecraft:lightning_rod", {"facing": "up", "powered": "false", "waterlogged": "false"})

    # Interior Lab Hardware & Central Specimen Stasis Column
    put(cx, 3, cz, "minecraft:sea_lantern")
    put(cx, 4, cz, "minecraft:water")
    put(cx, 5, cz, "minecraft:water")
    put(cx, 6, cz, "minecraft:cyan_stained_glass")
    put(cx, 7, cz, "minecraft:prismarine_bricks")
    put(8, 3, 8, rid("dna_analyzer"), {"facing": "south"})
    put(14, 3, 8, rid("egg_incubator"), {"facing": "south"})
    put(11, 3, 6, "minecraft:lectern", {"facing": "south", "has_book": "false", "powered": "false"})
    put(6, 3, 12, "minecraft:bookshelf")
    chest(8, 3, 15, "north")

    # Tubular Elevated Glass Tunnel connecting West Dome -> East Pod (x=20..24, z=10..14, y=3..7)
    for x in range(19, 25):
        for y in range(2):
            if x in (20, 23):
                put(x, y, 10, "minecraft:polished_deepslate")
                put(x, y, 14, "minecraft:polished_deepslate")
        for z in range(10, 15):
            for y in range(3, 8):
                edge_z = z in (10, 14)
                edge_y = y in (3, 7)
                if edge_z and edge_y:
                    put(x, y, z, "minecraft:prismarine_bricks")
                elif y == 3:
                    put(x, y, z, "minecraft:sea_lantern" if x % 2 == 0 and z == 12 else "minecraft:dark_prismarine")
                elif edge_z or edge_y:
                    put(x, y, z, "minecraft:glass" if x % 2 else "minecraft:cyan_stained_glass")
                else:
                    put(x, y, z, "minecraft:air")

    # East Half-Flooded Satellite Pod (center (28, 12), radius 5.0)
    ecx, ecz, eR = 28, 12, 5.2
    for x in range(23, 34):
        for z in range(7, 18):
            r = math.hypot(x - ecx, z - ecz)
            if r > eR + 0.5:
                continue
            put(x, 0, z, "minecraft:polished_deepslate")
            put(x, 1, z, "minecraft:dark_prismarine")
            put(x, 2, z, "minecraft:sea_lantern" if (x == ecx and z == ecz) else "minecraft:prismarine_bricks")
            if r <= eR:
                max_h = int(2 + math.sqrt(max(0.0, eR * eR - r * r)))
                for y in range(3, max_h + 1):
                    # Leave breach on tunnel entry side x==23..24, z=11..13, y=4..6
                    if x <= 24 and 11 <= z <= 13 and 4 <= y <= 6:
                        put(x, y, z, "minecraft:air")
                        continue
                    is_shell = (r >= eR - 1.1) or (y == max_h)
                    if is_shell:
                        if x >= 30 and y >= 6 and rng.random() < 0.35:
                            put(x, y, z, "minecraft:water")  # cracked flooded roof
                        else:
                            put(x, y, z, "minecraft:dark_prismarine" if y <= 3 or (x + z) % 3 == 0 else "minecraft:cyan_stained_glass")
                    else:
                        put(x, y, z, "minecraft:water" if y <= 4 else "minecraft:air")
    chest(29, 3, 12, "west")

    # Exterior Seabed Mosasaurus Fossil Ribcage & Tall Ancient Kelp
    for sx in range(4, 10):
        put(sx, 0, 24, "minecraft:gravel")
        put(sx, 1, 24, "minecraft:bone_block", {"axis": "x"})
        if sx in (5, 7, 9):
            put(sx, 2, 23, "minecraft:smooth_quartz_stairs", {"facing": "south", "half": "bottom", "shape": "straight", "waterlogged": "false"})
            put(sx, 2, 25, "minecraft:smooth_quartz_stairs", {"facing": "north", "half": "bottom", "shape": "straight", "waterlogged": "false"})
    for kx, kz, kh in ((2, 6, 4), (3, 19, 5), (21, 5, 4), (24, 21, 5), (32, 18, 4), (17, 23, 3)):
        put(kx, 0, kz, "minecraft:sand")
        for y in range(1, kh + 1):
            put(kx, y, kz, rid("ancient_kelp"))

    return _save_template("sunken_marine_lab", cells)


# ==============================================================================
# 7. ANCIENT AMBER ZIGGURAT (Mayan Stepped Pyramid + Moat + Glowing Amber Crystal)
# ==============================================================================
def build_ancient_amber_ziggurat() -> dict:
    cells = {}
    rng = random.Random("dinoworld:ancient_amber_ziggurat")
    S = 31
    mid = S // 2  # 15

    def put(x, y, z, b, props=None, nbt=None):
        if x < 0 or y < 0 or z < 0:
            return
        cells[(x, y, z)] = (b, props, nbt)

    def chest(x, y, z, facing="south"):
        put(
            x, y, z, "minecraft:chest",
            {"facing": facing, "type": "single", "waterlogged": "false"},
            {"id": "minecraft:chest", "LootTable": rid("chests/ancient_amber_ziggurat")},
        )

    # Shallow Moat & Moat Rim (y=0..1, start_y=-1 -> moat water top at y=1)
    for x in range(S):
        for z in range(S):
            cheb = max(abs(x - mid), abs(z - mid))
            put(x, 0, z, "minecraft:mossy_cobblestone" if rng.random() < 0.45 else "minecraft:stone_bricks")
            if 11 <= cheb <= 13:
                put(x, 1, z, "minecraft:water")
            elif cheb >= 14:
                put(x, 1, z, "minecraft:grass_block" if rng.random() < 0.65 else "minecraft:moss_block")

    # South Ceremonial Bridge + Twin Flaming Obelisks (x=13..17, z=24..30)
    for z in range(25, S):
        for x in range(13, 18):
            put(x, 1, z, "minecraft:stone_bricks" if x in (13, 17) else "minecraft:cracked_stone_bricks")
            if x in (13, 17) and z % 2 == 0:
                put(x, 2, z, "minecraft:mossy_stone_bricks")
    for ox, oz in ((11, 27), (19, 27)):
        for y in range(1, 7):
            put(ox, y, oz, "minecraft:chiseled_stone_bricks" if y in (2, 6) else "minecraft:mossy_stone_bricks")
        put(ox, 7, oz, "minecraft:netherrack")
        put(ox, 8, oz, "minecraft:fire")

    # 4-Tier Stepped Mayan Pyramid (tiers at y=1..12)
    tiers = [
        (1, 3, 11),
        (4, 6, 8),
        (7, 9, 6),
        (10, 12, 4),
    ]
    for y0, y1, rad in tiers:
        for y in range(y0, y1 + 1):
            for x in range(mid - rad, mid + rad + 1):
                for z in range(mid - rad, mid + rad + 1):
                    on_edge = (x in (mid - rad, mid + rad) or z in (mid - rad, mid + rad))
                    if y == y1 and on_edge:
                        b = "minecraft:red_sandstone" if (x + z) % 2 == 0 else "minecraft:terracotta"
                    elif on_edge:
                        b = rng.choice(["minecraft:stone_bricks", "minecraft:mossy_stone_bricks", "minecraft:cracked_stone_bricks", "minecraft:mud_bricks"])
                    else:
                        b = "minecraft:stone_bricks"
                    put(x, y, z, b)
            # Tropical overgrowth along terrace ledges
            if y == y1:
                for x in range(mid - rad, mid + rad + 1):
                    for z in range(mid - rad, mid + rad + 1):
                        if max(abs(x - mid), abs(z - mid)) == rad and abs(x - mid) > 2:
                            r = rng.random()
                            if r < 0.22:
                                put(x, y + 1, z, "minecraft:azalea_leaves", {"distance": "1", "persistent": "true", "waterlogged": "false"})
                            elif r < 0.45:
                                put(x, y + 1, z, "minecraft:moss_carpet")

    # Steep South Staircase climbing z=25 -> z=18, y=2 -> y=13
    for step in range(12):
        sz = 26 - step
        sy = 2 + step
        for sx in range(13, 18):
            if sx in (13, 17):
                put(sx, sy, sz, "minecraft:mossy_stone_bricks")
                if step % 3 == 1:
                    put(sx, sy + 1, sz, "minecraft:campfire", {"facing": "north", "lit": "true", "signal_fire": "false", "waterlogged": "false"})
            else:
                put(sx, sy, sz, "minecraft:stone_brick_stairs", {"facing": "north", "half": "bottom", "shape": "straight", "waterlogged": "false"})
                for ay in range(sy + 1, sy + 5):
                    put(sx, ay, sz, "minecraft:air")

    # Side Waterfall Breach cascading down East wall (x=21..26, z=14..16)
    for y0, y1, rad in tiers:
        wx = mid + rad
        for y in range(y0, y1 + 2):
            for z in (14, 15, 16):
                put(wx, y, z, "minecraft:water")

    # Summit Open-Air Sanctuary & Giant Glowing Faceted Amber Crystal (y=13..24)
    for x in range(11, 20):
        for z in range(11, 20):
            put(x, 12, z, "minecraft:chiseled_stone_bricks" if max(abs(x - mid), abs(z - mid)) == 4 else "minecraft:polished_deepslate")
            for y in range(13, 21):
                put(x, y, z, "minecraft:air")
    for px, pz in ((11, 11), (19, 11), (11, 19), (19, 19)):
        for y in range(13, 20):
            put(px, y, pz, "minecraft:chiseled_stone_bricks" if y in (13, 16, 19) else "minecraft:mossy_stone_bricks")
        put(px, 20, pz, "minecraft:shroomlight")
    # Faceted giant hovering Amber Crystal centered at (15, 17, 15)
    for x in range(13, 18):
        for y in range(14, 24):
            for z in range(13, 18):
                dist = abs(x - mid) / 2.2 + abs(y - 18.5) / 4.8 + abs(z - mid) / 2.2
                if dist <= 1.05:
                    if abs(x - mid) <= 1 and abs(z - mid) <= 1 and 17 <= y <= 20:
                        put(x, y, z, "minecraft:raw_gold_block" if y in (18, 19) else "minecraft:shroomlight")
                    else:
                        put(x, y, z, "minecraft:honey_block" if (x + y + z) % 3 == 0 else ("minecraft:orange_stained_glass" if y < 20 else "minecraft:yellow_stained_glass"))

    # Hidden Inner Sanctum Crypt entered from North Breach Tunnel (z=4..12)
    for x in range(12, 19):
        for z in range(12, 19):
            put(x, 1, z, "minecraft:polished_deepslate")
            for y in range(2, 6):
                put(x, y, z, "minecraft:air")
            put(x, 6, z, "minecraft:chiseled_stone_bricks")
    for z in range(4, 13):
        for x in (14, 15, 16):
            for y in (2, 3, 4):
                put(x, y, z, "minecraft:air")
    put(15, 4, 15, "minecraft:shroomlight")
    put(13, 2, 14, "minecraft:chiseled_stone_bricks")
    put(13, 3, 14, "minecraft:honey_block")
    put(17, 2, 14, "minecraft:chiseled_stone_bricks")
    put(17, 3, 14, "minecraft:honey_block")
    put(13, 2, 17, "minecraft:decorated_pot")
    chest(14, 2, 16, "north")
    chest(16, 2, 16, "north")

    return _save_template("ancient_amber_ziggurat", cells)


# ==============================================================================
# 8. RUINED AVIARY BIODOME (Cylindrical Ribbed Dome + Giant Metasequoia Bursting Roof)
# ==============================================================================
def build_ruined_aviary_biodome() -> dict:
    cells = {}
    rng = random.Random("dinoworld:ruined_aviary_biodome")
    S = 29
    mid = S // 2  # 14

    def put(x, y, z, b, props=None, nbt=None):
        if x < 0 or y < 0 or z < 0:
            return
        cells[(x, y, z)] = (b, props, nbt)

    def chest(x, y, z, facing="south"):
        put(
            x, y, z, "minecraft:chest",
            {"facing": facing, "type": "single", "waterlogged": "false"},
            {"id": "minecraft:chest", "LootTable": rid("chests/ruined_aviary_biodome")},
        )

    R_cyl = 10.5
    R_plinth = 12.2
    # Clear dome interior air
    for x in range(1, S - 1):
        for z in range(1, S - 1):
            if math.hypot(x - mid, z - mid) <= R_cyl:
                for y in range(1, 20):
                    put(x, y, z, "minecraft:air")

    # Circular plinth + stepped lush botanical garden floor (y=0..1)
    for x in range(S):
        for z in range(S):
            r = math.hypot(x - mid, z - mid)
            if r > R_plinth:
                continue
            put(x, 0, z, "minecraft:polished_deepslate")
            if r <= 5.5 and 10 <= z <= 18 and (x - mid) >= 2:
                put(x, 1, z, "minecraft:water")
            elif r <= R_cyl - 0.6:
                put(x, 1, z, rng.choice(["minecraft:grass_block", "minecraft:moss_block", "minecraft:coarse_dirt"]))
                if r > 3.0 and r < R_cyl - 2.0 and rng.random() < 0.2:
                    put(x, 2, z, rng.choice([rid("dicksonia"), rid("fern_meadow"), rid("cycadeoidea_sapling")]))
            else:
                put(x, 1, z, "minecraft:mossy_stone_bricks" if rng.random() < 0.5 else "minecraft:stone_bricks")

    # Ribbed Glass Cylinder (y=2..9) + Breached Glass Dome (y=10..19)
    for x in range(1, S - 1):
        for z in range(1, S - 1):
            dx, dz = x - mid, z - mid
            r = math.hypot(dx, dz)
            ang = math.atan2(dz, dx)
            is_rib = abs(math.sin(4 * ang)) < 0.13
            # South entrance airlock opening
            if z >= 23 and abs(dx) <= 2:
                continue
            if R_cyl - 0.95 <= r <= R_cyl + 0.3:
                for y in range(2, 10):
                    if y == 2:
                        put(x, y, z, "minecraft:stone_bricks" if not is_rib else "minecraft:dark_oak_log",
                            None if not is_rib else {"axis": "y"})
                    elif is_rib:
                        put(x, y, z, "minecraft:dark_oak_log" if y < 9 else "minecraft:oxidized_cut_copper",
                            {"axis": "y"} if y < 9 else None)
                    elif y == 9:
                        put(x, y, z, "minecraft:oxidized_cut_copper")
                    else:
                        if rng.random() < 0.22:
                            put(x, y, z, "minecraft:air")
                        else:
                            put(x, y, z, "minecraft:green_stained_glass" if (x + y + z) % 3 == 0 else "minecraft:glass")

            # Dome upper cap y = 10..19
            if r <= R_cyl + 0.1:
                dome_y = int(9 + math.sqrt(max(0.0, (R_cyl ** 2 - r ** 2) * 0.85)))
                if dome_y >= 10:
                    breach = r <= 4.3 or (dx > 3 and dz > 2 and rng.random() < 0.45)
                    if not breach:
                        put(x, dome_y, z, "minecraft:oxidized_cut_copper" if is_rib else ("minecraft:green_stained_glass" if (x + z) % 2 else "minecraft:glass"))

    # South Arched Entry Airlock Porch (x=12..16, z=24..28)
    for z in range(24, S):
        put(11, 2, z, "minecraft:stone_bricks")
        put(17, 2, z, "minecraft:stone_bricks")
        for x in range(12, 17):
            put(x, 1, z, "minecraft:polished_andesite")
            put(x, 6, z, "minecraft:oxidized_cut_copper_slab", {"type": "bottom", "waterlogged": "false"})
    for px in (11, 17):
        for y in range(2, 6):
            put(px, y, 27, "minecraft:dark_oak_log", {"axis": "y"})

    # Elevated Suspended Mezzanine Ring Catwalk (r=6.5..9.0 at y=6) & Nesting Perches
    for x in range(3, S - 3):
        for z in range(3, S - 3):
            r = math.hypot(x - mid, z - mid)
            if 6.8 <= r <= 9.0 and z < 22:
                put(x, 6, z, "minecraft:spruce_slab", {"type": "top", "waterlogged": "false"})
                if r <= 7.4 and (x + z) % 2 == 0:
                    put(x, 7, z, "minecraft:iron_bars")
    for hx, hz in ((7, 10), (7, 17), (21, 10)):
        put(hx, 7, hz, "minecraft:hay_block")
        put(hx, 5, hz, "minecraft:lantern", {"hanging": "true", "waterlogged": "false"})

    # Giant Ancient Metasequoia Tree rooted inside & bursting out through shattered glass ceiling!
    for y in range(2, 23):
        put(mid, y, mid, rid("metasequoia_log"), {"axis": "y"})
        if y <= 10:
            put(mid - 1, y, mid, rid("metasequoia_log"), {"axis": "y"})
        if y <= 5:
            put(mid, y, mid - 1, rid("metasequoia_log"), {"axis": "y"})
    for ly, lrad in ((13, 4.5), (15, 5.2), (17, 5.5), (19, 4.8), (21, 3.8), (23, 2.5), (24, 1.4)):
        for x in range(mid - 6, mid + 7):
            for z in range(mid - 6, mid + 7):
                if math.hypot(x - mid, z - mid) <= lrad:
                    if (x, ly, z) not in cells or cells[(x, ly, z)][0] in ("minecraft:air", "minecraft:glass", "minecraft:green_stained_glass"):
                        put(x, ly, z, rid("metasequoia_leaves"))

    put(10, 2, 10, rid("egg_incubator"), {"facing": "south"})
    put(12, 2, 8, "minecraft:lectern", {"facing": "south", "has_book": "false", "powered": "false"})
    chest(8, 2, 13, "east")
    chest(14, 7, 7, "south")  # Mezzanine loft chest

    return _save_template("ruined_aviary_biodome", cells)


# ==============================================================================
# 9. JURASSIC GATE & RANGER WATCHTOWER OUTPOST (Monumental Gate + X-Braced Firewatch Tower)
# ==============================================================================
def build_jurassic_gate_outpost() -> dict:
    cells = {}
    rng = random.Random("dinoworld:jurassic_gate_outpost")
    W, D = 33, 25

    def put(x, y, z, b, props=None, nbt=None):
        if x < 0 or y < 0 or z < 0:
            return
        cells[(x, y, z)] = (b, props, nbt)

    def chest(x, y, z, facing="south"):
        put(
            x, y, z, "minecraft:chest",
            {"facing": facing, "type": "single", "waterlogged": "false"},
            {"id": "minecraft:chest", "LootTable": rid("chests/jurassic_gate_outpost")},
        )

    # Clear upper air volume
    for x in range(1, W - 1):
        for z in range(1, D - 1):
            for y in range(1, 24):
                put(x, y, z, "minecraft:air")

    # Terrain & Overgrown Jeep Track (x=10..14 running N-S through the gate!)
    for x in range(W):
        for z in range(D):
            put(x, 0, z, "minecraft:stone_bricks" if 22 <= x <= 30 and 6 <= z <= 14 else "minecraft:dirt")
            if 9 <= x <= 15:
                put(x, 0, z, "minecraft:packed_mud" if x in (10, 14) else ("minecraft:coarse_dirt" if rng.random() < 0.7 else "minecraft:gravel"))
            elif 22 <= x <= 30 and 6 <= z <= 14:
                put(x, 0, z, "minecraft:polished_andesite")
            else:
                put(x, 0, z, "minecraft:grass_block" if rng.random() < 0.8 else "minecraft:coarse_dirt")
                if rng.random() < 0.08 and not (4 <= x <= 20 and 9 <= z <= 15):
                    put(x, 1, z, rid("fern_meadow"))

    # Perimeter Breached Electric Security Fence (z=12 along West x=1..4 & mid x=19..22)
    for fx_range in (range(1, 5), range(19, 23)):
        for fx in fx_range:
            put(fx, 1, 12, "minecraft:cobbled_deepslate")
            for fy in (2, 3, 4):
                put(fx, fy, 12, "minecraft:cobbled_deepslate" if fx % 4 == 1 else "minecraft:iron_bars")
            if fx % 4 == 1:
                put(fx, 5, 12, "minecraft:lightning_rod", {"facing": "up", "powered": "false", "waterlogged": "false"})

    # Monumental Battered Twin-Pylon Jurassic Gate (West pylon cx=6, East pylon cx=18, z=10..14)
    for py_cx in (6, 18):
        for y in range(1, 13):
            half_w = 2 if y <= 6 else 1
            for x in range(py_cx - half_w, py_cx + half_w + 1):
                for z in range(12 - half_w, 12 + half_w + 1):
                    # Brazier flame niches on front (North/South) pylon faces at y=4 & y=9
                    on_brazier_axis = (x == py_cx and z in (12 - half_w, 12 + half_w))
                    if y in (4, 9) and on_brazier_axis:
                        put(x, y, z, "minecraft:netherrack")
                        put(x, y + 1, z, "minecraft:fire")
                        continue
                    if y in (5, 10) and on_brazier_axis:
                        continue
                    put(x, y, z, rng.choice(["minecraft:stone_bricks", "minecraft:mossy_stone_bricks", "minecraft:cobbled_deepslate", "minecraft:andesite"]))

    # Giant Half-Ajar Dark Oak Double Doors (left door closed-ish z=12, right door swung North!)
    for y in range(1, 9):
        for x in (9, 10, 11):
            put(x, y, 12, "minecraft:stripped_dark_oak_log" if x == 9 or y == 8 else "minecraft:dark_oak_planks",
                {"axis": "y"} if (x == 9 or y == 8) else None)
        for z in (10, 11):
            put(15, y, z, "minecraft:stripped_dark_oak_log" if z == 11 else "minecraft:dark_oak_planks",
                {"axis": "y"} if z == 11 else None)

    # Overhead Gate Arch Lintel + Emblem Crest (x=6..18, z=10..14, y=9..14)
    for x in range(6, 19):
        for z in range(11, 14):
            put(x, 10, z, "minecraft:dark_oak_planks" if z == 12 else "minecraft:cobbled_deepslate")
            put(x, 11, z, "minecraft:gilded_blackstone" if 9 <= x <= 15 else "minecraft:stone_bricks")
    for x in range(9, 16):
        put(x, 12, 12, "minecraft:yellow_concrete" if x % 2 == 1 else "minecraft:red_terracotta")
        if 10 <= x <= 14:
            put(x, 13, 12, "minecraft:gilded_blackstone")

    # Tall X-Braced Dark Timber Ranger Firewatch Tower (x=23..29, z=7..13, y=1..23)
    # Base Stone Ranger Shack (y=1..4)
    for x in range(23, 30):
        for z in range(7, 14):
            if x in (23, 29) or z in (7, 13):
                if z == 7 and x in (26,):
                    continue
                for y in range(1, 5):
                    if y in (2, 3) and z == 10 and x == 23:
                        put(x, y, z, "minecraft:iron_bars")
                    else:
                        put(x, y, z, "minecraft:stone_bricks" if y < 4 else "minecraft:dark_oak_planks")
    put(25, 1, 11, rid("feeder"), {"facing": "north"})
    put(27, 1, 11, "minecraft:crafting_table")
    chest(24, 1, 12, "north")

    # X-Braced Timber Shaft y=5..15
    corners = ((24, 8), (28, 8), (24, 12), (28, 12))
    for y in range(5, 16):
        for cx, cz in corners:
            put(cx, y, cz, "minecraft:stripped_dark_oak_log", {"axis": "y"})
        if y in (8, 12):
            for x in range(24, 29):
                for z in range(8, 13):
                    put(x, y, z, "minecraft:dark_oak_planks" if (x in (24, 28) or z in (8, 12)) else "minecraft:spruce_planks")
        # Diagonal X-brace fences on sides
        if y in (6, 7, 10, 11, 13, 14):
            off = (y % 4)
            put(24 + off, y, 8, "minecraft:dark_oak_fence")
            put(28 - off, y, 12, "minecraft:dark_oak_fence")
        put(26, y, 10, "minecraft:ladder", {"facing": "south", "waterlogged": "false"})
        put(26, y, 9, "minecraft:stripped_dark_oak_log", {"axis": "y"})

    # Cantilevered Wrap-Around Catwalk Deck & Panoramic White/Glass Lookout Cab (y=15..20)
    for x in range(22, 31):
        for z in range(6, 15):
            put(x, 15, z, "minecraft:dark_oak_planks" if (x in (22, 30) or z in (6, 14)) else "minecraft:spruce_planks")
            if x in (22, 30) or z in (6, 14):
                put(x, 16, z, "minecraft:dark_oak_fence")
                if (x, z) in ((22, 6), (30, 6), (22, 14), (30, 14)):
                    put(x, 17, z, "minecraft:lantern", {"hanging": "false", "waterlogged": "false"})
            elif 23 <= x <= 29 and 7 <= z <= 13:
                on_wall = (x in (23, 29) or z in (7, 13))
                if on_wall:
                    for wy in range(16, 20):
                        if wy in (17, 18) and not (x in (23, 29) and z in (7, 13)):
                            put(x, wy, z, "minecraft:glass")
                        else:
                            put(x, wy, z, "minecraft:white_concrete")
    put(26, 16, 11, "minecraft:lectern", {"facing": "west", "has_book": "false", "powered": "false"})
    put(24, 16, 8, "minecraft:barrel", {"facing": "up", "open": "false"})
    chest(28, 16, 12, "north")

    # Pyramidal Overhanging Dark Oak Roof (y=20..22) + Summit Lightning Rod (y=23)
    for ry, rad in ((20, 4), (21, 3), (22, 1)):
        for x in range(26 - rad, 27 + rad):
            for z in range(10 - rad, 11 + rad):
                put(x, ry, z, "minecraft:dark_oak_planks" if ry < 22 else "minecraft:oxidized_cut_copper")
    put(26, 23, 10, "minecraft:lightning_rod", {"facing": "up", "powered": "false", "waterlogged": "false"})

    return _save_template("jurassic_gate_outpost", cells)


def _place_prehistoric_tree(put, x, base_y, z, log_id: str, leaf_id: str, height: int, canopy_r: int = 3):
    for dy in range(height):
        put(x, base_y + dy, z, log_id, {"axis": "y"})
    top_y = base_y + height - 1
    for dx in range(-canopy_r, canopy_r + 1):
        for dz in range(-canopy_r, canopy_r + 1):
            for dy in range(-1, 3):
                dist = math.hypot(dx, dz) + abs(dy) * 0.85
                if dist <= canopy_r + 0.4 and not (dx == 0 and dz == 0 and dy <= 0):
                    lx, ly, lz = x + dx, top_y + dy, z + dz
                    if 0 <= lx <= 37 and 0 <= ly <= 21 and 0 <= lz <= 37:
                        put(lx, ly, lz, leaf_id, {"distance": "1", "persistent": "true", "waterlogged": "false"})


# ==============================================================================
# 12. PREHISTORIC SANCTUARY ISLAND (Ocean Primeval Isle 38x22x38)
# ==============================================================================
def build_prehistoric_sanctuary_island() -> dict:
    cells = {}
    rng = random.Random("dinoworld:prehistoric_sanctuary_island")

    def put(x, y, z, b, props=None, nbt=None):
        if 0 <= x <= 37 and 0 <= y <= 21 and 0 <= z <= 37:
            cells[(x, y, z)] = (b, props, nbt)

    put(0, 0, 0, "minecraft:air")
    put(37, 21, 37, "minecraft:air")

    cx, cz = 18.5, 18.5
    top_heights = {}
    flora_choices = [
        rid("dicksonia"),
        rid("osmunda"),
        rid("fern_meadow"),
        rid("tempskya"),
        rid("calamites"),
    ]
    for x in range(38):
        for z in range(38):
            r = math.hypot(x - cx, z - cz) + 1.1 * math.sin(x * 0.31) + 0.9 * math.cos(z * 0.29)
            if r > 18.2:
                continue
            crater = math.hypot(x - 18.5, z - 19.5)
            h = 3 if r > 14.5 else (6 if crater < 5.0 else min(8, int(3 + (18.0 - r) * 0.36)))
            top_heights[(x, z)] = h
            for y in range(0, h + 1):
                if crater < 4.5 and y >= 4:
                    put(x, y, z, "minecraft:water" if y <= 5 else "minecraft:air")
                elif y == h:
                    if r > 15.2:
                        put(x, y, z, "minecraft:sand")
                    elif crater < 5.8:
                        put(x, y, z, rid("prehistoric_mud"))
                    else:
                        put(x, y, z, "minecraft:grass_block", {"snowy": "false"})
                elif y >= h - 1:
                    put(x, y, z, "minecraft:sand" if r > 15.2 else "minecraft:dirt")
                else:
                    if rng.random() < 0.08:
                        put(x, y, z, rid("mesozoic_fossil_ore"))
                    else:
                        put(x, y, z, "minecraft:stone" if y < 2 else "minecraft:mossy_cobblestone")
            if crater < 4.0:
                put(x, 4, z, rid("ancient_kelp"))

    # Amber-gold outcrop & ancient stone sanctuary shrine
    for x, y, z in [(14, 7, 13), (15, 7, 13), (14, 8, 13), (23, 7, 15), (23, 8, 15)]:
        put(x, y, z, "minecraft:honey_block")
    put(18, 7, 11, "minecraft:mossy_stone_bricks")
    put(19, 7, 11, "minecraft:mossy_stone_bricks")
    put(17, 7, 11, "minecraft:chiseled_stone_bricks")
    put(20, 7, 11, "minecraft:chiseled_stone_bricks")
    for yy in (8, 9, 10):
        put(17, yy, 11, "minecraft:mossy_stone_bricks")
        put(20, yy, 11, "minecraft:mossy_stone_bricks")
    put(18, 10, 11, "minecraft:gilded_blackstone")
    put(19, 10, 11, "minecraft:gilded_blackstone")
    put(18, 8, 11, "minecraft:chest", {"facing": "south", "type": "single", "waterlogged": "false"}, {"id": "minecraft:chest", "LootTable": rid("chests/prehistoric_sanctuary_island")})
    put(19, 8, 11, "minecraft:lantern", {"hanging": "false", "waterlogged": "false"})

    # Dense prehistoric tree canopy
    trees = [
        (11, 14, rid("araucaria_log"), rid("araucaria_leaves"), 9, 3),
        (26, 13, rid("lepidodendron_log"), rid("lepidodendron_leaves"), 10, 3),
        (12, 26, rid("metasequoia_log"), rid("metasequoia_leaves"), 10, 3),
        (25, 25, rid("ginkgo_log"), rid("ginkgo_leaves"), 8, 3),
        (19, 28, rid("araucaria_log"), rid("araucaria_leaves"), 8, 2),
    ]
    for tx, tz, l_id, lf_id, th, cr in trees:
        base = top_heights.get((tx, tz), 6)
        _place_prehistoric_tree(put, tx, base + 1, tz, l_id, lf_id, th, cr)

    # Undergrowth ferns & cycads
    for (x, z), h in top_heights.items():
        if math.hypot(x - 18.5, z - 19.5) < 5.2:
            continue
        if (x, z) in [(18, 11), (19, 11), (17, 11), (20, 11)]:
            continue
        if h >= 4 and rng.random() < 0.34 and (x, h + 1, z) not in cells:
            put(x, h + 1, z, rng.choice(flora_choices))

    return _save_template("prehistoric_sanctuary_island", cells)


# ==============================================================================
# 13. PREHISTORIC LOST VALLEY (Overworld Oasis Sanctuary Grove 38x22x38)
# ==============================================================================
def build_prehistoric_lost_valley() -> dict:
    cells = {}
    rng = random.Random("dinoworld:prehistoric_lost_valley")

    def put(x, y, z, b, props=None, nbt=None):
        if 0 <= x <= 37 and 0 <= y <= 21 and 0 <= z <= 37:
            cells[(x, y, z)] = (b, props, nbt)

    put(0, 0, 0, "minecraft:air")
    put(37, 21, 37, "minecraft:air")

    cx, cz = 18.5, 18.5
    top_heights = {}
    flora_choices = [
        rid("dicksonia"),
        rid("osmunda"),
        rid("fern_meadow"),
        rid("ancient_moss"),
        rid("neuropteris"),
    ]
    for x in range(38):
        for z in range(38):
            r = math.hypot(x - cx, z - cz) + 1.0 * math.sin(x * 0.25 + z * 0.2)
            if r > 18.2:
                continue
            pond = math.hypot(x - 18.5, z - 18.5)
            ridge = 11.5 <= r <= 16.5 and not (16 <= x <= 21 and z > 18)
            h = 3 if pond < 4.5 else (min(11, 6 + int((16.8 - abs(r - 14.0)) * 0.35)) if ridge else 5)
            top_heights[(x, z)] = h
            for y in range(0, h + 1):
                if pond < 4.5 and y >= 3:
                    put(x, y, z, "minecraft:water" if y <= 4 else "minecraft:air")
                elif y == h:
                    if pond < 6.0:
                        put(x, y, z, rid("prehistoric_mud"))
                    elif ridge and h >= 9:
                        put(x, y, z, "minecraft:moss_block")
                    else:
                        put(x, y, z, "minecraft:grass_block", {"snowy": "false"})
                elif y >= h - 2:
                    put(x, y, z, "minecraft:dirt" if y < h else "minecraft:mossy_cobblestone")
                else:
                    if rng.random() < 0.09:
                        put(x, y, z, rid("mesozoic_fossil_ore"))
                    else:
                        put(x, y, z, "minecraft:mossy_stone_bricks" if y < 2 else "minecraft:stone")

    # Small Lost-World Ranger Camp & Treasure Chest
    for x in range(15, 22):
        for z in range(10, 14):
            put(x, 5, z, "minecraft:spruce_planks")
            put(x, 6, z, "minecraft:air")
            put(x, 7, z, "minecraft:air")
    put(16, 6, 11, "minecraft:chest", {"facing": "south", "type": "single", "waterlogged": "false"}, {"id": "minecraft:chest", "LootTable": rid("chests/prehistoric_lost_valley")})
    put(18, 6, 11, "minecraft:campfire", {"facing": "north", "lit": "true", "signal_fire": "false", "waterlogged": "false"})
    put(20, 6, 11, "minecraft:lantern", {"hanging": "false", "waterlogged": "false"})

    trees = [
        (10, 14, rid("metasequoia_log"), rid("metasequoia_leaves"), 11, 3),
        (26, 14, rid("ginkgo_log"), rid("ginkgo_leaves"), 10, 3),
        (11, 26, rid("araucaria_log"), rid("araucaria_leaves"), 10, 3),
        (26, 26, rid("lepidodendron_log"), rid("lepidodendron_leaves"), 11, 3),
        (18, 28, rid("cycadeoidea_log"), rid("cycadeoidea_leaves"), 7, 2),
    ]
    for tx, tz, l_id, lf_id, th, cr in trees:
        base = top_heights.get((tx, tz), 6)
        _place_prehistoric_tree(put, tx, base + 1, tz, l_id, lf_id, th, cr)

    for (x, z), h in top_heights.items():
        if math.hypot(x - 18.5, z - 18.5) < 5.0 or (15 <= x <= 21 and 10 <= z <= 13):
            continue
        if h >= 5 and rng.random() < 0.36 and (x, h + 1, z) not in cells:
            put(x, h + 1, z, rng.choice(flora_choices))

    return _save_template("prehistoric_lost_valley", cells)


# ==============================================================================
# 14. GLACIAL SANCTUARY ISLAND (Ice Age Sea Sanctuary 38x22x38)
# ==============================================================================
def build_glacial_sanctuary_island() -> dict:
    cells = {}
    rng = random.Random("dinoworld:glacial_sanctuary_island")

    def put(x, y, z, b, props=None, nbt=None):
        if 0 <= x <= 37 and 0 <= y <= 21 and 0 <= z <= 37:
            cells[(x, y, z)] = (b, props, nbt)

    put(0, 0, 0, "minecraft:air")
    put(37, 21, 37, "minecraft:air")

    cx, cz = 18.5, 18.5
    top_heights = {}
    for x in range(38):
        for z in range(38):
            r = math.hypot(x - cx, z - cz) + 1.2 * math.cos(x * 0.27) + 1.0 * math.sin(z * 0.24)
            if r > 18.2:
                continue
            basin = math.hypot(x - 19.0, z - 19.0)
            h = 3 if r > 14.5 else (4 if basin < 4.0 else min(9, int(3 + (18.0 - r) * 0.4)))
            top_heights[(x, z)] = h
            for y in range(0, h + 1):
                if y == h:
                    if basin < 4.0:
                        put(x, y, z, "minecraft:blue_ice")
                    elif r > 14.8:
                        put(x, y, z, "minecraft:packed_ice")
                    else:
                        put(x, y, z, "minecraft:snow_block")
                elif y >= h - 1:
                    put(x, y, z, "minecraft:packed_ice")
                else:
                    if rng.random() < 0.10:
                        put(x, y, z, rid("ice_age_fossil_ore"))
                    else:
                        put(x, y, z, rid("ancient_glacier_ice") if y < 3 else "minecraft:packed_ice")

    # Sculpted Glacial Ice Spire & Ice-Age Research Alcove
    for dy in range(0, 12):
        radius = max(0.8, 3.2 - dy * 0.22)
        for dx in range(-3, 4):
            for dz in range(-3, 4):
                if math.hypot(dx, dz) <= radius:
                    put(18 + dx, 8 + dy, 12 + dz, "minecraft:blue_ice" if dy > 6 else "minecraft:packed_ice")
    put(18, 8, 17, "minecraft:chest", {"facing": "south", "type": "single", "waterlogged": "false"}, {"id": "minecraft:chest", "LootTable": rid("chests/glacial_sanctuary_island")})
    put(19, 8, 17, "minecraft:soul_lantern", {"hanging": "false", "waterlogged": "false"})

    # Hardy glacial conifers & frost moss
    trees = [
        (11, 22, rid("wollemia_log"), rid("wollemia_leaves"), 9, 3),
        (25, 22, rid("podocarpus_log"), rid("podocarpus_leaves"), 9, 3),
        (13, 12, rid("wollemia_log"), rid("wollemia_leaves"), 7, 2),
        (25, 12, rid("podocarpus_log"), rid("podocarpus_leaves"), 8, 2),
    ]
    for tx, tz, l_id, lf_id, th, cr in trees:
        base = top_heights.get((tx, tz), 6)
        _place_prehistoric_tree(put, tx, base + 1, tz, l_id, lf_id, th, cr)

    for (x, z), h in top_heights.items():
        if math.hypot(x - 19.0, z - 19.0) < 4.5:
            continue
        if h >= 5 and rng.random() < 0.18 and (x, h + 1, z) not in cells:
            put(x, h + 1, z, rid("ancient_moss"))

    return _save_template("glacial_sanctuary_island", cells)


def structure(id: str, template_name: str, biomes, spacing: int, salt: int, terrain_adaptation: str = "beard_thin", start_y: int = 0, heightmap: str = "WORLD_SURFACE_WG", liquid_settings: str | None = None, spawn_overrides: dict | None = None):
    write(
        DATA / f"worldgen/template_pool/{id}.json",
        {
            "fallback": "minecraft:empty",
            "elements": [
                {
                    "weight": 1,
                    "element": {
                        "element_type": "minecraft:single_pool_element",
                        "location": rid(template_name),
                        "processors": {"processors": []},
                        "projection": "rigid",
                    },
                }
            ],
        },
    )
    struct_def = {
        "type": "minecraft:jigsaw",
        "biomes": biomes,
        "step": "surface_structures",
        "terrain_adaptation": terrain_adaptation,
        "spawn_overrides": spawn_overrides or {},
        "start_pool": rid(id),
        "size": 1,
        "start_height": {"absolute": start_y},
        "project_start_to_heightmap": heightmap,
        "max_distance_from_center": 80,
        "use_expansion_hack": False,
    }
    if liquid_settings:
        struct_def["liquid_settings"] = liquid_settings
    write(DATA / f"worldgen/structure/{id}.json", struct_def)
    write(
        DATA / f"worldgen/structure_set/{id}.json",
        {
            "structures": [{"structure": rid(id), "weight": 1}],
            "placement": {"type": "minecraft:random_spread", "spacing": spacing, "separation": max(4, spacing // 3), "salt": salt},
        },
    )


# ==============================================================================
# BOSS ERA COLOSSEUM ARENA GEOMETRY (Used for 3D Showcase alongside TimeTravel.java)
# ==============================================================================
def sample_boss_arena(ice: bool) -> dict:
    cells = {}
    R = 18

    def put(x, y, z, b):
        cells[(x + R, y + 1, z + R)] = (b, None, None)

    for x in range(-R, R + 1):
        for z in range(-R, R + 1):
            r = math.hypot(x, z)
            if r > R + 0.3:
                continue
            axial = abs(x) <= 1 or abs(z) <= 1
            if not ice:
                if r <= 4.2:
                    floor = "minecraft:gilded_blackstone" if (abs(x) + abs(z)) % 2 == 0 else "minecraft:chiseled_polished_blackstone"
                elif 7.2 <= r <= 8.2 or 13.2 <= r <= 14.2:
                    put(x, -1, z, "minecraft:magma_block")
                    floor = "minecraft:orange_stained_glass"
                elif axial:
                    floor = "minecraft:polished_blackstone_bricks"
                else:
                    floor = rid("volcanic_basalt") if (x * z) % 3 else "minecraft:cracked_polished_blackstone_bricks"
                put(x, -1, z, floor)
            else:
                if r <= 4.2:
                    floor = "minecraft:blue_ice" if (abs(x) + abs(z)) % 2 == 0 else "minecraft:light_blue_stained_glass"
                elif axial:
                    floor = "minecraft:polished_deepslate" if abs(x) == 0 or abs(z) == 0 else "minecraft:snow_block"
                else:
                    floor = rid("ancient_glacier_ice") if (x + z) % 3 else "minecraft:packed_ice"
                put(x, -1, z, floor)

            if 15.8 <= r <= 18.0 and not (x < -14 and abs(z) <= 2):
                ang = math.atan2(z, x)
                best_k = min(range(8), key=lambda k: abs((ang - k * math.pi / 4 + math.pi) % (2 * math.pi) - math.pi))
                nearest = abs((ang - best_k * math.pi / 4 + math.pi) % (2 * math.pi) - math.pi)
                if nearest < 0.14:
                    th = 10 if not ice else (8 if best_k % 2 == 1 else 11)
                    for y in range(th + 1):
                        if not ice:
                            if y == th:
                                put(x, y, z, "minecraft:fire")
                            elif y == th - 1:
                                put(x, y, z, "minecraft:netherrack")
                            elif 3 <= y <= 6 and nearest < 0.05:
                                put(x, y, z, "minecraft:shroomlight")
                            else:
                                put(x, y, z, "minecraft:obsidian" if y % 4 == 0 else "minecraft:polished_blackstone_bricks")
                        elif best_k % 2 == 1:
                            if y == th:
                                put(x, y, z, "minecraft:soul_lantern" if nearest < 0.06 else "minecraft:snow_block")
                            else:
                                put(x, y, z, "minecraft:quartz_block" if y in (0, th - 1) else "minecraft:stone_bricks")
                        else:
                            if y <= 7:
                                put(x, y, z, "minecraft:blue_ice" if y % 3 == 0 else "minecraft:packed_ice")
                            else:
                                sx = x - int(round((y - 7) * 0.28 * math.cos(ang)))
                                sz = z - int(round((y - 7) * 0.28 * math.sin(ang)))
                                cells[(sx + R, y + 1, sz + R)] = ("minecraft:blue_ice" if y >= th - 1 else "minecraft:packed_ice", None, None)
                else:
                    wh = 3 if ((x + z) % 4 == 0) else 2
                    for y in range(wh + 1):
                        put(x, y, z, "minecraft:polished_blackstone_bricks" if not ice else ("minecraft:stone_bricks" if y < wh else "minecraft:snow_block"))

    for dz in (-2, 2):
        for y in range(4):
            put(-10, y, dz, "minecraft:obsidian" if not ice else "minecraft:quartz_block")
    for dz in range(-2, 3):
        put(-10, 4, dz, "minecraft:gilded_blackstone" if not ice else "minecraft:blue_ice")
    return {"blocks": [{"pos": list(k), "state": 0, "_b": v[0]} for k, v in cells.items()]}


# ==============================================================================
# 3D ISOMETRIC VOXEL RENDERER (For Visual Architecture Inspection)
# ==============================================================================
BLOCK_COLORS = {
    "minecraft:stone_bricks": (122, 122, 124),
    "minecraft:mossy_stone_bricks": (98, 122, 92),
    "minecraft:cracked_stone_bricks": (106, 106, 108),
    "minecraft:chiseled_stone_bricks": (132, 132, 134),
    "minecraft:chiseled_polished_blackstone": (54, 48, 56),
    "minecraft:polished_blackstone_bricks": (46, 40, 48),
    "minecraft:cracked_polished_blackstone_bricks": (38, 34, 42),
    "minecraft:polished_blackstone_brick_slab": (52, 46, 54),
    "minecraft:gilded_blackstone": (182, 134, 42),
    "minecraft:polished_deepslate": (68, 70, 76),
    "minecraft:cobbled_deepslate": (76, 78, 84),
    "minecraft:deepslate": (72, 74, 82),
    "minecraft:polished_andesite": (136, 138, 138),
    "minecraft:andesite": (132, 132, 132),
    "minecraft:smooth_stone": (158, 158, 158),
    "minecraft:smooth_stone_slab": (162, 162, 162),
    "minecraft:stone": (125, 125, 125),
    "minecraft:cobblestone": (118, 118, 118),
    "minecraft:mossy_cobblestone": (98, 118, 86),
    "minecraft:gravel": (134, 130, 126),
    "minecraft:tuff": (108, 110, 102),
    "minecraft:calcite": (222, 224, 220),
    "minecraft:dirt": (134, 96, 66),
    "minecraft:coarse_dirt": (118, 84, 58),
    "minecraft:packed_mud": (142, 106, 80),
    "minecraft:mud_bricks": (136, 104, 82),
    "minecraft:grass_block": (98, 146, 72),
    "minecraft:moss_block": (88, 124, 52),
    "minecraft:moss_carpet": (92, 130, 56),
    "minecraft:azalea_leaves": (86, 128, 58),
    "minecraft:oak_leaves": (74, 118, 48),
    "minecraft:oxidized_cut_copper": (84, 162, 134),
    "minecraft:oxidized_cut_copper_slab": (92, 172, 142),
    "minecraft:cyan_terracotta": (86, 94, 96),
    "minecraft:brown_terracotta": (82, 54, 38),
    "minecraft:brown_wool": (108, 72, 46),
    "minecraft:cyan_wool": (22, 156, 158),
    "minecraft:cyan_stained_glass": (64, 172, 198),
    "minecraft:green_stained_glass": (102, 154, 66),
    "minecraft:tinted_glass": (52, 44, 58),
    "minecraft:glass": (182, 224, 240),
    "minecraft:orange_stained_glass": (236, 128, 38),
    "minecraft:yellow_stained_glass": (244, 212, 62),
    "minecraft:light_blue_stained_glass": (128, 214, 250),
    "minecraft:honey_block": (238, 162, 42),
    "minecraft:raw_gold_block": (232, 184, 48),
    "minecraft:yellow_concrete": (238, 178, 32),
    "minecraft:black_concrete": (28, 30, 34),
    "minecraft:red_terracotta": (152, 68, 52),
    "minecraft:red_sandstone": (184, 96, 48),
    "minecraft:white_concrete": (218, 222, 224),
    "minecraft:white_wool": (232, 232, 232),
    "minecraft:light_gray_wool": (156, 158, 158),
    "minecraft:orange_wool": (234, 118, 32),
    "minecraft:iron_bars": (134, 142, 148),
    "minecraft:iron_block": (216, 220, 224),
    "minecraft:iron_trapdoor": (198, 202, 208),
    "minecraft:chain": (74, 80, 90),
    "minecraft:lantern": (244, 192, 86),
    "minecraft:soul_lantern": (98, 228, 242),
    "minecraft:shroomlight": (246, 176, 84),
    "minecraft:sea_lantern": (176, 228, 222),
    "minecraft:campfire": (236, 132, 42),
    "minecraft:fire": (255, 168, 42),
    "minecraft:lava": (236, 96, 28),
    "minecraft:water": (56, 112, 212),
    "minecraft:magma_block": (174, 68, 34),
    "minecraft:netherrack": (112, 52, 52),
    "minecraft:blackstone": (44, 38, 46),
    "minecraft:basalt": (72, 70, 76),
    "minecraft:obsidian": (34, 24, 52),
    "minecraft:crying_obsidian": (72, 34, 124),
    "minecraft:amethyst_block": (154, 96, 214),
    "minecraft:ancient_debris": (122, 84, 72),
    "minecraft:bone_block": (228, 224, 204),
    "minecraft:smooth_quartz_stairs": (236, 232, 224),
    "minecraft:smooth_quartz_slab": (236, 232, 224),
    "minecraft:quartz_block": (234, 228, 220),
    "minecraft:sandstone": (214, 202, 156),
    "minecraft:smooth_sandstone": (222, 210, 166),
    "minecraft:terracotta": (152, 92, 68),
    "minecraft:prismarine_bricks": (98, 172, 156),
    "minecraft:dark_prismarine": (48, 92, 78),
    "minecraft:stripped_spruce_log": (118, 86, 52),
    "minecraft:stripped_oak_log": (168, 136, 86),
    "minecraft:dark_oak_log": (66, 46, 28),
    "minecraft:stripped_dark_oak_log": (78, 56, 36),
    "minecraft:dark_oak_planks": (68, 44, 24),
    "minecraft:dark_oak_fence": (64, 42, 22),
    "minecraft:dark_oak_stairs": (68, 44, 24),
    "minecraft:spruce_planks": (114, 82, 48),
    "minecraft:oak_planks": (162, 130, 78),
    "minecraft:spruce_fence": (108, 76, 44),
    "minecraft:spruce_stairs": (114, 82, 48),
    "minecraft:spruce_slab": (114, 82, 48),
    "minecraft:spruce_trapdoor": (104, 72, 42),
    "minecraft:hay_block": (208, 172, 62),
    "minecraft:chest": (166, 118, 48),
    "minecraft:barrel": (132, 98, 62),
    "minecraft:lectern": (172, 128, 68),
    "minecraft:bookshelf": (154, 118, 66),
    "minecraft:crafting_table": (158, 114, 68),
    "minecraft:packed_ice": (132, 174, 228),
    "minecraft:blue_ice": (106, 158, 246),
    "minecraft:ice": (158, 204, 252),
    "minecraft:snow_block": (236, 244, 250),
    "minecraft:sand": (218, 206, 158),
    "minecraft:stone_brick_stairs": (124, 124, 126),
    "dinoworld:dna_analyzer": (196, 108, 48),
    "dinoworld:archaeology_analyzer": (68, 172, 156),
    "dinoworld:egg_incubator": (216, 134, 48),
    "dinoworld:food_synthesizer": (132, 186, 78),
    "dinoworld:feeder": (146, 114, 62),
    "dinoworld:mesozoic_fossil_ore": (148, 128, 92),
    "dinoworld:ice_age_fossil_ore": (132, 154, 172),
    "dinoworld:permafrost_ice_age_fossil_ore": (118, 168, 202),
    "dinoworld:permafrost_dirt": (114, 132, 136),
    "dinoworld:ancient_inscribed_stone": (96, 134, 132),
    "dinoworld:prehistoric_mud": (74, 58, 46),
    "dinoworld:volcanic_basalt": (56, 52, 58),
    "dinoworld:volcanic_ash": (86, 84, 88),
    "dinoworld:meteorite_rock": (66, 52, 82),
    "dinoworld:ancient_glacier_ice": (118, 182, 238),
    "dinoworld:metasequoia_log": (132, 74, 46),
    "dinoworld:metasequoia_leaves": (74, 132, 68),
    "dinoworld:ancient_kelp": (58, 144, 92),
    "dinoworld:dicksonia": (72, 138, 62),
    "dinoworld:cycadeoidea_sapling": (88, 146, 68),
    "dinoworld:fern_meadow": (68, 128, 56),
}


def _render_iso_voxels(struct_obj: dict, tile_w: int, tile_h: int) -> Image.Image:
    im = Image.new("RGBA", (tile_w, tile_h), (14, 18, 26, 255))
    d = ImageDraw.Draw(im)
    pal = struct_obj.get("palette", [])
    voxels = []
    for blk in struct_obj["blocks"]:
        name = blk.get("_b") or pal[blk["state"]]["Name"]
        if name in ("minecraft:air", "minecraft:cobweb", "minecraft:fern", "minecraft:short_grass", "minecraft:vine"):
            continue
        x, y, z = blk["pos"]
        voxels.append((x + z, y, x, z, name))

    if not voxels:
        return im
    xs = [x for _, y, x, z, _ in voxels]
    ys = [y for _, y, x, z, _ in voxels]
    zs = [z for _, y, x, z, _ in voxels]
    cx = (min(xs) + max(xs)) / 2.0
    cz = (min(zs) + max(zs)) / 2.0
    cy = (min(ys) + max(ys)) / 2.0
    span_x = max(xs) - min(xs) + 2
    span_z = max(zs) - min(zs) + 2
    span_y = max(ys) - min(ys) + 2
    scale = min((tile_w * 0.94) / ((span_x + span_z) * 0.85), (tile_h * 0.88) / ((span_x + span_z) * 0.42 + span_y * 0.96))
    ux, uy = scale * 0.85, scale * 0.42
    vy = scale * 0.96

    voxels.sort(key=lambda t: (t[2] + t[3], t[1], t[2]))
    ox, oy = tile_w * 0.5, tile_h * 0.56
    for _, y, x, z, name in voxels:
        rx, ry, rz = x - cx, y - cy, z - cz
        px = ox + (rx - rz) * ux
        py = oy + (rx + rz) * uy - ry * vy
        base = BLOCK_COLORS.get(name, (132, 136, 144))
        top_c = tuple(min(255, int(c * 1.12)) for c in base) + (255,)
        left_c = tuple(int(c * 0.84) for c in base) + (255,)
        right_c = tuple(int(c * 0.66) for c in base) + (255,)
        d.polygon([(px, py - vy), (px + ux, py - vy + uy), (px, py - vy + 2 * uy), (px - ux, py - vy + uy)], fill=top_c)
        d.polygon([(px - ux, py - vy + uy), (px, py - vy + 2 * uy), (px, py + 2 * uy), (px - ux, py + uy)], fill=left_c)
        d.polygon([(px, py - vy + 2 * uy), (px + ux, py - vy + uy), (px + ux, py + uy), (px, py + 2 * uy)], fill=right_c)
    return im


def write_preview_sheet(structs: list, out_path: str, header_title: str, header_sub: str):
    cols, rows = 3, 2
    cw, ch = 430, 310
    pad, top_h = 24, 74
    W, H = pad * 2 + cols * cw, pad * 2 + top_h + rows * ch
    sheet = Image.new("RGBA", (W, H), (14, 18, 26, 255))
    d = ImageDraw.Draw(sheet)

    ft = ImageFont.truetype("C:/Windows/Fonts/segoeuib.ttf", 22) if Path("C:/Windows/Fonts/segoeuib.ttf").exists() else ImageFont.load_default()
    fh = ImageFont.truetype("C:/Windows/Fonts/segoeuib.ttf", 14) if Path("C:/Windows/Fonts/segoeuib.ttf").exists() else ImageFont.load_default()
    fs = ImageFont.truetype("C:/Windows/Fonts/segoeui.ttf", 11) if Path("C:/Windows/Fonts/segoeui.ttf").exists() else ImageFont.load_default()

    d.text((pad, pad), header_title, font=ft, fill=(242, 246, 255, 255))
    d.text((pad, pad + 32), header_sub, font=fs, fill=(154, 174, 198, 255))

    for idx, (title, subtitle, obj) in enumerate(structs):
        r, c = divmod(idx, cols)
        x0, y0 = pad + c * cw, pad + top_h + r * ch
        d.rounded_rectangle((x0 + 6, y0 + 6, x0 + cw - 6, y0 + ch - 6), radius=10, fill=(22, 28, 38, 255), outline=(64, 78, 98, 255), width=2)
        d.text((x0 + 16, y0 + 14), f"{idx + 1}. {title}", font=fh, fill=(135, 232, 224, 255))
        d.text((x0 + 16, y0 + 34), subtitle, font=fs, fill=(178, 194, 214, 255))
        iso = _render_iso_voxels(obj, cw - 32, ch - 68)
        sheet.alpha_composite(iso, (x0 + 16, y0 + 54))

    out = Path(out_path)
    out.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(out)
    print(f"Saved preview sheet to {out} ({sheet.size[0]}x{sheet.size[1]})")


def build_mesozoic_dna_vault() -> dict:
    """Compact stepped amber-stone vault in Dinosaur Era hiding era fossils, DNA & Boss Locator Map."""
    cells = {}
    for x in range(13):
        for z in range(13):
            for y in range(1, 8):
                cells[(x, y, z)] = ("minecraft:air", None, None)
            edge = x in (0, 12) or z in (0, 12)
            floor_b = "minecraft:chiseled_polished_blackstone" if edge else (
                "minecraft:gilded_blackstone" if (x in (5, 7) and z in (5, 7)) else "minecraft:polished_blackstone_bricks"
            )
            cells[(x, 0, z)] = (floor_b, None, None)
            if (x in (1, 11) and z in (1, 11)) or (x in (1, 11) and z in (5, 7)):
                for y in range(1, 7):
                    cells[(x, y, z)] = ("minecraft:obsidian" if y in (1, 6) else "minecraft:polished_blackstone_bricks", None, None)
            elif edge and not (5 <= x <= 7 and z == 12):
                for y in range(1, 5):
                    cells[(x, y, z)] = ("minecraft:cracked_polished_blackstone_bricks" if (x + y + z) % 4 == 0 else "minecraft:polished_blackstone_bricks", None, None)
            if 2 <= x <= 10 and 2 <= z <= 10:
                cells[(x, 7, z)] = ("minecraft:gilded_blackstone" if (x in (4, 8) or z in (4, 8)) else "minecraft:polished_blackstone_bricks", None, None)
    cells[(6, 1, 2)] = ("minecraft:lantern", {"hanging": "false", "waterlogged": "false"}, None)
    cells[(6, 6, 6)] = ("minecraft:shroomlight", None, None)
    cells[(6, 1, 6)] = (rid("dna_analyzer"), {"facing": "south"}, None)
    cells[(5, 1, 5)] = ("minecraft:chest", {"facing": "south", "type": "single", "waterlogged": "false"}, {"id": "minecraft:chest", "LootTable": rid("chests/mesozoic_dna_vault")})
    cells[(7, 1, 5)] = ("minecraft:chest", {"facing": "south", "type": "single", "waterlogged": "false"}, {"id": "minecraft:chest", "LootTable": rid("chests/mesozoic_dna_vault")})
    return _save_template("mesozoic_dna_vault", cells)


def build_glacial_dna_outpost() -> dict:
    """Frost-insulated cryo outpost in Ice Age Era with Ice Age DNA, relics & Boss Locator Map."""
    cells = {}
    for x in range(13):
        for z in range(13):
            for y in range(1, 8):
                cells[(x, y, z)] = ("minecraft:air", None, None)
            edge = x in (0, 12) or z in (0, 12)
            floor_b = "minecraft:packed_ice" if edge else (
                "minecraft:blue_ice" if (x in (5, 7) and z in (5, 7)) else "minecraft:quartz_bricks"
            )
            cells[(x, 0, z)] = (floor_b, None, None)
            if x in (1, 11) and z in (1, 11):
                for y in range(1, 7):
                    cells[(x, y, z)] = ("minecraft:spruce_log", {"axis": "y"}, None)
            elif edge and not (5 <= x <= 7 and z == 12):
                for y in range(1, 5):
                    cells[(x, y, z)] = ("minecraft:snow_block" if y >= 3 else "minecraft:stone_bricks", None, None)
            if 2 <= x <= 10 and 2 <= z <= 10:
                cells[(x, 7, z)] = ("minecraft:packed_ice" if (x + z) % 3 == 0 else "minecraft:quartz_slab", {"type": "bottom", "waterlogged": "false"}, None)
    cells[(6, 6, 6)] = ("minecraft:sea_lantern", None, None)
    cells[(4, 1, 2)] = ("minecraft:soul_lantern", {"hanging": "false", "waterlogged": "false"}, None)
    cells[(8, 1, 2)] = ("minecraft:soul_lantern", {"hanging": "false", "waterlogged": "false"}, None)
    cells[(6, 1, 6)] = (rid("archaeology_analyzer"), {"facing": "south"}, None)
    cells[(5, 1, 5)] = ("minecraft:chest", {"facing": "south", "type": "single", "waterlogged": "false"}, {"id": "minecraft:chest", "LootTable": rid("chests/glacial_dna_outpost")})
    cells[(7, 1, 5)] = ("minecraft:chest", {"facing": "south", "type": "single", "waterlogged": "false"}, {"id": "minecraft:chest", "LootTable": rid("chests/glacial_dna_outpost")})
    return _save_template("glacial_dna_outpost", cells)


def write_new_5_preview_sheet(built: dict, out_path: str):
    cols, rows = 3, 2
    cw, ch = 430, 310
    pad, top_h = 24, 74
    W, H = pad * 2 + cols * cw, pad * 2 + top_h + rows * ch
    sheet = Image.new("RGBA", (W, H), (14, 18, 26, 255))
    d = ImageDraw.Draw(sheet)

    ft = ImageFont.truetype("C:/Windows/Fonts/segoeuib.ttf", 22) if Path("C:/Windows/Fonts/segoeuib.ttf").exists() else ImageFont.load_default()
    fh = ImageFont.truetype("C:/Windows/Fonts/segoeuib.ttf", 14) if Path("C:/Windows/Fonts/segoeuib.ttf").exists() else ImageFont.load_default()
    fs = ImageFont.truetype("C:/Windows/Fonts/segoeui.ttf", 11) if Path("C:/Windows/Fonts/segoeui.ttf").exists() else ImageFont.load_default()

    d.text((pad, pad), "DINOWORLD — 5 CÔNG TRÌNH & DI TÍCH TIỀN SỬ BỔ SUNG (TỔNG 9 DI TÍCH + 2 ĐẤU TRƯỜNG)", font=ft, fill=(242, 246, 255, 255))
    d.text((pad, pad + 32), "Ảnh dựng 3D Isometric trực tiếp từ cấu trúc .nbt: Băng Hà · Đáy Biển · Rừng Rậm · Vòm Bay · Cổng Kỷ Jura", font=fs, fill=(154, 174, 198, 255))

    cards = [
        ("Hang Khai Quật Băng Hà", f"{'×'.join(map(str, built['frozen_mammoth_cavern']['size']))} · Ma Mút & ngà khổng lồ đóng băng + cầu gỗ", built["frozen_mammoth_cavern"]),
        ("Trạm Nghiên Cứu Đáy Biển", f"{'×'.join(map(str, built['sunken_marine_lab']['size']))} · Vòm kính khô + đường ống + tảo & xương biển", built["sunken_marine_lab"]),
        ("Đền Hổ Phách Cổ Đại", f"{'×'.join(map(str, built['ancient_amber_ziggurat']['size']))} · Kim tự tháp Maya + thác nước + khối Hổ phách", built["ancient_amber_ziggurat"]),
        ("Nhà Kính Vòm Bay Đổ Nát", f"{'×'.join(map(str, built['ruined_aviary_biodome']['size']))} · Vòm kính vỡ + Thủy sam cổ xuyên mái", built["ruined_aviary_biodome"]),
        ("Cổng Kỷ Jura & Tháp Kiểm Lâm", f"{'×'.join(map(str, built['jurassic_gate_outpost']['size']))} · Cổng 4 chậu lửa + tháp canh chéo chữ X", built["jurassic_gate_outpost"]),
    ]
    for idx, (title, subtitle, obj) in enumerate(cards):
        r, c = divmod(idx, cols)
        x0, y0 = pad + c * cw, pad + top_h + r * ch
        d.rounded_rectangle((x0 + 6, y0 + 6, x0 + cw - 6, y0 + ch - 6), radius=10, fill=(22, 28, 38, 255), outline=(64, 78, 98, 255), width=2)
        d.text((x0 + 16, y0 + 14), f"{idx + 1}. {title}", font=fh, fill=(135, 232, 224, 255))
        d.text((x0 + 16, y0 + 34), subtitle, font=fs, fill=(178, 194, 214, 255))
        iso = _render_iso_voxels(obj, cw - 32, ch - 68)
        sheet.alpha_composite(iso, (x0 + 16, y0 + 54))

    # 6th card: clean Biome & Rewards summary card
    x0, y0 = pad + 2 * cw, pad + top_h + ch
    d.rounded_rectangle((x0 + 6, y0 + 6, x0 + cw - 6, y0 + ch - 6), radius=10, fill=(22, 28, 38, 255), outline=(64, 78, 98, 255), width=2)
    d.text((x0 + 18, y0 + 18), "TỔNG HỢP 9 DI TÍCH & RƯƠNG KHO BÁU", font=fh, fill=(255, 214, 98, 255))
    notes = [
        "1. Băng Hà: Quần xã Tuyết & Thung lũng Băng",
        "   Loot: Di vật băng, Thịt đông lạnh, Xương băng",
        "2. Đáy Biển: Đại dương (OCEAN_FLOOR_WG · không ngập)",
        "   Loot: DNA quái biển, Yên cưỡi, Tim đại dương",
        "3. Đền Hổ Phách: Rừng rậm, Đầm lầy & Rừng Dương xỉ",
        "   Loot: Di vật hổ phách, Mồi hổ phách, Thuốc lớn",
        "4. Vòm Bay: Rừng rậm, Rừng tre & Dương xỉ",
        "   Loot: DNA loài bay, Thuốc thu nhỏ, Yên cưỡi",
        "5. Cổng Jura: Đồng bằng, Thảo nguyên & Tuế cổ",
        "   Loot: Sổ khảo sát, Súng mê, Đạn mê, Yên cưỡi",
        "→ Dùng Bản đồ thám hiểm cổ để định vị cả 9!",
    ]
    for i, line in enumerate(notes):
        col = (148, 240, 178, 255) if i == len(notes) - 1 else ((195, 225, 248, 255) if line[0].isdigit() else (164, 178, 198, 255))
        d.text((x0 + 18, y0 + 52 + i * 21), line, font=fs, fill=col)

    out = Path(out_path)
    out.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(out)
    print(f"Saved 5-new-structure preview to {out} ({sheet.size[0]}x{sheet.size[1]})")


def generate(preview_path: str | None = None, new_preview_path: str | None = None):
    builders = {
        "abandoned_research_station": build_abandoned_research_station,
        "fossil_excavation_ruins": build_fossil_excavation_ruins,
        "prehistoric_volcano": build_prehistoric_volcano,
        "meteor_impact_crater": build_meteor_impact_crater,
        "frozen_mammoth_cavern": build_frozen_mammoth_cavern,
        "sunken_marine_lab": build_sunken_marine_lab,
        "ancient_amber_ziggurat": build_ancient_amber_ziggurat,
        "ruined_aviary_biodome": build_ruined_aviary_biodome,
        "jurassic_gate_outpost": build_jurassic_gate_outpost,
        "mesozoic_dna_vault": build_mesozoic_dna_vault,
        "glacial_dna_outpost": build_glacial_dna_outpost,
        "prehistoric_sanctuary_island": build_prehistoric_sanctuary_island,
        "prehistoric_lost_valley": build_prehistoric_lost_valley,
        "glacial_sanctuary_island": build_glacial_sanctuary_island,
    }
    biome_sets = {
        "abandoned_research_station": ["minecraft:plains", "minecraft:savanna", "minecraft:forest", "minecraft:jungle", "minecraft:bamboo_jungle"],
        "fossil_excavation_ruins": ["minecraft:plains", "minecraft:savanna", "minecraft:badlands", "minecraft:desert", "minecraft:windswept_savanna"],
        "prehistoric_volcano": ["minecraft:badlands", "minecraft:stony_peaks", "minecraft:windswept_hills", "minecraft:savanna_plateau"],
        "meteor_impact_crater": ["minecraft:plains", "minecraft:savanna", "minecraft:badlands", "minecraft:stony_peaks", "minecraft:desert"],
        "frozen_mammoth_cavern": ["minecraft:snowy_plains", "minecraft:snowy_taiga", "minecraft:ice_spikes", "minecraft:frozen_peaks", "minecraft:grove"],
        "sunken_marine_lab": ["minecraft:ocean", "minecraft:deep_ocean", "minecraft:warm_ocean", "minecraft:lukewarm_ocean", "minecraft:deep_cold_ocean"],
        "ancient_amber_ziggurat": ["minecraft:jungle", "minecraft:sparse_jungle", "minecraft:swamp", "minecraft:mangrove_swamp"],
        "ruined_aviary_biodome": ["minecraft:jungle", "minecraft:bamboo_jungle", "minecraft:sparse_jungle", "minecraft:forest"],
        "jurassic_gate_outpost": ["minecraft:plains", "minecraft:savanna", "minecraft:sparse_jungle", "minecraft:savanna_plateau"],
        "mesozoic_dna_vault": [rid("fern_forest"), rid("cycad_lowlands"), rid("paleo_marsh")],
        "glacial_dna_outpost": [rid("mammoth_steppe"), rid("glacial_taiga"), rid("ice_valley")],
        "prehistoric_sanctuary_island": ["minecraft:ocean", "minecraft:warm_ocean", "minecraft:lukewarm_ocean", "minecraft:deep_ocean"],
        "prehistoric_lost_valley": ["minecraft:plains", "minecraft:savanna", "minecraft:forest", "minecraft:jungle"],
        "glacial_sanctuary_island": ["minecraft:cold_ocean", "minecraft:frozen_ocean", "minecraft:deep_cold_ocean", "minecraft:snowy_plains"],
    }
    # (spacing, terrain_adaptation, start_y, heightmap, liquid_settings)
    configs = {
        "abandoned_research_station": (34, "beard_thin", 0, "WORLD_SURFACE_WG", None),
        "fossil_excavation_ruins": (28, "none", -3, "WORLD_SURFACE_WG", None),
        "prehistoric_volcano": (75, "beard_thin", -2, "WORLD_SURFACE_WG", None),
        "meteor_impact_crater": (48, "none", -4, "WORLD_SURFACE_WG", None),
        "frozen_mammoth_cavern": (36, "beard_thin", -1, "WORLD_SURFACE_WG", None),
        "sunken_marine_lab": (42, "beard_thin", -1, "OCEAN_FLOOR_WG", "ignore_waterlogging"),
        "ancient_amber_ziggurat": (38, "beard_thin", -1, "WORLD_SURFACE_WG", None),
        "ruined_aviary_biodome": (40, "beard_thin", 0, "WORLD_SURFACE_WG", None),
        "jurassic_gate_outpost": (36, "beard_thin", 0, "WORLD_SURFACE_WG", None),
        "mesozoic_dna_vault": (24, "beard_thin", 0, "WORLD_SURFACE_WG", None),
        "glacial_dna_outpost": (24, "beard_thin", 0, "WORLD_SURFACE_WG", None),
        "prehistoric_sanctuary_island": (38, "beard_thin", -2, "WORLD_SURFACE_WG", None),
        "prehistoric_lost_valley": (42, "beard_thin", -2, "WORLD_SURFACE_WG", None),
        "glacial_sanctuary_island": (40, "beard_thin", -2, "WORLD_SURFACE_WG", None),
    }
    sanctuary_spawns = {
        "prehistoric_sanctuary_island": {
            "creature": {
                "bounding_box": "piece",
                "spawns": [
                    {"type": rid("triceratops"), "weight": 28, "minCount": 2, "maxCount": 4},
                    {"type": rid("velociraptor"), "weight": 26, "minCount": 2, "maxCount": 4},
                    {"type": rid("stegosaurus"), "weight": 24, "minCount": 2, "maxCount": 4},
                    {"type": rid("parasauralophus"), "weight": 24, "minCount": 2, "maxCount": 4},
                    {"type": rid("t_rex"), "weight": 20, "minCount": 1, "maxCount": 2},
                    {"type": rid("brachiosaurus"), "weight": 20, "minCount": 1, "maxCount": 3},
                    {"type": rid("pteranodon"), "weight": 22, "minCount": 2, "maxCount": 4},
                ],
            }
        },
        "prehistoric_lost_valley": {
            "creature": {
                "bounding_box": "piece",
                "spawns": [
                    {"type": rid("triceratops"), "weight": 28, "minCount": 2, "maxCount": 4},
                    {"type": rid("velociraptor"), "weight": 26, "minCount": 2, "maxCount": 4},
                    {"type": rid("stegosaurus"), "weight": 25, "minCount": 2, "maxCount": 4},
                    {"type": rid("parasauralophus"), "weight": 25, "minCount": 2, "maxCount": 4},
                    {"type": rid("ankylosaurus"), "weight": 24, "minCount": 2, "maxCount": 3},
                    {"type": rid("spinosaurus"), "weight": 20, "minCount": 1, "maxCount": 2},
                    {"type": rid("therizinosaurus"), "weight": 20, "minCount": 1, "maxCount": 2},
                ],
            }
        },
        "glacial_sanctuary_island": {
            "creature": {
                "bounding_box": "piece",
                "spawns": [
                    {"type": rid("woolly_mammoth"), "weight": 28, "minCount": 2, "maxCount": 4},
                    {"type": rid("smilodon"), "weight": 26, "minCount": 2, "maxCount": 4},
                    {"type": rid("dire_wolf"), "weight": 26, "minCount": 2, "maxCount": 4},
                    {"type": rid("woolly_rhinoceros"), "weight": 24, "minCount": 2, "maxCount": 3},
                    {"type": rid("dodo"), "weight": 30, "minCount": 3, "maxCount": 5},
                    {"type": rid("megaloceros"), "weight": 24, "minCount": 2, "maxCount": 4},
                ],
            }
        },
    }

    built = {}
    for i, name in enumerate(SITES):
        built[name] = builders[name]()
        spacing, adapt, sy, hmap, liq = configs[name]
        structure(name, name, biome_sets[name], spacing, 64621 + i, adapt, sy, hmap, liq, sanctuary_spawns.get(name))

    # Chest Loot Tables (all 14 sites + End City Time Machine)
    loot_tables = {
        "abandoned_research_station": ([("field_scanner_book", 2), ("t_rex_dna", 2), ("velociraptor_dna", 2), ("ancient_inscribed_stone", 6), ("ancient_map_fragment", 5), ("mutagen_dna", 5), ("growth_serum", 1), ("dino_saddle", 1)], 5),
        "fossil_excavation_ruins": ([("mesozoic_fossil", 10), ("mutagen_dna", 6), ("mesozoic_relic", 3), ("ancient_map_fragment", 4), ("prehistoric_plant_fossil", 4), ("basic_taming_treat", 2)], 5),
        "prehistoric_volcano": ([("mesozoic_relic", 4), ("ancient_inscribed_stone", 5), ("meteorite_rock", 4), ("amber_taming_treat", 3), ("minecraft:obsidian", 4), ("ancient_map_fragment", 3)], 4),
        "meteor_impact_crater": ([("meteorite_rock", 6), ("minecraft:ancient_debris", 1), ("mutagen_dna", 8), ("mesozoic_relic", 3), ("apex_tranq_dart", 2), ("ancient_map_fragment", 4)], 4),
        "frozen_mammoth_cavern": ([("glacial_relic", 4), ("frozen_meat", 6), ("ice_age_fossil", 7), ("woolly_mammoth_dna", 2), ("smilodon_dna", 2), ("glacial_taming_treat", 2), ("ancient_map_fragment", 4)], 5),
        "sunken_marine_lab": ([("mosasaurus_dna", 2), ("megalodon_dna", 2), ("plesiosaurus_dna", 2), ("dino_saddle", 2), ("apex_tranq_dart", 2), ("minecraft:heart_of_the_sea", 1), ("ancient_map_fragment", 3)], 5),
        "ancient_amber_ziggurat": ([("mesozoic_relic", 5), ("amber_taming_treat", 3), ("ancient_inscribed_stone", 5), ("growth_serum", 2), ("minecraft:raw_gold", 4), ("spinosaurus_dna", 2), ("ancient_map_fragment", 4)], 5),
        "ruined_aviary_biodome": ([("quetzalcoatlus_dna", 2), ("pteranodon_dna", 2), ("archaeopteryx_dna", 2), ("stunt_elixir", 2), ("dino_saddle", 1), ("metasequoia_sapling", 3), ("ancient_map_fragment", 3)], 5),
        "jurassic_gate_outpost": ([("field_scanner_book", 1), ("basic_tranq_rifle", 1), ("tranq_dart", 5), ("amber_taming_treat", 3), ("dino_saddle", 2), ("t_rex_dna", 1), ("ancient_map_fragment", 4)], 5),
        "mesozoic_dna_vault": ([("boss_locator_map", 5), ("mesozoic_relic", 4), ("mesozoic_fossil", 6), ("ancient_inscribed_stone", 5), ("mutagen_dna", 6), ("t_rex_dna", 2), ("spinosaurus_dna", 2), ("triceratops_dna", 2), ("velociraptor_dna", 2), ("amber_taming_treat", 2)], 6),
        "glacial_dna_outpost": ([("boss_locator_map", 5), ("glacial_relic", 4), ("ice_age_fossil", 6), ("frozen_meat", 5), ("ancient_inscribed_stone", 5), ("mutagen_dna", 6), ("woolly_mammoth_dna", 2), ("smilodon_dna", 2), ("dire_wolf_dna", 2), ("dodo_dna", 2), ("glacial_taming_treat", 2)], 6),
        "prehistoric_sanctuary_island": ([("araucaria_sapling", 3), ("metasequoia_sapling", 3), ("amber_taming_treat", 3), ("t_rex_dna", 2), ("triceratops_dna", 2), ("mesozoic_relic", 4), ("ancient_map_fragment", 4), ("dino_saddle", 1)], 6),
        "prehistoric_lost_valley": ([("ginkgo_sapling", 3), ("lepidodendron_sapling", 3), ("amber_taming_treat", 3), ("spinosaurus_dna", 2), ("therizinosaurus_dna", 2), ("mutagen_dna", 6), ("ancient_map_fragment", 4), ("growth_serum", 1)], 6),
        "glacial_sanctuary_island": ([("wollemia_sapling", 3), ("podocarpus_sapling", 3), ("glacial_taming_treat", 3), ("woolly_mammoth_dna", 2), ("smilodon_dna", 2), ("glacial_relic", 4), ("frozen_meat", 6), ("ancient_map_fragment", 4)], 6),
    }
    for sname, (entries, rolls) in loot_tables.items():
        write(DATA / f"loot_table/chests/{sname}.json", loot(entries, rolls, "chest"))

    for k, vals in [("expedition_ruins", [rid(n) for n in SITES]), ("expedition_end", ["minecraft:end_city"])]:
        write(DATA / f"tags/worldgen/structure/{k}.json", {"replace": False, "values": vals})
    write(OUT / "data/neoforge/loot_modifiers/global_loot_modifiers.json", {"replace": False, "entries": [rid("end_city_machine")]})
    write(
        DATA / "loot_modifiers/end_city_machine.json",
        {
            "type": "neoforge:add_table",
            "conditions": [{"condition": "neoforge:loot_table_id", "loot_table_id": "minecraft:chests/end_city_treasure"}],
            "table": rid("chests/time_machine"),
        },
    )
    write(DATA / "loot_table/chests/time_machine.json", loot([("time_machine", 1)], 1, "chest"))

    sizes = ", ".join(f"{k}={built[k]['size']}" for k in SITES)
    print(f"Generated {len(SITES)} redesigned .nbt structures & {len(loot_tables)} chest loot tables ({sizes}).")

    if preview_path:
        showcase = [
            ("Trạm nghiên cứu bỏ hoang", f"{'×'.join(map(str, built['abandoned_research_station']['size']))} · Vòm kính vỡ, ống thí nghiệm & tháp thu sóng", built["abandoned_research_station"]),
            ("Khu khai quật hóa thạch", f"{'×'.join(map(str, built['fossil_excavation_ruins']['size']))} · Hố tầng địa chất, bộ xương 3D & cần trục", built["fossil_excavation_ruins"]),
            ("Núi lửa tiền sử & Đền cổ", f"{'×'.join(map(str, built['prehistoric_volcano']['size']))} · 3 đỉnh lởm chởm, 3 dòng dung nham & đền cổ", built["prehistoric_volcano"]),
            ("Hố thiên thạch & Trạm quan sát", f"{'×'.join(map(str, built['meteor_impact_crater']['size']))} · Rãnh trượt xiên, lõi tinh thể tím & giàn gỗ", built["meteor_impact_crater"]),
            ("Đấu trường T. rex Bạo Chúa", "37×12×37 · Vòng cổ ngữ dung nham, 8 tháp lửa & cổng vòm", sample_boss_arena(False)),
            ("Thánh địa Ma Mút Kỷ Băng Hà", "37×13×37 · Sao băng phát sáng, ngà băng uốn & trụ đèn linh hồn", sample_boss_arena(True)),
        ]
        write_preview_sheet(showcase, preview_path, "DINOWORLD — 6 CÔNG TRÌNH CỐT LÕI (4 DI TÍCH TÁI THIẾT KẾ + 2 ĐẤU TRƯỜNG BOSS)", "Ảnh dựng 3D Isometric trực tiếp từ cấu trúc NBT & khối đấu trường thật trong game")

    if new_preview_path:
        write_new_5_preview_sheet(built, new_preview_path)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--preview", help="Optional path for original 6-structure preview PNG.")
    parser.add_argument("--new-preview", help="Optional path for 5-new-structure preview PNG.")
    args = parser.parse_args()
    generate(args.preview, args.new_preview)
