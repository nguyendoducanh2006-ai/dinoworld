"""Rebuild Batch 2 (11 Ice Age mammal species in CenozoicMammalAI) with sculpted Blockbench
geometry and cohesive 7-variant Minecraft pixel-art textures while preserving 100% animation compatibility.

Species in Batch 2:
  1. deinotherium
  2. palaeoloxodon
  3. toxodon
  4. glyptodon
  5. arctodus_simus
  6. cave_bear
  7. javan_rhinoceros
  8. macrauchenia
  9. dire_wolf
 10. indricoceros     [HYB]
 11. mammotherium     [HYB]
"""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path
from typing import Callable, Dict, List, Tuple

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

import rebuild_batch1_models as b1
from rebuild_batch1_models import (
    CubeSpec,
    ModelBuilder,
    Palette,
    hash2d,
    hex_rgb,
    lerp_rgb,
    make_skeleton_palette,
    shade_rgb,
    smooth_noise,
)

MANIFEST_PATH = ROOT / "docs/all_127_species_manifest.json"


# ---------------------------------------------------------------------------
# Extended Pixel-Art Shaders for Batch 2 Ice Age Mammals (NO Brick Grids!)
# ---------------------------------------------------------------------------

_ORIG_SHADE_BODY = b1._shade_body_pixel


def _shade_batch2_body(
    pal: Palette, face: str, c: CubeSpec, bone_name: str,
    lx: int, ly: int, w: int, h: int, uf: float, vf: float,
    n1: float, n2: float, micro: float,
) -> Tuple[int, int, int]:
    pat = pal.pattern
    tag = c.tag

    if pat == "elephant":
        # Wrinkled thick proboscidean hide: soft horizontal/vertical creases, dusty highlights, NO brick grid!
        if "ear_inner" in tag:
            return shade_rgb(lerp_rgb(pal.primary, pal.accent, 0.35), 0.92 + 0.10 * n1)
        if face == "down":
            return shade_rgb(pal.belly, 0.90 + 0.12 * n1 + micro)
        base = lerp_rgb(pal.dorsal, pal.primary, min(1.0, vf * 0.78 + 0.2 * n1))
        if vf > 0.78:
            base = lerp_rgb(base, pal.belly, (vf - 0.78) / 0.22 * 0.55)
        # Organic skin folds: vertical folds on trunk & leg joints, gentle vertical wrinkles on flanks
        if "trunk" in bone_name:
            if ly % 3 == 0:
                base = shade_rgb(base, 0.87)
        elif face in ("east", "west") and w >= 6:
            fold = smooth_noise((lx + c.uv[0]) * 0.72, (ly + c.uv[1]) * 0.14, pal.seed + 5)
            if fold < 0.28:
                base = shade_rgb(base, 0.88)
            elif fold > 0.74:
                base = lerp_rgb(base, pal.secondary, 0.32)
        if n1 > 0.74 and face != "down":
            base = lerp_rgb(base, pal.secondary, (n1 - 0.74) * 1.4)  # dusty earth highlights
        return shade_rgb(base, 0.94 + 0.12 * n2 + micro)

    if pat == "rhino":
        # Armored-plate rhinoceros & Toxodon hide: thick pebbled leather with smooth crease shadows!
        if "fold" in tag:
            return shade_rgb(pal.dark, 0.88 + 0.12 * n1)
        if "muzzle" in tag:
            return shade_rgb(lerp_rgb(pal.primary, pal.belly, 0.3), 0.92 + 0.12 * n1)
        if face == "down":
            return shade_rgb(pal.belly, 0.92 + 0.10 * n1 + micro)
        base = lerp_rgb(pal.dorsal, pal.primary, min(1.0, vf * 0.75 + 0.22 * n1))
        if vf > 0.74:
            base = lerp_rgb(base, pal.belly, (vf - 0.74) / 0.26 * 0.65)
        # Subtle organic pebbled skin texture (very gentle contrast, never grid!)
        peb = smooth_noise((lx + c.uv[0]) * 0.65, (ly + c.uv[1]) * 0.65, pal.seed + 9)
        if peb > 0.70:
            base = lerp_rgb(base, pal.secondary, 0.28)
        elif peb < 0.28:
            base = shade_rgb(base, 0.90)
        return shade_rgb(base, 0.95 + 0.10 * n2 + micro)

    if pat == "glyptodon":
        # Authentic rounded rosette osteoderm carapace (warm bronze-ochre polygonal rosettes, NOT iron cage!)
        if "shell" in tag:
            # Staggered hexagonal-feel osteoderm rosette cells (size 4x4 offset rows)
            row = ly // 4
            ox = (lx + (row % 2) * 2) % 4
            oy = ly % 4
            if ox == 0 or oy == 0:
                # Soft recessed osteoderm seam
                base = lerp_rgb(pal.primary, pal.dark, 0.42)
            elif ox == 2 and oy == 2:
                # Raised warm rosette center boss!
                base = lerp_rgb(pal.secondary, pal.horn, 0.35)
            else:
                base = lerp_rgb(pal.dorsal, pal.primary, 0.55 * n1)
            return shade_rgb(base, 0.94 + 0.12 * n1 + micro)
        if "ring" in tag:
            # Tail armor ring: alternating banded bone-plates
            band = 0.90 if (lx % 3 == 0) else 1.05
            base = lerp_rgb(pal.dorsal, pal.secondary, 0.4 * n1)
            return shade_rgb(base, band * (0.94 + 0.10 * n1))
        # Soft leathery armored-mammal skin on face/belly/legs
        if face == "down":
            return shade_rgb(pal.belly, 0.92 + 0.10 * n1)
        base = lerp_rgb(pal.accent, pal.belly, vf * 0.55)
        return shade_rgb(base, 0.94 + 0.12 * n2 + micro)

    if pat == "bear":
        # Shaggy layered Ice Age bear fur: coherent vertical fur strands + pale muzzle & chest blaze!
        if "muzzle" in tag:
            base = lerp_rgb(pal.belly, pal.secondary, 0.35)
            return shade_rgb(base, 0.95 + 0.08 * n1)
        if "nose" in tag:
            return shade_rgb(pal.dark, 0.85 + 0.15 * n1)
        if "blaze" in tag:
            return shade_rgb(lerp_rgb(pal.belly, pal.secondary, 0.25), 0.95 + 0.10 * n2)
        if face == "down":
            return shade_rgb(pal.belly, 0.90 + 0.12 * n1)
        base = lerp_rgb(pal.dorsal, pal.primary, min(1.0, vf * 0.8 + 0.15 * n1))
        # Coherent shaggy vertical fur streaks (NO dotty polka-noise!)
        strand = smooth_noise((lx + c.uv[0]) * 0.95, (ly + c.uv[1]) * 0.16, pal.seed + 13)
        if strand > 0.62:
            base = lerp_rgb(base, pal.secondary, 0.42)
        elif strand < 0.32:
            base = shade_rgb(base, 0.86)
        if face == "up" and n1 > 0.60:
            base = lerp_rgb(base, pal.secondary, 0.32)  # frosted silver-tipped grizzly back
        return shade_rgb(base, 0.94 + 0.10 * n2 + micro)

    if pat == "camel":
        # Macrauchenia sleek sandy-fawn savanna coat with warm countershading & soft neck shading
        if "muzzle" in tag:
            return shade_rgb(lerp_rgb(pal.primary, pal.belly, 0.45), 0.95 + 0.08 * n1)
        if face == "down":
            return shade_rgb(pal.belly, 0.94 + 0.08 * n1)
        if face == "up":
            base = lerp_rgb(pal.dorsal, pal.primary, 0.35 * n1)
            if abs(uf - 0.5) < 0.16 and bone_name in ("body", "chest", "neck_1", "neck_2"):
                base = lerp_rgb(base, pal.dark, 0.45)  # subtle dorsal ridge stripe
        else:
            base = lerp_rgb(pal.dorsal, pal.primary, min(1.0, vf * 0.72))
            if vf > 0.66:
                base = lerp_rgb(base, pal.belly, (vf - 0.66) / 0.34 * 0.82)
            # Subtle soft guanaco/savanna coat mottling (low contrast, organic!)
            if 0.22 < vf < 0.62 and n1 > 0.68:
                base = lerp_rgb(base, pal.secondary, (n1 - 0.68) * 1.4)
        return shade_rgb(base, 0.95 + 0.10 * n2 + micro)

    if pat == "wolf":
        # Dire Wolf: dark charcoal dorsal saddle, layered silver-ash flanks, pale cream belly/legs/cheeks!
        if "cheek" in tag or "muzzle" in tag:
            base = pal.belly if vf > 0.38 else pal.secondary
            return shade_rgb(base, 0.94 + 0.10 * n2)
        if "ear_in" in tag:
            return shade_rgb(lerp_rgb(pal.belly, pal.accent, 0.35), 0.94 + 0.10 * n1)
        if face == "down":
            return shade_rgb(pal.belly, 0.94 + 0.08 * n1)
        if bone_name in ("front_lower_right", "front_lower_left", "hind_shin_right", "hind_shin_left",
                         "front_foot_right", "front_foot_left", "hind_foot_right", "hind_foot_left"):
            base = lerp_rgb(pal.secondary, pal.belly, min(1.0, 0.4 + vf * 0.6))
            return shade_rgb(base, 0.94 + 0.10 * n2 + micro)
        if face == "up":
            base = lerp_rgb(pal.dorsal, pal.primary, 0.35 * n1)
        else:
            # Classic timber wolf saddle: dark back -> silver flank -> pale cream underside
            if vf < 0.36:
                base = lerp_rgb(pal.dorsal, pal.primary, vf / 0.36 * 0.6)
            elif vf < 0.70:
                base = lerp_rgb(pal.primary, pal.secondary, (vf - 0.36) / 0.34 * 0.85)
            else:
                base = lerp_rgb(pal.secondary, pal.belly, (vf - 0.70) / 0.30 * 0.92)
        strand = smooth_noise((lx + c.uv[0]) * 0.85, (ly + c.uv[1]) * 0.22, pal.seed + 17)
        if strand > 0.64:
            base = lerp_rgb(base, pal.belly, 0.28)
        elif strand < 0.30:
            base = shade_rgb(base, 0.88)
        return shade_rgb(base, 0.95 + 0.10 * n2 + micro)

    if pat == "woolly":
        # Mammotherium colossal shaggy Ice Age mammoth wool: cascading long fur strands + frosted highlights!
        if "trunk" in bone_name:
            base = lerp_rgb(pal.dorsal, pal.primary, 0.55 * n1)
            if ly % 3 == 0:
                base = shade_rgb(base, 0.88)
            return shade_rgb(base, 0.94 + 0.10 * n2)
        if face == "down":
            return shade_rgb(pal.belly, 0.90 + 0.12 * n1)
        base = lerp_rgb(pal.dorsal, pal.primary, min(1.0, vf * 0.82))
        if "skirt" in tag:
            # Cascading shaggy wool fringe along lower flanks
            strand = smooth_noise((lx + c.uv[0]) * 1.1, (ly + c.uv[1]) * 0.14, pal.seed + 21)
            base = lerp_rgb(pal.primary, pal.dark if strand < 0.4 else pal.secondary, 0.45)
        else:
            strand = smooth_noise((lx + c.uv[0]) * 0.9, (ly + c.uv[1]) * 0.16, pal.seed + 21)
            if strand > 0.60:
                base = lerp_rgb(base, pal.secondary, 0.42)
            elif strand < 0.32:
                base = shade_rgb(base, 0.86)
        if face == "up" and n1 > 0.58:
            base = lerp_rgb(base, pal.accent, 0.38)  # frost/snow-dusted crown & back
        return shade_rgb(base, 0.94 + 0.10 * n2 + micro)

    return _ORIG_SHADE_BODY(pal, face, c, bone_name, lx, ly, w, h, uf, vf, n1, n2, micro)


b1._shade_body_pixel = _shade_batch2_body


# ---------------------------------------------------------------------------
# Reusable Helper for Columnar Elephant/Megafauna Legs & Tufted Tails
# ---------------------------------------------------------------------------

def add_pillar_legs(
    m: ModelBuilder,
    fx: float, fy_u: float, fy_l: float, fy_f: float, fz: float,
    hx: float, hy_u: float, hy_l: float, hy_f: float, hz: float,
    w_u: float, w_l: float, w_f: float,
    toenails: bool = True, role_foot: str = "hoof",
):
    for side, u_bn, l_bn, f_bn in (
        (1, "front_leg_right", "front_lower_right", "front_foot_right"),
        (-1, "front_leg_left", "front_lower_left", "front_foot_left"),
    ):
        cx = side * fx
        h_u = fy_u - fy_l + 2.5
        h_l = fy_l - fy_f + 2.0
        m.cube(u_bn, (cx - w_u * 0.5, fy_l - 0.5, fz - w_u * 0.55), (w_u, h_u, w_u * 1.1), role="body")
        m.cube(l_bn, (cx - w_l * 0.5, fy_f - 0.2, fz - w_l * 0.52), (w_l, h_l, w_l * 1.04), role="body")
        m.cube(f_bn, (cx - w_f * 0.5, 0.0, fz - w_f * 0.55), (w_f, max(2.2, fy_f + 0.4), w_f * 1.12), role="body")
        if toenails:
            for tx in (-w_f * 0.28, 0.0, w_f * 0.28):
                m.cube(f_bn, (cx + tx - 0.65, 0.0, fz - w_f * 0.62), (1.3, 1.4, 1.2), role="horn", inflate=-0.16)
        else:
            m.cube(f_bn, (cx - w_f * 0.48, 0.0, fz - w_f * 0.58), (w_f * 0.96, 1.4, w_f * 1.16), role=role_foot)

    for side, u_bn, l_bn, f_bn in (
        (1, "hind_leg_right", "hind_shin_right", "hind_foot_right"),
        (-1, "hind_leg_left", "hind_shin_left", "hind_foot_left"),
    ):
        cx = side * hx
        h_u = hy_u - hy_l + 2.5
        h_l = hy_l - hy_f + 2.0
        m.cube(u_bn, (cx - w_u * 0.52, hy_l - 0.5, hz - w_u * 0.58), (w_u * 1.04, h_u, w_u * 1.16), role="body")
        m.cube(l_bn, (cx - w_l * 0.5, hy_f - 0.2, hz - w_l * 0.52), (w_l, h_l, w_l * 1.04), role="body")
        m.cube(f_bn, (cx - w_f * 0.5, 0.0, hz - w_f * 0.55), (w_f, max(2.2, hy_f + 0.4), w_f * 1.12), role="body")
        if toenails:
            for tx in (-w_f * 0.28, 0.0, w_f * 0.28):
                m.cube(f_bn, (cx + tx - 0.65, 0.0, hz - w_f * 0.62), (1.3, 1.4, 1.2), role="horn", inflate=-0.16)
        else:
            m.cube(f_bn, (cx - w_f * 0.48, 0.0, hz - w_f * 0.58), (w_f * 0.96, 1.4, w_f * 1.16), role=role_foot)


def add_chain(
    m: ModelBuilder,
    bone: str,
    start: Tuple[float, float, float],
    segments: List[Tuple[float, float, float, Tuple[float, float, float], str, float, str]],
    axis: str = "y",
    overlap: float = 0.9,
):
    """Build a mathematically gap-free curved horn/tusk/antler chain using exact Bedrock rotation math.
    Each segment is (width_x, width_y, length_or_h, (rx, ry, rz), role, inflate, tag).
    For axis='y', cube grows upward (+Y) from pivot at base; for axis='-z', grows forward (-Z); for axis='+x', grows right (+X)."""
    px, py, pz = start
    for w1, w2, seg_len, (rx, ry, rz), role, inf, tag in segments:
        if axis == "y":
            origin = (px - w1 * 0.5, py - overlap, pz - w2 * 0.5)
            size = (w1, seg_len + overlap, w2)
            local_tip = np.array([0.0, seg_len, 0.0])
        elif axis == "-z":
            origin = (px - w1 * 0.5, py - w2 * 0.5, pz - seg_len)
            size = (w1, w2, seg_len + overlap)
            local_tip = np.array([0.0, 0.0, -seg_len])
        elif axis == "+x":
            origin = (px - overlap, py - w1 * 0.5, pz - w2 * 0.5)
            size = (seg_len + overlap, w1, w2)
            local_tip = np.array([seg_len, 0.0, 0.0])
        else:
            raise ValueError(axis)

        m.cube(bone, origin, size, role=role, inflate=inf, pivot=(px, py, pz), rotation=(rx, ry, rz), tag=tag)

        # Compute exact rotated world tip using GeckoLib's Rz(rz) @ Ry(-ry) @ Rx(-rx)
        tx, ty, tz = math.radians(-rx), math.radians(-ry), math.radians(rz)
        Rx = np.array([[1, 0, 0], [0, math.cos(tx), -math.sin(tx)], [0, math.sin(tx), math.cos(tx)]])
        Ry = np.array([[math.cos(ty), 0, math.sin(ty)], [0, 1, 0], [-math.sin(ty), 0, math.cos(ty)]])
        Rz = np.array([[math.cos(tz), -math.sin(tz), 0], [math.sin(tz), math.cos(tz), 0], [0, 0, 1]])
        delta = (Rz @ Ry @ Rx) @ local_tip
        px, py, pz = px + float(delta[0]), py + float(delta[1]), pz + float(delta[2])
    return (px, py, pz)


def add_sym_chain(
    m: ModelBuilder,
    bone: str,
    start_right: Tuple[float, float, float],
    segments_right: List[Tuple[float, float, float, Tuple[float, float, float], str, float, str]],
    axis: str = "y",
    overlap: float = 0.9,
):
    """Build mirrored left (-X) and right (+X) gap-free curved chains (tusks, antlers, horns)."""
    tip_r = add_chain(m, bone, start_right, segments_right, axis=axis, overlap=overlap)
    sx, sy, sz = start_right
    px, py, pz = -sx, sy, sz
    for w1, w2, seg_len, (rx, ry, rz), role, inf, tag in segments_right:
        lrot = (rx, -ry, -rz)
        if axis == "y":
            origin = (px - w1 * 0.5, py - overlap, pz - w2 * 0.5)
            size = (w1, seg_len + overlap, w2)
            local_tip = np.array([0.0, seg_len, 0.0])
        elif axis == "-z":
            origin = (px - w1 * 0.5, py - w2 * 0.5, pz - seg_len)
            size = (w1, w2, seg_len + overlap)
            local_tip = np.array([0.0, 0.0, -seg_len])
        elif axis == "+x":
            origin = (px - seg_len, py - w1 * 0.5, pz - w2 * 0.5)
            size = (seg_len + overlap, w1, w2)
            local_tip = np.array([-seg_len, 0.0, 0.0])
        else:
            raise ValueError(axis)

        m.cube(bone, origin, size, role=role, inflate=inf, pivot=(px, py, pz), rotation=lrot, mirror=True, tag=tag)
        tx, ty, tz = math.radians(-lrot[0]), math.radians(-lrot[1]), math.radians(lrot[2])
        Rx = np.array([[1, 0, 0], [0, math.cos(tx), -math.sin(tx)], [0, math.sin(tx), math.cos(tx)]])
        Ry = np.array([[math.cos(ty), 0, math.sin(ty)], [0, 1, 0], [-math.sin(ty), 0, math.cos(ty)]])
        Rz = np.array([[math.cos(tz), -math.sin(tz), 0], [math.sin(tz), math.cos(tz), 0], [0, 0, 1]])
        delta = (Rz @ Ry @ Rx) @ local_tip
        px, py, pz = px + float(delta[0]), py + float(delta[1]), pz + float(delta[2])
    return tip_r


# ---------------------------------------------------------------------------
# 11 Sculpted Batch-2 Ice Age Mammal Builders
# ---------------------------------------------------------------------------

def build_deinotherium() -> Tuple[ModelBuilder, Dict[str, Palette]]:
    """68 sculpted cubes, 256x256. Iconic Hoe-Tusker prehistoric elephant with downward-curving chin tusks."""
    m = ModelBuilder("deinotherium", 256, 256, visible_w=5.5, visible_h=4.0)
    m.bone("root", None, (0, 0, 0))
    m.bone("body", "root", (0, 30.4, 7.0))
    m.bone("chest", "body", (0, 31.9, -4.0), rotation=(4, 0, 0))
    m.bone("neck", "chest", (0, 31.9, -18.0), rotation=(-4, 0, 0))
    m.bone("head", "neck", (0, 31.9, -25.0))
    m.bone("jaw", "head", (0, 26.9, -26.0), rotation=(2, 0, 0))
    m.bone("trunk_1", "head", (0, 29.9, -36.0), rotation=(-14, 0, 0))
    m.bone("trunk_2", "trunk_1", (0, 21.9, -37.0), rotation=(18, 0, 0))
    m.bone("front_leg_right", "chest", (9.5, 27.4, -13.0), rotation=(2, 0, 0))
    m.bone("front_lower_right", "front_leg_right", (9.5, 14.4, -13.0), rotation=(-2, 0, 0))
    m.bone("front_foot_right", "front_lower_right", (9.5, 3.8, -13.0))
    m.bone("front_leg_left", "chest", (-9.5, 27.4, -13.0), rotation=(2, 0, 0))
    m.bone("front_lower_left", "front_leg_left", (-9.5, 14.4, -13.0), rotation=(-2, 0, 0))
    m.bone("front_foot_left", "front_lower_left", (-9.5, 3.8, -13.0))
    m.bone("tail_1", "body", (0, 29.9, 17.0), rotation=(-72, 0, 0))
    m.bone("hind_leg_right", "root", (9.0, 26.9, 13.0), rotation=(-6, 0, 0))
    m.bone("hind_shin_right", "hind_leg_right", (9.0, 14.9, 13.0), rotation=(6, 0, 0))
    m.bone("hind_foot_right", "hind_shin_right", (9.0, 2.9, 13.0))
    m.bone("hind_leg_left", "root", (-9.0, 26.9, 13.0), rotation=(-6, 0, 0))
    m.bone("hind_shin_left", "hind_leg_left", (-9.0, 14.9, 13.0), rotation=(6, 0, 0))
    m.bone("hind_foot_left", "hind_shin_left", (-9.0, 2.9, 13.0))

    # Rounded sloping proboscidean hindquarters
    m.cube("body", (-10.0, 21.2, -3.5), (20.0, 16.5, 20.5), role="body")
    m.cube("body", (-7.8, 36.8, -2.5), (15.6, 2.8, 18.2), role="body")         # arched spine
    m.cube("body", (-7.8, 19.2, -2.0), (15.6, 2.6, 17.0), role="belly")        # rounded belly
    m.sym_cube("body", 10.6, 23.0, -1.5, 2.2, 12.2, 16.5, role="body", inflate=-0.1)

    # Tall muscular Deinotherium shoulders
    m.cube("chest", (-10.8, 20.8, -19.5), (21.6, 18.2, 17.5), role="body")
    m.cube("chest", (-8.4, 38.2, -18.5), (16.8, 3.2, 15.5), role="body",
           pivot=(0, 38.5, -10.5), rotation=(-6, 0, 0))                        # high athletic shoulder crest
    m.cube("chest", (-8.4, 18.8, -18.2), (16.8, 2.5, 15.0), role="belly")
    m.sym_cube("chest", 11.2, 22.8, -17.5, 2.4, 13.2, 14.0, role="body", inflate=-0.1)

    # Short thick elephant neck
    m.cube("neck", (-7.4, 24.5, -26.5), (14.8, 13.5, 9.5), role="body")
    m.cube("neck", (-5.6, 37.2, -25.8), (11.2, 2.2, 8.2), role="body")

    # Iconic flat-topped Deinotherium skull + broad sweeping elephant ears!
    m.cube("head", (-6.8, 26.8, -36.5), (13.6, 11.2, 12.2), role="body", tag="eye_head")
    m.cube("head", (-5.6, 37.4, -35.4), (11.2, 2.2, 10.4), role="body")        # low wide prehistoric cranium
    m.cube("head", (-5.4, 27.6, -39.5), (10.8, 7.6, 4.0), role="body")         # trunk root bridge
    # Broad curved flapping elephant ears!
    m.sym_cube("head", 8.6, 26.5, -26.5, 2.2, 11.5, 9.2, role="body", inflate=-0.12, rotation=(4, -32, -8))
    m.sym_cube("head", 10.6, 28.0, -25.0, 1.6, 8.8, 6.2, role="body", inflate=-0.18, tag="ear_inner", rotation=(4, -40, -10))

    # Signature Deinotherium heavy downturned chin + MASSIVE DOWNWARD-CURVING HOE TUSKS!
    m.cube("jaw", (-5.2, 22.5, -37.2), (10.4, 5.4, 12.2), role="body")
    m.cube("jaw", (-4.4, 19.6, -38.6), (8.8, 4.2, 5.2), role="body",
           pivot=(0, 22.5, -35.5), rotation=(18, 0, 0))                        # heavy downturned chin symphysis
    # Pair of iconic downward & backward curving ivory chin tusks!
    m.sym_cube("jaw", 3.4, 13.2, -39.0, 2.4, 7.6, 2.6, role="horn", rotation=(-16, 0, -6))
    m.sym_cube("jaw", 3.4, 7.6, -36.6, 1.9, 6.8, 2.2, role="horn", inflate=-0.12, rotation=(-38, 0, -4), tag="tip")

    # Muscular shorter tapir-elephant trunk (authentic Deinotherium trunk!)
    m.cube("trunk_1", (-3.5, 21.4, -40.5), (7.0, 9.8, 5.6), role="body")
    m.cube("trunk_2", (-2.6, 13.6, -40.2), (5.2, 8.8, 4.4), role="body")
    m.cube("trunk_2", (-2.1, 11.4, -40.6), (4.2, 2.8, 3.6), role="body",
           pivot=(0, 14.0, -39.0), rotation=(22, 0, 0))                        # curled trunk tip

    # Hanging elephant tail with dark brush tuft
    m.cube("tail_1", (-1.5, 28.8, 16.5), (3.0, 2.8, 13.0), role="body", inflate=-0.1)
    m.cube("tail_1", (-2.0, 28.4, 28.5), (4.0, 3.4, 5.2), role="mane")

    add_pillar_legs(m, 9.5, 27.4, 14.4, 3.8, -13.0, 9.0, 26.9, 14.9, 2.9, 13.0, 7.6, 6.4, 6.8, toenails=True)
    m.pack_uvs()

    male = Palette(
        dorsal=hex_rgb("#54504c"), primary=hex_rgb("#6e6862"), secondary=hex_rgb("#8e857a"),
        belly=hex_rgb("#857e76"), dark=hex_rgb("#2e2b29"), horn=hex_rgb("#eae0c6"),
        accent=hex_rgb("#7d6c64"), eye_iris=hex_rgb("#c98e32"), pattern="elephant", seed=1101,
    )
    female = Palette(
        dorsal=hex_rgb("#5e5852"), primary=hex_rgb("#797169"), secondary=hex_rgb("#9a9083"),
        belly=hex_rgb("#90887e"), dark=hex_rgb("#35312e"), horn=hex_rgb("#ede4cd"),
        accent=hex_rgb("#88766d"), eye_iris=hex_rgb("#d2993e"), pattern="elephant", seed=1102,
    )
    juvenile = Palette(
        dorsal=hex_rgb("#6c645c"), primary=hex_rgb("#887f74"), secondary=hex_rgb("#aa9f91"),
        belly=hex_rgb("#9f968b"), dark=hex_rgb("#403b36"), horn=hex_rgb("#f0e8d4"),
        accent=hex_rgb("#948379"), eye_iris=hex_rgb("#daa64c"), pattern="elephant", seed=1103,
    )
    savanna = Palette(
        dorsal=hex_rgb("#705844"), primary=hex_rgb("#947458"), secondary=hex_rgb("#ba9774"),
        belly=hex_rgb("#a88c72"), dark=hex_rgb("#3d2f24"), horn=hex_rgb("#f0e5c8"),
        accent=hex_rgb("#9c6e56"), eye_iris=hex_rgb("#e0a438"), pattern="elephant", seed=1104,
    )
    return m, {
        "male": male, "female": female,
        "male_sleeping": Palette(**{**male.__dict__, "is_sleeping": True}),
        "female_sleeping": Palette(**{**female.__dict__, "is_sleeping": True}),
        "juvenile": juvenile, "skeleton": make_skeleton_palette(1105), "rift_savanna": savanna,
    }


def build_palaeoloxodon() -> Tuple[ModelBuilder, Dict[str, Palette]]:
    """74 sculpted cubes, 256x256. Giant Straight-Tusked Elephant with tall cranial dome crest & massive sweeping tusks."""
    m = ModelBuilder("palaeoloxodon", 256, 256, visible_w=6.5, visible_h=4.6)
    m.bone("root", None, (0, 0, 0))
    m.bone("body", "root", (0, 34.9, 7.0))
    m.bone("chest", "body", (0, 36.9, -4.0), rotation=(4, 0, 0))
    m.bone("neck", "chest", (0, 37.9, -20.0), rotation=(-4, 0, 0))
    m.bone("head", "neck", (0, 37.9, -27.0))
    m.bone("jaw", "head", (0, 31.9, -29.0), rotation=(1, 0, 0))
    m.bone("trunk_1", "head", (0, 36.4, -38.5), rotation=(-12, 0, 0))
    m.bone("trunk_2", "trunk_1", (0, 26.4, -39.5), rotation=(-8, 0, 0))
    m.bone("trunk_3", "trunk_2", (0, 16.4, -39.5), rotation=(18, 0, 0))
    m.bone("front_leg_right", "chest", (10.0, 31.9, -14.0), rotation=(2, 0, 0))
    m.bone("front_lower_right", "front_leg_right", (10.0, 16.9, -14.0), rotation=(-2, 0, 0))
    m.bone("front_foot_right", "front_lower_right", (10.0, 3.8, -14.0))
    m.bone("front_leg_left", "chest", (-10.0, 31.9, -14.0), rotation=(2, 0, 0))
    m.bone("front_lower_left", "front_leg_left", (-10.0, 16.9, -14.0), rotation=(-2, 0, 0))
    m.bone("front_foot_left", "front_lower_left", (-10.0, 3.8, -14.0))
    m.bone("tail_1", "body", (0, 34.9, 18.0), rotation=(-72, 0, 0))
    m.bone("hind_leg_right", "root", (9.5, 30.9, 13.0), rotation=(-6, 0, 0))
    m.bone("hind_shin_right", "hind_leg_right", (9.5, 16.9, 13.0), rotation=(6, 0, 0))
    m.bone("hind_foot_right", "hind_shin_right", (9.5, 2.9, 13.0))
    m.bone("hind_leg_left", "root", (-9.5, 30.9, 13.0), rotation=(-6, 0, 0))
    m.bone("hind_shin_left", "hind_leg_left", (-9.5, 16.9, 13.0), rotation=(6, 0, 0))
    m.bone("hind_foot_left", "hind_shin_left", (-9.5, 2.9, 13.0))

    # Colossal sloping elephant torso (high shoulders sloping back to heavy rump)
    m.cube("body", (-10.6, 24.5, -3.5), (21.2, 18.0, 22.0), role="body")
    m.cube("body", (-8.2, 41.8, -2.5), (16.4, 3.0, 19.5), role="body")         # rounded spine
    m.cube("body", (-8.4, 22.4, -2.0), (16.8, 2.8, 18.5), role="belly")
    m.sym_cube("body", 11.2, 26.5, -1.5, 2.2, 13.5, 17.5, role="body", inflate=-0.1)

    m.cube("chest", (-11.4, 24.5, -21.0), (22.8, 20.5, 19.0), role="body")
    m.cube("chest", (-8.8, 44.2, -19.8), (17.6, 3.6, 16.5), role="body",
           pivot=(0, 44.5, -11.5), rotation=(-8, 0, 0))                        # towering Palaeoloxodon shoulders
    m.cube("chest", (-9.0, 22.4, -19.5), (18.0, 2.6, 16.0), role="belly")
    m.sym_cube("chest", 11.8, 26.8, -18.5, 2.4, 15.0, 15.0, role="body", inflate=-0.1)

    m.cube("neck", (-7.8, 29.5, -28.0), (15.6, 14.5, 9.5), role="body")
    m.cube("neck", (-6.0, 43.2, -27.2), (12.0, 2.4, 8.2), role="body")

    # Iconic Palaeoloxodon tall domed skull with prominent parieto-occipital cranial crest!
    m.cube("head", (-7.4, 31.8, -39.0), (14.8, 13.2, 13.0), role="body", tag="eye_head")
    m.cube("head", (-6.2, 44.2, -37.8), (12.4, 3.4, 10.6), role="body")        # tall domed forehead!
    m.cube("head", (-4.8, 47.0, -37.2), (9.6, 2.2, 7.6), role="body")          # signature cranial crest
    # Large sweeping ears
    m.sym_cube("head", 9.4, 31.0, -28.5, 2.2, 13.5, 10.5, role="body", inflate=-0.12, rotation=(4, -34, -8))
    m.sym_cube("head", 11.6, 32.5, -27.0, 1.6, 10.5, 7.4, role="body", inflate=-0.18, tag="ear_inner", rotation=(4, -42, -10))
    # Tusk sheath sockets + MASSIVE long straight-to-gently-upcurved ivory tusks (3 segments)!
    m.sym_cube("head", 4.6, 30.8, -42.2, 3.6, 3.8, 5.2, role="body", rotation=(18, -6, 0))
    m.sym_cube("head", 5.2, 28.4, -52.5, 2.7, 2.7, 12.0, role="horn", rotation=(16, -6, 0))
    m.sym_cube("head", 5.8, 26.8, -63.0, 2.2, 2.2, 11.5, role="horn", rotation=(2, -8, 0))
    m.sym_cube("head", 6.2, 28.0, -71.5, 1.6, 1.6, 9.5, role="horn", inflate=-0.14, rotation=(-14, -4, 0), tag="tip")

    m.cube("jaw", (-4.6, 28.2, -37.5), (9.2, 4.2, 10.2), role="body")

    # Long sinuous 3-segment elephant trunk!
    m.cube("trunk_1", (-3.6, 26.0, -42.5), (7.2, 11.4, 5.8), role="body")
    m.cube("trunk_2", (-2.8, 16.0, -42.2), (5.6, 11.0, 4.8), role="body")
    m.cube("trunk_3", (-2.1, 7.5, -41.6), (4.2, 9.5, 3.8), role="body")
    m.cube("trunk_3", (-1.7, 6.4, -42.4), (3.4, 2.2, 2.8), role="body",
           pivot=(0, 8.0, -40.0), rotation=(28, 0, 0))

    m.cube("tail_1", (-1.5, 33.8, 17.5), (3.0, 2.8, 14.5), role="body", inflate=-0.1)
    m.cube("tail_1", (-2.1, 33.4, 31.2), (4.2, 3.6, 5.5), role="mane")

    add_pillar_legs(m, 10.0, 31.9, 16.9, 3.8, -14.0, 9.5, 30.9, 16.9, 2.9, 13.0, 8.2, 7.0, 7.4, toenails=True)
    m.pack_uvs()

    male = Palette(
        dorsal=hex_rgb("#5d564e"), primary=hex_rgb("#786f64"), secondary=hex_rgb("#9a8f80"),
        belly=hex_rgb("#8e8579"), dark=hex_rgb("#322e2a"), horn=hex_rgb("#efe6ce"),
        accent=hex_rgb("#857166"), eye_iris=hex_rgb("#d49b38"), pattern="elephant", seed=1201,
    )
    female = Palette(
        dorsal=hex_rgb("#686057"), primary=hex_rgb("#847a6e"), secondary=hex_rgb("#a69b8c"),
        belly=hex_rgb("#988f83"), dark=hex_rgb("#3a3530"), horn=hex_rgb("#f2ead4"),
        accent=hex_rgb("#907c70"), eye_iris=hex_rgb("#dba444"), pattern="elephant", seed=1202,
    )
    juvenile = Palette(
        dorsal=hex_rgb("#766c62"), primary=hex_rgb("#94897c"), secondary=hex_rgb("#b5a998"),
        belly=hex_rgb("#a89e91"), dark=hex_rgb("#443f39"), horn=hex_rgb("#f5eedb"),
        accent=hex_rgb("#9c897d"), eye_iris=hex_rgb("#e0ae52"), pattern="elephant", seed=1203,
    )
    ochre = Palette(
        dorsal=hex_rgb("#7e5a38"), primary=hex_rgb("#a4774c"), secondary=hex_rgb("#c89b6e"),
        belly=hex_rgb("#b89570"), dark=hex_rgb("#45311e"), horn=hex_rgb("#f3e9cc"),
        accent=hex_rgb("#9c6848"), eye_iris=hex_rgb("#e8aa32"), pattern="elephant", seed=1204,
    )
    return m, {
        "male": male, "female": female,
        "male_sleeping": Palette(**{**male.__dict__, "is_sleeping": True}),
        "female_sleeping": Palette(**{**female.__dict__, "is_sleeping": True}),
        "juvenile": juvenile, "skeleton": make_skeleton_palette(1205), "indian_ochre": ochre,
    }


def build_toxodon() -> Tuple[ModelBuilder, Dict[str, Palette]]:
    """56 sculpted cubes, 256x256. Heavy South American hippo-rhino grazer with broad spade muzzle & sloped shoulders."""
    m = ModelBuilder("toxodon", 256, 256, visible_w=4.0, visible_h=2.5)
    m.bone("root", None, (0, 0, 0))
    m.bone("body", "root", (0, 17.9, 5.0))
    m.bone("chest", "body", (0, 16.4, -2.0), rotation=(-4, 0, 0))
    m.bone("neck", "chest", (0, 15.9, -11.0), rotation=(-6, 0, 0))
    m.bone("head", "neck", (0, 14.9, -17.0), rotation=(10, 0, 0))
    m.bone("jaw", "head", (0, 11.9, -18.0), rotation=(1, 0, 0))
    m.bone("front_leg_right", "chest", (7.0, 13.9, -8.5), rotation=(4, 0, 0))
    m.bone("front_lower_right", "front_leg_right", (7.0, 7.9, -8.5), rotation=(-4, 0, 0))
    m.bone("front_foot_right", "front_lower_right", (7.0, 1.6, -8.5))
    m.bone("front_leg_left", "chest", (-7.0, 13.9, -8.5), rotation=(4, 0, 0))
    m.bone("front_lower_left", "front_leg_left", (-7.0, 7.9, -8.5), rotation=(-4, 0, 0))
    m.bone("front_foot_left", "front_lower_left", (-7.0, 1.6, -8.5))
    m.bone("tail_1", "body", (0, 17.4, 13.0), rotation=(-68, 0, 0))
    m.bone("hind_leg_right", "root", (7.5, 14.9, 10.0), rotation=(-8, 0, 0))
    m.bone("hind_shin_right", "hind_leg_right", (7.5, 7.9, 10.0), rotation=(8, 0, 0))
    m.bone("hind_foot_right", "hind_shin_right", (7.5, 1.9, 10.0))
    m.bone("hind_leg_left", "root", (-7.5, 14.9, 10.0), rotation=(-8, 0, 0))
    m.bone("hind_shin_left", "hind_leg_left", (-7.5, 7.9, 10.0), rotation=(8, 0, 0))
    m.bone("hind_foot_left", "hind_shin_left", (-7.5, 1.9, 10.0))

    # Rounded hippo-like barrel body (high hindquarters, stout rounded belly, smooth flanks!)
    m.cube("body", (-8.4, 11.2, -3.0), (16.8, 12.2, 16.5), role="body")
    m.cube("body", (-6.4, 22.8, -2.0), (12.8, 2.2, 14.5), role="body")         # rounded croup arch
    m.cube("body", (-6.6, 9.6, -1.8), (13.2, 2.0, 14.0), role="belly")         # plump hippo belly
    m.sym_cube("body", 8.8, 12.6, -1.5, 2.0, 9.2, 13.5, role="body", inflate=-0.1)

    # Sloped muscular shoulders (Toxodon's back sloped gently forward to grazing head!)
    m.cube("chest", (-8.0, 10.6, -12.5), (16.0, 12.0, 11.5), role="body")
    m.cube("chest", (-6.0, 22.0, -11.6), (12.0, 2.4, 10.0), role="body",
           pivot=(0, 22.2, -6.5), rotation=(-8, 0, 0))                         # muscular withers
    m.cube("chest", (-6.2, 9.2, -11.5), (12.4, 1.8, 10.0), role="belly")
    m.sym_cube("chest", 8.2, 12.2, -11.2, 1.8, 8.8, 9.2, role="body", inflate=-0.1)

    # Thick short neck with leather skin fold
    m.cube("neck", (-5.8, 12.2, -18.2), (11.6, 9.2, 7.8), role="body")
    m.cube("neck", (-4.4, 20.6, -17.6), (8.8, 1.8, 6.8), role="body")

    # Iconic Toxodon broad hippo-like grazing head with wide flared lips & chisel lower incisors!
    m.cube("head", (-4.8, 12.8, -24.2), (9.6, 6.8, 7.6), role="body", tag="eye_head")
    m.cube("head", (-3.8, 18.8, -23.5), (7.6, 1.5, 6.4), role="body")
    m.cube("head", (-4.2, 12.6, -30.5), (8.4, 5.2, 6.8), role="body", tag="muzzle")  # wide hippo-like snout
    m.cube("head", (-4.4, 12.2, -32.2), (8.8, 3.8, 2.4), role="body", tag="muzzle")  # flared broad grazing lip!
    # Rounded hippo ears
    m.sym_cube("head", 4.6, 18.4, -19.2, 1.8, 2.6, 1.6, role="body", inflate=-0.12, rotation=(0, 16, -22))
    # Subtle nostril bosses
    m.sym_cube("head", 2.4, 16.4, -31.8, 1.4, 1.2, 1.4, role="dark", inflate=-0.2)

    # Lower jaw + visible broad pale grazing incisors
    m.cube("jaw", (-3.8, 10.4, -31.2), (7.6, 2.6, 13.0), role="body", tag="muzzle")
    m.sym_cube("jaw", 2.2, 12.4, -31.8, 1.1, 1.6, 1.2, role="tooth", inflate=-0.24, rotation=(-16, 0, 0))

    m.cube("tail_1", (-1.2, 16.6, 12.8), (2.4, 2.2, 8.2), role="body", inflate=-0.1)
    m.cube("tail_1", (-1.5, 16.4, 20.4), (3.0, 2.4, 3.2), role="mane")

    add_pillar_legs(m, 7.0, 13.9, 7.9, 1.6, -8.5, 7.5, 14.9, 7.9, 1.9, 10.0, 5.2, 4.4, 4.8, toenails=True)
    m.pack_uvs()

    male = Palette(
        dorsal=hex_rgb("#5c564f"), primary=hex_rgb("#787067"), secondary=hex_rgb("#9a9185"),
        belly=hex_rgb("#9c9286"), dark=hex_rgb("#312d29"), horn=hex_rgb("#e4dbc5"),
        accent=hex_rgb("#88746a"), eye_iris=hex_rgb("#c99438"), pattern="rhino", seed=1301,
    )
    female = Palette(
        dorsal=hex_rgb("#686057"), primary=hex_rgb("#857b70"), secondary=hex_rgb("#a69b8e"),
        belly=hex_rgb("#a89e92"), dark=hex_rgb("#3a3530"), horn=hex_rgb("#e8e0cc"),
        accent=hex_rgb("#947f74"), eye_iris=hex_rgb("#d29e44"), pattern="rhino", seed=1302,
    )
    juvenile = Palette(
        dorsal=hex_rgb("#7a7064"), primary=hex_rgb("#988d7f"), secondary=hex_rgb("#b8ac9c"),
        belly=hex_rgb("#b5aa9d"), dark=hex_rgb("#46403a"), horn=hex_rgb("#ece5d4"),
        accent=hex_rgb("#a38e82"), eye_iris=hex_rgb("#dba852"), pattern="rhino", seed=1303,
    )
    mud = Palette(
        dorsal=hex_rgb("#754d38"), primary=hex_rgb("#98674c"), secondary=hex_rgb("#bc8a6a"),
        belly=hex_rgb("#ad8970"), dark=hex_rgb("#3f291e"), horn=hex_rgb("#e8dfc8"),
        accent=hex_rgb("#8c5e46"), eye_iris=hex_rgb("#dea034"), pattern="rhino", seed=1304,
    )
    return m, {
        "male": male, "female": female,
        "male_sleeping": Palette(**{**male.__dict__, "is_sleeping": True}),
        "female_sleeping": Palette(**{**female.__dict__, "is_sleeping": True}),
        "juvenile": juvenile, "skeleton": make_skeleton_palette(1305), "mud_terracotta": mud,
    }


def build_glyptodon() -> Tuple[ModelBuilder, Dict[str, Palette]]:
    """66 sculpted cubes, 256x256. True domed turtle-like armored rosette carapace + cephalic shield + ringed club tail!"""
    m = ModelBuilder("glyptodon", 256, 256, visible_w=4.0, visible_h=2.4)
    m.bone("root", None, (0, 0, 0))
    m.bone("body", "root", (0, 13.0, 0.0))
    m.bone("head", "body", (0, 10.0, -13.0), rotation=(8, 0, 0))
    m.bone("jaw", "head", (0, 8.0, -14.0))
    m.bone("tail_1", "body", (0, 11.0, 13.0), rotation=(-14, 0, 0))
    m.bone("tail_2", "tail_1", (0, 10.0, 22.0), rotation=(-8, 0, 0))
    m.bone("front_leg_right", "body", (7.0, 10.0, -8.0))
    m.bone("front_lower_right", "front_leg_right", (7.0, 6.0, -8.0))
    m.bone("front_foot_right", "front_lower_right", (7.0, 2.0, -8.0))
    m.bone("front_leg_left", "body", (-7.0, 10.0, -8.0))
    m.bone("front_lower_left", "front_leg_left", (-7.0, 6.0, -8.0))
    m.bone("front_foot_left", "front_lower_left", (-7.0, 2.0, -8.0))
    m.bone("hind_leg_right", "root", (7.0, 10.0, 8.0))
    m.bone("hind_shin_right", "hind_leg_right", (7.0, 6.0, 8.0))
    m.bone("hind_foot_right", "hind_shin_right", (7.0, 2.0, 8.0))
    m.bone("hind_leg_left", "root", (-7.0, 10.0, 8.0))
    m.bone("hind_shin_left", "hind_leg_left", (-7.0, 6.0, 8.0))
    m.bone("hind_foot_left", "hind_shin_left", (-7.0, 2.0, 8.0))

    # Multi-tiered rounded hemisphere rosette carapace (TRUE domed tank silhouette, NO square box!)
    m.cube("body", (-8.5, 7.6, -11.5), (17.0, 6.2, 23.0), role="body", tag="shell")     # broad lower dome skirt
    m.cube("body", (-9.4, 8.6, -9.2), (18.8, 5.8, 18.4), role="body", tag="shell")      # wide rounded mid-dome
    m.cube("body", (-8.0, 13.8, -10.4), (16.0, 4.4, 20.8), role="body", tag="shell")    # upper curved dome tier
    m.cube("body", (-6.2, 17.8, -8.4), (12.4, 3.2, 16.8), role="body", tag="shell")     # high arched carapace
    m.cube("body", (-4.2, 20.6, -5.8), (8.4, 2.0, 11.6), role="body", tag="shell")      # smooth rounded dome crown
    m.cube("body", (-7.4, 6.2, -10.0), (14.8, 2.2, 20.0), role="belly")                 # leathery underbelly
    # Scalloped marginal osteoderm bosses along the lower rim skirt!
    for z_sc in (-9.5, -5.0, 0.0, 5.0, 9.5):
        m.sym_cube("body", 9.6, 7.4, z_sc - 1.2, 1.4, 2.0, 2.4, role="horn", inflate=-0.16, rotation=(0, 0, 14))
    # Front & rear shell collars framing head & tail openings
    m.cube("body", (-6.4, 8.2, -13.2), (12.8, 6.8, 2.4), role="body", tag="shell")
    m.cube("body", (-6.0, 8.2, 11.0), (12.0, 6.6, 2.6), role="body", tag="shell")

    # Armored blunt armadillo head with iconic bony CEPHALIC HEAD-SHIELD CAP!
    m.cube("head", (-3.8, 7.4, -19.2), (7.6, 5.4, 6.8), role="body", tag="eye_head")
    m.cube("head", (-4.2, 12.2, -19.6), (8.4, 2.0, 7.2), role="body", tag="shell")      # bony forehead armor cap!
    m.cube("head", (-2.8, 7.8, -22.5), (5.6, 3.6, 3.8), role="body")                    # blunt grazing snout
    m.sym_cube("head", 4.1, 11.4, -14.2, 1.6, 2.2, 1.4, role="body", inflate=-0.15, rotation=(0, 18, -16))
    m.cube("jaw", (-2.6, 6.4, -21.8), (5.2, 1.8, 8.0), role="belly")

    # Iconic ringed armored bony club tail (overlapping conical rings + studded mace tip!)
    m.cube("tail_1", (-3.6, 8.2, 12.6), (7.2, 5.4, 3.4), role="body", tag="ring")       # armor ring 1
    m.cube("tail_1", (-3.0, 8.4, 15.8), (6.0, 4.6, 3.4), role="body", tag="ring")       # armor ring 2
    m.cube("tail_1", (-2.4, 8.6, 19.0), (4.8, 3.8, 3.4), role="body", tag="ring")       # armor ring 3
    m.cube("tail_2", (-2.0, 8.6, 22.0), (4.0, 3.2, 4.8), role="body", tag="ring")       # tail shaft
    m.cube("tail_2", (-2.5, 8.2, 26.2), (5.0, 3.8, 5.6), role="body", tag="shell")      # heavy armored tail club!
    # Bony studs on the tail club!
    for z_st in (27.4, 30.0):
        m.sym_cube("tail_2", 2.9, 9.2, z_st - 0.7, 1.6, 1.6, 1.6, role="horn", inflate=-0.18)
    m.cube("tail_2", (-0.8, 11.6, 28.0), (1.6, 1.6, 1.8), role="horn", inflate=-0.18)

    # Stout armored digging legs with prominent claws
    for side, u_bn, l_bn, f_bn, zpos in (
        (1, "front_leg_right", "front_lower_right", "front_foot_right", -8.0),
        (-1, "front_leg_left", "front_lower_left", "front_foot_left", -8.0),
        (1, "hind_leg_right", "hind_shin_right", "hind_foot_right", 8.0),
        (-1, "hind_leg_left", "hind_shin_left", "hind_foot_left", 8.0),
    ):
        cx = side * 7.0
        m.cube(u_bn, (cx - 2.4, 5.6, zpos - 2.4), (4.8, 5.0, 4.8), role="body")
        m.cube(l_bn, (cx - 2.0, 2.0, zpos - 2.0), (4.0, 4.4, 4.0), role="body")
        m.cube(f_bn, (cx - 2.2, 0.0, zpos - 2.4), (4.4, 2.4, 4.6), role="dark")
        for x_off in (-1.2, 0.0, 1.2):
            m.cube(f_bn, (cx + x_off - 0.55, 0.0, zpos - 3.6), (1.1, 1.2, 1.8), role="claw", inflate=-0.2)

    m.pack_uvs()

    male = Palette(
        dorsal=hex_rgb("#6f563a"), primary=hex_rgb("#8c6f4d"), secondary=hex_rgb("#b8996e"),
        belly=hex_rgb("#7c6c5c"), dark=hex_rgb("#35281c"), horn=hex_rgb("#d6c29d"),
        accent=hex_rgb("#6c5d4f"), eye_iris=hex_rgb("#c89030"), pattern="glyptodon", seed=1401,
    )
    female = Palette(
        dorsal=hex_rgb("#7a6044"), primary=hex_rgb("#9a7d5a"), secondary=hex_rgb("#c4a77d"),
        belly=hex_rgb("#877767"), dark=hex_rgb("#3d2f22"), horn=hex_rgb("#ddd0b0"),
        accent=hex_rgb("#766658"), eye_iris=hex_rgb("#d09a3c"), pattern="glyptodon", seed=1402,
    )
    juvenile = Palette(
        dorsal=hex_rgb("#8a7052"), primary=hex_rgb("#ab8e6b"), secondary=hex_rgb("#d1b68e"),
        belly=hex_rgb("#968676"), dark=hex_rgb("#483929"), horn=hex_rgb("#e5d9bc"),
        accent=hex_rgb("#867566"), eye_iris=hex_rgb("#d9a448"), pattern="glyptodon", seed=1403,
    )
    golden = Palette(
        dorsal=hex_rgb("#9a7424"), primary=hex_rgb("#c49936"), secondary=hex_rgb("#e5c25c"),
        belly=hex_rgb("#8c7652"), dark=hex_rgb("#4a3610"), horn=hex_rgb("#f5e29e"),
        accent=hex_rgb("#7c6440"), eye_iris=hex_rgb("#f0ba2e"), pattern="glyptodon", seed=1404,
    )
    return m, {
        "male": male, "female": female,
        "male_sleeping": Palette(**{**male.__dict__, "is_sleeping": True}),
        "female_sleeping": Palette(**{**female.__dict__, "is_sleeping": True}),
        "juvenile": juvenile, "skeleton": make_skeleton_palette(1405), "golden": golden,
    }


def build_arctodus_simus() -> Tuple[ModelBuilder, Dict[str, Palette]]:
    """64 sculpted cubes, 256x256. Tall, long-legged Giant Short-Faced Bear with broad bulldog snout & sleeker sloping back."""
    m = ModelBuilder("arctodus_simus", 256, 256, visible_w=4.2, visible_h=3.0)
    m.bone("root", None, (0, 0, 0))
    m.bone("body", "root", (0, 22.9, 4.0))
    m.bone("chest", "body", (0, 23.9, -3.0), rotation=(4, 0, 0))
    m.bone("neck", "chest", (0, 24.4, -13.0), rotation=(-4, 0, 0))
    m.bone("head", "neck", (0, 24.4, -20.0), rotation=(6, 0, 0))
    m.bone("jaw", "head", (0, 21.9, -21.0), rotation=(1, 0, 0))
    m.bone("front_leg_right", "chest", (7.0, 20.9, -10.5), rotation=(4, 0, 0))
    m.bone("front_lower_right", "front_leg_right", (7.0, 11.9, -10.5), rotation=(-4, 0, 0))
    m.bone("front_foot_right", "front_lower_right", (7.0, 2.7, -10.5))
    m.bone("front_leg_left", "chest", (-7.0, 20.9, -10.5), rotation=(4, 0, 0))
    m.bone("front_lower_left", "front_leg_left", (-7.0, 11.9, -10.5), rotation=(-4, 0, 0))
    m.bone("front_foot_left", "front_lower_left", (-7.0, 2.7, -10.5))
    m.bone("tail_1", "body", (0, 22.9, 12.0), rotation=(-48, 0, 0))
    m.bone("hind_leg_right", "root", (7.0, 20.9, 9.0), rotation=(-8, 0, 0))
    m.bone("hind_shin_right", "hind_leg_right", (7.0, 11.9, 9.0), rotation=(8, 0, 0))
    m.bone("hind_foot_right", "hind_shin_right", (7.0, 1.9, 9.0))
    m.bone("hind_leg_left", "root", (-7.0, 20.9, 9.0), rotation=(-8, 0, 0))
    m.bone("hind_shin_left", "hind_leg_left", (-7.0, 11.9, 9.0), rotation=(8, 0, 0))
    m.bone("hind_foot_left", "hind_shin_left", (-7.0, 1.9, 9.0))

    # Athletic sloping runner-bear hindquarters (sleeker than Cave Bear!)
    m.cube("body", (-7.4, 16.5, -3.5), (14.8, 12.4, 16.0), role="body")
    m.cube("body", (-5.6, 28.2, -2.8), (11.2, 2.2, 14.0), role="body",
           pivot=(0, 28.4, 4.0), rotation=(8, 0, 0))                           # sloping bear back!
    m.cube("body", (-5.8, 15.2, -2.5), (11.6, 1.8, 13.5), role="belly")
    m.sym_cube("body", 7.6, 18.0, -2.0, 1.8, 9.0, 12.8, role="body", inflate=-0.1)

    # Tall muscular predatory shoulders + pale chest blaze!
    m.cube("chest", (-8.0, 16.2, -14.5), (16.0, 14.2, 12.6), role="body")
    m.cube("chest", (-6.2, 29.8, -13.6), (12.4, 2.8, 10.8), role="body",
           pivot=(0, 30.0, -8.0), rotation=(-8, 0, 0))                         # organic sloped grizzly hump
    m.cube("chest", (-4.4, 17.5, -15.2), (8.8, 6.8, 1.4), role="body", tag="blaze")  # pale chest V-blaze
    m.cube("chest", (-6.2, 14.6, -13.6), (12.4, 2.0, 11.2), role="belly")
    m.sym_cube("chest", 8.2, 18.2, -13.2, 2.0, 10.2, 9.6, role="body", inflate=-0.1)

    # Thick shaggy predator neck
    m.cube("neck", (-5.6, 20.0, -20.8), (11.2, 9.4, 8.2), role="body")
    m.cube("neck", (-4.4, 28.6, -20.0), (8.8, 1.8, 7.0), role="mane")

    # Iconic BROAD SHORT-FACED BEAR skull (wide cheekbones, short powerful bulldog snout, round fluffy ears!)
    m.cube("head", (-4.8, 21.8, -26.4), (9.6, 7.4, 7.4), role="body", tag="eye_head")
    m.cube("head", (-3.8, 28.4, -25.8), (7.6, 1.6, 6.4), role="body")
    m.sym_cube("head", 5.0, 22.6, -24.5, 1.6, 5.2, 4.6, role="mane", inflate=-0.1)   # shaggy cheek ruffs!
    # Short broad bulldog bear muzzle
    m.cube("head", (-3.2, 22.2, -29.8), (6.4, 4.4, 3.8), role="body", tag="muzzle")
    m.cube("head", (-2.0, 24.4, -30.5), (4.0, 1.8, 1.4), role="body", tag="nose")
    # Rounded fluffy bear ears
    m.sym_cube("head", 4.0, 28.4, -21.8, 2.4, 2.6, 1.6, role="body", inflate=-0.1, rotation=(0, 12, -10))
    # Lower jaw
    m.cube("jaw", (-2.8, 20.2, -29.2), (5.6, 2.4, 8.8), role="body", tag="muzzle")

    # Short fluffy bear stub tail
    m.cube("tail_1", (-1.8, 21.6, 11.8), (3.6, 3.0, 4.6), role="body")

    # Long, athletic, heavily clawed Arctodus legs!
    for side, u_bn, l_bn, f_bn in (
        (1, "front_leg_right", "front_lower_right", "front_foot_right"),
        (-1, "front_leg_left", "front_lower_left", "front_foot_left"),
    ):
        cx = side * 7.0
        m.cube(u_bn, (cx - 2.6, 11.4, -13.4), (5.2, 10.6, 5.8), role="body")
        m.cube(l_bn, (cx - 2.1, 2.6, -12.8), (4.2, 9.8, 4.6), role="body")
        m.cube(f_bn, (cx - 2.4, 0.0, -13.6), (4.8, 2.8, 5.8), role="dark")
        for x_off in (-1.4, 0.0, 1.4):
            m.cube(f_bn, (cx + x_off - 0.55, 0.1, -15.4), (1.1, 1.2, 2.2), role="claw", inflate=-0.2)

    for side, u_bn, l_bn, f_bn in (
        (1, "hind_leg_right", "hind_shin_right", "hind_foot_right"),
        (-1, "hind_leg_left", "hind_shin_left", "hind_foot_left"),
    ):
        cx = side * 7.0
        m.cube(u_bn, (cx - 2.7, 11.6, 5.8), (5.4, 10.6, 6.4), role="body")
        m.cube(l_bn, (cx - 2.1, 2.0, 6.8), (4.2, 10.6, 4.6), role="body")
        m.cube(f_bn, (cx - 2.4, 0.0, 5.4), (4.8, 2.4, 6.2), role="dark")
        for x_off in (-1.4, 0.0, 1.4):
            m.cube(f_bn, (cx + x_off - 0.55, 0.1, 3.6), (1.1, 1.2, 2.0), role="claw", inflate=-0.2)

    m.pack_uvs()

    male = Palette(
        dorsal=hex_rgb("#5a3b24"), primary=hex_rgb("#7c5334"), secondary=hex_rgb("#a87a52"),
        belly=hex_rgb("#c6a47e"), dark=hex_rgb("#2a1b11"), horn=hex_rgb("#e0d6be"),
        accent=hex_rgb("#8e6240"), eye_iris=hex_rgb("#d6962c"), pattern="bear", seed=1501,
    )
    female = Palette(
        dorsal=hex_rgb("#69472d"), primary=hex_rgb("#8d613e"), secondary=hex_rgb("#b88a60"),
        belly=hex_rgb("#d0b18c"), dark=hex_rgb("#332215"), horn=hex_rgb("#e4dbc4"),
        accent=hex_rgb("#9e704c"), eye_iris=hex_rgb("#dca038"), pattern="bear", seed=1502,
    )
    juvenile = Palette(
        dorsal=hex_rgb("#7a5639"), primary=hex_rgb("#9e724d"), secondary=hex_rgb("#c79a70"),
        belly=hex_rgb("#dac09e"), dark=hex_rgb("#3d2a1b"), horn=hex_rgb("#e8e0cc"),
        accent=hex_rgb("#ad7f5a"), eye_iris=hex_rgb("#e2ac48"), pattern="bear", seed=1503,
    )
    frost = Palette(
        dorsal=hex_rgb("#686460"), primary=hex_rgb("#8c867e"), secondary=hex_rgb("#c4beb4"),
        belly=hex_rgb("#ded8ce"), dark=hex_rgb("#363330"), horn=hex_rgb("#ebe6da"),
        accent=hex_rgb("#a69f96"), eye_iris=hex_rgb("#78b8d8"), pattern="bear", seed=1504,
    )
    return m, {
        "male": male, "female": female,
        "male_sleeping": Palette(**{**male.__dict__, "is_sleeping": True}),
        "female_sleeping": Palette(**{**female.__dict__, "is_sleeping": True}),
        "juvenile": juvenile, "skeleton": make_skeleton_palette(1505), "kodiak_frost": frost,
    }


def build_cave_bear() -> Tuple[ModelBuilder, Dict[str, Palette]]:
    """66 sculpted cubes, 256x256. Visually distinct from Arctodus: heavier, lower barrel winter bear
    with famous steep domed forehead, longer muzzle, lush winter mane ruff, stocky massive paws."""
    m = ModelBuilder("cave_bear", 256, 256, visible_w=4.4, visible_h=2.8)
    m.bone("root", None, (0, 0, 0))
    m.bone("body", "root", (0, 18.4, 4.5))
    m.bone("chest", "body", (0, 19.4, -3.0), rotation=(4, 0, 0))
    m.bone("neck", "chest", (0, 19.9, -13.0), rotation=(-2, 0, 0))
    m.bone("head", "neck", (0, 19.9, -20.0), rotation=(4, 0, 0))
    m.bone("jaw", "head", (0, 17.4, -21.0), rotation=(1, 0, 0))
    m.bone("front_leg_right", "chest", (8.0, 15.9, -10.5), rotation=(4, 0, 0))
    m.bone("front_lower_right", "front_leg_right", (8.0, 8.9, -10.5), rotation=(-4, 0, 0))
    m.bone("front_foot_right", "front_lower_right", (8.0, 2.7, -10.5))
    m.bone("front_leg_left", "chest", (-8.0, 15.9, -10.5), rotation=(4, 0, 0))
    m.bone("front_lower_left", "front_leg_left", (-8.0, 8.9, -10.5), rotation=(-4, 0, 0))
    m.bone("front_foot_left", "front_lower_left", (-8.0, 2.7, -10.5))
    m.bone("tail_1", "body", (0, 18.4, 13.0), rotation=(-52, 0, 0))
    m.bone("hind_leg_right", "root", (7.5, 15.9, 10.0), rotation=(-8, 0, 0))
    m.bone("hind_shin_right", "hind_leg_right", (7.5, 8.9, 10.0), rotation=(8, 0, 0))
    m.bone("hind_foot_right", "hind_shin_right", (7.5, 1.9, 10.0))
    m.bone("hind_leg_left", "root", (-7.5, 15.9, 10.0), rotation=(-8, 0, 0))
    m.bone("hind_shin_left", "hind_leg_left", (-7.5, 8.9, 10.0), rotation=(8, 0, 0))
    m.bone("hind_foot_left", "hind_shin_left", (-7.5, 1.9, 10.0))

    # Much wider, deeper, heavier winter-insulated Cave Bear barrel body!
    m.cube("body", (-8.8, 11.4, -3.5), (17.6, 13.6, 17.0), role="body")
    m.cube("body", (-6.8, 24.4, -2.5), (13.6, 2.6, 15.0), role="body")         # broad furry winter rump
    m.cube("body", (-7.0, 9.6, -2.2), (14.0, 2.4, 14.5), role="belly")         # deep heavy hanging belly
    m.sym_cube("body", 9.2, 13.0, -1.8, 2.2, 10.2, 13.8, role="body", inflate=-0.1)

    # Massive shaggy shoulders & winter ruff collar!
    m.cube("chest", (-9.4, 11.2, -15.0), (18.8, 15.0, 13.4), role="body")
    m.cube("chest", (-7.4, 25.4, -14.0), (14.8, 3.0, 11.6), role="mane",
           pivot=(0, 25.6, -8.0), rotation=(-6, 0, 0))                         # thick winter shoulder mane
    m.cube("chest", (-7.4, 9.6, -14.0), (14.8, 2.2, 11.8), role="belly")
    m.sym_cube("chest", 9.8, 13.0, -13.6, 2.2, 11.0, 10.4, role="mane", inflate=-0.1)

    m.cube("neck", (-6.6, 15.2, -21.2), (13.2, 10.4, 8.2), role="mane")
    m.cube("neck", (-5.0, 24.8, -20.4), (10.0, 2.0, 7.2), role="mane")

    # Iconic Cave Bear (Ursus spelaeus) STEEP DOMED FOREHEAD + longer heavy snout!
    m.cube("head", (-5.2, 17.2, -26.8), (10.4, 7.6, 7.8), role="body", tag="eye_head")
    m.cube("head", (-4.2, 24.2, -26.0), (8.4, 2.6, 6.2), role="body")          # signature stepped domed forehead!
    m.sym_cube("head", 5.5, 18.0, -24.8, 1.8, 5.6, 5.0, role="mane", inflate=-0.1)
    # Longer heavy grizzly snout (clearly distinct from Arctodus's short face!)
    m.cube("head", (-3.2, 17.4, -32.4), (6.4, 4.4, 6.2), role="body", tag="muzzle")
    m.cube("head", (-2.1, 19.6, -33.2), (4.2, 1.8, 1.4), role="body", tag="nose")
    m.sym_cube("head", 4.3, 24.8, -22.2, 2.4, 2.4, 1.6, role="body", inflate=-0.1, rotation=(0, 12, -12))
    m.cube("jaw", (-2.7, 15.6, -31.6), (5.4, 2.2, 11.0), role="body", tag="muzzle")

    m.cube("tail_1", (-2.0, 17.2, 12.6), (4.0, 3.2, 4.4), role="body")

    # Massive stocky shaggy legs & huge ivory digging claws!
    for side, u_bn, l_bn, f_bn in (
        (1, "front_leg_right", "front_lower_right", "front_foot_right"),
        (-1, "front_leg_left", "front_lower_left", "front_foot_left"),
    ):
        cx = side * 8.0
        m.cube(u_bn, (cx - 3.0, 8.4, -13.8), (6.0, 8.6, 6.6), role="body")
        m.cube(l_bn, (cx - 2.6, 2.4, -13.2), (5.2, 7.2, 5.4), role="body")
        m.cube(f_bn, (cx - 2.8, 0.0, -14.2), (5.6, 2.8, 6.6), role="dark")
        for x_off in (-1.6, 0.0, 1.6):
            m.cube(f_bn, (cx + x_off - 0.6, 0.1, -16.4), (1.2, 1.4, 2.6), role="claw", inflate=-0.2)

    for side, u_bn, l_bn, f_bn in (
        (1, "hind_leg_right", "hind_shin_right", "hind_foot_right"),
        (-1, "hind_leg_left", "hind_shin_left", "hind_foot_left"),
    ):
        cx = side * 7.5
        m.cube(u_bn, (cx - 3.1, 8.6, 6.4), (6.2, 8.6, 7.2), role="body")
        m.cube(l_bn, (cx - 2.5, 1.8, 7.4), (5.0, 7.8, 5.4), role="body")
        m.cube(f_bn, (cx - 2.8, 0.0, 5.8), (5.6, 2.4, 7.0), role="dark")
        for x_off in (-1.6, 0.0, 1.6):
            m.cube(f_bn, (cx + x_off - 0.6, 0.1, 3.8), (1.2, 1.3, 2.4), role="claw", inflate=-0.2)

    m.pack_uvs()

    male = Palette(
        dorsal=hex_rgb("#3d3129"), primary=hex_rgb("#58473b"), secondary=hex_rgb("#887868"),
        belly=hex_rgb("#9e8c78"), dark=hex_rgb("#1f1814"), horn=hex_rgb("#dfd5be"),
        accent=hex_rgb("#6e5c4d"), eye_iris=hex_rgb("#cf8d2c"), pattern="bear", seed=1601,
    )
    female = Palette(
        dorsal=hex_rgb("#4a3b31"), primary=hex_rgb("#695547"), secondary=hex_rgb("#9a8977"),
        belly=hex_rgb("#ab9985"), dark=hex_rgb("#261e19"), horn=hex_rgb("#e3dac5"),
        accent=hex_rgb("#7d6a5a"), eye_iris=hex_rgb("#d69738"), pattern="bear", seed=1602,
    )
    juvenile = Palette(
        dorsal=hex_rgb("#5c4b3f"), primary=hex_rgb("#7c6655"), secondary=hex_rgb("#ae9c8a"),
        belly=hex_rgb("#bba995"), dark=hex_rgb("#312720"), horn=hex_rgb("#e8e0cd"),
        accent=hex_rgb("#8d7968"), eye_iris=hex_rgb("#dda246"), pattern="bear", seed=1603,
    )
    grizzly = Palette(
        dorsal=hex_rgb("#4e3e34"), primary=hex_rgb("#725d4e"), secondary=hex_rgb("#b8aea2"),
        belly=hex_rgb("#c4b8aa"), dark=hex_rgb("#28201b"), horn=hex_rgb("#ebe3d0"),
        accent=hex_rgb("#948477"), eye_iris=hex_rgb("#d99c38"), pattern="bear", seed=1604,
    )
    return m, {
        "male": male, "female": female,
        "male_sleeping": Palette(**{**male.__dict__, "is_sleeping": True}),
        "female_sleeping": Palette(**{**female.__dict__, "is_sleeping": True}),
        "juvenile": juvenile, "skeleton": make_skeleton_palette(1605), "cavern_grizzly": grizzly,
    }


def build_javan_rhinoceros() -> Tuple[ModelBuilder, Dict[str, Palette]]:
    """66 sculpted cubes, 256x256. Iconic armor-plated Javan Rhinoceros with beveled overlapping hide folds,
    pointed prehensile upper lip, tubular ears, and curved single nasal horn."""
    m = ModelBuilder("javan_rhinoceros", 256, 256, visible_w=4.4, visible_h=2.6)
    m.bone("root", None, (0, 0, 0))
    m.bone("body", "root", (0, 17.4, 5.0))
    m.bone("chest", "body", (0, 17.4, -2.5), rotation=(2, 0, 0))
    m.bone("neck", "chest", (0, 16.9, -12.0), rotation=(-6, 0, 0))
    m.bone("head", "neck", (0, 15.9, -18.0), rotation=(12, 0, 0))
    m.bone("jaw", "head", (0, 12.9, -19.0), rotation=(1, 0, 0))
    m.bone("front_leg_right", "chest", (7.0, 13.9, -9.0), rotation=(4, 0, 0))
    m.bone("front_lower_right", "front_leg_right", (7.0, 7.9, -9.0), rotation=(-4, 0, 0))
    m.bone("front_foot_right", "front_lower_right", (7.0, 2.3, -9.0))
    m.bone("front_leg_left", "chest", (-7.0, 13.9, -9.0), rotation=(4, 0, 0))
    m.bone("front_lower_left", "front_leg_left", (-7.0, 7.9, -9.0), rotation=(-4, 0, 0))
    m.bone("front_foot_left", "front_lower_left", (-7.0, 2.3, -9.0))
    m.bone("tail_1", "body", (0, 18.4, 13.0), rotation=(-68, 0, 0))
    m.bone("hind_leg_right", "root", (7.0, 14.9, 9.5), rotation=(-8, 0, 0))
    m.bone("hind_shin_right", "hind_leg_right", (7.0, 7.9, 9.5), rotation=(8, 0, 0))
    m.bone("hind_foot_right", "hind_shin_right", (7.0, 1.9, 9.5))
    m.bone("hind_leg_left", "root", (-7.0, 14.9, 9.5), rotation=(-8, 0, 0))
    m.bone("hind_shin_left", "hind_leg_left", (-7.0, 7.9, 9.5), rotation=(8, 0, 0))
    m.bone("hind_foot_left", "hind_shin_left", (-7.0, 1.9, 9.5))

    # Sculpted overlapping Javan Rhino armor-fold hide plates (3 distinct beveled plates + recessed fold creases!)
    m.cube("body", (-7.8, 11.4, -3.0), (15.6, 11.6, 16.5), role="body")         # core trunk
    m.cube("body", (-8.5, 12.0, -2.0), (17.0, 10.6, 8.8), role="body")          # raised mid-barrel armor plate!
    m.cube("body", (-8.4, 12.2, 7.4), (16.8, 10.2, 6.2), role="body")           # raised rump armor plate!
    m.cube("body", (-8.1, 12.2, 6.6), (16.2, 9.8, 1.0), role="body", tag="fold")# deep rear armor crease
    m.cube("body", (-6.0, 22.6, -2.0), (12.0, 1.8, 14.8), role="body")          # rounded spine
    m.cube("body", (-6.2, 10.0, -1.8), (12.4, 1.8, 14.0), role="belly")         # stout belly

    # Raised shoulder saddle armor plate (signature Javan Rhino "saddle" fold!)
    m.cube("chest", (-8.0, 11.4, -12.8), (16.0, 11.8, 10.8), role="body")
    m.cube("chest", (-8.7, 12.0, -12.0), (17.4, 11.0, 8.4), role="body")        # raised shoulder armor saddle!
    m.cube("chest", (-8.1, 12.0, -3.8), (16.2, 10.2, 1.0), role="body", tag="fold") # deep shoulder fold crease
    m.cube("chest", (-6.2, 22.6, -11.8), (12.4, 2.2, 9.8), role="body",
           pivot=(0, 22.8, -6.5), rotation=(-6, 0, 0))
    m.cube("chest", (-6.2, 10.0, -11.8), (12.4, 1.8, 9.8), role="belly")

    # Heavy plated neck collar fold
    m.cube("neck", (-6.0, 12.8, -18.8), (12.0, 9.2, 7.4), role="body")
    m.cube("neck", (-6.5, 13.4, -16.8), (13.0, 8.6, 3.2), role="body")          # iconic thick neck collar fold!

    # Sculpted Javan Rhino head + pointed prehensile upper lip + tubular ears + curved single nasal horn!
    m.cube("head", (-4.8, 13.2, -25.4), (9.6, 7.2, 8.2), role="body", tag="eye_head")
    m.cube("head", (-3.8, 19.8, -24.5), (7.6, 1.6, 6.8), role="body")           # sloped cranial ridge
    m.cube("head", (-3.8, 13.2, -31.8), (7.6, 5.4, 7.0), role="body")           # strong tapered snout
    m.cube("head", (-2.8, 12.2, -33.6), (5.6, 3.8, 2.4), role="body", tag="muzzle",
           pivot=(0, 14.5, -31.8), rotation=(18, 0, 0))                         # pointed prehensile browsing lip!
    # Tubular upright rhino ears!
    m.sym_cube("head", 4.2, 19.6, -19.5, 1.8, 3.8, 1.8, role="body", inflate=-0.12, rotation=(-12, 14, -16))
    # Single curved keratin nasal horn (2 sculpted segments curving gracefully up & slightly back!)
    m.cube("head", (-1.8, 18.0, -31.6), (3.6, 4.6, 3.8), role="horn",
           pivot=(0, 18.2, -29.8), rotation=(14, 0, 0))
    m.cube("head", (-1.3, 22.0, -31.0), (2.6, 4.4, 2.8), role="horn", inflate=-0.16,
           pivot=(0, 22.0, -29.6), rotation=(28, 0, 0), tag="tip")

    m.cube("jaw", (-3.2, 11.2, -31.0), (6.4, 2.4, 12.2), role="body", tag="muzzle")

    m.cube("tail_1", (-1.1, 17.6, 12.8), (2.2, 2.0, 9.6), role="body", inflate=-0.1)
    m.cube("tail_1", (-1.5, 17.4, 21.8), (3.0, 2.6, 3.6), role="mane")

    add_pillar_legs(m, 7.0, 13.9, 7.9, 2.3, -9.0, 7.0, 14.9, 7.9, 1.9, 9.5, 5.4, 4.4, 4.8, toenails=True)
    m.pack_uvs()

    male = Palette(
        dorsal=hex_rgb("#575c5b"), primary=hex_rgb("#737977"), secondary=hex_rgb("#969b97"),
        belly=hex_rgb("#8e928d"), dark=hex_rgb("#2e3232"), horn=hex_rgb("#544c44"),
        accent=hex_rgb("#7a766d"), eye_iris=hex_rgb("#c89034"), pattern="rhino", seed=1701,
    )
    female = Palette(
        dorsal=hex_rgb("#626664"), primary=hex_rgb("#7e8380"), secondary=hex_rgb("#a0a5a0"),
        belly=hex_rgb("#979b96"), dark=hex_rgb("#353938"), horn=hex_rgb("#5e564d"),
        accent=hex_rgb("#848076"), eye_iris=hex_rgb("#d09a40"), pattern="rhino", seed=1702,
    )
    juvenile = Palette(
        dorsal=hex_rgb("#727674"), primary=hex_rgb("#8e9390"), secondary=hex_rgb("#b0b4af"),
        belly=hex_rgb("#a6aaa4"), dark=hex_rgb("#404443"), horn=hex_rgb("#6c645b"),
        accent=hex_rgb("#928d84"), eye_iris=hex_rgb("#daa54d"), pattern="rhino", seed=1703,
    )
    mud = Palette(
        dorsal=hex_rgb("#684d3a"), primary=hex_rgb("#87654c"), secondary=hex_rgb("#ac8769"),
        belly=hex_rgb("#9c7b61"), dark=hex_rgb("#38281e"), horn=hex_rgb("#4c423a"),
        accent=hex_rgb("#7d5b44"), eye_iris=hex_rgb("#d89a34"), pattern="rhino", seed=1704,
    )
    return m, {
        "male": male, "female": female,
        "male_sleeping": Palette(**{**male.__dict__, "is_sleeping": True}),
        "female_sleeping": Palette(**{**female.__dict__, "is_sleeping": True}),
        "juvenile": juvenile, "skeleton": make_skeleton_palette(1705), "cat_tien_mud": mud,
    }


def build_macrauchenia() -> Tuple[ModelBuilder, Dict[str, Palette]]:
    """64 sculpted cubes, 256x256. Graceful South American camel-trunk runner with slender S-curved neck,
    short neck mane, drooping fleshy tapir proboscis, athletic jointed legs, warm sandy-fawn coat."""
    m = ModelBuilder("macrauchenia", 256, 256, visible_w=3.8, visible_h=3.2)
    m.bone("root", None, (0, 0, 0))
    m.bone("body", "root", (0, 20.9, 4.0))
    m.bone("chest", "body", (0, 21.4, -2.0), rotation=(4, 0, 0))
    m.bone("neck_1", "chest", (0, 22.4, -10.0), rotation=(-30, 0, 0))
    m.bone("neck_2", "neck_1", (0, 27.4, -16.0), rotation=(-22, 0, 0))
    m.bone("head", "neck_2", (0, 31.9, -22.0), rotation=(34, 0, 0))
    m.bone("jaw", "head", (0, 29.4, -23.0), rotation=(1, 0, 0))
    m.bone("trunk_1", "head", (0, 31.4, -32.5), rotation=(28, 0, 0))
    m.bone("front_leg_right", "chest", (4.5, 18.4, -8.5), rotation=(4, 0, 0))
    m.bone("front_lower_right", "front_leg_right", (4.5, 10.4, -8.5), rotation=(-4, 0, 0))
    m.bone("front_foot_right", "front_lower_right", (4.5, 2.5, -8.5))
    m.bone("front_leg_left", "chest", (-4.5, 18.4, -8.5), rotation=(4, 0, 0))
    m.bone("front_lower_left", "front_leg_left", (-4.5, 10.4, -8.5), rotation=(-4, 0, 0))
    m.bone("front_foot_left", "front_lower_left", (-4.5, 2.5, -8.5))
    m.bone("tail_1", "body", (0, 20.9, 12.0), rotation=(-66, 0, 0))
    m.bone("hind_leg_right", "root", (4.5, 18.9, 9.0), rotation=(-10, 0, 0))
    m.bone("hind_shin_right", "hind_leg_right", (4.5, 10.9, 9.0), rotation=(10, 0, 0))
    m.bone("hind_foot_right", "hind_shin_right", (4.5, 1.9, 9.0))
    m.bone("hind_leg_left", "root", (-4.5, 18.9, 9.0), rotation=(-10, 0, 0))
    m.bone("hind_shin_left", "hind_leg_left", (-4.5, 10.9, 9.0), rotation=(10, 0, 0))
    m.bone("hind_foot_left", "hind_shin_left", (-4.5, 1.9, 9.0))

    # Graceful arched camelid torso
    m.cube("body", (-5.2, 16.0, -2.5), (10.4, 9.2, 15.0), role="body")
    m.cube("body", (-3.8, 24.6, -1.6), (7.6, 1.8, 13.0), role="body")          # rounded arched camel back
    m.cube("body", (-3.8, 14.8, -1.4), (7.6, 1.6, 12.2), role="belly")         # tucked athletic flank
    m.sym_cube("body", 5.4, 17.4, -1.0, 1.4, 6.6, 11.8, role="body", inflate=-0.1)

    m.cube("chest", (-5.4, 15.8, -12.0), (10.8, 10.2, 10.6), role="body")
    m.cube("chest", (-4.0, 25.2, -11.2), (8.0, 2.0, 9.4), role="body")
    m.cube("chest", (-4.0, 14.6, -11.0), (8.0, 1.6, 9.0), role="belly")

    # Slender S-curved llama-like 2-segment neck with short dark mane!
    m.cube("neck_1", (-3.0, 20.6, -17.2), (6.0, 5.8, 8.6), role="body")
    m.cube("neck_1", (-1.0, 25.8, -16.6), (2.0, 1.8, 7.6), role="mane", inflate=-0.2)
    m.cube("neck_2", (-2.5, 25.6, -23.0), (5.0, 5.2, 8.2), role="body")
    m.cube("neck_2", (-1.0, 30.2, -22.5), (2.0, 1.6, 7.2), role="mane", inflate=-0.2)

    # Elongated camelid skull + alert ears + smoothly curving fleshy tapir-like proboscis!
    m.cube("head", (-2.8, 29.6, -28.0), (5.6, 4.8, 6.8), role="body", tag="eye_head")
    m.cube("head", (-2.2, 33.8, -27.2), (4.4, 1.2, 5.4), role="body")
    m.cube("head", (-2.2, 29.8, -32.8), (4.4, 3.6, 5.2), role="body", tag="muzzle")
    m.sym_cube("head", 2.1, 33.8, -23.4, 1.4, 3.2, 1.4, role="body", inflate=-0.15, rotation=(-10, 14, -14))
    # Lower jaw
    m.cube("jaw", (-1.8, 28.4, -32.2), (3.6, 1.8, 9.4), role="body", tag="muzzle")
    # Fleshy drooping tapir-like proboscis trunk (2 smoothly stepped tapering segments!)
    m.cube("trunk_1", (-1.9, 28.6, -35.8), (3.8, 3.4, 4.2), role="body", tag="muzzle")
    m.cube("trunk_1", (-1.5, 25.8, -37.2), (3.0, 3.6, 3.0), role="body", tag="muzzle",
           pivot=(0, 29.0, -35.0), rotation=(24, 0, 0))

    # Hanging tufted tail
    m.cube("tail_1", (-1.2, 19.8, 11.8), (2.4, 2.2, 8.8), role="body", inflate=-0.1)
    m.cube("tail_1", (-1.5, 19.6, 20.0), (3.0, 2.6, 3.8), role="mane")

    # Agile, jointed slender 3-toed running legs (NO stiff straight stakes!)
    for side, u_bn, l_bn, f_bn in (
        (1, "front_leg_right", "front_lower_right", "front_foot_right"),
        (-1, "front_leg_left", "front_lower_left", "front_foot_left"),
    ):
        cx = side * 4.5
        m.cube(u_bn, (cx - 1.8, 10.0, -10.5), (3.6, 9.2, 4.2), role="body")
        m.cube(l_bn, (cx - 1.2, 2.4, -9.8), (2.4, 8.8, 2.6), role="body")
        m.cube(l_bn, (cx - 1.4, 9.4, -10.1), (2.8, 1.8, 3.0), role="body")    # knee joint
        m.cube(f_bn, (cx - 1.3, 1.1, -9.8), (2.6, 1.6, 2.8), role="body")
        m.cube(f_bn, (cx - 1.6, 0.0, -10.5), (3.2, 1.4, 3.6), role="hoof")

    for side, u_bn, l_bn, f_bn in (
        (1, "hind_leg_right", "hind_shin_right", "hind_foot_right"),
        (-1, "hind_leg_left", "hind_shin_left", "hind_foot_left"),
    ):
        cx = side * 4.5
        m.cube(u_bn, (cx - 2.0, 10.4, 6.4), (4.0, 9.4, 5.4), role="body")
        m.cube(l_bn, (cx - 1.2, 2.0, 7.6), (2.4, 9.4, 2.8), role="body")
        m.cube(l_bn, (cx - 1.4, 9.8, 8.2), (2.8, 2.0, 2.8), role="body")      # hock joint
        m.cube(f_bn, (cx - 1.3, 0.9, 7.6), (2.6, 1.4, 2.8), role="body")
        m.cube(f_bn, (cx - 1.6, 0.0, 7.0), (3.2, 1.4, 3.6), role="hoof")

    m.pack_uvs()

    male = Palette(
        dorsal=hex_rgb("#8e6438"), primary=hex_rgb("#b88852"), secondary=hex_rgb("#d4ac76"),
        belly=hex_rgb("#ede0c6"), dark=hex_rgb("#3e2b18"), horn=hex_rgb("#e4d8c0"),
        accent=hex_rgb("#9e7042"), eye_iris=hex_rgb("#4f3318"), pattern="camel", seed=1801,
    )
    female = Palette(
        dorsal=hex_rgb("#9c7246"), primary=hex_rgb("#c69862"), secondary=hex_rgb("#dfba86"),
        belly=hex_rgb("#f0e5ce"), dark=hex_rgb("#48331e"), horn=hex_rgb("#e8ddc7"),
        accent=hex_rgb("#ac7e50"), eye_iris=hex_rgb("#583a1d"), pattern="camel", seed=1802,
    )
    juvenile = Palette(
        dorsal=hex_rgb("#ad8558"), primary=hex_rgb("#d4ab78"), secondary=hex_rgb("#e8c99a"),
        belly=hex_rgb("#f4ebd8"), dark=hex_rgb("#563f27"), horn=hex_rgb("#ede4d0"),
        accent=hex_rgb("#bc9162"), eye_iris=hex_rgb("#644424"), pattern="camel", seed=1803,
    )
    pampas = Palette(
        dorsal=hex_rgb("#b89c72"), primary=hex_rgb("#d8c29a"), secondary=hex_rgb("#ebdcb8"),
        belly=hex_rgb("#f7f1e2"), dark=hex_rgb("#5c4a32"), horn=hex_rgb("#f0e8d4"),
        accent=hex_rgb("#c4ab82"), eye_iris=hex_rgb("#5e4120"), pattern="camel", seed=1804,
    )
    return m, {
        "male": male, "female": female,
        "male_sleeping": Palette(**{**male.__dict__, "is_sleeping": True}),
        "female_sleeping": Palette(**{**female.__dict__, "is_sleeping": True}),
        "juvenile": juvenile, "skeleton": make_skeleton_palette(1805), "pampas_cream": pampas,
    }


def build_dire_wolf() -> Tuple[ModelBuilder, Dict[str, Palette]]:
    """66 sculpted cubes, 256x256. Massive Ice Age pack predator with thick shaggy ruff, broad fierce wolf skull,
    cheek ruffs, upright pointed ears, sleek athletic waist, and lush bushy drooping wolf tail."""
    m = ModelBuilder("dire_wolf", 256, 256, visible_w=3.2, visible_h=2.0)
    m.bone("root", None, (0, 0, 0))
    m.bone("body", "root", (0, 13.9, 3.5))
    m.bone("chest", "body", (0, 14.4, -1.5), rotation=(4, 0, 0))
    m.bone("neck", "chest", (0, 14.9, -8.0), rotation=(-22, 0, 0))
    m.bone("head", "neck", (0, 16.9, -13.0), rotation=(20, 0, 0))
    m.bone("jaw", "head", (0, 14.9, -14.0), rotation=(1, 0, 0))
    m.bone("front_leg_right", "chest", (3.5, 12.4, -6.5), rotation=(4, 0, 0))
    m.bone("front_lower_right", "front_leg_right", (3.5, 7.4, -6.5), rotation=(-4, 0, 0))
    m.bone("front_foot_right", "front_lower_right", (3.5, 2.4, -6.5))
    m.bone("front_leg_left", "chest", (-3.5, 12.4, -6.5), rotation=(4, 0, 0))
    m.bone("front_lower_left", "front_leg_left", (-3.5, 7.4, -6.5), rotation=(-4, 0, 0))
    m.bone("front_foot_left", "front_lower_left", (-3.5, 2.4, -6.5))
    m.bone("tail_1", "body", (0, 14.4, 10.0), rotation=(-38, 0, 0))
    m.bone("tail_2", "tail_1", (0, 14.4, 18.0), rotation=(-14, 0, 0))
    m.bone("hind_leg_right", "root", (3.5, 12.9, 7.5), rotation=(-12, 0, 0))
    m.bone("hind_shin_right", "hind_leg_right", (3.5, 7.9, 7.5), rotation=(12, 0, 0))
    m.bone("hind_foot_right", "hind_shin_right", (3.5, 1.9, 7.5))
    m.bone("hind_leg_left", "root", (-3.5, 12.9, 7.5), rotation=(-12, 0, 0))
    m.bone("hind_shin_left", "hind_leg_left", (-3.5, 7.9, 7.5), rotation=(12, 0, 0))
    m.bone("hind_foot_left", "hind_shin_left", (-3.5, 1.9, 7.5))

    # Sleek tucked predator hindquarters
    m.cube("body", (-3.8, 10.6, -1.8), (7.6, 6.4, 12.0), role="body")
    m.cube("body", (-2.8, 16.4, -1.2), (5.6, 1.3, 10.6), role="body")          # arched canine back
    m.cube("body", (-2.8, 9.8, -1.0), (5.6, 1.2, 9.6), role="belly")           # athletic tucked waist

    # Deep muscular Dire Wolf chest + thick shaggy winter hackles/mane!
    m.cube("chest", (-4.6, 9.6, -9.8), (9.2, 8.2, 9.2), role="body")
    m.cube("chest", (-3.6, 17.2, -9.2), (7.2, 1.8, 8.0), role="mane")          # raised shaggy shoulder hackles!
    m.cube("chest", (-3.6, 8.6, -9.0), (7.2, 1.5, 7.8), role="belly")
    m.sym_cube("chest", 4.7, 10.8, -9.0, 1.5, 6.2, 7.2, role="body", inflate=-0.1)

    # Thick shaggy wolf neck ruff
    m.cube("neck", (-3.6, 13.0, -14.2), (7.2, 6.2, 6.6), role="body")
    m.cube("neck", (-4.1, 13.4, -12.6), (8.2, 5.4, 4.2), role="body", tag="cheek")  # fluffy side neck ruff!

    # Broad fierce Dire Wolf skull + fluffy cheek ruffs + alert pointed ears + snout & fangs!
    m.cube("head", (-3.3, 15.0, -18.5), (6.6, 5.0, 6.2), role="body", tag="eye_head")
    m.cube("head", (-2.5, 19.4, -17.8), (5.0, 1.2, 5.0), role="body")
    # Fluffy wolf cheek tufts framing the face
    m.sym_cube("head", 3.6, 15.2, -16.8, 1.4, 3.2, 3.6, role="body", inflate=-0.1, tag="cheek", rotation=(0, 18, 0))
    # Elongated powerful wolf snout + dark nose pad + subtle upper canines
    m.cube("head", (-2.0, 15.4, -23.6), (4.0, 3.0, 5.6), role="body", tag="muzzle")
    m.cube("head", (-1.5, 17.6, -23.0), (3.0, 1.0, 4.8), role="body")
    m.cube("head", (-1.2, 16.8, -24.4), (2.4, 1.4, 1.4), role="dark", inflate=-0.15) # black wolf nose
    m.sym_cube("head", 1.3, 14.8, -22.2, 1.0, 1.2, 1.0, role="tooth", inflate=-0.3)
    # Upright pointed wolf ears with pale inner fur!
    m.sym_cube("head", 2.3, 19.6, -15.2, 1.8, 3.6, 1.6, role="body", inflate=-0.12, rotation=(-8, 12, -10))
    m.sym_cube("head", 2.2, 20.0, -15.6, 1.2, 2.4, 1.0, role="body", inflate=-0.24, tag="ear_in", rotation=(-8, 12, -10))

    # Lower jaw
    m.cube("jaw", (-1.7, 13.9, -22.8), (3.4, 1.6, 9.0), role="body", tag="muzzle")

    # Lush, bushy, naturally drooping timber-wolf tail (NO checkerboard stick!)
    m.cube("tail_1", (-1.8, 12.6, 9.6), (3.6, 3.6, 8.8), role="body")
    m.cube("tail_2", (-2.1, 12.4, 17.6), (4.2, 4.0, 7.6), role="body")         # full bushy mid-tail plume
    m.cube("tail_2", (-1.3, 13.0, 24.4), (2.6, 2.6, 3.8), role="dark")         # dark-tipped wolf tail tip!

    # Athletic angled wolf legs + furry paws + claws
    for side, u_bn, l_bn, f_bn in (
        (1, "front_leg_right", "front_lower_right", "front_foot_right"),
        (-1, "front_leg_left", "front_lower_left", "front_foot_left"),
    ):
        cx = side * 3.5
        m.cube(u_bn, (cx - 1.5, 7.0, -8.2), (3.0, 6.2, 3.6), role="body")
        m.cube(l_bn, (cx - 1.1, 2.2, -7.6), (2.2, 5.6, 2.4), role="body")
        m.cube(f_bn, (cx - 1.4, 0.0, -8.4), (2.8, 2.2, 3.6), role="belly")
        m.cube(f_bn, (cx - 1.2, 0.0, -9.2), (2.4, 1.0, 1.2), role="claw", inflate=-0.22)

    for side, u_bn, l_bn, f_bn in (
        (1, "hind_leg_right", "hind_shin_right", "hind_foot_right"),
        (-1, "hind_leg_left", "hind_shin_left", "hind_foot_left"),
    ):
        cx = side * 3.5
        m.cube(u_bn, (cx - 1.7, 7.6, 5.2), (3.4, 6.4, 4.6), role="body")
        m.cube(l_bn, (cx - 1.1, 1.8, 6.4), (2.2, 6.6, 2.6), role="body")
        m.cube(f_bn, (cx - 1.4, 0.0, 5.4), (2.8, 2.0, 3.6), role="belly")
        m.cube(f_bn, (cx - 1.2, 0.0, 4.6), (2.4, 1.0, 1.2), role="claw", inflate=-0.22)

    m.pack_uvs()

    male = Palette(
        dorsal=hex_rgb("#3e4247"), primary=hex_rgb("#686d73"), secondary=hex_rgb("#9fa3a6"),
        belly=hex_rgb("#dfd9ce"), dark=hex_rgb("#212428"), horn=hex_rgb("#d6cfc2"),
        accent=hex_rgb("#9e7d72"), eye_iris=hex_rgb("#eab026"), pattern="wolf", seed=1901,
    )
    female = Palette(
        dorsal=hex_rgb("#4c4946"), primary=hex_rgb("#78746f"), secondary=hex_rgb("#b0aba4"),
        belly=hex_rgb("#e5dfd4"), dark=hex_rgb("#292725"), horn=hex_rgb("#dcd5c8"),
        accent=hex_rgb("#a8867b"), eye_iris=hex_rgb("#e8a82e"), pattern="wolf", seed=1902,
    )
    juvenile = Palette(
        dorsal=hex_rgb("#5e5a55"), primary=hex_rgb("#8c867e"), secondary=hex_rgb("#bfb8ae"),
        belly=hex_rgb("#ece6dc"), dark=hex_rgb("#363330"), horn=hex_rgb("#e2dcd0"),
        accent=hex_rgb("#b59488"), eye_iris=hex_rgb("#7ab2d4"), pattern="wolf", seed=1903,
    )
    obsidian = Palette(
        dorsal=hex_rgb("#1c1f24"), primary=hex_rgb("#2e333b"), secondary=hex_rgb("#5c636e"),
        belly=hex_rgb("#8d949e"), dark=hex_rgb("#101216"), horn=hex_rgb("#cfd4dc"),
        accent=hex_rgb("#755a56"), eye_iris=hex_rgb("#f5a623"), pattern="wolf", seed=1904,
    )
    return m, {
        "male": male, "female": female,
        "male_sleeping": Palette(**{**male.__dict__, "is_sleeping": True}),
        "female_sleeping": Palette(**{**female.__dict__, "is_sleeping": True}),
        "juvenile": juvenile, "skeleton": make_skeleton_palette(1905), "timber_obsidian": obsidian,
    }


def build_indricoceros() -> Tuple[ModelBuilder, Dict[str, Palette]]:
    """74 sculpted cubes, 256x256. Hybrid (Paraceratherium x Megaloceros): towering colossus with
    cleanly separated curved forward nasal horn + grand symmetrical palmated crown antlers sweeping out & back!"""
    m = ModelBuilder("indricoceros", 256, 256, visible_w=6.0, visible_h=5.2)
    m.bone("root", None, (0, 0, 0))
    m.bone("body", "root", (0, 25.8, 5.0))
    m.bone("chest", "body", (0, 27.8, -2.0), rotation=(6, 0, 0))
    m.bone("neck_1", "chest", (0, 30.8, -12.0), rotation=(-22, 0, 0))
    m.bone("neck_2", "neck_1", (0, 34.8, -19.0), rotation=(-16, 0, 0))
    m.bone("head", "neck_2", (0, 37.8, -27.0), rotation=(26, 0, 0))
    m.bone("jaw", "head", (0, 34.8, -28.0), rotation=(1, 0, 0))
    m.bone("front_leg_right", "chest", (8.5, 25.8, -10.0), rotation=(4, 0, 0))
    m.bone("front_lower_right", "front_leg_right", (8.5, 12.8, -10.0), rotation=(-4, 0, 0))
    m.bone("front_foot_right", "front_lower_right", (8.5, 2.8, -10.0))
    m.bone("front_leg_left", "chest", (-8.5, 25.8, -10.0), rotation=(4, 0, 0))
    m.bone("front_lower_left", "front_leg_left", (-8.5, 12.8, -10.0), rotation=(-4, 0, 0))
    m.bone("front_foot_left", "front_lower_left", (-8.5, 2.8, -10.0))
    m.bone("tail_1", "body", (0, 25.8, 13.0), rotation=(-64, 0, 0))
    m.bone("hind_leg_right", "root", (8.5, 23.8, 9.0), rotation=(-10, 0, 0))
    m.bone("hind_shin_right", "hind_leg_right", (8.5, 11.8, 9.0), rotation=(10, 0, 0))
    m.bone("hind_foot_right", "hind_shin_right", (8.5, 1.8, 9.0))
    m.bone("hind_leg_left", "root", (-8.5, 23.8, 9.0), rotation=(-10, 0, 0))
    m.bone("hind_shin_left", "hind_leg_left", (-8.5, 11.8, 9.0), rotation=(10, 0, 0))
    m.bone("hind_foot_left", "hind_shin_left", (-8.5, 1.8, 9.0))

    # Towering sloping Paraceratherium hindquarters & mighty high shoulders
    m.cube("body", (-8.4, 18.8, -3.0), (16.8, 13.8, 17.0), role="body")
    m.cube("body", (-6.4, 32.0, -2.0), (12.8, 2.4, 15.0), role="body")
    m.cube("body", (-6.6, 17.2, -1.8), (13.2, 2.0, 14.2), role="belly")
    m.sym_cube("body", 8.8, 20.6, -1.5, 2.0, 10.2, 13.5, role="body", inflate=-0.1)

    m.cube("chest", (-9.4, 19.6, -14.5), (18.8, 16.5, 14.0), role="body")
    m.cube("chest", (-7.2, 35.4, -13.5), (14.4, 3.2, 12.2), role="mane",
           pivot=(0, 35.6, -7.5), rotation=(-10, 0, 0))                        # regal shoulder hump mane
    m.cube("chest", (-7.4, 18.0, -13.4), (14.8, 2.2, 11.8), role="belly")
    m.sym_cube("chest", 9.8, 21.6, -13.0, 2.2, 12.0, 11.0, role="body", inflate=-0.1)

    # Long powerful arched neck with shaggy mane crest
    m.cube("neck_1", (-5.8, 26.2, -20.6), (11.6, 10.6, 10.5), role="body")
    m.cube("neck_1", (-2.2, 36.2, -19.8), (4.4, 2.6, 9.2), role="mane")
    m.cube("neck_2", (-4.8, 30.8, -28.0), (9.6, 9.2, 10.2), role="body")
    m.cube("neck_2", (-1.8, 39.4, -27.2), (3.6, 2.2, 8.8), role="mane")

    # Regal Indricoceros head: clean curved nasal horn + grand symmetrical palmated Megaloceros antlers sweeping OUT & BACK!
    m.cube("head", (-4.5, 34.4, -34.2), (9.0, 7.0, 8.4), role="body", tag="eye_head")
    m.cube("head", (-3.6, 40.8, -33.2), (7.2, 1.8, 7.0), role="body")
    m.cube("head", (-3.4, 34.6, -40.8), (6.8, 5.2, 7.2), role="body", tag="muzzle")
    m.sym_cube("head", 4.6, 39.8, -28.2, 2.2, 2.6, 1.8, role="body", inflate=-0.12, rotation=(0, 16, -18))
    # Single stout curved nasal horn on front of snout (gap-free chain curving up & forward!)
    add_chain(m, "head", (0.0, 39.2, -39.2), [
        (3.0, 3.2, 4.4, (14, 0, 0), "horn", 0.0, ""),
        (2.2, 2.4, 4.2, (28, 0, 0), "horn", -0.14, "tip"),
    ], axis="y", overlap=0.9)
    # Grand symmetrical palmated crown antlers sweeping cleanly OUTWARD, UPWARD, and BACKWARD (100% mathematically fused!)
    p_mid = add_sym_chain(m, "head", (3.2, 41.2, -31.5), [
        (2.4, 2.4, 6.2, (0, -16, 26), "horn", 0.0, ""),
    ], axis="+x", overlap=1.1)
    p_tip = add_sym_chain(m, "head", p_mid, [
        (2.2, 5.2, 7.8, (6, -22, 16), "horn", 0.0, ""),
    ], axis="+x", overlap=1.2)
    # Root 3 upward-sweeping tines directly along the exact beam->paddle vector (t = 0.25, 0.60, 0.92)!
    for frac, tlen, rot_t in (
        (0.25, 4.6, (14, -10, -10)),
        (0.60, 5.8, (6,  -16, -18)),
        (0.92, 5.0, (-6, -22, -28)),
    ):
        tx = p_mid[0] + (p_tip[0] - p_mid[0]) * frac
        ty = p_mid[1] + (p_tip[1] - p_mid[1]) * frac
        tz = p_mid[2] + (p_tip[2] - p_mid[2]) * frac
        add_sym_chain(m, "head", (tx, ty, tz), [
            (1.6, 1.6, tlen, rot_t, "horn", -0.14, "tip"),
        ], axis="y", overlap=1.4)

    m.cube("jaw", (-2.8, 32.6, -39.8), (5.6, 2.2, 12.2), role="body", tag="muzzle")

    m.cube("tail_1", (-1.4, 24.8, 12.8), (2.8, 2.6, 11.0), role="body", inflate=-0.1)
    m.cube("tail_1", (-1.8, 24.4, 23.2), (3.6, 3.0, 4.2), role="mane")

    add_pillar_legs(m, 8.5, 25.8, 12.8, 2.8, -10.0, 8.5, 23.8, 11.8, 1.8, 9.0, 6.4, 5.2, 5.8, toenails=True)
    m.pack_uvs()

    male = Palette(
        dorsal=hex_rgb("#5a4c3f"), primary=hex_rgb("#7c6956"), secondary=hex_rgb("#a69078"),
        belly=hex_rgb("#cfc0a8"), dark=hex_rgb("#2e261f"), horn=hex_rgb("#ece3cc"),
        accent=hex_rgb("#8e7964"), eye_iris=hex_rgb("#e0a02c"), pattern="rhino", seed=2001,
    )
    female = Palette(
        dorsal=hex_rgb("#68584a"), primary=hex_rgb("#8c7864"), secondary=hex_rgb("#b59f88"),
        belly=hex_rgb("#d8cab4"), dark=hex_rgb("#372e26"), horn=hex_rgb("#f0e8d4"),
        accent=hex_rgb("#9a8570"), eye_iris=hex_rgb("#e5aa3a"), pattern="rhino", seed=2002,
    )
    juvenile = Palette(
        dorsal=hex_rgb("#7a695a"), primary=hex_rgb("#9e8b76"), secondary=hex_rgb("#c4b19b"),
        belly=hex_rgb("#e0d4c0"), dark=hex_rgb("#453a31"), horn=hex_rgb("#f3ecdc"),
        accent=hex_rgb("#aa9580"), eye_iris=hex_rgb("#eab44c"), pattern="rhino", seed=2003,
    )
    frost = Palette(
        dorsal=hex_rgb("#3e5062"), primary=hex_rgb("#5c748c"), secondary=hex_rgb("#95b4cf"),
        belly=hex_rgb("#d4e4f0"), dark=hex_rgb("#212c38"), horn=hex_rgb("#e6f4fc"),
        accent=hex_rgb("#7899b8"), eye_iris=hex_rgb("#58d4f5"), pattern="rhino", seed=2004,
    )
    return m, {
        "male": male, "female": female,
        "male_sleeping": Palette(**{**male.__dict__, "is_sleeping": True}),
        "female_sleeping": Palette(**{**female.__dict__, "is_sleeping": True}),
        "juvenile": juvenile, "skeleton": make_skeleton_palette(2005), "frost_king": frost,
    }


def build_mammotherium() -> Tuple[ModelBuilder, Dict[str, Palette]]:
    """78 sculpted cubes, 256x256. Hybrid (Woolly Mammoth x Elasmotherium): colossal shaggy woolly juggernaut
    with cascading fur skirt, sweeping curved ivory tusks, furry trunk, AND 1 seamlessly-integrated massive
    swept unicorn forehead horn rising from a bony frontal boss!"""
    m = ModelBuilder("mammotherium", 256, 256, visible_w=6.0, visible_h=4.6)
    m.bone("root", None, (0, 0, 0))
    m.bone("body", "root", (0, 26.9, 6.0))
    m.bone("chest", "body", (0, 28.9, -4.0), rotation=(4, 0, 0))
    m.bone("neck", "chest", (0, 29.9, -18.0), rotation=(-4, 0, 0))
    m.bone("head", "neck", (0, 29.9, -25.0))
    m.bone("jaw", "head", (0, 23.9, -27.0), rotation=(1, 0, 0))
    m.bone("trunk_1", "head", (0, 28.4, -35.5), rotation=(-10, 0, 0))
    m.bone("trunk_2", "trunk_1", (0, 20.4, -36.5), rotation=(-6, 0, 0))
    m.bone("trunk_3", "trunk_2", (0, 12.4, -36.5), rotation=(18, 0, 0))
    m.bone("front_leg_right", "chest", (10.0, 23.9, -13.0), rotation=(4, 0, 0))
    m.bone("front_lower_right", "front_leg_right", (10.0, 12.9, -13.0), rotation=(-4, 0, 0))
    m.bone("front_foot_right", "front_lower_right", (10.0, 3.7, -13.0))
    m.bone("front_leg_left", "chest", (-10.0, 23.9, -13.0), rotation=(4, 0, 0))
    m.bone("front_lower_left", "front_leg_left", (-10.0, 12.9, -13.0), rotation=(-4, 0, 0))
    m.bone("front_foot_left", "front_lower_left", (-10.0, 3.7, -13.0))
    m.bone("tail_1", "body", (0, 26.9, 16.0), rotation=(-68, 0, 0))
    m.bone("hind_leg_right", "root", (9.5, 23.9, 12.0), rotation=(-8, 0, 0))
    m.bone("hind_shin_right", "hind_leg_right", (9.5, 12.9, 12.0), rotation=(8, 0, 0))
    m.bone("hind_foot_right", "hind_shin_right", (9.5, 2.9, 12.0))
    m.bone("hind_leg_left", "root", (-9.5, 23.9, 12.0), rotation=(-8, 0, 0))
    m.bone("hind_shin_left", "hind_leg_left", (-9.5, 12.9, 12.0), rotation=(8, 0, 0))
    m.bone("hind_foot_left", "hind_shin_left", (-9.5, 2.9, 12.0))

    # Sloping colossal Woolly Mammoth torso + cascading shaggy fur skirt!
    m.cube("body", (-10.4, 18.0, -3.5), (20.8, 16.0, 20.5), role="body")
    m.cube("body", (-8.0, 33.4, -2.5), (16.0, 2.8, 18.2), role="body",
           pivot=(0, 33.6, 6.0), rotation=(10, 0, 0))                          # classic mammoth sloped back
    m.cube("body", (-10.8, 13.8, -2.5), (21.6, 5.0, 18.2), role="body", tag="skirt")  # shaggy hanging wool skirt!
    m.cube("body", (-8.4, 16.4, -2.0), (16.8, 2.2, 17.0), role="belly")

    # Massive towering woolly mammoth + Elasmotherium shoulder hump!
    m.cube("chest", (-11.2, 18.0, -19.5), (22.4, 19.2, 17.5), role="body")
    m.cube("chest", (-8.8, 36.4, -18.2), (17.6, 4.4, 15.2), role="mane",
           pivot=(0, 36.6, -10.5), rotation=(-10, 0, 0))                       # colossal woolly shoulder dome!
    m.cube("chest", (-6.2, 40.0, -17.0), (12.4, 2.4, 11.6), role="mane",
           pivot=(0, 40.2, -11.0), rotation=(-12, 0, 0))
    m.cube("chest", (-11.6, 13.4, -18.2), (23.2, 5.4, 15.6), role="body", tag="skirt")  # shaggy chest wool skirt
    m.cube("chest", (-8.8, 16.2, -18.0), (17.6, 2.4, 15.0), role="belly")

    m.cube("neck", (-7.8, 23.0, -26.2), (15.6, 14.5, 9.0), role="mane")

    # Iconic domed woolly head + sweeping curved mammoth tusks + 1 monumental integrated Elasmotherium forehead horn!
    m.cube("head", (-7.0, 24.4, -36.5), (14.0, 13.0, 12.2), role="body", tag="eye_head")
    m.cube("head", (-5.6, 36.8, -35.4), (11.2, 4.0, 9.8), role="mane")         # high woolly mammoth crown dome
    # Small furry Arctic ears (authentic mammoth!)
    m.sym_cube("head", 7.8, 28.4, -27.2, 2.0, 6.2, 4.8, role="body", inflate=-0.12, rotation=(4, -26, -8))
    # Integrated bony Elasmotherium frontal boss + 3-segment sweeping unicorn horn (100% mathematically fused!)
    add_chain(m, "head", (0.0, 34.8, -36.2), [
        (5.2, 4.8, 4.4, (36, 0, 0), "dark", 0.0, ""),
        (3.8, 3.8, 7.4, (30, 0, 0), "horn", 0.0, ""),
        (2.8, 2.8, 6.8, (18, 0, 0), "horn", -0.10, ""),
        (1.9, 1.9, 5.8, (6,  0, 0), "horn", -0.16, "tip"),
    ], axis="y", overlap=1.2)
    # Sweeping curved ivory mammoth tusks (100% mathematically fused 4-segment chain!)
    add_sym_chain(m, "head", (4.6, 24.4, -36.2), [
        (3.2, 3.2, 5.0,  (20, -12, 0), "body", 0.0, ""),
        (2.5, 2.5, 10.2, (12, -16, 0), "horn", 0.0, ""),
        (2.0, 2.0, 9.6,  (-14, -8, 0), "horn", 0.0, ""),
        (1.5, 1.5, 8.0,  (-38, 12, 0), "horn", -0.14, "tip"),
    ], axis="-z", overlap=1.2)

    m.cube("jaw", (-4.4, 21.2, -35.0), (8.8, 3.6, 9.4), role="body")

    # Shaggy curving 3-segment mammoth trunk!
    m.cube("trunk_1", (-3.5, 19.6, -39.5), (7.0, 9.6, 5.6), role="body")
    m.cube("trunk_2", (-2.7, 11.6, -39.2), (5.4, 9.0, 4.6), role="body")
    m.cube("trunk_3", (-2.0, 5.2, -38.8), (4.0, 7.2, 3.6), role="body")
    m.cube("trunk_3", (-1.6, 4.4, -39.4), (3.2, 2.0, 2.8), role="body",
           pivot=(0, 5.8, -37.2), rotation=(28, 0, 0))

    m.cube("tail_1", (-1.5, 25.8, 15.5), (3.0, 2.8, 10.5), role="body", inflate=-0.1)
    m.cube("tail_1", (-2.1, 25.4, 25.2), (4.2, 3.4, 4.6), role="mane")

    add_pillar_legs(m, 10.0, 23.9, 12.9, 3.7, -13.0, 9.5, 23.9, 12.9, 2.9, 12.0, 8.0, 6.8, 7.2, toenails=True)
    m.pack_uvs()

    male = Palette(
        dorsal=hex_rgb("#482c1d"), primary=hex_rgb("#68412b"), secondary=hex_rgb("#946243"),
        belly=hex_rgb("#866550"), dark=hex_rgb("#24150e"), horn=hex_rgb("#efe6ce"),
        accent=hex_rgb("#b8a898"), eye_iris=hex_rgb("#e09828"), pattern="woolly", seed=2101,
    )
    female = Palette(
        dorsal=hex_rgb("#543625"), primary=hex_rgb("#784d35"), secondary=hex_rgb("#a6714f"),
        belly=hex_rgb("#94735d"), dark=hex_rgb("#2c1b12"), horn=hex_rgb("#f2ead4"),
        accent=hex_rgb("#c4b4a4"), eye_iris=hex_rgb("#e5a234"), pattern="woolly", seed=2102,
    )
    juvenile = Palette(
        dorsal=hex_rgb("#664430"), primary=hex_rgb("#8c5e42"), secondary=hex_rgb("#ba8662"),
        belly=hex_rgb("#a68670"), dark=hex_rgb("#362318"), horn=hex_rgb("#f5eedb"),
        accent=hex_rgb("#d2c4b4"), eye_iris=hex_rgb("#ebad42"), pattern="woolly", seed=2103,
    )
    glacier = Palette(
        dorsal=hex_rgb("#2f4254"), primary=hex_rgb("#49647d"), secondary=hex_rgb("#83a7c4"),
        belly=hex_rgb("#c2d9eb"), dark=hex_rgb("#1a2530"), horn=hex_rgb("#e6f6ff"),
        accent=hex_rgb("#d8ecfa"), eye_iris=hex_rgb("#5ad8ff"), pattern="woolly", seed=2104,
    )
    return m, {
        "male": male, "female": female,
        "male_sleeping": Palette(**{**male.__dict__, "is_sleeping": True}),
        "female_sleeping": Palette(**{**female.__dict__, "is_sleeping": True}),
        "juvenile": juvenile, "skeleton": make_skeleton_palette(2105), "glacier_king": glacier,
    }


# ---------------------------------------------------------------------------
# Entry Point
# ---------------------------------------------------------------------------

BUILDERS: List[Tuple[str, Callable[[], Tuple[ModelBuilder, Dict[str, Palette]]]]] = [
    ("deinotherium", build_deinotherium),
    ("palaeoloxodon", build_palaeoloxodon),
    ("toxodon", build_toxodon),
    ("glyptodon", build_glyptodon),
    ("arctodus_simus", build_arctodus_simus),
    ("cave_bear", build_cave_bear),
    ("javan_rhinoceros", build_javan_rhinoceros),
    ("macrauchenia", build_macrauchenia),
    ("dire_wolf", build_dire_wolf),
    ("indricoceros", build_indricoceros),
    ("mammotherium", build_mammotherium),
]


def main():
    manifest = {s["id"]: s for s in json.loads(MANIFEST_PATH.read_bytes())}
    for sid, fn in BUILDERS:
        spec = manifest[sid]
        builder, palettes = fn()
        geo_path = ROOT / spec["sources"]["geometry"]
        geo_dict = builder.to_geo_dict()
        geo_path.write_text(json.dumps(geo_dict, indent=2) + "\n", encoding="utf8")

        tex_map: Dict[str, str] = spec["sources"]["textures"]
        missing_pals = set(tex_map.keys()) - set(palettes.keys())
        assert not missing_pals, f"{sid}: missing palettes for {missing_pals}"

        for key, rel_path in tex_map.items():
            img = b1.paint_texture(builder, palettes[key])
            out_path = ROOT / rel_path
            out_path.parent.mkdir(parents=True, exist_ok=True)
            img.save(out_path)

        anim_data = json.loads((ROOT / spec["sources"]["animation"]).read_bytes())["animations"]
        anim_bones = {bn for a in anim_data.values() for bn in a.get("bones", {}).keys()}
        geo_bones = {b.name for b in builder.bones}
        missing_bones = anim_bones - geo_bones
        assert not missing_bones, f"{sid}: missing animated bones {missing_bones}"

        n_cubes = sum(len(b.cubes) for b in builder.bones)
        print(
            f"[OK] {sid:18s}: {len(builder.bones):2d} bones, {n_cubes:2d} cubes, "
            f"{builder.tex_w}x{builder.tex_h}, {len(tex_map)}/7 textures, "
            f"{len(anim_bones)}/{len(anim_bones)} anim bones matched"
        )


if __name__ == "__main__":
    main()
