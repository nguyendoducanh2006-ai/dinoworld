"""Validate the new realm resources and authored traversal route."""
import json
from collections import deque
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "src/generated/resources/data/dinoworld"


def verify():
    def read(p):
        return json.loads(p.read_bytes())

    dimension = DATA / "dimension/deep_dark_realm.json"
    assert dimension.exists(), "Deep Dark dimension is missing"
    d = read(dimension)
    assert d["type"] == "dinoworld:deep_dark_realm"
    t = read(DATA / "dimension_type/deep_dark_realm.json")
    assert t["has_ceiling"] and not t["has_skylight"] and not t["ultrawarm"]
    b = read(DATA / "worldgen/biome/sculk_hollows.json")
    assert not b["has_precipitation"] and all(not v for v in b["spawners"].values())
    recipe = read(DATA / "recipe/deep_dark_portal_key.json")
    counts = {}
    for row in recipe["pattern"]:
        for c in row:
            if c != " ":
                item = recipe["key"][c]["item"]
                counts[item] = counts.get(item, 0) + 1
    assert counts["dinoworld:tyrant_scarab"] == 2 and counts["dinoworld:mammoth_scarab"] == 2
    for boss, scarab in [("boss_tyrant_trex", "tyrant_scarab"), ("boss_alpha_mammoth", "mammoth_scarab")]:
        loot = read(DATA / f"loot_table/entities/{boss}.json")
        pool = loot["pools"][0]
        assert pool["rolls"] == 1 and pool["entries"] == [{"type": "minecraft:item", "name": "dinoworld:" + scarab}]

    from generate_sculk_architecture import BUILDERS, PLACEMENTS

    models = {name: fn() for name, fn in BUILDERS.items()}
    cells = {}
    for name, origin in PLACEMENTS:
        for p, value in models[name].cells.items():
            cells[tuple(p[i] + origin[i] for i in range(3))] = value[0]

    def walk(p):
        x, y, z = p
        floor_blk = cells.get((x, y - 1, z), "minecraft:air")
        return (
            floor_blk not in ("minecraft:air", "dinoworld:deep_dark_gate", "minecraft:soul_fire")
            and cells.get(p) == "minecraft:air"
            and cells.get((x, y + 1, z)) == "minecraft:air"
        )

    layout = read(ROOT / "src/main/resources/dinoworld/deep_dark_realm.json")
    start = tuple(layout["entry"])
    target = tuple(layout["arenaCenter"])
    assert walk(start) and walk(target), f"Invalid entry/arena endpoint walkability: {start}, {target}"

    todo = deque([start])
    seen = {start}
    while todo:
        x, y, z = todo.popleft()
        for dx, dz in [(1, 0), (-1, 0), (0, 1), (0, -1)]:
            for dy in (0, 1, -1):
                p = (x + dx, y + dy, z + dz)
                if p not in seen and walk(p):
                    seen.add(p)
                    todo.append(p)
                    break

    assert target in seen, "Broken arrival-to-arena path"
    assert (-47, 65, 1) in seen and (47, 65, 1) in seen, "Side ruins disconnected"
    arena = models["sculk_final_arena"].cells
    assert all(arena[x, y, z][0] == "minecraft:air" for x in range(25, 52) for z in range(25, 52) for y in range(17, 30)), (
        "Combat space obstructed"
    )
    assert all("spawner" not in value[0] for m in models.values() for value in m.cells.values())
    print(f"PASS dimension/recipe/drop data; {len(BUILDERS)} templates; connected court/bridge/arena/side ruins; clear 27x27 combat square; no boss spawners")


if __name__ == "__main__":
    verify()
