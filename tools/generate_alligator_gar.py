# -*- coding: utf-8 -*-
"""Generate the Alligator gar (Atractosteus spatula) GeckoLib model asset set.

Output (dino_model/alligator_gar/build/):
  alligator_gar.geo.json                  Bedrock 1.12 geometry (bones + cubes + box UV)
  textures/alligator_gar_<action>.png     one texture per action (same UV layout)
  uv_map.json                             atlas bookkeeping / debug aid

Anatomy reference: torpedo body, broad flat alligator-like snout (about 2/3 of
the head length) with two rows of needle teeth, ganoid diamond scales, dorsal
and anal fins set far back just before the rounded heterocercal tail, small
high-set eyes, mottled olive-brown back with a cream belly.

Minecraft reference: Fossils & Archeology 9.3.4 assets/fossil/geo/entity/
alligator_gar.geo.json (16 units = 1 block, fan fins built from 0-thickness
plates, body/head/tail1/tail2 chain).

Run:  python tools/generate_alligator_gar.py
"""

from __future__ import annotations

import json
import os
import random
from PIL import Image, ImageDraw, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
OUT = os.path.join(ROOT, "dino_model", "alligator_gar", "build")
TEX_DIR = os.path.join(OUT, "textures")

TEX_W = 256
TEX_H = 256
# Box-UV space is half the bitmap size, so every unit of cube face gets two
# texture pixels. The atlas therefore lives in a 128x128 UV grid.
UV_W = 128
UV_H = 128
SCALE = TEX_W // UV_W
PAD = 1

# --------------------------------------------------------------------------
# 1. Rig
# --------------------------------------------------------------------------
BONES = [
    {"name": "root", "pivot": [0, 9, 0]},
    {"name": "body", "parent": "root", "pivot": [0, 9, -4]},
    {"name": "head", "parent": "body", "pivot": [0, 9.2, -12]},
    {"name": "snout", "parent": "head", "pivot": [0, 9.6, -16]},
    {"name": "jaw", "parent": "head", "pivot": [0, 8.8, -16]},
    {"name": "pectoral_left", "parent": "body", "pivot": [4.2, 6.0, -7.0]},
    {"name": "pectoral_right", "parent": "body", "pivot": [-4.2, 6.0, -7.0]},
    {"name": "pelvic_left", "parent": "body", "pivot": [3.4, 4.6, 2.0]},
    {"name": "pelvic_right", "parent": "body", "pivot": [-3.4, 4.6, 2.0]},
    {"name": "dorsal_fin", "parent": "body", "pivot": [0, 11.5, 9.0]},
    {"name": "anal_fin", "parent": "body", "pivot": [0, 6.0, 9.0]},
    {"name": "tail_1", "parent": "body", "pivot": [0, 9, 6]},
    {"name": "tail_2", "parent": "tail_1", "pivot": [0, 9, 13]},
    {"name": "tail_fin", "parent": "tail_2", "pivot": [0, 9, 18.5]},
]

CUBES = []


def cube(name, bone, frm, to, material, rotation=None, pivot=None, inflate=0.0):
    # Only the SIZE must be a whole number so every box-UV rectangle lands on
    # whole pixels; positions stay fractional so thin centred plates (fins,
    # tail fan) keep their centre instead of snapping half a unit sideways.
    frm = [round(v, 2) for v in frm]
    size = [max(1, int(round(to[i] - frm[i]))) for i in range(3)]
    to = [round(frm[i] + size[i], 2) for i in range(3)]
    c = {
        "name": name,
        "bone": bone,
        "from": frm,
        "to": to,
        "size": size,
        "material": material,
    }
    if rotation:
        c["rotation"] = [round(v, 2) for v in rotation]
        c["pivot"] = [round(v, 2) for v in (pivot or [0, 0, 0])]
    if inflate:
        c["inflate"] = inflate
    CUBES.append(c)
    return c


# --------------------------------------------------------------------------
# 2. Body rings -> segments (core barrel + back plate + belly keel)
# --------------------------------------------------------------------------
# z, halfWidth, halfHeight, centreY
RINGS = [
    (-16, 3.4, 3.6, 9.2),
    (-12, 4.2, 4.4, 9.1),
    (-7, 4.8, 5.1, 9.0),
    (-2, 5.0, 5.3, 9.0),
    (3, 4.9, 5.2, 9.0),
    (7, 4.5, 4.8, 9.0),
    (11, 3.9, 4.1, 9.1),
    (14, 3.2, 3.3, 9.2),
    (16.5, 2.4, 2.6, 9.2),
    (18.5, 1.7, 2.0, 9.3),
]


def ring_bone(z):
    if z < -7:
        return "head"
    if z < 7:
        return "body"
    if z < 14:
        return "tail_1"
    return "tail_2"


for i in range(len(RINGS) - 1):
    z0, w0, h0, cy0 = RINGS[i]
    z1, w1, h1, cy1 = RINGS[i + 1]
    bone = ring_bone(z0)
    w = round((w0 + w1) / 2)
    h = round((h0 + h1) / 2)
    cy = round((cy0 + cy1) / 2)
    tag = "body" if bone in ("body", "tail_1", "tail_2") else "head"
    # segments overlap by 1 unit so the silhouette reads as one body
    za, zb = z0, z1 + (1 if i < len(RINGS) - 2 else 0)
    cube(f"{tag}_{i}_core", bone,
         [-w, cy - round(h * 0.34), za], [w, cy + round(h * 0.34), zb], tag)
    cube(f"{tag}_{i}_back", bone,
         [-round(w * 0.80), cy + round(h * 0.32), za], [round(w * 0.80), cy + round(h * 0.52), zb], "back")
    cube(f"{tag}_{i}_keel", bone,
         [-round(w * 0.74), cy - round(h * 0.52), za], [round(w * 0.74), cy - round(h * 0.32), zb], "belly")

# cheeks (widen the skull behind the eyes) + gill covers
for side, sx in (("left", 1), ("right", -1)):
    cube(f"cheek_{side}", "head",
         [sx * 3.2, 6.8, -13.5], [sx * 5.2, 11.2, -8.0], "head")
    cube(f"operculum_{side}", "head",
         [sx * 4.9, 6.2, -8.8], [sx * 5.5, 10.9, -6.0], "gill")

# --------------------------------------------------------------------------
# 3. Snout / jaw / teeth / eyes
# --------------------------------------------------------------------------
# Broad, flattened alligator snout: wide at the base, squared at the tip.
cube("snout_base", "snout", [-3.1, 9.0, -19.5], [3.1, 11.6, -16.0], "head")
cube("snout_mid", "snout", [-2.7, 9.05, -23.0], [2.7, 11.2, -19.5], "head")
cube("snout_tip", "snout", [-2.1, 9.1, -26.0], [2.1, 10.9, -23.0], "snout")
cube("snout_ridge", "snout", [-1.4, 11.0, -25.6], [1.4, 11.8, -16.2], "snout")
cube("palate", "snout", [-2.0, 8.7, -25.6], [2.0, 9.25, -16.2], "mouth")
for side, sx in (("left", 1), ("right", -1)):
    cube(f"nostril_{side}", "snout",
         [sx * 0.6, 10.6, -25.6], [sx * 1.4, 11.2, -24.2], "snout")

# Lower jaw: closes against the upper jaw, top edge tucked under the snout.
cube("jaw_base", "jaw", [-2.8, 7.2, -19.5], [2.8, 9.3, -16.0], "jaw")
cube("jaw_mid", "jaw", [-2.4, 7.3, -23.0], [2.4, 9.2, -19.5], "jaw")
cube("jaw_tip", "jaw", [-1.9, 7.5, -25.4], [1.9, 9.1, -23.0], "jaw")
cube("jaw_floor", "jaw", [-1.9, 8.8, -25.2], [1.9, 9.3, -16.2], "mouth")

# Needle teeth: upper row hangs from the snout, lower row rises from the jaw.
for side, sx in (("left", 1), ("right", -1)):
    for k, tz in enumerate([-24.6, -22.8, -21.0, -19.2]):
        cube(f"tooth_up_{side}_{k}", "snout",
             [sx * 1.5, 8.1, tz - 0.35], [sx * 2.1, 9.0, tz + 0.35], "tooth")
    for k, tz in enumerate([-23.8, -22.0, -20.2]):
        cube(f"tooth_low_{side}_{k}", "jaw",
             [sx * 1.3, 9.0, tz - 0.3], [sx * 1.9, 9.8, tz + 0.3], "tooth")

# Eyes: small, set high and far forward on the skull.
for side, sx in (("left", 1), ("right", -1)):
    cube(f"eye_{side}", "head",
         [sx * 3.4, 10.3, -14.2], [sx * 4.2, 11.1, -13.0], "eye")

# --------------------------------------------------------------------------
# 4. Fins
# --------------------------------------------------------------------------
# Pectoral: broad rounded paddle low on the flank, rooted inside the body.
for side, sx in (("left", 1), ("right", -1)):
    p = "pectoral_" + side
    cube(f"{p}_base", p,
         [sx * 4.4, 5.4, -8.4], [sx * 7.4, 7.0, -3.6], "fin",
         rotation=[0, 0, sx * -8], pivot=[sx * 4.4, 6.6, -7.4])
    cube(f"{p}_blade", p,
         [sx * 7.0, 4.4, -7.4], [sx * 11.2, 5.8, -2.4], "fin",
         rotation=[4, 0, sx * -16], pivot=[sx * 7.0, 5.4, -7.0])

# Pelvic: small pair under the middle of the body.
for side, sx in (("left", 1), ("right", -1)):
    p = "pelvic_" + side
    cube(f"{p}_fin", p,
         [sx * 2.2, 4.4, 0.6], [sx * 5.6, 6.0, 4.8], "fin",
         rotation=[6, 0, sx * -20], pivot=[sx * 2.4, 5.8, 1.2])

# Dorsal fin: far back, rounded, rooted in the back plate.
cube("dorsal_a", "dorsal_fin",
     [-0.5, 10.4, 8.2], [0.5, 15.2, 12.2], "fin",
     rotation=[-10, 0, 0], pivot=[0, 11.0, 9.0])
cube("dorsal_b", "dorsal_fin",
     [-0.45, 12.0, 9.2], [0.45, 16.6, 13.0], "fin",
     rotation=[-16, 0, 0], pivot=[0, 11.0, 9.0])

# Anal fin: mirror of the dorsal fin underneath.
cube("anal_a", "anal_fin",
     [-0.5, 3.4, 8.2], [0.5, 8.2, 12.2], "fin",
     rotation=[10, 0, 0], pivot=[0, 6.0, 9.0])
cube("anal_b", "anal_fin",
     [-0.45, 2.4, 9.2], [0.45, 7.0, 13.0], "fin",
     rotation=[16, 0, 0], pivot=[0, 6.0, 9.0])

# Caudal fin: rounded fan, longer upper lobe (heterocercal tail).
cube("caudal_root", "tail_fin", [-1, 7.2, 17.4], [1, 11.0, 19.8], "fin")
cube("caudal_low", "tail_fin",
     [-0.5, 4.6, 18.4], [0.5, 8.8, 23.2], "fin",
     rotation=[12, 0, 0], pivot=[0, 9, 18.5])
cube("caudal_lowmid", "tail_fin",
     [-0.55, 6.4, 18.6], [0.55, 10.8, 24.4], "fin",
     rotation=[6, 0, 0], pivot=[0, 9, 18.5])
cube("caudal_upmid", "tail_fin",
     [-0.55, 9.2, 18.8], [0.55, 13.4, 25.0], "fin",
     rotation=[-2, 0, 0], pivot=[0, 9, 18.5])
cube("caudal_up", "tail_fin",
     [-0.5, 11.8, 19.0], [0.5, 15.4, 24.0], "fin",
     rotation=[-10, 0, 0], pivot=[0, 9, 18.5])

# --------------------------------------------------------------------------
# 5. UV atlas
# --------------------------------------------------------------------------
def net_size(w, h, d):
    return (2 * (w + d), h + d)


def pack():
    order = sorted(CUBES, key=lambda c: -net_size(*c["size"])[1])
    x = y = 0
    shelf_h = 0
    out = {}
    for c in order:
        w, h, d = c["size"]
        nw, nh = net_size(w, h, d)
        if x + nw + PAD > UV_W:
            x = 0
            y += shelf_h + PAD
            shelf_h = 0
        assert y + nh + PAD <= UV_H, ("atlas overflow", c["name"], y, nh)
        out[c["name"]] = (x, y)
        x += nw + PAD
        shelf_h = max(shelf_h, nh)
    return out


UV = pack()


def face_rects(c, scale=1):
    """Box-UV net -> {face: (x0, y0, x1, y1)} in UV units or bitmap pixels."""
    w, h, d = c["size"]
    u, v = UV[c["name"]]
    rects = {
        "up": (u + d, v, u + d + w, v + d),
        "down": (u + d + w, v, u + d + 2 * w, v + d),
        "east": (u, v + d, u + d, v + d + h),
        "north": (u + d, v + d, u + d + w, v + d + h),
        "west": (u + d + w, v + d, u + d + w + d, v + d + h),
        "south": (u + d + w + d, v + d, u + d + w + d + w, v + d + h),
    }
    if scale == 1:
        return rects
    return {k: tuple(int(round(v2 * scale)) for v2 in r) for k, r in rects.items()}


# --------------------------------------------------------------------------
# 6. Textures, one per action
# --------------------------------------------------------------------------
PALETTES = {
    "swim": dict(
        back=(66, 74, 44), mid=(104, 112, 68), flank=(140, 140, 96),
        belly=(186, 178, 140), spot=(52, 56, 32), fin=(112, 108, 70),
        mouth=(148, 98, 96), tooth=(236, 228, 202), eye=(212, 166, 52),
    ),
    "swim_fast": dict(
        back=(52, 70, 48), mid=(96, 122, 78), flank=(142, 158, 104),
        belly=(206, 200, 164), spot=(40, 50, 36), fin=(98, 116, 74),
        mouth=(156, 92, 90), tooth=(242, 236, 212), eye=(224, 176, 54),
    ),
    "idle": dict(
        back=(72, 78, 60), mid=(106, 112, 88), flank=(132, 134, 108),
        belly=(192, 188, 168), spot=(58, 60, 46), fin=(110, 108, 84),
        mouth=(140, 100, 100), tooth=(232, 226, 210), eye=(204, 162, 58),
    ),
    "bite": dict(
        back=(58, 62, 36), mid=(98, 102, 58), flank=(126, 124, 78),
        belly=(190, 182, 148), spot=(44, 44, 26), fin=(106, 98, 62),
        mouth=(176, 58, 58), tooth=(248, 244, 226), eye=(220, 156, 38),
    ),
    "lunge": dict(
        back=(38, 48, 28), mid=(80, 94, 52), flank=(118, 126, 72),
        belly=(182, 176, 142), spot=(28, 34, 22), fin=(88, 92, 54),
        mouth=(186, 44, 44), tooth=(250, 248, 236), eye=(234, 148, 30),
    ),
    "eat": dict(
        back=(64, 58, 34), mid=(104, 96, 58), flank=(132, 120, 80),
        belly=(194, 184, 152), spot=(52, 44, 26), fin=(108, 96, 62),
        mouth=(152, 62, 56), tooth=(240, 232, 210), eye=(212, 158, 46),
    ),
    "turn": dict(
        back=(74, 84, 56), mid=(118, 128, 88), flank=(152, 158, 114),
        belly=(208, 202, 174), spot=(60, 66, 44), fin=(120, 124, 86),
        mouth=(150, 96, 94), tooth=(240, 234, 214), eye=(214, 168, 54),
    ),
    "death": dict(
        back=(100, 102, 94), mid=(132, 132, 120), flank=(156, 154, 140),
        belly=(210, 206, 192), spot=(86, 86, 76), fin=(128, 126, 108),
        mouth=(148, 118, 118), tooth=(228, 224, 212), eye=(148, 144, 128),
    ),
    "beached": dict(
        back=(92, 80, 52), mid=(124, 110, 74), flank=(146, 132, 94),
        belly=(200, 190, 160), spot=(66, 54, 34), fin=(128, 112, 78),
        mouth=(156, 104, 94), tooth=(232, 224, 200), eye=(196, 154, 62),
    ),
}

ACTIONS = ["swim", "swim_fast", "idle", "bite", "lunge", "eat", "turn", "death", "beached"]


def shade(c, f):
    return tuple(max(0, min(255, int(v * f))) for v in c)


def lerp(a, b, t):
    t = max(0.0, min(1.0, t))
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))


def scale_rows(dr, rect, pal, rnd, strength=1.0):
    """Ganoid diamond scales: offset rows of little diamonds."""
    x0, y0, x1, y1 = rect
    if x1 - x0 < 3 or y1 - y0 < 3:
        return
    step = 4
    for row, yy in enumerate(range(y0, y1, step)):
        off = (row % 2) * (step // 2)
        for xx in range(x0 + off, x1, step):
            if rnd.random() > 0.75 * strength:
                continue
            dark = rnd.random() < 0.5
            col = shade(pal["mid"], 0.86 if dark else 1.12)
            dr.polygon([(xx, yy + 1), (xx + 1, yy), (xx + 3, yy + 1), (xx + 1, yy + 3)], fill=col)


def paint_body_face(dr, rect, pal, kind, rnd, is_head=False):
    """Flat base colour per face plus scales/mottling.

    Flat fills keep the skin readable regardless of how a box-UV rectangle is
    sampled; the back/belly split comes from which cube owns the face (the
    "back" plate is dark, the "belly" keel is cream), which is orientation-safe.
    """
    x0, y0, x1, y1 = rect
    base = pal["mid"]
    if kind == "up":
        base = shade(base, 0.94)
    elif kind == "down":
        base = shade(base, 1.05)
    dr.rectangle(rect, fill=base)
    scale_rows(dr, rect, pal, rnd, 0.9 if not is_head else 0.65)
    n = max(1, ((x1 - x0) * (y1 - y0)) // 110)
    for _ in range(n):
        bx = rnd.randint(x0, max(x0, x1 - 3))
        by = rnd.randint(y0, max(y0, y1 - 2))
        rw = rnd.randint(2, max(2, min(5, (x1 - x0) // 2)))
        rh = rnd.randint(1, 2)
        dr.ellipse([bx, by, bx + rw, by + rh], fill=shade(pal["spot"], 1.0 + rnd.random() * 0.25))


def paint_fin(dr, rect, pal, rnd):
    x0, y0, x1, y1 = rect
    dr.rectangle(rect, fill=shade(pal["fin"], 0.95))
    w, h = max(1, x1 - x0), max(1, y1 - y0)
    n = max(2, w // 2)
    for i in range(n):
        xx = x0 + int(i * w / max(1, n - 1))
        dr.line([(xx, y0), (xx, y1)], fill=shade(pal["fin"], 0.80), width=1)
    dr.rectangle([x0, y0, x1, min(y1, y0 + max(1, h // 4))], fill=shade(pal["fin"], 1.10))
    dr.rectangle([x0, max(y0, y1 - max(1, h // 5)), x1, y1], fill=shade(pal["fin"], 0.88))


def paint_face(dr, c, pal, rnd):
    r = face_rects(c, SCALE)
    m = c["material"]
    if m in ("body", "head", "snout", "jaw"):
        for kind, rect in r.items():
            paint_body_face(dr, rect, pal, kind, rnd, is_head=(m in ("head", "snout", "jaw")))
    elif m == "back":
        for rect in r.values():
            dr.rectangle(rect, fill=pal["back"])
            scale_rows(dr, rect, pal, rnd, 0.9)
    elif m == "belly":
        for rect in r.values():
            dr.rectangle(rect, fill=pal["belly"])
            for yy in range(rect[1], rect[3], 3):
                dr.line([(rect[0], yy), (rect[2], yy)], fill=shade(pal["belly"], 0.94), width=1)
    elif m == "fin":
        for rect in r.values():
            paint_fin(dr, rect, pal, rnd)
    elif m == "mouth":
        for rect in r.values():
            dr.rectangle(rect, fill=pal["mouth"])
            for yy in range(rect[1], rect[3], 2):
                dr.line([(rect[0], yy), (rect[2], yy)], fill=shade(pal["mouth"], 0.84), width=1)
    elif m == "tooth":
        for rect in r.values():
            dr.rectangle(rect, fill=pal["tooth"])
    elif m == "eye":
        for rect in r.values():
            dr.rectangle(rect, fill=shade(pal["back"], 0.8))
            cx, cy = (rect[0] + rect[2]) // 2, (rect[1] + rect[3]) // 2
            rr = max(1, min(rect[2] - rect[0], rect[3] - rect[1]) // 2)
            dr.ellipse([cx - rr, cy - rr, cx + rr, cy + rr], fill=pal["eye"])
            dr.ellipse([cx - rr, cy - rr, cx + 1, cy + 1], fill=(16, 14, 10))
    elif m == "gill":
        for rect in r.values():
            dr.rectangle(rect, fill=shade(pal["mid"], 0.88))
            for k in range(3):
                yy = rect[1] + (rect[3] - rect[1]) * (k + 1) // 4
                dr.arc([rect[0] - 3, yy - 3, rect[2] + 3, yy + 3], 200, 340,
                       fill=shade(pal["back"], 0.82), width=1)
    else:
        for rect in r.values():
            dr.rectangle(rect, fill=pal["mid"])


def render_texture(action, pal, seed=7):
    img = Image.new("RGBA", (TEX_W, TEX_H), (0, 0, 0, 0))
    dr = ImageDraw.Draw(img)
    rnd = random.Random(seed)
    for c in sorted(CUBES, key=lambda c: c["name"]):
        paint_face(dr, c, pal, rnd)
    if action in ("bite", "lunge", "eat"):
        for _ in range(300):
            x, y = rnd.randint(0, TEX_W - 1), rnd.randint(0, TEX_H - 1)
            if img.getpixel((x, y))[3] > 0:
                dr.point((x, y), fill=(118, 34, 30, 180))
    img = img.filter(ImageFilter.SHARPEN)
    out = os.path.join(TEX_DIR, f"alligator_gar_{action}.png")
    img.save(out)
    return out


# --------------------------------------------------------------------------
# 7. Write geometry + textures
# --------------------------------------------------------------------------
def build_geo():
    bones = {}
    for b in BONES:
        entry = {"name": b["name"], "pivot": list(b["pivot"]), "cubes": []}
        if "parent" in b:
            entry["parent"] = b["parent"]
        bones[b["name"]] = entry
    for c in CUBES:
        cb = {"origin": c["from"], "size": c["size"], "uv": [v * SCALE for v in UV[c["name"]]]}
        if "rotation" in c:
            cb["pivot"] = c["pivot"]
            cb["rotation"] = c["rotation"]
        if c.get("inflate"):
            cb["inflate"] = c["inflate"]
        bones[c["bone"]]["cubes"].append(cb)
    return {
        "format_version": "1.12.0",
        "minecraft:geometry": [
            {
                "description": {
                    "identifier": "geometry.alligator_gar",
                    "texture_width": TEX_W,
                    "texture_height": TEX_H,
                    "visible_bounds_width": 4,
                    "visible_bounds_height": 2.5,
                    "visible_bounds_offset": [0, 1.0, 0],
                },
                "bones": [bones[b["name"]] for b in BONES],
            }
        ],
    }


def main():
    os.makedirs(TEX_DIR, exist_ok=True)
    geo_path = os.path.join(OUT, "alligator_gar.geo.json")
    with open(geo_path, "w", encoding="utf-8") as f:
        json.dump(build_geo(), f, indent=1)

    with open(os.path.join(OUT, "uv_map.json"), "w", encoding="utf-8") as f:
        json.dump({
            "uv_space": [UV_W, UV_H],
            "texture": [TEX_W, TEX_H],
            "scale": SCALE,
            "cubes": {c["name"]: {"uv": list(UV[c["name"]]), "size": c["size"],
                                  "material": c["material"], "bone": c["bone"],
                                  "faces": face_rects(c),
                                  "faces_px": face_rects(c, SCALE)} for c in CUBES},
        }, f, indent=1)

    paths = [render_texture(a, PALETTES[a], seed=11 + i) for i, a in enumerate(ACTIONS)]
    print(json.dumps({
        "geo": geo_path,
        "bones": len(BONES),
        "cubes": len(CUBES),
        "textures": len(paths),
        "atlas_max_y": max(v[1] for v in UV.values()),
        "uv_space": [UV_W, UV_H],
        "bitmap": [TEX_W, TEX_H],
    }, indent=1))


if __name__ == "__main__":
    main()
