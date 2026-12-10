"""Nether and End multi-story ancient structures."""
import math


def build_nether_graveyard(r):
    """Nether Soul Graveyard: colossal bone ribcage nave flanked by 2 crypt towers & upper bone skybridge."""
    w, d = r.width, r.depth
    cx, cz = w // 2, d // 2
    r.floor(2, 2, w - 3, d - 3, y=2, clear_h=24)

    # Sunken Soul Soil fields & Nether Brick processional causeway
    r.box(10, 2, 10, w - 11, 2, d - 11, "soul_soil")
    r.box(cx - 2, 2, 4, cx + 2, 2, d - 5, "nether_bricks")
    r.box(6, 2, cz - 2, w - 7, 2, cz + 2, "polished_blackstone_bricks")

    # Twin 3-story Nether Brick Crypt Towers (West & East) linked by upper bone bridge
    r.tiered_tower(5, cz - 7, 11, 13, y0=3, stories=3, floor_h=7, crown="needle")
    r.tiered_tower(w - 16, cz - 7, 11, 13, y0=3, stories=3, floor_h=7, crown="needle")
    r.skybridge(16, cz - 1, w - 16, cz - 1, y=11, width=5)
    r.stair_flight(10, 3, cz + 8, 9, width=3, axis="z", direction=-1)
    r.stair_flight(w - 11, 3, cz + 8, 9, width=3, axis="z", direction=-1)

    # Colossal curved Bone-Block Ribcage Cathedral Nave spanning North-South
    for z in range(10, d - 10, 5):
        for t in range(19):
            ang = math.pi * t / 18.0
            rx = int(round(math.cos(ang) * 14))
            ry = 3 + int(round(math.sin(ang) * 21))
            r.box(cx + rx - 1, ry, z, cx + rx + 1, ry + 1, z + 1, "bone_block")
    # Spinal ridge beam along the top of the ribcage
    r.box(cx - 1, 24, 9, cx + 1, 25, d - 10, "bone_block", {"axis": "z"})

    # Crypt guardians, soul lanterns, Archaeology Analyzer, traps & 3 reachable chests
    r.arch(cx - 5, 3, d - 6, 11, 11)
    r.arch(cx - 5, 3, 3, 11, 11)
    for x in (cx - 12, cx + 12):
        for z in (12, d - 13):
            r.box(x - 1, 3, z - 1, x + 1, 7, z + 1, "nether_bricks")
            r.lantern(x, 8, z)
    r.put(cx, 3, cz - 14, "dinoworld:archaeology_analyzer", {"facing": "south"})
    r.put(cx - 3, 3, cz + 12, "dinoworld:ancient_trap_plate")
    r.put(cx + 3, 3, cz + 12, "dinoworld:ancient_trap_plate")
    r.chest(10, 3, cz - 2)
    r.chest(w - 11, 3, cz - 2)
    r.chest(cx, 12, cz)


def build_nether_forge(r):
    """Nether Basalt Forge: dual soaring smelter stacks, molten lava channels & upper foundry bridge."""
    w, d = r.width, r.depth
    cx, cz = w // 2, d // 2
    r.floor(2, 2, w - 3, d - 3, y=2, clear_h=24)

    # Basalt & Obsidian Crucible Foundry terrace + molten lava channels
    r.box(8, 2, 8, w - 9, 2, d - 9, "basalt")
    r.box(cx - 4, 2, 10, cx + 4, 2, d - 11, "polished_blackstone_bricks")
    for side in (-8, 8):
        r.box(cx + side - 1, 2, 12, cx + side + 1, 2, d - 13, "lava")
        r.box(cx + side - 2, 2, 11, cx + side + 2, 2, 11, "gilded_blackstone")
        r.box(cx + side - 2, 2, d - 12, cx + side + 2, 2, d - 12, "gilded_blackstone")

    # Twin Tall Smelter Chimneys (North corners rising to y~46) + Central Forge Hall
    r.tiered_tower(6, 6, 11, 11, y0=3, stories=3, floor_h=8, crown="battlement")
    r.tiered_tower(w - 17, 6, 11, 11, y0=3, stories=3, floor_h=8, crown="battlement")
    # Glowing magma cores inside the smelter stacks
    for px in (11, w - 12):
        r.box(px - 1, 3, 11, px + 1, 12, 11, "magma_block")
    # Elevated 2nd-story Forge Gantry connecting both smokestacks + broad access stairs
    r.skybridge(16, 12, w - 16, 12, y=11, width=5)
    r.tiered_temple(cx - 10, cz - 2, 21, 18, y0=3, stories=2, story_h=7, crown="battlement", stairs_side="south")
    r.stair_flight(14, 3, 22, 9, width=3, axis="z", direction=-1)
    r.stair_flight(w - 15, 3, 22, 9, width=3, axis="z", direction=-1)

    r.arch(cx - 5, 3, d - 6, 11, 11)
    r.put(cx, 3, cz + 2, "dinoworld:dna_analyzer", {"facing": "south"})
    r.put(cx - 3, 3, d - 10, "dinoworld:ancient_trap_plate")
    r.put(cx + 3, 3, d - 10, "dinoworld:ancient_trap_plate")
    r.chest(11, 3, 19)
    r.chest(w - 12, 3, 19)
    r.chest(cx, 12, 12)


def build_end_observatory(r):
    """End Chrono Observatory: 3-tier octagonal End-stone & Purpur sanctum, 4 obelisk spires & ribbed sky dome."""
    w, d = r.width, r.depth
    cx, cz = w // 2, d // 2

    # Octagonal tapered foundation platform (looks like an ancient End citadel island)
    for x in range(w):
        for z in range(d):
            dist = max(abs(x - cx), abs(z - cz), int(round((abs(x - cx) + abs(z - cz)) * 0.72)))
            if dist <= 30:
                bot = 0 if dist <= 22 else (dist - 22) // 3
                r.box(x, bot, z, x, 2, z, "purpur_block" if dist in (29, 30) else None)
                if dist <= 26 and (x % 8 == 0 or z % 8 == 0):
                    r.put(x, 2, z, "purpur_pillar")
    r.clear(4, 3, 4, w - 5, 22, d - 5)

    # 4 Tall Corner End Obelisk Spires
    for ox, oz in ((10, 10), (w - 19, 10), (10, d - 19), (w - 19, d - 19)):
        r.tiered_tower(ox, oz, 9, 9, y0=3, stories=3, floor_h=7, crown="needle")

    # Central Open Arched Colonnade + Ribbed Astral Dome (y=3..46)
    r.tiered_tower(cx - 10, cz - 10, 21, 21, y0=3, stories=2, floor_h=8, crown="dome")
    # Open 4 cardinal archways into Ground Rotunda
    for h in range(3, 10):
        r.clear(cx - 3, h, cz - 12, cx + 3, h, cz + 12)
        r.clear(cx - 12, h, cz - 3, cx + 12, h, cz + 3)

    # Accessible Balcony Ring connecting Story 2 with South grand stair landing at z=d-15 (49)
    r.box(cx - 6, 11, cz + 10, cx + 6, 11, d - 15, "purpur_block")
    r.clear(cx - 6, 12, cz + 10, cx + 6, 18, d - 15)
    r.stair_flight(cx, 3, d - 7, 9, width=5, axis="z", direction=-1)
    r.skybridge(19, 14, w - 19, 14, y=11, width=3)

    # Central Time Conduit + Hybrid Splicing Chamber (proper 2-block state) + Paleontologist Desk
    r.box(cx - 2, 2, cz - 2, cx + 2, 2, cz + 2, "amethyst_block")
    r.put(cx, 3, cz, "dinoworld:hybrid_splicing_chamber", {"facing": "south", "half": "lower"})
    r.put(cx, 4, cz, "dinoworld:hybrid_splicing_chamber", {"facing": "south", "half": "upper"})
    r.put(cx - 5, 3, cz - 4, "dinoworld:paleontologist_desk", {"facing": "south"})

    # 4 Reachable Rare End Vault Chests
    r.chest(14, 3, cz)
    r.chest(w - 15, 3, cz)
    r.chest(cx, 3, 15)
    r.chest(cx, 12, cz + 12)
