"""Generate redesigned botanical/paleobotanical 3D block models, custom bark/plank/leaf/sapling & 3D plant textures for all 30 flora families (66 blocks)."""
import argparse
import json
import math
from pathlib import Path
import random
import sys
import zipfile
import numpy as np
from PIL import Image, ImageDraw, ImageFont

TOOLS_DIR = Path(__file__).resolve().parent
if str(TOOLS_DIR) not in sys.path:
    sys.path.insert(0, str(TOOLS_DIR))

from generate_expansion import ASSET, CONFIG, DATA, OUT, loot, recipe, rid, write  # noqa: E402

VANILLA = zipfile.ZipFile(next((TOOLS_DIR.parent / "build/moddev/artifacts").glob("*client-extra*")))
VALID_ANGLES = {-45.0, -22.5, 0.0, 22.5, 45.0}

DISPLAY_3D = {
    "gui": {"rotation": [28, 45, 0], "translation": [0, 1.5, 0], "scale": [0.76, 0.76, 0.76]},
    "ground": {"rotation": [0, 0, 0], "translation": [0, 2, 0], "scale": [0.46, 0.46, 0.46]},
    "fixed": {"rotation": [0, 0, 0], "translation": [0, 0, 0], "scale": [0.68, 0.68, 0.68]},
    "thirdperson_righthand": {"rotation": [65, 45, 0], "translation": [0, 2.5, 0], "scale": [0.5, 0.5, 0.5]},
    "firstperson_righthand": {"rotation": [0, 45, 0], "translation": [0, 2, 0], "scale": [0.56, 0.56, 0.56]},
}


def vanilla(path: str):
    return json.loads(VANILLA.read("data/minecraft/" + path + ".json"))


def tagged(registry: str, name: str, values, namespace="minecraft"):
    write(OUT / f"data/{namespace}/tags/{registry}/{name}.json", {"replace": False, "values": [rid(s) for s in values]})


def hex_rgba(h: str, a: int = 255):
    h = h.lstrip("#")
    return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16), a)


def shade(col, f: float):
    r, g, b, a = col
    return (max(0, min(255, int(r * f))), max(0, min(255, int(g * f))), max(0, min(255, int(b * f))), a)


class Atlas64:
    """64x64 RGBA texture atlas divided into a 4x4 grid of 16x16 tiles (4x4 UV units each)."""

    def __init__(self):
        self.img = Image.new("RGBA", (64, 64), (0, 0, 0, 0))
        self.d = ImageDraw.Draw(self.img)

    def uv(self, tx, ty, px0=0, py0=0, px1=16, py1=16):
        return [
            round(tx * 4.0 + px0 * 0.25, 4),
            round(ty * 4.0 + py0 * 0.25, 4),
            round(tx * 4.0 + px1 * 0.25, 4),
            round(ty * 4.0 + py1 * 0.25, 4),
        ]

    def uv_area(self, px0, py0, px1, py1):
        return [round(px0 * 0.25, 4), round(py0 * 0.25, 4), round(px1 * 0.25, 4), round(py1 * 0.25, 4)]

    def tile_fill(self, tx, ty, col):
        ox, oy = tx * 16, ty * 16
        self.d.rectangle((ox, oy, ox + 15, oy + 15), fill=col)

    def tile_rect(self, tx, ty, x0, y0, x1, y1, fill=None, outline=None):
        ox, oy = tx * 16, ty * 16
        self.d.rectangle((ox + x0, oy + y0, ox + x1, oy + y1), fill=fill, outline=outline)

    def tile_px(self, tx, ty, x, y, col):
        if 0 <= x < 16 and 0 <= y < 16:
            self.img.putpixel((tx * 16 + x, ty * 16 + y), col)

    def area_line(self, pts, fill, width=1):
        self.d.line(pts, fill=fill, width=width)

    def area_poly(self, pts, fill, outline=None):
        self.d.polygon(pts, fill=fill, outline=outline)

    def area_px(self, x, y, col):
        if 0 <= x < 64 and 0 <= y < 64:
            self.img.putpixel((x, y), col)


def face(uv, rot=0):
    f = {"texture": "#tex", "uv": uv}
    if rot:
        f["rotation"] = rot
    return f


def elem(frm, to, faces, rot=None):
    e = {"from": [round(v, 4) for v in frm], "to": [round(v, 4) for v in to], "faces": faces}
    if rot:
        ox, oy, oz = rot["origin"]
        e["rotation"] = {
            "origin": [round(ox, 4), round(oy, 4), round(oz, 4)],
            "axis": rot["axis"],
            "angle": float(rot["angle"]),
        }
        if rot.get("rescale"):
            e["rotation"]["rescale"] = True
    return e


def solid_box(frm, to, side_uv, top_uv=None, rot=None):
    top_uv = top_uv or side_uv
    return elem(frm, to, {
        "north": face(side_uv),
        "south": face(side_uv),
        "east": face(side_uv),
        "west": face(side_uv),
        "up": face(top_uv),
        "down": face(top_uv),
    }, rot=rot)


def card_ns(frm, to, uv, rot=None):
    return elem(frm, to, {"north": face(uv), "south": face(uv)}, rot=rot)


def card_ew(frm, to, uv, rot=None):
    return elem(frm, to, {"east": face(uv), "west": face(uv)}, rot=rot)


def card_ud(frm, to, uv, rot=None):
    return elem(frm, to, {"up": face(uv), "down": face(uv)}, rot=rot)


def crossed_cards(x0, y0, z0, x1, y1, z1, uv, center=(8, 8)):
    cx, cz = center
    mid_z0, mid_z1 = cz - 0.1, cz + 0.1
    return [
        card_ns([x0, y0, mid_z0], [x1, y1, mid_z1], uv, rot={"origin": [cx, y0, cz], "axis": "y", "angle": 45.0}),
        card_ns([x0, y0, mid_z0], [x1, y1, mid_z1], uv, rot={"origin": [cx, y0, cz], "axis": "y", "angle": -45.0}),
    ]


def validate_model(name: str, model: dict):
    valid_faces = {"north", "south", "east", "west", "up", "down"}
    elems = model.get("elements", [])
    assert elems, f"{name}: empty elements"
    for i, el in enumerate(elems):
        for axis in range(3):
            assert -16.0 <= el["from"][axis] <= el["to"][axis] <= 32.0, f"{name}#{i} bad bounds {el}"
        if "rotation" in el:
            assert el["rotation"]["angle"] in VALID_ANGLES, f"{name}#{i} invalid angle {el['rotation']['angle']}"
        for fk, fv in el["faces"].items():
            assert fk in valid_faces, f"{name}#{i} invalid face {fk}"
            u0, v0, u1, v1 = fv["uv"]
            assert 0.0 <= u0 <= 16.0 and 0.0 <= u1 <= 16.0 and 0.0 <= v0 <= 16.0 and 0.0 <= v1 <= 16.0, f"{name}#{i} bad uv"


# ==============================================================================
# PART A: 12 PREHISTORIC TREE GENERA (CUSTOM LOG, TOP, PLANKS, LEAVES, 3D SAPLING)
# ==============================================================================
TREE_SPECS = {
    "lepidodendron": {
        "preset": "pine", "height": 11,
        "bark_style": "diamond_scales", "bark": ("#424B2D", "#5E6D3E", "#7C8F52"),
        "heart": ("#93A864", "#6B7C43", "#49542D"), "planks": ("#8E8458", "#746B45", "#AC9F6E"),
        "leaf_style": "needle_cones", "leaf": ("#38722B", "#52983C", "#78BA54"), "accent": "#B88C46",
        "sapling": "spire_tuft",
    },
    "sigillaria": {
        "preset": "pine", "height": 9,
        "bark_style": "fluted_hex", "bark": ("#3B5828", "#507834", "#6D9944"),
        "heart": ("#7A9B50", "#597538", "#3B4F24"), "planks": ("#74884E", "#5C6D3C", "#8EA464"),
        "leaf_style": "plumes", "leaf": ("#327430", "#4A9E3E", "#72BE58"), "accent": "#C9B052",
        "sapling": "pom_pole",
    },
    "araucaria": {
        "preset": "acacia", "height": 8,
        "bark_style": "plated_rings", "bark": ("#423A34", "#5E544C", "#7B7066"),
        "heart": ("#C7A87C", "#A4865C", "#765D3D"), "planks": ("#B58F61", "#93714A", "#CEA979"),
        "leaf_style": "spiky_scales", "leaf": ("#1D4E26", "#2E6D36", "#468C48"), "accent": "#7AA852",
        "sapling": "pagoda",
    },
    "metasequoia": {
        "preset": "spruce", "height": 9,
        "bark_style": "fibrous_red", "bark": ("#5E3321", "#854930", "#A66446"),
        "heart": ("#C87A54", "#A45B3A", "#783E26"), "planks": ("#B36243", "#8E4A30", "#CD7D5B"),
        "leaf_style": "feathered_red", "leaf": ("#448C32", "#68B442", "#92D258"), "accent": "#C46232",
        "sapling": "cone_spire",
    },
    "ginkgo": {
        "preset": "oak", "height": 6,
        "bark_style": "furrowed_gray", "bark": ("#5E5850", "#80796F", "#9E968B"),
        "heart": ("#DEC998", "#BEA474", "#8E774E"), "planks": ("#CEB884", "#AD9666", "#E4CE9C"),
        "leaf_style": "fan_gold", "leaf": ("#4C8E38", "#6EB64C", "#E2C032"), "accent": "#F2AA2E",
        "sapling": "fan_tuft",
    },
    "williamsonia": {
        "preset": "acacia", "height": 4,
        "bark_style": "cycad_ochre", "bark": ("#4E381E", "#7B5B32", "#A47E46"),
        "heart": ("#D4B26A", "#AC8A48", "#7E622E"), "planks": ("#AA8448", "#8A6732", "#C49E5D"),
        "leaf_style": "cycad_flower", "leaf": ("#3D6E28", "#589238", "#76B04C"), "accent": "#F5C63D",
        "sapling": "forked_cycad",
    },
    "cycadeoidea": {
        "preset": "oak", "height": 1,
        "bark_style": "pineapple_buds", "bark": ("#4A3E32", "#6D5D4C", "#8C7862"),
        "heart": ("#C8BA8A", "#A49566", "#786C44"), "planks": ("#8A795E", "#6D5E47", "#A49275"),
        "leaf_style": "stiff_fronds", "leaf": ("#2C682A", "#468C3B", "#66AE50"), "accent": "#D4A042",
        "sapling": "barrel_crown",
    },
    "podocarpus": {
        "preset": "spruce", "height": 6,
        "bark_style": "stringy_tan", "bark": ("#5E4D38", "#8A7254", "#AD9270"),
        "heart": ("#D8BE74", "#B69A54", "#8A7238"), "planks": ("#C8AC66", "#A68B4C", "#DEC27C"),
        "leaf_style": "berry_straps", "leaf": ("#1F562E", "#307842", "#4C9A56"), "accent": "#E24462",
        "sapling": "dense_cone",
    },
    "wollemia": {
        "preset": "spruce", "height": 7,
        "bark_style": "coco_pops", "bark": ("#2C1D16", "#4A3124", "#6B4A37"),
        "heart": ("#C4A682", "#9C7E5C", "#70563C"), "planks": ("#6D4935", "#523525", "#885F47"),
        "leaf_style": "v_ranks", "leaf": ("#34702C", "#54983E", "#84C64E"), "accent": "#6CB24A",
        "sapling": "tiered_pine",
    },
    "glossopteris": {
        "preset": "cherry", "height": 6,
        "bark_style": "fissured_brown", "bark": ("#4A4035", "#6E6051", "#8B7C6A"),
        "heart": ("#C2AA84", "#9E8664", "#746044"), "planks": ("#968162", "#786549", "#B09A7A"),
        "leaf_style": "paddle_rosette", "leaf": ("#38722B", "#54963D", "#72B44E"), "accent": "#DAA038",
        "sapling": "rosette_whorl",
    },
    "cordaites": {
        "preset": "acacia", "height": 10,
        "bark_style": "striated_slate", "bark": ("#393C42", "#52575F", "#6F7580"),
        "heart": ("#B8AC92", "#948870", "#6B614D"), "planks": ("#74777E", "#595C62", "#8E9198"),
        "leaf_style": "sword_tufts", "leaf": ("#38642B", "#52823A", "#72A24E"), "accent": "#C9AD62",
        "sapling": "yucca_tuft",
    },
    "archaeopteris": {
        "preset": "jungle_tree_no_vine", "height": 8,
        "bark_style": "devonian_flute", "bark": ("#4A352E", "#6D4F43", "#8E6B5C"),
        "heart": ("#C88E6E", "#A36E52", "#754C36"), "planks": ("#966652", "#784E3E", "#B27E68"),
        "leaf_style": "fern_fans", "leaf": ("#2E6A2C", "#4A8C3C", "#6AAE52"), "accent": "#D4A23A",
        "sapling": "layered_fans",
    },
}


def make_log_textures(name: str, spec: dict):
    rng = random.Random(name + "_bark")
    c_dark, c_mid, c_hi = (hex_rgba(x) for x in spec["bark"])
    side = Image.new("RGBA", (16, 16), c_mid)
    sp = side.load()
    style = spec["bark_style"]

    if style == "diamond_scales":
        for y in range(16):
            for x in range(16):
                # Spiraled diamond leaf cushions
                d = ((x + (y // 4) * 2) % 4 - 1.5) ** 2 / 2.2 + ((y % 4) - 1.5) ** 2 / 4.0
                if d > 1.35:
                    sp[x, y] = c_dark
                elif d < 0.35:
                    sp[x, y] = c_hi
                else:
                    sp[x, y] = c_mid if rng.random() > 0.25 else c_hi
    elif style == "fluted_hex":
        for x in range(16):
            ridge = c_dark if x % 4 == 0 else c_hi if x % 4 == 2 else c_mid
            for y in range(16):
                col = ridge
                if x % 4 == 2 and y % 4 == 1:
                    col = c_dark
                elif rng.random() < 0.12:
                    col = c_hi
                sp[x, y] = col
    elif style == "plated_rings":
        for y in range(16):
            for x in range(16):
                if y in (4, 12):
                    sp[x, y] = c_dark
                elif x % 5 == (y // 8) * 2:
                    sp[x, y] = c_dark if y % 3 else c_hi
                else:
                    sp[x, y] = c_hi if rng.random() < 0.25 else c_mid
    elif style in ("fibrous_red", "devonian_flute", "stringy_tan"):
        for x in range(16):
            base = c_dark if x % 3 == 0 else c_hi if (x + 1) % 4 == 0 else c_mid
            for y in range(16):
                sp[x, y] = c_hi if rng.random() < 0.18 else c_dark if rng.random() < 0.14 else base
    elif style == "furrowed_gray":
        for y in range(16):
            for x in range(16):
                if x in (3, 11) and y % 5 != 0:
                    sp[x, y] = c_dark
                elif (x in (4, 12)) and rng.random() < 0.65:
                    sp[x, y] = c_hi
                elif (x, y) in ((7, 4), (14, 11)):
                    sp[x, y] = c_dark
                else:
                    sp[x, y] = c_mid if rng.random() > 0.2 else c_hi
    elif style in ("cycad_ochre", "pineapple_buds"):
        bud = hex_rgba("#D8B052")
        for y in range(16):
            for x in range(16):
                u = (x + (y // 3) * 2) % 4
                v = y % 3
                if u == 0 or v == 0:
                    sp[x, y] = c_dark
                elif u == 2 and v == 1:
                    sp[x, y] = bud if style == "pineapple_buds" and (x + y) % 5 == 0 else c_hi
                else:
                    sp[x, y] = c_mid
    elif style == "coco_pops":
        # Bubbly chocolate nodules
        for cy in range(1, 16, 4):
            for cx in range(1 + (cy // 4) % 2 * 2, 16, 4):
                for dy in range(-1, 2):
                    for dx in range(-1, 2):
                        nx, ny = (cx + dx) % 16, (cy + dy) % 16
                        if dx == -1 and dy == -1:
                            sp[nx, ny] = c_hi
                        elif dx == 1 or dy == 1:
                            sp[nx, ny] = c_dark
                        else:
                            sp[nx, ny] = c_mid
    elif style == "striated_slate":
        for x in range(16):
            for y in range(16):
                sp[x, y] = c_dark if x % 2 == 0 and y % 5 == 0 else (c_hi if x % 4 == 1 else c_mid)
    else:  # fissured_brown
        for y in range(16):
            for x in range(16):
                sp[x, y] = c_dark if (x % 5 == 0 and (y + x) % 6 != 0) else (c_hi if rng.random() < 0.25 else c_mid)

    # Matching top heartwood rings
    h_light, h_mid, h_ring = (hex_rgba(x) for x in spec["heart"])
    top = Image.new("RGBA", (16, 16), c_dark)
    tp = top.load()
    for y in range(16):
        for x in range(16):
            edge = min(x, y, 15 - x, 15 - y)
            if edge == 0:
                tp[x, y] = c_dark
            elif edge == 1:
                tp[x, y] = c_mid
            else:
                r = max(abs(x - 7.5), abs(y - 7.5))
                tp[x, y] = h_ring if int(r) in (2, 5) else (h_mid if rng.random() < 0.35 else h_light)

    return side, top


def make_planks_texture(name: str, spec: dict):
    rng = random.Random(name + "_planks")
    c_mid, c_seam, c_hi = (hex_rgba(x) for x in spec["planks"])
    im = Image.new("RGBA", (16, 16), c_mid)
    p = im.load()
    for y in range(16):
        row = y // 4
        seam_x = (row * 6 + 5) % 16
        for x in range(16):
            if y % 4 == 0 or x == seam_x:
                p[x, y] = c_seam
            elif y % 4 == 1 or x == (seam_x + 1) % 16:
                p[x, y] = c_hi if rng.random() < 0.7 else c_mid
            else:
                p[x, y] = c_hi if rng.random() < 0.16 else (c_seam if rng.random() < 0.10 else c_mid)
    return im


def make_leaves_texture(name: str, spec: dict):
    rng = random.Random(name + "_leaves")
    c_dark, c_mid, c_hi = (hex_rgba(x) for x in spec["leaf"])
    c_acc = hex_rgba(spec["accent"])
    im = Image.new("RGBA", (16, 16), (0, 0, 0, 0))
    p = im.load()
    style = spec["leaf_style"]

    for y in range(16):
        for x in range(16):
            # Keep natural lacy cutout voids (~18-25%) for distinct botanical textures
            v = rng.random()
            if style == "fan_gold":
                # Distinct fan shapes & autumn gold ratio
                if v < 0.22:
                    continue
                if ((x + y) % 5 < 2) and v > 0.45:
                    p[x, y] = c_hi
                elif v > 0.90:
                    p[x, y] = c_acc
                else:
                    p[x, y] = c_mid if v > 0.42 else c_dark
            elif style == "berry_straps":
                # Dark emerald glossy straps + crimson/powder-blue berry cones
                if v < 0.16:
                    continue
                if (x, y) in ((4, 5), (12, 11)):
                    p[x, y] = c_acc
                elif (x, y) in ((4, 6), (12, 12)):
                    p[x, y] = hex_rgba("#6EB8DC")
                else:
                    p[x, y] = c_hi if v > 0.78 else (c_mid if v > 0.4 else c_dark)
            elif style in ("cycad_flower", "fern_fans", "feathered_red"):
                if v < 0.22:
                    continue
                if (x + y * 3) % 19 == 0 and v > 0.5:
                    p[x, y] = c_acc
                else:
                    p[x, y] = c_hi if (x + y) % 3 == 0 and v > 0.5 else (c_mid if v > 0.4 else c_dark)
            elif style == "spiky_scales":
                # Dense star-like overlapping araucaria scales
                if v < 0.12:
                    continue
                if (x + y) % 2 == 0 and v > 0.65:
                    p[x, y] = c_hi
                elif (x * 3 + y * 5) % 23 == 0:
                    p[x, y] = c_acc
                else:
                    p[x, y] = c_mid if v > 0.4 else c_dark
            elif style in ("sword_tufts", "paddle_rosette", "plumes"):
                if v < 0.20:
                    continue
                diag = (x - y) % 4
                if diag == 0:
                    p[x, y] = c_hi
                elif (x, y) in ((3, 12), (11, 4)):
                    p[x, y] = c_acc
                else:
                    p[x, y] = c_mid if diag < 3 else c_dark
            else:
                if v < 0.20:
                    continue
                if v > 0.91:
                    p[x, y] = c_acc
                elif v > 0.64:
                    p[x, y] = c_hi
                elif v > 0.34:
                    p[x, y] = c_mid
                else:
                    p[x, y] = c_dark
    return im


def make_tree_sapling(name: str, spec: dict):
    """Build 64x64 atlas + custom multi-element 3D model for each genus sapling."""
    at = Atlas64()
    c_b0, c_b1, c_b2 = (hex_rgba(x) for x in spec["bark"])
    c_l0, c_l1, c_l2 = (hex_rgba(x) for x in spec["leaf"])
    c_acc = hex_rgba(spec["accent"])
    style = spec["sapling"]

    # Tile (0,0): Young stem bark
    at.tile_fill(0, 0, c_b1)
    for y in range(16):
        at.tile_px(0, 0, 2, y, c_b0)
        at.tile_px(0, 0, 12, y, c_b2)
        if y % 3 == 0:
            at.tile_rect(0, 0, 4, y, 10, y, fill=c_b0)

    # Tile (1,0): Cone / Flower / Berry accent block
    at.tile_fill(1, 0, c_acc)
    at.tile_rect(1, 0, 2, 2, 13, 13, fill=shade(c_acc, 1.15), outline=shade(c_acc, 0.72))

    # Foliage cutout card across bottom 32x32 half (0,32)-(32,64) UV [0, 8, 8, 16]
    def draw_sprays(pts_list, radius=2, col_fill=c_l1, col_hi=c_l2, col_sh=c_l0):
        for cx, cy in pts_list:
            at.d.ellipse((cx - radius, cy - radius, cx + radius, cy + radius), fill=col_sh)
            at.d.ellipse((cx - radius + 1, cy - radius, cx + radius - 1, cy + radius - 1), fill=col_fill)
            at.area_px(cx, cy - radius + 1, col_hi)

    if style == "spire_tuft":
        draw_sprays([(16, 40), (13, 44), (19, 44), (11, 49), (21, 49), (16, 36), (16, 53)], radius=3)
        for sx, sy in ((11, 52), (21, 52)):
            at.d.rectangle((sx, sy, sx + 1, sy + 2), fill=c_acc)
    elif style == "pom_pole":
        for rad, y in ((10, 46), (8, 42), (6, 39)):
            at.area_line([(16, 52), (16 - rad, y)], c_l1, width=2)
            at.area_line([(16, 52), (16 + rad, y)], c_l2, width=2)
        draw_sprays([(16, 44), (16, 49)], radius=3)
    elif style == "pagoda":
        for y, w in ((54, 11), (47, 9), (40, 6), (35, 3)):
            at.area_line([(16 - w, y), (16, y + 2), (16 + w, y)], c_l1, width=2)
            at.area_px(16 - w, y - 1, c_l2)
            at.area_px(16 + w, y - 1, c_l2)
    elif style in ("cone_spire", "tiered_pine", "dense_cone"):
        for y, w in ((55, 11), (49, 9), (43, 7), (38, 4)):
            at.area_poly([(16, y - 5), (16 - w, y), (16 + w, y)], c_l1, outline=c_l0)
            at.area_line([(16, y - 4), (16 + w - 2, y - 1)], c_l2)
        if style == "dense_cone":
            for bx, by in ((11, 51), (20, 47)):
                at.area_px(bx, by, c_acc)
                at.area_px(bx, by + 1, hex_rgba("#6EB8DC"))
    elif style in ("fan_tuft", "rosette_whorl", "layered_fans"):
        for cx, cy in ((10, 42), (22, 41), (16, 36), (11, 51), (21, 50)):
            at.area_poly([(cx, cy + 3), (cx - 4, cy - 2), (cx + 4, cy - 2)], c_l2 if style == "fan_tuft" else c_l1, outline=c_l0)
            if style == "fan_tuft":
                at.area_line([(cx - 3, cy - 2), (cx + 3, cy - 2)], c_acc)
    elif style in ("forked_cycad", "barrel_crown", "yucca_tuft"):
        for ang in (-65, -35, -10, 10, 35, 65):
            rad = math.radians(ang)
            x1 = int(16 + 13 * math.sin(rad))
            y1 = int(52 - 13 * math.cos(rad))
            at.area_line([(16, 52), (x1, y1)], c_l1, width=2)
            at.area_px(x1, y1, c_l2)
        if style == "forked_cycad":
            at.d.ellipse((13, 47, 19, 53), fill=c_acc, outline=c_b0)

    # Also build horizontal rosette card at (32, 32)-(64, 64) UV [8, 8, 16, 16]
    cx, cy = 48, 48
    for i in range(8):
        ang = i * math.pi / 4.0
        x1, y1 = int(cx + 12 * math.cos(ang)), int(cy + 12 * math.sin(ang))
        at.area_line([(cx, cy), (x1, y1)], c_l1 if i % 2 == 0 else c_l2, width=2)
    at.d.ellipse((45, 45, 51, 51), fill=c_acc if style in ("forked_cycad", "barrel_crown") else c_l0)

    uv_stem = at.uv(0, 0)
    uv_acc = at.uv(1, 0)
    uv_fol = at.uv_area(0, 32, 32, 64)
    uv_ros = at.uv_area(32, 32, 64, 64)

    elements = []
    if style == "barrel_crown":
        elements.append(solid_box([4.5, 0, 4.5], [11.5, 6.5, 11.5], uv_stem))
        elements.append(solid_box([5.5, 2, 11], [7.5, 4, 12], uv_acc))
        elements.append(card_ud([1, 6.6, 1], [15, 6.75, 15], uv_ros))
        elements += crossed_cards(1, 5.5, 8, 15, 14.5, 8, uv_fol)
    elif style == "forked_cycad":
        elements.append(solid_box([6.8, 0, 6.8], [9.2, 5.5, 9.2], uv_stem))
        elements.append(solid_box([4.5, 5, 7], [6.8, 9.5, 9], uv_stem, rot={"origin": [7.5, 5, 8], "axis": "z", "angle": 22.5}))
        elements.append(solid_box([9.2, 5, 7], [11.5, 9.5, 9], uv_stem, rot={"origin": [8.5, 5, 8], "axis": "z", "angle": -22.5}))
        elements.append(solid_box([7, 9, 7], [9, 11, 9], uv_acc))
        elements += crossed_cards(1, 6.5, 8, 15, 15, 8, uv_fol)
    else:
        trunk_h = 8.0 if style in ("pom_pole", "spire_tuft") else 6.0
        w0 = 1.4 if style == "tiered_pine" else 1.2
        elements.append(solid_box([8 - w0, 0, 8 - w0], [8 + w0, trunk_h, 8 + w0], uv_stem))
        elements.append(card_ud([2, 4.5, 2], [14, 4.65, 14], uv_ros))
        elements += crossed_cards(1.5, 2.5, 8, 14.5, 15, 8, uv_fol)
        if style == "pom_pole":
            elements.append(solid_box([7.1, 7.5, 7.1], [8.9, 9.2, 8.9], uv_acc))

    model = {
        "parent": "minecraft:block/block",
        "render_type": "minecraft:cutout",
        "textures": {"tex": rid(f"block/{name}_sapling"), "particle": rid(f"block/{name}_sapling")},
        "elements": elements,
        "display": DISPLAY_3D,
    }
    validate_model(f"{name}_sapling", model)
    return at.img, model


# ==============================================================================
# PART B: 18 CUSTOM 3D PREHISTORIC LAND & AQUATIC PLANTS (ZERO FLAT CROSSES!)
# ==============================================================================
def build_3d_plant(name: str):
    at = Atlas64()
    elements = []

    if name == "calamites":
        bark0, bark1, bark2 = hex_rgba("#463826"), hex_rgba("#766444"), hex_rgba("#948058")
        leaf0, leaf1, leaf2 = hex_rgba("#386122"), hex_rgba("#4E8432"), hex_rgba("#72AA48")
        cone = hex_rgba("#A88B4A")
        at.tile_fill(0, 0, bark1)
        for x in range(16):
            if x % 3 == 0:
                at.area_line([(x, 0), (x, 15)], bark0)
            elif x % 3 == 2:
                at.area_line([(x, 0), (x, 15)], bark2)
        at.tile_fill(1, 0, bark0)
        at.tile_rect(1, 0, 0, 5, 15, 10, fill=shade(bark0, 0.85))
        at.tile_fill(2, 0, cone)
        at.tile_rect(2, 0, 3, 2, 12, 13, fill=shade(cone, 1.15), outline=bark0)
        # Star whorl Annularia horizontal cutout in (32,32)-(64,64)
        for i in range(16):
            a = i * math.pi / 8.0
            at.area_line([(48, 48), (int(48 + 15 * math.cos(a)), int(48 + 15 * math.sin(a)))], leaf1 if i % 2 == 0 else leaf2, width=2)
        at.d.ellipse((45, 45, 51, 51), fill=bark0)
        # Vertical frond card in (0,32)-(32,64)
        for y in (40, 49):
            at.area_line([(16, y), (4, y - 3)], leaf1, width=2)
            at.area_line([(16, y), (28, y - 3)], leaf2, width=2)
        uv_s, uv_n, uv_c = at.uv(0, 0), at.uv(1, 0), at.uv(2, 0)
        uv_whorl = at.uv_area(32, 32, 64, 64)
        uv_side = at.uv_area(0, 32, 32, 64)
        elements += [
            solid_box([6.6, 0, 6.6], [9.4, 15.8, 9.4], uv_s),
            solid_box([6.1, 3.2, 6.1], [9.9, 4.1, 9.9], uv_n),
            solid_box([6.2, 8.2, 6.2], [9.8, 9.1, 9.8], uv_n),
            solid_box([6.3, 12.6, 6.3], [9.7, 13.5, 9.7], uv_n),
            card_ud([1, 8.6, 1], [15, 8.75, 15], uv_whorl),
            card_ud([2.2, 13.0, 2.2], [13.8, 13.15, 13.8], uv_whorl),
            solid_box([4.2, 11.2, 7.2], [5.4, 13.4, 8.4], uv_c),
            solid_box([10.6, 11.2, 7.2], [11.8, 13.4, 8.4], uv_c),
        ] + crossed_cards(2, 4, 8, 14, 15.5, 8, uv_side)

    elif name == "dicksonia":
        tr0, tr1, tr2 = hex_rgba("#3D2B1D"), hex_rgba("#5C422E"), hex_rgba("#8A6848")
        fr0, fr1, fr2 = hex_rgba("#27591E"), hex_rgba("#46882E"), hex_rgba("#6EB044")
        at.tile_fill(0, 0, tr1)
        for y in range(16):
            for x in range(16):
                if (x + y) % 3 == 0:
                    at.tile_px(0, 0, x, y, tr0)
                elif (x * 2 + y) % 5 == 0:
                    at.tile_px(0, 0, x, y, tr2)
        at.tile_fill(1, 0, hex_rgba("#9E7742"))
        # Arching lacy frond blade in (0,32)-(32,64)
        at.area_line([(4, 60), (14, 42), (28, 38)], hex_rgba("#6E8B3A"), width=2)
        for px0, py0 in ((8, 52), (12, 46), (16, 42), (21, 39), (26, 38)):
            at.area_line([(px0 - 2, py0 - 4), (px0, py0), (px0 + 3, py0 + 4)], fr1, width=2)
            at.area_line([(px0, py0 - 2), (px0 + 1, py0 - 5)], fr2, width=1)
        # Crown top disc in (32,32)-(64,64)
        for i in range(8):
            a = i * math.pi / 4.0
            at.area_line([(48, 48), (int(48 + 15 * math.cos(a)), int(48 + 15 * math.sin(a)))], fr1 if i % 2 == 0 else fr2, width=3)
            at.area_line([(48, 48), (int(48 + 12 * math.cos(a + 0.15)), int(48 + 12 * math.sin(a + 0.15)))], fr0, width=1)
        uv_t, uv_f = at.uv(0, 0), at.uv(1, 0)
        uv_card = at.uv_area(0, 32, 32, 64)
        uv_top = at.uv_area(32, 32, 64, 64)
        elements += [
            solid_box([4.8, 0, 4.8], [11.2, 2.8, 11.2], uv_t),
            solid_box([5.5, 2.8, 5.5], [10.5, 8.0, 10.5], uv_t),
            solid_box([6.8, 7.6, 6.8], [7.8, 10.2, 7.8], uv_f, rot={"origin": [7.5, 8, 7.5], "axis": "z", "angle": 22.5}),
            solid_box([8.2, 7.6, 8.2], [9.2, 10.2, 9.2], uv_f, rot={"origin": [8.5, 8, 8.5], "axis": "z", "angle": -22.5}),
            card_ud([0.5, 10.5, 0.5], [15.5, 10.65, 15.5], uv_top),
        ] + crossed_cards(0.5, 6.0, 8, 15.5, 15.5, 8, uv_card)

    elif name == "osmunda":
        st = hex_rgba("#768E40")
        fr0, fr1, fr2 = hex_rgba("#3E7622"), hex_rgba("#5C9E32"), hex_rgba("#7CBE46")
        tas1, tas2 = hex_rgba("#C8942A"), hex_rgba("#8A461E")
        at.tile_fill(0, 0, hex_rgba("#4E3926"))
        at.tile_fill(1, 0, tas1)
        at.tile_rect(1, 0, 2, 2, 13, 13, fill=tas2)
        at.tile_rect(1, 0, 4, 4, 10, 10, fill=tas1)
        # Sterile arching frond blades
        for ang in (-50, -25, 25, 50):
            r = math.radians(ang)
            x1, y1 = int(16 + 13 * math.sin(r)), int(62 - 14 * math.cos(r))
            at.area_line([(16, 62), (x1, y1)], st, width=2)
            for k in range(3, 11, 3):
                lx, ly = int(16 + k * math.sin(r)), int(62 - k * math.cos(r))
                at.d.ellipse((lx - 2, ly - 1, lx + 2, ly + 1), fill=fr1)
        # Fertile apical tassels in (32,32)-(64,64)
        at.area_line([(48, 62), (48, 36)], st, width=2)
        for y in range(48, 60, 4):
            at.d.ellipse((42, y - 1, 54, y + 1), fill=fr2)
        for y in range(36, 46, 2):
            at.d.rectangle((45, y, 51, y + 1), fill=tas1 if y % 4 == 0 else tas2)
        uv_b, uv_t = at.uv(0, 0), at.uv(1, 0)
        uv_ster = at.uv_area(0, 32, 32, 64)
        uv_fert = at.uv_area(32, 32, 64, 64)
        elements += [
            solid_box([5.5, 0, 5.5], [10.5, 2.0, 10.5], uv_b),
            solid_box([7.3, 10.8, 7.3], [8.7, 15.2, 8.7], uv_t),
            solid_box([6.8, 12.2, 7.4], [7.8, 14.5, 8.6], uv_t),
            solid_box([8.2, 12.2, 7.4], [9.2, 14.5, 8.6], uv_t),
        ] + crossed_cards(1, 1, 8, 15, 13, 8, uv_ster) + crossed_cards(2, 2, 8, 14, 15.8, 8, uv_fert)

    elif name == "cooksonia":
        st = hex_rgba("#8A904A")
        cup, cap = hex_rgba("#66783A"), hex_rgba("#6E4822")
        at.tile_fill(0, 0, st)
        at.tile_fill(1, 0, cup)
        at.tile_fill(2, 0, cap)
        at.tile_fill(3, 0, hex_rgba("#4E662E"))
        uv_st, uv_cup, uv_cap, uv_pad = at.uv(0, 0), at.uv(1, 0), at.uv(2, 0), at.uv(3, 0)
        elements.append(solid_box([3.5, 0, 3.5], [12.5, 0.9, 12.5], uv_pad))
        forks = [
            (6.0, 8.0, 1.0, 22.5, 4.5, 11.5),
            (10.0, 8.0, 1.0, -22.5, 11.5, 11.5),
            (8.0, 5.5, 0.8, 0.0, 8.0, 13.0),
            (8.0, 10.8, 0.8, 0.0, 8.0, 10.2),
        ]
        for bx, bz, y0, ang, tx, th in forks:
            elements.append(solid_box([bx - 0.45, y0, bz - 0.45], [bx + 0.45, th - 1.5, bz + 0.45], uv_st,
                                      rot={"origin": [bx, y0, bz], "axis": "z", "angle": ang} if ang else None))
            # Y secondary branch
            elements.append(solid_box([tx - 0.35, th - 3.5, bz - 0.35], [tx + 0.35, th, bz + 0.35], uv_st,
                                      rot={"origin": [tx, th - 3.5, bz], "axis": "x", "angle": 22.5}))
            elements.append(solid_box([tx - 0.35, th - 3.5, bz - 0.35], [tx + 0.35, th, bz + 0.35], uv_st,
                                      rot={"origin": [tx, th - 3.5, bz], "axis": "x", "angle": -22.5}))
            # Flared flat-topped trumpet sporangia
            for z_off in (-1.3, 1.3):
                elements.append(solid_box([tx - 0.9, th - 0.4, bz + z_off - 0.9], [tx + 0.9, th + 0.5, bz + z_off + 0.9], uv_cup))
                elements.append(solid_box([tx - 1.2, th + 0.5, bz + z_off - 1.2], [tx + 1.2, th + 1.2, bz + z_off + 1.2], uv_cap))

    elif name == "rhynia":
        rhiz, stem, spor = hex_rgba("#8E6832"), hex_rgba("#6E8838"), hex_rgba("#BA4B1C")
        at.tile_fill(0, 0, rhiz)
        at.tile_fill(1, 0, stem)
        at.tile_fill(2, 0, spor)
        at.tile_fill(3, 0, shade(spor, 1.2))
        uv_r, uv_s, uv_sp = at.uv(0, 0), at.uv(1, 0), at.uv(2, 0)
        # Creeping ground rhizomes
        elements += [
            solid_box([1.5, 0.3, 7.2], [14.5, 1.7, 8.8], uv_r),
            solid_box([6.8, 0.3, 2.2], [8.2, 1.7, 13.8], uv_r),
        ]
        for sx, sz, ang, top_y in ((4.0, 8.0, 22.5, 11.2), (8.0, 8.0, 0.0, 13.0), (11.5, 8.0, -22.5, 10.6), (8.0, 4.5, -22.5, 9.8)):
            ax = "z" if sz == 8.0 else "x"
            elements.append(solid_box([sx - 0.5, 1.5, sz - 0.5], [sx + 0.5, top_y - 2.0, sz + 0.5], uv_s,
                                      rot={"origin": [sx, 1.5, sz], "axis": ax, "angle": ang} if ang else None))
            # Knobby hemispherical lateral wart nub + elongated ovoid rust sporangium
            elements.append(solid_box([sx + 0.3, top_y * 0.48, sz - 0.4], [sx + 1.1, top_y * 0.48 + 0.9, sz + 0.4], uv_r))
            tx = sx - (top_y - 3.5) * math.sin(math.radians(ang)) if ax == "z" and ang else sx
            tz = sz + (top_y - 3.5) * math.sin(math.radians(ang)) if ax == "x" and ang else sz
            tx = max(2.0, min(14.0, tx))
            tz = max(2.0, min(14.0, tz))
            elements.append(solid_box([tx - 0.75, top_y - 1.8, tz - 0.75], [tx + 0.75, top_y + 1.0, tz + 0.75], uv_sp))

    elif name == "tempskya":
        tr0, tr1, tr2 = hex_rgba("#38281D"), hex_rgba("#523C2C"), hex_rgba("#6E5845")
        fr0, fr1, fr2 = hex_rgba("#2D561F"), hex_rgba("#4E8832"), hex_rgba("#76B646")
        st = hex_rgba("#707E3B")
        at.tile_fill(0, 0, tr1)
        for x in range(16):
            for y in range(16):
                at.tile_px(0, 0, x, y, tr0 if (x + y * 2) % 4 == 0 else (tr2 if (x * 3 + y) % 7 == 0 else tr1))
        for y in (38, 48, 57):
            at.area_line([(16, y), (2, y - 3)], st, width=1)
            at.area_line([(16, y), (30, y - 3)], st, width=1)
            for k in range(3, 14, 3):
                for sgn in (-1, 1):
                    px_c, py_c = 16 + sgn * k, y - k // 4
                    at.d.ellipse((px_c - 2, py_c - 2, px_c + 2, py_c + 1), fill=fr1 if k % 2 else fr2, outline=fr0)
        for i in range(6):
            a = i * math.pi / 3.0
            rx, ry = int(48 + 14 * math.cos(a)), int(48 + 14 * math.sin(a))
            at.area_line([(48, 48), (rx, ry)], fr1, width=2)
            at.area_line([(48, 48), (int(48 + 11 * math.cos(a)), int(48 + 11 * math.sin(a)))], fr2, width=1)
        uv_t = at.uv(0, 0)
        uv_lat = at.uv_area(0, 32, 32, 64)
        uv_top = at.uv_area(32, 32, 64, 64)
        elements += [
            solid_box([5.0, 0, 5.0], [11.0, 4.8, 11.0], uv_t),
            solid_box([5.6, 4.8, 5.6], [10.4, 9.8, 10.4], uv_t),
            solid_box([6.3, 9.8, 6.3], [9.7, 13.8, 9.7], uv_t),
            card_ud([1.5, 6.2, 1.5], [14.5, 6.35, 14.5], uv_top),
            card_ud([2.2, 10.6, 2.2], [13.8, 10.75, 13.8], uv_top, rot={"origin": [8, 10.6, 8], "axis": "y", "angle": 22.5}),
        ] + crossed_cards(0.5, 3.0, 8, 15.5, 15.5, 8, uv_lat)

    elif name == "equisetum":
        reed, sheath = hex_rgba("#76A84C"), hex_rgba("#2B241C")
        br1, br2 = hex_rgba("#5DA02C"), hex_rgba("#7AC23E")
        c_bg, c_dot = hex_rgba("#D6BFA0"), hex_rgba("#5B2B2B")
        at.tile_fill(0, 0, reed)
        at.tile_rect(0, 0, 0, 6, 15, 8, fill=sheath)
        at.tile_fill(1, 0, c_bg)
        for y in range(2, 14, 3):
            for x in range(2, 14, 3):
                at.tile_rect(1, 0, x, y, x + 1, y + 1, fill=c_dot)
        # Star whorl bottle-brush
        for i in range(16):
            a = i * math.pi / 8.0
            at.area_line([(48, 48), (int(48 + 14 * math.cos(a)), int(48 + 14 * math.sin(a)))], br1 if i % 2 else br2, width=1)
        at.area_line([(16, 62), (4, 38)], br2, width=1)
        at.area_line([(16, 62), (28, 38)], br1, width=1)
        at.area_line([(16, 52), (3, 34)], br1, width=1)
        at.area_line([(16, 52), (29, 34)], br2, width=1)
        uv_s, uv_c = at.uv(0, 0), at.uv(1, 0)
        uv_whorl, uv_side = at.uv_area(32, 32, 64, 64), at.uv_area(0, 32, 32, 64)
        for rx, rz, rh in ((5.5, 5.5, 14.5), (10.5, 5.5, 13.0), (5.5, 10.5, 15.5), (10.5, 10.5, 11.0)):
            elements.append(solid_box([rx - 0.65, 0, rz - 0.65], [rx + 0.65, rh, rz + 0.65], uv_s))
        elements += [
            solid_box([9.4, 11.0, 9.4], [11.6, 13.8, 11.6], uv_c),
            card_ud([1.5, 6.0, 1.5], [14.5, 6.15, 14.5], uv_whorl),
            card_ud([2.0, 10.5, 2.0], [14.0, 10.65, 14.0], uv_whorl),
        ] + crossed_cards(1, 4, 8, 15, 15.2, 8, uv_side)

    elif name == "cladoxylon":
        tr0, tr1, m0 = hex_rgba("#5B5238"), hex_rgba("#7C6F4C"), hex_rgba("#466624")
        tw0, tw1, tw2 = hex_rgba("#386020"), hex_rgba("#548C32"), hex_rgba("#78AE46")
        at.tile_fill(0, 0, tr1)
        for y in range(16):
            for x in range(16):
                if y > 11:
                    at.tile_px(0, 0, x, y, m0 if (x + y) % 2 == 0 else shade(m0, 1.25))
                elif (x + y) % 5 == 0:
                    at.tile_px(0, 0, x, y, tr0)
        # Tall feathery forked digitate feather-duster plume in (0,32)-(32,64)
        for ang in (-52, -32, -14, 0, 14, 32, 52):
            r = math.radians(ang)
            x1, y1 = int(16 + 15 * math.sin(r)), int(60 - 24 * math.cos(r))
            at.area_line([(16, 61), (x1, y1)], tr1, width=2)
            for k in range(6, 24, 3):
                tx, ty = int(16 + k * 0.65 * math.sin(r)), int(61 - k * 0.92 * math.cos(r))
                at.area_line([(tx, ty), (tx - 3, ty - 4)], tw1, width=2)
                at.area_line([(tx, ty), (tx + 3, ty - 4)], tw2, width=2)
                at.area_px(tx, ty - 3, tw0)
        for i in range(10):
            a = i * math.pi / 5.0
            at.area_line([(48, 48), (int(48 + 14 * math.cos(a)), int(48 + 14 * math.sin(a)))], tw1 if i % 2 else tw2, width=2)
        uv_t = at.uv(0, 0)
        uv_tw, uv_top = at.uv_area(0, 32, 32, 64), at.uv_area(32, 32, 64, 64)
        elements += [
            solid_box([4.5, 0, 4.5], [11.5, 1.8, 11.5], uv_t),
            solid_box([6.8, 1.8, 6.8], [9.2, 9.6, 9.2], uv_t),
            solid_box([6.2, 9.0, 6.2], [9.8, 10.2, 9.8], uv_t),
            solid_box([7.3, 9.6, 5.6], [8.3, 14.5, 6.6], uv_t, rot={"origin": [8, 9.8, 7.5], "axis": "x", "angle": -22.5}),
            solid_box([7.3, 9.6, 9.4], [8.3, 14.5, 10.4], uv_t, rot={"origin": [8, 9.8, 8.5], "axis": "x", "angle": 22.5}),
            card_ud([1.5, 12.6, 1.5], [14.5, 12.75, 14.5], uv_top),
        ] + crossed_cards(0.5, 8.2, 8, 15.5, 15.8, 8, uv_tw)

    elif name == "psilophyton":
        st, spn, cap = hex_rgba("#4A6828"), hex_rgba("#7C9046"), hex_rgba("#C89B38")
        at.tile_fill(0, 0, st)
        at.tile_fill(1, 0, cap)
        at.tile_rect(1, 0, 2, 2, 13, 13, fill=hex_rgba("#E2B652"), outline=hex_rgba("#8A6822"))
        at.tile_fill(2, 0, spn)
        uv_s, uv_c, uv_spn = at.uv(0, 0), at.uv(1, 0), at.uv(2, 0)
        branches = [(7.0, 8.0, 22.5, 12.0), (9.0, 8.0, -22.5, 12.0), (8.0, 7.0, -22.5, 11.2), (8.0, 9.0, 22.5, 11.2)]
        for bx, bz, ang, th in branches:
            ax = "z" if bz == 8.0 else "x"
            elements.append(solid_box([bx - 0.45, 0, bz - 0.45], [bx + 0.45, th, bz + 0.45], uv_s,
                                      rot={"origin": [bx, 0, bz], "axis": ax, "angle": ang}))
            elements.append(solid_box([bx - 1.1, 3.2, bz - 0.2], [bx + 1.1, 3.6, bz + 0.2], uv_spn))
            elements.append(solid_box([bx - 0.2, 6.2, bz - 1.1], [bx + 0.2, 6.6, bz + 1.1], uv_spn))
            # Overarching tip arm + dangling paired golden spindle capsules
            tx = bx - th * math.sin(math.radians(ang)) if ax == "z" else bx
            tz = bz + th * math.sin(math.radians(ang)) if ax == "x" else bz
            tx, tz = max(2.2, min(13.8, tx)), max(2.2, min(13.8, tz))
            elements.append(solid_box([tx - 0.4, th - 1.2, tz - 0.4], [tx + 0.4, th + 0.4, tz + 0.4], uv_s))
            elements.append(solid_box([tx - 0.9, th - 3.0, tz - 0.35], [tx - 0.15, th - 1.0, tz + 0.35], uv_c))
            elements.append(solid_box([tx + 0.15, th - 3.0, tz - 0.35], [tx + 0.9, th - 1.0, tz + 0.35], uv_c))

    elif name == "neuropteris":
        tr0, tr1, seed = hex_rgba("#524630"), hex_rgba("#7C6F4A"), hex_rgba("#A88444")
        p0, p1, p2 = hex_rgba("#2E6822"), hex_rgba("#468832"), hex_rgba("#64A848")
        at.tile_fill(0, 0, tr1)
        for y in range(16):
            if y % 4 == 0:
                at.tile_rect(0, 0, 0, y, 15, y, fill=tr0)
        at.tile_fill(1, 0, seed)
        at.tile_rect(1, 0, 2, 2, 13, 13, fill=shade(seed, 1.2), outline=tr0)
        # Broad tongue-shaped leaflets on arched rachises
        at.area_line([(48, 48), (48, 48)], p0)
        for i in range(6):
            a = i * math.pi / 3.0
            rx, ry = int(48 + 14 * math.cos(a)), int(48 + 14 * math.sin(a))
            at.area_line([(48, 48), (rx, ry)], hex_rgba("#6E8238"), width=2)
            for k in (5, 9, 13):
                px_c, py_c = int(48 + k * math.cos(a)), int(48 + k * math.sin(a))
                at.d.ellipse((px_c - 3, py_c - 2, px_c + 3, py_c + 2), fill=p1 if k != 9 else p2, outline=p0)
        at.area_line([(16, 60), (4, 42)], hex_rgba("#6E8238"), width=2)
        at.area_line([(16, 60), (28, 42)], hex_rgba("#6E8238"), width=2)
        for lx, ly in ((8, 48), (11, 44), (20, 44), (24, 48)):
            at.d.ellipse((lx - 3, ly - 2, lx + 3, ly + 2), fill=p1, outline=p0)
        uv_t, uv_s = at.uv(0, 0), at.uv(1, 0)
        uv_ros, uv_side = at.uv_area(32, 32, 64, 64), at.uv_area(0, 32, 32, 64)
        elements += [
            solid_box([6.0, 1.8, 6.0], [10.0, 8.8, 10.0], uv_t),
            solid_box([4.2, 0, 7.2], [5.8, 3.8, 8.8], uv_t, rot={"origin": [5.5, 0, 8], "axis": "z", "angle": -22.5}),
            solid_box([10.2, 0, 7.2], [11.8, 3.8, 8.8], uv_t, rot={"origin": [10.5, 0, 8], "axis": "z", "angle": 22.5}),
            solid_box([7.2, 0, 4.2], [8.8, 3.8, 5.8], uv_t, rot={"origin": [8, 0, 5.5], "axis": "x", "angle": 22.5}),
            solid_box([7.2, 0, 10.2], [8.8, 3.8, 11.8], uv_t, rot={"origin": [8, 0, 10.5], "axis": "x", "angle": -22.5}),
            solid_box([6.2, 7.2, 4.8], [7.6, 8.8, 6.2], uv_s),
            solid_box([8.4, 7.2, 9.8], [9.8, 8.8, 11.2], uv_s),
            card_ud([0.5, 10.8, 0.5], [15.5, 10.95, 15.5], uv_ros),
        ] + crossed_cards(1, 7, 8, 15, 15.5, 8, uv_side)

    elif name == "pecopteris":
        rm0, stem = hex_rgba("#3E2F23"), hex_rgba("#8E7A56")
        l0, l1, l2 = hex_rgba("#325D22"), hex_rgba("#4E8A36"), hex_rgba("#76B64B")
        at.tile_fill(0, 0, rm0)
        for x in range(0, 16, 2):
            at.area_line([(x, 0), (x, 15)], hex_rgba("#544030"))
        at.tile_fill(1, 0, stem)
        for y in range(16):
            if y % 3 == 0:
                at.tile_rect(1, 0, 0, y, 15, y, fill=rm0)
        # Comb-like parallel linear pinnules on horizontal umbrella canopy
        for i in range(8):
            a = i * math.pi / 4.0
            rx, ry = int(48 + 15 * math.cos(a)), int(48 + 15 * math.sin(a))
            at.area_line([(48, 48), (rx, ry)], stem, width=1)
            nx, ny = -math.sin(a), math.cos(a)
            for k in range(3, 15, 2):
                px_c, py_c = 48 + k * math.cos(a), 48 + k * math.sin(a)
                span = 3.6 if k < 12 else 2.0
                at.area_line([(int(px_c - span * nx), int(py_c - span * ny)), (int(px_c + span * nx), int(py_c + span * ny))],
                             l1 if (k // 2) % 2 == 0 else l2, width=2)
        at.area_line([(16, 60), (1, 36)], stem, width=2)
        at.area_line([(16, 60), (31, 36)], stem, width=2)
        for k in range(3, 15, 2):
            at.area_line([(16 - k, 60 - int(k * 1.4)), (16 - k, 55 - int(k * 1.4))], l1, width=2)
            at.area_line([(16 + k, 60 - int(k * 1.4)), (16 + k, 55 - int(k * 1.4))], l2, width=2)
        uv_r, uv_s = at.uv(0, 0), at.uv(1, 0)
        uv_top, uv_side = at.uv_area(32, 32, 64, 64), at.uv_area(0, 32, 32, 64)
        elements += [
            solid_box([4.5, 0, 4.5], [11.5, 3.6, 11.5], uv_r),
            solid_box([6.2, 3.6, 6.2], [9.8, 10.8, 9.8], uv_s),
            card_ud([0.2, 11.6, 0.2], [15.8, 11.75, 15.8], uv_top),
            card_ud([1.0, 12.6, 1.0], [15.0, 12.75, 15.0], uv_top, rot={"origin": [8, 12.6, 8], "axis": "y", "angle": 22.5}),
        ] + crossed_cards(0.2, 8.5, 8, 15.8, 15.8, 8, uv_side)

    elif name == "sagenopteris":
        st, l0, l1, vein = hex_rgba("#6E5A3E"), hex_rgba("#46722B"), hex_rgba("#66983E"), hex_rgba("#8EB85A")
        at.tile_fill(0, 0, st)
        # Signature 4-lobed palmate clover-leaf fan in (32,32)-(64,64)
        for dx, dy in ((-6, -6), (6, -6), (-6, 5), (6, 5)):
            cx, cy = 48 + dx, 48 + dy
            at.d.ellipse((cx - 5, cy - 5, cx + 5, cy + 5), fill=l1, outline=l0)
            at.area_line([(48, 48), (cx, cy)], vein, width=1)
        at.d.ellipse((46, 46, 50, 50), fill=st)
        # Vertical 4-lobe frond card
        for dx, dy in ((-7, -9), (7, -9), (-9, -3), (9, -3)):
            cx, cy = 16 + dx, 50 + dy
            at.d.ellipse((cx - 4, cy - 4, cx + 4, cy + 4), fill=l1, outline=l0)
            at.area_line([(16, 54), (cx, cy)], vein, width=1)
        uv_s = at.uv(0, 0)
        uv_top, uv_side = at.uv_area(32, 32, 64, 64), at.uv_area(0, 32, 32, 64)
        for bx, bz, ax, ang, top in ((6.0, 8.0, "z", 22.5, 9.0), (10.0, 8.0, "z", -22.5, 8.5), (8.0, 6.0, "x", 22.5, 8.8), (8.0, 10.0, "x", -22.5, 9.5)):
            elements.append(solid_box([bx - 0.45, 0, bz - 0.45], [bx + 0.45, top, bz + 0.45], uv_s,
                                      rot={"origin": [bx, 0, bz], "axis": ax, "angle": ang}))
        elements += [
            card_ud([1.5, 8.8, 1.5], [14.5, 8.95, 14.5], uv_top, rot={"origin": [8, 8.8, 8], "axis": "x", "angle": 22.5}),
            card_ud([2.0, 10.4, 2.0], [14.0, 10.55, 14.0], uv_top, rot={"origin": [8, 10.4, 8], "axis": "z", "angle": -22.5}),
        ] + crossed_cards(1, 2, 8, 15, 12.5, 8, uv_side)

    elif name == "pachypteris":
        bk, rach, wx0, wx1, hi = hex_rgba("#644A32"), hex_rgba("#526036"), hex_rgba("#2B4E2E"), hex_rgba("#3D6B40"), hex_rgba("#5D885B")
        at.tile_fill(0, 0, bk)
        at.tile_fill(1, 0, rach)
        # Stiff upright waxy coastal tongue pinnae
        for x0 in (10, 16, 22):
            at.area_line([(16, 62), (x0, 36)], rach, width=2)
            for y in range(38, 56, 4):
                tx = int(16 + (x0 - 16) * (62 - y) / 26.0)
                at.d.ellipse((tx - 3, y - 2, tx + 3, y + 2), fill=wx1, outline=wx0)
                at.area_px(tx, y - 1, hi)
        uv_b = at.uv(0, 0)
        uv_f = at.uv_area(0, 32, 32, 64)
        elements += [
            solid_box([6.6, 2.2, 6.6], [9.4, 8.0, 9.4], uv_b),
            solid_box([4.2, 0, 7.2], [5.8, 3.6, 8.8], uv_b, rot={"origin": [5.2, 0, 8], "axis": "z", "angle": -22.5}),
            solid_box([10.2, 0, 7.2], [11.8, 3.6, 8.8], uv_b, rot={"origin": [10.8, 0, 8], "axis": "z", "angle": 22.5}),
            solid_box([7.2, 0, 4.2], [8.8, 3.6, 5.8], uv_b, rot={"origin": [8, 0, 5.2], "axis": "x", "angle": 22.5}),
            solid_box([7.2, 0, 10.2], [8.8, 3.6, 11.8], uv_b, rot={"origin": [8, 0, 10.8], "axis": "x", "angle": -22.5}),
        ] + crossed_cards(1, 5.5, 8, 15, 15.8, 8, uv_f)

    elif name == "sanmiguelia":
        st, spk = hex_rgba("#8A7D56"), hex_rgba("#D6BC68")
        pl0, pl1, pl2 = hex_rgba("#235724"), hex_rgba("#3D8E38"), hex_rgba("#5CB050")
        at.tile_fill(0, 0, st)
        for y in range(0, 16, 4):
            at.tile_rect(0, 0, 0, y, 15, y, fill=shade(st, 0.78))
        at.tile_fill(1, 0, spk)
        for y in range(1, 15, 2):
            at.tile_rect(1, 0, 2, y, 13, y, fill=hex_rgba("#9E7A3E"))
        # Broad accordion-pleated elliptic blade in (0,32)-(32,64)
        for px0, py0 in ((16, 58),):
            at.area_poly([(16, 62), (3, 44), (16, 33), (29, 44)], pl1, outline=pl0)
            for k in range(-9, 10, 3):
                at.area_line([(16, 60), (16 + k, 41)], pl0 if (k // 3) % 2 == 0 else pl2, width=1)
        # Star rosette of broad pleated leaves in (32,32)-(64,64)
        for a_deg in range(0, 360, 60):
            r = math.radians(a_deg)
            tx, ty = int(48 + 14 * math.cos(r)), int(48 + 14 * math.sin(r))
            nx, ny = -3 * math.sin(r), 3 * math.cos(r)
            at.area_poly([(48, 48), (int((48 + tx) / 2 + nx), int((48 + ty) / 2 + ny)), (tx, ty), (int((48 + tx) / 2 - nx), int((48 + ty) / 2 - ny))], pl1, outline=pl0)
            at.area_line([(48, 48), (tx, ty)], pl2, width=1)
        uv_s, uv_sp = at.uv(0, 0), at.uv(1, 0)
        uv_leaf, uv_top = at.uv_area(0, 32, 32, 64), at.uv_area(32, 32, 64, 64)
        elements += [
            solid_box([6.2, 0, 6.2], [9.8, 9.2, 9.8], uv_s),
            solid_box([5.4, 8.8, 7.2], [6.8, 14.8, 8.6], uv_sp),
            solid_box([9.2, 9.4, 7.2], [10.6, 15.4, 8.6], uv_sp),
            card_ud([0.5, 7.5, 0.5], [15.5, 7.65, 15.5], uv_top),
        ] + crossed_cards(0.5, 2, 8, 15.5, 14, 8, uv_leaf)

    elif name == "ancient_moss":
        m0, m1, m2 = hex_rgba("#2B5820"), hex_rgba("#52902E"), hex_rgba("#7EB840")
        seta, cap1, cap2 = hex_rgba("#9A5029"), hex_rgba("#B87B28"), hex_rgba("#8AC43E")
        at.tile_fill(0, 0, m0)
        rng = random.Random("moss_pad")
        for y in range(16):
            for x in range(16):
                at.tile_px(0, 0, x, y, m2 if rng.random() > 0.65 else (m1 if rng.random() > 0.35 else m0))
        at.tile_fill(1, 0, seta)
        at.tile_fill(2, 0, cap1)
        at.tile_rect(2, 0, 4, 4, 11, 11, fill=cap2)
        uv_m, uv_se, uv_ca = at.uv(0, 0), at.uv(1, 0), at.uv(2, 0)
        elements += [
            solid_box([0.5, 0, 0.5], [15.5, 1.8, 15.5], uv_m),
            solid_box([2.0, 1.8, 2.0], [9.0, 3.3, 8.5], uv_m),
            solid_box([7.5, 1.8, 6.5], [14.0, 3.8, 13.5], uv_m),
            solid_box([3.5, 1.8, 8.5], [8.5, 2.9, 14.0], uv_m),
        ]
        for sx, sz, sh in ((4.2, 4.5, 7.2), (10.5, 9.5, 8.0), (12.0, 4.0, 6.5), (5.5, 11.5, 6.8), (8.2, 7.8, 7.6)):
            elements.append(solid_box([sx - 0.25, 2.5, sz - 0.25], [sx + 0.25, sh, sz + 0.25], uv_se))
            elements.append(solid_box([sx - 0.55, sh, sz - 0.55], [sx + 0.55, sh + 1.0, sz + 0.55], uv_ca))

    elif name == "fern_meadow":
        st = hex_rgba("#6E3B2B")
        l0, l1, l2 = hex_rgba("#285224"), hex_rgba("#48822E"), hex_rgba("#7EB646")
        at.tile_fill(0, 0, st)
        # Coral-fern horizontal lacy tier cards in (0,32)-(32,64) and (32,32)-(64,64)
        for ox, oy, tone in ((16, 48, l1), (48, 48, l2)):
            for i in range(8):
                a = i * math.pi / 4.0
                rx, ry = int(ox + 14 * math.cos(a)), int(oy + 14 * math.sin(a))
                at.area_line([(ox, oy), (rx, ry)], st, width=1)
                nx, ny = -3 * math.sin(a), 3 * math.cos(a)
                for k in (5, 9, 13):
                    px_c, py_c = ox + k * math.cos(a), oy + k * math.sin(a)
                    at.area_line([(int(px_c - nx), int(py_c - ny)), (int(px_c + nx), int(py_c + ny))], tone if k != 9 else l0, width=2)
        uv_s = at.uv(0, 0)
        uv_low, uv_hi = at.uv_area(0, 32, 32, 64), at.uv_area(32, 32, 64, 64)
        elements += [
            solid_box([7.4, 0, 7.4], [8.6, 6.8, 8.6], uv_s),
            card_ud([0.5, 1.6, 0.5], [15.5, 1.75, 15.5], uv_low),
            card_ud([1.0, 4.2, 1.0], [15.0, 4.35, 15.0], uv_hi, rot={"origin": [8, 4.2, 8], "axis": "y", "angle": 22.5}),
            card_ud([2.0, 6.8, 2.0], [14.0, 6.95, 14.0], uv_hi, rot={"origin": [8, 6.8, 8], "axis": "y", "angle": -22.5}),
        ] + crossed_cards(1, 0.5, 8, 15, 7.5, 8, uv_low)

    elif name == "archaefructus":
        st, l0, l1, pod, pol = hex_rgba("#7EA86A"), hex_rgba("#4A8450"), hex_rgba("#6EB474"), hex_rgba("#8C5E36"), hex_rgba("#D6B24E")
        at.tile_fill(0, 0, st)
        at.tile_fill(1, 0, pod)
        at.tile_rect(1, 0, 3, 2, 12, 13, fill=pol, outline=pod)
        # Feathery dissected submerged fan segments
        for cx, cy in ((16, 48), (48, 48)):
            for i in range(-4, 5):
                a = math.radians(i * 18)
                at.area_line([(cx, cy + 10), (int(cx + 12 * math.sin(a)), int(cy - 12 * math.cos(a)))], l0 if i % 2 == 0 else l1, width=1)
        uv_s, uv_f = at.uv(0, 0), at.uv(1, 0)
        uv_fan = at.uv_area(0, 32, 32, 64)
        elements += [
            solid_box([5.5, 0, 5.5], [10.5, 1.2, 10.5], uv_s),
            solid_box([6.6, 0.8, 6.6], [7.6, 14.2, 7.6], uv_s, rot={"origin": [7.1, 1, 7.1], "axis": "z", "angle": 22.5}),
            solid_box([8.4, 0.8, 8.4], [9.4, 15.0, 9.4], uv_s, rot={"origin": [8.9, 1, 8.9], "axis": "z", "angle": -22.5}),
            solid_box([3.2, 11.6, 6.5], [4.6, 14.2, 7.9], uv_f),
            solid_box([11.8, 12.2, 7.8], [13.2, 14.8, 9.2], uv_f),
        ] + crossed_cards(1.5, 2.5, 8, 14.5, 11.5, 8, uv_fan)

    elif name == "ancient_kelp":
        st, bl0, bl1, pneu = hex_rgba("#685A28"), hex_rgba("#6E782B"), hex_rgba("#A2AD3E"), hex_rgba("#E4D84F")
        at.tile_fill(0, 0, st)
        at.tile_fill(1, 0, pneu)
        at.tile_rect(1, 0, 3, 3, 12, 12, fill=hex_rgba("#FFF08A"))
        # Ruffled broad corrugated golden-olive kelp ribbons arching outward on both sides of stipe
        for cx in (16, 48):
            for side_sgn, y_off in ((-1, 34), (1, 38), (-1, 46), (1, 50)):
                for dx in range(1, 13):
                    ry = y_off + int(2.5 * math.sin(dx * 0.65))
                    thick = 3 if dx < 9 else 1
                    col = bl1 if (dx + side_sgn) % 3 != 0 else bl0
                    at.area_line([(cx + side_sgn * dx, ry - thick), (cx + side_sgn * dx, ry + thick)], col)
            at.area_line([(cx, 34), (cx, 62)], shade(bl1, 1.15), width=2)
        uv_s, uv_p = at.uv(0, 0), at.uv(1, 0)
        uv_blade = at.uv_area(0, 32, 32, 64)
        elements += [
            solid_box([5.0, 0, 5.0], [11.0, 1.8, 11.0], uv_s),
            solid_box([7.3, 1.5, 7.3], [8.7, 15.8, 8.7], uv_s),
            solid_box([5.8, 4.2, 7.3], [7.2, 5.8, 8.7], uv_p),
            solid_box([8.8, 8.8, 7.3], [10.2, 10.4, 8.7], uv_p),
            solid_box([7.3, 12.6, 5.8], [8.7, 14.2, 7.2], uv_p),
        ] + crossed_cards(1.0, 2.0, 8, 15.0, 15.8, 8, uv_blade)

    model = {
        "parent": "minecraft:block/block",
        "render_type": "minecraft:cutout",
        "textures": {"tex": rid(f"block/{name}"), "particle": rid(f"block/{name}")},
        "elements": elements,
        "display": DISPLAY_3D,
    }
    validate_model(name, model)
    return at.img, model


# ==============================================================================
# PART C: 3D MULTI-ANGLE PREVIEW RENDERER (ALL 12 TREES + ALL 18 PLANTS)
# ==============================================================================
def write_flora_preview(out_path: str):
    from generate_lab_art import _model_quads, render_mc_block_model

    flora = CONFIG["flora"]
    trees, land, water = flora["trees"], flora["land"], flora["water"]

    # Sheet: Top section (12 trees x 1 card each: 4x3) + Bottom section (18 3D plants: 6x3)
    W = 1480
    H = 1420
    sheet = Image.new("RGBA", (W, H), (16, 20, 28, 255))
    d = ImageDraw.Draw(sheet)

    ft = ImageFont.truetype("C:/Windows/Fonts/segoeuib.ttf", 24) if Path("C:/Windows/Fonts/segoeuib.ttf").exists() else ImageFont.load_default()
    fh = ImageFont.truetype("C:/Windows/Fonts/segoeuib.ttf", 14) if Path("C:/Windows/Fonts/segoeuib.ttf").exists() else ImageFont.load_default()
    fs = ImageFont.truetype("C:/Windows/Fonts/segoeui.ttf", 11) if Path("C:/Windows/Fonts/segoeui.ttf").exists() else ImageFont.load_default()

    d.text((24, 20), "DINOWORLD — THIẾT KẾ LẠI TOÀN BỘ 30 LOÀI THỰC VẬT CỔ ĐẠI (DỰA TRÊN ẢNH THỰC VẬT HỌC)", font=ft, fill=(242, 248, 255, 255))
    d.text((24, 52), "Phần 1: 12 Cây gỗ (Vỏ thân · Đầu gỗ · Ván · Tán lá · Cây non 3D) | Phần 2: 18 Thực vật cạn & thủy sinh 3D đa khối (0 dùng lại X-cross cũ)",
           font=fs, fill=(156, 178, 202, 255))

    # Section 1: 12 Trees in 4 columns x 3 rows
    d.text((24, 80), "1. 12 HỆ CÂY GỖ CỔ ĐẠI (48 BLOCKS)", font=fh, fill=(135, 232, 224, 255))
    cw, ch = 356, 132
    for idx, t in enumerate(trees):
        r, c = divmod(idx, 4)
        x = 24 + c * (cw + 4)
        y = 104 + r * (ch + 6)
        d.rounded_rectangle((x, y, x + cw, y + ch), radius=8, fill=(26, 33, 44, 255), outline=(62, 76, 98, 255))
        d.text((x + 12, y + 8), f"{idx + 1}. {t.replace('_', ' ').title()}", font=fh, fill=(240, 246, 255, 255))

        for ti, suf in enumerate((f"{t}_log", f"{t}_log_top", f"{t}_planks", f"{t}_leaves")):
            im = Image.open(ASSET / f"textures/block/{suf}.png").convert("RGBA").resize((52, 52), Image.NEAREST)
            bx = x + 12 + ti * 60
            by = y + 34
            d.rectangle((bx - 1, by - 1, bx + 53, by + 53), fill=(18, 22, 28, 255), outline=(72, 86, 106, 255))
            sheet.alpha_composite(im, (bx, by))
            lbl = ("Vỏ", "Cắt", "Ván", "Lá")[ti]
            d.text((bx + 26, by + 62), lbl, font=fs, fill=(168, 184, 204, 255), anchor="mm")

        # 3D Sapling render
        sap_m = json.loads((ASSET / f"models/block/{t}_sapling.json").read_text(encoding="utf-8"))
        sap_t = np.array(Image.open(ASSET / f"textures/block/{t}_sapling.png").convert("RGBA"), dtype=np.uint8)
        quads = _model_quads(sap_m, sap_t, 0.0)
        ren = render_mc_block_model(quads, sap_t, (0.62, 0.45, -0.78), out_size=90, ss=2)
        sheet.alpha_composite(ren, (x + 258, y + 26))
        d.text((x + 303, y + 118), "Cây non 3D", font=fs, fill=(146, 224, 180, 255), anchor="mm")

    # Section 2: 18 Land + Water 3D plants in 6 columns x 3 rows
    sec2_y = 528
    d.text((24, sec2_y), "2. 16 THỰC VẬT TRÊN CẠN & 2 THỦY SINH (18 MODEL 3D ĐA KHỐI)", font=fh, fill=(245, 212, 110, 255))
    pcw, pch = 236, 272
    for idx, n in enumerate(land + water):
        r, c = divmod(idx, 6)
        x = 24 + c * (pcw + 4)
        y = sec2_y + 24 + r * (pch + 6)
        is_water = n in water
        d.rounded_rectangle((x, y, x + pcw, y + pch), radius=8, fill=(22, 34, 46, 255) if is_water else (26, 33, 42, 255),
                            outline=(64, 142, 184, 255) if is_water else (64, 82, 98, 255))
        vi_name = CONFIG["blocks"][n]["vi"]
        d.text((x + 12, y + 10), f"{idx + 1}. {n.replace('_', ' ').title()}", font=fh, fill=(125, 226, 255, 255) if is_water else (138, 232, 168, 255))
        d.text((x + 12, y + 28), vi_name, font=fs, fill=(176, 194, 214, 255))

        pm = json.loads((ASSET / f"models/block/{n}.json").read_text(encoding="utf-8"))
        pt = np.array(Image.open(ASSET / f"textures/block/{n}.png").convert("RGBA"), dtype=np.uint8)
        quads = _model_quads(pm, pt, 0.0)
        bx, by = x + 16, y + 48
        d.rounded_rectangle((bx, by, bx + pcw - 32, by + 196), radius=6, fill=(18, 24, 32, 255), outline=(48, 62, 78, 255))
        ren = render_mc_block_model(quads, pt, (0.64, 0.44, -0.76), out_size=184, ss=2)
        sheet.alpha_composite(ren, (bx + 10, by + 6))
        d.text((x + pcw // 2, y + pch - 14), f"{len(pm['elements'])} khối 3D · {'Thủy sinh' if is_water else 'Cạn'}",
               font=fs, fill=(154, 174, 196, 255), anchor="mm")

    out = Path(out_path)
    out.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(out)
    print(f"Saved 30-family paleoflora preview to {out} ({sheet.size[0]}x{sheet.size[1]})")


REFUGE_BIOMES = [
    "minecraft:mushroom_fields",
    "minecraft:bamboo_jungle",
    "minecraft:sparse_jungle",
    "minecraft:old_growth_pine_taiga",
    "minecraft:old_growth_spruce_taiga",
]

REFUGE_SPAWNS = [
    {"type": "dinoworld:t_rex", "weight": 20, "minCount": 1, "maxCount": 2},
    {"type": "dinoworld:triceratops", "weight": 28, "minCount": 2, "maxCount": 4},
    {"type": "dinoworld:velociraptor", "weight": 26, "minCount": 2, "maxCount": 4},
    {"type": "dinoworld:stegosaurus", "weight": 25, "minCount": 2, "maxCount": 4},
    {"type": "dinoworld:brachiosaurus", "weight": 20, "minCount": 1, "maxCount": 3},
    {"type": "dinoworld:parasauralophus", "weight": 26, "minCount": 2, "maxCount": 4},
    {"type": "dinoworld:spinosaurus", "weight": 18, "minCount": 1, "maxCount": 2},
    {"type": "dinoworld:ankylosaurus", "weight": 24, "minCount": 2, "maxCount": 3},
    {"type": "dinoworld:pteranodon", "weight": 24, "minCount": 2, "maxCount": 4},
    {"type": "dinoworld:therizinosaurus", "weight": 20, "minCount": 1, "maxCount": 2},
]


def write_overworld_flora_modifiers(trees, land, water):
    """Register subtle Overworld prehistoric flora plus dense Primeval Refuge biomes."""
    write(DATA / "neoforge/biome_modifier/overworld_paleoflora_trees.json", {
        "type": "neoforge:add_features",
        "biomes": [
            "minecraft:forest",
            "minecraft:flower_forest",
            "minecraft:birch_forest",
            "minecraft:old_growth_birch_forest",
            "minecraft:dark_forest",
            "minecraft:jungle",
            "minecraft:sparse_jungle",
            "minecraft:bamboo_jungle",
            "minecraft:plains",
            "minecraft:sunflower_plains",
            "minecraft:meadow",
            "minecraft:savanna",
            "minecraft:savanna_plateau",
            "minecraft:taiga",
            "minecraft:old_growth_pine_taiga",
            "minecraft:old_growth_spruce_taiga",
            "minecraft:swamp",
            "minecraft:mangrove_swamp",
        ],
        "features": sorted([rid(t + "_tree") for t in trees]),
        "step": "vegetal_decoration",
    })
    write(DATA / "neoforge/biome_modifier/overworld_paleoflora_plants.json", {
        "type": "neoforge:add_features",
        "biomes": "#minecraft:is_overworld",
        "features": sorted([rid(p + "_patch") for p in land]),
        "step": "vegetal_decoration",
    })
    write(DATA / "neoforge/biome_modifier/overworld_paleoflora_water.json", {
        "type": "neoforge:add_features",
        "biomes": [
            "minecraft:ocean",
            "minecraft:deep_ocean",
            "minecraft:warm_ocean",
            "minecraft:lukewarm_ocean",
            "minecraft:deep_lukewarm_ocean",
            "minecraft:cold_ocean",
            "minecraft:deep_cold_ocean",
            "minecraft:river",
        ],
        "features": sorted([rid(w + "_patch") for w in water]),
        "step": "vegetal_decoration",
    })
    write(DATA / "neoforge/biome_modifier/overworld_refuge_flora.json", {
        "type": "neoforge:add_features",
        "biomes": REFUGE_BIOMES,
        "features": sorted([rid(t + "_tree_refuge") for t in trees] + [rid(p + "_patch_refuge") for p in land]),
        "step": "vegetal_decoration",
    })
    write(DATA / "neoforge/biome_modifier/overworld_refuge_spawns.json", {
        "type": "neoforge:add_spawns",
        "biomes": REFUGE_BIOMES,
        "spawners": REFUGE_SPAWNS,
    })


def generate(preview_path=None):
    flora = CONFIG["flora"]
    trees = flora["trees"]
    land = flora["land"]
    water = flora["water"]
    write_overworld_flora_modifiers(trees, land, water)

    # 1. 12 Prehistoric Trees (Overworld + dense Giant Dinosaur Era + Sparse Ice Age + bespoke textures)
    for idx, s in enumerate(trees):
        spec = TREE_SPECS[s]
        feat = vanilla("worldgen/configured_feature/" + spec["preset"])
        c = feat["config"]
        c["trunk_provider"]["state"]["Name"] = rid(s + "_log")
        c["foliage_provider"]["state"]["Name"] = rid(s + "_leaves")
        c["trunk_placer"]["base_height"] = spec["height"]
        write(DATA / f"worldgen/configured_feature/{s}_tree.json", feat)

        giant_feat = json.loads(json.dumps(feat))
        giant_feat["config"]["trunk_placer"]["base_height"] = spec["height"] + 6
        if "height_rand_a" in giant_feat["config"]["trunk_placer"]:
            giant_feat["config"]["trunk_placer"]["height_rand_a"] += 3
        write(DATA / f"worldgen/configured_feature/{s}_giant_tree.json", giant_feat)

        place = vanilla("worldgen/placed_feature/trees_plains")
        place["feature"] = rid(s + "_tree")
        place["placement"][0] = {"type": "minecraft:rarity_filter", "chance": 24}
        place["placement"][-2]["predicate"]["state"]["Name"] = rid(s + "_sapling")
        write(DATA / f"worldgen/placed_feature/{s}_tree.json", place)

        place_refuge = json.loads(json.dumps(place))
        place_refuge["placement"][0] = {"type": "minecraft:count", "count": 2}
        write(DATA / f"worldgen/placed_feature/{s}_tree_refuge.json", place_refuge)

        place_era = json.loads(json.dumps(place))
        place_era["placement"][0] = {"type": "minecraft:count", "count": 4}
        write(DATA / f"worldgen/placed_feature/{s}_tree_era.json", place_era)

        place_giant_era = json.loads(json.dumps(place_era))
        place_giant_era["feature"] = rid(s + "_giant_tree")
        place_giant_era["placement"][0] = {"type": "minecraft:count", "count": 5}
        write(DATA / f"worldgen/placed_feature/{s}_giant_tree_era.json", place_giant_era)

        place_sparse_era = json.loads(json.dumps(place))
        place_sparse_era["placement"][0] = {"type": "minecraft:rarity_filter", "chance": 5}
        write(DATA / f"worldgen/placed_feature/{s}_sparse_tree_era.json", place_sparse_era)

        recipe(s + "_planks", [s + "_log"], 4)
        table = loot([(s + "_sapling", 1)])
        table["pools"][0]["conditions"] = [{"condition": "minecraft:random_chance", "chance": 0.10}]
        write(DATA / f"loot_table/blocks/{s}_leaves.json", table)

        # Save bespoke bark side/top, planks, and cutout leaves
        log_side, log_top = make_log_textures(s, spec)
        for tex_name, img in ((f"{s}_log", log_side), (f"{s}_log_top", log_top),
                              (f"{s}_planks", make_planks_texture(s, spec)),
                              (f"{s}_leaves", make_leaves_texture(s, spec))):
            tp = ASSET / f"textures/block/{tex_name}.png"
            tp.parent.mkdir(parents=True, exist_ok=True)
            img.save(tp)

        write(ASSET / f"models/block/{s}_log.json", {
            "parent": "minecraft:block/cube_column",
            "textures": {"end": rid(f"block/{s}_log_top"), "side": rid(f"block/{s}_log")},
        })
        write(ASSET / f"blockstates/{s}_log.json", {
            "variants": {
                f"axis={axis}": dict(model=rid("block/" + s + "_log"), **rot)
                for axis, rot in [("x", {"x": 90, "y": 90}), ("y", {}), ("z", {"x": 90})]
            }
        })
        write(ASSET / f"models/block/{s}_planks.json", {
            "parent": "minecraft:block/cube_all",
            "textures": {"all": rid(f"block/{s}_planks")},
        })
        write(ASSET / f"models/block/{s}_leaves.json", {
            "parent": "minecraft:block/leaves",
            "render_type": "minecraft:cutout_mipped",
            "textures": {"all": rid(f"block/{s}_leaves")},
        })

        sap_img, sap_model = make_tree_sapling(s, spec)
        sap_img.save(ASSET / f"textures/block/{s}_sapling.png")
        write(ASSET / f"models/block/{s}_sapling.json", sap_model)
        write(ASSET / f"models/item/{s}_sapling.json", {"parent": rid(f"block/{s}_sapling")})

    # 2. 16 Land + 2 Aquatic Prehistoric Plants (worldgen patches + custom 3D JSON models & 64x64 atlases)
    for n in land + water:
        feat = vanilla("worldgen/configured_feature/patch_grass")
        cfg = feat["config"]
        cfg["tries"] = 15
        cfg["feature"]["feature"]["config"]["to_place"]["state"] = {"Name": rid(n)}
        if n in water:
            cfg["feature"]["placement"][0]["predicate"]["blocks"] = "minecraft:water"
        write(DATA / f"worldgen/configured_feature/{n}_patch.json", feat)
        base_patch = {
            "feature": rid(n + "_patch"),
            "placement": [
                {"type": "minecraft:rarity_filter", "chance": 10 if n in water else 16},
                {"type": "minecraft:in_square"},
                {"type": "minecraft:heightmap", "heightmap": "OCEAN_FLOOR_WG" if n in water else "WORLD_SURFACE_WG"},
                {"type": "minecraft:biome"},
            ],
        }
        write(DATA / f"worldgen/placed_feature/{n}_patch.json", base_patch)
        if n in land:
            refuge_patch = json.loads(json.dumps(base_patch))
            refuge_patch["placement"][0] = {"type": "minecraft:count", "count": 3}
            write(DATA / f"worldgen/placed_feature/{n}_patch_refuge.json", refuge_patch)
        era_patch = json.loads(json.dumps(base_patch))
        era_patch["placement"][0] = {"type": "minecraft:count", "count": 7 if n in water else 5}
        write(DATA / f"worldgen/placed_feature/{n}_patch_era.json", era_patch)

        p_img, p_model = build_3d_plant(n)
        tp = ASSET / f"textures/block/{n}.png"
        tp.parent.mkdir(parents=True, exist_ok=True)
        p_img.save(tp)
        write(ASSET / f"models/block/{n}.json", p_model)
        write(ASSET / f"models/item/{n}.json", {"parent": rid(f"block/{n}")})

    # 3. Tags
    for suffix, tag in [("log", "logs"), ("planks", "planks"), ("sapling", "saplings"), ("leaves", "leaves")]:
        for registry in ("block", "item"):
            tagged(registry, tag, [s + "_" + suffix for s in trees])
    tagged("block", "mineable/axe", [s + "_" + k for s in trees for k in ["log", "planks"]])
    tag = DATA / "tags/item/foods/herbivore.json"
    items = json.loads(tag.read_bytes())
    items["values"] = sorted(set(items["values"] + [rid(n) for n in land + water]))
    write(tag, items)

    # Keep the approved cuboid canopies and fiddlehead silhouettes on regeneration.
    from generate_bone_weapons_and_flora import generate_flora
    generate_flora()

    print(f"Generated redesigned 3D models & textures for {len(trees)} trees and {len(land) + len(water)} 3D land/aquatic plants.")
    if preview_path:
        write_flora_preview(preview_path)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--preview", help="Optional preview output sheet path for all 30 paleoflora genera.")
    args = parser.parse_args()
    generate(args.preview)
