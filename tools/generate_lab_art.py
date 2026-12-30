"""Generate 3D custom JSON block models, 64x64 pixel-art atlases, directional blockstates, fossil veins, time gates, and 3D inspection previews."""
import argparse
from io import BytesIO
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

from generate_expansion import ASSET, CONFIG, DATA, ROOT, loot, rid, write

MACHINES = (
    "dna_analyzer",
    "archaeology_analyzer",
    "egg_incubator",
    "dna_splicer",
    "hybrid_splicing_chamber",
    "food_synthesizer",
    "feeder",
    "time_machine",
)
VALID_ANGLES = {-45.0, -22.5, 0.0, 22.5, 45.0}


def hex_rgba(h, a=255):
    h = h.lstrip("#")
    return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16), a)


class TileAtlas:
    """64x64 RGBA texture atlas divided into a 4x4 grid of 16x16 tiles (4x4 UV units each)."""

    def __init__(self):
        self.img = Image.new("RGBA", (64, 64), (0, 0, 0, 0))
        self.d = ImageDraw.Draw(self.img)

    def tile_box(self, tx, ty):
        return tx * 16, ty * 16

    def uv(self, tx, ty, px0=0, py0=0, px1=16, py1=16):
        return [
            round(tx * 4.0 + px0 * 0.25, 4),
            round(ty * 4.0 + py0 * 0.25, 4),
            round(tx * 4.0 + px1 * 0.25, 4),
            round(ty * 4.0 + py1 * 0.25, 4),
        ]

    def fill(self, tx, ty, col):
        ox, oy = self.tile_box(tx, ty)
        self.d.rectangle((ox, oy, ox + 15, oy + 15), fill=col)

    def rect(self, tx, ty, px0, py0, px1, py1, fill=None, outline=None):
        ox, oy = self.tile_box(tx, ty)
        self.d.rectangle((ox + px0, oy + py0, ox + px1, oy + py1), fill=fill, outline=outline)

    def line(self, tx, ty, pts, fill, width=1):
        ox, oy = self.tile_box(tx, ty)
        shifted = [(ox + x, oy + y) for x, y in pts]
        self.d.line(shifted, fill=fill, width=width)

    def point(self, tx, ty, x, y, fill):
        ox, oy = self.tile_box(tx, ty)
        self.img.putpixel((ox + x, oy + y), fill)

    def bevel_panel(self, tx, ty, fill, hi, lo, edge):
        self.rect(tx, ty, 0, 0, 15, 15, fill=fill, outline=edge)
        self.line(tx, ty, [(1, 1), (14, 1)], hi)
        self.line(tx, ty, [(1, 1), (1, 14)], hi)
        self.line(tx, ty, [(1, 14), (14, 14)], lo)
        self.line(tx, ty, [(14, 1), (14, 14)], lo)

    def rivets(self, tx, ty, col, coords=((2, 2), (13, 2), (2, 13), (13, 13))):
        for x, y in coords:
            self.point(tx, ty, x, y, col)

    def vents(self, tx, ty, y0, count, dark, hi, x0=3, x1=12):
        for i in range(count):
            y = y0 + i * 2
            self.line(tx, ty, [(x0, y), (x1, y)], dark)
            self.line(tx, ty, [(x0, y + 1), (x1, y + 1)], hi)

    def glass_tile(self, tx, ty, tint_rgba, border_rgba, streak_rgba):
        self.fill(tx, ty, tint_rgba)
        self.rect(tx, ty, 0, 0, 15, 15, outline=border_rgba)
        for k in range(3):
            self.line(tx, ty, [(2 + k, 5 - k), (5 - k, 2 + k)], streak_rgba)
        self.line(tx, ty, [(10, 13), (13, 10)], streak_rgba)
        self.line(tx, ty, [(2, 3), (2, 12)], (220, 248, 255, min(255, tint_rgba[3] + 75)))


def face_def(tex_key, uv, rot=0, cull=None):
    out = {"texture": f"#{tex_key}", "uv": uv}
    if rot:
        out["rotation"] = rot
    if cull:
        out["cullface"] = cull
    return out


def elem(frm, to, faces, rot=None, emissive=False):
    e = {"from": [round(v, 4) for v in frm], "to": [round(v, 4) for v in to], "faces": faces}
    if rot:
        ox, oy, oz = rot["origin"]
        e["rotation"] = {
            "origin": [round(ox, 4), round(oy, 4), round(oz, 4)],
            "axis": rot["axis"],
            "angle": rot["angle"],
        }
        if rot.get("rescale"):
            e["rotation"]["rescale"] = True
    if emissive:
        e["shade"] = False
        e["neoforge_data"] = {"block_light": 15, "sky_light": 15}
    return e


def all_faces(uv_map, dirs=("north", "south", "east", "west", "up", "down"), tex="tex"):
    return {d: face_def(tex, uv_map[d] if isinstance(uv_map, dict) else uv_map) for d in dirs}


# ---------- 8 Redesigned 3D Machine Builders (Front = North -Z) ----------

def build_dna_analyzer():
    """Stepped DNA workstation: keyboard tray, glowing teal double-helix CRT, 3 glowing cyan drawers."""
    a = TileAtlas()
    STEEL = hex_rgba("#4b5a64")
    STEEL_HI = hex_rgba("#8799a6")
    STEEL_LO = hex_rgba("#2f3b44")
    EDGE = hex_rgba("#182026")
    DARK = hex_rgba("#1e272e")
    FOOT = hex_rgba("#13181c")
    CRT_BG = hex_rgba("#0d2b2e")
    TEAL = hex_rgba("#48e5c2")
    MINT = hex_rgba("#b8fff0")
    CYAN = hex_rgba("#3bd2ff")
    AMBER = hex_rgba("#f5b841")
    RED = hex_rgba("#ef5350")
    GREEN = hex_rgba("#66bb6a")

    # (0,0) Steel body & vents
    a.bevel_panel(0, 0, STEEL, STEEL_HI, STEEL_LO, EDGE)
    a.rivets(0, 0, DARK)
    a.vents(0, 0, 5, 3, DARK, STEEL_HI, 3, 12)
    # (1,0) Dark chassis base + front grille
    a.bevel_panel(1, 0, DARK, STEEL, FOOT, EDGE)
    a.vents(1, 0, 4, 2, FOOT, STEEL_LO, 2, 13)
    a.rect(1, 0, 11, 10, 13, 12, fill=TEAL)
    a.rect(1, 0, 2, 10, 8, 12, fill=STEEL_LO)
    # (2,0) Top steel plate w/ vent slats
    a.bevel_panel(2, 0, STEEL_HI, hex_rgba("#b0c2cf"), STEEL, EDGE)
    a.vents(2, 0, 3, 4, STEEL_LO, hex_rgba("#c8d6e0"), 3, 12)
    # (3,0) Monitor casing front bezel w/ RGB indicator LEDs
    a.bevel_panel(3, 0, STEEL, STEEL_HI, STEEL_LO, EDGE)
    a.rect(3, 0, 2, 2, 13, 11, fill=DARK, outline=EDGE)
    a.rect(3, 0, 2, 13, 4, 14, fill=GREEN)
    a.rect(3, 0, 6, 13, 8, 14, fill=AMBER)
    a.rect(3, 0, 10, 13, 13, 14, fill=RED)
    # (0,1) Emissive CRT screen w/ glowing teal double helix
    a.fill(0, 1, CRT_BG)
    a.rect(0, 1, 0, 0, 15, 15, outline=DARK)
    for y in range(2, 14):
        x1 = int(round(7.5 + 3.6 * math.sin(y * 0.85)))
        x2 = 15 - x1
        if y % 2 == 0:
            a.line(0, 1, [(min(x1, x2), y), (max(x1, x2), y)], hex_rgba("#298a78"))
        a.point(0, 1, x1, y, TEAL)
        a.point(0, 1, x2, y, MINT)
    a.line(0, 1, [(2, 14), (13, 14)], CYAN)
    # (1,1) Slanted keyboard keys
    a.fill(1, 1, DARK)
    a.rect(1, 1, 1, 1, 14, 14, fill=STEEL_LO, outline=EDGE)
    for row in (3, 6, 9):
        for col in range(2, 14, 2):
            a.point(1, 1, col, row, hex_rgba("#b8c8d4"))
    a.rect(1, 1, 4, 12, 11, 13, fill=hex_rgba("#90a4b2"))
    a.point(1, 1, 13, 2, GREEN)
    # (2,1) Glowing cyan DNA drawer bay
    a.fill(2, 1, hex_rgba("#12394a"))
    a.rect(2, 1, 1, 1, 14, 14, fill=hex_rgba("#2288a8"), outline=EDGE)
    a.line(2, 1, [(3, 4), (12, 4)], MINT)
    a.line(2, 1, [(3, 8), (12, 8)], CYAN)
    a.rect(2, 1, 6, 11, 9, 12, fill=hex_rgba("#d8e6f0"))
    # (3,1) Translucent cyan sample tower glass
    a.glass_tile(3, 1, (70, 215, 245, 110), (140, 245, 255, 210), (220, 255, 255, 185))
    # (0,2) Rubber feet
    a.fill(0, 2, FOOT)
    # (1,2) Side cooling heatsink ribs
    a.bevel_panel(1, 2, STEEL_LO, STEEL, FOOT, EDGE)
    for x in range(2, 14, 2):
        a.line(1, 2, [(x, 2), (x, 13)], DARK)

    e = []
    # 4 corner feet
    for fx0, fx1 in ((1.5, 3.5), (12.5, 14.5)):
        for fz0, fz1 in ((2.5, 4.5), (12.5, 14.5)):
            e.append(elem([fx0, 0, fz0], [fx1, 1, fz1], all_faces(a.uv(0, 2))))
    # Plinth chassis base
    e.append(elem([1.5, 1, 2.5], [14.5, 5, 14.5], {
        "north": face_def("tex", a.uv(1, 0)),
        "south": face_def("tex", a.uv(0, 0)),
        "east": face_def("tex", a.uv(0, 0)),
        "west": face_def("tex", a.uv(0, 0)),
        "up": face_def("tex", a.uv(2, 0)),
        "down": face_def("tex", a.uv(1, 0)),
    }))
    # Tilted front keyboard tray
    e.append(elem([1.5, 3.2, 0.5], [8.5, 4.4, 3.8], {
        "north": face_def("tex", a.uv(1, 0, 1, 1, 15, 5)),
        "south": face_def("tex", a.uv(1, 0, 1, 1, 15, 5)),
        "east": face_def("tex", a.uv(1, 0, 1, 1, 6, 5)),
        "west": face_def("tex", a.uv(1, 0, 1, 1, 6, 5)),
        "up": face_def("tex", a.uv(1, 1)),
        "down": face_def("tex", a.uv(1, 0)),
    }, rot={"origin": [5.0, 4.0, 2.5], "axis": "x", "angle": -22.5}))
    # Left cantilevered CRT monitor housing
    e.append(elem([1.2, 5.0, 4.0], [8.6, 14.5, 13.5], {
        "north": face_def("tex", a.uv(3, 0)),
        "south": face_def("tex", a.uv(1, 2)),
        "east": face_def("tex", a.uv(0, 0)),
        "west": face_def("tex", a.uv(0, 0)),
        "up": face_def("tex", a.uv(2, 0)),
        "down": face_def("tex", a.uv(1, 0)),
    }))
    # CRT monitor screen bezel recessed emissive layer
    e.append(elem([1.8, 6.2, 3.7], [8.0, 13.5, 4.1], all_faces(a.uv(0, 1)), emissive=True))
    # Right DNA sample tower body + heatsink
    e.append(elem([9.2, 5.0, 3.0], [14.8, 16.0, 14.0], {
        "north": face_def("tex", a.uv(1, 0)),
        "south": face_def("tex", a.uv(1, 2)),
        "east": face_def("tex", a.uv(0, 0)),
        "west": face_def("tex", a.uv(0, 0)),
        "up": face_def("tex", a.uv(2, 0)),
        "down": face_def("tex", a.uv(1, 0)),
    }))
    e.append(elem([9.8, 5.5, 14.0], [14.2, 15.0, 15.0], all_faces(a.uv(1, 2))))
    # 3 glowing cyan slide-out DNA sample drawers
    for y0, y1 in ((6.0, 8.0), (9.2, 11.2), (12.4, 14.4)):
        e.append(elem([9.8, y0, 2.3], [14.2, y1, 3.2], all_faces(a.uv(2, 1)), emissive=True))
    # Translucent cyan sample glass door
    e.append(elem([9.6, 5.6, 1.9], [14.4, 15.0, 2.3], all_faces(a.uv(3, 1))))

    model = {
        "parent": "minecraft:block/block",
        "render_type": "minecraft:translucent",
        "textures": {"tex": rid("block/dna_analyzer"), "particle": rid("block/dna_analyzer")},
        "elements": e,
    }
    return a.img, model


def build_archaeology_analyzer():
    """Open-legged oak & sandstone archaeology bench: lower shelf w/ amber jars, sifter w/ ancient stone & lamp."""
    a = TileAtlas()
    OAK = hex_rgba("#7a5533")
    OAK_HI = hex_rgba("#9c7046")
    OAK_LO = hex_rgba("#52361c")
    WALNUT = hex_rgba("#3c2614")
    SAND = hex_rgba("#d9c296")
    SAND_LO = hex_rgba("#b59a69")
    IRON = hex_rgba("#606a72")
    IRON_HI = hex_rgba("#9aa6b0")
    BRASS = hex_rgba("#c99c3c")
    AMBER = hex_rgba("#e88e25")
    LAMP_GLOW = hex_rgba("#fff0a8")

    # (0,0) Oak wood apron & legs
    a.bevel_panel(0, 0, OAK, OAK_HI, OAK_LO, WALNUT)
    for y in (4, 8, 12):
        a.line(0, 0, [(2, y), (13, y)], OAK_LO)
    # (1,0) Apron w/ hanging hammer/brush tools silhouette
    a.bevel_panel(1, 0, OAK, OAK_HI, OAK_LO, WALNUT)
    a.rect(1, 0, 3, 4, 4, 12, fill=OAK_HI)
    a.rect(1, 0, 2, 3, 5, 5, fill=IRON_HI)
    a.rect(1, 0, 8, 5, 9, 13, fill=SAND)
    a.rect(1, 0, 7, 3, 10, 5, fill=BRASS)
    a.rect(1, 0, 12, 4, 13, 11, fill=IRON)
    # (2,0) Pale limestone/sandstone work slab
    a.bevel_panel(2, 0, SAND, hex_rgba("#efe0bf"), SAND_LO, hex_rgba("#877149"))
    a.point(2, 0, 4, 5, SAND_LO)
    a.point(2, 0, 11, 10, SAND_LO)
    # (3,0) Perforated iron sifter mesh (CUTOUT transparent holes!)
    a.fill(3, 0, (0, 0, 0, 0))
    for i in range(0, 16, 3):
        a.line(3, 0, [(i, 0), (i, 15)], IRON)
        a.line(3, 0, [(0, i), (15, i)], IRON_HI)
    a.rect(3, 0, 0, 0, 15, 15, outline=WALNUT)
    # (0,1) Carved ancient inscribed stone tablet
    a.bevel_panel(0, 1, hex_rgba("#9e8762"), hex_rgba("#c7b084"), hex_rgba("#6b593c"), WALNUT)
    a.line(0, 1, [(4, 4), (11, 4), (8, 8), (4, 8), (11, 11)], hex_rgba("#46f0c8"))
    a.rect(0, 1, 6, 5, 9, 6, fill=hex_rgba("#46f0c8"))
    # (1,1) Stone leg cap / crate
    a.bevel_panel(1, 1, IRON, IRON_HI, hex_rgba("#384046"), hex_rgba("#1e2326"))
    # (2,1) Amber specimen bottle
    a.bevel_panel(2, 1, AMBER, hex_rgba("#ffc46b"), hex_rgba("#9c520d"), WALNUT)
    a.rect(2, 1, 5, 0, 10, 3, fill=SAND)
    # (3,1) Brass gooseneck lamp & emissive lens
    a.bevel_panel(3, 1, BRASS, hex_rgba("#f5d778"), hex_rgba("#87631d"), WALNUT)
    a.fill(0, 2, LAMP_GLOW)
    a.rect(0, 2, 0, 0, 15, 15, outline=BRASS)

    e = []
    # 4 legs with stone feet + oak shafts
    for lx0, lx1 in ((1.0, 3.2), (12.8, 15.0)):
        for lz0, lz1 in ((1.0, 3.2), (12.8, 15.0)):
            e.append(elem([lx0, 0.0, lz0], [lx1, 2.0, lz1], all_faces(a.uv(1, 1))))
            e.append(elem([lx0 + 0.2, 2.0, lz0 + 0.2], [lx1 - 0.2, 10.5, lz1 - 0.2], all_faces(a.uv(0, 0))))
    # Lower storage shelf + amber specimen bottles & fossil crate
    e.append(elem([1.5, 3.2, 1.5], [14.5, 4.2, 14.5], all_faces(a.uv(0, 0))))
    e.append(elem([3.5, 4.2, 3.5], [5.4, 7.2, 5.4], all_faces(a.uv(2, 1))))
    e.append(elem([6.0, 4.2, 4.2], [7.6, 6.6, 5.8], all_faces(a.uv(2, 1))))
    e.append(elem([10.0, 4.2, 5.0], [13.5, 7.2, 11.5], all_faces(a.uv(1, 0))))
    # Main tabletop oak apron
    e.append(elem([0.4, 10.5, 0.4], [15.6, 12.6, 15.6], {
        "north": face_def("tex", a.uv(1, 0)),
        "south": face_def("tex", a.uv(0, 0)),
        "east": face_def("tex", a.uv(1, 0)),
        "west": face_def("tex", a.uv(0, 0)),
        "up": face_def("tex", a.uv(0, 0)),
        "down": face_def("tex", a.uv(0, 0)),
    }))
    # Right pale sandstone inspection slab
    e.append(elem([8.5, 12.6, 1.4], [14.8, 13.3, 14.6], all_faces(a.uv(2, 0))))
    # Left framed sifter box (outer frame walls around recessed perforated mesh)
    e.append(elem([1.2, 12.6, 1.4], [2.2, 13.9, 14.6], all_faces(a.uv(0, 0))))
    e.append(elem([7.2, 12.6, 1.4], [8.2, 13.9, 14.6], all_faces(a.uv(0, 0))))
    e.append(elem([2.2, 12.6, 1.4], [7.2, 13.9, 2.4], all_faces(a.uv(0, 0))))
    e.append(elem([2.2, 12.6, 13.6], [7.2, 13.9, 14.6], all_faces(a.uv(0, 0))))
    e.append(elem([2.2, 12.7, 2.4], [7.2, 13.0, 13.6], all_faces(a.uv(3, 0))))
    # 3D inscribed fossil stone sitting inside sifter tray
    e.append(elem([2.8, 13.0, 5.2], [6.6, 14.1, 10.2], all_faces(a.uv(0, 1)), rot={"origin": [4.7, 13.5, 7.7], "axis": "y", "angle": 22.5}, emissive=False))
    # Articulated brass inspection lamp on back-right
    e.append(elem([12.2, 13.3, 11.8], [14.4, 14.0, 14.0], all_faces(a.uv(3, 1))))
    e.append(elem([12.9, 13.9, 12.1], [13.7, 15.8, 12.9], all_faces(a.uv(3, 1)), rot={"origin": [13.3, 14.0, 12.5], "axis": "x", "angle": -22.5}))
    e.append(elem([10.8, 14.6, 7.4], [14.0, 15.8, 10.6], all_faces(a.uv(3, 1))))
    e.append(elem([11.3, 14.2, 7.9], [13.5, 14.6, 10.1], all_faces(a.uv(0, 2)), emissive=True))

    model = {
        "parent": "minecraft:block/block",
        "render_type": "minecraft:cutout",
        "textures": {"tex": rid("block/archaeology_analyzer"), "particle": rid("block/archaeology_analyzer")},
        "elements": e,
    }
    return a.img, model


def build_egg_incubator():
    """Tiered steel pedestal, protruding green/red keypad box, straw nest + speckled 3D egg + heat gantry + glass hood."""
    a = TileAtlas()
    STEEL = hex_rgba("#76828a")
    STEEL_HI = hex_rgba("#a4b0b8")
    STEEL_LO = hex_rgba("#485258")
    DARK = hex_rgba("#23292e")
    STRAW = hex_rgba("#d9b45a")
    STRAW_LO = hex_rgba("#a38136")
    EGG = hex_rgba("#ede3c0")
    SPOT = hex_rgba("#8a6e42")
    HEAT = hex_rgba("#ff823b")
    GREEN = hex_rgba("#52d669")
    RED = hex_rgba("#f04545")
    AMBER = hex_rgba("#ffd24a")

    # (0,0) Brushed grey chassis
    a.bevel_panel(0, 0, STEEL, STEEL_HI, STEEL_LO, DARK)
    a.rivets(0, 0, DARK)
    a.vents(0, 0, 5, 3, DARK, STEEL_HI, 3, 12)
    # (1,0) Control panel module (green 3x2 LED matrix + red thermostat in amber frame)
    a.bevel_panel(1, 0, STEEL_LO, STEEL, DARK, hex_rgba("#121619"))
    for kx in (3, 7, 11):
        for ky in (2, 5):
            a.rect(1, 0, kx, ky, kx + 1, ky + 1, fill=GREEN)
    a.rect(1, 0, 5, 9, 10, 14, fill=AMBER, outline=DARK)
    a.rect(1, 0, 6, 10, 9, 13, fill=RED)
    # (2,0) Straw nest bedding
    a.bevel_panel(2, 0, STRAW, hex_rgba("#f2d580"), STRAW_LO, hex_rgba("#6b521e"))
    for x, y in ((2, 4), (6, 9), (10, 3), (12, 11)):
        a.line(2, 0, [(x, y), (x + 2, y + 1)], STRAW_LO)
    # (3,0) Speckled prehistoric egg shell
    a.bevel_panel(3, 0, EGG, hex_rgba("#fff8e3"), hex_rgba("#c4b68c"), hex_rgba("#827452"))
    for sx, sy in ((4, 4), (10, 5), (7, 10), (11, 11), (3, 11)):
        a.rect(3, 0, sx, sy, sx + 1, sy + 1, fill=SPOT)
    # (0,1) Infrared heat lamp glow
    a.fill(0, 1, HEAT)
    a.rect(0, 1, 3, 3, 12, 12, fill=hex_rgba("#ffd080"))
    # (1,1) Translucent cyan-framed glass hood
    a.glass_tile(1, 1, (105, 215, 238, 92), (165, 240, 255, 215), (235, 255, 255, 195))
    # (2,1) Top metallic cap / dark interior
    a.bevel_panel(2, 1, DARK, STEEL_LO, hex_rgba("#14181c"), hex_rgba("#0d1012"))

    e = []
    # Tiered base pedestal
    e.append(elem([1.0, 0.0, 1.5], [15.0, 2.5, 15.0], all_faces(a.uv(0, 0))))
    e.append(elem([1.5, 2.5, 2.0], [14.5, 7.0, 14.5], {
        "north": face_def("tex", a.uv(0, 0)),
        "south": face_def("tex", a.uv(0, 0)),
        "east": face_def("tex", a.uv(0, 0)),
        "west": face_def("tex", a.uv(0, 0)),
        "up": face_def("tex", a.uv(2, 1)),
        "down": face_def("tex", a.uv(2, 1)),
    }))
    # Protruding front control box (emissive buttons/dial)
    e.append(elem([4.5, 2.0, 0.4], [11.5, 6.4, 2.1], {
        "north": face_def("tex", a.uv(1, 0)),
        "south": face_def("tex", a.uv(0, 0)),
        "east": face_def("tex", a.uv(0, 0)),
        "west": face_def("tex", a.uv(0, 0)),
        "up": face_def("tex", a.uv(0, 0)),
        "down": face_def("tex", a.uv(0, 0)),
    }, emissive=True))
    # Straw nest + 3D dinosaur egg inside chamber
    e.append(elem([4.5, 7.0, 4.8], [11.5, 8.2, 11.6], all_faces(a.uv(2, 0))))
    e.append(elem([6.2, 8.0, 6.5], [9.8, 11.8, 10.1], all_faces(a.uv(3, 0))))
    e.append(elem([6.8, 11.8, 7.1], [9.2, 12.7, 9.5], all_faces(a.uv(3, 0))))
    # Gantry mast & glowing heat lamp inside glass
    e.append(elem([7.2, 7.0, 12.6], [8.8, 14.0, 13.8], all_faces(a.uv(0, 0))))
    e.append(elem([6.8, 13.4, 7.5], [9.2, 14.2, 13.2], all_faces(a.uv(0, 0))))
    e.append(elem([7.1, 13.0, 7.6], [8.9, 13.4, 9.2], all_faces(a.uv(0, 1)), emissive=True))
    # Clear cyan glass canopy hood (omit bottom face to avoid inner glare)
    e.append(elem([1.7, 7.0, 2.2], [14.3, 14.8, 14.3], all_faces(a.uv(1, 1), dirs=("north", "south", "east", "west", "up"))))
    # Stepped top cap
    e.append(elem([3.0, 14.8, 3.4], [13.0, 15.7, 13.0], all_faces(a.uv(0, 0))))

    model = {
        "parent": "minecraft:block/block",
        "render_type": "minecraft:translucent",
        "textures": {"tex": rid("block/egg_incubator"), "particle": rid("block/egg_incubator")},
        "elements": e,
    }
    return a.img, model


def build_dna_splicer():
    """Benchtop twin-vial combinator: cyan & amber parent DNA sockets arched into central glowing violet core."""
    a = TileAtlas()
    STEEL = hex_rgba("#5a6975")
    STEEL_HI = hex_rgba("#90a2b0")
    STEEL_LO = hex_rgba("#38434d")
    DARK = hex_rgba("#1b2228")
    CYAN = hex_rgba("#42e3ff")
    AMBER = hex_rgba("#ffb347")
    VIOLET = hex_rgba("#b86bff")

    # (0,0) Metallic lab base
    a.bevel_panel(0, 0, STEEL, STEEL_HI, STEEL_LO, DARK)
    a.rivets(0, 0, DARK)
    # (1,0) Front status plate (cyan LED, amber LED, violet splice button)
    a.bevel_panel(1, 0, STEEL_LO, STEEL, DARK, DARK)
    a.rect(1, 0, 2, 4, 5, 11, fill=CYAN)
    a.rect(1, 0, 10, 4, 13, 11, fill=AMBER)
    a.rect(1, 0, 6, 6, 9, 9, fill=VIOLET)
    # (2,0) Cyan DNA inner fluid
    a.bevel_panel(2, 0, CYAN, hex_rgba("#b8f7ff"), hex_rgba("#1c8fb8"), DARK)
    # (3,0) Amber DNA inner fluid
    a.bevel_panel(3, 0, AMBER, hex_rgba("#ffe4a8"), hex_rgba("#b86d14"), DARK)
    # (0,1) Violet combiner core
    a.bevel_panel(0, 1, VIOLET, hex_rgba("#edd1ff"), hex_rgba("#6e29b8"), hex_rgba("#2f0e54"))
    # (1,1) Translucent glass sleeves
    a.glass_tile(1, 1, (140, 215, 240, 96), (200, 240, 255, 215), (245, 255, 255, 195))
    # (2,1) Rear heatsink block
    a.bevel_panel(2, 1, STEEL_LO, STEEL, DARK, DARK)
    for x in range(2, 14, 2):
        a.line(2, 1, [(x, 2), (x, 13)], DARK)

    e = []
    e.append(elem([1.0, 0.0, 1.5], [15.0, 4.5, 14.5], all_faces(a.uv(0, 0))))
    e.append(elem([1.5, 4.5, 2.5], [14.5, 5.5, 13.5], all_faces(a.uv(0, 0))))
    e.append(elem([4.0, 1.0, 0.6], [12.0, 4.0, 1.7], {
        "north": face_def("tex", a.uv(1, 0)),
        "south": face_def("tex", a.uv(0, 0)),
        "east": face_def("tex", a.uv(0, 0)),
        "west": face_def("tex", a.uv(0, 0)),
        "up": face_def("tex", a.uv(0, 0)),
        "down": face_def("tex", a.uv(0, 0)),
    }, emissive=True))
    # Left & Right sockets + glowing vials + transparent sleeves + metal caps
    for x0, col_tile in ((2.2, (2, 0)), (10.6, (3, 0))):
        e.append(elem([x0, 5.5, 4.2], [x0 + 3.2, 6.8, 7.4], all_faces(a.uv(0, 0))))
        e.append(elem([x0 + 0.9, 6.8, 5.1], [x0 + 2.3, 11.4, 6.5], all_faces(a.uv(*col_tile)), emissive=True))
        e.append(elem([x0 + 0.2, 6.8, 4.4], [x0 + 3.0, 12.2, 7.2], all_faces(a.uv(1, 1), dirs=("north", "south", "east", "west"))))
        e.append(elem([x0 + 0.4, 12.2, 4.6], [x0 + 2.8, 13.0, 7.0], all_faces(a.uv(0, 0))))
    # Arched bridge linking vials
    e.append(elem([4.5, 11.6, 5.3], [11.5, 12.7, 6.3], all_faces(a.uv(0, 0))))
    e.append(elem([7.2, 10.6, 5.1], [8.8, 11.6, 6.5], all_faces(a.uv(0, 1)), emissive=True))
    # Central rotated violet combiner crystal inside glass collar
    e.append(elem([6.5, 7.0, 4.3], [9.5, 10.6, 7.3], all_faces(a.uv(0, 1)), rot={"origin": [8.0, 8.8, 5.8], "axis": "y", "angle": 45}, emissive=True))
    e.append(elem([6.0, 5.5, 3.8], [10.0, 10.8, 7.8], all_faces(a.uv(1, 1), dirs=("north", "south", "east", "west", "up"))))
    # Rear heatsink tower
    e.append(elem([4.5, 5.5, 10.2], [11.5, 13.5, 13.8], all_faces(a.uv(2, 1))))

    model = {
        "parent": "minecraft:block/block",
        "render_type": "minecraft:translucent",
        "textures": {"tex": rid("block/dna_splicer"), "particle": rid("block/dna_splicer")},
        "elements": e,
    }
    return a.img, model


def build_hybrid_splicing_chamber():
    """2-block-tall Culture Vat / Bio-Chamber (Lower + Upper + seamless Composite Item Model)."""
    a = TileAtlas()
    STEEL = hex_rgba("#38434e")
    STEEL_HI = hex_rgba("#768899")
    STEEL_LO = hex_rgba("#222a32")
    DARK = hex_rgba("#12171c")
    GOLD = hex_rgba("#f0be59")
    VIOLET = hex_rgba("#b56bff")
    MAGENTA = hex_rgba("#e58fff")
    BUBBLE = hex_rgba("#f5dcff")

    # (0,0) Dark titanium armor plate
    a.bevel_panel(0, 0, STEEL, STEEL_HI, STEEL_LO, DARK)
    a.rivets(0, 0, GOLD)
    a.vents(0, 0, 5, 3, DARK, VIOLET, 4, 11)
    # (1,0) Front console w/ amethyst catalyst socket & fusion bar
    a.bevel_panel(1, 0, STEEL_LO, STEEL, DARK, DARK)
    a.rect(1, 0, 2, 3, 5, 12, fill=VIOLET, outline=GOLD)
    a.rect(1, 0, 7, 4, 13, 6, fill=GOLD)
    a.rect(1, 0, 7, 8, 13, 10, fill=MAGENTA)
    # (2,0) Titanium structural pillar (continuous vertical stripes)
    a.rect(2, 0, 0, 0, 15, 15, fill=STEEL)
    a.line(2, 0, [(0, 0), (0, 15)], DARK)
    a.line(2, 0, [(1, 0), (1, 15)], STEEL_HI)
    a.line(2, 0, [(14, 0), (14, 15)], STEEL_LO)
    a.line(2, 0, [(15, 0), (15, 15)], DARK)
    a.line(2, 0, [(7, 2), (8, 2), (7, 8), (8, 8), (7, 13), (8, 13)], GOLD)
    # (3,0) Translucent violet bio-fluid tank w/ vertical streaks & bubbles
    a.fill(3, 0, (148, 84, 232, 98))
    a.line(3, 0, [(0, 0), (0, 15)], (205, 165, 255, 200))
    a.line(3, 0, [(15, 0), (15, 15)], (115, 50, 195, 195))
    a.line(3, 0, [(2, 1), (2, 14)], (245, 225, 255, 175))
    for bx, by in ((5, 4), (11, 7), (7, 12)):
        a.rect(3, 0, bx, by, bx + 1, by + 1, fill=(245, 220, 255, 210))
    # (0,1) Glowing suspended embryo/helix biomatter
    a.bevel_panel(0, 1, VIOLET, BUBBLE, hex_rgba("#7630c4"), hex_rgba("#381266"))
    a.line(0, 1, [(4, 4), (11, 11)], GOLD)
    a.line(0, 1, [(11, 4), (4, 11)], BUBBLE)
    # (1,1) Crown top plate & beacon
    a.bevel_panel(1, 1, STEEL_LO, STEEL_HI, DARK, DARK)
    a.rect(1, 1, 3, 3, 12, 12, outline=VIOLET)
    a.rect(1, 1, 5, 5, 10, 10, fill=GOLD)

    pillars = [(1.4, 1.4), (12.6, 1.4), (1.4, 12.6), (12.6, 12.6)]

    # Lower half (y = 0..16)
    lo = []
    lo.append(elem([0.5, 0.0, 0.5], [15.5, 2.5, 15.5], all_faces(a.uv(0, 0))))
    lo.append(elem([1.2, 2.5, 1.2], [14.8, 6.0, 14.8], all_faces(a.uv(0, 0))))
    lo.append(elem([4.0, 1.8, 0.0], [12.0, 5.8, 2.0], all_faces(a.uv(1, 0)), emissive=True))
    for px, pz in pillars:
        lo.append(elem([px, 6.0, pz], [px + 2.0, 16.0, pz + 2.0], all_faces(a.uv(2, 0), dirs=("north", "south", "east", "west"))))
    # Inner glowing helix/embryo column bottom half
    lo.append(elem([6.4, 7.2, 6.4], [9.6, 16.0, 9.6], all_faces(a.uv(0, 1), dirs=("north", "south", "east", "west", "down")), emissive=True))
    lo.append(elem([5.8, 10.0, 5.8], [10.2, 15.5, 10.2], all_faces(a.uv(0, 1)), rot={"origin": [8.0, 12.75, 8.0], "axis": "y", "angle": 45}, emissive=True))
    # Outer translucent violet bio-fluid tank (omit UP at y=16 seam!)
    lo.append(elem([2.4, 6.0, 2.4], [13.6, 16.0, 13.6], all_faces(a.uv(3, 0), dirs=("north", "south", "east", "west", "down"))))

    # Upper half (y = 0..16)
    up = []
    for px, pz in pillars:
        up.append(elem([px, 0.0, pz], [px + 2.0, 11.2, pz + 2.0], all_faces(a.uv(2, 0), dirs=("north", "south", "east", "west"))))
    # Upper glowing embryo nucleus inside vat
    up.append(elem([6.0, 0.0, 6.0], [10.0, 7.0, 10.0], all_faces(a.uv(0, 1), dirs=("north", "south", "east", "west", "up")), emissive=True))
    up.append(elem([5.6, 3.2, 5.6], [10.4, 8.6, 10.4], all_faces(a.uv(0, 1)), rot={"origin": [8.0, 5.9, 8.0], "axis": "y", "angle": 45}, emissive=True))
    # Upper translucent violet bio-fluid tank (omit DOWN at y=0 seam!)
    up.append(elem([2.4, 0.0, 2.4], [13.6, 11.2, 13.6], all_faces(a.uv(3, 0), dirs=("north", "south", "east", "west", "up"))))
    # Heavy armored crown collar & pressure dome & corner exhausts
    up.append(elem([1.2, 11.2, 1.2], [14.8, 14.2, 14.8], all_faces(a.uv(0, 0))))
    up.append(elem([4.5, 12.0, 0.8], [11.5, 13.4, 1.3], all_faces(a.uv(1, 0)), emissive=True))
    up.append(elem([2.8, 14.2, 2.8], [13.2, 15.4, 13.2], all_faces(a.uv(1, 1))))
    up.append(elem([6.2, 15.4, 6.2], [9.8, 16.0, 9.8], all_faces(a.uv(0, 1)), emissive=True))
    for ex, ez in ((1.8, 1.8), (12.6, 1.8), (1.8, 12.6), (12.6, 12.6)):
        up.append(elem([ex, 14.2, ez], [ex + 1.6, 16.0, ez + 1.6], all_faces(a.uv(2, 0))))

    model_lo = {
        "parent": "minecraft:block/block",
        "render_type": "minecraft:translucent",
        "textures": {"tex": rid("block/hybrid_splicing_chamber"), "particle": rid("block/hybrid_splicing_chamber")},
        "elements": lo,
    }
    model_up = {
        "parent": "minecraft:block/block",
        "render_type": "minecraft:translucent",
        "textures": {"tex": rid("block/hybrid_splicing_chamber"), "particle": rid("block/hybrid_splicing_chamber")},
        "elements": up,
    }

    # Composite item model stacking lower (-8..8) + upper (8..24) cleanly in inventory/hand
    def shift_elems(els, dy):
        out = []
        for el in els:
            nel = json.loads(json.dumps(el))
            nel["from"][1] += dy
            nel["to"][1] += dy
            if "rotation" in nel:
                nel["rotation"]["origin"][1] += dy
            out.append(nel)
        return out

    item_model = {
        "parent": "minecraft:block/block",
        "render_type": "minecraft:translucent",
        "textures": {"tex": rid("block/hybrid_splicing_chamber"), "particle": rid("block/hybrid_splicing_chamber")},
        "elements": shift_elems(lo, -8.0) + shift_elems(up, 8.0),
        "display": {
            "gui": {"rotation": [30, 225, 0], "translation": [0, 0, 0], "scale": [0.46, 0.46, 0.46]},
            "thirdperson_righthand": {"rotation": [75, 45, 0], "translation": [0, 2.5, 0], "scale": [0.28, 0.28, 0.28]},
            "firstperson_righthand": {"rotation": [0, 45, 0], "translation": [0, 0, 0], "scale": [0.30, 0.30, 0.30]},
            "ground": {"rotation": [0, 0, 0], "translation": [0, 3, 0], "scale": [0.18, 0.18, 0.18]},
            "fixed": {"rotation": [0, 0, 0], "translation": [0, 0, 0], "scale": [0.38, 0.38, 0.38]},
        },
    }
    return a.img, model_lo, model_up, item_model


def build_food_synthesizer():
    """Dark industrial steel ration dispenser w/ open front chute, central green mixing vat & blades, side pipes & top hopper."""
    a = TileAtlas()
    CHROME = hex_rgba("#474f5c")
    CHROME_HI = hex_rgba("#6c7686")
    CHROME_LO = hex_rgba("#2e343e")
    DARK = hex_rgba("#1c2028")
    COPPER = hex_rgba("#b86b3a")
    GREEN = hex_rgba("#76e058")
    GREEN_DK = hex_rgba("#388e2c")
    RATION = hex_rgba("#a86232")

    # (0,0) Brushed stainless steel
    a.bevel_panel(0, 0, CHROME, CHROME_HI, CHROME_LO, DARK)
    a.rivets(0, 0, DARK)
    # (1,0) Top hopper funnel + green LED strip
    a.bevel_panel(1, 0, CHROME_LO, CHROME, DARK, DARK)
    a.rect(1, 0, 3, 5, 12, 10, fill=GREEN)
    # (2,0) Green bio-slurry inside mixing jar
    a.bevel_panel(2, 0, GREEN, hex_rgba("#c2ff9e"), GREEN_DK, DARK)
    a.rect(2, 0, 4, 4, 10, 6, fill=hex_rgba("#e8d458"))
    # (3,0) Translucent green-tinted mixing jar glass
    a.glass_tile(3, 0, (118, 224, 136, 98), (180, 245, 190, 210), (235, 255, 240, 190))
    # (0,1) Side copper/steel coolant pipe
    a.bevel_panel(0, 1, COPPER, hex_rgba("#e39664"), hex_rgba("#78401e"), DARK)
    # (1,1) Packaged ration brick sitting on front tray
    a.bevel_panel(1, 1, RATION, hex_rgba("#d99259"), hex_rgba("#6b3818"), DARK)
    a.line(1, 1, [(4, 8), (11, 8)], GREEN)

    e = []
    # Base counter with REAL open 3D dispensing bay on North (-Z) face
    e.append(elem([1.0, 0.0, 4.5], [15.0, 5.5, 14.5], all_faces(a.uv(0, 0))))
    e.append(elem([1.0, 0.0, 1.5], [4.5, 5.5, 4.5], all_faces(a.uv(0, 0))))
    e.append(elem([11.5, 0.0, 1.5], [15.0, 5.5, 4.5], all_faces(a.uv(0, 0))))
    e.append(elem([4.5, 0.0, 1.5], [11.5, 1.2, 4.5], all_faces(a.uv(0, 0))))
    e.append(elem([4.5, 4.3, 1.5], [11.5, 5.5, 4.5], all_faces(a.uv(0, 0))))
    # Dispenser nozzle + waiting ration brick on tray
    e.append(elem([7.0, 3.2, 2.4], [9.0, 4.3, 3.8], all_faces(a.uv(0, 1))))
    e.append(elem([6.3, 1.2, 2.1], [9.7, 2.1, 3.8], all_faces(a.uv(1, 1))))
    # Internal blender shaft + criss-crossed mixing blades + green slurry core
    e.append(elem([7.4, 5.5, 6.4], [8.6, 12.6, 7.6], all_faces(a.uv(0, 0))))
    e.append(elem([5.4, 6.2, 6.5], [10.6, 6.9, 7.5], all_faces(a.uv(0, 0)), rot={"origin": [8.0, 6.55, 7.0], "axis": "y", "angle": 45}))
    e.append(elem([5.4, 8.8, 6.5], [10.6, 9.5, 7.5], all_faces(a.uv(0, 0)), rot={"origin": [8.0, 9.15, 7.0], "axis": "y", "angle": -45}))
    e.append(elem([5.4, 5.7, 5.2], [10.6, 10.6, 8.8], all_faces(a.uv(2, 0)), emissive=True))
    # Outer translucent green glass mixing chamber
    e.append(elem([4.2, 5.5, 4.2], [11.8, 12.6, 9.8], all_faces(a.uv(3, 0), dirs=("north", "south", "east", "west"))))
    # Twin side coolant pipes + rear motor column
    for px0, px1 in ((2.0, 3.6), (12.4, 14.0)):
        e.append(elem([px0, 5.5, 6.2], [px1, 13.0, 7.8], all_faces(a.uv(0, 1))))
    e.append(elem([4.5, 5.5, 10.8], [11.5, 13.2, 14.2], all_faces(a.uv(0, 0))))
    # Upper intake hopper frame + glowing green front status LED strip
    e.append(elem([2.0, 12.6, 2.4], [14.0, 14.5, 13.6], all_faces(a.uv(0, 0))))
    e.append(elem([5.0, 13.1, 2.2], [11.0, 14.0, 2.6], all_faces(a.uv(1, 0)), emissive=True))
    # Top funnel rim enclosing open intake well
    e.append(elem([2.8, 14.5, 3.2], [4.2, 16.0, 12.8], all_faces(a.uv(0, 0))))
    e.append(elem([11.8, 14.5, 3.2], [13.2, 16.0, 12.8], all_faces(a.uv(0, 0))))
    e.append(elem([4.2, 14.5, 3.2], [11.8, 16.0, 4.6], all_faces(a.uv(0, 0))))
    e.append(elem([4.2, 14.5, 11.4], [11.8, 16.0, 12.8], all_faces(a.uv(0, 0))))

    model = {
        "parent": "minecraft:block/block",
        "render_type": "minecraft:translucent",
        "textures": {"tex": rid("block/food_synthesizer"), "particle": rid("block/food_synthesizer")},
        "elements": e,
    }
    return a.img, model


def build_feeder():
    """Dark slate-iron riveted trough w/ 3D dual-diet meat + foliage bays and raised automated rear hopper."""
    a = TileAtlas()
    STONE = hex_rgba("#4a5260")
    STONE_HI = hex_rgba("#687282")
    STONE_LO = hex_rgba("#303640")
    IRON = hex_rgba("#2c323c")
    IRON_HI = hex_rgba("#495262")
    DARK = hex_rgba("#181c22")
    MEAT = hex_rgba("#b83935")
    MARBLE = hex_rgba("#e8b0a8")
    LEAF = hex_rgba("#4da33b")
    LEAF_HI = hex_rgba("#82d45c")
    BONE = hex_rgba("#e8e0c4")

    # (0,0) Riveted stone wall + iron trim
    a.bevel_panel(0, 0, STONE, STONE_HI, STONE_LO, IRON)
    a.rivets(0, 0, DARK)
    # (1,0) Dark iron waist band
    a.bevel_panel(1, 0, IRON, IRON_HI, DARK, DARK)
    a.rivets(1, 0, STONE_HI)
    # (2,0) Perforated top iron hopper grate (CUTOUT!)
    a.fill(2, 0, IRON)
    for x in range(2, 14, 3):
        for y in range(2, 14, 3):
            a.rect(2, 0, x, y, x + 1, y + 1, fill=(0, 0, 0, 0))
    # (3,0) Raw meat cuts w/ marbling
    a.bevel_panel(3, 0, MEAT, MARBLE, hex_rgba("#781e1c"), hex_rgba("#45100e"))
    a.line(3, 0, [(3, 5), (7, 5), (10, 10)], MARBLE)
    # (0,1) Lush green prehistoric foliage (with cutout leaf tips for fern cards)
    a.bevel_panel(0, 1, LEAF, LEAF_HI, hex_rgba("#2f6e24"), hex_rgba("#1d4515"))
    # (1,1) Crossed 3D fern frond cutout
    a.fill(1, 1, (0, 0, 0, 0))
    a.line(1, 1, [(8, 15), (8, 3)], hex_rgba("#2f6e24"), width=2)
    for y, span in ((11, 5), (8, 4), (5, 3)):
        a.line(1, 1, [(8 - span, y - 1), (8 + span, y - 1)], LEAF_HI)
        a.line(1, 1, [(8 - span + 1, y), (8 + span - 1, y)], LEAF)
    # (2,1) Bone prop
    a.bevel_panel(2, 1, BONE, hex_rgba("#fff9e6"), hex_rgba("#bfb490"), hex_rgba("#7a7054"))
    # (3,1) Diet indicator LEDs (Red meat / Green plant)
    a.fill(3, 1, MEAT)
    a.rect(3, 1, 8, 0, 15, 15, fill=LEAF_HI)

    e = []
    # Base plinth
    e.append(elem([0.5, 0.0, 0.5], [15.5, 4.0, 15.5], {
        "north": face_def("tex", a.uv(1, 0)),
        "south": face_def("tex", a.uv(1, 0)),
        "east": face_def("tex", a.uv(1, 0)),
        "west": face_def("tex", a.uv(1, 0)),
        "up": face_def("tex", a.uv(0, 0)),
        "down": face_def("tex", a.uv(1, 0)),
    }))
    # Trough side walls, front lip & central partition
    e.append(elem([0.5, 4.0, 0.5], [2.4, 8.8, 9.0], all_faces(a.uv(0, 0))))
    e.append(elem([13.6, 4.0, 0.5], [15.5, 8.8, 9.0], all_faces(a.uv(0, 0))))
    e.append(elem([2.4, 4.0, 0.5], [13.6, 6.2, 2.2], all_faces(a.uv(1, 0))))
    e.append(elem([7.4, 4.0, 2.2], [8.6, 7.2, 9.0], all_faces(a.uv(1, 0))))
    # Left meat bay: 3D meat slab + angled bone
    e.append(elem([2.8, 4.0, 2.8], [6.9, 6.2, 7.8], all_faces(a.uv(3, 0))))
    e.append(elem([3.8, 5.4, 3.6], [6.0, 6.7, 5.4], all_faces(a.uv(2, 1)), rot={"origin": [4.9, 6.0, 4.5], "axis": "y", "angle": 22.5}))
    # Right herbivore bay: compressed green bale + crossed 3D fern fronds
    e.append(elem([9.1, 4.0, 2.8], [13.2, 6.4, 8.0], all_faces(a.uv(0, 1))))
    e.append(elem([9.4, 6.4, 5.4], [12.8, 8.8, 5.41], all_faces(a.uv(1, 1), dirs=("north", "south")), rot={"origin": [11.1, 7.6, 5.4], "axis": "y", "angle": 45}))
    e.append(elem([9.4, 6.4, 5.4], [12.8, 8.8, 5.41], all_faces(a.uv(1, 1), dirs=("north", "south")), rot={"origin": [11.1, 7.6, 5.4], "axis": "y", "angle": -45}))
    # Raised automated rear hopper tower
    e.append(elem([0.8, 4.0, 9.0], [15.2, 14.4, 15.5], {
        "north": face_def("tex", a.uv(0, 0)),
        "south": face_def("tex", a.uv(0, 0)),
        "east": face_def("tex", a.uv(0, 0)),
        "west": face_def("tex", a.uv(0, 0)),
        "up": face_def("tex", a.uv(1, 0)),
        "down": face_def("tex", a.uv(1, 0)),
    }))
    # Chute overhang hood + dual red/green LED lights
    e.append(elem([2.2, 10.6, 6.8], [13.8, 12.2, 9.0], all_faces(a.uv(1, 0))))
    e.append(elem([3.6, 11.1, 6.6], [5.8, 11.8, 7.0], all_faces(a.uv(3, 1, 0, 0, 7, 16)), emissive=True))
    e.append(elem([10.2, 11.1, 6.6], [12.4, 11.8, 7.0], all_faces(a.uv(3, 1, 8, 0, 16, 16)), emissive=True))
    # Top intake grate frame
    e.append(elem([1.6, 14.4, 9.4], [14.4, 15.4, 15.0], {
        "north": face_def("tex", a.uv(1, 0)),
        "south": face_def("tex", a.uv(1, 0)),
        "east": face_def("tex", a.uv(1, 0)),
        "west": face_def("tex", a.uv(1, 0)),
        "up": face_def("tex", a.uv(2, 0)),
        "down": face_def("tex", a.uv(1, 0)),
    }))

    model = {
        "parent": "minecraft:block/block",
        "render_type": "minecraft:cutout",
        "textures": {"tex": rid("block/feeder"), "particle": rid("block/feeder")},
        "elements": e,
    }
    return a.img, model


def build_time_machine():
    """Obsidian & gold ceremonial temporal pedestal w/ rune panels & levitating 8-point golden star chronometer."""
    a = TileAtlas()
    OBS = hex_rgba("#241b2e")
    OBS_HI = hex_rgba("#3e314f")
    OBS_LO = hex_rgba("#120d18")
    GOLD = hex_rgba("#f0b838")
    GOLD_HI = hex_rgba("#ffea85")
    GOLD_LO = hex_rgba("#9c6d14")
    CYAN = hex_rgba("#4df0ff")
    CLOCK = hex_rgba("#faf2d4")
    RUBY = hex_rgba("#d92b4b")

    # (0,0) Carved obsidian stone
    a.bevel_panel(0, 0, OBS, OBS_HI, OBS_LO, hex_rgba("#09060d"))
    a.rivets(0, 0, GOLD)
    # (1,0) Polished gold trim & buttress
    a.bevel_panel(1, 0, GOLD, GOLD_HI, GOLD_LO, OBS_LO)
    # (2,0) Emissive cyan/gold temporal rune dial
    a.bevel_panel(2, 0, OBS_LO, GOLD, OBS_LO, GOLD_LO)
    a.rect(2, 0, 2, 2, 13, 13, outline=GOLD)
    a.rect(2, 0, 5, 5, 10, 10, outline=CYAN)
    a.point(2, 0, 7, 7, GOLD_HI)
    a.point(2, 0, 8, 8, CYAN)
    # (3,0) Glowing cyan temporal portal emitter well
    a.fill(3, 0, CYAN)
    a.rect(3, 0, 0, 0, 15, 15, outline=GOLD)
    a.rect(3, 0, 4, 4, 11, 11, fill=hex_rgba("#c8fcff"))
    # (0,1) Levitating chronometer face (color-harmonized obsidian dial + gold bezel + glowing cyan ring & gold/cyan hands)
    a.bevel_panel(0, 1, GOLD, GOLD_HI, GOLD_LO, hex_rgba("#593d08"))
    a.rect(0, 1, 2, 2, 13, 13, fill=OBS_LO, outline=CYAN)
    a.rect(0, 1, 3, 3, 12, 12, fill=OBS)
    for tx, ty in ((7, 3), (8, 3), (7, 12), (8, 12), (3, 7), (3, 8), (12, 7), (12, 8)):
        a.point(0, 1, tx, ty, GOLD_HI)
    a.line(0, 1, [(7, 8), (7, 4)], hex_rgba("#d8fcff"), width=2)
    a.line(0, 1, [(8, 8), (11, 6)], GOLD_HI, width=1)
    a.rect(0, 1, 7, 7, 8, 8, fill=GOLD)
    # (1,1) Harmonized gold star backing with glowing cyan temporal crystal heart
    a.bevel_panel(1, 1, GOLD, GOLD_HI, GOLD_LO, OBS_LO)
    a.rect(1, 1, 4, 4, 11, 11, fill=CYAN, outline=GOLD_LO)
    a.rect(1, 1, 6, 6, 9, 9, fill=hex_rgba("#d8fcff"))

    e = []
    # Stepped plinth + obsidian body
    e.append(elem([0.5, 0.0, 0.5], [15.5, 2.4, 15.5], all_faces(a.uv(0, 0))))
    e.append(elem([1.5, 2.4, 1.5], [14.5, 9.5, 14.5], all_faces(a.uv(0, 0))))
    # 4 ornate gold corner buttress pillars
    for gx, gz in ((0.8, 0.8), (13.0, 0.8), (0.8, 13.0), (13.0, 13.0)):
        e.append(elem([gx, 2.4, gz], [gx + 2.2, 10.2, gz + 2.2], all_faces(a.uv(1, 0))))
    # 4 glowing side rune dial panels
    e.append(elem([4.5, 3.8, 1.3], [11.5, 8.2, 1.6], all_faces(a.uv(2, 0)), emissive=True))
    e.append(elem([4.5, 3.8, 14.4], [11.5, 8.2, 14.7], all_faces(a.uv(2, 0)), emissive=True))
    e.append(elem([1.3, 3.8, 4.5], [1.6, 8.2, 11.5], all_faces(a.uv(2, 0)), emissive=True))
    e.append(elem([14.4, 3.8, 4.5], [14.7, 8.2, 11.5], all_faces(a.uv(2, 0)), emissive=True))
    # Upper golden rim framing a recessed glowing cyan portal emitter disc
    e.append(elem([2.4, 9.5, 2.4], [13.6, 10.4, 4.2], all_faces(a.uv(1, 0))))
    e.append(elem([2.4, 9.5, 11.8], [13.6, 10.4, 13.6], all_faces(a.uv(1, 0))))
    e.append(elem([2.4, 9.5, 4.2], [4.2, 10.4, 11.8], all_faces(a.uv(1, 0))))
    e.append(elem([11.8, 9.5, 4.2], [13.6, 10.4, 11.8], all_faces(a.uv(1, 0))))
    e.append(elem([4.2, 9.3, 4.2], [11.8, 9.9, 11.8], all_faces(a.uv(3, 0)), emissive=True))
    # Levitating 8-pointed golden star chronometer (unobstructed front/back clock dial + 45 deg gold star points)
    e.append(elem([6.3, 11.8, 7.5], [9.7, 15.2, 8.5], all_faces(a.uv(1, 1)), rot={"origin": [8.0, 13.5, 8.0], "axis": "z", "angle": 45}, emissive=True))
    e.append(elem([6.1, 11.6, 7.25], [9.9, 15.4, 8.75], {
        "north": face_def("tex", a.uv(0, 1)),
        "south": face_def("tex", a.uv(0, 1)),
        "east": face_def("tex", a.uv(1, 0)),
        "west": face_def("tex", a.uv(1, 0)),
        "up": face_def("tex", a.uv(1, 0)),
        "down": face_def("tex", a.uv(1, 0)),
    }, emissive=True))

    model = {
        "parent": "minecraft:block/block",
        "render_type": "minecraft:cutout",
        "textures": {"tex": rid("block/time_machine"), "particle": rid("block/time_machine")},
        "elements": e,
    }
    return a.img, model


BUILDERS = {
    "dna_analyzer": build_dna_analyzer,
    "archaeology_analyzer": build_archaeology_analyzer,
    "egg_incubator": build_egg_incubator,
    "dna_splicer": build_dna_splicer,
    "hybrid_splicing_chamber": build_hybrid_splicing_chamber,
    "food_synthesizer": build_food_synthesizer,
    "feeder": build_feeder,
    "time_machine": build_time_machine,
}


# ---------- Validation & Direct-JSON 3D Software Renderer ----------

def validate_model_json(name, model, is_item=False):
    lo_b, hi_b = (-16.0, 32.0) if is_item else (0.0, 16.0)
    assert model.get("parent") == "minecraft:block/block", f"{name}: bad parent"
    for idx, el in enumerate(model["elements"]):
        for a in range(3):
            fval, tval = el["from"][a], el["to"][a]
            assert lo_b - 1e-4 <= fval <= hi_b + 1e-4 and lo_b - 1e-4 <= tval <= hi_b + 1e-4, f"{name}[{idx}] OOB {el['from']}..{el['to']}"
        rot = el.get("rotation")
        if rot:
            assert float(rot["angle"]) in VALID_ANGLES, f"{name}[{idx}] invalid angle {rot['angle']}"
            cx, cy, cz = rot["origin"]
            a_rad = math.radians(rot["angle"])
            ca, sa = math.cos(a_rad), math.sin(a_rad)
            ax = rot["axis"]
            for x in (el["from"][0], el["to"][0]):
                for y in (el["from"][1], el["to"][1]):
                    for z in (el["from"][2], el["to"][2]):
                        rx, ry, rz = x - cx, y - cy, z - cz
                        if ax == "x":
                            rx, ry, rz = rx, ry * ca - rz * sa, ry * sa + rz * ca
                        elif ax == "y":
                            rx, ry, rz = rx * ca + rz * sa, ry, -rx * sa + rz * ca
                        else:
                            rx, ry, rz = rx * ca - ry * sa, rx * sa + ry * ca, rz
                        wx, wy, wz = cx + rx, cy + ry, cz + rz
                        assert lo_b - 0.15 <= wx <= hi_b + 0.15 and lo_b - 0.15 <= wy <= hi_b + 0.15 and lo_b - 0.15 <= wz <= hi_b + 0.15, (
                            f"{name}[{idx}] rotated corner OOB {(wx, wy, wz)}"
                        )
        for dname, f in el["faces"].items():
            u0, v0, u1, v1 = f["uv"]
            assert 0 <= u0 <= 16 and 0 <= v0 <= 16 and 0 <= u1 <= 16 and 0 <= v1 <= 16, f"{name}[{idx}].{dname} UV OOB"


def _rot_vec(v, rot):
    if not rot or rot["angle"] == 0:
        return v
    ox, oy, oz = rot["origin"]
    a = math.radians(rot["angle"])
    ca, sa = math.cos(a), math.sin(a)
    ax = rot["axis"]
    p = v - np.array([ox, oy, oz], dtype=np.float64)
    if ax == "x":
        p = np.array([p[0], p[1] * ca - p[2] * sa, p[1] * sa + p[2] * ca])
    elif ax == "y":
        p = np.array([p[0] * ca + p[2] * sa, p[1], -p[0] * sa + p[2] * ca])
    else:
        p = np.array([p[0] * ca - p[1] * sa, p[0] * sa + p[1] * ca, p[2]])
    return p + np.array([ox, oy, oz], dtype=np.float64)


def _model_quads(model_json, tex_arr, y_shift=0.0):
    th, tw, _ = tex_arr.shape
    quads = []
    for el in model_json["elements"]:
        x0, y0, z0 = el["from"]
        x1, y1, z1 = el["to"]
        y0 += y_shift
        y1 += y_shift
        rot = json.loads(json.dumps(el["rotation"])) if "rotation" in el else None
        if rot:
            rot["origin"][1] += y_shift
        shade_flag = el.get("shade", True)

        c000 = np.array([x0, y0, z0], dtype=np.float64)
        c100 = np.array([x1, y0, z0], dtype=np.float64)
        c010 = np.array([x0, y1, z0], dtype=np.float64)
        c110 = np.array([x1, y1, z0], dtype=np.float64)
        c001 = np.array([x0, y0, z1], dtype=np.float64)
        c101 = np.array([x1, y0, z1], dtype=np.float64)
        c011 = np.array([x0, y1, z1], dtype=np.float64)
        c111 = np.array([x1, y1, z1], dtype=np.float64)

        face_verts = {
            "north": [c110, c010, c000, c100],
            "south": [c011, c111, c101, c001],
            "east": [c111, c110, c100, c101],
            "west": [c010, c011, c001, c000],
            "up": [c111, c011, c010, c110],
            "down": [c100, c000, c001, c101],
        }
        for fname, fdata in el["faces"].items():
            pts = [_rot_vec(v, rot) for v in face_verts[fname]]
            p0, p1, p2, p3 = pts
            n = np.cross(p3 - p0, p1 - p0)
            nl = np.linalg.norm(n)
            if nl < 1e-8:
                continue
            n /= nl
            u0, v0, u1, v1 = [c * (tw / 16.0) for c in fdata["uv"]]
            # Sample alpha center or range to classify translucent vs cutout/opaque
            iu0, iu1 = max(0, min(tw - 1, int(min(u0, u1)))), max(1, min(tw, int(math.ceil(max(u0, u1)))))
            iv0, iv1 = max(0, min(th - 1, int(min(v0, v1)))), max(1, min(th, int(math.ceil(max(v0, v1)))))
            alphas = tex_arr[iv0:iv1, iu0:iu1, 3]
            has_partial = bool(np.any((alphas > 12) & (alphas < 240)))
            uvs = [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]
            quads.append((pts, uvs, n, shade_flag, has_partial))
    return quads


def render_mc_block_model(quads, tex_arr, cam_dir, out_size=148, ss=2):
    """Render Minecraft block quads with z-buffered opaque pass + back-to-front translucent pass."""
    fwd = np.array(cam_dir, dtype=np.float64)
    fwd /= np.linalg.norm(fwd)
    right = np.cross(np.array([0.0, 1.0, 0.0]), fwd)
    right /= np.linalg.norm(right)
    up = np.cross(fwd, right)
    up /= np.linalg.norm(up)

    all_v = np.array([v for q in quads for v in q[0]], dtype=np.float64)
    sx_all = all_v @ right
    sy_all = all_v @ up
    min_x, max_x = sx_all.min(), sx_all.max()
    min_y, max_y = sy_all.min(), sy_all.max()
    rw = rh = out_size * ss
    scale = (rw * 0.86) / max(1e-4, max(max_x - min_x, max_y - min_y))
    cx_m, cy_m = 0.5 * (min_x + max_x), 0.5 * (min_y + max_y)

    color = np.zeros((rh, rw, 4), dtype=np.float32)
    zbuf = np.full((rh, rw), -1e12, dtype=np.float64)
    th, tw, _ = tex_arr.shape
    light_dir = np.array([0.35, 0.80, -0.48], dtype=np.float64)
    light_dir /= np.linalg.norm(light_dir)

    opaque_tris = []
    trans_tris = []
    for pts, uvs, n, shade_flag, partial in quads:
        if np.dot(n, fwd) <= -0.05 and not partial:
            continue
        for idx0, idx1, idx2 in ((0, 1, 2), (0, 2, 3)):
            tri = (pts[idx0], pts[idx1], pts[idx2], uvs[idx0], uvs[idx1], uvs[idx2], n, shade_flag)
            depth = float(np.dot((pts[idx0] + pts[idx1] + pts[idx2]) / 3.0, fwd))
            (trans_tris if partial else opaque_tris).append((depth, tri))

    # Draw opaque back/front via z-buffer, then translucent painter-sorted back-to-front
    trans_tris.sort(key=lambda item: item[0])

    def raster_tri(tri, blend=False):
        p0, p1, p2, uv0, uv1, uv2, n, shade_flag = tri
        vs = np.vstack([p0, p1, p2])
        px = (vs @ right - cx_m) * scale + rw * 0.5
        py = rh * 0.5 - (vs @ up - cy_m) * scale
        pz = vs @ fwd
        area = (px[1] - px[0]) * (py[2] - py[0]) - (px[2] - px[0]) * (py[1] - py[0])
        if abs(area) < 1e-6:
            return
        x0 = max(0, int(math.floor(min(px))))
        x1 = min(rw - 1, int(math.ceil(max(px))))
        y0 = max(0, int(math.floor(min(py))))
        y1 = min(rh - 1, int(math.ceil(max(py))))
        if x1 < x0 or y1 < y0:
            return
        gx, gy = np.meshgrid(np.arange(x0, x1 + 1) + 0.5, np.arange(y0, y1 + 1) + 0.5)
        w0 = ((px[1] - gx) * (py[2] - gy) - (px[2] - gx) * (py[1] - gy)) / area
        w1 = ((px[2] - gx) * (py[0] - gy) - (px[0] - gx) * (py[2] - gy)) / area
        w2 = 1.0 - w0 - w1
        inside = (w0 >= -1e-4) & (w1 >= -1e-4) & (w2 >= -1e-4)
        if not np.any(inside):
            return
        zv = w0 * pz[0] + w1 * pz[1] + w2 * pz[2]
        vis = inside & (zv > zbuf[y0 : y1 + 1, x0 : x1 + 1])
        if not np.any(vis):
            return
        u_v = w0 * uv0[0] + w1 * uv1[0] + w2 * uv2[0]
        v_v = w0 * uv0[1] + w1 * uv1[1] + w2 * uv2[1]
        iu = np.clip(np.floor(u_v[vis]).astype(np.int32), 0, tw - 1)
        iv = np.clip(np.floor(v_v[vis]).astype(np.int32), 0, th - 1)
        samp = tex_arr[iv, iu].astype(np.float32)
        keep = samp[:, 3] > (12.0 if blend else 128.0)
        if not np.any(keep):
            return
        vy, vx = np.where(vis)
        vy = vy[keep] + y0
        vx = vx[keep] + x0
        zn = zv[vis][keep]
        rgb = samp[keep, :3]
        if shade_flag:
            sh = 0.72 + 0.30 * max(0.0, float(np.dot(n, light_dir)))
            if n[1] > 0.7:
                sh += 0.06
            rgb = np.clip(rgb * sh, 0.0, 255.0)
        else:
            rgb = np.clip(rgb * 1.06, 0.0, 255.0)
        if not blend:
            zbuf[vy, vx] = zn
            color[vy, vx, :3] = rgb
            color[vy, vx, 3] = 255.0
        else:
            a_src = samp[keep, 3:4] / 255.0
            a_dst = color[vy, vx, 3:4] / 255.0
            a_out = a_src + a_dst * (1.0 - a_src)
            safe = np.maximum(1e-4, a_out)
            color[vy, vx, :3] = (rgb * a_src + color[vy, vx, :3] * a_dst * (1.0 - a_src)) / safe
            color[vy, vx, 3] = np.clip(a_out[:, 0] * 255.0, 0.0, 255.0)

    for _, t in opaque_tris:
        raster_tri(t, blend=False)
    for _, t in trans_tris:
        raster_tri(t, blend=True)

    arr = color.reshape(out_size, ss, out_size, ss, 4).mean(axis=(1, 3))
    return Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), "RGBA")


def write_machine_preview(models_by_name, out_path):
    labels = {
        "dna_analyzer": ("DNA Analyzer", "Màn hình CRT + Ngăn mẫu cyan"),
        "archaeology_analyzer": ("Archaeology Analyzer", "Bàn sàng cổ vật 4 chân + Kính lúp"),
        "egg_incubator": ("Egg Incubator", "Vòm kính cyan + Trứng & Đèn sưởi"),
        "dna_splicer": ("DNA Splicer", "2 ống DNA bố mẹ + Lõi tím"),
        "hybrid_splicing_chamber": ("Hybrid Splicing Chamber (2 block)", "Tháp nuôi phôi đôi phát sáng"),
        "food_synthesizer": ("Food Synthesizer", "Khoang trộn sinh khối + Vòi lấy thức ăn"),
        "feeder": ("Feeder", "Máng thịt/cây 3D + Phễu tự động"),
        "time_machine": ("Time Machine", "Bệ hắc diện vàng + Sao thời gian lơ lửng"),
    }
    cols, rows = 2, 4
    cw, ch = 500, 206
    pad, top = 24, 62
    W, H = pad * 2 + cols * cw, pad * 2 + top + rows * ch
    sheet = Image.new("RGBA", (W, H), (18, 22, 30, 255))
    d = ImageDraw.Draw(sheet)

    ft = ImageFont.truetype("C:/Windows/Fonts/segoeuib.ttf", 22) if Path("C:/Windows/Fonts/segoeuib.ttf").exists() else ImageFont.load_default()
    fh = ImageFont.truetype("C:/Windows/Fonts/segoeuib.ttf", 15) if Path("C:/Windows/Fonts/segoeuib.ttf").exists() else ImageFont.load_default()
    fs = ImageFont.truetype("C:/Windows/Fonts/segoeui.ttf", 12) if Path("C:/Windows/Fonts/segoeui.ttf").exists() else ImageFont.load_default()

    d.text((pad, pad), "DINOWORLD — THIẾT KẾ LẠI 8 MODEL MÁY MÓC 3D (64×64 ATLAS)", font=ft, fill=(242, 246, 252, 255))
    d.text((pad, pad + 28), "Mỗi máy gồm góc nhìn 3/4 Trái-Trước & Phải-Trước • Render trực tiếp từ block JSON & texture thật trong mod", font=fs, fill=(154, 172, 194, 255))

    for idx, name in enumerate(MACHINES):
        r, c = divmod(idx, cols)
        x, y = pad + c * cw, pad + top + r * ch
        d.rounded_rectangle((x + 4, y + 4, x + cw - 4, y + ch - 4), radius=10, fill=(30, 36, 46, 255), outline=(66, 78, 96, 255))
        title, desc = labels[name]
        d.text((x + 18, y + 14), f"{idx + 1}. {title}", font=fh, fill=(135, 232, 220, 255))
        d.text((x + 18, y + 34), desc, font=fs, fill=(182, 196, 214, 255))

        tex_arr = np.array(Image.open(ASSET / f"textures/block/{name}.png").convert("RGBA"), dtype=np.uint8)
        if name == "hybrid_splicing_chamber":
            lo_j, up_j = models_by_name[name]
            quads = _model_quads(lo_j, tex_arr, 0.0) + _model_quads(up_j, tex_arr, 16.0)
        else:
            quads = _model_quads(models_by_name[name], tex_arr, 0.0)

        for vi, (cam_dir, vlabel) in enumerate((((-0.62, 0.45, -0.78), "Trái-Trước"), ((0.62, 0.45, -0.78), "Phải-Trước (GUI)"))):
            bx, by = x + 36 + vi * 224, y + 54
            d.rounded_rectangle((bx, by, bx + 200, by + 142), radius=8, fill=(22, 27, 36, 255), outline=(52, 62, 76, 255))
            ren = render_mc_block_model(quads, tex_arr, cam_dir, out_size=132, ss=2)
            sheet.alpha_composite(ren, (bx + 34, by + 2))
            d.text((bx + 100, by + 132), vlabel, font=fs, fill=(140, 156, 178, 255), anchor="mm")

    out = Path(out_path)
    out.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(out)
    print(f"Saved 8-machine 3D preview sheet to {out}")


def save_tex(im, name):
    path = ASSET / f"textures/block/{name}.png"
    path.parent.mkdir(parents=True, exist_ok=True)
    im.save(path)


def directional_blockstate(name):
    if name == "hybrid_splicing_chamber":
        variants = {}
        for half, suffix in (("lower", ""), ("upper", "_upper")):
            for facing, yrot in (("north", 0), ("east", 90), ("south", 180), ("west", 270)):
                v = {"model": rid(f"block/{name}{suffix}")}
                if yrot:
                    v["y"] = yrot
                variants[f"facing={facing},half={half}"] = v
        write(ASSET / f"blockstates/{name}.json", {"variants": variants})
    else:
        variants = {}
        for facing, yrot in (("north", 0), ("east", 90), ("south", 180), ("west", 270)):
            v = {"model": rid(f"block/{name}")}
            if yrot:
                v["y"] = yrot
            variants[f"facing={facing}"] = v
        write(ASSET / f"blockstates/{name}.json", {"variants": variants})


def generate(preview_path=None):
    # 1. Fossil veins (unchanged gameplay specs)
    with zipfile.ZipFile(next((ROOT / "build/moddev/artifacts").glob("*client-extra*"))) as van:
        for name, definition in CONFIG["blocks"].items():
            if definition["kind"] != "ore":
                continue
            base = "deepslate" if name.startswith("deepslate") else "packed_ice" if name.startswith("permafrost") else "stone"
            im = Image.open(BytesIO(van.read(f"assets/minecraft/textures/block/{base}.png"))).convert("RGB")
            d = ImageDraw.Draw(im)
            cold = "ice_age" in name
            dark = "#6b8b93" if cold else "#92683d"
            light = "#d1eef0" if cold else "#dfc388"
            for x, y in ((2, 2), (9, 9)):
                d.line([(x, y + 3), (x + 1, y), (x + 4, y), (x + 5, y + 2), (x + 3, y + 4), (x + 1, y + 3), (x + 2, y + 2)], fill=dark, width=2)
                d.line([(x, y + 2), (x + 1, y), (x + 4, y), (x + 4, y + 2), (x + 2, y + 3)], fill=light)
            save_tex(im, name)
            write(ASSET / f"models/block/{name}.json", {"parent": "minecraft:block/cube_all", "textures": {"all": rid("block/" + name)}})

    # 2. All 8 redesigned 3D machines
    models_by_name = {}
    for name, builder in BUILDERS.items():
        if name == "hybrid_splicing_chamber":
            img, m_lo, m_up, m_item = builder()
            validate_model_json(name + "_lower", m_lo)
            validate_model_json(name + "_upper", m_up)
            validate_model_json(name + "_item", m_item, is_item=True)
            save_tex(img, name)
            write(ASSET / f"models/block/{name}.json", m_lo)
            write(ASSET / f"models/block/{name}_upper.json", m_up)
            write(ASSET / f"models/item/{name}.json", m_item)
            models_by_name[name] = (m_lo, m_up)
        else:
            img, model = builder()
            validate_model_json(name, model)
            save_tex(img, name)
            write(ASSET / f"models/block/{name}.json", model)
            write(ASSET / f"models/item/{name}.json", {"parent": rid(f"block/{name}")})
            models_by_name[name] = model
        directional_blockstate(name)

    # Remove obsolete flat upper texture if present
    stale_upper = ASSET / "textures/block/hybrid_splicing_chamber_upper.png"
    if stale_upper.exists():
        stale_upper.unlink()

    # 3. Hybrid splicing chamber lower-half drop loot table
    chamber = "hybrid_splicing_chamber"
    table = loot([(chamber, 1)])
    table["pools"][0]["conditions"] = [{"condition": "minecraft:block_state_property", "block": rid(chamber), "properties": {"half": "lower"}}]
    write(DATA / f"loot_table/blocks/{chamber}.json", table)

    # 4. Unified 2-block 3D Chrono-Stargate portals + animated swirling vortex strips
    from generate_portal_art import generate as generate_portals
    generate_portals()

    print(f"Generated 8 64x64 machine atlases, 9 3D block models, composite chamber item model, and directional blockstates.")
    if preview_path:
        write_machine_preview(models_by_name, preview_path)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--preview", help="Optional path to render a 3D multi-angle preview sheet of all 8 machines.")
    args = parser.parse_args()
    generate(args.preview)
