"""Underground Sculk & Deep Dark multi-story ancient structures."""


def build_deep_dark_sanctum(r):
    """Subterranean Deep Dark Fossil Sanctum: open-ribbed deepslate cavern hall, gray wool paths & fossil pit."""
    w, d = r.width, r.depth
    cx, cz = w // 2, d // 2
    r.floor(2, 2, w - 3, d - 3, y=2, clear_h=24)

    # Open arched perimeter colonnade piers & overhead stone vault ribs (blends naturally into Deep Dark caves)
    for x in range(4, w - 3, 8):
        for z in (4, d - 5):
            r.column(x, 3, z, 15, broken=(x == 20 and z == 4))
            r.lantern(x, 4, z + (1 if z == 4 else -1))
    for z in range(12, d - 11, 8):
        for x in (4, w - 5):
            r.column(x, 3, z, 15, broken=(z == 28 and x == 4))
            r.lantern(x + (1 if x == 4 else -1), 4, z)

    # Ribbed stone arch rafters & central sculk oculus canopy (y=19..27)
    for x in range(4, w - 3, 8):
        r.box(x - 1, 19, 4, x + 1, 20, d - 5, "deepslate_bricks")
    for z in range(4, d - 3, 8):
        r.box(4, 19, z - 1, w - 5, 20, z + 1, "deepslate_bricks")
    r.tiered_tower(cx - 5, cz - 5, 11, 11, y0=19, stories=1, floor_h=4, crown="dome")
    r.put(cx, 20, cz, "sculk_catalyst")

    # Cardinal Ancient Gates into the sanctum
    r.arch(cx - 5, 3, d - 6, 11, 11)
    r.arch(cx - 5, 3, 3, 11, 11)
    r.arch(3, 3, cz - 5, 11, 11, axis="z")
    r.arch(w - 5, 3, cz - 5, 11, 11, axis="z")

    # Vibration-dampening gray_wool walkways circling the sunken fossil pit
    for x in range(8, w - 8):
        for z in (12, d - 13):
            r.put(x, 2, z, "gray_wool")
    for z in range(12, d - 12):
        for x in (10, w - 11):
            r.put(x, 2, z, "gray_wool")

    # Central sunken fossil pit & sculk growth
    r.clear(cx - 7, 2, cz - 7, cx + 7, 2, cz + 7)
    r.box(cx - 7, 1, cz - 7, cx + 7, 1, cz + 7, "sculk")
    for x in range(cx - 5, cx + 6):
        r.put(x, 2, cz, "bone_block", {"axis": "x"})
        if x % 3 == 0:
            for sign in (-1, 1):
                r.put(x, 2, cz + sign * 2, "bone_block", {"axis": "z"})
                r.put(x, 3, cz + sign * 3, "bone_block", {"axis": "z"})
    r.put(cx - 6, 2, cz - 5, "dinoworld:mesozoic_fossil_ore")
    r.put(cx + 6, 2, cz + 5, "dinoworld:ice_age_fossil_ore")
    r.put(cx, 2, cz - 6, "sculk_catalyst")

    # Story 2 North Observation Gallery overlooking the fossil pit
    r.box(14, 10, 8, w - 15, 10, 17, "polished_deepslate")
    r.clear(14, 11, 8, w - 15, 17, 17)
    for x in range(14, w - 14, 4):
        r.put(x, 11, 17, "deepslate_tile_wall")
        r.lantern(x, 12, 17)
    r.stair_flight(16, 3, 24, 8, width=3, axis="z", direction=-1)
    r.stair_flight(w - 17, 3, 24, 8, width=3, axis="z", direction=-1)

    r.put(cx, 3, cz - 10, "dinoworld:dna_analyzer", {"facing": "south"})
    r.put(cx - 4, 3, cz + 11, "dinoworld:ancient_trap_plate")
    r.put(cx + 4, 3, cz + 11, "dinoworld:ancient_trap_plate")
    r.chest(14, 3, 20)
    r.chest(w - 15, 3, 20)
    r.chest(cx, 11, 12)


def build_ancient_city_vault(r):
    """Ancient City Hybrid Vault: towering reinforced_deepslate monument, 2-tier wool cloisters & skybridge."""
    w, d = r.width, r.depth
    cx, cz = w // 2, d // 2
    r.floor(2, 2, w - 3, d - 3, y=2, clear_h=24)

    # Terraced deepslate plaza & blue/cyan wool dampened causeways
    for z in range(5, d - 4):
        for x in (cx - 1, cx, cx + 1):
            r.put(x, 2, z, "cyan_wool" if x == cx else "blue_wool")
    for x in range(5, w - 4):
        for z in (cz - 1, cz, cz + 1):
            r.put(x, 2, z, "cyan_wool" if z == cz else "blue_wool")

    # Sculpted 2-Story Ancient City Flanking Bastion Wings (instead of outer solid cube!)
    r.tiered_tower(5, 8, 12, 14, y0=3, stories=3, floor_h=7, crown="needle")
    r.tiered_tower(w - 17, 8, 12, 14, y0=3, stories=3, floor_h=7, crown="needle")
    r.tiered_tower(5, d - 22, 12, 14, y0=3, stories=2, floor_h=7, crown="battlement")
    r.tiered_tower(w - 17, d - 22, 12, 14, y0=3, stories=2, floor_h=7, crown="battlement")

    # Elevated Upper Gallery Cloisters connecting North & South bastions
    for sx in (7, w - 14):
        r.box(sx, 10, 21, sx + 6, 10, d - 22, "deepslate_bricks")
        r.clear(sx + 1, 11, 21, sx + 5, 16, d - 22)
        for z in range(23, d - 22, 6):
            r.put(sx, 11, z, "deepslate_tile_wall")
            r.put(sx + 6, 11, z, "deepslate_tile_wall")
            r.lantern(sx + 3, 12, z)
    r.skybridge(14, 42, w - 14, 42, y=10, width=5)
    r.stair_flight(11, 3, d - 9, 8, width=3, axis="z", direction=-1)
    r.stair_flight(w - 12, 3, d - 9, 8, width=3, axis="z", direction=-1)

    # Iconic Monumental Central Reinforced Deepslate Frame + Upper Sculk Spire (z=20..24)
    for y in range(3, 21):
        for x in range(cx - 11, cx + 12):
            if y >= 18 or x <= cx - 8 or x >= cx + 8:
                r.box(x, y, 20, x, y, 23, "reinforced_deepslate")
    # Crenellated spire crown atop the reinforced deepslate gate (y=21..39)
    r._crown_cap(cx - 9, 19, cx + 9, 24, 21, crown="needle")
    r.box(cx - 13, 3, 19, cx - 12, 9, 24, "sculk")
    r.box(cx + 12, 3, 19, cx + 13, 9, 24, "sculk")
    r.put(cx - 12, 10, 21, "sculk_catalyst")
    r.put(cx + 12, 10, 21, "sculk_catalyst")
    r.box(cx - 4, 2, 19, cx + 4, 2, 24, "amethyst_block")

    # Twin-block Hybrid Splicing Chamber framed inside the reinforced gate
    r.put(cx, 3, 21, "dinoworld:hybrid_splicing_chamber", {"facing": "south", "half": "lower"})
    r.put(cx, 4, 21, "dinoworld:hybrid_splicing_chamber", {"facing": "south", "half": "upper"})

    # Guarding ancient traps & 4 reachable rare loot chests
    r.put(cx - 3, 3, 26, "dinoworld:ancient_trap_plate")
    r.put(cx + 3, 3, 26, "dinoworld:ancient_trap_plate")
    r.put(cx, 3, 36, "dinoworld:ancient_trap_plate")
    r.chest(11, 3, 15)
    r.chest(w - 12, 3, 15)
    r.chest(cx, 3, 14)
    r.chest(cx, 11, 42)
