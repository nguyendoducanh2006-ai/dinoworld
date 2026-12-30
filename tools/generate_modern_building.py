"""Generate 14 modern dinosaur enclosure, research facility & door blocks: textures, 3D composite/multipart models, recipes, tags, loot tables & 3D preview."""
import argparse
import json
import math
from pathlib import Path
import random
import sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont

TOOLS_DIR = Path(__file__).resolve().parent
if str(TOOLS_DIR) not in sys.path:
    sys.path.insert(0, str(TOOLS_DIR))

from generate_expansion import ASSET, CONFIG, DATA, OUT, ROOT, loot, rid, write
from generate_lab_art import TileAtlas, all_faces, elem, face_def, hex_rgba, save_tex, validate_model_json
from generate_portal_art import _composite_quads, render_multi_tex_model

ALL_DIRS = ("north", "south", "east", "west", "up", "down")


def save_item_tex(im, name):
    p = ASSET / f"textures/item/{name}.png"
    p.parent.mkdir(parents=True, exist_ok=True)
    im.save(p)


def shaped_out(name, pattern, key, count=1):
    total = sum(1 for row in pattern for ch in row if ch != " ")
    assert 6 <= total <= 9, f"{name} shaped recipe must have 6..9 items, got {total}"
    write(
        DATA / f"recipe/{name}.json",
        {
            "type": "minecraft:crafting_shaped",
            "pattern": pattern,
            "key": {k: {"item": rid(v)} for k, v in key.items()},
            "result": {"id": rid(name), "count": count},
        },
    )


def door_loot(name):
    table = loot([(name, 1)])
    table["pools"][0]["conditions"] = [
        {"condition": "minecraft:block_state_property", "block": rid(name), "properties": {"half": "lower"}}
    ]
    write(DATA / f"loot_table/blocks/{name}.json", table)


def validate_any_model(name, model, is_item=False):
    if "children" in model:
        for cname, child in model["children"].items():
            validate_model_json(f"{name}:{cname}", child, is_item=True)
    elif "elements" in model:
        validate_model_json(name, model, is_item=is_item)


def composite_model(tex_key, tex_path, frame_elems, glass_elems=None, particle=None):
    if not glass_elems:
        return {
            "parent": "minecraft:block/block",
            "render_type": "minecraft:cutout",
            "textures": {tex_key: rid(tex_path), "particle": rid(particle or tex_path)},
            "elements": frame_elems,
        }
    return {
        "parent": "minecraft:block/block",
        "loader": "neoforge:composite",
        "textures": {"particle": rid(particle or tex_path), tex_key: rid(tex_path)},
        "children": {
            "frame": {
                "parent": "minecraft:block/block",
                "render_type": "minecraft:cutout",
                "textures": {tex_key: rid(tex_path)},
                "elements": frame_elems,
            },
            "glass": {
                "parent": "minecraft:block/block",
                "render_type": "minecraft:translucent",
                "textures": {tex_key: rid(tex_path)},
                "elements": glass_elems,
            },
        },
        "item_render_order": ["frame", "glass"],
    }


# ==============================================================================
# 1. FULL-BLOCK / CUTOUT / TRANSLUCENT 16x16 VANILLA-STYLE TEXTURES
# ==============================================================================

def _stamp16(rows, pal):
    assert len(rows) == 16 and all(len(r) == 16 for r in rows)
    im = Image.new("RGBA", (16, 16), (0, 0, 0, 0))
    for y, row in enumerate(rows):
        for x, ch in enumerate(row):
            im.putpixel((x, y), pal[ch])
    return im


def draw_containment_concrete():
    return _stamp16([
        "DDDDDDDDDDDDDDDD",
        "DHHHHHHHHHHHHHHM",
        "DHMLMMLMMLMMLMHD",
        "DHMMBMMMLMMBMMMD",
        "DHMLhMMMLMMhMMMD",
        "DLMMLMMMMMMMLMMD",
        "DMMMMMMMMMLMMMMD",
        "DDDDDDDDDDDDDDDD",
        "DHHHHHHHHHHHHHHM",
        "DHMMLMMMMMMLMMMD",
        "DHMMMMMLMMMMMMMD",
        "DHMMBMMMLMMBMMMD",
        "DHMLhMMMMMMhMLMD",
        "DLMMLMMMLMMMMMMD",
        "DMMMLMMMMMMLMMMD",
        "DDDDDDDDDDDDDDDD",
    ], {
        "D": hex_rgba("#565b63"),
        "H": hex_rgba("#959ba3"),
        "L": hex_rgba("#868c94"),
        "M": hex_rgba("#7a8088"),
        "B": hex_rgba("#383c42"),
        "h": hex_rgba("#8e949c"),
    })


def draw_hazard_warning_block():
    im = Image.new("RGBA", (16, 16), (0, 0, 0, 255))
    Y_HI, Y_MD, Y_LO = hex_rgba("#f2c41a"), hex_rgba("#e2ae08"), hex_rgba("#c28e04")
    B_HI, B_MD, B_LO = hex_rgba("#333740"), hex_rgba("#22252c"), hex_rgba("#17191f")
    for y in range(16):
        for x in range(16):
            band = (x + y) % 8
            if band < 4:
                col = Y_HI if band == 0 else Y_LO if (band == 3 or (x * 5 + y * 3) % 11 == 0) else Y_MD
            else:
                col = B_HI if band == 4 else B_LO if band == 7 else (B_HI if (x * 7 + y * 5) % 13 == 0 else B_MD)
            im.putpixel((x, y), col)
    for x in range(16):
        r0, g0, b0, a0 = im.getpixel((x, 0))
        im.putpixel((x, 0), (min(255, r0 + 14), min(255, g0 + 14), min(255, b0 + 14), a0))
        r1, g1, b1, a1 = im.getpixel((x, 15))
        im.putpixel((x, 15), (max(0, r1 - 22), max(0, g1 - 22), max(0, b1 - 22), a1))
    return im


def draw_reinforced_observation_glass():
    return _stamp16([
        "DDDDDDDDDDDDDDDD",
        "DRMMMMMMMMMMMMRD",
        "DMgggSggggggggMD",
        "DMggSggSggggggMD",
        "DMgSggSgggggggMD",
        "DMggggmggmggggMD",
        "DMggggmggmggggMD",
        "DMmmmmXmmXmmmmMD",
        "DMmmmmXmmXmmmmMD",
        "DMggggmggmggggMD",
        "DMggggmggmggggMD",
        "DMggggggggggSgMD",
        "DMgggggggggSggMD",
        "DMggggggggSgggMD",
        "DRMMMMMMMMMMMMRD",
        "DDDDDDDDDDDDDDDD",
    ], {
        "D": hex_rgba("#1e242c"),
        "M": hex_rgba("#4b5565"),
        "R": hex_rgba("#8c98ab"),
        "g": (130, 206, 230, 88),
        "m": (56, 74, 90, 58),
        "X": (72, 92, 112, 80),
        "S": (230, 251, 255, 190),
    })


def draw_lab_wall_panel():
    return _stamp16([
        "GGGGGGGGGGGGGGGG",
        "GWWWWWWWgWWWWWWG",
        "GWRLLLLLgLLLLRWG",
        "GWLLLLLLgLLLLLLG",
        "GWLLLLLLgLLLLLLG",
        "GWLLLLLLgLLLLLLG",
        "GWLLLLLLgLLLLLLG",
        "GWLLLLLLgLLLLLLG",
        "GWLLLLLLgLLLLLLG",
        "GWLLLLLLgLLLLLLG",
        "GCCCCCCCCCCCCCCG",
        "GTTTTTTTTTTTTTTG",
        "GDDDDDDDDDDDDDDG",
        "GWRLLLLLgLLLLRWG",
        "GLLLLLLLgLLLLLLG",
        "GGGGGGGGGGGGGGGG",
    ], {
        "G": hex_rgba("#9ea7b4"),
        "W": hex_rgba("#f6f8fb"),
        "L": hex_rgba("#e6ebf1"),
        "g": hex_rgba("#c2cbd6"),
        "R": hex_rgba("#697586"),
        "C": hex_rgba("#34d8e2"),
        "T": hex_rgba("#1498a0"),
        "D": hex_rgba("#0d626a"),
    })


def draw_lab_floor_tile():
    return _stamp16([
        "GGGGGGGGGGGGGGGG",
        "GWWWWWWMGWWWWWWM",
        "GWLLLLLMGWLLLLLM",
        "GWLLLLLMGWLLLLLM",
        "GWLLLLLMGWLLLLLM",
        "GWLLLLLMGWLLLLLM",
        "GWMMMMMMGWMMMMMM",
        "GGGGGGGCCGGGGGGG",
        "GGGGGGGCCGGGGGGG",
        "GWWWWWWMGWWWWWWM",
        "GWLLLLLMGWLLLLLM",
        "GWLLLLLMGWLLLLLM",
        "GWLLLLLMGWLLLLLM",
        "GWLLLLLMGWLLLLLM",
        "GWMMMMMMGWMMMMMM",
        "GGGGGGGGGGGGGGGG",
    ], {
        "G": hex_rgba("#a3adb9"),
        "W": hex_rgba("#f5f8fb"),
        "L": hex_rgba("#e2e7ee"),
        "M": hex_rgba("#ccd3de"),
        "C": hex_rgba("#48cbe0"),
    })


def draw_lab_light_panel_atlas():
    """16x16 clean LED ceiling/wall luminaire with titanium bezel and twin luminous LED strips."""
    return _stamp16([
        "DDDDDDDDDDDDDDDD",
        "DMMMMMMMMMMMMMMD",
        "DMCCCCCCCCCCCCMD",
        "DMCBBBBBBBBBBCMD",
        "DMCBWWWWWWWWBCMD",
        "DMCBWWWWWWWWBCMD",
        "DMCBWWWWWWWWBCMD",
        "DMCCBBBBBBBBCCMD",
        "DMCCBBBBBBBBCCMD",
        "DMCBWWWWWWWWBCMD",
        "DMCBWWWWWWWWBCMD",
        "DMCBWWWWWWWWBCMD",
        "DMCBBBBBBBBBBCMD",
        "DMCCCCCCCCCCCCMD",
        "DMMMMMMMMMMMMMMD",
        "DDDDDDDDDDDDDDDD",
    ], {
        "D": hex_rgba("#202630"),
        "M": hex_rgba("#5e6a7c"),
        "C": hex_rgba("#72dcff"),
        "B": hex_rgba("#c8f3ff"),
        "W": hex_rgba("#ffffff"),
    })


def draw_steel_catwalk_grate():
    return _stamp16([
        "DDDDDDDDDDDDDDDD",
        "DYMMMMMMMMMMMMYD",
        "DM..HS..HS..H.MD",
        "DM..HS..HS..H.MD",
        "DMHHHHHHHHHHHHMD",
        "DMSSSSSSSSSSSSMD",
        "DM..HS..HS..H.MD",
        "DM..HS..HS..H.MD",
        "DMHHHHHHHHHHHHMD",
        "DMSSSSSSSSSSSSMD",
        "DM..HS..HS..H.MD",
        "DM..HS..HS..H.MD",
        "DMHHHHHHHHHHHHMD",
        "DM..HS..HS..H.MD",
        "DYMMMMMMMMMMMMYD",
        "DDDDDDDDDDDDDDDD",
    ], {
        ".": (0, 0, 0, 0),
        "D": hex_rgba("#1d2128"),
        "M": hex_rgba("#535c6a"),
        "Y": hex_rgba("#e4b018"),
        "H": hex_rgba("#747f90"),
        "S": hex_rgba("#383f4a"),
    })


# ==============================================================================
# 2. 3D ATLAS BUILDERS FOR FENCE, PANE & 4 MODERN DOORS (64x64)
# ==============================================================================

def _crisp_glass_tile(a: TileAtlas, tx: int, ty: int, fill_rgba=(130, 206, 230, 88), frame_rgba=(30, 36, 44, 240), inner_rgba=(75, 85, 101, 245), wire_rgba=(56, 74, 90, 58), glint_rgba=(230, 251, 255, 195)):
    a.fill(tx, ty, fill_rgba)
    a.rect(tx, ty, 0, 0, 15, 15, outline=frame_rgba)
    a.rect(tx, ty, 1, 1, 14, 14, outline=inner_rgba)
    for rx, ry in ((1, 1), (14, 1), (1, 14), (14, 14)):
        a.point(tx, ty, rx, ry, (140, 152, 171, 255))
    if wire_rgba is not None:
        a.line(tx, ty, [(7, 2), (7, 13)], wire_rgba)
        a.line(tx, ty, [(8, 2), (8, 13)], wire_rgba)
        a.line(tx, ty, [(2, 7), (13, 7)], wire_rgba)
        a.line(tx, ty, [(2, 8), (13, 8)], wire_rgba)
    for gx, gy in ((5, 2), (4, 3), (3, 4), (7, 3), (6, 4), (13, 11), (12, 12), (11, 13)):
        a.point(tx, ty, gx, gy, glint_rgba)


def build_electric_fence_post():
    a = TileAtlas()
    ST = hex_rgba("#3b424e")
    ST_HI = hex_rgba("#697486")
    ST_LO = hex_rgba("#232831")
    ED = hex_rgba("#15181e")
    CON = hex_rgba("#7a8088")
    CON_HI = hex_rgba("#959ba3")
    CON_LO = hex_rgba("#565b63")
    CER = hex_rgba("#e2e7ee")

    # (0,0) Charcoal steel H-beam column
    a.bevel_panel(0, 0, ST, ST_HI, ST_LO, ED)
    a.rivets(0, 0, hex_rgba("#8c98ab"))
    # (1,0) Clean dark reinforced concrete footing (no yellow-black hazard stripe)
    a.bevel_panel(1, 0, CON, CON_HI, CON_LO, ED)
    a.rivets(1, 0, hex_rgba("#383c42"))
    a.line(1, 0, [(1, 8), (14, 8)], CON_LO)
    # (2,0) Insulator bracket & glowing electric arc collar
    a.bevel_panel(2, 0, ST_LO, ST_HI, ED, ED)
    a.rect(2, 0, 3, 5, 12, 10, fill=CER, outline=ST_LO)
    a.line(2, 0, [(3, 7), (12, 7)], hex_rgba("#72dcff"))
    # (3,0) Vivid RED top warning beacon dome
    a.bevel_panel(3, 0, hex_rgba("#e6241c"), hex_rgba("#ff5c4d"), hex_rgba("#8f100c"), hex_rgba("#3d0806"))
    a.rect(3, 0, 3, 3, 12, 12, fill=hex_rgba("#ff2d24"))
    a.rect(3, 0, 5, 5, 10, 10, fill=hex_rgba("#ff6454"))
    a.rect(3, 0, 7, 7, 8, 8, fill=hex_rgba("#ffaba0"))

    e = []
    # Concrete & caution footing
    e.append(elem([4.0, 0.0, 4.0], [12.0, 3.0, 12.0], all_faces(a.uv(1, 0))))
    # Main armored steel H-column
    e.append(elem([5.2, 3.0, 5.2], [10.8, 13.8, 10.8], all_faces(a.uv(0, 0))))
    # Ceramic cable insulator collars at 3 wire heights
    for cy in (4.5, 8.2, 11.8):
        e.append(elem([4.6, cy, 4.6], [11.4, cy + 1.4, 11.4], all_faces(a.uv(2, 0))))
    # Top steel warning cap & emissive beacon
    e.append(elem([4.8, 13.8, 4.8], [11.2, 14.8, 11.2], all_faces(a.uv(0, 0))))
    e.append(elem([6.0, 14.8, 6.0], [10.0, 16.0, 10.0], all_faces(a.uv(3, 0)), emissive=True))

    model = composite_model("tex", "block/electric_fence_post", e)
    return a.img, model


def build_electric_fence():
    a = TileAtlas()
    ST = hex_rgba("#3b424e")
    ST_HI = hex_rgba("#697486")
    ST_LO = hex_rgba("#232831")
    ED = hex_rgba("#15181e")
    WIRE = hex_rgba("#72dcff")
    WIRE_LO = hex_rgba("#2498c4")
    CER = hex_rgba("#e2e7ee")
    YEL = hex_rgba("#e2ae08")

    # (0,0) Steel mullion pole
    a.bevel_panel(0, 0, ST, ST_HI, ST_LO, ED)
    a.line(0, 0, [(7, 1), (7, 14)], ST_HI)
    # (1,0) High-voltage glowing electric cable (synced to Lab Light Panel LED cyan)
    a.fill(1, 0, WIRE_LO)
    a.line(1, 0, [(0, 6), (15, 6)], WIRE, width=2)
    a.line(1, 0, [(0, 8), (15, 8)], hex_rgba("#e8fbff"))
    # (2,0) Top steel tension bar w/ caution tip
    a.bevel_panel(2, 0, ST_HI, hex_rgba("#8c98ab"), ST, ED)
    a.rect(2, 0, 5, 4, 10, 11, fill=YEL)
    # (3,0) Ceramic insulator joint ring
    a.bevel_panel(3, 0, CER, hex_rgba("#ffffff"), hex_rgba("#9ea7b4"), ED)

    # Core post elements (0..16 height, 6..10 width)
    post_elems = [
        elem([6.6, 0.0, 6.6], [9.4, 15.2, 9.4], all_faces(a.uv(0, 0))),
        elem([6.0, 14.2, 6.0], [10.0, 16.0, 10.0], all_faces(a.uv(2, 0))),
    ]
    for cy in (3.0, 7.2, 11.4):
        post_elems.append(elem([6.2, cy - 0.5, 6.2], [9.8, cy + 0.5, 9.8], all_faces(a.uv(3, 0))))

    # North arm elements (Z=0..7)
    arm_elems = [
        elem([7.0, 14.4, 0.0], [9.0, 15.8, 7.0], all_faces(a.uv(2, 0))),
        elem([7.2, 0.4, 0.0], [8.8, 1.4, 7.0], all_faces(a.uv(0, 0))),
    ]
    for wy in (3.2, 6.4, 9.6, 12.6):
        arm_elems.append(elem([7.4, wy, 0.0], [8.6, wy + 0.75, 7.0], all_faces(a.uv(1, 0)), emissive=True))

    post_m = composite_model("tex", "block/electric_fence", post_elems)
    arm_m = composite_model("tex", "block/electric_fence", arm_elems)

    multipart = [{"apply": {"model": rid("block/electric_fence_post_part")}}]
    for prop, yrot in (("north", 0), ("east", 90), ("south", 180), ("west", 270)):
        ap = {"model": rid("block/electric_fence_side")}
        if yrot:
            ap["y"] = yrot
        multipart.append({"when": {prop: "true"}, "apply": ap})

    # Crisp 32x32 item icon showing post + glowing horizontal electric wires
    icon = Image.new("RGBA", (32, 32), (0, 0, 0, 0))
    idraw = ImageDraw.Draw(icon)
    idraw.rectangle((4, 3, 7, 29), fill=ST, outline=ED)
    idraw.rectangle((24, 3, 27, 29), fill=ST, outline=ED)
    idraw.rectangle((3, 27, 8, 30), fill=YEL, outline=ED)
    idraw.rectangle((23, 27, 28, 30), fill=YEL, outline=ED)
    for wy in (7, 13, 19, 24):
        idraw.line((7, wy, 24, wy), fill=WIRE_LO, width=2)
        idraw.line((8, wy, 23, wy), fill=WIRE, width=1)
        idraw.rectangle((6, wy - 1, 8, wy + 1), fill=CER)
        idraw.rectangle((23, wy - 1, 25, wy + 1), fill=CER)
    idraw.rectangle((5, 2, 6, 4), fill=hex_rgba("#ff4838"))
    idraw.rectangle((25, 2, 26, 4), fill=hex_rgba("#ff4838"))

    return a.img, post_m, arm_m, {"multipart": multipart}, icon


def build_reinforced_glass_pane():
    a = TileAtlas()
    ST = hex_rgba("#4b5565")
    ST_HI = hex_rgba("#747f90")
    ST_LO = hex_rgba("#2b323d")
    ED = hex_rgba("#1e242c")
    a.bevel_panel(0, 0, ST, ST_HI, ST_LO, ED)
    a.rivets(0, 0, hex_rgba("#8c98ab"))
    _crisp_glass_tile(a, 1, 0)

    post_frame = [elem([7.0, 0.0, 7.0], [9.0, 16.0, 9.0], all_faces(a.uv(0, 0)))]
    side_frame = [
        elem([7.0, 0.0, 0.0], [9.0, 1.4, 7.2], all_faces(a.uv(0, 0))),
        elem([7.0, 14.6, 0.0], [9.0, 16.0, 7.2], all_faces(a.uv(0, 0))),
        elem([7.0, 1.4, 0.0], [9.0, 14.6, 1.1], all_faces(a.uv(0, 0))),
    ]
    side_glass = [elem([7.35, 1.4, 1.1], [8.65, 14.6, 7.2], all_faces(a.uv(1, 0)))]

    post_m = composite_model("tex", "block/reinforced_glass_pane", post_frame)
    side_m = composite_model("tex", "block/reinforced_glass_pane", side_frame, side_glass)
    multipart = [{"apply": {"model": rid("block/reinforced_glass_pane_post")}}]
    for prop, yrot in (("north", 0), ("east", 90), ("south", 180), ("west", 270)):
        ap = {"model": rid("block/reinforced_glass_pane_side")}
        if yrot:
            ap["y"] = yrot
        multipart.append({"when": {prop: "true"}, "apply": ap})

    icon = draw_reinforced_observation_glass().resize((32, 32), Image.Resampling.NEAREST)
    return a.img, post_m, side_m, {"multipart": multipart}, icon


# ==============================================================================
# 3. 4 MODERN DOORS (64x64 ATLAS + 3D COMPOSITE + 32-VARIANT BLOCKSTATES + ICONS)
# ==============================================================================

def sliding_blockstate(name):
    variants = {}
    for facing, yrot in (("north", 0), ("east", 90), ("south", 180), ("west", 270)):
        for half in ("lower", "upper"):
            for hinge in ("left", "right"):
                for is_open in (False, True):
                    suffix = f"{half}_open_{hinge}" if is_open else f"{half}_closed"
                    v = {"model": rid(f"block/{name}_{suffix}")}
                    if yrot:
                        v["y"] = yrot
                    variants[f"facing={facing},half={half},hinge={hinge},open={str(is_open).lower()}"] = v
    write(ASSET / f"blockstates/{name}.json", {"variants": variants})


def swinging_blockstate(name):
    variants = {}
    base_y = {"east": 0, "south": 90, "west": 180, "north": 270}
    for facing, by in base_y.items():
        for half, hname in (("lower", "bottom"), ("upper", "top")):
            for hinge in ("left", "right"):
                for is_open in (False, True):
                    if not is_open:
                        mhinge = hinge
                        yrot = by
                    else:
                        mhinge = "right" if hinge == "left" else "left"
                        yrot = (by + (90 if hinge == "left" else 270)) % 360
                    v = {"model": rid(f"block/{name}_{hname}_{mhinge}")}
                    if yrot:
                        v["y"] = yrot
                    variants[f"facing={facing},half={half},hinge={hinge},open={str(is_open).lower()}"] = v
    write(ASSET / f"blockstates/{name}.json", {"variants": variants})


def build_auto_sliding_door():
    """Proximity-sensor automatic sliding cyan glass lab door w/ overhead sensor track & status LEDs."""
    a = TileAtlas()
    AL = hex_rgba("#dce2ea")
    AL_HI = hex_rgba("#f6f8fb")
    AL_LO = hex_rgba("#9ea7b4")
    ED = hex_rgba("#4b5565")
    DARK = hex_rgba("#202630")
    CYN_LED = hex_rgba("#72dcff")
    GRN_LED = hex_rgba("#22e88a")

    # (0,0) Brushed aluminum slim stile / track rail (synced to Lab Wall Panel)
    a.bevel_panel(0, 0, AL, AL_HI, AL_LO, ED)
    # (1,0) Overhead dark sensor bar w/ cyan standby LED
    a.bevel_panel(1, 0, DARK, hex_rgba("#5e6a7c"), hex_rgba("#12161c"), hex_rgba("#12161c"))
    a.rect(1, 0, 4, 6, 11, 9, fill=CYN_LED)
    a.rect(1, 0, 6, 7, 9, 8, fill=hex_rgba("#ffffff"))
    # (2,0) Overhead sensor bar w/ bright active GREEN motion LED
    a.bevel_panel(2, 0, DARK, hex_rgba("#5e6a7c"), hex_rgba("#12161c"), hex_rgba("#12161c"))
    a.rect(2, 0, 4, 5, 11, 10, fill=GRN_LED)
    a.rect(2, 0, 6, 6, 9, 9, fill=hex_rgba("#e2fff2"))
    # (3,0) Seamless frosted cyan door glazing
    a.fill(3, 0, (130, 206, 230, 94))
    a.rect(3, 0, 0, 0, 15, 15, outline=(168, 224, 240, 155))
    for gx, gy in ((4, 2), (3, 3), (2, 4), (6, 3), (5, 4), (13, 11), (12, 12), (11, 13)):
        a.point(3, 0, gx, gy, (235, 253, 255, 195))
    # (0,1) Frosted teal-white safety stripe across middle glazing
    a.fill(0, 1, (226, 246, 252, 168))
    a.line(0, 1, [(0, 2), (15, 2)], hex_rgba("#34d8e2", 215))
    a.line(0, 1, [(0, 13), (15, 13)], hex_rgba("#1498a0", 215))

    name = "auto_sliding_door"
    models = {}

    def door_leaf(x0, x1, is_upper, is_open):
        fr, gl = [], []
        # Overhead sensor housing on upper half spanning full 0..16 width
        if is_upper:
            fr.append(elem([0.0, 13.8, 5.5], [16.0, 16.0, 10.5], all_faces(a.uv(0, 0), tex="tex")))
            led_uv = a.uv(2, 0) if is_open else a.uv(1, 0)
            fr.append(elem([5.5, 14.1, 5.2], [10.5, 15.6, 10.8], all_faces(led_uv, tex="tex"), emissive=True))
            top_y = 13.8
        else:
            # Slim kickplate threshold
            fr.append(elem([x0, 0.0, 6.2], [x1, 1.6, 9.8], all_faces(a.uv(0, 0), tex="tex")))
            top_y = 16.0
        bot_y = 1.6 if not is_upper else 0.0
        # Left & right vertical aluminum stiles
        if x1 - x0 > 3.5:
            fr.append(elem([x0, bot_y, 6.2], [x0 + 1.4, top_y, 9.8], all_faces(a.uv(0, 0), tex="tex")))
            fr.append(elem([x1 - 1.4, bot_y, 6.2], [x1, top_y, 9.8], all_faces(a.uv(0, 0), tex="tex")))
            # Center meet seam for double-leaf sliding appearance
            if not is_open:
                fr.append(elem([7.5, bot_y, 6.25], [8.5, top_y, 9.75], all_faces(a.uv(0, 0), tex="tex")))
                gl.append(elem([1.4, bot_y, 7.1], [7.5, top_y, 8.9], all_faces(a.uv(3, 0), tex="tex")))
                gl.append(elem([8.5, bot_y, 7.1], [14.6, top_y, 8.9], all_faces(a.uv(3, 0), tex="tex")))
                if not is_upper:
                    gl.append(elem([1.4, 12.2, 7.05], [7.5, 15.0, 8.95], all_faces(a.uv(0, 1), tex="tex")))
                    gl.append(elem([8.5, 12.2, 7.05], [14.6, 15.0, 8.95], all_faces(a.uv(0, 1), tex="tex")))
        else:
            # Retracted door leaf visible inside pocket
            fr.append(elem([x0, bot_y, 6.1], [x1, top_y, 9.9], all_faces(a.uv(0, 0), tex="tex")))
            gl.append(elem([x0 + 0.5, bot_y, 7.0], [x1 - 0.5, top_y, 9.0], all_faces(a.uv(3, 0), tex="tex")))
        return composite_model("tex", f"block/{name}", fr, gl)

    models[f"{name}_lower_closed"] = door_leaf(0.0, 16.0, False, False)
    models[f"{name}_upper_closed"] = door_leaf(0.0, 16.0, True, False)
    models[f"{name}_lower_open_left"] = door_leaf(0.0, 3.0, False, True)
    models[f"{name}_upper_open_left"] = door_leaf(0.0, 3.0, True, True)
    models[f"{name}_lower_open_right"] = door_leaf(13.0, 16.0, False, True)
    models[f"{name}_upper_open_right"] = door_leaf(13.0, 16.0, True, True)

    # 32x32 clean item icon
    icon = Image.new("RGBA", (32, 32), (0, 0, 0, 0))
    idraw = ImageDraw.Draw(icon)
    idraw.rectangle((5, 2, 26, 5), fill=DARK, outline=ED)
    idraw.rectangle((14, 3, 17, 4), fill=GRN_LED)
    idraw.rectangle((6, 5, 25, 30), fill=(136, 226, 248, 175), outline=AL)
    idraw.line((15, 6, 15, 29), fill=AL_LO)
    idraw.line((16, 6, 16, 29), fill=AL_HI)
    idraw.rectangle((7, 15, 24, 17), fill=(240, 252, 255, 210))
    idraw.rectangle((6, 28, 25, 30), fill=AL_LO)
    return a.img, models, icon


def build_modern_glass_door():
    """Sleek minimal dark anodized aluminum frame glass door w/ prominent 3D tubular steel handle."""
    a = TileAtlas()
    FRM = hex_rgba("#2c333f")
    FRM_HI = hex_rgba("#535c6a")
    FRM_LO = hex_rgba("#1a1f27")
    ED = hex_rgba("#12151b")
    HDL = hex_rgba("#e6ebf1")
    HDL_LO = hex_rgba("#8c98ab")

    # (0,0) Slim anodized aluminum stile
    a.bevel_panel(0, 0, FRM, FRM_HI, FRM_LO, ED)
    # (1,0) Brushed stainless tubular pull handle
    a.bevel_panel(1, 0, HDL, hex_rgba("#ffffff"), HDL_LO, FRM_LO)
    # (2,0) Crystal-clear pale-aqua modern glass (seamless across door halves)
    a.fill(2, 0, (148, 218, 240, 92))
    a.rect(2, 0, 0, 0, 15, 15, outline=(120, 196, 220, 145))
    for gx, gy in ((4, 2), (3, 3), (2, 4), (6, 3), (5, 4), (13, 11), (12, 12), (11, 13)):
        a.point(2, 0, gx, gy, (240, 254, 255, 205))

    name = "modern_glass_door"
    models = {}
    for half, is_up in (("bottom", False), ("top", True)):
        for hinge in ("left", "right"):
            fr, gl = [], []
            # Outer perimeter stiles on X=0..3
            fr.append(elem([0.2, 0.0, 0.0], [2.8, 16.0, 1.3], all_faces(a.uv(0, 0), tex="tex")))
            fr.append(elem([0.2, 0.0, 14.7], [2.8, 16.0, 16.0], all_faces(a.uv(0, 0), tex="tex")))
            if is_up:
                fr.append(elem([0.2, 14.6, 1.3], [2.8, 16.0, 14.7], all_faces(a.uv(0, 0), tex="tex")))
                top_y, bot_y = 14.6, 0.0
                # Vertical tubular stainless handle spans lower->upper joint!
                hz = 13.0 if hinge == "left" else 3.0
                fr.append(elem([0.0, 0.0, hz - 0.5], [3.0, 4.5, hz + 0.5], all_faces(a.uv(1, 0), tex="tex")))
                fr.append(elem([0.0, 4.0, hz - 0.3], [3.4, 4.7, hz + 0.3], all_faces(a.uv(1, 0), tex="tex")))
            else:
                fr.append(elem([0.2, 0.0, 1.3], [2.8, 1.4, 14.7], all_faces(a.uv(0, 0), tex="tex")))
                top_y, bot_y = 16.0, 1.4
                hz = 13.0 if hinge == "left" else 3.0
                fr.append(elem([0.0, 11.0, hz - 0.5], [3.0, 16.0, hz + 0.5], all_faces(a.uv(1, 0), tex="tex")))
                fr.append(elem([0.0, 11.2, hz - 0.3], [3.4, 11.9, hz + 0.3], all_faces(a.uv(1, 0), tex="tex")))
            gl.append(elem([0.75, bot_y, 1.3], [2.25, top_y, 14.7], all_faces(a.uv(2, 0), tex="tex")))
            models[f"{name}_{half}_{hinge}"] = composite_model("tex", f"block/{name}", fr, gl)

    icon = Image.new("RGBA", (32, 32), (0, 0, 0, 0))
    idraw = ImageDraw.Draw(icon)
    idraw.rectangle((7, 2, 24, 30), fill=(172, 232, 248, 155), outline=FRM)
    idraw.rectangle((8, 3, 23, 29), outline=FRM_HI)
    for k in range(3):
        idraw.line((10 + k, 8 - k, 15 - k, 5 + k), fill=(242, 253, 255, 220))
    idraw.rectangle((20, 10, 21, 21), fill=HDL, outline=HDL_LO)
    return a.img, models, icon


def build_containment_blast_door():
    """Heavy armored sliding dinosaur-containment blast door w/ caution base & red/cyan status LEDs."""
    a = TileAtlas()
    AR = hex_rgba("#3b424e")
    AR_HI = hex_rgba("#677284")
    AR_LO = hex_rgba("#242932")
    ED = hex_rgba("#161920")
    Y_HI, Y_MD, Y_LO = hex_rgba("#f2c41a"), hex_rgba("#e2ae08"), hex_rgba("#c28e04")
    B_MD = hex_rgba("#22252c")
    YEL = Y_MD
    RED = hex_rgba("#ff3b30")
    CYN = hex_rgba("#72dcff")

    # (0,0) Heavy armored plate + interlocking ribs (synced to Steel Catwalk Grate)
    a.bevel_panel(0, 0, AR, AR_HI, AR_LO, ED)
    a.rivets(0, 0, hex_rgba("#8c98ab"))
    a.vents(0, 0, 5, 3, AR_LO, AR_HI, 3, 12)
    # (1,0) Caution striped kickplate (synced to Hazard Warning Block 16x16)
    for y in range(16):
        for x in range(16):
            band = (x + y) % 8
            col = (Y_HI if band == 0 else Y_LO if band == 3 else Y_MD) if band < 4 else B_MD
            a.point(1, 0, x, y, col)
    a.rect(1, 0, 0, 0, 15, 15, outline=ED)
    # (2,0) Sealed RED lockdown status beacon & keypad
    a.bevel_panel(2, 0, AR_LO, AR_HI, ED, ED)
    a.rect(2, 0, 4, 3, 11, 12, fill=RED)
    a.rect(2, 0, 6, 5, 9, 10, fill=hex_rgba("#ffd2cf"))
    # (3,0) Unlocked CYAN status beacon
    a.bevel_panel(3, 0, AR_LO, AR_HI, ED, ED)
    a.rect(3, 0, 4, 3, 11, 12, fill=CYN)
    a.rect(3, 0, 6, 5, 9, 10, fill=hex_rgba("#ffffff"))
    # (0,1) Thick armored center rib
    a.bevel_panel(0, 1, hex_rgba("#535c6a"), hex_rgba("#8c98ab"), AR_LO, ED)

    name = "containment_blast_door"
    models = {}

    def blast_leaf(x0, x1, is_upper, is_open):
        fr = []
        if is_upper:
            fr.append(elem([0.0, 13.6, 5.4], [16.0, 16.0, 10.6], all_faces(a.uv(0, 1), tex="tex")))
            fr.append(elem([5.8, 14.0, 5.1], [10.2, 15.6, 10.9], all_faces(a.uv(3 if is_open else 2, 0), tex="tex"), emissive=True))
            top_y = 13.6
        else:
            top_y = 16.0
        if x1 - x0 > 3.5:
            if not is_upper:
                fr.append(elem([x0, 0.0, 5.9], [x1, 3.2, 10.1], all_faces(a.uv(1, 0), tex="tex")))
                fr.append(elem([x0, 3.2, 6.0], [x1, top_y, 10.0], all_faces(a.uv(0, 0), tex="tex")))
            else:
                fr.append(elem([x0, 0.0, 6.0], [x1, top_y, 10.0], all_faces(a.uv(0, 0), tex="tex")))
            # Heavy center interlocking hydraulic locking ribs
            fr.append(elem([6.6, 2.0 if not is_upper else 0.0, 5.6], [9.4, top_y, 10.4], all_faces(a.uv(0, 1), tex="tex")))
            if is_upper:
                fr.append(elem([11.2, 1.5, 5.7], [13.4, 5.2, 10.3], all_faces(a.uv(2, 0), tex="tex"), emissive=True))
        else:
            fr.append(elem([x0, 0.0, 5.8], [x1, top_y, 10.2], all_faces(a.uv(0, 0), tex="tex")))
        return composite_model("tex", f"block/{name}", fr)

    models[f"{name}_lower_closed"] = blast_leaf(0.0, 16.0, False, False)
    models[f"{name}_upper_closed"] = blast_leaf(0.0, 16.0, True, False)
    models[f"{name}_lower_open_left"] = blast_leaf(0.0, 3.0, False, True)
    models[f"{name}_upper_open_left"] = blast_leaf(0.0, 3.0, True, True)
    models[f"{name}_lower_open_right"] = blast_leaf(13.0, 16.0, False, True)
    models[f"{name}_upper_open_right"] = blast_leaf(13.0, 16.0, True, True)

    icon = Image.new("RGBA", (32, 32), (0, 0, 0, 0))
    idraw = ImageDraw.Draw(icon)
    idraw.rectangle((5, 2, 26, 30), fill=AR, outline=ED)
    idraw.rectangle((7, 4, 24, 24), outline=AR_HI)
    idraw.rectangle((14, 4, 17, 25), fill=AR_LO)
    idraw.rectangle((15, 5, 16, 24), fill=AR_HI)
    idraw.rectangle((13, 3, 18, 5), fill=RED)
    for x in range(6, 26):
        for y in range(25, 29):
            idraw.point((x, y), fill=YEL if ((x + y) % 6 < 3) else AR_LO)
    return a.img, models, icon


def build_quarantine_lab_door():
    """Sterile white cleanroom swinging steel lab door w/ upper glass viewport & horizontal crash bar."""
    a = TileAtlas()
    WH = hex_rgba("#e6ebf1")
    WH_HI = hex_rgba("#f6f8fb")
    WH_LO = hex_rgba("#c2cbd6")
    ED = hex_rgba("#9ea7b4")
    TEAL = hex_rgba("#1498a0")
    RUB = hex_rgba("#1e242c")
    CR = hex_rgba("#cfd7e2")

    a.bevel_panel(0, 0, WH, WH_HI, WH_LO, ED)
    a.rivets(0, 0, hex_rgba("#697586"))
    a.line(0, 0, [(7, 2), (7, 13)], WH_LO)
    a.bevel_panel(1, 0, TEAL, hex_rgba("#34d8e2"), hex_rgba("#0d626a"), hex_rgba("#0a4a50"))
    a.bevel_panel(2, 0, CR, hex_rgba("#f6f8fb"), hex_rgba("#697586"), RUB)
    _crisp_glass_tile(a, 3, 0, wire_rgba=None)

    name = "quarantine_lab_door"
    models = {}
    for half, is_up in (("bottom", False), ("top", True)):
        for hinge in ("left", "right"):
            fr, gl = [], []
            if not is_up:
                fr.append(elem([0.2, 0.0, 0.0], [2.8, 12.8, 16.0], all_faces(a.uv(0, 0), tex="tex")))
                # Teal cleanroom stripe & horizontal stainless crash bar
                fr.append(elem([0.1, 12.8, 0.0], [2.9, 16.0, 16.0], all_faces(a.uv(1, 0), tex="tex")))
                fr.append(elem([0.0, 13.6, 2.0], [3.3, 15.2, 14.0], all_faces(a.uv(2, 0), tex="tex")))
            else:
                # Upper frame around armored viewport window (Z = 4..12, Y = 3..13)
                fr.append(elem([0.2, 0.0, 0.0], [2.8, 3.2, 16.0], all_faces(a.uv(0, 0), tex="tex")))
                fr.append(elem([0.2, 12.8, 0.0], [2.8, 16.0, 16.0], all_faces(a.uv(0, 0), tex="tex")))
                fr.append(elem([0.2, 3.2, 0.0], [2.8, 12.8, 4.2], all_faces(a.uv(0, 0), tex="tex")))
                fr.append(elem([0.2, 3.2, 11.8], [2.8, 12.8, 16.0], all_faces(a.uv(0, 0), tex="tex")))
                gl.append(elem([0.75, 3.2, 4.2], [2.25, 12.8, 11.8], all_faces(a.uv(3, 0), tex="tex")))
            models[f"{name}_{half}_{hinge}"] = composite_model("tex", f"block/{name}", fr, gl)

    icon = Image.new("RGBA", (32, 32), (0, 0, 0, 0))
    idraw = ImageDraw.Draw(icon)
    idraw.rectangle((6, 2, 25, 30), fill=WH, outline=ED)
    idraw.rectangle((10, 5, 21, 12), fill=(124, 218, 240, 225), outline=RUB)
    idraw.rectangle((7, 15, 24, 18), fill=TEAL)
    idraw.rectangle((8, 16, 23, 17), fill=CR)
    idraw.rectangle((7, 27, 24, 29), fill=WH_LO)
    return a.img, models, icon


# ==============================================================================
# 4. VISUAL PREVIEW SHEET RENDERER
# ==============================================================================

def _render_simple_cube(tex_path, cam_dir=(-0.62, 0.45, -0.78), out_size=128):
    tex = np.array(Image.open(tex_path).convert("RGBA"), dtype=np.uint8)
    m = {"elements": [elem([0, 0, 0], [16, 16, 16], all_faces([0, 0, 16, 16], ALL_DIRS, tex="tex"))]}
    return render_multi_tex_model(_composite_quads(m, {"tex": tex}), cam_dir, out_size=out_size, ss=2)


def _render_model_dict(model, tex_path, cam_dir=(-0.62, 0.45, -0.78), out_size=128, y_shift=0.0):
    tex = np.array(Image.open(tex_path).convert("RGBA"), dtype=np.uint8)
    tmap = {"tex": tex, "frame": tex, "glass": tex}
    return render_multi_tex_model(_composite_quads(model, tmap, y_shift=y_shift), cam_dir, out_size=out_size, ss=2)


def write_modern_preview(assets, out_path):
    W, H = 1340, 860
    sheet = Image.new("RGBA", (W, H), (16, 20, 28, 255))
    d = ImageDraw.Draw(sheet)

    ft = ImageFont.truetype("C:/Windows/Fonts/segoeuib.ttf", 22) if Path("C:/Windows/Fonts/segoeuib.ttf").exists() else ImageFont.load_default()
    fh = ImageFont.truetype("C:/Windows/Fonts/segoeuib.ttf", 15) if Path("C:/Windows/Fonts/segoeuib.ttf").exists() else ImageFont.load_default()
    fs = ImageFont.truetype("C:/Windows/Fonts/segoeui.ttf", 12) if Path("C:/Windows/Fonts/segoeui.ttf").exists() else ImageFont.load_default()

    d.text((24, 18), "DINOWORLD — KIẾN TRÚC HIỆN ĐẠI: CHUỒNG KHỦNG LONG, PHÒNG NGHIÊN CỨU & 4 LOẠI CỬA", font=ft, fill=(242, 246, 252, 255))
    d.text((24, 46), "14 block xây dựng & cửa 3D mới • Render trực tiếp từ block/door JSON & texture thật trong mod", font=fs, fill=(154, 174, 198, 255))

    # Row 1: 6 Enclosure Blocks (y = 76..292)
    d.text((24, 74), "I. KHỐI XÂY CHUỒNG KHỦNG LONG (6 block)", font=fh, fill=(255, 208, 72, 255))
    enclosure_cards = [
        ("Cột hàng rào điện", "electric_fence_post"),
        ("Hàng rào điện + Cột", "electric_fence"),
        ("Kính cường lực (Khối)", "reinforced_observation_glass"),
        ("Tấm kính cường lực", "reinforced_glass_pane"),
        ("Bê tông gia cố", "containment_concrete"),
        ("Khối sọc cảnh báo", "hazard_warning_block"),
    ]
    cw1 = 212
    for idx, (label, key) in enumerate(enclosure_cards):
        x, y = 24 + idx * (cw1 + 4), 100
        d.rounded_rectangle((x, y, x + cw1, y + 184), radius=10, fill=(26, 32, 42, 255), outline=(64, 76, 94, 255))
        if key == "electric_fence_post":
            im = _render_model_dict(assets["post_model"], ASSET / "textures/block/electric_fence_post.png", out_size=132)
        elif key == "electric_fence":
            t1 = np.array(Image.open(ASSET / "textures/block/electric_fence_post.png").convert("RGBA"), dtype=np.uint8)
            t2 = np.array(Image.open(ASSET / "textures/block/electric_fence.png").convert("RGBA"), dtype=np.uint8)
            q = _composite_quads(assets["post_model"], {"tex": t1, "frame": t1, "glass": t1}, 0.0)
            for el in assets["fence_side"]["elements"]:
                x0, y0, z0 = el["from"]
                x1, y1, z1 = el["to"]
                for rx0, rx1 in ((-2.0 + z0, -2.0 + z1), (18.0 - z1, 18.0 - z0)):
                    rot_el = {
                        "elements": [elem([rx0, y0, x0], [rx1, y1, x1], all_faces(el["faces"]["east"]["uv"], ALL_DIRS, tex="tex"), emissive=el.get("shade") is False)],
                        "textures": {"tex": "dinoworld:block/electric_fence"},
                    }
                    q.extend(_composite_quads(rot_el, {"tex": t2, "frame": t2, "glass": t2}, 0.0))
            im = render_multi_tex_model(q, (-0.42, 0.32, -0.85), out_size=132, ss=2)
        elif key == "reinforced_glass_pane":
            t = np.array(Image.open(ASSET / "textures/block/reinforced_glass_pane.png").convert("RGBA"), dtype=np.uint8)
            tm = {"tex": t, "frame": t, "glass": t}
            q = _composite_quads(assets["pane_post"], tm, 0.0) + _composite_quads(assets["pane_side"], tm, 0.0)
            im = render_multi_tex_model(q, (-0.65, 0.35, -0.75), out_size=132, ss=2)
        else:
            im = _render_simple_cube(ASSET / f"textures/block/{key}.png", out_size=132)
        sheet.alpha_composite(im, (x + 40, y + 12))
        d.text((x + cw1 // 2, y + 164), label, font=fs, fill=(216, 226, 238, 255), anchor="mm")

    # Row 2: 4 Research Facility Blocks (y = 304..516)
    d.text((24, 302), "II. KHỐI CƠ SỞ NGHIÊN CỨU HIỆN ĐẠI (4 block)", font=fh, fill=(98, 236, 240, 255))
    lab_cards = [
        ("Tấm tường phòng lab", "lab_wall_panel"),
        ("Gạch sàn phòng lab", "lab_floor_tile"),
        ("Đèn LED phòng lab (L=15)", "lab_light_panel"),
        ("Sàn lưới thép công nghiệp", "steel_catwalk_grate"),
    ]
    cw2 = 318
    for idx, (label, key) in enumerate(lab_cards):
        x, y = 24 + idx * (cw2 + 6), 328
        d.rounded_rectangle((x, y, x + cw2, y + 184), radius=10, fill=(26, 32, 42, 255), outline=(64, 76, 94, 255))
        tex_p = ASSET / f"textures/block/{key}.png"
        im = _render_simple_cube(tex_p, out_size=132)
        tex2d = Image.open(tex_p).convert("RGBA").resize((64, 64), Image.Resampling.NEAREST)
        sheet.alpha_composite(im, (x + 28, y + 12))
        d.rounded_rectangle((x + 196, y + 40, x + 264, y + 108), radius=6, fill=(14, 18, 24, 255), outline=(74, 88, 108, 255))
        sheet.alpha_composite(tex2d, (x + 198, y + 42))
        d.text((x + 230, y + 120), "16×16", font=fs, fill=(144, 160, 180, 255), anchor="mm")
        d.text((x + cw2 // 2, y + 164), label, font=fs, fill=(216, 226, 238, 255), anchor="mm")

    # Row 3: 4 Modern Doors (Closed + Open 2-block views + 32x32 Item Icon)
    d.text((24, 532), "III. 4 LOẠI CỬA HIỆN ĐẠI (Đóng · Mở · Icon)", font=fh, fill=(134, 246, 178, 255))
    door_cards = [
        ("Cửa trượt tự động", "auto_sliding_door", True),
        ("Cửa kính hiện đại", "modern_glass_door", False),
        ("Cửa hầm chống nổ", "containment_blast_door", True),
        ("Cửa phòng cách ly", "quarantine_lab_door", False),
    ]
    for idx, (label, dname, is_sliding) in enumerate(door_cards):
        x, y = 24 + idx * (cw2 + 6), 558
        d.rounded_rectangle((x, y, x + cw2, y + 284), radius=10, fill=(26, 32, 42, 255), outline=(64, 76, 94, 255))
        t = np.array(Image.open(ASSET / f"textures/block/{dname}.png").convert("RGBA"), dtype=np.uint8)
        tm = {"tex": t, "frame": t, "glass": t}
        dm = assets["doors"][dname]
        if is_sliding:
            q_cl = _composite_quads(dm[f"{dname}_lower_closed"], tm, 0.0) + _composite_quads(dm[f"{dname}_upper_closed"], tm, 16.0)
            q_op = _composite_quads(dm[f"{dname}_lower_open_left"], tm, 0.0) + _composite_quads(dm[f"{dname}_upper_open_left"], tm, 16.0)
            cam_c = (-0.52, 0.24, -0.82)
            cam_o = (-0.52, 0.24, -0.82)
        else:
            q_cl = _composite_quads(dm[f"{dname}_bottom_left"], tm, 0.0) + _composite_quads(dm[f"{dname}_top_left"], tm, 16.0)
            q_op = _composite_quads(dm[f"{dname}_bottom_right"], tm, 0.0) + _composite_quads(dm[f"{dname}_top_right"], tm, 16.0)
            # Simulate 90-degree swung-open pose around Y for clear Closed vs Open comparison
            q_op = [([np.array([16.0 - p[2], p[1], p[0]]) for p in pts], uvs, np.array([-n[2], n[1], n[0]]), sf, pt, tx) for pts, uvs, n, sf, pt, tx in q_op]
            cam_c = (-0.78, 0.24, -0.56)
            cam_o = (-0.62, 0.24, -0.75)

        r_cl = render_multi_tex_model(q_cl, cam_c, out_size=148, ss=2)
        r_op = render_multi_tex_model(q_op, cam_o, out_size=148, ss=2)
        sheet.alpha_composite(r_cl, (x + 6, y + 18))
        sheet.alpha_composite(r_op, (x + 118, y + 18))
        d.text((x + 76, y + 180), "Đóng", font=fs, fill=(176, 192, 212, 255), anchor="mm")
        d.text((x + 190, y + 180), "Mở", font=fs, fill=(134, 246, 178, 255), anchor="mm")

        icon_img = Image.open(ASSET / f"textures/item/{dname}.png").convert("RGBA").resize((48, 48), Image.Resampling.NEAREST)
        d.rounded_rectangle((x + 252, y + 66, x + 306, y + 120), radius=6, fill=(14, 18, 24, 255), outline=(74, 88, 108, 255))
        sheet.alpha_composite(icon_img, (x + 255, y + 69))
        d.text((x + 279, y + 132), "Icon", font=fs, fill=(144, 160, 180, 255), anchor="mm")

        d.text((x + cw2 // 2, y + 258), label, font=fh, fill=(232, 240, 248, 255), anchor="mm")

    out = Path(out_path)
    out.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(out)
    print(f"Saved modern building & doors preview to {out}")


def generate(preview_path=None):
    langs = {k: json.loads((ASSET / f"lang/{k}.json").read_bytes()) for k in ("en_us", "vi_vn")}
    for name, row in CONFIG["blocks"].items():
        if row["kind"] in ("fence_post", "electric_fence", "reinforced_glass", "reinforced_pane", "building", "light", "grate", "auto_door", "modern_door", "blast_door", "lab_door"):
            langs["en_us"][f"block.dinoworld.{name}"] = row["en"]
            langs["vi_vn"][f"block.dinoworld.{name}"] = row["vi"]
    for loc, data in langs.items():
        write(ASSET / f"lang/{loc}.json", data)

    # 1. Full 32x32 flat / translucent / cutout / emissive blocks
    simple_specs = {
        "containment_concrete": (draw_containment_concrete(), None),
        "hazard_warning_block": (draw_hazard_warning_block(), None),
        "lab_wall_panel": (draw_lab_wall_panel(), None),
        "lab_floor_tile": (draw_lab_floor_tile(), None),
        "reinforced_observation_glass": (draw_reinforced_observation_glass(), "minecraft:translucent"),
        "steel_catwalk_grate": (draw_steel_catwalk_grate(), "minecraft:cutout"),
    }
    for name, (im, rt) in simple_specs.items():
        save_tex(im, name)
        m = {"parent": "minecraft:block/cube_all", "textures": {"all": rid(f"block/{name}")}}
        if rt:
            m["render_type"] = rt
        write(ASSET / f"models/block/{name}.json", m)
        write(ASSET / f"models/item/{name}.json", {"parent": rid(f"block/{name}")})
        write(ASSET / f"blockstates/{name}.json", {"variants": {"": {"model": rid(f"block/{name}")}}})
        write(DATA / f"loot_table/blocks/{name}.json", loot([(name, 1)]))

    # Lab Light Panel (emissive 6-sided cube)
    light_img = draw_lab_light_panel_atlas()
    save_tex(light_img, "lab_light_panel")
    light_elem = elem([0, 0, 0], [16, 16, 16], all_faces([0, 0, 16, 16], ALL_DIRS, tex="tex"), emissive=True)
    light_m = {
        "parent": "minecraft:block/block",
        "textures": {"tex": rid("block/lab_light_panel"), "particle": rid("block/lab_light_panel")},
        "elements": [light_elem],
    }
    validate_any_model("lab_light_panel", light_m)
    write(ASSET / "models/block/lab_light_panel.json", light_m)
    write(ASSET / "models/item/lab_light_panel.json", {"parent": rid("block/lab_light_panel")})
    write(ASSET / "blockstates/lab_light_panel.json", {"variants": {"": {"model": rid("block/lab_light_panel")}}})
    write(DATA / "loot_table/blocks/lab_light_panel.json", loot([("lab_light_panel", 1)]))

    # 2. Electric Fence Post, Electric Fence, Reinforced Glass Pane
    post_img, post_m = build_electric_fence_post()
    validate_any_model("electric_fence_post", post_m)
    save_tex(post_img, "electric_fence_post")
    write(ASSET / "models/block/electric_fence_post.json", post_m)
    write(ASSET / "models/item/electric_fence_post.json", {"parent": rid("block/electric_fence_post")})
    write(ASSET / "blockstates/electric_fence_post.json", {"variants": {"": {"model": rid("block/electric_fence_post")}}})
    write(DATA / "loot_table/blocks/electric_fence_post.json", loot([("electric_fence_post", 1)]))

    f_img, f_post, f_side, f_bs, f_icon = build_electric_fence()
    validate_any_model("electric_fence_post_part", f_post)
    validate_any_model("electric_fence_side", f_side)
    save_tex(f_img, "electric_fence")
    save_item_tex(f_icon, "electric_fence")
    write(ASSET / "models/block/electric_fence_post_part.json", f_post)
    write(ASSET / "models/block/electric_fence_side.json", f_side)
    write(ASSET / "models/item/electric_fence.json", {"parent": "minecraft:item/generated", "textures": {"layer0": rid("item/electric_fence")}})
    write(ASSET / "blockstates/electric_fence.json", f_bs)
    write(DATA / "loot_table/blocks/electric_fence.json", loot([("electric_fence", 1)]))

    p_img, p_post, p_side, p_bs, p_icon = build_reinforced_glass_pane()
    validate_any_model("reinforced_glass_pane_post", p_post)
    validate_any_model("reinforced_glass_pane_side", p_side)
    save_tex(p_img, "reinforced_glass_pane")
    save_item_tex(p_icon, "reinforced_glass_pane")
    write(ASSET / "models/block/reinforced_glass_pane_post.json", p_post)
    write(ASSET / "models/block/reinforced_glass_pane_side.json", p_side)
    write(ASSET / "models/item/reinforced_glass_pane.json", {"parent": "minecraft:item/generated", "textures": {"layer0": rid("item/reinforced_glass_pane")}})
    write(ASSET / "blockstates/reinforced_glass_pane.json", p_bs)
    write(DATA / "loot_table/blocks/reinforced_glass_pane.json", loot([("reinforced_glass_pane", 1)]))

    # 3. 4 Modern Doors
    from inventory_pixels import ART
    doors_preview = {}
    for dname, builder, is_slide in (
        ("auto_sliding_door", build_auto_sliding_door, True),
        ("modern_glass_door", build_modern_glass_door, False),
        ("containment_blast_door", build_containment_blast_door, True),
        ("quarantine_lab_door", build_quarantine_lab_door, False),
    ):
        atlas_img, dmodels, dicon = builder()
        save_tex(atlas_img, dname)
        save_item_tex(ART[dname], dname)
        for mkey, mobj in dmodels.items():
            validate_any_model(mkey, mobj)
            write(ASSET / f"models/block/{mkey}.json", mobj)
        write(ASSET / f"models/item/{dname}.json", {"parent": "minecraft:item/generated", "textures": {"layer0": rid(f"item/{dname}")}})
        if is_slide:
            sliding_blockstate(dname)
        else:
            swinging_blockstate(dname)
        door_loot(dname)
        doors_preview[dname] = dmodels

    # 4. 14 Shaped Survival Crafting Recipes (6..9 non-empty ingredients)
    shaped_out("electric_fence_post", [" I ", "RCR", "IRI"], {"I": "minecraft:iron_ingot", "R": "minecraft:redstone", "C": "minecraft:copper_ingot"}, count=4)
    shaped_out("electric_fence", ["IRI", "CIC", "IRI"], {"I": "minecraft:iron_bars", "R": "minecraft:redstone", "C": "minecraft:copper_ingot"}, count=8)
    shaped_out("reinforced_observation_glass", ["IGI", "GQG", "IGI"], {"I": "minecraft:iron_ingot", "G": "minecraft:glass", "Q": "minecraft:quartz"}, count=8)
    shaped_out("reinforced_glass_pane", ["   ", "RGR", "RGR"], {"R": "reinforced_observation_glass", "G": "minecraft:iron_ingot"}, count=16)
    shaped_out("containment_concrete", ["SCS", "CIC", "SCS"], {"S": "minecraft:stone", "C": "minecraft:smooth_stone", "I": "minecraft:iron_ingot"}, count=8)
    shaped_out("hazard_warning_block", ["YBY", "BCB", "YBY"], {"Y": "minecraft:yellow_dye", "B": "minecraft:black_dye", "C": "containment_concrete"}, count=8)
    shaped_out("lab_wall_panel", ["QWQ", "QIQ", "QWQ"], {"Q": "minecraft:quartz_block", "W": "minecraft:white_concrete", "I": "minecraft:iron_ingot"}, count=8)
    shaped_out("lab_floor_tile", ["CWC", "QIQ", "CWC"], {"C": "minecraft:light_gray_concrete", "W": "minecraft:white_concrete", "Q": "minecraft:quartz", "I": "minecraft:iron_ingot"}, count=8)
    shaped_out("lab_light_panel", ["IGI", "GLG", "IRI"], {"I": "minecraft:iron_ingot", "G": "minecraft:glass", "L": "minecraft:glowstone", "R": "minecraft:redstone"}, count=4)
    shaped_out("steel_catwalk_grate", ["IBI", "B B", "IBI"], {"I": "minecraft:iron_ingot", "B": "minecraft:iron_bars"}, count=8)
    shaped_out("auto_sliding_door", ["IRI", "GCG", "ILI"], {"I": "minecraft:iron_ingot", "R": "minecraft:redstone", "G": "reinforced_observation_glass", "C": "minecraft:copper_ingot", "L": "lab_light_panel"}, count=2)
    shaped_out("modern_glass_door", ["I G", "IQG", "I G"], {"I": "minecraft:iron_ingot", "G": "minecraft:glass_pane", "Q": "minecraft:quartz"}, count=2)
    shaped_out("containment_blast_door", ["BIB", "IRI", "HYH"], {"B": "minecraft:iron_block", "I": "minecraft:iron_ingot", "R": "containment_concrete", "H": "hazard_warning_block", "Y": "minecraft:redstone_block"}, count=1)
    shaped_out("quarantine_lab_door", ["LGL", "LIL", "LCL"], {"L": "lab_wall_panel", "G": "reinforced_observation_glass", "I": "minecraft:iron_ingot", "C": "minecraft:copper_ingot"}, count=2)

    # 5. Block tags (walls for fence post attachment + doors + pickaxe)
    write(OUT / "data/minecraft/tags/block/walls.json", {"replace": False, "values": [rid("electric_fence_post")]})
    write(
        OUT / "data/minecraft/tags/block/doors.json",
        {"replace": False, "values": [rid(d) for d in ("auto_sliding_door", "modern_glass_door", "containment_blast_door", "quarantine_lab_door")]},
    )
    write(
        OUT / "data/minecraft/tags/block/mineable/pickaxe.json",
        {
            "replace": False,
            "values": [
                rid(k)
                for k, v in CONFIG["blocks"].items()
                if v["kind"]
                in (
                    "ore",
                    "machine",
                    "chamber",
                    "device",
                    "rock",
                    "fence_post",
                    "electric_fence",
                    "reinforced_glass",
                    "reinforced_pane",
                    "building",
                    "light",
                    "grate",
                    "auto_door",
                    "modern_door",
                    "blast_door",
                    "lab_door",
                )
            ],
        },
    )

    print("Generated 14 modern building & door blocks: textures, 3D composite/multipart models, 32-variant door blockstates, recipes, loot tables & tags.")
    if preview_path:
        write_modern_preview(
            {
                "post_model": post_m,
                "fence_side": f_side,
                "pane_post": p_post,
                "pane_side": p_side,
                "doors": doors_preview,
            },
            preview_path,
        )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--preview", help="Optional preview output path for the modern blocks & doors showcase.")
    args = parser.parse_args()
    generate(args.preview)
