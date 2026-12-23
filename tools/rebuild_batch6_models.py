"""Rebuild Batch 6 (final 21 Tier-2 DinoWorld species) with sculpted Blockbench geometry
and cohesive 7-variant Minecraft pixel-art textures while preserving 100% animation compatibility.

Completes 100% of ALL remaining Tier-2 species across the entire 130-model DinoWorld roster:
  Group A - CarnivoreLandAI (4): ostafrikasaurus, priotrodon, yudon, compsognathus
  Group B - AquaticSwimAI   (9): ichthyosaurus, archelon, alligator_gar, arowana,
                                 goliath_tigerfish, redtail_catfish, hammerhead_shark,
                                 eurypterus, dunkleosaurus
  Group C - FlyingCreatureAI(5): passenger_pigeon, pterodactylus, dsungaripterus,
                                 metriaphodon, suchoripterus
  Group D - SemiAquaticAI   (3): prionosuchus, koolasaurus, ostaposaurus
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
import rebuild_batch5_models as b5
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
from rebuild_batch2_models import add_chain, add_sym_chain
from rebuild_batch5_models import add_theropod_hind_legs

MANIFEST_PATH = ROOT / "docs/all_127_species_manifest.json"


# ---------------------------------------------------------------------------
# Extended Pixel-Art Shaders for Batch 6 Species
# ---------------------------------------------------------------------------

_PREV_SHADE = b1._shade_body_pixel


def _shade_batch6_body(
    pal: Palette, face: str, c: CubeSpec, bone_name: str,
    lx: int, ly: int, w: int, h: int, uf: float, vf: float,
    n1: float, n2: float, micro: float,
) -> Tuple[int, int, int]:
    pat = pal.pattern
    tag = c.tag

    if pat == "yudon":
        # Royal frost-plumage apex hybrid: layered feathered coat, luminous accent tips, crisp dark bars!
        if "feather_fan" in tag or "mane" in tag:
            bar = (ly % 3 == 0)
            base = lerp_rgb(pal.dark, pal.dorsal, 0.35) if bar else lerp_rgb(pal.secondary, pal.accent, 0.45 * (1 - vf))
            return shade_rgb(base, (0.94 if lx % 2 == 0 else 1.06) * (0.94 + 0.10 * n1))
        if "crest" in tag:
            return shade_rgb(lerp_rgb(pal.accent, pal.secondary, 0.4 * n1), 0.96 + 0.10 * n2)
        if face == "down":
            return shade_rgb(pal.belly, 0.94 + 0.08 * n1)
        base = lerp_rgb(pal.dorsal, pal.primary, min(1.0, vf * 0.78))
        if vf < 0.65 and math.sin(lx * 0.72 + ly * 0.14) > 0.30:
            base = lerp_rgb(base, pal.dark, 0.45)
        elif 0.25 < vf < 0.65 and n1 > 0.64:
            base = lerp_rgb(base, pal.accent, 0.38)
        if vf > 0.72:
            base = lerp_rgb(base, pal.belly, (vf - 0.72) / 0.28 * 0.85)
        return shade_rgb(base, 0.94 + 0.12 * n2 + micro)

    if pat == "orca_marine":
        # Ichthyosaurus (standard dolphin countershading OR crisp Orca saddle pattern!)
        if "saddle" in tag:
            return shade_rgb(pal.belly, 0.96 + 0.06 * n1)
        if face == "down":
            return shade_rgb(pal.belly, 0.94 + 0.06 * n1)
        if face == "up":
            base = lerp_rgb(pal.dorsal, pal.primary, 0.30 * n1)
        else:
            if vf < 0.56:
                base = lerp_rgb(pal.dorsal, pal.primary, vf / 0.56 * 0.65)
            elif vf < 0.68:
                base = lerp_rgb(pal.primary, pal.secondary, (vf - 0.56) / 0.12)
            else:
                base = pal.belly
        return shade_rgb(base, 0.95 + 0.08 * n2 + micro)

    if pat == "seaturtle":
        # Archelon leathery ridged sea-turtle carapace + mottled ocean flippers!
        if "shell" in tag:
            # Sculpted leathery sea-turtle ridges & subtle organic scute marbling (NO checkerboard!)
            if "keel" in tag:
                return shade_rgb(lerp_rgb(pal.secondary, pal.accent, 0.45 * n1), 0.94 + 0.10 * n2)
            base = lerp_rgb(pal.dorsal, pal.primary, 0.45 * n1 + 0.25 * vf)
            if n2 > 0.66:
                base = lerp_rgb(base, pal.secondary, 0.38)
            return shade_rgb(base, 0.94 + 0.10 * n1 + micro)
        if face == "down":
            return shade_rgb(pal.belly, 0.94 + 0.08 * n1)
        base = lerp_rgb(pal.primary, pal.secondary, 0.45 * vf + 0.25 * n1)
        if n1 > 0.68:
            base = lerp_rgb(base, pal.dark, 0.35)
        return shade_rgb(base, 0.94 + 0.10 * n2 + micro)

    if pat == "freshfish":
        # Alligator Gar, Arowana, Goliath Tigerfish, Redtail Catfish: shimmering metallic scales & bright fins!
        if "gar_fin" in tag:
            # Iconic Alligator Gar warm burnt-amber/orange fins with crisp dark leopard spots!
            ray = 0.92 if ((lx + ly) % 3 == 0) else 1.05
            base = lerp_rgb(pal.accent, pal.secondary, 0.22 * (1 - vf))
            if n1 > 0.63 and n2 > 0.45:
                base = lerp_rgb(pal.dark, pal.accent, 0.16)
            return shade_rgb(base, ray * (0.94 + 0.10 * n2))
        if "bright_fin" in tag:
            # Vivid redtail / bloodfin / dragon-fin accent with subtle ray lines!
            ray = 0.91 if ((lx + ly) % 3 == 0) else 1.05
            base = lerp_rgb(pal.accent, pal.secondary, 0.35 * vf)
            return shade_rgb(base, ray * (0.94 + 0.10 * n1))
        if "barbel" in tag:
            return shade_rgb(lerp_rgb(pal.belly, pal.secondary, 0.4 * vf), 0.95 + 0.08 * n1)
        if face == "down":
            return shade_rgb(pal.belly, 0.95 + 0.08 * n1)
        if face == "up":
            base = lerp_rgb(pal.dorsal, pal.primary, 0.35 * n1)
            if "spotted" in tag and n1 > 0.62:
                base = lerp_rgb(base, pal.dark, 0.55)
        else:
            if "catfish" in tag:
                # Iconic Redtail Catfish: dark slate top -> crisp snow-white lateral stripe -> white belly!
                if vf < 0.52:
                    base = lerp_rgb(pal.dorsal, pal.primary, vf / 0.52 * 0.5)
                else:
                    base = lerp_rgb(pal.belly, pal.secondary, 0.15 * n1)
            else:
                base = lerp_rgb(pal.dorsal, pal.primary, min(1.0, vf * 0.72))
                # Metallic fish scale shimmer!
                if (lx + ly) % 2 == 0 and 0.15 < vf < 0.72:
                    base = lerp_rgb(base, pal.secondary, 0.28)
                if "spotted" in tag and vf < 0.65 and n1 > 0.65:
                    base = lerp_rgb(base, pal.dark, 0.55)
                if "striped" in tag and 0.20 < vf < 0.62 and (ly % 3 == 0):
                    base = lerp_rgb(base, pal.dark, 0.42)
                if vf > 0.72:
                    base = lerp_rgb(base, pal.belly, (vf - 0.72) / 0.28 * 0.88)
        return shade_rgb(base, 0.94 + 0.10 * n2 + micro)

    if pat == "dunkleo_armor":
        # Dunkleosaurus: weathered Devonian bone-armor skull plates + subtle riveted seams (no neon outlines!)
        if "armor" in tag:
            edge = min(uf, 1 - uf, vf, 1 - vf)
            if edge < 0.10:
                base = pal.dark
            elif edge < 0.18:
                base = lerp_rgb(pal.primary, pal.accent, 0.42)
            else:
                base = lerp_rgb(pal.dorsal, pal.primary, 0.35 + 0.30 * n1)
                if n2 > 0.68:
                    base = lerp_rgb(base, pal.accent, 0.25)
            return shade_rgb(base, 0.94 + 0.12 * n2)
        if face == "down":
            return shade_rgb(pal.belly, 0.94 + 0.08 * n1)
        base = lerp_rgb(pal.dorsal, pal.primary, min(1.0, vf * 0.78))
        if 0.22 < vf < 0.62 and math.sin(lx * 0.66) > 0.35:
            base = lerp_rgb(base, pal.accent, 0.40)
        if vf > 0.74:
            base = lerp_rgb(base, pal.belly, (vf - 0.74) / 0.26 * 0.82)
        return shade_rgb(base, 0.94 + 0.12 * n2 + micro)

    if pat == "eurypterid":
        # Eurypterus: glossy segmented chitin carapace with subtle band edges!
        if face == "down":
            return shade_rgb(pal.belly, 0.92 + 0.08 * n1)
        base = lerp_rgb(pal.dorsal, pal.primary, 0.45 * vf + 0.25 * n1)
        if face == "up" and (ly % 4 == 0):
            base = lerp_rgb(base, pal.dark, 0.38)
        elif face == "up" and (ly % 4 == 1):
            base = lerp_rgb(base, pal.secondary, 0.30)
        return shade_rgb(base, 0.94 + 0.10 * n2 + micro)

    if pat == "pigeon":
        # Passenger Pigeon: slate-blue back/head, warm rosy-peach breast, iridescent neck & barred wings!
        if "breast" in tag:
            return shade_rgb(lerp_rgb(pal.accent, pal.belly, 0.42 * vf), 0.95 + 0.08 * n1)
        if "irid" in tag:
            base = lerp_rgb(pal.secondary, pal.accent, 0.5 * math.sin(lx * 0.9 + ly * 0.5) + 0.5)
            return shade_rgb(base, 0.96 + 0.10 * n1)
        if "wing" in tag:
            bar = (ly % 4 == 0)
            base = pal.dark if bar else lerp_rgb(pal.dorsal, pal.primary, 0.45 * uf)
            return shade_rgb(base, (0.95 if lx % 2 == 0 else 1.05) * (0.94 + 0.08 * n1))
        if face == "down":
            return shade_rgb(pal.belly, 0.95 + 0.08 * n1)
        base = lerp_rgb(pal.dorsal, pal.primary, min(1.0, vf * 0.75))
        if vf > 0.66:
            base = lerp_rgb(base, pal.accent, (vf - 0.66) / 0.34 * 0.75)
        return shade_rgb(base, 0.95 + 0.08 * n2 + micro)

    if pat == "ptero_clean":
        # Clean distinct Pterosaurs & Flying Hybrids (vivid crest, veined leathery wing membrane, dark spar!)
        if "crest" in tag:
            if vf < 0.22:
                base = pal.dark
            else:
                base = lerp_rgb(pal.accent, pal.secondary, 0.45 * (1 - vf))
            return shade_rgb(base, 0.95 + 0.10 * n1)
        if "spar" in tag:
            return shade_rgb(lerp_rgb(pal.dorsal, pal.dark, 0.40), 0.94 + 0.10 * n1)
        if "membrane" in tag:
            # Subtle veined leathery wing membrane with dark trailing edge!
            vein = 0.90 if (lx % 4 == 0) else 1.04
            base = lerp_rgb(pal.primary, pal.secondary, 0.55 * vf)
            if vf > 0.80:
                base = lerp_rgb(base, pal.dark, 0.52)
            elif 0.30 < vf < 0.62 and n1 > 0.62:
                base = lerp_rgb(base, pal.accent, 0.45)
            return shade_rgb(base, vein * (0.94 + 0.08 * n2))
        if face == "down":
            return shade_rgb(pal.belly, 0.94 + 0.08 * n1)
        base = lerp_rgb(pal.dorsal, pal.primary, min(1.0, vf * 0.78))
        if vf > 0.72:
            base = lerp_rgb(base, pal.belly, (vf - 0.72) / 0.28 * 0.85)
        return shade_rgb(base, 0.94 + 0.10 * n2 + micro)

    if pat == "amphib_hybrid":
        # Prionosuchus, Koolasaurus, Ostaposaurus: mottled river amphibian hide + vivid sail/scutes!
        if "sail" in tag:
            rib = math.sin(lx * 0.82) > 0.18
            base = pal.dark if vf < 0.18 else (lerp_rgb(pal.accent, pal.secondary, 0.4 * (1 - vf)) if rib else lerp_rgb(pal.dorsal, pal.primary, 0.5))
            return shade_rgb(base, 0.95 + 0.10 * n1)
        if "scute" in tag:
            return shade_rgb(lerp_rgb(pal.dark, pal.accent, 0.35 * (1 - vf)), 0.94 + 0.10 * n2)
        if face == "down":
            return shade_rgb(pal.belly, 0.94 + 0.08 * n1)
        if face == "up":
            base = lerp_rgb(pal.dorsal, pal.primary, 0.40 * n1)
            if math.sin(ly * 0.62) > 0.32:
                base = lerp_rgb(base, pal.dark, 0.46)
        else:
            base = lerp_rgb(pal.dorsal, pal.primary, min(1.0, vf * 0.76))
            if 0.14 < vf < 0.64 and math.sin(lx * 0.64) > 0.28:
                base = lerp_rgb(base, pal.accent, 0.48)
            if vf > 0.72:
                base = lerp_rgb(base, pal.belly, (vf - 0.72) / 0.28 * 0.85)
        return shade_rgb(base, 0.94 + 0.12 * n2 + micro)

    return _PREV_SHADE(pal, face, c, bone_name, lx, ly, w, h, uf, vf, n1, n2, micro)


b1._shade_body_pixel = _shade_batch6_body


# ---------------------------------------------------------------------------
# Reusable Helpers for Batch 6
# ---------------------------------------------------------------------------

def add_sprawling_amphib_legs(
    m: ModelBuilder,
    fx: float, fsx: float, fy: float, ffy: float, fz: float,
    hx: float, hsx: float, hy: float, hfy: float, hz: float,
    u_thick: float = 3.6, s_thick: float = 3.0, foot_w: float = 4.2,
):
    for side, u_bn, s_bn, f_bn, xp, sxp, yp, fyp, zp in (
        (1, "front_leg_right", "front_shin_right", "front_foot_right", fx, fsx, fy, ffy, fz),
        (-1, "front_leg_left", "front_shin_left", "front_foot_left", fx, fsx, fy, ffy, fz),
        (1, "hind_leg_right", "hind_shin_right", "hind_foot_right", hx, hsx, hy, hfy, hz),
        (-1, "hind_leg_left", "hind_shin_left", "hind_foot_left", hx, hsx, hy, hfy, hz),
    ):
        ulen = abs(sxp - xp) + 2.4
        ox_u = (xp - 1.2) if side > 0 else -(xp - 1.2 + ulen)
        m.cube(u_bn, (ox_u, yp - u_thick * 0.45, zp - u_thick * 0.5), (ulen, u_thick, u_thick), role="body")
        cx = side * sxp
        sh = yp - fyp + 1.8
        m.cube(s_bn, (cx - s_thick * 0.5, fyp - 0.4, zp - s_thick * 0.5), (s_thick, sh, s_thick), role="body")
        m.cube(f_bn, (cx - foot_w * 0.5, fyp - 1.6, zp - foot_w * 0.85), (foot_w, 1.9, foot_w * 1.18), role="body")
        for x_off in (-foot_w * 0.32, 0.0, foot_w * 0.32):
            m.cube(f_bn, (cx + x_off - 0.5, fyp - 1.6, zp - foot_w * 1.05), (1.0, 1.0, 1.4), role="claw", inflate=-0.26)


def add_ptero_legs(m: ModelBuilder, lx: float, ly_u: float, ly_s: float, ly_f: float, lz: float):
    for side, u_bn, s_bn, f_bn in (
        (1, "hind_leg_right", "hind_shin_right", "hind_foot_right"),
        (-1, "hind_leg_left", "hind_shin_left", "hind_foot_left"),
    ):
        cx = side * lx
        m.cube(u_bn, (cx - 0.9, ly_s - 0.3, lz - 1.0), (1.8, ly_u - ly_s + 1.4, 2.0), role="body")
        m.cube(s_bn, (cx - 0.65, ly_f - 0.2, lz - 0.7), (1.3, ly_s - ly_f + 1.0, 1.4), role="body")
        m.cube(f_bn, (cx - 1.0, max(0.0, ly_f - 0.9), lz - 2.4), (2.0, 1.1, 3.2), role="body", inflate=-0.12)


# ---------------------------------------------------------------------------
# Group A: 4 Remaining Tier-2 Carnivores
# ---------------------------------------------------------------------------

def build_ostafrikasaurus() -> Tuple[ModelBuilder, Dict[str, Palette]]:
    """66 sculpted cubes, 256x256. Early Jurassic African Spinosaurid:
    long slender crocodilian fish-snapping snout + small nasal crest, elevated ridged spine
    along chest -> body -> tail_1, long hooked 3-clawed fishing arms, warm savanna ochre stripes!"""
    m = ModelBuilder("ostafrikasaurus", 256, 256, visible_w=5.8, visible_h=3.0)
    m.bone("root", None, (0, 0, 0))
    m.bone("body", "root", (0, 23.5, 2.5))
    m.bone("chest", "body", (0, 23.5, -1.5), rotation=(4, 0, 0))
    m.bone("neck_1", "chest", (0, 23.6, -7.5), rotation=(-22, 0, 0))
    m.bone("neck_2", "neck_1", (0, 23.6, -13.5), rotation=(-14, 0, 0))
    m.bone("head", "neck_2", (0, 23.6, -19.5), rotation=(34, 0, 0))
    m.bone("jaw", "head", (0, 21.0, -20.5), rotation=(2, 0, 0))
    m.bone("arm_right", "chest", (5.0, 21.5, -9.5), rotation=(24, 0, -8))
    m.bone("forearm_right", "arm_right", (5.0, 15.5, -9.5), rotation=(-40, 0, 0))
    m.bone("arm_left", "chest", (-5.0, 21.5, -9.5), rotation=(24, 0, 8))
    m.bone("forearm_left", "arm_left", (-5.0, 15.5, -9.5), rotation=(-40, 0, 0))
    m.bone("tail_1", "body", (0, 24.5, 9.0), rotation=(-2, 0, 0))
    m.bone("tail_2", "tail_1", (0, 24.5, 20.0), rotation=(-1, 0, 0))
    m.bone("tail_3", "tail_2", (0, 24.5, 32.0))
    m.bone("tail_4", "tail_3", (0, 24.5, 44.0), rotation=(1, 0, 0))
    m.bone("hind_leg_right", "root", (5.5, 24.0, 3.0), rotation=(-22, 0, 0))
    m.bone("hind_shin_right", "hind_leg_right", (5.5, 15.5, 3.0), rotation=(48, 0, 0))
    m.bone("hind_ankle_right", "hind_shin_right", (5.5, 7.6, 3.0), rotation=(-38, 0, 0))
    m.bone("hind_foot_right", "hind_ankle_right", (5.5, 0.4, 3.0), rotation=(12, 0, 0))
    m.bone("hind_leg_left", "root", (-5.5, 24.0, 3.0), rotation=(-22, 0, 0))
    m.bone("hind_shin_left", "hind_leg_left", (-5.5, 15.5, 3.0), rotation=(48, 0, 0))
    m.bone("hind_ankle_left", "hind_shin_left", (-5.5, 7.6, 3.0), rotation=(-38, 0, 0))
    m.bone("hind_foot_left", "hind_ankle_left", (-5.5, 0.4, 3.0), rotation=(12, 0, 0))

    # Lean spinosaurid torso + continuous low ridged spine!
    m.cube("body", (-5.0, 17.0, -2.4), (10.0, 11.4, 12.6), role="body", tag="striped")
    m.cube("body", (-3.6, 27.8, -1.6), (7.2, 1.6, 11.0), role="body", tag="striped")
    m.cube("body", (-3.6, 15.8, -1.6), (7.2, 1.6, 10.8), role="belly")
    m.cube("body", (-0.9, 28.8, -3.2), (1.8, 3.4, 13.4), role="body", tag="sail", inflate=-0.18)

    m.cube("chest", (-4.6, 17.2, -11.4), (9.2, 10.8, 11.4), role="body", tag="striped")
    m.cube("chest", (-3.4, 27.4, -10.6), (6.8, 1.5, 10.0), role="body", tag="striped")
    m.cube("chest", (-3.4, 16.0, -10.6), (6.8, 1.5, 9.8), role="belly")
    m.cube("chest", (-0.85, 28.2, -10.2), (1.7, 2.8, 11.4), role="body", tag="sail", inflate=-0.18)

    # Seamless collinear slender neck (y=23.6)
    m.cube("neck_1", (-3.4, 20.0, -15.0), (6.8, 7.0, 9.4), role="body", tag="striped")
    m.cube("neck_2", (-2.7, 20.4, -21.0), (5.4, 6.2, 9.2), role="body", tag="striped")

    # Iconic LONG NARROW CROCODILIAN SPINOSAURID SKULL + SMALL NASAL CREST + HOOKED ROSETTE TIP!
    m.cube("head", (-3.3, 20.8, -27.2), (6.6, 5.8, 8.6), role="body", tag="eye_head")
    m.cube("head", (-2.1, 21.4, -40.2), (4.2, 3.8, 13.8), role="body", tag="striped")
    m.cube("head", (-2.4, 21.2, -42.4), (4.8, 3.4, 3.0), role="body")               # terminal rosette tip
    m.cube("head", (-0.8, 25.0, -32.2), (1.6, 2.8, 6.4), role="body", tag="crest", inflate=-0.18)
    for zt in (-41.4, -38.4, -35.4, -32.4, -29.4):
        m.sym_cube("head", 1.8, 20.2, zt, 1.0, 1.6, 1.0, role="tooth", inflate=-0.30)
    m.cube("jaw", (-2.0, 19.2, -40.8), (4.0, 2.0, 21.0), role="belly")

    # Long powerful fish-hooking spinosaurid arms + oversized thumb claws!
    for side, a_bn, fa_bn in ((1, "arm_right", "forearm_right"), (-1, "arm_left", "forearm_left")):
        cx = side * 5.0
        m.cube(a_bn, (cx - 1.3, 15.0, -10.8), (2.6, 7.4, 2.8), role="body")
        m.cube(fa_bn, (cx - 1.1, 6.4, -10.6), (2.2, 9.8, 2.4), role="body")
        for x_off, cl in ((-0.65, 3.8), (0.0, 3.2), (0.65, 2.8)):
            m.cube(fa_bn, (cx + x_off - 0.5, 6.4 - cl, -11.0), (1.0, cl + 0.6, 1.2), role="claw", inflate=-0.24)

    for bn, z0, length, w, h, has_r in (
        ("tail_1",  8.2, 13.4, 7.4, 7.8, True),
        ("tail_2", 19.2, 14.4, 5.4, 6.0, False),
        ("tail_3", 31.2, 14.4, 3.6, 4.4, False),
        ("tail_4", 43.2, 14.8, 2.0, 3.0, False),
    ):
        m.cube(bn, (-w * 0.5, 24.5 - h * 0.48, z0), (w, h, length), role="body", tag="striped")
        if has_r:
            m.cube(bn, (-0.8, 28.0, z0 + 0.6), (1.6, 2.4, 10.4), role="body", tag="sail", inflate=-0.20)

    add_theropod_hind_legs(m, 5.5, 24.0, 15.5, 7.6, 0.4, 3.0, 4.2, 7.4, 3.0, 2.4, 4.2, 5.6, sickle=False)
    m.pack_uvs()

    male = Palette(
        dorsal=hex_rgb("#543c22"), primary=hex_rgb("#886234"), secondary=hex_rgb("#d4a852"),
        belly=hex_rgb("#e4d8ba"), dark=hex_rgb("#261a0e"), horn=hex_rgb("#efe6d0"),
        accent=hex_rgb("#c45828"), eye_iris=hex_rgb("#f0a822"), pattern="theropod", seed=6601,
    )
    female = Palette(
        dorsal=hex_rgb("#62482c"), primary=hex_rgb("#987242"), secondary=hex_rgb("#dec06c"),
        belly=hex_rgb("#eae0c6"), dark=hex_rgb("#2e2012"), horn=hex_rgb("#f2ebd6"),
        accent=hex_rgb("#b86438"), eye_iris=hex_rgb("#f0b230"), pattern="theropod", seed=6602,
    )
    juvenile = Palette(
        dorsal=hex_rgb("#725838"), primary=hex_rgb("#ac8452"), secondary=hex_rgb("#e8ce84"),
        belly=hex_rgb("#f0e8d2"), dark=hex_rgb("#382818"), horn=hex_rgb("#f5efe0"),
        accent=hex_rgb("#cc7848"), eye_iris=hex_rgb("#f4bc40"), pattern="theropod", seed=6603,
    )
    bronze = Palette(
        dorsal=hex_rgb("#383c40"), primary=hex_rgb("#5e6468"), secondary=hex_rgb("#c89854"),
        belly=hex_rgb("#dcd4c4"), dark=hex_rgb("#1c1e20"), horn=hex_rgb("#f0e8d6"),
        accent=hex_rgb("#d87c2c"), eye_iris=hex_rgb("#f5b624"), pattern="theropod", seed=6604,
    )
    return m, {
        "male": male, "female": female,
        "male_sleeping": Palette(**{**male.__dict__, "is_sleeping": True}),
        "female_sleeping": Palette(**{**female.__dict__, "is_sleeping": True}),
        "juvenile": juvenile, "skeleton": make_skeleton_palette(6605), "savanna_bronze": bronze,
    }


def build_priotrodon() -> Tuple[ModelBuilder, Dict[str, Palette]]:
    """68 sculpted cubes, 256x256. Iconic Dimetrodon x Troodon Hybrid:
    TOWERING CONTINUOUS DIMETRODON FAN SAIL spanning chest -> body -> tail_1 -> tail_2
    with zero V-notch, sinister narrow predator skull + twin swept brow horns,
    obsidian-indigo scales contrasting with incandescent amber-crimson veined sail!"""
    m = ModelBuilder("priotrodon", 256, 256, visible_w=6.0, visible_h=4.0)
    m.bone("root", None, (0, 0, 0))
    m.bone("body", "root", (0, 24.2, 2.5))
    m.bone("chest", "body", (0, 24.2, -2.0), rotation=(4, 0, 0))
    m.bone("neck_1", "chest", (0, 24.2, -7.5), rotation=(-22, 0, 0))
    m.bone("neck_2", "neck_1", (0, 24.2, -13.5), rotation=(-14, 0, 0))
    m.bone("head", "neck_2", (0, 24.2, -19.5), rotation=(34, 0, 0))
    m.bone("jaw", "head", (0, 21.4, -20.5), rotation=(2, 0, 0))
    m.bone("arm_right", "chest", (5.5, 22.2, -10.0), rotation=(26, 0, -8))
    m.bone("forearm_right", "arm_right", (5.5, 16.2, -10.0), rotation=(-42, 0, 0))
    m.bone("arm_left", "chest", (-5.5, 22.2, -10.0), rotation=(26, 0, 8))
    m.bone("forearm_left", "arm_left", (-5.5, 16.2, -10.0), rotation=(-42, 0, 0))
    m.bone("tail_1", "body", (0, 25.2, 9.0), rotation=(-2, 0, 0))
    m.bone("tail_2", "tail_1", (0, 25.2, 20.0), rotation=(-1, 0, 0))
    m.bone("tail_3", "tail_2", (0, 25.2, 32.0))
    m.bone("tail_4", "tail_3", (0, 25.2, 44.0), rotation=(1, 0, 0))
    m.bone("hind_leg_right", "root", (6.0, 24.7, 3.0), rotation=(-22, 0, 0))
    m.bone("hind_shin_right", "hind_leg_right", (6.0, 16.2, 3.0), rotation=(48, 0, 0))
    m.bone("hind_ankle_right", "hind_shin_right", (6.0, 7.6, 3.0), rotation=(-38, 0, 0))
    m.bone("hind_foot_right", "hind_ankle_right", (6.0, 0.4, 3.0), rotation=(12, 0, 0))
    m.bone("hind_leg_left", "root", (-6.0, 24.7, 3.0), rotation=(-22, 0, 0))
    m.bone("hind_shin_left", "hind_leg_left", (-6.0, 16.2, 3.0), rotation=(48, 0, 0))
    m.bone("hind_ankle_left", "hind_shin_left", (-6.0, 7.6, 3.0), rotation=(-38, 0, 0))
    m.bone("hind_foot_left", "hind_ankle_left", (-6.0, 0.4, 3.0), rotation=(12, 0, 0))

    # Muscular predator torso + COLOSSAL UNBROKEN DIMETRODON FAN SAIL!
    m.cube("body", (-5.4, 17.0, -2.5), (10.8, 12.2, 13.0), role="body")
    m.cube("body", (-3.8, 28.6, -1.6), (7.6, 1.8, 11.4), role="body")
    m.cube("body", (-3.8, 15.6, -1.6), (7.6, 1.8, 11.2), role="belly")
    # Towering arched central sail overlapped cleanly into chest & tail_1!
    m.cube("body", (-0.9, 29.6, -4.0), (1.8, 13.6, 14.8), role="body", tag="sail", inflate=-0.20)
    m.cube("body", (-0.8, 42.4, -2.0), (1.6, 2.8, 10.6), role="body", tag="sail", inflate=-0.24)

    m.cube("chest", (-5.0, 17.2, -12.0), (10.0, 11.6, 12.2), role="body")
    m.cube("chest", (-3.6, 28.2, -11.0), (7.2, 1.6, 10.6), role="body")
    m.cube("chest", (-3.6, 15.8, -11.0), (7.2, 1.6, 10.4), role="belly")
    m.cube("chest", (-0.85, 29.2, -10.6), (1.7, 11.4, 11.8), role="body", tag="sail", inflate=-0.20)
    m.cube("chest", (-0.8, 28.8, -12.2), (1.6, 6.2, 2.8), role="body", tag="sail", inflate=-0.22)

    # Seamless sinuous neck (y=24.2)
    m.cube("neck_1", (-3.6, 20.4, -15.2), (7.2, 7.6, 9.4), role="body")
    m.cube("neck_2", (-3.0, 20.8, -21.2), (6.0, 6.8, 9.2), role="body")

    # Sinister razor-toothed Troodon-Dimetrodon hybrid skull + swept horns!
    m.cube("head", (-3.6, 21.2, -27.8), (7.2, 6.2, 9.0), role="body", tag="eye_head")
    m.sym_cube("head", 3.0, 26.8, -25.6, 1.3, 2.4, 5.6, role="body", tag="crest", inflate=-0.18, rotation=(-16, 0, -14))
    m.cube("head", (-2.6, 21.6, -39.6), (5.2, 4.8, 12.6), role="body")
    for zt in (-38.4, -35.4, -32.4, -29.4):
        m.sym_cube("head", 2.2, 20.2, zt, 1.0, 2.0, 1.0, role="tooth", inflate=-0.28)
    m.cube("jaw", (-2.4, 19.2, -38.6), (4.8, 2.4, 18.6), role="belly")

    for side, a_bn, fa_bn in ((1, "arm_right", "forearm_right"), (-1, "arm_left", "forearm_left")):
        cx = side * 5.5
        m.cube(a_bn, (cx - 1.3, 15.8, -11.2), (2.6, 7.4, 2.8), role="body")
        m.cube(fa_bn, (cx - 1.1, 8.0, -11.0), (2.2, 9.0, 2.4), role="body")
        for x_off in (-0.65, 0.0, 0.65):
            m.cube(fa_bn, (cx + x_off - 0.5, 5.2, -11.4), (1.0, 3.0, 1.2), role="claw", inflate=-0.26)

    for bn, z0, length, w, h, sh in (
        ("tail_1",  8.2, 13.4, 8.2, 8.2, 9.6),
        ("tail_2", 19.2, 14.4, 5.8, 5.8, 5.6),
        ("tail_3", 31.2, 14.4, 3.8, 3.8, 0.0),
        ("tail_4", 43.2, 15.2, 2.4, 2.4, 0.0),
    ):
        m.cube(bn, (-w * 0.5, 25.2 - h * 0.48, z0), (w, h, length), role="body")
        if sh > 0:
            m.cube(bn, (-0.85, 25.2 + h * 0.36, z0 + 0.4), (1.7, sh, length - 0.8), role="body", tag="sail", inflate=-0.20)

    add_theropod_hind_legs(m, 6.0, 24.7, 16.2, 7.6, 0.4, 3.0, 4.4, 7.8, 3.2, 2.6, 4.4, 5.8, sickle=False)
    m.pack_uvs()

    male = Palette(
        dorsal=hex_rgb("#1c2030"), primary=hex_rgb("#303850"), secondary=hex_rgb("#f5b836"),
        belly=hex_rgb("#9ca4b4"), dark=hex_rgb("#0e1018"), horn=hex_rgb("#f0e8d4"),
        accent=hex_rgb("#d83824"), eye_iris=hex_rgb("#ffae18"), pattern="spinoraptor", seed=6701,
    )
    female = Palette(
        dorsal=hex_rgb("#262a3a"), primary=hex_rgb("#3e4660"), secondary=hex_rgb("#ecc258"),
        belly=hex_rgb("#aeb4c2"), dark=hex_rgb("#141620"), horn=hex_rgb("#f2ecda"),
        accent=hex_rgb("#c64c34"), eye_iris=hex_rgb("#f5b82c"), pattern="spinoraptor", seed=6702,
    )
    juvenile = Palette(
        dorsal=hex_rgb("#32384c"), primary=hex_rgb("#505a76"), secondary=hex_rgb("#f2d074"),
        belly=hex_rgb("#bcc2ce"), dark=hex_rgb("#1c202c"), horn=hex_rgb("#f5f0e2"),
        accent=hex_rgb("#dc6448"), eye_iris=hex_rgb("#f8c440"), pattern="spinoraptor", seed=6703,
    )
    molten = Palette(
        dorsal=hex_rgb("#201818"), primary=hex_rgb("#3c2624"), secondary=hex_rgb("#ffe048"),
        belly=hex_rgb("#785850"), dark=hex_rgb("#100a0a"), horn=hex_rgb("#f4e2bc"),
        accent=hex_rgb("#ff5a14"), eye_iris=hex_rgb("#ff9e10"), pattern="spinoraptor", seed=6704,
    )
    return m, {
        "male": male, "female": female,
        "male_sleeping": Palette(**{**male.__dict__, "is_sleeping": True}),
        "female_sleeping": Palette(**{**female.__dict__, "is_sleeping": True}),
        "juvenile": juvenile, "skeleton": make_skeleton_palette(6705), "molten": molten,
    }


def build_yudon() -> Tuple[ModelBuilder, Dict[str, Palette]]:
    """80 sculpted cubes, 256x256. Colossal Yutyrannus x Troodon Feathered Apex Hybrid:
    rich frost-slate & midnight-indigo winter plumage (no flat washed-out ice!),
    continuous shaggy dorsal mane across head -> neck -> chest -> body -> tail_1..3,
    feathered wing-arms, huge frost-barred tail fan, twin crystalline brow crests & sickle claws!"""
    m = ModelBuilder("yudon", 256, 256, visible_w=6.6, visible_h=3.6)
    m.bone("root", None, (0, 0, 0))
    m.bone("body", "root", (0, 26.8, 3.0))
    m.bone("chest", "body", (0, 26.8, -2.0), rotation=(4, 0, 0))
    m.bone("neck_1", "chest", (0, 27.0, -8.5), rotation=(-22, 0, 0))
    m.bone("neck_2", "neck_1", (0, 27.0, -15.5), rotation=(-14, 0, 0))
    m.bone("head", "neck_2", (0, 27.0, -22.5), rotation=(34, 0, 0))
    m.bone("jaw", "head", (0, 23.8, -23.5), rotation=(2, 0, 0))
    m.bone("arm_right", "chest", (6.5, 23.8, -11.0), rotation=(24, 0, -8))
    m.bone("forearm_right", "arm_right", (6.5, 17.3, -11.0), rotation=(-44, 0, 0))
    m.bone("arm_left", "chest", (-6.5, 23.8, -11.0), rotation=(24, 0, 8))
    m.bone("forearm_left", "arm_left", (-6.5, 17.3, -11.0), rotation=(-44, 0, 0))
    m.bone("tail_1", "body", (0, 27.8, 10.0), rotation=(-2, 0, 0))
    m.bone("tail_2", "tail_1", (0, 27.8, 22.0), rotation=(-1, 0, 0))
    m.bone("tail_3", "tail_2", (0, 27.8, 35.0))
    m.bone("tail_4", "tail_3", (0, 27.8, 48.0), rotation=(1, 0, 0))
    m.bone("hind_leg_right", "root", (7.0, 27.3, 3.0), rotation=(-22, 0, 0))
    m.bone("hind_shin_right", "hind_leg_right", (7.0, 17.6, 3.0), rotation=(48, 0, 0))
    m.bone("hind_ankle_right", "hind_shin_right", (7.0, 8.2, 3.0), rotation=(-38, 0, 0))
    m.bone("hind_foot_right", "hind_ankle_right", (7.0, 0.2, 3.0), rotation=(12, 0, 0))
    m.bone("sickle_base_right", "hind_foot_right", (5.0, 0.7, 0.6), rotation=(-44, 0, 0))
    m.bone("sickle_tip_right", "sickle_base_right", (5.0, 2.2, -2.9), rotation=(46, 0, 0))
    m.bone("hind_leg_left", "root", (-7.0, 27.3, 3.0), rotation=(-22, 0, 0))
    m.bone("hind_shin_left", "hind_leg_left", (-7.0, 17.6, 3.0), rotation=(48, 0, 0))
    m.bone("hind_ankle_left", "hind_shin_left", (-7.0, 8.2, 3.0), rotation=(-38, 0, 0))
    m.bone("hind_foot_left", "hind_ankle_left", (-7.0, 0.2, 3.0), rotation=(12, 0, 0))
    m.bone("sickle_base_left", "hind_foot_left", (-5.0, 0.7, 0.6), rotation=(-44, 0, 0))
    m.bone("sickle_tip_left", "sickle_base_left", (-5.0, 2.2, -2.9), rotation=(46, 0, 0))

    # Colossal thickly feathered Yutyrannus-Troodon body + continuous flowing dorsal feather mane!
    m.cube("body", (-6.4, 18.6, -3.2), (12.8, 15.0, 14.6), role="body")
    m.cube("body", (-4.6, 33.0, -2.2), (9.2, 2.4, 12.6), role="body")
    m.cube("body", (-4.6, 17.0, -2.2), (9.2, 2.0, 12.4), role="belly")
    m.cube("body", (-2.2, 34.8, -3.6), (4.4, 3.8, 14.4), role="body", tag="mane", inflate=-0.16)

    m.cube("chest", (-6.0, 18.8, -13.2), (12.0, 14.4, 13.4), role="body")
    m.cube("chest", (-4.4, 32.6, -12.2), (8.8, 2.2, 11.6), role="body")
    m.cube("chest", (-4.4, 17.2, -12.2), (8.8, 2.0, 11.4), role="belly")
    m.cube("chest", (-2.2, 34.2, -12.4), (4.4, 3.6, 12.8), role="body", tag="mane", inflate=-0.16)

    # Seamless thick feathered neck (y=27.0) with continuing shaggy dorsal crest mane!
    m.cube("neck_1", (-4.6, 22.4, -17.0), (9.2, 9.2, 10.6), role="body")
    m.cube("neck_1", (-1.8, 31.2, -16.4), (3.6, 3.2, 9.4), role="body", tag="mane", inflate=-0.18)
    m.cube("neck_2", (-3.8, 22.8, -24.0), (7.6, 8.2, 10.4), role="body")
    m.cube("neck_2", (-1.6, 30.6, -23.4), (3.2, 2.8, 9.2), role="body", tag="mane", inflate=-0.18)

    # Regal feathered Tyrannosaur-Troodon skull + twin crystalline brow crests + occipital feather crown!
    m.cube("head", (-4.4, 23.4, -31.8), (8.8, 7.6, 10.6), role="body", tag="eye_head")
    m.sym_cube("head", 3.6, 30.4, -30.2, 1.6, 2.8, 6.2, role="body", tag="crest", inflate=-0.16, rotation=(-14, 0, -14))
    m.cube("head", (-2.6, 30.2, -25.2), (5.2, 3.4, 7.6), role="body", tag="mane", inflate=-0.18,
           pivot=(0, 30.6, -22.5), rotation=(-28, 0, 0))
    m.cube("head", (-3.2, 23.8, -42.6), (6.4, 5.8, 11.6), role="body")
    m.cube("head", (-1.0, 29.2, -41.4), (2.0, 2.0, 9.2), role="body", tag="crest", inflate=-0.18)
    for zt in (-41.4, -38.4, -35.4, -32.4):
        m.sym_cube("head", 2.7, 22.4, zt, 1.1, 2.0, 1.1, role="tooth", inflate=-0.26)
    m.cube("jaw", (-3.0, 21.2, -41.6), (6.0, 2.8, 19.2), role="belly")

    # Powerful feathered predator wing-arms + 3 sharp talons!
    for side, a_bn, fa_bn in ((1, "arm_right", "forearm_right"), (-1, "arm_left", "forearm_left")):
        cx = side * 6.5
        m.cube(a_bn, (cx - 1.5, 16.8, -12.4), (3.0, 7.8, 3.2), role="body")
        m.cube(fa_bn, (cx - 1.2, 8.6, -12.2), (2.4, 9.6, 2.6), role="body")
        m.cube(fa_bn, (cx - 0.7, 9.4, -10.2), (1.4, 8.0, 7.2), role="body", tag="feather_fan", inflate=-0.20)
        for x_off in (-0.7, 0.0, 0.7):
            m.cube(fa_bn, (cx + x_off - 0.5, 5.4, -12.6), (1.0, 3.4, 1.2), role="claw", inflate=-0.24)

    # Shaggy-crested winter predator tail + GRAND FEATHERED TAIL FAN!
    m.cube("tail_1", (-4.6, 23.2,  9.2), (9.2, 9.2, 13.8), role="body")
    m.cube("tail_1", (-1.6, 32.0, 10.0), (3.2, 3.0, 12.2), role="body", tag="mane", inflate=-0.18)
    m.cube("tail_2", (-3.3, 24.4, 21.2), (6.6, 6.8, 14.8), role="body")
    m.cube("tail_2", (-1.3, 30.8, 22.0), (2.6, 2.4, 13.2), role="body", tag="mane", inflate=-0.20)
    m.cube("tail_3", (-2.2, 25.4, 34.2), (4.4, 4.8, 14.8), role="body")
    m.cube("tail_3", (-4.4, 27.0, 36.6), (8.8, 1.6, 12.0), role="body", tag="feather_fan", inflate=-0.18)
    m.cube("tail_4", (-1.4, 26.2, 47.2), (2.8, 3.0, 16.8), role="body")
    m.cube("tail_4", (-6.2, 27.0, 48.0), (12.4, 1.6, 17.6), role="body", tag="feather_fan", inflate=-0.18)
    m.cube("tail_4", (-3.8, 27.0, 64.8), (7.6, 1.4,  5.6), role="body", tag="feather_fan", inflate=-0.22)

    add_theropod_hind_legs(
        m, 7.0, 27.3, 17.6, 8.2, 0.2, 3.0, 5.2, 9.0, 4.0, 3.0, 5.2, 6.8,
        sickle=True, sx=5.0, sb_y=0.7, sb_z=0.6, st_y=2.2, st_z=-2.9,
    )
    m.pack_uvs()

    male = Palette(
        dorsal=hex_rgb("#243448"), primary=hex_rgb("#3e5874"), secondary=hex_rgb("#a8cce0"),
        belly=hex_rgb("#dde8f0"), dark=hex_rgb("#111a26"), horn=hex_rgb("#f0ece0"),
        accent=hex_rgb("#54d0e6"), eye_iris=hex_rgb("#f5c228"), pattern="yudon", seed=6801,
    )
    female = Palette(
        dorsal=hex_rgb("#2f4054"), primary=hex_rgb("#4e6a86"), secondary=hex_rgb("#bad8e8"),
        belly=hex_rgb("#e4eef4"), dark=hex_rgb("#182230"), horn=hex_rgb("#f2efe4"),
        accent=hex_rgb("#74c8dc"), eye_iris=hex_rgb("#f4ca3c"), pattern="yudon", seed=6802,
    )
    juvenile = Palette(
        dorsal=hex_rgb("#3c5066"), primary=hex_rgb("#62809c"), secondary=hex_rgb("#cce4f0"),
        belly=hex_rgb("#ecf4f8"), dark=hex_rgb("#223040"), horn=hex_rgb("#f5f2e8"),
        accent=hex_rgb("#8cd8ea"), eye_iris=hex_rgb("#f8d250"), pattern="yudon", seed=6803,
    )
    arctic = Palette(
        dorsal=hex_rgb("#1a1830"), primary=hex_rgb("#302c54"), secondary=hex_rgb("#9c8ce0"),
        belly=hex_rgb("#c8c6e4"), dark=hex_rgb("#0c0a18"), horn=hex_rgb("#e8f0f8"),
        accent=hex_rgb("#48f0e4"), eye_iris=hex_rgb("#5cf5ff"), pattern="yudon", seed=6804,
    )
    return m, {
        "male": male, "female": female,
        "male_sleeping": Palette(**{**male.__dict__, "is_sleeping": True}),
        "female_sleeping": Palette(**{**female.__dict__, "is_sleeping": True}),
        "juvenile": juvenile, "skeleton": make_skeleton_palette(6805), "arctic_midnight": arctic,
    }


def build_compsognathus() -> Tuple[ModelBuilder, Dict[str, Palette]]:
    """44 sculpted cubes, 256x256. Tiny Agile Jurassic Pack Hunter ("Compy"):
    sleek tapered bird-like body, collinear seamless curved neck, dainty sharp triangular head,
    tucked tiny 2-fingered arms, ultra-long slender balancing whip tail, rich banded forest jade!"""
    m = ModelBuilder("compsognathus", 256, 256, visible_w=2.8, visible_h=1.4)
    m.bone("root", None, (0, 0, 0))
    m.bone("body", "root", (0, 10.4, 0.0))
    m.bone("neck", "body", (0, 10.6, -4.5), rotation=(-34, 0, 0))
    m.bone("head", "neck", (0, 10.6, -9.0), rotation=(34, 0, 0))
    m.bone("jaw", "head", (0, 9.6, -9.5), rotation=(2, 0, 0))
    m.bone("tail_1", "body", (0, 10.6, 3.0), rotation=(-2, 0, 0))
    m.bone("tail_2", "tail_1", (0, 10.6, 9.0))
    m.bone("tail_3", "tail_2", (0, 10.6, 17.0), rotation=(2, 0, 0))
    m.bone("arm_right", "body", (2.0, 9.9, -4.0), rotation=(18, 0, -6))
    m.bone("arm_left", "body", (-2.0, 9.9, -4.0), rotation=(18, 0, 6))
    m.bone("hind_leg_right", "root", (2.0, 10.4, 0.5), rotation=(-22, 0, 0))
    m.bone("hind_shin_right", "hind_leg_right", (2.0, 7.1, 0.5), rotation=(48, 0, 0))
    m.bone("hind_ankle_right", "hind_shin_right", (2.0, 3.5, 0.5), rotation=(-38, 0, 0))
    m.bone("hind_foot_right", "hind_ankle_right", (2.0, 0.3, 0.5), rotation=(12, 0, 0))
    m.bone("hind_leg_left", "root", (-2.0, 10.4, 0.5), rotation=(-22, 0, 0))
    m.bone("hind_shin_left", "hind_leg_left", (-2.0, 7.1, 0.5), rotation=(48, 0, 0))
    m.bone("hind_ankle_left", "hind_shin_left", (-2.0, 3.5, 0.5), rotation=(-38, 0, 0))
    m.bone("hind_foot_left", "hind_ankle_left", (-2.0, 0.3, 0.5), rotation=(12, 0, 0))

    # Sleek tapered little Compy body!
    m.cube("body", (-2.1, 7.8, -5.2), (4.2, 4.8, 8.8), role="body", tag="striped")
    m.cube("body", (-1.5, 12.2, -4.4), (3.0, 1.0, 7.2), role="body", tag="striped")
    m.cube("body", (-1.5, 7.0, -4.4), (3.0, 1.0, 7.0), role="belly")

    # Seamless curved slender neck (collinear y=10.6)
    m.cube("neck", (-1.2, 9.4, -9.8), (2.4, 2.5, 6.2), role="body", tag="striped")

    # Dainty sharp Compsognathus skull + tiny crest tuft!
    m.cube("head", (-1.4, 9.4, -12.6), (2.8, 2.4, 4.0), role="body", tag="eye_head")
    m.cube("head", (-1.0, 9.6, -16.4), (2.0, 1.7, 4.2), role="body")
    m.cube("jaw", (-0.95, 8.8, -15.6), (1.9, 1.0, 6.6), role="belly")

    # Tiny agile forelimbs
    for side, bn in ((1, "arm_right"), (-1, "arm_left")):
        cx = side * 2.0
        m.cube(bn, (cx - 0.55, 6.8, -4.6), (1.1, 3.4, 1.2), role="body", inflate=-0.14)
        m.cube(bn, (cx - 0.5, 5.4, -5.2), (1.0, 1.8, 1.1), role="claw", inflate=-0.30)

    # Ultra-long slender counterbalance whip tail!
    m.cube("tail_1", (-1.2, 9.4,  2.4), (2.4, 2.4, 7.6), role="body", tag="striped")
    m.cube("tail_2", (-0.85, 9.8,  8.4), (1.7, 1.7, 9.6), role="body", tag="striped", inflate=-0.12)
    m.cube("tail_3", (-0.65, 10.0, 16.4), (1.3, 1.3, 10.4), role="body", tag="striped", inflate=-0.20)

    add_theropod_hind_legs(m, 2.0, 10.4, 7.1, 3.5, 0.3, 0.5, 1.6, 3.2, 1.2, 1.0, 1.8, 2.8, sickle=False)
    m.pack_uvs()

    male = Palette(
        dorsal=hex_rgb("#265224"), primary=hex_rgb("#488a34"), secondary=hex_rgb("#c4d848"),
        belly=hex_rgb("#e8e4a8"), dark=hex_rgb("#142a12"), horn=hex_rgb("#f0ead4"),
        accent=hex_rgb("#88b836"), eye_iris=hex_rgb("#f5c224"), pattern="theropod", seed=6901,
    )
    female = Palette(
        dorsal=hex_rgb("#346030"), primary=hex_rgb("#5a9844"), secondary=hex_rgb("#cedc62"),
        belly=hex_rgb("#ece8b8"), dark=hex_rgb("#1c341a"), horn=hex_rgb("#f2ecda"),
        accent=hex_rgb("#96c24c"), eye_iris=hex_rgb("#f2ca36"), pattern="theropod", seed=6902,
    )
    juvenile = Palette(
        dorsal=hex_rgb("#42723c"), primary=hex_rgb("#6eae54"), secondary=hex_rgb("#dce67a"),
        belly=hex_rgb("#f2eec8"), dark=hex_rgb("#264222"), horn=hex_rgb("#f5f0e2"),
        accent=hex_rgb("#a8d062"), eye_iris=hex_rgb("#f5d048"), pattern="theropod", seed=6903,
    )
    crimson = Palette(
        dorsal=hex_rgb("#7c1c18"), primary=hex_rgb("#ba3424"), secondary=hex_rgb("#f09838"),
        belly=hex_rgb("#eed6b0"), dark=hex_rgb("#380c0a"), horn=hex_rgb("#f4ead6"),
        accent=hex_rgb("#e05a28"), eye_iris=hex_rgb("#f8c824"), pattern="theropod", seed=6904,
    )
    return m, {
        "male": male, "female": female,
        "male_sleeping": Palette(**{**male.__dict__, "is_sleeping": True}),
        "female_sleeping": Palette(**{**female.__dict__, "is_sleeping": True}),
        "juvenile": juvenile, "skeleton": make_skeleton_palette(6905), "crimson": crimson,
    }


# ---------------------------------------------------------------------------
# Group B: 9 Remaining Tier-2 Aquatic Species
# ---------------------------------------------------------------------------

def build_ichthyosaurus() -> Tuple[ModelBuilder, Dict[str, Palette]]:
    """44 sculpted cubes, 256x256. Sleek Jurassic "Fish Lizard":
    streamlined teardrop dolphin body, swept dorsal fin, long narrow toothed beak with big
    ocean-adapted eyes, wing-like hydrofoil flippers, tall crescent vertical tail fluke!"""
    m = ModelBuilder("ichthyosaurus", 256, 256, visible_w=4.4, visible_h=2.0)
    m.bone("root", None, (0, 0, 0))
    m.bone("body", "root", (0, 13.6, -3.0))
    m.bone("head", "body", (0, 13.6, -14.0))
    m.bone("jaw", "head", (0, 11.1, -15.0), rotation=(-2, 0, 0))
    m.bone("tail_1", "body", (0, 13.6, 7.0))
    m.bone("tail_2", "tail_1", (0, 13.6, 18.0))
    m.bone("tail_3", "tail_2", (0, 13.6, 29.0))
    m.bone("front_flipper_right", "body", (5.2, 9.6, -9.0), rotation=(-6, 24, -16))
    m.bone("front_flipper_left", "body", (-5.2, 9.6, -9.0), rotation=(-6, -24, 16))
    m.bone("hind_flipper_right", "tail_1", (4.0, 9.6, 10.0), rotation=(-6, 24, -16))
    m.bone("hind_flipper_left", "tail_1", (-4.0, 9.6, 10.0), rotation=(-6, -24, 16))

    # Streamlined dolphin-like teardrop fuselage + swept dorsal fin!
    m.cube("body", (-5.4, 8.2, -14.5), (10.8, 10.8, 22.5), role="body")
    m.cube("body", (-4.0, 18.4, -12.5), (8.0, 2.0, 18.5), role="body")
    m.cube("body", (-4.0, 6.8, -12.5), (8.0, 1.8, 18.5), role="belly")
    m.sym_cube("body", 5.8, 10.0, -11.5, 1.4, 7.2, 16.5, role="body", inflate=-0.12)
    # Swept dolphin-like dorsal fin!
    m.cube("body", (-0.8, 19.6, -3.5), (1.6, 9.6, 6.4), role="fin", inflate=-0.20,
           pivot=(0, 20.0, -2.0), rotation=(-34, 0, 0))
    m.cube("body", (-0.65, 25.8, 0.2), (1.3, 4.4, 3.6), role="fin", inflate=-0.26,
           pivot=(0, 26.0, 1.5), rotation=(-46, 0, 0))

    # Sleek tapered dolphin-like toothed beak + big Ichthyosaur eyes!
    m.cube("head", (-4.2, 10.2, -21.8), (8.4, 7.4, 8.8), role="body", tag="eye_head")
    m.cube("head", (-3.0, 16.8, -20.8), (6.0, 1.4, 7.2), role="body")
    m.cube("head", (-2.2, 11.4, -30.4), (4.4, 3.6, 9.4), role="body")
    m.cube("head", (-1.4, 11.6, -37.2), (2.8, 2.4, 7.4), role="body")               # slender needle beak!
    for zt in (-35.6, -32.2, -28.8, -25.4):
        m.sym_cube("head", 1.2, 10.8, zt, 1.0, 1.1, 1.0, role="tooth", inflate=-0.36)
    m.cube("jaw", (-1.9, 9.8, -35.8), (3.8, 1.8, 21.6), role="belly")

    # Tapered tail + vertical lunate/crescent marine reptile tail fluke!
    m.cube("tail_1", (-4.2, 9.2,  6.2), (8.4, 8.8, 13.0), role="body")
    m.cube("tail_2", (-2.6, 10.6, 17.2), (5.2, 6.0, 12.8), role="body")
    m.cube("tail_3", (-1.5, 11.6, 28.2), (3.0, 4.0, 6.2), role="body")
    m.cube("tail_3", (-0.8, 13.6, 32.0), (1.6, 13.0, 5.2), role="fin", inflate=-0.22,
           pivot=(0, 14.0, 32.8), rotation=(-38, 0, 0))
    m.cube("tail_3", (-0.8, 1.4, 32.0), (1.6, 12.2, 5.2), role="fin", inflate=-0.22,
           pivot=(0, 13.2, 32.8), rotation=(38, 0, 0))

    # Swept hydrofoil paddles!
    for side, bn, x0, z0, w1, w2 in (
        (1, "front_flipper_right", 4.6, -9.0, 7.2, 5.2),
        (-1, "front_flipper_left", 4.6, -9.0, 7.2, 5.2),
        (1, "hind_flipper_right", 3.6, 10.0, 4.6, 3.4),
        (-1, "hind_flipper_left", 3.6, 10.0, 4.6, 3.4),
    ):
        mir = side < 0
        ox1 = x0 if side > 0 else -(x0 + w1)
        ox2 = (x0 + w1 - 0.8) if side > 0 else -(x0 + w1 - 0.8 + w2)
        m.cube(bn, (ox1, 8.8, z0 - 2.6), (w1, 1.6, 5.4), role="fin", inflate=-0.12, mirror=mir)
        m.cube(bn, (ox2, 9.0, z0 - 1.6), (w2, 1.2, 3.6), role="fin", inflate=-0.20, mirror=mir,
               pivot=(side * (x0 + w1), 9.6, z0), rotation=(0, side * 14, 0))

    m.pack_uvs()

    male = Palette(
        dorsal=hex_rgb("#1c3650"), primary=hex_rgb("#345a7c"), secondary=hex_rgb("#78a0be"),
        belly=hex_rgb("#e8eef2"), dark=hex_rgb("#0e1c2a"), horn=hex_rgb("#f0ece0"),
        accent=hex_rgb("#4c7ea4"), eye_iris=hex_rgb("#f0c038"), pattern="orca_marine", seed=7001,
    )
    female = Palette(
        dorsal=hex_rgb("#26425c"), primary=hex_rgb("#446c8e"), secondary=hex_rgb("#8cb2ce"),
        belly=hex_rgb("#eef2f5"), dark=hex_rgb("#142434"), horn=hex_rgb("#f2eee4"),
        accent=hex_rgb("#5e90b4"), eye_iris=hex_rgb("#f2c848"), pattern="orca_marine", seed=7002,
    )
    juvenile = Palette(
        dorsal=hex_rgb("#34526e"), primary=hex_rgb("#5880a2"), secondary=hex_rgb("#a2c6de"),
        belly=hex_rgb("#f2f6f8"), dark=hex_rgb("#1e3042"), horn=hex_rgb("#f4f1e8"),
        accent=hex_rgb("#74a4c6"), eye_iris=hex_rgb("#f5d058"), pattern="orca_marine", seed=7003,
    )
    orca = Palette(
        dorsal=hex_rgb("#12151a"), primary=hex_rgb("#1e232c"), secondary=hex_rgb("#d6dde4"),
        belly=hex_rgb("#f4f6f8"), dark=hex_rgb("#080a0d"), horn=hex_rgb("#f2eee4"),
        accent=hex_rgb("#3a4250"), eye_iris=hex_rgb("#28303a"), pattern="orca_marine", seed=7004,
    )
    return m, {
        "male": male, "female": female,
        "male_sleeping": Palette(**{**male.__dict__, "is_sleeping": True}),
        "female_sleeping": Palette(**{**female.__dict__, "is_sleeping": True}),
        "juvenile": juvenile, "skeleton": make_skeleton_palette(7005), "orca": orca,
    }


def build_archelon() -> Tuple[ModelBuilder, Dict[str, Palette]]:
    """50 sculpted cubes, 256x256. Colossal Giant Cretaceous Sea Turtle (Archelon):
    multi-tiered domed oval leathery carapace with 3 longitudinal bony keels & ventral plastron,
    hooked parrot-beak turtle skull, 4 colossal articulated winged sea-turtle flippers!"""
    m = ModelBuilder("archelon", 256, 256, visible_w=6.2, visible_h=2.0)
    m.bone("root", None, (0, 0, 0))
    m.bone("body", "root", (0, 9.9, 0.0))
    m.bone("neck", "body", (0, 9.9, -17.0))
    m.bone("head", "neck", (0, 10.2, -23.0))
    m.bone("jaw", "head", (0, 8.2, -24.0), rotation=(1, 0, 0))
    m.bone("tail_1", "body", (0, 8.4, 18.0))
    m.bone("front_flipper_right", "body", (13.0, 7.9, -10.0), rotation=(-4, 20, -8))
    m.bone("front_flipper_tip_right", "front_flipper_right", (27.0, 7.9, -10.0), rotation=(0, 18, -6))
    m.bone("front_flipper_left", "body", (-13.0, 7.9, -10.0), rotation=(-4, -20, 8))
    m.bone("front_flipper_tip_left", "front_flipper_left", (-27.0, 7.9, -10.0), rotation=(0, -18, 6))
    m.bone("hind_flipper_right", "body", (11.0, 7.9, 12.0), rotation=(-4, 20, -8))
    m.bone("hind_flipper_tip_right", "hind_flipper_right", (20.0, 7.9, 12.0), rotation=(0, 18, -6))
    m.bone("hind_flipper_left", "body", (-11.0, 7.9, 12.0), rotation=(-4, -20, 8))
    m.bone("hind_flipper_tip_left", "hind_flipper_left", (-20.0, 7.9, 12.0), rotation=(0, -18, 6))

    # Sculpted domed oval Archelon carapace (layered oval rim + vaulted dome + 3 bony keels + plastron!)
    m.cube("body", (-14.0, 7.2, -16.5), (28.0, 5.2, 33.0), role="body", tag="shell")
    m.cube("body", (-11.2, 12.0, -14.5), (22.4, 3.6, 29.0), role="body", tag="shell")
    m.cube("body", (-7.6, 15.2, -11.5), (15.2, 2.4, 23.0), role="body", tag="shell")
    # Tapered front & rear oval carapace lobes (no hard square box!)
    m.cube("body", (-10.0, 7.6, -20.5), (20.0, 4.4, 5.0), role="body", tag="shell")
    m.cube("body", (-9.0, 7.6, 15.5), (18.0, 4.0, 5.5), role="body", tag="shell")
    m.cube("body", (-5.5, 7.8, 20.0), (11.0, 3.0, 3.4), role="body", tag="shell")
    # Iconic 3 longitudinal leatherback carapace keels!
    m.cube("body", (-1.1, 17.2, -11.0), (2.2, 1.4, 22.0), role="body", tag="shell keel", inflate=-0.16)
    m.sym_cube("body", 7.2, 15.0, -13.0, 1.8, 1.3, 26.0, role="body", tag="shell keel", inflate=-0.16)
    # Pale flat underside plastron!
    m.cube("body", (-10.8, 5.2, -15.0), (21.6, 2.4, 30.0), role="belly")

    # Muscular sea-turtle neck & iconic hooked parrot-beak head!
    m.cube("neck", (-3.4, 7.4, -24.0), (6.8, 5.4, 8.2), role="body")
    m.cube("head", (-3.8, 7.6, -30.8), (7.6, 5.6, 8.8), role="body", tag="eye_head")
    m.cube("head", (-2.8, 12.6, -29.8), (5.6, 1.4, 7.2), role="body")
    m.cube("head", (-2.6, 7.4, -35.4), (5.2, 4.4, 5.4), role="beak")               # hooked parrot beak!
    m.cube("head", (-2.0, 6.4, -36.4), (4.0, 3.0, 2.4), role="beak",
           pivot=(0, 8.8, -34.2), rotation=(24, 0, 0))                              # hooked beak tip!
    m.cube("jaw", (-2.5, 6.2, -33.2), (5.0, 2.0, 10.2), role="belly")
    m.cube("tail_1", (-2.2, 7.0, 17.0), (4.4, 3.2, 9.6), role="body")

    # Colossal articulated 2-segment winged sea-turtle flippers!
    for side, bn1, bn2, x1, x2, z0, l1, l2, d1, d2 in (
        (1, "front_flipper_right", "front_flipper_tip_right", 11.8, 26.0, -10.0, 15.6, 14.5, 8.6, 6.2),
        (-1, "front_flipper_left", "front_flipper_tip_left", 11.8, 26.0, -10.0, 15.6, 14.5, 8.6, 6.2),
        (1, "hind_flipper_right", "hind_flipper_tip_right", 9.8, 19.2, 12.0, 10.8, 9.4, 7.4, 5.2),
        (-1, "hind_flipper_left", "hind_flipper_tip_left", 9.8, 19.2, 12.0, 10.8, 9.4, 7.4, 5.2),
    ):
        mir = side < 0
        ox1 = x1 if side > 0 else -(x1 + l1)
        ox2 = x2 if side > 0 else -(x2 + l2)
        m.cube(bn1, (ox1, 6.8, z0 - d1 * 0.5), (l1, 2.4, d1), role="fin", inflate=-0.08, mirror=mir)
        m.cube(bn2, (ox2, 7.1, z0 - d2 * 0.5), (l2, 1.8, d2), role="fin", inflate=-0.16, mirror=mir)

    m.pack_uvs()

    male = Palette(
        dorsal=hex_rgb("#2e3e36"), primary=hex_rgb("#485e50"), secondary=hex_rgb("#909c7c"),
        belly=hex_rgb("#dfd8be"), dark=hex_rgb("#18221e"), horn=hex_rgb("#ece4cc"),
        accent=hex_rgb("#748664"), eye_iris=hex_rgb("#e0a62c"), pattern="seaturtle", seed=7101,
    )
    female = Palette(
        dorsal=hex_rgb("#384a40"), primary=hex_rgb("#566e5e"), secondary=hex_rgb("#9eaa8a"),
        belly=hex_rgb("#e5dfd0"), dark=hex_rgb("#202a24"), horn=hex_rgb("#f0e9d4"),
        accent=hex_rgb("#829472"), eye_iris=hex_rgb("#e6b03a"), pattern="seaturtle", seed=7102,
    )
    juvenile = Palette(
        dorsal=hex_rgb("#445a4e"), primary=hex_rgb("#688270"), secondary=hex_rgb("#b0bc9c"),
        belly=hex_rgb("#ece7d8"), dark=hex_rgb("#28362e"), horn=hex_rgb("#f4efe0"),
        accent=hex_rgb("#94a884"), eye_iris=hex_rgb("#ecb848"), pattern="seaturtle", seed=7103,
    )
    jade = Palette(
        dorsal=hex_rgb("#1b524a"), primary=hex_rgb("#2e7c70"), secondary=hex_rgb("#e29864"),
        belly=hex_rgb("#ece2c8"), dark=hex_rgb("#0e2c28"), horn=hex_rgb("#f2ead6"),
        accent=hex_rgb("#e8b658"), eye_iris=hex_rgb("#f2be32"), pattern="seaturtle", seed=7104,
    )
    return m, {
        "male": male, "female": female,
        "male_sleeping": Palette(**{**male.__dict__, "is_sleeping": True}),
        "female_sleeping": Palette(**{**female.__dict__, "is_sleeping": True}),
        "juvenile": juvenile, "skeleton": make_skeleton_palette(7105), "coral_jade": jade,
    }


def build_alligator_gar() -> Tuple[ModelBuilder, Dict[str, Palette]]:
    """44 sculpted cubes, 256x256. Armored Ancient River Pike:
    streamlined cylindrical ganoid-scaled torpedo body, long broad flat alligator jaws studded
    with needle teeth, rear-set dorsal & anal fins, rounded paddle tail, spotted olive camouflage!"""
    m = ModelBuilder("alligator_gar", 256, 256, visible_w=4.2, visible_h=1.2)
    m.bone("root", None, (0, 0, 0))
    m.bone("body", "root", (0, 8.9, -5.0))
    m.bone("head", "body", (0, 8.9, -12.0))
    m.bone("jaw", "head", (0, 7.4, -13.0))
    m.bone("tail_1", "body", (0, 8.9, 1.0))
    m.bone("tail_2", "tail_1", (0, 8.9, 12.0))
    m.bone("tail_3", "tail_2", (0, 8.9, 21.0))
    m.bone("pectoral_fin_right", "body", (3.3, 6.9, -9.0), rotation=(28, -14, 44))
    m.bone("pectoral_fin_left", "body", (-3.3, 6.9, -9.0), rotation=(28, 14, -44))
    m.bone("pelvic_fin_right", "tail_1", (2.8, 6.9, 4.0), rotation=(28, -14, 44))
    m.bone("pelvic_fin_left", "tail_1", (-2.8, 6.9, 4.0), rotation=(28, 14, -44))

    m.cube("body", (-3.5, 6.0, -12.2), (7.0, 5.8, 13.8), role="body", tag="spotted")
    m.cube("body", (-2.5, 11.4, -11.4), (5.0, 1.1, 12.2), role="body", tag="spotted")
    m.cube("body", (-2.5, 5.2, -11.4), (5.0, 1.1, 12.0), role="belly")

    # Iconic long flat broad Alligator Gar jaws + interlocking teeth!
    m.cube("head", (-3.4, 6.4, -18.2), (6.8, 5.0, 7.2), role="body", tag="eye_head spotted")
    m.cube("head", (-2.3, 7.4, -29.8), (4.6, 2.6, 12.4), role="body", tag="spotted")
    for zt in (-28.6, -25.8, -23.0, -20.2):
        m.sym_cube("head", 2.0, 6.8, zt, 1.0, 1.1, 1.0, role="tooth", inflate=-0.34)
    m.cube("jaw", (-2.1, 6.0, -29.0), (4.2, 1.6, 16.8), role="belly")

    # Rear-set dorsal & anal fins (signature Gar anatomy!) + rounded spotted amber paddle tail!
    m.cube("tail_1", (-3.0, 6.4,  0.4), (6.0, 5.0, 12.4), role="body", tag="spotted")
    m.cube("tail_2", (-2.1, 7.0, 11.4), (4.2, 3.8, 10.6), role="body", tag="spotted")
    m.cube("tail_2", (-0.6, 10.4, 14.5), (1.2, 4.8, 5.4), role="body", tag="gar_fin", inflate=-0.24,
           pivot=(0, 10.6, 15.0), rotation=(-28, 0, 0))
    m.cube("tail_2", (-0.6, 3.0, 14.8), (1.2, 4.6, 5.0), role="body", tag="gar_fin", inflate=-0.24,
           pivot=(0, 7.2, 15.2), rotation=(28, 0, 0))
    m.cube("tail_3", (-1.1, 7.6, 20.4), (2.2, 2.6, 4.8), role="body", tag="spotted")
    m.cube("tail_3", (-0.6, 5.2, 23.4), (1.2, 7.4, 8.2), role="body", tag="gar_fin", inflate=-0.22)  # rounded spotted amber gar tail!

    for side, bn, x0, z0, l in (
        (1, "pectoral_fin_right", 3.0, -9.0, 5.4), (-1, "pectoral_fin_left", 3.0, -9.0, 5.4),
        (1, "pelvic_fin_right", 2.5, 4.0, 4.4), (-1, "pelvic_fin_left", 2.5, 4.0, 4.4),
    ):
        ox = x0 - 0.5 if side > 0 else -(x0 + 0.7)
        m.cube(bn, (ox, 1.6, z0), (1.2, 5.4, l), role="body", tag="gar_fin", inflate=-0.22)

    m.pack_uvs()

    male = Palette(
        dorsal=hex_rgb("#364828"), primary=hex_rgb("#586e40"), secondary=hex_rgb("#e09848"),
        belly=hex_rgb("#e2e0c8"), dark=hex_rgb("#1c2014"), horn=hex_rgb("#f0ead4"),
        accent=hex_rgb("#c65e20"), eye_iris=hex_rgb("#e8b024"), pattern="freshfish", seed=7201,
    )
    female = Palette(
        dorsal=hex_rgb("#425432"), primary=hex_rgb("#687e4e"), secondary=hex_rgb("#e4a65c"),
        belly=hex_rgb("#e8e6d2"), dark=hex_rgb("#22281a"), horn=hex_rgb("#f2ecda"),
        accent=hex_rgb("#be682c"), eye_iris=hex_rgb("#edb834"), pattern="freshfish", seed=7202,
    )
    juvenile = Palette(
        dorsal=hex_rgb("#50643e"), primary=hex_rgb("#78905c"), secondary=hex_rgb("#ecb672"),
        belly=hex_rgb("#eeecdc"), dark=hex_rgb("#2a3220"), horn=hex_rgb("#f5f0e2"),
        accent=hex_rgb("#d27838"), eye_iris=hex_rgb("#f2c244"), pattern="freshfish", seed=7203,
    )
    platinum = Palette(
        dorsal=hex_rgb("#c8d0d8"), primary=hex_rgb("#e4eaf0"), secondary=hex_rgb("#f6f9fc"),
        belly=hex_rgb("#ffffff"), dark=hex_rgb("#7a8c9e"), horn=hex_rgb("#f8f6f0"),
        accent=hex_rgb("#a8c8e2"), eye_iris=hex_rgb("#3a4a58"), pattern="freshfish", seed=7204,
    )
    return m, {
        "male": male, "female": female,
        "male_sleeping": Palette(**{**male.__dict__, "is_sleeping": True}),
        "female_sleeping": Palette(**{**female.__dict__, "is_sleeping": True}),
        "juvenile": juvenile, "skeleton": make_skeleton_palette(7205), "platinum": platinum,
    }


def build_arowana() -> Tuple[ModelBuilder, Dict[str, Palette]]:
    """42 sculpted cubes, 256x256. Living-Fossil "Dragon Fish" (Osteoglossum):
    sleek compressed metallic ribbon body, iconic upturned drawbridge jaw with twin chin barbels,
    long sweeping blade-like pectoral fins, continuous dorsal/anal ribbon fins & burnished gold scales!"""
    m = ModelBuilder("arowana", 256, 256, visible_w=4.0, visible_h=1.4)
    m.bone("root", None, (0, 0, 0))
    m.bone("body", "root", (0, 9.8, -5.0))
    m.bone("head", "body", (0, 10.3, -12.0))
    m.bone("jaw", "head", (0, 7.8, -13.0))
    m.bone("tail_1", "body", (0, 9.8, 2.0))
    m.bone("tail_2", "tail_1", (0, 9.8, 14.0))
    m.bone("tail_3", "tail_2", (0, 9.8, 26.0))
    m.bone("pectoral_fin_right", "body", (2.8, 6.8, -10.0), rotation=(28, -14, 44))
    m.bone("pectoral_fin_left", "body", (-2.8, 6.8, -10.0), rotation=(28, 14, -44))
    m.bone("pelvic_fin_right", "tail_1", (2.3, 6.6, 2.0), rotation=(28, -14, 44))
    m.bone("pelvic_fin_left", "tail_1", (-2.3, 6.6, 2.0), rotation=(28, 14, -44))

    # Compressed metallic ribbon dragon-fish body!
    m.cube("body", (-2.8, 5.4, -12.4), (5.6, 8.6, 15.2), role="body")
    m.cube("body", (-1.9, 13.6, -11.4), (3.8, 1.1, 13.4), role="body")
    m.cube("body", (-1.9, 4.6, -11.4), (3.8, 1.1, 13.2), role="belly")

    # Iconic upturned drawbridge jaw + twin whisker chin barbels!
    m.cube("head", (-2.8, 7.2, -20.2), (5.6, 6.0, 9.0), role="body", tag="eye_head")
    m.cube("jaw", (-2.2, 6.2, -23.6), (4.4, 3.0, 11.4), role="body",
           pivot=(0, 7.8, -13.0), rotation=(-14, 0, 0))                              # upturned dragon jaw!
    m.sym_cube("jaw", 1.2, 9.0, -25.8, 1.0, 1.0, 3.8, role="body", tag="barbel", inflate=-0.34, rotation=(-20, 16, 0))

    # Ribbon-finned tapering tail + sweeping dragon tail fan!
    m.cube("tail_1", (-2.3, 6.2,  1.4), (4.6, 7.2, 13.4), role="body")
    m.cube("tail_1", (-0.6, 2.4,  3.2), (1.2, 4.2, 11.0), role="body", tag="bright_fin", inflate=-0.24)
    m.cube("tail_2", (-1.6, 7.0, 13.4), (3.2, 5.6, 13.4), role="body")
    m.cube("tail_2", (-0.6, 12.2, 14.0), (1.2, 4.8, 12.2), role="body", tag="bright_fin", inflate=-0.24)
    m.cube("tail_2", (-0.6, 2.8, 14.0), (1.2, 4.6, 12.2), role="body", tag="bright_fin", inflate=-0.24)
    m.cube("tail_3", (-1.0, 8.0, 25.4), (2.0, 3.6, 4.8), role="body")
    m.cube("tail_3", (-0.6, 4.4, 28.0), (1.2, 10.6, 9.2), role="body", tag="bright_fin", inflate=-0.22)

    # Iconic LONG SWEEPING BLADE-LIKE PECTORAL FINS!
    for side, bn, x0, z0, h, d in (
        (1, "pectoral_fin_right", 2.5, -10.0, 9.2, 5.8), (-1, "pectoral_fin_left", 2.5, -10.0, 9.2, 5.8),
        (1, "pelvic_fin_right", 2.0, 2.0, 5.2, 4.2), (-1, "pelvic_fin_left", 2.0, 2.0, 5.2, 4.2),
    ):
        ox = x0 - 0.5 if side > 0 else -(x0 + 0.7)
        m.cube(bn, (ox, 6.8 - h, z0), (1.2, h, d), role="body", tag="bright_fin", inflate=-0.22)

    m.pack_uvs()

    male = Palette(
        dorsal=hex_rgb("#886a24"), primary=hex_rgb("#d4ac44"), secondary=hex_rgb("#f5df88"),
        belly=hex_rgb("#f4eed2"), dark=hex_rgb("#483610"), horn=hex_rgb("#f6f0dc"),
        accent=hex_rgb("#e07428"), eye_iris=hex_rgb("#f5a020"), pattern="freshfish", seed=7301,
    )
    female = Palette(
        dorsal=hex_rgb("#687c76"), primary=hex_rgb("#9cb6ae"), secondary=hex_rgb("#dcece6"),
        belly=hex_rgb("#f0f6f4"), dark=hex_rgb("#34423e"), horn=hex_rgb("#f4f6f4"),
        accent=hex_rgb("#d68e4c"), eye_iris=hex_rgb("#f0b030"), pattern="freshfish", seed=7302,
    )
    juvenile = Palette(
        dorsal=hex_rgb("#7c8c80"), primary=hex_rgb("#b0c6b8"), secondary=hex_rgb("#e4f0e8"),
        belly=hex_rgb("#f4f8f4"), dark=hex_rgb("#404c44"), horn=hex_rgb("#f6f8f4"),
        accent=hex_rgb("#e2a662"), eye_iris=hex_rgb("#f4bc40"), pattern="freshfish", seed=7303,
    )
    super_red = Palette(
        dorsal=hex_rgb("#8e1812"), primary=hex_rgb("#d42c1c"), secondary=hex_rgb("#f8a832"),
        belly=hex_rgb("#f2c898"), dark=hex_rgb("#4a0a08"), horn=hex_rgb("#f6ecd8"),
        accent=hex_rgb("#ff441e"), eye_iris=hex_rgb("#ffc020"), pattern="freshfish", seed=7304,
    )
    return m, {
        "male": male, "female": female,
        "male_sleeping": Palette(**{**male.__dict__, "is_sleeping": True}),
        "female_sleeping": Palette(**{**female.__dict__, "is_sleeping": True}),
        "juvenile": juvenile, "skeleton": make_skeleton_palette(7305), "super_red": super_red,
    }


def build_goliath_tigerfish() -> Tuple[ModelBuilder, Dict[str, Palette]]:
    """54 sculpted cubes, 256x256. Ferocious Congo River Monster (Hydrocynus goliath):
    deep muscular metallic-silver striped predatory torpedo body, UNMISTAKABLE oversized
    interlocking external saber fangs, tall swept dorsal fin, scarlet-tipped forked tail!"""
    m = ModelBuilder("goliath_tigerfish", 256, 256, visible_w=4.4, visible_h=1.8)
    m.bone("root", None, (0, 0, 0))
    m.bone("body", "root", (0, 12.8, -3.0))
    m.bone("head", "body", (0, 12.8, -13.0))
    m.bone("jaw", "head", (0, 9.3, -14.0), rotation=(-5, 0, 0))
    m.bone("tail_1", "body", (0, 12.8, 6.0))
    m.bone("tail_2", "tail_1", (0, 12.8, 16.0))
    m.bone("tail_3", "tail_2", (0, 12.8, 27.0))
    m.bone("pectoral_fin_right", "body", (5.0, 7.8, -9.0), rotation=(-6, 24, -18))
    m.bone("pectoral_fin_left", "body", (-5.0, 7.8, -9.0), rotation=(-6, -24, 18))
    m.bone("pelvic_fin_right", "tail_1", (3.5, 7.3, 7.0), rotation=(-6, 24, -18))
    m.bone("pelvic_fin_left", "tail_1", (-3.5, 7.3, 7.0), rotation=(-6, -24, 18))

    # Deep muscular silver-striped predator fuselage + tall swept dorsal fin!
    m.cube("body", (-4.8, 6.8, -13.4), (9.6, 11.4, 20.6), role="body", tag="striped")
    m.cube("body", (-3.4, 17.8, -11.6), (6.8, 1.8, 17.2), role="body", tag="striped")
    m.cube("body", (-3.4, 5.4, -11.6), (6.8, 1.8, 17.0), role="belly")
    m.cube("body", (-0.8, 19.0, -5.0), (1.6, 10.2, 6.4), role="body", tag="bright_fin", inflate=-0.20,
           pivot=(0, 19.4, -3.5), rotation=(-28, 0, 0))

    # Fierce bony predator head + SIGNATURE INTERLOCKING EXTERNAL SABER FANGS!
    m.cube("head", (-4.6, 8.6, -21.2), (9.2, 8.2, 9.0), role="body", tag="eye_head striped")
    m.cube("head", (-3.2, 9.8, -26.4), (6.4, 5.0, 6.2), role="body")
    for zt, xw in ((-25.4, 2.7), (-23.2, 3.0), (-21.0, 3.1)):
        m.sym_cube("head", xw, 7.8, zt, 1.0, 2.6, 1.0, role="tooth", inflate=-0.26)
    m.cube("jaw", (-3.0, 7.0, -25.4), (6.0, 2.8, 12.2), role="belly")
    for zt, xw in ((-24.4, 2.5), (-22.2, 2.8)):
        m.sym_cube("jaw", xw, 9.4, zt, 1.0, 2.2, 1.0, role="tooth", inflate=-0.28)

    # Muscular tail + adipose fin + sharply forked crimson-edged caudal fin!
    m.cube("tail_1", (-3.8, 7.8,  5.2), (7.6, 9.6, 12.0), role="body", tag="striped")
    m.cube("tail_2", (-2.4, 9.2, 15.2), (4.8, 7.0, 12.6), role="body", tag="striped")
    m.cube("tail_2", (-0.6, 15.8, 19.5), (1.2, 3.2, 3.2), role="body", tag="bright_fin", inflate=-0.24,
           pivot=(0, 16.0, 20.0), rotation=(-34, 0, 0))                              # adipose fin
    m.cube("tail_2", (-0.6, 4.4, 17.5), (1.2, 5.2, 5.6), role="body", tag="bright_fin", inflate=-0.24,
           pivot=(0, 9.4, 18.0), rotation=(28, 0, 0))                               # anal fin
    m.cube("tail_3", (-1.4, 10.6, 26.2), (2.8, 4.4, 5.4), role="body")
    m.cube("tail_3", (-0.7, 12.8, 29.8), (1.4, 11.4, 5.2), role="body", tag="bright_fin", inflate=-0.22,
           pivot=(0, 13.4, 30.6), rotation=(-40, 0, 0))
    m.cube("tail_3", (-0.7, 1.8, 29.8), (1.4, 11.0, 5.2), role="body", tag="bright_fin", inflate=-0.22,
           pivot=(0, 12.2, 30.6), rotation=(40, 0, 0))

    for side, bn, x0, z0, l in (
        (1, "pectoral_fin_right", 4.4, -9.0, 8.6), (-1, "pectoral_fin_left", 4.4, -9.0, 8.6),
        (1, "pelvic_fin_right", 3.0, 7.0, 6.2), (-1, "pelvic_fin_left", 3.0, 7.0, 6.2),
    ):
        ox = x0 if side > 0 else -(x0 + l)
        m.cube(bn, (ox, 7.0, z0 - 2.4), (l, 1.4, 4.8), role="body", tag="bright_fin", inflate=-0.18)

    m.pack_uvs()

    male = Palette(
        dorsal=hex_rgb("#3e4c56"), primary=hex_rgb("#8898a2"), secondary=hex_rgb("#d6e0e6"),
        belly=hex_rgb("#eef2f5"), dark=hex_rgb("#1c242a"), horn=hex_rgb("#f4efe0"),
        accent=hex_rgb("#d84428"), eye_iris=hex_rgb("#f2a820"), pattern="freshfish", seed=7401,
    )
    female = Palette(
        dorsal=hex_rgb("#485660"), primary=hex_rgb("#96a6b0"), secondary=hex_rgb("#e0e8ee"),
        belly=hex_rgb("#f2f5f8"), dark=hex_rgb("#222c32"), horn=hex_rgb("#f6f2e4"),
        accent=hex_rgb("#ce5434"), eye_iris=hex_rgb("#f0b230"), pattern="freshfish", seed=7402,
    )
    juvenile = Palette(
        dorsal=hex_rgb("#586872"), primary=hex_rgb("#a8b8c2"), secondary=hex_rgb("#e8eff4"),
        belly=hex_rgb("#f6f8fa"), dark=hex_rgb("#2e3a42"), horn=hex_rgb("#f8f5ec"),
        accent=hex_rgb("#dc6844"), eye_iris=hex_rgb("#f4bc40"), pattern="freshfish", seed=7403,
    )
    bloodfin = Palette(
        dorsal=hex_rgb("#1c2026"), primary=hex_rgb("#3e4650"), secondary=hex_rgb("#9ca6b2"),
        belly=hex_rgb("#ccd4dc"), dark=hex_rgb("#0c0e12"), horn=hex_rgb("#f4ede0"),
        accent=hex_rgb("#e01c24"), eye_iris=hex_rgb("#ff3c28"), pattern="freshfish", seed=7404,
    )
    return m, {
        "male": male, "female": female,
        "male_sleeping": Palette(**{**male.__dict__, "is_sleeping": True}),
        "female_sleeping": Palette(**{**female.__dict__, "is_sleeping": True}),
        "juvenile": juvenile, "skeleton": make_skeleton_palette(7405), "bloodfin": bloodfin,
    }


def build_redtail_catfish() -> Tuple[ModelBuilder, Dict[str, Palette]]:
    """50 sculpted cubes, 256x256. Iconic Amazon Giant Redtail Catfish (Phractocephalus):
    broad flattened whiskered head, sleek charcoal back + crisp snow-white lateral band & belly,
    2-segment sweeping long whiskers + chin barbels, and VIVID SCARLET-ORANGE TAIL & DORSAL FIN!"""
    m = ModelBuilder("redtail_catfish", 256, 256, visible_w=4.6, visible_h=1.6)
    m.bone("root", None, (0, 0, 0))
    m.bone("body", "root", (0, 11.5, -5.0))
    m.bone("head", "body", (0, 11.0, -13.0))
    m.bone("jaw", "head", (0, 8.5, -15.0), rotation=(-2, 0, 0))
    m.bone("whisker_right", "head", (5.5, 9.5, -22.5), rotation=(0, 28, -6))
    m.bone("whisker_tip_right", "whisker_right", (14.5, 9.5, -22.5), rotation=(0, 24, -8))
    m.bone("whisker_left", "head", (-5.5, 9.5, -22.5), rotation=(0, -28, 6))
    m.bone("whisker_tip_left", "whisker_left", (-14.5, 9.5, -22.5), rotation=(0, -24, 8))
    m.bone("tail_1", "body", (0, 11.5, 3.0))
    m.bone("tail_2", "tail_1", (0, 11.5, 13.0))
    m.bone("tail_3", "tail_2", (0, 11.5, 24.0))
    m.bone("pectoral_fin_right", "body", (5.8, 8.5, -10.0), rotation=(-4, 22, -16))
    m.bone("pectoral_fin_left", "body", (-5.8, 8.5, -10.0), rotation=(-4, -22, 16))
    m.bone("pelvic_fin_right", "tail_1", (4.0, 8.0, 6.0), rotation=(-4, 22, -16))
    m.bone("pelvic_fin_left", "tail_1", (-4.0, 8.0, 6.0), rotation=(-4, -22, 16))

    # Plump heavy Amazon catfish torso + vivid scarlet-orange dorsal fin!
    m.cube("body", (-6.0, 6.8, -13.6), (12.0, 9.4, 17.8), role="body", tag="catfish")
    m.cube("body", (-4.4, 15.8, -12.0), (8.8, 1.8, 14.8), role="body", tag="catfish")
    m.cube("body", (-4.6, 5.6, -12.0), (9.2, 1.6, 14.6), role="belly")
    m.cube("body", (-0.8, 17.0, -7.5), (1.6, 8.4, 6.6), role="body", tag="bright_fin", inflate=-0.20,
           pivot=(0, 17.4, -6.0), rotation=(-24, 0, 0))

    # Broad flattened armored catfish skull + chin barbels + sweeping articulated whiskers!
    m.cube("head", (-7.6, 7.6, -21.8), (15.2, 6.6, 9.8), role="body", tag="eye_head catfish")
    m.cube("head", (-6.2, 8.0, -26.8), (12.4, 4.6, 6.0), role="body", tag="catfish")
    m.cube("jaw", (-5.4, 6.8, -25.4), (10.8, 2.0, 11.2), role="belly")
    # Small lower chin barbels!
    m.sym_cube("jaw", 3.2, 6.8, -25.8, 1.0, 1.0, 4.8, role="body", tag="barbel", inflate=-0.34, rotation=(20, -26, 0))
    for side, bn1, bn2 in ((1, "whisker_right", "whisker_tip_right"), (-1, "whisker_left", "whisker_tip_left")):
        ox1 = 5.0 if side > 0 else -15.0
        ox2 = 13.8 if side > 0 else -22.8
        m.cube(bn1, (ox1, 9.0, -23.0), (10.0, 1.1, 1.1), role="body", tag="barbel", inflate=-0.26)
        m.cube(bn2, (ox2, 9.0, -23.0), (9.0, 1.0, 1.0), role="body", tag="barbel", inflate=-0.34)

    # Tapering tail + iconic VIVID SCARLET-ORANGE TAIL & ADIPOSE FINS!
    m.cube("tail_1", (-4.6, 7.2,  2.2), (9.2, 8.2, 12.2), role="body", tag="catfish")
    m.cube("tail_2", (-3.1, 8.2, 12.2), (6.2, 6.4, 12.8), role="body", tag="catfish")
    m.cube("tail_2", (-0.7, 14.2, 16.0), (1.4, 4.4, 6.2), role="body", tag="bright_fin", inflate=-0.22,
           pivot=(0, 14.4, 17.0), rotation=(-22, 0, 0))
    m.cube("tail_2", (-0.7, 4.6, 16.4), (1.4, 4.0, 5.4), role="body", tag="bright_fin", inflate=-0.22,
           pivot=(0, 8.4, 17.0), rotation=(22, 0, 0))
    m.cube("tail_3", (-1.6, 9.2, 23.2), (3.2, 4.6, 5.4), role="body", tag="bright_fin")
    m.cube("tail_3", (-0.8, 11.4, 27.0), (1.6, 10.6, 6.8), role="body", tag="bright_fin", inflate=-0.20,
           pivot=(0, 12.0, 27.6), rotation=(-34, 0, 0))
    m.cube("tail_3", (-0.8, 2.2, 27.0), (1.6, 9.8, 6.4), role="body", tag="bright_fin", inflate=-0.20,
           pivot=(0, 11.0, 27.6), rotation=(34, 0, 0))

    for side, bn, x0, z0, l in (
        (1, "pectoral_fin_right", 5.2, -10.0, 8.8), (-1, "pectoral_fin_left", 5.2, -10.0, 8.8),
        (1, "pelvic_fin_right", 3.5, 6.0, 6.4), (-1, "pelvic_fin_left", 3.5, 6.0, 6.4),
    ):
        ox = x0 if side > 0 else -(x0 + l)
        m.cube(bn, (ox, 7.6, z0 - 2.6), (l, 1.5, 5.4), role="body", tag="bright_fin", inflate=-0.16)

    m.pack_uvs()

    male = Palette(
        dorsal=hex_rgb("#262a2e"), primary=hex_rgb("#444a50"), secondary=hex_rgb("#f09a42"),
        belly=hex_rgb("#f2f4f6"), dark=hex_rgb("#14161a"), horn=hex_rgb("#f4f0e4"),
        accent=hex_rgb("#e4481e"), eye_iris=hex_rgb("#e8a828"), pattern="freshfish", seed=7501,
    )
    female = Palette(
        dorsal=hex_rgb("#30363c"), primary=hex_rgb("#525860"), secondary=hex_rgb("#f2a858"),
        belly=hex_rgb("#f4f6f8"), dark=hex_rgb("#1a1e22"), horn=hex_rgb("#f6f2e8"),
        accent=hex_rgb("#dc582c"), eye_iris=hex_rgb("#edb236"), pattern="freshfish", seed=7502,
    )
    juvenile = Palette(
        dorsal=hex_rgb("#3e444c"), primary=hex_rgb("#646c74"), secondary=hex_rgb("#f5b870"),
        belly=hex_rgb("#f6f8fa"), dark=hex_rgb("#24282e"), horn=hex_rgb("#f8f5ec"),
        accent=hex_rgb("#e86c3c"), eye_iris=hex_rgb("#f2bc44"), pattern="freshfish", seed=7503,
    )
    platinum = Palette(
        dorsal=hex_rgb("#d6dce2"), primary=hex_rgb("#eef2f6"), secondary=hex_rgb("#ffb89a"),
        belly=hex_rgb("#ffffff"), dark=hex_rgb("#96a0aa"), horn=hex_rgb("#ffffff"),
        accent=hex_rgb("#f26c48"), eye_iris=hex_rgb("#3a4654"), pattern="freshfish", seed=7504,
    )
    return m, {
        "male": male, "female": female,
        "male_sleeping": Palette(**{**male.__dict__, "is_sleeping": True}),
        "female_sleeping": Palette(**{**female.__dict__, "is_sleeping": True}),
        "juvenile": juvenile, "skeleton": make_skeleton_palette(7505), "platinum": platinum,
    }


def build_hammerhead_shark() -> Tuple[ModelBuilder, Dict[str, Palette]]:
    """54 sculpted cubes, 256x256. Iconic Great Hammerhead Shark (Sphyrna mokarran):
    DRAMATIC WIDE T-SHAPED CEPHALOFOIL HAMMER HEAD with outer eye-stalks, 5 dark gill slits,
    SIGNATURE EXTRA-TALL SICKLE DORSAL FIN, 2-segment sweeping pectoral wings, asymmetric shark tail!"""
    m = ModelBuilder("hammerhead_shark", 256, 256, visible_w=6.0, visible_h=2.8)
    m.bone("root", None, (0, 0, 0))
    m.bone("body", "root", (0, 13.2, -3.0))
    m.bone("head", "body", (0, 12.7, -17.0))
    m.bone("jaw", "head", (0, 9.7, -19.0), rotation=(-4, 0, 0))
    m.bone("tail_1", "body", (0, 13.2, 11.0))
    m.bone("tail_2", "tail_1", (0, 13.2, 25.0))
    m.bone("tail_3", "tail_2", (0, 13.2, 39.0))
    m.bone("pectoral_fin_right", "body", (6.0, 9.2, -9.0), rotation=(-8, 22, -18))
    m.bone("pectoral_tip_right", "pectoral_fin_right", (16.0, 9.2, -9.0), rotation=(0, 16, -8))
    m.bone("pectoral_fin_left", "body", (-6.0, 9.2, -9.0), rotation=(-8, -22, 18))
    m.bone("pectoral_tip_left", "pectoral_fin_left", (-16.0, 9.2, -9.0), rotation=(0, -16, 8))
    m.bone("pelvic_fin_right", "tail_1", (4.5, 8.2, 14.0), rotation=(-6, 24, -16))
    m.bone("pelvic_fin_left", "tail_1", (-4.5, 8.2, 14.0), rotation=(-6, -24, 16))

    # Sleek muscular shark torpedo body + 5 dark gill slits + SIGNATURE EXTRA-TALL SICKLE DORSAL FIN!
    m.cube("body", (-6.2, 7.6, -18.2), (12.4, 11.4, 30.2), role="body")
    m.cube("body", (-4.6, 18.4, -15.8), (9.2, 2.2, 25.8), role="body")
    m.cube("body", (-4.6, 6.2, -15.8), (9.2, 2.0, 25.4), role="belly")
    for zg in (-15.8, -14.0, -12.2, -10.4, -8.6):
        m.sym_cube("body", 6.1, 9.6, zg, 1.0, 5.2, 1.0, role="dark", inflate=-0.36)
    # Iconic EXTRA-TALL curved Great Hammerhead dorsal fin!
    m.cube("body", (-1.0, 19.8, -7.8), (2.0, 14.2, 8.2), role="fin", inflate=-0.18,
           pivot=(0, 20.2, -5.5), rotation=(-26, 0, 0))
    m.cube("body", (-0.8, 31.4, -1.6), (1.6, 7.6, 4.6), role="fin", inflate=-0.24,
           pivot=(0, 32.0, -0.5), rotation=(-42, 0, 0))

    # Iconic WIDE T-SHAPED HAMMERHEAD CEPHALOFOIL + EYES ON VERY TIPS OF THE HAMMER!
    m.cube("head", (-5.2, 9.2, -26.8), (10.4, 7.4, 11.2), role="body")
    m.cube("head", (-16.2, 11.2, -32.6), (32.4, 3.6, 6.2), role="body")             # huge sculpted T-hammer bar!
    m.cube("head", (-13.6, 14.4, -31.8), (27.2, 1.2, 4.6), role="body")
    # Eyes mounted cleanly on the outer left & right ends of the hammer!
    m.sym_cube("head", 16.0, 12.2, -30.4, 1.4, 1.6, 1.8, role="eye", inflate=-0.16)
    # Underslung shark jaws with teeth!
    m.cube("jaw", (-3.4, 7.8, -26.8), (6.8, 2.6, 8.8), role="belly")
    for xt in (-2.4, -0.8, 0.8, 2.4):
        m.cube("head", (xt - 0.5, 9.2, -26.2), (1.0, 1.4, 1.0), role="tooth", inflate=-0.32)

    # Streamlined tail + second dorsal + asymmetric towering shark upper tail lobe!
    m.cube("tail_1", (-4.4, 8.6, 10.2), (8.8, 9.2, 16.0), role="body")
    m.cube("tail_2", (-2.8, 10.0, 24.2), (5.6, 6.6, 15.8), role="body")
    m.cube("tail_2", (-0.7, 16.2, 28.5), (1.4, 5.2, 4.4), role="fin", inflate=-0.24,
           pivot=(0, 16.4, 29.0), rotation=(-30, 0, 0))
    m.cube("tail_2", (-0.7, 5.6, 29.5), (1.4, 4.8, 4.2), role="fin", inflate=-0.24,
           pivot=(0, 10.2, 30.0), rotation=(30, 0, 0))
    m.cube("tail_3", (-1.5, 11.2, 38.2), (3.0, 4.2, 5.6), role="body")
    # Asymmetric Great Hammerhead heterocercal tail (long upper blade + shorter lower blade!)
    m.cube("tail_3", (-0.8, 13.4, 41.8), (1.6, 21.0, 6.2), role="fin", inflate=-0.20,
           pivot=(0, 14.0, 42.6), rotation=(-46, 0, 0))
    m.cube("tail_3", (-0.8, 3.0, 41.8), (1.6, 10.8, 4.8), role="fin", inflate=-0.22,
           pivot=(0, 12.6, 42.6), rotation=(44, 0, 0))

    # Sweeping articulated 2-segment pectoral wings + pelvic fins!
    for side, bn1, bn2 in ((1, "pectoral_fin_right", "pectoral_tip_right"), (-1, "pectoral_fin_left", "pectoral_tip_left")):
        mir = side < 0
        ox1 = 5.2 if side > 0 else -16.8
        ox2 = 15.2 if side > 0 else -25.4
        m.cube(bn1, (ox1, 8.4, -12.6), (11.6, 1.8, 8.2), role="fin", inflate=-0.12, mirror=mir)
        m.cube(bn2, (ox2, 8.6, -11.4), (10.2, 1.3, 5.6), role="fin", inflate=-0.20, mirror=mir)
    for side, bn in ((1, "pelvic_fin_right"), (-1, "pelvic_fin_left")):
        ox = 3.8 if side > 0 else -11.6
        m.cube(bn, (ox, 7.6, 11.8), (7.8, 1.4, 5.2), role="fin", inflate=-0.18, mirror=(side < 0))

    m.pack_uvs()

    male = Palette(
        dorsal=hex_rgb("#3e4f58"), primary=hex_rgb("#627882"), secondary=hex_rgb("#98acb4"),
        belly=hex_rgb("#e8eef0"), dark=hex_rgb("#1e282e"), horn=hex_rgb("#f4efe0"),
        accent=hex_rgb("#7c949e"), eye_iris=hex_rgb("#e0b228"), pattern="marine", seed=7601,
    )
    female = Palette(
        dorsal=hex_rgb("#485a64"), primary=hex_rgb("#708892"), secondary=hex_rgb("#a6bac2"),
        belly=hex_rgb("#edf2f4"), dark=hex_rgb("#243038"), horn=hex_rgb("#f6f2e4"),
        accent=hex_rgb("#88a0aa"), eye_iris=hex_rgb("#e8bc38"), pattern="marine", seed=7602,
    )
    juvenile = Palette(
        dorsal=hex_rgb("#546872"), primary=hex_rgb("#829aa4"), secondary=hex_rgb("#b8ccd4"),
        belly=hex_rgb("#f2f6f8"), dark=hex_rgb("#2c3a42"), horn=hex_rgb("#f8f5ec"),
        accent=hex_rgb("#9ab2bc"), eye_iris=hex_rgb("#f0c648"), pattern="marine", seed=7603,
    )
    midnight = Palette(
        dorsal=hex_rgb("#141a28"), primary=hex_rgb("#243048"), secondary=hex_rgb("#607494"),
        belly=hex_rgb("#b8c4d4"), dark=hex_rgb("#0a0d16"), horn=hex_rgb("#f0ece0"),
        accent=hex_rgb("#3a4e72"), eye_iris=hex_rgb("#f0b828"), pattern="marine", seed=7604,
    )
    return m, {
        "male": male, "female": female,
        "male_sleeping": Palette(**{**male.__dict__, "is_sleeping": True}),
        "female_sleeping": Palette(**{**female.__dict__, "is_sleeping": True}),
        "juvenile": juvenile, "skeleton": make_skeleton_palette(7605), "midnight": midnight,
    }


def build_eurypterus() -> Tuple[ModelBuilder, Dict[str, Palette]]:
    """44 sculpted cubes, 256x256. Classic Silurian Sea Scorpion (Eurypterus):
    domed horseshoe carapace with dorsal kidney eyes & small pincers, layered chitinous tergite
    body & tail plates ending in a razor-sharp long telson tail spike, 3 pairs of legs & broad swimming paddles!"""
    m = ModelBuilder("eurypterus", 256, 256, visible_w=4.4, visible_h=1.2)
    m.bone("root", None, (0, 0, 0))
    m.bone("body", "root", (0, 4.4, -2.0))
    m.bone("head", "body", (0, 4.4, -10.0))
    m.bone("tail_1", "body", (0, 4.4, 5.0))
    m.bone("tail_2", "tail_1", (0, 4.4, 16.0))
    m.bone("tail_3", "tail_2", (0, 4.4, 29.0))
    m.bone("leg_1_right", "body", (6.0, 3.4, -17.0), rotation=(0, -28, -16))
    m.bone("leg_1_left", "body", (-6.0, 3.4, -17.0), rotation=(0, 28, 16))
    m.bone("leg_2_right", "body", (6.0, 3.4, -14.5), rotation=(0, -8, -16))
    m.bone("leg_2_left", "body", (-6.0, 3.4, -14.5), rotation=(0, 8, 16))
    m.bone("leg_3_right", "body", (6.0, 3.4, -12.0), rotation=(0, 10, -16))
    m.bone("leg_3_left", "body", (-6.0, 3.4, -12.0), rotation=(0, -10, 16))
    m.bone("paddle_right", "body", (6.0, 3.4, -9.0), rotation=(0, 24, -6))
    m.bone("paddle_left", "body", (-6.0, 3.4, -9.0), rotation=(0, -24, 6))

    # Layered segmented chitin mesosoma (3 overlapping dorsal armor plates!)
    m.cube("body", (-6.6, 2.2, -10.4), (13.2, 3.8, 16.2), role="body")
    m.cube("body", (-5.4, 5.6, -9.6), (10.8, 1.2, 5.0), role="body")
    m.cube("body", (-5.2, 5.5, -4.4), (10.4, 1.2, 5.0), role="body")
    m.cube("body", (-4.8, 5.4,  0.8), (9.6, 1.2, 4.8), role="body")

    # Domed horseshoe carapace prosoma + twin dorsal kidney eyes + small pincers!
    m.cube("head", (-6.4, 2.6, -20.2), (12.8, 3.6, 11.0), role="body")
    m.cube("head", (-5.0, 3.0, -23.6), (10.0, 2.8, 4.2), role="body")
    m.cube("head", (-4.6, 5.8, -19.2), (9.2, 1.2, 8.6), role="body")
    m.sym_cube("head", 2.8, 6.4, -18.2, 1.6, 1.2, 2.4, role="eye", inflate=-0.16)
    m.sym_cube("head", 2.6, 2.6, -25.4, 1.4, 1.2, 3.0, role="claw", inflate=-0.20, rotation=(0, 14, 0))

    # Segmented tapering tail + long razor-sharp telson tail spine!
    m.cube("tail_1", (-4.8, 2.6,  4.2), (9.6, 3.4, 12.6), role="body")
    m.cube("tail_1", (-3.6, 5.6,  5.0), (7.2, 1.0, 10.6), role="body")
    m.cube("tail_2", (-2.8, 3.0, 15.2), (5.6, 2.8, 14.6), role="body")
    m.cube("tail_3", (-1.1, 3.4, 28.2), (2.2, 1.8, 17.6), role="horn", inflate=-0.20)  # iconic razor telson spike!

    # 3 pairs of articulated walking legs + broad oar-shaped swimming paddles!
    for side in (1, -1):
        for bn, z0, length in (("leg_1", -17.0, 8.5), ("leg_2", -14.5, 9.5), ("leg_3", -12.0, 9.5)):
            full = f"{bn}_{'right' if side > 0 else 'left'}"
            ox = 5.4 if side > 0 else -(5.4 + length)
            m.cube(full, (ox, 2.6, z0 - 0.65), (length, 1.2, 1.3), role="body", inflate=-0.16)
        pbn = "paddle_right" if side > 0 else "paddle_left"
        ox1 = 5.4 if side > 0 else -12.6
        ox2 = 11.8 if side > 0 else -21.8
        m.cube(pbn, (ox1, 2.8, -10.4), (7.2, 1.4, 2.8), role="body")
        m.cube(pbn, (ox2, 2.9, -12.2), (10.0, 1.2, 6.4), role="fin", inflate=-0.16)  # broad oar paddle!

    m.pack_uvs()

    male = Palette(
        dorsal=hex_rgb("#544632"), primary=hex_rgb("#7e6c4e"), secondary=hex_rgb("#c4b284"),
        belly=hex_rgb("#d6ccb2"), dark=hex_rgb("#2a2216"), horn=hex_rgb("#8c7c58"),
        accent=hex_rgb("#5a7c70"), eye_iris=hex_rgb("#1c1814"), pattern="eurypterid", seed=7701,
    )
    female = Palette(
        dorsal=hex_rgb("#62523c"), primary=hex_rgb("#8e7a5a"), secondary=hex_rgb("#d0be92"),
        belly=hex_rgb("#ded6be"), dark=hex_rgb("#32281c"), horn=hex_rgb("#9a8a66"),
        accent=hex_rgb("#688a7e"), eye_iris=hex_rgb("#221e18"), pattern="eurypterid", seed=7702,
    )
    juvenile = Palette(
        dorsal=hex_rgb("#72624a"), primary=hex_rgb("#a08c6c"), secondary=hex_rgb("#dcd0a4"),
        belly=hex_rgb("#e6e0cc"), dark=hex_rgb("#3c3224"), horn=hex_rgb("#aa9a78"),
        accent=hex_rgb("#789a8e"), eye_iris=hex_rgb("#28241e"), pattern="eurypterid", seed=7703,
    )
    amber = Palette(
        dorsal=hex_rgb("#884616"), primary=hex_rgb("#c46e24"), secondary=hex_rgb("#f4c458"),
        belly=hex_rgb("#ebd298"), dark=hex_rgb("#442008"), horn=hex_rgb("#d88e32"),
        accent=hex_rgb("#e89a2c"), eye_iris=hex_rgb("#241206"), pattern="eurypterid", seed=7704,
    )
    return m, {
        "male": male, "female": female,
        "male_sleeping": Palette(**{**male.__dict__, "is_sleeping": True}),
        "female_sleeping": Palette(**{**female.__dict__, "is_sleeping": True}),
        "juvenile": juvenile, "skeleton": make_skeleton_palette(7705), "silurian_amber": amber,
    }


def build_dunkleosaurus() -> Tuple[ModelBuilder, Dict[str, Palette]]:
    """66 sculpted cubes, 256x256. Colossal Dunkleosteus x Mosasaurus Apex Marine Hybrid:
    segmented riveted Devonian bone-armor skull plates + guillotine bone-shearing jaws,
    armored Mosasaurus torso with bony dorsal spine ridge, 4 huge 2-segment marine paddles,
    and a colossal crescent-fluked abyssal tail!"""
    m = ModelBuilder("dunkleosaurus", 256, 256, visible_w=7.6, visible_h=3.0)
    m.bone("root", None, (0, 0, 0))
    m.bone("body", "root", (0, 14.6, -2.0))
    m.bone("head", "body", (0, 15.1, -17.0))
    m.bone("jaw", "head", (0, 10.6, -18.0), rotation=(2, 0, 0))
    m.bone("tail_1", "body", (0, 14.6, 12.0))
    m.bone("tail_2", "tail_1", (0, 14.6, 26.0))
    m.bone("tail_3", "tail_2", (0, 14.6, 41.0))
    m.bone("tail_4", "tail_3", (0, 14.6, 56.0))
    m.bone("front_flipper_right", "body", (8.0, 9.6, -9.0), rotation=(-4, 18, -10))
    m.bone("front_flipper_tip_right", "front_flipper_right", (20.0, 9.6, -9.0), rotation=(0, 16, -6))
    m.bone("front_flipper_left", "body", (-8.0, 9.6, -9.0), rotation=(-4, -18, 10))
    m.bone("front_flipper_tip_left", "front_flipper_left", (-20.0, 9.6, -9.0), rotation=(0, -16, 6))
    m.bone("hind_flipper_right", "tail_1", (6.0, 9.6, 16.0), rotation=(-4, 18, -10))
    m.bone("hind_flipper_tip_right", "hind_flipper_right", (15.0, 9.6, 16.0), rotation=(0, 16, -6))
    m.bone("hind_flipper_left", "tail_1", (-6.0, 9.6, 16.0), rotation=(-4, -18, 10))
    m.bone("hind_flipper_tip_left", "hind_flipper_left", (-15.0, 9.6, 16.0), rotation=(0, -16, 6))

    # Massive armored Mosasaurus-Dunkleosteus barrel body + shoulder armor carapace + dorsal ridge!
    m.cube("body", (-9.4, 7.8, -17.2), (18.8, 13.8, 30.2), role="body")
    m.cube("body", (-7.4, 20.8, -15.6), (14.8, 2.8, 26.4), role="body", tag="armor")  # armored thoracic shield!
    m.cube("body", (-7.4, 6.2, -15.6), (14.8, 2.2, 26.0), role="belly")
    m.sym_cube("body", 9.6, 9.8, -15.0, 2.2, 9.4, 14.0, role="body", tag="armor", inflate=-0.10)  # armored cheek/shoulder plates
    # Swept armored dorsal crest fin!
    m.cube("body", (-1.1, 22.8, -4.5), (2.2, 9.2, 13.5), role="body", tag="armor", inflate=-0.18,
           pivot=(0, 23.2, -2.0), rotation=(-22, 0, 0))

    # Signature COLOSSAL ARMORED DUNKLEOSTEUS SKULL PLATES + GUILLOTINE BONE-SHEAR JAWS!
    m.cube("head", (-8.0, 10.6, -28.6), (16.0, 10.4, 12.6), role="body", tag="eye_head armor")
    m.cube("head", (-6.2, 20.4, -27.4), (12.4, 2.4, 10.6), role="body", tag="armor")
    m.cube("head", (-5.8, 12.2, -40.8), (11.6, 7.6, 13.2), role="body", tag="armor")
    # Razor bone-shearing Dunkleosteus upper beak-blades!
    m.sym_cube("head", 5.2, 9.8, -39.6, 1.4, 3.2, 8.6, role="horn", inflate=-0.14)
    m.sym_cube("head", 3.6, 9.4, -40.8, 2.2, 3.4, 2.2, role="horn", inflate=-0.14)  # front fang-shears!
    # Massive armored lower jaw with upward shear blades!
    m.cube("jaw", (-5.4, 7.4, -39.6), (10.8, 3.8, 22.4), role="body", tag="armor")
    m.sym_cube("jaw", 4.6, 10.8, -38.6, 1.2, 2.6, 7.2, role="horn", inflate=-0.18)

    # Colossal muscled Mosasaurus tail + dorsal scute fin + huge vertical shark-mosasaur fluke!
    for bn, z0, length, w, h, fh in (
        ("tail_1", 11.2, 15.8, 12.4, 11.2, 4.6),
        ("tail_2", 25.2, 16.8,  8.8,  8.6, 4.4),
        ("tail_3", 40.2, 16.8,  5.6,  6.2, 4.2),
    ):
        m.cube(bn, (-w * 0.5, 14.6 - h * 0.48, z0), (w, h, length), role="body")
        m.cube(bn, (-0.9, 14.6 + h * 0.38, z0 + 0.6), (1.8, fh, length - 1.2), role="fin", inflate=-0.20)
    m.cube("tail_4", (-1.8, 12.2, 55.2), (3.6, 4.8, 6.4), role="body")
    m.cube("tail_4", (-0.9, 14.6, 59.4), (1.8, 15.6, 6.6), role="fin", inflate=-0.20,
           pivot=(0, 15.2, 60.2), rotation=(-38, 0, 0))
    m.cube("tail_4", (-0.9, 1.2, 59.4), (1.8, 13.6, 6.0), role="fin", inflate=-0.20,
           pivot=(0, 14.0, 60.2), rotation=(38, 0, 0))

    # 4 colossal articulated 2-segment armored marine paddles!
    for side, bn1, bn2, x1, x2, z0, l1, l2, d1, d2 in (
        (1, "front_flipper_right", "front_flipper_tip_right", 6.8, 19.2, -9.0, 13.8, 11.4, 9.2, 6.8),
        (-1, "front_flipper_left", "front_flipper_tip_left", 6.8, 19.2, -9.0, 13.8, 11.4, 9.2, 6.8),
        (1, "hind_flipper_right", "hind_flipper_tip_right", 4.8, 14.2, 16.0, 10.6, 9.2, 8.6, 6.2),
        (-1, "hind_flipper_left", "hind_flipper_tip_left", 4.8, 14.2, 16.0, 10.6, 9.2, 8.6, 6.2),
    ):
        mir = side < 0
        ox1 = x1 if side > 0 else -(x1 + l1)
        ox2 = x2 if side > 0 else -(x2 + l2)
        m.cube(bn1, (ox1, 8.6, z0 - d1 * 0.5), (l1, 2.2, d1), role="fin", inflate=-0.10, mirror=mir)
        m.cube(bn2, (ox2, 8.8, z0 - d2 * 0.5), (l2, 1.6, d2), role="fin", inflate=-0.18, mirror=mir)

    m.pack_uvs()

    male = Palette(
        dorsal=hex_rgb("#263038"), primary=hex_rgb("#3e4c56"), secondary=hex_rgb("#b8864c"),
        belly=hex_rgb("#cdd4d8"), dark=hex_rgb("#12181c"), horn=hex_rgb("#e8dec8"),
        accent=hex_rgb("#9e462c"), eye_iris=hex_rgb("#f0a420"), pattern="dunkleo_armor", seed=7801,
    )
    female = Palette(
        dorsal=hex_rgb("#303c44"), primary=hex_rgb("#4c5c66"), secondary=hex_rgb("#c69860"),
        belly=hex_rgb("#d6dce0"), dark=hex_rgb("#182026"), horn=hex_rgb("#ece3d0"),
        accent=hex_rgb("#ac5438"), eye_iris=hex_rgb("#f2b030"), pattern="dunkleo_armor", seed=7802,
    )
    juvenile = Palette(
        dorsal=hex_rgb("#3c4a54"), primary=hex_rgb("#5c6e7a"), secondary=hex_rgb("#d4aa74"),
        belly=hex_rgb("#e0e6ea"), dark=hex_rgb("#202a32"), horn=hex_rgb("#f0e9d8"),
        accent=hex_rgb("#bc6648"), eye_iris=hex_rgb("#f4bc40"), pattern="dunkleo_armor", seed=7803,
    )
    amethyst = Palette(
        dorsal=hex_rgb("#1e162c"), primary=hex_rgb("#34264e"), secondary=hex_rgb("#c48cf0"),
        belly=hex_rgb("#b8b2cc"), dark=hex_rgb("#0e0a16"), horn=hex_rgb("#ece2f4"),
        accent=hex_rgb("#8e44d8"), eye_iris=hex_rgb("#e06cff"), pattern="dunkleo_armor", seed=7804,
    )
    return m, {
        "male": male, "female": female,
        "male_sleeping": Palette(**{**male.__dict__, "is_sleeping": True}),
        "female_sleeping": Palette(**{**female.__dict__, "is_sleeping": True}),
        "juvenile": juvenile, "skeleton": make_skeleton_palette(7805), "abyssal_amethyst": amethyst,
    }


# ---------------------------------------------------------------------------
# Group C: 5 Remaining Tier-2 Flying Species
# ---------------------------------------------------------------------------

def build_passenger_pigeon() -> Tuple[ModelBuilder, Dict[str, Palette]]:
    """40 sculpted cubes, 256x256. Graceful Extinct North American Passenger Pigeon:
    plump streamlined dove body with warm rosy-peach breast, iridescent neck, dainty beak,
    sweeping barred slate-blue wings, and iconic long pointed graduated wedge tail!"""
    m = ModelBuilder("passenger_pigeon", 256, 256, visible_w=3.0, visible_h=1.4)
    m.bone("root", None, (0, 0, 0))
    m.bone("body", "root", (0, 6.4, 0.0), rotation=(6, 0, 0))
    m.bone("neck", "body", (0, 6.8, -3.2), rotation=(-28, 0, 0))
    m.bone("head", "neck", (0, 6.8, -6.2), rotation=(22, 0, 0))
    m.bone("jaw", "head", (0, 5.9, -6.8), rotation=(1, 0, 0))
    m.bone("tail_1", "body", (0, 6.4, 4.0), rotation=(-4, 0, 0))
    m.bone("tail_2", "tail_1", (0, 6.4, 11.5), rotation=(2, 0, 0))
    m.bone("wing_inner_right", "body", (2.5, 6.9, -1.5), rotation=(0, 6, 6))
    m.bone("wing_outer_right", "wing_inner_right", (9.5, 6.9, -1.5), rotation=(0, 8, -4))
    m.bone("wing_inner_left", "body", (-2.5, 6.9, -1.5), rotation=(0, -6, -6))
    m.bone("wing_outer_left", "wing_inner_left", (-9.5, 6.9, -1.5), rotation=(0, -8, 4))
    m.bone("hind_leg_right", "body", (1.5, 3.9, 0.5), rotation=(-10, 0, 0))
    m.bone("hind_shin_right", "hind_leg_right", (1.5, 2.9, 0.5), rotation=(10, 0, 0))
    m.bone("hind_foot_right", "hind_shin_right", (1.5, 0.9, 0.5), rotation=(-6, 0, 0))
    m.bone("hind_leg_left", "body", (-1.5, 3.9, 0.5), rotation=(-10, 0, 0))
    m.bone("hind_shin_left", "hind_leg_left", (-1.5, 2.9, 0.5), rotation=(10, 0, 0))
    m.bone("hind_foot_left", "hind_shin_left", (-1.5, 0.9, 0.5), rotation=(-6, 0, 0))

    # Plump aerodynamic dove torso + warm rosy breast!
    m.cube("body", (-2.6, 3.6, -4.4), (5.2, 4.6, 8.8), role="body")
    m.cube("body", (-2.0, 2.8, -4.0), (4.0, 1.4, 7.6), role="body", tag="breast")
    m.cube("body", (-1.9, 7.8, -3.6), (3.8, 1.0, 7.2), role="body")

    # Seamless iridescent neck (collinear y=6.8) + dainty pigeon head!
    m.cube("neck", (-1.6, 5.4, -6.6), (3.2, 3.0, 4.4), role="body", tag="irid")
    m.cube("head", (-1.6, 5.6, -8.8), (3.2, 2.8, 3.6), role="body", tag="eye_head")
    m.cube("head", (-0.8, 6.2, -10.8), (1.6, 1.2, 2.4), role="beak", inflate=-0.16)
    m.cube("jaw", (-0.6, 5.4, -10.2), (1.2, 1.0, 2.8), role="beak", inflate=-0.26)

    # Iconic LONG POINTED GRADUATED WEDGE TAIL!
    m.cube("tail_1", (-2.0, 5.9,  3.4), (4.0, 1.1, 8.8), role="body", tag="wing", inflate=-0.14)
    m.cube("tail_2", (-1.4, 5.9, 10.8), (2.8, 1.0, 9.6), role="body", tag="wing", inflate=-0.20)
    m.cube("tail_2", (-0.8, 5.9, 19.6), (1.6, 1.0, 3.2), role="body", tag="wing", inflate=-0.26)

    # Sweeping layered dove wings!
    for side, bn1, bn2 in (
        (1, "wing_inner_right", "wing_outer_right"),
        (-1, "wing_inner_left", "wing_outer_left"),
    ):
        mir = side < 0
        ox1 = 1.8 if side > 0 else -10.4
        ox2 = 8.8 if side > 0 else -18.8
        m.cube(bn1, (ox1, 6.4, -3.6), (8.6, 1.2, 7.6), role="body", tag="wing", inflate=-0.14, mirror=mir)
        m.cube(bn2, (ox2, 6.4, -2.8), (10.0, 1.0, 5.6), role="body", tag="wing", inflate=-0.22, mirror=mir)
        ox3 = 17.8 if side > 0 else -21.8
        m.cube(bn2, (ox3, 6.4, -2.2), (4.0, 1.0, 3.2), role="body", tag="wing", inflate=-0.28, mirror=mir)

    for side, u_bn, s_bn, f_bn in (
        (1, "hind_leg_right", "hind_shin_right", "hind_foot_right"),
        (-1, "hind_leg_left", "hind_shin_left", "hind_foot_left"),
    ):
        cx = side * 1.5
        m.cube(u_bn, (cx - 0.7, 2.4, -0.3), (1.4, 2.0, 1.6), role="body")
        m.cube(s_bn, (cx - 0.5, 0.8, 0.0), (1.0, 2.4, 1.0), role="beak", inflate=-0.24)
        m.cube(f_bn, (cx - 0.9, 0.0, -1.2), (1.8, 1.0, 2.6), role="beak", inflate=-0.24)

    m.pack_uvs()

    male = Palette(
        dorsal=hex_rgb("#48647c"), primary=hex_rgb("#6888a4"), secondary=hex_rgb("#7ea68e"),
        belly=hex_rgb("#f0e4dc"), dark=hex_rgb("#24303c"), horn=hex_rgb("#d65848"),
        accent=hex_rgb("#d47864"), eye_iris=hex_rgb("#e83a28"), pattern="pigeon", seed=7901,
    )
    female = Palette(
        dorsal=hex_rgb("#66625c"), primary=hex_rgb("#8c867c"), secondary=hex_rgb("#9ca494"),
        belly=hex_rgb("#ece6de"), dark=hex_rgb("#34322e"), horn=hex_rgb("#c86858"),
        accent=hex_rgb("#bfa092"), eye_iris=hex_rgb("#d85234"), pattern="pigeon", seed=7902,
    )
    juvenile = Palette(
        dorsal=hex_rgb("#767068"), primary=hex_rgb("#9c968a"), secondary=hex_rgb("#b0b4a6"),
        belly=hex_rgb("#f2ece4"), dark=hex_rgb("#403c36"), horn=hex_rgb("#d27868"),
        accent=hex_rgb("#ccb0a2"), eye_iris=hex_rgb("#e06844"), pattern="pigeon", seed=7903,
    )
    dawn = Palette(
        dorsal=hex_rgb("#68547c"), primary=hex_rgb("#947aa8"), secondary=hex_rgb("#f2b678"),
        belly=hex_rgb("#faf0e8"), dark=hex_rgb("#322640"), horn=hex_rgb("#e47868"),
        accent=hex_rgb("#f09898"), eye_iris=hex_rgb("#f5a428"), pattern="pigeon", seed=7904,
    )
    return m, {
        "male": male, "female": female,
        "male_sleeping": Palette(**{**male.__dict__, "is_sleeping": True}),
        "female_sleeping": Palette(**{**female.__dict__, "is_sleeping": True}),
        "juvenile": juvenile, "skeleton": make_skeleton_palette(7905), "iridescent_dawn": dawn,
    }


def build_pterodactylus() -> Tuple[ModelBuilder, Dict[str, Palette]]:
    """46 sculpted cubes, 256x256. Classic Agile Jurassic Pterosaur:
    sleek compact body, collinear seamless neck, sharp needle-toothed beak + swept triangular
    soft-tissue head crest, articulated 3-segment swept coastal-blue/gold membrane wings!"""
    m = ModelBuilder("pterodactylus", 256, 256, visible_w=4.4, visible_h=1.6)
    m.bone("root", None, (0, 0, 0))
    m.bone("body", "root", (0, 8.9, 0.0))
    m.bone("neck", "body", (0, 9.8, -6.0), rotation=(-16, 0, 0))
    m.bone("head", "neck", (0, 9.8, -11.5), rotation=(16, 0, 0))
    m.bone("jaw", "head", (0, 8.8, -12.5), rotation=(-3, 0, 0))
    m.bone("tail_1", "body", (0, 8.9, 6.0))
    m.bone("wing_inner_right", "body", (2.0, 10.9, -4.0), rotation=(0, 8, 8))
    m.bone("wing_mid_right", "wing_inner_right", (8.0, 10.9, -4.0), rotation=(0, 6, -4))
    m.bone("wing_outer_right", "wing_mid_right", (15.0, 10.9, -4.0), rotation=(0, 8, -4))
    m.bone("wing_inner_left", "body", (-2.0, 10.9, -4.0), rotation=(0, -8, -8))
    m.bone("wing_mid_left", "wing_inner_left", (-8.0, 10.9, -4.0), rotation=(0, -6, 4))
    m.bone("wing_outer_left", "wing_mid_left", (-15.0, 10.9, -4.0), rotation=(0, -8, 4))
    m.bone("hind_leg_right", "body", (1.8, 8.9, 4.0), rotation=(-10, 0, 0))
    m.bone("hind_shin_right", "hind_leg_right", (1.8, 4.9, 4.0), rotation=(10, 0, 0))
    m.bone("hind_foot_right", "hind_shin_right", (1.8, 0.9, 4.0))
    m.bone("hind_leg_left", "body", (-1.8, 8.9, 4.0), rotation=(-10, 0, 0))
    m.bone("hind_shin_left", "hind_leg_left", (-1.8, 4.9, 4.0), rotation=(10, 0, 0))
    m.bone("hind_foot_left", "hind_shin_left", (-1.8, 0.9, 4.0))

    m.cube("body", (-2.2, 7.2, -6.2), (4.4, 4.4, 12.2), role="body")
    m.cube("body", (-1.6, 11.2, -5.2), (3.2, 1.0, 10.2), role="body")
    m.cube("tail_1", (-0.8, 8.4, 5.2), (1.6, 1.2, 3.2), role="body", inflate=-0.16)

    # Seamless neck (collinear y=9.8) + classic sharp Pterodactylus beak & swept soft rear crest!
    m.cube("neck", (-1.2, 8.6, -12.4), (2.4, 2.5, 7.4), role="body")
    m.cube("head", (-1.6, 8.6, -15.6), (3.2, 2.8, 4.8), role="body", tag="eye_head")
    m.cube("head", (-0.9, 9.0, -23.0), (1.8, 1.8, 8.0), role="horn")
    # Swept soft-tissue occipital crest!
    m.cube("head", (-0.6, 10.6, -14.8), (1.2, 2.8, 6.2), role="body", tag="crest", inflate=-0.22,
           pivot=(0, 11.0, -12.5), rotation=(-24, 0, 0))
    m.cube("jaw", (-0.8, 8.0, -22.2), (1.6, 1.1, 10.4), role="horn", inflate=-0.14)

    # 3-segment swept coastal membrane wings with dark leading spar & wing claw!
    for side, bn1, bn2, bn3 in (
        (1, "wing_inner_right", "wing_mid_right", "wing_outer_right"),
        (-1, "wing_inner_left", "wing_mid_left", "wing_outer_left"),
    ):
        mir = side < 0
        for bn, x0, l, z0, d, has_claw in (
            (bn1, 1.0, 7.6, -5.2, 10.0, False),
            (bn2, 7.4, 8.2, -5.6, 8.4, True),
            (bn3, 14.4, 9.2, -5.0, 5.2, False),
        ):
            ox = x0 if side > 0 else -(x0 + l)
            m.cube(bn, (ox, 10.4, z0), (l, 1.2, 1.6), role="body", tag="spar", inflate=-0.14, mirror=mir)
            m.cube(bn, (ox, 10.6, z0 + 1.2), (l, 1.0, d - 1.2), role="body", tag="membrane", inflate=-0.26, mirror=mir)
            if has_claw:
                cx = side * (x0 + l * 0.45)
                m.cube(bn, (cx - 0.5, 10.4, z0 - 1.6), (1.0, 1.0, 2.0), role="claw", inflate=-0.30)

    add_ptero_legs(m, 1.8, 8.9, 4.9, 0.9, 4.0)
    m.pack_uvs()

    male = Palette(
        dorsal=hex_rgb("#26445e"), primary=hex_rgb("#487296"), secondary=hex_rgb("#e8c882"),
        belly=hex_rgb("#eae4d4"), dark=hex_rgb("#142230"), horn=hex_rgb("#e6b64c"),
        accent=hex_rgb("#d65428"), eye_iris=hex_rgb("#f2b628"), pattern="ptero_clean", seed=8001,
    )
    female = Palette(
        dorsal=hex_rgb("#345068"), primary=hex_rgb("#5a82a2"), secondary=hex_rgb("#ead298"),
        belly=hex_rgb("#f0eae0"), dark=hex_rgb("#1c2a38"), horn=hex_rgb("#e8c264"),
        accent=hex_rgb("#c8683c"), eye_iris=hex_rgb("#f0be38"), pattern="ptero_clean", seed=8002,
    )
    juvenile = Palette(
        dorsal=hex_rgb("#446078"), primary=hex_rgb("#6e96b4"), secondary=hex_rgb("#f0dcac"),
        belly=hex_rgb("#f4f0e8"), dark=hex_rgb("#263646"), horn=hex_rgb("#eed07c"),
        accent=hex_rgb("#d87c50"), eye_iris=hex_rgb("#f4c648"), pattern="ptero_clean", seed=8003,
    )
    nightwing = Palette(
        dorsal=hex_rgb("#1a1626"), primary=hex_rgb("#322a48"), secondary=hex_rgb("#8874b8"),
        belly=hex_rgb("#9690a8"), dark=hex_rgb("#0c0a12"), horn=hex_rgb("#d8d0e4"),
        accent=hex_rgb("#b858e8"), eye_iris=hex_rgb("#f0a824"), pattern="ptero_clean", seed=8004,
    )
    return m, {
        "male": male, "female": female,
        "male_sleeping": Palette(**{**male.__dict__, "is_sleeping": True}),
        "female_sleeping": Palette(**{**female.__dict__, "is_sleeping": True}),
        "juvenile": juvenile, "skeleton": make_skeleton_palette(8005), "nightwing": nightwing,
    }


def build_dsungaripterus() -> Tuple[ModelBuilder, Dict[str, Palette]]:
    """44 sculpted cubes, 256x256. Unmistakable "Shell-Crusher" Gobi Pterosaur:
    tall blade-like midline snout crest + UPWARD-CURVED TWEEZER-TIPPED BEAK + rear head spike,
    broad swept Gobi sandstone & charcoal wings (totally distinct from Pterodactylus)!"""
    m = ModelBuilder("dsungaripterus", 256, 256, visible_w=6.0, visible_h=2.0)
    m.bone("root", None, (0, 0, 0))
    m.bone("body", "root", (0, 11.4, 0.0))
    m.bone("neck", "body", (0, 12.2, -6.0), rotation=(-26, 0, 0))
    m.bone("head", "neck", (0, 12.2, -15.5), rotation=(24, 0, 0))
    m.bone("jaw", "head", (0, 10.6, -16.5), rotation=(1, 0, 0))
    m.bone("tail_1", "body", (0, 11.4, 7.0))
    m.bone("wing_inner_right", "body", (3.0, 12.4, -4.0), rotation=(0, 8, 8))
    m.bone("wing_outer_right", "wing_inner_right", (17.0, 12.4, -4.0), rotation=(0, 10, -6))
    m.bone("wing_inner_left", "body", (-3.0, 12.4, -4.0), rotation=(0, -8, -8))
    m.bone("wing_outer_left", "wing_inner_left", (-17.0, 12.4, -4.0), rotation=(0, -10, 6))
    m.bone("hind_leg_right", "body", (2.5, 9.9, 5.0), rotation=(-12, 0, 0))
    m.bone("hind_shin_right", "hind_leg_right", (2.5, 4.9, 5.0), rotation=(12, 0, 0))
    m.bone("hind_foot_right", "hind_shin_right", (2.5, 0.9, 5.0))
    m.bone("hind_leg_left", "body", (-2.5, 9.9, 5.0), rotation=(-12, 0, 0))
    m.bone("hind_shin_left", "hind_leg_left", (-2.5, 4.9, 5.0), rotation=(12, 0, 0))
    m.bone("hind_foot_left", "hind_shin_left", (-2.5, 0.9, 5.0))

    m.cube("body", (-3.2, 9.0, -7.2), (6.4, 5.2, 14.4), role="body")
    m.cube("body", (-2.2, 13.8, -6.2), (4.4, 1.2, 12.2), role="body")
    m.cube("tail_1", (-1.0, 10.6, 6.2), (2.0, 1.6, 5.2), role="body", inflate=-0.12)

    # Seamless neck (collinear y=12.2) + iconic DSUNGARIPTERUS UPWARD-CURVED CRESTED SHELL-CRUSHER SKULL!
    m.cube("neck", (-1.7, 10.4, -16.6), (3.4, 3.6, 11.4), role="body")
    m.cube("head", (-2.1, 10.4, -21.2), (4.2, 3.8, 6.8), role="body", tag="eye_head")
    # Heavy rear occipital spike!
    m.cube("head", (-0.8, 12.6, -15.4), (1.6, 2.6, 5.6), role="body", tag="crest", inflate=-0.18,
           pivot=(0, 13.2, -15.0), rotation=(-22, 0, 0))
    # Heavy crushing mid-beak + TALL SCULPTED MIDLINE SNOUT CREST!
    m.cube("head", (-1.3, 10.8, -29.8), (2.6, 2.4, 9.2), role="horn")
    m.cube("head", (-0.75, 13.0, -28.6), (1.5, 4.6, 10.4), role="body", tag="crest", inflate=-0.18)
    # Signature UPWARD-CURVED TWEEZER BEAK TIP!
    m.cube("head", (-0.9, 11.2, -35.6), (1.8, 1.6, 6.4), role="horn",
           pivot=(0, 11.6, -29.6), rotation=(-16, 0, 0))
    m.cube("jaw", (-1.1, 9.6, -34.2), (2.2, 1.4, 18.2), role="horn", inflate=-0.10)

    for side, bn1, bn2 in ((1, "wing_inner_right", "wing_outer_right"), (-1, "wing_inner_left", "wing_outer_left")):
        mir = side < 0
        ox1 = 2.0 if side > 0 else -18.0
        ox2 = 16.4 if side > 0 else -35.4
        m.cube(bn1, (ox1, 11.8, -7.2), (16.0, 1.6, 2.2), role="body", tag="spar", inflate=-0.10, mirror=mir)
        m.cube(bn1, (ox1, 12.0, -5.2), (16.0, 1.0, 12.8), role="body", tag="membrane", inflate=-0.24, mirror=mir)
        m.cube(bn2, (ox2, 12.0, -6.2), (19.0, 1.3, 1.8), role="body", tag="spar", inflate=-0.16, mirror=mir)
        m.cube(bn2, (ox2, 12.1, -4.6), (19.0, 1.0, 9.2), role="body", tag="membrane", inflate=-0.26, mirror=mir)
        cx = side * 16.8
        m.cube(bn1, (cx - 0.55, 11.8, -9.2), (1.1, 1.1, 2.4), role="claw", inflate=-0.26)

    add_ptero_legs(m, 2.5, 9.9, 4.9, 0.9, 5.0)
    m.pack_uvs()

    male = Palette(
        dorsal=hex_rgb("#4a382c"), primary=hex_rgb("#886c52"), secondary=hex_rgb("#e0cca4"),
        belly=hex_rgb("#eee4cc"), dark=hex_rgb("#221a14"), horn=hex_rgb("#d4a44a"),
        accent=hex_rgb("#c84c28"), eye_iris=hex_rgb("#f0a824"), pattern="ptero_clean", seed=8101,
    )
    female = Palette(
        dorsal=hex_rgb("#584638"), primary=hex_rgb("#987c62"), secondary=hex_rgb("#e6d4b2"),
        belly=hex_rgb("#f2ead6"), dark=hex_rgb("#2c221a"), horn=hex_rgb("#dcb25e"),
        accent=hex_rgb("#bc5e38"), eye_iris=hex_rgb("#f0b234"), pattern="ptero_clean", seed=8102,
    )
    juvenile = Palette(
        dorsal=hex_rgb("#685648"), primary=hex_rgb("#aa8e74"), secondary=hex_rgb("#eee0c4"),
        belly=hex_rgb("#f6f0e2"), dark=hex_rgb("#362c24"), horn=hex_rgb("#e4c074"),
        accent=hex_rgb("#cc724a"), eye_iris=hex_rgb("#f4bc44"), pattern="ptero_clean", seed=8103,
    )
    azure = Palette(
        dorsal=hex_rgb("#1c3658"), primary=hex_rgb("#3a6494"), secondary=hex_rgb("#dce6f0"),
        belly=hex_rgb("#eef4f8"), dark=hex_rgb("#0e1c30"), horn=hex_rgb("#e8c860"),
        accent=hex_rgb("#2c98e4"), eye_iris=hex_rgb("#f5c228"), pattern="ptero_clean", seed=8104,
    )
    return m, {
        "male": male, "female": female,
        "male_sleeping": Palette(**{**male.__dict__, "is_sleeping": True}),
        "female_sleeping": Palette(**{**female.__dict__, "is_sleeping": True}),
        "juvenile": juvenile, "skeleton": make_skeleton_palette(8105), "gobi_azure": azure,
    }


def build_metriaphodon() -> Tuple[ModelBuilder, Dict[str, Palette]]:
    """54 sculpted cubes, 256x256. Iconic Metriacanthosaurus x Dimorphodon Apex Flying Hybrid:
    deep fierce toothed Dimorphodon-theropod predator head with twin brow crests,
    high-spined Metriacanthosaurus dorsal ridge along the body, huge swept emerald-gold wings,
    and a long diamond-vaned Dimorphodon stabilizer tail!"""
    m = ModelBuilder("metriaphodon", 256, 256, visible_w=6.8, visible_h=2.6)
    m.bone("root", None, (0, 0, 0))
    m.bone("body", "root", (0, 12.9, 0.0))
    m.bone("neck", "body", (0, 14.2, -7.0), rotation=(-26, 0, 0))
    m.bone("head", "neck", (0, 14.2, -16.0), rotation=(26, 0, 0))
    m.bone("jaw", "head", (0, 11.4, -17.0), rotation=(2, 0, 0))
    m.bone("tail_1", "body", (0, 12.9, 9.0))
    m.bone("tail_2", "tail_1", (0, 12.9, 22.0))
    m.bone("wing_inner_right", "body", (4.0, 14.4, -5.0), rotation=(0, 8, 8))
    m.bone("wing_outer_right", "wing_inner_right", (21.0, 14.4, -5.0), rotation=(0, 10, -6))
    m.bone("wing_inner_left", "body", (-4.0, 14.4, -5.0), rotation=(0, -8, -8))
    m.bone("wing_outer_left", "wing_inner_left", (-21.0, 14.4, -5.0), rotation=(0, -10, 6))
    m.bone("hind_leg_right", "body", (3.0, 10.9, 6.0), rotation=(-12, 0, 0))
    m.bone("hind_shin_right", "hind_leg_right", (3.0, 5.9, 6.0), rotation=(12, 0, 0))
    m.bone("hind_foot_right", "hind_shin_right", (3.0, 0.9, 6.0))
    m.bone("hind_leg_left", "body", (-3.0, 10.9, 6.0), rotation=(-12, 0, 0))
    m.bone("hind_shin_left", "hind_leg_left", (-3.0, 5.9, 6.0), rotation=(12, 0, 0))
    m.bone("hind_foot_left", "hind_shin_left", (-3.0, 0.9, 6.0))

    # Muscular aerial predator body + Metriacanthosaurus spined dorsal crest!
    m.cube("body", (-4.0, 10.0, -8.2), (8.0, 6.8, 17.4), role="body")
    m.cube("body", (-2.8, 16.4, -7.2), (5.6, 1.4, 15.2), role="body")
    m.cube("body", (-0.9, 17.4, -6.8), (1.8, 4.8, 14.4), role="body", tag="crest", inflate=-0.18)

    # Seamless thick neck (collinear y=14.2) + DEEP FIERCE TOOTHED DIMORPHODON-THEROPOD SKULL!
    m.cube("neck", (-2.4, 11.8, -17.0), (4.8, 4.8, 11.2), role="body")
    m.cube("head", (-3.2, 11.4, -23.4), (6.4, 6.2, 8.6), role="body", tag="eye_head")
    m.sym_cube("head", 2.8, 17.2, -22.2, 1.3, 2.2, 5.4, role="body", tag="crest", inflate=-0.18, rotation=(-12, 0, -14))
    m.cube("head", (-2.3, 12.0, -32.8), (4.6, 5.0, 10.2), role="body")              # deep Dimorphodon puffin-predator snout!
    for zt in (-31.6, -29.0, -26.4, -23.8):
        m.sym_cube("head", 1.9, 10.8, zt, 1.0, 1.8, 1.0, role="tooth", inflate=-0.28)
    m.cube("jaw", (-2.1, 9.8, -31.8), (4.2, 2.4, 15.6), role="belly")

    # Long Dimorphodon stabilizer tail + diamond rudder vane!
    m.cube("tail_1", (-1.5, 11.8,  8.2), (3.0, 2.6, 14.8), role="body")
    m.cube("tail_2", (-1.0, 12.1, 21.2), (2.0, 1.8, 17.4), role="body")
    m.cube("tail_2", (-0.7, 9.4, 31.2), (1.4, 7.2, 8.2), role="body", tag="crest", inflate=-0.22)  # diamond tail rudder!

    # Colossal swept leathery predator wings!
    for side, bn1, bn2 in ((1, "wing_inner_right", "wing_outer_right"), (-1, "wing_inner_left", "wing_outer_left")):
        mir = side < 0
        ox1 = 3.0 if side > 0 else -22.2
        ox2 = 20.2 if side > 0 else -42.4
        m.cube(bn1, (ox1, 13.6, -8.2), (19.2, 1.8, 2.6), role="body", tag="spar", inflate=-0.10, mirror=mir)
        m.cube(bn1, (ox1, 13.8, -5.8), (19.2, 1.1, 14.4), role="body", tag="membrane", inflate=-0.24, mirror=mir)
        m.cube(bn2, (ox2, 13.8, -7.2), (22.2, 1.4, 2.0), role="body", tag="spar", inflate=-0.16, mirror=mir)
        m.cube(bn2, (ox2, 14.0, -5.4), (22.2, 1.0, 10.4), role="body", tag="membrane", inflate=-0.26, mirror=mir)
        cx = side * 20.8
        m.cube(bn1, (cx - 0.6, 13.6, -10.6), (1.2, 1.2, 2.8), role="claw", inflate=-0.24)

    add_ptero_legs(m, 3.0, 10.9, 5.9, 0.9, 6.0)
    m.pack_uvs()

    male = Palette(
        dorsal=hex_rgb("#244832"), primary=hex_rgb("#3e744c"), secondary=hex_rgb("#d6b248"),
        belly=hex_rgb("#dce0c4"), dark=hex_rgb("#122418"), horn=hex_rgb("#f0e8d4"),
        accent=hex_rgb("#e07c24"), eye_iris=hex_rgb("#f5b624"), pattern="ptero_clean", seed=8201,
    )
    female = Palette(
        dorsal=hex_rgb("#30563e"), primary=hex_rgb("#4e845c"), secondary=hex_rgb("#dec062"),
        belly=hex_rgb("#e4e8d0"), dark=hex_rgb("#182c20"), horn=hex_rgb("#f2ecda"),
        accent=hex_rgb("#d28436"), eye_iris=hex_rgb("#f2be34"), pattern="ptero_clean", seed=8202,
    )
    juvenile = Palette(
        dorsal=hex_rgb("#3c664a"), primary=hex_rgb("#60986e"), secondary=hex_rgb("#e8ce7c"),
        belly=hex_rgb("#eceee0"), dark=hex_rgb("#203828"), horn=hex_rgb("#f5f0e2"),
        accent=hex_rgb("#de9648"), eye_iris=hex_rgb("#f5c644"), pattern="ptero_clean", seed=8203,
    )
    storm = Palette(
        dorsal=hex_rgb("#24242c"), primary=hex_rgb("#46343c"), secondary=hex_rgb("#dc3c2c"),
        belly=hex_rgb("#887e84"), dark=hex_rgb("#121016"), horn=hex_rgb("#f0e4d4"),
        accent=hex_rgb("#f55828"), eye_iris=hex_rgb("#ffb41c"), pattern="ptero_clean", seed=8204,
    )
    return m, {
        "male": male, "female": female,
        "male_sleeping": Palette(**{**male.__dict__, "is_sleeping": True}),
        "female_sleeping": Palette(**{**female.__dict__, "is_sleeping": True}),
        "juvenile": juvenile, "skeleton": make_skeleton_palette(8205), "storm_crimson": storm,
    }


def build_suchoripterus() -> Tuple[ModelBuilder, Dict[str, Palette]]:
    """52 sculpted cubes, 256x256. Iconic Suchomimus x Dsungaripterus Apex Flying Hybrid:
    long narrow crocodilian Suchomimus fish-snapping jaws studded with needle fangs,
    swept dual-ridge nasal+occipital crest, armored dorsal spine ridge, paddle tail & sea-teal wings!"""
    m = ModelBuilder("suchoripterus", 256, 256, visible_w=6.6, visible_h=2.4)
    m.bone("root", None, (0, 0, 0))
    m.bone("body", "root", (0, 13.4, 1.0))
    m.bone("neck", "body", (0, 14.4, -7.0), rotation=(-26, 0, 0))
    m.bone("head", "neck", (0, 14.4, -17.5), rotation=(26, 0, 0))
    m.bone("jaw", "head", (0, 12.6, -18.5), rotation=(2, 0, 0))
    m.bone("tail_1", "body", (0, 13.4, 9.0), rotation=(4, 0, 0))
    m.bone("wing_inner_right", "body", (3.5, 14.4, -5.0), rotation=(0, 8, 8))
    m.bone("wing_outer_right", "wing_inner_right", (19.5, 14.4, -5.0), rotation=(0, 10, -6))
    m.bone("wing_inner_left", "body", (-3.5, 14.4, -5.0), rotation=(0, -8, -8))
    m.bone("wing_outer_left", "wing_inner_left", (-19.5, 14.4, -5.0), rotation=(0, -10, 6))
    m.bone("hind_leg_right", "body", (3.0, 11.9, 6.0), rotation=(-12, 0, 0))
    m.bone("hind_shin_right", "hind_leg_right", (3.0, 6.4, 6.0), rotation=(12, 0, 0))
    m.bone("hind_foot_right", "hind_shin_right", (3.0, 0.9, 6.0))
    m.bone("hind_leg_left", "body", (-3.0, 11.9, 6.0), rotation=(-12, 0, 0))
    m.bone("hind_shin_left", "hind_leg_left", (-3.0, 6.4, 6.0), rotation=(12, 0, 0))
    m.bone("hind_foot_left", "hind_shin_left", (-3.0, 0.9, 6.0))

    m.cube("body", (-3.8, 10.6, -8.0), (7.6, 6.4, 17.2), role="body")
    m.cube("body", (-2.6, 16.6, -7.0), (5.2, 1.4, 15.0), role="body")
    m.cube("body", (-0.8, 17.6, -6.2), (1.6, 3.2, 13.6), role="body", tag="crest", inflate=-0.20)

    # Seamless long neck (collinear y=14.4) + LONG CROCODILIAN SUCHOMIMUS-PTEROSAUR SKULL!
    m.cube("neck", (-2.1, 12.4, -18.6), (4.2, 4.2, 12.6), role="body")
    m.cube("head", (-2.5, 12.2, -24.4), (5.0, 4.6, 8.2), role="body", tag="eye_head")
    # Swept rear head crest + midline nasal crest!
    m.cube("head", (-0.75, 15.6, -18.2), (1.5, 3.8, 7.6), role="body", tag="crest", inflate=-0.18,
           pivot=(0, 16.0, -17.5), rotation=(-28, 0, 0))
    m.cube("head", (-1.5, 12.8, -36.8), (3.0, 2.8, 13.2), role="body")              # long narrow Suchomimus jaws!
    m.cube("head", (-0.7, 15.4, -31.8), (1.4, 2.8, 7.8), role="body", tag="crest", inflate=-0.20)
    for zt in (-35.6, -32.8, -30.0, -27.2, -24.4):
        m.sym_cube("head", 1.3, 11.8, zt, 1.0, 1.5, 1.0, role="tooth", inflate=-0.32)
    m.cube("jaw", (-1.4, 11.2, -35.8), (2.8, 1.6, 18.2), role="belly")

    # Keeled fish-hunting stabilizer tail!
    m.cube("tail_1", (-1.3, 12.4, 8.2), (2.6, 2.4, 15.2), role="body")
    m.cube("tail_1", (-0.65, 14.4, 11.0), (1.3, 3.4, 11.8), role="body", tag="crest", inflate=-0.22)

    for side, bn1, bn2 in ((1, "wing_inner_right", "wing_outer_right"), (-1, "wing_inner_left", "wing_outer_left")):
        mir = side < 0
        ox1 = 2.6 if side > 0 else -20.6
        ox2 = 18.8 if side > 0 else -40.0
        m.cube(bn1, (ox1, 13.6, -8.0), (18.0, 1.7, 2.4), role="body", tag="spar", inflate=-0.10, mirror=mir)
        m.cube(bn1, (ox1, 13.8, -5.8), (18.0, 1.0, 13.6), role="body", tag="membrane", inflate=-0.24, mirror=mir)
        m.cube(bn2, (ox2, 13.8, -7.0), (21.2, 1.3, 1.8), role="body", tag="spar", inflate=-0.16, mirror=mir)
        m.cube(bn2, (ox2, 14.0, -5.4), (21.2, 1.0, 9.8), role="body", tag="membrane", inflate=-0.26, mirror=mir)
        cx = side * 19.2
        m.cube(bn1, (cx - 0.55, 13.6, -10.2), (1.1, 1.1, 2.6), role="claw", inflate=-0.24)

    add_ptero_legs(m, 3.0, 11.9, 6.4, 0.9, 6.0)
    m.pack_uvs()

    male = Palette(
        dorsal=hex_rgb("#1c444c"), primary=hex_rgb("#346e78"), secondary=hex_rgb("#d6b264"),
        belly=hex_rgb("#d8e2dc"), dark=hex_rgb("#0e2228"), horn=hex_rgb("#f0e8d4"),
        accent=hex_rgb("#d67c28"), eye_iris=hex_rgb("#f2b624"), pattern="ptero_clean", seed=8301,
    )
    female = Palette(
        dorsal=hex_rgb("#26525a"), primary=hex_rgb("#427e88"), secondary=hex_rgb("#e0c27c"),
        belly=hex_rgb("#e0e8e4"), dark=hex_rgb("#142c32"), horn=hex_rgb("#f2ecda"),
        accent=hex_rgb("#ca863c"), eye_iris=hex_rgb("#f0be34"), pattern="ptero_clean", seed=8302,
    )
    juvenile = Palette(
        dorsal=hex_rgb("#32626a"), primary=hex_rgb("#54929c"), secondary=hex_rgb("#ead092"),
        belly=hex_rgb("#e8f0ec"), dark=hex_rgb("#1c383e"), horn=hex_rgb("#f5f0e2"),
        accent=hex_rgb("#d89850"), eye_iris=hex_rgb("#f4c644"), pattern="ptero_clean", seed=8303,
    )
    azure = Palette(
        dorsal=hex_rgb("#182442"), primary=hex_rgb("#2c4a7c"), secondary=hex_rgb("#78c8f4"),
        belly=hex_rgb("#c4d8ec"), dark=hex_rgb("#0c1222"), horn=hex_rgb("#eef2f8"),
        accent=hex_rgb("#38b8ff"), eye_iris=hex_rgb("#ffd028"), pattern="ptero_clean", seed=8304,
    )
    return m, {
        "male": male, "female": female,
        "male_sleeping": Palette(**{**male.__dict__, "is_sleeping": True}),
        "female_sleeping": Palette(**{**female.__dict__, "is_sleeping": True}),
        "juvenile": juvenile, "skeleton": make_skeleton_palette(8305), "storm_azure": azure,
    }


# ---------------------------------------------------------------------------
# Group D: 3 Remaining Tier-2 Semi-Aquatic Species
# ---------------------------------------------------------------------------

def build_prionosuchus() -> Tuple[ModelBuilder, Dict[str, Palette]]:
    """62 sculpted cubes, 256x256. Colossal 9-Meter Permian Gharial-Amphibian:
    EXTRAORDINARILY LONG NARROW GHARIAL SNOUT with bulbous nostril tip & needle teeth,
    streamlined marsh-olive amphibian body, undulating newt tail fin, sprawling clawed legs!"""
    m = ModelBuilder("prionosuchus", 256, 256, visible_w=6.8, visible_h=1.6)
    m.bone("root", None, (0, 0, 0))
    m.bone("body", "root", (0, 10.1, -3.0))
    m.bone("head", "body", (0, 10.1, -17.0))
    m.bone("jaw", "head", (0, 8.1, -18.0), rotation=(1, 0, 0))
    m.bone("tail_1", "body", (0, 10.1, 10.0), rotation=(0, 6, 0))
    m.bone("tail_2", "tail_1", (0, 10.1, 22.0), rotation=(0, -8, 0))
    m.bone("tail_3", "tail_2", (0, 10.1, 34.0), rotation=(0, 8, 0))
    m.bone("tail_4", "tail_3", (0, 10.1, 48.0), rotation=(0, -6, 0))
    m.bone("front_leg_right", "body", (5.5, 8.1, -12.0), rotation=(0, 10, -10))
    m.bone("front_shin_right", "front_leg_right", (9.5, 8.1, -12.0), rotation=(-8, 0, 0))
    m.bone("front_foot_right", "front_shin_right", (9.5, 3.1, -12.0), rotation=(8, 10, 0))
    m.bone("front_leg_left", "body", (-5.5, 8.1, -12.0), rotation=(0, -10, 10))
    m.bone("front_shin_left", "front_leg_left", (-9.5, 8.1, -12.0), rotation=(-8, 0, 0))
    m.bone("front_foot_left", "front_shin_left", (-9.5, 3.1, -12.0), rotation=(8, -10, 0))
    m.bone("hind_leg_right", "body", (5.5, 8.1, 7.0), rotation=(0, -14, -10))
    m.bone("hind_shin_right", "hind_leg_right", (9.5, 8.1, 7.0), rotation=(8, 0, 0))
    m.bone("hind_foot_right", "hind_shin_right", (9.5, 3.1, 7.0), rotation=(-8, 10, 0))
    m.bone("hind_leg_left", "body", (-5.5, 8.1, 7.0), rotation=(0, 14, 10))
    m.bone("hind_shin_left", "hind_leg_left", (-9.5, 8.1, 7.0), rotation=(8, 0, 0))
    m.bone("hind_foot_left", "hind_shin_left", (-9.5, 3.1, 7.0), rotation=(-8, -10, 0))

    m.cube("body", (-6.0, 5.8, -17.2), (12.0, 7.6, 28.2), role="body")
    m.cube("body", (-4.4, 13.0, -15.8), (8.8, 1.5, 25.4), role="body")
    m.cube("body", (-4.6, 4.8, -15.8), (9.2, 1.4, 25.0), role="belly")

    # Iconic EXTRA-LONG NARROW GHARIAL-AMPHIBIAN SKULL + BULBOUS TIP + NEEDLE TEETH!
    m.cube("head", (-5.2, 7.4, -26.2), (10.4, 5.2, 10.0), role="body", tag="eye_head")
    m.sym_cube("head", 3.2, 12.0, -23.6, 1.8, 1.4, 2.4, role="body")                # raised amphibian eye turrets
    m.cube("head", (-2.6, 8.2, -39.2), (5.2, 3.2, 13.8), role="body")
    m.cube("head", (-1.7, 8.4, -50.6), (3.4, 2.4, 12.2), role="body")               # needle-thin gharial snout!
    m.cube("head", (-2.3, 8.4, -52.4), (4.6, 2.4, 2.8), role="body")                # iconic gharial rosette tip!
    for zt, xw in ((-50.2, 1.5), (-46.2, 1.5), (-42.2, 1.6), (-38.2, 2.2), (-34.2, 2.4)):
        m.sym_cube("head", xw, 7.4, zt, 1.0, 1.3, 1.0, role="tooth", inflate=-0.34)
    m.cube("jaw", (-2.0, 6.6, -50.6), (4.0, 1.8, 33.4), role="belly")

    # Sinuous swimming amphibian tail with undulating dorsal fin!
    for bn, z0, length, w, h, fh in (
        ("tail_1",  9.2, 13.8, 9.2, 6.8, 1.8),
        ("tail_2", 21.2, 13.8, 6.4, 5.4, 4.2),
        ("tail_3", 33.2, 15.8, 4.0, 4.2, 5.2),
        ("tail_4", 47.2, 17.6, 2.2, 3.0, 4.8),
    ):
        m.cube(bn, (-w * 0.5, 10.1 - h * 0.48, z0), (w, h, length), role="body")
        m.cube(bn, (-0.7, 10.1 + h * 0.42, z0 + 0.6), (1.4, fh, length - 1.2), role="body", tag="sail", inflate=-0.22)

    add_sprawling_amphib_legs(m, 5.5, 9.5, 8.1, 3.1, -12.0, 5.5, 9.5, 8.1, 3.1, 7.0, u_thick=3.4, s_thick=2.8, foot_w=4.0)
    m.pack_uvs()

    male = Palette(
        dorsal=hex_rgb("#32442c"), primary=hex_rgb("#4e6a42"), secondary=hex_rgb("#90a466"),
        belly=hex_rgb("#dad4b2"), dark=hex_rgb("#1a2616"), horn=hex_rgb("#f0ead4"),
        accent=hex_rgb("#748a4e"), eye_iris=hex_rgb("#e8a824"), pattern="amphib_hybrid", seed=8401,
    )
    female = Palette(
        dorsal=hex_rgb("#3e5236"), primary=hex_rgb("#5e7a50"), secondary=hex_rgb("#9eb274"),
        belly=hex_rgb("#e2dcc0"), dark=hex_rgb("#22301c"), horn=hex_rgb("#f2ecda"),
        accent=hex_rgb("#82985c"), eye_iris=hex_rgb("#edb234"), pattern="amphib_hybrid", seed=8402,
    )
    juvenile = Palette(
        dorsal=hex_rgb("#4c6242"), primary=hex_rgb("#708e60"), secondary=hex_rgb("#b0c286"),
        belly=hex_rgb("#eae6ce"), dark=hex_rgb("#2a3a24"), horn=hex_rgb("#f5f0e2"),
        accent=hex_rgb("#94aa6c"), eye_iris=hex_rgb("#f2bc44"), pattern="amphib_hybrid", seed=8403,
    )
    teal = Palette(
        dorsal=hex_rgb("#1c4448"), primary=hex_rgb("#326c70"), secondary=hex_rgb("#80c4ba"),
        belly=hex_rgb("#d4e6e0"), dark=hex_rgb("#0e2426"), horn=hex_rgb("#f0eee0"),
        accent=hex_rgb("#4ea298"), eye_iris=hex_rgb("#f0be2c"), pattern="amphib_hybrid", seed=8404,
    )
    return m, {
        "male": male, "female": female,
        "male_sleeping": Palette(**{**male.__dict__, "is_sleeping": True}),
        "female_sleeping": Palette(**{**female.__dict__, "is_sleeping": True}),
        "juvenile": juvenile, "skeleton": make_skeleton_palette(8405), "swamp_teal": teal,
    }


def build_koolasaurus() -> Tuple[ModelBuilder, Dict[str, Palette]]:
    """70 sculpted cubes, 256x256. Iconic Koolasuchus x Sarcosuchus Apex Amphibian Hybrid:
    UNMISTAKABLE ULTRA-WIDE BOOMERANG/SHOVEL AMPHIBIAN HEAD armed with crocodile fangs,
    sculpted armored scutes & vibrant spined sail-crest along body -> tail_1..4,
    deep lagoon-indigo & luminous teal-amber mottled armor (no cheap neon clay)!"""
    m = ModelBuilder("koolasaurus", 256, 256, visible_w=6.8, visible_h=2.0)
    m.bone("root", None, (0, 0, 0))
    m.bone("body", "root", (0, 10.3, -2.0))
    m.bone("head", "body", (0, 10.8, -15.0))
    m.bone("jaw", "head", (0, 8.3, -16.0), rotation=(1, 0, 0))
    m.bone("tail_1", "body", (0, 10.3, 10.0), rotation=(0, 6, 0))
    m.bone("tail_2", "tail_1", (0, 10.3, 21.0), rotation=(0, -8, 0))
    m.bone("tail_3", "tail_2", (0, 10.3, 34.0), rotation=(0, 8, 0))
    m.bone("tail_4", "tail_3", (0, 10.3, 48.0), rotation=(0, -6, 0))
    m.bone("front_leg_right", "body", (7.5, 8.3, -10.0), rotation=(0, 10, -10))
    m.bone("front_shin_right", "front_leg_right", (12.5, 8.3, -10.0), rotation=(-8, 0, 0))
    m.bone("front_foot_right", "front_shin_right", (12.5, 3.3, -10.0), rotation=(8, 10, 0))
    m.bone("front_leg_left", "body", (-7.5, 8.3, -10.0), rotation=(0, -10, 10))
    m.bone("front_shin_left", "front_leg_left", (-12.5, 8.3, -10.0), rotation=(-8, 0, 0))
    m.bone("front_foot_left", "front_shin_left", (-12.5, 3.3, -10.0), rotation=(8, -10, 0))
    m.bone("hind_leg_right", "body", (7.5, 8.3, 7.0), rotation=(0, -14, -10))
    m.bone("hind_shin_right", "hind_leg_right", (12.5, 8.3, 7.0), rotation=(8, 0, 0))
    m.bone("hind_foot_right", "hind_shin_right", (12.5, 3.3, 7.0), rotation=(-8, 10, 0))
    m.bone("hind_leg_left", "body", (-7.5, 8.3, 7.0), rotation=(0, 14, 10))
    m.bone("hind_shin_left", "hind_leg_left", (-12.5, 8.3, 7.0), rotation=(8, 0, 0))
    m.bone("hind_foot_left", "hind_shin_left", (-12.5, 3.3, 7.0), rotation=(-8, -10, 0))

    # Broad heavy armored amphibian torso + double scute rows + dorsal fin sail!
    m.cube("body", (-8.0, 5.8, -15.4), (16.0, 9.0, 26.6), role="body")
    m.cube("body", (-6.0, 14.2, -14.0), (12.0, 1.8, 24.0), role="body")
    m.cube("body", (-6.2, 4.8, -14.0), (12.4, 1.6, 23.6), role="belly")
    m.cube("body", (-0.9, 15.6, -13.0), (1.8, 5.4, 23.6), role="body", tag="sail", inflate=-0.18)
    for zs in (-11.0, -4.5, 2.0, 8.0):
        m.sym_cube("body", 4.6, 14.8, zs, 2.2, 1.8, 3.6, role="body", tag="scute", inflate=-0.14)

    # Signature ULTRA-WIDE BOOMERANG/SHOVEL KOOLASUCHUS-CROCODILE HEAD!
    m.cube("head", (-10.6, 7.8, -24.4), (21.2, 5.2, 10.6), role="body", tag="eye_head")
    # Swept rear boomerang cheek-horns!
    m.sym_cube("head", 11.4, 8.2, -19.2, 4.2, 3.6, 7.2, role="body", tag="scute", rotation=(0, -24, 0))
    m.cube("head", (-7.8, 8.2, -31.8), (15.6, 4.4, 8.4), role="body")
    m.cube("head", (-5.4, 8.4, -35.8), (10.8, 3.6, 4.8), role="body")               # broad rounded shovel tip!
    m.sym_cube("head", 5.0, 12.4, -23.6, 2.4, 1.8, 3.2, role="body", tag="scute")   # fierce brow turrets
    for zt, xw in ((-34.4, 4.4), (-30.6, 6.8), (-26.8, 8.2), (-23.0, 9.4)):
        m.sym_cube("head", xw, 7.0, zt, 1.1, 2.0, 1.1, role="tooth", inflate=-0.26)
    m.cube("jaw", (-7.4, 6.2, -34.2), (14.8, 2.4, 19.2), role="belly")

    # Massive fin-crested swimming tail!
    for bn, z0, length, w, h, fh in (
        ("tail_1",  9.2, 12.8, 11.2, 7.8, 5.8),
        ("tail_2", 20.2, 14.8,  7.6, 6.2, 5.8),
        ("tail_3", 33.2, 15.8,  4.8, 4.8, 5.4),
        ("tail_4", 47.2, 15.6,  2.6, 3.4, 4.8),
    ):
        m.cube(bn, (-w * 0.5, 10.3 - h * 0.48, z0), (w, h, length), role="body")
        m.cube(bn, (-0.8, 10.3 + h * 0.38, z0 + 0.6), (1.6, fh, length - 1.2), role="body", tag="sail", inflate=-0.20)

    add_sprawling_amphib_legs(m, 7.5, 12.5, 8.3, 3.3, -10.0, 7.5, 12.5, 8.3, 3.3, 7.0, u_thick=4.2, s_thick=3.4, foot_w=4.6)
    m.pack_uvs()

    male = Palette(
        dorsal=hex_rgb("#1c2b44"), primary=hex_rgb("#2e4a6e"), secondary=hex_rgb("#58d6c4"),
        belly=hex_rgb("#c8dcd8"), dark=hex_rgb("#0e1624"), horn=hex_rgb("#f0ead6"),
        accent=hex_rgb("#e0982c"), eye_iris=hex_rgb("#f5b824"), pattern="amphib_hybrid", seed=8501,
    )
    female = Palette(
        dorsal=hex_rgb("#243652"), primary=hex_rgb("#3c5a80"), secondary=hex_rgb("#6ee0d0"),
        belly=hex_rgb("#d2e4e0"), dark=hex_rgb("#121c2c"), horn=hex_rgb("#f2ecda"),
        accent=hex_rgb("#d89c40"), eye_iris=hex_rgb("#f2c034"), pattern="amphib_hybrid", seed=8502,
    )
    juvenile = Palette(
        dorsal=hex_rgb("#304462"), primary=hex_rgb("#4c6c94"), secondary=hex_rgb("#88ece0"),
        belly=hex_rgb("#dcece8"), dark=hex_rgb("#182438"), horn=hex_rgb("#f5f0e2"),
        accent=hex_rgb("#e2ac54"), eye_iris=hex_rgb("#f5c844"), pattern="amphib_hybrid", seed=8503,
    )
    toxic = Palette(
        dorsal=hex_rgb("#181e24"), primary=hex_rgb("#28363a"), secondary=hex_rgb("#96ff38"),
        belly=hex_rgb("#a0b4a4"), dark=hex_rgb("#0c1012"), horn=hex_rgb("#e8f4dc"),
        accent=hex_rgb("#38e868"), eye_iris=hex_rgb("#a8ff20"), pattern="amphib_hybrid", seed=8504,
    )
    return m, {
        "male": male, "female": female,
        "male_sleeping": Palette(**{**male.__dict__, "is_sleeping": True}),
        "female_sleeping": Palette(**{**female.__dict__, "is_sleeping": True}),
        "juvenile": juvenile, "skeleton": make_skeleton_palette(8505), "toxic_neon": toxic,
    }


def build_ostaposaurus() -> Tuple[ModelBuilder, Dict[str, Palette]]:
    """74 sculpted cubes, 256x256. Iconic Ostafrikasaurus x Microposaurus Apex Hybrid:
    visually distinct from Koolasaurus — fierce deep crocodilian-spinosaurid head on a muscular
    armored neck, TOWERING SPINED DORSAL SAIL spanning body -> tail_1..4, armored flanks,
    obsidian-bronze & fiery amber-crimson apex hide!"""
    m = ModelBuilder("ostaposaurus", 256, 256, visible_w=6.8, visible_h=2.8)
    m.bone("root", None, (0, 0, 0))
    m.bone("body", "root", (0, 11.3, 0.0))
    m.bone("neck", "body", (0, 11.8, -12.0))
    m.bone("head", "neck", (0, 11.8, -19.0))
    m.bone("jaw", "head", (0, 9.3, -20.0), rotation=(1, 0, 0))
    m.bone("tail_1", "body", (0, 11.3, 11.0), rotation=(0, 6, 0))
    m.bone("tail_2", "tail_1", (0, 11.3, 23.0), rotation=(0, -8, 0))
    m.bone("tail_3", "tail_2", (0, 11.3, 36.0), rotation=(0, 8, 0))
    m.bone("tail_4", "tail_3", (0, 11.3, 50.0), rotation=(0, -6, 0))
    m.bone("front_leg_right", "body", (6.0, 9.3, -8.5), rotation=(0, 10, -10))
    m.bone("front_shin_right", "front_leg_right", (11.0, 9.3, -8.5), rotation=(-8, 0, 0))
    m.bone("front_foot_right", "front_shin_right", (11.0, 3.3, -8.5), rotation=(8, 10, 0))
    m.bone("front_leg_left", "body", (-6.0, 9.3, -8.5), rotation=(0, -10, 10))
    m.bone("front_shin_left", "front_leg_left", (-11.0, 9.3, -8.5), rotation=(-8, 0, 0))
    m.bone("front_foot_left", "front_shin_left", (-11.0, 3.3, -8.5), rotation=(8, -10, 0))
    m.bone("hind_leg_right", "body", (6.0, 9.3, 8.5), rotation=(0, -14, -10))
    m.bone("hind_shin_right", "hind_leg_right", (11.0, 9.3, 8.5), rotation=(8, 0, 0))
    m.bone("hind_foot_right", "hind_shin_right", (11.0, 3.3, 8.5), rotation=(-8, 10, 0))
    m.bone("hind_leg_left", "body", (-6.0, 9.3, 8.5), rotation=(0, 14, 10))
    m.bone("hind_shin_left", "hind_leg_left", (-11.0, 9.3, 8.5), rotation=(8, 0, 0))
    m.bone("hind_foot_left", "hind_shin_left", (-11.0, 3.3, 8.5), rotation=(-8, -10, 0))

    # Armored heavy torso + TOWERING OSTAFRIKASAURUS-STYLE SPINED SAIL!
    m.cube("body", (-6.6, 6.8, -13.2), (13.2, 9.4, 25.4), role="body")
    m.cube("body", (-5.0, 15.6, -12.0), (10.0, 2.0, 23.0), role="body")
    m.cube("body", (-5.2, 5.6, -12.0), (10.4, 1.8, 22.8), role="belly")
    # Towering arched central sail + lateral armor scute bosses!
    m.cube("body", (-0.9, 17.0, -12.4), (1.8, 11.4, 23.8), role="body", tag="sail", inflate=-0.18)
    m.cube("body", (-0.8, 27.6, -7.8), (1.6, 2.6, 15.0), role="body", tag="sail", inflate=-0.22)
    for zs in (-9.5, -3.5, 2.5, 8.5):
        m.sym_cube("body", 4.6, 15.8, zs, 2.0, 1.8, 3.4, role="body", tag="scute", inflate=-0.14)

    # Thick armored spinosaurid-amphibian neck + dorsal neck crest!
    m.cube("neck", (-5.0, 8.0, -20.2), (10.0, 8.0, 9.2), role="body")
    m.cube("neck", (-0.8, 15.4, -19.2), (1.6, 4.6, 7.6), role="body", tag="sail", inflate=-0.20)

    # Fierce deep elongated Spinosaurid-Crocodilian apex skull + nasal crest + interlocking fangs!
    m.cube("head", (-5.0, 8.6, -27.8), (10.0, 6.8, 9.8), role="body", tag="eye_head")
    m.sym_cube("head", 4.2, 14.8, -26.2, 1.6, 1.8, 4.2, role="body", tag="scute")
    m.cube("head", (-3.4, 9.0, -40.8), (6.8, 5.0, 13.8), role="body")
    m.cube("head", (-3.8, 9.0, -43.4), (7.6, 4.4, 3.4), role="body")                # terminal predator rosette!
    m.cube("head", (-0.8, 13.6, -34.2), (1.6, 3.0, 7.6), role="body", tag="sail", inflate=-0.18)
    for zt, xw in ((-42.2, 3.2), (-38.6, 3.1), (-35.0, 3.1), (-31.4, 3.2), (-27.8, 3.8)):
        m.sym_cube("head", xw, 7.6, zt, 1.1, 2.0, 1.1, role="tooth", inflate=-0.26)
    m.cube("jaw", (-3.3, 7.0, -42.2), (6.6, 2.4, 23.0), role="belly")

    # Massive tall-sailed swimming tail!
    for bn, z0, length, w, h, fh in (
        ("tail_1", 10.2, 13.8, 10.4, 8.4, 8.2),
        ("tail_2", 22.2, 14.8,  7.4, 6.6, 7.0),
        ("tail_3", 35.2, 15.8,  4.8, 5.0, 5.8),
        ("tail_4", 49.2, 16.4,  2.8, 3.4, 5.0),
    ):
        m.cube(bn, (-w * 0.5, 11.3 - h * 0.48, z0), (w, h, length), role="body")
        m.cube(bn, (-0.8, 11.3 + h * 0.36, z0 + 0.6), (1.6, fh, length - 1.2), role="body", tag="sail", inflate=-0.20)

    add_sprawling_amphib_legs(m, 6.0, 11.0, 9.3, 3.3, -8.5, 6.0, 11.0, 9.3, 3.3, 8.5, u_thick=4.0, s_thick=3.4, foot_w=4.4)
    m.pack_uvs()

    male = Palette(
        dorsal=hex_rgb("#34241c"), primary=hex_rgb("#5e3e2c"), secondary=hex_rgb("#f0b844"),
        belly=hex_rgb("#d8ccb4"), dark=hex_rgb("#18100c"), horn=hex_rgb("#f0e8d4"),
        accent=hex_rgb("#d44622"), eye_iris=hex_rgb("#f5a81c"), pattern="amphib_hybrid", seed=8601,
    )
    female = Palette(
        dorsal=hex_rgb("#402e24"), primary=hex_rgb("#6e4c38"), secondary=hex_rgb("#e6c05e"),
        belly=hex_rgb("#e0d6c0"), dark=hex_rgb("#201612"), horn=hex_rgb("#f2ecda"),
        accent=hex_rgb("#c65432"), eye_iris=hex_rgb("#f2b22e"), pattern="amphib_hybrid", seed=8602,
    )
    juvenile = Palette(
        dorsal=hex_rgb("#503c30"), primary=hex_rgb("#825e48"), secondary=hex_rgb("#eed078"),
        belly=hex_rgb("#eae2ce"), dark=hex_rgb("#2a1e18"), horn=hex_rgb("#f5f0e2"),
        accent=hex_rgb("#dc6a44"), eye_iris=hex_rgb("#f5bc40"), pattern="amphib_hybrid", seed=8603,
    )
    abyssal = Palette(
        dorsal=hex_rgb("#18141a"), primary=hex_rgb("#2e2432"), secondary=hex_rgb("#ff7840"),
        belly=hex_rgb("#786a74"), dark=hex_rgb("#0a080c"), horn=hex_rgb("#f2e4d4"),
        accent=hex_rgb("#e01c28"), eye_iris=hex_rgb("#ff4420"), pattern="amphib_hybrid", seed=8604,
    )
    return m, {
        "male": male, "female": female,
        "male_sleeping": Palette(**{**male.__dict__, "is_sleeping": True}),
        "female_sleeping": Palette(**{**female.__dict__, "is_sleeping": True}),
        "juvenile": juvenile, "skeleton": make_skeleton_palette(8605), "abyssal_crimson": abyssal,
    }


# ---------------------------------------------------------------------------
# Entry Point
# ---------------------------------------------------------------------------

BUILDERS: List[Tuple[str, Callable[[], Tuple[ModelBuilder, Dict[str, Palette]]]]] = [
    ("ostafrikasaurus", build_ostafrikasaurus),
    ("priotrodon", build_priotrodon),
    ("yudon", build_yudon),
    ("compsognathus", build_compsognathus),
    ("ichthyosaurus", build_ichthyosaurus),
    ("archelon", build_archelon),
    ("alligator_gar", build_alligator_gar),
    ("arowana", build_arowana),
    ("goliath_tigerfish", build_goliath_tigerfish),
    ("redtail_catfish", build_redtail_catfish),
    ("hammerhead_shark", build_hammerhead_shark),
    ("eurypterus", build_eurypterus),
    ("dunkleosaurus", build_dunkleosaurus),
    ("passenger_pigeon", build_passenger_pigeon),
    ("pterodactylus", build_pterodactylus),
    ("dsungaripterus", build_dsungaripterus),
    ("metriaphodon", build_metriaphodon),
    ("suchoripterus", build_suchoripterus),
    ("prionosuchus", build_prionosuchus),
    ("koolasaurus", build_koolasaurus),
    ("ostaposaurus", build_ostaposaurus),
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
