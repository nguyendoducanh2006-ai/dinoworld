"""Rebuild Batch 4 (10 flagship iconic Tier-2 DinoWorld species) with sculpted Blockbench
geometry and cohesive 7-variant Minecraft pixel-art textures while preserving 100% animation compatibility.

Species in Batch 4:
  1. megalodon        (AquaticSwimAI)
  2. indoraptor       [HYB] (CarnivoreLandAI)
  3. utahraptor       (CarnivoreLandAI)
  4. plesiosaurus     (AquaticSwimAI)
  5. deinosuchus      (SemiAquaticAI)
  6. apatosaurus      (HerbivoreLandAI)
  7. argentinosaurus  (HerbivoreLandAI)
  8. patagotitan      (HerbivoreLandAI)
  9. mamenchisaurus   (HerbivoreLandAI)
 10. monostegotops    [HYB] (HerbivoreLandAI)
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
import rebuild_batch3_models as b3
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
from rebuild_batch2_models import add_chain, add_pillar_legs, add_sym_chain

MANIFEST_PATH = ROOT / "docs/all_127_species_manifest.json"


# ---------------------------------------------------------------------------
# Extended Pixel-Art Shaders for Batch 4 Flagship Species
# ---------------------------------------------------------------------------

_PREV_SHADE = b1._shade_body_pixel


def _shade_batch4_body(
    pal: Palette, face: str, c: CubeSpec, bone_name: str,
    lx: int, ly: int, w: int, h: int, uf: float, vf: float,
    n1: float, n2: float, micro: float,
) -> Tuple[int, int, int]:
    pat = pal.pattern
    tag = c.tag

    if pat == "indo":
        # Readable midnight-obsidian Indoraptor scales + luminous molten-gold lateral stripe!
        if "stripe" in tag:
            return shade_rgb(pal.accent, 0.96 + 0.12 * n1)
        if "quill" in tag:
            return shade_rgb(lerp_rgb(pal.dark, pal.accent, 0.25 * (1 - vf)), 0.94 + 0.10 * n1)
        if face == "down":
            return shade_rgb(pal.belly, 0.92 + 0.10 * n1)
        # Sculpted pebbled obsidian hide with readable specular slate highlights (NEVER flat black!)
        base = lerp_rgb(pal.dorsal, pal.primary, 0.45 * vf + 0.35 * n1)
        # Signature glowing gold lateral stripe along the flanks of body/chest/neck/tail!
        if face in ("east", "west") and bone_name in ("body", "chest", "neck_base", "neck_upper", "tail_1", "tail_2", "tail_3"):
            if 0.36 <= vf <= 0.52:
                base = lerp_rgb(pal.accent, pal.secondary, 0.35 * n2)
            elif 0.30 <= vf <= 0.58:
                base = lerp_rgb(base, pal.dark, 0.5)
        elif face == "up" and n1 > 0.64:
            base = lerp_rgb(base, pal.secondary, 0.28)
        return shade_rgb(base, 0.94 + 0.14 * n2 + micro)

    if pat == "raptor_plumage":
        # Utahraptor rich barred predator plumage (rust-chestnut / charcoal bars / pale cream throat & belly)
        if "feather_fan" in tag or "crest" in tag:
            bar = (ly % 3 == 0)
            base = pal.dark if bar else lerp_rgb(pal.secondary, pal.accent, 0.45 * n1)
            barb = 0.94 if (lx % 2 == 0) else 1.05
            return shade_rgb(base, barb * (0.94 + 0.10 * n1))
        if face == "down":
            return shade_rgb(pal.belly, 0.94 + 0.08 * n1)
        if face == "up":
            bar = math.sin(ly * 0.78) > 0.35
            base = lerp_rgb(pal.dorsal, pal.dark, 0.5) if bar else lerp_rgb(pal.dorsal, pal.primary, 0.45 * n1)
        else:
            if vf < 0.68:
                bar = math.sin(lx * 0.85 + ly * 0.15) > 0.30
                base = lerp_rgb(pal.dorsal, pal.dark, 0.45) if bar else lerp_rgb(pal.primary, pal.secondary, vf * 0.75)
            else:
                base = lerp_rgb(pal.secondary, pal.belly, (vf - 0.68) / 0.32 * 0.88)
        return shade_rgb(base, 0.94 + 0.12 * n2 + micro)

    if pat == "croc":
        # Deinosuchus heavy armored crocodilian osteoderm scutes & swamp-olive mottled hide!
        if "scute" in tag:
            # Individual raised keeled crocodilian armor scutes
            base = lerp_rgb(pal.dorsal, pal.dark, 0.35 * (1 - vf))
            if abs(uf - 0.5) < 0.24:
                base = lerp_rgb(base, pal.secondary, 0.42)  # raised keel highlight
            return shade_rgb(base, 0.94 + 0.12 * n1)
        if face == "down":
            # Banded cream crocodilian ventral armor plates!
            band = 0.92 if (ly % 3 == 0) else 1.05
            return shade_rgb(pal.belly, band * (0.95 + 0.08 * n1))
        if face == "up":
            base = lerp_rgb(pal.dorsal, pal.primary, 0.4 * n1)
            if (ly % 4 == 0):
                base = shade_rgb(base, 0.86)
        else:
            band = math.sin(lx * 0.65) > 0.28
            base = lerp_rgb(pal.dorsal, pal.dark, 0.45) if band else lerp_rgb(pal.primary, pal.secondary, 0.5 * vf)
            if vf > 0.74:
                base = lerp_rgb(base, pal.belly, (vf - 0.74) / 0.26 * 0.85)
        return shade_rgb(base, 0.94 + 0.12 * n2 + micro)

    if pat == "sauropod":
        # Sculpted wrinkled sauropod mega-hide with species-specific dorsal/flank markings!
        if "osteo" in tag:
            return shade_rgb(lerp_rgb(pal.secondary, pal.horn, 0.45 * (1 - vf)), 0.94 + 0.12 * n1)
        if face == "down":
            return shade_rgb(pal.belly, 0.92 + 0.08 * n1)
        if face == "up":
            base = lerp_rgb(pal.dorsal, pal.primary, 0.35 * n1)
            if "banded" in tag and math.sin(ly * 0.62) > 0.25:
                base = lerp_rgb(base, pal.secondary, 0.55)
            elif "spotted" in tag and n1 > 0.66:
                base = lerp_rgb(base, pal.secondary, 0.62)
        else:
            base = lerp_rgb(pal.dorsal, pal.primary, min(1.0, vf * 0.78))
            if "banded" in tag and 0.12 < vf < 0.65 and math.sin(lx * 0.65 + ly * 0.15) > 0.28:
                base = lerp_rgb(base, pal.secondary, 0.62)
            elif "spotted" in tag and 0.14 < vf < 0.65 and n1 > 0.64:
                base = lerp_rgb(base, pal.secondary, 0.68)
            if vf > 0.72:
                base = lerp_rgb(base, pal.belly, (vf - 0.72) / 0.28 * 0.78)
            # Soft elephantine vertical hide wrinkles on flanks
            wr = smooth_noise((lx + c.uv[0]) * 0.65, (ly + c.uv[1]) * 0.16, pal.seed + 9)
            if wr < 0.28:
                base = shade_rgb(base, 0.89)
        return shade_rgb(base, 0.94 + 0.12 * n2 + micro)

    if pat == "monostego":
        # Monostegotops regal obsidian-plum & burnished-amber armored tank!
        if "plate" in tag:
            # Stegosaur diamond plate: burnished amber-gold rim framing dark volcanic plum center!
            edge = min(uf, 1 - uf, vf, 1 - vf)
            if edge < 0.22:
                base = pal.accent
            elif edge < 0.36:
                base = pal.secondary
            else:
                base = pal.dorsal
            return shade_rgb(base, 0.94 + 0.12 * n1)
        if "frill_trim" in tag:
            if vf < 0.28 or abs(uf - 0.5) > 0.36:
                base = pal.accent
            else:
                base = lerp_rgb(pal.dorsal, pal.primary, 0.5 * n1)
            return shade_rgb(base, 0.94 + 0.12 * n1)
        if face == "down":
            return shade_rgb(pal.belly, 0.92 + 0.08 * n1)
        base = lerp_rgb(pal.dorsal, pal.primary, min(1.0, vf * 0.78 + 0.18 * n1))
        if face in ("east", "west") and 0.22 < vf < 0.58 and math.sin(lx * 0.8) > 0.38:
            base = lerp_rgb(base, pal.secondary, 0.45)
        if vf > 0.74:
            base = lerp_rgb(base, pal.belly, (vf - 0.74) / 0.26 * 0.72)
        return shade_rgb(base, 0.94 + 0.12 * n2 + micro)

    return _PREV_SHADE(pal, face, c, bone_name, lx, ly, w, h, uf, vf, n1, n2, micro)


b1._shade_body_pixel = _shade_batch4_body


# ---------------------------------------------------------------------------
# 10 Flagship Batch-4 Species Builders
# ---------------------------------------------------------------------------

def build_megalodon() -> Tuple[ModelBuilder, Dict[str, Palette]]:
    """62 sculpted cubes, 256x256. Colossal apex ocean shark with rounded hydrodynamic torso,
    5 crisp gill slits, towering notched sickle dorsal fin, huge serrated jaws, sweeping wing pectorals,
    and colossal symmetrical crescent white-shark caudal fin!"""
    m = ModelBuilder("megalodon", 256, 256, visible_w=7.0, visible_h=3.6)
    m.bone("root", None, (0, 0, 0))
    m.bone("body", "root", (0, 16.3, 6.0))
    m.bone("chest", "body", (0, 16.3, -4.0))
    m.bone("head", "chest", (0, 15.3, -20.0))
    m.bone("jaw", "head", (0, 11.3, -24.0), rotation=(-4, 0, 0))
    m.bone("pectoral_fin_right", "chest", (9.0, 9.3, -11.0), rotation=(0, 22, -16))
    m.bone("pectoral_fin_left", "chest", (-9.0, 9.3, -11.0), rotation=(0, -22, 16))
    m.bone("tail_1", "body", (0, 16.3, 18.0))
    m.bone("tail_2", "tail_1", (0, 16.3, 32.0))
    m.bone("tail_3", "tail_2", (0, 16.3, 46.0))
    m.bone("pelvic_fin_right", "body", (6.5, 8.3, 14.0), rotation=(0, 24, -18))
    m.bone("pelvic_fin_left", "body", (-6.5, 8.3, 14.0), rotation=(0, -24, 18))

    # Massive rounded pelagic shark barrel chest & gill slits!
    m.cube("chest", (-9.8, 8.6, -20.5), (19.6, 15.4, 18.0), role="body", tag="gill")
    m.cube("chest", (-7.6, 23.2, -19.2), (15.2, 3.0, 16.0), role="body")
    m.cube("chest", (-7.6, 6.2, -18.8), (15.2, 2.8, 15.5), role="belly")
    m.sym_cube("chest", 10.4, 10.6, -18.2, 2.2, 10.8, 14.5, role="body", inflate=-0.1, tag="gill")
    # Towering swept sickle Megalodon dorsal fin!
    m.cube("chest", (-1.2, 25.0, -10.5), (2.4, 13.5, 10.2), role="fin", inflate=-0.16,
           pivot=(0, 25.4, -5.5), rotation=(-24, 0, 0))
    m.cube("chest", (-1.0, 35.8, -4.5), (2.0, 7.6, 5.8), role="fin", inflate=-0.22,
           pivot=(0, 36.2, -2.0), rotation=(-34, 0, 0))

    # Tapered powerful mid-body
    m.cube("body", (-8.8, 9.4, -3.5), (17.6, 13.8, 22.0), role="body")
    m.cube("body", (-6.6, 22.4, -2.5), (13.2, 2.6, 19.8), role="body")
    m.cube("body", (-6.6, 7.2, -2.0), (13.2, 2.5, 19.2), role="belly")
    m.sym_cube("body", 9.2, 11.0, -1.5, 2.0, 9.8, 18.0, role="body", inflate=-0.1)

    # Colossal predatory white-shark conical snout + heavy angry brow + massive double-row serrated teeth!
    m.cube("head", (-8.2, 11.4, -31.5), (16.4, 11.2, 12.2), role="body", tag="eye_head")
    m.cube("head", (-6.2, 21.8, -30.0), (12.4, 2.4, 10.2), role="body")
    m.cube("head", (-6.6, 13.0, -40.5), (13.2, 7.6, 9.8), role="body")             # conical shark nose
    m.cube("head", (-4.4, 14.2, -46.2), (8.8, 4.8, 6.2), role="body")              # pointed predatory snout tip
    m.sym_cube("head", 7.8, 19.4, -31.0, 1.8, 1.8, 6.4, role="body", inflate=-0.1) # overhanging brow ridge
    # Iconic huge triangular Megalodon upper teeth!
    for zt, xw in ((-38.8, 4.2), (-35.4, 5.4), (-31.8, 6.0), (-28.2, 6.2)):
        m.sym_cube("head", xw, 10.2, zt, 1.2, 2.4, 1.4, role="tooth", inflate=-0.22)
    m.cube("head", (-2.4, 10.6, -39.8), (4.8, 2.2, 1.4), role="tooth", inflate=-0.24)
    # Massive underslung white-shark lower jaw + lower teeth!
    m.cube("jaw", (-6.4, 7.2, -37.2), (12.8, 4.2, 15.6), role="belly")
    m.cube("jaw", (-4.8, 5.8, -35.2), (9.6, 1.8, 13.0), role="belly")
    for zt, xw in ((-36.0, 3.8), (-32.4, 5.0), (-28.8, 5.4)):
        m.sym_cube("jaw", xw, 10.8, zt, 1.1, 2.0, 1.2, role="tooth", inflate=-0.24)

    # Tapered muscular tail + lateral keels + second dorsal & anal fins + colossal crescent caudal fin!
    m.cube("tail_1", (-6.4, 10.8, 17.2), (12.8, 10.8, 15.8), role="body")
    m.cube("tail_1", (-4.6, 21.0, 18.0), (9.2, 2.0, 14.2), role="body")
    m.cube("tail_1", (-4.8, 9.2, 18.0), (9.6, 1.8, 14.0), role="belly")
    m.cube("tail_2", (-4.2, 12.2, 31.2), (8.4, 8.0, 15.8), role="body")
    m.sym_cube("tail_2", 4.6, 15.4, 33.0, 1.8, 1.6, 12.0, role="body", inflate=-0.12) # shark caudal lateral keel!
    m.cube("tail_2", (-1.0, 19.6, 34.5), (2.0, 5.4, 5.6), role="fin", inflate=-0.2,
           pivot=(0, 20.0, 37.0), rotation=(-30, 0, 0))                               # second dorsal fin
    m.cube("tail_2", (-1.0, 8.2, 35.5), (2.0, 4.6, 4.8), role="fin", inflate=-0.22,
           pivot=(0, 12.4, 37.5), rotation=(30, 0, 0))                                # anal fin
    m.cube("tail_3", (-2.6, 13.4, 45.2), (5.2, 5.8, 7.6), role="body")
    # Colossal lunate/crescent white-shark tail lobes!
    m.cube("tail_3", (-1.1, 16.0, 50.2), (2.2, 21.5, 8.2), role="fin", inflate=-0.2,
           pivot=(0, 16.8, 51.0), rotation=(-42, 0, 0))
    m.cube("tail_3", (-1.1, -1.0, 50.2), (2.2, 17.5, 7.2), role="fin", inflate=-0.2,
           pivot=(0, 15.2, 51.0), rotation=(44, 0, 0))

    # Huge sweeping wing-like pectoral & pelvic shark fins!
    for side, bn in ((1, "pectoral_fin_right"), (-1, "pectoral_fin_left")):
        mir = side < 0
        ox1 = 8.4 if side > 0 else -22.8
        m.cube(bn, (ox1, 8.2, -16.0), (14.4, 2.4, 10.6), role="fin", inflate=-0.1, mirror=mir)
        ox2 = 21.6 if side > 0 else -32.2
        m.cube(bn, (ox2, 8.4, -13.6), (10.6, 1.6, 7.2), role="fin", inflate=-0.18, mirror=mir,
               pivot=(side * 22.0, 9.2, -11.0), rotation=(0, side * 16, 0))
        ox3 = 31.2 if side > 0 else -36.8
        m.cube(bn, (ox3, 8.6, -11.4), (5.6, 1.2, 4.4), role="fin", inflate=-0.24, mirror=mir,
               pivot=(side * 31.5, 9.2, -9.5), rotation=(0, side * 24, 0))

    for side, bn in ((1, "pelvic_fin_right"), (-1, "pelvic_fin_left")):
        mir = side < 0
        ox1 = 6.0 if side > 0 else -15.6
        m.cube(bn, (ox1, 7.4, 11.4), (9.6, 1.8, 7.2), role="fin", inflate=-0.14, mirror=mir)

    m.pack_uvs()

    male = Palette(
        dorsal=hex_rgb("#364552"), primary=hex_rgb("#546778"), secondary=hex_rgb("#8094a4"),
        belly=hex_rgb("#e6ebee"), dark=hex_rgb("#1c252e"), horn=hex_rgb("#f0ece0"),
        accent=hex_rgb("#687e90"), eye_iris=hex_rgb("#181c22"), pattern="marine", seed=4201,
    )
    female = Palette(
        dorsal=hex_rgb("#404f5c"), primary=hex_rgb("#617586"), secondary=hex_rgb("#8ea2b2"),
        belly=hex_rgb("#ecf0f2"), dark=hex_rgb("#222c36"), horn=hex_rgb("#f2eee4"),
        accent=hex_rgb("#748a9c"), eye_iris=hex_rgb("#1e2228"), pattern="marine", seed=4202,
    )
    juvenile = Palette(
        dorsal=hex_rgb("#4b5c6a"), primary=hex_rgb("#708596"), secondary=hex_rgb("#9eb2c2"),
        belly=hex_rgb("#f0f3f5"), dark=hex_rgb("#2a3540"), horn=hex_rgb("#f4f1e8"),
        accent=hex_rgb("#849aac"), eye_iris=hex_rgb("#242a32"), pattern="marine", seed=4203,
    )
    albino = Palette(
        dorsal=hex_rgb("#d4d8de"), primary=hex_rgb("#e6eaee"), secondary=hex_rgb("#f5f7f9"),
        belly=hex_rgb("#fafbfc"), dark=hex_rgb("#9e6e74"), horn=hex_rgb("#faf8f2"),
        accent=hex_rgb("#d6b2b6"), eye_iris=hex_rgb("#d42c38"), pattern="marine", seed=4204,
    )
    return m, {
        "male": male, "female": female,
        "male_sleeping": Palette(**{**male.__dict__, "is_sleeping": True}),
        "female_sleeping": Palette(**{**female.__dict__, "is_sleeping": True}),
        "juvenile": juvenile, "skeleton": make_skeleton_palette(4205), "albino": albino,
    }


def build_indoraptor() -> Tuple[ModelBuilder, Dict[str, Palette]]:
    """78 sculpted cubes, 256x256. Sleek sinister crouched obsidian-and-gold apex hybrid:
    readable charcoal-obsidian scales, luminous molten-gold lateral stripe, elongated fierce Indominus-raptor skull
    with swept neck quills, long grasping 3-clawed arms, huge sickle killer claws, ridged whip tail!"""
    m = ModelBuilder("indoraptor", 256, 256, visible_w=4.5, visible_h=2.5)
    m.bone("root", None, (0, 0, 0))
    m.bone("body", "root", (0, 19.4, 2.0), rotation=(4, 0, 0))
    m.bone("chest", "body", (0, 19.4, -1.0), rotation=(10, 0, 0))
    m.bone("neck_base", "chest", (0, 19.4, -7.0), rotation=(-22, 0, 0))
    m.bone("neck_upper", "neck_base", (0, 20.4, -12.0), rotation=(-16, 0, 0))
    m.bone("head", "neck_upper", (0, 21.4, -17.0), rotation=(34, 0, 0))
    m.bone("jaw", "head", (0, 19.4, -18.0), rotation=(-4, 0, 0))
    m.bone("arm_right", "chest", (4.5, 18.4, -8.0), rotation=(36, 0, -10))
    m.bone("forearm_right", "arm_right", (4.5, 11.4, -8.0), rotation=(-46, 0, 0))
    m.bone("hand_right", "forearm_right", (4.5, 4.4, -8.0), rotation=(-22, 0, 0))
    m.bone("arm_left", "chest", (-4.5, 18.4, -8.0), rotation=(36, 0, 10))
    m.bone("forearm_left", "arm_left", (-4.5, 11.4, -8.0), rotation=(-46, 0, 0))
    m.bone("hand_left", "forearm_left", (-4.5, 4.4, -8.0), rotation=(-22, 0, 0))
    m.bone("tail_1", "body", (0, 20.4, 7.0), rotation=(-4, 0, 0))
    m.bone("tail_2", "tail_1", (0, 20.4, 17.0), rotation=(-2, 0, 0))
    m.bone("tail_3", "tail_2", (0, 20.4, 28.0))
    m.bone("tail_4", "tail_3", (0, 20.4, 39.0), rotation=(4, 0, 0))
    m.bone("hind_leg_right", "root", (4.5, 20.4, 2.5), rotation=(-24, 0, 0))
    m.bone("hind_shin_right", "hind_leg_right", (4.5, 13.4, 2.5), rotation=(52, 0, 0))
    m.bone("hind_ankle_right", "hind_shin_right", (4.5, 6.4, 2.5), rotation=(-42, 0, 0))
    m.bone("hind_foot_right", "hind_ankle_right", (4.5, -0.1, 2.5), rotation=(14, 0, 0))
    m.bone("sickle_base_right", "hind_foot_right", (3.1, -0.6, -0.5), rotation=(-42, 0, 0))
    m.bone("sickle_tip_right", "sickle_base_right", (3.1, 1.4, -2.5), rotation=(42, 0, 0))
    m.bone("hind_leg_left", "root", (-4.5, 20.4, 2.5), rotation=(-24, 0, 0))
    m.bone("hind_shin_left", "hind_leg_left", (-4.5, 13.4, 2.5), rotation=(52, 0, 0))
    m.bone("hind_ankle_left", "hind_shin_left", (-4.5, 6.4, 2.5), rotation=(-42, 0, 0))
    m.bone("hind_foot_left", "hind_ankle_left", (-4.5, -0.1, 2.5), rotation=(14, 0, 0))
    m.bone("sickle_base_left", "hind_foot_left", (-3.1, -0.6, -0.5), rotation=(-42, 0, 0))
    m.bone("sickle_tip_left", "sickle_base_left", (-3.1, 1.4, -2.5), rotation=(42, 0, 0))

    # Lean crouched panther-like muscular body & chest + dorsal quill ridge!
    m.cube("body", (-3.8, 16.4, -2.0), (7.6, 7.6, 10.2), role="body")
    m.cube("body", (-2.6, 23.4, -1.2), (5.2, 1.4, 8.8), role="body")
    for zq in (-0.5, 3.0, 6.2):
        m.cube("body", (-0.6, 24.4, zq), (1.2, 2.2, 1.6), role="body", tag="quill", inflate=-0.24,
               pivot=(0, 24.6, zq + 0.8), rotation=(-28, 0, 0))

    m.cube("chest", (-4.4, 15.8, -10.2), (8.8, 8.2, 9.6), role="body")
    m.cube("chest", (-3.2, 23.4, -9.4), (6.4, 1.5, 8.2), role="body")
    for zq in (-8.5, -5.0):
        m.cube("chest", (-0.6, 24.4, zq), (1.2, 2.4, 1.6), role="body", tag="quill", inflate=-0.24,
               pivot=(0, 24.6, zq + 0.8), rotation=(-32, 0, 0))

    # Sinuous muscular predator neck + bristled swept predator quills!
    m.cube("neck_base", (-2.6, 17.8, -13.0), (5.2, 5.2, 7.2), role="body")
    m.cube("neck_upper", (-2.2, 19.2, -18.2), (4.4, 4.6, 6.8), role="body")
    for zq in (-11.5, -14.2, -16.8):
        bn = "neck_base" if zq > -13.0 else "neck_upper"
        m.cube(bn, (-0.6, 23.4, zq), (1.2, 3.2, 1.2), role="body", tag="quill", inflate=-0.28,
               pivot=(0, 23.6, zq + 0.6), rotation=(-42, 0, 0))

    # Fierce elongated Indoraptor skull + brow horns + swept occipital quills + exposed needle fangs!
    m.cube("head", (-3.0, 19.4, -23.6), (6.0, 4.8, 7.2), role="body", tag="eye_head")
    m.cube("head", (-2.2, 23.6, -22.8), (4.4, 1.2, 5.8), role="body")
    m.cube("head", (-2.0, 19.8, -32.2), (4.0, 3.6, 9.2), role="body")              # long sinister predator snout!
    m.cube("head", (-1.5, 22.8, -31.0), (3.0, 1.1, 7.8), role="body")
    # Swept fierce brow crests & rear head quills!
    m.sym_cube("head", 2.9, 23.2, -23.8, 1.2, 1.4, 4.8, role="body", tag="stripe", inflate=-0.2, rotation=(6, 10, -12))
    m.sym_cube("head", 2.0, 23.4, -18.2, 1.0, 3.6, 1.0, role="body", tag="quill", inflate=-0.30, rotation=(-50, 12, -14))
    for zt in (-31.2, -28.6, -26.0, -23.6):
        m.sym_cube("head", 1.7, 18.6, zt, 1.0, 1.6, 1.0, role="tooth", inflate=-0.30)
    # Articulated lower toothed jaw
    m.cube("jaw", (-1.9, 17.6, -31.4), (3.8, 1.9, 13.8), role="belly")

    # Sinister LONG grasping Indoraptor arms + 3 huge curved talon fingers!
    for side, a_bn, fa_bn, h_bn in (
        (1, "arm_right", "forearm_right", "hand_right"),
        (-1, "arm_left", "forearm_left", "hand_left"),
    ):
        cx = side * 4.5
        m.cube(a_bn, (cx - 1.2, 11.0, -9.4), (2.4, 7.8, 2.8), role="body")
        m.cube(fa_bn, (cx - 1.0, 4.2, -9.1), (2.0, 7.4, 2.2), role="body")
        m.cube(h_bn, (cx - 1.1, 1.6, -9.2), (2.2, 3.2, 2.4), role="body")
        for x_off in (-0.7, 0.0, 0.7):
            m.cube(h_bn, (cx + x_off - 0.5, -1.2, -9.8), (1.0, 3.4, 1.2), role="claw", inflate=-0.28,
                   pivot=(cx + x_off, 1.8, -8.8), rotation=(28, 0, 0))

    # Long agile whip-like counterbalance tail with dorsal ridge!
    for bn, z0, length, w, h in (
        ("tail_1",  6.5, 11.4, 5.4, 5.4),
        ("tail_2", 16.5, 12.4, 4.0, 4.0),
        ("tail_3", 27.5, 12.4, 2.8, 2.8),
        ("tail_4", 38.5, 13.5, 1.8, 1.8),
    ):
        m.cube(bn, (-w * 0.5, 20.4 - h * 0.48, z0), (w, h, length), role="body")
        m.cube(bn, (-0.7, 20.4 + h * 0.45, z0 + 0.6), (1.4, 1.4, length - 1.2), role="body", tag="quill", inflate=-0.24)

    # Athletic predator hind legs + iconic raised curved sickle killer claws!
    for side, u_bn, s_bn, a_bn, f_bn, sb_bn, st_bn in (
        (1, "hind_leg_right", "hind_shin_right", "hind_ankle_right", "hind_foot_right", "sickle_base_right", "sickle_tip_right"),
        (-1, "hind_leg_left", "hind_shin_left", "hind_ankle_left", "hind_foot_left", "sickle_base_left", "sickle_tip_left"),
    ):
        cx = side * 4.5
        m.cube(u_bn, (cx - 2.0, 13.0, -0.5), (4.0, 8.6, 5.8), role="body")
        m.cube(s_bn, (cx - 1.4, 6.2, 0.6), (2.8, 8.0, 3.6), role="body")
        m.cube(a_bn, (cx - 1.1, 0.0, 1.2), (2.2, 7.0, 2.4), role="body")
        m.cube(f_bn, (cx - 1.5, -0.4, -0.6), (3.0, 1.4, 3.8), role="body")
        for tx in (0.0, side * 1.1):
            m.cube(f_bn, (cx + tx - 0.55, -0.4, -3.4), (1.1, 1.1, 3.2), role="body", inflate=-0.14)
        # Signature massive curved sickle killer claw!
        sx = side * 3.1
        m.cube(sb_bn, (sx - 0.55, -0.8, -2.6), (1.1, 2.2, 2.4), role="claw", inflate=-0.22)
        m.cube(st_bn, (sx - 0.5, 0.2, -4.6), (1.0, 1.8, 2.4), role="claw", inflate=-0.26)

    m.pack_uvs()

    male = Palette(
        dorsal=hex_rgb("#1c2028"), primary=hex_rgb("#2e3440"), secondary=hex_rgb("#485160"),
        belly=hex_rgb("#3e4552"), dark=hex_rgb("#11141a"), horn=hex_rgb("#dfd8c6"),
        accent=hex_rgb("#f0b428"), eye_iris=hex_rgb("#f5a620"), pattern="indo", seed=4301,
    )
    female = Palette(
        dorsal=hex_rgb("#22242c"), primary=hex_rgb("#353944"), secondary=hex_rgb("#525866"),
        belly=hex_rgb("#464c58"), dark=hex_rgb("#14161c"), horn=hex_rgb("#e2dccb"),
        accent=hex_rgb("#d99a2c"), eye_iris=hex_rgb("#ed9a26"), pattern="indo", seed=4302,
    )
    juvenile = Palette(
        dorsal=hex_rgb("#2c303a"), primary=hex_rgb("#424856"), secondary=hex_rgb("#62697a"),
        belly=hex_rgb("#545b68"), dark=hex_rgb("#1a1d24"), horn=hex_rgb("#e6e0d0"),
        accent=hex_rgb("#f2c244"), eye_iris=hex_rgb("#f5b838"), pattern="indo", seed=4303,
    )
    plasma = Palette(
        dorsal=hex_rgb("#161c28"), primary=hex_rgb("#243044"), secondary=hex_rgb("#3b5272"),
        belly=hex_rgb("#2f3e56"), dark=hex_rgb("#0d111a"), horn=hex_rgb("#b8f0fa"),
        accent=hex_rgb("#38e4f5"), eye_iris=hex_rgb("#5cf5ff"), pattern="indo", seed=4304,
    )
    return m, {
        "male": male, "female": female,
        "male_sleeping": Palette(**{**male.__dict__, "is_sleeping": True}),
        "female_sleeping": Palette(**{**female.__dict__, "is_sleeping": True}),
        "juvenile": juvenile, "skeleton": make_skeleton_palette(4305), "plasma": plasma,
    }


def build_utahraptor() -> Tuple[ModelBuilder, Dict[str, Palette]]:
    """80 sculpted cubes, 256x256. Heavy apex giant dromaeosaur — visually bulkier, deeper-snouted,
    richer feathered wings/crest/tail-fan & massive sickle claws compared to Velociraptor!"""
    m = ModelBuilder("utahraptor", 256, 256, visible_w=4.8, visible_h=2.8)
    m.bone("root", None, (0, 0, 0))
    m.bone("body", "root", (0, 21.5, 2.0))
    m.bone("chest", "body", (0, 21.5, -1.0), rotation=(4, 0, 0))
    m.bone("neck_1", "chest", (0, 20.5, -7.0), rotation=(-22, 0, 0))
    m.bone("neck_2", "neck_1", (0, 22.5, -13.0), rotation=(-18, 0, 0))
    m.bone("head", "neck_2", (0, 23.5, -19.0), rotation=(34, 0, 0))
    m.bone("jaw", "head", (0, 21.5, -20.0), rotation=(2, 0, 0))
    m.bone("arm_right", "chest", (5.0, 21.5, -9.0), rotation=(28, 0, -8))
    m.bone("forearm_right", "arm_right", (5.0, 16.5, -9.0), rotation=(-44, 0, 0))
    m.bone("hand_right", "forearm_right", (5.0, 10.5, -9.0), rotation=(-20, 0, 0))
    m.bone("arm_left", "chest", (-5.0, 21.5, -9.0), rotation=(28, 0, 8))
    m.bone("forearm_left", "arm_left", (-5.0, 16.5, -9.0), rotation=(-44, 0, 0))
    m.bone("hand_left", "forearm_left", (-5.0, 10.5, -9.0), rotation=(-20, 0, 0))
    m.bone("tail_1", "body", (0, 22.5, 7.0), rotation=(-2, 0, 0))
    m.bone("tail_2", "tail_1", (0, 22.5, 17.0), rotation=(-1, 0, 0))
    m.bone("tail_3", "tail_2", (0, 22.5, 28.0))
    m.bone("tail_4", "tail_3", (0, 22.5, 40.0), rotation=(2, 0, 0))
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

    # Deep muscular bulky Utahraptor torso (heavier than Velociraptor!)
    m.cube("body", (-4.8, 17.6, -2.5), (9.6, 9.2, 11.2), role="body")
    m.cube("body", (-3.4, 26.2, -1.6), (6.8, 1.6, 9.6), role="body")
    m.cube("chest", (-5.2, 17.4, -11.0), (10.4, 9.6, 10.2), role="body")
    m.cube("chest", (-3.8, 26.4, -10.0), (7.6, 1.6, 8.8), role="body")

    # Thick feathered predator neck with ruff plumage!
    m.cube("neck_1", (-3.4, 18.8, -13.8), (6.8, 6.4, 7.8), role="body")
    m.cube("neck_2", (-2.8, 20.6, -19.8), (5.6, 5.6, 7.4), role="body")
    m.cube("neck_2", (-2.2, 25.6, -18.8), (4.4, 1.8, 6.2), role="body", tag="crest", inflate=-0.12)

    # Heavy deep-snouted Utahraptor skull + feathered head crest + curved predator fangs!
    m.cube("head", (-3.6, 21.4, -26.2), (7.2, 5.8, 8.0), role="body", tag="eye_head")
    m.cube("head", (-2.6, 26.8, -25.4), (5.2, 1.4, 6.4), role="body")
    m.cube("head", (-2.6, 22.0, -34.2), (5.2, 4.6, 8.6), role="body")              # deep heavy Utahraptor snout!
    m.cube("head", (-1.8, 26.0, -33.0), (3.6, 1.2, 7.2), role="body")
    # Swept feathered eagle-like head plume crest!
    m.cube("head", (-1.8, 27.2, -21.8), (3.6, 2.2, 5.6), role="body", tag="crest", inflate=-0.14,
           pivot=(0, 27.6, -22.0), rotation=(-22, 0, 0))
    for zt in (-33.0, -30.2, -27.4):
        m.sym_cube("head", 2.1, 20.8, zt, 1.0, 1.8, 1.1, role="tooth", inflate=-0.26)
    m.cube("jaw", (-2.4, 19.6, -33.4), (4.8, 2.2, 14.2), role="belly")

    # Muscular feathered wing-arms + layered arm plumage + 3 sharp curved claws!
    for side, a_bn, fa_bn, h_bn in (
        (1, "arm_right", "forearm_right", "hand_right"),
        (-1, "arm_left", "forearm_left", "hand_left"),
    ):
        mir = side < 0
        cx = side * 5.0
        m.cube(a_bn, (cx - 1.5, 16.0, -10.5), (3.0, 6.2, 3.4), role="body", mirror=mir)
        m.cube(fa_bn, (cx - 1.2, 10.2, -10.2), (2.4, 6.8, 2.6), role="body", mirror=mir)
        # Lush swept wing-arm feathers hanging off the forearm!
        m.cube(fa_bn, (cx - 0.7, 10.4, -7.8), (1.4, 6.2, 4.2), role="body", tag="feather_fan", inflate=-0.18, mirror=mir)
        m.cube(h_bn, (cx - 1.2, 7.6, -10.2), (2.4, 3.4, 2.6), role="body", mirror=mir)
        m.cube(h_bn, (cx - 0.7, 7.8, -7.8), (1.4, 3.6, 3.6), role="body", tag="feather_fan", inflate=-0.20, mirror=mir)
        for x_off in (-0.7, 0.0, 0.7):
            m.cube(h_bn, (cx + x_off - 0.5, 5.2, -10.6), (1.0, 3.0, 1.2), role="claw", inflate=-0.26,
                   pivot=(cx + x_off, 7.8, -9.8), rotation=(26, 0, 0))

    # Muscular counterbalance tail with lush barred feathered tail fan on tail_3 & tail_4!
    m.cube("tail_1", (-3.4, 19.4, 6.5), (6.8, 6.4, 11.4), role="body")
    m.cube("tail_2", (-2.4, 20.0, 16.5), (4.8, 4.8, 12.4), role="body")
    m.cube("tail_3", (-1.8, 20.6, 27.5), (3.6, 3.6, 13.4), role="body")
    m.sym_cube("tail_3", 2.8, 21.8, 30.0, 2.8, 1.2, 10.6, role="body", tag="feather_fan", inflate=-0.18, rotation=(0, 8, 0))
    m.cube("tail_4", (-1.2, 21.2, 39.5), (2.4, 2.4, 13.5), role="body")
    m.sym_cube("tail_4", 3.2, 21.8, 40.5, 4.2, 1.2, 13.5, role="body", tag="feather_fan", inflate=-0.20, rotation=(0, 6, 0))
    m.cube("tail_4", (-3.4, 21.8, 52.0), (6.8, 1.2, 5.4), role="body", tag="feather_fan", inflate=-0.20)

    # Massive muscular feathered Utahraptor legs + HUGE sickle killer claws!
    for side, u_bn, s_bn, a_bn, f_bn, sb_bn, st_bn in (
        (1, "hind_leg_right", "hind_shin_right", "hind_ankle_right", "hind_foot_right", "sickle_base_right", "sickle_tip_right"),
        (-1, "hind_leg_left", "hind_shin_left", "hind_ankle_left", "hind_foot_left", "sickle_base_left", "sickle_tip_left"),
    ):
        cx = side * 5.0
        m.cube(u_bn, (cx - 2.4, 13.8, -0.8), (4.8, 9.4, 6.8), role="body")
        m.cube(s_bn, (cx - 1.7, 6.8, 0.4), (3.4, 8.4, 4.4), role="body")
        m.cube(a_bn, (cx - 1.3, 0.4, 1.0), (2.6, 7.2, 3.0), role="body")
        m.cube(f_bn, (cx - 1.8, 0.0, -0.8), (3.6, 1.6, 4.2), role="body")
        for tx in (0.0, side * 1.2):
            m.cube(f_bn, (cx + tx - 0.65, 0.0, -4.0), (1.3, 1.3, 3.6), role="body", inflate=-0.12)
        sx = side * 3.5
        m.cube(sb_bn, (sx - 0.65, 0.6, -2.6), (1.3, 2.8, 3.2), role="claw", inflate=-0.18)
        m.cube(st_bn, (sx - 0.55, 1.6, -5.2), (1.1, 2.2, 3.0), role="claw", inflate=-0.24)

    m.pack_uvs()

    male = Palette(
        dorsal=hex_rgb("#542d1e"), primary=hex_rgb("#88492e"), secondary=hex_rgb("#be7d4a"),
        belly=hex_rgb("#e5d7be"), dark=hex_rgb("#24140e"), horn=hex_rgb("#e4dac2"),
        accent=hex_rgb("#d49234"), eye_iris=hex_rgb("#f0a824"), pattern="raptor_plumage", seed=4401,
    )
    female = Palette(
        dorsal=hex_rgb("#4a3a2e"), primary=hex_rgb("#735c48"), secondary=hex_rgb("#a88e72"),
        belly=hex_rgb("#e8dfd0"), dark=hex_rgb("#241d17"), horn=hex_rgb("#e6deca"),
        accent=hex_rgb("#b8955c"), eye_iris=hex_rgb("#e8a632"), pattern="raptor_plumage", seed=4402,
    )
    juvenile = Palette(
        dorsal=hex_rgb("#68422e"), primary=hex_rgb("#9a6544"), secondary=hex_rgb("#cc9a6a"),
        belly=hex_rgb("#ede3d0"), dark=hex_rgb("#301f15"), horn=hex_rgb("#ebe3d2"),
        accent=hex_rgb("#deaa52"), eye_iris=hex_rgb("#f0b844"), pattern="raptor_plumage", seed=4403,
    )
    snow_owl = Palette(
        dorsal=hex_rgb("#c4ccd4"), primary=hex_rgb("#dde4ea"), secondary=hex_rgb("#eef2f5"),
        belly=hex_rgb("#f7f9fa"), dark=hex_rgb("#282e36"), horn=hex_rgb("#e8e2d4"),
        accent=hex_rgb("#d6dce2"), eye_iris=hex_rgb("#f5b822"), pattern="raptor_plumage", seed=4404,
    )
    return m, {
        "male": male, "female": female,
        "male_sleeping": Palette(**{**male.__dict__, "is_sleeping": True}),
        "female_sleeping": Palette(**{**female.__dict__, "is_sleeping": True}),
        "juvenile": juvenile, "skeleton": make_skeleton_palette(4405), "snow_owl": snow_owl,
    }


def build_plesiosaurus() -> Tuple[ModelBuilder, Dict[str, Palette]]:
    """54 sculpted cubes, 256x256. Distinct coastal Jurassic sea-reptile (chunkier barrel torso,
    shorter fuller 4-segment gracefully arched neck, sea-emerald mottled skin, broad 4 flippers, rudder tail)."""
    m = ModelBuilder("plesiosaurus", 256, 256, visible_w=5.5, visible_h=2.0)
    m.bone("root", None, (0, 0, 0))
    m.bone("body", "root", (0, 10.0, 2.0))
    m.bone("neck_1", "body", (0, 10.0, -12.0), rotation=(-8, 4, 0))
    m.bone("neck_2", "neck_1", (0, 10.0, -23.0), rotation=(-10, -4, 0))
    m.bone("neck_3", "neck_2", (0, 10.0, -34.0), rotation=(-4, -4, 0))
    m.bone("neck_4", "neck_3", (0, 10.0, -45.0), rotation=(6, 4, 0))
    m.bone("head", "neck_4", (0, 10.0, -56.0), rotation=(16, 0, 0))
    m.bone("jaw", "head", (0, 8.0, -57.0), rotation=(-2, 0, 0))
    m.bone("tail_1", "body", (0, 10.0, 15.0))
    m.bone("tail_2", "tail_1", (0, 10.0, 25.0))
    m.bone("tail_3", "tail_2", (0, 10.0, 36.0))
    m.bone("front_flipper_right", "body", (7.5, 6.0, -7.0), rotation=(0, 18, -8))
    m.bone("front_flipper_tip_right", "front_flipper_right", (18.5, 6.0, -7.0), rotation=(0, 14, -4))
    m.bone("front_flipper_left", "body", (-7.5, 6.0, -7.0), rotation=(0, -18, 8))
    m.bone("front_flipper_tip_left", "front_flipper_left", (-18.5, 6.0, -7.0), rotation=(0, -14, 4))
    m.bone("hind_flipper_right", "body", (7.5, 6.0, 10.0), rotation=(0, 18, -8))
    m.bone("hind_flipper_tip_right", "hind_flipper_right", (18.5, 6.0, 10.0), rotation=(0, 14, -4))
    m.bone("hind_flipper_left", "body", (-7.5, 6.0, 10.0), rotation=(0, -18, 8))
    m.bone("hind_flipper_tip_left", "hind_flipper_left", (-18.5, 6.0, 10.0), rotation=(0, -14, 4))

    # Full hydrodynamic diamond-barrel torso
    m.cube("body", (-8.8, 4.6, -11.8), (17.6, 10.4, 27.0), role="body", tag="caustic")
    m.cube("body", (-6.6, 14.4, -10.2), (13.2, 2.4, 24.0), role="body", tag="caustic")
    m.cube("body", (-6.8, 2.8, -10.0), (13.6, 2.2, 23.5), role="belly")
    m.sym_cube("body", 9.2, 6.0, -8.8, 2.0, 7.6, 21.0, role="body", inflate=-0.1)

    for bn, z0, w, h in (
        ("neck_1", -23.5, 7.4, 6.8),
        ("neck_2", -34.5, 6.0, 5.6),
        ("neck_3", -45.5, 4.8, 4.6),
        ("neck_4", -56.5, 3.8, 3.8),
    ):
        m.cube(bn, (-w * 0.5, 10.0 - h * 0.48, z0), (w, h, 12.2), role="body", tag="caustic")
        m.cube(bn, (-w * 0.36, 10.0 + h * 0.44, z0 + 0.5), (max(1.0, w * 0.72), 1.1, 11.2), role="body", inflate=-0.1)

    m.cube("head", (-3.0, 7.8, -62.5), (6.0, 4.6, 7.2), role="body", tag="eye_head")
    m.cube("head", (-2.2, 11.8, -61.6), (4.4, 1.2, 5.8), role="body")
    m.cube("head", (-2.0, 8.2, -68.2), (4.0, 3.0, 6.2), role="body")
    for zt in (-67.4, -65.0, -62.6):
        m.sym_cube("head", 1.7, 7.0, zt, 1.0, 1.4, 1.0, role="tooth", inflate=-0.28)
    m.cube("jaw", (-2.0, 6.8, -67.6), (4.0, 1.6, 11.4), role="belly")

    m.cube("tail_1", (-5.6, 6.2, 14.2), (11.2, 7.4, 11.8), role="body", tag="caustic")
    m.cube("tail_2", (-3.8, 7.2, 24.4), (7.6, 5.4, 12.4), role="body", tag="caustic")
    m.cube("tail_3", (-2.2, 8.2, 35.4), (4.4, 3.6, 10.0), role="body")
    m.cube("tail_3", (-0.8, 6.6, 42.2), (1.6, 7.2, 9.2), role="fin", inflate=-0.22)

    for side, bn, tip_bn, z0 in (
        (1, "front_flipper_right", "front_flipper_tip_right", -10.8),
        (-1, "front_flipper_left", "front_flipper_tip_left", -10.8),
        (1, "hind_flipper_right", "hind_flipper_tip_right", 6.5),
        (-1, "hind_flipper_left", "hind_flipper_tip_left", 6.5),
    ):
        mir = side < 0
        ox1 = 7.0 if side > 0 else -19.2
        m.cube(bn, (ox1, 4.9, z0), (12.2, 2.2, 7.4), role="fin", mirror=mir)
        ox2 = 18.2 if side > 0 else -29.8
        m.cube(tip_bn, (ox2, 5.1, z0 + 1.0), (11.6, 1.5, 5.2), role="fin", inflate=-0.14, mirror=mir)
        ox3 = 29.0 if side > 0 else -34.2
        m.cube(tip_bn, (ox3, 5.3, z0 + 1.8), (5.2, 1.1, 3.2), role="fin", inflate=-0.22, mirror=mir)

    m.pack_uvs()

    male = Palette(
        dorsal=hex_rgb("#215249"), primary=hex_rgb("#347a6c"), secondary=hex_rgb("#88c49e"),
        belly=hex_rgb("#e0e8d8"), dark=hex_rgb("#12302a"), horn=hex_rgb("#ece6d4"),
        accent=hex_rgb("#54a288"), eye_iris=hex_rgb("#edb22e"), pattern="marine", seed=4501,
    )
    female = Palette(
        dorsal=hex_rgb("#2a5c52"), primary=hex_rgb("#408878"), secondary=hex_rgb("#98cfa8"),
        belly=hex_rgb("#e5ece0"), dark=hex_rgb("#183830"), horn=hex_rgb("#efe9da"),
        accent=hex_rgb("#62ad94"), eye_iris=hex_rgb("#f0bc3e"), pattern="marine", seed=4502,
    )
    juvenile = Palette(
        dorsal=hex_rgb("#356d60"), primary=hex_rgb("#529a88"), secondary=hex_rgb("#addcb8"),
        belly=hex_rgb("#edf2e8"), dark=hex_rgb("#20443c"), horn=hex_rgb("#f2ede0"),
        accent=hex_rgb("#76bda4"), eye_iris=hex_rgb("#f2c64e"), pattern="marine", seed=4503,
    )
    coral = Palette(
        dorsal=hex_rgb("#8c4830"), primary=hex_rgb("#bc6842"), secondary=hex_rgb("#eca86c"),
        belly=hex_rgb("#f5e6d2"), dark=hex_rgb("#4a2416"), horn=hex_rgb("#f4ebd8"),
        accent=hex_rgb("#d88652"), eye_iris=hex_rgb("#f5c238"), pattern="marine", seed=4504,
    )
    return m, {
        "male": male, "female": female,
        "male_sleeping": Palette(**{**male.__dict__, "is_sleeping": True}),
        "female_sleeping": Palette(**{**female.__dict__, "is_sleeping": True}),
        "juvenile": juvenile, "skeleton": make_skeleton_palette(4505), "coral": coral,
    }


def build_deinosuchus() -> Tuple[ModelBuilder, Dict[str, Palette]]:
    """76 sculpted cubes, 256x256. Visually DISTINCT from Sarcosuchus: colossal broad-snouted
    "Terror Alligator" with ultra-broad U-shaped bone-crushing jaws, bulbous nasal tip,
    4 rows of armored osteoderm scutes, massive crested tail, heavy clawed crocodilian limbs!"""
    m = ModelBuilder("deinosuchus", 256, 256, visible_w=6.5, visible_h=2.0)
    m.bone("root", None, (0, 0, 0))
    m.bone("body", "root", (0, 12.7, 0.0))
    m.bone("neck", "body", (0, 12.7, -13.0))
    m.bone("head", "neck", (0, 12.7, -20.0))
    m.bone("jaw", "head", (0, 9.7, -21.0), rotation=(-2, 0, 0))
    m.bone("tail_1", "body", (0, 12.7, 13.0), rotation=(0, 6, 0))
    m.bone("tail_2", "tail_1", (0, 12.7, 25.0), rotation=(0, -8, 0))
    m.bone("tail_3", "tail_2", (0, 12.7, 40.0), rotation=(0, 8, 0))
    m.bone("tail_4", "tail_3", (0, 12.7, 56.0), rotation=(0, -6, 0))
    m.bone("front_leg_right", "body", (8.0, 9.7, -9.0), rotation=(0, 10, -12))
    m.bone("front_shin_right", "front_leg_right", (13.0, 9.7, -9.0), rotation=(-8, 0, 0))
    m.bone("front_foot_right", "front_shin_right", (13.0, 3.7, -9.0), rotation=(0, 10, 0))
    m.bone("front_leg_left", "body", (-8.0, 9.7, -9.0), rotation=(0, -10, 12))
    m.bone("front_shin_left", "front_leg_left", (-13.0, 9.7, -9.0), rotation=(-8, 0, 0))
    m.bone("front_foot_left", "front_shin_left", (-13.0, 3.7, -9.0), rotation=(0, -10, 0))
    m.bone("hind_leg_right", "body", (8.0, 9.7, 9.0), rotation=(0, -14, -12))
    m.bone("hind_shin_right", "hind_leg_right", (13.0, 9.7, 9.0), rotation=(8, 0, 0))
    m.bone("hind_foot_right", "hind_shin_right", (13.0, 3.7, 9.0), rotation=(0, 10, 0))
    m.bone("hind_leg_left", "body", (-8.0, 9.7, 9.0), rotation=(0, 14, 12))
    m.bone("hind_shin_left", "hind_leg_left", (-13.0, 9.7, 9.0), rotation=(8, 0, 0))
    m.bone("hind_foot_left", "hind_shin_left", (-13.0, 3.7, 9.0), rotation=(0, -10, 0))

    # Massive broad armored alligatoroid torso + double rows of sculpted osteoderm scutes!
    m.cube("body", (-9.0, 6.8, -13.5), (18.0, 10.6, 27.5), role="body")
    m.cube("body", (-7.0, 16.8, -12.5), (14.0, 2.2, 25.2), role="body")
    m.cube("body", (-7.4, 5.0, -12.0), (14.8, 2.2, 24.5), role="belly")
    for zs in (-10.5, -5.0, 0.5, 6.0, 11.0):
        m.sym_cube("body", 2.8, 18.4, zs, 2.6, 1.8, 3.8, role="body", tag="scute", inflate=-0.1)
        m.sym_cube("body", 6.6, 17.0, zs + 0.5, 2.2, 1.4, 3.4, role="body", tag="scute", inflate=-0.14)

    # Heavy armored crocodile neck
    m.cube("neck", (-7.0, 7.6, -21.0), (14.0, 9.4, 8.6), role="body")
    m.sym_cube("neck", 2.4, 16.6, -19.0, 2.4, 1.8, 4.6, role="body", tag="scute", inflate=-0.12)

    # Signature Deinosuchus ULTRA-BROAD U-SHAPED BONE-CRUSHING ALLIGATOR HEAD!
    m.cube("head", (-7.6, 9.6, -29.8), (15.2, 7.8, 10.5), role="body")              # massive heavy jaw-muscle skull!
    # Raised fierce crocodilian brow/eye turrets!
    m.sym_cube("head", 5.6, 16.4, -27.2, 3.2, 2.4, 4.6, role="body")
    m.sym_cube("head", 6.2, 17.0, -26.8, 1.6, 1.6, 2.0, role="eye", inflate=-0.16)
    # Broad heavy U-shaped alligator snout + bulbous nostril boss (clearly distinct from narrow Sarcosuchus!)
    m.cube("head", (-6.2, 9.8, -42.5), (12.4, 5.2, 13.5), role="body")              # wide crushing mid-snout!
    m.cube("head", (-5.4, 10.0, -47.8), (10.8, 4.4, 6.2), role="body")              # broad rounded U-tip!
    m.cube("head", (-4.2, 13.8, -47.2), (8.4, 1.6, 4.6), role="body", tag="scute")  # bulbous Deinosuchus nasal boss!
    # Huge interlocking conical bone-crushing alligator fangs!
    for zt, xw in ((-46.2, 4.6), (-42.8, 5.6), (-39.2, 5.8), (-35.6, 5.8), (-32.0, 6.2)):
        m.sym_cube("head", xw, 8.2, zt, 1.2, 2.2, 1.2, role="tooth", inflate=-0.24)
    # Massive broad bone-crusher lower jaw
    m.cube("jaw", (-6.8, 6.4, -29.8), (13.6, 3.6, 9.8), role="belly")
    m.cube("jaw", (-5.6, 6.8, -46.8), (11.2, 3.2, 17.8), role="belly")

    # Massive muscular armored tail with iconic double-to-single dorsal tail scute crests!
    m.cube("tail_1", (-6.8, 8.0, 12.6), (13.6, 9.0, 13.5), role="body")
    for zs in (14.5, 20.5):
        m.sym_cube("tail_1", 2.4, 16.6, zs, 2.0, 2.4, 4.2, role="body", tag="scute", inflate=-0.14)
    m.cube("tail_2", (-4.8, 8.8, 24.6), (9.6, 7.2, 16.2), role="body")
    for zs in (26.5, 33.5):
        m.cube("tail_2", (-1.1, 15.6, zs), (2.2, 3.6, 5.4), role="body", tag="scute", inflate=-0.18)
    m.cube("tail_3", (-3.2, 9.6, 39.6), (6.4, 5.6, 17.2), role="body")
    for zs in (41.5, 49.5):
        m.cube("tail_3", (-1.0, 14.8, zs), (2.0, 3.6, 6.2), role="body", tag="scute", inflate=-0.20)
    m.cube("tail_4", (-1.8, 10.4, 55.6), (3.6, 3.8, 15.0), role="body")
    m.cube("tail_4", (-0.9, 13.8, 56.5), (1.8, 3.2, 12.5), role="fin", inflate=-0.24)

    # Heavy sprawling clawed crocodilian limbs
    for side, u_bn, s_bn, f_bn, zpos in (
        (1, "front_leg_right", "front_shin_right", "front_foot_right", -9.0),
        (-1, "front_leg_left", "front_shin_left", "front_foot_left", -9.0),
        (1, "hind_leg_right", "hind_shin_right", "hind_foot_right", 9.0),
        (-1, "hind_leg_left", "hind_shin_left", "hind_foot_left", 9.0),
    ):
        ox_u = 7.4 if side > 0 else -14.4
        m.cube(u_bn, (ox_u, 7.4, zpos - 2.4), (7.0, 4.6, 4.8), role="body")
        cx = side * 13.0
        m.cube(s_bn, (cx - 2.2, 3.2, zpos - 2.2), (4.4, 7.2, 4.4), role="body")
        m.cube(f_bn, (cx - 2.8, 1.7, zpos - 4.0), (5.6, 2.2, 6.2), role="body")
        for x_off in (-1.6, 0.0, 1.6):
            m.cube(f_bn, (cx + x_off - 0.55, 1.7, zpos - 5.2), (1.1, 1.2, 1.8), role="claw", inflate=-0.22)

    m.pack_uvs()

    male = Palette(
        dorsal=hex_rgb("#2e3c28"), primary=hex_rgb("#485a3a"), secondary=hex_rgb("#788052"),
        belly=hex_rgb("#d6cca8"), dark=hex_rgb("#182115"), horn=hex_rgb("#ece4cc"),
        accent=hex_rgb("#687448"), eye_iris=hex_rgb("#e8a824"), pattern="croc", seed=4601,
    )
    female = Palette(
        dorsal=hex_rgb("#384630"), primary=hex_rgb("#546644"), secondary=hex_rgb("#868c5e"),
        belly=hex_rgb("#dcd4b4"), dark=hex_rgb("#1e2719"), horn=hex_rgb("#efe8d2"),
        accent=hex_rgb("#748054"), eye_iris=hex_rgb("#edb232"), pattern="croc", seed=4602,
    )
    juvenile = Palette(
        dorsal=hex_rgb("#44543a"), primary=hex_rgb("#647850"), secondary=hex_rgb("#9aa06c"),
        belly=hex_rgb("#e4dcc0"), dark=hex_rgb("#25301f"), horn=hex_rgb("#f2ecd8"),
        accent=hex_rgb("#869262"), eye_iris=hex_rgb("#f0bc42"), pattern="croc", seed=4603,
    )
    swamp = Palette(
        dorsal=hex_rgb("#1e2a24"), primary=hex_rgb("#2f4438"), secondary=hex_rgb("#5e7c5a"),
        belly=hex_rgb("#b8be9e"), dark=hex_rgb("#101814"), horn=hex_rgb("#e8e0c4"),
        accent=hex_rgb("#46644a"), eye_iris=hex_rgb("#f59e18"), pattern="croc", seed=4604,
    )
    return m, {
        "male": male, "female": female,
        "male_sleeping": Palette(**{**male.__dict__, "is_sleeping": True}),
        "female_sleeping": Palette(**{**female.__dict__, "is_sleeping": True}),
        "juvenile": juvenile, "skeleton": make_skeleton_palette(4605), "swamp_king": swamp,
    }


def build_apatosaurus() -> Tuple[ModelBuilder, Dict[str, Palette]]:
    """66 sculpted cubes, 256x256. Iconic heavy thick-necked Thunder Lizard with deep muscular neck,
    broad barrel hips, columnar pillar legs, and super-long tapered whip tail!"""
    m = ModelBuilder("apatosaurus", 256, 256, visible_w=7.5, visible_h=3.6)
    m.bone("root", None, (0, 0, 0))
    m.bone("body", "root", (0, 28.9, 6.5))
    m.bone("chest", "body", (0, 26.9, -3.0), rotation=(-2, 0, 0))
    m.bone("neck_1", "chest", (0, 25.4, -13.0), rotation=(-14, 0, 0))
    m.bone("neck_2", "neck_1", (0, 27.4, -26.0), rotation=(-10, 0, 0))
    m.bone("neck_3", "neck_2", (0, 29.4, -40.0), rotation=(-4, 0, 0))
    m.bone("neck_4", "neck_3", (0, 31.4, -54.0), rotation=(8, 0, 0))
    m.bone("head", "neck_4", (0, 33.9, -69.0), rotation=(26, 0, 0))
    m.bone("jaw", "head", (0, 31.9, -70.0), rotation=(1, 0, 0))
    m.bone("front_leg_right", "chest", (9.5, 23.9, -11.0), rotation=(4, 0, 0))
    m.bone("front_lower_right", "front_leg_right", (9.5, 12.9, -11.0), rotation=(-2, 0, 0))
    m.bone("front_foot_right", "front_lower_right", (9.5, 2.7, -11.0))
    m.bone("front_leg_left", "chest", (-9.5, 23.9, -11.0), rotation=(4, 0, 0))
    m.bone("front_lower_left", "front_leg_left", (-9.5, 12.9, -11.0), rotation=(-2, 0, 0))
    m.bone("front_foot_left", "front_lower_left", (-9.5, 2.7, -11.0))
    m.bone("tail_1", "body", (0, 30.9, 16.0), rotation=(-4, 0, 0))
    m.bone("tail_2", "tail_1", (0, 28.9, 32.0), rotation=(-4, 0, 0))
    m.bone("tail_3", "tail_2", (0, 27.4, 48.0), rotation=(-2, 0, 0))
    m.bone("tail_4", "tail_3", (0, 26.4, 65.0), rotation=(2, 0, 0))
    m.bone("hind_leg_right", "root", (10.5, 27.9, 11.0), rotation=(-6, 0, 0))
    m.bone("hind_shin_right", "hind_leg_right", (10.5, 14.9, 11.0), rotation=(6, 0, 0))
    m.bone("hind_foot_right", "hind_shin_right", (10.5, 2.9, 11.0))
    m.bone("hind_leg_left", "root", (-10.5, 27.9, 11.0), rotation=(-6, 0, 0))
    m.bone("hind_shin_left", "hind_leg_left", (-10.5, 14.9, 11.0), rotation=(6, 0, 0))
    m.bone("hind_foot_left", "hind_shin_left", (-10.5, 2.9, 11.0))

    # Massive deep diplodocid hips & vaulted barrel chest
    m.cube("body", (-11.2, 20.0, -3.5), (22.4, 17.6, 21.0), role="body")
    m.cube("body", (-8.6, 36.8, -2.5), (17.2, 3.0, 18.6), role="body")
    m.cube("body", (-8.8, 17.8, -2.0), (17.6, 2.8, 18.0), role="belly")
    m.sym_cube("body", 11.8, 22.0, -1.5, 2.2, 13.0, 17.0, role="body", inflate=-0.1)

    m.cube("chest", (-10.4, 18.8, -14.8), (20.8, 16.4, 13.5), role="body")
    m.cube("chest", (-7.8, 34.4, -13.8), (15.6, 2.6, 11.8), role="body")
    m.cube("chest", (-8.0, 16.8, -13.5), (16.0, 2.4, 11.5), role="belly")

    # Signature THICK, DEEP, MUSCULAR Apatosaurus "Brontosaurus" neck (noticeably beefier than Diplodocus!)
    for bn, y0, z0, w, h, length in (
        ("neck_1", 19.6, -27.2, 10.6, 12.6, 15.5),
        ("neck_2", 21.8, -41.2,  8.8, 11.0, 15.8),
        ("neck_3", 24.4, -55.2,  7.2,  9.4, 15.8),
        ("neck_4", 27.2, -69.5,  5.6,  7.8, 16.0),
    ):
        m.cube(bn, (-w * 0.5, y0, z0), (w, h, length), role="body")
        m.cube(bn, (-w * 0.36, y0 + h - 0.5, z0 + 0.5), (max(1.0, w * 0.72), 1.6, length - 1.0), role="body")
        m.cube(bn, (-w * 0.38, y0 - 1.2, z0 + 0.5), (max(1.0, w * 0.76), 1.8, length - 1.0), role="belly")  # deep throat fold!

    # Compact sloped diplodocid skull
    m.cube("head", (-3.2, 31.2, -74.6), (6.4, 5.2, 6.8), role="body", tag="eye_head")
    m.cube("head", (-2.6, 31.6, -80.4), (5.2, 3.6, 6.4), role="body")
    m.cube("jaw", (-2.4, 30.2, -79.8), (4.8, 1.8, 10.6), role="belly")

    # Super-long tapering Apatosaurus whip tail!
    for bn, yc, z0, length, w, h in (
        ("tail_1", 30.2, 15.2, 18.0, 12.2, 12.0),
        ("tail_2", 28.4, 31.2, 18.0,  8.2,  8.0),
        ("tail_3", 27.0, 47.2, 19.0,  5.0,  5.0),
        ("tail_4", 26.2, 64.2, 22.0,  2.4,  2.4),
    ):
        m.cube(bn, (-w * 0.5, yc - h * 0.48, z0), (w, h, length), role="body")
        m.cube(bn, (-w * 0.34, yc + h * 0.44, z0 + 0.6), (max(1.0, w * 0.68), 1.4, length - 1.2), role="body", inflate=-0.1)

    add_pillar_legs(m, 9.5, 23.9, 12.9, 2.7, -11.0, 10.5, 27.9, 14.9, 2.9, 11.0, 7.6, 6.4, 7.0, toenails=True)
    m.pack_uvs()

    male = Palette(
        dorsal=hex_rgb("#3e4852"), primary=hex_rgb("#5a6773"), secondary=hex_rgb("#8896a0"),
        belly=hex_rgb("#c4c8c4"), dark=hex_rgb("#21272e"), horn=hex_rgb("#e4dcc8"),
        accent=hex_rgb("#6e7e8a"), eye_iris=hex_rgb("#e0a030"), pattern="sauropod", seed=4701,
    )
    female = Palette(
        dorsal=hex_rgb("#4a5258"), primary=hex_rgb("#687278"), secondary=hex_rgb("#96a0a4"),
        belly=hex_rgb("#cccfc9"), dark=hex_rgb("#282d32"), horn=hex_rgb("#e8e1ce"),
        accent=hex_rgb("#7c8890"), eye_iris=hex_rgb("#e5aa3c"), pattern="sauropod", seed=4702,
    )
    juvenile = Palette(
        dorsal=hex_rgb("#58626a"), primary=hex_rgb("#7a868e"), secondary=hex_rgb("#a8b4ba"),
        belly=hex_rgb("#d6dad4"), dark=hex_rgb("#32383e"), horn=hex_rgb("#ece6d6"),
        accent=hex_rgb("#8e9ca4"), eye_iris=hex_rgb("#eab44a"), pattern="sauropod", seed=4703,
    )
    slate = Palette(
        dorsal=hex_rgb("#2c3848"), primary=hex_rgb("#44566e"), secondary=hex_rgb("#7c96b2"),
        belly=hex_rgb("#c4d2de"), dark=hex_rgb("#18202a"), horn=hex_rgb("#e2e8ec"),
        accent=hex_rgb("#5e7694"), eye_iris=hex_rgb("#eab236"), pattern="sauropod", seed=4704,
    )
    return m, {
        "male": male, "female": female,
        "male_sleeping": Palette(**{**male.__dict__, "is_sleeping": True}),
        "female_sleeping": Palette(**{**female.__dict__, "is_sleeping": True}),
        "juvenile": juvenile, "skeleton": make_skeleton_palette(4705), "morrison_slate": slate,
    }


def build_argentinosaurus() -> Tuple[ModelBuilder, Dict[str, Palette]]:
    """72 sculpted cubes, 256x256. Colossal Titanosaur with towering upright vaulted shoulders,
    proud elevated neck, sculpted rows of bony dermal osteoderm bosses along the back, warm savanna ochre hide!"""
    m = ModelBuilder("argentinosaurus", 256, 256, visible_w=8.0, visible_h=5.2)
    m.bone("root", None, (0, 0, 0))
    m.bone("body", "root", (0, 32.9, 6.0))
    m.bone("chest", "body", (0, 33.9, -3.0), rotation=(6, 0, 0))
    m.bone("neck_1", "chest", (0, 35.9, -16.0), rotation=(-34, 0, 0))
    m.bone("neck_2", "neck_1", (0, 35.9, -30.0), rotation=(-8, 0, 0))
    m.bone("neck_3", "neck_2", (0, 35.9, -45.0), rotation=(-4, 0, 0))
    m.bone("neck_4", "neck_3", (0, 35.9, -60.0), rotation=(8, 0, 0))
    m.bone("head", "neck_4", (0, 36.9, -75.0), rotation=(40, 0, 0))
    m.bone("jaw", "head", (0, 34.9, -76.0), rotation=(2, 0, 0))
    m.bone("front_leg_right", "chest", (11.0, 30.9, -12.0), rotation=(2, 0, 0))
    m.bone("front_lower_right", "front_leg_right", (11.0, 15.9, -12.0), rotation=(-2, 0, 0))
    m.bone("front_foot_right", "front_lower_right", (11.0, 4.1, -12.0))
    m.bone("front_leg_left", "chest", (-11.0, 30.9, -12.0), rotation=(2, 0, 0))
    m.bone("front_lower_left", "front_leg_left", (-11.0, 15.9, -12.0), rotation=(-2, 0, 0))
    m.bone("front_foot_left", "front_lower_left", (-11.0, 4.1, -12.0))
    m.bone("tail_1", "body", (0, 33.9, 16.0), rotation=(-6, 0, 0))
    m.bone("tail_2", "tail_1", (0, 32.9, 32.0), rotation=(-4, 0, 0))
    m.bone("tail_3", "tail_2", (0, 31.9, 49.0), rotation=(-2, 0, 0))
    m.bone("tail_4", "tail_3", (0, 30.9, 68.0), rotation=(-2, 0, 0))
    m.bone("hind_leg_right", "root", (11.5, 29.9, 10.0), rotation=(-6, 0, 0))
    m.bone("hind_shin_right", "hind_leg_right", (11.5, 14.9, 10.0), rotation=(6, 0, 0))
    m.bone("hind_foot_right", "hind_shin_right", (11.5, 2.9, 10.0))
    m.bone("hind_leg_left", "root", (-11.5, 29.9, 10.0), rotation=(-6, 0, 0))
    m.bone("hind_shin_left", "hind_leg_left", (-11.5, 14.9, 10.0), rotation=(6, 0, 0))
    m.bone("hind_foot_left", "hind_shin_left", (-11.5, 2.9, 10.0))

    # Colossal vaulted titanosaur body + subtle rows of armored bony osteoderm bosses!
    m.cube("body", (-12.4, 22.8, -3.5), (24.8, 19.6, 21.0), role="body", tag="spotted")
    m.cube("body", (-9.6, 41.6, -2.5), (19.2, 3.4, 18.8), role="body", tag="spotted")
    m.cube("body", (-9.8, 20.6, -2.0), (19.6, 2.8, 18.2), role="belly")
    m.sym_cube("body", 13.0, 25.0, -1.5, 2.4, 14.6, 17.0, role="body", inflate=-0.1, tag="spotted")
    for zo in (0.0, 6.5, 13.0):
        m.sym_cube("body", 4.4, 44.2, zo, 2.8, 2.0, 3.6, role="body", tag="osteo", inflate=-0.12)

    m.cube("chest", (-12.8, 23.8, -17.5), (25.6, 21.2, 16.0), role="body", tag="spotted")
    m.cube("chest", (-9.8, 44.2, -16.5), (19.6, 3.6, 14.0), role="body", tag="spotted")
    m.cube("chest", (-10.0, 21.6, -16.0), (20.0, 2.8, 13.8), role="belly")
    for zo in (-13.0, -6.5):
        m.sym_cube("chest", 4.6, 46.8, zo, 2.8, 2.2, 3.6, role="body", tag="osteo", inflate=-0.12)

    # Tall proud titanosaur 4-segment neck!
    for bn, z0, w, h in (
        ("neck_1", -31.0, 11.4, 11.6),
        ("neck_2", -46.0,  9.4,  9.8),
        ("neck_3", -61.0,  7.6,  8.2),
        ("neck_4", -76.0,  6.0,  6.8),
    ):
        m.cube(bn, (-w * 0.5, 35.9 - h * 0.48, z0), (w, h, 16.4), role="body", tag="spotted")
        m.cube(bn, (-w * 0.36, 35.9 + h * 0.44, z0 + 0.5), (max(1.0, w * 0.72), 1.6, 15.4), role="body")

    # Noble arched-nasal titanosaur skull
    m.cube("head", (-3.8, 34.0, -82.0), (7.6, 6.2, 8.2), role="body", tag="eye_head")
    m.cube("head", (-2.8, 39.4, -81.0), (5.6, 1.8, 6.4), role="body")              # arched nasal crest
    m.cube("head", (-3.0, 34.4, -87.4), (6.0, 4.2, 6.0), role="body")
    m.cube("jaw", (-2.8, 32.8, -86.6), (5.6, 2.0, 11.2), role="belly")

    for bn, yc, z0, length, w, h in (
        ("tail_1", 33.4, 15.2, 18.2, 13.0, 12.6),
        ("tail_2", 32.4, 31.2, 19.2,  9.2,  9.0),
        ("tail_3", 31.4, 48.2, 21.2,  6.0,  6.0),
        ("tail_4", 30.6, 67.2, 20.5,  3.2,  3.2),
    ):
        m.cube(bn, (-w * 0.5, yc - h * 0.48, z0), (w, h, length), role="body", tag="spotted")

    add_pillar_legs(m, 11.0, 30.9, 15.9, 4.1, -12.0, 11.5, 29.9, 14.9, 2.9, 10.0, 9.0, 7.6, 8.2, toenails=True)
    m.pack_uvs()

    male = Palette(
        dorsal=hex_rgb("#6e5438"), primary=hex_rgb("#96744e"), secondary=hex_rgb("#c8aa78"),
        belly=hex_rgb("#dfd2b4"), dark=hex_rgb("#38291a"), horn=hex_rgb("#ece4ce"),
        accent=hex_rgb("#ad8b5c"), eye_iris=hex_rgb("#e09c28"), pattern="sauropod", seed=4801,
    )
    female = Palette(
        dorsal=hex_rgb("#7c6244"), primary=hex_rgb("#a6845e"), secondary=hex_rgb("#d4b888"),
        belly=hex_rgb("#e5dac0"), dark=hex_rgb("#403120"), horn=hex_rgb("#f0e8d4"),
        accent=hex_rgb("#ba996c"), eye_iris=hex_rgb("#e5a638"), pattern="sauropod", seed=4802,
    )
    juvenile = Palette(
        dorsal=hex_rgb("#8c7254"), primary=hex_rgb("#b89872"), secondary=hex_rgb("#e0c89c"),
        belly=hex_rgb("#ece3ce"), dark=hex_rgb("#4c3c2a"), horn=hex_rgb("#f3eddc"),
        accent=hex_rgb("#caac80"), eye_iris=hex_rgb("#eab248"), pattern="sauropod", seed=4803,
    )
    redwood = Palette(
        dorsal=hex_rgb("#683424"), primary=hex_rgb("#8f4a32"), secondary=hex_rgb("#c47c54"),
        belly=hex_rgb("#dfC4a8"), dark=hex_rgb("#341810"), horn=hex_rgb("#ece0cc"),
        accent=hex_rgb("#a85e3e"), eye_iris=hex_rgb("#eb9e24"), pattern="sauropod", seed=4804,
    )
    return m, {
        "male": male, "female": female,
        "male_sleeping": Palette(**{**male.__dict__, "is_sleeping": True}),
        "female_sleeping": Palette(**{**female.__dict__, "is_sleeping": True}),
        "juvenile": juvenile, "skeleton": make_skeleton_palette(4805), "redwood": redwood,
    }


def build_patagotitan() -> Tuple[ModelBuilder, Dict[str, Palette]]:
    """56 sculpted cubes, 256x256. Visually DISTINCT from Argentinosaurus: towering seamlessly-curved
    high neck (collinear bind pivots + smooth progressive arch + tapered shoulder collar & throat dewlap),
    bold Patagonian terracotta-umber & cream banded hide!"""
    m = ModelBuilder("patagotitan", 256, 256, visible_w=8.0, visible_h=5.4)
    m.bone("root", None, (0, 0, 0))
    m.bone("body", "root", (0, 33.9, 7.5))
    m.bone("chest", "body", (0, 35.9, -4.0), rotation=(6, 0, 0))
    # Collinear bind-pose Y pivots (y=36.2) with smooth cumulative pitch rotations -> zero stair-stepping!
    m.bone("neck_1", "chest",  (0, 36.2, -16.0), rotation=(-32, 0, 0))
    m.bone("neck_2", "neck_1", (0, 36.2, -31.5), rotation=(-12, 0, 0))
    m.bone("neck_3", "neck_2", (0, 36.2, -47.0), rotation=(-6, 0, 0))
    m.bone("neck_4", "neck_3", (0, 36.2, -62.5), rotation=(6, 0, 0))
    m.bone("head",   "neck_4", (0, 36.2, -77.5), rotation=(40, 0, 0))
    m.bone("jaw",    "head",   (0, 33.8, -78.5), rotation=(1, 0, 0))
    m.bone("front_leg_right", "chest", (12.0, 32.9, -13.0), rotation=(-2, 0, 0))
    m.bone("front_lower_right", "front_leg_right", (12.0, 17.9, -13.0), rotation=(-4, 0, 0))
    m.bone("front_foot_right", "front_lower_right", (12.0, 3.9, -13.0))
    m.bone("front_leg_left", "chest", (-12.0, 32.9, -13.0), rotation=(-2, 0, 0))
    m.bone("front_lower_left", "front_leg_left", (-12.0, 17.9, -13.0), rotation=(-4, 0, 0))
    m.bone("front_foot_left", "front_lower_left", (-12.0, 3.9, -13.0))
    m.bone("tail_1", "body", (0, 34.9, 18.0), rotation=(-4, 0, 0))
    m.bone("tail_2", "tail_1", (0, 33.9, 34.0), rotation=(-4, 0, 0))
    m.bone("tail_3", "tail_2", (0, 32.9, 50.0), rotation=(-2, 0, 0))
    m.bone("tail_4", "tail_3", (0, 31.9, 66.0), rotation=(2, 0, 0))
    m.bone("hind_leg_right", "root", (11.5, 30.9, 13.0), rotation=(-6, 0, 0))
    m.bone("hind_shin_right", "hind_leg_right", (11.5, 16.9, 13.0), rotation=(6, 0, 0))
    m.bone("hind_foot_right", "hind_shin_right", (11.5, 2.9, 13.0))
    m.bone("hind_leg_left", "root", (-11.5, 30.9, 13.0), rotation=(-6, 0, 0))
    m.bone("hind_shin_left", "hind_leg_left", (-11.5, 16.9, 13.0), rotation=(6, 0, 0))
    m.bone("hind_foot_left", "hind_shin_left", (-11.5, 2.9, 13.0))

    # Broad smoothly arched titanosaur body with bold Patagonian chevron banding!
    m.cube("body", (-12.2, 24.4, -4.5), (24.4, 19.0, 23.5), role="body", tag="banded")
    m.cube("body", (-9.4, 42.6, -3.5), (18.8, 3.2, 21.0), role="body", tag="banded")
    m.cube("body", (-9.6, 22.2, -3.0), (19.2, 2.8, 20.0), role="belly")
    m.sym_cube("body", 12.8, 26.6, -2.5, 2.2, 14.0, 19.0, role="body", inflate=-0.1, tag="banded")

    m.cube("chest", (-12.6, 25.8, -17.5), (25.2, 20.6, 15.0), role="body", tag="banded")
    m.cube("chest", (-9.6, 45.6, -16.5), (19.2, 3.4, 13.2), role="body", tag="banded")
    m.cube("chest", (-9.8, 23.6, -16.0), (19.6, 2.8, 13.0), role="belly")
    # Tapered front shoulder collar bridging the massive chest cleanly into neck_1!
    m.cube("chest", (-8.4, 28.4, -19.5), (16.8, 15.6, 6.5), role="body", tag="banded")

    # Seamless sweeping high-reaching 4-segment neck (all centered on y=36.2 with 3u joint overlaps!)
    for bn, z0, length, w, h in (
        ("neck_1", -33.2, 20.2, 11.4, 11.8),
        ("neck_2", -48.7, 19.5,  9.6, 10.0),
        ("neck_3", -64.2, 19.5,  8.0,  8.4),
        ("neck_4", -79.2, 19.0,  6.4,  6.8),
    ):
        y0 = 36.2 - h * 0.5
        m.cube(bn, (-w * 0.5, y0, z0), (w, h, length), role="body", tag="banded")
        m.cube(bn, (-w * 0.36, y0 + h - 0.5, z0 + 0.6), (max(1.2, w * 0.72), 1.5, length - 1.2), role="body")
        m.cube(bn, (-w * 0.30, y0 - 1.2, z0 + 0.8), (max(1.2, w * 0.60), 1.8, length - 1.6), role="belly")

    # Sculpted domed titanosaur head centered directly on neck_4 tip (y=36.2, z=-77.5)
    m.cube("head", (-3.8, 33.2, -84.6), (7.6, 6.2, 8.6), role="body", tag="eye_head")
    m.cube("head", (-2.8, 38.6, -83.6), (5.6, 1.8, 6.4), role="body")
    m.cube("head", (-3.0, 33.6, -90.0), (6.0, 4.2, 6.0), role="body")
    m.cube("jaw",  (-2.8, 31.8, -89.2), (5.6, 2.0, 11.4), role="belly")

    for bn, yc, z0, length, w, h in (
        ("tail_1", 34.4, 17.2, 18.2, 12.6, 12.2),
        ("tail_2", 33.4, 33.2, 18.2,  8.8,  8.6),
        ("tail_3", 32.4, 49.2, 18.2,  5.6,  5.6),
        ("tail_4", 31.6, 65.2, 19.5,  3.0,  3.0),
    ):
        m.cube(bn, (-w * 0.5, yc - h * 0.48, z0), (w, h, length), role="body", tag="banded")

    add_pillar_legs(m, 12.0, 32.9, 17.9, 3.9, -13.0, 11.5, 30.9, 16.9, 2.9, 13.0, 8.8, 7.4, 8.0, toenails=True)
    m.pack_uvs()

    male = Palette(
        dorsal=hex_rgb("#5e3528"), primary=hex_rgb("#884e38"), secondary=hex_rgb("#d6b684"),
        belly=hex_rgb("#e4d4b6"), dark=hex_rgb("#2e1812"), horn=hex_rgb("#efe6d0"),
        accent=hex_rgb("#a86a4a"), eye_iris=hex_rgb("#e5a22a"), pattern="sauropod", seed=4901,
    )
    female = Palette(
        dorsal=hex_rgb("#6c4234"), primary=hex_rgb("#985e46"), secondary=hex_rgb("#dfc496"),
        belly=hex_rgb("#eae0c8"), dark=hex_rgb("#361f18"), horn=hex_rgb("#f2ebd8"),
        accent=hex_rgb("#b67a58"), eye_iris=hex_rgb("#e8ac38"), pattern="sauropod", seed=4902,
    )
    juvenile = Palette(
        dorsal=hex_rgb("#7e5240"), primary=hex_rgb("#ac7258"), secondary=hex_rgb("#e8d2a8"),
        belly=hex_rgb("#f0e8d4"), dark=hex_rgb("#42281e"), horn=hex_rgb("#f5efe0"),
        accent=hex_rgb("#c68c6a"), eye_iris=hex_rgb("#edb648"), pattern="sauropod", seed=4903,
    )
    ochre = Palette(
        dorsal=hex_rgb("#886228"), primary=hex_rgb("#ba8c3e"), secondary=hex_rgb("#ede0b4"),
        belly=hex_rgb("#f2e8cc"), dark=hex_rgb("#443012"), horn=hex_rgb("#f5eed8"),
        accent=hex_rgb("#cfa250"), eye_iris=hex_rgb("#f0b42c"), pattern="sauropod", seed=4904,
    )
    return m, {
        "male": male, "female": female,
        "male_sleeping": Palette(**{**male.__dict__, "is_sleeping": True}),
        "female_sleeping": Palette(**{**female.__dict__, "is_sleeping": True}),
        "juvenile": juvenile, "skeleton": make_skeleton_palette(4905), "patagonia_ochre": ochre,
    }


def build_mamenchisaurus() -> Tuple[ModelBuilder, Dict[str, Palette]]:
    """56 sculpted cubes, 256x256. Iconic East Asian "Longest Neck" Sauropod: dramatically sweeping
    seamless crane-like 5-segment neck (collinear bind pivots + smooth progressive arch + shoulder collar),
    scalloped dorsal crest, sleek jade-olive & bronze-spotted hide!"""
    m = ModelBuilder("mamenchisaurus", 256, 256, visible_w=8.5, visible_h=5.2)
    m.bone("root", None, (0, 0, 0))
    m.bone("body", "root", (0, 27.4, 5.5))
    m.bone("chest", "body", (0, 27.9, -2.5), rotation=(4, 0, 0))
    # Collinear bind-pose Y pivots (y=28.4) with smooth progressive crane-like S-arch -> zero stair-stepping!
    m.bone("neck_1", "chest",  (0, 28.4, -12.0), rotation=(-24, 0, 0))
    m.bone("neck_2", "neck_1", (0, 28.4, -29.5), rotation=(-10, 0, 0))
    m.bone("neck_3", "neck_2", (0, 28.4, -47.0), rotation=(-8, 0, 0))
    m.bone("neck_4", "neck_3", (0, 28.4, -64.5), rotation=(-4, 0, 0))
    m.bone("neck_5", "neck_4", (0, 28.4, -82.0), rotation=(6, 0, 0))
    m.bone("head",   "neck_5", (0, 28.4, -99.5), rotation=(38, 0, 0))
    m.bone("jaw",    "head",   (0, 26.4, -100.5), rotation=(1, 0, 0))
    m.bone("front_leg_right", "chest", (8.0, 24.9, -10.0), rotation=(-2, 0, 0))
    m.bone("front_lower_right", "front_leg_right", (8.0, 12.9, -10.0), rotation=(-2, 0, 0))
    m.bone("front_foot_right", "front_lower_right", (8.0, 2.5, -10.0))
    m.bone("front_leg_left", "chest", (-8.0, 24.9, -10.0), rotation=(-2, 0, 0))
    m.bone("front_lower_left", "front_leg_left", (-8.0, 12.9, -10.0), rotation=(-2, 0, 0))
    m.bone("front_foot_left", "front_lower_left", (-8.0, 2.5, -10.0))
    m.bone("tail_1", "body", (0, 28.4, 14.0), rotation=(-3, 0, 0))
    m.bone("tail_2", "tail_1", (0, 27.9, 27.0), rotation=(-3, 0, 0))
    m.bone("tail_3", "tail_2", (0, 26.9, 41.0), rotation=(-2, 0, 0))
    m.bone("tail_4", "tail_3", (0, 26.4, 56.0), rotation=(2, 0, 0))
    m.bone("hind_leg_right", "root", (8.0, 24.9, 10.0), rotation=(-6, 0, 0))
    m.bone("hind_shin_right", "hind_leg_right", (8.0, 12.9, 10.0), rotation=(6, 0, 0))
    m.bone("hind_foot_right", "hind_shin_right", (8.0, 1.9, 10.0))
    m.bone("hind_leg_left", "root", (-8.0, 24.9, 10.0), rotation=(-6, 0, 0))
    m.bone("hind_shin_left", "hind_leg_left", (-8.0, 12.9, 10.0), rotation=(6, 0, 0))
    m.bone("hind_foot_left", "hind_shin_left", (-8.0, 1.9, 10.0))

    # Sleek agile Asian sauropod torso + subtle dorsal dermal spine ridge!
    m.cube("body", (-9.4, 19.8, -3.0), (18.8, 15.2, 18.2), role="body", tag="spotted")
    m.cube("body", (-7.0, 34.4, -2.0), (14.0, 2.4, 16.0), role="body", tag="spotted")
    m.cube("body", (-7.2, 17.8, -1.8), (14.4, 2.4, 15.4), role="belly")
    m.cube("body", (-1.0, 36.4, -1.0), (2.0, 1.8, 14.0), role="body", tag="osteo", inflate=-0.16)

    m.cube("chest", (-9.0, 20.0, -13.0), (18.0, 15.4, 11.8), role="body", tag="spotted")
    m.cube("chest", (-6.8, 34.8, -12.0), (13.6, 2.4, 10.2), role="body", tag="spotted")
    m.cube("chest", (-7.0, 18.2, -11.8), (14.0, 2.2, 10.0), role="belly")
    # Tapered front shoulder collar bridging the chest cleanly into neck_1!
    m.cube("chest", (-6.2, 22.3, -15.0), (12.4, 12.0, 5.4), role="body", tag="spotted")

    # Extraordinary seamless 5-segment slender crane-like neck (all centered on y=28.4 with 3.5u overlaps!)
    for bn, z0, length, w, h in (
        ("neck_1", -31.2, 21.4, 9.2, 9.6),
        ("neck_2", -48.7, 21.2, 7.8, 8.2),
        ("neck_3", -66.2, 21.2, 6.6, 7.0),
        ("neck_4", -83.7, 21.2, 5.6, 6.0),
        ("neck_5", -101.2, 21.2, 4.6, 5.0),
    ):
        y0 = 28.4 - h * 0.5
        m.cube(bn, (-w * 0.5, y0, z0), (w, h, length), role="body", tag="spotted")
        m.cube(bn, (-0.8, y0 + h - 0.3, z0 + 0.8), (1.6, 1.3, length - 1.6), role="body", tag="osteo", inflate=-0.20)
        m.cube(bn, (-w * 0.34, y0 - 0.8, z0 + 0.8), (max(1.2, w * 0.68), 1.3, length - 1.6), role="belly")

    # Delicate arched Camarasaurus-like snub skull centered directly on neck_5 tip (y=28.4, z=-99.5)
    m.cube("head", (-3.0, 26.0, -106.2), (6.0, 5.0, 7.4), role="body", tag="eye_head")
    m.cube("head", (-2.2, 30.4, -105.4), (4.4, 1.5, 5.4), role="body")
    m.cube("head", (-2.4, 26.2, -110.6), (4.8, 3.6, 4.8), role="body")
    m.cube("jaw",  (-2.2, 24.8, -110.0), (4.4, 1.6, 9.6), role="belly")

    for bn, yc, z0, length, w, h in (
        ("tail_1", 28.0, 13.2, 15.2, 9.4, 9.2),
        ("tail_2", 27.4, 26.2, 16.2, 6.6, 6.6),
        ("tail_3", 26.6, 40.2, 17.2, 4.4, 4.4),
        ("tail_4", 26.2, 55.2, 19.0, 2.4, 2.4),
    ):
        m.cube(bn, (-w * 0.5, yc - h * 0.48, z0), (w, h, length), role="body", tag="spotted")

    add_pillar_legs(m, 8.0, 24.9, 12.9, 2.5, -10.0, 8.0, 24.9, 12.9, 1.9, 10.0, 6.4, 5.4, 6.0, toenails=True)
    m.pack_uvs()

    male = Palette(
        dorsal=hex_rgb("#365238"), primary=hex_rgb("#52744e"), secondary=hex_rgb("#b8a45c"),
        belly=hex_rgb("#d6d8be"), dark=hex_rgb("#1c2e1e"), horn=hex_rgb("#ebe4cc"),
        accent=hex_rgb("#889854"), eye_iris=hex_rgb("#e8a828"), pattern="sauropod", seed=5001,
    )
    female = Palette(
        dorsal=hex_rgb("#425c40"), primary=hex_rgb("#62825a"), secondary=hex_rgb("#c6b46e"),
        belly=hex_rgb("#dde0c8"), dark=hex_rgb("#223422"), horn=hex_rgb("#efe9d4"),
        accent=hex_rgb("#96a664"), eye_iris=hex_rgb("#edb238"), pattern="sauropod", seed=5002,
    )
    juvenile = Palette(
        dorsal=hex_rgb("#506c4c"), primary=hex_rgb("#74966a"), secondary=hex_rgb("#d4c482"),
        belly=hex_rgb("#e5e8d4"), dark=hex_rgb("#2c402a"), horn=hex_rgb("#f3eddc"),
        accent=hex_rgb("#a8b878"), eye_iris=hex_rgb("#f0bc48"), pattern="sauropod", seed=5003,
    )
    jade = Palette(
        dorsal=hex_rgb("#1f584e"), primary=hex_rgb("#328274"), secondary=hex_rgb("#98e0c8"),
        belly=hex_rgb("#d8f0e8"), dark=hex_rgb("#10322c"), horn=hex_rgb("#e8f4ec"),
        accent=hex_rgb("#54b8a2"), eye_iris=hex_rgb("#f2be34"), pattern="sauropod", seed=5004,
    )
    return m, {
        "male": male, "female": female,
        "male_sleeping": Palette(**{**male.__dict__, "is_sleeping": True}),
        "female_sleeping": Palette(**{**female.__dict__, "is_sleeping": True}),
        "juvenile": juvenile, "skeleton": make_skeleton_palette(5005), "sichuan_jade": jade,
    }


def build_monostegotops() -> Tuple[ModelBuilder, Dict[str, Palette]]:
    """78 sculpted cubes, 256x256. Regal Ceratopsian x Stegosaur hybrid (replacing garish neon!):
    sculpted obsidian-plum & burnished-amber tank body, 2 staggered rows of diamond stegosaur plates,
    4 ivory thagomizer tail spikes, single curved nasal horn, spiked heart-shaped frill!"""
    m = ModelBuilder("monostegotops", 256, 256, visible_w=4.8, visible_h=2.8)
    m.bone("root", None, (0, 0, 0))
    m.bone("body", "root", (0, 17.8, 4.0))
    m.bone("chest", "body", (0, 16.8, -2.0))
    m.bone("neck", "chest", (0, 16.8, -12.0), rotation=(-4, 0, 0))
    m.bone("head", "neck", (0, 17.3, -19.0), rotation=(6, 0, 0))
    m.bone("jaw", "head", (0, 14.3, -20.0), rotation=(1, 0, 0))
    m.bone("frill", "head", (0, 18.8, -19.0), rotation=(34, 0, 0))
    m.bone("front_leg_right", "chest", (7.5, 15.3, -9.0), rotation=(8, 0, 0))
    m.bone("front_lower_right", "front_leg_right", (7.5, 8.3, -9.0), rotation=(-10, 0, 0))
    m.bone("front_foot_right", "front_lower_right", (7.5, 2.0, -9.0))
    m.bone("front_leg_left", "chest", (-7.5, 15.3, -9.0), rotation=(8, 0, 0))
    m.bone("front_lower_left", "front_leg_left", (-7.5, 8.3, -9.0), rotation=(-10, 0, 0))
    m.bone("front_foot_left", "front_lower_left", (-7.5, 2.0, -9.0))
    m.bone("tail_1", "body", (0, 18.3, 9.0), rotation=(2, 0, 0))
    m.bone("tail_2", "tail_1", (0, 17.8, 19.0), rotation=(2, 0, 0))
    m.bone("tail_3", "tail_2", (0, 16.8, 31.0), rotation=(2, 0, 0))
    m.bone("hind_leg_right", "root", (8.0, 18.8, 7.0), rotation=(-10, 0, 0))
    m.bone("hind_shin_right", "hind_leg_right", (8.0, 10.3, 7.0), rotation=(16, 0, 0))
    m.bone("hind_foot_right", "hind_shin_right", (8.0, 1.8, 7.0), rotation=(-6, 0, 0))
    m.bone("hind_leg_left", "root", (-8.0, 18.8, 7.0), rotation=(-10, 0, 0))
    m.bone("hind_shin_left", "hind_leg_left", (-8.0, 10.3, 7.0), rotation=(16, 0, 0))
    m.bone("hind_foot_left", "hind_shin_left", (-8.0, 1.8, 7.0), rotation=(-6, 0, 0))

    # Massive armored ceratopsian-stegosaur body + 2 staggered rows of diamond dorsal plates!
    m.cube("body", (-8.2, 11.4, -2.5), (16.4, 12.8, 13.0), role="body")
    m.cube("body", (-6.2, 23.6, -1.6), (12.4, 2.4, 11.2), role="body")
    m.cube("body", (-6.4, 9.8, -1.5), (12.8, 2.0, 10.6), role="belly")
    # Diamond stegosaur plates along body!
    for side, zp, ph, pw in ((1, -0.5, 7.6, 5.4), (-1, 3.2, 7.2, 5.2), (1, 6.8, 6.2, 4.6)):
        m.cube("body", (side * 2.2 - 0.7, 25.0, zp - pw * 0.5), (1.4, ph, pw), role="body", tag="plate",
               inflate=-0.16, pivot=(side * 2.2, 25.2, zp), rotation=(-8, 0, side * 10))

    m.cube("chest", (-7.8, 10.8, -12.8), (15.6, 12.0, 11.6), role="body")
    m.cube("chest", (-5.8, 22.2, -11.8), (11.6, 2.2, 10.0), role="body")
    m.cube("chest", (-6.0, 9.4, -11.5), (12.0, 1.8, 9.8), role="belly")
    for side, zp, ph, pw in ((-1, -9.5, 5.2, 4.2), (1, -5.5, 6.4, 4.8)):
        m.cube("chest", (side * 2.0 - 0.7, 23.4, zp - pw * 0.5), (1.4, ph, pw), role="body", tag="plate",
               inflate=-0.16, pivot=(side * 2.0, 23.6, zp), rotation=(-8, 0, side * 10))

    m.cube("neck", (-5.6, 12.6, -19.2), (11.2, 8.8, 8.0), role="body")

    # Broad horned Monoclonius-style skull + hooked parrot beak + SINGLE MASSIVE CURVED NASAL HORN!
    m.cube("head", (-4.8, 13.8, -26.4), (9.6, 7.2, 8.2), role="body", tag="eye_head")
    m.cube("head", (-3.8, 20.4, -25.6), (7.6, 1.5, 6.8), role="body")
    m.cube("head", (-3.6, 14.2, -33.2), (7.2, 5.8, 7.4), role="body")
    m.cube("head", (-2.6, 13.0, -36.4), (5.2, 4.8, 3.8), role="beak",
           pivot=(0, 16.0, -33.2), rotation=(18, 0, 0))                            # hooked ceratopsian beak!
    # Iconic single curved nasal horn (2-segment fused chain!) + small brow horns
    add_chain(m, "head", (0.0, 19.6, -32.2), [
        (2.4, 2.6, 5.0, (12, 0, 0), "horn", 0.0, ""),
        (1.6, 1.8, 4.8, (24, 0, 0), "horn", -0.14, "tip"),
    ], axis="y", overlap=1.0)
    m.sym_cube("head", 4.2, 20.2, -25.4, 1.6, 2.6, 1.8, role="horn", inflate=-0.16, rotation=(16, 0, -24), tag="tip")
    m.cube("jaw", (-2.8, 12.2, -34.2), (5.6, 2.4, 14.5), role="belly")

    # Grand spiked heart-shaped Monoclonius frill with symmetrical ivory rim spikes!
    m.cube("frill", (-7.6, 18.6, -20.8), (15.2, 10.6, 2.4), role="body", tag="frill_trim")
    m.cube("frill", (-5.6, 28.6, -20.6), (11.2, 2.6, 2.0), role="body", tag="frill_trim")
    # Symmetrical curved frill rim hornlets!
    for fx, fy, fz, rot in (
        (3.8,  31.2, -19.8, (18, 0, -14)),
        (7.2,  28.4, -19.8, (10, 0, -44)),
        (8.4,  23.6, -19.8, (4,  0, -74)),
    ):
        add_sym_chain(m, "frill", (fx, fy, fz), [
            (1.6, 1.6, 4.2, rot, "horn", -0.14, "tip"),
        ], axis="y", overlap=1.2)

    # Armored tail with smaller stegosaur plates + 4 SHARP IVORY THAGOMIZER TAIL SPIKES!
    m.cube("tail_1", (-5.6, 14.2, 8.8), (11.2, 8.4, 11.4), role="body")
    m.cube("tail_1", (-1.8, 22.0, 12.0), (1.4, 5.0, 4.0), role="body", tag="plate", inflate=-0.16,
           pivot=(-1.1, 22.2, 14.0), rotation=(-8, 0, -10))
    m.cube("tail_2", (-3.8, 14.8, 18.6), (7.6, 6.2, 13.2), role="body")
    m.cube("tail_2", (0.6, 20.4, 21.5), (1.4, 4.0, 3.4), role="body", tag="plate", inflate=-0.18,
           pivot=(1.3, 20.6, 23.2), rotation=(-8, 0, 10))
    # Front pair of thagomizer spikes on tail_2!
    add_sym_chain(m, "tail_2", (3.2, 18.8, 28.5), [
        (1.4, 1.4, 6.4, (-16, 18, -54), "horn", -0.16, "tip"),
    ], axis="y", overlap=1.0)
    m.cube("tail_3", (-2.2, 15.0, 30.6), (4.4, 4.0, 11.8), role="body")
    # Rear pair of thagomizer spikes on tail_3!
    add_sym_chain(m, "tail_3", (2.0, 17.6, 36.2), [
        (1.3, 1.3, 5.8, (-24, 22, -60), "horn", -0.18, "tip"),
    ], axis="y", overlap=1.0)

    add_pillar_legs(m, 7.5, 15.3, 8.3, 2.0, -9.0, 8.0, 18.8, 10.3, 1.8, 7.0, 5.4, 4.4, 4.8, toenails=True)
    m.pack_uvs()

    male = Palette(
        dorsal=hex_rgb("#35283a"), primary=hex_rgb("#4f3e56"), secondary=hex_rgb("#886882"),
        belly=hex_rgb("#cfc4ba"), dark=hex_rgb("#1c1520"), horn=hex_rgb("#ece3cc"),
        accent=hex_rgb("#d68e32"), eye_iris=hex_rgb("#f0a824"), pattern="monostego", seed=5101,
    )
    female = Palette(
        dorsal=hex_rgb("#423446"), primary=hex_rgb("#5f4c64"), secondary=hex_rgb("#987a92"),
        belly=hex_rgb("#d8cec4"), dark=hex_rgb("#241b28"), horn=hex_rgb("#f0e8d4"),
        accent=hex_rgb("#de9c44"), eye_iris=hex_rgb("#f2b234"), pattern="monostego", seed=5102,
    )
    juvenile = Palette(
        dorsal=hex_rgb("#524256"), primary=hex_rgb("#746078"), secondary=hex_rgb("#ac90a6"),
        belly=hex_rgb("#e0d8cf"), dark=hex_rgb("#2e2432"), horn=hex_rgb("#f3eddc"),
        accent=hex_rgb("#e5ad5a"), eye_iris=hex_rgb("#f4bc44"), pattern="monostego", seed=5103,
    )
    violet = Palette(
        dorsal=hex_rgb("#221630"), primary=hex_rgb("#382450"), secondary=hex_rgb("#6e4c94"),
        belly=hex_rgb("#b8aec6"), dark=hex_rgb("#120b1a"), horn=hex_rgb("#f2e4ba"),
        accent=hex_rgb("#e8b63a"), eye_iris=hex_rgb("#f5c230"), pattern="monostego", seed=5104,
    )
    return m, {
        "male": male, "female": female,
        "male_sleeping": Palette(**{**male.__dict__, "is_sleeping": True}),
        "female_sleeping": Palette(**{**female.__dict__, "is_sleeping": True}),
        "juvenile": juvenile, "skeleton": make_skeleton_palette(5105), "apex_violet": violet,
    }


# ---------------------------------------------------------------------------
# Entry Point
# ---------------------------------------------------------------------------

BUILDERS: List[Tuple[str, Callable[[], Tuple[ModelBuilder, Dict[str, Palette]]]]] = [
    ("megalodon", build_megalodon),
    ("indoraptor", build_indoraptor),
    ("utahraptor", build_utahraptor),
    ("plesiosaurus", build_plesiosaurus),
    ("deinosuchus", build_deinosuchus),
    ("apatosaurus", build_apatosaurus),
    ("argentinosaurus", build_argentinosaurus),
    ("patagotitan", build_patagotitan),
    ("mamenchisaurus", build_mamenchisaurus),
    ("monostegotops", build_monostegotops),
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
