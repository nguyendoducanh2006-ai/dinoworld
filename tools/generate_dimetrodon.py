# -*- coding: utf-8 -*-
"""Generate the Dimetrodon GeckoLib Animated Model asset set.

Output (models/dimetrodon/):
  dimetrodon.geo.json            Bedrock/GeckoLib 1.12.0 geometry (22 bones, box-UV)
  dimetrodon.animation.json      Bedrock/GeckoLib 1.8.0 animations (12 clips, catmullrom)
  dimetrodon.bbmodel             Blockbench 4.10 project (geckolib_model, embeds 7 textures + 12 anims)
  dimetrodon_anim_data.json      Movement animation speed metadata
  textures/                      7 pixel-art 256x256 RGBA variants:
    - dimetrodon_male.png
    - dimetrodon_male_sleeping.png
    - dimetrodon_female.png
    - dimetrodon_female_sleeping.png
    - dimetrodon_juvenile.png
    - dimetrodon_swamp.png
    - dimetrodon_skeleton.png

Visual references (clean-room original geometry & pixel art):
  - Minecraft blocky Dimetrodon anatomy: heavy predatory skull with hinged jaw,
    two-size fangs & serrated cheek teeth, sprawling 2-segment reptilian limbs with
    flat clawed 5-toed feet, soaring multi-panel stepped & scalloped dorsal sail with
    protruding neural spine tips, 4-segment tapering tail.
  - Jurassic World Dominion / Evolution 2 aesthetics: olive-charcoal & ochre-tan hides,
    dorsal osteoderm scute rows, burnt crimson-orange / bronze / moss sail gradients
    with dark bands, amber slit-pupil eyes, dark premaxillary fang notch & dentition.
"""

from __future__ import annotations

import base64
import copy
import io
import json
import math
import os
import random
import sys
import uuid
from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
OUT_DIR = os.path.join(ROOT, "models", "dimetrodon")
TEX_DIR = os.path.join(OUT_DIR, "textures")

TEX_W = 256
TEX_H = 256
PAD = 1

# Deterministic UUID generator so regenerated files have clean diffable UUIDs
_RNG_UUID = random.Random(20261123)


def make_uuid() -> str:
    b = bytearray(_RNG_UUID.getrandbits(8) for _ in range(16))
    b[6] = (b[6] & 0x0F) | 0x40
    b[8] = (b[8] & 0x3F) | 0x80
    return str(uuid.UUID(bytes=bytes(b)))


# ---------------------------------------------------------------------------
# 1. Forward Kinematics & Ground-Snap Math (Three.js / Bedrock ZYX Euler)
# ---------------------------------------------------------------------------
def rot_matrix_zyx(rx_deg: float, ry_deg: float, rz_deg: float):
    rx, ry, rz = map(math.radians, (rx_deg, ry_deg, rz_deg))
    cx, sx = math.cos(rx), math.sin(rx)
    cy, sy = math.cos(ry), math.sin(ry)
    cz, sz = math.cos(rz), math.sin(rz)
    return [
        [cy * cz, cz * sx * sy - cx * sz, cx * cz * sy + sx * sz],
        [cy * sz, cx * cz + sx * sy * sz, cx * sy * sz - cz * sx],
        [-sy,     cy * sx,                cx * cy],
    ]


def mat_vec(M, v):
    return [
        M[0][0] * v[0] + M[0][1] * v[1] + M[0][2] * v[2],
        M[1][0] * v[0] + M[1][1] * v[1] + M[1][2] * v[2],
        M[2][0] * v[0] + M[2][1] * v[1] + M[2][2] * v[2],
    ]


# ---------------------------------------------------------------------------
# 2. Rig & Cube Construction (22 Bones)
# ---------------------------------------------------------------------------
# Bone rotations are defined in Blockbench / Three.js rest space [rx, ry, rz].
# On .geo.json export, Blockbench converts static bone rotations to [-rx, -ry, rz].
BONE_SPECS = [
    {"name": "root",             "parent": None,               "pivot": [0.0, 0.0, 0.0],     "bb_rot": [0.0, 0.0, 0.0],   "color": 4},
    {"name": "body",             "parent": "root",             "pivot": [0.0, 9.0, 2.0],     "bb_rot": [0.0, 0.0, 0.0],   "color": 0},
    {"name": "sail",             "parent": "body",             "pivot": [0.0, 14.0, 0.0],    "bb_rot": [0.0, 0.0, 0.0],   "color": 2},
    {"name": "neck",             "parent": "body",             "pivot": [0.0, 10.0, -13.0],  "bb_rot": [0.0, 0.0, 0.0],   "color": 3},
    {"name": "head",             "parent": "neck",             "pivot": [0.0, 10.6, -18.5],  "bb_rot": [0.0, 0.0, 0.0],   "color": 5},
    {"name": "jaw",              "parent": "head",             "pivot": [0.0, 7.6, -19.0],   "bb_rot": [2.0, 0.0, 0.0],   "color": 6},
    {"name": "tail_1",           "parent": "body",             "pivot": [0.0, 8.8, 9.5],     "bb_rot": [0.0, 0.0, 0.0],   "color": 7},
    {"name": "tail_2",           "parent": "tail_1",           "pivot": [0.0, 8.2, 18.5],    "bb_rot": [0.0, 0.0, 0.0],   "color": 7},
    {"name": "tail_3",           "parent": "tail_2",           "pivot": [0.0, 7.6, 26.5],    "bb_rot": [0.0, 0.0, 0.0],   "color": 7},
    {"name": "tail_4",           "parent": "tail_3",           "pivot": [0.0, 7.1, 34.5],    "bb_rot": [0.0, 0.0, 0.0],   "color": 7},
    # Sprawling forelimbs (upper arm drops 14 deg outward; forearm straightens +14 deg; feet flat + splayed outward)
    {"name": "front_leg_right",  "parent": "body",             "pivot": [5.5, 7.8, -9.5],    "bb_rot": [0.0, 0.0, -14.0], "color": 1},
    {"name": "front_shin_right", "parent": "front_leg_right",  "pivot": [9.5, 7.8, -9.5],    "bb_rot": [0.0, 0.0, 14.0],  "color": 1},
    {"name": "front_foot_right", "parent": "front_shin_right", "pivot": [9.5, 2.0, -9.5],    "bb_rot": [0.0, 10.0, 0.0],  "color": 1},
    {"name": "front_leg_left",   "parent": "body",             "pivot": [-5.5, 7.8, -9.5],   "bb_rot": [0.0, 0.0, 14.0],  "color": 3},
    {"name": "front_shin_left",  "parent": "front_leg_left",   "pivot": [-9.5, 7.8, -9.5],   "bb_rot": [0.0, 0.0, -14.0], "color": 3},
    {"name": "front_foot_left",  "parent": "front_shin_left",  "pivot": [-9.5, 2.0, -9.5],   "bb_rot": [0.0, -10.0, 0.0], "color": 3},
    # Sprawling hindlimbs (thigh drops 14 deg outward; shin straightens +14 deg so all 4 feet match height to 0.000)
    {"name": "hind_leg_right",   "parent": "body",             "pivot": [5.0, 7.8, 7.0],     "bb_rot": [0.0, 0.0, -14.0], "color": 1},
    {"name": "hind_shin_right",  "parent": "hind_leg_right",   "pivot": [9.0, 7.8, 7.0],     "bb_rot": [0.0, 0.0, 14.0],  "color": 1},
    {"name": "hind_foot_right",  "parent": "hind_shin_right",  "pivot": [9.0, 2.0, 7.0],     "bb_rot": [0.0, 14.0, 0.0],  "color": 1},
    {"name": "hind_leg_left",    "parent": "body",             "pivot": [-5.0, 7.8, 7.0],    "bb_rot": [0.0, 0.0, 14.0],  "color": 3},
    {"name": "hind_shin_left",   "parent": "hind_leg_left",    "pivot": [-9.0, 7.8, 7.0],    "bb_rot": [0.0, 0.0, -14.0], "color": 3},
    {"name": "hind_foot_left",   "parent": "hind_shin_left",   "pivot": [-9.0, 2.0, 7.0],    "bb_rot": [0.0, -14.0, 0.0], "color": 3},
]

CUBES = []


def add_cube(name: str, bone: str, frm: list[float], size: list[int],
             material: str, inflate: float = 0.0, meta: dict | None = None):
    sz = [int(s) for s in size]
    assert all(s >= 1 for s in sz), f"Non-integer/positive size on {name}: {sz}"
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
        "meta": meta or {},
        "uuid": make_uuid(),
    })


def build_geometry_cubes():
    CUBES.clear()

    # --- Pelvis / Rear Torso (body) ---
    add_cube("torso_rear", "body", [-5.5, 4.5, -2.5], [11, 9, 13], "torso")
    add_cube("belly_rear", "body", [-4.5, 3.5, -1.5], [9, 1, 11], "belly")
    add_cube("scute_rear_r", "body", [1.5, 13.5, -1.5], [2, 1, 11], "scute")
    add_cube("scute_rear_l", "body", [-3.5, 13.5, -1.5], [2, 1, 11], "scute")

    # --- Chest / Shoulders (unified under body so torso & sail stay unbroken) ---
    add_cube("torso_chest", "body", [-6.0, 4.8, -14.0], [12, 9, 13], "torso")
    add_cube("belly_chest", "body", [-5.0, 3.8, -13.0], [10, 1, 11], "belly")
    add_cube("scute_chest_r", "body", [1.5, 13.8, -13.0], [2, 1, 11], "scute")
    add_cube("scute_chest_l", "body", [-3.5, 13.8, -13.0], [2, 1, 11], "scute")

    # --- Unified Dorsal Sail (single continuous base + membrane across z = -12 .. +12) ---
    add_cube("sail_base", "sail", [-1.0, 13.4, -12.0], [2, 2, 24], "sail_base")
    add_cube("sail_membrane", "sail", [-0.5, 14.5, -12.0], [1, 16, 24], "sail", meta={"z0": -12.0, "y0": 14.5})

    # --- Neck ---
    add_cube("neck_core", "neck", [-4.5, 6.0, -19.5], [9, 7, 7], "neck")
    add_cube("neck_crest", "neck", [-2.0, 13.0, -19.5], [4, 1, 7], "scute")

    # --- Skull / Upper Jaw / Heterodont Dentition (head) ---
    add_cube("skull_cranium", "head", [-4.0, 7.0, -24.0], [8, 7, 6], "skull_cranium")
    add_cube("brow_ridge_r", "head", [2.5, 12.8, -24.5], [2, 2, 5], "brow")
    add_cube("brow_ridge_l", "head", [-4.5, 12.8, -24.5], [2, 2, 5], "brow")
    add_cube("snout_upper", "head", [-3.0, 7.4, -31.0], [6, 6, 7], "snout_upper")
    add_cube("snout_crest", "head", [-1.5, 13.4, -30.5], [3, 1, 7], "brow")
    add_cube("upper_palate", "head", [-2.5, 7.2, -30.5], [5, 1, 11], "mouth")
    # Two-measure dentition: large canine fangs up front, smaller cheek teeth behind, on left/right + front arcades
    add_cube("fangs_upper_r", "head", [2.0, 5.4, -30.8], [1, 2, 3], "fangs")
    add_cube("fangs_upper_l", "head", [-3.0, 5.4, -30.8], [1, 2, 3], "fangs")
    add_cube("fangs_upper_front", "head", [-2.0, 5.6, -30.8], [4, 2, 1], "fangs")
    add_cube("teeth_upper_r", "head", [2.0, 6.4, -27.8], [1, 1, 6], "teeth")
    add_cube("teeth_upper_l", "head", [-3.0, 6.4, -27.8], [1, 1, 6], "teeth")

    # --- Lower Jaw & Teeth (jaw) ---
    add_cube("jaw_back", "jaw", [-3.0, 4.6, -24.0], [6, 3, 5], "jaw")
    add_cube("jaw_front", "jaw", [-2.0, 4.6, -30.0], [4, 3, 6], "jaw")
    add_cube("tongue", "jaw", [-1.5, 7.0, -29.0], [3, 1, 9], "mouth")
    add_cube("teeth_lower_r", "jaw", [1.0, 7.4, -29.8], [1, 2, 8], "fangs_lower")
    add_cube("teeth_lower_l", "jaw", [-2.0, 7.4, -29.8], [1, 2, 8], "fangs_lower")
    add_cube("teeth_lower_front", "jaw", [-1.0, 7.4, -29.8], [2, 2, 1], "fangs_lower")

    # --- Tail (4 progressive tapering segments + dorsal scute ridge) ---
    add_cube("tail_1_core", "tail_1", [-4.0, 5.3, 9.5], [8, 7, 10], "torso")
    add_cube("tail_1_crest", "tail_1", [-1.5, 12.3, 10.0], [3, 1, 9], "scute")
    add_cube("tail_2_core", "tail_2", [-3.0, 5.6, 18.5], [6, 5, 9], "torso")
    add_cube("tail_2_crest", "tail_2", [-1.0, 10.6, 19.0], [2, 1, 8], "scute")
    add_cube("tail_3_core", "tail_3", [-2.0, 5.7, 26.5], [4, 4, 9], "torso")
    add_cube("tail_3_crest", "tail_3", [-1.0, 9.7, 27.0], [2, 1, 8], "scute")
    add_cube("tail_4_core", "tail_4", [-1.5, 5.6, 34.5], [3, 3, 9], "torso")

    # --- Forelimbs (sprawling upper arm, sturdy elbow/forearm, broad 5-toed clawed foot) ---
    add_cube("front_upper_r", "front_leg_right", [4.5, 5.8, -11.5], [6, 4, 4], "limb")
    add_cube("front_forearm_r", "front_shin_right", [8.0, 1.8, -11.0], [3, 7, 3], "limb")
    add_cube("front_foot_r_cube", "front_foot_right", [7.5, 0.8, -13.5], [4, 2, 6], "foot")

    add_cube("front_upper_l", "front_leg_left", [-10.5, 5.8, -11.5], [6, 4, 4], "limb")
    add_cube("front_forearm_l", "front_shin_left", [-11.0, 1.8, -11.0], [3, 7, 3], "limb")
    add_cube("front_foot_l_cube", "front_foot_left", [-11.5, 0.8, -13.5], [4, 2, 6], "foot")

    # --- Hindlimbs (heavy thigh, stout calf, broad flat clawed hind foot) ---
    add_cube("hind_upper_r", "hind_leg_right", [4.0, 5.8, 4.5], [6, 4, 5], "limb")
    add_cube("hind_calf_r", "hind_shin_right", [7.5, 1.8, 5.0], [3, 7, 4], "limb")
    add_cube("hind_foot_r_cube", "hind_foot_right", [7.0, 0.8, 3.0], [4, 2, 6], "foot")

    add_cube("hind_upper_l", "hind_leg_left", [-10.0, 5.8, 4.5], [6, 4, 5], "limb")
    add_cube("hind_calf_l", "hind_shin_left", [-10.5, 1.8, 5.0], [3, 7, 4], "limb")
    add_cube("hind_foot_l_cube", "hind_foot_left", [-11.0, 0.8, 3.0], [4, 2, 6], "foot")


def ground_snap_all():
    """Shift all bone pivots and cubes in Y so lowest foot corner sits at y = 0.000."""
    bones = {b["name"]: b for b in BONE_SPECS}

    def world_min_y_for_cube(c) -> float:
        chain = []
        cur = c["bone"]
        while cur:
            chain.append(bones[cur])
            cur = bones[cur]["parent"]
        chain.reverse()
        f, t = c["from"], c["to"]
        corners = [[(f[0] if ix == 0 else t[0]), (f[1] if iy == 0 else t[1]), (f[2] if iz == 0 else t[2])]
                   for ix in (0, 1) for iy in (0, 1) for iz in (0, 1)]
        ys = []
        for p in corners:
            pt = list(p)
            for bn in reversed(chain):
                piv = bn["pivot"]
                rx, ry, rz = bn["bb_rot"]
                M = rot_matrix_zyx(rx, ry, rz)
                rel = [pt[i] - piv[i] for i in range(3)]
                rot = mat_vec(M, rel)
                pt = [piv[i] + rot[i] for i in range(3)]
            ys.append(pt[1])
        return min(ys)

    foot_cubes = [c for c in CUBES if c["material"] == "foot"]
    min_y = min(world_min_y_for_cube(c) for c in foot_cubes)
    dy = round(-min_y, 4)

    for b in BONE_SPECS:
        if b["name"] != "root":
            b["pivot"][1] = round(b["pivot"][1] + dy, 4)
    for c in CUBES:
        c["from"][1] = round(c["from"][1] + dy, 4)
        c["to"][1] = round(c["to"][1] + dy, 4)
        c["origin"][1] = round(c["origin"][1] + dy, 4)
        if "y0" in c["meta"]:
            c["meta"]["y0"] = round(c["meta"]["y0"] + dy, 4)

    # Verify per foot min_y after snap
    post_mins = {c["name"]: round(world_min_y_for_cube(c), 4) for c in foot_cubes}
    return dy, post_mins


# ---------------------------------------------------------------------------
# 3. Box-UV Shelf Packing (1:1 inside 256x256)
# ---------------------------------------------------------------------------
def net_size(size: list[int]) -> tuple[int, int]:
    w, h, d = size
    return (2 * (w + d), h + d)


def pack_uvs() -> dict[str, tuple[int, int]]:
    # Group visually identical structural symmetries? Keeping unique UVs for every cube
    # allows fully independent, artifact-free L/R eye, claw, and scute painting!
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
    # In Blockbench .bbmodel, "up" and "down" store flipped U/V corners matching sarcosuchus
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
# 4. Sail Arch Curve & Anatomical Pixel Art Texture Painter
# ---------------------------------------------------------------------------
def sail_height_at_z(z: float) -> float:
    """Smooth iconic Dimetrodon sail silhouette above y=14.5 across z in [-12, 11.5].
    Peaks around z = -1.5 (height ~14.8 px above panel bottom -> total top ~29.3).
    Includes periodic neural spine rib ray heights and scalloped webbing notches!
    """
    # Map z from [-12.0, 11.5] to normalized u in [-1, 1], peak shifted slightly forward
    if z <= -1.5:
        t = (z - (-1.5)) / (-12.0 - (-1.5))  # 0 at apex, 1 at front edge z=-12
        arch = 14.8 * (1.0 - (t ** 1.75)) + 2.5
    else:
        t = (z - (-1.5)) / (11.5 - (-1.5))   # 0 at apex, 1 at back edge z=11.5
        arch = 14.8 * (1.0 - (t ** 1.65)) + 2.5
    return max(2.0, arch)


PALETTES = {
    "male": dict(
        base=(76, 82, 64),       # Jurassic World Dominion olive-charcoal grey-green
        dark=(46, 50, 40),       # Dark slate shading & spots
        scute=(38, 36, 30),      # Dark dorsal osteoderms
        belly=(196, 186, 158),   # Pale cream-beige underbelly
        sail_base=(56, 42, 34),  # Dark sail root
        sail_mid=(164, 58, 34),  # Deep burnt crimson-orange webbing
        sail_top=(204, 86, 40),  # Vivid rust-amber upper webbing
        sail_band=(58, 34, 28),  # Dark horizontal mottling across sail
        spine=(36, 28, 24),      # Dark bony neural spine shafts
        eye=(242, 162, 28),      # Sharp amber eye
        pupil=(18, 16, 14),
        eyelid=(58, 62, 48),
        mouth=(162, 68, 72),     # Pink gums & tongue
        tooth=(240, 234, 214),   # Ivory teeth
        claw=(28, 24, 22),
        spots="dark",
    ),
    "female": dict(
        base=(134, 118, 76),     # JWE2 Biosyn warm golden-ochre / olive-tan
        dark=(86, 76, 48),
        scute=(68, 56, 36),
        belly=(214, 202, 168),
        sail_base=(84, 64, 42),
        sail_mid=(176, 126, 62), # Warm bronze-amber sail
        sail_top=(208, 160, 82),
        sail_band=(90, 68, 40),
        spine=(52, 40, 28),
        eye=(232, 188, 44),
        pupil=(18, 16, 14),
        eyelid=(108, 94, 60),
        mouth=(156, 74, 78),
        tooth=(238, 232, 212),
        claw=(36, 30, 24),
        spots="pale",
    ),
    "juvenile": dict(
        base=(118, 134, 92),     # Brighter sage-tan juvenile hide
        dark=(74, 88, 58),
        scute=(58, 68, 44),
        belly=(222, 214, 184),
        sail_base=(88, 66, 48),
        sail_mid=(214, 108, 56), # Vibrant coral-amber young sail
        sail_top=(236, 148, 74),
        sail_band=(112, 64, 42),
        spine=(56, 38, 28),
        eye=(248, 198, 48),
        pupil=(16, 14, 12),
        eyelid=(96, 110, 74),
        mouth=(172, 82, 88),
        tooth=(246, 242, 228),
        claw=(44, 38, 32),
        spots="pale",
    ),
    "swamp": dict(
        base=(56, 72, 66),       # Deep marsh slate-moss hide
        dark=(34, 46, 42),
        scute=(28, 36, 32),
        belly=(168, 174, 152),
        sail_base=(40, 56, 52),
        sail_mid=(76, 116, 102), # Teal-moss lower/mid sail
        sail_top=(202, 106, 42), # Copper-orange upper rim warning flare
        sail_band=(42, 48, 40),
        spine=(28, 30, 26),
        eye=(226, 192, 46),
        pupil=(16, 14, 12),
        eyelid=(44, 58, 52),
        mouth=(150, 68, 74),
        tooth=(234, 228, 206),
        claw=(24, 24, 22),
        spots="dark",
    ),
}


def clamp_rgb(r: float, g: float, b: float) -> tuple[int, int, int]:
    return (max(0, min(255, int(r))), max(0, min(255, int(g))), max(0, min(255, int(b))))


def shade(col: tuple[int, int, int], f: float) -> tuple[int, int, int, int]:
    return clamp_rgb(col[0] * f, col[1] * f, col[2] * f) + (255,)


def lerp_rgb(a: tuple[int, int, int], b: tuple[int, int, int], t: float) -> tuple[int, int, int]:
    t = max(0.0, min(1.0, t))
    return clamp_rgb(a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, a[2] + (b[2] - a[2]) * t)


def fill_scale_noise(img: Image.Image, rect: tuple[int, int, int, int],
                     base: tuple[int, int, int], rnd: random.Random,
                     dark_spots: tuple[int, int, int] | None = None,
                     spot_mode: str = "dark", grad_top_bottom: tuple[int, int, int] | None = None):
    x0, y0, x1, y1 = rect
    w = max(1, x1 - x0)
    h = max(1, y1 - y0)
    px = img.load()
    for yy in range(y0, y1):
        ty = (yy - y0) / max(1, h - 1) if h > 1 else 0.5
        row_col = lerp_rgb(base, grad_top_bottom, ty) if grad_top_bottom else base
        for xx in range(x0, x1):
            jitter = ((xx * 13 + yy * 29) % 13 - 6) * 1.4
            if (xx + yy) % 2 == 0:
                jitter += 3.0
            c = clamp_rgb(row_col[0] + jitter, row_col[1] + jitter, row_col[2] + jitter)
            px[xx, yy] = c + (255,)

    if dark_spots and w >= 4 and h >= 4:
        count = max(1, (w * h) // 24)
        for _ in range(count):
            sx = rnd.randint(x0, max(x0, x1 - 2))
            sy = rnd.randint(y0 + 1, max(y0 + 1, y1 - 2))
            col = shade(base, 1.24) if spot_mode == "pale" else shade(dark_spots, 0.92)
            px[sx, sy] = col
            if sx + 1 < x1 and rnd.random() < 0.6:
                px[sx + 1, sy] = col


def paint_sail_panel(img: Image.Image, c: dict, uv_offset: tuple[int, int],
                     pal: dict, is_skeleton: bool = False):
    """Paint continuous arched scalloped sail with neural spine shafts and protruding tips."""
    r = face_rects_px(c, uv_offset)
    w, h, d = c["size"]
    z_start = c["meta"]["z0"]  # Cube start in world Z (-12 .. +11.5)
    px = img.load()

    # For east face (x0..x1 = u..u+d): right edge (x1-1) corresponds to -Z (z_start),
    # left edge (x0) corresponds to +Z (z_start + d).
    # For west face (x0..x1 = u+d+w..u+2d+w): left edge (x0) corresponds to -Z (z_start),
    # right edge (x1-1) corresponds to +Z (z_start + d).
    # Top row y0 is cube top (+Y), bottom row (y0+h-1) is cube bottom (y_bot).
    def paint_side_face(rect, flip_z: bool):
        x0, y0, x1, y1 = rect
        for lx in range(d):
            px_x = (x1 - 1 - lx) if flip_z else (x0 + lx)
            world_z = z_start + lx + 0.5
            # Integer cell index in world Z (0 at z=-12..-11 -> center -11.5); every even index is a spine ray (12 evenly spaced ribs!)
            cell_z = int(round(world_z - 0.5))
            is_spine = (cell_z % 2) == 0
            base_h = sail_height_at_z(world_z)
            # Neural spine shaft extends 1 px taller than scalloped webbing valleys
            max_h = (base_h + 1.0) if is_spine else (base_h - 0.8)
            for ly in range(h):
                py = y0 + ly
                h_from_bot = (h - 1 - ly) + 0.5  # 0.5 at bottom row, h-0.5 at top row
                if h_from_bot > max_h:
                    px[px_x, py] = (0, 0, 0, 0)
                    continue
                if is_skeleton:
                    if is_spine:
                        f = 0.92 + 0.08 * math.sin(ly * 0.4)
                        px[px_x, py] = shade((222, 214, 192), f)
                    else:
                        px[px_x, py] = (0, 0, 0, 0)
                    continue

                t_h = h_from_bot / max(1.0, max_h)
                if is_spine:
                    col = lerp_rgb(pal["spine"], shade(pal["spine"], 0.78)[:3], t_h * 0.4)
                    # Tip highlight on top pixel of spine
                    if h_from_bot > max_h - 1.2:
                        col = clamp_rgb(col[0] + 28, col[1] + 24, col[2] + 20)
                else:
                    if t_h < 0.25:
                        col = lerp_rgb(pal["sail_base"], pal["sail_mid"], t_h / 0.25)
                    else:
                        col = lerp_rgb(pal["sail_mid"], pal["sail_top"], (t_h - 0.25) / 0.75)
                    # Horizontal mottled / tiger banding across sail
                    band = math.sin(h_from_bot * 1.15 + world_z * 0.25)
                    if band > 0.62 and t_h > 0.22:
                        col = lerp_rgb(col, pal["sail_band"], 0.68)
                    # Subtle leathery cell texture
                    tex_j = ((lx * 19 + ly * 23) % 9) - 4
                    col = clamp_rgb(col[0] + tex_j, col[1] + tex_j, col[2] + tex_j)
                px[px_x, py] = col + (255,)

    paint_side_face(r["east"], flip_z=True)
    paint_side_face(r["west"], flip_z=False)

    # Front/back narrow vertical edges (north = z_start, south = z_start + d)
    for face_name, edge_z in (("north", z_start + 0.5), ("south", z_start + d - 0.5)):
        x0, y0, x1, y1 = r[face_name]
        eh = sail_height_at_z(edge_z) - 0.5
        for ly in range(h):
            h_from_bot = (h - 1 - ly) + 0.5
            for px_x in range(x0, x1):
                if h_from_bot > eh or is_skeleton:
                    px[px_x, y0 + ly] = (0, 0, 0, 0)
                else:
                    t_h = h_from_bot / max(1.0, eh)
                    col = lerp_rgb(pal["sail_base"], pal["sail_top"], t_h)
                    px[px_x, y0 + ly] = col + (255,)

    # Transparent "up" face so no solid rectangular lid hovers over the scalloped curve;
    # "down" sits anchored on sail_base
    for rx in range(r["up"][0], r["up"][2]):
        for ry in range(r["up"][1], r["up"][3]):
            px[rx, ry] = (0, 0, 0, 0)
    down_col = (0, 0, 0, 0) if is_skeleton else pal["sail_base"] + (255,)
    for rx in range(r["down"][0], r["down"][2]):
        for ry in range(r["down"][1], r["down"][3]):
            px[rx, ry] = down_col


def paint_skeleton_cube(img: Image.Image, c: dict, uv_offset: tuple[int, int]):
    r = face_rects_px(c, uv_offset)
    mat = c["material"]
    px = img.load()
    bone_ivory = (224, 218, 198)
    bone_dark = (164, 156, 138)
    socket = (22, 20, 18, 255)

    if mat == "sail":
        paint_sail_panel(img, c, uv_offset, {}, is_skeleton=True)
        return

    if mat in ("mouth", "belly"):
        # Rib/belly cage transparent or dark shadow for skeleton
        for fn, rect in r.items():
            for y in range(rect[1], rect[3]):
                for x in range(rect[0], rect[2]):
                    if mat == "belly" and (y % 2 == 0) and fn == "down":
                        px[x, y] = bone_dark + (255,)
                    else:
                        px[x, y] = (0, 0, 0, 0)
        return

    if mat in ("fangs", "fangs_lower", "teeth"):
        paint_teeth_cube(img, c, uv_offset, bone_ivory)
        return

    for fn, rect in r.items():
        x0, y0, x1, y1 = rect
        rw, rh = x1 - x0, y1 - y0
        for y in range(y0, y1):
            for x in range(x0, x1):
                j = ((x * 11 + y * 17) % 11) - 5
                col = clamp_rgb(bone_ivory[0] + j, bone_ivory[1] + j, bone_ivory[2] + j)
                if c["name"] in ("torso_chest", "torso_rear") and fn in ("east", "west"):
                    # Ribcage vertical stripes
                    lx = x - x0
                    if lx % 2 == 1 and y0 + 1 <= y < y1 - 1:
                        px[x, y] = (34, 30, 28, 255)
                        continue
                if mat == "foot" and fn in ("north", "east", "west") and y >= y1 - 1:
                    col = bone_dark
                px[x, y] = col + (255,)

    if mat == "skull_cranium":
        # Eye & temporal fenestra sockets on east & west
        er, wr = r["east"], r["west"]
        # east: front is near right (er[2]-2)
        for dx, dy in [(-2, 2), (-3, 2), (-2, 3), (-3, 3)]:
            px[er[2] + dx, er[1] + dy] = socket
            px[er[0] + 1, er[1] + 2 + (dy - 2)] = socket
        # west: front is near left (wr[0]+1)
        for dx, dy in [(1, 2), (2, 2), (1, 3), (2, 3)]:
            px[wr[0] + dx, wr[1] + dy] = socket
            px[wr[2] - 2, wr[1] + 2 + (dy - 2)] = socket
    elif mat == "snout_upper":
        er, wr = r["east"], r["west"]
        px[er[2] - 2, er[1] + 1] = socket
        px[wr[0] + 1, wr[1] + 1] = socket


def paint_teeth_cube(img: Image.Image, c: dict, uv_offset: tuple[int, int],
                     tooth_col: tuple[int, int, int]):
    r = face_rects_px(c, uv_offset)
    mat = c["material"]
    px = img.load()
    # Clear whole UV net to transparent first so inner/top caps aren't solid blocks
    for rect in r.values():
        for y in range(rect[1], rect[3]):
            for x in range(rect[0], rect[2]):
                px[x, y] = (0, 0, 0, 0)

    is_upper = mat in ("fangs", "teeth")
    is_fang = mat in ("fangs", "fangs_lower")
    tip = clamp_rgb(tooth_col[0] + 10, tooth_col[1] + 10, tooth_col[2] + 10) + (255,)
    root_col = shade(tooth_col, 0.88)

    for fn in ("east", "west", "north", "south"):
        x0, y0, x1, y1 = r[fn]
        w, h = x1 - x0, y1 - y0
        for lx in range(w):
            # Alternate sharp teeth & transparent notches
            if (lx % 2) == 1 and w >= 2:
                continue
            for ly in range(h):
                py = y0 + ly
                if is_upper:
                    # Upper teeth hang down from top (ly=0 is root, ly=h-1 is tip)
                    if is_fang or ly == 0:
                        px[x0 + lx, py] = tip if ly == h - 1 else root_col
                else:
                    # Lower teeth rise up from bottom (ly=h-1 is root, ly=0 is tip)
                    if is_fang or ly == h - 1:
                        px[x0 + lx, py] = tip if ly == 0 else root_col


def render_variant_texture(variant_name: str, sleeping: bool = False) -> Image.Image:
    img = Image.new("RGBA", (TEX_W, TEX_H), (0, 0, 0, 0))
    rnd = random.Random(hash(variant_name) & 0xFFFF)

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

        if mat == "sail":
            paint_sail_panel(img, c, uv_off, pal, is_skeleton=False)
            continue
        if mat in ("fangs", "fangs_lower", "teeth"):
            paint_teeth_cube(img, c, uv_off, pal["tooth"])
            continue

        if mat == "torso" or mat == "neck":
            for fn, rect in r.items():
                if fn == "down":
                    fill_scale_noise(img, rect, pal["belly"], rnd)
                elif fn == "up":
                    fill_scale_noise(img, rect, pal["dark"], rnd)
                else:
                    fill_scale_noise(
                        img, rect, pal["base"], rnd,
                        dark_spots=pal["dark"], spot_mode=pal["spots"],
                        grad_top_bottom=lerp_rgb(pal["base"], pal["belly"], 0.55)
                    )
        elif mat == "belly":
            for fn, rect in r.items():
                fill_scale_noise(img, rect, pal["belly"], rnd)
                if fn == "down":
                    for y in range(rect[1], rect[3], 2):
                        for x in range(rect[0], rect[2]):
                            px[x, y] = shade(pal["belly"], 0.90)
        elif mat == "scute" or mat == "sail_base":
            for fn, rect in r.items():
                col = pal["scute"] if mat == "scute" else pal["sail_base"]
                fill_scale_noise(img, rect, col, rnd)
                if fn in ("up", "east", "west"):
                    for y in range(rect[1], rect[3]):
                        for x in range(rect[0], rect[2]):
                            if (x + y) % 3 == 0:
                                px[x, y] = shade(col, 0.78)
        elif mat in ("skull_cranium", "snout_upper", "brow", "jaw"):
            top_col = lerp_rgb(pal["base"], pal["dark"], 0.45) if mat != "jaw" else lerp_rgb(pal["base"], pal["dark"], 0.15)
            bot_col = lerp_rgb(pal["base"], pal["belly"], 0.25) if mat == "jaw" else pal["base"]
            for fn, rect in r.items():
                if fn == "down" and mat == "jaw":
                    fill_scale_noise(img, rect, pal["belly"], rnd)
                elif fn == "up" and mat in ("skull_cranium", "snout_upper", "brow"):
                    fill_scale_noise(img, rect, pal["dark"], rnd)
                else:
                    fill_scale_noise(
                        img, rect, top_col, rnd,
                        dark_spots=pal["dark"], spot_mode=pal["spots"],
                        grad_top_bottom=bot_col
                    )
            if mat == "skull_cranium":
                # Eyes painted crisply near upper-front of east (+X, front at x1) and west (-X, front at x0)
                er, wr = r["east"], r["west"]
                # Right eye (east face)
                ex = er[2] - 3
                ey = er[1] + 2
                for dx in range(2):
                    for dy in range(2):
                        px[ex + dx, ey + dy] = shade(pal["dark"], 0.65)
                if sleeping:
                    px[ex, ey + 1] = pal["eyelid"] + (255,)
                    px[ex + 1, ey + 1] = pal["eyelid"] + (255,)
                else:
                    px[ex, ey] = pal["eye"] + (255,)
                    px[ex + 1, ey] = pal["pupil"] + (255,)
                    px[ex, ey + 1] = shade(pal["eye"], 0.85)
                    px[ex + 1, ey + 1] = pal["eye"] + (255,)
                # Left eye (west face)
                wx = wr[0] + 1
                wy = wr[1] + 2
                for dx in range(2):
                    for dy in range(2):
                        px[wx + dx, wy + dy] = shade(pal["dark"], 0.65)
                if sleeping:
                    px[wx, wy + 1] = pal["eyelid"] + (255,)
                    px[wx + 1, wy + 1] = pal["eyelid"] + (255,)
                else:
                    px[wx, wy] = pal["pupil"] + (255,)
                    px[wx + 1, wy] = pal["eye"] + (255,)
                    px[wx, wy + 1] = pal["eye"] + (255,)
                    px[wx + 1, wy + 1] = shade(pal["eye"], 0.85)
            elif mat == "snout_upper":
                # Dark nostrils near front-top of snout
                er, wr = r["east"], r["west"]
                px[er[2] - 2, er[1] + 1] = pal["pupil"] + (255,)
                px[wr[0] + 1, wr[1] + 1] = pal["pupil"] + (255,)
        elif mat == "mouth":
            for rect in r.values():
                fill_scale_noise(img, rect, pal["mouth"], rnd)
        elif mat == "limb":
            for fn, rect in r.items():
                col = pal["belly"] if fn == "down" else pal["base"]
                fill_scale_noise(img, rect, col, rnd, dark_spots=pal["dark"], spot_mode=pal["spots"])
        elif mat == "foot":
            for fn, rect in r.items():
                col = shade(pal["base"], 0.85)[:3] if fn != "down" else pal["belly"]
                fill_scale_noise(img, rect, col, rnd)
                if fn == "north":
                    # Painted dark clawed toe tips along bottom front
                    for x in range(rect[0], rect[2]):
                        if (x - rect[0]) in (0, 2, 3) or (rect[2] - rect[0] == 4 and x % 2 == 0):
                            px[x, rect[3] - 1] = pal["claw"] + (255,)
                elif fn in ("east", "west"):
                    edge_x = (rect[2] - 1) if fn == "east" else rect[0]
                    px[edge_x, rect[3] - 1] = pal["claw"] + (255,)
                    if rect[2] - rect[0] >= 2:
                        px[edge_x, rect[3] - 2] = pal["claw"] + (255,)

    return img


# ---------------------------------------------------------------------------
# 5. Animations (12 Clips, Catmull-Rom, Dual Export: .bbmodel + .animation.json)
# ---------------------------------------------------------------------------
def quantize_len(kfs_by_bone: dict) -> float:
    max_t = 0.0
    for ch_map in kfs_by_bone.values():
        for keys in ch_map.values():
            for t, *_ in keys:
                if t > max_t:
                    max_t = t
    snapped = math.ceil(max_t * 24.0 - 1e-6) / 24.0
    return round(snapped, 4)


def wave_keys(axis: str, amp: float, phase: float, length: float, steps: int = 8, bias: float = 0.0):
    out = []
    for i in range(steps + 1):
        t = round(length * i / steps, 3)
        v = round(bias + amp * math.sin((i / steps) * math.pi * 2.0 + phase), 2)
        if axis == "x":
            out.append((t, v, 0.0, 0.0))
        elif axis == "y":
            out.append((t, 0.0, v, 0.0))
        else:
            out.append((t, 0.0, 0.0, v))
    return out


def build_animations() -> list[dict]:
    anims = []

    def reg(short_name: str, loop_mode: str, length: float, bones_dict: dict):
        # loop_mode: "loop", "once", or "hold" (GeckoLib hold_on_last_frame)
        anims.append({
            "name": f"animation.dimetrodon.{short_name}",
            "loop_mode": loop_mode,
            "length": length,
            "bones": bones_dict,
        })

    # 1. idle (6.0s loop) — low basking breath, slow head scan, gentle unified sail & tail sway
    reg("idle", "loop", 6.0, {
        "body": {
            "rotation": [(0.0, 0.0, 0.0, 0.0), (1.5, -1.2, 0.0, 0.0), (3.0, 0.0, 0.0, 0.0), (4.5, -1.2, 0.0, 0.0), (6.0, 0.0, 0.0, 0.0)],
            "position": [(0.0, 0.0, 0.0, 0.0), (1.5, 0.0, 0.3, 0.0), (3.0, 0.0, 0.0, 0.0), (4.5, 0.0, 0.3, 0.0), (6.0, 0.0, 0.0, 0.0)],
        },
        "sail": {"rotation": [(0.0, 0.0, 0.0, 0.0), (3.0, 0.0, 0.0, 1.5), (6.0, 0.0, 0.0, 0.0)]},
        "neck": {"rotation": [(0.0, 0.0, 0.0, 0.0), (1.5, -2.0, 4.0, 0.0), (3.0, 0.0, 0.0, 0.0), (4.5, -2.0, -4.0, 0.0), (6.0, 0.0, 0.0, 0.0)]},
        "head": {"rotation": [(0.0, 0.0, 0.0, 0.0), (1.5, 1.5, 8.0, 2.0), (3.0, 0.0, 0.0, 0.0), (4.5, 1.5, -8.0, -2.0), (6.0, 0.0, 0.0, 0.0)]},
        "jaw":  {"rotation": [(0.0, 0.0, 0.0, 0.0), (1.5, 3.0, 0.0, 0.0), (3.0, 0.0, 0.0, 0.0), (4.5, 2.5, 0.0, 0.0), (6.0, 0.0, 0.0, 0.0)]},
        "tail_1": {"rotation": wave_keys("y", 4.0, 0.0, 6.0, 8)},
        "tail_2": {"rotation": wave_keys("y", 6.0, 0.8, 6.0, 8)},
        "tail_3": {"rotation": wave_keys("y", 8.0, 1.6, 6.0, 8)},
        "tail_4": {"rotation": wave_keys("y", 10.0, 2.4, 6.0, 8)},
    })

    # 2. walk (2.0s loop) — sprawling reptilian diagonal quadruped gait + unified S-curve yaw & tail wave
    reg("walk", "loop", 2.0, {
        "body": {
            "position": [(0.0, 0.0, 0.3, 0.0), (0.5, 0.0, -0.2, 0.0), (1.0, 0.0, 0.3, 0.0), (1.5, 0.0, -0.2, 0.0), (2.0, 0.0, 0.3, 0.0)],
            "rotation": [(0.0, 1.0, 5.0, 1.5), (0.5, 1.0, 0.0, 0.0), (1.0, 1.0, -5.0, -1.5), (1.5, 1.0, 0.0, 0.0), (2.0, 1.0, 5.0, 1.5)],
        },
        "sail": {"rotation": [(0.0, 0.0, 0.0, 2.0), (1.0, 0.0, 0.0, -2.0), (2.0, 0.0, 0.0, 2.0)]},
        "neck": {"rotation": [(0.0, 0.0, -3.5, 0.0), (1.0, 0.0, 3.5, 0.0), (2.0, 0.0, -3.5, 0.0)]},
        "head": {"rotation": [(0.0, 2.0, -2.5, 0.0), (0.5, -2.0, 0.0, 0.0), (1.0, 2.0, 2.5, 0.0), (1.5, -2.0, 0.0, 0.0), (2.0, 2.0, -2.5, 0.0)]},
        "front_leg_right": {
            "rotation": [(0.0, 0.0, -24.0, 0.0), (0.5, 0.0, 0.0, 0.0), (1.0, 0.0, 24.0, 0.0), (1.5, 0.0, 0.0, 14.0), (2.0, 0.0, -24.0, 0.0)],
        },
        "front_leg_left": {
            "rotation": [(0.0, 0.0, -24.0, 0.0), (0.5, 0.0, 0.0, -14.0), (1.0, 0.0, 24.0, 0.0), (1.5, 0.0, 0.0, 0.0), (2.0, 0.0, -24.0, 0.0)],
        },
        "hind_leg_right": {
            "rotation": [(0.0, 0.0, 24.0, 0.0), (0.5, 0.0, 0.0, 14.0), (1.0, 0.0, -24.0, 0.0), (1.5, 0.0, 0.0, 0.0), (2.0, 0.0, 24.0, 0.0)],
        },
        "hind_leg_left": {
            "rotation": [(0.0, 0.0, 24.0, 0.0), (0.5, 0.0, 0.0, 0.0), (1.0, 0.0, -24.0, 0.0), (1.5, 0.0, 0.0, -14.0), (2.0, 0.0, 24.0, 0.0)],
        },
        "tail_1": {"rotation": wave_keys("y", 10.0, 0.5, 2.0, 8)},
        "tail_2": {"rotation": wave_keys("y", 13.0, 1.2, 2.0, 8)},
        "tail_3": {"rotation": wave_keys("y", 16.0, 1.9, 2.0, 8)},
        "tail_4": {"rotation": wave_keys("y", 19.0, 2.6, 2.0, 8)},
    })

    # 3. run (0.96s loop) — aggressive high-walk chase (Dominion) with unbroken sail
    reg("run", "loop", 0.96, {
        "body": {
            "position": [(0.0, 0.0, 1.8, 0.0), (0.24, 0.0, 0.8, 0.0), (0.48, 0.0, 1.8, 0.0), (0.72, 0.0, 0.8, 0.0), (0.96, 0.0, 1.8, 0.0)],
            "rotation": [(0.0, 1.5, 7.5, 2.5), (0.48, 1.5, -7.5, -2.5), (0.96, 1.5, 7.5, 2.5)],
        },
        "sail": {"rotation": [(0.0, 0.0, 0.0, 2.5), (0.48, 0.0, 0.0, -2.5), (0.96, 0.0, 0.0, 2.5)]},
        "neck": {"rotation": [(0.0, 4.0, -5.0, 0.0), (0.48, 4.0, 5.0, 0.0), (0.96, 4.0, -5.0, 0.0)]},
        "head": {"rotation": [(0.0, -5.0, -4.0, 0.0), (0.48, -5.0, 4.0, 0.0), (0.96, -5.0, -4.0, 0.0)]},
        "jaw":  {"rotation": [(0.0, 10.0, 0.0, 0.0), (0.48, 16.0, 0.0, 0.0), (0.96, 10.0, 0.0, 0.0)]},
        "front_leg_right": {
            "rotation": [(0.0, 0.0, -34.0, -8.0), (0.24, 0.0, 0.0, -8.0), (0.48, 0.0, 34.0, -8.0), (0.72, 0.0, 0.0, 18.0), (0.96, 0.0, -34.0, -8.0)],
        },
        "front_leg_left": {
            "rotation": [(0.0, 0.0, -34.0, 8.0), (0.24, 0.0, 0.0, -18.0), (0.48, 0.0, 34.0, 8.0), (0.72, 0.0, 0.0, 8.0), (0.96, 0.0, -34.0, 8.0)],
        },
        "hind_leg_right": {
            "rotation": [(0.0, 0.0, 34.0, -8.0), (0.24, 0.0, 0.0, 18.0), (0.48, 0.0, -34.0, -8.0), (0.72, 0.0, 0.0, -8.0), (0.96, 0.0, 34.0, -8.0)],
        },
        "hind_leg_left": {
            "rotation": [(0.0, 0.0, 34.0, 8.0), (0.24, 0.0, 0.0, 8.0), (0.48, 0.0, -34.0, 8.0), (0.72, 0.0, 0.0, -18.0), (0.96, 0.0, 34.0, 8.0)],
        },
        "tail_1": {"rotation": wave_keys("y", 14.0, 0.4, 0.96, 8)},
        "tail_2": {"rotation": wave_keys("y", 18.0, 1.1, 0.96, 8)},
        "tail_3": {"rotation": wave_keys("y", 22.0, 1.8, 0.96, 8)},
        "tail_4": {"rotation": wave_keys("y", 26.0, 2.5, 0.96, 8)},
    })

    # 4. swim (2.2s loop) — semi-aquatic marsh cruising with legs tucked & S-wave propulsion
    reg("swim", "loop", 2.2, {
        "body": {
            "position": [(0.0, 0.0, -1.5, 0.0), (1.1, 0.0, -1.0, 0.0), (2.2, 0.0, -1.5, 0.0)],
            "rotation": wave_keys("y", 5.5, 0.0, 2.2, 8),
        },
        "sail": {"rotation": wave_keys("z", 2.5, math.pi * 0.5, 2.2, 8)},
        "neck": {"rotation": wave_keys("y", -5.0, math.pi * 0.8, 2.2, 8)},
        "head": {"rotation": [(0.0, -4.0, 0.0, 0.0), (1.1, -2.0, 0.0, 0.0), (2.2, -4.0, 0.0, 0.0)]},
        "front_leg_right": {"rotation": [(0.0, 0.0, 38.0, 10.0), (1.1, 0.0, 44.0, 14.0), (2.2, 0.0, 38.0, 10.0)]},
        "front_leg_left":  {"rotation": [(0.0, 0.0, -38.0, -10.0), (1.1, 0.0, -44.0, -14.0), (2.2, 0.0, -38.0, -10.0)]},
        "hind_leg_right":  {"rotation": [(0.0, 0.0, 42.0, 12.0), (1.1, 0.0, 48.0, 16.0), (2.2, 0.0, 42.0, 12.0)]},
        "hind_leg_left":   {"rotation": [(0.0, 0.0, -42.0, -12.0), (1.1, 0.0, -48.0, -16.0), (2.2, 0.0, -42.0, -12.0)]},
        "tail_1": {"rotation": wave_keys("y", 14.0, 0.6, 2.2, 8)},
        "tail_2": {"rotation": wave_keys("y", 20.0, 1.3, 2.2, 8)},
        "tail_3": {"rotation": wave_keys("y", 25.0, 2.0, 2.2, 8)},
        "tail_4": {"rotation": wave_keys("y", 30.0, 2.7, 2.2, 8)},
    })

    # 5. bask (6.0s loop) — Signature species trait: settle low & tilt unified dorsal sail sideways toward the sun!
    reg("bask", "loop", 6.0, {
        "body": {
            "position": [(0.0, 0.0, -2.0, 0.0), (3.0, 0.0, -2.3, 0.0), (6.0, 0.0, -2.0, 0.0)],
            "rotation": [(0.0, 1.0, 0.0, 15.0), (3.0, 1.0, 0.0, 19.0), (6.0, 1.0, 0.0, 15.0)],
        },
        "sail": {"rotation": [(0.0, 0.0, 0.0, 4.0), (3.0, 0.0, 0.0, 6.0), (6.0, 0.0, 0.0, 4.0)]},
        "neck": {"rotation": [(0.0, -5.0, 0.0, -8.0), (3.0, -7.0, 4.0, -10.0), (6.0, -5.0, 0.0, -8.0)]},
        "head": {"rotation": [(0.0, -4.0, 0.0, -6.0), (3.0, -2.0, 6.0, -8.0), (6.0, -4.0, 0.0, -6.0)]},
        "jaw":  {"rotation": [(0.0, 10.0, 0.0, 0.0), (3.0, 14.0, 0.0, 0.0), (6.0, 10.0, 0.0, 0.0)]},
        "front_leg_right": {"rotation": [(0.0, 0.0, 10.0, 22.0), (6.0, 0.0, 10.0, 22.0)]},
        "front_leg_left":  {"rotation": [(0.0, 0.0, -10.0, -18.0), (6.0, 0.0, -10.0, -18.0)]},
        "hind_leg_right":  {"rotation": [(0.0, 0.0, -10.0, 22.0), (6.0, 0.0, -10.0, 22.0)]},
        "hind_leg_left":   {"rotation": [(0.0, 0.0, 10.0, -18.0), (6.0, 0.0, 10.0, -18.0)]},
        "tail_1": {"rotation": [(0.0, -3.0, -8.0, -8.0), (3.0, -3.0, -12.0, -10.0), (6.0, -3.0, -8.0, -8.0)]},
        "tail_2": {"rotation": [(0.0, 0.0, -8.0, -4.0), (3.0, 0.0, -11.0, -4.0), (6.0, 0.0, -8.0, -4.0)]},
    })

    # 6. sit (4.0s loop) — alert watchful resting crouch with head high
    reg("sit", "loop", 4.0, {
        "body": {
            "position": [(0.0, 0.0, -2.0, 0.0), (2.0, 0.0, -2.3, 0.0), (4.0, 0.0, -2.0, 0.0)],
            "rotation": [(0.0, -8.0, 0.0, 0.0), (2.0, -9.5, 0.0, 0.0), (4.0, -8.0, 0.0, 0.0)],
        },
        "sail": {"rotation": [(0.0, 0.0, 0.0, 0.0), (2.0, 0.0, 0.0, 1.5), (4.0, 0.0, 0.0, 0.0)]},
        "neck": {"rotation": [(0.0, -4.0, 0.0, 0.0), (2.0, -5.0, 6.0, 0.0), (4.0, -4.0, 0.0, 0.0)]},
        "head": {"rotation": [(0.0, 10.0, 0.0, 0.0), (2.0, 8.0, 10.0, 0.0), (4.0, 10.0, 0.0, 0.0)]},
        "front_leg_right": {"rotation": [(0.0, 0.0, 0.0, 8.0), (4.0, 0.0, 0.0, 8.0)]},
        "front_leg_left":  {"rotation": [(0.0, 0.0, 0.0, -8.0), (4.0, 0.0, 0.0, -8.0)]},
        "hind_leg_right":  {"rotation": [(0.0, 0.0, 20.0, 16.0), (4.0, 0.0, 20.0, 16.0)]},
        "hind_leg_left":   {"rotation": [(0.0, 0.0, -20.0, -16.0), (4.0, 0.0, -20.0, -16.0)]},
        "tail_1": {"rotation": [(0.0, 8.0, 6.0, 0.0), (2.0, 8.0, -6.0, 0.0), (4.0, 8.0, 6.0, 0.0)]},
        "tail_2": {"rotation": [(0.0, 4.0, 8.0, 0.0), (2.0, 4.0, -8.0, 0.0), (4.0, 4.0, 8.0, 0.0)]},
    })

    # 7. sleep (5.0s loop) — flat belly on ground, head rested, curled tail, slow breath
    reg("sleep", "loop", 5.0, {
        "body": {
            "position": [(0.0, 0.0, -3.2, 0.0), (2.5, 0.0, -3.5, 0.0), (5.0, 0.0, -3.2, 0.0)],
            "rotation": [(0.0, 2.5, 0.0, 0.0), (2.5, 3.5, 0.0, 0.0), (5.0, 2.5, 0.0, 0.0)],
        },
        "neck": {"rotation": [(0.0, 10.0, 12.0, 0.0), (2.5, 9.0, 12.0, 0.0), (5.0, 10.0, 12.0, 0.0)]},
        "head": {"rotation": [(0.0, 8.0, 14.0, -8.0), (2.5, 9.0, 14.0, -8.0), (5.0, 8.0, 14.0, -8.0)]},
        "front_leg_right":  {"rotation": [(0.0, 0.0, -24.0, 30.0), (5.0, 0.0, -24.0, 30.0)]},
        "front_shin_right": {"rotation": [(0.0, 0.0, 0.0, -24.0), (5.0, 0.0, 0.0, -24.0)]},
        "front_leg_left":   {"rotation": [(0.0, 0.0, 24.0, -30.0), (5.0, 0.0, 24.0, -30.0)]},
        "front_shin_left":  {"rotation": [(0.0, 0.0, 0.0, 24.0), (5.0, 0.0, 0.0, 24.0)]},
        "hind_leg_right":   {"rotation": [(0.0, 0.0, 28.0, 30.0), (5.0, 0.0, 28.0, 30.0)]},
        "hind_shin_right":  {"rotation": [(0.0, 0.0, 0.0, -24.0), (5.0, 0.0, 0.0, -24.0)]},
        "hind_leg_left":    {"rotation": [(0.0, 0.0, -28.0, -30.0), (5.0, 0.0, -28.0, -30.0)]},
        "hind_shin_left":   {"rotation": [(0.0, 0.0, 0.0, 24.0), (5.0, 0.0, 0.0, 24.0)]},
        "tail_1": {"rotation": [(0.0, -2.0, -18.0, 0.0), (5.0, -2.0, -18.0, 0.0)]},
        "tail_2": {"rotation": [(0.0, 0.0, -22.0, 0.0), (5.0, 0.0, -22.0, 0.0)]},
        "tail_3": {"rotation": [(0.0, 0.0, -24.0, 0.0), (5.0, 0.0, -24.0, 0.0)]},
        "tail_4": {"rotation": [(0.0, 0.0, -22.0, 0.0), (5.0, 0.0, -22.0, 0.0)]},
    })

    # 8. attack_bite (1.125s once) — coiled windup, wide fangs exposed, explosive forward snap!
    reg("attack_bite", "once", 1.125, {
        "body": {
            "position": [(0.0, 0.0, 0.0, 0.0), (0.25, 0.0, 0.5, 4.0), (0.50, 0.0, 1.2, -7.5), (0.85, 0.0, 0.4, -2.0), (1.125, 0.0, 0.0, 0.0)],
            "rotation": [(0.0, 0.0, 0.0, 0.0), (0.25, -6.0, 0.0, 0.0), (0.50, 7.0, 0.0, 0.0), (1.125, 0.0, 0.0, 0.0)],
        },
        "neck": {"rotation": [(0.0, 0.0, 0.0, 0.0), (0.25, -12.0, 0.0, 0.0), (0.50, 10.0, 0.0, 0.0), (1.125, 0.0, 0.0, 0.0)]},
        "head": {"rotation": [(0.0, 0.0, 0.0, 0.0), (0.30, -18.0, 0.0, 0.0), (0.52, 8.0, 0.0, 0.0), (0.68, 4.0, 10.0, 8.0), (0.85, 4.0, -8.0, -6.0), (1.125, 0.0, 0.0, 0.0)]},
        "jaw":  {"rotation": [(0.0, 0.0, 0.0, 0.0), (0.30, 48.0, 0.0, 0.0), (0.50, 42.0, 0.0, 0.0), (0.58, -2.0, 0.0, 0.0), (1.125, 0.0, 0.0, 0.0)]},
        "tail_1": {"rotation": [(0.0, 0.0, 0.0, 0.0), (0.25, 0.0, 12.0, 0.0), (0.55, 0.0, -16.0, 0.0), (1.125, 0.0, 0.0, 0.0)]},
        "tail_2": {"rotation": [(0.0, 0.0, 0.0, 0.0), (0.30, 0.0, 16.0, 0.0), (0.60, 0.0, -20.0, 0.0), (1.125, 0.0, 0.0, 0.0)]},
    })

    # 9. roar (2.2083s once) — territorial threat display with fangs wide & unified sail flare
    reg("roar", "once", 2.2083, {
        "body": {
            "position": [(0.0, 0.0, 0.0, 0.0), (0.45, 0.0, 1.0, 0.0), (1.65, 0.0, 0.8, 0.0), (2.2083, 0.0, 0.0, 0.0)],
            "rotation": [(0.0, 0.0, 0.0, 0.0), (0.45, -10.0, 0.0, 0.0), (1.0, -10.0, 4.0, 2.5), (1.5, -10.0, -4.0, -2.5), (2.2083, 0.0, 0.0, 0.0)],
        },
        "sail": {"rotation": [(0.0, 0.0, 0.0, 0.0), (0.85, 0.0, 0.0, -4.0), (1.35, 0.0, 0.0, 4.0), (2.2083, 0.0, 0.0, 0.0)]},
        "neck": {"rotation": [(0.0, 0.0, 0.0, 0.0), (0.50, -18.0, 0.0, 0.0), (1.65, -15.0, 0.0, 0.0), (2.2083, 0.0, 0.0, 0.0)]},
        "head": {"rotation": [(0.0, 0.0, 0.0, 0.0), (0.50, -24.0, 0.0, 0.0), (0.85, -22.0, 10.0, 6.0), (1.25, -24.0, -10.0, -6.0), (1.65, -20.0, 6.0, 0.0), (2.2083, 0.0, 0.0, 0.0)]},
        "jaw":  {"rotation": [(0.0, 0.0, 0.0, 0.0), (0.50, 52.0, 0.0, 0.0), (1.0, 46.0, 0.0, 0.0), (1.5, 50.0, 0.0, 0.0), (2.2083, 0.0, 0.0, 0.0)]},
        "tail_1": {"rotation": [(0.0, 0.0, 0.0, 0.0), (0.6, 0.0, 16.0, 0.0), (1.3, 0.0, -16.0, 0.0), (2.2083, 0.0, 0.0, 0.0)]},
        "tail_2": {"rotation": [(0.0, 0.0, 0.0, 0.0), (0.7, 0.0, 22.0, 0.0), (1.4, 0.0, -22.0, 0.0), (2.2083, 0.0, 0.0, 0.0)]},
    })

    # 10. eat (2.4s once) — pitches whole body smoothly forward (zero sail crack), tears meat 3 times
    reg("eat", "once", 2.4, {
        "body": {
            "position": [(0.0, 0.0, 0.0, 0.0), (0.35, 0.0, -0.4, 0.0), (1.9, 0.0, -0.4, 0.0), (2.4, 0.0, 0.0, 0.0)],
            "rotation": [(0.0, 0.0, 0.0, 0.0), (0.35, 6.0, 0.0, 0.0), (1.9, 5.0, 0.0, 0.0), (2.4, 0.0, 0.0, 0.0)],
        },
        "front_leg_right": {"rotation": [(0.0, 0.0, 0.0, 0.0), (0.35, 0.0, 0.0, 7.0), (1.9, 0.0, 0.0, 6.0), (2.4, 0.0, 0.0, 0.0)]},
        "front_leg_left":  {"rotation": [(0.0, 0.0, 0.0, 0.0), (0.35, 0.0, 0.0, -7.0), (1.9, 0.0, 0.0, -6.0), (2.4, 0.0, 0.0, 0.0)]},
        "neck": {"rotation": [(0.0, 0.0, 0.0, 0.0), (0.35, 20.0, 0.0, 0.0), (1.9, 16.0, 0.0, 0.0), (2.4, 0.0, 0.0, 0.0)]},
        "head": {"rotation": [(0.0, 0.0, 0.0, 0.0), (0.35, 18.0, 0.0, 0.0), (0.7, 8.0, 6.0, 0.0), (1.1, 18.0, -6.0, 0.0), (1.5, 8.0, 4.0, 0.0), (1.9, -4.0, 0.0, 0.0), (2.4, 0.0, 0.0, 0.0)]},
        "jaw":  {"rotation": [(0.0, 0.0, 0.0, 0.0), (0.35, 28.0, 0.0, 0.0), (0.55, 2.0, 0.0, 0.0), (0.85, 26.0, 0.0, 0.0), (1.05, 2.0, 0.0, 0.0), (1.35, 22.0, 0.0, 0.0), (1.55, 2.0, 0.0, 0.0), (2.4, 0.0, 0.0, 0.0)]},
        "tail_1": {"rotation": [(0.0, 0.0, 0.0, 0.0), (1.2, 0.0, 8.0, 0.0), (2.4, 0.0, 0.0, 0.0)]},
    })

    # 11. drink (2.7917s once) — pitches whole body & sail gracefully together as snout dips to water 3 times
    reg("drink", "once", 2.7917, {
        "body": {
            "position": [(0.0, 0.0, 0.0, 0.0), (0.5, 0.0, -0.5, 0.0), (2.1, 0.0, -0.5, 0.0), (2.7917, 0.0, 0.0, 0.0)],
            "rotation": [(0.0, 0.0, 0.0, 0.0), (0.5, 7.0, 0.0, 0.0), (2.1, 7.0, 0.0, 0.0), (2.7917, 0.0, 0.0, 0.0)],
        },
        "front_leg_right": {"rotation": [(0.0, 0.0, 0.0, 0.0), (0.5, 0.0, 0.0, 8.0), (2.1, 0.0, 0.0, 8.0), (2.7917, 0.0, 0.0, 0.0)]},
        "front_leg_left":  {"rotation": [(0.0, 0.0, 0.0, 0.0), (0.5, 0.0, 0.0, -8.0), (2.1, 0.0, 0.0, -8.0), (2.7917, 0.0, 0.0, 0.0)]},
        "neck": {"rotation": [(0.0, 0.0, 0.0, 0.0), (0.5, 24.0, 0.0, 0.0), (2.1, 22.0, 0.0, 0.0), (2.7917, 0.0, 0.0, 0.0)]},
        "head": {"rotation": [(0.0, 0.0, 0.0, 0.0), (0.5, 26.0, 0.0, 0.0), (0.8, 20.0, 0.0, 0.0), (1.1, 26.0, 0.0, 0.0), (1.4, 20.0, 0.0, 0.0), (1.7, 26.0, 0.0, 0.0), (2.25, -8.0, 0.0, 0.0), (2.7917, 0.0, 0.0, 0.0)]},
        "jaw":  {"rotation": [(0.0, 0.0, 0.0, 0.0), (0.6, 10.0, 0.0, 0.0), (1.0, 4.0, 0.0, 0.0), (1.4, 10.0, 0.0, 0.0), (1.8, 4.0, 0.0, 0.0), (2.7917, 0.0, 0.0, 0.0)]},
    })

    # 12. death (2.2s -> snapped 2.2083s hold_on_last_frame) — heavy side collapse with tall sail resting sideways on ground
    reg("death", "hold", 2.2083, {
        "body": {
            "position": [(0.0, 0.0, 0.0, 0.0), (0.6, 0.0, -0.5, 0.0), (1.4, 0.0, -1.2, 0.0), (2.2083, 0.0, -1.4, 0.0)],
            "rotation": [(0.0, 0.0, 0.0, 0.0), (0.6, 3.0, 0.0, 28.0), (1.4, 6.0, 0.0, 72.0), (2.2083, 6.0, 0.0, 82.0)],
        },
        "neck": {"rotation": [(0.0, 0.0, 0.0, 0.0), (0.8, 8.0, 0.0, 6.0), (2.2083, 12.0, 0.0, 10.0)]},
        "head": {"rotation": [(0.0, 0.0, 0.0, 0.0), (0.9, 8.0, 8.0, 6.0), (2.2083, 12.0, 12.0, 10.0)]},
        "jaw":  {"rotation": [(0.0, 0.0, 0.0, 0.0), (1.0, 22.0, 0.0, 0.0), (2.2083, 18.0, 0.0, 0.0)]},
        "front_leg_right": {"rotation": [(0.0, 0.0, 0.0, 0.0), (1.2, 0.0, 18.0, -18.0), (2.2083, 0.0, 22.0, -24.0)]},
        "front_leg_left":  {"rotation": [(0.0, 0.0, 0.0, 0.0), (1.2, 0.0, 24.0, -6.0), (2.2083, 0.0, 32.0, -8.0)]},
        "hind_leg_right":  {"rotation": [(0.0, 0.0, 0.0, 0.0), (1.2, 0.0, 20.0, -18.0), (2.2083, 0.0, 24.0, -24.0)]},
        "hind_leg_left":   {"rotation": [(0.0, 0.0, 0.0, 0.0), (1.2, 0.0, 24.0, -6.0), (2.2083, 0.0, 32.0, -8.0)]},
        "tail_1": {"rotation": [(0.0, 0.0, 0.0, 0.0), (1.2, -4.0, 10.0, 6.0), (2.2083, -6.0, 14.0, 8.0)]},
        "tail_2": {"rotation": [(0.0, 0.0, 0.0, 0.0), (1.4, -3.0, 12.0, 4.0), (2.2083, -4.0, 16.0, 6.0)]},
    })

    # Snap animation length cleanly to 24fps ceiling
    for a in anims:
        a["length"] = max(a["length"], quantize_len(a["bones"]))
    return anims


# ---------------------------------------------------------------------------
# 6. Writers: .geo.json, .animation.json, .bbmodel, _anim_data.json, textures
# ---------------------------------------------------------------------------
def build_geo_json(uv_map: dict) -> dict:
    bones_dict = {}
    for b in BONE_SPECS:
        rx, ry, rz = b["bb_rot"]
        geo_rot = [round(-rx, 4), round(-ry, 4), round(rz, 4)]
        entry = {
            "name": b["name"],
            "pivot": [round(x, 4) for x in b["pivot"]],
        }
        if b["parent"] is not None:
            entry["parent"] = b["parent"]
        if any(abs(v) > 1e-6 for v in geo_rot):
            entry["rotation"] = geo_rot
        entry["cubes"] = []
        bones_dict[b["name"]] = entry

    for c in CUBES:
        cb = {
            "origin": c["from"],
            "size": c["size"],
            "uv": list(uv_map[c["name"]]),
        }
        if c["inflate"]:
            cb["inflate"] = c["inflate"]
        bones_dict[c["bone"]]["cubes"].append(cb)

    # Remove empty cubes key from bones with 0 cubes if matching sarcosuchus? Wait: root has no cubes key
    for entry in bones_dict.values():
        if not entry["cubes"]:
            del entry["cubes"]

    return {
        "format_version": "1.12.0",
        "minecraft:geometry": [
            {
                "description": {
                    "identifier": "geometry.dimetrodon",
                    "texture_width": TEX_W,
                    "texture_height": TEX_H,
                    "visible_bounds_width": 6,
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
        anim_out[a["name"]] = {
            "loop": loop_val,
            "animation_length": a["length"],
            "bones": bones_out,
        }
    return {"format_version": "1.8.0", "animations": anim_out}


def build_bbmodel(uv_map: dict, anims: list[dict], textures_meta: list[dict]) -> dict:
    # Build UUID per bone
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
            b_uid = bone_uuids[bname]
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
            animators[b_uid] = {
                "name": bname,
                "type": "bone",
                "keyframes": kfs,
            }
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
        "meta": {
            "format_version": "4.10",
            "model_format": "geckolib_model",
            "box_uv": True,
        },
        "name": "dimetrodon",
        "model_identifier": "geometry.dimetrodon",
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
    # 1. Geo checks
    assert geo["format_version"] == "1.12.0"
    g0 = geo["minecraft:geometry"][0]
    assert g0["description"]["identifier"] == "geometry.dimetrodon"
    bone_names = {b["name"] for b in g0["bones"]}
    for b in g0["bones"]:
        if "parent" in b:
            assert b["parent"] in bone_names, f"Missing parent {b['parent']}"
        for c in b.get("cubes", []):
            assert all(isinstance(s, int) and s >= 1 for s in c["size"]), f"Bad cube size {c}"
            u, v = c["uv"]
            w, h, d = c["size"]
            assert 0 <= u and u + 2 * (w + d) <= TEX_W, f"UV X out of bounds: {c}"
            assert 0 <= v and v + h + d <= TEX_H, f"UV Y out of bounds: {c}"

    # Zero overlapping UV bounding boxes
    occupied = {}
    for c in CUBES:
        u, v = uv_map[c["name"]]
        nw, nh = net_size(c["size"])
        for py in range(v, v + nh):
            for px in range(u, u + nw):
                assert (px, py) not in occupied, f"UV overlap at ({px},{py}) between {c['name']} and {occupied[(px,py)]}"
                occupied[(px, py)] = c["name"]

    # 2. BBModel checks
    assert bb["meta"] == {"format_version": "4.10", "model_format": "geckolib_model", "box_uv": True}
    el_uuids = {e["uuid"] for e in bb["elements"]}
    outliner_cube_uuids = set()
    outliner_bone_uuids = set()

    def walk(node):
        if isinstance(node, str):
            outliner_cube_uuids.add(node)
        else:
            outliner_bone_uuids.add(node["uuid"])
            for ch in node.get("children", []):
                walk(ch)

    for root in bb["outliner"]:
        walk(root)
    assert el_uuids == outliner_cube_uuids, "Outliner cube UUID mismatch"
    for ab in bb["animations"]:
        for uid in ab["animators"]:
            assert uid in outliner_bone_uuids, f"Animator UUID {uid} not in outliner"
        assert ab["name"] in anim["animations"]

    # 3. Animation JSON checks
    assert anim["format_version"] == "1.8.0"
    assert len(anim["animations"]) == 12
    for aname, adata in anim["animations"].items():
        for bn in adata["bones"]:
            assert bn in bone_names, f"Anim {aname} references missing bone {bn}"

    # 4. Textures check
    assert len(bb["textures"]) == 7
    for t in bb["textures"]:
        raw = base64.b64decode(t["source"].split(",", 1)[1])
        im = Image.open(io.BytesIO(raw))
        assert im.size == (TEX_W, TEX_H) and im.mode == "RGBA"


UV_ATLAS = {}


def main():
    global UV_ATLAS
    os.makedirs(TEX_DIR, exist_ok=True)
    build_geometry_cubes()
    dy, post_mins = ground_snap_all()
    UV_ATLAS = pack_uvs()

    variants = [
        ("male", False),
        ("male_sleeping", True),
        ("female", False),
        ("female_sleeping", True),
        ("juvenile", False),
        ("swamp", False),
        ("skeleton", False),
    ]
    textures_meta = []
    for idx, (vname, is_sleep) in enumerate(variants):
        fname = f"dimetrodon_{vname}.png"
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
            "animation.dimetrodon.walk": {"blocks_per_second": 0.9},
            "animation.dimetrodon.run":  {"blocks_per_second": 2.3},
            "animation.dimetrodon.swim": {"blocks_per_second": 1.8},
        }
    }

    validate_outputs(geo, anim_json, bb, UV_ATLAS)

    with open(os.path.join(OUT_DIR, "dimetrodon.geo.json"), "w", encoding="utf-8") as f:
        json.dump(geo, f, indent=2)
    with open(os.path.join(OUT_DIR, "dimetrodon.animation.json"), "w", encoding="utf-8") as f:
        json.dump(anim_json, f, indent=2)
    with open(os.path.join(OUT_DIR, "dimetrodon.bbmodel"), "w", encoding="utf-8") as f:
        json.dump(bb, f, indent=2)
    with open(os.path.join(OUT_DIR, "dimetrodon_anim_data.json"), "w", encoding="utf-8") as f:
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
        "ground_snap_dy": dy,
        "foot_min_y": post_mins,
    }, indent=2))


if __name__ == "__main__":
    main()
