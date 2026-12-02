import json

with open(r"_reference\fossil-forge-1.20.1-9.3.4.0\assets\fossil\geo\entity\tyrannosaurus.geo.json") as f:
    geo = json.load(f)

bones = geo["minecraft:geometry"][0]["bones"]
print(f"Total bones: {len(bones)}")
for b in bones:
    cubes = b.get("cubes", [])
    print(f"Bone: {b['name']:20} parent={str(b.get('parent')):20} pivot={b.get('pivot')} rot={b.get('rotation')} cubes={len(cubes)}")
    for c in cubes:
        print(f"   origin={c.get('origin')}, size={c.get('size')}, uv={c.get('uv')}, mirror={c.get('mirror')}")
