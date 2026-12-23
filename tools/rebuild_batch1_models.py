"""Rebuild Batch 1 (10 priority DinoWorld species) with sculpted Blockbench geometry
and cohesive 7-variant Minecraft pixel-art textures while preserving 100% animation compatibility.

Species in Batch 1:
  1. stellers_sea_cow  (AquaticSwimAI)
  2. great_auk         (SemiAquaticAI)
  3. titanoboa         (CarnivoreLandAI)
  4. arapaima          (AquaticSwimAI)
  5. megatherium       (CenozoicMammalAI)
  6. quagga            (CenozoicMammalAI)
  7. aurochs           (CenozoicMammalAI)
  8. haasts_eagle      (FlyingCreatureAI)
  9. archaeopteryx     (FlyingCreatureAI)
 10. hallucigenia      (AquaticSwimAI)
"""
from __future__ import annotations

import json
import math
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable, Dict, List, Optional, Tuple

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
MANIFEST_PATH = ROOT / "docs/all_127_species_manifest.json"


# ---------------------------------------------------------------------------
# Color & Pixel-Art Shading Helpers (Cohesive Hue-Shifted Ramps, Zero Noise)
# ---------------------------------------------------------------------------

def hex_rgb(h: str) -> Tuple[int, int, int]:
    h = h.lstrip("#")
    return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16))


def lerp_rgb(a: Tuple[int, int, int], b: Tuple[int, int, int], t: float) -> Tuple[int, int, int]:
    t = max(0.0, min(1.0, t))
    return (
        int(round(a[0] + (b[0] - a[0]) * t)),
        int(round(a[1] + (b[1] - a[1]) * t)),
        int(round(a[2] + (b[2] - a[2]) * t)),
    )


def shade_rgb(c: Tuple[int, int, int], factor: float) -> Tuple[int, int, int]:
    # Subtle warm highlight / cool shadow hue shift (classic Minecraft pixel-art technique)
    r, g, b = c
    if factor >= 1.0:
        t = factor - 1.0
        r = min(255, int(round(r * (1.0 + t * 1.05) + 6 * t)))
        g = min(255, int(round(g * (1.0 + t * 1.00) + 4 * t)))
        b = min(255, int(round(b * (1.0 + t * 0.90))))
    else:
        r = max(0, int(round(r * (factor * 0.96))))
        g = max(0, int(round(g * (factor * 0.98))))
        b = max(0, int(round(b * min(1.0, factor * 1.04 + 0.02))))
    return (r, g, b)


def hash2d(x: int, y: int, seed: int = 0) -> float:
    n = (x * 374761393 + y * 668265263 + seed * 1442695041) & 0xFFFFFFFF
    n = ((n ^ (n >> 13)) * 1274126177) & 0xFFFFFFFF
    return ((n ^ (n >> 16)) & 0xFFFF) / 65535.0


def smooth_noise(x: float, y: float, seed: int = 0) -> float:
    ix, iy = math.floor(x), math.floor(y)
    fx, fy = x - ix, y - iy
    ux = fx * fx * (3 - 2 * fx)
    uy = fy * fy * (3 - 2 * fy)
    a = hash2d(ix, iy, seed)
    b = hash2d(ix + 1, iy, seed)
    c = hash2d(ix, iy + 1, seed)
    d = hash2d(ix + 1, iy + 1, seed)
    return (a * (1 - ux) + b * ux) * (1 - uy) + (c * (1 - ux) + d * ux) * uy


# ---------------------------------------------------------------------------
# Bedrock Model Builder with Automatic Non-Overlapping Box-UV Packing
# ---------------------------------------------------------------------------

@dataclass
class CubeSpec:
    origin: Tuple[float, float, float]
    size: Tuple[float, float, float]
    role: str = "body"
    inflate: float = 0.0
    pivot: Optional[Tuple[float, float, float]] = None
    rotation: Optional[Tuple[float, float, float]] = None
    mirror: bool = False
    tag: str = ""
    # Assigned during UV packing:
    uv: Tuple[int, int] = (0, 0)
    uv_w: int = 0
    uv_h: int = 0


@dataclass
class BoneSpec:
    name: str
    parent: Optional[str]
    pivot: Tuple[float, float, float]
    rotation: Optional[Tuple[float, float, float]] = None
    cubes: List[CubeSpec] = field(default_factory=list)


class ModelBuilder:
    def __init__(self, species_id: str, tex_w: int = 256, tex_h: int = 256, visible_w: float = 4.0, visible_h: float = 3.0):
        self.species_id = species_id
        self.tex_w = tex_w
        self.tex_h = tex_h
        self.visible_w = visible_w
        self.visible_h = visible_h
        self.bones: List[BoneSpec] = []
        self._by_name: Dict[str, BoneSpec] = {}

    def bone(
        self,
        name: str,
        parent: Optional[str],
        pivot: Tuple[float, float, float],
        rotation: Optional[Tuple[float, float, float]] = None,
    ) -> BoneSpec:
        b = BoneSpec(name=name, parent=parent, pivot=tuple(round(x, 4) for x in pivot),
                     rotation=tuple(round(x, 2) for x in rotation) if rotation else None)
        self.bones.append(b)
        self._by_name[name] = b
        return b

    def cube(
        self,
        bone_name: str,
        origin: Tuple[float, float, float],
        size: Tuple[float, float, float],
        role: str = "body",
        inflate: float = 0.0,
        pivot: Optional[Tuple[float, float, float]] = None,
        rotation: Optional[Tuple[float, float, float]] = None,
        mirror: bool = False,
        tag: str = "",
    ) -> CubeSpec:
        # Ensure every box-UV dimension >= 1.0 so Bedrock never creates 0px degenerate faces.
        sx, sy, sz = size
        assert sx >= 1.0 and sy >= 1.0 and sz >= 1.0, f"{self.species_id}/{bone_name}: size {size} < 1.0 (use inflate < 0 for thin details!)"
        c = CubeSpec(
            origin=tuple(round(x, 3) for x in origin),
            size=tuple(round(x, 3) for x in size),
            role=role,
            inflate=round(inflate, 3),
            pivot=tuple(round(x, 3) for x in pivot) if pivot else None,
            rotation=tuple(round(x, 2) for x in rotation) if rotation else None,
            mirror=mirror,
            tag=tag,
        )
        self._by_name[bone_name].cubes.append(c)
        return c

    def sym_cube(
        self,
        bone_name: str,
        x_center: float,
        y0: float,
        z0: float,
        sx: float,
        sy: float,
        sz: float,
        role: str = "body",
        inflate: float = 0.0,
        rotation: Optional[Tuple[float, float, float]] = None,
        tag: str = "",
    ):
        """Add symmetric left (-X) and right (+X) cubes around X=0 on the same bone."""
        # Right (+X)
        ox_r = x_center - sx * 0.5
        piv_r = (x_center, y0 + sy * 0.5, z0 + sz * 0.5) if rotation else None
        self.cube(bone_name, (ox_r, y0, z0), (sx, sy, sz), role=role, inflate=inflate,
                  pivot=piv_r, rotation=rotation, mirror=False, tag=f"{tag}_r" if tag else "")
        # Left (-X)
        ox_l = -x_center - sx * 0.5
        rot_l = (rotation[0], -rotation[1], -rotation[2]) if rotation else None
        piv_l = (-x_center, y0 + sy * 0.5, z0 + sz * 0.5) if rot_l else None
        self.cube(bone_name, (ox_l, y0, z0), (sx, sy, sz), role=role, inflate=inflate,
                  pivot=piv_l, rotation=rot_l, mirror=True, tag=f"{tag}_l" if tag else "")

    def pack_uvs(self):
        all_cubes: List[CubeSpec] = [c for b in self.bones for c in b.cubes]
        for c in all_cubes:
            dx = max(1, int(math.floor(c.size[0])))
            dy = max(1, int(math.floor(c.size[1])))
            dz = max(1, int(math.floor(c.size[2])))
            c.uv_w = 2 * dz + 2 * dx
            c.uv_h = dz + dy

        # Sort tallest first for tight shelf bin packing
        ordered = sorted(all_cubes, key=lambda c: (-c.uv_h, -c.uv_w))
        pad = 1
        x, y, row_h = 1, 1, 0
        for c in ordered:
            if x + c.uv_w + pad > self.tex_w:
                x = 1
                y += row_h + pad
                row_h = 0
            if y + c.uv_h + pad > self.tex_h:
                raise RuntimeError(
                    f"{self.species_id}: UV packing overflowed {self.tex_w}x{self.tex_h} at y={y}, cube={c.uv_w}x{c.uv_h}"
                )
            c.uv = (x, y)
            x += c.uv_w + pad
            row_h = max(row_h, c.uv_h)

    def to_geo_dict(self) -> dict:
        bones_out = []
        for b in self.bones:
            bd: dict = {"name": b.name}
            if b.parent is not None:
                bd["parent"] = b.parent
            bd["pivot"] = list(b.pivot)
            if b.rotation and any(abs(v) > 1e-4 for v in b.rotation):
                bd["rotation"] = list(b.rotation)
            if b.cubes:
                cubes_out = []
                for c in b.cubes:
                    cd: dict = {
                        "origin": list(c.origin),
                        "size": list(c.size),
                        "uv": [c.uv[0], c.uv[1]],
                    }
                    if abs(c.inflate) > 1e-4:
                        cd["inflate"] = c.inflate
                    if c.pivot is not None and c.rotation is not None and any(abs(v) > 1e-4 for v in c.rotation):
                        cd["pivot"] = list(c.pivot)
                        cd["rotation"] = list(c.rotation)
                    if c.mirror:
                        cd["mirror"] = True
                    cubes_out.append(cd)
                bd["cubes"] = cubes_out
            bones_out.append(bd)

        return {
            "format_version": "1.12.0",
            "minecraft:geometry": [
                {
                    "description": {
                        "identifier": f"geometry.{self.species_id}",
                        "texture_width": self.tex_w,
                        "texture_height": self.tex_h,
                        "visible_bounds_width": self.visible_w,
                        "visible_bounds_height": self.visible_h,
                        "visible_bounds_offset": [0, round(self.visible_h * 0.45, 2), 0],
                    },
                    "bones": bones_out,
                }
            ],
        }


# ---------------------------------------------------------------------------
# Anatomical Face-Aware Pixel-Art Texture Painter
# ---------------------------------------------------------------------------

@dataclass
class Palette:
    dorsal: Tuple[int, int, int]       # back / top / crown
    primary: Tuple[int, int, int]      # main body flanks
    secondary: Tuple[int, int, int]    # markings / stripes / spots / accents
    belly: Tuple[int, int, int]        # underside / chest / countershading
    dark: Tuple[int, int, int]         # hooves / claws / dark tips / outline
    horn: Tuple[int, int, int]         # horns / tusks / ivory / spines / beak tip
    accent: Tuple[int, int, int]       # nose / comb / fins / plumage highlight / crimson edge
    eye_iris: Tuple[int, int, int]     # iris color
    eye_pupil: Tuple[int, int, int] = (14, 14, 18)
    pattern: str = "fur"               # fur | scales | feathers | hide | boa | quagga | auk | arapaima | aurochs | hallu
    is_sleeping: bool = False
    is_skeleton: bool = False
    seed: int = 11


def make_skeleton_palette(seed: int = 99) -> Palette:
    return Palette(
        dorsal=hex_rgb("#e5dcc6"),
        primary=hex_rgb("#d4c8ae"),
        secondary=hex_rgb("#7e7361"),
        belly=hex_rgb("#b8ab92"),
        dark=hex_rgb("#484036"),
        horn=hex_rgb("#efe8d6"),
        accent=hex_rgb("#9e917b"),
        eye_iris=hex_rgb("#26221d"),
        eye_pupil=hex_rgb("#171411"),
        pattern="skeleton",
        is_skeleton=True,
        seed=seed,
    )


def paint_texture(builder: ModelBuilder, pal: Palette) -> Image.Image:
    arr = np.zeros((builder.tex_h, builder.tex_w, 4), dtype=np.uint8)

    def paint_face(
        x0: int, y0: int, w: int, h: int, face: str, c: CubeSpec, bone_name: str
    ):
        if w <= 0 or h <= 0:
            return
        role = c.role
        tag = c.tag

        # Determine base color & pattern by role
        for ly in range(h):
            vf = (ly + 0.5) / max(1, h)  # 0 top -> 1 bottom
            for lx in range(w):
                uf = (lx + 0.5) / max(1, w)  # 0 left -> 1 right
                # Organic low-frequency variation (NO high-freq checkerboard!)
                n1 = smooth_noise((lx + c.uv[0]) * 0.28, (ly + c.uv[1]) * 0.28, pal.seed)
                n2 = smooth_noise((lx + c.uv[0]) * 0.55, (ly + c.uv[1]) * 0.18, pal.seed + 7)
                micro = (hash2d(lx + c.uv[0], ly + c.uv[1], pal.seed + 31) - 0.5) * 0.08

                # Role-based coloring
                if pal.is_skeleton:
                    base = pal.dorsal if face == "up" else (pal.belly if face == "down" else pal.primary)
                    if role in ("eye", "mouth", "nostril"):
                        col = pal.dark
                    elif role in ("horn", "claw", "beak", "tooth", "spine", "hoof"):
                        col = shade_rgb(pal.horn, 0.92 + 0.14 * (1 - vf))
                    elif role in ("body", "chest", "torso", "rib"):
                        # Subtle skeletal rib striping on side faces
                        if face in ("east", "west") and (lx % 2 == 0) and 0.18 < vf < 0.85:
                            col = lerp_rgb(base, pal.secondary, 0.55)
                        else:
                            col = shade_rgb(base, 0.90 + 0.16 * n1)
                    else:
                        col = shade_rgb(base, 0.88 + 0.18 * n1 + micro)
                elif role == "eye":
                    if pal.is_sleeping:
                        col = pal.dorsal if vf < 0.45 or vf > 0.68 else shade_rgb(pal.dark, 0.85)
                    else:
                        # Crisp pixel-art eye: pupil + iris + subtle glint
                        if w >= 2 and h >= 2:
                            if lx == 0 and ly == 0:
                                col = lerp_rgb(pal.eye_iris, (255, 255, 255), 0.72)
                            elif (lx == w // 2 or lx == w - 1) and ly == h // 2:
                                col = pal.eye_pupil
                            else:
                                col = pal.eye_iris
                        else:
                            col = pal.eye_iris if (lx + ly) % 2 == 0 else pal.eye_pupil
                elif role == "mouth":
                    col = shade_rgb(pal.dark, 0.75 + 0.25 * n1)
                elif role == "tongue":
                    col = shade_rgb(pal.accent, 0.95 + 0.15 * (1 - vf))
                elif role == "tooth":
                    col = shade_rgb((240, 234, 218), 0.92 + 0.12 * (1 - vf))
                elif role == "claw":
                    # Dark base fading to ivory/bone tip or dark raptor talon
                    t_tip = vf if face not in ("up", "down") else uf
                    col = lerp_rgb(pal.dark, pal.horn, 0.55 * t_tip)
                    col = shade_rgb(col, 0.90 + 0.16 * n1)
                elif role == "talon":
                    col = shade_rgb(pal.dark, 0.82 + 0.22 * (1 - vf))
                elif role == "hoof":
                    col = shade_rgb(pal.dark, 0.84 + 0.18 * (1 - vf) + micro)
                elif role == "horn":
                    # Ivory/warm bone base transitioning smoothly to dark tip
                    col = lerp_rgb(pal.horn, pal.dark, 0.65 * (1 - vf) if "tip" in tag else 0.15 * (1 - vf))
                    # Subtle horizontal horn rings
                    ring = 0.94 if (ly % 2 == 0) else 1.04
                    col = shade_rgb(col, ring * (0.94 + 0.10 * n1))
                elif role == "beak":
                    col = shade_rgb(pal.dark, 0.90 + 0.16 * (1 - vf) + micro)
                    if pal.pattern == "auk" and face in ("east", "west") and (lx % 3 == 1) and 0.15 < vf < 0.85:
                        # Iconic white vertical grooves on Great Auk razor-beak!
                        col = lerp_rgb(col, pal.belly, 0.82)
                    elif "cere" in tag:
                        col = shade_rgb(pal.accent, 0.96 + 0.12 * (1 - vf))
                elif role == "beak_gold":
                    col = lerp_rgb(pal.accent, pal.dark, 0.45 * uf)
                    col = shade_rgb(col, 0.92 + 0.14 * (1 - vf))
                elif role == "belly":
                    col = shade_rgb(pal.belly, 0.92 + 0.12 * n1 + micro)
                elif role == "dark":
                    col = shade_rgb(pal.dark, 0.88 + 0.18 * n2 + micro)
                elif role == "accent":
                    col = shade_rgb(pal.accent, 0.90 + 0.16 * n1 + micro)
                elif role == "mane":
                    if pal.pattern == "quagga":
                        # Alternating dark-espresso and cream zebra mane stripes
                        stripe = (lx // 2) % 2 == 0
                        base_m = pal.dark if stripe else pal.belly
                        col = shade_rgb(base_m, 0.92 + 0.14 * n2)
                    else:
                        col = shade_rgb(lerp_rgb(pal.dorsal, pal.dark, 0.35), 0.90 + 0.18 * n2)
                elif role == "spine":
                    # Hallucigenia pearlescent ivory spine with darker warm base
                    t_base = max(0.0, min(1.0, vf))
                    col = lerp_rgb(pal.horn, pal.accent, 0.55 * t_base)
                    col = shade_rgb(col, 0.94 + 0.14 * (1 - abs(uf - 0.5)))
                elif role == "fin":
                    # Fin rays: subtle parallel streaks + darker trailing edge
                    ray = 0.92 if ((lx + ly) % 2 == 0) else 1.06
                    base_f = lerp_rgb(pal.primary, pal.accent, 0.55 if "crimson" in tag else 0.25)
                    if vf > 0.72 or uf > 0.78:
                        base_f = lerp_rgb(base_f, pal.secondary, 0.45)
                    col = shade_rgb(base_f, ray * (0.92 + 0.10 * n1))
                elif role == "wing_feather":
                    # Layered bird feather barbs + barred tips
                    if pal.pattern == "archaeopteryx":
                        # Clean iridescent slate-teal + crisp cream bar + dark tip
                        if vf > 0.78:
                            base_w = pal.dark
                        elif 0.48 < vf < 0.64:
                            base_w = pal.belly
                        elif "covert" in tag:
                            base_w = pal.secondary
                        else:
                            base_w = pal.primary
                        barb = 0.94 if (lx % 2 == 0) else 1.05
                        col = shade_rgb(base_w, barb * (0.94 + 0.10 * n1))
                    else:
                        # Haast's Eagle dark chocolate feathers with warm barred bands & golden-brown covert shafts
                        band = (ly % 4 == 1) and (face in ("up", "down", "east", "west"))
                        base_w = lerp_rgb(pal.dorsal, pal.secondary, 0.55 if "covert" in tag else 0.25)
                        if band and "primary" in tag:
                            base_w = lerp_rgb(base_w, pal.belly, 0.32)
                        elif "tip" in tag:
                            base_w = pal.dark
                        barb = 0.94 if (lx % 2 == 0) else 1.05
                        col = shade_rgb(base_w, barb * (0.92 + 0.12 * n1))
                elif role == "tail_feather":
                    if "band" in tag or (0.68 < vf < 0.84):
                        base_t = lerp_rgb(pal.belly, pal.accent, 0.35)
                    elif vf >= 0.84:
                        base_t = pal.dark
                    else:
                        base_t = pal.dorsal
                    barb = 0.95 if (lx % 2 == 0) else 1.04
                    col = shade_rgb(base_t, barb * (0.94 + 0.10 * n1))
                else:
                    # Main anatomical body / head / neck / leg / tail patterns!
                    col = _shade_body_pixel(pal, face, c, bone_name, lx, ly, w, h, uf, vf, n1, n2, micro)

                # Directional face lighting baked gently (top slightly brighter, underside shaded)
                if face == "up":
                    col = shade_rgb(col, 1.06)
                elif face == "down":
                    col = shade_rgb(col, 0.84)
                elif face in ("north", "south"):
                    col = shade_rgb(col, 0.96)

                # Paint crisp eyes directly onto head side faces when tagged "eye_head"
                if "eye_head" in tag and face in ("east", "west") and not pal.is_skeleton:
                    ex = max(0, min(w - 1, int(round(w * (0.32 if face == "west" else 0.68)))))
                    ey = max(0, min(h - 1, int(round(h * 0.42))))
                    if lx == ex and ly == ey:
                        col = shade_rgb(pal.dark, 0.8) if pal.is_sleeping else pal.eye_iris
                    elif lx == ex and ly == max(0, ey - 1) and h >= 4 and not pal.is_sleeping:
                        col = shade_rgb(pal.dorsal, 0.82)  # brow shadow
                    elif abs(lx - ex) == 1 and ly == ey and w >= 5:
                        if pal.is_sleeping:
                            col = shade_rgb(pal.dark, 0.85)
                        elif (lx > ex if face == "west" else lx < ex):
                            col = pal.eye_pupil

                arr[y0 + ly, x0 + lx] = (col[0], col[1], col[2], 255)

    for b in builder.bones:
        for c in b.cubes:
            u, v = c.uv
            dx = max(1, int(math.floor(c.size[0])))
            dy = max(1, int(math.floor(c.size[1])))
            dz = max(1, int(math.floor(c.size[2])))
            # Standard Minecraft/Bedrock box UV face layout:
            paint_face(u + dz,          v,      dx, dz, "up",    c, b.name)
            paint_face(u + dz + dx,     v,      dx, dz, "down",  c, b.name)
            paint_face(u,               v + dz, dz, dy, "west",  c, b.name)
            paint_face(u + dz,          v + dz, dx, dy, "north", c, b.name)
            paint_face(u + dz + dx,     v + dz, dz, dy, "east",  c, b.name)
            paint_face(u + 2*dz + dx,   v + dz, dx, dy, "south", c, b.name)

    return Image.fromarray(arr, mode="RGBA")


def _shade_body_pixel(
    pal: Palette, face: str, c: CubeSpec, bone_name: str,
    lx: int, ly: int, w: int, h: int, uf: float, vf: float,
    n1: float, n2: float, micro: float,
) -> Tuple[int, int, int]:
    pat = pal.pattern
    tag = c.tag

    if pat == "sea_cow":
        # Weathered charcoal-brown sirenian hide with soft organic pale mottling & subtle skin creases
        if face == "up":
            base = lerp_rgb(pal.dorsal, pal.primary, 0.35 * n1)
        elif face == "down":
            base = lerp_rgb(pal.belly, pal.primary, 0.35 * n1)
        else:
            t_v = max(0.0, min(1.0, (vf - 0.15) / 0.85))
            base = lerp_rgb(pal.dorsal, pal.primary, t_v * 0.7)
            if vf > 0.72:
                base = lerp_rgb(base, pal.belly, (vf - 0.72) / 0.28 * 0.75)
        # Soft weathered barnacle/scar patches (low frequency smooth blobs, NOT grid!)
        if n1 > 0.76 and face != "down":
            base = lerp_rgb(base, pal.secondary, (n1 - 0.76) * 2.4)
        # Gentle transverse blubber fold creases
        if face in ("east", "west", "up") and w >= 6 and (lx % 5 == 0) and n2 > 0.45:
            base = shade_rgb(base, 0.90)
        return shade_rgb(base, 0.94 + 0.12 * n2 + micro)

    if pat == "auk":
        # Crisp glossy seabird black back/head, snow-white chest & belly, iconic white oval eye patch
        if "white" in tag or c.role == "chest_white":
            base = pal.belly
        elif face == "north" and bone_name in ("body", "neck"):
            base = pal.belly if vf > 0.15 else pal.dorsal
        elif face == "down":
            base = pal.belly
        elif face in ("east", "west") and bone_name == "body":
            # Smooth curve between black back and white front belly
            front_bias = (1.0 - uf) if face == "west" else uf
            if front_bias > 0.45 + 0.12 * (1 - vf):
                base = pal.belly
            else:
                base = lerp_rgb(pal.dorsal, pal.primary, 0.4 * n1)
        elif "eye_patch" in tag:
            base = pal.belly
        else:
            base = lerp_rgb(pal.dorsal, pal.primary, 0.35 * n1)
        return shade_rgb(base, 0.95 + 0.10 * n2 + micro)

    if pat == "boa":
        # Giant jungle boa: olive-bronze with bold dark-rimmed oval dorsal saddles & banded cream belly
        if face == "down" or "belly" in tag:
            band = 0.92 if (ly % 2 == 0) else 1.05
            return shade_rgb(pal.belly, band * (0.95 + 0.08 * n1))
        if face == "up" or "dorsal" in tag:
            # Diamond/oval saddle blotches along the spine
            dx_c = abs(uf - 0.5) * 2.0
            dy_c = abs(((ly % 6) + 0.5) / 3.0 - 1.0)
            dist = (dx_c * dx_c + dy_c * dy_c) ** 0.5
            if dist < 0.52:
                base = pal.secondary
            elif dist < 0.72:
                base = pal.dark
            else:
                base = pal.dorsal
            return shade_rgb(base, 0.94 + 0.12 * n1 + micro)
        # Flank: warm ochre-olive with side ocelli
        base = lerp_rgb(pal.dorsal, pal.primary, vf * 0.75)
        if vf > 0.75:
            base = lerp_rgb(base, pal.belly, (vf - 0.75) / 0.25 * 0.85)
        elif 0.28 < vf < 0.65 and ((lx + 2) % 5 in (1, 2)):
            base = lerp_rgb(base, pal.dark, 0.45)
        return shade_rgb(base, 0.94 + 0.12 * n2 + micro)

    if pat == "arapaima":
        # Iconic Amazon Arapaima: metallic olive-emerald forebody -> glowing crimson-edged scales toward rear!
        rear_factor = 0.0
        if bone_name == "tail_1":
            rear_factor = 0.35
        elif bone_name == "tail_2":
            rear_factor = 0.68
        elif bone_name in ("tail_3", "tail_4"):
            rear_factor = 0.92
        elif bone_name == "body":
            rear_factor = 0.12
        if face == "down":
            return shade_rgb(pal.belly, 0.94 + 0.10 * n1)
        if face == "up":
            base = lerp_rgb(pal.dorsal, pal.primary, 0.35 * n1)
        else:
            base = lerp_rgb(pal.dorsal, pal.primary, min(1.0, vf * 0.85))
            if vf > 0.76:
                base = lerp_rgb(base, pal.belly, (vf - 0.76) / 0.24 * 0.8)
            # Large overlapping mosaic fish scale edges!
            sx_cell = (lx + (ly // 2)) % 3
            sy_cell = ly % 2
            if rear_factor > 0.2 and sx_cell == 0 and sy_cell == 0 and 0.18 < vf < 0.82:
                base = lerp_rgb(base, pal.accent, min(0.92, rear_factor * 0.95))
            elif sx_cell == 2 and sy_cell == 1:
                base = shade_rgb(base, 0.88)
        return shade_rgb(base, 0.94 + 0.12 * n1 + micro)

    if pat == "sloth":
        # Megatherium shaggy layered fur streaks + pale chest + dark sloth face mask
        if "mask" in tag:
            base = pal.dark
        elif "muzzle" in tag:
            base = lerp_rgb(pal.belly, pal.secondary, 0.45)
        elif face == "down":
            base = pal.belly
        else:
            t_v = vf
            base = lerp_rgb(pal.dorsal, pal.primary, min(1.0, t_v * 0.85))
            if bone_name in ("chest", "body") and vf > 0.68:
                base = lerp_rgb(base, pal.belly, (vf - 0.68) / 0.32 * 0.55)
            # Long vertical shaggy fur strands (coherent vertical streaks, NOT dots!)
            strand = smooth_noise((lx + c.uv[0]) * 0.9, (ly + c.uv[1]) * 0.18, pal.seed + 3)
            if strand > 0.62:
                base = lerp_rgb(base, pal.secondary, 0.38)
            elif strand < 0.32:
                base = shade_rgb(base, 0.88)
        return shade_rgb(base, 0.94 + 0.10 * n1 + micro)

    if pat == "quagga":
        # Authentic Quagga: crisp espresso & cream zebra stripes on head/neck/chest -> fading into warm chestnut hindquarters!
        in_front = bone_name in ("head", "jaw", "neck", "chest")
        if "muzzle" in tag:
            return shade_rgb(lerp_rgb(pal.dark, pal.primary, 0.35), 0.95 + 0.08 * n1)
        if bone_name in ("front_leg_right", "front_leg_left", "front_lower_right", "front_lower_left",
                         "hind_leg_right", "hind_leg_left", "hind_shin_right", "hind_shin_left",
                         "front_foot_right", "front_foot_left", "hind_foot_right", "hind_foot_left"):
            # Iconic pale cream lower legs fading softly from chestnut upper thigh/shoulder
            if "lower" in bone_name or "shin" in bone_name or "foot" in bone_name:
                base = pal.belly
            else:
                base = lerp_rgb(pal.primary, pal.belly, min(1.0, vf * 1.1))
            return shade_rgb(base, 0.94 + 0.10 * n1 + micro)
        if face == "down":
            return shade_rgb(pal.belly, 0.92 + 0.10 * n1)
        if in_front and face in ("east", "west", "up"):
            # Bold vertical zebra stripes on head/neck/chest, smoothly softening toward rear of chest
            stripe_strength = 1.0 if bone_name in ("head", "neck") else max(0.30, (1.0 - uf * 0.70) if face == "west" else (0.30 + uf * 0.70))
            wave = math.sin((lx * 0.78 + ly * 0.12) * 1.15)
            if wave > 0.08:
                base = lerp_rgb(pal.primary, pal.dark, 0.96 * stripe_strength)
            else:
                base = lerp_rgb(pal.primary, pal.belly, 0.95 * stripe_strength)
            return shade_rgb(base, 0.96 + 0.06 * n2 + micro)
        # Body hindquarters: warm chestnut bay with subtle dorsal eel-stripe and pale belly
        base = lerp_rgb(pal.dorsal, pal.primary, min(1.0, vf * 0.8))
        if face == "up" and abs(uf - 0.5) < 0.16:
            base = pal.dark  # dorsal equine stripe
        elif vf > 0.72:
            base = lerp_rgb(base, pal.belly, (vf - 0.72) / 0.28 * 0.75)
        return shade_rgb(base, 0.94 + 0.10 * n1 + micro)

    if pat == "aurochs":
        # Rich readable dark-mahogany wild bull with pale golden-cream dorsal stripe & muzzle ring!
        if "muzzle" in tag:
            base = pal.belly if vf > 0.35 else pal.secondary
            return shade_rgb(base, 0.94 + 0.10 * n1)
        if "nose" in tag:
            return shade_rgb(pal.accent, 0.92 + 0.12 * n1)
        if face == "up" and bone_name in ("body", "chest", "neck"):
            # Iconic pale dorsal eel-stripe along the spine of real Aurochs bulls!
            if abs(uf - 0.5) < 0.18:
                return shade_rgb(pal.belly, 0.96 + 0.08 * n1)
            base = lerp_rgb(pal.dorsal, pal.primary, 0.45 * n1)
        elif face == "down":
            base = lerp_rgb(pal.primary, pal.secondary, 0.3)
        else:
            # Readable warm dark-mahogany shading (NOT flat pitch black!)
            base = lerp_rgb(pal.dorsal, pal.primary, 0.55 * vf + 0.25 * n2)
            if bone_name in ("chest", "neck") and n2 > 0.58:
                base = lerp_rgb(base, pal.secondary, 0.30)  # shaggy neck/shoulder highlight
            if vf > 0.78:
                base = lerp_rgb(base, pal.secondary, 0.35)
        return shade_rgb(base, 0.94 + 0.14 * n2 + micro)

    if pat == "eagle":
        # Haast's Eagle: deep espresso-brown back/wings, golden-buff nape ruff, pale streaked breast, yellow scaly legs
        if "leg_scale" in tag:
            # Golden-yellow scaled raptor shins
            sc = 0.92 if (ly % 2 == 0) else 1.06
            return shade_rgb(pal.accent, sc * (0.95 + 0.08 * n1))
        if "ruff" in tag or bone_name == "neck":
            streak = 0.92 if (lx % 2 == 0) else 1.06
            base = lerp_rgb(pal.secondary, pal.dorsal, 0.45 * vf)
            return shade_rgb(base, streak * (0.94 + 0.10 * n1))
        if "breast" in tag or (bone_name == "body" and face == "north"):
            # Creamy pale breast with bold dark raptor tear-streaks
            if (lx % 3 == 1) and (ly % 2 == 0):
                base = pal.primary
            else:
                base = pal.belly
            return shade_rgb(base, 0.94 + 0.10 * n1)
        base = lerp_rgb(pal.dorsal, pal.primary, 0.5 * vf + 0.25 * n1)
        if face == "down":
            base = pal.belly
        return shade_rgb(base, 0.94 + 0.12 * n2 + micro)

    if pat == "archaeopteryx":
        # Cohesive slate-black/teal plumage with warm chestnut head & pale cream underside
        if bone_name in ("head", "neck", "jaw"):
            base = lerp_rgb(pal.secondary, pal.primary, vf * 0.6)
            if face == "down":
                base = pal.belly
            return shade_rgb(base, 0.94 + 0.12 * n1 + micro)
        if face == "down":
            return shade_rgb(pal.belly, 0.95 + 0.08 * n1)
        base = lerp_rgb(pal.dorsal, pal.primary, vf * 0.7)
        if vf > 0.72:
            base = lerp_rgb(base, pal.belly, (vf - 0.72) / 0.28 * 0.75)
        return shade_rgb(base, 0.94 + 0.12 * n2 + micro)

    if pat == "hallu":
        # Luminous Cambrian lobopodian: segmented plum-violet body with soft lavender dorsal sheen & pale peach belly
        if "leg" in bone_name:
            base = lerp_rgb(pal.primary, pal.belly, 0.55 * vf)
            return shade_rgb(base, 0.94 + 0.12 * n1 + micro)
        if face == "down":
            return shade_rgb(pal.belly, 0.94 + 0.10 * n1)
        if face == "up":
            # Soft segmented annulation bands along the back
            ring = 0.92 if (ly % 3 == 0) else 1.06
            base = lerp_rgb(pal.dorsal, pal.secondary, 0.45 * n1)
            return shade_rgb(base, ring * (0.95 + 0.08 * n1))
        base = lerp_rgb(pal.dorsal, pal.primary, vf * 0.75)
        if vf > 0.72:
            base = lerp_rgb(base, pal.belly, (vf - 0.72) / 0.28 * 0.75)
        return shade_rgb(base, 0.95 + 0.10 * n2 + micro)

    # Generic fallback
    base = lerp_rgb(pal.dorsal, pal.primary, vf * 0.7)
    return shade_rgb(base, 0.94 + 0.12 * n1 + micro)


# ---------------------------------------------------------------------------
# 10 Sculpted Batch-1 Species Builders (Exact Bone Names Preserved!)
# ---------------------------------------------------------------------------

def build_stellers_sea_cow() -> Tuple[ModelBuilder, Dict[str, Palette]]:
    """58 sculpted cubes, 256x256. Preserves exact 10 bones & pivots of stellers_sea_cow."""
    m = ModelBuilder("stellers_sea_cow", 256, 256, visible_w=6.0, visible_h=2.5)
    m.bone("root", None, (0, 0, 0))
    m.bone("body", "root", (0, 12, -3))
    m.bone("neck", "body", (0, 12, -17))
    m.bone("head", "neck", (0, 10.5, -23))
    m.bone("jaw", "head", (0, 8, -24))
    m.bone("tail_1", "body", (0, 12, 10))
    m.bone("tail_2", "tail_1", (0, 12, 23))
    m.bone("tail_3", "tail_2", (0, 12, 36))
    m.bone("front_flipper_right", "body", (10, 8, -11))
    m.bone("front_flipper_left", "body", (-10, 8, -11))

    # Plump, hydrodynamically layered sirenian torso (octagonal barrel cross-section!)
    m.cube("body", (-9.5, 4.5, -16), (19, 14, 24), role="body")                # core barrel
    m.cube("body", (-7.5, 17.5, -15), (15, 3, 22), role="body")               # rounded dorsal crown
    m.cube("body", (-5.5, 19.5, -12), (11, 2, 17), role="body")               # upper spine ridge
    m.cube("body", (-8.0, 2.5, -14), (16, 2.5, 21), role="belly")             # rounded belly keel
    m.sym_cube("body", 10.2, 6.0, -13, 2.5, 10.5, 19, role="body")            # rounded lateral flank bulges
    # Shoulder/chest taper toward neck
    m.cube("body", (-8.0, 5.5, -19), (16, 12, 5), role="body")
    m.cube("body", (-6.0, 16.5, -18.5), (12, 2.5, 4.5), role="body")
    # Hip taper toward tail_1
    m.cube("body", (-8.0, 6.0, 7), (16, 11.5, 5), role="body")
    m.cube("body", (-6.0, 16.5, 7), (12, 2.0, 4.5), role="body")
    # Subtle transverse blubber neck-roll collar
    m.cube("body", (-7.5, 6.5, -17.5), (15, 11, 2.5), role="body", inflate=0.25)

    # Thick short sirenian neck
    m.cube("neck", (-6.5, 6.5, -24), (13, 10, 7), role="body")
    m.cube("neck", (-5.0, 15.5, -23.5), (10, 2, 6.5), role="body")
    m.cube("neck", (-5.5, 5.5, -23), (11, 1.5, 6), role="belly")

    # Small characteristic downturned manatee/dugong head with fleshy bristled lip pads!
    m.cube("head", (-4.8, 7.5, -31), (9.6, 7.5, 8.5), role="body", tag="eye_head")
    m.cube("head", (-3.8, 14.0, -30), (7.6, 2, 7.5), role="body")             # rounded cranium
    # Downturned snout bridge
    m.cube("head", (-4.0, 7.0, -36), (8, 5.5, 6), role="body",
           pivot=(0, 9.8, -31), rotation=(18, 0, 0))
    # Fleshy upper bristled lip lobes (iconic sirenian snout!)
    m.sym_cube("head", 2.5, 5.5, -37.2, 3.6, 4.2, 4.2, role="body", rotation=(16, 0, -6))
    m.cube("head", (-2.6, 10.6, -35.8), (5.2, 1.8, 2.2), role="dark",
           pivot=(0, 11.0, -34.5), rotation=(20, 0, 0))                       # twin nostril pad
    # Brow ridges
    m.sym_cube("head", 4.6, 12.2, -29.8, 1.2, 1.5, 3.2, role="body", inflate=-0.1)

    # Lower jaw & chin
    m.cube("jaw", (-3.4, 5.0, -34.5), (6.8, 3.2, 10.5), role="belly",
           pivot=(0, 7.2, -25), rotation=(12, 0, 0))
    m.cube("jaw", (-2.6, 4.4, -33.0), (5.2, 1.4, 8.0), role="belly",
           pivot=(0, 7.0, -25), rotation=(12, 0, 0))

    # Tail 1: thick tapered lumbar segment
    m.cube("tail_1", (-7.0, 6.8, 10), (14, 10.5, 14), role="body")
    m.cube("tail_1", (-5.2, 16.5, 10.5), (10.4, 2, 13), role="body")
    m.cube("tail_1", (-5.5, 5.5, 10.5), (11, 1.8, 13), role="belly")
    m.sym_cube("tail_1", 7.4, 8.2, 11, 1.6, 7.5, 12, role="body")

    # Tail 2: streamlined peduncle
    m.cube("tail_2", (-4.8, 8.0, 23), (9.6, 8.0, 14), role="body")
    m.cube("tail_2", (-3.5, 15.2, 23.5), (7.0, 1.6, 13), role="body")
    m.cube("tail_2", (-3.8, 7.0, 23.5), (7.6, 1.4, 13), role="belly")
    m.sym_cube("tail_2", 5.0, 9.5, 24, 1.4, 5.0, 12, role="body")

    # Tail 3: broad crescent whale-like fluke tail!
    m.cube("tail_3", (-3.0, 9.5, 35.5), (6.0, 4.5, 6.5), role="body")         # fluke hub
    m.cube("tail_3", (-2.0, 10.2, 41.0), (4.0, 2.5, 4.5), role="body")        # central notch bridge
    # Swept crescent fluke blades (layered inner + outer tips on both sides)
    m.sym_cube("tail_3", 6.5, 10.4, 37.5, 8.5, 2.0, 7.5, role="fin", rotation=(0, 22, 0))
    m.sym_cube("tail_3", 13.0, 10.6, 40.5, 8.0, 1.6, 6.0, role="fin", inflate=-0.15, rotation=(0, 32, 0))
    m.sym_cube("tail_3", 18.2, 10.8, 43.2, 5.0, 1.2, 4.0, role="fin", inflate=-0.25, rotation=(0, 40, 0))

    # Front flippers: stout hooked/curved sirenian swimming paddles clearly visible in silhouette
    for side, bn in ((1, "front_flipper_right"), (-1, "front_flipper_left")):
        mir = side < 0
        # Upper flipper shoulder
        ox1 = 9.2 if side > 0 else -14.8
        m.cube(bn, (ox1, 5.4, -14.2), (5.6, 3.8, 6.2), role="body", mirror=mir,
               pivot=(side * 10.0, 8.0, -11.0), rotation=(6, side * 12, side * 14))
        # Mid paddle blade sweeping cleanly out & slightly back
        ox2 = 13.8 if side > 0 else -22.0
        m.cube(bn, (ox2, 4.4, -13.2), (8.2, 2.2, 6.4), role="fin", mirror=mir,
               pivot=(side * 10.0, 8.0, -11.0), rotation=(8, side * 20, side * 18))
        # Distal hooked paddle tip
        ox3 = 20.6 if side > 0 else -25.8
        m.cube(bn, (ox3, 4.0, -11.8), (5.2, 1.8, 4.8), role="fin", inflate=-0.1, mirror=mir,
               pivot=(side * 10.0, 8.0, -11.0), rotation=(10, side * 28, side * 22))

    m.pack_uvs()

    male = Palette(
        dorsal=hex_rgb("#3f3c37"), primary=hex_rgb("#544e46"), secondary=hex_rgb("#7b7669"),
        belly=hex_rgb("#7c7468"), dark=hex_rgb("#262421"), horn=hex_rgb("#9e9684"),
        accent=hex_rgb("#655e54"), eye_iris=hex_rgb("#c89f54"), pattern="sea_cow", seed=101,
    )
    female = Palette(
        dorsal=hex_rgb("#4b453d"), primary=hex_rgb("#635b51"), secondary=hex_rgb("#8c8475"),
        belly=hex_rgb("#8a8173"), dark=hex_rgb("#2d2925"), horn=hex_rgb("#a89f8d"),
        accent=hex_rgb("#72695d"), eye_iris=hex_rgb("#d2ad64"), pattern="sea_cow", seed=102,
    )
    juvenile = Palette(
        dorsal=hex_rgb("#5a534a"), primary=hex_rgb("#736b5f"), secondary=hex_rgb("#9c9382"),
        belly=hex_rgb("#9a9081"), dark=hex_rgb("#35312c"), horn=hex_rgb("#b3a996"),
        accent=hex_rgb("#81776a"), eye_iris=hex_rgb("#dcb972"), pattern="sea_cow", seed=103,
    )
    kelp = Palette(
        dorsal=hex_rgb("#344437"), primary=hex_rgb("#485b4a"), secondary=hex_rgb("#6c8062"),
        belly=hex_rgb("#73826d"), dark=hex_rgb("#212b23"), horn=hex_rgb("#95a385"),
        accent=hex_rgb("#5b6e56"), eye_iris=hex_rgb("#d9b44a"), pattern="sea_cow", seed=104,
    )
    pals = {
        "male": male,
        "female": female,
        "male_sleeping": Palette(**{**male.__dict__, "is_sleeping": True}),
        "female_sleeping": Palette(**{**female.__dict__, "is_sleeping": True}),
        "juvenile": juvenile,
        "skeleton": make_skeleton_palette(105),
        "bering_kelp": kelp,
    }
    return m, pals


def build_great_auk() -> Tuple[ModelBuilder, Dict[str, Palette]]:
    """50 sculpted cubes, 128x128. Preserves exact 12 bones & pivots of great_auk."""
    m = ModelBuilder("great_auk", 128, 128, visible_w=1.8, visible_h=2.0)
    m.bone("root", None, (0, 0, 0))
    m.bone("body", "root", (0, 9.0, 0.0), rotation=(4, 0, 0))
    m.bone("neck", "body", (0, 15.0, -1.0), rotation=(-6, 0, 0))
    m.bone("head", "neck", (0, 18.0, -2.5), rotation=(4, 0, 0))
    m.bone("jaw", "head", (0, 16.5, -3.5))
    m.bone("tail_1", "body", (0, 4.5, 2.5), rotation=(-14, 0, 0))
    m.bone("wing_right", "body", (3.5, 13.0, -0.5), rotation=(6, 0, 10))
    m.bone("wing_left", "body", (-3.5, 13.0, -0.5), rotation=(6, 0, -10))
    m.bone("hind_leg_right", "body", (2.0, 3.5, 0.5))
    m.bone("hind_foot_right", "hind_leg_right", (2.0, 1.0, 0.5))
    m.bone("hind_leg_left", "body", (-2.0, 3.5, 0.5))
    m.bone("hind_foot_left", "hind_leg_left", (-2.0, 1.0, 0.5))

    # Sleek teardrop seabird torso (plump white breast + glossy dark tapered back, smooth rear silhouette)
    m.cube("body", (-3.3, 4.2, -3.0), (6.6, 10.5, 6.0), role="body")            # core torso
    m.cube("body", (-2.6, 4.8, -3.9), (5.2, 8.8, 1.6), role="belly", tag="white")   # curved white breast
    m.cube("body", (-2.0, 6.2, -4.4), (4.0, 6.2, 1.2), role="belly", tag="white")   # front keel curve
    m.cube("body", (-2.9, 4.6, 2.2), (5.8, 9.6, 1.6), role="dark")             # smooth rounded dark back
    m.cube("body", (-2.3, 5.8, 3.3), (4.6, 7.6, 1.0), role="dark", inflate=-0.1)    # sleek dorsal taper
    m.cube("body", (-2.6, 13.8, -2.5), (5.2, 2.0, 5.2), role="dark")           # sloped shoulders
    m.cube("body", (-2.4, 3.0, -2.5), (4.8, 1.8, 4.2), role="belly", tag="white")   # lower front belly
    m.cube("body", (-2.2, 3.2, 1.0), (4.4, 1.6, 2.2), role="dark")             # dark rump underside
    m.sym_cube("body", 3.4, 5.6, -2.2, 1.2, 7.8, 4.6, role="body", inflate=-0.1)    # side plumage contour

    # Sleek tapered seabird neck (dark throat/back, crisp white front bib)
    m.cube("neck", (-2.3, 14.8, -3.2), (4.6, 3.8, 4.4), role="dark")
    m.cube("neck", (-1.8, 15.0, -3.6), (3.6, 2.2, 1.2), role="belly", tag="white")  # upper white bib edge

    # Sculpted Great Auk skull + iconic white oval eye-patch + deep grooved razor-beak!
    m.cube("head", (-2.2, 17.2, -5.2), (4.4, 3.6, 4.8), role="dark", tag="eye_head")
    m.cube("head", (-1.8, 20.2, -4.7), (3.6, 1.2, 3.8), role="dark")           # rounded crown
    # Iconic bright white oval patch directly in front of the eye!
    m.sym_cube("head", 2.15, 18.2, -5.5, 1.0, 1.6, 1.6, role="belly", inflate=-0.24, tag="eye_patch")
    # Deep laterally compressed black razor-beak with white vertical grooves!
    m.cube("head", (-1.0, 17.5, -8.5), (2.0, 2.5, 3.8), role="beak")           # main culmen
    m.cube("head", (-1.0, 17.1, -10.5), (2.0, 1.9, 2.4), role="beak", inflate=-0.18,
           pivot=(0, 18.2, -8.5), rotation=(12, 0, 0))                         # hooked tip
    m.cube("head", (-1.0, 19.3, -7.8), (2.0, 1.0, 2.8), role="beak", inflate=-0.22)  # arched ridge

    # Articulated lower mandible
    m.cube("jaw", (-1.0, 16.5, -9.2), (2.0, 1.3, 5.6), role="beak", inflate=-0.2)

    # Short stiff seabird tail fan
    m.cube("tail_1", (-1.8, 3.8, 2.5), (3.6, 1.4, 3.2), role="dark")
    m.cube("tail_1", (-1.2, 3.5, 5.0), (2.4, 1.0, 2.0), role="dark", inflate=-0.15)

    # Curved flipper-like short wings with layered primary tips
    for side, bn in ((1, "wing_right"), (-1, "wing_left")):
        mir = side < 0
        ox1 = 3.2 if side > 0 else -4.6
        m.cube(bn, (ox1, 8.2, -2.0), (1.4, 5.4, 3.8), role="dark", mirror=mir)
        ox2 = 3.4 if side > 0 else -4.6
        m.cube(bn, (ox2, 5.4, -1.2), (1.2, 3.4, 2.8), role="dark", inflate=-0.1, mirror=mir,
               pivot=(side * 3.8, 8.5, -0.5), rotation=(10, 0, side * -6))
        # White trailing secondary edge (real Great Auk plumage detail!)
        ox3 = 3.3 if side > 0 else -4.4
        m.cube(bn, (ox3, 6.2, 1.2), (1.1, 4.5, 1.1), role="belly", inflate=-0.2, mirror=mir, tag="white")

    # Webbed seabird legs & 3-toe feet grounded cleanly at Y=0
    for side, leg_bn, foot_bn in ((1, "hind_leg_right", "hind_foot_right"), (-1, "hind_leg_left", "hind_foot_left")):
        cx = side * 2.0
        m.cube(leg_bn, (cx - 0.8, 1.0, -0.3), (1.6, 2.8, 1.6), role="dark")
        # Foot ankle + 3 splayed webbed toes
        m.cube(foot_bn, (cx - 1.3, 0.0, -2.5), (2.6, 1.0, 3.6), role="dark", inflate=-0.1)
        m.cube(foot_bn, (cx - 1.5, 0.0, -3.4), (1.0, 1.0, 1.8), role="dark", inflate=-0.22,
               pivot=(cx - 1.0, 0.4, -2.0), rotation=(0, 16, 0))
        m.cube(foot_bn, (cx - 0.5, 0.0, -3.6), (1.0, 1.0, 1.8), role="dark", inflate=-0.22)
        m.cube(foot_bn, (cx + 0.5, 0.0, -3.4), (1.0, 1.0, 1.8), role="dark", inflate=-0.22,
               pivot=(cx + 1.0, 0.4, -2.0), rotation=(0, -16, 0))

    m.pack_uvs()

    male = Palette(
        dorsal=hex_rgb("#1c2026"), primary=hex_rgb("#2c323b"), secondary=hex_rgb("#48515e"),
        belly=hex_rgb("#f0eee6"), dark=hex_rgb("#16181c"), horn=hex_rgb("#dcd8cc"),
        accent=hex_rgb("#5a6370"), eye_iris=hex_rgb("#a86a28"), pattern="auk", seed=201,
    )
    female = Palette(
        dorsal=hex_rgb("#24262b"), primary=hex_rgb("#35383f"), secondary=hex_rgb("#555961"),
        belly=hex_rgb("#ebe6da"), dark=hex_rgb("#1b1c20"), horn=hex_rgb("#d6d0c2"),
        accent=hex_rgb("#656970"), eye_iris=hex_rgb("#b07434"), pattern="auk", seed=202,
    )
    juvenile = Palette(
        dorsal=hex_rgb("#3a3e44"), primary=hex_rgb("#545960"), secondary=hex_rgb("#7a7f86"),
        belly=hex_rgb("#e5e1d7"), dark=hex_rgb("#2a2c30"), horn=hex_rgb("#cfc9bc"),
        accent=hex_rgb("#6c7078"), eye_iris=hex_rgb("#9e6e3c"), pattern="auk", seed=203,
    )
    frost = Palette(
        dorsal=hex_rgb("#243242"), primary=hex_rgb("#384c61"), secondary=hex_rgb("#7ba2c4"),
        belly=hex_rgb("#f2f7fa"), dark=hex_rgb("#19222d"), horn=hex_rgb("#dce8f0"),
        accent=hex_rgb("#8eb8db"), eye_iris=hex_rgb("#69c2e8"), pattern="auk", seed=204,
    )
    pals = {
        "male": male,
        "female": female,
        "male_sleeping": Palette(**{**male.__dict__, "is_sleeping": True}),
        "female_sleeping": Palette(**{**female.__dict__, "is_sleeping": True}),
        "juvenile": juvenile,
        "skeleton": make_skeleton_palette(205),
        "arctic_frost": frost,
    }
    return m, pals


def build_titanoboa() -> Tuple[ModelBuilder, Dict[str, Palette]]:
    """74 sculpted cubes, 256x256. Preserves exact 17 bones & pivots of titanoboa.
    Adds natural subtle sinuous S-curve resting yaw & sculpted triangular boa head + fangs + forked tongue."""
    m = ModelBuilder("titanoboa", 256, 256, visible_w=6.0, visible_h=2.0)
    m.bone("root", None, (0, 0, 0))
    m.bone("body", "root", (0, 4.5, 0), rotation=(0, 16, 0))
    m.bone("neck_1", "body", (0, 4.2, -5), rotation=(-12, -22, 0))
    m.bone("neck_2", "neck_1", (0, 3.8, -14), rotation=(-14, 18, 0))
    m.bone("head", "neck_2", (0, 3.8, -23), rotation=(22, -10, 0))
    m.bone("jaw", "head", (0, 2.2, -24))
    m.bone("tongue", "jaw", (0, 2.0, -24))

    # Dramatic natural S-curve sinusoidal resting coil along the 9 body segments + tail tip!
    seg_defs = [
        ("seg_1", "body",  (0, 4.5,  4), (0, -24, 0), 10.2, 7.8, 10.8),
        ("seg_2", "seg_1", (0, 4.3, 13), (0, -22, 0),  9.8, 7.4, 10.8),
        ("seg_3", "seg_2", (0, 4.0, 22), (0,  28, 0),  9.2, 7.0, 10.8),
        ("seg_4", "seg_3", (0, 3.8, 31), (0,  30, 0),  8.4, 6.4, 10.8),
        ("seg_5", "seg_4", (0, 3.5, 40), (0, -28, 0),  7.4, 5.6, 10.8),
        ("seg_6", "seg_5", (0, 3.1, 49), (0, -24, 0),  6.4, 4.8,  9.8),
        ("seg_7", "seg_6", (0, 2.7, 57), (0,  26, 0),  5.4, 4.0,  9.8),
        ("seg_8", "seg_7", (0, 2.3, 65), (0,  22, 0),  4.4, 3.2,  9.8),
        ("seg_9", "seg_8", (0, 1.8, 73), (0, -18, 0),  3.4, 2.4,  8.8),
    ]

    def add_octagonal_seg(bn: str, z0: float, length: float, w: float, h: float, y_base: float = 0.0):
        # 3-layer rounded cylindrical/octagonal serpent cross-section (belly scutes + wide flank + arched dorsal ridge!)
        m.cube(bn, (-w * 0.5, y_base + h * 0.16, z0), (w, max(1.0, h * 0.66), length), role="body")
        m.cube(bn, (-w * 0.36, y_base + h * 0.72, z0 + 0.3), (max(1.0, w * 0.72), max(1.0, h * 0.30), max(1.0, length - 0.6)),
               role="body", tag="dorsal")
        m.cube(bn, (-w * 0.38, y_base, z0 + 0.3), (max(1.0, w * 0.76), max(1.0, h * 0.22), max(1.0, length - 0.6)),
               role="belly", tag="belly")

    # Body hub + neck segments
    add_octagonal_seg("body",   -5.5, 10.5, 10.2, 7.8, 0.2)
    add_octagonal_seg("neck_1", -14.5, 10.5,  8.4, 6.4, 0.4)
    add_octagonal_seg("neck_2", -23.5, 10.2,  6.8, 5.2, 0.7)

    # Sculpted triangular giant boa head (distinct flared temporal cheeks, snout ridge, brows, fangs!)
    m.cube("head", (-4.4, 2.3, -29.5), (8.8, 4.2, 7.2), role="body", tag="eye_head")  # wide rear temporal skull
    m.cube("head", (-3.2, 5.8, -29.0), (6.4, 1.4, 6.2), role="body", tag="dorsal")    # sculpted crown
    m.cube("head", (-3.1, 2.5, -35.0), (6.2, 3.4, 6.2), role="body")                  # tapered upper snout
    m.cube("head", (-2.2, 5.2, -34.2), (4.4, 1.2, 5.2), role="body", tag="dorsal")    # nasal bridge
    m.cube("head", (-2.3, 2.5, -37.2), (4.6, 2.6, 2.6), role="body")                  # blunt boa snout tip
    # Flared cheek muscles & overhanging brow scales
    m.sym_cube("head", 4.4, 2.6, -28.0, 1.8, 3.4, 4.8, role="body", rotation=(0, 16, 0))
    m.sym_cube("head", 3.3, 5.3, -31.8, 1.4, 1.2, 3.4, role="dark", inflate=-0.15, rotation=(0, 8, 0))
    # Paired upper fangs (visible subtle ivory tips)
    m.sym_cube("head", 1.8, 1.6, -35.8, 1.0, 1.6, 1.0, role="tooth", inflate=-0.28)
    m.sym_cube("head", 2.3, 1.8, -32.8, 1.0, 1.3, 1.0, role="tooth", inflate=-0.30)

    # Articulated lower jaw & inner crimson mouth lining
    m.cube("jaw", (-3.4, 1.1, -30.5), (6.8, 1.8, 7.2), role="belly", tag="belly")
    m.cube("jaw", (-2.4, 1.2, -36.2), (4.8, 1.5, 6.2), role="belly", tag="belly")
    m.cube("jaw", (-2.0, 2.2, -34.5), (4.0, 1.0, 7.5), role="mouth", inflate=-0.15)

    # Forked crimson snake tongue!
    m.cube("tongue", (-0.5, 1.7, -36.5), (1.0, 1.0, 5.5), role="tongue", inflate=-0.32)
    m.sym_cube("tongue", 0.55, 1.7, -38.8, 1.0, 1.0, 2.6, role="tongue", inflate=-0.36, rotation=(0, 22, 0))

    # Build all 9 tapered octagonal body segments + pointed tail tip
    for bn, parent, piv, rot, w, h, length in seg_defs:
        m.bone(bn, parent, piv, rotation=rot)
        add_octagonal_seg(bn, piv[2] - 0.8, length, w, h, max(0.0, piv[1] - h * 0.52))

    m.bone("tail_tip", "seg_9", (0, 1.2, 80), rotation=(0, 12, 0))
    m.cube("tail_tip", (-1.1, 0.3, 79.5), (2.2, 1.8, 6.5), role="body")
    m.cube("tail_tip", (-0.7, 0.4, 85.2), (1.4, 1.2, 4.0), role="body", inflate=-0.15)

    m.pack_uvs()

    male = Palette(
        dorsal=hex_rgb("#5a623c"), primary=hex_rgb("#787d4e"), secondary=hex_rgb("#493827"),
        belly=hex_rgb("#cfc49e"), dark=hex_rgb("#262218"), horn=hex_rgb("#e5dcc2"),
        accent=hex_rgb("#b8353c"), eye_iris=hex_rgb("#d99a26"), pattern="boa", seed=301,
    )
    female = Palette(
        dorsal=hex_rgb("#655b3e"), primary=hex_rgb("#867855"), secondary=hex_rgb("#4f3b2a"),
        belly=hex_rgb("#d7cba6"), dark=hex_rgb("#2b2319"), horn=hex_rgb("#e8dfc6"),
        accent=hex_rgb("#bd3d44"), eye_iris=hex_rgb("#e0a635"), pattern="boa", seed=302,
    )
    juvenile = Palette(
        dorsal=hex_rgb("#737a4c"), primary=hex_rgb("#949662"), secondary=hex_rgb("#5c4732"),
        belly=hex_rgb("#ddd3b0"), dark=hex_rgb("#312b1f"), horn=hex_rgb("#ebe3cc"),
        accent=hex_rgb("#c7444b"), eye_iris=hex_rgb("#ebb43f"), pattern="boa", seed=303,
    )
    anaconda = Palette(
        dorsal=hex_rgb("#354d34"), primary=hex_rgb("#4f6c44"), secondary=hex_rgb("#273022"),
        belly=hex_rgb("#c8ba72"), dark=hex_rgb("#192017"), horn=hex_rgb("#e0d6b2"),
        accent=hex_rgb("#c4333b"), eye_iris=hex_rgb("#e3a829"), pattern="boa", seed=304,
    )
    pals = {
        "male": male,
        "female": female,
        "male_sleeping": Palette(**{**male.__dict__, "is_sleeping": True}),
        "female_sleeping": Palette(**{**female.__dict__, "is_sleeping": True}),
        "juvenile": juvenile,
        "skeleton": make_skeleton_palette(305),
        "anaconda": anaconda,
    }
    return m, pals


def build_arapaima() -> Tuple[ModelBuilder, Dict[str, Palette]]:
    """56 sculpted cubes, 128x128. Preserves exact 12 bones & pivots of arapaima.
    Streamlined ancient Amazon river giant with overlapping olive-to-crimson mosaic scales."""
    m = ModelBuilder("arapaima", 128, 128, visible_w=4.5, visible_h=1.6)
    m.bone("root", None, (0, 0, 0))
    m.bone("body", "root", (0, 9.0, -8.0))
    m.bone("head", "body", (0, 9.0, -14.0))
    m.bone("jaw", "head", (0, 7.0, -16.0))
    m.bone("tail_1", "body", (0, 9.0, -2.0))
    m.bone("tail_2", "tail_1", (0, 9.0, 9.0))
    m.bone("tail_3", "tail_2", (0, 9.0, 20.0))
    m.bone("tail_4", "tail_3", (0, 9.0, 31.0))
    m.bone("pelvic_fin_right", "tail_1", (3.8, 5.7, 4.0))
    m.bone("pelvic_fin_left", "tail_1", (-3.8, 5.7, 4.0))
    m.bone("pectoral_fin_right", "body", (4.3, 6.1, -11.0))
    m.bone("pectoral_fin_left", "body", (-4.3, 6.1, -11.0))

    # Layered cylindrical torpedo torso
    m.cube("body", (-4.4, 5.2, -14.5), (8.8, 7.6, 13.0), role="body")
    m.cube("body", (-3.4, 12.2, -14.0), (6.8, 1.8, 12.2), role="body")        # dorsal arch
    m.cube("body", (-3.4, 4.0, -13.8), (6.8, 1.6, 12.0), role="belly")        # smooth belly
    m.sym_cube("body", 4.6, 6.4, -13.5, 1.2, 5.2, 11.2, role="body", inflate=-0.1)

    # Flattened bony armored Arapaima head + flared gill opercula + broad upturned snout
    m.cube("head", (-3.9, 6.4, -21.5), (7.8, 5.8, 8.2), role="body", tag="eye_head")
    m.cube("head", (-3.0, 11.6, -20.8), (6.0, 1.4, 7.2), role="body")         # bony skull plate
    m.cube("head", (-3.2, 7.2, -26.5), (6.4, 3.6, 5.5), role="body")          # flattened broad snout
    m.cube("head", (-2.6, 10.2, -25.8), (5.2, 1.1, 4.8), role="body")         # snout bridge
    # Sculpted gill covers (opercula)
    m.sym_cube("head", 4.1, 6.2, -17.5, 1.4, 5.4, 4.8, role="body", rotation=(0, 10, 0))
    # Subtle bony brow ridges
    m.sym_cube("head", 3.3, 10.4, -23.0, 1.1, 1.0, 3.2, role="dark", inflate=-0.2)

    # Upturned broad lower jaw
    m.cube("jaw", (-3.1, 5.4, -26.0), (6.2, 2.2, 10.2), role="belly",
           pivot=(0, 6.8, -16.5), rotation=(-6, 0, 0))
    m.cube("jaw", (-2.4, 4.9, -24.5), (4.8, 1.2, 8.5), role="belly",
           pivot=(0, 6.8, -16.5), rotation=(-6, 0, 0))

    # Tail 1: thick mid-body
    m.cube("tail_1", (-4.1, 5.4, -2.5), (8.2, 7.2, 12.2), role="body")
    m.cube("tail_1", (-3.0, 12.0, -2.0), (6.0, 1.6, 11.2), role="body")
    m.cube("tail_1", (-3.0, 4.2, -2.0), (6.0, 1.5, 11.2), role="belly")
    m.sym_cube("tail_1", 4.3, 6.6, -1.5, 1.1, 4.8, 10.4, role="body", inflate=-0.1)

    # Tail 2: tapering rear body + start of sweeping rear dorsal & anal fins!
    m.cube("tail_2", (-3.4, 6.0, 8.8), (6.8, 6.0, 11.8), role="body")
    m.cube("tail_2", (-2.4, 11.5, 9.2), (4.8, 1.3, 11.0), role="body")
    m.cube("tail_2", (-2.4, 5.0, 9.2), (4.8, 1.3, 11.0), role="belly")
    # Iconic long rear dorsal fin & anal fin starting on tail_2!
    m.cube("tail_2", (-0.6, 12.4, 12.5), (1.2, 3.2, 8.2), role="fin", inflate=-0.22, tag="crimson",
           pivot=(0, 12.6, 13.0), rotation=(-14, 0, 0))
    m.cube("tail_2", (-0.6, 2.4, 13.0), (1.2, 3.0, 7.8), role="fin", inflate=-0.22, tag="crimson",
           pivot=(0, 5.2, 13.0), rotation=(14, 0, 0))

    # Tail 3: narrow crimson-scaled peduncle + taller swept dorsal & anal fins
    m.cube("tail_3", (-2.4, 6.8, 19.8), (4.8, 4.4, 11.6), role="body")
    m.cube("tail_3", (-1.6, 10.8, 20.2), (3.2, 1.1, 10.8), role="body")
    m.cube("tail_3", (-1.6, 6.0, 20.2), (3.2, 1.1, 10.8), role="belly")
    m.cube("tail_3", (-0.6, 11.4, 20.2), (1.2, 3.8, 9.6), role="fin", inflate=-0.24, tag="crimson")
    m.cube("tail_3", (-0.6, 2.8, 20.4), (1.2, 3.6, 9.4), role="fin", inflate=-0.24, tag="crimson")

    # Tail 4: rounded paddle caudal fin (authentic Arapaima paddle tail, NOT a forked shark tail!)
    m.cube("tail_4", (-1.4, 7.4, 30.8), (2.8, 3.2, 3.5), role="body")
    m.cube("tail_4", (-0.6, 5.6, 33.2), (1.2, 6.8, 6.2), role="fin", inflate=-0.26, tag="crimson")
    m.cube("tail_4", (-0.6, 6.8, 38.2), (1.2, 4.4, 2.8), role="fin", inflate=-0.28, tag="crimson")
    m.cube("tail_4", (-0.6, 11.5, 34.0), (1.2, 1.8, 4.4), role="fin", inflate=-0.28, tag="crimson",
           pivot=(0, 11.6, 34.0), rotation=(-14, 0, 0))
    m.cube("tail_4", (-0.6, 4.6, 34.0), (1.2, 1.8, 4.4), role="fin", inflate=-0.28, tag="crimson",
           pivot=(0, 6.4, 34.0), rotation=(14, 0, 0))

    # Swept pectoral fins
    for side, bn in ((1, "pectoral_fin_right"), (-1, "pectoral_fin_left")):
        mir = side < 0
        ox1 = 4.0 if side > 0 else -8.2
        m.cube(bn, (ox1, 5.4, -11.8), (4.2, 1.2, 3.6), role="fin", inflate=-0.18, mirror=mir,
               pivot=(side * 4.3, 6.1, -11.0), rotation=(0, side * 26, side * 24))
        ox2 = 6.8 if side > 0 else -10.0
        m.cube(bn, (ox2, 4.6, -10.4), (3.2, 1.0, 2.8), role="fin", inflate=-0.22, mirror=mir, tag="crimson",
               pivot=(side * 4.3, 6.1, -11.0), rotation=(0, side * 34, side * 28))

    # Swept pelvic fins
    for side, bn in ((1, "pelvic_fin_right"), (-1, "pelvic_fin_left")):
        mir = side < 0
        ox1 = 3.4 if side > 0 else -6.4
        m.cube(bn, (ox1, 4.8, 3.5), (3.0, 1.1, 2.8), role="fin", inflate=-0.2, mirror=mir, tag="crimson",
               pivot=(side * 3.8, 5.7, 4.0), rotation=(0, side * 24, side * 32))

    m.pack_uvs()

    male = Palette(
        dorsal=hex_rgb("#2e4438"), primary=hex_rgb("#4c6452"), secondary=hex_rgb("#8c2d2a"),
        belly=hex_rgb("#c5c9b8"), dark=hex_rgb("#1c2922"), horn=hex_rgb("#dadcc8"),
        accent=hex_rgb("#d44434"), eye_iris=hex_rgb("#e5a830"), pattern="arapaima", seed=401,
    )
    female = Palette(
        dorsal=hex_rgb("#354a3f"), primary=hex_rgb("#566c5b"), secondary=hex_rgb("#7a3934"),
        belly=hex_rgb("#cdd0c0"), dark=hex_rgb("#222f28"), horn=hex_rgb("#dedfcd"),
        accent=hex_rgb("#be5142"), eye_iris=hex_rgb("#dfb042"), pattern="arapaima", seed=402,
    )
    juvenile = Palette(
        dorsal=hex_rgb("#3f5948"), primary=hex_rgb("#657f6a"), secondary=hex_rgb("#7d4c3e"),
        belly=hex_rgb("#d7dacb"), dark=hex_rgb("#28382e"), horn=hex_rgb("#e5e6d6"),
        accent=hex_rgb("#c96b4d"), eye_iris=hex_rgb("#e8be52"), pattern="arapaima", seed=403,
    )
    golden = Palette(
        dorsal=hex_rgb("#7d5b20"), primary=hex_rgb("#ba8f34"), secondary=hex_rgb("#96431c"),
        belly=hex_rgb("#efe1ab"), dark=hex_rgb("#4a3410"), horn=hex_rgb("#f7ecc2"),
        accent=hex_rgb("#e05b24"), eye_iris=hex_rgb("#f5d756"), pattern="arapaima", seed=404,
    )
    pals = {
        "male": male,
        "female": female,
        "male_sleeping": Palette(**{**male.__dict__, "is_sleeping": True}),
        "female_sleeping": Palette(**{**female.__dict__, "is_sleeping": True}),
        "juvenile": juvenile,
        "skeleton": make_skeleton_palette(405),
        "golden": golden,
    }
    return m, pals


def build_megatherium() -> Tuple[ModelBuilder, Dict[str, Palette]]:
    """76 sculpted cubes, 256x256. Preserves exact 20 bones & pivots of megatherium.
    True giant ground sloth silhouette: massive pear-shaped hindquarters, sloped shaggy shoulders,
    blunt sloth skull with dark eye mask, muscular arms with 3 huge curved sickle-claws, conical tripod tail!"""
    m = ModelBuilder("megatherium", 256, 256, visible_w=5.0, visible_h=3.5)
    m.bone("root", None, (0, 0, 0))
    m.bone("body", "root", (0, 19.8, 5.0))
    m.bone("chest", "body", (0, 20.8, -2.0), rotation=(-6, 0, 0))
    m.bone("neck", "chest", (0, 22.8, -13.0), rotation=(-12, 0, 0))
    m.bone("head", "neck", (0, 22.8, -20.0), rotation=(14, 0, 0))
    m.bone("jaw", "head", (0, 20.8, -21.0))
    m.bone("front_leg_right", "chest", (7.5, 21.8, -10.0), rotation=(12, 0, 0))
    m.bone("front_lower_right", "front_leg_right", (7.5, 11.8, -10.0), rotation=(-14, 0, 0))
    m.bone("front_foot_right", "front_lower_right", (7.5, 2.3, -10.0))
    m.bone("front_leg_left", "chest", (-7.5, 21.8, -10.0), rotation=(12, 0, 0))
    m.bone("front_lower_left", "front_leg_left", (-7.5, 11.8, -10.0), rotation=(-14, 0, 0))
    m.bone("front_foot_left", "front_lower_left", (-7.5, 2.3, -10.0))
    m.bone("tail_1", "body", (0, 17.8, 12.0), rotation=(-28, 0, 0))
    m.bone("tail_2", "tail_1", (0, 15.8, 22.0), rotation=(-18, 0, 0))
    m.bone("hind_leg_right", "root", (8.5, 18.8, 7.0), rotation=(-8, 0, 0))
    m.bone("hind_shin_right", "hind_leg_right", (8.5, 9.8, 7.0), rotation=(8, 0, 0))
    m.bone("hind_foot_right", "hind_shin_right", (8.5, 1.8, 7.0))
    m.bone("hind_leg_left", "root", (-8.5, 18.8, 7.0), rotation=(-8, 0, 0))
    m.bone("hind_shin_left", "hind_leg_left", (-8.5, 9.8, 7.0), rotation=(8, 0, 0))
    m.bone("hind_foot_left", "hind_shin_left", (-8.5, 1.8, 7.0))

    # Massive pear-shaped sloth hindquarters (wider pelvis & rounded shaggy rump!)
    m.cube("body", (-9.0, 12.5, -2.5), (18.0, 14.5, 15.5), role="body")
    m.cube("body", (-7.2, 26.2, -1.5), (14.4, 2.8, 13.5), role="body")        # rounded arched lumbar back
    m.cube("body", (-7.4, 10.6, -1.0), (14.8, 2.5, 13.0), role="belly")       # heavy hanging belly
    m.sym_cube("body", 9.6, 13.8, -0.5, 2.4, 11.2, 12.5, role="body")         # wide pear-shaped hips!

    # Muscular hunched chest & shaggy shoulder mane
    m.cube("chest", (-8.0, 13.5, -14.5), (16.0, 13.5, 13.5), role="body")
    m.cube("chest", (-6.2, 26.2, -13.5), (12.4, 2.8, 12.0), role="body")      # hunched shoulder slope
    m.cube("chest", (-4.8, 28.2, -12.0), (9.6, 1.8, 9.5), role="mane")        # shaggy shoulder ridge
    m.cube("chest", (-6.4, 11.8, -13.5), (12.8, 2.2, 12.0), role="belly")     # chest underside
    m.sym_cube("chest", 8.2, 15.2, -13.0, 2.0, 9.8, 10.5, role="body")        # muscular shoulder caps

    # Thick shaggy sloth neck ruff
    m.cube("neck", (-5.5, 17.5, -21.0), (11.0, 9.2, 8.8), role="body")
    m.cube("neck", (-4.2, 25.8, -20.2), (8.4, 2.0, 7.6), role="mane")
    m.cube("neck", (-4.5, 16.0, -20.0), (9.0, 2.0, 7.5), role="belly")

    # Compact rounded blunt-snouted Megatherium head with iconic dark sloth eye-mask!
    m.cube("head", (-4.4, 19.6, -26.8), (8.8, 6.8, 7.4), role="body", tag="eye_head")
    m.cube("head", (-3.5, 25.8, -26.2), (7.0, 1.6, 6.4), role="body")         # rounded dome skull
    # Blunt herbivore sloth muzzle & fleshy nose
    m.cube("head", (-3.2, 20.4, -30.5), (6.4, 4.4, 4.2), role="body", tag="muzzle")
    m.cube("head", (-2.2, 22.8, -31.2), (4.4, 1.8, 1.4), role="dark")         # dark blunt sloth nose
    # Dark sloth eye-mask patches & small rounded ears
    m.sym_cube("head", 4.3, 21.8, -26.8, 1.0, 2.4, 3.2, role="body", inflate=-0.22, tag="mask")
    m.sym_cube("head", 4.4, 24.4, -22.2, 1.6, 2.2, 1.6, role="body", inflate=-0.1, rotation=(0, 15, -18))

    # Lower jaw
    m.cube("jaw", (-2.8, 18.4, -29.8), (5.6, 2.4, 8.6), role="body", tag="muzzle")
    m.cube("jaw", (-2.1, 17.8, -28.5), (4.2, 1.2, 7.0), role="belly")

    # Massive muscular forearms + 3 HUGE curved sickle-claws per forepaw!
    for side, u_bn, l_bn, f_bn in (
        (1, "front_leg_right", "front_lower_right", "front_foot_right"),
        (-1, "front_leg_left", "front_lower_left", "front_foot_left"),
    ):
        cx = side * 7.5
        # Upper shaggy arm
        m.cube(u_bn, (cx - 3.0, 11.2, -13.4), (6.0, 11.4, 6.8), role="body")
        m.cube(u_bn, (cx - 2.4, 12.2, -14.0), (4.8, 9.0, 1.4), role="mane")
        # Thick forearm
        m.cube(l_bn, (cx - 2.6, 2.2, -13.0), (5.2, 10.2, 5.8), role="body")
        m.cube(l_bn, (cx - 2.0, 3.0, -7.8), (4.0, 8.2, 1.2), role="mane")     # trailing forearm fur fringe
        # Knuckle-walking forepaw + 3 massive curved pale-ivory sickle claws!
        m.cube(f_bn, (cx - 2.5, 0.2, -13.2), (5.0, 2.8, 5.6), role="dark")
        for ci, x_off in enumerate((-1.4, 0.0, 1.4)):
            clen = 5.4 if ci == 1 else 4.5
            # Base claw segment
            m.cube(f_bn, (cx + x_off - 0.65, 0.5, -13.0 - clen * 0.55), (1.3, 1.6, clen * 0.65),
                   role="claw", inflate=-0.15,
                   pivot=(cx + x_off, 1.3, -13.0), rotation=(16, side * -12, 0))
            # Curved sickle claw tip!
            m.cube(f_bn, (cx + x_off - 0.55, 0.0, -13.0 - clen), (1.1, 1.4, clen * 0.52),
                   role="claw", inflate=-0.22,
                   pivot=(cx + x_off, 0.8, -13.0 - clen * 0.5), rotation=(34, side * -18, 0))

    # Huge sturdy plantigrade hind legs & clawed hind feet
    for side, u_bn, l_bn, f_bn in (
        (1, "hind_leg_right", "hind_shin_right", "hind_foot_right"),
        (-1, "hind_leg_left", "hind_shin_left", "hind_foot_left"),
    ):
        cx = side * 8.5
        m.cube(u_bn, (cx - 3.4, 9.2, 3.0), (6.8, 10.8, 8.2), role="body")
        m.cube(l_bn, (cx - 2.8, 1.8, 4.0), (5.6, 8.8, 6.2), role="body")
        m.cube(f_bn, (cx - 2.8, 0.0, 2.2), (5.6, 2.4, 7.6), role="dark")
        for x_off in (-1.4, 0.0, 1.4):
            m.cube(f_bn, (cx + x_off - 0.6, 0.1, -0.5), (1.2, 1.4, 3.0), role="claw", inflate=-0.18,
                   pivot=(cx + x_off, 0.8, 2.2), rotation=(14, 0, 0))

    # Thick muscular conical tripod tail (real Megatherium used its tail as a 3rd leg to rear up!)
    m.cube("tail_1", (-4.6, 13.4, 11.2), (9.2, 8.2, 11.8), role="body")
    m.cube("tail_1", (-3.4, 20.8, 11.8), (6.8, 1.6, 10.6), role="body")
    m.cube("tail_2", (-3.0, 12.6, 21.5), (6.0, 5.8, 10.5), role="body")
    m.cube("tail_2", (-1.8, 13.4, 31.2), (3.6, 3.8, 5.2), role="body")

    m.pack_uvs()

    male = Palette(
        dorsal=hex_rgb("#543d2b"), primary=hex_rgb("#73563d"), secondary=hex_rgb("#9a7b5b"),
        belly=hex_rgb("#ad9476"), dark=hex_rgb("#2b1f17"), horn=hex_rgb("#dcd0b6"),
        accent=hex_rgb("#88694e"), eye_iris=hex_rgb("#c48b35"), pattern="sloth", seed=501,
    )
    female = Palette(
        dorsal=hex_rgb("#634a36"), primary=hex_rgb("#84664b"), secondary=hex_rgb("#ab8c6d"),
        belly=hex_rgb("#bda486"), dark=hex_rgb("#35271d"), horn=hex_rgb("#e0d5bd"),
        accent=hex_rgb("#96775b"), eye_iris=hex_rgb("#cc9642"), pattern="sloth", seed=502,
    )
    juvenile = Palette(
        dorsal=hex_rgb("#745a44"), primary=hex_rgb("#96785d"), secondary=hex_rgb("#bda082"),
        belly=hex_rgb("#ccb59a"), dark=hex_rgb("#403125"), horn=hex_rgb("#e5dcc6"),
        accent=hex_rgb("#a8896e"), eye_iris=hex_rgb("#d4a14f"), pattern="sloth", seed=503,
    )
    cave = Palette(
        dorsal=hex_rgb("#4a4742"), primary=hex_rgb("#67625b"), secondary=hex_rgb("#8c867c"),
        belly=hex_rgb("#a39d92"), dark=hex_rgb("#272522"), horn=hex_rgb("#d6cfc0"),
        accent=hex_rgb("#78726a"), eye_iris=hex_rgb("#cfa255"), pattern="sloth", seed=504,
    )
    pals = {
        "male": male,
        "female": female,
        "male_sleeping": Palette(**{**male.__dict__, "is_sleeping": True}),
        "female_sleeping": Palette(**{**female.__dict__, "is_sleeping": True}),
        "juvenile": juvenile,
        "skeleton": make_skeleton_palette(505),
        "cave": cave,
    }
    return m, pals


def build_quagga() -> Tuple[ModelBuilder, Dict[str, Palette]]:
    """66 sculpted cubes, 256x256. Preserves exact 20 bones & pivots of quagga.
    Refined athletic equine anatomy, upright striped mane crest, flowing hanging bushy tail,
    smooth authentic front-zebra-stripe to warm chestnut-bay hindquarters coat."""
    m = ModelBuilder("quagga", 256, 256, visible_w=3.5, visible_h=2.5)
    m.bone("root", None, (0, 0, 0))
    m.bone("body", "root", (0, 19.4, 4.0))
    m.bone("chest", "body", (0, 19.4, -2.0), rotation=(2, 0, 0))
    m.bone("neck", "chest", (0, 20.9, -10.0), rotation=(-34, 0, 0))
    m.bone("head", "neck", (0, 27.4, -17.0), rotation=(40, 0, 0))
    m.bone("jaw", "head", (0, 24.9, -18.0))
    m.bone("front_leg_right", "chest", (4.0, 16.4, -8.5), rotation=(2, 0, 0))
    m.bone("front_lower_right", "front_leg_right", (4.0, 9.4, -8.5), rotation=(-2, 0, 0))
    m.bone("front_foot_right", "front_lower_right", (4.0, 2.3, -8.5))
    m.bone("front_leg_left", "chest", (-4.0, 16.4, -8.5), rotation=(2, 0, 0))
    m.bone("front_lower_left", "front_leg_left", (-4.0, 9.4, -8.5), rotation=(-2, 0, 0))
    m.bone("front_foot_left", "front_lower_left", (-4.0, 2.3, -8.5))
    m.bone("tail_1", "body", (0, 20.4, 11.5), rotation=(-62, 0, 0))
    m.bone("tail_2", "tail_1", (0, 20.4, 18.0), rotation=(-18, 0, 0))
    m.bone("hind_leg_right", "root", (4.0, 16.9, 9.5), rotation=(-8, 0, 0))
    m.bone("hind_shin_right", "hind_leg_right", (4.0, 9.9, 9.5), rotation=(8, 0, 0))
    m.bone("hind_foot_right", "hind_shin_right", (4.0, 1.9, 9.5))
    m.bone("hind_leg_left", "root", (-4.0, 16.9, 9.5), rotation=(-8, 0, 0))
    m.bone("hind_shin_left", "hind_leg_left", (-4.0, 9.9, 9.5), rotation=(8, 0, 0))
    m.bone("hind_foot_left", "hind_shin_left", (-4.0, 1.9, 9.5))

    # Sculpted athletic equine hindquarters & rounded croup
    m.cube("body", (-5.0, 14.8, -2.5), (10.0, 8.6, 14.5), role="body")
    m.cube("body", (-3.8, 22.8, -1.5), (7.6, 1.6, 12.8), role="body")         # rounded croup arch
    m.cube("body", (-3.8, 13.6, -1.5), (7.6, 1.6, 12.2), role="belly")        # tucked flank belly
    m.sym_cube("body", 5.2, 16.2, -1.0, 1.3, 6.2, 11.5, role="body", inflate=-0.1)

    # Deep sculpted equine barrel chest & withers
    m.cube("chest", (-5.2, 14.2, -12.0), (10.4, 9.6, 10.6), role="body")
    m.cube("chest", (-4.0, 23.0, -11.2), (8.0, 1.6, 9.4), role="body")        # withers ridge
    m.cube("chest", (-4.0, 13.0, -11.2), (8.0, 1.6, 9.2), role="belly")       # brisket
    m.sym_cube("chest", 5.3, 15.6, -11.0, 1.4, 6.8, 8.2, role="body", inflate=-0.1)

    # Graceful arched equine neck + upright striped zebra mane crest!
    m.cube("neck", (-3.0, 18.8, -18.2), (6.0, 6.8, 10.5), role="body")
    m.cube("neck", (-2.2, 24.8, -17.6), (4.4, 1.5, 9.6), role="body")
    # Upright bristled zebra mane (multi-block stepped crest along top of neck!)
    m.cube("neck", (-1.0, 25.4, -18.2), (2.0, 2.8, 10.2), role="mane", inflate=-0.15)
    m.cube("neck", (-1.0, 27.6, -17.4), (2.0, 1.6, 8.4), role="mane", inflate=-0.25)

    # Slender tapered horse/zebra skull + pointed alert ears + flared nostrils + forelock!
    m.cube("head", (-2.8, 24.6, -23.0), (5.6, 5.2, 6.8), role="body", tag="eye_head")  # cranium/cheeks
    m.cube("head", (-2.2, 29.2, -22.2), (4.4, 1.2, 5.4), role="body")                  # brow crown
    m.cube("head", (-2.0, 25.0, -28.2), (4.0, 3.8, 5.6), role="body")                  # tapered nasal bridge
    m.cube("head", (-2.1, 24.8, -30.2), (4.2, 3.3, 2.6), role="body", tag="muzzle")    # soft velvet muzzle
    m.cube("head", (-1.0, 29.6, -22.8), (2.0, 1.8, 3.2), role="mane", inflate=-0.2)    # forelock tuft
    # Pointed alert equine ears!
    m.sym_cube("head", 2.0, 29.4, -19.2, 1.4, 3.6, 1.6, role="body", inflate=-0.15, rotation=(-10, 12, -10))
    m.sym_cube("head", 2.0, 32.4, -18.8, 1.1, 1.6, 1.2, role="dark", inflate=-0.25, rotation=(-10, 12, -10))

    # Slender lower jaw
    m.cube("jaw", (-1.8, 23.4, -29.2), (3.6, 1.8, 10.4), role="body", tag="muzzle")

    # Flowing hanging bushy horse tail (tail_1 hangs down naturally, tail_2 widens into full hair tuft!)
    m.cube("tail_1", (-1.4, 19.0, 11.2), (2.8, 2.8, 7.6), role="belly")       # tail dock & upper hair
    m.cube("tail_2", (-1.8, 18.6, 17.8), (3.6, 3.4, 8.8), role="belly")       # lush flowing cream tail tuft
    m.cube("tail_2", (-1.3, 19.0, 25.6), (2.6, 2.4, 4.2), role="belly", inflate=-0.1)

    # Slender muscular equine front legs + knees + fetlocks + dark hooves
    for side, u_bn, l_bn, f_bn in (
        (1, "front_leg_right", "front_lower_right", "front_foot_right"),
        (-1, "front_leg_left", "front_lower_left", "front_foot_left"),
    ):
        cx = side * 4.0
        m.cube(u_bn, (cx - 1.7, 9.0, -10.4), (3.4, 8.2, 4.0), role="body")    # upper forearm
        m.cube(l_bn, (cx - 1.1, 2.2, -9.6), (2.2, 7.6, 2.4), role="belly")    # slender agile cannon bone
        m.cube(l_bn, (cx - 1.3, 8.2, -9.9), (2.6, 1.8, 2.8), role="belly")    # knee joint
        m.cube(f_bn, (cx - 1.1, 1.0, -9.6), (2.2, 1.6, 2.4), role="belly")    # pastern
        m.cube(f_bn, (cx - 1.4, 0.0, -10.3), (2.8, 1.5, 3.2), role="hoof")    # crisp dark hoof

    # Athletic angled hind legs + hocks + dark hooves
    for side, u_bn, l_bn, f_bn in (
        (1, "hind_leg_right", "hind_shin_right", "hind_foot_right"),
        (-1, "hind_leg_left", "hind_shin_left", "hind_foot_left"),
    ):
        cx = side * 4.0
        m.cube(u_bn, (cx - 1.9, 9.6, 6.8), (3.8, 8.6, 5.2), role="body")      # muscular thigh
        m.cube(l_bn, (cx - 1.2, 2.0, 8.1), (2.4, 8.4, 2.6), role="belly")     # slender lower cannon
        m.cube(l_bn, (cx - 1.3, 8.8, 8.6), (2.6, 2.0, 2.6), role="belly")     # hock angle
        m.cube(f_bn, (cx - 1.1, 0.9, 8.1), (2.2, 1.4, 2.4), role="belly")     # pastern
        m.cube(f_bn, (cx - 1.4, 0.0, 7.5), (2.8, 1.4, 3.2), role="hoof")      # dark hoof

    m.pack_uvs()

    male = Palette(
        dorsal=hex_rgb("#7e4c2a"), primary=hex_rgb("#9c6338"), secondary=hex_rgb("#b87c4b"),
        belly=hex_rgb("#ede5d3"), dark=hex_rgb("#2a1d14"), horn=hex_rgb("#dfd6c2"),
        accent=hex_rgb("#70472b"), eye_iris=hex_rgb("#54351c"), pattern="quagga", seed=601,
    )
    female = Palette(
        dorsal=hex_rgb("#8b5733"), primary=hex_rgb("#aa7144"), secondary=hex_rgb("#c58a58"),
        belly=hex_rgb("#f0e9d9"), dark=hex_rgb("#322318"), horn=hex_rgb("#e3dac7"),
        accent=hex_rgb("#7c5133"), eye_iris=hex_rgb("#5c3b20"), pattern="quagga", seed=602,
    )
    juvenile = Palette(
        dorsal=hex_rgb("#9c6943"), primary=hex_rgb("#bc8557"), secondary=hex_rgb("#d49e6e"),
        belly=hex_rgb("#f3ede0"), dark=hex_rgb("#3e2c1e"), horn=hex_rgb("#e8dfd0"),
        accent=hex_rgb("#8c603f"), eye_iris=hex_rgb("#664427"), pattern="quagga", seed=603,
    )
    karoo = Palette(
        dorsal=hex_rgb("#a87832"), primary=hex_rgb("#c99748"), secondary=hex_rgb("#deb262"),
        belly=hex_rgb("#f5edd8"), dark=hex_rgb("#362614"), horn=hex_rgb("#ece3cc"),
        accent=hex_rgb("#8e6226"), eye_iris=hex_rgb("#5c3d18"), pattern="quagga", seed=604,
    )
    pals = {
        "male": male,
        "female": female,
        "male_sleeping": Palette(**{**male.__dict__, "is_sleeping": True}),
        "female_sleeping": Palette(**{**female.__dict__, "is_sleeping": True}),
        "juvenile": juvenile,
        "skeleton": make_skeleton_palette(605),
        "karoo_gold": karoo,
    }
    return m, pals


def build_aurochs() -> Tuple[ModelBuilder, Dict[str, Palette]]:
    """72 sculpted cubes, 256x256. Preserves exact 20 bones & pivots of aurochs.
    Mighty prehistoric wild bull: muscular sloped shoulder hump (no boxy brick!), dewlap,
    broad shaggy skull with sweeping 3-segment curved lyre horns, readable rich mahogany-espresso coat
    with iconic pale golden-cream dorsal stripe."""
    m = ModelBuilder("aurochs", 256, 256, visible_w=4.2, visible_h=2.8)
    m.bone("root", None, (0, 0, 0))
    m.bone("body", "root", (0, 19.4, 4.5))
    m.bone("chest", "body", (0, 19.9, -2.0), rotation=(3, 0, 0))
    m.bone("neck", "chest", (0, 19.9, -12.0), rotation=(-8, 0, 0))
    m.bone("head", "neck", (0, 20.4, -18.0), rotation=(16, 0, 0))
    m.bone("jaw", "head", (0, 17.4, -19.0))
    m.bone("front_leg_right", "chest", (5.5, 16.4, -9.0), rotation=(3, 0, 0))
    m.bone("front_lower_right", "front_leg_right", (5.5, 9.4, -9.0), rotation=(-3, 0, 0))
    m.bone("front_foot_right", "front_lower_right", (5.5, 2.5, -9.0))
    m.bone("front_leg_left", "chest", (-5.5, 16.4, -9.0), rotation=(3, 0, 0))
    m.bone("front_lower_left", "front_leg_left", (-5.5, 9.4, -9.0), rotation=(-3, 0, 0))
    m.bone("front_foot_left", "front_lower_left", (-5.5, 2.5, -9.0))
    m.bone("tail_1", "body", (0, 20.9, 12.0), rotation=(-68, 0, 0))
    m.bone("tail_2", "tail_1", (0, 20.9, 20.0), rotation=(-14, 0, 0))
    m.bone("hind_leg_right", "root", (5.5, 16.9, 9.5), rotation=(-8, 0, 0))
    m.bone("hind_shin_right", "hind_leg_right", (5.5, 9.9, 9.5), rotation=(8, 0, 0))
    m.bone("hind_foot_right", "hind_shin_right", (5.5, 1.9, 9.5))
    m.bone("hind_leg_left", "root", (-5.5, 16.9, 9.5), rotation=(-8, 0, 0))
    m.bone("hind_shin_left", "hind_leg_left", (-5.5, 9.9, 9.5), rotation=(8, 0, 0))
    m.bone("hind_foot_left", "hind_shin_left", (-5.5, 1.9, 9.5))

    # Leaner athletic bovine hindquarters
    m.cube("body", (-6.0, 14.0, -2.5), (12.0, 10.6, 15.0), role="body")
    m.cube("body", (-4.6, 24.0, -1.8), (9.2, 1.8, 13.5), role="body")         # rounded spine
    m.cube("body", (-4.8, 12.6, -1.5), (9.6, 1.8, 12.5), role="body")         # belly tuck
    m.sym_cube("body", 6.2, 15.8, -1.0, 1.6, 7.6, 12.2, role="body", inflate=-0.1)

    # Massive deep muscular bull chest + organic sloped shoulder hump + dewlap!
    m.cube("chest", (-6.8, 12.2, -13.5), (13.6, 13.4, 12.6), role="body")
    m.cube("chest", (-5.4, 24.8, -12.8), (10.8, 3.2, 11.4), role="body",
           pivot=(0, 25.0, -6.5), rotation=(-10, 0, 0))                       # tall muscular bull shoulder hump!
    m.cube("chest", (-3.8, 27.2, -11.8), (7.6, 2.0, 8.8), role="body",
           pivot=(0, 27.2, -7.2), rotation=(-12, 0, 0))                       # tapered withers ridge
    m.cube("chest", (-5.2, 10.6, -12.8), (10.4, 2.2, 10.8), role="body")      # deep brisket
    m.cube("chest", (-1.8, 9.0, -14.2), (3.6, 3.6, 6.4), role="mane")         # hanging bull dewlap fold
    m.sym_cube("chest", 7.0, 14.2, -12.2, 1.8, 9.6, 9.4, role="body", inflate=-0.1)

    # Thick muscular bull neck with shaggy crest
    m.cube("neck", (-4.8, 15.4, -19.8), (9.6, 9.6, 8.2), role="body")
    m.cube("neck", (-3.4, 24.0, -19.0), (6.8, 2.2, 7.2), role="mane")
    m.cube("neck", (-1.8, 13.4, -19.2), (3.6, 2.6, 6.8), role="mane")         # neck dewlap

    # Broad fierce Aurochs skull + curly forehead tuft + wet nose + dramatic sweeping lyre horns!
    m.cube("head", (-4.2, 17.6, -24.5), (8.4, 6.8, 7.2), role="body", tag="eye_head")
    m.cube("head", (-3.8, 23.6, -24.4), (7.6, 2.2, 5.8), role="mane")         # thick curly bull brow tuft!
    m.cube("head", (-3.2, 17.6, -29.8), (6.4, 4.8, 5.8), role="body", tag="muzzle")
    m.cube("head", (-2.6, 18.2, -30.8), (5.2, 2.6, 1.6), role="body", tag="nose")  # broad wet bovine nose
    # Expressive cattle ears sticking cleanly out below horn bases
    m.sym_cube("head", 5.4, 21.4, -21.2, 3.4, 1.8, 2.0, role="body", inflate=-0.12, rotation=(0, -18, 12))
    # Dramatic 3-segment lyre-shaped OUT -> FORWARD -> UPWARD curved Aurochs horns!
    # Segment 1: thick horn boss sweeping cleanly outward & slightly upward
    m.sym_cube("head", 5.8, 23.0, -22.8, 5.2, 2.6, 2.6, role="horn", rotation=(0, 8, -14))
    # Segment 2: long curved mid-horn sweeping boldly FORWARD & slightly out
    m.sym_cube("head", 8.8, 23.8, -28.4, 2.3, 2.2, 7.4, role="horn", rotation=(-10, -18, -8))
    # Segment 3: sharp dark-tipped horn points curving UPWARD & slightly inward!
    m.sym_cube("head", 7.8, 25.8, -33.6, 1.7, 1.7, 6.2, role="horn", inflate=-0.14, rotation=(-40, 14, 0), tag="tip")

    # Lower jaw
    m.cube("jaw", (-2.4, 16.0, -29.2), (4.8, 2.0, 9.6), role="body", tag="muzzle")

    # Slender hanging cow tail ending in bushy dark switch
    m.cube("tail_1", (-1.1, 20.0, 11.8), (2.2, 2.0, 8.6), role="body", inflate=-0.1)
    m.cube("tail_2", (-1.0, 20.0, 19.8), (2.0, 1.8, 6.2), role="body", inflate=-0.15)
    m.cube("tail_2", (-1.5, 19.6, 25.2), (3.0, 2.6, 4.4), role="mane")        # bushy tail switch

    # Sturdy bovine legs + cloven hooves
    for side, u_bn, l_bn, f_bn in (
        (1, "front_leg_right", "front_lower_right", "front_foot_right"),
        (-1, "front_leg_left", "front_lower_left", "front_foot_left"),
    ):
        cx = side * 5.5
        m.cube(u_bn, (cx - 2.3, 9.2, -11.4), (4.6, 8.2, 5.2), role="body")
        m.cube(l_bn, (cx - 1.6, 2.4, -10.5), (3.2, 7.4, 3.4), role="body")
        m.cube(f_bn, (cx - 1.6, 1.1, -10.5), (3.2, 1.6, 3.2), role="body")
        m.cube(f_bn, (cx - 1.8, 0.0, -11.0), (3.6, 1.5, 3.8), role="hoof")

    for side, u_bn, l_bn, f_bn in (
        (1, "hind_leg_right", "hind_shin_right", "hind_foot_right"),
        (-1, "hind_leg_left", "hind_shin_left", "hind_foot_left"),
    ):
        cx = side * 5.5
        m.cube(u_bn, (cx - 2.4, 9.6, 6.6), (4.8, 8.6, 6.0), role="body")
        m.cube(l_bn, (cx - 1.6, 1.9, 8.0), (3.2, 8.4, 3.4), role="body")
        m.cube(f_bn, (cx - 1.6, 0.9, 7.9), (3.2, 1.3, 3.2), role="body")
        m.cube(f_bn, (cx - 1.8, 0.0, 7.3), (3.6, 1.4, 3.8), role="hoof")

    m.pack_uvs()

    male = Palette(
        dorsal=hex_rgb("#31241c"), primary=hex_rgb("#47352a"), secondary=hex_rgb("#684d3b"),
        belly=hex_rgb("#d8c8a2"), dark=hex_rgb("#1c1511"), horn=hex_rgb("#e4dac0"),
        accent=hex_rgb("#6a5850"), eye_iris=hex_rgb("#d49232"), pattern="aurochs", seed=701,
    )
    female = Palette(
        dorsal=hex_rgb("#5e3622"), primary=hex_rgb("#7d4b31"), secondary=hex_rgb("#9e6545"),
        belly=hex_rgb("#e0cfa9"), dark=hex_rgb("#2b1910"), horn=hex_rgb("#e5dcc4"),
        accent=hex_rgb("#7d665c"), eye_iris=hex_rgb("#d49a3a"), pattern="aurochs", seed=702,
    )
    juvenile = Palette(
        dorsal=hex_rgb("#7c4d30"), primary=hex_rgb("#9c6542"), secondary=hex_rgb("#ba825c"),
        belly=hex_rgb("#e6d8b8"), dark=hex_rgb("#3b2416"), horn=hex_rgb("#eae2cc"),
        accent=hex_rgb("#8f756a"), eye_iris=hex_rgb("#dba444"), pattern="aurochs", seed=703,
    )
    redbull = Palette(
        dorsal=hex_rgb("#5e2218"), primary=hex_rgb("#823223"), secondary=hex_rgb("#a84932"),
        belly=hex_rgb("#e4cca0"), dark=hex_rgb("#29100c"), horn=hex_rgb("#ebdfc4"),
        accent=hex_rgb("#7a554c"), eye_iris=hex_rgb("#e89a24"), pattern="aurochs", seed=704,
    )
    pals = {
        "male": male,
        "female": female,
        "male_sleeping": Palette(**{**male.__dict__, "is_sleeping": True}),
        "female_sleeping": Palette(**{**female.__dict__, "is_sleeping": True}),
        "juvenile": juvenile,
        "skeleton": make_skeleton_palette(705),
        "red_wildbull": redbull,
    }
    return m, pals


def build_haasts_eagle() -> Tuple[ModelBuilder, Dict[str, Palette]]:
    """76 sculpted cubes, 256x256. Preserves exact 16 bones & pivots of haasts_eagle.
    True giant apex eagle: barrel feathered breast, golden nape ruff, fierce hooked raptor beak + brow,
    cambered multi-tiered feathered wings with splayed individual primary wingtips, fanned 5-feather tail,
    feathered trousers + yellow scaly legs with 4 black curved talons."""
    m = ModelBuilder("haasts_eagle", 256, 256, visible_w=6.5, visible_h=3.0)
    m.bone("root", None, (0, 0, 0))
    m.bone("body", "root", (0, 14.5, 0.0), rotation=(18, 0, 0))
    m.bone("neck", "body", (0, 15.5, -6.5), rotation=(-28, 0, 0))
    m.bone("head", "neck", (0, 18.5, -10.5), rotation=(16, 0, 0))
    m.bone("jaw", "head", (0, 17.0, -11.0))
    m.bone("tail_1", "body", (0, 14.5, 8.5), rotation=(-14, 0, 0))
    m.bone("wing_inner_right", "body", (4.5, 16.0, -4.0), rotation=(0, 8, -8))
    m.bone("wing_outer_right", "wing_inner_right", (20.5, 16.0, -4.0), rotation=(0, 10, 6))
    m.bone("wing_inner_left", "body", (-4.5, 16.0, -4.0), rotation=(0, -8, 8))
    m.bone("wing_outer_left", "wing_inner_left", (-20.5, 16.0, -4.0), rotation=(0, -10, -6))
    m.bone("hind_leg_right", "body", (3.0, 13.0, 1.5), rotation=(-16, 0, 0))
    m.bone("hind_shin_right", "hind_leg_right", (3.0, 7.0, 1.5), rotation=(12, 0, 0))
    m.bone("hind_foot_right", "hind_shin_right", (3.0, 1.5, 1.5), rotation=(-14, 0, 0))
    m.bone("hind_leg_left", "body", (-3.0, 13.0, 1.5), rotation=(-16, 0, 0))
    m.bone("hind_shin_left", "hind_leg_left", (-3.0, 7.0, 1.5), rotation=(12, 0, 0))
    m.bone("hind_foot_left", "hind_shin_left", (-3.0, 1.5, 1.5), rotation=(-14, 0, 0))

    # Deep barrel-chested eagle torso with feathered keel breast & sculpted mantle back
    m.cube("body", (-4.5, 10.6, -7.2), (9.0, 7.8, 15.2), role="body")
    m.cube("body", (-3.6, 17.6, -6.5), (7.2, 1.8, 13.6), role="body")         # rounded mantle back
    m.cube("body", (-3.8, 9.4, -7.8), (7.6, 3.2, 11.2), role="body", tag="breast")  # protruding streaked breast keel
    m.cube("body", (-2.8, 10.4, -8.8), (5.6, 5.2, 2.2), role="body", tag="breast")  # proud chest front
    m.cube("body", (-3.2, 11.6, 7.2), (6.4, 5.4, 3.2), role="body")           # tapered rump

    # Proud feathered eagle neck ruff (golden-hackled collar!)
    m.cube("neck", (-3.3, 14.0, -11.8), (6.6, 5.8, 6.6), role="body", tag="ruff")
    m.cube("neck", (-2.6, 13.4, -12.2), (5.2, 4.6, 1.6), role="body", tag="breast")
    m.cube("neck", (-2.5, 18.8, -11.0), (5.0, 1.6, 5.2), role="body", tag="ruff")

    # Fierce Haast's Eagle head: overhanging angry brow ridges, bright yellow cere, deep curved hooked beak!
    m.cube("head", (-2.8, 17.2, -15.6), (5.6, 4.6, 6.2), role="body", tag="eye_head")
    m.cube("head", (-2.2, 21.2, -15.0), (4.4, 1.3, 5.4), role="body", tag="ruff")   # flat fierce crown
    # Angry overhanging supraorbital raptor brow ridges!
    m.sym_cube("head", 2.9, 20.2, -15.5, 1.1, 1.1, 3.8, role="body", inflate=-0.18, rotation=(0, 8, -10))
    # Bright yellow cere at beak base
    m.cube("head", (-1.8, 18.2, -17.5), (3.6, 2.6, 2.2), role="beak", tag="cere")
    # Deep heavy hooked raptor upper beak
    m.cube("head", (-1.4, 17.8, -20.6), (2.8, 2.8, 3.6), role="beak")
    m.cube("head", (-1.1, 16.4, -22.2), (2.2, 2.6, 2.2), role="beak", inflate=-0.16,
           pivot=(0, 18.6, -20.2), rotation=(28, 0, 0))                       # razor curved hook tip!
    # Lower beak mandible
    m.cube("jaw", (-1.2, 16.6, -19.8), (2.4, 1.5, 5.8), role="beak", inflate=-0.15)

    # Broad 5-feather fanned barred eagle tail!
    for yaw in (-24, -12, 0, 12, 24):
        m.cube("tail_1", (-1.5, 13.6, 8.2), (3.0, 1.2, 13.2), role="tail_feather", inflate=-0.18,
               pivot=(0, 14.2, 8.5), rotation=(0, yaw, 0))

    # Cambered multi-tiered feathered eagle wings with SPLAYED individual primary wingtip feathers!
    for side, in_bn, out_bn in (
        (1, "wing_inner_right", "wing_outer_right"),
        (-1, "wing_inner_left", "wing_outer_left"),
    ):
        mir = side < 0
        # Inner wing: thick cambered leading-edge bone + layered coverts + broad secondary flight feathers
        ox_arm = 4.2 if side > 0 else -20.8
        m.cube(in_bn, (ox_arm, 15.4, -6.2), (16.6, 2.4, 3.4), role="wing_feather", mirror=mir, tag="covert")
        m.cube(in_bn, (ox_arm, 15.2, -3.2), (16.4, 1.6, 4.6), role="wing_feather", inflate=-0.08, mirror=mir, tag="covert")
        m.cube(in_bn, (ox_arm + (0.6 if side > 0 else 0.2), 14.9, 1.0), (15.8, 1.2, 6.2),
               role="wing_feather", inflate=-0.18, mirror=mir, tag="primary")
        # Outer wing: tapered wrist/hand + 5 splayed slotted primary wingtip feathers (classic soaring eagle!)
        ox_hand = 20.0 if side > 0 else -33.5
        m.cube(out_bn, (ox_hand, 15.4, -5.8), (13.5, 1.9, 3.2), role="wing_feather", mirror=mir, tag="covert")
        m.cube(out_bn, (ox_hand, 15.1, -2.8), (13.0, 1.3, 4.8), role="wing_feather", inflate=-0.14, mirror=mir, tag="primary")
        # 5 splayed individual finger-like primary feathers at wingtip!
        for fi, (ang_y, flen, z_off) in enumerate((
            (-16, 8.5, -5.2), (-6, 10.2, -3.4), (5, 10.6, -1.4), (16, 9.6, 0.8), (27, 8.0, 2.8)
        )):
            fx = 32.5 if side > 0 else -(32.5 + flen)
            m.cube(out_bn, (fx, 15.1, z_off), (flen, 1.1, 2.0), role="wing_feather", inflate=-0.22,
                   mirror=mir, tag="tip",
                   pivot=(side * 32.5, 15.6, z_off + 1.0), rotation=(0, side * ang_y, side * (-4 + fi * 1.5)))

    # Heavily feathered raptor thighs ("trousers") + yellow scaly shins + 4 curved black talons!
    for side, u_bn, l_bn, f_bn in (
        (1, "hind_leg_right", "hind_shin_right", "hind_foot_right"),
        (-1, "hind_leg_left", "hind_shin_left", "hind_foot_left"),
    ):
        cx = side * 3.0
        m.cube(u_bn, (cx - 1.9, 6.8, -0.6), (3.8, 6.8, 4.2), role="body")    # feathered thigh trousers
        m.cube(l_bn, (cx - 1.1, 1.6, 0.4), (2.2, 5.8, 2.2), role="body", tag="leg_scale")  # yellow scaly shin
        m.cube(f_bn, (cx - 1.3, 0.4, 0.2), (2.6, 1.4, 2.6), role="body", tag="leg_scale")  # foot hub
        # 3 forward toes + 1 rear hallux toe, each with a sharp black curved talon!
        for tx, yaw in ((-1.1, 20), (0.0, 0), (1.1, -20)):
            m.cube(f_bn, (cx + tx - 0.55, 0.2, -2.4), (1.1, 1.1, 2.8), role="body", inflate=-0.16,
                   tag="leg_scale", pivot=(cx + tx, 0.7, 0.2), rotation=(0, yaw, 0))
            m.cube(f_bn, (cx + tx - 0.5, 0.0, -4.0), (1.0, 1.3, 2.0), role="talon", inflate=-0.24,
                   pivot=(cx + tx, 0.6, -2.2), rotation=(28, yaw, 0))
        # Rear hallux talon
        m.cube(f_bn, (cx - 0.55, 0.2, 2.4), (1.1, 1.1, 2.4), role="body", inflate=-0.16, tag="leg_scale")
        m.cube(f_bn, (cx - 0.5, 0.0, 4.2), (1.0, 1.3, 2.0), role="talon", inflate=-0.24,
               pivot=(cx, 0.6, 4.4), rotation=(-26, 0, 0))

    m.pack_uvs()

    male = Palette(
        dorsal=hex_rgb("#2e241e"), primary=hex_rgb("#48382c"), secondary=hex_rgb("#7c5d3a"),
        belly=hex_rgb("#dfd4be"), dark=hex_rgb("#181310"), horn=hex_rgb("#d4c8ae"),
        accent=hex_rgb("#e5b126"), eye_iris=hex_rgb("#f0b524"), pattern="eagle", seed=801,
    )
    female = Palette(
        dorsal=hex_rgb("#392d25"), primary=hex_rgb("#564436"), secondary=hex_rgb("#8c6b45"),
        belly=hex_rgb("#e5dbc6"), dark=hex_rgb("#1f1814"), horn=hex_rgb("#d9ceba"),
        accent=hex_rgb("#e0ac28"), eye_iris=hex_rgb("#eba822"), pattern="eagle", seed=802,
    )
    juvenile = Palette(
        dorsal=hex_rgb("#4d3d31"), primary=hex_rgb("#6e5846"), secondary=hex_rgb("#9e805d"),
        belly=hex_rgb("#ebe2cf"), dark=hex_rgb("#2b221b"), horn=hex_rgb("#e0d6c2"),
        accent=hex_rgb("#d9ab3a"), eye_iris=hex_rgb("#c98d28"), pattern="eagle", seed=803,
    )
    sovereign = Palette(
        dorsal=hex_rgb("#3b2816"), primary=hex_rgb("#6b4922"), secondary=hex_rgb("#c89632"),
        belly=hex_rgb("#f5e8c2"), dark=hex_rgb("#1e140a"), horn=hex_rgb("#f0dfae"),
        accent=hex_rgb("#f5be22"), eye_iris=hex_rgb("#ffcf2e"), pattern="eagle", seed=804,
    )
    pals = {
        "male": male,
        "female": female,
        "male_sleeping": Palette(**{**male.__dict__, "is_sleeping": True}),
        "female_sleeping": Palette(**{**female.__dict__, "is_sleeping": True}),
        "juvenile": juvenile,
        "skeleton": make_skeleton_palette(805),
        "golden_sovereign": sovereign,
    }
    return m, pals


def build_archaeopteryx() -> Tuple[ModelBuilder, Dict[str, Palette]]:
    """66 sculpted cubes, 128x128. Preserves exact 19 bones & pivots of archaeopteryx.
    Sleek feathered Jurassic proto-bird: toothed snout + head crest, naturally angled feathered wings
    with 3 clawed wing-fingers, long symmetrical frond-feathered tail, clean slate-teal/cream/chestnut plumage."""
    m = ModelBuilder("archaeopteryx", 128, 128, visible_w=3.2, visible_h=1.8)
    m.bone("root", None, (0, 0, 0))
    m.bone("body", "root", (0, 10.9, 0.0), rotation=(8, 0, 0))
    m.bone("neck", "body", (0, 10.4, -4.5), rotation=(-34, 0, 0))
    m.bone("head", "neck", (0, 12.9, -8.5), rotation=(28, 0, 0))
    m.bone("jaw", "head", (0, 11.9, -9.0))
    m.bone("tail_1", "body", (0, 10.9, 4.0), rotation=(-8, 0, 0))
    m.bone("tail_2", "tail_1", (0, 10.9, 12.0), rotation=(-4, 0, 0))
    m.bone("wing_inner_right", "body", (2.0, 11.4, -2.5), rotation=(2, 12, -10))
    m.bone("wing_outer_right", "wing_inner_right", (9.0, 11.4, -2.5), rotation=(2, 14, 8))
    m.bone("wing_inner_left", "body", (-2.0, 11.4, -2.5), rotation=(2, -12, 10))
    m.bone("wing_outer_left", "wing_inner_left", (-9.0, 11.4, -2.5), rotation=(2, -14, -8))
    m.bone("hind_leg_right", "root", (2.0, 10.4, 0.5), rotation=(-14, 0, 0))
    m.bone("hind_shin_right", "hind_leg_right", (2.0, 7.1, 0.5), rotation=(24, 0, 0))
    m.bone("hind_ankle_right", "hind_shin_right", (2.0, 3.5, 0.5), rotation=(-18, 0, 0))
    m.bone("hind_foot_right", "hind_ankle_right", (2.0, 0.3, 0.5), rotation=(8, 0, 0))
    m.bone("hind_leg_left", "root", (-2.0, 10.4, 0.5), rotation=(-14, 0, 0))
    m.bone("hind_shin_left", "hind_leg_left", (-2.0, 7.1, 0.5), rotation=(24, 0, 0))
    m.bone("hind_ankle_left", "hind_shin_left", (-2.0, 3.5, 0.5), rotation=(-18, 0, 0))
    m.bone("hind_foot_left", "hind_ankle_left", (-2.0, 0.3, 0.5), rotation=(8, 0, 0))

    # Lean feathered dinosaur-bird torso
    m.cube("body", (-2.2, 8.8, -4.6), (4.4, 4.4, 8.8), role="body")
    m.cube("body", (-1.6, 12.8, -4.0), (3.2, 1.1, 7.6), role="body")          # arched back
    m.cube("body", (-1.7, 8.0, -4.4), (3.4, 1.3, 7.2), role="belly")          # keeled breast

    # S-curved feathered neck
    m.cube("neck", (-1.4, 10.0, -8.8), (2.8, 3.4, 5.2), role="body")
    m.cube("neck", (-1.0, 12.8, -8.2), (2.0, 1.1, 4.2), role="body", inflate=-0.1)

    # Delicate toothed Archaeopteryx head + swept crown feather crest!
    m.cube("head", (-1.5, 11.8, -11.6), (3.0, 2.8, 3.6), role="body", tag="eye_head")
    m.cube("head", (-1.0, 12.2, -14.6), (2.0, 1.8, 3.4), role="body")         # slender dino-bird snout
    m.cube("head", (-1.0, 13.8, -11.4), (2.0, 1.3, 3.6), role="wing_feather", inflate=-0.18,
           tag="covert", pivot=(0, 14.2, -10.5), rotation=(-18, 0, 0))        # swept head plume crest!
    # Tiny toothed upper jaw edge
    m.cube("jaw", (-1.0, 11.2, -14.2), (2.0, 1.1, 5.4), role="belly", inflate=-0.18)

    # Naturally angled feathered wings with 3 CLAWED WING-FINGERS at the wrist!
    for side, in_bn, out_bn in (
        (1, "wing_inner_right", "wing_outer_right"),
        (-1, "wing_inner_left", "wing_outer_left"),
    ):
        mir = side < 0
        # Inner feathered wing arm + layered coverts + secondary feathers
        ox1 = 1.8 if side > 0 else -9.2
        m.cube(in_bn, (ox1, 11.0, -3.8), (7.4, 1.4, 2.4), role="wing_feather", mirror=mir, tag="covert")
        m.cube(in_bn, (ox1, 10.8, -1.6), (7.2, 1.1, 4.4), role="wing_feather", inflate=-0.2, mirror=mir)
        # Outer wing primaries + swept wingtip
        ox2 = 8.8 if side > 0 else -16.6
        m.cube(out_bn, (ox2, 11.0, -3.5), (7.8, 1.2, 2.6), role="wing_feather", inflate=-0.14, mirror=mir, tag="covert")
        m.cube(out_bn, (ox2 + (0.6 if side > 0 else -0.4), 10.8, -1.2), (7.6, 1.1, 4.4),
               role="wing_feather", inflate=-0.24, mirror=mir)
        # Splayed primary tip feathers
        fx = 15.8 if side > 0 else -19.8
        m.cube(out_bn, (fx, 10.9, -2.6), (4.0, 1.0, 2.2), role="wing_feather", inflate=-0.26, mirror=mir,
               pivot=(side * 15.8, 11.4, -1.8), rotation=(0, side * -10, 0))
        m.cube(out_bn, (fx, 10.8, -0.4), (4.2, 1.0, 2.2), role="wing_feather", inflate=-0.26, mirror=mir,
               pivot=(side * 15.8, 11.3, 0.4), rotation=(0, side * 12, 0))
        # Iconic 3 clawed wing-fingers poking forward from the wrist joint!
        for wi, z_w in enumerate((-4.6, -4.3, -3.9)):
            wx = 8.6 + wi * 0.6 if side > 0 else -(9.6 + wi * 0.6)
            m.cube(out_bn, (wx, 11.1, z_w), (1.0, 1.0, 2.0), role="claw", inflate=-0.30, mirror=mir,
                   pivot=(side * 9.0, 11.4, -3.5), rotation=(12, side * (-14 + wi * 10), 0))

    # Long bony feathered frond tail (symmetrical paired feather vanes + rounded fan tip!)
    m.cube("tail_1", (-1.1, 10.0, 3.8), (2.2, 2.0, 8.6), role="body")
    m.sym_cube("tail_1", 2.2, 10.4, 4.8, 2.4, 1.0, 7.6, role="wing_feather", inflate=-0.24, rotation=(0, 8, 0))
    m.cube("tail_2", (-0.9, 10.2, 11.8), (1.8, 1.4, 9.2), role="body", inflate=-0.12)
    m.sym_cube("tail_2", 2.4, 10.4, 12.4, 2.8, 1.0, 8.8, role="wing_feather", inflate=-0.24, rotation=(0, 10, 0))
    m.cube("tail_2", (-2.2, 10.4, 20.2), (4.4, 1.0, 3.8), role="tail_feather", inflate=-0.24)  # frond tail tip

    # Slender feathered theropod-bird legs + raised sickle inner claw!
    for side, u_bn, s_bn, a_bn, f_bn in (
        (1, "hind_leg_right", "hind_shin_right", "hind_ankle_right", "hind_foot_right"),
        (-1, "hind_leg_left", "hind_shin_left", "hind_ankle_left", "hind_foot_left"),
    ):
        cx = side * 2.0
        m.cube(u_bn, (cx - 1.1, 6.8, -0.7), (2.2, 4.0, 2.6), role="body")     # feathered thigh
        m.cube(s_bn, (cx - 0.8, 3.4, -0.3), (1.6, 4.0, 1.6), role="dark", inflate=-0.12)
        m.cube(a_bn, (cx - 0.7, 0.4, -0.2), (1.4, 3.4, 1.4), role="dark", inflate=-0.18)
        m.cube(f_bn, (cx - 0.9, 0.0, -2.0), (1.8, 1.0, 2.8), role="dark", inflate=-0.18)
        # Small raised sickle inner claw
        ix = cx - 0.9 if side > 0 else cx - 0.1
        m.cube(f_bn, (ix, 0.5, -2.2), (1.0, 1.2, 1.6), role="claw", inflate=-0.30,
               pivot=(ix + 0.5, 0.8, -1.0), rotation=(-34, 0, 0))

    m.pack_uvs()

    male = Palette(
        dorsal=hex_rgb("#1f2e36"), primary=hex_rgb("#2e4852"), secondary=hex_rgb("#8c4327"),
        belly=hex_rgb("#e4dac4"), dark=hex_rgb("#161b20"), horn=hex_rgb("#d6cbb4"),
        accent=hex_rgb("#3e7a78"), eye_iris=hex_rgb("#e8a828"), pattern="archaeopteryx", seed=901,
    )
    female = Palette(
        dorsal=hex_rgb("#36352e"), primary=hex_rgb("#4f5449"), secondary=hex_rgb("#8a5838"),
        belly=hex_rgb("#e5ddca"), dark=hex_rgb("#1f201c"), horn=hex_rgb("#dbd2be"),
        accent=hex_rgb("#5a7463"), eye_iris=hex_rgb("#de9f32"), pattern="archaeopteryx", seed=902,
    )
    juvenile = Palette(
        dorsal=hex_rgb("#4c463b"), primary=hex_rgb("#686153"), secondary=hex_rgb("#9e6e4a"),
        belly=hex_rgb("#ece4d2"), dark=hex_rgb("#2c2822"), horn=hex_rgb("#e2d9c6"),
        accent=hex_rgb("#78806f"), eye_iris=hex_rgb("#d4a442"), pattern="archaeopteryx", seed=903,
    )
    raven = Palette(
        dorsal=hex_rgb("#191b22"), primary=hex_rgb("#292e3b"), secondary=hex_rgb("#c4922c"),
        belly=hex_rgb("#e8d49c"), dark=hex_rgb("#101217"), horn=hex_rgb("#e6d8b4"),
        accent=hex_rgb("#dfb03b"), eye_iris=hex_rgb("#f5c230"), pattern="archaeopteryx", seed=904,
    )
    pals = {
        "male": male,
        "female": female,
        "male_sleeping": Palette(**{**male.__dict__, "is_sleeping": True}),
        "female_sleeping": Palette(**{**female.__dict__, "is_sleeping": True}),
        "juvenile": juvenile,
        "skeleton": make_skeleton_palette(905),
        "raven_gold": raven,
    }
    return m, pals


def build_hallucigenia() -> Tuple[ModelBuilder, Dict[str, Palette]]:
    """70 sculpted cubes, 128x128. Preserves exact 20 bones & pivots of hallucigenia.
    Organic segmented Cambrian worm body, delicate slender neck + head with oral tentacles,
    7 pairs of sleek V-angled tapering ivory dorsal spines (no fence posts!), 7 pairs of clawed lobopod legs."""
    m = ModelBuilder("hallucigenia", 128, 128, visible_w=2.5, visible_h=2.0)
    m.bone("root", None, (0, 0, 0))
    m.bone("body", "root", (0, 8.8, -1.5))
    m.bone("neck", "body", (0, 8.8, -9.0), rotation=(-12, 0, 0))
    m.bone("head", "neck", (0, 8.8, -14.5), rotation=(10, 0, 0))
    m.bone("tail_1", "body", (0, 8.8, 5.5))
    m.bone("tail_2", "tail_1", (0, 8.8, 16.0), rotation=(-8, 0, 0))

    leg_specs = [
        ("leg_1", "body",   -7.0),
        ("leg_2", "body",   -3.5),
        ("leg_3", "body",    0.0),
        ("leg_4", "body",    3.5),
        ("leg_5", "tail_1",  7.0),
        ("leg_6", "tail_1", 10.5),
        ("leg_7", "tail_1", 14.0),
    ]
    for lname, parent, zpos in leg_specs:
        m.bone(f"{lname}_right", parent, (1.5, 7.8, zpos))
        m.bone(f"{lname}_left",  parent, (-1.5, 7.8, zpos))

    # Rounded segmented tubular body (core + 4 slightly swollen organic rings over leg pairs 1..4)
    m.cube("body", (-1.8, 7.4, -9.2), (3.6, 3.0, 15.2), role="body")
    m.cube("body", (-1.3, 10.0, -8.8), (2.6, 1.0, 14.4), role="body", inflate=-0.1)
    for zpos in (-7.0, -3.5, 0.0, 3.5):
        m.cube("body", (-2.1, 7.2, zpos - 1.2), (4.2, 3.2, 2.4), role="body", inflate=-0.12)  # organic segment swell
        # Sleek 2-segment tapering V-angled ivory dorsal spines!
        for side in (1, -1):
            cx = side * 1.4
            m.cube("body", (cx - 0.55, 10.0, zpos - 0.55), (1.1, 5.6, 1.1), role="spine", inflate=-0.24,
                   pivot=(cx, 10.0, zpos), rotation=(4, 0, side * -22))
            m.cube("body", (cx + side * 1.9 - 0.5, 14.8, zpos - 0.5), (1.0, 4.8, 1.0), role="spine", inflate=-0.34,
                   pivot=(cx + side * 1.9, 14.8, zpos), rotation=(8, 0, side * -28))

    # Slender flexible neck + delicate ventral neck tentacles!
    m.cube("neck", (-1.2, 7.8, -15.0), (2.4, 2.2, 6.2), role="body")
    for zt in (-11.2, -13.2):
        m.sym_cube("neck", 1.1, 5.0, zt - 0.5, 1.0, 3.4, 1.0, role="body", inflate=-0.32, rotation=(-10, 0, -14))

    # Small rounded Cambrian head with simple eyes + oral mouth ring
    m.cube("head", (-1.4, 7.6, -19.2), (2.8, 2.6, 4.8), role="body", tag="eye_head")
    m.cube("head", (-1.0, 7.9, -20.2), (2.0, 1.8, 1.4), role="accent", inflate=-0.15)  # anterior mouth ring

    # Tail 1 (segments 5..7) + 3 pairs of sleek tapering dorsal spines!
    m.cube("tail_1", (-1.7, 7.5, 5.2), (3.4, 2.8, 11.2), role="body")
    m.cube("tail_1", (-1.2, 9.9, 5.6), (2.4, 1.0, 10.4), role="body", inflate=-0.12)
    for zpos, sh in ((7.0, 5.2), (10.5, 4.6), (14.0, 3.8)):
        m.cube("tail_1", (-2.0, 7.3, zpos - 1.1), (4.0, 3.0, 2.2), role="body", inflate=-0.14)
        for side in (1, -1):
            cx = side * 1.3
            m.cube("tail_1", (cx - 0.55, 9.9, zpos - 0.55), (1.1, sh, 1.1), role="spine", inflate=-0.24,
                   pivot=(cx, 9.9, zpos), rotation=(-6, 0, side * -22))
            m.cube("tail_1", (cx + side * 1.7 - 0.5, 9.6 + sh * 0.85, zpos - 0.5), (1.0, sh * 0.8, 1.0),
                   role="spine", inflate=-0.34,
                   pivot=(cx + side * 1.7, 9.6 + sh * 0.85, zpos), rotation=(-10, 0, side * -28))

    # Tapered curled rear tail tip
    m.cube("tail_2", (-1.2, 7.8, 15.8), (2.4, 2.2, 4.2), role="body")
    m.cube("tail_2", (-0.8, 8.2, 19.4), (1.6, 1.4, 2.8), role="body", inflate=-0.18)

    # 7 pairs of slender segmented lobopod legs + tiny paired tips touching Y=0!
    for lname, _, zpos in leg_specs:
        for side, suf in ((1, "right"), (-1, "left")):
            bn = f"{lname}_{suf}"
            cx = side * 1.5
            m.cube(bn, (cx - 0.55, 3.8, zpos - 0.55), (1.1, 4.4, 1.1), role="body", inflate=-0.20,
                   pivot=(cx, 7.8, zpos), rotation=(0, 0, side * -12))
            m.cube(bn, (cx + side * 0.6 - 0.5, 0.2, zpos - 0.5), (1.0, 4.0, 1.0), role="body", inflate=-0.28,
                   pivot=(cx + side * 0.6, 4.0, zpos), rotation=(0, 0, side * -4))
            m.cube(bn, (cx + side * 0.7 - 0.5, 0.0, zpos - 0.7), (1.0, 1.0, 1.2), role="claw", inflate=-0.32)

    m.pack_uvs()

    male = Palette(
        dorsal=hex_rgb("#5e2854"), primary=hex_rgb("#87447a"), secondary=hex_rgb("#b875a8"),
        belly=hex_rgb("#e4b9c8"), dark=hex_rgb("#2e132b"), horn=hex_rgb("#f4efe0"),
        accent=hex_rgb("#c78e70"), eye_iris=hex_rgb("#1c141c"), pattern="hallu", seed=1001,
    )
    female = Palette(
        dorsal=hex_rgb("#6e355e"), primary=hex_rgb("#9b5888"), secondary=hex_rgb("#c98bb6"),
        belly=hex_rgb("#ecd0da"), dark=hex_rgb("#381931"), horn=hex_rgb("#f7f2e6"),
        accent=hex_rgb("#d49c80"), eye_iris=hex_rgb("#1e161e"), pattern="hallu", seed=1002,
    )
    juvenile = Palette(
        dorsal=hex_rgb("#824874"), primary=hex_rgb("#b0729f"), secondary=hex_rgb("#d8a4c8"),
        belly=hex_rgb("#f2dde4"), dark=hex_rgb("#45233e"), horn=hex_rgb("#faf5ea"),
        accent=hex_rgb("#dfa990"), eye_iris=hex_rgb("#261c26"), pattern="hallu", seed=1003,
    )
    cyan = Palette(
        dorsal=hex_rgb("#184f63"), primary=hex_rgb("#2a8298"), secondary=hex_rgb("#6ad0dc"),
        belly=hex_rgb("#c8f2f5"), dark=hex_rgb("#0c2836"), horn=hex_rgb("#e8fcfc"),
        accent=hex_rgb("#49b4c4"), eye_iris=hex_rgb("#122630"), pattern="hallu", seed=1004,
    )
    pals = {
        "male": male,
        "female": female,
        "male_sleeping": Palette(**{**male.__dict__, "is_sleeping": True}),
        "female_sleeping": Palette(**{**female.__dict__, "is_sleeping": True}),
        "juvenile": juvenile,
        "skeleton": make_skeleton_palette(1005),
        "ethereal_cyan": cyan,
    }
    return m, pals


# ---------------------------------------------------------------------------
# Entry Point: Export .geo.json + All 7 Texture Variants per Species
# ---------------------------------------------------------------------------

BUILDERS: List[Tuple[str, Callable[[], Tuple[ModelBuilder, Dict[str, Palette]]]]] = [
    ("stellers_sea_cow", build_stellers_sea_cow),
    ("great_auk", build_great_auk),
    ("titanoboa", build_titanoboa),
    ("arapaima", build_arapaima),
    ("megatherium", build_megatherium),
    ("quagga", build_quagga),
    ("aurochs", build_aurochs),
    ("haasts_eagle", build_haasts_eagle),
    ("archaeopteryx", build_archaeopteryx),
    ("hallucigenia", build_hallucigenia),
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
            img = paint_texture(builder, palettes[key])
            out_path = ROOT / rel_path
            out_path.parent.mkdir(parents=True, exist_ok=True)
            img.save(out_path)

        # Verify animated bone coverage against .animation.json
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
