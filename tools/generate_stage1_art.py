"""Build DinoWorld's original box rigs, animation clips and palette textures (Python 3)."""
import json
import math
import struct
import zlib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / "src/main/resources/assets/dinoworld"


def write_json(path, data):
    target = ASSETS / path
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")


def box(origin, size, uv=(0, 0), tilt=0):
    cube = {"origin": origin, "size": size, "uv": list(uv)}
    if tilt:
        cube.update(pivot=[origin[i] + size[i] / 2 for i in range(3)], rotation=[tilt, 0, 0])
    return cube


def bone(name, parent, pivot, *cubes):
    data = {"name": name, "pivot": pivot}
    if parent:
        data["parent"] = parent
    if cubes:
        data["cubes"] = list(cubes)
    return data


def rig(horned):
    bones = [bone("root", None, [0, 0, 0])]
    if horned:
        bones += [
            bone("body", "root", [0, 13, 0], box([-8, 9, -9], [16, 12, 22])),
            bone("tail", "body", [0, 14, 13], box([-3, 12, 12], [6, 5, 14], (0, 32), 8)),
            bone("head", "body", [0, 16, -8], box([-6, 10, -20], [12, 9, 13], (0, 32)),
                 box([-9, 13, -12], [18, 13, 3], (0, 66), -12),
                 box([-2, 15, -23], [4, 5, 3], (96, 84), -25),
                 box([-6, 17, -22], [3, 3, 11], (95, 85), -22),
                 box([3, 17, -22], [3, 3, 11], (95, 85), -22),
                 box([-4, 10, -23], [8, 4, 4], (85, 84))),
        ]
        legs = [("back", 8), ("front", -6)]
        for suffix, z in legs:
            for side, x in [("left", 4), ("right", -8)]:
                bones.append(bone(side + "_" + suffix, "body", [x + 2, 12, z],
                                  box([x, 0, z - 2], [4, 12, 5], (32, 33))))
        eye = [6, 16, -17]
    else:
        bones += [
            bone("body", "root", [0, 15, 0], box([-5, 12, -7], [10, 10, 18])),
            bone("tail", "body", [0, 16, 10], box([-3, 14, 9], [6, 5, 16], (0, 32)),
                 box([-1.5, 15, 24], [3, 3, 10], (20, 35))),
            bone("head", "body", [0, 20, -5], box([-3, 17, -12], [6, 8, 8], (32, 32)),
                 box([-4, 20, -21], [8, 7, 11], (0, 48)),
                 box([-3, 20, -25], [6, 4, 5], (33, 54))),
            bone("jaw", "head", [0, 20, -14], box([-3, 18, -24], [6, 2, 11], (15, 70))),
            bone("plumes", "head", [0, 25, -14],
                 box([-2, 25, -16], [1, 5, 5], (10, 66), -24),
                 box([1, 25, -15], [1, 4, 6], (10, 66), -24)),
        ]
        for side, x in [("left", 2), ("right", -6)]:
            bones.append(bone(side + "_back", "body", [x + 2, 15, 4],
                              box([x, 6, 1], [4, 10, 6], (45, 35)),
                              box([x, 1, 3], [3, 6, 3], (40, 32)),
                              box([x, 0, -2], [3, 2, 8], (15, 75))))
            bones.append(bone(side + "_front", "body", [x + 2, 17, -5],
                              box([x, 12, -7], [2, 5, 3], (20, 36)),
                              box([x, 11, -10], [2, 2, 5], (20, 36))))
        eye = [4, 24, -18]
    head = next(b for b in bones if b["name"] == "head")
    x, y, z = eye
    for side in [-1, 1]:
        head["cubes"].append(box([side * x - 0.3, y, z], [0.6, 1.4, 1.8], (112, 110)))
    return bones


def clips(horned):
    animations = {}
    for name, duration, angle in [("walk", 1.0, 22), ("run", 0.6, 34)]:
        motion = {}
        for leg, sign in [("left_back", 1), ("right_back", -1), ("left_front", -1), ("right_front", 1)]:
            swing = angle * sign * (0.45 if not horned and leg.endswith("front") else 1)
            motion[leg] = {"rotation": {"0.0": [swing, 0, 0], str(duration / 2): [-swing, 0, 0],
                                        str(duration): [swing, 0, 0]}}
        motion["tail"] = {"rotation": {"0.0": [0, -6, 0], str(duration / 2): [0, 6, 0],
                                       str(duration): [0, -6, 0]}}
        animations[name] = {"loop": True, "animation_length": duration, "bones": motion}
    animations["idle"] = {"loop": True, "animation_length": 2, "bones": {
        "body": {"position": {"0.0": [0, 0, 0], "1.0": [0, 0.35, 0], "2.0": [0, 0, 0]}}}}
    attack = {"head": {"rotation": {"0.0": [0, 0, 0], "0.12": [18, 0, 0],
                                     "0.25": [-14, 0, 0], "0.5": [0, 0, 0]}}}
    if not horned:
        attack["jaw"] = {"rotation": {"0.0": [0, 0, 0], "0.15": [24, 0, 0], "0.28": [0, 0, 0]}}
    animations["attack"] = {"loop": False, "animation_length": 0.5, "bones": attack}
    return animations


def texture(species, palette):
    base, accent = (bytes.fromhex(palette[key]) for key in ("egg_base", "egg_spots"))
    raw = bytearray()
    for y in range(128):
        raw.append(0)
        for x in range(128):
            blend = 0.55 if (x + int(3 * math.sin(y / 5))) % 15 < 3 else 0.04
            if 64 <= y < 84:
                blend = 0.84
            if x >= 85 and 84 <= y < 110:
                pixel = (221, 204, 165)
            elif x >= 110 and y >= 110:
                pixel = (28, 23, 15)
            else:
                shade = ((x * 3 + y * 7) % 9) - 4
                pixel = [max(0, min(255, round(a * (1 - blend) + b * blend) + shade)) for a, b in zip(base, accent)]
            raw.extend(pixel)

    def chunk(tag, data):
        return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", zlib.crc32(tag + data))

    path = ASSETS / "textures/entity" / (species + ".png")
    path.parent.mkdir(parents=True, exist_ok=True)
    header = struct.pack(">2I5B", 128, 128, 8, 2, 0, 0, 0)
    path.write_bytes(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", header) + chunk(b"IDAT", zlib.compress(raw)) + chunk(b"IEND", b""))


if __name__ == "__main__":
    for name in ["theropod", "horned"]:
        description = {"identifier": "geometry.dinoworld." + name, "texture_width": 128, "texture_height": 128,
                       "visible_bounds_width": 6, "visible_bounds_height": 4, "visible_bounds_offset": [0, 1, 0]}
        write_json("geo/" + name + ".geo.json", {"format_version": "1.12.0", "minecraft:geometry": [
            {"description": description, "bones": rig(name == "horned")}]})
        write_json("animations/" + name + ".animation.json",
                   {"format_version": "1.8.0", "animations": clips(name == "horned")})
    for species_id, appearance in json.loads((ROOT / "catalog/implemented.json").read_text()).items():
        texture(species_id, appearance)
