"""Rebuild Batch 5 (15 iconic Tier-2 DinoWorld species) with sculpted Blockbench geometry
and cohesive 7-variant Minecraft pixel-art textures while preserving 100% animation compatibility.

Completes 100% of CenozoicMammalAI (7 remaining) + 100% of HerbivoreLandAI (2 remaining)
+ 6 flagship Tier-2 CarnivoreLandAI theropods & hybrids:
  1.  andrewsarchus      (CenozoicMammalAI)
  2.  cave_lion          (CenozoicMammalAI)
  3.  elasmotherium      (CenozoicMammalAI)
  4.  mastodon           (CenozoicMammalAI)
  5.  paraceratherium    (CenozoicMammalAI)
  6.  thylacine          (CenozoicMammalAI)
  7.  woolly_rhinoceros  (CenozoicMammalAI)
  8.  iguanodon          (HerbivoreLandAI)
  9.  maiasaura          (HerbivoreLandAI)
  10. monolophosaurus    (CarnivoreLandAI)
  11. metriacanthosaurus (CarnivoreLandAI)
  12. megalosaurus       (CarnivoreLandAI)
  13. pyroraptor         (CarnivoreLandAI)
  14. spinoraptor        [HYB] (CarnivoreLandAI)
  15. carnoraptor        [HYB] (CarnivoreLandAI)
"""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path
from typing import Callable, Dict, List, Tuple

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

import rebuild_batch1_models as b1
import rebuild_batch2_models as b2
import rebuild_batch3_models as b3
import rebuild_batch4_models as b4
from rebuild_batch1_models import (
    CubeSpec,
    ModelBuilder,
    Palette,
    hex_rgb,
    lerp_rgb,
    make_skeleton_palette,
    shade_rgb,
    smooth_noise,
)
from rebuild_batch2_models import add_chain, add_pillar_legs, add_sym_chain

MANIFEST_PATH = ROOT / "docs/all_127_species_manifest.json"


# ---------------------------------------------------------------------------
# Extended Pixel-Art Shaders for Batch 5 Species
# ---------------------------------------------------------------------------

_PREV_SHADE = b1._shade_body_pixel


def _shade_batch5_body(
    pal: Palette, face: str, c: CubeSpec, bone_name: str,
    lx: int, ly: int, w: int, h: int, uf: float, vf: float,
    n1: float, n2: float, micro: float,
) -> Tuple[int, int, int]:
    pat = pal.pattern
    tag = c.tag

    if pat == "thylacine":
        # Tasmanian Tiger: sleek sandy-tawny fur + unmistakable bold dark tiger stripes on rear back/rump/tail!
        if "muzzle" in tag or "cheek" in tag:
            base = pal.belly if vf > 0.42 else pal.secondary
            return shade_rgb(base, 0.94 + 0.10 * n1)
        if face == "down":
            return shade_rgb(pal.belly, 0.94 + 0.08 * n1)
        base = lerp_rgb(pal.dorsal, pal.primary, min(1.0, vf * 0.75 + 0.12 * n1))
        if vf > 0.72 and face not in ("up",):
            base = lerp_rgb(base, pal.belly, (vf - 0.72) / 0.28 * 0.85)
        # Signature bold transverse tiger stripes ONLY on lower back (body) and tail base (tail_1)!
        if bone_name == "body":
            if face == "up":
                # Stripes across rear 75% of torso
                if vf > 0.18 and math.sin(ly * 1.18) > 0.15:
                    base = lerp_rgb(pal.dark, pal.dorsal, 0.22)
            elif face in ("east", "west"):
                # Sides of body: stripes descend halfway down the flank toward rear
                stripe_zone = (uf > 0.16) if face == "west" else (uf < 0.84)
                if stripe_zone and vf < 0.68 and math.sin(lx * 1.18) > 0.15:
                    base = lerp_rgb(pal.dark, pal.dorsal, 0.25)
        elif bone_name == "tail_1":
            if face == "up" and vf < 0.55 and math.sin(ly * 1.15) > 0.18:
                base = lerp_rgb(pal.dark, pal.dorsal, 0.25)
            elif face in ("east", "west") and vf < 0.62 and math.sin(lx * 1.15) > 0.18:
                base = lerp_rgb(pal.dark, pal.dorsal, 0.25)
        strand = smooth_noise((lx + c.uv[0]) * 0.9, (ly + c.uv[1]) * 0.24, pal.seed + 11)
        if strand > 0.68:
            base = lerp_rgb(base, pal.secondary, 0.22)
        return shade_rgb(base, 0.95 + 0.10 * n2 + micro)

    if pat == "bigcat":
        # Cave Lion: sleek warm golden-tawny steppe feline coat, pale chin/belly, dark ear backs & tail tuft!
        if "tuft" in tag or "ear_back" in tag:
            return shade_rgb(lerp_rgb(pal.dark, pal.dorsal, 0.30 * n1), 0.94 + 0.10 * n2)
        if "muzzle" in tag or "ruff" in tag:
            base = pal.belly if vf > 0.36 else pal.secondary
            return shade_rgb(base, 0.94 + 0.10 * n1)
        if face == "down":
            return shade_rgb(pal.belly, 0.94 + 0.08 * n1)
        if face == "up":
            base = lerp_rgb(pal.dorsal, pal.primary, 0.45 * n1)
        else:
            if vf < 0.68:
                base = lerp_rgb(pal.dorsal, pal.primary, vf / 0.68 * 0.85)
            else:
                base = lerp_rgb(pal.primary, pal.belly, (vf - 0.68) / 0.32 * 0.92)
        # Subtle warm big-cat fur grain (NO noisy blotches)
        strand = smooth_noise((lx + c.uv[0]) * 0.8, (ly + c.uv[1]) * 0.28, pal.seed + 7)
        if strand > 0.66:
            base = lerp_rgb(base, pal.secondary, 0.26)
        elif strand < 0.28:
            base = shade_rgb(base, 0.91)
        return shade_rgb(base, 0.95 + 0.10 * n2 + micro)

    if pat == "ornithopod":
        # Iguanodon & Maiasaura: natural forest/meadow herbivore scales with soft saddle bands & pale throat/belly!
        if "brow" in tag or "ridge" in tag:
            return shade_rgb(lerp_rgb(pal.accent, pal.secondary, 0.45 * n1), 0.94 + 0.10 * n2)
        if face == "down":
            return shade_rgb(pal.belly, 0.94 + 0.08 * n1)
        if face == "up":
            bar = math.sin(ly * 0.58) > 0.32
            base = lerp_rgb(pal.dorsal, pal.dark, 0.42) if bar else lerp_rgb(pal.dorsal, pal.primary, 0.42 * n1)
        else:
            base = lerp_rgb(pal.dorsal, pal.primary, min(1.0, vf * 0.80))
            if 0.14 < vf < 0.62 and math.sin(lx * 0.56 + ly * 0.12) > 0.34:
                base = lerp_rgb(base, pal.accent, 0.52)
            elif 0.18 < vf < 0.56 and n1 > 0.68:
                base = lerp_rgb(base, pal.secondary, 0.40)
            if vf > 0.72:
                base = lerp_rgb(base, pal.belly, (vf - 0.72) / 0.28 * 0.85)
        return shade_rgb(base, 0.94 + 0.12 * n2 + micro)

    if pat == "theropod":
        # Monolophosaurus, Metriacanthosaurus, Megalosaurus: vivid crest/sail + bold predator banding!
        if "crest" in tag:
            # Vibrant display nasal crest with dark upper rim & glowing core
            if vf < 0.24:
                base = pal.dark
            elif vf < 0.68:
                base = lerp_rgb(pal.accent, pal.secondary, 0.35 * n1)
            else:
                base = lerp_rgb(pal.dorsal, pal.accent, 0.55)
            return shade_rgb(base, 0.95 + 0.12 * n2)
        if "sail" in tag:
            # Elevated dorsal ridge / sail with bold tiger-stripe ribs!
            rib = math.sin(lx * 0.88) > 0.15
            if vf < 0.20:
                base = pal.dark
            else:
                base = lerp_rgb(pal.accent, pal.secondary, 0.35 * (1 - vf)) if rib else lerp_rgb(pal.dorsal, pal.primary, 0.5)
            return shade_rgb(base, 0.94 + 0.12 * n1)
        if face == "down":
            return shade_rgb(pal.belly, 0.93 + 0.08 * n1)
        if face == "up":
            bar = math.sin(ly * 0.65) > 0.28
            base = lerp_rgb(pal.dorsal, pal.dark, 0.48) if bar else lerp_rgb(pal.dorsal, pal.primary, 0.38 * n1)
        else:
            base = lerp_rgb(pal.dorsal, pal.primary, min(1.0, vf * 0.78))
            if "striped" in tag and vf < 0.68 and math.sin(lx * 0.74 + ly * 0.14) > 0.24:
                base = lerp_rgb(pal.dark, pal.dorsal, 0.35)
            elif "mottled" in tag and 0.12 < vf < 0.66 and n1 > 0.58:
                base = lerp_rgb(base, pal.accent, 0.50)
            elif vf < 0.55 and math.sin(lx * 0.62) > 0.38:
                base = lerp_rgb(base, pal.dark, 0.42)
            if vf > 0.72:
                base = lerp_rgb(base, pal.belly, (vf - 0.72) / 0.28 * 0.85)
        return shade_rgb(base, 0.94 + 0.12 * n2 + micro)

    if pat == "spinoraptor":
        # Spinoraptor hybrid: deep aquatic-predator scales + striking banded fan dorsal sail & tail paddle!
        if "sail" in tag:
            # Iconic Spinosaurus fan sail: dark outer margin + vibrant radiant core + vertical neural-spine stripes!
            if vf < 0.16:
                base = pal.dark
            elif abs(math.sin(lx * 0.78)) > 0.72:
                base = lerp_rgb(pal.dark, pal.dorsal, 0.45)
            else:
                base = lerp_rgb(pal.accent, pal.secondary, 0.48 * (1 - vf))
            return shade_rgb(base, 0.95 + 0.12 * n1)
        if "crest" in tag:
            return shade_rgb(lerp_rgb(pal.accent, pal.dorsal, 0.3 * vf), 0.95 + 0.10 * n1)
        if face == "down":
            return shade_rgb(pal.belly, 0.94 + 0.08 * n1)
        if face == "up":
            base = lerp_rgb(pal.dorsal, pal.dark, 0.35 * (1 - n1))
        else:
            base = lerp_rgb(pal.dorsal, pal.primary, min(1.0, vf * 0.80))
            if 0.22 < vf < 0.56 and math.sin(lx * 0.68) > 0.25:
                base = lerp_rgb(base, pal.accent, 0.42)
            if vf > 0.72:
                base = lerp_rgb(base, pal.belly, (vf - 0.72) / 0.28 * 0.84)
        return shade_rgb(base, 0.94 + 0.12 * n2 + micro)

    if pat == "carnoraptor":
        # Carnoraptor hybrid: volcanic crimson-terracotta scales + obsidian osteoderm armor + fiery tail feathers!
        if "scute" in tag:
            base = lerp_rgb(pal.dark, pal.dorsal, 0.30 * n1)
            if abs(uf - 0.5) < 0.22:
                base = lerp_rgb(base, pal.accent, 0.38)
            return shade_rgb(base, 0.94 + 0.12 * n2)
        if "feather_fan" in tag:
            bar = (ly % 3 == 0)
            base = pal.dark if bar else lerp_rgb(pal.accent, pal.secondary, 0.45 * n1)
            return shade_rgb(base, (0.94 if lx % 2 == 0 else 1.06) * (0.94 + 0.10 * n1))
        if face == "down":
            return shade_rgb(pal.belly, 0.94 + 0.08 * n1)
        if face == "up":
            base = lerp_rgb(pal.dorsal, pal.dark, 0.40 if math.sin(ly * 0.72) > 0.28 else 0.12)
        else:
            base = lerp_rgb(pal.dorsal, pal.primary, min(1.0, vf * 0.80))
            if 0.18 < vf < 0.64 and math.sin(lx * 0.72 + ly * 0.12) > 0.26:
                base = lerp_rgb(base, pal.dark, 0.52)
            if vf > 0.72:
                base = lerp_rgb(base, pal.belly, (vf - 0.72) / 0.28 * 0.86)
        return shade_rgb(base, 0.94 + 0.12 * n2 + micro)

    return _PREV_SHADE(pal, face, c, bone_name, lx, ly, w, h, uf, vf, n1, n2, micro)


b1._shade_body_pixel = _shade_batch5_body


# ---------------------------------------------------------------------------
# Reusable Helpers for Batch 5
# ---------------------------------------------------------------------------

def add_athletic_quad_legs(
    m: ModelBuilder,
    fx: float, fy_u: float, fy_l: float, fy_f: float, fz: float,
    hx: float, hy_u: float, hy_l: float, hy_f: float, hz: float,
    wf_u: float, wf_l: float, wh_u: float, wh_l: float,
    clawed: bool = True, paw_len_mul: float = 1.45,
):
    """Sculpted athletic mammal legs (wolf/lion/thylacine/andrewsarchus) with clean knee overlaps & paws."""
    for side, u_bn, l_bn, f_bn in (
        (1, "front_leg_right", "front_lower_right", "front_foot_right"),
        (-1, "front_leg_left", "front_lower_left", "front_foot_left"),
    ):
        cx = side * fx
        h_u = fy_u - fy_l + 2.4
        h_l = fy_l - fy_f + 1.8
        m.cube(u_bn, (cx - wf_u * 0.5, fy_l - 0.5, fz - wf_u * 0.6), (wf_u, h_u, wf_u * 1.25), role="body")
        m.cube(l_bn, (cx - wf_l * 0.5, fy_f - 0.3, fz - wf_l * 0.55), (wf_l, h_l, wf_l * 1.10), role="body")
        pw = wf_l * 1.18
        pl = wf_l * paw_len_mul
        ph = max(1.5, fy_f + 0.2)
        m.cube(f_bn, (cx - pw * 0.5, 0.0, fz - pl * 0.68), (pw, ph, pl), role="body")
        if clawed:
            for tx in (-pw * 0.30, 0.0, pw * 0.30):
                m.cube(f_bn, (cx + tx - 0.5, 0.0, fz - pl * 0.78), (1.0, 1.0, 1.2), role="claw", inflate=-0.26)

    for side, u_bn, l_bn, f_bn in (
        (1, "hind_leg_right", "hind_shin_right", "hind_foot_right"),
        (-1, "hind_leg_left", "hind_shin_left", "hind_foot_left"),
    ):
        cx = side * hx
        h_u = hy_u - hy_l + 2.6
        h_l = hy_l - hy_f + 1.8
        m.cube(u_bn, (cx - wh_u * 0.5, hy_l - 0.5, hz - wh_u * 0.68), (wh_u, h_u, wh_u * 1.38), role="body")
        m.cube(l_bn, (cx - wh_l * 0.5, hy_f - 0.3, hz - wh_l * 0.55), (wh_l, h_l, wh_l * 1.10), role="body")
        pw = wh_l * 1.18
        pl = wh_l * paw_len_mul
        ph = max(1.5, hy_f + 0.2)
        m.cube(f_bn, (cx - pw * 0.5, 0.0, hz - pl * 0.68), (pw, ph, pl), role="body")
        if clawed:
            for tx in (-pw * 0.30, 0.0, pw * 0.30):
                m.cube(f_bn, (cx + tx - 0.5, 0.0, hz - pl * 0.78), (1.0, 1.0, 1.2), role="claw", inflate=-0.26)


def add_theropod_hind_legs(
    m: ModelBuilder,
    hx: float, hy_u: float, hy_s: float, hy_a: float, hy_f: float, hz: float,
    w_u: float, d_u: float, w_s: float, w_a: float,
    foot_w: float, foot_len: float,
    sickle: bool = False, sx: float = 0.0, sb_y: float = 0.0, sb_z: float = 0.0,
    st_y: float = 0.0, st_z: float = 0.0,
):
    """Muscular digitigrade theropod/ornithopod hind legs with 3 clawed toes (and optional raptor sickle claws)."""
    for side, u_bn, s_bn, a_bn, f_bn, sb_bn, st_bn in (
        (1, "hind_leg_right", "hind_shin_right", "hind_ankle_right", "hind_foot_right", "sickle_base_right", "sickle_tip_right"),
        (-1, "hind_leg_left", "hind_shin_left", "hind_ankle_left", "hind_foot_left", "sickle_base_left", "sickle_tip_left"),
    ):
        cx = side * hx
        h_u = hy_u - hy_s + 2.8
        h_s = hy_s - hy_a + 2.2
        h_a = hy_a - hy_f + 1.4
        m.cube(u_bn, (cx - w_u * 0.5, hy_s - 0.6, hz - d_u * 0.5), (w_u, h_u, d_u), role="body")
        m.cube(s_bn, (cx - w_s * 0.5, hy_a - 0.5, hz - w_s * 0.62), (w_s, h_s, w_s * 1.25), role="body")
        m.cube(a_bn, (cx - w_a * 0.5, hy_f - 0.2, hz - w_a * 0.55), (w_a, h_a, w_a * 1.12), role="body")
        # Planted foot pad + 3 sculpted forward toes with claws
        fh = max(1.4, abs(hy_f) + 1.2)
        m.cube(f_bn, (cx - foot_w * 0.45, hy_f - 0.8, hz - foot_len * 0.38), (foot_w * 0.9, fh, foot_len * 0.62), role="body")
        toes = (0.0, side * (foot_w * 0.34)) if sickle else (-foot_w * 0.34, 0.0, foot_w * 0.34)
        tw = max(1.1, foot_w * 0.30)
        for tx in toes:
            m.cube(f_bn, (cx + tx - tw * 0.5, hy_f - 0.8, hz - foot_len * 0.92), (tw, max(1.1, fh * 0.78), foot_len * 0.58), role="body", inflate=-0.10)
            m.cube(f_bn, (cx + tx - 0.5, hy_f - 0.8, hz - foot_len * 1.06), (1.0, 1.1, 1.4), role="claw", inflate=-0.22)
        if sickle:
            # Sweeping curved dromaeosaur sickle killer claw!
            scx = side * sx
            blen = max(2.2, math.hypot(st_y - sb_y, st_z - sb_z) + 0.6)
            m.cube(sb_bn, (scx - 0.55, sb_y - 0.6, sb_z - blen + 0.5), (1.1, 1.5, blen), role="claw", inflate=-0.18)
            m.cube(st_bn, (scx - 0.5, st_y - 0.6, st_z - 2.6), (1.0, 1.3, 3.0), role="claw", inflate=-0.24)


# ---------------------------------------------------------------------------
# Group A: 7 Remaining Tier-2 Ice Age Mammals (Completes 100% of CenozoicMammalAI)
# ---------------------------------------------------------------------------

def build_andrewsarchus() -> Tuple[ModelBuilder, Dict[str, Palette]]:
    """58 sculpted cubes, 256x256. Giant Eocene predatory hoofed wolf-hyena:
    colossal elongated crushing jaws with exposed fangs, vaulted shoulder hump & shaggy dark mane,
    athletic tapered flanks, heavy padded paws, sweeping banded tail!"""
    m = ModelBuilder("andrewsarchus", 256, 256, visible_w=5.0, visible_h=2.8)
    m.bone("root", None, (0, 0, 0))
    m.bone("body", "root", (0, 19.9, 5.0))
    m.bone("chest", "body", (0, 20.9, -2.0), rotation=(4, 0, 0))
    m.bone("neck", "chest", (0, 21.8, -12.0), rotation=(-8, 0, 0))
    m.bone("head", "neck", (0, 22.0, -19.0), rotation=(8, 0, 0))
    m.bone("jaw", "head", (0, 19.2, -20.0), rotation=(2, 0, 0))
    m.bone("front_leg_right", "chest", (6.0, 17.9, -9.0), rotation=(4, 0, 0))
    m.bone("front_lower_right", "front_leg_right", (6.0, 9.9, -9.0), rotation=(-4, 0, 0))
    m.bone("front_foot_right", "front_lower_right", (6.0, 2.5, -9.0))
    m.bone("front_leg_left", "chest", (-6.0, 17.9, -9.0), rotation=(4, 0, 0))
    m.bone("front_lower_left", "front_leg_left", (-6.0, 9.9, -9.0), rotation=(-4, 0, 0))
    m.bone("front_foot_left", "front_lower_left", (-6.0, 2.5, -9.0))
    m.bone("tail_1", "body", (0, 19.9, 14.0), rotation=(-28, 0, 0))
    m.bone("tail_2", "tail_1", (0, 19.9, 26.0), rotation=(-10, 0, 0))
    m.bone("hind_leg_right", "root", (6.0, 17.9, 11.0), rotation=(-10, 0, 0))
    m.bone("hind_shin_right", "hind_leg_right", (6.0, 9.9, 11.0), rotation=(10, 0, 0))
    m.bone("hind_foot_right", "hind_shin_right", (6.0, 1.9, 11.0))
    m.bone("hind_leg_left", "root", (-6.0, 17.9, 11.0), rotation=(-10, 0, 0))
    m.bone("hind_shin_left", "hind_leg_left", (-6.0, 9.9, 11.0), rotation=(10, 0, 0))
    m.bone("hind_foot_left", "hind_shin_left", (-6.0, 1.9, 11.0))

    # Tapered athletic predator hindquarters + vaulted hyena-like shaggy mane shoulders!
    m.cube("body", (-5.8, 12.8, -1.5), (11.6, 12.2, 16.5), role="body")
    m.cube("body", (-4.4, 24.4, -0.5), (8.8, 2.0, 14.5), role="body")
    m.cube("body", (-4.6, 11.4, -0.5), (9.2, 1.8, 14.0), role="belly")

    m.cube("chest", (-6.8, 12.4, -13.5), (13.6, 14.6, 14.2), role="body")
    m.cube("chest", (-5.4, 26.2, -12.8), (10.8, 3.2, 12.6), role="body")             # muscular shoulder hump!
    m.cube("chest", (-5.2, 11.0, -12.5), (10.4, 2.0, 11.8), role="belly")
    m.cube("chest", (-2.6, 28.6, -12.0), (5.2, 2.2, 11.0), role="body", inflate=-0.12)  # bristled dorsal mane ridge

    # Thick heavy bone-crusher neck with shaggy ruff
    m.cube("neck", (-5.4, 16.6, -20.6), (10.8, 10.6, 10.2), role="body")
    m.cube("neck", (-3.2, 26.6, -19.6), (6.4, 2.4, 8.6), role="body")               # continuing dorsal mane!

    # Signature COLOSSAL elongated Andrewsarchus skull & bone-crushing muzzle!
    m.cube("head", (-5.4, 17.8, -28.0), (10.8, 9.4, 10.2), role="body", tag="eye_head")
    m.cube("head", (-4.0, 26.6, -27.2), (8.0, 1.8, 8.6), role="body")
    # Rounded predator ears
    m.sym_cube("head", 4.6, 26.4, -22.2, 2.2, 3.4, 2.0, role="body", rotation=(8, 0, -16))
    # Massive elongated crushing snout (iconic Andrewsarchus proportion!)
    m.cube("head", (-3.8, 18.6, -37.2), (7.6, 6.2, 10.0), role="body")
    m.cube("head", (-3.0, 19.2, -43.2), (6.0, 4.8, 6.8), role="body")
    m.cube("head", (-2.4, 23.0, -42.4), (4.8, 1.6, 13.5), role="body")              # strong nasal bridge
    m.cube("head", (-1.8, 21.8, -44.0), (3.6, 2.2, 1.6), role="dark", inflate=-0.1) # broad wet predator nose
    # Exposed crushing canines & premolars!
    m.sym_cube("head", 2.4, 17.0, -41.4, 1.1, 2.4, 1.1, role="tooth", inflate=-0.24)
    m.sym_cube("head", 3.1, 17.4, -36.4, 1.0, 1.8, 1.0, role="tooth", inflate=-0.26)
    m.sym_cube("head", 3.2, 17.6, -32.4, 1.0, 1.6, 1.0, role="tooth", inflate=-0.26)
    # Heavy articulated lower jaw
    m.cube("jaw", (-3.4, 16.4, -42.0), (6.8, 3.0, 22.8), role="belly")

    # Sweeping bushy wolf-hyena tail
    m.cube("tail_1", (-2.4, 17.6, 13.0), (4.8, 4.6, 14.5), role="body")
    m.cube("tail_2", (-1.8, 18.2, 25.2), (3.6, 3.6, 13.5), role="body")

    add_athletic_quad_legs(m, 6.0, 17.9, 9.9, 2.5, -9.0, 6.0, 17.9, 9.9, 1.9, 11.0, 4.4, 3.4, 4.6, 3.4, clawed=True)
    m.pack_uvs()

    male = Palette(
        dorsal=hex_rgb("#2e2622"), primary=hex_rgb("#5a4a3e"), secondary=hex_rgb("#8e7b66"),
        belly=hex_rgb("#cfc4b0"), dark=hex_rgb("#181310"), horn=hex_rgb("#ede6d2"),
        accent=hex_rgb("#745f4e"), eye_iris=hex_rgb("#e59c24"), pattern="wolf", seed=5101,
    )
    female = Palette(
        dorsal=hex_rgb("#3c322b"), primary=hex_rgb("#6a584a"), secondary=hex_rgb("#9e8b76"),
        belly=hex_rgb("#d8cebc"), dark=hex_rgb("#201a16"), horn=hex_rgb("#f0ead8"),
        accent=hex_rgb("#846e5c"), eye_iris=hex_rgb("#eba632"), pattern="wolf", seed=5102,
    )
    juvenile = Palette(
        dorsal=hex_rgb("#4c4036"), primary=hex_rgb("#7c6959"), secondary=hex_rgb("#b09d88"),
        belly=hex_rgb("#e2d9c8"), dark=hex_rgb("#2b231d"), horn=hex_rgb("#f3eee0"),
        accent=hex_rgb("#96806c"), eye_iris=hex_rgb("#f0b244"), pattern="wolf", seed=5103,
    )
    shadow = Palette(
        dorsal=hex_rgb("#1c1f26"), primary=hex_rgb("#343a46"), secondary=hex_rgb("#6e7684"),
        belly=hex_rgb("#b8bfc8"), dark=hex_rgb("#0f1116"), horn=hex_rgb("#ebe6da"),
        accent=hex_rgb("#4d5564"), eye_iris=hex_rgb("#f2a824"), pattern="wolf", seed=5104,
    )
    return m, {
        "male": male, "female": female,
        "male_sleeping": Palette(**{**male.__dict__, "is_sleeping": True}),
        "female_sleeping": Palette(**{**female.__dict__, "is_sleeping": True}),
        "juvenile": juvenile, "skeleton": make_skeleton_palette(5105), "mongol_shadow": shadow,
    }


def build_cave_lion() -> Tuple[ModelBuilder, Dict[str, Palette]]:
    """56 sculpted cubes, 256x256. Colossal Ice Age Steppe Lion (Panthera spelaea):
    sleek muscular feline silhouette, tucked waist, broad cat skull with rounded ears & cheek ruff,
    powerful padded paws, iconic long S-curved tail with dark tassel tuft!"""
    m = ModelBuilder("cave_lion", 256, 256, visible_w=4.6, visible_h=2.4)
    m.bone("root", None, (0, 0, 0))
    m.bone("body", "root", (0, 17.3, 4.0))
    m.bone("chest", "body", (0, 17.8, -2.0), rotation=(2, 0, 0))
    m.bone("neck", "chest", (0, 18.0, -10.0), rotation=(-14, 0, 0))
    m.bone("head", "neck", (0, 18.4, -16.0), rotation=(12, 0, 0))
    m.bone("jaw", "head", (0, 16.0, -17.0), rotation=(1, 0, 0))
    m.bone("front_leg_right", "chest", (4.5, 15.3, -8.5), rotation=(4, 0, 0))
    m.bone("front_lower_right", "front_leg_right", (4.5, 8.3, -8.5), rotation=(-4, 0, 0))
    m.bone("front_foot_right", "front_lower_right", (4.5, 2.2, -8.5))
    m.bone("front_leg_left", "chest", (-4.5, 15.3, -8.5), rotation=(4, 0, 0))
    m.bone("front_lower_left", "front_leg_left", (-4.5, 8.3, -8.5), rotation=(-4, 0, 0))
    m.bone("front_foot_left", "front_lower_left", (-4.5, 2.2, -8.5))
    m.bone("tail_1", "body", (0, 17.8, 12.0), rotation=(-34, 0, 0))
    m.bone("tail_2", "tail_1", (0, 17.8, 20.5), rotation=(10, 0, 0))
    m.bone("tail_3", "tail_2", (0, 17.8, 29.0), rotation=(32, 0, 0))
    m.bone("hind_leg_right", "root", (4.5, 15.8, 9.0), rotation=(-12, 0, 0))
    m.bone("hind_shin_right", "hind_leg_right", (4.5, 8.8, 9.0), rotation=(12, 0, 0))
    m.bone("hind_foot_right", "hind_shin_right", (4.5, 1.8, 9.0))
    m.bone("hind_leg_left", "root", (-4.5, 15.8, 9.0), rotation=(-12, 0, 0))
    m.bone("hind_shin_left", "hind_leg_left", (-4.5, 8.8, 9.0), rotation=(12, 0, 0))
    m.bone("hind_foot_left", "hind_shin_left", (-4.5, 1.8, 9.0))

    # Sleek athletic big-cat torso: deep muscular chest tapering into agile tucked feline waist!
    m.cube("body", (-4.4, 12.2, -1.0), (8.8, 9.4, 13.8), role="body")
    m.cube("body", (-3.2, 21.0, 0.0), (6.4, 1.5, 12.0), role="body")
    m.cube("body", (-3.2, 11.2, 0.0), (6.4, 1.4, 11.4), role="belly")

    m.cube("chest", (-5.2, 11.6, -11.8), (10.4, 11.2, 12.8), role="body")
    m.cube("chest", (-3.8, 22.2, -10.8), (7.6, 1.8, 11.0), role="body")
    m.cube("chest", (-3.8, 10.6, -10.6), (7.6, 1.6, 10.6), role="belly")

    # Muscular neck + modest Ice Age Steppe Lion winter collar ruff!
    m.cube("neck", (-4.4, 14.0, -17.4), (8.8, 8.4, 8.6), role="body")
    m.cube("neck", (-4.8, 13.2, -16.6), (9.6, 3.2, 6.8), role="body", tag="ruff")   # pale winter throat ruff

    # Sculpted regal Panthera big-cat skull + rounded dark-backed ears + whisker pads!
    m.cube("head", (-4.4, 15.4, -23.0), (8.8, 7.6, 8.2), role="body", tag="eye_head")
    m.cube("head", (-3.2, 22.4, -22.0), (6.4, 1.4, 6.6), role="body")
    # Rounded feline ears (distinct from pointed wolf ears!)
    m.sym_cube("head", 3.6, 22.6, -18.4, 2.2, 2.6, 1.6, role="body", tag="ear_back", rotation=(6, 0, -14))
    # Broad square lion muzzle + pale whisker pads + nose
    m.cube("head", (-2.8, 16.0, -27.6), (5.6, 4.6, 5.2), role="body", tag="muzzle")
    m.sym_cube("head", 2.2, 15.8, -26.8, 1.8, 2.6, 3.2, role="body", tag="muzzle")
    m.cube("head", (-1.5, 19.2, -28.2), (3.0, 1.8, 1.4), role="dark", inflate=-0.12)
    m.sym_cube("head", 1.8, 15.0, -26.4, 1.0, 1.8, 1.0, role="tooth", inflate=-0.26)
    m.cube("jaw", (-2.4, 14.2, -26.8), (4.8, 2.2, 10.6), role="belly")

    # Iconic long S-curved lion tail with dark shaggy tassel tuft!
    m.cube("tail_1", (-1.4, 16.4, 11.2), (2.8, 2.8, 10.4), role="body")
    m.cube("tail_2", (-1.2, 16.6, 19.6), (2.4, 2.4, 10.4), role="body")
    m.cube("tail_3", (-1.1, 16.7, 28.2), (2.2, 2.2, 9.6), role="body")
    m.cube("tail_3", (-1.6, 16.2, 36.2), (3.2, 3.2, 5.4), role="body", tag="tuft")  # dark lion tail tuft!

    add_athletic_quad_legs(m, 4.5, 15.3, 8.3, 2.2, -8.5, 4.5, 15.8, 8.8, 1.8, 9.0, 3.6, 3.0, 4.0, 3.0, clawed=True)
    m.pack_uvs()

    male = Palette(
        dorsal=hex_rgb("#9e7848"), primary=hex_rgb("#c49a62"), secondary=hex_rgb("#dfc08e"),
        belly=hex_rgb("#eee2c8"), dark=hex_rgb("#3c2b1a"), horn=hex_rgb("#f0ead8"),
        accent=hex_rgb("#b08650"), eye_iris=hex_rgb("#e8a824"), pattern="bigcat", seed=5201,
    )
    female = Palette(
        dorsal=hex_rgb("#a88456"), primary=hex_rgb("#cea874"), secondary=hex_rgb("#e6cca0"),
        belly=hex_rgb("#f2e8d2"), dark=hex_rgb("#483622"), horn=hex_rgb("#f2ede0"),
        accent=hex_rgb("#bc9460"), eye_iris=hex_rgb("#edb232"), pattern="bigcat", seed=5202,
    )
    juvenile = Palette(
        dorsal=hex_rgb("#b49064"), primary=hex_rgb("#dab888"), secondary=hex_rgb("#eed8b2"),
        belly=hex_rgb("#f5eee0"), dark=hex_rgb("#54402a"), horn=hex_rgb("#f5f0e4"),
        accent=hex_rgb("#c8a472"), eye_iris=hex_rgb("#f0bc44"), pattern="bigcat", seed=5203,
    )
    white = Palette(
        dorsal=hex_rgb("#b8b2a8"), primary=hex_rgb("#d6d1c8"), secondary=hex_rgb("#eae6de"),
        belly=hex_rgb("#f6f4ef"), dark=hex_rgb("#484542"), horn=hex_rgb("#f4f2ec"),
        accent=hex_rgb("#c8c2b8"), eye_iris=hex_rgb("#5ea8dc"), pattern="bigcat", seed=5204,
    )
    return m, {
        "male": male, "female": female,
        "male_sleeping": Palette(**{**male.__dict__, "is_sleeping": True}),
        "female_sleeping": Palette(**{**female.__dict__, "is_sleeping": True}),
        "juvenile": juvenile, "skeleton": make_skeleton_palette(5205), "steppe_white": white,
    }


def build_elasmotherium() -> Tuple[ModelBuilder, Dict[str, Palette]]:
    """56 sculpted cubes, 256x256. The "Siberian Unicorn": colossal shaggy steppe rhinoceros
    with towering vaulted shoulder hump, cascading flank fleece skirt, and ONE GIANT
    4-segment sweeping curved forehead horn!"""
    m = ModelBuilder("elasmotherium", 256, 256, visible_w=5.6, visible_h=3.6)
    m.bone("root", None, (0, 0, 0))
    m.bone("body", "root", (0, 22.9, 5.0))
    m.bone("chest", "body", (0, 23.9, -3.0), rotation=(4, 0, 0))
    m.bone("neck", "chest", (0, 22.9, -14.0), rotation=(-6, 0, 0))
    m.bone("head", "neck", (0, 22.4, -21.0), rotation=(12, 0, 0))
    m.bone("jaw", "head", (0, 18.2, -22.0), rotation=(1, 0, 0))
    m.bone("front_leg_right", "chest", (9.0, 18.9, -11.0), rotation=(6, 0, 0))
    m.bone("front_lower_right", "front_leg_right", (9.0, 10.9, -11.0), rotation=(-6, 0, 0))
    m.bone("front_foot_right", "front_lower_right", (9.0, 3.6, -11.0))
    m.bone("front_leg_left", "chest", (-9.0, 18.9, -11.0), rotation=(6, 0, 0))
    m.bone("front_lower_left", "front_leg_left", (-9.0, 10.9, -11.0), rotation=(-6, 0, 0))
    m.bone("front_foot_left", "front_lower_left", (-9.0, 3.6, -11.0))
    m.bone("tail_1", "body", (0, 23.9, 14.0), rotation=(-62, 0, 0))
    m.bone("hind_leg_right", "root", (9.0, 19.9, 10.0), rotation=(-10, 0, 0))
    m.bone("hind_shin_right", "hind_leg_right", (9.0, 10.9, 10.0), rotation=(10, 0, 0))
    m.bone("hind_foot_right", "hind_shin_right", (9.0, 2.9, 10.0))
    m.bone("hind_leg_left", "root", (-9.0, 19.9, 10.0), rotation=(-10, 0, 0))
    m.bone("hind_shin_left", "hind_leg_left", (-9.0, 10.9, 10.0), rotation=(10, 0, 0))
    m.bone("hind_foot_left", "hind_shin_left", (-9.0, 2.9, 10.0))

    # Colossal shaggy megafauna barrel torso + towering vaulted steppe shoulder hump!
    m.cube("body", (-9.2, 13.6, -1.5), (18.4, 17.6, 16.5), role="body")
    m.cube("body", (-7.0, 30.4, -0.5), (14.0, 3.2, 14.5), role="body")
    m.cube("body", (-7.4, 11.4, -0.5), (14.8, 3.0, 14.0), role="body", tag="skirt")  # shaggy flank wool skirt!

    m.cube("chest", (-9.8, 13.8, -15.8), (19.6, 19.4, 16.2), role="body")
    m.cube("chest", (-7.4, 32.4, -14.4), (14.8, 5.4, 13.6), role="body")             # iconic towering shoulder hump!
    m.cube("chest", (-5.2, 37.0, -13.0), (10.4, 3.4, 10.4), role="body")             # hump crown!
    m.cube("chest", (-7.8, 11.4, -14.6), (15.6, 3.2, 13.6), role="body", tag="skirt")

    # Massive muscular rhino neck supporting the giant horn
    m.cube("neck", (-6.6, 17.2, -22.6), (13.2, 12.6, 10.4), role="body")
    m.cube("neck", (-4.8, 29.0, -21.0), (9.6, 3.0, 8.6), role="body")

    # Broad heavy grazing head + GIANT 4-SEGMENT CURVED FOREHEAD UNICORN HORN!
    m.cube("head", (-5.2, 17.6, -29.8), (10.4, 9.6, 10.0), role="body", tag="eye_head")
    m.cube("head", (-4.0, 17.8, -36.8), (8.0, 7.2, 8.2), role="body")               # broad grazing snout
    m.cube("head", (-3.4, 24.4, -34.6), (6.8, 2.4, 7.6), role="body")               # massive bony frontal boss!
    m.sym_cube("head", 4.6, 26.2, -23.0, 2.0, 4.0, 1.8, role="body", rotation=(-10, 0, -20))
    m.cube("jaw", (-3.4, 15.6, -35.4), (6.8, 2.8, 14.0), role="belly")

    # Iconic COLOSSAL forward-sweeping Siberian Unicorn horn rooted on the FOREHEAD boss!
    add_chain(m, "head", (0.0, 25.4, -29.2), [
        (4.2, 4.8, 7.6, (22,  0, 0), "horn", 0.0, ""),
        (3.2, 3.6, 8.0, (12,  0, 0), "horn", -0.06, ""),
        (2.2, 2.6, 7.4, (2,   0, 0), "horn", -0.14, ""),
        (1.4, 1.6, 6.0, (-8,  0, 0), "horn", -0.22, "tip"),
    ], axis="y", overlap=1.6)

    # Short hanging tufted tail
    m.cube("tail_1", (-1.5, 22.4, 13.0), (3.0, 3.0, 12.0), role="body")
    m.cube("tail_1", (-2.0, 21.8, 23.4), (4.0, 4.0, 4.4), role="dark")

    add_pillar_legs(m, 9.0, 18.9, 10.9, 3.6, -11.0, 9.0, 19.9, 10.9, 2.9, 10.0, 6.0, 5.0, 5.6, toenails=True)
    m.pack_uvs()

    male = Palette(
        dorsal=hex_rgb("#3a2e26"), primary=hex_rgb("#58483c"), secondary=hex_rgb("#887868"),
        belly=hex_rgb("#746456"), dark=hex_rgb("#1e1712"), horn=hex_rgb("#e8dec4"),
        accent=hex_rgb("#a89e92"), eye_iris=hex_rgb("#d48c28"), pattern="woolly", seed=5301,
    )
    female = Palette(
        dorsal=hex_rgb("#463930"), primary=hex_rgb("#685648"), secondary=hex_rgb("#988878"),
        belly=hex_rgb("#827262"), dark=hex_rgb("#261e18"), horn=hex_rgb("#ece3cc"),
        accent=hex_rgb("#b4aaa0"), eye_iris=hex_rgb("#dc9634"), pattern="woolly", seed=5302,
    )
    juvenile = Palette(
        dorsal=hex_rgb("#56483e"), primary=hex_rgb("#7c6a5a"), secondary=hex_rgb("#ac9c8a"),
        belly=hex_rgb("#948474"), dark=hex_rgb("#322820"), horn=hex_rgb("#f0e8d4"),
        accent=hex_rgb("#c2b8ae"), eye_iris=hex_rgb("#e2a242"), pattern="woolly", seed=5303,
    )
    white = Palette(
        dorsal=hex_rgb("#b0b4ba"), primary=hex_rgb("#d2d6dc"), secondary=hex_rgb("#eaedf0"),
        belly=hex_rgb("#dfe3e8"), dark=hex_rgb("#4c525c"), horn=hex_rgb("#e8e2ce"),
        accent=hex_rgb("#f4f6f8"), eye_iris=hex_rgb("#589ad6"), pattern="woolly", seed=5304,
    )
    return m, {
        "male": male, "female": female,
        "male_sleeping": Palette(**{**male.__dict__, "is_sleeping": True}),
        "female_sleeping": Palette(**{**female.__dict__, "is_sleeping": True}),
        "juvenile": juvenile, "skeleton": make_skeleton_palette(5305), "siberian_white": white,
    }


def build_mastodon() -> Tuple[ModelBuilder, Dict[str, Palette]]:
    """68 sculpted cubes, 256x256. American Forest Mastodon: visually distinct from Woolly Mammoth
    with a longer, lower-slung flat muscular back (no steep skull dome), warm dark chestnut-russet
    shaggy forest coat, 3-segment muscular trunk, and bold forward-sweeping ivory tusks!"""
    m = ModelBuilder("mastodon", 256, 256, visible_w=6.2, visible_h=3.6)
    m.bone("root", None, (0, 0, 0))
    m.bone("body", "root", (0, 25.4, 7.0))
    m.bone("chest", "body", (0, 25.9, -4.0))
    m.bone("neck", "chest", (0, 26.9, -18.0), rotation=(-2, 0, 0))
    m.bone("head", "neck", (0, 27.4, -24.0))
    m.bone("jaw", "head", (0, 22.4, -26.0), rotation=(1, 0, 0))
    m.bone("trunk_1", "head", (0, 26.9, -35.0), rotation=(-10, 0, 0))
    m.bone("trunk_2", "trunk_1", (0, 18.9, -36.0), rotation=(-6, 0, 0))
    m.bone("trunk_3", "trunk_2", (0, 10.9, -36.0), rotation=(14, 0, 0))
    m.bone("front_leg_right", "chest", (9.5, 21.9, -13.0), rotation=(4, 0, 0))
    m.bone("front_lower_right", "front_leg_right", (9.5, 11.9, -13.0), rotation=(-4, 0, 0))
    m.bone("front_foot_right", "front_lower_right", (9.5, 3.0, -13.0))
    m.bone("front_leg_left", "chest", (-9.5, 21.9, -13.0), rotation=(4, 0, 0))
    m.bone("front_lower_left", "front_leg_left", (-9.5, 11.9, -13.0), rotation=(-4, 0, 0))
    m.bone("front_foot_left", "front_lower_left", (-9.5, 3.0, -13.0))
    m.bone("tail_1", "body", (0, 24.9, 17.0), rotation=(-64, 0, 0))
    m.bone("hind_leg_right", "root", (9.0, 21.9, 13.0), rotation=(-8, 0, 0))
    m.bone("hind_shin_right", "hind_leg_right", (9.0, 11.9, 13.0), rotation=(8, 0, 0))
    m.bone("hind_foot_right", "hind_shin_right", (9.0, 2.9, 13.0))
    m.bone("hind_leg_left", "root", (-9.0, 21.9, 13.0), rotation=(-8, 0, 0))
    m.bone("hind_shin_left", "hind_leg_left", (-9.0, 11.9, 13.0), rotation=(8, 0, 0))
    m.bone("hind_foot_left", "hind_shin_left", (-9.0, 2.9, 13.0))

    # Long, heavy, flatter-backed woodland Mastodon body + shaggy lower fleece skirt!
    m.cube("body", (-9.8, 14.4, -2.0), (19.6, 19.6, 20.5), role="body")
    m.cube("body", (-7.6, 33.2, -1.0), (15.2, 2.8, 18.0), role="body")
    m.cube("body", (-8.0, 12.2, -1.0), (16.0, 2.8, 17.5), role="body", tag="skirt")

    m.cube("chest", (-10.4, 14.6, -19.2), (20.8, 20.4, 19.0), role="body")
    m.cube("chest", (-8.0, 34.2, -18.0), (16.0, 3.2, 16.5), role="body")
    m.cube("chest", (-8.4, 12.2, -17.8), (16.8, 3.0, 16.0), role="body", tag="skirt")

    # Short stocky neck
    m.cube("neck", (-7.6, 20.6, -26.0), (15.2, 13.6, 9.6), role="body")

    # Lower, flatter Mastodon skull (clearly distinct from high-domed Mammoth!) + sculpted ears!
    m.cube("head", (-7.2, 21.2, -35.8), (14.4, 12.4, 12.6), role="body", tag="eye_head")
    m.cube("head", (-5.6, 32.8, -34.2), (11.2, 2.4, 10.2), role="body")             # low flat forehead
    m.sym_cube("head", 8.2, 21.8, -28.0, 2.0, 9.4, 6.4, role="body", rotation=(0, -24, 10))
    m.cube("jaw", (-3.8, 19.6, -33.6), (7.6, 2.8, 8.8), role="belly")

    # Bold sweeping forward-arcing Mastodon ivory tusks (4-segment smooth sym chain!)
    add_sym_chain(m, "head", (4.6, 23.2, -35.0), [
        (2.8, 2.8, 8.2, (12, -14, 0), "horn", 0.0, ""),
        (2.3, 2.3, 8.2, (-2, -8,  0), "horn", -0.06, ""),
        (1.8, 1.8, 7.8, (-16, 4,  0), "horn", -0.14, ""),
        (1.2, 1.2, 6.8, (-28, 14, 0), "horn", -0.22, "tip"),
    ], axis="-z", overlap=1.6)

    # Articulated 3-segment prehensile trunk
    m.cube("trunk_1", (-2.9, 18.2, -38.4), (5.8, 9.6, 5.4), role="body")
    m.cube("trunk_2", (-2.3, 10.2, -38.2), (4.6, 9.4, 4.4), role="body")
    m.cube("trunk_3", (-1.7, 3.6, -37.6), (3.4, 8.0, 3.4), role="body")

    # Hanging tufted woodland tail
    m.cube("tail_1", (-1.8, 23.2, 16.0), (3.6, 3.6, 13.6), role="body")
    m.cube("tail_1", (-2.3, 22.6, 28.2), (4.6, 4.6, 5.0), role="dark")

    add_pillar_legs(m, 9.5, 21.9, 11.9, 3.0, -13.0, 9.0, 21.9, 11.9, 2.9, 13.0, 6.8, 5.8, 6.4, toenails=True)
    m.pack_uvs()

    male = Palette(
        dorsal=hex_rgb("#48281c"), primary=hex_rgb("#6c3e2a"), secondary=hex_rgb("#9a6244"),
        belly=hex_rgb("#7e4e36"), dark=hex_rgb("#24120c"), horn=hex_rgb("#efe6ce"),
        accent=hex_rgb("#b88260"), eye_iris=hex_rgb("#d89028"), pattern="woolly", seed=5401,
    )
    female = Palette(
        dorsal=hex_rgb("#563426"), primary=hex_rgb("#7c4c36"), secondary=hex_rgb("#aa7252"),
        belly=hex_rgb("#8c5c44"), dark=hex_rgb("#2c1810"), horn=hex_rgb("#f2ebd6"),
        accent=hex_rgb("#c49270"), eye_iris=hex_rgb("#e09a36"), pattern="woolly", seed=5402,
    )
    juvenile = Palette(
        dorsal=hex_rgb("#684434"), primary=hex_rgb("#905e46"), secondary=hex_rgb("#bc8666"),
        belly=hex_rgb("#a06e54"), dark=hex_rgb("#382218"), horn=hex_rgb("#f5efe0"),
        accent=hex_rgb("#d2a484"), eye_iris=hex_rgb("#e6a644"), pattern="woolly", seed=5403,
    )
    tundra = Palette(
        dorsal=hex_rgb("#2e3a38"), primary=hex_rgb("#465854"), secondary=hex_rgb("#7c908a"),
        belly=hex_rgb("#647672"), dark=hex_rgb("#18201e"), horn=hex_rgb("#ede8da"),
        accent=hex_rgb("#b8c8c4"), eye_iris=hex_rgb("#e0a630"), pattern="woolly", seed=5404,
    )
    return m, {
        "male": male, "female": female,
        "male_sleeping": Palette(**{**male.__dict__, "is_sleeping": True}),
        "female_sleeping": Palette(**{**female.__dict__, "is_sleeping": True}),
        "juvenile": juvenile, "skeleton": make_skeleton_palette(5405), "pine_tundra": tundra,
    }


def build_paraceratherium() -> Tuple[ModelBuilder, Dict[str, Palette]]:
    """56 sculpted cubes, 256x256. Largest Land Mammal Ever — towering hornless Giraffe-Rhino:
    high vaulted shoulders sloping down toward hips, tall columnar legs, collinear seamless
    2-segment elevated neck with tapered shoulder collar, elongated skull with prehensile lip!"""
    m = ModelBuilder("paraceratherium", 256, 256, visible_w=6.4, visible_h=4.6)
    m.bone("root", None, (0, 0, 0))
    m.bone("body", "root", (0, 28.8, 6.0))
    m.bone("chest", "body", (0, 31.8, -2.0), rotation=(6, 0, 0))
    # Collinear seamless Y pivots (y=35.4) + smooth progressive curve -> zero neck stair-stepping!
    m.bone("neck_1", "chest", (0, 35.4, -13.0), rotation=(-34, 0, 0))
    m.bone("neck_2", "neck_1", (0, 35.4, -24.5), rotation=(-12, 0, 0))
    m.bone("head", "neck_2", (0, 35.4, -36.0), rotation=(44, 0, 0))
    m.bone("jaw", "head", (0, 32.6, -37.0), rotation=(1, 0, 0))
    m.bone("front_leg_right", "chest", (9.5, 28.8, -11.0), rotation=(4, 0, 0))
    m.bone("front_lower_right", "front_leg_right", (9.5, 14.8, -11.0), rotation=(-4, 0, 0))
    m.bone("front_foot_right", "front_lower_right", (9.5, 3.9, -11.0))
    m.bone("front_leg_left", "chest", (-9.5, 28.8, -11.0), rotation=(4, 0, 0))
    m.bone("front_lower_left", "front_leg_left", (-9.5, 14.8, -11.0), rotation=(-4, 0, 0))
    m.bone("front_foot_left", "front_lower_left", (-9.5, 3.9, -11.0))
    m.bone("tail_1", "body", (0, 28.8, 15.0), rotation=(-58, 0, 0))
    m.bone("hind_leg_right", "root", (9.5, 26.8, 11.0), rotation=(-10, 0, 0))
    m.bone("hind_shin_right", "hind_leg_right", (9.5, 13.8, 11.0), rotation=(10, 0, 0))
    m.bone("hind_foot_right", "hind_shin_right", (9.5, 2.8, 11.0))
    m.bone("hind_leg_left", "root", (-9.5, 26.8, 11.0), rotation=(-10, 0, 0))
    m.bone("hind_shin_left", "hind_leg_left", (-9.5, 13.8, 11.0), rotation=(10, 0, 0))
    m.bone("hind_foot_left", "hind_shin_left", (-9.5, 2.8, 11.0))

    # Sloping giant indricothere torso: massive high vaulted shoulders tapering down to narrower hips!
    m.cube("body", (-9.0, 20.0, -1.5), (18.0, 17.6, 17.5), role="body")
    m.cube("body", (-6.8, 37.0, -0.5), (13.6, 2.6, 15.0), role="body")
    m.cube("body", (-7.0, 18.2, -0.5), (14.0, 2.2, 15.0), role="belly")

    m.cube("chest", (-9.6, 22.0, -15.2), (19.2, 20.6, 16.5), role="body")
    m.cube("chest", (-7.4, 41.8, -14.0), (14.8, 4.2, 14.0), role="body")             # towering shoulder crest!
    m.cube("chest", (-7.6, 20.2, -14.0), (15.2, 2.4, 13.6), role="belly")
    # Smooth tapered shoulder collar bridging chest seamlessly into neck_1!
    m.cube("chest", (-6.8, 28.8, -16.8), (13.6, 13.6, 6.2), role="body")

    # Seamless collinear 2-segment tall browsing neck (all centered at y=35.4 with 3u overlaps!)
    m.cube("neck_1", (-5.4, 29.8, -26.2), (10.8, 11.4, 15.5), role="body")
    m.cube("neck_1", (-3.8, 40.6, -25.4), (7.6, 1.8, 13.8), role="body")
    m.cube("neck_2", (-4.4, 30.8, -37.8), (8.8, 9.4, 15.2), role="body")
    m.cube("neck_2", (-3.0, 39.6, -37.0), (6.0, 1.5, 13.6), role="body")

    # Hornless elongated tapir-rhino browsing skull with drooping prehensile upper lip!
    m.cube("head", (-4.2, 32.0, -44.2), (8.4, 7.6, 9.8), role="body", tag="eye_head")
    m.cube("head", (-3.0, 38.8, -43.4), (6.0, 1.4, 8.2), role="body")
    m.sym_cube("head", 3.8, 38.8, -38.0, 1.8, 3.2, 1.8, role="body", rotation=(-8, 0, -18))
    m.cube("head", (-3.2, 32.4, -51.4), (6.4, 5.4, 7.8), role="body")               # elongated browsing muzzle
    m.cube("head", (-2.6, 30.8, -53.8), (5.2, 4.6, 3.4), role="body",
           pivot=(0, 34.4, -51.4), rotation=(18, 0, 0))                             # drooping prehensile lip!
    m.cube("jaw", (-2.8, 30.2, -49.8), (5.6, 2.4, 13.4), role="belly")

    # Short hanging pachyderm tail
    m.cube("tail_1", (-1.5, 27.4, 14.0), (3.0, 3.0, 13.0), role="body")
    m.cube("tail_1", (-1.9, 26.8, 25.8), (3.8, 3.8, 3.8), role="dark")

    add_pillar_legs(m, 9.5, 28.8, 14.8, 3.9, -11.0, 9.5, 26.8, 13.8, 2.8, 11.0, 5.8, 4.8, 5.4, toenails=True)
    m.pack_uvs()

    male = Palette(
        dorsal=hex_rgb("#5b544c"), primary=hex_rgb("#7e756a"), secondary=hex_rgb("#a89f92"),
        belly=hex_rgb("#c6beb0"), dark=hex_rgb("#322d28"), horn=hex_rgb("#e8e2d0"),
        accent=hex_rgb("#948a7e"), eye_iris=hex_rgb("#d4922c"), pattern="rhino", seed=5501,
    )
    female = Palette(
        dorsal=hex_rgb("#686058"), primary=hex_rgb("#8c8276"), secondary=hex_rgb("#b6ada0"),
        belly=hex_rgb("#d2cabd"), dark=hex_rgb("#3b3530"), horn=hex_rgb("#ece6d6"),
        accent=hex_rgb("#a2988c"), eye_iris=hex_rgb("#dc9c38"), pattern="rhino", seed=5502,
    )
    juvenile = Palette(
        dorsal=hex_rgb("#787066"), primary=hex_rgb("#9c9286"), secondary=hex_rgb("#c6bdb0"),
        belly=hex_rgb("#ded7ca"), dark=hex_rgb("#48423c"), horn=hex_rgb("#f0ebe0"),
        accent=hex_rgb("#b2a89c"), eye_iris=hex_rgb("#e4a644"), pattern="rhino", seed=5503,
    )
    ochre = Palette(
        dorsal=hex_rgb("#7c5c3a"), primary=hex_rgb("#a67e52"), secondary=hex_rgb("#d2b082"),
        belly=hex_rgb("#e4d2b4"), dark=hex_rgb("#44301c"), horn=hex_rgb("#efe6d2"),
        accent=hex_rgb("#be9464"), eye_iris=hex_rgb("#e49e28"), pattern="rhino", seed=5504,
    )
    return m, {
        "male": male, "female": female,
        "male_sleeping": Palette(**{**male.__dict__, "is_sleeping": True}),
        "female_sleeping": Palette(**{**female.__dict__, "is_sleeping": True}),
        "juvenile": juvenile, "skeleton": make_skeleton_palette(5505), "steppe_ochre": ochre,
    }


def build_thylacine() -> Tuple[ModelBuilder, Dict[str, Palette]]:
    """52 sculpted cubes, 256x256. Tasmanian Tiger (Thylacinus cynocephalus):
    lean agile marsupial wolf with unmistakable BOLD DARK TIGER STRIPES across rear back & rump,
    narrow elongated fox-wolf snout, small rounded ears, stiff kangaroo-like tapered tail!"""
    m = ModelBuilder("thylacine", 256, 256, visible_w=3.8, visible_h=1.8)
    m.bone("root", None, (0, 0, 0))
    m.bone("body", "root", (0, 10.9, 4.0))
    m.bone("chest", "body", (0, 10.9, -1.5), rotation=(2, 0, 0))
    m.bone("neck", "chest", (0, 11.4, -7.5), rotation=(-16, 0, 0))
    m.bone("head", "neck", (0, 12.0, -12.0), rotation=(14, 0, 0))
    m.bone("jaw", "head", (0, 10.4, -13.0), rotation=(1, 0, 0))
    m.bone("front_leg_right", "chest", (3.0, 9.4, -6.5), rotation=(4, 0, 0))
    m.bone("front_lower_right", "front_leg_right", (3.0, 5.4, -6.5), rotation=(-4, 0, 0))
    m.bone("front_foot_right", "front_lower_right", (3.0, 1.2, -6.5))
    m.bone("front_leg_left", "chest", (-3.0, 9.4, -6.5), rotation=(4, 0, 0))
    m.bone("front_lower_left", "front_leg_left", (-3.0, 5.4, -6.5), rotation=(-4, 0, 0))
    m.bone("front_foot_left", "front_lower_left", (-3.0, 1.2, -6.5))
    m.bone("tail_1", "body", (0, 11.2, 10.5), rotation=(-20, 0, 0))
    m.bone("tail_2", "tail_1", (0, 11.2, 20.0), rotation=(-6, 0, 0))
    m.bone("hind_leg_right", "root", (3.0, 9.9, 8.5), rotation=(-10, 0, 0))
    m.bone("hind_shin_right", "hind_leg_right", (3.0, 5.9, 8.5), rotation=(10, 0, 0))
    m.bone("hind_foot_right", "hind_shin_right", (3.0, 0.9, 8.5))
    m.bone("hind_leg_left", "root", (-3.0, 9.9, 8.5), rotation=(-10, 0, 0))
    m.bone("hind_shin_left", "hind_leg_left", (-3.0, 5.9, 8.5), rotation=(10, 0, 0))
    m.bone("hind_foot_left", "hind_shin_left", (-3.0, 0.9, 8.5))

    # Lean sleek striped marsupial torso (rear half carries iconic bold tiger stripes!)
    m.cube("body", (-3.3, 7.2, -1.0), (6.6, 7.0, 12.6), role="body")
    m.cube("body", (-2.4, 13.8, 0.0), (4.8, 1.1, 10.8), role="body")
    m.cube("body", (-2.4, 6.4, 0.0), (4.8, 1.1, 10.4), role="belly")

    m.cube("chest", (-3.5, 7.2, -9.2), (7.0, 7.2, 9.6), role="body")
    m.cube("chest", (-2.6, 13.8, -8.4), (5.2, 1.1, 8.0), role="body")
    m.cube("chest", (-2.6, 6.4, -8.4), (5.2, 1.1, 8.0), role="belly")

    # Sleek agile neck
    m.cube("neck", (-2.5, 8.8, -13.4), (5.0, 5.2, 6.8), role="body")

    # Narrow pointed wolf-like Tasmanian Tiger head + small rounded ears!
    m.cube("head", (-2.8, 9.8, -17.6), (5.6, 4.8, 6.4), role="body", tag="eye_head")
    m.cube("head", (-2.1, 14.2, -16.8), (4.2, 1.0, 5.0), role="body")
    m.sym_cube("head", 2.3, 14.2, -13.6, 1.5, 2.2, 1.2, role="body", rotation=(8, 0, -14))
    m.cube("head", (-1.8, 10.2, -23.8), (3.6, 3.0, 6.8), role="body")
    m.cube("head", (-1.2, 12.2, -24.4), (2.4, 1.4, 1.2), role="dark", inflate=-0.16)
    m.cube("jaw", (-1.6, 9.0, -23.2), (3.2, 1.5, 10.6), role="belly")

    # Iconic stiff thick-based kangaroo-like tapered marsupial tail!
    m.cube("tail_1", (-1.9, 9.4, 9.6), (3.8, 3.6, 11.4), role="body")
    m.cube("tail_2", (-1.1, 10.1, 19.2), (2.2, 2.2, 11.8), role="body")

    add_athletic_quad_legs(m, 3.0, 9.4, 5.4, 1.2, -6.5, 3.0, 9.9, 5.9, 0.9, 8.5, 2.3, 1.9, 2.6, 1.9, clawed=True)
    m.pack_uvs()

    male = Palette(
        dorsal=hex_rgb("#a87b44"), primary=hex_rgb("#c89858"), secondary=hex_rgb("#dfba7c"),
        belly=hex_rgb("#eee2c6"), dark=hex_rgb("#261a10"), horn=hex_rgb("#f0ead8"),
        accent=hex_rgb("#8c6232"), eye_iris=hex_rgb("#d89020"), pattern="thylacine", seed=5601,
    )
    female = Palette(
        dorsal=hex_rgb("#b28650"), primary=hex_rgb("#d2a466"), secondary=hex_rgb("#e6c48c"),
        belly=hex_rgb("#f2e8d0"), dark=hex_rgb("#302116"), horn=hex_rgb("#f2ede0"),
        accent=hex_rgb("#9a6e3e"), eye_iris=hex_rgb("#e09a2e"), pattern="thylacine", seed=5602,
    )
    juvenile = Palette(
        dorsal=hex_rgb("#be945e"), primary=hex_rgb("#dcb276"), secondary=hex_rgb("#eed09c"),
        belly=hex_rgb("#f6eee0"), dark=hex_rgb("#3a281c"), horn=hex_rgb("#f5f0e4"),
        accent=hex_rgb("#a87e4c"), eye_iris=hex_rgb("#e6a63e"), pattern="thylacine", seed=5603,
    )
    dusk = Palette(
        dorsal=hex_rgb("#685c52"), primary=hex_rgb("#8a7b6e"), secondary=hex_rgb("#b6a89a"),
        belly=hex_rgb("#d8d0c6"), dark=hex_rgb("#1a1614"), horn=hex_rgb("#ebe6dc"),
        accent=hex_rgb("#524840"), eye_iris=hex_rgb("#eba424"), pattern="thylacine", seed=5604,
    )
    return m, {
        "male": male, "female": female,
        "male_sleeping": Palette(**{**male.__dict__, "is_sleeping": True}),
        "female_sleeping": Palette(**{**female.__dict__, "is_sleeping": True}),
        "juvenile": juvenile, "skeleton": make_skeleton_palette(5605), "tasmanian_dusk": dusk,
    }


def build_woolly_rhinoceros() -> Tuple[ModelBuilder, Dict[str, Palette]]:
    """56 sculpted cubes, 256x256. Ice Age Woolly Rhinoceros (Coelodonta):
    thick reddish-cinnamon shaggy coat + cascading flank skirt, prominent fatty shoulder hump,
    TWO dramatic sweeping horns (long flattened saber-like front blade horn + curved rear horn)!"""
    m = ModelBuilder("woolly_rhinoceros", 256, 256, visible_w=5.2, visible_h=3.0)
    m.bone("root", None, (0, 0, 0))
    m.bone("body", "root", (0, 18.8, 5.0))
    m.bone("chest", "body", (0, 19.8, -2.0))
    m.bone("neck", "chest", (0, 19.4, -13.0), rotation=(6, 0, 0))
    m.bone("head", "neck", (0, 17.8, -18.5), rotation=(14, 0, 0))
    m.bone("jaw", "head", (0, 14.8, -20.0))
    m.bone("front_leg_right", "chest", (7.5, 16.8, -9.0), rotation=(6, 0, 0))
    m.bone("front_lower_right", "front_leg_right", (7.5, 8.8, -9.0), rotation=(-6, 0, 0))
    m.bone("front_foot_right", "front_lower_right", (7.5, 2.0, -9.0))
    m.bone("front_leg_left", "chest", (-7.5, 16.8, -9.0), rotation=(6, 0, 0))
    m.bone("front_lower_left", "front_leg_left", (-7.5, 8.8, -9.0), rotation=(-6, 0, 0))
    m.bone("front_foot_left", "front_lower_left", (-7.5, 2.0, -9.0))
    m.bone("tail_1", "body", (0, 20.8, 13.0), rotation=(20, 0, 0))
    m.bone("hind_leg_right", "root", (7.5, 18.8, 8.0), rotation=(-8, 0, 0))
    m.bone("hind_shin_right", "hind_leg_right", (7.5, 9.8, 8.0), rotation=(16, 0, 0))
    m.bone("hind_foot_right", "hind_shin_right", (7.5, 1.8, 8.0), rotation=(-8, 0, 0))
    m.bone("hind_leg_left", "root", (-7.5, 18.8, 8.0), rotation=(-8, 0, 0))
    m.bone("hind_shin_left", "hind_leg_left", (-7.5, 9.8, 8.0), rotation=(16, 0, 0))
    m.bone("hind_foot_left", "hind_shin_left", (-7.5, 1.8, 8.0), rotation=(-8, 0, 0))

    # Shaggy armored Woolly Rhino barrel torso + distinctive elevated neck/shoulder hump!
    m.cube("body", (-7.6, 11.4, -1.5), (15.2, 14.8, 15.0), role="body")
    m.cube("body", (-5.8, 25.4, -0.5), (11.6, 2.4, 13.0), role="body")
    m.cube("body", (-6.2, 9.4, -0.5), (12.4, 2.6, 12.8), role="body", tag="skirt")

    m.cube("chest", (-8.0, 11.2, -14.2), (16.0, 16.4, 14.5), role="body")
    m.cube("chest", (-6.0, 26.8, -13.0), (12.0, 4.4, 11.8), role="body")             # fatty winter hump!
    m.cube("chest", (-4.0, 30.4, -11.6), (8.0, 2.2, 8.6), role="body")
    m.cube("chest", (-6.4, 9.2, -13.2), (12.8, 2.8, 12.2), role="body", tag="skirt")

    # Thick shaggy neck
    m.cube("neck", (-5.6, 14.8, -20.2), (11.2, 10.6, 8.6), role="body")

    # Low-slung Woolly Rhino grazing head + TWO sweeping flattened horns!
    m.cube("head", (-4.8, 14.4, -27.2), (9.6, 8.2, 9.8), role="body", tag="eye_head")
    m.cube("head", (-3.8, 14.6, -34.2), (7.6, 6.2, 7.8), role="body")               # broad grazing lip
    m.sym_cube("head", 4.2, 22.0, -20.6, 1.8, 3.2, 1.6, role="body", rotation=(-10, 0, -22))
    m.cube("jaw", (-3.2, 12.6, -32.6), (6.4, 2.4, 13.0), role="belly")

    # Iconic EXTRA-LONG forward-sweeping flattened blade-like front horn (3-segment fused chain!)
    add_chain(m, "head", (0.0, 19.6, -32.6), [
        (2.4, 4.0, 6.8, (18, 0, 0), "horn", 0.0, ""),
        (1.8, 3.0, 6.8, (6,  0, 0), "horn", -0.08, ""),
        (1.3, 2.0, 5.8, (-8, 0, 0), "horn", -0.18, "tip"),
    ], axis="y", overlap=1.4)
    # Second stout curved rear horn behind it!
    add_chain(m, "head", (0.0, 21.4, -26.2), [
        (2.2, 2.8, 4.4, (4,  0, 0), "horn", 0.0, ""),
        (1.5, 1.8, 4.2, (-8, 0, 0), "horn", -0.16, "tip"),
    ], axis="y", overlap=1.0)

    # Hanging vertical tufted tail (note bone pivot & +20 X rot swings -Y slightly back!)
    m.cube("tail_1", (-1.4, 12.0, 11.8), (2.8, 9.6, 2.8), role="body")
    m.cube("tail_1", (-1.8, 9.4, 11.4), (3.6, 3.4, 3.6), role="dark")

    add_pillar_legs(m, 7.5, 16.8, 8.8, 2.0, -9.0, 7.5, 18.8, 9.8, 1.8, 8.0, 5.2, 4.4, 5.0, toenails=True)
    m.pack_uvs()

    male = Palette(
        dorsal=hex_rgb("#5e3422"), primary=hex_rgb("#884e32"), secondary=hex_rgb("#b87c54"),
        belly=hex_rgb("#9a6242"), dark=hex_rgb("#2e180e"), horn=hex_rgb("#d8ccb4"),
        accent=hex_rgb("#cca07c"), eye_iris=hex_rgb("#d89024"), pattern="woolly", seed=5701,
    )
    female = Palette(
        dorsal=hex_rgb("#6c402c"), primary=hex_rgb("#985e40"), secondary=hex_rgb("#c68c64"),
        belly=hex_rgb("#a87252"), dark=hex_rgb("#361f14"), horn=hex_rgb("#dfd4be"),
        accent=hex_rgb("#d6ae8c"), eye_iris=hex_rgb("#e09a32"), pattern="woolly", seed=5702,
    )
    juvenile = Palette(
        dorsal=hex_rgb("#7c503a"), primary=hex_rgb("#ac7050"), secondary=hex_rgb("#d69e76"),
        belly=hex_rgb("#ba8464"), dark=hex_rgb("#42281c"), horn=hex_rgb("#e6dcc8"),
        accent=hex_rgb("#e0be9e"), eye_iris=hex_rgb("#e6a640"), pattern="woolly", seed=5703,
    )
    tundra = Palette(
        dorsal=hex_rgb("#72706c"), primary=hex_rgb("#9a9690"), secondary=hex_rgb("#c6c2ba"),
        belly=hex_rgb("#b0aca4"), dark=hex_rgb("#383634"), horn=hex_rgb("#e2dac6"),
        accent=hex_rgb("#e2dfd8"), eye_iris=hex_rgb("#d89a30"), pattern="woolly", seed=5704,
    )
    return m, {
        "male": male, "female": female,
        "male_sleeping": Palette(**{**male.__dict__, "is_sleeping": True}),
        "female_sleeping": Palette(**{**female.__dict__, "is_sleeping": True}),
        "juvenile": juvenile, "skeleton": make_skeleton_palette(5705), "tundra": tundra,
    }


# ---------------------------------------------------------------------------
# Group B: 2 Remaining Tier-2 Herbivores (Completes 100% of HerbivoreLandAI)
# ---------------------------------------------------------------------------

def build_iguanodon() -> Tuple[ModelBuilder, Dict[str, Palette]]:
    """66 sculpted cubes, 256x256. Iconic Thumb-Spike Ornithopod:
    robust arched herbivore torso with low neural dorsal ridge, collinear seamless 2-segment neck,
    sculpted horse-like crested beak skull, unmistakable SHARP IVORY THUMB SPIKES on both hands,
    muscular digitigrade hind legs, deep flat-sided tail!"""
    m = ModelBuilder("iguanodon", 256, 256, visible_w=5.4, visible_h=2.8)
    m.bone("root", None, (0, 0, 0))
    m.bone("body", "root", (0, 21.9, 4.0))
    m.bone("chest", "body", (0, 21.9, -2.0), rotation=(6, 0, 0))
    # Collinear seamless neck pivots (y=22.4) -> smooth S-curve with zero stepping!
    m.bone("neck_base", "chest", (0, 22.4, -12.0), rotation=(-28, 0, 0))
    m.bone("neck_upper", "neck_base", (0, 22.4, -19.5), rotation=(-14, 0, 0))
    m.bone("head", "neck_upper", (0, 22.4, -27.0), rotation=(40, 0, 0))
    m.bone("jaw", "head", (0, 19.6, -28.0))
    m.bone("arm_right", "chest", (5.5, 20.4, -11.0), rotation=(10, 0, 0))
    m.bone("forearm_right", "arm_right", (5.5, 11.4, -11.0), rotation=(-26, 0, 0))
    m.bone("hand_right", "forearm_right", (5.5, 2.4, -11.0), rotation=(12, 0, 0))
    m.bone("arm_left", "chest", (-5.5, 20.4, -11.0), rotation=(10, 0, 0))
    m.bone("forearm_left", "arm_left", (-5.5, 11.4, -11.0), rotation=(-26, 0, 0))
    m.bone("hand_left", "forearm_left", (-5.5, 2.4, -11.0), rotation=(12, 0, 0))
    m.bone("tail_1", "body", (0, 24.4, 9.0), rotation=(-4, 0, 0))
    m.bone("tail_2", "tail_1", (0, 24.0, 18.0), rotation=(-2, 0, 0))
    m.bone("tail_3", "tail_2", (0, 23.8, 28.0), rotation=(2, 0, 0))
    m.bone("tail_4", "tail_3", (0, 23.6, 38.0), rotation=(3, 0, 0))
    m.bone("hind_leg_right", "root", (6.5, 22.9, 5.0), rotation=(-18, 0, 0))
    m.bone("hind_shin_right", "hind_leg_right", (6.5, 14.9, 5.0), rotation=(42, 0, 0))
    m.bone("hind_ankle_right", "hind_shin_right", (6.5, 6.9, 5.0), rotation=(-34, 0, 0))
    m.bone("hind_foot_right", "hind_ankle_right", (6.5, 1.4, 5.0), rotation=(10, 0, 0))
    m.bone("hind_leg_left", "root", (-6.5, 22.9, 5.0), rotation=(-18, 0, 0))
    m.bone("hind_shin_left", "hind_leg_left", (-6.5, 14.9, 5.0), rotation=(42, 0, 0))
    m.bone("hind_ankle_left", "hind_shin_left", (-6.5, 6.9, 5.0), rotation=(-34, 0, 0))
    m.bone("hind_foot_left", "hind_ankle_left", (-6.5, 1.4, 5.0), rotation=(10, 0, 0))

    # Deep robust ornithopod torso & arched muscular hips + dorsal neural ridge!
    m.cube("body", (-6.2, 14.6, -2.5), (12.4, 14.4, 14.0), role="body")
    m.cube("body", (-4.4, 28.4, -1.5), (8.8, 2.2, 12.2), role="body")
    m.cube("body", (-4.6, 13.0, -1.5), (9.2, 2.0, 12.0), role="belly")
    m.cube("body", (-1.0, 30.0, -1.0), (2.0, 1.4, 11.2), role="body", tag="ridge", inflate=-0.16)

    m.cube("chest", (-5.6, 14.8, -14.2), (11.2, 13.4, 13.8), role="body")
    m.cube("chest", (-4.0, 27.6, -13.0), (8.0, 2.0, 11.8), role="body")
    m.cube("chest", (-4.2, 13.4, -13.0), (8.4, 1.8, 11.6), role="belly")

    # Seamless collinear 2-segment neck (y=22.4, 2.5u overlaps!)
    m.cube("neck_base", (-3.8, 18.6, -21.2), (7.6, 7.8, 11.2), role="body")
    m.cube("neck_base", (-2.4, 25.8, -20.4), (4.8, 1.3, 9.6), role="body")
    m.cube("neck_upper", (-3.1, 19.2, -28.6), (6.2, 6.6, 10.8), role="body")
    m.cube("neck_upper", (-2.0, 25.2, -27.8), (4.0, 1.2, 9.2), role="body")

    # Iconic elongated horse-like Iguanodon skull with prominent horny beak & brow ridges!
    m.cube("head", (-3.5, 19.6, -34.2), (7.0, 6.2, 8.2), role="body", tag="eye_head")
    m.sym_cube("head", 3.1, 25.0, -32.6, 1.2, 1.4, 4.6, role="body", tag="brow", inflate=-0.16)
    m.cube("head", (-2.7, 20.0, -40.8), (5.4, 4.8, 7.4), role="body")
    m.cube("head", (-2.2, 19.8, -43.4), (4.4, 3.8, 3.4), role="beak")               # horny cropping beak!
    m.cube("jaw", (-2.3, 18.2, -42.4), (4.6, 2.0, 15.2), role="belly")

    # Robust forelimbs with iconic SHARP CONICAL IVORY THUMB SPIKES!
    for side, a_bn, fa_bn, h_bn in (
        (1, "arm_right", "forearm_right", "hand_right"),
        (-1, "arm_left", "forearm_left", "hand_left"),
    ):
        cx = side * 5.5
        m.cube(a_bn, (cx - 1.9, 10.8, -13.0), (3.8, 11.2, 4.0), role="body")
        m.cube(fa_bn, (cx - 1.5, 2.0, -12.6), (3.0, 10.4, 3.2), role="body")
        m.cube(h_bn, (cx - 1.7, 0.2, -13.4), (3.4, 2.8, 4.2), role="body")
        # Iconic Iguanodon defensive thumb spike pointing inward & forward!
        tx = cx - side * 2.4
        m.cube(h_bn, (tx - 0.85, 1.2, -15.6), (1.7, 1.7, 5.2), role="horn", inflate=-0.12,
               pivot=(cx - side * 1.4, 2.0, -11.6), rotation=(-16, side * 38, 0))

    # Deep muscular counterbalance tail with low dorsal keel!
    for bn, yc, z0, length, w, h in (
        ("tail_1", 24.2,  8.2, 11.6, 8.8, 9.6),
        ("tail_2", 24.0, 17.2, 12.6, 6.4, 7.6),
        ("tail_3", 23.8, 27.2, 12.6, 4.4, 5.6),
        ("tail_4", 23.6, 37.2, 12.0, 2.6, 3.6),
    ):
        m.cube(bn, (-w * 0.5, yc - h * 0.48, z0), (w, h, length), role="body")
        m.cube(bn, (-0.8, yc + h * 0.44, z0 + 0.6), (1.6, 1.2, length - 1.2), role="body", tag="ridge", inflate=-0.18)

    add_theropod_hind_legs(m, 6.5, 22.9, 14.9, 6.9, 1.4, 5.0, 5.0, 8.4, 4.0, 3.0, 4.8, 5.6, sickle=False)
    m.pack_uvs()

    male = Palette(
        dorsal=hex_rgb("#3e5436"), primary=hex_rgb("#5e7a4a"), secondary=hex_rgb("#9ab06e"),
        belly=hex_rgb("#dcd6b8"), dark=hex_rgb("#22301d"), horn=hex_rgb("#efe6ce"),
        accent=hex_rgb("#887042"), eye_iris=hex_rgb("#e5a428"), pattern="ornithopod", seed=5801,
    )
    female = Palette(
        dorsal=hex_rgb("#4a6040"), primary=hex_rgb("#6e8a58"), secondary=hex_rgb("#a8be7c"),
        belly=hex_rgb("#e4dec4"), dark=hex_rgb("#2a3824"), horn=hex_rgb("#f2ebd6"),
        accent=hex_rgb("#967e50"), eye_iris=hex_rgb("#eba836"), pattern="ornithopod", seed=5802,
    )
    juvenile = Palette(
        dorsal=hex_rgb("#5a724c"), primary=hex_rgb("#82a068"), secondary=hex_rgb("#bad08e"),
        belly=hex_rgb("#ece6d0"), dark=hex_rgb("#34442c"), horn=hex_rgb("#f5efe0"),
        accent=hex_rgb("#a89060"), eye_iris=hex_rgb("#f0b444"), pattern="ornithopod", seed=5803,
    )
    meadow = Palette(
        dorsal=hex_rgb("#2f6448"), primary=hex_rgb("#4c9466"), secondary=hex_rgb("#a6d688"),
        belly=hex_rgb("#e8eed4"), dark=hex_rgb("#1a3828"), horn=hex_rgb("#f2ecd8"),
        accent=hex_rgb("#cfa246"), eye_iris=hex_rgb("#f2b62c"), pattern="ornithopod", seed=5804,
    )
    return m, {
        "male": male, "female": female,
        "male_sleeping": Palette(**{**male.__dict__, "is_sleeping": True}),
        "female_sleeping": Palette(**{**female.__dict__, "is_sleeping": True}),
        "juvenile": juvenile, "skeleton": make_skeleton_palette(5805), "meadow": meadow,
    }


def build_maiasaura() -> Tuple[ModelBuilder, Dict[str, Palette]]:
    """62 sculpted cubes, 256x256. "Good Mother Lizard" flat-headed Hadrosaur:
    graceful arched hadrosaur torso, collinear seamless swan-like 2-segment neck,
    broad flat duckbill snout + delicate brow crests, slender browsing forelimbs, long paddle tail!"""
    m = ModelBuilder("maiasaura", 256, 256, visible_w=5.8, visible_h=3.0)
    m.bone("root", None, (0, 0, 0))
    m.bone("body", "root", (0, 24.7, 3.0))
    m.bone("chest", "body", (0, 23.7, -2.0), rotation=(-4, 0, 0))
    # Collinear seamless Y pivots (y=23.4) -> smooth swan-like hadrosaur arch!
    m.bone("neck_1", "chest", (0, 23.4, -10.5), rotation=(-26, 0, 0))
    m.bone("neck_2", "neck_1", (0, 23.4, -17.5), rotation=(-14, 0, 0))
    m.bone("head", "neck_2", (0, 23.4, -24.5), rotation=(42, 0, 0))
    m.bone("jaw", "head", (0, 20.8, -25.5), rotation=(1, 0, 0))
    m.bone("front_leg_right", "chest", (6.0, 20.7, -9.0), rotation=(10, 0, 0))
    m.bone("front_lower_right", "front_leg_right", (6.0, 11.7, -9.0), rotation=(-12, 0, 0))
    m.bone("front_foot_right", "front_lower_right", (6.0, 1.5, -9.0))
    m.bone("front_leg_left", "chest", (-6.0, 20.7, -9.0), rotation=(10, 0, 0))
    m.bone("front_lower_left", "front_leg_left", (-6.0, 11.7, -9.0), rotation=(-12, 0, 0))
    m.bone("front_foot_left", "front_lower_left", (-6.0, 1.5, -9.0))
    m.bone("tail_1", "body", (0, 24.7, 10.0), rotation=(-2, 0, 0))
    m.bone("tail_2", "tail_1", (0, 24.7, 21.0), rotation=(-1, 0, 0))
    m.bone("tail_3", "tail_2", (0, 24.7, 33.0))
    m.bone("tail_4", "tail_3", (0, 24.7, 46.0), rotation=(1, 0, 0))
    m.bone("hind_leg_right", "root", (7.0, 25.2, 4.0), rotation=(-22, 0, 0))
    m.bone("hind_shin_right", "hind_leg_right", (7.0, 16.1, 4.0), rotation=(48, 0, 0))
    m.bone("hind_ankle_right", "hind_shin_right", (7.0, 7.5, 4.0), rotation=(-38, 0, 0))
    m.bone("hind_foot_right", "hind_ankle_right", (7.0, 0.3, 4.0), rotation=(12, 0, 0))
    m.bone("hind_leg_left", "root", (-7.0, 25.2, 4.0), rotation=(-22, 0, 0))
    m.bone("hind_shin_left", "hind_leg_left", (-7.0, 16.1, 4.0), rotation=(48, 0, 0))
    m.bone("hind_ankle_left", "hind_shin_left", (-7.0, 7.5, 4.0), rotation=(-38, 0, 0))
    m.bone("hind_foot_left", "hind_ankle_left", (-7.0, 0.3, 4.0), rotation=(12, 0, 0))

    # Graceful deep-hipped hadrosaur body & sleek tapered shoulders!
    m.cube("body", (-6.6, 15.8, -2.5), (13.2, 15.0, 14.0), role="body")
    m.cube("body", (-4.8, 30.2, -1.5), (9.6, 2.2, 12.2), role="body")
    m.cube("body", (-5.0, 14.2, -1.5), (10.0, 2.0, 12.0), role="belly")

    m.cube("chest", (-5.6, 15.6, -12.4), (11.2, 13.4, 12.6), role="body")
    m.cube("chest", (-4.2, 28.4, -11.4), (8.4, 1.8, 10.8), role="body")
    m.cube("chest", (-4.2, 14.2, -11.4), (8.4, 1.8, 10.6), role="belly")

    # Seamless collinear 2-segment swan-like hadrosaur neck (y=23.4)
    m.cube("neck_1", (-3.8, 19.6, -19.2), (7.6, 7.4, 10.6), role="body")
    m.cube("neck_2", (-3.0, 20.2, -26.2), (6.0, 6.2, 10.4), role="body")

    # Iconic flat-headed Maiasaura skull: broad duckbill snout + small spiky brow crests!
    m.cube("head", (-3.4, 20.8, -31.6), (6.8, 5.8, 8.2), role="body", tag="eye_head")
    # Small distinctive Maiasaura supraorbital brow horns!
    m.sym_cube("head", 2.6, 26.2, -28.8, 1.3, 1.8, 2.4, role="body", tag="brow", inflate=-0.16, rotation=(-18, 0, -14))
    # Classic broad flat duckbill snout!
    m.cube("head", (-3.0, 21.0, -38.8), (6.0, 3.8, 8.0), role="body")
    m.cube("head", (-3.5, 20.6, -42.4), (7.0, 3.0, 4.6), role="beak")               # wide flared duckbill tip!
    m.cube("jaw", (-2.4, 19.2, -41.2), (4.8, 1.9, 16.6), role="belly")

    # Slender graceful browsing forelimbs (hoof-padded hadrosaur hands!)
    for side, u_bn, l_bn, f_bn in (
        (1, "front_leg_right", "front_lower_right", "front_foot_right"),
        (-1, "front_leg_left", "front_lower_left", "front_foot_left"),
    ):
        cx = side * 6.0
        m.cube(u_bn, (cx - 1.8, 11.2, -11.0), (3.6, 11.0, 4.0), role="body")
        m.cube(l_bn, (cx - 1.4, 1.2, -10.6), (2.8, 11.4, 3.2), role="body")
        m.cube(f_bn, (cx - 1.6, -0.2, -11.2), (3.2, 2.0, 3.6), role="hoof")

    # Long deep graceful flat-sided hadrosaur tail!
    for bn, z0, length, w, h in (
        ("tail_1",  9.2, 13.4, 8.8, 10.6),
        ("tail_2", 20.2, 14.4, 6.2,  8.6),
        ("tail_3", 32.2, 15.4, 4.0,  6.4),
        ("tail_4", 45.2, 14.6, 2.2,  4.0),
    ):
        m.cube(bn, (-w * 0.5, 24.7 - h * 0.46, z0), (w, h, length), role="body")

    add_theropod_hind_legs(m, 7.0, 25.2, 16.1, 7.5, 0.3, 4.0, 4.8, 8.6, 3.8, 2.8, 4.8, 6.0, sickle=False)
    m.pack_uvs()

    male = Palette(
        dorsal=hex_rgb("#8c6240"), primary=hex_rgb("#be8e5c"), secondary=hex_rgb("#e6cca0"),
        belly=hex_rgb("#f2e8d0"), dark=hex_rgb("#48301e"), horn=hex_rgb("#efe6d0"),
        accent=hex_rgb("#687e54"), eye_iris=hex_rgb("#e5a22a"), pattern="ornithopod", seed=5901,
    )
    female = Palette(
        dorsal=hex_rgb("#9a7250"), primary=hex_rgb("#cca06e"), secondary=hex_rgb("#eed8b2"),
        belly=hex_rgb("#f6eee0"), dark=hex_rgb("#543a26"), horn=hex_rgb("#f2ecda"),
        accent=hex_rgb("#789064"), eye_iris=hex_rgb("#eba836"), pattern="ornithopod", seed=5902,
    )
    juvenile = Palette(
        dorsal=hex_rgb("#ac8460"), primary=hex_rgb("#dab282"), secondary=hex_rgb("#f2e2c2"),
        belly=hex_rgb("#f8f2e6"), dark=hex_rgb("#624630"), horn=hex_rgb("#f5f0e2"),
        accent=hex_rgb("#8ca276"), eye_iris=hex_rgb("#f0b444"), pattern="ornithopod", seed=5903,
    )
    autumn = Palette(
        dorsal=hex_rgb("#7c3a22"), primary=hex_rgb("#b45c32"), secondary=hex_rgb("#e4a652"),
        belly=hex_rgb("#f0dfc0"), dark=hex_rgb("#401c10"), horn=hex_rgb("#f2ead6"),
        accent=hex_rgb("#d47e30"), eye_iris=hex_rgb("#f0b228"), pattern="ornithopod", seed=5904,
    )
    return m, {
        "male": male, "female": female,
        "male_sleeping": Palette(**{**male.__dict__, "is_sleeping": True}),
        "female_sleeping": Palette(**{**female.__dict__, "is_sleeping": True}),
        "juvenile": juvenile, "skeleton": make_skeleton_palette(5905), "autumn": autumn,
    }


# ---------------------------------------------------------------------------
# Group C: 6 Flagship Tier-2 Carnivores & Hybrids
# ---------------------------------------------------------------------------

def build_monolophosaurus() -> Tuple[ModelBuilder, Dict[str, Palette]]:
    """62 sculpted cubes, 256x256. "Single-Crested Lizard": sleek agile Jurassic theropod
    crowned with an UNMISTAKABLE tall sculpted midline crimson-gold nasal display crest,
    collinear seamless neck, 3-clawed arms, slate-teal & ocean-moss scales!"""
    m = ModelBuilder("monolophosaurus", 256, 256, visible_w=5.2, visible_h=2.8)
    m.bone("root", None, (0, 0, 0))
    m.bone("body", "root", (0, 21.5, 2.0))
    m.bone("chest", "body", (0, 21.5, -1.0), rotation=(4, 0, 0))
    m.bone("neck_1", "chest", (0, 21.6, -6.5), rotation=(-22, 0, 0))
    m.bone("neck_2", "neck_1", (0, 21.6, -12.5), rotation=(-14, 0, 0))
    m.bone("head", "neck_2", (0, 21.6, -18.5), rotation=(34, 0, 0))
    m.bone("jaw", "head", (0, 19.2, -19.5), rotation=(2, 0, 0))
    m.bone("arm_right", "chest", (4.5, 20.0, -8.5), rotation=(24, 0, -8))
    m.bone("forearm_right", "arm_right", (4.5, 14.5, -8.5), rotation=(-42, 0, 0))
    m.bone("arm_left", "chest", (-4.5, 20.0, -8.5), rotation=(24, 0, 8))
    m.bone("forearm_left", "arm_left", (-4.5, 14.5, -8.5), rotation=(-42, 0, 0))
    m.bone("tail_1", "body", (0, 22.0, 7.0), rotation=(-2, 0, 0))
    m.bone("tail_2", "tail_1", (0, 22.0, 16.0), rotation=(-1, 0, 0))
    m.bone("tail_3", "tail_2", (0, 22.0, 27.0))
    m.bone("tail_4", "tail_3", (0, 22.0, 38.0), rotation=(1, 0, 0))
    m.bone("hind_leg_right", "root", (5.0, 22.0, 2.5), rotation=(-22, 0, 0))
    m.bone("hind_shin_right", "hind_leg_right", (5.0, 14.2, 2.5), rotation=(48, 0, 0))
    m.bone("hind_ankle_right", "hind_shin_right", (5.0, 7.0, 2.5), rotation=(-38, 0, 0))
    m.bone("hind_foot_right", "hind_ankle_right", (5.0, 0.6, 2.5), rotation=(12, 0, 0))
    m.bone("hind_leg_left", "root", (-5.0, 22.0, 2.5), rotation=(-22, 0, 0))
    m.bone("hind_shin_left", "hind_leg_left", (-5.0, 14.2, 2.5), rotation=(48, 0, 0))
    m.bone("hind_ankle_left", "hind_shin_left", (-5.0, 7.0, 2.5), rotation=(-38, 0, 0))
    m.bone("hind_foot_left", "hind_ankle_left", (-5.0, 0.6, 2.5), rotation=(12, 0, 0))

    # Sleek agile predatory torso
    m.cube("body", (-4.5, 16.0, -2.2), (9.0, 10.2, 10.4), role="body")
    m.cube("body", (-3.2, 25.6, -1.4), (6.4, 1.5, 9.0), role="body")
    m.cube("body", (-3.2, 14.8, -1.4), (6.4, 1.4, 8.8), role="belly")

    m.cube("chest", (-4.2, 16.2, -10.2), (8.4, 9.6, 10.4), role="body")
    m.cube("chest", (-3.0, 25.2, -9.4), (6.0, 1.4, 9.0), role="body")
    m.cube("chest", (-3.0, 15.0, -9.4), (6.0, 1.4, 8.8), role="belly")

    # Seamless collinear 2-segment neck (y=21.6)
    m.cube("neck_1", (-3.2, 18.4, -14.0), (6.4, 6.4, 8.8), role="body")
    m.cube("neck_2", (-2.6, 18.8, -20.0), (5.2, 5.6, 8.6), role="body")

    # Signature MONOLOPHOSAURUS elongated skull + TALL SCULPTED SINGLE MIDLINE DISPLAY CREST!
    m.cube("head", (-3.0, 19.0, -25.4), (6.0, 5.4, 7.8), role="body", tag="eye_head")
    m.cube("head", (-2.3, 19.4, -33.6), (4.6, 4.2, 8.8), role="body")
    # Iconic single hollow sculpted midline nasal display crest running from brow to nostril!
    m.cube("head", (-0.9, 23.4, -33.0), (1.8, 3.8, 10.8), role="body", tag="crest", inflate=-0.12)
    m.cube("head", (-0.8, 26.4, -31.4), (1.6, 1.8, 7.6), role="body", tag="crest", inflate=-0.18)
    for zt in (-32.4, -29.8, -27.2, -24.8):
        m.sym_cube("head", 1.9, 18.4, zt, 1.0, 1.5, 1.0, role="tooth", inflate=-0.30)
    m.cube("jaw", (-2.1, 17.4, -32.6), (4.2, 2.0, 13.8), role="belly")

    # Agile 3-clawed arms
    for side, a_bn, fa_bn in ((1, "arm_right", "forearm_right"), (-1, "arm_left", "forearm_left")):
        cx = side * 4.5
        m.cube(a_bn, (cx - 1.1, 14.0, -9.6), (2.2, 6.8, 2.4), role="body")
        m.cube(fa_bn, (cx - 0.9, 7.0, -9.4), (1.8, 8.0, 2.0), role="body")
        for x_off in (-0.55, 0.0, 0.55):
            m.cube(fa_bn, (cx + x_off - 0.5, 4.6, -9.8), (1.0, 2.6, 1.2), role="claw", inflate=-0.28)

    for bn, z0, length, w, h in (
        ("tail_1",  6.2, 11.4, 6.6, 6.8),
        ("tail_2", 15.2, 13.4, 4.8, 5.0),
        ("tail_3", 26.2, 13.4, 3.2, 3.4),
        ("tail_4", 37.2, 13.8, 2.0, 2.2),
    ):
        m.cube(bn, (-w * 0.5, 22.0 - h * 0.48, z0), (w, h, length), role="body")

    add_theropod_hind_legs(m, 5.0, 22.0, 14.2, 7.0, 0.6, 2.5, 3.6, 6.8, 2.6, 2.2, 3.8, 5.0, sickle=False)
    m.pack_uvs()

    male = Palette(
        dorsal=hex_rgb("#26444a"), primary=hex_rgb("#3e6a70"), secondary=hex_rgb("#e8b648"),
        belly=hex_rgb("#d6d8c8"), dark=hex_rgb("#142428"), horn=hex_rgb("#efe8d4"),
        accent=hex_rgb("#d44428"), eye_iris=hex_rgb("#f2b424"), pattern="theropod", seed=6001,
    )
    female = Palette(
        dorsal=hex_rgb("#305054"), primary=hex_rgb("#4c7a7e"), secondary=hex_rgb("#dec26c"),
        belly=hex_rgb("#dce0d0"), dark=hex_rgb("#1a2c30"), horn=hex_rgb("#f2ecda"),
        accent=hex_rgb("#c25838"), eye_iris=hex_rgb("#f0bc34"), pattern="theropod", seed=6002,
    )
    juvenile = Palette(
        dorsal=hex_rgb("#3c6064"), primary=hex_rgb("#5e8e92"), secondary=hex_rgb("#e8d084"),
        belly=hex_rgb("#e6e8dc"), dark=hex_rgb("#22383c"), horn=hex_rgb("#f5f0e2"),
        accent=hex_rgb("#d86e46"), eye_iris=hex_rgb("#f4c444"), pattern="theropod", seed=6003,
    )
    desert = Palette(
        dorsal=hex_rgb("#7c3422"), primary=hex_rgb("#ae5234"), secondary=hex_rgb("#ecc468"),
        belly=hex_rgb("#ebd8b8"), dark=hex_rgb("#3c160e"), horn=hex_rgb("#f2ead6"),
        accent=hex_rgb("#f09a24"), eye_iris=hex_rgb("#f5c228"), pattern="theropod", seed=6004,
    )
    return m, {
        "male": male, "female": female,
        "male_sleeping": Palette(**{**male.__dict__, "is_sleeping": True}),
        "female_sleeping": Palette(**{**female.__dict__, "is_sleeping": True}),
        "juvenile": juvenile, "skeleton": make_skeleton_palette(6005), "desert_red": desert,
    }


def build_metriacanthosaurus() -> Tuple[ModelBuilder, Dict[str, Palette]]:
    """66 sculpted cubes, 256x256. "Moderately-Spined Lizard": instantly distinguished from other
    theropods by its ELEVATED HIGH-SPINED DORSAL RIDGE SAIL along chest -> body -> tail_1,
    twin brow ridges, bold emerald-olive & golden-ochre tiger stripes!"""
    m = ModelBuilder("metriacanthosaurus", 256, 256, visible_w=5.8, visible_h=3.2)
    m.bone("root", None, (0, 0, 0))
    m.bone("body", "root", (0, 24.2, 2.5))
    m.bone("chest", "body", (0, 23.7, -1.5), rotation=(4, 0, 0))
    m.bone("neck_1", "chest", (0, 23.8, -7.5), rotation=(-22, 0, 0))
    m.bone("neck_2", "neck_1", (0, 23.8, -14.0), rotation=(-14, 0, 0))
    m.bone("head", "neck_2", (0, 23.8, -20.5), rotation=(34, 0, 0))
    m.bone("jaw", "head", (0, 21.0, -21.5), rotation=(2, 0, 0))
    m.bone("arm_right", "chest", (5.5, 21.2, -9.5), rotation=(24, 0, -8))
    m.bone("forearm_right", "arm_right", (5.5, 15.2, -9.5), rotation=(-42, 0, 0))
    m.bone("arm_left", "chest", (-5.5, 21.2, -9.5), rotation=(24, 0, 8))
    m.bone("forearm_left", "arm_left", (-5.5, 15.2, -9.5), rotation=(-42, 0, 0))
    m.bone("tail_1", "body", (0, 24.7, 9.0), rotation=(-2, 0, 0))
    m.bone("tail_2", "tail_1", (0, 24.7, 20.0), rotation=(-1, 0, 0))
    m.bone("tail_3", "tail_2", (0, 24.7, 32.0))
    m.bone("tail_4", "tail_3", (0, 24.7, 44.0), rotation=(1, 0, 0))
    m.bone("hind_leg_right", "root", (6.0, 24.7, 3.0), rotation=(-22, 0, 0))
    m.bone("hind_shin_right", "hind_leg_right", (6.0, 16.2, 3.0), rotation=(48, 0, 0))
    m.bone("hind_ankle_right", "hind_shin_right", (6.0, 7.6, 3.0), rotation=(-38, 0, 0))
    m.bone("hind_foot_right", "hind_ankle_right", (6.0, 0.4, 3.0), rotation=(12, 0, 0))
    m.bone("hind_leg_left", "root", (-6.0, 24.7, 3.0), rotation=(-22, 0, 0))
    m.bone("hind_shin_left", "hind_leg_left", (-6.0, 16.2, 3.0), rotation=(48, 0, 0))
    m.bone("hind_ankle_left", "hind_shin_left", (-6.0, 7.6, 3.0), rotation=(-38, 0, 0))
    m.bone("hind_foot_left", "hind_ankle_left", (-6.0, 0.4, 3.0), rotation=(12, 0, 0))

    # High-spined athletic allosauroid body + SIGNATURE ELEVATED DORSAL RIDGE SAIL!
    m.cube("body", (-5.4, 17.0, -2.4), (10.8, 12.2, 12.6), role="body", tag="striped")
    m.cube("body", (-3.8, 28.6, -1.6), (7.6, 1.8, 11.0), role="body", tag="striped")
    m.cube("body", (-3.8, 15.6, -1.6), (7.6, 1.8, 10.8), role="belly")
    # High-spined Metriacanthosaurus dorsal crest sail (overlapped cleanly across chest -> body -> tail_1!)
    m.cube("body", (-1.1, 29.6, -3.4), (2.2, 5.4, 14.0), role="body", tag="sail", inflate=-0.16)

    m.cube("chest", (-5.0, 17.2, -11.4), (10.0, 11.4, 11.6), role="body", tag="striped")
    m.cube("chest", (-3.6, 28.0, -10.6), (7.2, 1.6, 10.2), role="body", tag="striped")
    m.cube("chest", (-3.6, 15.8, -10.6), (7.2, 1.6, 10.0), role="belly")
    m.cube("chest", (-1.05, 29.0, -10.4), (2.1, 4.6, 11.8), role="body", tag="sail", inflate=-0.16)

    # Seamless collinear 2-segment muscular neck (y=23.8)
    m.cube("neck_1", (-3.8, 20.0, -15.6), (7.6, 7.6, 9.6), role="body", tag="striped")
    m.cube("neck_2", (-3.1, 20.4, -22.0), (6.2, 6.8, 9.4), role="body", tag="striped")

    # Deep fierce predator skull with twin sculpted brow ridges!
    m.cube("head", (-3.6, 20.8, -28.6), (7.2, 6.4, 9.0), role="body", tag="eye_head")
    m.sym_cube("head", 3.1, 26.8, -27.2, 1.4, 1.8, 5.4, role="body", tag="crest", inflate=-0.16)
    m.cube("head", (-2.8, 21.2, -39.2), (5.6, 5.2, 11.2), role="body", tag="striped")
    for zt in (-38.0, -35.0, -32.0, -29.0):
        m.sym_cube("head", 2.3, 20.0, zt, 1.0, 1.8, 1.0, role="tooth", inflate=-0.28)
    m.cube("jaw", (-2.6, 19.0, -38.2), (5.2, 2.4, 17.4), role="belly")

    # Strong 3-clawed arms
    for side, a_bn, fa_bn in ((1, "arm_right", "forearm_right"), (-1, "arm_left", "forearm_left")):
        cx = side * 5.5
        m.cube(a_bn, (cx - 1.3, 14.8, -10.8), (2.6, 7.4, 2.8), role="body")
        m.cube(fa_bn, (cx - 1.1, 7.2, -10.6), (2.2, 8.6, 2.4), role="body")
        for x_off in (-0.65, 0.0, 0.65):
            m.cube(fa_bn, (cx + x_off - 0.5, 4.4, -11.0), (1.0, 3.0, 1.2), role="claw", inflate=-0.26)

    # Tiger-striped counterbalance tail + tapering sail continuation on tail_1!
    for bn, z0, length, w, h, has_sail in (
        ("tail_1",  8.2, 13.4, 8.2, 8.2, True),
        ("tail_2", 19.2, 14.4, 5.8, 5.8, False),
        ("tail_3", 31.2, 14.4, 4.0, 4.0, False),
        ("tail_4", 43.2, 15.2, 2.4, 2.4, False),
    ):
        m.cube(bn, (-w * 0.5, 24.7 - h * 0.48, z0), (w, h, length), role="body", tag="striped")
        if has_sail:
            m.cube(bn, (-1.0, 28.4, z0 + 0.6), (2.0, 3.2, 10.6), role="body", tag="sail", inflate=-0.18)

    add_theropod_hind_legs(m, 6.0, 24.7, 16.2, 7.6, 0.4, 3.0, 4.4, 7.8, 3.2, 2.6, 4.4, 5.8, sickle=False)
    m.pack_uvs()

    male = Palette(
        dorsal=hex_rgb("#38562e"), primary=hex_rgb("#5e843e"), secondary=hex_rgb("#d6b448"),
        belly=hex_rgb("#e0dab8"), dark=hex_rgb("#1c2b16"), horn=hex_rgb("#efe6d0"),
        accent=hex_rgb("#d48a28"), eye_iris=hex_rgb("#f0a420"), pattern="theropod", seed=6101,
    )
    female = Palette(
        dorsal=hex_rgb("#46643a"), primary=hex_rgb("#6e944e"), secondary=hex_rgb("#dec262"),
        belly=hex_rgb("#e6e0c4"), dark=hex_rgb("#24341e"), horn=hex_rgb("#f2ebd6"),
        accent=hex_rgb("#c88836"), eye_iris=hex_rgb("#f0b030"), pattern="theropod", seed=6102,
    )
    juvenile = Palette(
        dorsal=hex_rgb("#547448"), primary=hex_rgb("#82a860"), secondary=hex_rgb("#e8d07c"),
        belly=hex_rgb("#eee8d0"), dark=hex_rgb("#2e4026"), horn=hex_rgb("#f5efe0"),
        accent=hex_rgb("#d89a48"), eye_iris=hex_rgb("#f4bc40"), pattern="theropod", seed=6103,
    )
    emerald = Palette(
        dorsal=hex_rgb("#1d5440"), primary=hex_rgb("#348a62"), secondary=hex_rgb("#a8e458"),
        belly=hex_rgb("#dcf0d2"), dark=hex_rgb("#0e2a20"), horn=hex_rgb("#f0ece0"),
        accent=hex_rgb("#78d444"), eye_iris=hex_rgb("#f5c228"), pattern="theropod", seed=6104,
    )
    return m, {
        "male": male, "female": female,
        "male_sleeping": Palette(**{**male.__dict__, "is_sleeping": True}),
        "female_sleeping": Palette(**{**female.__dict__, "is_sleeping": True}),
        "juvenile": juvenile, "skeleton": make_skeleton_palette(6105), "emerald_ridge": emerald,
    }


def build_megalosaurus() -> Tuple[ModelBuilder, Dict[str, Palette]]:
    """64 sculpted cubes, 256x256. The First Dinosaur Ever Named: heavy, stocky, deep-chested
    British Jurassic apex powerhouse with a broad heavy bone-crushing skull, rugged brows,
    robust muscular 3-clawed arms, and warm russet-umber mottled hide!"""
    m = ModelBuilder("megalosaurus", 256, 256, visible_w=6.0, visible_h=3.2)
    m.bone("root", None, (0, 0, 0))
    m.bone("body", "root", (0, 24.7, 3.0))
    m.bone("chest", "body", (0, 24.7, -2.0), rotation=(4, 0, 0))
    m.bone("neck_1", "chest", (0, 24.8, -7.5), rotation=(-20, 0, 0))
    m.bone("neck_2", "neck_1", (0, 24.8, -14.5), rotation=(-14, 0, 0))
    m.bone("head", "neck_2", (0, 24.8, -21.0), rotation=(32, 0, 0))
    m.bone("jaw", "head", (0, 21.4, -22.0), rotation=(2, 0, 0))
    m.bone("arm_right", "chest", (6.0, 21.7, -10.5), rotation=(24, 0, -8))
    m.bone("forearm_right", "arm_right", (6.0, 15.7, -10.5), rotation=(-42, 0, 0))
    m.bone("arm_left", "chest", (-6.0, 21.7, -10.5), rotation=(24, 0, 8))
    m.bone("forearm_left", "arm_left", (-6.0, 15.7, -10.5), rotation=(-42, 0, 0))
    m.bone("tail_1", "body", (0, 25.2, 10.0), rotation=(-2, 0, 0))
    m.bone("tail_2", "tail_1", (0, 25.2, 21.0), rotation=(-1, 0, 0))
    m.bone("tail_3", "tail_2", (0, 25.2, 33.0))
    m.bone("tail_4", "tail_3", (0, 25.2, 46.0), rotation=(1, 0, 0))
    m.bone("hind_leg_right", "root", (6.5, 25.2, 3.0), rotation=(-22, 0, 0))
    m.bone("hind_shin_right", "hind_leg_right", (6.5, 16.1, 3.0), rotation=(48, 0, 0))
    m.bone("hind_ankle_right", "hind_shin_right", (6.5, 7.5, 3.0), rotation=(-38, 0, 0))
    m.bone("hind_foot_right", "hind_ankle_right", (6.5, 0.3, 3.0), rotation=(12, 0, 0))
    m.bone("hind_leg_left", "root", (-6.5, 25.2, 3.0), rotation=(-22, 0, 0))
    m.bone("hind_shin_left", "hind_leg_left", (-6.5, 16.1, 3.0), rotation=(48, 0, 0))
    m.bone("hind_ankle_left", "hind_shin_left", (-6.5, 7.5, 3.0), rotation=(-38, 0, 0))
    m.bone("hind_foot_left", "hind_ankle_left", (-6.5, 0.3, 3.0), rotation=(12, 0, 0))

    # Heavy stocky barrel-chested British megalosaur torso (visibly bulkier than Metriacanthosaurus/Monolophosaurus!)
    m.cube("body", (-6.2, 16.4, -3.2), (12.4, 14.4, 14.6), role="body", tag="mottled")
    m.cube("body", (-4.4, 30.2, -2.2), (8.8, 2.2, 12.6), role="body", tag="mottled")
    m.cube("body", (-4.6, 14.8, -2.2), (9.2, 2.0, 12.4), role="belly")

    m.cube("chest", (-5.8, 16.6, -12.4), (11.6, 13.8, 13.0), role="body", tag="mottled")
    m.cube("chest", (-4.2, 29.8, -11.4), (8.4, 2.0, 11.4), role="body", tag="mottled")
    m.cube("chest", (-4.4, 15.0, -11.4), (8.8, 2.0, 11.2), role="belly")

    # Thick heavy muscular neck (collinear y=24.8)
    m.cube("neck_1", (-4.4, 20.6, -16.2), (8.8, 8.8, 10.4), role="body", tag="mottled")
    m.cube("neck_2", (-3.6, 21.0, -22.6), (7.2, 7.8, 10.0), role="body", tag="mottled")

    # Broad heavy deep-jawed Megalosaurus apex skull + rugged brow bosses!
    m.cube("head", (-4.4, 21.2, -30.2), (8.8, 8.0, 10.4), role="body", tag="eye_head")
    m.cube("head", (-3.2, 28.6, -29.2), (6.4, 1.5, 8.8), role="body", tag="mottled")
    m.sym_cube("head", 3.8, 28.2, -28.0, 1.6, 1.8, 4.8, role="body", tag="mottled")
    m.cube("head", (-3.4, 21.8, -41.4), (6.8, 6.2, 12.0), role="body", tag="mottled")  # deep heavy snout!
    for zt in (-40.2, -37.0, -33.8, -30.6):
        m.sym_cube("head", 2.8, 20.4, zt, 1.1, 2.0, 1.1, role="tooth", inflate=-0.26)
    m.cube("jaw", (-3.2, 19.2, -40.4), (6.4, 2.8, 19.2), role="belly")

    # Sturdy powerful 3-clawed megalosaur forelimbs!
    for side, a_bn, fa_bn in ((1, "arm_right", "forearm_right"), (-1, "arm_left", "forearm_left")):
        cx = side * 6.0
        m.cube(a_bn, (cx - 1.6, 14.8, -12.0), (3.2, 8.2, 3.4), role="body", tag="mottled")
        m.cube(fa_bn, (cx - 1.3, 6.6, -11.8), (2.6, 9.6, 2.8), role="body", tag="mottled")
        for x_off in (-0.75, 0.0, 0.75):
            m.cube(fa_bn, (cx + x_off - 0.5, 3.6, -12.2), (1.1, 3.4, 1.3), role="claw", inflate=-0.24)

    for bn, z0, length, w, h in (
        ("tail_1",  9.2, 13.6, 9.4, 9.4),
        ("tail_2", 20.2, 14.6, 6.8, 6.8),
        ("tail_3", 32.2, 15.6, 4.6, 4.6),
        ("tail_4", 45.2, 15.6, 2.6, 2.6),
    ):
        m.cube(bn, (-w * 0.5, 25.2 - h * 0.48, z0), (w, h, length), role="body", tag="mottled")

    add_theropod_hind_legs(m, 6.5, 25.2, 16.1, 7.5, 0.3, 3.0, 5.2, 8.8, 3.8, 3.0, 5.0, 6.6, sickle=False)
    m.pack_uvs()

    male = Palette(
        dorsal=hex_rgb("#482a1e"), primary=hex_rgb("#744630"), secondary=hex_rgb("#b27e54"),
        belly=hex_rgb("#d8ccb2"), dark=hex_rgb("#24140e"), horn=hex_rgb("#efe6d0"),
        accent=hex_rgb("#9e5c36"), eye_iris=hex_rgb("#e89a22"), pattern="theropod", seed=6201,
    )
    female = Palette(
        dorsal=hex_rgb("#563628"), primary=hex_rgb("#84543c"), secondary=hex_rgb("#c08c64"),
        belly=hex_rgb("#e0d6be"), dark=hex_rgb("#2c1a12"), horn=hex_rgb("#f2ebd6"),
        accent=hex_rgb("#ac6c44"), eye_iris=hex_rgb("#eda430"), pattern="theropod", seed=6202,
    )
    juvenile = Palette(
        dorsal=hex_rgb("#664434"), primary=hex_rgb("#96664c"), secondary=hex_rgb("#ce9c74"),
        belly=hex_rgb("#e8e0ca"), dark=hex_rgb("#382218"), horn=hex_rgb("#f5efe0"),
        accent=hex_rgb("#bc7e54"), eye_iris=hex_rgb("#f2b040"), pattern="theropod", seed=6203,
    )
    ironwood = Palette(
        dorsal=hex_rgb("#2c2a2e"), primary=hex_rgb("#48444a"), secondary=hex_rgb("#8e7860"),
        belly=hex_rgb("#c4beb4"), dark=hex_rgb("#161418"), horn=hex_rgb("#ece4d2"),
        accent=hex_rgb("#b06834"), eye_iris=hex_rgb("#f29c1c"), pattern="theropod", seed=6204,
    )
    return m, {
        "male": male, "female": female,
        "male_sleeping": Palette(**{**male.__dict__, "is_sleeping": True}),
        "female_sleeping": Palette(**{**female.__dict__, "is_sleeping": True}),
        "juvenile": juvenile, "skeleton": make_skeleton_palette(6205), "ironwood": ironwood,
    }


def build_pyroraptor() -> Tuple[ModelBuilder, Dict[str, Palette]]:
    """66 sculpted cubes, 256x256. "Fire Thief" Feathered Dromaeosaur:
    sleek agile scarlet-crimson & ember-orange feathered raptor with swept flame head crest,
    layered wing-arm plumage, broad diamond feathered tail fan & razor sickle killer claws!"""
    m = ModelBuilder("pyroraptor", 256, 256, visible_w=4.0, visible_h=2.0)
    m.bone("root", None, (0, 0, 0))
    m.bone("body", "root", (0, 16.4, 1.5))
    m.bone("chest", "body", (0, 16.4, -1.0), rotation=(4, 0, 0))
    m.bone("neck_1", "chest", (0, 16.4, -5.0), rotation=(-24, 0, 0))
    m.bone("neck_2", "neck_1", (0, 16.4, -9.5), rotation=(-16, 0, 0))
    m.bone("head", "neck_2", (0, 16.4, -14.0), rotation=(36, 0, 0))
    m.bone("jaw", "head", (0, 14.4, -15.0), rotation=(2, 0, 0))
    m.bone("arm_right", "chest", (3.5, 15.9, -6.5), rotation=(30, 0, -8))
    m.bone("forearm_right", "arm_right", (3.5, 11.9, -6.5), rotation=(-44, 0, 0))
    m.bone("arm_left", "chest", (-3.5, 15.9, -6.5), rotation=(30, 0, 8))
    m.bone("forearm_left", "arm_left", (-3.5, 11.9, -6.5), rotation=(-44, 0, 0))
    m.bone("tail_1", "body", (0, 16.9, 5.0), rotation=(-2, 0, 0))
    m.bone("tail_2", "tail_1", (0, 16.9, 12.0), rotation=(-1, 0, 0))
    m.bone("tail_3", "tail_2", (0, 16.9, 20.0))
    m.bone("tail_4", "tail_3", (0, 16.9, 29.0), rotation=(1, 0, 0))
    m.bone("hind_leg_right", "root", (3.5, 16.4, 2.0), rotation=(-22, 0, 0))
    m.bone("hind_shin_right", "hind_leg_right", (3.5, 10.5, 2.0), rotation=(48, 0, 0))
    m.bone("hind_ankle_right", "hind_shin_right", (3.5, 4.7, 2.0), rotation=(-38, 0, 0))
    m.bone("hind_foot_right", "hind_ankle_right", (3.5, -0.1, 2.0), rotation=(12, 0, 0))
    m.bone("sickle_base_right", "hind_foot_right", (2.5, 0.4, 0.4), rotation=(-44, 0, 0))
    m.bone("sickle_tip_right", "sickle_base_right", (2.5, 1.9, -2.1), rotation=(46, 0, 0))
    m.bone("hind_leg_left", "root", (-3.5, 16.4, 2.0), rotation=(-22, 0, 0))
    m.bone("hind_shin_left", "hind_leg_left", (-3.5, 10.5, 2.0), rotation=(48, 0, 0))
    m.bone("hind_ankle_left", "hind_shin_left", (-3.5, 4.7, 2.0), rotation=(-38, 0, 0))
    m.bone("hind_foot_left", "hind_ankle_left", (-3.5, -0.1, 2.0), rotation=(12, 0, 0))
    m.bone("sickle_base_left", "hind_foot_left", (-2.5, 0.4, 0.4), rotation=(-44, 0, 0))
    m.bone("sickle_tip_left", "sickle_base_left", (-2.5, 1.9, -2.1), rotation=(46, 0, 0))

    # Sleek feathered aerodynamic dromaeosaur torso!
    m.cube("body", (-3.1, 12.6, -2.0), (6.2, 7.2, 8.2), role="body")
    m.cube("body", (-2.2, 19.4, -1.2), (4.4, 1.2, 7.0), role="body")
    m.cube("chest", (-3.2, 12.6, -8.2), (6.4, 7.0, 8.0), role="body")
    m.cube("chest", (-2.3, 19.2, -7.4), (4.6, 1.2, 6.8), role="body")

    # Seamless feathered 2-segment neck (y=16.4)
    m.cube("neck_1", (-2.1, 14.2, -10.8), (4.2, 4.4, 6.8), role="body")
    m.cube("neck_2", (-1.7, 14.4, -15.2), (3.4, 4.0, 6.6), role="body")

    # Sharp hawk-like feathered skull + swept flame head crest plumes!
    m.cube("head", (-2.1, 14.6, -19.2), (4.2, 3.8, 5.8), role="body", tag="eye_head")
    m.cube("head", (-1.5, 15.0, -24.8), (3.0, 2.8, 6.2), role="body")
    # Swept layered scarlet-gold head plume feathers!
    m.cube("head", (-1.1, 17.8, -18.0), (2.2, 2.4, 5.6), role="body", tag="crest", inflate=-0.18,
           pivot=(0, 18.0, -16.8), rotation=(-26, 0, 0))
    m.cube("head", (-0.8, 17.4, -14.2), (1.6, 2.2, 5.2), role="body", tag="crest", inflate=-0.22,
           pivot=(0, 17.6, -14.0), rotation=(-34, 0, 0))
    for zt in (-24.0, -21.8, -19.6):
        m.sym_cube("head", 1.2, 14.2, zt, 1.0, 1.2, 1.0, role="tooth", inflate=-0.34)
    m.cube("jaw", (-1.4, 13.4, -24.2), (2.8, 1.5, 10.2), role="belly")

    # Feathered raptorial wing-arms + 3 sharp grasping talons!
    for side, a_bn, fa_bn in ((1, "arm_right", "forearm_right"), (-1, "arm_left", "forearm_left")):
        cx = side * 3.5
        m.cube(a_bn, (cx - 0.9, 11.4, -7.4), (1.8, 5.0, 2.0), role="body")
        m.cube(fa_bn, (cx - 0.8, 5.6, -7.2), (1.6, 6.8, 1.8), role="body")
        # Lush layered wing plumage trailing cleanly behind forearm!
        m.cube(fa_bn, (cx - 0.55, 6.2, -5.8), (1.1, 6.0, 5.4), role="body", tag="feather_fan", inflate=-0.20)
        for x_off in (-0.45, 0.0, 0.45):
            m.cube(fa_bn, (cx + x_off - 0.5, 3.6, -7.6), (1.0, 2.2, 1.1), role="claw", inflate=-0.32)

    # Rigid feathered predator tail + BROAD DIAMOND FEATHERED TAIL FAN!
    m.cube("tail_1", (-2.2, 15.0,  4.2), (4.4, 4.0,  8.8), role="body")
    m.cube("tail_2", (-1.5, 15.5, 11.2), (3.0, 3.0,  9.8), role="body")
    m.cube("tail_3", (-1.0, 15.9, 19.2), (2.0, 2.0, 10.8), role="body")
    m.cube("tail_3", (-2.6, 16.3, 21.5), (5.2, 1.2,  8.2), role="body", tag="feather_fan", inflate=-0.20)
    m.cube("tail_4", (-0.8, 16.1, 28.2), (1.6, 1.6, 11.5), role="body")
    m.cube("tail_4", (-3.8, 16.3, 28.8), (7.6, 1.2, 11.2), role="body", tag="feather_fan", inflate=-0.20)
    m.cube("tail_4", (-2.4, 16.3, 39.2), (4.8, 1.1,  4.2), role="body", tag="feather_fan", inflate=-0.24)

    add_theropod_hind_legs(
        m, 3.5, 16.4, 10.5, 4.7, -0.1, 2.0, 2.8, 4.8, 2.0, 1.6, 2.8, 3.8,
        sickle=True, sx=2.5, sb_y=0.4, sb_z=0.4, st_y=1.9, st_z=-2.1,
    )
    m.pack_uvs()

    male = Palette(
        dorsal=hex_rgb("#881e18"), primary=hex_rgb("#c43422"), secondary=hex_rgb("#f0882e"),
        belly=hex_rgb("#ebd8b8"), dark=hex_rgb("#261210"), horn=hex_rgb("#f0e8d4"),
        accent=hex_rgb("#f4b632"), eye_iris=hex_rgb("#f5c224"), pattern="raptor_plumage", seed=6301,
    )
    female = Palette(
        dorsal=hex_rgb("#7c2820"), primary=hex_rgb("#ae4230"), secondary=hex_rgb("#e09448"),
        belly=hex_rgb("#ece0c8"), dark=hex_rgb("#2e1814"), horn=hex_rgb("#f2ecda"),
        accent=hex_rgb("#e6b24c"), eye_iris=hex_rgb("#f2ba34"), pattern="raptor_plumage", seed=6302,
    )
    juvenile = Palette(
        dorsal=hex_rgb("#96382c"), primary=hex_rgb("#cc563e"), secondary=hex_rgb("#eea85c"),
        belly=hex_rgb("#f2e8d4"), dark=hex_rgb("#3a1e18"), horn=hex_rgb("#f5f0e2"),
        accent=hex_rgb("#f0c25e"), eye_iris=hex_rgb("#f5c444"), pattern="raptor_plumage", seed=6303,
    )
    phoenix = Palette(
        dorsal=hex_rgb("#26242a"), primary=hex_rgb("#423e48"), secondary=hex_rgb("#f28822"),
        belly=hex_rgb("#78727c"), dark=hex_rgb("#121014"), horn=hex_rgb("#f2e4c4"),
        accent=hex_rgb("#ffc428"), eye_iris=hex_rgb("#ffae18"), pattern="raptor_plumage", seed=6304,
    )
    return m, {
        "male": male, "female": female,
        "male_sleeping": Palette(**{**male.__dict__, "is_sleeping": True}),
        "female_sleeping": Palette(**{**female.__dict__, "is_sleeping": True}),
        "juvenile": juvenile, "skeleton": make_skeleton_palette(6305), "ash_phoenix": phoenix,
    }


def build_spinoraptor() -> Tuple[ModelBuilder, Dict[str, Palette]]:
    """76 sculpted cubes, 256x256. Iconic Spinosaurus x Velociraptor Hybrid:
    elongated narrow crocodile-like snapping snout + nasal crest, DRAMATIC tall fan-shaped
    Spinosaurus dorsal sail across chest -> body -> tail_1, long grasping 3-clawed arms,
    huge sickle killer claws, deep paddle-crested tail!"""
    m = ModelBuilder("spinoraptor", 256, 256, visible_w=4.6, visible_h=2.8)
    m.bone("root", None, (0, 0, 0))
    m.bone("body", "root", (0, 16.6, 2.0))
    m.bone("chest", "body", (0, 16.6, -1.0), rotation=(6, 0, 0))
    m.bone("neck_base", "chest", (0, 17.0, -5.5), rotation=(-28, 0, 0))
    m.bone("neck_upper", "neck_base", (0, 17.0, -10.5), rotation=(-18, 0, 0))
    m.bone("head", "neck_upper", (0, 17.0, -15.5), rotation=(44, 0, 0))
    m.bone("jaw", "head", (0, 15.0, -16.5), rotation=(-4, 0, 0))
    m.bone("arm_right", "chest", (4.0, 15.6, -7.0), rotation=(32, 0, -8))
    m.bone("forearm_right", "arm_right", (4.0, 11.6, -7.0), rotation=(-44, 0, 0))
    m.bone("hand_right", "forearm_right", (4.0, 6.6, -7.0), rotation=(-22, 0, 0))
    m.bone("arm_left", "chest", (-4.0, 15.6, -7.0), rotation=(32, 0, 8))
    m.bone("forearm_left", "arm_left", (-4.0, 11.6, -7.0), rotation=(-44, 0, 0))
    m.bone("hand_left", "forearm_left", (-4.0, 6.6, -7.0), rotation=(-22, 0, 0))
    m.bone("tail_1", "body", (0, 17.6, 6.0), rotation=(-2, 0, 0))
    m.bone("tail_2", "tail_1", (0, 17.6, 13.0), rotation=(-1, 0, 0))
    m.bone("tail_3", "tail_2", (0, 17.6, 22.0))
    m.bone("tail_4", "tail_3", (0, 17.6, 31.0), rotation=(1, 0, 0))
    m.bone("hind_leg_right", "root", (4.0, 17.1, 2.0), rotation=(-24, 0, 0))
    m.bone("hind_shin_right", "hind_leg_right", (4.0, 11.6, 2.0), rotation=(52, 0, 0))
    m.bone("hind_ankle_right", "hind_shin_right", (4.0, 5.6, 2.0), rotation=(-42, 0, 0))
    m.bone("hind_foot_right", "hind_ankle_right", (4.0, -0.4, 2.0), rotation=(14, 0, 0))
    m.bone("sickle_base_right", "hind_foot_right", (2.8, -0.2, -0.7), rotation=(-42, 0, 0))
    m.bone("sickle_tip_right", "sickle_base_right", (2.8, 1.5, -2.2), rotation=(42, 0, 0))
    m.bone("hind_leg_left", "root", (-4.0, 17.1, 2.0), rotation=(-24, 0, 0))
    m.bone("hind_shin_left", "hind_leg_left", (-4.0, 11.6, 2.0), rotation=(52, 0, 0))
    m.bone("hind_ankle_left", "hind_shin_left", (-4.0, 5.6, 2.0), rotation=(-42, 0, 0))
    m.bone("hind_foot_left", "hind_ankle_left", (-4.0, -0.4, 2.0), rotation=(14, 0, 0))
    m.bone("sickle_base_left", "hind_foot_left", (-2.8, -0.2, -0.7), rotation=(-42, 0, 0))
    m.bone("sickle_tip_left", "sickle_base_left", (-2.8, 1.5, -2.2), rotation=(42, 0, 0))

    # Lean agile hybrid body + DRAMATIC MULTI-TIERED SPINOSAURUS FAN SAIL!
    m.cube("body", (-3.5, 12.6, -2.2), (7.0, 8.2, 9.4), role="body")
    m.cube("body", (-2.4, 20.2, -1.4), (4.8, 1.4, 8.0), role="body")
    # Tall sculpted rounded Spinosaurus sail on body (overlapped cleanly into chest & tail_1!)
    m.cube("body", (-0.8, 20.8, -3.6), (1.6, 9.8, 11.2), role="body", tag="sail", inflate=-0.20)
    m.cube("body", (-0.7, 29.8, -2.0), (1.4, 2.2, 7.6), role="body", tag="sail", inflate=-0.24)

    m.cube("chest", (-3.3, 12.6, -9.2), (6.6, 8.0, 9.2), role="body")
    m.cube("chest", (-2.3, 20.0, -8.4), (4.6, 1.4, 7.8), role="body")
    # Sloped front half of sail on chest overlapping smoothly into body sail!
    m.cube("chest", (-0.75, 20.6, -8.0), (1.5, 8.2, 9.4), role="body", tag="sail", inflate=-0.20)
    m.cube("chest", (-0.7, 20.4, -9.8), (1.4, 4.6, 2.6), role="body", tag="sail", inflate=-0.22)

    # Seamless sinuous predator neck (y=17.0)
    m.cube("neck_base", (-2.2, 14.8, -11.6), (4.4, 4.8, 7.4), role="body")
    m.cube("neck_upper", (-1.8, 15.0, -16.8), (3.6, 4.2, 7.2), role="body")

    # Iconic ELONGATED NARROW CROCODILIAN SPINOSAURUS-RAPTOR SKULL + NASAL CREST + NEEDLE FANGS!
    m.cube("head", (-2.3, 15.2, -21.2), (4.6, 4.2, 6.8), role="body", tag="eye_head")
    m.cube("head", (-1.5, 15.6, -30.6), (3.0, 2.8, 10.2), role="body")              # long narrow fish-snapping snout!
    m.cube("head", (-1.7, 15.6, -32.2), (3.4, 2.6, 2.4), role="body")               # terminal Spinosaurus rosette tip!
    # Swept Spinosaurus nasal display crest!
    m.cube("head", (-0.7, 18.2, -25.2), (1.4, 2.6, 5.2), role="body", tag="crest", inflate=-0.22,
           pivot=(0, 18.4, -22.6), rotation=(-14, 0, 0))
    for zt in (-31.4, -28.8, -26.2, -23.6, -21.2):
        m.sym_cube("head", 1.3, 14.6, zt, 1.0, 1.4, 1.0, role="tooth", inflate=-0.34)
    m.cube("jaw", (-1.4, 13.8, -31.0), (2.8, 1.6, 15.4), role="belly")

    # Long grasping 3-clawed arms!
    for side, a_bn, fa_bn, h_bn in (
        (1, "arm_right", "forearm_right", "hand_right"),
        (-1, "arm_left", "forearm_left", "hand_left"),
    ):
        cx = side * 4.0
        m.cube(a_bn, (cx - 1.0, 11.2, -8.0), (2.0, 5.2, 2.2), role="body")
        m.cube(fa_bn, (cx - 0.85, 6.2, -7.8), (1.7, 6.0, 1.9), role="body")
        m.cube(h_bn, (cx - 0.9, 3.8, -7.9), (1.8, 3.0, 2.0), role="body")
        for x_off in (-0.5, 0.0, 0.5):
            m.cube(h_bn, (cx + x_off - 0.5, 1.4, -8.4), (1.0, 2.8, 1.1), role="claw", inflate=-0.30)

    # Deep swimming Spinosaurus-paddle tail with tapering rear sail!
    for bn, z0, length, w, h, fh in (
        ("tail_1",  5.2,  9.2, 4.8, 5.2, 5.8),
        ("tail_2", 12.2, 11.2, 3.4, 4.0, 4.0),
        ("tail_3", 21.2, 11.2, 2.2, 3.0, 3.4),
        ("tail_4", 30.2, 12.6, 1.5, 2.2, 3.0),
    ):
        m.cube(bn, (-w * 0.5, 17.6 - h * 0.48, z0), (w, h, length), role="body")
        m.cube(bn, (-0.7, 17.6 + h * 0.36, z0 + 0.4), (1.4, fh, length - 0.8), role="body", tag="sail", inflate=-0.22)

    add_theropod_hind_legs(
        m, 4.0, 17.1, 11.6, 5.6, -0.4, 2.0, 3.2, 5.2, 2.2, 1.8, 3.2, 4.4,
        sickle=True, sx=2.8, sb_y=-0.2, sb_z=-0.7, st_y=1.5, st_z=-2.2,
    )
    m.pack_uvs()

    male = Palette(
        dorsal=hex_rgb("#1c3e44"), primary=hex_rgb("#2e626a"), secondary=hex_rgb("#f0b844"),
        belly=hex_rgb("#d4ded8"), dark=hex_rgb("#0e1e22"), horn=hex_rgb("#f0e8d4"),
        accent=hex_rgb("#d63a28"), eye_iris=hex_rgb("#f5b624"), pattern="spinoraptor", seed=6401,
    )
    female = Palette(
        dorsal=hex_rgb("#264c52"), primary=hex_rgb("#3e747c"), secondary=hex_rgb("#e6c064"),
        belly=hex_rgb("#dce4de"), dark=hex_rgb("#14262a"), horn=hex_rgb("#f2ecda"),
        accent=hex_rgb("#c44c38"), eye_iris=hex_rgb("#f2be34"), pattern="spinoraptor", seed=6402,
    )
    juvenile = Palette(
        dorsal=hex_rgb("#325c62"), primary=hex_rgb("#508890"), secondary=hex_rgb("#eed080"),
        belly=hex_rgb("#e6ece8"), dark=hex_rgb("#1c3236"), horn=hex_rgb("#f5f0e2"),
        accent=hex_rgb("#dc6448"), eye_iris=hex_rgb("#f5c644"), pattern="spinoraptor", seed=6403,
    )
    venom = Palette(
        dorsal=hex_rgb("#161c20"), primary=hex_rgb("#263238"), secondary=hex_rgb("#b8ff38"),
        belly=hex_rgb("#889892"), dark=hex_rgb("#0a0e10"), horn=hex_rgb("#e4f2d8"),
        accent=hex_rgb("#38e468"), eye_iris=hex_rgb("#88ff24"), pattern="spinoraptor", seed=6404,
    )
    return m, {
        "male": male, "female": female,
        "male_sleeping": Palette(**{**male.__dict__, "is_sleeping": True}),
        "female_sleeping": Palette(**{**female.__dict__, "is_sleeping": True}),
        "juvenile": juvenile, "skeleton": make_skeleton_palette(6405), "venom": venom,
    }


def build_carnoraptor() -> Tuple[ModelBuilder, Dict[str, Palette]]:
    """76 sculpted cubes, 256x256. Iconic Carnotaurus x Velociraptor Hybrid:
    deep ferocious bull-snouted Carnotaurus head crowned with TWIN DRAMATIC CURVED BULL HORNS,
    double rows of obsidian osteoderm armor spikes along back/neck, feathered arms + wide tail plume,
    and razor sickle killer claws!"""
    m = ModelBuilder("carnoraptor", 256, 256, visible_w=5.0, visible_h=2.8)
    m.bone("root", None, (0, 0, 0))
    m.bone("body", "root", (0, 21.5, 2.0))
    m.bone("chest", "body", (0, 21.5, -1.0), rotation=(4, 0, 0))
    m.bone("neck_1", "chest", (0, 21.6, -7.0), rotation=(-22, 0, 0))
    m.bone("neck_2", "neck_1", (0, 21.6, -13.5), rotation=(-14, 0, 0))
    m.bone("head", "neck_2", (0, 21.6, -20.0), rotation=(32, 0, 0))
    m.bone("jaw", "head", (0, 19.0, -21.0), rotation=(2, 0, 0))
    m.bone("arm_right", "chest", (5.0, 21.0, -9.0), rotation=(28, 0, -8))
    m.bone("forearm_right", "arm_right", (5.0, 16.0, -9.0), rotation=(-44, 0, 0))
    m.bone("arm_left", "chest", (-5.0, 21.0, -9.0), rotation=(28, 0, 8))
    m.bone("forearm_left", "arm_left", (-5.0, 16.0, -9.0), rotation=(-44, 0, 0))
    m.bone("tail_1", "body", (0, 22.5, 7.0), rotation=(-2, 0, 0))
    m.bone("tail_2", "tail_1", (0, 22.5, 17.0), rotation=(-1, 0, 0))
    m.bone("tail_3", "tail_2", (0, 22.5, 28.0))
    m.bone("tail_4", "tail_3", (0, 22.5, 40.0), rotation=(1, 0, 0))
    m.bone("hind_leg_right", "root", (5.0, 22.0, 2.5), rotation=(-22, 0, 0))
    m.bone("hind_shin_right", "hind_leg_right", (5.0, 14.2, 2.5), rotation=(48, 0, 0))
    m.bone("hind_ankle_right", "hind_shin_right", (5.0, 7.0, 2.5), rotation=(-38, 0, 0))
    m.bone("hind_foot_right", "hind_ankle_right", (5.0, 0.6, 2.5), rotation=(12, 0, 0))
    m.bone("sickle_base_right", "hind_foot_right", (3.5, 1.1, 0.5), rotation=(-44, 0, 0))
    m.bone("sickle_tip_right", "sickle_base_right", (3.5, 2.6, -3.0), rotation=(46, 0, 0))
    m.bone("hind_leg_left", "root", (-5.0, 22.0, 2.5), rotation=(-22, 0, 0))
    m.bone("hind_shin_left", "hind_leg_left", (-5.0, 14.2, 2.5), rotation=(48, 0, 0))
    m.bone("hind_ankle_left", "hind_shin_left", (-5.0, 7.0, 2.5), rotation=(-38, 0, 0))
    m.bone("hind_foot_left", "hind_ankle_left", (-5.0, 0.6, 2.5), rotation=(12, 0, 0))
    m.bone("sickle_base_left", "hind_foot_left", (-3.5, 1.1, 0.5), rotation=(-44, 0, 0))
    m.bone("sickle_tip_left", "sickle_base_left", (-3.5, 2.6, -3.0), rotation=(46, 0, 0))

    # Armored muscular hunter body + twin rows of Carnotaurus osteoderm dorsal spikes!
    m.cube("body", (-4.6, 16.0, -2.2), (9.2, 10.6, 10.6), role="body")
    m.cube("body", (-3.4, 26.0, -1.4), (6.8, 1.6, 9.2), role="body")
    m.cube("body", (-3.4, 14.8, -1.4), (6.8, 1.5, 9.0), role="belly")
    for zs in (-0.8, 3.0, 6.4):
        m.sym_cube("body", 2.0, 27.0, zs, 1.4, 2.2, 2.2, role="body", tag="scute", inflate=-0.20, rotation=(-20, 0, -12))

    m.cube("chest", (-4.5, 16.0, -11.2), (9.0, 10.4, 11.4), role="body")
    m.cube("chest", (-3.3, 25.8, -10.4), (6.6, 1.6, 9.8), role="body")
    m.cube("chest", (-3.3, 14.8, -10.4), (6.6, 1.5, 9.6), role="belly")
    for zs in (-9.0, -5.0):
        m.sym_cube("chest", 2.0, 26.8, zs, 1.4, 2.2, 2.2, role="body", tag="scute", inflate=-0.20, rotation=(-22, 0, -12))

    # Seamless armored 2-segment neck (y=21.6)
    m.cube("neck_1", (-3.4, 18.4, -15.2), (6.8, 6.8, 9.4), role="body")
    m.cube("neck_2", (-2.8, 18.8, -21.4), (5.6, 6.0, 9.2), role="body")
    m.sym_cube("neck_1", 1.6, 24.8, -11.5, 1.2, 2.0, 1.8, role="body", tag="scute", inflate=-0.22, rotation=(-24, 0, -14))
    m.sym_cube("neck_2", 1.4, 24.4, -17.5, 1.2, 1.8, 1.8, role="body", tag="scute", inflate=-0.22, rotation=(-24, 0, -14))

    # Iconic DEEP BULL-SNOUTED CARNOTAURUS-RAPTOR SKULL + TWIN DRAMATIC CURVED BULL HORNS!
    m.cube("head", (-3.5, 18.8, -27.2), (7.0, 6.2, 8.2), role="body", tag="eye_head")
    m.cube("head", (-2.7, 19.2, -33.2), (5.4, 5.2, 6.8), role="body")               # deep blunt bull-predator snout!
    # TWIN signature curved Carnotaurus bull horns (2-segment fused sym chain!)
    add_sym_chain(m, "head", (3.2, 24.4, -24.4), [
        (2.0, 2.2, 4.4, (-18, 0, -42), "horn", 0.0, ""),
        (1.3, 1.5, 4.2, (-8,  0, -28), "horn", -0.18, "tip"),
    ], axis="y", overlap=1.1)
    for zt in (-32.2, -29.8, -27.4):
        m.sym_cube("head", 2.2, 18.0, zt, 1.0, 1.6, 1.0, role="tooth", inflate=-0.28)
    m.cube("jaw", (-2.5, 17.2, -32.4), (5.0, 2.2, 12.6), role="belly")

    # Feathered raptor arms + sharp claws!
    for side, a_bn, fa_bn in ((1, "arm_right", "forearm_right"), (-1, "arm_left", "forearm_left")):
        cx = side * 5.0
        m.cube(a_bn, (cx - 1.2, 15.4, -10.2), (2.4, 6.2, 2.6), role="body")
        m.cube(fa_bn, (cx - 1.0, 8.4, -10.0), (2.0, 8.2, 2.2), role="body")
        m.cube(fa_bn, (cx - 0.6, 9.2, -8.2), (1.2, 6.6, 5.6), role="body", tag="feather_fan", inflate=-0.20)
        for x_off in (-0.55, 0.0, 0.55):
            m.cube(fa_bn, (cx + x_off - 0.5, 5.8, -10.4), (1.0, 2.8, 1.2), role="claw", inflate=-0.28)

    # Armored counterbalance tail + BROAD FIERY RAPTOR TAIL PLUME!
    m.cube("tail_1", (-3.4, 19.6,  6.2), (6.8, 6.0, 12.2), role="body")
    m.sym_cube("tail_1", 1.6, 25.2, 11.5, 1.2, 1.8, 2.0, role="body", tag="scute", inflate=-0.22, rotation=(-20, 0, -12))
    m.cube("tail_2", (-2.4, 20.4, 16.2), (4.8, 4.4, 13.2), role="body")
    m.cube("tail_3", (-1.6, 21.0, 27.2), (3.2, 3.2, 14.2), role="body")
    m.cube("tail_3", (-3.4, 21.8, 30.0), (6.8, 1.3, 10.6), role="body", tag="feather_fan", inflate=-0.18)
    m.cube("tail_4", (-1.1, 21.4, 39.2), (2.2, 2.2, 14.6), role="body")
    m.cube("tail_4", (-4.8, 21.8, 40.0), (9.6, 1.4, 14.2), role="body", tag="feather_fan", inflate=-0.18)
    m.cube("tail_4", (-3.0, 21.8, 53.6), (6.0, 1.2,  5.0), role="body", tag="feather_fan", inflate=-0.22)

    add_theropod_hind_legs(
        m, 5.0, 22.0, 14.2, 7.0, 0.6, 2.5, 3.8, 6.6, 2.8, 2.2, 4.0, 5.4,
        sickle=True, sx=3.5, sb_y=1.1, sb_z=0.5, st_y=2.6, st_z=-3.0,
    )
    m.pack_uvs()

    male = Palette(
        dorsal=hex_rgb("#6e2218"), primary=hex_rgb("#a03422"), secondary=hex_rgb("#e07c34"),
        belly=hex_rgb("#decbb2"), dark=hex_rgb("#221210"), horn=hex_rgb("#efe4cc"),
        accent=hex_rgb("#e89a2a"), eye_iris=hex_rgb("#f5b624"), pattern="carnoraptor", seed=6501,
    )
    female = Palette(
        dorsal=hex_rgb("#7c2e22"), primary=hex_rgb("#b04430"), secondary=hex_rgb("#e68c48"),
        belly=hex_rgb("#e6d6c0"), dark=hex_rgb("#2a1814"), horn=hex_rgb("#f2e8d4"),
        accent=hex_rgb("#ea9e38"), eye_iris=hex_rgb("#f2be34"), pattern="carnoraptor", seed=6502,
    )
    juvenile = Palette(
        dorsal=hex_rgb("#8e3e30"), primary=hex_rgb("#c45842"), secondary=hex_rgb("#f0a25e"),
        belly=hex_rgb("#eee2ce"), dark=hex_rgb("#36201a"), horn=hex_rgb("#f5eee0"),
        accent=hex_rgb("#f2b04c"), eye_iris=hex_rgb("#f5c644"), pattern="carnoraptor", seed=6503,
    )
    hellfire = Palette(
        dorsal=hex_rgb("#221618"), primary=hex_rgb("#42201c"), secondary=hex_rgb("#f57c1c"),
        belly=hex_rgb("#7c584c"), dark=hex_rgb("#100a0c"), horn=hex_rgb("#f5e2ba"),
        accent=hex_rgb("#ffb420"), eye_iris=hex_rgb("#ff9e14"), pattern="carnoraptor", seed=6504,
    )
    return m, {
        "male": male, "female": female,
        "male_sleeping": Palette(**{**male.__dict__, "is_sleeping": True}),
        "female_sleeping": Palette(**{**female.__dict__, "is_sleeping": True}),
        "juvenile": juvenile, "skeleton": make_skeleton_palette(6505), "hellfire": hellfire,
    }


# ---------------------------------------------------------------------------
# Entry Point
# ---------------------------------------------------------------------------

BUILDERS: List[Tuple[str, Callable[[], Tuple[ModelBuilder, Dict[str, Palette]]]]] = [
    ("andrewsarchus", build_andrewsarchus),
    ("cave_lion", build_cave_lion),
    ("elasmotherium", build_elasmotherium),
    ("mastodon", build_mastodon),
    ("paraceratherium", build_paraceratherium),
    ("thylacine", build_thylacine),
    ("woolly_rhinoceros", build_woolly_rhinoceros),
    ("iguanodon", build_iguanodon),
    ("maiasaura", build_maiasaura),
    ("monolophosaurus", build_monolophosaurus),
    ("metriacanthosaurus", build_metriacanthosaurus),
    ("megalosaurus", build_megalosaurus),
    ("pyroraptor", build_pyroraptor),
    ("spinoraptor", build_spinoraptor),
    ("carnoraptor", build_carnoraptor),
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
            f"[OK] {sid:20s}: {len(builder.bones):2d} bones, {n_cubes:2d} cubes, "
            f"{builder.tex_w}x{builder.tex_h}, {len(tex_map)}/7 textures, "
            f"{len(anim_bones)}/{len(anim_bones)} anim bones matched"
        )


if __name__ == "__main__":
    main()
