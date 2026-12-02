# -*- coding: utf-8 -*-
"""Generate the Titanoboa (Titanoboa cerrejonensis) GeckoLib Animated Model asset set.

Output (models/titanoboa/):
  titanoboa.geo.json            Bedrock/GeckoLib 1.12.0 geometry (17 bones, overlapping joints)
  titanoboa.animation.json      Bedrock/GeckoLib 1.8.0 animations (12 clips, ALL curved/coiled)
  titanoboa.bbmodel             Blockbench 4.10 project (geckolib_model, embeds 7 textures + 12 anims)
  titanoboa_anim_data.json      Movement speed metadata (slither, slither_fast, swim)
  textures/                     7 pixel-art 256x256 RGBA variants:
    - titanoboa_male.png
    - titanoboa_male_sleeping.png
    - titanoboa_female.png
    - titanoboa_female_sleeping.png
    - titanoboa_juvenile.png
    - titanoboa_anaconda.png
    - titanoboa_skeleton.png

Design highlights:
  - 17-bone articulated snake spine (`body`, `neck_1`, `neck_2`, `head`, `jaw`, `tongue`,
    `seg_1`..`seg_9`, `tail_tip`) with 2.0-2.5u overlap per joint and alternating inflate
    so tight coils and rapid S-waves never crack open or Z-fight.
  - Every single one of the 12 animations curves or coils organically like a real giant
    boid snake (enforced by automated spine-curvature validation).
"""

from __future__ import annotations

import base64
import io
import json
import math
import os
import random
import uuid
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
OUT_DIR = os.path.join(ROOT, "models", "titanoboa")
TEX_DIR = os.path.join(OUT_DIR, "textures")

TEX_W = 256
TEX_H = 256
PAD = 1

_RNG_UUID = random.Random(20261124)


def make_uuid() -> str:
    b = bytearray(_RNG_UUID.getrandbits(8) for _ in range(16))
    b[6] = (b[6] & 0x0F) | 0x40
    b[8] = (b[8] & 0x3F) | 0x80
    return str(uuid.UUID(bytes=bytes(b)))


# ---------------------------------------------------------------------------
# 1. Rig Hierarchy (17 Bones)
# ---------------------------------------------------------------------------
BONE_SPECS = [
    {"name": "root",     "parent": None,     "pivot": [0.0, 0.0, 0.0],   "bb_rot": [0.0, 0.0, 0.0], "color": 4},
    {"name": "body",     "parent": "root",   "pivot": [0.0, 4.5, 0.0],   "bb_rot": [0.0, 0.0, 0.0], "color": 0},
    {"name": "neck_1",   "parent": "body",   "pivot": [0.0, 4.2, -5.0],  "bb_rot": [0.0, 0.0, 0.0], "color": 1},
    {"name": "neck_2",   "parent": "neck_1", "pivot": [0.0, 3.8, -14.0], "bb_rot": [0.0, 0.0, 0.0], "color": 2},
    {"name": "head",     "parent": "neck_2", "pivot": [0.0, 3.8, -23.0], "bb_rot": [0.0, 0.0, 0.0], "color": 3},
    {"name": "jaw",      "parent": "head",   "pivot": [0.0, 2.2, -24.0], "bb_rot": [0.0, 0.0, 0.0], "color": 5},
    {"name": "tongue",   "parent": "jaw",    "pivot": [0.0, 2.0, -24.0], "bb_rot": [0.0, 0.0, 0.0], "color": 6},
    {"name": "seg_1",    "parent": "body",   "pivot": [0.0, 4.5, 4.0],   "bb_rot": [0.0, 0.0, 0.0], "color": 7},
    {"name": "seg_2",    "parent": "seg_1",  "pivot": [0.0, 4.3, 13.0],  "bb_rot": [0.0, 0.0, 0.0], "color": 7},
    {"name": "seg_3",    "parent": "seg_2",  "pivot": [0.0, 4.0, 22.0],  "bb_rot": [0.0, 0.0, 0.0], "color": 7},
    {"name": "seg_4",    "parent": "seg_3",  "pivot": [0.0, 3.8, 31.0],  "bb_rot": [0.0, 0.0, 0.0], "color": 7},
    {"name": "seg_5",    "parent": "seg_4",  "pivot": [0.0, 3.5, 40.0],  "bb_rot": [0.0, 0.0, 0.0], "color": 7},
    {"name": "seg_6",    "parent": "seg_5",  "pivot": [0.0, 3.1, 49.0],  "bb_rot": [0.0, 0.0, 0.0], "color": 7},
    {"name": "seg_7",    "parent": "seg_6",  "pivot": [0.0, 2.7, 57.0],  "bb_rot": [0.0, 0.0, 0.0], "color": 7},
    {"name": "seg_8",    "parent": "seg_7",  "pivot": [0.0, 2.3, 65.0],  "bb_rot": [0.0, 0.0, 0.0], "color": 7},
    {"name": "seg_9",    "parent": "seg_8",  "pivot": [0.0, 1.8, 73.0],  "bb_rot": [0.0, 0.0, 0.0], "color": 7},
    {"name": "tail_tip", "parent": "seg_9",  "pivot": [0.0, 1.2, 80.0],  "bb_rot": [0.0, 0.0, 0.0], "color": 7},
]

POSTERIOR_BONES = ["seg_1", "seg_2", "seg_3", "seg_4", "seg_5", "seg_6", "seg_7", "seg_8", "seg_9", "tail_tip"]

CUBES = []


def add_cube(name: str, bone: str, frm: list[float], size: list[int],
             material: str, inflate: float = 0.0):
    sz = [int(s) for s in size]
    assert all(s >= 1 for s in sz), f"Invalid size on {name}: {sz}"
    to = [round(frm[i] + sz[i], 4) for i in range(3)]
    origin = [round(frm[i] + sz[i] / 2.0, 4) for i in range(3)]
    CUBES.append({
        "name": name,
        "bone": bone,
        "from": [round(frm[i], 4) for i in range(3)],
        "to": to,
        "size": sz,
        "origin": origin,
        "rotation": [0.0, 0.0, 0.0],
        "inflate": inflate,
        "material": material,
        "uuid": make_uuid(),
    })


def build_geometry_cubes():
    CUBES.clear()

    # Thickest central trunk (y sits flush on ground y=0.0)
    add_cube("body_core", "body", [-5.0, 0.0, -6.5], [10, 8, 12], "trunk", inflate=0.0)
    add_cube("body_keel", "body", [-3.0, 8.0, -5.5], [6, 1, 10], "keel", inflate=0.0)

    # Anterior muscular neck (2 articulated segments for nimble S-loop strike & rear_hiss)
    add_cube("neck_1_core", "neck_1", [-4.5, 0.0, -15.0], [9, 7, 11], "trunk", inflate=0.04)
    add_cube("neck_1_keel", "neck_1", [-2.5, 7.0, -14.0], [5, 1, 9], "keel", inflate=0.04)
    add_cube("neck_2_core", "neck_2", [-3.5, 0.2, -24.0], [7, 6, 11], "trunk", inflate=0.0)

    # Broad arrowhead boa head, heavy jaw cheeks, overhanging brows, rounded snout
    add_cube("head_cranium", "head", [-4.0, 2.0, -30.5], [8, 5, 8], "head_cranium")
    add_cube("cheek_r", "head", [3.5, 2.0, -28.5], [2, 4, 6], "cheek")
    add_cube("cheek_l", "head", [-5.5, 2.0, -28.5], [2, 4, 6], "cheek")
    add_cube("brow_r", "head", [2.5, 6.5, -30.0], [2, 1, 5], "brow")
    add_cube("brow_l", "head", [-4.5, 6.5, -30.0], [2, 1, 5], "brow")
    add_cube("snout", "head", [-3.0, 2.2, -36.0], [6, 4, 6], "snout")
    add_cube("palate", "head", [-2.5, 2.2, -35.0], [5, 1, 10], "mouth")
    add_cube("teeth_upper_r", "head", [2.0, 0.6, -35.5], [1, 2, 7], "teeth_upper")
    add_cube("teeth_upper_l", "head", [-3.0, 0.6, -35.5], [1, 2, 7], "teeth_upper")
    add_cube("teeth_upper_front", "head", [-2.0, 0.7, -35.6], [4, 2, 1], "teeth_upper")

    # Lower jaw & teeth (tucked cleanly inside upper teeth)
    add_cube("jaw_back", "jaw", [-3.5, 0.4, -29.5], [7, 2, 6], "jaw")
    add_cube("jaw_front", "jaw", [-2.5, 0.4, -35.5], [5, 2, 7], "jaw")
    add_cube("mouth_floor", "jaw", [-2.0, 1.5, -34.0], [4, 1, 9], "mouth")
    add_cube("teeth_lower_r", "jaw", [1.2, 2.2, -35.0], [1, 1, 7], "teeth_lower")
    add_cube("teeth_lower_l", "jaw", [-2.2, 2.2, -35.0], [1, 1, 7], "teeth_lower")

    # Forked tongue centered on mouth midline (y = 1.5 .. 2.5, center 2.0), stem anchored deep into throat (z = -33.5 .. -22.5)
    add_cube("tongue_stem", "tongue", [-0.5, 1.5, -33.5], [1, 1, 11], "tongue")
    add_cube("tongue_fork_r", "tongue", [0.2, 1.5, -35.0], [1, 1, 2], "tongue")
    add_cube("tongue_fork_l", "tongue", [-1.2, 1.5, -35.0], [1, 1, 2], "tongue")

    # 10 tapering posterior trunk & tail segments (2.0-2.5u longitudinal overlap + alternating inflate)
    seg_defs = [
        ("seg_1",    [-5.0, 0.0,  2.5], [10, 8, 12], 0.04, 6, 10),
        ("seg_2",    [-5.0, 0.0, 11.5], [10, 8, 12], 0.00, 6, 10),
        ("seg_3",    [-4.5, 0.0, 20.5], [ 9, 7, 12], 0.00, 5, 10),
        ("seg_4",    [-4.0, 0.0, 29.5], [ 8, 7, 12], 0.04, 4, 10),
        ("seg_5",    [-3.5, 0.0, 38.5], [ 7, 6, 12], 0.00, 4, 10),
        ("seg_6",    [-3.0, 0.0, 47.5], [ 6, 5, 11], 0.00, 0, 0),
        ("seg_7",    [-2.5, 0.0, 55.5], [ 5, 5, 11], 0.04, 0, 0),
        ("seg_8",    [-2.0, 0.0, 63.5], [ 4, 4, 11], 0.00, 0, 0),
        ("seg_9",    [-1.5, 0.0, 71.5], [ 3, 3, 10], 0.00, 0, 0),
        ("tail_tip", [-1.0, 0.0, 78.5], [ 2, 2, 10], 0.00, 0, 0),
    ]
    for bname, frm, sz, inf, kw, kd in seg_defs:
        add_cube(f"{bname}_core", bname, frm, sz, "trunk", inflate=inf)
        if kw > 0:
            add_cube(f"{bname}_keel", bname, [-kw / 2.0, float(sz[1]), frm[2] + 1.0], [kw, 1, kd], "keel", inflate=inf)


# ---------------------------------------------------------------------------
# 2. Box-UV Shelf Packing (1:1 in 256x256)
# ---------------------------------------------------------------------------
def net_size(size: list[int]) -> tuple[int, int]:
    w, h, d = size
    return (2 * (w + d), h + d)


def pack_uvs() -> dict[str, tuple[int, int]]:
    order = sorted(CUBES, key=lambda c: (-net_size(c["size"])[1], -net_size(c["size"])[0], c["name"]))
    x = 0
    y = 0
    shelf_h = 0
    uv_map = {}
    for c in order:
        nw, nh = net_size(c["size"])
        if x + nw + PAD > TEX_W:
            x = 0
            y += shelf_h + PAD
            shelf_h = 0
        assert y + nh + PAD <= TEX_H, f"Atlas overflow at {c['name']}: y={y}, nh={nh}"
        uv_map[c["name"]] = (x, y)
        x += nw + PAD
        shelf_h = max(shelf_h, nh)
    return uv_map


def face_rects_px(c: dict, uv_offset: tuple[int, int]) -> dict[str, tuple[int, int, int, int]]:
    w, h, d = c["size"]
    u, v = uv_offset
    return {
        "up":    (u + d,         v,     u + d + w,         v + d),
        "down":  (u + d + w,     v,     u + d + 2 * w,     v + d),
        "east":  (u,             v + d, u + d,             v + d + h),
        "north": (u + d,         v + d, u + d + w,         v + d + h),
        "west":  (u + d + w,     v + d, u + d + w + d,     v + d + h),
        "south": (u + d + w + d, v + d, u + d + w + d + w, v + d + h),
    }


def bbmodel_faces_dict(c: dict, uv_offset: tuple[int, int]) -> dict[str, dict]:
    r = face_rects_px(c, uv_offset)
    u, v = uv_offset
    w, h, d = c["size"]
    return {
        "north": {"uv": list(r["north"]), "texture": 0},
        "east":  {"uv": list(r["east"]),  "texture": 0},
        "south": {"uv": list(r["south"]), "texture": 0},
        "west":  {"uv": list(r["west"]),  "texture": 0},
        "up":    {"uv": [u + d + w, v + d, u + d, v], "texture": 0},
        "down":  {"uv": [u + d + 2 * w, v, u + d + w, v + d], "texture": 0},
    }


# ---------------------------------------------------------------------------
# 3. 7 Pixel-Art Scale & Skeleton Palettes (256x256 RGBA)
# ---------------------------------------------------------------------------
PALETTES = {
    "male": dict(
        base=(96, 86, 56),         # Paleocene swamp olive-umber / bronze-brown
        dark=(44, 38, 26),         # Dark blotch borders & post-ocular stripe
        saddle=(154, 122, 68),     # Warm ochre oval dorsal saddle centers
        flank_ring=(198, 174, 108),
        belly=(218, 206, 172),     # Cream ventral belly scutes
        eye=(242, 166, 28),        # Glowing amber eye
        pupil=(16, 14, 12),
        eyelid=(74, 66, 44),
        mouth=(168, 66, 72),
        tooth=(242, 236, 218),
        tongue=(196, 36, 52),
    ),
    "female": dict(
        base=(122, 102, 68),       # Warm tawny-olive / cinnamon boa constrictor
        dark=(62, 42, 28),         # Mahogany saddle borders
        saddle=(168, 134, 86),
        flank_ring=(214, 190, 144),
        belly=(226, 214, 184),
        eye=(234, 184, 48),
        pupil=(16, 14, 12),
        eyelid=(98, 82, 54),
        mouth=(164, 70, 76),
        tooth=(240, 234, 216),
        tongue=(190, 38, 56),
    ),
    "juvenile": dict(
        base=(104, 124, 68),       # High-contrast forest-olive & warm ochre-rust saddles
        dark=(42, 50, 28),
        saddle=(176, 114, 58),
        flank_ring=(224, 198, 120),
        belly=(228, 222, 190),
        eye=(250, 198, 42),
        pupil=(16, 14, 12),
        eyelid=(82, 98, 54),
        mouth=(174, 78, 86),
        tooth=(246, 242, 228),
        tongue=(212, 42, 58),
    ),
    "anaconda": dict(
        base=(66, 98, 50),         # Giant Green Anaconda swamp morph
        dark=(20, 24, 18),         # Bold jet-black oval dorsal blotches
        saddle=(88, 124, 62),
        flank_ring=(226, 186, 54), # Signature yellow-gold black-rimmed flank ocelli!
        belly=(218, 212, 142),     # Pale yellow anaconda belly scutes
        eye=(236, 142, 34),        # Orange-gold post-ocular vibe & eye
        pupil=(14, 14, 12),
        eyelid=(54, 80, 40),
        mouth=(162, 64, 70),
        tooth=(240, 234, 214),
        tongue=(198, 32, 48),
    ),
}


def clamp_rgb(r: float, g: float, b: float) -> tuple[int, int, int]:
    return (max(0, min(255, int(r))), max(0, min(255, int(g))), max(0, min(255, int(b))))


def shade(col: tuple[int, int, int], f: float) -> tuple[int, int, int, int]:
    return clamp_rgb(col[0] * f, col[1] * f, col[2] * f) + (255,)


def lerp_rgb(a: tuple[int, int, int], b: tuple[int, int, int], t: float) -> tuple[int, int, int]:
    t = max(0.0, min(1.0, t))
    return clamp_rgb(a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, a[2] + (b[2] - a[2]) * t)


def diamond_scale_fill(img: Image.Image, rect: tuple[int, int, int, int],
                       col: tuple[int, int, int], grad_bot: tuple[int, int, int] | None = None):
    x0, y0, x1, y1 = rect
    h = max(1, y1 - y0)
    px = img.load()
    for y in range(y0, y1):
        ty = (y - y0) / max(1, h - 1) if h > 1 else 0.5
        c_row = lerp_rgb(col, grad_bot, ty) if grad_bot else col
        for x in range(x0, x1):
            # Subtle diamond scale shading
            d = 4 if ((x + y) % 2 == 0) else -4
            j = ((x * 17 + y * 23) % 9) - 4
            px[x, y] = clamp_rgb(c_row[0] + d + j, c_row[1] + d + j, c_row[2] + d + j) + (255,)


def paint_boa_dorsal_saddle(img: Image.Image, rect: tuple[int, int, int, int], pal: dict):
    """Paint dark-bordered boa/anaconda oval saddles with lighter centers across up/keel."""
    x0, y0, x1, y1 = rect
    w, h = x1 - x0, y1 - y0
    px = img.load()
    diamond_scale_fill(img, rect, pal["base"])
    cx = (x0 + x1 - 1) * 0.5
    period = 6.0
    for y in range(y0, y1):
        phase = ((y - y0 + 1.5) % period) - period * 0.5
        for x in range(x0, x1):
            dx = (x - cx) / max(1.0, w * 0.38)
            dy = phase / (period * 0.42)
            r2 = dx * dx + dy * dy
            if r2 < 0.42:
                px[x, y] = shade(pal["saddle"], 1.0)
            elif r2 < 0.88:
                px[x, y] = shade(pal["dark"], 1.0)


def paint_boa_flank(img: Image.Image, rect: tuple[int, int, int, int], pal: dict):
    """Paint scale noise, creamy lower transition, and iconic lateral ocelli spots."""
    x0, y0, x1, y1 = rect
    w, h = x1 - x0, y1 - y0
    px = img.load()
    diamond_scale_fill(img, rect, pal["base"], grad_bot=lerp_rgb(pal["base"], pal["belly"], 0.65))
    # Lateral ocelli along mid-flank every 5-6 pixels
    if w >= 5 and h >= 4:
        cy = y0 + h // 2
        for ox in range(x0 + 2, x1 - 2, 5):
            # Dark ring + warm/gold ocellus center
            for dx, dy in [(-1, 0), (1, 0), (0, -1), (0, 1)]:
                if y0 <= cy + dy < y1 - 1:
                    px[ox + dx, cy + dy] = pal["dark"] + (255,)
            px[ox, cy] = pal["flank_ring"] + (255,)
    # Crisp cream ventral edge strip on lowest pixel row
    if h >= 3:
        for x in range(x0, x1):
            px[x, y1 - 1] = pal["belly"] + (255,)


def paint_belly_scutes(img: Image.Image, rect: tuple[int, int, int, int], belly_col: tuple[int, int, int], horizontal_bars: bool = True):
    x0, y0, x1, y1 = rect
    px = img.load()
    diamond_scale_fill(img, rect, belly_col)
    if horizontal_bars:
        for y in range(y0, y1, 2):
            for x in range(x0, x1):
                px[x, y] = shade(belly_col, 0.86)


def paint_teeth_cube(img: Image.Image, c: dict, uv_offset: tuple[int, int],
                     tooth_col: tuple[int, int, int], is_upper: bool):
    r = face_rects_px(c, uv_offset)
    px = img.load()
    for rect in r.values():
        for y in range(rect[1], rect[3]):
            for x in range(rect[0], rect[2]):
                px[x, y] = (0, 0, 0, 0)
    tip = clamp_rgb(tooth_col[0] + 10, tooth_col[1] + 10, tooth_col[2] + 10) + (255,)
    root_col = shade(tooth_col, 0.86)
    for fn in ("east", "west", "north", "south"):
        x0, y0, x1, y1 = r[fn]
        w, h = x1 - x0, y1 - y0
        for lx in range(w):
            if (lx % 2) == 1 and w >= 2:
                continue
            for ly in range(h):
                if is_upper:
                    # Front grasping teeth slightly taller
                    is_front = ((fn == "east" and lx >= w - 2) or (fn == "west" and lx <= 1) or fn == "north")
                    if ly == 0 or (is_front and ly == h - 1):
                        px[x0 + lx, y0 + ly] = tip if ly == h - 1 else root_col
                else:
                    px[x0 + lx, y0 + ly] = tip


def paint_skeleton_cube(img: Image.Image, c: dict, uv_offset: tuple[int, int]):
    r = face_rects_px(c, uv_offset)
    mat = c["material"]
    px = img.load()
    bone = (224, 218, 198)
    bone_mid = (192, 184, 164)
    socket = (20, 18, 16, 255)

    if mat == "mouth":
        for rect in r.values():
            for y in range(rect[1], rect[3]):
                for x in range(rect[0], rect[2]):
                    px[x, y] = (0, 0, 0, 0)
        return
    if mat == "tongue":
        for rect in r.values():
            for y in range(rect[1], rect[3]):
                for x in range(rect[0], rect[2]):
                    px[x, y] = (0, 0, 0, 0)
        return
    if mat in ("teeth_upper", "teeth_lower"):
        paint_teeth_cube(img, c, uv_offset, bone, is_upper=(mat == "teeth_upper"))
        return

    if mat in ("trunk", "keel"):
        # Transparent belly underside, ivory dorsal vertebral ridge, ribbed side bars
        for fn, rect in r.items():
            x0, y0, x1, y1 = rect
            if fn == "down":
                for y in range(y0, y1):
                    for x in range(x0, x1):
                        px[x, y] = (0, 0, 0, 0)
            elif fn == "up":
                diamond_scale_fill(img, rect, bone_mid)
                cx = (x0 + x1) // 2
                for y in range(y0, y1):
                    px[cx, y] = bone + (255,)
                    if cx - 1 >= x0:
                        px[cx - 1, y] = bone + (255,)
            elif fn in ("east", "west"):
                for y in range(y0, y1):
                    for x in range(x0, x1):
                        if y == y0 or (mat == "trunk" and (x - x0) % 2 == 0 and y < y1 - 1):
                            px[x, y] = bone + (255,)
                        elif mat == "trunk" and y < y1 - 1:
                            px[x, y] = (28, 26, 24, 255)
                        else:
                            px[x, y] = (0, 0, 0, 0)
            else:
                diamond_scale_fill(img, rect, bone_mid)
        return

    for fn, rect in r.items():
        diamond_scale_fill(img, rect, bone)
    if mat == "head_cranium":
        er, wr = r["east"], r["west"]
        for dx, dy in [(-2, 1), (-3, 1), (-2, 2), (-3, 2)]:
            px[er[2] + dx, er[1] + dy] = socket
            px[er[0] + 1, er[1] + 1 + (dy - 1)] = socket
        for dx, dy in [(1, 1), (2, 1), (1, 2), (2, 2)]:
            px[wr[0] + dx, wr[1] + dy] = socket
            px[wr[2] - 2, wr[1] + 1 + (dy - 1)] = socket
    elif mat == "snout":
        er, wr = r["east"], r["west"]
        px[er[2] - 2, er[1] + 1] = socket
        px[wr[0] + 1, wr[1] + 1] = socket


def render_variant_texture(variant_name: str, sleeping: bool = False) -> Image.Image:
    img = Image.new("RGBA", (TEX_W, TEX_H), (0, 0, 0, 0))
    if variant_name == "skeleton":
        for c in CUBES:
            paint_skeleton_cube(img, c, UV_ATLAS[c["name"]])
        return img

    pal_key = variant_name.replace("_sleeping", "")
    pal = PALETTES[pal_key]
    px = img.load()

    for c in CUBES:
        uv_off = UV_ATLAS[c["name"]]
        r = face_rects_px(c, uv_off)
        mat = c["material"]

        if mat in ("teeth_upper", "teeth_lower"):
            paint_teeth_cube(img, c, uv_off, pal["tooth"], is_upper=(mat == "teeth_upper"))
            continue

        if mat == "tongue":
            for rect in r.values():
                diamond_scale_fill(img, rect, pal["tongue"])
            continue

        if mat == "mouth":
            for rect in r.values():
                diamond_scale_fill(img, rect, pal["mouth"])
            continue

        if mat == "trunk":
            for fn, rect in r.items():
                if fn == "up":
                    paint_boa_dorsal_saddle(img, rect, pal)
                elif fn == "down":
                    paint_belly_scutes(img, rect, pal["belly"], horizontal_bars=True)
                elif fn in ("east", "west"):
                    paint_boa_flank(img, rect, pal)
                else:
                    diamond_scale_fill(img, rect, pal["base"])
        elif mat == "keel":
            for fn, rect in r.items():
                if fn == "up":
                    paint_boa_dorsal_saddle(img, rect, pal)
                else:
                    diamond_scale_fill(img, rect, pal["base"])
        elif mat in ("head_cranium", "cheek", "brow", "snout", "jaw"):
            for fn, rect in r.items():
                if fn == "down" and mat == "jaw":
                    paint_belly_scutes(img, rect, pal["belly"], horizontal_bars=True)
                elif fn == "up" and mat in ("head_cranium", "snout"):
                    paint_boa_dorsal_saddle(img, rect, pal)
                else:
                    col_bot = lerp_rgb(pal["base"], pal["belly"], 0.35) if mat == "jaw" else lerp_rgb(pal["base"], pal["dark"], 0.2)
                    diamond_scale_fill(img, rect, pal["base"], grad_bot=col_bot)

            if mat == "head_cranium":
                # Dark post-ocular stripe behind eyes + glowing vertical-slit eye
                er, wr = r["east"], r["west"]
                # Right side (east: front at right x1)
                for sx in range(er[0], er[2] - 3):
                    px[sx, er[1] + 2] = pal["dark"] + (255,)
                ex, ey = er[2] - 3, er[1] + 1
                for dx in range(2):
                    for dy in range(2):
                        px[ex + dx, ey + dy] = shade(pal["dark"], 0.7)
                if sleeping:
                    px[ex, ey + 1] = pal["eyelid"] + (255,)
                    px[ex + 1, ey + 1] = pal["eyelid"] + (255,)
                else:
                    px[ex, ey] = pal["eye"] + (255,)
                    px[ex + 1, ey] = pal["pupil"] + (255,)
                    px[ex, ey + 1] = shade(pal["eye"], 0.85)
                    px[ex + 1, ey + 1] = pal["pupil"] + (255,)
                # Left side (west: front at left x0)
                for sx in range(wr[0] + 4, wr[2]):
                    px[sx, wr[1] + 2] = pal["dark"] + (255,)
                wx, wy = wr[0] + 1, wr[1] + 1
                for dx in range(2):
                    for dy in range(2):
                        px[wx + dx, wy + dy] = shade(pal["dark"], 0.7)
                if sleeping:
                    px[wx, wy + 1] = pal["eyelid"] + (255,)
                    px[wx + 1, wy + 1] = pal["eyelid"] + (255,)
                else:
                    px[wx, wy] = pal["pupil"] + (255,)
                    px[wx + 1, wy] = pal["eye"] + (255,)
                    px[wx, wy + 1] = pal["pupil"] + (255,)
                    px[wx + 1, wy + 1] = shade(pal["eye"], 0.85)
            elif mat == "snout":
                # Nostrils + boa labial heat-sensing pits along upper lip
                er, wr, nr = r["east"], r["west"], r["north"]
                px[er[2] - 2, er[1] + 1] = pal["pupil"] + (255,)
                px[wr[0] + 1, wr[1] + 1] = pal["pupil"] + (255,)
                for lx in range(er[0] + 1, er[2], 2):
                    px[lx, er[3] - 1] = pal["dark"] + (255,)
                for lx in range(wr[0], wr[2] - 1, 2):
                    px[lx, wr[3] - 1] = pal["dark"] + (255,)
                for lx in range(nr[0] + 1, nr[2] - 1, 2):
                    px[lx, nr[3] - 1] = pal["dark"] + (255,)

    return img


# ---------------------------------------------------------------------------
# 4. Animations (12 Clips, Curved/Coiled Boa Biomechanics Everywhere!)
# ---------------------------------------------------------------------------
def quantize_len(kfs_by_bone: dict) -> float:
    max_t = 0.0
    for ch_map in kfs_by_bone.values():
        for keys in ch_map.values():
            for t, *_ in keys:
                if t > max_t:
                    max_t = t
    return round(math.ceil(max_t * 24.0 - 1e-6) / 24.0, 4)


def wave_keys(axis: str, amp: float, phase: float, length: float, steps: int = 8,
              bias: float = 0.0, pitch_bias: float = 0.0):
    out = []
    for i in range(steps + 1):
        t = round(length * i / steps, 4)
        v = round(bias + amp * math.sin((i / steps) * math.pi * 2.0 + phase), 2)
        if axis == "x":
            out.append((t, v, 0.0, 0.0))
        elif axis == "y":
            out.append((t, pitch_bias, v, 0.0))
        else:
            out.append((t, pitch_bias, 0.0, v))
    return out


# Natural deep resting S-curve across all 10 posterior joints (~240 deg total bend!)
REST_S_YAWS = [24.0, 28.0, 12.0, -24.0, -34.0, -28.0, -10.0, 24.0, 32.0, 26.0]
SPIRAL_COIL_YAWS = [28.0, 30.0, 32.0, 34.0, 36.0, 38.0, 40.0, 42.0, 44.0, 46.0]


def add_curved_base(bones_dict: dict, yaws: list[float], length: float, sway_amp: float = 0.0,
                    pitch_list: list[float] | None = None, roll_list: list[float] | None = None):
    for i, bname in enumerate(POSTERIOR_BONES):
        y0 = yaws[i]
        p0 = pitch_list[i] if pitch_list else 0.0
        r0 = roll_list[i] if roll_list else 0.0
        if sway_amp > 0.0:
            sign = 1.0 if (i % 2 == 0) else -1.0
            bones_dict[bname] = {
                "rotation": [
                    (0.0, p0, y0, r0),
                    (round(length * 0.5, 4), p0, round(y0 + sign * sway_amp, 2), r0),
                    (length, p0, y0, r0),
                ]
            }
        else:
            bones_dict[bname] = {
                "rotation": [(0.0, p0, y0, r0), (length, p0, y0, r0)]
            }


def build_animations() -> list[dict]:
    anims = []

    def reg(short_name: str, loop_mode: str, length: float, bones_dict: dict):
        anims.append({
            "name": f"animation.titanoboa.{short_name}",
            "loop_mode": loop_mode,
            "length": length,
            "bones": bones_dict,
        })

    # 1. idle (5.0s loop) — deep natural resting S-curve + watchful neck poise + tongue flick
    b_idle = {
        "body": {
            "rotation": [(0.0, 0.0, -8.0, 0.0), (2.5, 0.0, -4.0, 0.0), (5.0, 0.0, -8.0, 0.0)],
            "position": [(0.0, 0.0, 0.0, 0.0), (2.5, 0.0, 0.15, 0.0), (5.0, 0.0, 0.0, 0.0)],
        },
        "neck_1": {"rotation": [(0.0, -12.0, -14.0, 0.0), (2.5, -14.0, -8.0, 0.0), (5.0, -12.0, -14.0, 0.0)]},
        "neck_2": {"rotation": [(0.0, 12.0, 18.0, 0.0), (2.5, 14.0, 10.0, 0.0), (5.0, 12.0, 18.0, 0.0)]},
        "head":   {"rotation": [(0.0, 0.0, 6.0, 0.0), (2.5, -2.0, -6.0, 0.0), (5.0, 0.0, 6.0, 0.0)]},
        "tongue": {
            "position": [(0.0, 0.0, 0.0, 0.0), (1.8, 0.0, 0.0, 0.0), (2.0, 0.0, 0.0, -5.4), (2.5, 0.0, 0.0, -5.4), (2.7, 0.0, 0.0, 0.0), (5.0, 0.0, 0.0, 0.0)],
            "rotation": [(0.0, 0.0, 0.0, 0.0), (2.05, -5.0, 0.0, 0.0), (2.25, 9.0, 0.0, 0.0), (2.45, -5.0, 0.0, 0.0), (2.7, 0.0, 0.0, 0.0), (5.0, 0.0, 0.0, 0.0)],
        },
    }
    add_curved_base(b_idle, REST_S_YAWS, 5.0, sway_amp=4.0)
    reg("idle", "loop", 5.0, b_idle)

    # 2. slither (2.0s loop) — continuous sinuous travelling S-wave across all segments
    b_slither = {
        "body": {
            "position": [(0.0, -2.6, 0.0, 0.0), (0.5, 0.0, 0.1, 0.0), (1.0, 2.6, 0.0, 0.0), (1.5, 0.0, 0.1, 0.0), (2.0, -2.6, 0.0, 0.0)],
            "rotation": wave_keys("y", 16.0, 0.0, 2.0, 8),
        },
        "neck_1": {"rotation": wave_keys("y", 22.0, -0.75, 2.0, 8, pitch_bias=-4.0)},
        "neck_2": {"rotation": wave_keys("y", 20.0, -1.5, 2.0, 8, pitch_bias=4.0)},
        "head":   {"rotation": wave_keys("y", -14.0, -1.5, 2.0, 8)},
        "tongue": {
            "position": [(0.0, 0.0, 0.0, 0.0), (0.8, 0.0, 0.0, 0.0), (1.0, 0.0, 0.0, -5.2), (1.35, 0.0, 0.0, -5.2), (1.5, 0.0, 0.0, 0.0), (2.0, 0.0, 0.0, 0.0)],
            "rotation": [(0.0, 0.0, 0.0, 0.0), (1.05, -5.0, 0.0, 0.0), (1.2, 9.0, 0.0, 0.0), (1.45, 0.0, 0.0, 0.0), (2.0, 0.0, 0.0, 0.0)],
        },
    }
    for i, bn in enumerate(POSTERIOR_BONES):
        amp = 29.0 if i < 5 else 35.0
        b_slither[bn] = {"rotation": wave_keys("y", amp, 0.85 * (i + 1), 2.0, 8)}
    reg("slither", "loop", 2.0, b_slither)

    # 3. slither_fast (1.0s loop) — aggressive high-amplitude pursuit wave, neck raised
    b_fast = {
        "body": {
            "position": [(0.0, -3.8, 0.2, 0.0), (0.25, 0.0, 0.4, 0.0), (0.5, 3.8, 0.2, 0.0), (0.75, 0.0, 0.4, 0.0), (1.0, -3.8, 0.2, 0.0)],
            "rotation": wave_keys("y", 22.0, 0.0, 1.0, 8),
        },
        "neck_1": {"rotation": wave_keys("y", 28.0, -0.8, 1.0, 8, pitch_bias=-12.0)},
        "neck_2": {"rotation": wave_keys("y", 24.0, -1.6, 1.0, 8, pitch_bias=10.0)},
        "head":   {"rotation": wave_keys("y", -18.0, -1.6, 1.0, 8)},
        "jaw":    {"rotation": [(0.0, 12.0, 0.0, 0.0), (0.5, 16.0, 0.0, 0.0), (1.0, 12.0, 0.0, 0.0)]},
    }
    for i, bn in enumerate(POSTERIOR_BONES):
        amp = 37.0 if i < 5 else 42.0
        b_fast[bn] = {"rotation": wave_keys("y", amp, 0.92 * (i + 1), 1.0, 8)}
    reg("slither_fast", "loop", 1.0, b_fast)

    # 4. swim (1.7917s loop) — smooth amphibious water swimming wave
    L_SWIM = 1.7917
    b_swim = {
        "body": {
            "position": [(0.0, -2.0, -0.5, 0.0), (0.45, 0.0, -0.2, 0.0), (0.9, 2.0, -0.5, 0.0), (1.35, 0.0, -0.2, 0.0), (L_SWIM, -2.0, -0.5, 0.0)],
            "rotation": wave_keys("y", 18.0, 0.0, L_SWIM, 8),
        },
        "neck_1": {"rotation": wave_keys("y", 22.0, -0.85, L_SWIM, 8, pitch_bias=-6.0)},
        "neck_2": {"rotation": wave_keys("y", 18.0, -1.7, L_SWIM, 8, pitch_bias=5.0)},
        "head":   {"rotation": wave_keys("y", -14.0, -1.7, L_SWIM, 8)},
    }
    for i, bn in enumerate(POSTERIOR_BONES):
        amp = 32.0 if i < 5 else 40.0
        b_swim[bn] = {"rotation": wave_keys("y", amp, 0.9 * (i + 1), L_SWIM, 8)}
    reg("swim", "loop", L_SWIM, b_swim)

    # 5. coil_rest (5.0s loop) — tight spiral ambush doughnut coil (-ry on neck, +ry on tail curves both ends toward -X!)
    b_coil = {
        "body": {
            "rotation": [(0.0, 0.0, -16.0, 0.0), (2.5, 0.0, -18.0, 0.0), (5.0, 0.0, -16.0, 0.0)],
            "position": [(0.0, 0.0, 0.0, 0.0), (2.5, 0.0, 0.25, 0.0), (5.0, 0.0, 0.0, 0.0)],
        },
        "neck_1": {"rotation": [(0.0, -24.0, -32.0, 0.0), (2.5, -26.0, -34.0, 0.0), (5.0, -24.0, -32.0, 0.0)]},
        "neck_2": {"rotation": [(0.0, 22.0, -34.0, 0.0), (2.5, 24.0, -36.0, 0.0), (5.0, 22.0, -34.0, 0.0)]},
        "head":   {"rotation": [(0.0, 2.0, -18.0, 0.0), (2.5, 0.0, -22.0, 0.0), (5.0, 2.0, -18.0, 0.0)]},
    }
    coil_yaws = [26.0, 30.0, 34.0, 38.0, 42.0, 44.0, 46.0, 48.0, 48.0, 46.0]
    add_curved_base(b_coil, coil_yaws, 5.0, sway_amp=2.0)
    reg("coil_rest", "loop", 5.0, b_coil)

    # 6. sleep (6.0s loop) — deep closed sleeping spiral with heavy head tucked over center coil
    b_sleep = {
        "body": {
            "rotation": [(0.0, 0.0, -18.0, 0.0), (3.0, 0.0, -19.0, 0.0), (6.0, 0.0, -18.0, 0.0)],
            "position": [(0.0, 0.0, 0.0, 0.0), (3.0, 0.0, 0.2, 0.0), (6.0, 0.0, 0.0, 0.0)],
        },
        "neck_1": {"rotation": [(0.0, -22.0, -34.0, 0.0), (3.0, -23.0, -34.0, 0.0), (6.0, -22.0, -34.0, 0.0)]},
        "neck_2": {"rotation": [(0.0, 20.0, -38.0, 0.0), (3.0, 20.0, -38.0, 0.0), (6.0, 20.0, -38.0, 0.0)]},
        "head":   {"rotation": [(0.0, 4.0, -22.0, -4.0), (3.0, 4.0, -22.0, -4.0), (6.0, 4.0, -22.0, -4.0)]},
    }
    sleep_coils = [28.0, 32.0, 36.0, 40.0, 42.0, 46.0, 48.0, 50.0, 50.0, 48.0]
    add_curved_base(b_sleep, sleep_coils, 6.0, sway_amp=1.5)
    reg("sleep", "loop", 6.0, b_sleep)

    # 7. attack_strike (1.25s once) — posterior body stays anchored in tight S-coil while S-loop neck fires forward!
    b_strike = {
        "body": {
            "position": [(0.0, 0.0, 0.0, 0.0), (0.35, 0.0, 0.8, 4.5), (0.58, 0.0, 1.8, -9.0), (0.9, 0.0, 0.5, -2.5), (1.25, 0.0, 0.0, 0.0)],
            "rotation": [(0.0, 0.0, -10.0, 0.0), (0.35, -10.0, -16.0, 0.0), (0.58, 4.0, 0.0, 0.0), (1.25, 0.0, -10.0, 0.0)],
        },
        "neck_1": {
            "rotation": [(0.0, -14.0, -18.0, 0.0), (0.35, -36.0, -42.0, 0.0), (0.58, 4.0, 8.0, 0.0), (1.25, -14.0, -18.0, 0.0)],
        },
        "neck_2": {
            "rotation": [(0.0, 14.0, 24.0, 0.0), (0.35, 30.0, 54.0, 0.0), (0.58, -4.0, -4.0, 0.0), (1.25, 14.0, 24.0, 0.0)],
        },
        "head": {
            "rotation": [(0.0, 0.0, 8.0, 0.0), (0.35, -8.0, 12.0, 0.0), (0.55, 6.0, -4.0, 0.0), (0.75, 4.0, 10.0, 8.0), (1.25, 0.0, 8.0, 0.0)],
        },
        "jaw": {
            "rotation": [(0.0, 0.0, 0.0, 0.0), (0.35, 58.0, 0.0, 0.0), (0.52, 64.0, 0.0, 0.0), (0.62, -2.0, 0.0, 0.0), (1.25, 0.0, 0.0, 0.0)],
        },
    }
    strike_s = [32.0, 36.0, 14.0, -28.0, -38.0, -32.0, -14.0, 26.0, 34.0, 28.0]
    add_curved_base(b_strike, strike_s, 1.25, sway_amp=5.0)
    reg("attack_strike", "once", 1.25, b_strike)

    # 8. constrict_wrap (2.4s loop) — ascending 3D helical boa coils wrapping inward cleanly around prey!
    b_wrap = {
        "body": {
            "position": [(0.0, 0.0, 2.5, 0.0), (1.2, 0.0, 3.0, 0.0), (2.4, 0.0, 2.5, 0.0)],
            "rotation": [(0.0, -6.0, -22.0, 0.0), (1.2, -8.0, -26.0, 0.0), (2.4, -6.0, -22.0, 0.0)],
        },
        "neck_1": {"rotation": [(0.0, -22.0, -36.0, 0.0), (1.2, -26.0, -42.0, 0.0), (2.4, -22.0, -36.0, 0.0)]},
        "neck_2": {"rotation": [(0.0, 16.0, -40.0, 0.0), (1.2, 20.0, -46.0, 0.0), (2.4, 16.0, -40.0, 0.0)]},
        "head":   {"rotation": [(0.0, 8.0, -24.0, 0.0), (1.2, 12.0, -30.0, 0.0), (2.4, 8.0, -24.0, 0.0)]},
        "jaw":    {"rotation": [(0.0, 14.0, 0.0, 0.0), (1.2, 4.0, 0.0, 0.0), (2.4, 14.0, 0.0, 0.0)]},
    }
    wrap_yaws = [32.0, 34.0, 36.0, 38.0, 40.0, 42.0, 42.0, 40.0, 38.0, 36.0]
    wrap_pitches = [-4.0, -4.0, -2.0, 0.0, 2.0, 3.0, 3.0, 2.0, 0.0, 0.0]
    add_curved_base(b_wrap, wrap_yaws, 2.4, sway_amp=5.0, pitch_list=wrap_pitches)
    reg("constrict_wrap", "loop", 2.4, b_wrap)

    # 9. rear_hiss (2.4s once) — towering defensive S-hook neck & coiled posterior base, fangs wide + tongue hiss
    b_hiss = {
        "body": {
            "rotation": [(0.0, 0.0, -8.0, 0.0), (0.55, -14.0, -14.0, 0.0), (1.85, -12.0, -6.0, 0.0), (2.4, 0.0, -8.0, 0.0)],
            "position": [(0.0, 0.0, 0.0, 0.0), (0.55, 0.0, 1.5, 0.0), (1.85, 0.0, 1.2, 0.0), (2.4, 0.0, 0.0, 0.0)],
        },
        "neck_1": {"rotation": [(0.0, -12.0, -14.0, 0.0), (0.55, -42.0, -22.0, 0.0), (1.2, -40.0, 14.0, 0.0), (1.85, -38.0, -14.0, 0.0), (2.4, -12.0, -14.0, 0.0)]},
        "neck_2": {"rotation": [(0.0, 12.0, 18.0, 0.0), (0.55, 32.0, 28.0, 0.0), (1.2, 30.0, -18.0, 0.0), (1.85, 28.0, 22.0, 0.0), (2.4, 12.0, 18.0, 0.0)]},
        "head":   {"rotation": [(0.0, 0.0, 6.0, 0.0), (0.55, -6.0, 8.0, 0.0), (1.2, -4.0, 0.0, 0.0), (2.4, 0.0, 6.0, 0.0)]},
        "jaw":    {"rotation": [(0.0, 0.0, 0.0, 0.0), (0.55, 56.0, 0.0, 0.0), (1.85, 48.0, 0.0, 0.0), (2.4, 0.0, 0.0, 0.0)]},
        "tongue": {
            "position": [(0.0, 0.0, 0.0, 0.0), (0.6, 0.0, 1.5, -3.1), (1.8, 0.0, 1.5, -3.1), (2.2, 0.0, 0.0, 0.0), (2.4, 0.0, 0.0, 0.0)],
            "rotation": [(0.0, 0.0, 0.0, 0.0), (0.8, -34.0, 0.0, 0.0), (1.05, -20.0, 0.0, 0.0), (1.3, -34.0, 0.0, 0.0), (1.55, -20.0, 0.0, 0.0), (2.4, 0.0, 0.0, 0.0)],
        },
    }
    hiss_base = [36.0, 40.0, 18.0, -28.0, -38.0, -32.0, -14.0, 26.0, 34.0, 28.0]
    add_curved_base(b_hiss, hiss_base, 2.4, sway_amp=4.0)
    reg("rear_hiss", "once", 2.4, b_hiss)

    # 10. eat_swallow (3.2083s once) — whole body stays in sinuous S-curve while jaws walk over prey & peristaltic bulge passes down neck!
    L_EAT = 3.2083
    b_eat = {
        "body":   {"rotation": [(0.0, 0.0, -8.0, 0.0), (2.2, -3.0, -6.0, 0.0), (2.7, 3.0, -6.0, 0.0), (L_EAT, 0.0, -8.0, 0.0)]},
        "neck_1": {"rotation": [(0.0, -10.0, -14.0, 0.0), (1.6, -16.0, -10.0, 0.0), (2.2, -6.0, -14.0, 0.0), (L_EAT, -10.0, -14.0, 0.0)]},
        "neck_2": {"rotation": [(0.0, 10.0, 16.0, 0.0), (0.6, 4.0, 20.0, 0.0), (1.2, 16.0, 10.0, 0.0), (1.8, -4.0, 16.0, 0.0), (L_EAT, 10.0, 16.0, 0.0)]},
        "head":   {"rotation": [(0.0, 0.0, 4.0, 0.0), (0.45, 6.0, 12.0, 6.0), (0.95, 6.0, -12.0, -6.0), (1.45, 4.0, 10.0, 4.0), (2.0, -6.0, 0.0, 0.0), (L_EAT, 0.0, 4.0, 0.0)]},
        "jaw":    {"rotation": [(0.0, 0.0, 0.0, 0.0), (0.45, 62.0, 0.0, 0.0), (0.95, 44.0, 0.0, 0.0), (1.45, 28.0, 0.0, 0.0), (1.9, 2.0, 0.0, 0.0), (L_EAT, 0.0, 0.0, 0.0)]},
    }
    add_curved_base(b_eat, REST_S_YAWS, L_EAT, sway_amp=4.0)
    reg("eat_swallow", "once", L_EAT, b_eat)

    # 11. tongue_flick (1.4167s once) — poised curved S-stalk with 3 rapid forked crimson tongue flicks!
    L_FLICK = 1.4167
    b_flick = {
        "body":   {"rotation": [(0.0, 0.0, -8.0, 0.0), (0.7, 0.0, -6.0, 0.0), (L_FLICK, 0.0, -8.0, 0.0)]},
        "neck_1": {"rotation": [(0.0, -14.0, -14.0, 0.0), (0.7, -16.0, -8.0, 0.0), (L_FLICK, -14.0, -14.0, 0.0)]},
        "neck_2": {"rotation": [(0.0, 14.0, 16.0, 0.0), (0.7, 15.0, 10.0, 0.0), (L_FLICK, 14.0, 16.0, 0.0)]},
        "head":   {"rotation": [(0.0, 0.0, 6.0, 0.0), (0.4, 2.0, 12.0, 0.0), (1.0, 2.0, -8.0, 0.0), (L_FLICK, 0.0, 6.0, 0.0)]},
        "jaw":    {"rotation": [(0.0, 0.0, 0.0, 0.0), (0.2, 4.0, 0.0, 0.0), (1.15, 4.0, 0.0, 0.0), (L_FLICK, 0.0, 0.0, 0.0)]},
        "tongue": {
            "position": [(0.0, 0.0, 0.0, 0.0), (0.18, 0.0, 0.0, -5.6), (1.12, 0.0, 0.0, -5.6), (1.35, 0.0, 0.0, 0.0), (L_FLICK, 0.0, 0.0, 0.0)],
            "rotation": [(0.0, 0.0, 0.0, 0.0), (0.25, -6.0, 0.0, 0.0), (0.45, 8.0, 0.0, 0.0), (0.65, -6.0, 0.0, 0.0), (0.85, 8.0, 0.0, 0.0), (1.05, -4.0, 0.0, 0.0), (1.35, 0.0, 0.0, 0.0), (L_FLICK, 0.0, 0.0, 0.0)],
        },
    }
    add_curved_base(b_flick, REST_S_YAWS, L_FLICK, sway_amp=2.0)
    reg("tongue_flick", "once", L_FLICK, b_flick)

    # 12. death (2.4167s hold_on_last_frame) — limp slack S-coils resting flat on side/ground (zero floating segments!)
    L_DEATH = 2.4167
    b_death = {
        "body": {
            "position": [(0.0, 0.0, 0.0, 0.0), (0.8, 0.0, 0.2, 0.0), (L_DEATH, 0.0, -0.5, 0.0)],
            "rotation": [(0.0, 0.0, -8.0, 0.0), (0.8, 0.0, -20.0, 50.0), (1.6, 0.0, -14.0, 85.0), (L_DEATH, 0.0, -12.0, 92.0)],
        },
        "neck_1": {"rotation": [(0.0, -8.0, -10.0, 0.0), (1.2, 0.0, -24.0, -12.0), (L_DEATH, 0.0, -28.0, -18.0)]},
        "neck_2": {"rotation": [(0.0, 8.0, 14.0, 0.0), (1.2, 0.0, -22.0, -18.0), (L_DEATH, 0.0, -26.0, -24.0)]},
        "head":   {"rotation": [(0.0, 0.0, 4.0, 0.0), (1.2, 4.0, 14.0, -16.0), (L_DEATH, 6.0, 18.0, -20.0)]},
        "jaw":    {"rotation": [(0.0, 0.0, 0.0, 0.0), (1.2, 26.0, 0.0, 0.0), (L_DEATH, 22.0, 0.0, 0.0)]},
        "tongue": {
            "position": [(0.0, 0.0, 0.0, 0.0), (1.2, 0.0, 0.8, -3.8), (L_DEATH, 0.0, 0.8, -3.8)],
            "rotation": [(0.0, 0.0, 0.0, 0.0), (L_DEATH, -9.0, 10.0, 0.0)],
        },
    }
    death_yaws = [26.0, 32.0, 18.0, -26.0, -34.0, -28.0, -16.0, 24.0, 32.0, 28.0]
    death_rolls = [-72.0, -12.0, -6.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0]
    for i, bn in enumerate(POSTERIOR_BONES):
        b_death[bn] = {
            "rotation": [
                (0.0, 0.0, REST_S_YAWS[i], 0.0),
                (1.1, 0.0, death_yaws[i] * 0.85, death_rolls[i] * 0.6),
                (L_DEATH, 0.0, death_yaws[i], death_rolls[i]),
            ]
        }
    reg("death", "hold", L_DEATH, b_death)

    for a in anims:
        a["length"] = max(a["length"], quantize_len(a["bones"]))
    return anims


# ---------------------------------------------------------------------------
# 5. Writers & Automated Curvature Validation
# ---------------------------------------------------------------------------
def build_geo_json(uv_map: dict) -> dict:
    bones_dict = {}
    for b in BONE_SPECS:
        rx, ry, rz = b["bb_rot"]
        geo_rot = [round(-rx, 4), round(-ry, 4), round(rz, 4)]
        entry = {"name": b["name"], "pivot": [round(x, 4) for x in b["pivot"]]}
        if b["parent"] is not None:
            entry["parent"] = b["parent"]
        if any(abs(v) > 1e-6 for v in geo_rot):
            entry["rotation"] = geo_rot
        entry["cubes"] = []
        bones_dict[b["name"]] = entry

    for c in CUBES:
        cb = {"origin": c["from"], "size": c["size"], "uv": list(uv_map[c["name"]])}
        if c["inflate"]:
            cb["inflate"] = c["inflate"]
        bones_dict[c["bone"]]["cubes"].append(cb)

    for entry in bones_dict.values():
        if not entry["cubes"]:
            del entry["cubes"]

    return {
        "format_version": "1.12.0",
        "minecraft:geometry": [
            {
                "description": {
                    "identifier": "geometry.titanoboa",
                    "texture_width": TEX_W,
                    "texture_height": TEX_H,
                    "visible_bounds_width": 8,
                    "visible_bounds_height": 4,
                    "visible_bounds_offset": [0, 1.5, 0],
                },
                "bones": [bones_dict[b["name"]] for b in BONE_SPECS],
            }
        ],
    }


def build_animation_json(anims: list[dict]) -> dict:
    anim_out = {}
    for a in anims:
        loop_val = True if a["loop_mode"] == "loop" else ("hold_on_last_frame" if a["loop_mode"] == "hold" else False)
        bones_out = {}
        for bname, ch_map in a["bones"].items():
            bones_out[bname] = {}
            for ch, keys in ch_map.items():
                bones_out[bname][ch] = {
                    str(round(t, 4)): {"vector": [round(x, 3), round(y, 3), round(z, 3)], "lerp_mode": "catmullrom"}
                    for (t, x, y, z) in keys
                }
        anim_out[a["name"]] = {"loop": loop_val, "animation_length": a["length"], "bones": bones_out}
    return {"format_version": "1.8.0", "animations": anim_out}


def build_bbmodel(uv_map: dict, anims: list[dict], textures_meta: list[dict]) -> dict:
    bone_uuids = {b["name"]: make_uuid() for b in BONE_SPECS}
    bone_cubes = {b["name"]: [] for b in BONE_SPECS}
    bone_children_map = {b["name"]: [] for b in BONE_SPECS}
    for b in BONE_SPECS:
        if b["parent"]:
            bone_children_map[b["parent"]].append(b["name"])
    for c in CUBES:
        bone_cubes[c["bone"]].append(c["uuid"])

    def build_outliner_node(bname: str) -> dict:
        b = next(x for x in BONE_SPECS if x["name"] == bname)
        children = list(bone_cubes[bname]) + [build_outliner_node(ch) for ch in bone_children_map[bname]]
        return {
            "name": b["name"],
            "origin": [round(x, 4) for x in b["pivot"]],
            "rotation": [round(x, 4) for x in b["bb_rot"]],
            "color": b["color"],
            "uuid": bone_uuids[bname],
            "export": True,
            "mirror_uv": False,
            "isOpen": True,
            "locked": False,
            "visibility": True,
            "autouv": 0,
            "children": children,
        }

    elements = []
    for c in CUBES:
        uv_off = uv_map[c["name"]]
        elements.append({
            "name": c["name"],
            "box_uv": True,
            "rescale": False,
            "locked": False,
            "from": c["from"],
            "to": c["to"],
            "autouv": 0,
            "color": 0,
            "inflate": c["inflate"],
            "origin": c["origin"],
            "rotation": [0.0, 0.0, 0.0],
            "uv_offset": list(uv_off),
            "faces": bbmodel_faces_dict(c, uv_off),
            "type": "cube",
            "uuid": c["uuid"],
        })

    bb_anims = []
    for idx, a in enumerate(anims):
        animators = {}
        for bname, ch_map in a["bones"].items():
            kfs = []
            for ch, keys in ch_map.items():
                for (t, x, y, z) in keys:
                    kfs.append({
                        "channel": ch,
                        "data_points": [{"x": str(round(x, 3)), "y": str(round(y, 3)), "z": str(round(z, 3))}],
                        "uuid": make_uuid(),
                        "time": round(t, 4),
                        "color": -1,
                        "interpolation": "catmullrom",
                    })
            animators[bone_uuids[bname]] = {"name": bname, "type": "bone", "keyframes": kfs}
        bb_anims.append({
            "uuid": make_uuid(),
            "name": a["name"],
            "loop": "loop" if a["loop_mode"] == "loop" else ("hold" if a["loop_mode"] == "hold" else "once"),
            "override": False,
            "length": a["length"],
            "snapping": 24,
            "selected": (idx == 0),
            "anim_time_update": "",
            "blend_weight": "",
            "start_delay": "",
            "loop_delay": "",
            "animators": animators,
        })

    return {
        "meta": {"format_version": "4.10", "model_format": "geckolib_model", "box_uv": True},
        "name": "titanoboa",
        "model_identifier": "geometry.titanoboa",
        "visible_box": [1, 1, 0],
        "variable_placeholders": "",
        "multi_file_ruleset": "",
        "variable_placeholder_buttons": [],
        "timeline_setups": [],
        "unhandled_root_fields": {},
        "geckolib_modid": "",
        "geckolib_filepath_cache": {},
        "resolution": {"width": TEX_W, "height": TEX_H},
        "elements": elements,
        "outliner": [build_outliner_node("root")],
        "textures": textures_meta,
        "animations": bb_anims,
        "geckolib_model_type": "Entity",
    }


def validate_outputs(geo: dict, anim: dict, bb: dict, uv_map: dict):
    assert geo["format_version"] == "1.12.0"
    g0 = geo["minecraft:geometry"][0]
    assert g0["description"]["identifier"] == "geometry.titanoboa"
    bone_names = {b["name"] for b in g0["bones"]}
    for b in g0["bones"]:
        if "parent" in b:
            assert b["parent"] in bone_names
        for c in b.get("cubes", []):
            assert all(isinstance(s, int) and s >= 1 for s in c["size"])
            u, v = c["uv"]
            w, h, d = c["size"]
            assert 0 <= u and u + 2 * (w + d) <= TEX_W
            assert 0 <= v and v + h + d <= TEX_H

    occupied = {}
    for c in CUBES:
        u, v = uv_map[c["name"]]
        nw, nh = net_size(c["size"])
        for py in range(v, v + nh):
            for px in range(u, u + nw):
                assert (px, py) not in occupied, f"UV overlap at ({px},{py})"
                occupied[(px, py)] = c["name"]

    assert bb["meta"] == {"format_version": "4.10", "model_format": "geckolib_model", "box_uv": True}
    el_uuids = {e["uuid"] for e in bb["elements"]}
    out_c, out_b = set(), set()

    def walk(node):
        if isinstance(node, str):
            out_c.add(node)
        else:
            out_b.add(node["uuid"])
            for ch in node.get("children", []):
                walk(ch)

    for rt in bb["outliner"]:
        walk(rt)
    assert el_uuids == out_c
    for ab in bb["animations"]:
        for uid in ab["animators"]:
            assert uid in out_b
        assert ab["name"] in anim["animations"]

    assert anim["format_version"] == "1.8.0"
    assert len(anim["animations"]) == 12
    # Mandatory snake curvature check across EVERY single animation!
    bend_report = {}
    for aname, adata in anim["animations"].items():
        for bn in adata["bones"]:
            assert bn in bone_names, f"Missing bone {bn} in {aname}"
        # Compute peak total posterior bend across seg_1..tail_tip
        times = sorted({float(tk) for bn in POSTERIOR_BONES for tk in adata["bones"].get(bn, {}).get("rotation", {})})
        max_bend = 0.0
        for tq in (times if times else [0.0]):
            total_y = 0.0
            for bn in POSTERIOR_BONES:
                rot_map = adata["bones"].get(bn, {}).get("rotation", {})
                if not rot_map:
                    continue
                # Nearest keyframe value for validation
                pts = sorted((float(k), v["vector"][1]) for k, v in rot_map.items())
                val = min(pts, key=lambda kv: abs(kv[0] - tq))[1]
                total_y += abs(val)
            max_bend = max(max_bend, total_y)
        assert max_bend >= 120.0, f"Animation {aname} is too straight! total_y={max_bend}"
        bend_report[aname.split(".")[-1]] = round(max_bend, 1)

    assert len(bb["textures"]) == 7
    for t in bb["textures"]:
        raw = base64.b64decode(t["source"].split(",", 1)[1])
        im = Image.open(io.BytesIO(raw))
        assert im.size == (TEX_W, TEX_H) and im.mode == "RGBA"
    return bend_report


UV_ATLAS = {}


def main():
    global UV_ATLAS
    os.makedirs(TEX_DIR, exist_ok=True)
    build_geometry_cubes()
    UV_ATLAS = pack_uvs()

    variants = [
        ("male", False),
        ("male_sleeping", True),
        ("female", False),
        ("female_sleeping", True),
        ("juvenile", False),
        ("anaconda", False),
        ("skeleton", False),
    ]
    textures_meta = []
    for idx, (vname, is_sleep) in enumerate(variants):
        fname = f"titanoboa_{vname}.png"
        fpath = os.path.join(TEX_DIR, fname)
        im = render_variant_texture(vname, sleeping=is_sleep)
        im.save(fpath)
        buf = io.BytesIO()
        im.save(buf, format="PNG")
        b64 = "data:image/png;base64," + base64.b64encode(buf.getvalue()).decode("utf-8")
        textures_meta.append({
            "path": "",
            "name": fname,
            "folder": "",
            "namespace": "",
            "id": str(idx),
            "group": "",
            "width": TEX_W,
            "height": TEX_H,
            "uv_width": TEX_W,
            "uv_height": TEX_H,
            "particle": (idx == 0),
            "use_as_default": (idx == 0),
            "layers_enabled": False,
            "sync_to_project": "",
            "render_mode": "default",
            "render_sides": "auto",
            "frame_time": 1,
            "frame_order_type": "loop",
            "frame_order": "",
            "frame_interpolate": False,
            "visible": True,
            "internal": True,
            "saved": True,
            "uuid": make_uuid(),
            "relative_path": "",
            "source": b64,
        })

    anims = build_animations()
    geo = build_geo_json(UV_ATLAS)
    anim_json = build_animation_json(anims)
    bb = build_bbmodel(UV_ATLAS, anims, textures_meta)
    anim_data = {
        "animations": {
            "animation.titanoboa.slither": {"blocks_per_second": 1.1},
            "animation.titanoboa.slither_fast": {"blocks_per_second": 2.4},
            "animation.titanoboa.swim": {"blocks_per_second": 2.2},
        }
    }

    bend_report = validate_outputs(geo, anim_json, bb, UV_ATLAS)

    with open(os.path.join(OUT_DIR, "titanoboa.geo.json"), "w", encoding="utf-8") as f:
        json.dump(geo, f, indent=2)
    with open(os.path.join(OUT_DIR, "titanoboa.animation.json"), "w", encoding="utf-8") as f:
        json.dump(anim_json, f, indent=2)
    with open(os.path.join(OUT_DIR, "titanoboa.bbmodel"), "w", encoding="utf-8") as f:
        json.dump(bb, f, indent=2)
    with open(os.path.join(OUT_DIR, "titanoboa_anim_data.json"), "w", encoding="utf-8") as f:
        json.dump(anim_data, f, indent=2)

    max_uv_y = max(UV_ATLAS[c["name"]][1] + net_size(c["size"])[1] for c in CUBES)
    print(json.dumps({
        "status": "OK",
        "out_dir": OUT_DIR,
        "bones": len(BONE_SPECS),
        "cubes": len(CUBES),
        "animations": len(anims),
        "textures": len(textures_meta),
        "atlas_used_height": max_uv_y,
        "total_spine_bend_deg": bend_report,
    }, indent=2))


if __name__ == "__main__":
    main()
