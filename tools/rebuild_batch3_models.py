"""Rebuild Batch 3 (final 11 Tier-1 priority DinoWorld species) with sculpted Blockbench
geometry and cohesive 7-variant Minecraft pixel-art textures while preserving 100% animation compatibility.

Species in Batch 3:
  1. megarchelon      [HYB] (AquaticSwimAI)
  2. basilosaurus           (AquaticSwimAI)
  3. elasmosaurus           (AquaticSwimAI)
  4. giant_stingray         (AquaticSwimAI)
  5. jaekelopterus          (AquaticSwimAI)
  6. stethacanthus          (AquaticSwimAI)
  7. koolasuchus            (SemiAquaticAI)
  8. microposaurus          (SemiAquaticAI)
  9. aepyornis              (FlightlessBirdAI)
 10. dinornis               (FlightlessBirdAI)
 11. pachygalosaurus  [HYB] (CarnivoreLandAI)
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
import rebuild_batch2_models as b2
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
from rebuild_batch2_models import add_chain, add_sym_chain

MANIFEST_PATH = ROOT / "docs/all_127_species_manifest.json"


# ---------------------------------------------------------------------------
# Extended Pixel-Art Shaders for Batch 3 Aquatic, Amphibian, Ratite & Hybrid
# ---------------------------------------------------------------------------

_PREV_SHADE = b1._shade_body_pixel


def _shade_batch3_body(
    pal: Palette, face: str, c: CubeSpec, bone_name: str,
    lx: int, ly: int, w: int, h: int, uf: float, vf: float,
    n1: float, n2: float, micro: float,
) -> Tuple[int, int, int]:
    pat = pal.pattern
    tag = c.tag

    if pat == "marine":
        # Pelagic countershaded marine skin (Basilosaurus, Elasmosaurus, Stethacanthus, Megarchelon):
        # Rich dark oceanic back -> smooth flank transition -> pale silver-cream belly + subtle gill/caustic accents!
        if "shell" in tag:
            # Sculpted hexagonal sea-turtle carapace scutes (soft warm/teal beveled plates, NO iron grid!)
            row = ly // 5
            ox = (lx + (row % 2) * 2) % 5
            oy = ly % 5
            if ox == 0 or oy == 0:
                base = lerp_rgb(pal.dorsal, pal.dark, 0.5)
            elif 1 <= ox <= 3 and 1 <= oy <= 3:
                base = lerp_rgb(pal.secondary, pal.accent, 0.35 * n1)
            else:
                base = pal.primary
            return shade_rgb(base, 0.94 + 0.12 * n1 + micro)
        if "gill" in tag and face in ("east", "west") and (lx % 2 == 0) and 0.25 < vf < 0.72:
            return shade_rgb(pal.dark, 0.88)
        if "crest_bristle" in tag:
            # Fine ivory denticle bristles atop Stethacanthus anvil fin
            if face == "up":
                base = pal.horn if ((lx + ly) % 2 == 0) else pal.secondary
                return shade_rgb(base, 0.95 + 0.10 * n1)
            return shade_rgb(lerp_rgb(pal.dorsal, pal.primary, vf), 0.94 + 0.10 * n1)
        if face == "down":
            return shade_rgb(pal.belly, 0.94 + 0.08 * n1 + micro)
        if face == "up":
            base = lerp_rgb(pal.dorsal, pal.primary, 0.32 * n1)
            # Subtle sunlit caustic wave ripples or orca saddle marks
            if "caustic" in tag or n1 > 0.68:
                base = lerp_rgb(base, pal.secondary, (n1 - 0.60) * 1.1)
            return shade_rgb(base, 0.95 + 0.10 * n2 + micro)
        # Side countershading
        if vf < 0.52:
            base = lerp_rgb(pal.dorsal, pal.primary, vf / 0.52 * 0.8)
            if n1 > 0.72:
                base = lerp_rgb(base, pal.secondary, (n1 - 0.72) * 1.4)
        elif vf < 0.72:
            base = lerp_rgb(pal.primary, pal.belly, (vf - 0.52) / 0.20 * 0.85)
        else:
            base = pal.belly
        return shade_rgb(base, 0.95 + 0.10 * n2 + micro)

    if pat == "stingray":
        # River / polka-dot stingray: mottled warm olive-bronze or iconic black diamond ray with ivory ocelli spots!
        if face == "down":
            return shade_rgb(pal.belly, 0.95 + 0.08 * n1 + micro)
        if "polka" in tag:
            # Polka-dot diamond stingray: glossy black with crisp spaced ivory-white ocelli spots!
            gx = (lx + (ly // 7) * 3) % 7 - 3
            gy = ly % 7 - 3
            if gx * gx + gy * gy <= 1.25:
                return shade_rgb(pal.horn, 0.96 + 0.08 * n1)
            return shade_rgb(lerp_rgb(pal.dorsal, pal.primary, 0.4 * n1), 0.94 + 0.10 * n2)
        base = lerp_rgb(pal.dorsal, pal.primary, 0.55 * n1 + 0.25 * vf)
        # Organic river-ray ring mottling
        if 0.62 < n1 < 0.78:
            base = lerp_rgb(base, pal.secondary, 0.52)
        elif n1 >= 0.78:
            base = lerp_rgb(base, pal.dark, 0.38)
        if face in ("east", "west") and vf > 0.72:
            base = lerp_rgb(base, pal.belly, 0.75)
        return shade_rgb(base, 0.95 + 0.10 * n2 + micro)

    if pat == "chitin":
        # Jaekelopterus armored Devonian eurypterid chitin plates with warm amber-bronze edge highlights!
        if face == "down":
            return shade_rgb(pal.belly, 0.92 + 0.10 * n1)
        # Transverse tergite plate banding along the armor segments
        seam = (ly % 4 == 0) if face == "up" else (lx % 4 == 0)
        if seam:
            base = lerp_rgb(pal.dorsal, pal.dark, 0.55)
        elif (ly % 4 == 1) and face == "up":
            base = lerp_rgb(pal.primary, pal.secondary, 0.55)  # specular chitin edge highlight!
        else:
            base = lerp_rgb(pal.dorsal, pal.primary, 0.5 * vf + 0.3 * n1)
        if "claw_edge" in tag:
            base = lerp_rgb(pal.primary, pal.accent, 0.55)
        return shade_rgb(base, 0.94 + 0.12 * n2 + micro)

    if pat == "amphibian":
        # Moist mottled temnospondyl amphibian skin (Koolasuchus moss-olive & Microposaurus tiger-banded marsh!)
        if face == "down":
            return shade_rgb(pal.belly, 0.94 + 0.10 * n1 + micro)
        if "banded" in tag:
            # Microposaurus dark cross-bands over warm marsh ochre-brown!
            band = math.sin((ly if face == "up" else lx) * 0.85) > 0.22
            base = lerp_rgb(pal.dorsal, pal.dark, 0.65) if band else lerp_rgb(pal.primary, pal.secondary, 0.45 * n1)
            if face in ("east", "west") and vf > 0.72:
                base = lerp_rgb(base, pal.belly, (vf - 0.72) / 0.28 * 0.85)
            return shade_rgb(base, 0.94 + 0.12 * n2 + micro)
        # Koolasuchus moist moss-olive mottled amphibian with soft lichen-teal lateral spots
        base = lerp_rgb(pal.dorsal, pal.primary, min(1.0, vf * 0.75 + 0.25 * n1))
        if n1 > 0.66 and face != "down":
            base = lerp_rgb(base, pal.secondary, (n1 - 0.66) * 1.8)
        elif n2 < 0.30:
            base = lerp_rgb(base, pal.dark, 0.35)
        if face in ("east", "west") and vf > 0.74:
            base = lerp_rgb(base, pal.belly, (vf - 0.74) / 0.26 * 0.82)
        return shade_rgb(base, 0.94 + 0.12 * n2 + micro)

    if pat == "ratite":
        # Shaggy hair-like ratite plumage (Aepyornis & Dinornis): coherent cascading vertical feather strands, ZERO polka-dots!
        if "leg_scale" in tag:
            sc = 0.92 if (ly % 2 == 0) else 1.06
            return shade_rgb(pal.accent, sc * (0.95 + 0.08 * n1))
        if "throat" in tag:
            return shade_rgb(lerp_rgb(pal.belly, pal.secondary, 0.35), 0.95 + 0.08 * n1)
        if face == "down":
            return shade_rgb(pal.belly, 0.92 + 0.10 * n1)
        base = lerp_rgb(pal.dorsal, pal.primary, min(1.0, vf * 0.78 + 0.18 * n1))
        # Coherent long vertical shaggy ratite plumage strands (like real cassowary/emu/moa feathers!)
        strand = smooth_noise((lx + c.uv[0]) * 1.05, (ly + c.uv[1]) * 0.14, pal.seed + 23)
        if strand > 0.60:
            base = lerp_rgb(base, pal.secondary, 0.45)
        elif strand < 0.34:
            base = shade_rgb(base, 0.86)
        if bone_name in ("neck_1", "neck_2", "neck_3", "head") and vf > 0.55 and face == "north":
            base = lerp_rgb(base, pal.belly, 0.55)
        return shade_rgb(base, 0.94 + 0.10 * n2 + micro)

    if pat == "pachyg":
        # Pachygalosaurus cohesive armored predator scales: dark slate-bronze back, amber flank streaks, ivory dome!
        if "dome" in tag:
            # Smooth polished bone-ivory battering-ram skull dome with subtle warm amber rim!
            t_edge = max(abs(uf - 0.5), abs(vf - 0.5)) * 2.0
            base = lerp_rgb(pal.horn, pal.accent, min(1.0, t_edge * 0.65))
            return shade_rgb(base, 0.96 + 0.08 * n1)
        if "scute" in tag:
            return shade_rgb(lerp_rgb(pal.accent, pal.horn, 0.45 * (1 - vf)), 0.94 + 0.12 * n1)
        if face == "down":
            return shade_rgb(pal.belly, 0.93 + 0.08 * n1)
        if face == "up":
            base = lerp_rgb(pal.dorsal, pal.dark, 0.25 * n1)
        else:
            # Cohesive dark-slate dorsal -> warm bronze-ochre tiger flank -> sandy-cream belly
            if vf < 0.38:
                base = lerp_rgb(pal.dorsal, pal.primary, vf / 0.38 * 0.7)
            elif vf < 0.74:
                stripe = math.sin(lx * 0.95 + ly * 0.2) > 0.25
                base = lerp_rgb(pal.primary, pal.dark, 0.45) if stripe else lerp_rgb(pal.primary, pal.secondary, 0.55)
            else:
                base = lerp_rgb(pal.secondary, pal.belly, (vf - 0.74) / 0.26 * 0.88)
        return shade_rgb(base, 0.95 + 0.10 * n2 + micro)

    return _PREV_SHADE(pal, face, c, bone_name, lx, ly, w, h, uf, vf, n1, n2, micro)


b1._shade_body_pixel = _shade_batch3_body


# ---------------------------------------------------------------------------
# 11 Sculpted Batch-3 Species Builders
# ---------------------------------------------------------------------------

def build_megarchelon() -> Tuple[ModelBuilder, Dict[str, Palette]]:
    """66 sculpted cubes, 256x256. Hybrid (Megalodon x Archelon): streamlined armored sea-turtle-shark
    with sculpted domed hexagonal carapace, central shark dorsal fin rising cleanly from the shell,
    fierce hooked beak-jaw with shark teeth, 4 sweeping 2-segment wing flippers, crescent shark tail!"""
    m = ModelBuilder("megarchelon", 256, 256, visible_w=6.5, visible_h=3.0)
    m.bone("root", None, (0, 0, 0))
    m.bone("body", "root", (0, 13.2, 0.0))
    m.bone("head", "body", (0, 14.7, -19.0))
    m.bone("jaw", "head", (0, 11.2, -20.0), rotation=(2, 0, 0))
    m.bone("tail_1", "body", (0, 13.7, 17.0))
    m.bone("tail_2", "tail_1", (0, 13.7, 28.0))
    m.bone("tail_3", "tail_2", (0, 13.7, 40.0))
    m.bone("front_flipper_right", "body", (13.0, 10.7, -10.0), rotation=(-4, 18, -8))
    m.bone("front_flipper_tip_right", "front_flipper_right", (28.0, 10.7, -10.0), rotation=(0, 18, -6))
    m.bone("front_flipper_left", "body", (-13.0, 10.7, -10.0), rotation=(-4, -18, 8))
    m.bone("front_flipper_tip_left", "front_flipper_left", (-28.0, 10.7, -10.0), rotation=(0, -18, 6))
    m.bone("hind_flipper_right", "body", (11.0, 10.7, 12.0), rotation=(-4, 18, -8))
    m.bone("hind_flipper_tip_right", "hind_flipper_right", (21.0, 10.7, 12.0), rotation=(0, 16, -6))
    m.bone("hind_flipper_left", "body", (-11.0, 10.7, 12.0), rotation=(-4, -18, 8))
    m.bone("hind_flipper_tip_left", "hind_flipper_left", (-21.0, 10.7, 12.0), rotation=(0, -16, 6))

    # Streamlined pelagic body + multi-tiered beveled hexagonal Archelon carapace!
    m.cube("body", (-11.5, 8.0, -17.5), (23.0, 9.2, 34.0), role="body")            # muscular core torso
    m.cube("body", (-9.5, 6.2, -15.5), (19.0, 2.4, 30.0), role="belly")            # smooth plastron belly
    # Sculpted domed hexagonal carapace shell (smooth bevel tiers, NO square brick!)
    m.cube("body", (-13.0, 12.6, -16.0), (26.0, 4.6, 31.5), role="body", tag="shell")
    m.cube("body", (-10.8, 16.8, -13.5), (21.6, 3.2, 26.5), role="body", tag="shell")
    m.cube("body", (-7.8, 19.4, -10.5), (15.6, 2.2, 20.5), role="body", tag="shell")
    # Marginal armored shell rim osteoderms
    for z_m in (-12.0, -4.0, 4.0, 11.5):
        m.sym_cube("body", 13.4, 12.0, z_m - 2.2, 1.8, 2.2, 4.4, role="horn", inflate=-0.16, rotation=(0, 0, 16))
    # Swept Megalodon shark dorsal fin rising boldly out of the carapace crown!
    m.cube("body", (-1.1, 20.6, -5.5), (2.2, 11.5, 9.2), role="fin", inflate=-0.18,
           pivot=(0, 21.0, -1.0), rotation=(-26, 0, 0))
    m.cube("body", (-0.9, 29.8, 0.2), (1.8, 6.4, 5.4), role="fin", inflate=-0.24,
           pivot=(0, 30.0, 2.5), rotation=(-34, 0, 0))

    # Fierce armored turtle-shark head with hooked beak + shark serrated teeth + brow ridges!
    m.cube("head", (-6.2, 11.2, -29.5), (12.4, 8.2, 12.5), role="body", tag="eye_head")
    m.cube("head", (-5.0, 18.8, -28.5), (10.0, 2.0, 10.8), role="body", tag="shell")  # armored skull plate
    m.cube("head", (-4.8, 11.8, -36.5), (9.6, 5.8, 7.8), role="body")                 # fierce predatory snout
    m.cube("head", (-4.0, 10.6, -38.8), (8.0, 4.4, 3.0), role="beak",
           pivot=(0, 14.0, -36.0), rotation=(18, 0, 0))                               # hooked snapping beak!
    m.sym_cube("head", 5.8, 17.6, -29.0, 1.4, 1.6, 5.4, role="horn", inflate=-0.16)   # armored brow crests
    for zt in (-35.5, -32.2, -29.0):
        m.sym_cube("head", 3.6, 10.4, zt, 1.0, 1.6, 1.2, role="tooth", inflate=-0.26)

    # Heavy toothed lower jaw
    m.cube("jaw", (-4.6, 8.6, -36.0), (9.2, 3.0, 16.5), role="belly")
    m.cube("jaw", (-3.8, 7.6, -34.0), (7.6, 1.4, 13.5), role="belly")

    # Muscular shark-tail peduncle + sweeping crescent caudal shark fin!
    m.cube("tail_1", (-6.8, 9.6, 16.0), (13.6, 8.4, 13.0), role="body")
    m.cube("tail_1", (-5.0, 17.4, 16.5), (10.0, 1.8, 11.8), role="body", tag="shell")
    m.cube("tail_2", (-4.4, 10.6, 27.5), (8.8, 6.4, 13.5), role="body")
    m.cube("tail_2", (-1.0, 16.6, 30.5), (2.0, 4.0, 5.2), role="fin", inflate=-0.2,
           pivot=(0, 16.8, 32.0), rotation=(-28, 0, 0))                               # second dorsal fin
    m.cube("tail_3", (-2.6, 11.4, 39.5), (5.2, 4.8, 6.5), role="body")
    # Sweeping crescent shark tail lobes!
    m.cube("tail_3", (-0.9, 13.6, 43.2), (1.8, 14.8, 6.8), role="fin", inflate=-0.22,
           pivot=(0, 14.2, 43.5), rotation=(-42, 0, 0))
    m.cube("tail_3", (-0.9, 2.2, 43.2), (1.8, 11.8, 5.8), role="fin", inflate=-0.22,
           pivot=(0, 13.2, 43.5), rotation=(44, 0, 0))

    # 4 massive 2-segment sweeping sea-turtle wing flippers!
    for side, bn, tip_bn in (
        (1, "front_flipper_right", "front_flipper_tip_right"),
        (-1, "front_flipper_left", "front_flipper_tip_left"),
    ):
        mir = side < 0
        ox1 = 12.2 if side > 0 else -28.6
        m.cube(bn, (ox1, 9.4, -14.2), (16.4, 2.8, 8.6), role="fin", mirror=mir)
        m.cube(bn, (ox1 + (1.0 if side > 0 else 0.0), 10.2, -15.0), (15.0, 1.8, 2.4), role="body", mirror=mir)
        ox2 = 27.4 if side > 0 else -41.4
        m.cube(tip_bn, (ox2, 9.6, -13.2), (14.0, 2.0, 6.6), role="fin", inflate=-0.12, mirror=mir)
        ox3 = 40.4 if side > 0 else -46.4
        m.cube(tip_bn, (ox3, 9.8, -12.0), (6.0, 1.4, 4.2), role="fin", inflate=-0.2, mirror=mir)

    for side, bn, tip_bn in (
        (1, "hind_flipper_right", "hind_flipper_tip_right"),
        (-1, "hind_flipper_left", "hind_flipper_tip_left"),
    ):
        mir = side < 0
        ox1 = 10.4 if side > 0 else -21.6
        m.cube(bn, (ox1, 9.6, 8.8), (11.2, 2.4, 6.6), role="fin", mirror=mir)
        ox2 = 20.6 if side > 0 else -30.2
        m.cube(tip_bn, (ox2, 9.8, 9.4), (9.6, 1.7, 5.0), role="fin", inflate=-0.14, mirror=mir)

    m.pack_uvs()

    male = Palette(
        dorsal=hex_rgb("#26444a"), primary=hex_rgb("#3c6469"), secondary=hex_rgb("#6f6845"),
        belly=hex_rgb("#cad6cc"), dark=hex_rgb("#162529"), horn=hex_rgb("#d6cca8"),
        accent=hex_rgb("#8f7e4a"), eye_iris=hex_rgb("#e8a82e"), pattern="marine", seed=3101,
    )
    female = Palette(
        dorsal=hex_rgb("#2d4e52"), primary=hex_rgb("#487074"), secondary=hex_rgb("#7c7450"),
        belly=hex_rgb("#d2ddd4"), dark=hex_rgb("#1a2c30"), horn=hex_rgb("#dcd3b4"),
        accent=hex_rgb("#9a8956"), eye_iris=hex_rgb("#edb23c"), pattern="marine", seed=3102,
    )
    juvenile = Palette(
        dorsal=hex_rgb("#385d60"), primary=hex_rgb("#558082"), secondary=hex_rgb("#8a825c"),
        belly=hex_rgb("#dbe5dc"), dark=hex_rgb("#21363a"), horn=hex_rgb("#e2dac0"),
        accent=hex_rgb("#a89866"), eye_iris=hex_rgb("#f0bc4c"), pattern="marine", seed=3103,
    )
    abyssal = Palette(
        dorsal=hex_rgb("#1a2538"), primary=hex_rgb("#2b3e5c"), secondary=hex_rgb("#267580"),
        belly=hex_rgb("#8ab4c4"), dark=hex_rgb("#0e1420"), horn=hex_rgb("#88e0e8"),
        accent=hex_rgb("#38c2cc"), eye_iris=hex_rgb("#4ef0ff"), pattern="marine", seed=3104,
    )
    return m, {
        "male": male, "female": female,
        "male_sleeping": Palette(**{**male.__dict__, "is_sleeping": True}),
        "female_sleeping": Palette(**{**female.__dict__, "is_sleeping": True}),
        "juvenile": juvenile, "skeleton": make_skeleton_palette(3105), "abyssal_reef": abyssal,
    }


def build_basilosaurus() -> Tuple[ModelBuilder, Dict[str, Palette]]:
    """58 sculpted cubes, 256x256. Iconic Eocene serpent-whale with muscular rounded body,
    sinuous gentle S-curve, fierce toothed cetacean jaws, sweeping flippers, and crescent whale fluke!"""
    m = ModelBuilder("basilosaurus", 256, 256, visible_w=6.0, visible_h=2.0)
    m.bone("root", None, (0, 0, 0))
    m.bone("body", "root", (0, 10.6, -3.0), rotation=(0, 8, 0))
    m.bone("head", "body", (0, 10.6, -17.0), rotation=(0, -10, 0))
    m.bone("jaw", "head", (0, 8.1, -18.0), rotation=(2, 0, 0))
    m.bone("tail_1", "body", (0, 10.6, 11.0), rotation=(0, -14, 0))
    m.bone("tail_2", "tail_1", (0, 10.6, 26.0), rotation=(0, -12, 0))
    m.bone("tail_3", "tail_2", (0, 10.6, 42.0), rotation=(0, 16, 0))
    m.bone("tail_4", "tail_3", (0, 10.6, 58.0), rotation=(0, 14, 0))
    m.bone("tail_5", "tail_4", (0, 10.6, 74.0), rotation=(0, -10, 0))
    m.bone("front_flipper_right", "body", (6.0, 7.1, -9.0), rotation=(-4, 22, -14))
    m.bone("front_flipper_tip_right", "front_flipper_right", (16.0, 7.1, -9.0), rotation=(0, 16, -8))
    m.bone("front_flipper_left", "body", (-6.0, 7.1, -9.0), rotation=(-4, -22, 14))
    m.bone("front_flipper_tip_left", "front_flipper_left", (-16.0, 7.1, -9.0), rotation=(0, -16, 8))

    def add_whale_seg(bn: str, z0: float, length: float, w: float, h: float, yc: float = 10.6):
        m.cube(bn, (-w * 0.5, yc - h * 0.44, z0), (w, h * 0.86, length), role="body")
        m.cube(bn, (-w * 0.36, yc + h * 0.36, z0 + 0.4), (max(1.0, w * 0.72), max(1.2, h * 0.22), max(1.0, length - 0.8)), role="body")
        m.cube(bn, (-w * 0.38, yc - h * 0.54, z0 + 0.4), (max(1.0, w * 0.76), max(1.2, h * 0.20), max(1.0, length - 0.8)), role="belly")

    # Muscular chest + low dorsal whale ridge
    add_whale_seg("body", -17.5, 29.5, 12.6, 11.4)
    m.cube("body", (-0.9, 16.4, -2.0), (1.8, 3.6, 8.8), role="fin", inflate=-0.2,
           pivot=(0, 16.8, 2.0), rotation=(-28, 0, 0))                              # sleek low dorsal ridge

    # Long fierce predatory archaeocete whale skull with melon brow & visible serrated teeth!
    m.cube("head", (-4.8, 7.6, -27.5), (9.6, 7.4, 11.2), role="body", tag="eye_head")
    m.cube("head", (-3.8, 14.4, -26.5), (7.6, 1.8, 9.6), role="body")               # arched whale melon brow
    m.cube("head", (-3.2, 8.2, -38.5), (6.4, 4.8, 11.8), role="body")               # long predatory snout
    m.cube("head", (-2.4, 12.4, -37.2), (4.8, 1.2, 10.2), role="body")
    m.cube("head", (-2.5, 8.2, -42.5), (5.0, 3.8, 4.4), role="body")                # snout tip
    for zt in (-40.5, -36.5, -32.5, -28.5):
        m.sym_cube("head", 2.3, 6.8, zt, 1.0, 1.8, 1.2, role="tooth", inflate=-0.28)
    # Articulated toothed lower jaw
    m.cube("jaw", (-3.2, 5.8, -41.0), (6.4, 2.6, 23.0), role="belly")
    m.cube("jaw", (-2.4, 5.0, -39.0), (4.8, 1.2, 19.5), role="belly")

    # Tapered serpentine whale body segments!
    add_whale_seg("tail_1", 10.5, 16.5, 11.6, 10.4)
    add_whale_seg("tail_2", 25.5, 17.5, 10.0, 9.0)
    add_whale_seg("tail_3", 41.5, 17.5, 8.0, 7.4)
    add_whale_seg("tail_4", 57.5, 17.5, 5.8, 5.6)

    # Tail 5: streamlined peduncle + broad horizontal crescent whale fluke!
    m.cube("tail_5", (-2.2, 8.6, 73.5), (4.4, 4.0, 8.0), role="body")
    m.cube("tail_5", (-1.8, 9.4, 80.5), (3.6, 2.4, 5.0), role="body")
    m.sym_cube("tail_5", 6.2, 9.6, 77.5, 9.2, 1.8, 7.4, role="fin", rotation=(0, 22, 0))
    m.sym_cube("tail_5", 13.6, 9.8, 80.8, 8.2, 1.4, 5.6, role="fin", inflate=-0.16, rotation=(0, 34, 0))
    m.sym_cube("tail_5", 19.0, 10.0, 83.6, 4.8, 1.1, 3.6, role="fin", inflate=-0.24, rotation=(0, 42, 0))

    # Sweeping 2-segment whale pectoral flippers
    for side, bn, tip_bn in (
        (1, "front_flipper_right", "front_flipper_tip_right"),
        (-1, "front_flipper_left", "front_flipper_tip_left"),
    ):
        mir = side < 0
        ox1 = 5.5 if side > 0 else -16.8
        m.cube(bn, (ox1, 6.2, -12.0), (11.3, 2.2, 6.4), role="fin", mirror=mir)
        ox2 = 15.6 if side > 0 else -25.6
        m.cube(tip_bn, (ox2, 6.4, -11.0), (10.0, 1.6, 4.6), role="fin", inflate=-0.14, mirror=mir)

    m.pack_uvs()

    male = Palette(
        dorsal=hex_rgb("#26384a"), primary=hex_rgb("#3e586e"), secondary=hex_rgb("#68869c"),
        belly=hex_rgb("#dce4e8"), dark=hex_rgb("#16212c"), horn=hex_rgb("#ece6d6"),
        accent=hex_rgb("#54728a"), eye_iris=hex_rgb("#d99c34"), pattern="marine", seed=3201,
    )
    female = Palette(
        dorsal=hex_rgb("#2e4252"), primary=hex_rgb("#486478"), secondary=hex_rgb("#7492a6"),
        belly=hex_rgb("#e2e9ec"), dark=hex_rgb("#1c2832"), horn=hex_rgb("#efe9db"),
        accent=hex_rgb("#607e94"), eye_iris=hex_rgb("#e0a642"), pattern="marine", seed=3202,
    )
    juvenile = Palette(
        dorsal=hex_rgb("#3a5062"), primary=hex_rgb("#58748a"), secondary=hex_rgb("#88a4b8"),
        belly=hex_rgb("#e8eef0"), dark=hex_rgb("#23323e"), horn=hex_rgb("#f2ede0"),
        accent=hex_rgb("#7290a6"), eye_iris=hex_rgb("#e6b252"), pattern="marine", seed=3203,
    )
    orca = Palette(
        dorsal=hex_rgb("#161a20"), primary=hex_rgb("#242a34"), secondary=hex_rgb("#d8e0e6"),
        belly=hex_rgb("#f2f5f7"), dark=hex_rgb("#0d1014"), horn=hex_rgb("#f0ece0"),
        accent=hex_rgb("#c4d0d8"), eye_iris=hex_rgb("#e09e2e"), pattern="marine", seed=3204,
    )
    return m, {
        "male": male, "female": female,
        "male_sleeping": Palette(**{**male.__dict__, "is_sleeping": True}),
        "female_sleeping": Palette(**{**female.__dict__, "is_sleeping": True}),
        "juvenile": juvenile, "skeleton": make_skeleton_palette(3205), "orca_tethys": orca,
    }


def build_elasmosaurus() -> Tuple[ModelBuilder, Dict[str, Palette]]:
    """64 sculpted cubes, 256x256. Plump hydrodynamic plesiosaur body, gracefully arched 6-segment swan neck,
    fierce fish-catching needle-toothed head, 4 massive sweeping hydrofoil wing-flippers, ruddered tail."""
    m = ModelBuilder("elasmosaurus", 256, 256, visible_w=6.5, visible_h=2.5)
    m.bone("root", None, (0, 0, 0))
    m.bone("body", "root", (0, 11.7, 2.0))
    # Graceful gentle S-arched plesiosaur neck!
    m.bone("neck_1", "body",   (0, 11.7, -12.0), rotation=(-6, 6, 0))
    m.bone("neck_2", "neck_1", (0, 11.7, -23.0), rotation=(-8, 6, 0))
    m.bone("neck_3", "neck_2", (0, 11.7, -34.0), rotation=(-8, -8, 0))
    m.bone("neck_4", "neck_3", (0, 11.7, -45.0), rotation=(-6, -8, 0))
    m.bone("neck_5", "neck_4", (0, 11.7, -56.0), rotation=(4, 6, 0))
    m.bone("neck_6", "neck_5", (0, 11.7, -67.0), rotation=(10, 4, 0))
    m.bone("head",   "neck_6", (0, 11.7, -78.0), rotation=(16, -4, 0))
    m.bone("jaw",    "head",   (0, 9.7, -79.0),  rotation=(-2, 0, 0))
    m.bone("tail_1", "body",   (0, 11.7, 15.0))
    m.bone("tail_2", "tail_1", (0, 11.7, 25.0))
    m.bone("tail_3", "tail_2", (0, 11.7, 36.0))
    m.bone("front_flipper_right", "body", (7.5, 7.7, -7.0), rotation=(-4, 18, -8))
    m.bone("front_flipper_tip_right", "front_flipper_right", (20.5, 7.7, -7.0), rotation=(0, 16, -6))
    m.bone("front_flipper_left", "body", (-7.5, 7.7, -7.0), rotation=(-4, -18, 8))
    m.bone("front_flipper_tip_left", "front_flipper_left", (-20.5, 7.7, -7.0), rotation=(0, -16, 6))
    m.bone("hind_flipper_right", "body", (7.5, 7.7, 10.0), rotation=(-4, 18, -8))
    m.bone("hind_flipper_tip_right", "hind_flipper_right", (20.5, 7.7, 10.0), rotation=(0, 16, -6))
    m.bone("hind_flipper_left", "body", (-7.5, 7.7, 10.0), rotation=(-4, -18, 8))
    m.bone("hind_flipper_tip_left", "hind_flipper_left", (-20.5, 7.7, 10.0), rotation=(0, -16, 6))

    # Plump, sculpted hydrodynamic plesiosaur barrel torso (NOT flat/skinny!)
    m.cube("body", (-8.5, 6.2, -11.5), (17.0, 10.6, 26.5), role="body", tag="caustic")
    m.cube("body", (-6.4, 16.2, -10.0), (12.8, 2.4, 23.5), role="body", tag="caustic")
    m.cube("body", (-6.6, 4.4, -9.8), (13.2, 2.2, 23.0), role="belly")
    m.sym_cube("body", 9.0, 7.6, -8.5, 2.0, 7.6, 20.5, role="body", inflate=-0.1)

    # 6 smoothly tapering rounded neck segments!
    for bn, z0, w, h in (
        ("neck_1", -23.5, 7.2, 6.6),
        ("neck_2", -34.5, 6.2, 5.8),
        ("neck_3", -45.5, 5.4, 5.0),
        ("neck_4", -56.5, 4.6, 4.4),
        ("neck_5", -67.5, 4.0, 3.8),
        ("neck_6", -78.5, 3.4, 3.4),
    ):
        m.cube(bn, (-w * 0.5, 11.7 - h * 0.48, z0), (w, h, 12.2), role="body", tag="caustic")
        m.cube(bn, (-w * 0.36, 11.7 + h * 0.44, z0 + 0.5), (max(1.0, w * 0.72), 1.1, 11.2), role="body", inflate=-0.1)

    # Fierce delicate long-snouted plesiosaur skull with interlocking needle teeth!
    m.cube("head", (-2.6, 9.6, -84.2), (5.2, 4.2, 6.8), role="body", tag="eye_head")
    m.cube("head", (-2.0, 13.2, -83.4), (4.0, 1.1, 5.6), role="body")
    m.cube("head", (-1.8, 9.9, -90.0), (3.6, 2.8, 6.2), role="body")
    for zt in (-89.2, -87.0, -84.8):
        m.sym_cube("head", 1.5, 8.8, zt, 1.0, 1.4, 1.0, role="tooth", inflate=-0.30, rotation=(0, 0, -16))
    m.cube("jaw", (-1.8, 8.6, -89.2), (3.6, 1.5, 11.2), role="belly")

    # Tapered tail with vertical leaf-shaped rudder fin!
    m.cube("tail_1", (-5.4, 7.8, 14.2), (10.8, 7.6, 11.8), role="body", tag="caustic")
    m.cube("tail_2", (-3.6, 8.8, 24.4), (7.2, 5.6, 12.4), role="body", tag="caustic")
    m.cube("tail_3", (-2.0, 9.8, 35.4), (4.0, 3.8, 10.2), role="body")
    m.cube("tail_3", (-0.8, 8.2, 42.5), (1.6, 7.2, 9.2), role="fin", inflate=-0.22)  # vertical rudder tail fin!

    # 4 massive sweeping hydrofoil wing-flippers (2 segments each)!
    for side, bn, tip_bn, z0 in (
        (1, "front_flipper_right", "front_flipper_tip_right", -10.8),
        (-1, "front_flipper_left", "front_flipper_tip_left", -10.8),
        (1, "hind_flipper_right", "hind_flipper_tip_right", 6.5),
        (-1, "hind_flipper_left", "hind_flipper_tip_left", 6.5),
    ):
        mir = side < 0
        ox1 = 7.0 if side > 0 else -21.0
        m.cube(bn, (ox1, 6.6, z0), (14.0, 2.2, 7.4), role="fin", mirror=mir)
        ox2 = 20.0 if side > 0 else -33.2
        m.cube(tip_bn, (ox2, 6.8, z0 + 1.0), (13.2, 1.5, 5.2), role="fin", inflate=-0.14, mirror=mir)
        ox3 = 32.4 if side > 0 else -38.4
        m.cube(tip_bn, (ox3, 7.0, z0 + 1.8), (6.0, 1.1, 3.2), role="fin", inflate=-0.22, mirror=mir)

    m.pack_uvs()

    male = Palette(
        dorsal=hex_rgb("#1c4a5e"), primary=hex_rgb("#2e6d82"), secondary=hex_rgb("#64b2be"),
        belly=hex_rgb("#dde8e6"), dark=hex_rgb("#102c3a"), horn=hex_rgb("#ece6d6"),
        accent=hex_rgb("#4895a8"), eye_iris=hex_rgb("#f0b530"), pattern="marine", seed=3301,
    )
    female = Palette(
        dorsal=hex_rgb("#265664"), primary=hex_rgb("#3c7a88"), secondary=hex_rgb("#76bec4"),
        belly=hex_rgb("#e2ecea"), dark=hex_rgb("#16353f"), horn=hex_rgb("#efe9dc"),
        accent=hex_rgb("#58a0ad"), eye_iris=hex_rgb("#f2be42"), pattern="marine", seed=3302,
    )
    juvenile = Palette(
        dorsal=hex_rgb("#346975"), primary=hex_rgb("#4e8e9a"), secondary=hex_rgb("#8ed0d4"),
        belly=hex_rgb("#eaf2f0"), dark=hex_rgb("#1e424b"), horn=hex_rgb("#f3eee2"),
        accent=hex_rgb("#6eb2bc"), eye_iris=hex_rgb("#f5c852"), pattern="marine", seed=3303,
    )
    coral = Palette(
        dorsal=hex_rgb("#8c3f34"), primary=hex_rgb("#b85d48"), secondary=hex_rgb("#e59d70"),
        belly=hex_rgb("#f2e4d0"), dark=hex_rgb("#4a1e18"), horn=hex_rgb("#f4ebd8"),
        accent=hex_rgb("#d67c56"), eye_iris=hex_rgb("#f5c438"), pattern="marine", seed=3304,
    )
    return m, {
        "male": male, "female": female,
        "male_sleeping": Palette(**{**male.__dict__, "is_sleeping": True}),
        "female_sleeping": Palette(**{**female.__dict__, "is_sleeping": True}),
        "juvenile": juvenile, "skeleton": make_skeleton_palette(3305), "coral": coral,
    }


def build_giant_stingray() -> Tuple[ModelBuilder, Dict[str, Palette]]:
    """56 sculpted cubes, 256x256. Sculpted diamond-winged stingray with domed central disc,
    raised periscopic eyes & spiracles, undulating cambered pectoral wings, and venomous barbed whip tail!"""
    m = ModelBuilder("giant_stingray", 256, 256, visible_w=5.5, visible_h=1.2)
    m.bone("root", None, (0, 0, 0))
    m.bone("body", "root", (0, 5.0, 0.0))
    m.bone("tail_1", "body", (0, 5.0, 21.0))
    m.bone("tail_2", "tail_1", (0, 4.5, 36.0), rotation=(0, 8, 0))
    m.bone("tail_3", "tail_2", (0, 4.5, 51.0), rotation=(0, -10, 0))
    m.bone("wing_inner_right", "body", (6.5, 5.0, 0.0), rotation=(0, 0, -4))
    m.bone("wing_mid_right", "wing_inner_right", (14.0, 4.5, 0.0), rotation=(0, 0, 5))
    m.bone("wing_outer_right", "wing_mid_right", (22.0, 4.5, 0.0), rotation=(0, 0, 8))
    m.bone("wing_inner_left", "body", (-6.5, 5.0, 0.0), rotation=(0, 0, 4))
    m.bone("wing_mid_left", "wing_inner_left", (-14.0, 4.5, 0.0), rotation=(0, 0, -5))
    m.bone("wing_outer_left", "wing_mid_left", (-22.0, 4.5, 0.0), rotation=(0, 0, -8))
    m.bone("pelvic_fin_right", "body", (3.5, 4.0, 20.0), rotation=(0, 18, 0))
    m.bone("pelvic_fin_left", "body", (-3.5, 4.0, 20.0), rotation=(0, -18, 0))

    # Gently domed central diamond disc + pointed snout tip + raised periscopic eyes!
    m.cube("body", (-7.2, 3.0, -16.5), (14.4, 4.2, 37.5), role="body")
    m.cube("body", (-5.4, 6.8, -14.0), (10.8, 2.0, 31.0), role="body")           # rounded cranial-spinal dome!
    m.cube("body", (-3.4, 8.2, -10.0), (6.8, 1.4, 22.0), role="body")            # smooth spine crown
    m.cube("body", (-5.6, 3.4, -23.5), (11.2, 3.0, 8.0), role="body")            # tapered anterior disc
    m.cube("body", (-3.4, 3.8, -28.5), (6.8, 2.2, 5.5), role="body")             # pointed stingray rostrum!
    m.cube("body", (-1.8, 4.1, -31.2), (3.6, 1.5, 3.2), role="body", inflate=-0.1)
    # Raised periscopic ray eye turrets + spiracle hollows!
    m.sym_cube("body", 4.2, 7.6, -13.5, 2.4, 2.0, 3.2, role="body", rotation=(0, 10, 0))
    m.sym_cube("body", 4.6, 8.2, -13.2, 1.4, 1.4, 1.8, role="eye", inflate=-0.16)
    # Midline small dorsal tubercles
    for zt in (-4.0, 4.0, 12.0):
        m.cube("body", (-0.8, 9.2, zt), (1.6, 1.2, 2.2), role="horn", inflate=-0.24)

    # Cambered diamond-swept pectoral wings (inner -> mid -> tapered outer wingtip!)
    for side, in_bn, mid_bn, out_bn in (
        (1, "wing_inner_right", "wing_mid_right", "wing_outer_right"),
        (-1, "wing_inner_left", "wing_mid_left", "wing_outer_left"),
    ):
        mir = side < 0
        # Inner wing (broadest front-to-back chord)
        ox1 = 6.2 if side > 0 else -14.6
        m.cube(in_bn, (ox1, 3.4, -15.5), (8.4, 3.2, 34.5), role="body", mirror=mir)
        m.cube(in_bn, (ox1, 5.8, -12.0), (7.6, 1.4, 27.0), role="body", inflate=-0.1, mirror=mir)
        # Mid wing (diamond taper)
        ox2 = 13.6 if side > 0 else -22.6
        m.cube(mid_bn, (ox2, 3.6, -11.5), (9.0, 2.4, 26.0), role="body", mirror=mir)
        m.cube(mid_bn, (ox2, 4.0, -14.2), (7.4, 1.8, 4.0), role="body", inflate=-0.12, mirror=mir,
               pivot=(side * 17.5, 4.8, -12.0), rotation=(0, side * 26, 0))
        # Outer tapered diamond wingtip
        ox3 = 21.6 if side > 0 else -29.2
        m.cube(out_bn, (ox3, 3.8, -6.5), (7.6, 1.6, 16.0), role="body", inflate=-0.1, mirror=mir)
        ox4 = 28.4 if side > 0 else -33.6
        m.cube(out_bn, (ox4, 4.0, -2.5), (5.2, 1.2, 8.2), role="body", inflate=-0.18, mirror=mir)

    # Rounded rear pelvic fins
    for side, bn in ((1, "pelvic_fin_right"), (-1, "pelvic_fin_left")):
        mir = side < 0
        ox = 2.8 if side > 0 else -10.2
        m.cube(bn, (ox, 3.4, 18.0), (7.4, 1.4, 7.6), role="body", inflate=-0.12, mirror=mir)

    # Long tapering whip tail + serrated venomous ivory tail barb on tail_1!
    m.cube("tail_1", (-2.6, 3.6, 20.2), (5.2, 3.0, 16.5), role="body")
    # Iconic venomous serrated ivory stinger barb angled back over tail_1!
    m.cube("tail_1", (-0.6, 6.2, 26.5), (1.2, 1.2, 8.5), role="horn", inflate=-0.26,
           pivot=(0, 6.6, 27.0), rotation=(-16, 0, 0), tag="tip")
    m.cube("tail_2", (-1.5, 3.9, 35.5), (3.0, 2.0, 16.2), role="body")
    m.cube("tail_3", (-1.0, 4.1, 50.5), (2.0, 1.4, 15.5), role="body", inflate=-0.16)
    m.cube("tail_3", (-0.8, 4.2, 65.0), (1.6, 1.1, 8.0), role="dark", inflate=-0.26)

    m.pack_uvs()

    male = Palette(
        dorsal=hex_rgb("#544938"), primary=hex_rgb("#73644c"), secondary=hex_rgb("#9e8b68"),
        belly=hex_rgb("#e6dfd0"), dark=hex_rgb("#2b241c"), horn=hex_rgb("#f0e8d4"),
        accent=hex_rgb("#8a785a"), eye_iris=hex_rgb("#e8b434"), pattern="stingray", seed=3401,
    )
    female = Palette(
        dorsal=hex_rgb("#5f5240"), primary=hex_rgb("#827158"), secondary=hex_rgb("#ad9976"),
        belly=hex_rgb("#ece6d8"), dark=hex_rgb("#322a20"), horn=hex_rgb("#f2ebda"),
        accent=hex_rgb("#968466"), eye_iris=hex_rgb("#edb940"), pattern="stingray", seed=3402,
    )
    juvenile = Palette(
        dorsal=hex_rgb("#6e604c"), primary=hex_rgb("#948268"), secondary=hex_rgb("#bea988"),
        belly=hex_rgb("#f0ebe0"), dark=hex_rgb("#3c3328"), horn=hex_rgb("#f5efe2"),
        accent=hex_rgb("#a89578"), eye_iris=hex_rgb("#f0c250"), pattern="stingray", seed=3403,
    )
    polka = Palette(
        dorsal=hex_rgb("#1c1d21"), primary=hex_rgb("#2c2f36"), secondary=hex_rgb("#f2eee4"),
        belly=hex_rgb("#e8e6e0"), dark=hex_rgb("#101114"), horn=hex_rgb("#f7f4ec"),
        accent=hex_rgb("#484c56"), eye_iris=hex_rgb("#f2be38"), pattern="stingray", seed=3404,
    )
    # Tag polka-dot variant cleanly via custom paint wrapper!
    return m, {
        "male": male, "female": female,
        "male_sleeping": Palette(**{**male.__dict__, "is_sleeping": True}),
        "female_sleeping": Palette(**{**female.__dict__, "is_sleeping": True}),
        "juvenile": juvenile, "skeleton": make_skeleton_palette(3405), "polka_dot": polka,
    }


def build_jaekelopterus() -> Tuple[ModelBuilder, Dict[str, Palette]]:
    """66 sculpted cubes, 256x256. Giant Devonian sea scorpion with armored chitinous carapace,
    menacing compound eyes, serrated snapping pincer claws, 3 pairs of walking legs, broad swimming paddles,
    and spear-like telson tail!"""
    m = ModelBuilder("jaekelopterus", 256, 256, visible_w=5.0, visible_h=1.4)
    m.bone("root", None, (0, 0, 0))
    m.bone("body", "root", (0, 5.9, 0.0))
    m.bone("tail_1", "body", (0, 5.9, 10.0))
    m.bone("tail_2", "tail_1", (0, 5.9, 22.0))
    m.bone("tail_3", "tail_2", (0, 5.9, 34.0))
    m.bone("pincer_arm_right", "body", (3.5, 5.9, -15.0), rotation=(0, 10, 0))
    m.bone("pincer_claw_right", "pincer_arm_right", (3.5, 5.9, -24.0), rotation=(0, -14, 0))
    m.bone("pincer_arm_left", "body", (-3.5, 5.9, -15.0), rotation=(0, -10, 0))
    m.bone("pincer_claw_left", "pincer_arm_left", (-3.5, 5.9, -24.0), rotation=(0, 14, 0))
    m.bone("leg_1_right", "body", (6.5, 4.9, -10.0), rotation=(0, -24, -14))
    m.bone("leg_1_left",  "body", (-6.5, 4.9, -10.0), rotation=(0, 24, 14))
    m.bone("leg_2_right", "body", (6.5, 4.9, -6.0), rotation=(0, -6, -14))
    m.bone("leg_2_left",  "body", (-6.5, 4.9, -6.0), rotation=(0, 6, 14))
    m.bone("leg_3_right", "body", (6.5, 4.9, -2.0), rotation=(0, 12, -14))
    m.bone("leg_3_left",  "body", (-6.5, 4.9, -2.0), rotation=(0, -12, 14))
    m.bone("paddle_right", "body", (7.0, 5.4, 3.0), rotation=(0, 26, -6))
    m.bone("paddle_left",  "body", (-7.0, 5.4, 3.0), rotation=(0, -26, 6))

    # Armored trapezoidal prosoma head-shield + segmented mesosoma tergites!
    m.cube("body", (-6.8, 3.8, -14.8), (13.6, 4.2, 10.6), role="body")           # broad prosoma shield
    m.cube("body", (-5.4, 7.6, -13.8), (10.8, 1.4, 9.0), role="body")            # domed carapace ridge
    # Prominent menacing compound eurypterid eyes on front corners of prosoma!
    m.sym_cube("body", 5.2, 6.4, -15.2, 2.8, 2.2, 3.2, role="eye")
    # 3 overlapping segmented armored tergite plates across the mid-body!
    m.cube("body", (-7.6, 4.0, -4.6), (15.2, 4.4, 5.4), role="body")
    m.cube("body", (-7.2, 4.2, 0.4), (14.4, 4.2, 5.4), role="body")
    m.cube("body", (-6.4, 4.3, 5.4), (12.8, 3.8, 5.4), role="body")
    m.cube("body", (-5.6, 3.0, -12.0), (11.2, 1.4, 21.0), role="belly")

    # Massive spiked chelicerae pincer arms & serrated snapping claws!
    for side, arm_bn, claw_bn in (
        (1, "pincer_arm_right", "pincer_claw_right"),
        (-1, "pincer_arm_left", "pincer_claw_left"),
    ):
        mir = side < 0
        cx = side * 3.5
        m.cube(arm_bn, (cx - 1.5, 4.4, -24.4), (3.0, 2.8, 10.2), role="body", mirror=mir)
        m.cube(arm_bn, (cx - 1.1, 6.8, -23.0), (2.2, 1.0, 7.5), role="accent", inflate=-0.16, mirror=mir)
        # Pincer claw base + outer curved pincer finger + inner serrated pincer jaw!
        m.cube(claw_bn, (cx - 1.8, 4.2, -28.6), (3.6, 3.0, 5.2), role="body", mirror=mir, tag="claw_edge")
        # Outer fixed pincer blade
        ox_out = (cx + 0.2) if side > 0 else (cx - 1.8)
        m.cube(claw_bn, (ox_out, 4.6, -36.8), (1.6, 2.0, 8.8), role="horn", inflate=-0.12, mirror=mir,
               pivot=(cx + side * 1.0, 5.6, -28.2), rotation=(0, side * -12, 0))
        # Inner movable pincer blade + serration spikes
        ox_in = (cx - 1.8) if side > 0 else (cx + 0.2)
        m.cube(claw_bn, (ox_in, 4.6, -36.2), (1.4, 1.8, 8.2), role="horn", inflate=-0.16, mirror=mir,
               pivot=(cx - side * 1.0, 5.5, -28.2), rotation=(0, side * 16, 0))

    # 3 pairs of armored walking legs
    for lname, zpos in (("leg_1", -10.0), ("leg_2", -6.0), ("leg_3", -2.0)):
        for side, suf in ((1, "right"), (-1, "left")):
            bn = f"{lname}_{suf}"
            mir = side < 0
            ox1 = 6.2 if side > 0 else -13.4
            m.cube(bn, (ox1, 4.2, zpos - 1.0), (7.2, 1.8, 2.0), role="body", inflate=-0.1, mirror=mir)
            ox2 = 12.6 if side > 0 else -17.8
            m.cube(bn, (ox2, 3.6, zpos - 0.8), (5.2, 1.4, 1.6), role="dark", inflate=-0.18, mirror=mir,
                   pivot=(side * 13.0, 4.8, zpos), rotation=(0, 0, side * -20))

    # Broad oar-like swimming paddles (iconic eurypterid swimming legs!)
    for side, bn in ((1, "paddle_right"), (-1, "paddle_left")):
        mir = side < 0
        ox1 = 6.8 if side > 0 else -14.2
        m.cube(bn, (ox1, 4.6, 1.2), (7.4, 1.8, 3.6), role="body", mirror=mir)
        ox2 = 13.6 if side > 0 else -24.2
        m.cube(bn, (ox2, 4.7, 0.4), (10.6, 1.3, 5.4), role="fin", inflate=-0.14, mirror=mir)

    # Tapered segmented metasoma tail + broad spear-blade telson tail paddle!
    m.cube("tail_1", (-5.2, 4.4, 9.8), (10.4, 3.4, 6.4), role="body")
    m.cube("tail_1", (-4.4, 4.5, 16.0), (8.8, 3.2, 6.4), role="body")
    m.cube("tail_2", (-3.5, 4.6, 21.8), (7.0, 2.8, 6.4), role="body")
    m.cube("tail_2", (-2.8, 4.7, 28.0), (5.6, 2.5, 6.4), role="body")
    # Broad spear-shaped telson paddle with raised central keel!
    m.cube("tail_3", (-2.2, 4.8, 33.8), (4.4, 2.2, 5.2), role="body")
    m.cube("tail_3", (-4.0, 5.0, 38.2), (8.0, 1.4, 7.6), role="fin", inflate=-0.12)
    m.cube("tail_3", (-2.2, 5.2, 45.2), (4.4, 1.2, 5.6), role="fin", inflate=-0.18)
    m.cube("tail_3", (-0.8, 5.6, 37.5), (1.6, 1.6, 12.2), role="accent", inflate=-0.22)  # raised central telson spine!

    m.pack_uvs()

    male = Palette(
        dorsal=hex_rgb("#3e3522"), primary=hex_rgb("#5e5032"), secondary=hex_rgb("#9c8349"),
        belly=hex_rgb("#8c7c5c"), dark=hex_rgb("#1f1a10"), horn=hex_rgb("#d6bf7c"),
        accent=hex_rgb("#c49a42"), eye_iris=hex_rgb("#e89a24"), pattern="chitin", seed=3501,
    )
    female = Palette(
        dorsal=hex_rgb("#483d28"), primary=hex_rgb("#6c5c3b"), secondary=hex_rgb("#aa9054"),
        belly=hex_rgb("#968666"), dark=hex_rgb("#262014"), horn=hex_rgb("#ded090"),
        accent=hex_rgb("#cfa44c"), eye_iris=hex_rgb("#edb038"), pattern="chitin", seed=3502,
    )
    juvenile = Palette(
        dorsal=hex_rgb("#584c34"), primary=hex_rgb("#7e6d4a"), secondary=hex_rgb("#bca368"),
        belly=hex_rgb("#a69678"), dark=hex_rgb("#30281a"), horn=hex_rgb("#e5d8a2"),
        accent=hex_rgb("#dbb35c"), eye_iris=hex_rgb("#f0bc4a"), pattern="chitin", seed=3503,
    )
    abyssal = Palette(
        dorsal=hex_rgb("#221c30"), primary=hex_rgb("#352c4a"), secondary=hex_rgb("#389ca8"),
        belly=hex_rgb("#4c566e"), dark=hex_rgb("#120f1c"), horn=hex_rgb("#78e4ec"),
        accent=hex_rgb("#42ced8"), eye_iris=hex_rgb("#54f5ff"), pattern="chitin", seed=3504,
    )
    return m, {
        "male": male, "female": female,
        "male_sleeping": Palette(**{**male.__dict__, "is_sleeping": True}),
        "female_sleeping": Palette(**{**female.__dict__, "is_sleeping": True}),
        "juvenile": juvenile, "skeleton": make_skeleton_palette(3505), "abyssal": abyssal,
    }


def build_stethacanthus() -> Tuple[ModelBuilder, Dict[str, Palette]]:
    """54 sculpted cubes, 256x256. Sleek Carboniferous shark with hydrodynamic body, crisp gill slits,
    crescent shark tail, and sculpted organic anvil-brush dorsal fin (NO square checkerboard box!)."""
    m = ModelBuilder("stethacanthus", 256, 256, visible_w=4.8, visible_h=2.2)
    m.bone("root", None, (0, 0, 0))
    m.bone("body", "root", (0, 11.6, -2.0))
    m.bone("head", "body", (0, 11.6, -14.0))
    m.bone("jaw", "head", (0, 8.6, -16.0), rotation=(-4, 0, 0))
    m.bone("tail_1", "body", (0, 11.6, 10.0))
    m.bone("tail_2", "tail_1", (0, 11.6, 22.0))
    m.bone("tail_3", "tail_2", (0, 11.6, 34.0))
    m.bone("pelvic_fin_right", "tail_1", (3.5, 7.1, 14.0), rotation=(-4, 24, -14))
    m.bone("pelvic_fin_left", "tail_1", (-3.5, 7.1, 14.0), rotation=(-4, -24, 14))
    m.bone("pectoral_fin_right", "body", (5.0, 7.6, -7.0), rotation=(-6, 22, -14))
    m.bone("pectoral_fin_left", "body", (-5.0, 7.6, -7.0), rotation=(-6, -22, 14))

    # Streamlined fusiform shark torso + painted gill slits!
    m.cube("body", (-5.4, 7.4, -14.5), (10.8, 8.4, 25.0), role="body", tag="gill")
    m.cube("body", (-4.0, 15.2, -13.5), (8.0, 2.0, 22.5), role="body")
    m.cube("body", (-4.2, 5.8, -13.2), (8.4, 2.0, 22.0), role="belly")
    m.sym_cube("body", 5.6, 8.8, -12.0, 1.4, 5.6, 20.0, role="body", inflate=-0.1, tag="gill")
    # Sculpted authentic Stethacanthus "anvil / spine-brush" first dorsal fin (organic tapered pedestal + beveled denticle crown!)
    m.cube("body", (-1.1, 16.6, -7.2), (2.2, 7.2, 6.2), role="fin", inflate=-0.1,
           pivot=(0, 16.8, -4.0), rotation=(-14, 0, 0))                             # curved tapering fin stem
    m.cube("body", (-3.2, 22.8, -10.8), (6.4, 2.4, 11.6), role="body", tag="crest_bristle")  # flared beveled anvil crown
    m.cube("body", (-2.6, 24.8, -10.0), (5.2, 1.4, 9.8), role="horn", inflate=-0.12)        # fine ivory denticle brush pad!
    # Forward leading spine of the anvil fin
    m.cube("body", (-0.8, 16.6, -9.8), (1.6, 7.6, 2.2), role="horn", inflate=-0.22,
           pivot=(0, 16.8, -8.8), rotation=(-12, 0, 0))

    # Pointed predatory shark head + matching forehead denticle patch + underslung toothed jaw!
    m.cube("head", (-4.6, 8.2, -23.5), (9.2, 6.8, 10.2), role="body", tag="eye_head")
    m.cube("head", (-3.4, 14.6, -22.2), (6.8, 1.4, 8.2), role="horn", inflate=-0.12)  # matching cephalic denticle patch!
    m.cube("head", (-3.6, 9.2, -30.5), (7.2, 4.6, 7.6), role="body")                  # tapered shark snout
    m.cube("head", (-2.4, 9.8, -34.2), (4.8, 3.0, 4.2), role="body")                  # pointed shark nose tip
    for zt in (-28.0, -25.0, -22.0):
        m.sym_cube("head", 2.8, 8.0, zt, 1.0, 1.4, 1.0, role="tooth", inflate=-0.30)
    m.cube("jaw", (-3.2, 6.6, -27.2), (6.4, 2.2, 11.8), role="belly")

    # Tapered shark tail + second dorsal fin + asymmetric crescent heterocercal shark caudal fin!
    m.cube("tail_1", (-4.2, 8.2, 9.6), (8.4, 7.0, 13.0), role="body")
    m.cube("tail_1", (-3.0, 14.6, 10.2), (6.0, 1.4, 11.8), role="body")
    m.cube("tail_1", (-3.0, 7.0, 10.2), (6.0, 1.4, 11.8), role="belly")
    m.cube("tail_2", (-2.8, 9.2, 21.6), (5.6, 5.0, 13.0), role="body")
    m.cube("tail_2", (-0.8, 13.6, 24.5), (1.6, 4.6, 5.2), role="fin", inflate=-0.22,
           pivot=(0, 13.8, 26.5), rotation=(-28, 0, 0))                               # second dorsal fin
    m.cube("tail_3", (-1.6, 10.0, 33.6), (3.2, 3.6, 5.8), role="body")
    # Sweeping heterocercal shark tail (longer upper lobe, sleek lower lobe!)
    m.cube("tail_3", (-0.8, 11.6, 37.5), (1.6, 13.8, 5.6), role="fin", inflate=-0.22,
           pivot=(0, 12.0, 38.0), rotation=(-46, 0, 0))
    m.cube("tail_3", (-0.8, 2.8, 37.5), (1.6, 9.4, 4.6), role="fin", inflate=-0.24,
           pivot=(0, 11.2, 38.0), rotation=(44, 0, 0))

    # Sweeping curved pectoral & pelvic shark fins
    for side, bn in ((1, "pectoral_fin_right"), (-1, "pectoral_fin_left")):
        mir = side < 0
        ox1 = 4.6 if side > 0 else -14.8
        m.cube(bn, (ox1, 6.8, -9.8), (10.2, 1.6, 6.2), role="fin", inflate=-0.12, mirror=mir)
        ox2 = 13.8 if side > 0 else -20.8
        m.cube(bn, (ox2, 7.0, -8.4), (7.0, 1.2, 4.2), role="fin", inflate=-0.2, mirror=mir,
               pivot=(side * 14.0, 7.6, -7.0), rotation=(0, side * 14, 0))

    for side, bn in ((1, "pelvic_fin_right"), (-1, "pelvic_fin_left")):
        mir = side < 0
        ox1 = 3.2 if side > 0 else -9.6
        m.cube(bn, (ox1, 6.4, 12.2), (6.4, 1.3, 4.6), role="fin", inflate=-0.16, mirror=mir)

    m.pack_uvs()

    male = Palette(
        dorsal=hex_rgb("#344454"), primary=hex_rgb("#54687a"), secondary=hex_rgb("#8296a6"),
        belly=hex_rgb("#e0e6ea"), dark=hex_rgb("#1c2630"), horn=hex_rgb("#dcd4be"),
        accent=hex_rgb("#6d8294"), eye_iris=hex_rgb("#e8b030"), pattern="marine", seed=3601,
    )
    female = Palette(
        dorsal=hex_rgb("#3e4e5e"), primary=hex_rgb("#607486"), secondary=hex_rgb("#8fa2b2"),
        belly=hex_rgb("#e6ebee"), dark=hex_rgb("#222e38"), horn=hex_rgb("#e2dac6"),
        accent=hex_rgb("#788da0"), eye_iris=hex_rgb("#edb83c"), pattern="marine", seed=3602,
    )
    juvenile = Palette(
        dorsal=hex_rgb("#4a5c6c"), primary=hex_rgb("#6e8294"), secondary=hex_rgb("#9eb2c2"),
        belly=hex_rgb("#ecf0f2"), dark=hex_rgb("#2a3742"), horn=hex_rgb("#e8e2d0"),
        accent=hex_rgb("#869cae"), eye_iris=hex_rgb("#f0c24c"), pattern="marine", seed=3603,
    )
    abyssal = Palette(
        dorsal=hex_rgb("#182230"), primary=hex_rgb("#2a3a52"), secondary=hex_rgb("#4e7694"),
        belly=hex_rgb("#98b4c8"), dark=hex_rgb("#0d131c"), horn=hex_rgb("#b8e4f0"),
        accent=hex_rgb("#3e6280"), eye_iris=hex_rgb("#5ce2ff"), pattern="marine", seed=3604,
    )
    return m, {
        "male": male, "female": female,
        "male_sleeping": Palette(**{**male.__dict__, "is_sleeping": True}),
        "female_sleeping": Palette(**{**female.__dict__, "is_sleeping": True}),
        "juvenile": juvenile, "skeleton": make_skeleton_palette(3605), "abyssal": abyssal,
    }


def build_koolasuchus() -> Tuple[ModelBuilder, Dict[str, Palette]]:
    """58 sculpted cubes, 256x256. Giant Cretaceous Antarctic temnospondyl amphibian:
    massive ultra-wide flattened horseshoe ambush head, raised periscopic eyes, sinuous undulating
    finned swimming tail, sprawled webbed salamander feet!"""
    m = ModelBuilder("koolasuchus", 256, 256, visible_w=4.5, visible_h=1.4)
    m.bone("root", None, (0, 0, 0))
    m.bone("body", "root", (0, 8.7, -2.0))
    m.bone("head", "body", (0, 9.2, -13.0))
    m.bone("jaw", "head", (0, 7.2, -14.0), rotation=(1, 0, 0))
    m.bone("tail_1", "body", (0, 8.7, 9.0), rotation=(0, 10, 0))
    m.bone("tail_2", "tail_1", (0, 8.7, 20.0), rotation=(0, -14, 0))
    m.bone("tail_3", "tail_2", (0, 8.7, 32.0), rotation=(0, 12, 0))
    m.bone("front_leg_right", "body", (6.0, 7.2, -9.0), rotation=(0, 12, -10))
    m.bone("front_shin_right", "front_leg_right", (10.0, 7.2, -9.0), rotation=(-8, 0, 0))
    m.bone("front_foot_right", "front_shin_right", (10.0, 3.2, -9.0), rotation=(8, 10, 0))
    m.bone("front_leg_left", "body", (-6.0, 7.2, -9.0), rotation=(0, -12, 10))
    m.bone("front_shin_left", "front_leg_left", (-10.0, 7.2, -9.0), rotation=(-8, 0, 0))
    m.bone("front_foot_left", "front_shin_left", (-10.0, 3.2, -9.0), rotation=(8, -10, 0))
    m.bone("hind_leg_right", "body", (6.0, 7.2, 6.0), rotation=(0, -14, -10))
    m.bone("hind_shin_right", "hind_leg_right", (10.0, 7.2, 6.0), rotation=(8, 0, 0))
    m.bone("hind_foot_right", "hind_shin_right", (10.0, 3.2, 6.0), rotation=(-8, 10, 0))
    m.bone("hind_leg_left", "body", (-6.0, 7.2, 6.0), rotation=(0, 14, 10))
    m.bone("hind_shin_left", "hind_leg_left", (-10.0, 7.2, 6.0), rotation=(8, 0, 0))
    m.bone("hind_foot_left", "hind_shin_left", (-10.0, 3.2, 6.0), rotation=(-8, -10, 0))

    # Broad low-slung chunky salamander body + subtle lateral skin fold
    m.cube("body", (-6.2, 4.8, -13.0), (12.4, 6.8, 22.8), role="body")
    m.cube("body", (-4.8, 11.2, -12.0), (9.6, 1.6, 20.6), role="body")
    m.cube("body", (-5.0, 3.6, -11.5), (10.0, 1.6, 19.8), role="belly")
    m.sym_cube("body", 6.5, 6.0, -10.5, 1.4, 4.4, 18.0, role="body", inflate=-0.1)

    # Signature Koolasuchus ULTRA-WIDE FLATTENED HORSESHOE HEAD (wider than the body!)
    m.cube("head", (-8.2, 7.0, -21.2), (16.4, 4.2, 9.2), role="body")              # massive wide rear skull cheeks!
    m.cube("head", (-7.0, 7.2, -27.5), (14.0, 3.6, 7.2), role="body")              # broad parabolic mid-snout
    m.cube("head", (-5.2, 7.4, -31.2), (10.4, 3.0, 4.2), role="body")              # wide rounded horseshoe front lip!
    m.cube("head", (-6.2, 10.8, -23.5), (12.4, 1.3, 10.5), role="body")
    # Prominent raised periscopic amphibian eye-turrets on top of the flat skull!
    m.sym_cube("head", 4.6, 10.6, -24.5, 2.6, 2.2, 3.2, role="body")
    m.sym_cube("head", 5.2, 11.2, -24.2, 1.4, 1.4, 1.8, role="eye", inflate=-0.16)
    # Wide articulated horseshoe lower jaw
    m.cube("jaw", (-7.2, 5.2, -21.5), (14.4, 2.2, 8.6), role="belly")
    m.cube("jaw", (-6.0, 5.4, -27.5), (12.0, 2.0, 6.8), role="belly")
    m.cube("jaw", (-4.4, 5.6, -30.6), (8.8, 1.8, 3.6), role="belly")

    # Undulating muscular salamander tail + tall dorsal & ventral swimming tail fin!
    m.cube("tail_1", (-4.8, 5.6, 8.6), (9.6, 5.8, 12.2), role="body")
    m.cube("tail_1", (-0.8, 10.8, 10.5), (1.6, 3.2, 10.0), role="fin", inflate=-0.22)
    m.cube("tail_2", (-3.2, 6.2, 19.6), (6.4, 4.6, 13.0), role="body")
    m.cube("tail_2", (-0.8, 10.4, 20.0), (1.6, 4.2, 12.2), role="fin", inflate=-0.24)
    m.cube("tail_2", (-0.8, 4.4, 21.0), (1.6, 2.4, 11.0), role="fin", inflate=-0.26)
    m.cube("tail_3", (-1.8, 6.8, 31.6), (3.6, 3.4, 11.5), role="body")
    m.cube("tail_3", (-0.8, 5.2, 32.0), (1.6, 8.4, 16.5), role="fin", inflate=-0.26)  # broad paddle amphibian tail fin!

    # Sprawling webbed amphibian legs touching Y=1.2..0.0 cleanly
    for side, u_bn, s_bn, f_bn, zpos in (
        (1, "front_leg_right", "front_shin_right", "front_foot_right", -9.0),
        (-1, "front_leg_left", "front_shin_left", "front_foot_left", -9.0),
        (1, "hind_leg_right", "hind_shin_right", "hind_foot_right", 6.0),
        (-1, "hind_leg_left", "hind_shin_left", "hind_foot_left", 6.0),
    ):
        ox_u = 5.6 if side > 0 else -11.2
        m.cube(u_bn, (ox_u, 5.6, zpos - 1.8), (5.6, 3.2, 3.6), role="body")
        cx = side * 10.0
        m.cube(s_bn, (cx - 1.6, 2.8, zpos - 1.6), (3.2, 5.2, 3.2), role="body")
        m.cube(f_bn, (cx - 2.2, 1.2, zpos - 3.0), (4.4, 1.8, 4.8), role="dark")

    m.pack_uvs()

    male = Palette(
        dorsal=hex_rgb("#354d3a"), primary=hex_rgb("#4f6e52"), secondary=hex_rgb("#7ea175"),
        belly=hex_rgb("#cfc8a6"), dark=hex_rgb("#1c2b20"), horn=hex_rgb("#e0d8bc"),
        accent=hex_rgb("#648a6a"), eye_iris=hex_rgb("#e8b22e"), pattern="amphibian", seed=3701,
    )
    female = Palette(
        dorsal=hex_rgb("#3f5642"), primary=hex_rgb("#5d7b5e"), secondary=hex_rgb("#8eb084"),
        belly=hex_rgb("#d6d0b0"), dark=hex_rgb("#223225"), horn=hex_rgb("#e4ddc4"),
        accent=hex_rgb("#729676"), eye_iris=hex_rgb("#edb83a"), pattern="amphibian", seed=3702,
    )
    juvenile = Palette(
        dorsal=hex_rgb("#4a664c"), primary=hex_rgb("#6c8e6c"), secondary=hex_rgb("#a0c294"),
        belly=hex_rgb("#dfd9be"), dark=hex_rgb("#283b2b"), horn=hex_rgb("#eae4ce"),
        accent=hex_rgb("#82a884"), eye_iris=hex_rgb("#f0c24a"), pattern="amphibian", seed=3703,
    )
    polar = Palette(
        dorsal=hex_rgb("#26445c"), primary=hex_rgb("#3e6888"), secondary=hex_rgb("#88bed8"),
        belly=hex_rgb("#d4e6f0"), dark=hex_rgb("#152838"), horn=hex_rgb("#e4f2f8"),
        accent=hex_rgb("#5a92b5"), eye_iris=hex_rgb("#f0c844"), pattern="amphibian", seed=3704,
    )
    return m, {
        "male": male, "female": female,
        "male_sleeping": Palette(**{**male.__dict__, "is_sleeping": True}),
        "female_sleeping": Palette(**{**female.__dict__, "is_sleeping": True}),
        "juvenile": juvenile, "skeleton": make_skeleton_palette(3705), "polar_blue": polar,
    }


def build_microposaurus() -> Tuple[ModelBuilder, Dict[str, Palette]]:
    """56 sculpted cubes, 256x256. Visually DISTINCT from Koolasuchus: slender long-snouted Triassic
    gharial-amphibian with narrow triangular ambush snout, exposed interlocking teeth, warm tiger-banded marsh skin!"""
    m = ModelBuilder("microposaurus", 256, 256, visible_w=4.5, visible_h=1.4)
    m.bone("root", None, (0, 0, 0))
    m.bone("body", "root", (0, 8.7, -2.0))
    m.bone("head", "body", (0, 9.2, -13.0))
    m.bone("jaw", "head", (0, 7.2, -14.0), rotation=(1, 0, 0))
    m.bone("tail_1", "body", (0, 8.7, 9.0), rotation=(0, -8, 0))
    m.bone("tail_2", "tail_1", (0, 8.7, 20.0), rotation=(0, 12, 0))
    m.bone("tail_3", "tail_2", (0, 8.7, 32.0), rotation=(0, -10, 0))
    m.bone("front_leg_right", "body", (5.0, 7.2, -9.0), rotation=(0, 12, -10))
    m.bone("front_shin_right", "front_leg_right", (9.0, 7.2, -9.0), rotation=(-8, 0, 0))
    m.bone("front_foot_right", "front_shin_right", (9.0, 3.2, -9.0), rotation=(8, 10, 0))
    m.bone("front_leg_left", "body", (-5.0, 7.2, -9.0), rotation=(0, -12, 10))
    m.bone("front_shin_left", "front_leg_left", (-9.0, 7.2, -9.0), rotation=(-8, 0, 0))
    m.bone("front_foot_left", "front_shin_left", (-9.0, 3.2, -9.0), rotation=(8, -10, 0))
    m.bone("hind_leg_right", "body", (5.0, 7.2, 6.0), rotation=(0, -14, -10))
    m.bone("hind_shin_right", "hind_leg_right", (9.0, 7.2, 6.0), rotation=(8, 0, 0))
    m.bone("hind_foot_right", "hind_shin_right", (9.0, 3.2, 6.0), rotation=(-8, 10, 0))
    m.bone("hind_leg_left", "body", (-5.0, 7.2, 6.0), rotation=(0, 14, 10))
    m.bone("hind_shin_left", "hind_leg_left", (-9.0, 7.2, 6.0), rotation=(8, 0, 0))
    m.bone("hind_foot_left", "hind_shin_left", (-9.0, 3.2, 6.0), rotation=(-8, -10, 0))

    # Sleeker, narrower crocodile-like Triassic amphibian torso with low dorsal ridge!
    m.cube("body", (-5.0, 5.2, -13.0), (10.0, 6.2, 22.8), role="body", tag="banded")
    m.cube("body", (-3.6, 11.0, -12.0), (7.2, 1.5, 20.6), role="body", tag="banded")
    m.cube("body", (-3.8, 4.0, -11.5), (7.6, 1.5, 19.6), role="belly")
    m.cube("body", (-0.8, 12.0, -10.0), (1.6, 1.4, 18.0), role="fin", inflate=-0.22)  # low sleek dorsal crest

    # Distinctly LONG, NARROW, TRIANGULAR gharial-amphibian ambush skull + interlocking fangs!
    m.cube("head", (-4.8, 7.4, -20.0), (9.6, 4.2, 7.8), role="body", tag="banded eye_head")  # triangular rear skull
    m.cube("head", (-3.2, 7.6, -27.2), (6.4, 3.2, 7.8), role="body", tag="banded")           # narrow tapering mid-snout
    m.cube("head", (-2.0, 7.8, -34.5), (4.0, 2.6, 8.0), role="body", tag="banded")           # slender gharial snout tip!
    m.cube("head", (-2.4, 8.0, -35.8), (4.8, 2.4, 2.2), role="body", tag="banded")           # flared nostril tip bulb!
    for zt in (-33.5, -30.5, -27.5, -24.5):
        m.sym_cube("head", 1.8, 6.6, zt, 1.0, 1.4, 1.0, role="tooth", inflate=-0.30)
    # Matching slender lower jaw
    m.cube("jaw", (-4.0, 5.8, -20.2), (8.0, 1.8, 7.2), role="belly")
    m.cube("jaw", (-2.6, 6.0, -27.2), (5.2, 1.6, 7.6), role="belly")
    m.cube("jaw", (-1.7, 6.2, -34.0), (3.4, 1.5, 7.4), role="belly")

    # Sleek tiger-banded swimming tail + tall streamlined tail fin!
    m.cube("tail_1", (-4.0, 6.0, 8.6), (8.0, 5.2, 12.2), role="body", tag="banded")
    m.cube("tail_1", (-0.8, 10.8, 9.6), (1.6, 3.0, 10.8), role="fin", inflate=-0.24)
    m.cube("tail_2", (-2.6, 6.6, 19.6), (5.2, 4.2, 13.0), role="body", tag="banded")
    m.cube("tail_2", (-0.8, 10.2, 20.0), (1.6, 3.8, 12.2), role="fin", inflate=-0.26)
    m.cube("tail_3", (-1.5, 7.2, 31.6), (3.0, 3.0, 11.2), role="body", tag="banded")
    m.cube("tail_3", (-0.8, 5.6, 32.0), (1.6, 7.6, 15.8), role="fin", inflate=-0.26)

    for side, u_bn, s_bn, f_bn, zpos in (
        (1, "front_leg_right", "front_shin_right", "front_foot_right", -9.0),
        (-1, "front_leg_left", "front_shin_left", "front_foot_left", -9.0),
        (1, "hind_leg_right", "hind_shin_right", "hind_foot_right", 6.0),
        (-1, "hind_leg_left", "hind_shin_left", "hind_foot_left", 6.0),
    ):
        ox_u = 4.6 if side > 0 else -9.8
        m.cube(u_bn, (ox_u, 5.8, zpos - 1.6), (5.2, 2.8, 3.2), role="body", tag="banded")
        cx = side * 9.0
        m.cube(s_bn, (cx - 1.4, 2.8, zpos - 1.4), (2.8, 5.0, 2.8), role="body", tag="banded")
        m.cube(f_bn, (cx - 2.0, 1.2, zpos - 2.8), (4.0, 1.6, 4.4), role="dark")

    m.pack_uvs()

    male = Palette(
        dorsal=hex_rgb("#5e482b"), primary=hex_rgb("#886b3e"), secondary=hex_rgb("#b89a5e"),
        belly=hex_rgb("#ded4b4"), dark=hex_rgb("#2b2114"), horn=hex_rgb("#eae2c8"),
        accent=hex_rgb("#9e7a44"), eye_iris=hex_rgb("#ea9f24"), pattern="amphibian", seed=3801,
    )
    female = Palette(
        dorsal=hex_rgb("#6b5434"), primary=hex_rgb("#987a4a"), secondary=hex_rgb("#c6aa6e"),
        belly=hex_rgb("#e4dabe"), dark=hex_rgb("#332718"), horn=hex_rgb("#eee6d0"),
        accent=hex_rgb("#ad8850"), eye_iris=hex_rgb("#eea832"), pattern="amphibian", seed=3802,
    )
    juvenile = Palette(
        dorsal=hex_rgb("#7c6440"), primary=hex_rgb("#ac8d5a"), secondary=hex_rgb("#d6bc82"),
        belly=hex_rgb("#ebe2ca"), dark=hex_rgb("#3e301e"), horn=hex_rgb("#f2ecd8"),
        accent=hex_rgb("#be9a62"), eye_iris=hex_rgb("#f0b442"), pattern="amphibian", seed=3803,
    )
    crimson = Palette(
        dorsal=hex_rgb("#682c22"), primary=hex_rgb("#944232"), secondary=hex_rgb("#c46d52"),
        belly=hex_rgb("#e4cbb6"), dark=hex_rgb("#301410"), horn=hex_rgb("#f0e2d0"),
        accent=hex_rgb("#b5563e"), eye_iris=hex_rgb("#f2b62c"), pattern="amphibian", seed=3804,
    )
    return m, {
        "male": male, "female": female,
        "male_sleeping": Palette(**{**male.__dict__, "is_sleeping": True}),
        "female_sleeping": Palette(**{**female.__dict__, "is_sleeping": True}),
        "juvenile": juvenile, "skeleton": make_skeleton_palette(3805), "crimson_mud": crimson,
    }


def build_aepyornis() -> Tuple[ModelBuilder, Dict[str, Palette]]:
    """56 sculpted cubes, 256x256. Colossal Elephant Bird (world's heaviest bird):
    massive rounded pear-shaped shaggy ratite torso, drooping plumage skirt, thick sturdy curved neck,
    heavy conical beak, colossal feathered thighs & pillar-like 3-toed scaly legs (ZERO polka-dots!)."""
    m = ModelBuilder("aepyornis", 256, 256, visible_w=3.5, visible_h=4.0)
    m.bone("root", None, (0, 0, 0))
    m.bone("body", "root", (0, 25.5, 1.0), rotation=(4, 0, 0))
    m.bone("neck_1", "body", (0, 26.0, -10.5), rotation=(10, 0, 0))
    m.bone("neck_2", "neck_1", (0, 35.0, -11.5), rotation=(6, 0, 0))
    m.bone("head", "neck_2", (0, 45.0, -12.0), rotation=(-18, 0, 0))
    m.bone("jaw", "head", (0, 43.5, -12.5), rotation=(1, 0, 0))
    m.bone("tail_1", "body", (0, 24.5, 12.0), rotation=(-26, 0, 0))
    m.bone("hind_leg_right", "root", (7.5, 24.0, 2.0), rotation=(-22, 0, 0))
    m.bone("hind_shin_right", "hind_leg_right", (7.5, 15.5, 2.0), rotation=(48, 0, 0))
    m.bone("hind_ankle_right", "hind_shin_right", (7.5, 7.6, 2.0), rotation=(-38, 0, 0))
    m.bone("hind_foot_right", "hind_ankle_right", (7.5, 0.4, 2.0), rotation=(12, 0, 0))
    m.bone("hind_leg_left", "root", (-7.5, 24.0, 2.0), rotation=(-22, 0, 0))
    m.bone("hind_shin_left", "hind_leg_left", (-7.5, 15.5, 2.0), rotation=(48, 0, 0))
    m.bone("hind_ankle_left", "hind_shin_left", (-7.5, 7.6, 2.0), rotation=(-38, 0, 0))
    m.bone("hind_foot_left", "hind_ankle_left", (-7.5, 0.4, 2.0), rotation=(12, 0, 0))

    # Massive rounded pear-shaped shaggy ratite torso (layered spherical volume, NO flat box!)
    m.cube("body", (-8.8, 17.8, -10.2), (17.6, 14.8, 22.0), role="body")
    m.cube("body", (-7.0, 31.8, -8.8), (14.0, 2.8, 18.8), role="body")             # arched feathered back
    m.cube("body", (-5.0, 34.0, -6.5), (10.0, 1.8, 14.2), role="body")
    m.cube("body", (-7.2, 15.6, -8.6), (14.4, 2.6, 18.2), role="belly")            # plump rounded belly
    m.cube("body", (-6.8, 19.0, -12.4), (13.6, 11.4, 3.2), role="body")            # full proud chest front
    m.sym_cube("body", 9.2, 19.0, -7.8, 2.2, 11.2, 17.0, role="body", inflate=-0.1) # shaggy drooping side plumage!
    # Tiny vestigial shaggy wing tufts tucked at sides (authentic Elephant Bird!)
    m.sym_cube("body", 9.6, 22.5, -5.0, 1.4, 5.2, 6.2, role="mane", inflate=-0.16, rotation=(14, 6, 8))

    # Thick, sturdy, heavily feathered Elephant Bird neck!
    m.cube("neck_1", (-4.4, 25.4, -14.2), (8.8, 10.6, 7.6), role="body")
    m.cube("neck_1", (-3.2, 26.2, -15.0), (6.4, 8.8, 1.4), role="body", tag="throat")
    m.cube("neck_2", (-3.4, 34.6, -14.6), (6.8, 10.8, 6.4), role="body")
    m.cube("neck_2", (-2.4, 35.4, -15.2), (4.8, 8.8, 1.2), role="body", tag="throat")

    # Heavy broad-billed Elephant Bird skull + bristled crown + stout conical horn beak!
    m.cube("head", (-3.2, 43.4, -17.2), (6.4, 4.8, 6.8), role="body", tag="eye_head")
    m.cube("head", (-2.4, 47.6, -16.4), (4.8, 1.3, 5.4), role="mane")              # shaggy feathered crown
    m.cube("head", (-1.8, 44.0, -22.2), (3.6, 2.8, 5.6), role="beak_gold")         # stout heavy conical beak
    m.cube("head", (-1.2, 43.8, -24.4), (2.4, 2.0, 2.6), role="beak_gold", inflate=-0.14,
           pivot=(0, 44.8, -22.0), rotation=(10, 0, 0))
    m.cube("jaw", (-1.6, 42.6, -21.8), (3.2, 1.6, 9.6), role="beak_gold", inflate=-0.12)

    # Bushy drooping shaggy ratite rump tail plume
    m.cube("tail_1", (-5.4, 19.6, 11.2), (10.8, 7.6, 6.2), role="body")
    m.cube("tail_1", (-3.8, 18.0, 16.4), (7.6, 5.4, 3.8), role="mane")

    # Colossal pillar-like feathered thighs + heavy scaly ratite shins + broad 3-toed feet!
    for side, u_bn, s_bn, a_bn, f_bn in (
        (1, "hind_leg_right", "hind_shin_right", "hind_ankle_right", "hind_foot_right"),
        (-1, "hind_leg_left", "hind_shin_left", "hind_ankle_left", "hind_foot_left"),
    ):
        cx = side * 7.5
        m.cube(u_bn, (cx - 3.2, 15.0, -1.6), (6.4, 10.2, 7.2), role="body")        # colossal feathered drumstick!
        m.cube(s_bn, (cx - 2.2, 7.2, -0.4), (4.4, 9.2, 4.8), role="body", tag="leg_scale")
        m.cube(a_bn, (cx - 1.9, 0.4, -0.2), (3.8, 8.0, 4.2), role="body", tag="leg_scale")
        m.cube(f_bn, (cx - 2.4, 0.0, -1.2), (4.8, 1.8, 4.6), role="body", tag="leg_scale")
        for tx, yaw, tlen in ((-1.8, 22, 4.4), (0.0, 0, 5.4), (1.8, -22, 4.4)):
            m.cube(f_bn, (cx + tx - 0.8, 0.0, -1.0 - tlen), (1.6, 1.5, tlen), role="body",
                   tag="leg_scale", pivot=(cx + tx, 0.7, -1.0), rotation=(0, yaw, 0))
            m.cube(f_bn, (cx + tx - 0.6, 0.0, -1.0 - tlen - 1.4), (1.2, 1.2, 1.8), role="claw", inflate=-0.22,
                   pivot=(cx + tx, 0.6, -1.0), rotation=(0, yaw, 0))

    m.pack_uvs()

    male = Palette(
        dorsal=hex_rgb("#4c3523"), primary=hex_rgb("#6e4f35"), secondary=hex_rgb("#9a7652"),
        belly=hex_rgb("#c6ad8a"), dark=hex_rgb("#261a11"), horn=hex_rgb("#dcd0b4"),
        accent=hex_rgb("#8c7c64"), eye_iris=hex_rgb("#e0a02c"), pattern="ratite", seed=3901,
    )
    female = Palette(
        dorsal=hex_rgb("#5a422e"), primary=hex_rgb("#7e5e42"), secondary=hex_rgb("#aa8762"),
        belly=hex_rgb("#d0b998"), dark=hex_rgb("#2f2217"), horn=hex_rgb("#e2d7be"),
        accent=hex_rgb("#96866e"), eye_iris=hex_rgb("#e5aa38"), pattern="ratite", seed=3902,
    )
    juvenile = Palette(
        dorsal=hex_rgb("#6e543e"), primary=hex_rgb("#947354"), secondary=hex_rgb("#be9c78"),
        belly=hex_rgb("#dcc7a8"), dark=hex_rgb("#3b2c20"), horn=hex_rgb("#e8dfd0"),
        accent=hex_rgb("#a6967e"), eye_iris=hex_rgb("#eab448"), pattern="ratite", seed=3903,
    )
    red = Palette(
        dorsal=hex_rgb("#6e2e1d"), primary=hex_rgb("#9a452b"), secondary=hex_rgb("#c9704a"),
        belly=hex_rgb("#e0bea0"), dark=hex_rgb("#36150d"), horn=hex_rgb("#e8dac0"),
        accent=hex_rgb("#8f6f58"), eye_iris=hex_rgb("#f0a828"), pattern="ratite", seed=3904,
    )
    return m, {
        "male": male, "female": female,
        "male_sleeping": Palette(**{**male.__dict__, "is_sleeping": True}),
        "female_sleeping": Palette(**{**female.__dict__, "is_sleeping": True}),
        "juvenile": juvenile, "skeleton": make_skeleton_palette(3905), "madagascar_red": red,
    }


def build_dinornis() -> Tuple[ModelBuilder, Dict[str, Palette]]:
    """58 sculpted cubes, 256x256. Visually DISTINCT from Aepyornis: towering slender Giant Moa
    with graceful 3-segment long curved neck, small delicate pointed head, sleeker teardrop body,
    long striding legs, and olive-taupe frosted New Zealand flax plumage!"""
    m = ModelBuilder("dinornis", 256, 256, visible_w=3.2, visible_h=4.6)
    m.bone("root", None, (0, 0, 0))
    m.bone("body", "root", (0, 26.6, 1.0), rotation=(6, 0, 0))
    m.bone("neck_1", "body", (0, 27.1, -8.5), rotation=(10, 0, 0))
    m.bone("neck_2", "neck_1", (0, 36.1, -10.0), rotation=(6, 0, 0))
    m.bone("neck_3", "neck_2", (0, 46.1, -11.0), rotation=(4, 0, 0))
    m.bone("head", "neck_3", (0, 55.6, -11.5), rotation=(-22, 0, 0))
    m.bone("jaw", "head", (0, 54.1, -12.0), rotation=(1, 0, 0))
    m.bone("tail_1", "body", (0, 26.1, 10.0), rotation=(-22, 0, 0))
    m.bone("hind_leg_right", "root", (6.0, 25.6, 2.0), rotation=(-22, 0, 0))
    m.bone("hind_shin_right", "hind_leg_right", (6.0, 17.8, 2.0), rotation=(48, 0, 0))
    m.bone("hind_ankle_right", "hind_shin_right", (6.0, 9.2, 2.0), rotation=(-38, 0, 0))
    m.bone("hind_foot_right", "hind_ankle_right", (6.0, 0.4, 2.0), rotation=(12, 0, 0))
    m.bone("hind_leg_left", "root", (-6.0, 25.6, 2.0), rotation=(-22, 0, 0))
    m.bone("hind_shin_left", "hind_leg_left", (-6.0, 17.8, 2.0), rotation=(48, 0, 0))
    m.bone("hind_ankle_left", "hind_shin_left", (-6.0, 9.2, 2.0), rotation=(-38, 0, 0))
    m.bone("hind_foot_left", "hind_ankle_left", (-6.0, 0.4, 2.0), rotation=(12, 0, 0))

    # Sleeker, athletic teardrop Moa body (distinctly trimmer than massive Aepyornis!)
    m.cube("body", (-6.8, 20.6, -8.8), (13.6, 12.2, 18.8), role="body")
    m.cube("body", (-5.2, 32.0, -7.6), (10.4, 2.4, 16.0), role="body")
    m.cube("body", (-5.4, 18.8, -7.4), (10.8, 2.2, 15.6), role="belly")
    m.cube("body", (-5.0, 21.8, -10.8), (10.0, 9.4, 2.6), role="body")
    m.sym_cube("body", 7.2, 21.6, -6.6, 1.8, 9.2, 14.5, role="body", inflate=-0.1)

    # Tall graceful slender 3-segment Moa neck!
    m.cube("neck_1", (-3.2, 26.6, -11.6), (6.4, 10.4, 6.2), role="body")
    m.cube("neck_1", (-2.2, 27.2, -12.2), (4.4, 8.8, 1.2), role="body", tag="throat")
    m.cube("neck_2", (-2.6, 35.6, -12.6), (5.2, 11.2, 5.2), role="body")
    m.cube("neck_2", (-1.8, 36.2, -13.1), (3.6, 9.4, 1.1), role="body", tag="throat")
    m.cube("neck_3", (-2.2, 45.6, -13.2), (4.4, 10.6, 4.6), role="body")
    m.cube("neck_3", (-1.5, 46.2, -13.7), (3.0, 8.8, 1.0), role="body", tag="throat")

    # Small delicate pointed Moa head!
    m.cube("head", (-2.4, 54.4, -16.0), (4.8, 3.8, 5.6), role="body", tag="eye_head")
    m.cube("head", (-1.8, 57.6, -15.4), (3.6, 1.1, 4.4), role="mane")
    m.cube("head", (-1.3, 54.8, -20.6), (2.6, 2.1, 5.0), role="beak_gold")
    m.cube("jaw", (-1.1, 53.6, -20.2), (2.2, 1.2, 8.4), role="beak_gold", inflate=-0.14)

    # Shaggy tufted Moa tail plume
    m.cube("tail_1", (-4.2, 22.0, 9.4), (8.4, 6.2, 5.8), role="body")
    m.cube("tail_1", (-2.8, 20.8, 14.4), (5.6, 4.2, 3.6), role="mane")

    # Long agile striding Moa legs
    for side, u_bn, s_bn, a_bn, f_bn in (
        (1, "hind_leg_right", "hind_shin_right", "hind_ankle_right", "hind_foot_right"),
        (-1, "hind_leg_left", "hind_shin_left", "hind_ankle_left", "hind_foot_left"),
    ):
        cx = side * 6.0
        m.cube(u_bn, (cx - 2.4, 17.2, -1.0), (4.8, 9.4, 5.6), role="body")
        m.cube(s_bn, (cx - 1.6, 8.8, 0.2), (3.2, 9.8, 3.6), role="body", tag="leg_scale")
        m.cube(a_bn, (cx - 1.4, 0.4, 0.4), (2.8, 9.4, 3.2), role="body", tag="leg_scale")
        m.cube(f_bn, (cx - 1.8, 0.0, -0.6), (3.6, 1.5, 3.8), role="body", tag="leg_scale")
        for tx, yaw, tlen in ((-1.4, 22, 4.0), (0.0, 0, 4.8), (1.4, -22, 4.0)):
            m.cube(f_bn, (cx + tx - 0.65, 0.0, -0.5 - tlen), (1.3, 1.3, tlen), role="body",
                   tag="leg_scale", pivot=(cx + tx, 0.6, -0.5), rotation=(0, yaw, 0))
            m.cube(f_bn, (cx + tx - 0.55, 0.0, -0.5 - tlen - 1.2), (1.1, 1.1, 1.6), role="claw", inflate=-0.24,
                   pivot=(cx + tx, 0.5, -0.5), rotation=(0, yaw, 0))

    m.pack_uvs()

    male = Palette(
        dorsal=hex_rgb("#52513d"), primary=hex_rgb("#747258"), secondary=hex_rgb("#a8a484"),
        belly=hex_rgb("#d6d2bc"), dark=hex_rgb("#2a291f"), horn=hex_rgb("#e4dec6"),
        accent=hex_rgb("#8f8a74"), eye_iris=hex_rgb("#e5aa30"), pattern="ratite", seed=4001,
    )
    female = Palette(
        dorsal=hex_rgb("#5e5a46"), primary=hex_rgb("#847e64"), secondary=hex_rgb("#b8b292"),
        belly=hex_rgb("#dedac6"), dark=hex_rgb("#322f24"), horn=hex_rgb("#eae4ce"),
        accent=hex_rgb("#9a947e"), eye_iris=hex_rgb("#eab23e"), pattern="ratite", seed=4002,
    )
    juvenile = Palette(
        dorsal=hex_rgb("#706b56"), primary=hex_rgb("#989278"), secondary=hex_rgb("#cac4a6"),
        belly=hex_rgb("#e6e2d2"), dark=hex_rgb("#3e3b2e"), horn=hex_rgb("#efeadd"),
        accent=hex_rgb("#aba48e"), eye_iris=hex_rgb("#edb94c"), pattern="ratite", seed=4003,
    )
    alpine = Palette(
        dorsal=hex_rgb("#88949e"), primary=hex_rgb("#b6c2cc"), secondary=hex_rgb("#e6edf2"),
        belly=hex_rgb("#f5f8fa"), dark=hex_rgb("#48525c"), horn=hex_rgb("#e8e2cc"),
        accent=hex_rgb("#7c8a96"), eye_iris=hex_rgb("#58bce0"), pattern="ratite", seed=4004,
    )
    return m, {
        "male": male, "female": female,
        "male_sleeping": Palette(**{**male.__dict__, "is_sleeping": True}),
        "female_sleeping": Palette(**{**female.__dict__, "is_sleeping": True}),
        "juvenile": juvenile, "skeleton": make_skeleton_palette(4005), "alpine_snow": alpine,
    }


def build_pachygalosaurus() -> Tuple[ModelBuilder, Dict[str, Palette]]:
    """78 sculpted cubes, 256x256. Hybrid (Pachycephalosaurus x Megalosaurus): cohesive armored bipedal
    predator-ram with smooth polished ivory battering-ram dome, symmetrical spiked hornlet frill,
    toothed carnivore jaws, dorsal osteoderm armor plates, clawed arms, powerful theropod legs
    (NO garish neon plastic colors!)."""
    m = ModelBuilder("pachygalosaurus", 256, 256, visible_w=5.5, visible_h=3.6)
    m.bone("root", None, (0, 0, 0))
    m.bone("body", "root", (0, 24.7, 3.0))
    m.bone("chest", "body", (0, 24.7, -2.0), rotation=(4, 0, 0))
    m.bone("neck_1", "chest", (0, 24.2, -7.0), rotation=(-14, 0, 0))
    m.bone("neck_2", "neck_1", (0, 26.2, -14.0), rotation=(-14, 0, 0))
    m.bone("head", "neck_2", (0, 28.2, -20.0), rotation=(24, 0, 0))
    m.bone("jaw", "head", (0, 24.2, -21.0), rotation=(2, 0, 0))
    m.bone("frill", "head", (0, 31.7, -20.0), rotation=(24, 0, 0))
    m.bone("arm_right", "chest", (6.5, 21.7, -10.5), rotation=(24, 0, -8))
    m.bone("forearm_right", "arm_right", (6.5, 15.7, -10.5), rotation=(-42, 0, 0))
    m.bone("arm_left", "chest", (-6.5, 21.7, -10.5), rotation=(24, 0, 8))
    m.bone("forearm_left", "arm_left", (-6.5, 15.7, -10.5), rotation=(-42, 0, 0))
    m.bone("tail_1", "body", (0, 25.2, 10.0), rotation=(-2, 0, 0))
    m.bone("tail_2", "tail_1", (0, 25.2, 21.0), rotation=(-1, 0, 0))
    m.bone("tail_3", "tail_2", (0, 25.2, 33.0))
    m.bone("tail_4", "tail_3", (0, 25.2, 46.0), rotation=(1, 0, 0))
    m.bone("hind_leg_right", "root", (7.0, 25.2, 3.0), rotation=(-22, 0, 0))
    m.bone("hind_shin_right", "hind_leg_right", (7.0, 16.1, 3.0), rotation=(48, 0, 0))
    m.bone("hind_ankle_right", "hind_shin_right", (7.0, 7.5, 3.0), rotation=(-38, 0, 0))
    m.bone("hind_foot_right", "hind_ankle_right", (7.0, 0.3, 3.0), rotation=(12, 0, 0))
    m.bone("hind_leg_left", "root", (-7.0, 25.2, 3.0), rotation=(-22, 0, 0))
    m.bone("hind_shin_left", "hind_leg_left", (-7.0, 16.1, 3.0), rotation=(48, 0, 0))
    m.bone("hind_ankle_left", "hind_shin_left", (-7.0, 7.5, 3.0), rotation=(-38, 0, 0))
    m.bone("hind_foot_left", "hind_ankle_left", (-7.0, 0.3, 3.0), rotation=(12, 0, 0))

    # Muscular bipedal theropod hip & ribcage + crisp dorsal osteoderm armor plates!
    m.cube("body", (-6.8, 19.2, -3.0), (13.6, 12.2, 14.5), role="body")
    m.cube("body", (-5.0, 30.8, -2.0), (10.0, 2.0, 12.5), role="body")
    m.cube("body", (-5.2, 17.6, -1.8), (10.4, 2.0, 11.8), role="belly")
    for zs in (-1.0, 4.5, 9.5):
        m.cube("body", (-1.4, 32.2, zs), (2.8, 2.4, 3.2), role="body", tag="scute",
               pivot=(0, 32.4, zs + 1.6), rotation=(-14, 0, 0))

    m.cube("chest", (-6.4, 19.4, -14.2), (12.8, 11.6, 12.5), role="body")
    m.cube("chest", (-4.8, 30.4, -13.2), (9.6, 1.8, 10.8), role="body")
    m.cube("chest", (-4.8, 17.8, -13.0), (9.6, 2.0, 10.5), role="belly")
    for zs in (-11.5, -6.5):
        m.cube("chest", (-1.4, 31.6, zs), (2.8, 2.6, 3.2), role="body", tag="scute",
               pivot=(0, 31.8, zs + 1.6), rotation=(-16, 0, 0))

    # Thick armored ramming neck!
    m.cube("neck_1", (-4.4, 21.8, -15.0), (8.8, 7.8, 9.2), role="body")
    m.cube("neck_1", (-1.2, 29.0, -13.2), (2.4, 2.2, 3.2), role="body", tag="scute")
    m.cube("neck_2", (-3.8, 23.8, -21.2), (7.6, 7.2, 8.2), role="body")
    m.cube("neck_2", (-1.2, 30.4, -19.2), (2.4, 2.0, 2.8), role="body", tag="scute")

    # Iconic smooth polished ivory Pachycephalosaurus battering-ram dome + fierce predator snout!
    m.cube("head", (-4.6, 25.4, -27.8), (9.2, 6.4, 9.2), role="body", tag="eye_head")
    # Smooth sculpted 3-tier bone-ivory ram dome!
    m.cube("head", (-4.8, 31.0, -28.6), (9.6, 3.2, 9.2), role="body", tag="dome")
    m.cube("head", (-3.8, 33.8, -27.6), (7.6, 2.2, 7.2), role="body", tag="dome")
    m.cube("head", (-2.6, 35.6, -26.4), (5.2, 1.4, 4.8), role="body", tag="dome")
    # Fierce toothed theropod predator snout!
    m.cube("head", (-3.2, 25.8, -36.8), (6.4, 4.8, 9.8), role="body")
    m.cube("head", (-2.4, 30.0, -35.4), (4.8, 1.2, 8.2), role="body")
    # Small nasal hornlet bosses along snout bridge
    for zn in (-35.2, -31.8):
        m.cube("head", (-0.9, 30.8, zn), (1.8, 1.5, 1.8), role="horn", inflate=-0.16)
    for zt in (-35.6, -32.8, -30.0):
        m.sym_cube("head", 2.5, 24.6, zt, 1.0, 1.8, 1.1, role="tooth", inflate=-0.26)
    # Articulated lower predator jaw
    m.cube("jaw", (-3.0, 23.0, -35.8), (6.0, 2.6, 15.8), role="belly")

    # Symmetrical spiked Pachycephalosaur bone frill shelf & crown hornlets!
    m.cube("frill", (-5.4, 30.8, -21.2), (10.8, 2.6, 4.4), role="body", tag="dome")
    # 5 crisp symmetrical outward-pointing osteoderm spikes along the rear frill rim!
    m.cube("frill", (-0.9, 32.0, -17.4), (1.8, 1.8, 3.8), role="horn", inflate=-0.16,
           pivot=(0, 32.8, -18.5), rotation=(-14, 0, 0), tag="tip")
    m.sym_cube("frill", 3.2, 31.8, -17.6, 1.6, 1.6, 4.2, role="horn", inflate=-0.16, rotation=(-10, 24, 0), tag="tip")
    m.sym_cube("frill", 5.6, 31.4, -19.2, 1.6, 1.6, 4.2, role="horn", inflate=-0.16, rotation=(-6, 52, 0), tag="tip")

    # Clawed theropod arms
    for side, a_bn, fa_bn in (
        (1, "arm_right", "forearm_right"),
        (-1, "arm_left", "forearm_left"),
    ):
        cx = side * 6.5
        m.cube(a_bn, (cx - 1.5, 15.2, -12.0), (3.0, 7.2, 3.2), role="body")
        m.cube(fa_bn, (cx - 1.2, 10.0, -11.6), (2.4, 6.2, 2.6), role="body")
        for x_off in (-0.6, 0.6):
            m.cube(fa_bn, (cx + x_off - 0.5, 8.2, -12.4), (1.0, 2.4, 1.2), role="claw", inflate=-0.24,
                   pivot=(cx + x_off, 10.2, -11.4), rotation=(24, 0, 0))

    # Muscular 4-segment armored counterbalancing tail with crisp dorsal scutes!
    for bn, z0, length, w, h, n_sc in (
        ("tail_1",  9.5, 12.8, 9.6, 9.0, 2),
        ("tail_2", 20.5, 13.8, 7.2, 6.8, 2),
        ("tail_3", 32.5, 14.8, 5.0, 4.8, 2),
        ("tail_4", 45.5, 14.5, 3.0, 3.0, 1),
    ):
        m.cube(bn, (-w * 0.5, 25.2 - h * 0.48, z0), (w, h, length), role="body")
        m.cube(bn, (-w * 0.36, 25.2 + h * 0.44, z0 + 0.5), (max(1.0, w * 0.72), 1.2, length - 1.0), role="body", inflate=-0.1)
        for si in range(n_sc):
            zs = z0 + 2.5 + si * 5.8
            sh = max(1.4, 2.4 - (z0 / 28.0))
            m.cube(bn, (-1.0, 25.2 + h * 0.52, zs), (2.0, sh, 2.8), role="body", tag="scute", inflate=-0.14)

    # Powerful athletic theropod hind legs + 3 clawed toes!
    for side, u_bn, s_bn, a_bn, f_bn in (
        (1, "hind_leg_right", "hind_shin_right", "hind_ankle_right", "hind_foot_right"),
        (-1, "hind_leg_left", "hind_shin_left", "hind_ankle_left", "hind_foot_left"),
    ):
        cx = side * 7.0
        m.cube(u_bn, (cx - 2.8, 15.6, -1.2), (5.6, 11.2, 8.2), role="body")
        m.cube(s_bn, (cx - 2.0, 7.2, 0.2), (4.0, 9.8, 5.0), role="body")
        m.cube(a_bn, (cx - 1.6, 0.4, 0.8), (3.2, 8.0, 3.6), role="body")
        m.cube(f_bn, (cx - 2.2, 0.0, -0.6), (4.4, 1.8, 4.4), role="body")
        for tx, yaw, tlen in ((-1.6, 18, 4.2), (0.0, 0, 5.2), (1.6, -18, 4.2)):
            m.cube(f_bn, (cx + tx - 0.7, 0.0, -0.4 - tlen), (1.4, 1.4, tlen), role="body",
                   pivot=(cx + tx, 0.7, -0.4), rotation=(0, yaw, 0))
            m.cube(f_bn, (cx + tx - 0.55, 0.0, -0.4 - tlen - 1.6), (1.1, 1.3, 2.0), role="claw", inflate=-0.22,
                   pivot=(cx + tx, 0.6, -0.4), rotation=(0, yaw, 0))

    m.pack_uvs()

    male = Palette(
        dorsal=hex_rgb("#343c44"), primary=hex_rgb("#5a584c"), secondary=hex_rgb("#9e7a48"),
        belly=hex_rgb("#d8ceb4"), dark=hex_rgb("#1c2126"), horn=hex_rgb("#ebe2c6"),
        accent=hex_rgb("#c48834"), eye_iris=hex_rgb("#f0a424"), pattern="pachyg", seed=4101,
    )
    female = Palette(
        dorsal=hex_rgb("#424648"), primary=hex_rgb("#6c6656"), secondary=hex_rgb("#ad8b5a"),
        belly=hex_rgb("#e0d7c0"), dark=hex_rgb("#24282b"), horn=hex_rgb("#efe7ce"),
        accent=hex_rgb("#cc9646"), eye_iris=hex_rgb("#f2b034"), pattern="pachyg", seed=4102,
    )
    juvenile = Palette(
        dorsal=hex_rgb("#525452"), primary=hex_rgb("#807864"), secondary=hex_rgb("#bf9f6e"),
        belly=hex_rgb("#e8e0cc"), dark=hex_rgb("#2e3133"), horn=hex_rgb("#f3ecd8"),
        accent=hex_rgb("#d6a458"), eye_iris=hex_rgb("#f4bc46"), pattern="pachyg", seed=4103,
    )
    molten = Palette(
        dorsal=hex_rgb("#1d1b20"), primary=hex_rgb("#342a2e"), secondary=hex_rgb("#9c3e20"),
        belly=hex_rgb("#785242"), dark=hex_rgb("#100e12"), horn=hex_rgb("#f0a634"),
        accent=hex_rgb("#e86220"), eye_iris=hex_rgb("#ffae24"), pattern="pachyg", seed=4104,
    )
    return m, {
        "male": male, "female": female,
        "male_sleeping": Palette(**{**male.__dict__, "is_sleeping": True}),
        "female_sleeping": Palette(**{**female.__dict__, "is_sleeping": True}),
        "juvenile": juvenile, "skeleton": make_skeleton_palette(4105), "molten_knight": molten,
    }


# ---------------------------------------------------------------------------
# Entry Point
# ---------------------------------------------------------------------------

BUILDERS: List[Tuple[str, Callable[[], Tuple[ModelBuilder, Dict[str, Palette]]]]] = [
    ("megarchelon", build_megarchelon),
    ("basilosaurus", build_basilosaurus),
    ("elasmosaurus", build_elasmosaurus),
    ("giant_stingray", build_giant_stingray),
    ("jaekelopterus", build_jaekelopterus),
    ("stethacanthus", build_stethacanthus),
    ("koolasuchus", build_koolasuchus),
    ("microposaurus", build_microposaurus),
    ("aepyornis", build_aepyornis),
    ("dinornis", build_dinornis),
    ("pachygalosaurus", build_pachygalosaurus),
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
            # Special tag injection for giant_stingray polka_dot morph!
            if sid == "giant_stingray" and key == "polka_dot":
                for b in builder.bones:
                    for c in b.cubes:
                        if c.role == "body" and "polka" not in c.tag:
                            c.tag = (c.tag + " polka").strip()
                img = b1.paint_texture(builder, palettes[key])
                for b in builder.bones:
                    for c in b.cubes:
                        c.tag = c.tag.replace(" polka", "").replace("polka", "").strip()
            else:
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
