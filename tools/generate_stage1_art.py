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


def eyes(cubes, x, y, z):
    for side in [-1, 1]:
        face = side * x
        cubes.append(box([face - 0.3, y, z], [0.6, 1.7, 2.3], (112, 105)))
        cubes.append(box([face + side * 0.27 - 0.18, y + 0.2, z + 0.5],
                         [0.36, 1.2, 0.9], (112, 116)))


def horned_rig():
    bones = [bone("root", None, [0, 0, 0]),
             bone("body", "root", [0, 13, 0],
                  box([-8, 8, -9], [16, 12, 21]),
                  box([-7, 18, -8], [14, 4, 16], (12, 12)),
                  box([-6.5, 10, 9], [13, 9, 7], (0, 33)),
                  box([-6, 7, -7], [12, 3, 15], (12, 68))),
             bone("tail", "body", [0, 14, 12],
                  box([-3.7, 12, 12], [7.4, 6, 8], (0, 35), 8),
                  box([-2.4, 11, 18], [4.8, 4, 8], (0, 37), 8),
                  box([-1.1, 10.8, 25], [2.2, 2, 5], (0, 40)))]
    head = [box([-5.5, 11, -20], [11, 9, 12], (0, 32)),
            box([-4, 10.4, -24], [8, 6, 8], (27, 36)),
            box([-3.3, 10.5, -25.5], [6.6, 3.6, 3.5], (80, 103)),
            box([-2.4, 10, -26.5], [4.8, 2.4, 2.1], (83, 103), -9),
            box([-5, 18, -14], [10, 9, 3.5], (16, 72), -16),
            box([-5, 26, -12], [10, 2, 3.2], (0, 74), -16)]
    for side in [-1, 1]:
        def across(center, width):
            return side * center - width / 2
        # Overlapping bands narrow at the crown and the cheeks of the frill.
        for center, width, y, height in [(5.6, 4.4, 15, 11), (8, 3, 17.5, 7.2), (9.5, 2, 19, 4.5)]:
            head.append(box([across(center, width), y, -14.2], [width, height, 3.8], (2, 68), -16))
        for center, y in [(4.9, 26.4), (7.3, 24.3), (9.1, 22.2)]:
            head.append(box([across(center, 1.6), y, -12.4], [1.6, 1.4, 1.7], (93, 88)))
        # Pivot all taper sections at the brow so their ends stay connected.
        x = side * 3.9
        for offset, width, length in [(0, 3.3, 4.8), (4.4, 2.7, 4.1), (8.1, 1.95, 3.5),
                                      (11.2, 1.2, 2.8), (13.6, 0.6, 1.5)]:
            cube = box([x - width / 2, 19.3 - width / 2, -17 - offset - length],
                       [width, width, length], (91, 85))
            cube.update(pivot=[x, 19.3, -17], rotation=[-17, 0, 0])
            head.append(cube)
    for y, width, height in [(15.2, 3.0, 2.3), (17.2, 2.2, 2.0), (18.9, 1.2, 1.7), (20.3, 0.6, 0.9)]:
        head.append(box([-width / 2, y, -23.4 - width / 2], [width, height, width], (93, 87)))
    eyes(head, 5.55, 16.3, -18.7)
    bones.append(bone("head", "body", [0, 16, -8], *head))
    for suffix, z in [("back", 8), ("front", -6)]:
        for side, mid in [("left", 5.8), ("right", -5.8)]:
            bones.append(bone(side + "_" + suffix, "body", [mid, 12, z],
                              box([mid - 2.5, 4.4, z - 2.6], [5, 10, 6], (34, 33)),
                              box([mid - 2, 0.7, z - 2.3], [4, 5, 4.5], (38, 43)),
                              box([mid - 2.4, 0, z - 3.4], [4.8, 2, 5.5], (12, 69))))
    return bones


def theropod_rig(feathered):
    width = 4.0 if feathered else 6.0
    bones = [bone("root", None, [0, 0, 0]),
             bone("body", "root", [0, 15, 0],
                  box([-width, 12, -8], [width * 2, 10, 19]),
                  box([-width + 0.6, 11, -7], [width * 2 - 1.2, 3, 12], (2, 68)),
                  box([-width + 1, 20, -5], [width * 2 - 2, 3, 13], (20, 15))),
             bone("tail", "body", [0, 16, 9],
                  box([-3.7, 14, 8], [7.4, 6.5, 10], (0, 33)),
                  box([-2.7, 15, 17], [5.4, 4.4, 11], (2, 34)),
                  box([-1.5, 15.8, 27], [3, 2.6, 10], (1, 40)),
                  box([-0.7, 16.3, 36], [1.4, 1.3, 5], (1, 43)))]
    head = [box([-3.1, 17.4, -13], [6.2, 7.6, 9], (30, 33), -15)]
    if feathered:
        head += [box([-3.4, 21, -19], [6.8, 5.5, 8], (0, 47)),
                 box([-2.4, 21, -25], [4.8, 3.7, 7], (29, 51)),
                 box([-2.1, 24.6, -15.3], [4.2, 2.1, 6], (10, 72), -15)]
        eyes(head, 3.42, 23.4, -17.2)
        jaw = box([-2.2, 19.5, -24], [4.4, 2.2, 10], (20, 67))
    else:
        head += [box([-5.2, 19.8, -22.4], [10.4, 9, 12], (0, 42)),
                 box([-4.1, 20.9, -28.5], [8.2, 6.3, 8.4], (31, 46)),
                 box([-3.5, 21.1, -30], [7, 4.6, 2.1], (27, 49))]
        for side in [-1, 1]:
            head.append(box([side * 4.7 - 1.25, 25.8, -20.8], [2.5, 2.8, 5], (5, 67), -9))
            for z in [-27, -24.5, -22]:
                head.append(box([side * 3.7 - 0.4, 19.9, z], [0.8, 1.5, 1], (95, 86)))
        eyes(head, 5.23, 24.5, -19.6)
        jaw = box([-4.05, 17.8, -28.7], [8.1, 3.1, 15.4], (11, 67))
    bones += [bone("head", "body", [0, 20, -6], *head),
              bone("jaw", "head", [0, 20, -13.5], jaw)]
    for side, sign in [("left", 1), ("right", -1)]:
        mid = sign * (3.3 if feathered else 4.3)
        foot = [box([mid - 2.1, 6, 1], [4.2, 10.6, 6.8], (42, 33), -12),
                box([mid - 1.4, 1.6, 3.2], [2.8, 6, 3], (42, 47), 13),
                box([mid - 1.6, 0, -2.8], [3.2, 2.1, 7.4], (16, 72))]
        for toe in [-1, 1]:
            foot.append(box([mid + toe - 0.45, 0, -4.1], [0.9, 1, 3.8], (86, 104)))
        if feathered:
            claw_x = mid - sign * 1.5
            foot += [box([claw_x - 0.7, 1, -4.2], [1.4, 3.3, 1.6], (86, 104), -22),
                     box([claw_x - 0.45, 3.2, -5.9], [0.9, 1.1, 2.7], (86, 104), 10)]
        bones.append(bone(side + "_back", "body", [mid, 15, 4], *foot))
        shoulder = sign * (4.25 if feathered else 5.85)
        if feathered:
            arm = [box([shoulder - 1.1, 13, -8], [2.2, 6.5, 3], (26, 38), -15)]
            for i in range(4):
                arm.append(box([shoulder - 0.6 + sign * i * 0.85, 11.8 + i * 0.55, -9.4 + i * 2.05],
                               [1.4, 2.2, 8.2 - i * 0.55], (7 + i * 6, 72), -18))
        else:
            arm = [box([shoulder - 1.1, 14.5, -7], [2.2, 3.6, 2.5], (21, 34), -12),
                   box([shoulder - 0.85, 14, -8.6], [1.7, 1.8, 3.4], (24, 36))]
        bones.append(bone(side + "_front", "body", [shoulder, 17, -5], *arm))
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
    base, accent, marking = map(bytes.fromhex, palette["skin_palette"])
    raw = bytearray()
    for y in range(128):
        raw.append(0)
        for x in range(128):
            stripe = (x + int(4 * math.sin(y / 6)) + y // 3) % 19
            skin = base
            pigment = marking
            blend = (0.65 if stripe < 3 else 0.27) if stripe < 6 else 0.02
            if 64 <= y < 84:
                skin, pigment = accent, base
                blend = 0.48 if (x + y // 3) % 9 < 2 else 0.14
            if x >= 110 and 103 <= y < 114:
                pixel = (245, 187, 62)
            elif x >= 80 and 102 <= y < 110:
                pixel = (68, 55, 40)
            elif x >= 85 and 84 <= y < 102:
                pixel = (221, 204, 165)
            elif x >= 110 and y >= 110:
                pixel = (28, 23, 15)
            else:
                shade = ((x * 3 + y * 7) % 9) - 4
                pixel = [max(0, min(255, round(a * (1 - blend) + b * blend) + shade)) for a, b in zip(skin, pigment)]
            raw.extend(pixel)

    def chunk(tag, data):
        return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", zlib.crc32(tag + data))

    path = ASSETS / "textures/entity" / (species + ".png")
    path.parent.mkdir(parents=True, exist_ok=True)
    header = struct.pack(">2I5B", 128, 128, 8, 2, 0, 0, 0)
    path.write_bytes(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", header) + chunk(b"IDAT", zlib.compress(raw)) + chunk(b"IEND", b""))


if __name__ == "__main__":
    for name, bones in [("theropod", theropod_rig(False)), ("feathered", theropod_rig(True)), ("horned", horned_rig())]:
        description = {"identifier": "geometry.dinoworld." + name, "texture_width": 128, "texture_height": 128,
                       "visible_bounds_width": 8, "visible_bounds_height": 5, "visible_bounds_offset": [0, 1, 0]}
        write_json("geo/" + name + ".geo.json", {"format_version": "1.12.0", "minecraft:geometry": [
            {"description": description, "bones": bones}]})
    for name in ["theropod", "horned"]:
        write_json("animations/" + name + ".animation.json",
                   {"format_version": "1.8.0", "animations": clips(name == "horned")})
    for species_id, appearance in json.loads((ROOT / "catalog/implemented.json").read_text()).items():
        texture(species_id, appearance)
