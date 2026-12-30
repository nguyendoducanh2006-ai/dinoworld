"""Generate Blockbench-grade 3D block/item models, .bbmodel sources, 16x16 pixel-art icons, 64x32 armor sheets, blockstates, and visual showcase preview for the DinoWorld Exploration Expansion."""
import argparse
import base64
from io import BytesIO
import json
import math
from pathlib import Path
import sys
import uuid
import numpy as np
from PIL import Image, ImageDraw, ImageFont

TOOLS_DIR = Path(__file__).resolve().parent
if str(TOOLS_DIR) not in sys.path:
    sys.path.insert(0, str(TOOLS_DIR))

from generate_expansion import ASSET, ROOT, rid, write
from generate_gear_art import _rgba, grid
from generate_lab_art import (
    TileAtlas,
    _model_quads,
    all_faces,
    elem,
    face_def,
    hex_rgba,
    render_mc_block_model,
    save_tex,
    validate_model_json,
)

BB_DIR = ROOT / "models/exploration"

EXPLORATION_BLOCKS = (
    "wild_dino_nest",
    "ancient_trap_plate",
    "tyrant_skull_trophy",
    "mammoth_tusk_trophy",
    "fossil_display_pedestal",
    "paleontologist_desk",
)

EXPLORATION_ITEMS = (
    "paleo_binoculars",
    "dino_cryo_pod",
    "dino_tracker_collar",
    "archaeology_brush",
    "fossil_pickaxe",
    "dino_hide_helmet",
    "dino_hide_chestplate",
    "dino_hide_leggings",
    "dino_hide_boots",
    "mammoth_fur_helmet",
    "mammoth_fur_chestplate",
    "mammoth_fur_leggings",
    "mammoth_fur_boots",
)


def _uuid(seed_str: str) -> str:
    return str(uuid.uuid5(uuid.NAMESPACE_DNS, f"dinoworld.exploration.{seed_str}"))


def _png_data_uri(im: Image.Image) -> str:
    buf = BytesIO()
    im.save(buf, format="PNG")
    return "data:image/png;base64," + base64.b64encode(buf.getvalue()).decode("ascii")


def save_bbmodel(
    name: str,
    model_json: dict,
    tex_img: Image.Image,
    tex_name: str,
    folder: str = "block",
    groups_map: list[tuple[str, list[int], list[float]]] | None = None,
    output_dir: Path | None = None,
):
    """Export an editable Blockbench 5.0 java_block model; default destination is models/exploration/."""
    elements = []
    elem_uuids = []
    for idx, el in enumerate(model_json["elements"]):
        eu = _uuid(f"{name}.el.{idx}")
        elem_uuids.append(eu)
        faces = {}
        for d, fdata in el["faces"].items():
            face_obj = {"uv": fdata["uv"], "texture": 0}
            if "rotation" in fdata:
                face_obj["rotation"] = fdata["rotation"]
            faces[d] = face_obj
        bb_el = {
            "name": f"{name}_part_{idx}",
            "box_uv": False,
            "render_order": "default",
            "rescale": False,
            "locked": False,
            "shade_direction_override": "",
            "light_emission": 15 if el.get("shade") is False else 0,
            "export": True,
            "scope": 0,
            "allow_mirror_modeling": True,
            "from": el["from"],
            "to": el["to"],
            "autouv": 0,
            "color": idx % 10,
            "origin": [0, 0, 0],
            "faces": faces,
            "type": "cube",
            "uuid": eu,
        }
        if "rotation" in el:
            r = el["rotation"]
            ax = r["axis"]
            ang = float(r["angle"])
            bb_el["origin"] = r["origin"]
            bb_el["rotation"] = [
                ang if ax == "x" else 0,
                ang if ax == "y" else 0,
                ang if ax == "z" else 0,
            ]
            if r.get("rescale"):
                bb_el["rescale"] = True
        elements.append(bb_el)

    if not groups_map:
        groups_map = [(name, list(range(len(elements))), [8, 8, 8])]

    groups = []
    outliner = []
    for gname, idxs, origin in groups_map:
        gu = _uuid(f"{name}.grp.{gname}")
        groups.append({
            "name": gname,
            "uuid": gu,
            "export": True,
            "locked": False,
            "scope": 0,
            "selected": False,
            "visibility": True,
            "origin": origin,
            "rotation": [0, 0, 0],
            "color": 0,
            "children": [],
            "reset": False,
            "shade": True,
            "mirror_uv": False,
            "autouv": 0,
            "isOpen": True,
            "primary_selected": False,
        })
        outliner.append({
            "uuid": gu,
            "isOpen": True,
            "children": [elem_uuids[i] for i in idxs if 0 <= i < len(elem_uuids)],
        })

    w, h = tex_img.size
    bb = {
        "meta": {"format_version": "5.0", "model_format": "java_block", "box_uv": False},
        "name": name,
        "parent": model_json.get("parent", ""),
        "java_block_version": "26.3",
        "ambientocclusion": True,
        "front_gui_light": False,
        "visible_box": [1, 1, 0],
        "resolution": {"width": 16, "height": 16},
        "elements": elements,
        "groups": groups,
        "outliner": outliner,
        "textures": [{
            "name": tex_name,
            "path": "",
            "folder": folder,
            "namespace": "dinoworld",
            "id": "0",
            "group": "",
            "scope": 0,
            "width": w,
            "height": h,
            "uv_width": 16,
            "uv_height": 16,
            "particle": True,
            "use_as_default": True,
            "layers_enabled": False,
            "sync_to_project": "",
            "file_format": "png",
            "render_mode": "default",
            "render_sides": "auto",
            "wrap_mode": "limited",
            "pbr_channel": "color",
            "fps": 7,
            "force_translucent": False,
            "frame_time": 1,
            "frame_order_type": "loop",
            "frame_order": "",
            "frame_interpolate": False,
            "visible": True,
            "internal": True,
            "saved": False,
            "uuid": _uuid(f"{name}.tex.0"),
            "source": _png_data_uri(tex_img),
        }],
    }
    if "display" in model_json:
        bb["display"] = model_json["display"]

    destination = output_dir or BB_DIR
    destination.mkdir(parents=True, exist_ok=True)
    (destination / f"{name}.bbmodel").write_text(json.dumps(bb, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def _gelem(frm, to, faces, rot=None, emissive=False):
    return elem(frm, to, faces, rot=rot, emissive=emissive)


# ==============================================================================
# 1. WILD DINO NEST (woven sticks/leaves/twigs ring + 3 speckled prehistoric eggs)
# ==============================================================================

def _draw_speckled_egg_tile(a: TileAtlas, tx: int, ty: int, base: str, hi: str, lo: str, spot: str, edge: str):
    a.bevel_panel(tx, ty, hex_rgba(base), hex_rgba(hi), hex_rgba(lo), hex_rgba(edge))
    for sx, sy in ((3, 4), (10, 3), (6, 8), (12, 9), (4, 12), (9, 13), (7, 5)):
        a.point(tx, ty, sx, sy, hex_rgba(spot))
        if sx + 1 < 15:
            a.point(tx, ty, sx + 1, sy, hex_rgba(spot))


def build_wild_dino_nest():
    """Woven stick/leaf ring nest with 3 sculpted speckled eggs (plus harvested empty variant)."""
    a = TileAtlas()
    BARK = hex_rgba("#593a20")
    BARK_HI = hex_rgba("#7d5634")
    BARK_LO = hex_rgba("#382210")
    EDGE = hex_rgba("#211207")
    STRAW = hex_rgba("#a88642")
    STRAW_HI = hex_rgba("#ccb066")
    STRAW_LO = hex_rgba("#735622")
    MOSS = hex_rgba("#466e32")
    MOSS_HI = hex_rgba("#6da148")
    MOSS_LO = hex_rgba("#28451c")
    LEAF = hex_rgba("#3a7a33")
    LEAF_HI = hex_rgba("#5ca84c")

    # (0,0) Woven twigs & bark rim
    a.bevel_panel(0, 0, BARK, BARK_HI, BARK_LO, EDGE)
    for y in range(2, 15, 3):
        a.line(0, 0, [(1, y), (14, y + 1)], STRAW_LO)
        a.line(0, 0, [(1, y + 1), (14, y)], BARK_HI)
    for x in range(3, 14, 4):
        a.line(0, 0, [(x, 1), (x + 1, 14)], BARK_LO)

    # (1,0) Soft mossy straw nest interior
    a.bevel_panel(1, 0, STRAW, STRAW_HI, STRAW_LO, BARK_LO)
    for px, py in ((3, 3), (6, 5), (11, 4), (4, 10), (9, 11), (12, 8), (7, 8)):
        a.rect(1, 0, px, py, px + 1, py + 1, fill=MOSS_HI if px % 2 == 0 else MOSS)
    a.line(1, 0, [(2, 13), (13, 2)], STRAW_HI)

    # (2,0) Cutout fern leaves mat
    a.fill(2, 0, (0, 0, 0, 0))
    a.rect(2, 0, 2, 2, 13, 13, fill=MOSS_LO, outline=EDGE)
    a.line(2, 0, [(2, 8), (13, 8)], LEAF_HI)
    for i in range(3, 13, 2):
        a.line(2, 0, [(i, 8), (i - 1, 3 if i % 4 == 3 else 12)], LEAF)
        a.point(2, 0, i, 4 if i % 4 == 3 else 11, LEAF_HI)

    # (3,0) Twig stick ends
    a.bevel_panel(3, 0, BARK_HI, STRAW_HI, BARK, EDGE)
    a.rect(3, 0, 4, 4, 11, 11, fill=STRAW, outline=BARK_LO)

    # (0,1) Cream speckled theropod egg
    _draw_speckled_egg_tile(a, 0, 1, "#e8dec3", "#fff8e8", "#c2b28e", "#6b4c2e", "#4a3824")
    # (1,1) Olive-emerald herbivore egg
    _draw_speckled_egg_tile(a, 1, 1, "#82a86b", "#b0d48f", "#567844", "#2e4d29", "#1d301a")
    # (2,1) Warm amber-terracotta egg
    _draw_speckled_egg_tile(a, 2, 1, "#d9884c", "#f5b57d", "#a65c29", "#5c2710", "#381507")
    # (3,1) Broken eggshell chips (for harvested empty nest)
    a.fill(3, 1, STRAW_LO)
    a.rect(3, 1, 2, 3, 6, 6, fill=hex_rgba("#f0e6cc"), outline=BARK_LO)
    a.rect(3, 1, 9, 8, 13, 12, fill=hex_rgba("#b0d48f"), outline=BARK_LO)
    a.rect(3, 1, 4, 10, 7, 13, fill=hex_rgba("#e8dec3"), outline=BARK_LO)

    base_elems = []
    # Leafy under-pad
    base_elems.append(_gelem([0.5, 0.0, 0.5], [15.5, 0.7, 15.5], all_faces(a.uv(2, 0))))
    # Lower woven basin floor
    base_elems.append(_gelem([2.0, 0.4, 2.0], [14.0, 2.2, 14.0], {
        "north": face_def("tex", a.uv(0, 0)),
        "south": face_def("tex", a.uv(0, 0)),
        "east": face_def("tex", a.uv(0, 0)),
        "west": face_def("tex", a.uv(0, 0)),
        "up": face_def("tex", a.uv(1, 0)),
        "down": face_def("tex", a.uv(0, 0)),
    }))
    # 4 cardinal outer woven ring walls + 4 angled 45-deg twig corner walls
    ring_walls = [
        ([3.0, 1.2, 0.8], [13.0, 4.4, 3.2], None),
        ([3.0, 1.2, 12.8], [13.0, 4.4, 15.2], None),
        ([0.8, 1.2, 3.0], [3.2, 4.4, 13.0], None),
        ([12.8, 1.2, 3.0], [15.2, 4.4, 13.0], None),
        ([1.6, 1.4, 1.6], [4.6, 4.6, 4.2], {"origin": [3.1, 3.0, 2.9], "axis": "y", "angle": 45}),
        ([11.4, 1.4, 1.6], [14.4, 4.6, 4.2], {"origin": [12.9, 3.0, 2.9], "axis": "y", "angle": -45}),
        ([1.6, 1.4, 11.8], [4.6, 4.6, 14.4], {"origin": [3.1, 3.0, 13.1], "axis": "y", "angle": -45}),
        ([11.4, 1.4, 11.8], [14.4, 4.6, 14.4], {"origin": [12.9, 3.0, 13.1], "axis": "y", "angle": 45}),
    ]
    for frm, to, rot in ring_walls:
        base_elems.append(_gelem(frm, to, all_faces(a.uv(0, 0)), rot=rot))

    # Protruding woven twigs & fern fronds around the rim
    twigs = [
        ([0.3, 3.8, 4.5], [2.4, 4.6, 10.5], {"origin": [1.8, 4.2, 7.5], "axis": "z", "angle": 22.5}),
        ([13.6, 3.8, 5.2], [15.7, 4.6, 11.4], {"origin": [14.2, 4.2, 8.3], "axis": "z", "angle": -22.5}),
        ([4.8, 3.8, 0.3], [10.8, 4.6, 2.4], {"origin": [7.8, 4.2, 1.8], "axis": "x", "angle": -22.5}),
        ([5.2, 3.8, 13.6], [11.2, 4.6, 15.7], {"origin": [8.2, 4.2, 14.2], "axis": "x", "angle": 22.5}),
    ]
    for frm, to, rot in twigs:
        base_elems.append(_gelem(frm, to, all_faces(a.uv(3, 0)), rot=rot))

    # Fern leaf tufts tucked under rim
    for fx, fz, ang in ((1.0, 2.5, 22.5), (12.0, 1.2, -22.5), (1.4, 11.6, -22.5), (11.8, 12.2, 22.5)):
        base_elems.append(_gelem([fx, 0.9, fz], [fx + 3.0, 1.3, fz + 2.6], all_faces(a.uv(2, 0)),
                                 rot={"origin": [fx + 1.5, 1.1, fz + 1.3], "axis": "y", "angle": ang}))

    # Full nest: add 3 sculpted multi-tier eggs (cream, olive, amber)
    egg_elems = []
    egg_specs = [
        (5.6, 6.2, (0, 1), {"origin": [5.6, 2.4, 6.2], "axis": "z", "angle": 22.5}, 1.0),
        (10.2, 6.5, (1, 1), {"origin": [10.2, 2.4, 6.5], "axis": "z", "angle": -22.5}, 0.92),
        (8.0, 10.1, (2, 1), {"origin": [8.0, 2.4, 10.1], "axis": "x", "angle": 22.5}, 1.05),
    ]
    for cx, cz, (tx, ty), rot, sc in egg_specs:
        uv = a.uv(tx, ty)
        # Base belly, mid torso, crown tip
        egg_elems.append(_gelem([cx - 1.5 * sc, 1.9, cz - 1.5 * sc], [cx + 1.5 * sc, 4.4 * sc + 0.6, cz + 1.5 * sc], all_faces(uv), rot=rot))
        egg_elems.append(_gelem([cx - 1.15 * sc, 4.0 * sc + 0.4, cz - 1.15 * sc], [cx + 1.15 * sc, 5.6 * sc + 0.6, cz + 1.15 * sc], all_faces(uv), rot=rot))
        egg_elems.append(_gelem([cx - 0.7 * sc, 5.3 * sc + 0.5, cz - 0.7 * sc], [cx + 0.7 * sc, 6.3 * sc + 0.7, cz + 0.7 * sc], all_faces(uv), rot=rot))

    # Empty harvested nest: broken shell scatter inside
    empty_elems = list(base_elems) + [
        _gelem([5.2, 2.1, 6.0], [7.8, 2.7, 8.4], all_faces(a.uv(3, 1))),
        _gelem([8.8, 2.1, 7.6], [11.0, 2.6, 9.8], all_faces(a.uv(3, 1)), rot={"origin": [9.9, 2.3, 8.7], "axis": "y", "angle": 22.5}),
    ]

    full_elems = list(base_elems) + egg_elems
    model_full = {
        "parent": "minecraft:block/block",
        "render_type": "minecraft:cutout",
        "textures": {"tex": rid("block/wild_dino_nest"), "particle": rid("block/wild_dino_nest")},
        "elements": full_elems,
    }
    model_empty = {
        "parent": "minecraft:block/block",
        "render_type": "minecraft:cutout",
        "textures": {"tex": rid("block/wild_dino_nest"), "particle": rid("block/wild_dino_nest")},
        "elements": empty_elems,
    }
    n_base = len(base_elems)
    groups = [
        ("woven_nest", list(range(n_base)), [8, 2.5, 8]),
        ("prehistoric_eggs", list(range(n_base, len(full_elems))), [8, 4.5, 8]),
    ]
    return a.img, model_full, model_empty, groups


# ==============================================================================
# 2. ANCIENT TRAP PLATE (mossy carved slab, recessed dart slits, amber rune inlays)
# ==============================================================================

def build_ancient_trap_plate():
    """Carved mossy dark stone pressure slab with recessed dart slits & glowing amber rune inlays."""
    a = TileAtlas()
    STONE = hex_rgba("#383c42")
    STONE_HI = hex_rgba("#5a6069")
    STONE_LO = hex_rgba("#222529")
    EDGE = hex_rgba("#121417")
    MOSS = hex_rgba("#3e6b38")
    MOSS_HI = hex_rgba("#629650")
    BRONZE = hex_rgba("#a87832")
    BRONZE_HI = hex_rgba("#dbad56")
    BRONZE_LO = hex_rgba("#664416")
    AMBER = hex_rgba("#f59e1d")
    AMBER_HI = hex_rgba("#ffe478")
    DARK_SLIT = hex_rgba("#0d0f12")

    # (0,0) Dark carved temple stone frame
    a.bevel_panel(0, 0, STONE, STONE_HI, STONE_LO, EDGE)
    a.rect(0, 0, 3, 3, 12, 12, outline=STONE_LO)
    a.point(0, 0, 2, 2, MOSS_HI)
    a.point(0, 0, 13, 12, MOSS)

    # (1,0) Mossy weathered corner stone
    a.bevel_panel(1, 0, STONE, STONE_HI, STONE_LO, EDGE)
    a.rect(1, 0, 1, 1, 7, 6, fill=MOSS)
    a.rect(1, 0, 2, 2, 5, 4, fill=MOSS_HI)
    a.rect(1, 0, 9, 10, 14, 14, fill=MOSS)

    # (2,0) Recessed dart slit grille
    a.bevel_panel(2, 0, STONE_LO, BRONZE_LO, DARK_SLIT, EDGE)
    for x in (3, 7, 11):
        a.rect(2, 0, x, 3, x + 1, 12, fill=DARK_SLIT)
        a.point(2, 0, x, 2, BRONZE)

    # (3,0) Engraved bronze border strip
    a.bevel_panel(3, 0, BRONZE, BRONZE_HI, BRONZE_LO, EDGE)
    a.line(3, 0, [(2, 7), (13, 7)], BRONZE_LO)

    # (0,1) Central pressure pad w/ glowing amber prehistoric rune sigil (emissive!)
    a.bevel_panel(0, 1, STONE_LO, STONE, DARK_SLIT, EDGE)
    a.rect(0, 1, 2, 2, 13, 13, outline=BRONZE_LO)
    a.line(0, 1, [(4, 4), (11, 4), (11, 11), (4, 11), (4, 4)], AMBER)
    a.line(0, 1, [(6, 6), (9, 6), (6, 9), (9, 9)], AMBER_HI)
    a.point(0, 1, 7, 7, AMBER_HI)
    a.point(0, 1, 8, 8, AMBER_HI)

    # (1,1) Corner amber rune stud (emissive)
    a.fill(1, 1, BRONZE_LO)
    a.rect(1, 1, 2, 2, 13, 13, fill=AMBER, outline=BRONZE_HI)
    a.rect(1, 1, 5, 5, 10, 10, fill=AMBER_HI)

    e = []
    # Main sunken outer plinth
    e.append(_gelem([0.5, 0.0, 0.5], [15.5, 1.2, 15.5], all_faces(a.uv(0, 0))))
    # 4 mossy corner buttresses
    for cx, cz in ((0.5, 0.5), (12.5, 0.5), (0.5, 12.5), (12.5, 12.5)):
        e.append(_gelem([cx, 1.2, cz], [cx + 3.0, 2.0, cz + 3.0], all_faces(a.uv(1, 0))))
        e.append(_gelem([cx + 0.7, 2.0, cz + 0.7], [cx + 2.3, 2.3, cz + 2.3], all_faces(a.uv(1, 1)), emissive=True))
    # 4 recessed dart-slit channels along the 4 edges
    e.append(_gelem([3.6, 1.1, 1.0], [12.4, 1.8, 3.0], all_faces(a.uv(2, 0))))
    e.append(_gelem([3.6, 1.1, 13.0], [12.4, 1.8, 15.0], all_faces(a.uv(2, 0))))
    e.append(_gelem([1.0, 1.1, 3.6], [3.0, 1.8, 12.4], all_faces(a.uv(2, 0))))
    e.append(_gelem([13.0, 1.1, 3.6], [15.0, 1.8, 12.4], all_faces(a.uv(2, 0))))
    # Bronze trim collar around center trigger pad
    e.append(_gelem([3.2, 1.2, 3.2], [12.8, 1.9, 12.8], all_faces(a.uv(3, 0))))
    # Raised central pressure plate w/ glowing amber rune sigil
    e.append(_gelem([4.0, 1.7, 4.0], [12.0, 2.45, 12.0], {
        "north": face_def("tex", a.uv(3, 0)),
        "south": face_def("tex", a.uv(3, 0)),
        "east": face_def("tex", a.uv(3, 0)),
        "west": face_def("tex", a.uv(3, 0)),
        "up": face_def("tex", a.uv(0, 1)),
        "down": face_def("tex", a.uv(0, 0)),
    }, emissive=True))

    model = {
        "parent": "minecraft:block/block",
        "render_type": "minecraft:cutout",
        "textures": {"tex": rid("block/ancient_trap_plate"), "particle": rid("block/ancient_trap_plate")},
        "elements": e,
    }
    groups = [
        ("stone_base_and_slits", list(range(0, 14)), [8, 1, 8]),
        ("pressure_trigger", [14], [8, 2, 8]),
    ]
    return a.img, model, groups


# ==============================================================================
# 3. TYRANT SKULL TROPHY (multi-cube T-Rex skull & jaw on stone/gold plaque pedestal)
# ==============================================================================

def build_tyrant_skull_trophy():
    """Detailed multi-cube T-Rex skull & jawbone mounted on dark obsidian/gold plaque pedestal."""
    a = TileAtlas()
    OBS = hex_rgba("#1e1b26")
    OBS_HI = hex_rgba("#383247")
    OBS_LO = hex_rgba("#100e14")
    EDGE = hex_rgba("#09080c")
    GOLD = hex_rgba("#d9a12b")
    GOLD_HI = hex_rgba("#ffe070")
    GOLD_LO = hex_rgba("#8a5d10")
    BONE = hex_rgba("#d9ccb0")
    BONE_HI = hex_rgba("#f2ead5")
    BONE_LO = hex_rgba("#a19070")
    BONE_EDGE = hex_rgba("#594d38")
    TOOTH = hex_rgba("#faf5e6")
    TOOTH_LO = hex_rgba("#cfc2a5")
    SOCKET = hex_rgba("#171210")

    # (0,0) Dark obsidian pedestal stone
    a.bevel_panel(0, 0, OBS, OBS_HI, OBS_LO, EDGE)
    a.point(0, 0, 4, 5, OBS_HI)
    a.point(0, 0, 11, 10, OBS_LO)
    # (1,0) Gilded gold plaque frame
    a.bevel_panel(1, 0, GOLD, GOLD_HI, GOLD_LO, BONE_EDGE)
    a.rivets(1, 0, GOLD_LO)
    # (2,0) Engraved brass museum nameplate
    a.bevel_panel(2, 0, GOLD_LO, GOLD, BONE_EDGE, EDGE)
    a.line(2, 0, [(3, 6), (12, 6)], GOLD_HI)
    a.line(2, 0, [(4, 9), (11, 9)], GOLD_HI)
    # (3,0) Fossilized ivory skull bone w/ cracks
    a.bevel_panel(3, 0, BONE, BONE_HI, BONE_LO, BONE_EDGE)
    a.line(3, 0, [(4, 2), (6, 6), (5, 10)], BONE_EDGE)
    a.line(3, 0, [(11, 4), (9, 8)], BONE_LO)
    # (0,1) Dark eye socket / nasal cavity
    a.bevel_panel(0, 1, SOCKET, BONE_LO, EDGE, BONE_EDGE)
    # (1,1) Sharp ivory fang teeth
    a.bevel_panel(1, 1, TOOTH, hex_rgba("#ffffff"), TOOTH_LO, BONE_EDGE)
    # (2,1) Brow crest / ridge bone
    a.bevel_panel(2, 1, BONE_LO, BONE_HI, BONE_EDGE, EDGE)

    e = []
    # 1. Stepped obsidian & gold museum pedestal base
    e.append(_gelem([1.5, 0.0, 2.0], [14.5, 1.8, 14.5], all_faces(a.uv(0, 0))))
    e.append(_gelem([2.5, 1.8, 3.0], [13.5, 3.0, 13.5], all_faces(a.uv(1, 0))))
    # Front brass nameplate on pedestal
    e.append(_gelem([4.5, 0.5, 1.7], [11.5, 1.7, 2.2], all_faces(a.uv(2, 0))))
    # Upright dark mount pillar + rear plaque shield
    e.append(_gelem([6.5, 3.0, 8.8], [9.5, 8.0, 12.2], all_faces(a.uv(0, 0))))
    e.append(_gelem([3.5, 3.0, 12.2], [12.5, 12.8, 14.2], all_faces(a.uv(1, 0))))
    e.append(_gelem([4.3, 3.8, 11.9], [11.7, 12.0, 12.4], all_faces(a.uv(0, 0))))

    # 2. T-Rex Skull (facing North -Z, pitched slightly up at -22.5 around pivot [8, 8.2, 8.5])
    # Cranium rear box
    e.append(_gelem([4.6, 8.0, 6.2], [11.4, 13.8, 11.2], all_faces(a.uv(3, 0))))
    # Temporal fenestra recessed dark cheek cavities
    e.append(_gelem([4.4, 9.2, 7.6], [5.0, 12.4, 10.4], all_faces(a.uv(0, 1))))
    e.append(_gelem([11.0, 9.2, 7.6], [11.6, 12.4, 10.4], all_faces(a.uv(0, 1))))
    # Flared brow horns / supraorbital ridges
    e.append(_gelem([4.2, 13.0, 5.2], [5.8, 14.5, 8.6], all_faces(a.uv(2, 1)), rot={"origin": [5.0, 13.6, 6.8], "axis": "z", "angle": 22.5}))
    e.append(_gelem([10.2, 13.0, 5.2], [11.8, 14.5, 8.6], all_faces(a.uv(2, 1)), rot={"origin": [11.0, 13.6, 6.8], "axis": "z", "angle": -22.5}))
    # Snout bridge + nasal ridge + flared nostrils
    e.append(_gelem([5.3, 9.0, 1.4], [10.7, 12.8, 6.4], all_faces(a.uv(3, 0))))
    e.append(_gelem([6.2, 12.4, 1.6], [9.8, 13.5, 6.6], all_faces(a.uv(2, 1))))
    e.append(_gelem([5.7, 9.2, 0.8], [10.3, 11.9, 1.8], all_faces(a.uv(3, 0))))
    # Nasal hollows
    e.append(_gelem([5.1, 10.6, 2.0], [5.5, 11.9, 3.6], all_faces(a.uv(0, 1))))
    e.append(_gelem([10.5, 10.6, 2.0], [10.9, 11.9, 3.6], all_faces(a.uv(0, 1))))
    # Upper jaw teeth (3 left + 3 right + 2 front fangs)
    for tz in (1.6, 3.2, 4.8):
        e.append(_gelem([5.4, 7.6, tz], [6.1, 9.1, tz + 0.8], all_faces(a.uv(1, 1))))
        e.append(_gelem([9.9, 7.6, tz], [10.6, 9.1, tz + 0.8], all_faces(a.uv(1, 1))))
    e.append(_gelem([6.8, 7.9, 1.0], [7.5, 9.2, 1.6], all_faces(a.uv(1, 1))))
    e.append(_gelem([8.5, 7.9, 1.0], [9.2, 9.2, 1.6], all_faces(a.uv(1, 1))))

    # 3. Hinged Lower Mandible (angled open +22.5 deg) + lower fangs
    jaw_rot = {"origin": [8.0, 8.0, 9.2], "axis": "x", "angle": 22.5}
    e.append(_gelem([5.5, 6.2, 1.8], [10.5, 8.0, 9.6], all_faces(a.uv(3, 0)), rot=jaw_rot))
    e.append(_gelem([5.8, 5.7, 1.4], [10.2, 6.5, 4.2], all_faces(a.uv(2, 1)), rot=jaw_rot))
    for tz in (2.2, 4.0, 5.8):
        e.append(_gelem([5.7, 7.9, tz], [6.3, 9.0, tz + 0.7], all_faces(a.uv(1, 1)), rot=jaw_rot))
        e.append(_gelem([9.7, 7.9, tz], [10.3, 9.0, tz + 0.7], all_faces(a.uv(1, 1)), rot=jaw_rot))

    model = {
        "parent": "minecraft:block/block",
        "render_type": "minecraft:cutout",
        "textures": {"tex": rid("block/tyrant_skull_trophy"), "particle": rid("block/tyrant_skull_trophy")},
        "elements": e,
    }
    groups = [
        ("plaque_pedestal", list(range(0, 6)), [8, 4, 11]),
        ("upper_cranium_and_fangs", list(range(6, 22)), [8, 10, 6]),
        ("lower_jaw", list(range(22, len(e))), [8, 7.5, 6]),
    ]
    return a.img, model, groups


# ==============================================================================
# 4. MAMMOTH TUSK TROPHY (wool/obsidian mount + curved twin ivory tusks & bronze bands)
# ==============================================================================

def build_mammoth_tusk_trophy():
    """Sculpted woolly mammoth fur & obsidian mount with sweeping curved twin ivory tusks & bronze bands."""
    a = TileAtlas()
    OBS = hex_rgba("#181c26")
    OBS_HI = hex_rgba("#313a4d")
    OBS_LO = hex_rgba("#0d1016")
    EDGE = hex_rgba("#08090d")
    FUR = hex_rgba("#6b4228")
    FUR_HI = hex_rgba("#94603e")
    FUR_LO = hex_rgba("#422514")
    CREAM = hex_rgba("#e8dcc0")
    BRONZE = hex_rgba("#c48a33")
    BRONZE_HI = hex_rgba("#f0be65")
    BRONZE_LO = hex_rgba("#754d14")
    IVORY = hex_rgba("#efe5cc")
    IVORY_HI = hex_rgba("#fffaf0")
    IVORY_LO = hex_rgba("#bfb08f")

    # (0,0) Dark obsidian pedestal stone
    a.bevel_panel(0, 0, OBS, OBS_HI, OBS_LO, EDGE)
    # (1,0) Shaggy mammoth wool pelt
    a.bevel_panel(1, 0, FUR, FUR_HI, FUR_LO, EDGE)
    for x in range(2, 14, 3):
        a.line(1, 0, [(x, 2), (x + 1, 13)], FUR_LO)
        a.line(1, 0, [(x + 1, 3), (x, 12)], FUR_HI)
    a.rect(1, 0, 3, 11, 12, 14, fill=CREAM)
    # (2,0) Ornate bronze collar & medallion
    a.bevel_panel(2, 0, BRONZE, BRONZE_HI, BRONZE_LO, EDGE)
    a.rivets(2, 0, BRONZE_LO)
    a.rect(2, 0, 6, 6, 9, 9, fill=BRONZE_HI)
    # (3,0) Curved ivory tusk w/ subtle growth rings
    a.bevel_panel(3, 0, IVORY, IVORY_HI, IVORY_LO, hex_rgba("#6e6149"))
    for y in (4, 9, 13):
        a.line(3, 0, [(1, y), (14, y)], IVORY_LO)
    # (0,1) Polished ivory tip
    a.bevel_panel(0, 1, IVORY_HI, hex_rgba("#ffffff"), IVORY, hex_rgba("#8a7b5e"))

    e = []
    # Stepped obsidian base & upright trophy plaque
    e.append(_gelem([1.5, 0.0, 2.5], [14.5, 1.8, 14.5], all_faces(a.uv(0, 0))))
    e.append(_gelem([3.0, 1.8, 9.2], [13.0, 13.5, 13.8], all_faces(a.uv(0, 0))))
    e.append(_gelem([4.5, 1.8, 4.0], [11.5, 4.2, 9.5], all_faces(a.uv(2, 0))))
    # Shaggy woolly mammoth brow & crest boss on plaque
    e.append(_gelem([4.2, 4.2, 6.4], [11.8, 11.4, 10.6], all_faces(a.uv(1, 0))))
    e.append(_gelem([5.0, 10.6, 5.6], [11.0, 13.4, 9.8], all_faces(a.uv(1, 0))))
    e.append(_gelem([6.6, 5.2, 5.5], [9.4, 8.0, 6.6], all_faces(a.uv(2, 0))))  # Central bronze shield medallion

    # Twin sweeping curved ivory tusks (Left & Right mirrored around X=8)
    for side in (-1, 1):
        cx = lambda off: 8.0 + side * off
        x_pair = lambda a_off, b_off: (min(cx(a_off), cx(b_off)), max(cx(a_off), cx(b_off)))

        # Segment 1: Bronze socket collar emerging forward-outward
        x0, x1 = x_pair(1.8, 3.8)
        e.append(_gelem([x0, 4.0, 4.0], [x1, 6.2, 6.8], all_faces(a.uv(2, 0)),
                        rot={"origin": [cx(2.8), 5.1, 5.4], "axis": "y", "angle": side * 22.5}))
        # Segment 2: Thick lower ivory curve
        x0, x1 = x_pair(2.4, 4.4)
        e.append(_gelem([x0, 3.8, 1.5], [x1, 5.9, 4.8], all_faces(a.uv(3, 0)),
                        rot={"origin": [cx(3.4), 4.8, 3.1], "axis": "y", "angle": side * 22.5}))
        # Segment 3: Upward sweep + snug bronze reinforcing collar
        x0, x1 = x_pair(3.6, 5.5)
        e.append(_gelem([x0, 4.4, 0.9], [x1, 8.0, 2.9], all_faces(a.uv(3, 0)),
                        rot={"origin": [cx(4.55), 6.2, 1.9], "axis": "x", "angle": 22.5}))
        x0, x1 = x_pair(3.45, 5.65)
        e.append(_gelem([x0, 5.3, 0.85], [x1, 6.2, 3.05], all_faces(a.uv(2, 0)),
                        rot={"origin": [cx(4.55), 5.75, 1.95], "axis": "x", "angle": 22.5}))
        # Segment 4: Upper curving ivory sweep curving back inward
        x0, x1 = x_pair(4.0, 5.6)
        e.append(_gelem([x0, 7.2, 1.3], [x1, 11.4, 3.0], all_faces(a.uv(3, 0)),
                        rot={"origin": [cx(4.8), 9.3, 2.15], "axis": "z", "angle": side * 22.5}))
        # Segment 5: Tapered ivory tips curving gracefully inward
        x0, x1 = x_pair(2.9, 4.3)
        e.append(_gelem([x0, 10.8, 1.8], [x1, 14.3, 3.25], all_faces(a.uv(0, 1)),
                        rot={"origin": [cx(3.6), 12.5, 2.5], "axis": "z", "angle": side * 45.0}))

    model = {
        "parent": "minecraft:block/block",
        "render_type": "minecraft:cutout",
        "textures": {"tex": rid("block/mammoth_tusk_trophy"), "particle": rid("block/mammoth_tusk_trophy")},
        "elements": e,
    }
    groups = [
        ("obsidian_wool_mount", list(range(0, 6)), [8, 6, 10]),
        ("left_ivory_tusk", list(range(6, 12)), [4, 7, 3]),
        ("right_ivory_tusk", list(range(12, 18)), [12, 7, 3]),
    ]
    return a.img, model, groups


# ==============================================================================
# 5. FOSSIL DISPLAY PEDESTAL (stepped stone/amber pedestal + velvet + glass + 0..6 specimens)
# ==============================================================================

def build_fossil_display_pedestal():
    """Ornate stepped museum pedestal with amber trim, crimson velvet cushion, glass vitrine, and 0..6 specimens."""
    a = TileAtlas()
    SLATE = hex_rgba("#2a303a")
    SLATE_HI = hex_rgba("#454d5b")
    SLATE_LO = hex_rgba("#1a1e26")
    EDGE = hex_rgba("#10131a")
    LIME_STONE = hex_rgba("#3d4552")
    LIME_HI = hex_rgba("#596374")
    LIME_LO = hex_rgba("#262c36")
    AMBER_TR = hex_rgba("#b88228")
    AMBER_HI = hex_rgba("#dda944")
    AMBER_LO = hex_rgba("#6e4910")
    VELVET = hex_rgba("#8c1c2b")
    VELVET_HI = hex_rgba("#bd2d40")
    VELVET_LO = hex_rgba("#520c16")
    GOLD = hex_rgba("#e3b23c")

    # (0,0) Museum slate base
    a.bevel_panel(0, 0, SLATE, SLATE_HI, SLATE_LO, EDGE)
    # (1,0) Carved limestone pillar
    a.bevel_panel(1, 0, LIME_STONE, LIME_HI, LIME_LO, EDGE)
    a.line(1, 0, [(4, 2), (4, 13)], LIME_LO)
    a.line(1, 0, [(11, 2), (11, 13)], LIME_LO)
    # (2,0) Amber-gold trim inlay
    a.bevel_panel(2, 0, AMBER_TR, AMBER_HI, AMBER_LO, EDGE)
    a.rivets(2, 0, AMBER_LO)
    # (3,0) Crimson velvet cushion
    a.bevel_panel(3, 0, VELVET, VELVET_HI, VELVET_LO, EDGE)
    for px, py in ((3, 3), (12, 3), (3, 12), (12, 12)):
        a.point(3, 0, px, py, GOLD)
    # (0,1) Translucent museum glass vitrine
    a.glass_tile(0, 1, (165, 228, 250, 72), (210, 245, 255, 195), (245, 255, 255, 175))
    # (1,1) Amber specimen gem (specimen 1)
    a.bevel_panel(1, 1, hex_rgba("#f09418"), hex_rgba("#ffe070"), hex_rgba("#a85607"), hex_rgba("#451d02"))
    a.rect(1, 1, 6, 5, 9, 9, fill=hex_rgba("#381806"))
    # (2,1) Spiral ammonite fossil (specimen 2)
    a.bevel_panel(2, 1, hex_rgba("#b8aa8d"), hex_rgba("#e0d4b8"), hex_rgba("#7d7057"), EDGE)
    a.rect(2, 1, 4, 4, 11, 11, outline=hex_rgba("#594d38"))
    a.rect(2, 1, 6, 6, 9, 9, outline=hex_rgba("#594d38"))
    # (3,1) Glowing cyan rune stone (specimen 3)
    a.bevel_panel(3, 1, hex_rgba("#3a4048"), hex_rgba("#5a626e"), SLATE_LO, EDGE)
    a.line(3, 1, [(4, 4), (11, 4), (4, 11), (11, 11)], hex_rgba("#48f2d0"))
    # (0,2) Glacial cryo crystal (specimen 4)
    a.bevel_panel(0, 2, hex_rgba("#24b8e8"), hex_rgba("#a6f6ff"), hex_rgba("#126d99"), EDGE)
    # (1,2) Fern plant fossil slate (specimen 5)
    a.bevel_panel(1, 2, hex_rgba("#5e584e"), hex_rgba("#827a6c"), hex_rgba("#38342e"), EDGE)
    a.line(1, 2, [(8, 2), (8, 13)], hex_rgba("#3fa852"))
    for fy in (4, 7, 10):
        a.line(1, 2, [(4, fy), (12, fy)], hex_rgba("#5cd66d"))
    # (2,2) Ivory tyrant claw / fang (specimen 6)
    a.bevel_panel(2, 2, hex_rgba("#efe5cc"), hex_rgba("#fffaf0"), hex_rgba("#b0a07d"), EDGE)

    base_elems = [
        # Stepped stone plinth
        _gelem([1.5, 0.0, 1.5], [14.5, 1.6, 14.5], all_faces(a.uv(0, 0))),
        _gelem([2.6, 1.6, 2.6], [13.4, 2.8, 13.4], all_faces(a.uv(2, 0))),
        # Fluted central column + amber corner trim strips
        _gelem([4.0, 2.8, 4.0], [12.0, 8.2, 12.0], all_faces(a.uv(1, 0))),
        _gelem([3.7, 2.8, 3.7], [4.7, 8.2, 4.7], all_faces(a.uv(2, 0))),
        _gelem([11.3, 2.8, 3.7], [12.3, 8.2, 4.7], all_faces(a.uv(2, 0))),
        _gelem([3.7, 2.8, 11.3], [4.7, 8.2, 12.3], all_faces(a.uv(2, 0))),
        _gelem([11.3, 2.8, 11.3], [12.3, 8.2, 12.3], all_faces(a.uv(2, 0))),
        # Upper stepped capital + brass bezel
        _gelem([2.4, 8.2, 2.4], [13.6, 9.6, 13.6], all_faces(a.uv(0, 0))),
        _gelem([2.0, 9.6, 2.0], [14.0, 10.3, 14.0], all_faces(a.uv(2, 0))),
        # Crimson velvet display cushion
        _gelem([3.2, 10.3, 3.2], [12.8, 11.2, 12.8], all_faces(a.uv(3, 0))),
        # Glass vitrine corner posts + open brass top frame + translucent glass vitrine box
        _gelem([2.6, 10.3, 2.6], [3.2, 15.6, 3.2], all_faces(a.uv(2, 0))),
        _gelem([12.8, 10.3, 2.6], [13.4, 15.6, 3.2], all_faces(a.uv(2, 0))),
        _gelem([2.6, 10.3, 12.8], [3.2, 15.6, 13.4], all_faces(a.uv(2, 0))),
        _gelem([12.8, 10.3, 12.8], [13.4, 15.6, 13.4], all_faces(a.uv(2, 0))),
        _gelem([2.5, 15.4, 2.5], [13.5, 16.0, 3.3], all_faces(a.uv(2, 0))),
        _gelem([2.5, 15.4, 12.7], [13.5, 16.0, 13.5], all_faces(a.uv(2, 0))),
        _gelem([2.5, 15.4, 3.3], [3.3, 16.0, 12.7], all_faces(a.uv(2, 0))),
        _gelem([12.7, 15.4, 3.3], [13.5, 16.0, 12.7], all_faces(a.uv(2, 0))),
        _gelem([2.9, 10.4, 2.9], [13.1, 15.6, 13.1], all_faces(a.uv(0, 1))),
    ]

    specimen_extras = {
        0: [],
        # 1: Faceted Amber Gemstone on mini brass prongs
        1: [
            _gelem([6.5, 11.2, 6.5], [9.5, 11.8, 9.5], all_faces(a.uv(2, 0))),
            _gelem([6.2, 11.8, 6.2], [9.8, 14.4, 9.8], all_faces(a.uv(1, 1)), rot={"origin": [8, 13.1, 8], "axis": "y", "angle": 45}, emissive=True),
        ],
        # 2: Spiral Ammonite Shell
        2: [
            _gelem([5.4, 11.2, 6.4], [10.6, 14.6, 9.6], all_faces(a.uv(2, 1))),
            _gelem([6.2, 12.0, 6.0], [9.8, 13.8, 10.0], all_faces(a.uv(2, 1)), rot={"origin": [8, 12.9, 8], "axis": "z", "angle": 22.5}),
        ],
        # 3: Engraved Ancient Rune Tablet tilted on easel
        3: [
            _gelem([5.2, 11.2, 6.8], [10.8, 14.8, 8.2], all_faces(a.uv(3, 1)), rot={"origin": [8, 11.4, 7.5], "axis": "x", "angle": -22.5}, emissive=True),
        ],
        # 4: Cryo Crystal Cluster
        4: [
            _gelem([7.0, 11.2, 7.0], [9.0, 14.8, 9.0], all_faces(a.uv(0, 2)), emissive=True),
            _gelem([5.6, 11.2, 6.8], [7.2, 13.8, 8.4], all_faces(a.uv(0, 2)), rot={"origin": [6.4, 11.3, 7.6], "axis": "z", "angle": 22.5}, emissive=True),
            _gelem([8.8, 11.2, 7.4], [10.4, 13.6, 9.0], all_faces(a.uv(0, 2)), rot={"origin": [9.6, 11.3, 8.2], "axis": "z", "angle": -22.5}, emissive=True),
        ],
        # 5: Prehistoric Fern Slate
        5: [
            _gelem([4.8, 11.2, 5.4], [11.2, 12.2, 10.6], all_faces(a.uv(1, 2)), rot={"origin": [8, 11.7, 8], "axis": "y", "angle": 22.5}),
        ],
        # 6: Curved Tyrant Claw / Fang on brass cradle
        6: [
            _gelem([6.8, 11.2, 6.8], [9.2, 12.0, 9.2], all_faces(a.uv(2, 0))),
            _gelem([7.1, 11.8, 6.8], [8.9, 14.3, 8.8], all_faces(a.uv(2, 2)), rot={"origin": [8, 12.8, 7.8], "axis": "x", "angle": 22.5}),
            _gelem([7.4, 13.6, 7.4], [8.6, 15.0, 8.5], all_faces(a.uv(2, 2)), rot={"origin": [8, 14.0, 7.9], "axis": "x", "angle": 45}),
        ],
    }

    models = {}
    for spec_id, extras in specimen_extras.items():
        # Put specimen inside before translucent glass (or sort naturally; keep glass last for painter rendering)
        elems = list(base_elems[:-1]) + list(extras) + [base_elems[-1]]
        models[spec_id] = {
            "parent": "minecraft:block/block",
            "render_type": "minecraft:translucent",
            "textures": {"tex": rid("block/fossil_display_pedestal"), "particle": rid("block/fossil_display_pedestal")},
            "elements": elems,
        }

    groups = [
        ("pedestal_plinth_and_column", list(range(0, 10)), [8, 5.5, 8]),
        ("glass_vitrine", list(range(10, 19)), [8, 13, 8]),
    ]
    return a.img, models, groups


# ==============================================================================
# 6. PALEONTOLOGIST DESK (field table + rolled map, amber magnifier, brush, jar)
# ==============================================================================

def build_paleontologist_desk():
    """Carved field research table with rolled map, amber magnifier, fossil brush, and specimen jar."""
    a = TileAtlas()
    OAK = hex_rgba("#7d5632")
    OAK_HI = hex_rgba("#a37449")
    OAK_LO = hex_rgba("#52361b")
    WALNUT = hex_rgba("#362210")
    EDGE = hex_rgba("#1c1006")
    BRASS = hex_rgba("#d49e38")
    BRASS_HI = hex_rgba("#ffe07d")
    MAP = hex_rgba("#e6d4a8")
    MAP_HI = hex_rgba("#f7ebd0")
    MAP_LO = hex_rgba("#bda673")
    INK = hex_rgba("#6e4326")
    AMBER = hex_rgba("#f5a623")
    BRISTLE = hex_rgba("#ded0ad")

    # (0,0) Oak wood tabletop & apron
    a.bevel_panel(0, 0, OAK, OAK_HI, OAK_LO, EDGE)
    for y in (4, 8, 12):
        a.line(0, 0, [(1, y), (14, y)], OAK_LO)
    # (1,0) Front drawer w/ brass handle
    a.bevel_panel(1, 0, OAK_LO, OAK, WALNUT, EDGE)
    a.rect(1, 0, 2, 3, 13, 12, fill=OAK, outline=WALNUT)
    a.rect(1, 0, 6, 7, 9, 8, fill=BRASS_HI)
    # (2,0) Unrolled field map parchment w/ contour & X mark
    a.bevel_panel(2, 0, MAP, MAP_HI, MAP_LO, INK)
    a.line(2, 0, [(3, 4), (7, 6), (11, 4), (12, 9)], INK)
    a.point(2, 0, 10, 11, hex_rgba("#c9342e"))
    a.point(2, 0, 11, 10, hex_rgba("#c9342e"))
    a.point(2, 0, 10, 10, hex_rgba("#c9342e"))
    # (3,0) Brass fittings & magnifier ring
    a.bevel_panel(3, 0, BRASS, BRASS_HI, hex_rgba("#8a6116"), EDGE)
    # (0,1) Translucent glass specimen jar
    a.glass_tile(0, 1, (140, 225, 240, 95), (205, 248, 255, 210), (245, 255, 255, 190))
    # (1,1) Glowing amber specimen / magnifier lens (emissive!)
    a.bevel_panel(1, 1, AMBER, hex_rgba("#ffe885"), hex_rgba("#b5620c"), EDGE)
    a.rect(1, 1, 6, 6, 9, 9, fill=hex_rgba("#451b04"))
    # (2,1) Camel-hair fossil brush bristles
    a.bevel_panel(2, 1, BRISTLE, hex_rgba("#fff6de"), MAP_LO, EDGE)
    for x in (4, 7, 10, 12):
        a.line(2, 1, [(x, 2), (x, 13)], MAP_LO)
    # (3,1) Leather field notebook / rolled scroll
    a.bevel_panel(3, 1, WALNUT, OAK, EDGE, EDGE)
    a.rect(3, 1, 2, 2, 13, 13, outline=BRASS)

    e = []
    # 4 corner legs + brass foot caps
    for lx in (1.0, 13.4):
        for lz in (1.5, 12.9):
            e.append(_gelem([lx, 0.0, lz], [lx + 1.6, 1.2, lz + 1.6], all_faces(a.uv(3, 0))))
            e.append(_gelem([lx + 0.1, 1.2, lz + 0.1], [lx + 1.5, 9.2, lz + 1.5], all_faces(a.uv(0, 0))))
    # Lower storage cross-shelf + field journal box
    e.append(_gelem([1.8, 2.8, 3.0], [14.2, 3.6, 13.0], all_faces(a.uv(0, 0))))
    e.append(_gelem([3.0, 3.6, 5.2], [7.2, 4.9, 9.8], all_faces(a.uv(3, 1))))
    # Front drawer apron + main tabletop slab
    e.append(_gelem([1.6, 6.8, 2.0], [14.4, 9.2, 13.6], {
        "north": face_def("tex", a.uv(1, 0)),
        "south": face_def("tex", a.uv(0, 0)),
        "east": face_def("tex", a.uv(0, 0)),
        "west": face_def("tex", a.uv(0, 0)),
        "up": face_def("tex", a.uv(0, 0)),
        "down": face_def("tex", a.uv(0, 0)),
    }))
    e.append(_gelem([0.4, 9.2, 0.8], [15.6, 10.6, 14.8], all_faces(a.uv(0, 0))))

    # Tabletop props:
    # 1) Unrolled parchment map + rolled edges
    e.append(_gelem([1.6, 10.6, 3.2], [8.6, 10.85, 11.4], {
        "north": face_def("tex", a.uv(2, 0)), "south": face_def("tex", a.uv(2, 0)),
        "east": face_def("tex", a.uv(2, 0)), "west": face_def("tex", a.uv(2, 0)),
        "up": face_def("tex", a.uv(2, 0)), "down": face_def("tex", a.uv(2, 0)),
    }))
    e.append(_gelem([1.4, 10.6, 2.6], [8.8, 11.5, 3.5], all_faces(a.uv(2, 0))))
    e.append(_gelem([1.4, 10.6, 11.1], [8.8, 11.5, 12.0], all_faces(a.uv(2, 0))))

    # 2) Brass & Amber Magnifier Stand hovering over the map
    e.append(_gelem([4.2, 10.6, 12.2], [6.2, 11.2, 13.8], all_faces(a.uv(3, 0))))
    e.append(_gelem([4.9, 11.2, 12.6], [5.5, 14.0, 13.2], all_faces(a.uv(3, 0))))
    e.append(_gelem([4.0, 13.5, 8.6], [6.4, 14.2, 13.0], all_faces(a.uv(3, 0))))
    e.append(_gelem([3.6, 13.4, 6.2], [6.8, 14.1, 9.2], all_faces(a.uv(3, 0))))
    e.append(_gelem([4.0, 13.55, 6.6], [6.4, 13.95, 8.8], all_faces(a.uv(1, 1)), emissive=True))

    # 3) Fossil Brush resting diagonally on front-right
    brush_rot = {"origin": [11.5, 10.9, 4.4], "axis": "y", "angle": -22.5}
    e.append(_gelem([9.2, 10.6, 4.0], [12.4, 11.2, 4.7], all_faces(a.uv(3, 1)), rot=brush_rot))
    e.append(_gelem([12.4, 10.55, 3.9], [13.2, 11.25, 4.8], all_faces(a.uv(3, 0)), rot=brush_rot))
    e.append(_gelem([13.2, 10.55, 3.7], [14.7, 11.25, 5.0], all_faces(a.uv(2, 1)), rot=brush_rot))

    # 4) Translucent Specimen Jar w/ suspended glowing amber fossil + cork cap
    e.append(_gelem([11.2, 11.3, 9.8], [13.2, 13.3, 11.8], all_faces(a.uv(1, 1)), emissive=True))
    e.append(_gelem([10.5, 10.6, 9.1], [13.9, 14.5, 12.5], all_faces(a.uv(0, 1))))
    e.append(_gelem([11.0, 14.5, 9.6], [13.4, 15.4, 12.0], all_faces(a.uv(3, 1))))

    model = {
        "parent": "minecraft:block/block",
        "render_type": "minecraft:translucent",
        "textures": {"tex": rid("block/paleontologist_desk"), "particle": rid("block/paleontologist_desk")},
        "elements": e,
    }
    groups = [
        ("desk_frame", list(range(0, 12)), [8, 5, 8]),
        ("map_and_magnifier", list(range(12, 20)), [5.5, 12, 8]),
        ("brush_and_specimen_jar", list(range(20, len(e))), [12, 12, 8]),
    ]
    return a.img, model, groups


# ==============================================================================
# 7 & 8. 3D HANDHELD ITEMS: PALEO BINOCULARS & DINO CRYO POD
# ==============================================================================

def build_paleo_binoculars_3d():
    """Twin-lens brass & emerald optical field scanner with sighting bridge."""
    a = TileAtlas()
    BRASS = hex_rgba("#d49c35")
    BRASS_HI = hex_rgba("#ffe07a")
    BRASS_LO = hex_rgba("#875c14")
    EDGE = hex_rgba("#1f1608")
    LEATHER = hex_rgba("#593a22")
    LEATHER_HI = hex_rgba("#7a5233")
    LEATHER_LO = hex_rgba("#382210")
    LENS = hex_rgba("#1dc97e")
    LENS_HI = hex_rgba("#9effcf")
    LENS_LO = hex_rgba("#0d6b44")
    PRISM = hex_rgba("#3ee8d6")

    # (0,0) Leather-wrapped optical grip barrels
    a.bevel_panel(0, 0, LEATHER, LEATHER_HI, LEATHER_LO, EDGE)
    # (1,0) Brushed expedition brass housing & objective bells
    a.bevel_panel(1, 0, BRASS, BRASS_HI, BRASS_LO, EDGE)
    a.line(1, 0, [(2, 7), (13, 7)], BRASS_LO)
    # (2,0) Emerald optical lens (emissive!)
    a.bevel_panel(2, 0, LENS, LENS_HI, LENS_LO, EDGE)
    a.line(2, 0, [(3, 5), (5, 3)], hex_rgba("#ffffff"))
    a.line(2, 0, [(10, 12), (12, 10)], LENS_HI)
    # (3,0) Dark steel focus wheel & hinge axle
    a.bevel_panel(3, 0, hex_rgba("#38404a"), hex_rgba("#626e7d"), hex_rgba("#1e2329"), EDGE)
    # (0,1) Top cyan rangefinder prism
    a.bevel_panel(0, 1, PRISM, hex_rgba("#d6fffb"), hex_rgba("#16857b"), EDGE)

    e = []
    # Twin parallel barrels (left & right around X=8)
    for sx in (5.2, 10.8):
        # Leather body barrel
        e.append(_gelem([sx - 1.6, 6.2, 4.4], [sx + 1.6, 9.4, 11.4], all_faces(a.uv(0, 0))))
        # Stepped front brass objective bell
        e.append(_gelem([sx - 1.9, 5.9, 1.4], [sx + 1.9, 9.7, 4.6], all_faces(a.uv(1, 0))))
        # Front emerald lens
        e.append(_gelem([sx - 1.4, 6.4, 1.15], [sx + 1.4, 9.2, 1.5], all_faces(a.uv(2, 0)), emissive=True))
        # Rear brass eyepiece collar + rear lens
        e.append(_gelem([sx - 1.4, 6.4, 11.3], [sx + 1.4, 9.2, 13.0], all_faces(a.uv(1, 0))))
        e.append(_gelem([sx - 1.0, 6.8, 12.9], [sx + 1.0, 8.8, 13.2], all_faces(a.uv(2, 0)), emissive=True))

    # Central sighting bridge, focus wheel & top rangefinder prism
    e.append(_gelem([6.4, 7.1, 6.0], [9.6, 8.6, 10.6], all_faces(a.uv(1, 0))))
    e.append(_gelem([7.2, 8.4, 7.2], [8.8, 9.5, 9.2], all_faces(a.uv(3, 0))))
    e.append(_gelem([6.8, 9.2, 3.0], [9.2, 10.4, 5.2], all_faces(a.uv(1, 0))))
    e.append(_gelem([7.3, 9.5, 2.75], [8.7, 10.2, 3.1], all_faces(a.uv(0, 1)), emissive=True))

    model = {
        "textures": {"tex": rid("item/paleo_binoculars_3d"), "particle": rid("item/paleo_binoculars")},
        "elements": e,
        "display": {
            "thirdperson_righthand": {"rotation": [0, 0, 0], "translation": [0, 2.2, -1.2], "scale": [0.68, 0.68, 0.68]},
            "thirdperson_lefthand": {"rotation": [0, 0, 0], "translation": [0, 2.2, -1.2], "scale": [0.68, 0.68, 0.68]},
            "firstperson_righthand": {"rotation": [6, 12, 0], "translation": [-1.2, 3.2, -1.0], "scale": [0.76, 0.76, 0.76]},
            "firstperson_lefthand": {"rotation": [6, -12, 0], "translation": [-1.2, 3.2, -1.0], "scale": [0.76, 0.76, 0.76]},
            "ground": {"rotation": [0, 0, 0], "translation": [0, 2.5, 0], "scale": [0.62, 0.62, 0.62]},
            "fixed": {"rotation": [0, 90, 0], "translation": [0, 0, 0], "scale": [0.85, 0.85, 0.85]},
            "gui": {"rotation": [28, 138, -16], "translation": [0, 0.4, 0], "scale": [0.95, 0.95, 0.95]},
        },
    }
    groups = [
        ("left_barrel", list(range(0, 5)), [5.2, 7.8, 7.5]),
        ("right_barrel", list(range(5, 10)), [10.8, 7.8, 7.5]),
        ("sighting_bridge", list(range(10, len(e))), [8, 8.5, 7.5]),
    ]
    return a.img, model, groups


def build_dino_cryo_pod_3d():
    """Futuristic amber/cyan containment capsule with metallic end-caps & viewing core window."""
    a = TileAtlas()
    TITAN = hex_rgba("#414d5c")
    TITAN_HI = hex_rgba("#76879c")
    TITAN_LO = hex_rgba("#242c36")
    EDGE = hex_rgba("#10141a")
    AMBER = hex_rgba("#e89a25")
    AMBER_HI = hex_rgba("#ffe07a")
    AMBER_LO = hex_rgba("#8a500c")
    CORE = hex_rgba("#22dcf0")
    CORE_HI = hex_rgba("#b8ffff")
    GLASS = (115, 232, 250, 110)

    # (0,0) Titanium end-caps & ribs
    a.bevel_panel(0, 0, TITAN, TITAN_HI, TITAN_LO, EDGE)
    a.rivets(0, 0, TITAN_LO)
    # (1,0) Amber-gold energy rings
    a.bevel_panel(1, 0, AMBER, AMBER_HI, AMBER_LO, EDGE)
    # (2,0) Glowing cyan cryo DNA core (emissive!)
    a.bevel_panel(2, 0, CORE, CORE_HI, hex_rgba("#0d7a94"), EDGE)
    for y in range(3, 13, 2):
        a.line(2, 0, [(4, y), (11, y)], CORE_HI)
    # (3,0) Translucent viewing window glass
    a.glass_tile(3, 0, GLASS, (175, 248, 255, 220), (240, 255, 255, 190))

    e = []
    # Bottom metallic end-cap + amber collar
    e.append(_gelem([4.8, 1.5, 4.8], [11.2, 3.6, 11.2], all_faces(a.uv(0, 0))))
    e.append(_gelem([4.5, 3.5, 4.5], [11.5, 4.6, 11.5], all_faces(a.uv(1, 0))))
    # Top metallic end-cap + amber collar + carry handle
    e.append(_gelem([4.5, 11.4, 4.5], [11.5, 12.5, 11.5], all_faces(a.uv(1, 0))))
    e.append(_gelem([4.8, 12.4, 4.8], [11.2, 14.2, 11.2], all_faces(a.uv(0, 0))))
    e.append(_gelem([6.2, 14.2, 7.2], [9.8, 15.4, 8.8], all_faces(a.uv(1, 0))))
    # 4 vertical metallic guard ribs
    for rx, rz in ((4.6, 4.6), (10.4, 4.6), (4.6, 10.4), (10.4, 10.4)):
        e.append(_gelem([rx, 4.4, rz], [rx + 1.0, 11.6, rz + 1.0], all_faces(a.uv(0, 0))))
    # Inner glowing cyan cryo core (45-deg octagonal inner cell)
    e.append(_gelem([6.3, 5.2, 6.3], [9.7, 10.8, 9.7], all_faces(a.uv(2, 0)),
                    rot={"origin": [8, 8, 8], "axis": "y", "angle": 45}, emissive=True))
    # Translucent outer viewing glass chamber
    e.append(_gelem([5.1, 4.6, 5.1], [10.9, 11.4, 10.9], all_faces(a.uv(3, 0))))

    model = {
        "textures": {"tex": rid("item/dino_cryo_pod_3d"), "particle": rid("item/dino_cryo_pod")},
        "elements": e,
        "display": {
            "thirdperson_righthand": {"rotation": [0, 0, 0], "translation": [0, 2.0, 0.5], "scale": [0.62, 0.62, 0.62]},
            "thirdperson_lefthand": {"rotation": [0, 0, 0], "translation": [0, 2.0, 0.5], "scale": [0.62, 0.62, 0.62]},
            "firstperson_righthand": {"rotation": [0, 15, 0], "translation": [-0.5, 2.8, 0.2], "scale": [0.68, 0.68, 0.68]},
            "firstperson_lefthand": {"rotation": [0, -15, 0], "translation": [-0.5, 2.8, 0.2], "scale": [0.68, 0.68, 0.68]},
            "ground": {"rotation": [0, 0, 0], "translation": [0, 2.0, 0], "scale": [0.58, 0.58, 0.58]},
            "fixed": {"rotation": [0, 0, 0], "translation": [0, 0, 0], "scale": [0.80, 0.80, 0.80]},
            "gui": {"rotation": [24, 135, -12], "translation": [0, 0, 0], "scale": [0.88, 0.88, 0.88]},
        },
    }
    groups = [
        ("end_caps_and_struts", list(range(0, 9)), [8, 8, 8]),
        ("cryo_core_and_glass", [9, 10], [8, 8, 8]),
    ]
    return a.img, model, groups


# ==============================================================================
# 16x16 MINECRAFT PIXEL-ART ITEM ICONS (13 ITEMS)
# ==============================================================================

def draw_paleo_binoculars() -> Image.Image:
    pal = {
        "K": "#1A1309",
        "B": "#D69E36",  # brass
        "b": "#FFE382",  # brass hi
        "d": "#8C5E14",  # brass dark
        "L": "#5E3C22",  # leather wrap
        "l": "#855733",
        "E": "#1BC47D",  # emerald lens
        "e": "#99FFD1",  # lens glint
    }
    return grid([
        "................",
        "................",
        "....KKK..KKK....",
        "...KbBK..KbBK...",
        "...KLLK..KLLK...",
        "..KlLBKKKKBLlK..",
        "..KLBdBBBBdBLK..",
        "..KLLBddddBLLK..",
        ".KbbbK....KbbbK.",
        ".KBeeK....KBeeK.",
        ".KbEEK....KbEEK.",
        ".KdEEK....KdEEK.",
        "..KKK......KKK..",
        "................",
        "................",
        "................",
    ], pal)


def draw_dino_cryo_pod() -> Image.Image:
    pal = {
        "K": "#11161F",
        "T": "#4E5C6E",  # titanium
        "t": "#8CA0B8",  # titanium hi
        "d": "#2B3440",  # titanium dark
        "A": "#E89923",  # amber ring
        "a": "#FFE27A",
        "C": "#1ECBE8",  # cyan cryo fluid
        "c": "#A8FCFF",  # core glint
        "w": "#ECFFFF",
    }
    return grid([
        "......KKKK......",
        ".....KaaaaK.....",
        "....KttTTTdK....",
        "....KAAaAAAK....",
        "...KTKccCCKTK...",
        "...KTKcwCCKTK...",
        "...KTKcCCCKTK...",
        "...KTKcCCCKTK...",
        "...KTKcwCCKTK...",
        "...KTKccCCKTK...",
        "...KTKCCCCKTK...",
        "....KAAaAAAK....",
        "....KtTTTddK....",
        ".....KKKKKK.....",
        "................",
        "................",
    ], pal)


def draw_dino_tracker_collar() -> Image.Image:
    pal = {
        "K": "#1D140C",
        "L": "#754826",
        "l": "#A3683B",
        "d": "#4A2B14",
        "B": "#D69E36",
        "b": "#FFE380",
        "T": "#1FD4C8",  # glowing turquoise beacon gem
        "t": "#A8FFF8",
    }
    return grid([
        "................",
        ".....KKKKKK.....",
        "...KKllLLddKK...",
        "..KlLLKKKKLddK..",
        ".KlLK......KdLK.",
        ".KLLK......KddK.",
        ".KLLK......KddK.",
        ".KldK......KdLK.",
        "..KldKKKKKKddK..",
        "...KKbBBBBbKK...",
        "....KBtTTTBK....",
        "....KBTTTTBK....",
        ".....KBBBBK.....",
        "......KKKK......",
        "................",
        "................",
    ], pal)


def draw_archaeology_brush() -> Image.Image:
    pal = {
        "K": "#21160B",
        "W": "#7A4C28",
        "w": "#A86C3D",
        "d": "#4D2D15",
        "B": "#D69D36",
        "b": "#FFE485",
        "H": "#DECFA8",  # camel-hair bristles
        "h": "#FFF7DF",
        "s": "#B39F74",
    }
    return grid([
        "................",
        "..........KKKK..",
        ".........KhhhHK.",
        "........KhhHHsHK",
        ".......KhhHHsHsK",
        ".......KHHHsHsK.",
        "......KBBbBKKK..",
        ".....KBbBdK.....",
        "....KwWWdK......",
        "...KwWWdK.......",
        "..KwWWdK........",
        ".KwWWdK.........",
        ".KWddK..........",
        "..KKK...........",
        "................",
        "................",
    ], pal)


def draw_fossil_pickaxe() -> Image.Image:
    pal = {
        "K": "#121C24",
        "W": "#784C26",
        "w": "#A36B39",
        "B": "#D99F32",  # brass reinforcement
        "b": "#FFE37E",
        "D": "#24C9C9",  # diamond-cyan tip
        "d": "#14878C",
        "h": "#9EFFFC",
    }
    return grid([
        "................",
        "......KKKKK.....",
        "....KKhDDDDKK...",
        "...KhDDbBBbDDK..",
        "....KKKdBKdDDK..",
        "........KBBdDK..",
        ".......KwBKdK...",
        "......KwWK.KK...",
        ".....KwWK.......",
        "....KwWK........",
        "...KwWK.........",
        "..KwWK..........",
        ".KwWK...........",
        ".KbBK...........",
        "..KK............",
        "................",
    ], pal)


def _draw_dino_hide_palette():
    return {
        "K": "#101E15",
        "G": "#367D4E",  # emerald scale mid
        "g": "#5DB572",  # scale highlight
        "d": "#204F30",  # scale shadow
        "L": "#6D5632",  # olive leather strap
        "l": "#947747",
        "A": "#E3A42B",  # amber-gold brow/clasp
        "a": "#FFE27D",  # bright amber eye/crest
        "W": "#F7F3E6",  # sharp white T-Rex fang/claw
        "w": "#CFC7B0",  # fang shadow
    }


def draw_dino_hide_helmet() -> Image.Image:
    # T-Rex skull-hood helmet: protruding snout bridge, amber brow horns & slit eyes, sharp white fangs framing face!
    return grid([
        "................",
        "....KK....KK....",
        "...KaGKKKKGaK...",
        "..KAAgGGGGgAAK..",
        "..KgGGGGGGGGdK..",
        "..KaAKGGGGKAaK..",
        ".KGGGGgGGgGGGGK.",
        ".KGGdGGGGGGdGGK.",
        ".KGWKWWKKWWKWGK.",
        ".KGWK.w..w.KWGK.",
        "..KGK......KGK..",
        "..KWK......KWK..",
        "..KgdK....KdgK..",
        "...KK......KK...",
        "................",
        "................",
    ], _draw_dino_hide_palette())


def draw_dino_hide_chestplate() -> Image.Image:
    # Spiked emerald shoulder pauldrons, dorsal spine collar, leather harness & amber clasp
    return grid([
        "................",
        ".KKKKK....KKKKK.",
        "KgAAgGK..KGgAAgK",
        "KGGGGGGKKGGGGGGK",
        "KGGdLGGaaGGLdddK",
        ".KKKLgGaaGGgLKK.",
        "...KLGGAAaGGLK..",
        "...KgGGLLGGGdK..",
        "...KGGgGGdGGdK..",
        "...KdGGGGGGddK..",
        "...KGGdGGdGGdK..",
        "...KLLLLLLLLLK..",
        "....KddddddKK...",
        ".....KKKKKK.....",
        "................",
        "................",
    ], _draw_dino_hide_palette())


def draw_dino_hide_leggings() -> Image.Image:
    # Emerald scaly greaves with amber belt buckle & layered knee armor plates
    return grid([
        "................",
        "...KKKKKKKKKK...",
        "..KLLLAAAALLLK..",
        "..KgGGGGGGGGdK..",
        "..KGGdGGGGdGGK..",
        "..KGGGKddKGGdK..",
        "..KgGGK..KGGdK..",
        "..KAAAK..KAAAK..",
        "..KGGgK..KgGGK..",
        "..KGGdK..KddGK..",
        "..KddK....KddK..",
        "..KLLK....KLLK..",
        "...KK......KK...",
        "................",
        "................",
        "................",
    ], _draw_dino_hide_palette())


def draw_dino_hide_boots() -> Image.Image:
    # Emerald scale boots with 3 protruding white reptile claws at the toes
    return grid([
        "................",
        "................",
        "................",
        "...KKKK..KKKK...",
        "..KAAAAKKAAAAK..",
        "..KgGGK..KGGdK..",
        "..KGGGK..KGGdK..",
        "..KGGdK..KdddK..",
        ".KgGGdK..KdGGdK.",
        ".KWwWK....KWwWK.",
        ".KKKKK....KKKKK.",
        "................",
        "................",
        "................",
        "................",
        "................",
    ], _draw_dino_hide_palette())


def _draw_mammoth_fur_palette():
    return {
        "K": "#1F120B",
        "F": "#6B432B",  # rich mammoth fur mid
        "f": "#946242",  # fur highlight
        "d": "#452818",  # fur shadow
        "C": "#EADCC0",  # thick cream fleece
        "c": "#FFF9EB",  # fleece bright
        "B": "#C98D32",  # bronze tusk collar / clasp
        "I": "#FAF4E4",  # curved white ivory tusk
        "i": "#D4C6A8",  # tusk shading
    }


def draw_mammoth_fur_helmet() -> Image.Image:
    # Shaggy woolly hood + cream fleece brow + TWO bold curved white ivory tusks framing the front!
    return grid([
        "................",
        ".....KKKKKK.....",
        "...KKffFFddKK...",
        "..KfFFFFFFFFdK..",
        "..KfCCcCCcCCdK..",
        "..KCcCCCCCCcCK..",
        ".KBFK.KKKK.KFBK.",
        ".KIBK......KBIK.",
        "KIIK........KIIK",
        "KIIK........KIIK",
        "KIiKK......KKiIK",
        ".KIIK......KIIK.",
        "..KK........KK..",
        "................",
        "................",
        "................",
    ], _draw_mammoth_fur_palette())


def draw_mammoth_fur_chestplate() -> Image.Image:
    # Heavy cream-and-brown shaggy fur cloak collar draped over bulky pauldrons + bone/bronze clasps
    return grid([
        "................",
        ".KKKKK....KKKKK.",
        "KfFFddK..KddFFfK",
        "KCcCCCKKKKCCCcCK",
        "KCcCcCFFFFCcCcCK",
        ".KKKCCcBBcCCKKK.",
        "...KfFFIIFFFdK..",
        "...KFFFdFFFFdK..",
        "...KfFFBBFFFdK..",
        "...KFFdFFdFFdK..",
        "...KCCCCCCCCCK..",
        "...KcCCCCCCCcK..",
        "....KddddddKK...",
        ".....KKKKKK.....",
        "................",
        "................",
    ], _draw_mammoth_fur_palette())


def draw_mammoth_fur_leggings() -> Image.Image:
    return grid([
        "................",
        "...KKKKKKKKKK...",
        "..KCCBBBBBBCCK..",
        "..KfFFFFFFFFdK..",
        "..KFFdFFFFdFFK..",
        "..KFFFKddKFFdK..",
        "..KfFFK..KFFdK..",
        "..KCCCK..KCCCK..",
        "..KFFFK..KFFdK..",
        "..KfFFK..KFFdK..",
        "..KCCCK..KCCCK..",
        "..KddK....KddK..",
        "...KK......KK...",
        "................",
        "................",
        "................",
    ], _draw_mammoth_fur_palette())


def draw_mammoth_fur_boots() -> Image.Image:
    return grid([
        "................",
        "................",
        "................",
        "...KKKK..KKKK...",
        "..KcCCCKKcCCCK..",
        "..KCCCCKKCCCCK..",
        "..KfFFK..KFFdK..",
        "..KFFdK..KdddK..",
        ".KfFFdK..KdFFdK.",
        ".KddddK..KddddK.",
        ".KKKKKK..KKKKKK.",
        "................",
        "................",
        "................",
        "................",
        "................",
    ], _draw_mammoth_fur_palette())


ITEM_RENDERERS = {
    "paleo_binoculars": draw_paleo_binoculars,
    "dino_cryo_pod": draw_dino_cryo_pod,
    "dino_tracker_collar": draw_dino_tracker_collar,
    "archaeology_brush": draw_archaeology_brush,
    "fossil_pickaxe": draw_fossil_pickaxe,
    "dino_hide_helmet": draw_dino_hide_helmet,
    "dino_hide_chestplate": draw_dino_hide_chestplate,
    "dino_hide_leggings": draw_dino_hide_leggings,
    "dino_hide_boots": draw_dino_hide_boots,
    "mammoth_fur_helmet": draw_mammoth_fur_helmet,
    "mammoth_fur_chestplate": draw_mammoth_fur_chestplate,
    "mammoth_fur_leggings": draw_mammoth_fur_leggings,
    "mammoth_fur_boots": draw_mammoth_fur_boots,
}


# ==============================================================================
# 64x32 MINECRAFT BIPED ARMOR LAYER SHEETS (dino_hide & mammoth_fur)
# ==============================================================================

def _fill_rect_rgba(im: Image.Image, x0: int, y0: int, x1: int, y1: int, col):
    d = ImageDraw.Draw(im)
    d.rectangle((x0, y0, x1 - 1, y1 - 1), fill=_rgba(col))


def build_dino_hide_armor_layers() -> tuple[Image.Image, Image.Image]:
    """Build standard 64x32 dino_hide_layer_1.png and dino_hide_layer_2.png."""
    G = "#367D4E"
    G_HI = "#5DB572"
    G_LO = "#204F30"
    EDGE = "#13291B"
    LEATH = "#6D5632"
    LEATH_LO = "#47371E"
    AMBER = "#E3A42B"
    AMBER_HI = "#FFE27D"

    # --- LAYER 1: Helmet (0..32,0..16), Body (16..40,16..32), Arms (40..56,16..32), Boots (0..16,16..32) ---
    l1 = Image.new("RGBA", (64, 32), (0, 0, 0, 0))
    # Helmet Top (8..16, 0..8)
    _fill_rect_rgba(l1, 8, 0, 16, 8, G)
    _fill_rect_rgba(l1, 9, 1, 15, 7, G_HI)
    _fill_rect_rgba(l1, 11, 0, 13, 8, AMBER)  # dorsal scale crest
    # Helmet Sides & Front & Back (0..32, 8..13) + cheek guards
    _fill_rect_rgba(l1, 0, 8, 32, 13, G)
    _fill_rect_rgba(l1, 0, 8, 32, 9, G_HI)
    _fill_rect_rgba(l1, 0, 12, 32, 13, G_LO)
    # Eye cutout on front (8..16, 8..16) -> leave eyes open around x=9..11, 13..15 at y=11..12
    for x in (9, 10, 13, 14):
        l1.putpixel((x, 11), (0, 0, 0, 0))
        l1.putpixel((x, 12), (0, 0, 0, 0))
    l1.putpixel((11, 10), _rgba(AMBER_HI))
    l1.putpixel((12, 10), _rgba(AMBER_HI))
    # Side temple amber studs + back neck guard
    for x in (3, 4, 19, 20):
        l1.putpixel((x, 10), _rgba(AMBER))
        l1.putpixel((x, 11), _rgba(AMBER_HI))
    _fill_rect_rgba(l1, 24, 12, 32, 14, G_LO)
    # Texture scale speckles across helmet + torso + legs
    for x in range(1, 31, 3):
        l1.putpixel((x, 9), _rgba(G_LO))
        if x % 2 == 1:
            l1.putpixel((x, 11), _rgba(G_HI))

    # Chestplate Body (16..40, 20..29) + shoulders (20..28, 16..20)
    _fill_rect_rgba(l1, 20, 16, 28, 20, LEATH)
    _fill_rect_rgba(l1, 22, 16, 26, 20, (0, 0, 0, 0))  # neck opening
    _fill_rect_rgba(l1, 16, 20, 40, 29, G)
    _fill_rect_rgba(l1, 20, 20, 28, 28, G_HI)
    for sx in range(17, 39, 2):
        for sy in range(21, 27, 2):
            if (sx + sy) % 4 == 0:
                l1.putpixel((sx, sy), _rgba(G_LO))
    # Cross leather harness & amber chest clasp on front (20..28, 20..29)
    for k in range(5):
        l1.putpixel((20 + k, 20 + k), _rgba(LEATH))
        l1.putpixel((27 - k, 20 + k), _rgba(LEATH))
    _fill_rect_rgba(l1, 23, 23, 25, 25, AMBER)
    l1.putpixel((23, 23), _rgba(AMBER_HI))
    _fill_rect_rgba(l1, 20, 27, 28, 29, LEATH_LO)  # waist trim
    _fill_rect_rgba(l1, 32, 20, 40, 29, G_LO)  # back scale plates
    _fill_rect_rgba(l1, 35, 21, 37, 27, G)
    _fill_rect_rgba(l1, 21, 29, 27, 31, G_LO)  # chest hem

    # Chestplate Arms (40..56, 16..29)
    _fill_rect_rgba(l1, 44, 16, 48, 20, G_HI)  # shoulder cap top
    _fill_rect_rgba(l1, 40, 20, 56, 25, G)  # pauldron
    _fill_rect_rgba(l1, 40, 24, 56, 25, AMBER)  # bronze arm band
    _fill_rect_rgba(l1, 40, 26, 56, 29, LEATH)  # leather bracer cuff

    # Boots (0..16, 26..32) + sole (8..12, 16..20)
    _fill_rect_rgba(l1, 8, 16, 12, 20, LEATH_LO)
    _fill_rect_rgba(l1, 0, 26, 16, 28, G_HI)  # upper boot scale cuff
    _fill_rect_rgba(l1, 0, 28, 16, 31, LEATH)
    _fill_rect_rgba(l1, 0, 31, 16, 32, EDGE)
    _fill_rect_rgba(l1, 5, 29, 7, 30, AMBER)  # front toe clasp

    # --- LAYER 2: Leggings (0..16, 16..29) + Waist Belt (16..40, 27..32) ---
    l2 = Image.new("RGBA", (64, 32), (0, 0, 0, 0))
    _fill_rect_rgba(l2, 4, 16, 8, 20, LEATH_LO)
    _fill_rect_rgba(l2, 0, 20, 16, 29, G)
    _fill_rect_rgba(l2, 4, 21, 8, 24, G_HI)  # thigh scale plate
    _fill_rect_rgba(l2, 0, 24, 16, 26, LEATH)  # knee strap
    _fill_rect_rgba(l2, 5, 24, 7, 26, AMBER)
    _fill_rect_rgba(l2, 0, 28, 16, 29, G_LO)
    # Waist belt & hip guards
    _fill_rect_rgba(l2, 16, 27, 40, 32, LEATH)
    _fill_rect_rgba(l2, 16, 29, 40, 32, G_LO)
    _fill_rect_rgba(l2, 23, 27, 25, 29, AMBER_HI)  # belt buckle

    return l1, l2


# ==============================================================================
# 128x64 3D ARMOR TEXTURES, .BBMODEL MANNEQUINS & 3D ARMOR SHOWCASE PREVIEW
# ==============================================================================

def _tex_rect(im: Image.Image, x0: int, y0: int, x1: int, y1: int, base, hi=None, lo=None, pattern=None):
    _fill_rect_rgba(im, x0, y0, x1, y1, base)
    if hi:
        _fill_rect_rgba(im, x0, y0, x1, min(y1, y0 + 2), hi)
    if lo:
        _fill_rect_rgba(im, x0, max(y0, y1 - 2), x1, y1, lo)
    if pattern == "scales" and hi and lo:
        for py in range(y0 + 1, y1 - 1, 2):
            for px in range(x0 + (py % 4 == 0), x1 - 1, 3):
                im.putpixel((px, py), _rgba(lo))
                if px + 1 < x1:
                    im.putpixel((px + 1, py), _rgba(hi))
    elif pattern == "fur" and hi and lo:
        for py in range(y0 + 1, y1 - 1, 2):
            for px in range(x0 + (py % 3), x1 - 1, 2):
                im.putpixel((px, py), _rgba(hi if (px + py) % 4 == 0 else lo))
    elif pattern == "teeth" and hi and lo:
        for px in range(x0, x1, 2):
            for py in range(y0, y1):
                im.putpixel((px, py), _rgba(hi if py > y0 + 3 else lo))


def build_dino_hide_3d_texture(l1: Image.Image, l2: Image.Image) -> Image.Image:
    """Build 128x64 3D armor texture matching DinoArmorClient's shared UV layout."""
    G = "#367D4E"
    G_HI = "#5DB572"
    G_LO = "#204F30"
    EDGE = "#13291B"
    LEATH = "#6D5632"
    LEATH_LO = "#47371E"
    AMBER = "#E3A42B"
    AMBER_HI = "#FFE27D"
    WHITE = "#F7F3E6"
    IVORY = "#D6CEB8"

    tex = Image.new("RGBA", (128, 64), (0, 0, 0, 0))
    # (0,0)..(64,32): Base biped armor (merge layer_1 + legging upper leg into 0..16,20..26)
    tex.alpha_composite(l1, (0, 0))
    leg_crop = l2.crop((0, 16, 16, 26))
    tex.alpha_composite(leg_crop, (0, 16))
    # Hat overlay (32..64, 0..16): subtle amber brow & temple scale trim
    _tex_rect(tex, 32, 8, 64, 11, G_HI, AMBER_HI, G_LO, pattern="scales")
    for ex in (41, 42, 45, 46):
        tex.putpixel((ex, 10), _rgba(AMBER_HI))

    # (64,0)..(96,16): T-Rex snout scales (64..96, 0..11) + golden-amber brow ridge (64..96, 11..16)
    _tex_rect(tex, 64, 0, 96, 11, G, G_HI, G_LO, pattern="scales")
    _fill_rect_rgba(tex, 74, 3, 76, 5, EDGE)  # nostril dark dimples
    _fill_rect_rgba(tex, 82, 3, 84, 5, EDGE)
    _tex_rect(tex, 64, 11, 96, 16, AMBER, AMBER_HI, LEATH_LO, pattern="scales")

    # (64,16)..(96,32): Sharp white T-Rex teeth/fangs (64..84, 16..32) + jaw gum/amber trim (84..96, 16..32)
    _tex_rect(tex, 64, 16, 84, 32, WHITE, "#FFFFFF", IVORY, pattern="teeth")
    _tex_rect(tex, 84, 16, 96, 32, G_LO, AMBER, EDGE, pattern="scales")

    # (96,0)..(128,32): Osteoderm dorsal spines (96..128, 0..22) + neck armor scales (96..128, 22..32)
    _tex_rect(tex, 96, 0, 128, 22, G_LO, AMBER_HI, EDGE, pattern="scales")
    _fill_rect_rgba(tex, 108, 0, 116, 22, AMBER)
    _tex_rect(tex, 96, 22, 128, 32, G, G_HI, LEATH_LO, pattern="scales")

    # (0,32)..(32,64): Shoulder pauldrons (0..32, 32..50) + claw gauntlet bracers (0..32, 50..64)
    _tex_rect(tex, 0, 32, 32, 50, G, G_HI, G_LO, pattern="scales")
    _fill_rect_rgba(tex, 0, 46, 32, 49, AMBER)
    _tex_rect(tex, 0, 50, 32, 64, LEATH, AMBER_HI, LEATH_LO)

    # (32,32)..(64,64): Knee armor plates (32..64, 32..50) + 3D ivory boot claws & dark soles (32..64, 50..64)
    _tex_rect(tex, 32, 32, 64, 50, G, G_HI, G_LO, pattern="scales")
    _fill_rect_rgba(tex, 32, 46, 64, 49, LEATH)
    _tex_rect(tex, 32, 50, 50, 64, WHITE, "#FFFFFF", IVORY, pattern="teeth")
    _tex_rect(tex, 50, 50, 64, 64, LEATH_LO, LEATH, EDGE)

    return tex


def build_mammoth_fur_3d_texture(l1: Image.Image, l2: Image.Image) -> Image.Image:
    """Build 128x64 3D armor texture matching DinoArmorClient's shared UV layout."""
    F = "#6B432B"
    F_HI = "#946242"
    F_LO = "#452818"
    EDGE = "#24130A"
    CREAM = "#EADCC0"
    CREAM_HI = "#FFF9EB"
    BRONZE = "#C98D32"
    BRONZE_HI = "#F2C166"
    IVORY = "#FAF4E4"
    IVORY_LO = "#CFC1A3"

    tex = Image.new("RGBA", (128, 64), (0, 0, 0, 0))
    tex.alpha_composite(l1, (0, 0))
    tex.alpha_composite(l2.crop((0, 16, 16, 26)), (0, 16))
    # Hat overlay (32..64, 0..16): thick cream fleece brow hood edge
    _tex_rect(tex, 32, 7, 64, 10, CREAM, CREAM_HI, F_LO, pattern="fur")

    # (64,0)..(96,16): Mammoth shaggy crown (64..96, 0..11) + cream ear/cheek fleece trim (64..96, 11..16)
    _tex_rect(tex, 64, 0, 96, 11, F, F_HI, F_LO, pattern="fur")
    _tex_rect(tex, 64, 11, 96, 16, CREAM, CREAM_HI, F_LO, pattern="fur")

    # (64,16)..(96,32): Curved ivory tusks (64..84, 16..32) + bronze tusk collars (84..96, 16..32)
    _tex_rect(tex, 64, 16, 84, 32, IVORY, "#FFFFFF", IVORY_LO)
    for gy in (19, 24, 29):
        _fill_rect_rgba(tex, 64, gy, 84, gy + 1, IVORY_LO)
    _tex_rect(tex, 84, 16, 96, 32, BRONZE, BRONZE_HI, EDGE)
    _fill_rect_rgba(tex, 86, 18, 88, 20, EDGE)
    _fill_rect_rgba(tex, 92, 26, 94, 28, EDGE)

    # (96,0)..(128,32): Thick shaggy fur cloak collar (96..128, 0..22) + bone clasps (96..128, 22..32)
    _tex_rect(tex, 96, 0, 128, 22, F, CREAM_HI, F_LO, pattern="fur")
    _fill_rect_rgba(tex, 96, 16, 128, 22, CREAM)
    _tex_rect(tex, 96, 22, 128, 32, BRONZE, IVORY, F_LO)

    # (0,32)..(32,64): Fur pauldrons (0..32, 32..50) + bone-studded bracer cuffs (0..32, 50..64)
    _tex_rect(tex, 0, 32, 32, 50, F, F_HI, F_LO, pattern="fur")
    _fill_rect_rgba(tex, 0, 45, 32, 50, CREAM)
    _tex_rect(tex, 0, 50, 32, 64, CREAM, CREAM_HI, BRONZE)

    # (32,32)..(64,64): Shaggy fur knee greaves (32..64, 32..50) + winter snow-boot soles (32..64, 50..64)
    _tex_rect(tex, 32, 32, 64, 50, F, CREAM, F_LO, pattern="fur")
    _tex_rect(tex, 32, 50, 64, 64, F_LO, CREAM, EDGE)

    return tex


def _auv(px0: float, py0: float, px1: float, py1: float) -> list[float]:
    """Convert pixel coordinates in 128x64 sheet to Minecraft [0..16] UV units."""
    return [round(px0 / 8.0, 4), round(py0 / 4.0, 4), round(px1 / 8.0, 4), round(py1 / 4.0, 4)]


def _armor_box(frm, to, face_uvs, rot=None):
    if isinstance(face_uvs, list):
        faces = {d: {"texture": "#tex", "uv": face_uvs} for d in ("north", "south", "east", "west", "up", "down")}
    else:
        faces = {d: {"texture": "#tex", "uv": uv} for d, uv in face_uvs.items()}
    return _gelem(frm, to, faces, rot=rot)


def _std_biped_uv_faces(u, v, w, h, d):
    return {
        "up": _auv(u + d, v, u + d + w, v + d),
        "down": _auv(u + d + w, v, u + d + 2 * w, v + d),
        "west": _auv(u, v + d, u + d, v + d + h),
        "north": _auv(u + d, v + d, u + d + w, v + d + h),
        "east": _auv(u + d + w, v + d, u + 2 * d + w, v + d + h),
        "south": _auv(u + 2 * d + w, v + d, u + 2 * d + 2 * w, v + d + h),
    }


def build_dino_hide_armor_3d_model() -> tuple[dict, list]:
    """Full 3D T-Rex fang & dorsal-spine biped armor mannequin for .bbmodel & preview."""
    e = []
    # Base Biped Silhouette (Y=0..32, centered X=8, Z=8, facing North -Z)
    e.append(_armor_box([3.5, 23.5, 3.5], [12.5, 32.5, 12.5], _std_biped_uv_faces(0, 0, 8, 8, 8)))  # Head
    e.append(_armor_box([3.8, 12.0, 5.6], [12.2, 24.0, 10.4], _std_biped_uv_faces(16, 16, 8, 12, 4)))  # Body
    e.append(_armor_box([-0.5, 12.0, 5.8], [3.8, 24.0, 10.2], _std_biped_uv_faces(40, 16, 4, 12, 4)))  # Right Arm
    e.append(_armor_box([12.2, 12.0, 5.8], [16.5, 24.0, 10.2], _std_biped_uv_faces(40, 16, 4, 12, 4)))  # Left Arm
    e.append(_armor_box([3.8, 0.0, 5.8], [8.0, 12.0, 10.2], _std_biped_uv_faces(0, 16, 4, 12, 4)))  # Right Leg
    e.append(_armor_box([8.0, 0.0, 5.8], [12.2, 12.0, 10.2], _std_biped_uv_faces(0, 16, 4, 12, 4)))  # Left Leg

    # T-Rex Helmet Sculpted Snout, Brow Ridges, Cheek Jaw & 6 White Fangs
    uv_snout = _auv(65, 1, 95, 10)
    uv_brow = _auv(65, 12, 95, 15)
    uv_fang = _auv(65, 17, 83, 31)
    uv_jaw = _auv(85, 17, 95, 31)
    e.append(_armor_box([5.0, 27.6, -2.0], [11.0, 31.4, 4.2], uv_snout))  # Protruding T-Rex snout
    e.append(_armor_box([6.0, 31.2, -1.5], [10.0, 32.6, 5.5], uv_snout))  # Nasal ridge crest
    # Flared golden-amber brow horns
    e.append(_armor_box([3.2, 31.2, 0.5], [5.4, 33.2, 5.5], uv_brow, rot={"origin": [4.3, 31.5, 3.0], "axis": "z", "angle": 22.5}))
    e.append(_armor_box([10.6, 31.2, 0.5], [12.8, 33.2, 5.5], uv_brow, rot={"origin": [11.7, 31.5, 3.0], "axis": "z", "angle": -22.5}))
    # Lower jaw cheek frames
    e.append(_armor_box([3.1, 23.6, 1.0], [4.2, 27.6, 6.5], uv_jaw))
    e.append(_armor_box([11.8, 23.6, 1.0], [12.9, 27.6, 6.5], uv_jaw))
    # 6 sharp downward-pointing white T-Rex fangs along upper snout rim
    for fx, fz in ((5.15, -1.7), (10.0, -1.7), (5.1, 0.2), (10.05, 0.2), (5.15, 2.1), (10.0, 2.1)):
        e.append(_armor_box([fx, 25.4, fz], [fx + 0.85, 27.7, fz + 0.95], uv_fang))
    # Front central premaxillary fangs
    e.append(_armor_box([6.45, 25.7, -2.1], [7.3, 27.7, -1.25], uv_fang))
    e.append(_armor_box([8.7, 25.7, -2.1], [9.55, 27.7, -1.25], uv_fang))

    # Chestplate Dorsal Osteoderm Spines (4 staggered crests down the back +Z)
    uv_spine = _auv(97, 1, 127, 21)
    for idx, sy in enumerate((21.8, 18.8, 15.8, 13.0)):
        sz_to = 13.2 if idx < 2 else 12.4
        e.append(_armor_box([7.1, sy, 10.2], [8.9, sy + 2.2, sz_to], uv_spine,
                            rot={"origin": [8.0, sy + 1.0, 10.4], "axis": "x", "angle": -22.5}))

    # Spiked Shoulder Pauldrons & Claw Bracers
    uv_pauldron = _auv(1, 33, 31, 49)
    uv_bracer = _auv(1, 51, 31, 63)
    e.append(_armor_box([-1.8, 20.8, 5.2], [4.0, 25.0, 10.8], uv_pauldron, rot={"origin": [3.5, 23.5, 8.0], "axis": "z", "angle": 22.5}))
    e.append(_armor_box([12.0, 20.8, 5.2], [17.8, 25.0, 10.8], uv_pauldron, rot={"origin": [12.5, 23.5, 8.0], "axis": "z", "angle": -22.5}))
    e.append(_armor_box([-1.1, 13.2, 5.4], [4.1, 16.5, 10.6], uv_bracer))
    e.append(_armor_box([11.9, 13.2, 5.4], [17.1, 16.5, 10.6], uv_bracer))

    # Legging Knee Plates & 3D Reptile Boot Claws
    uv_knee = _auv(33, 33, 63, 49)
    uv_claw = _auv(33, 51, 49, 63)
    e.append(_armor_box([4.2, 5.5, 4.9], [7.6, 8.2, 6.2], uv_knee))
    e.append(_armor_box([8.4, 5.5, 4.9], [11.8, 8.2, 6.2], uv_knee))
    for lx in (4.1, 5.4, 6.7, 8.3, 9.6, 10.9):
        e.append(_armor_box([lx, 0.0, 3.3], [lx + 0.9, 1.6, 5.9], uv_claw))

    model = {
        "textures": {"tex": rid("models/armor/dino_hide_3d"), "particle": rid("item/dino_hide_helmet")},
        "elements": e,
    }
    groups = [
        ("helmet_trex_snout_fangs", [0] + list(range(6, 18)), [8, 28, 8]),
        ("chestplate_spines_pauldrons", [1, 2, 3] + list(range(18, 26)), [8, 18, 8]),
        ("leggings_and_claw_boots", [4, 5] + list(range(26, len(e))), [8, 6, 8]),
    ]
    return model, groups


def build_mammoth_fur_armor_3d_model() -> tuple[dict, list]:
    """Full 3D Mammoth Fur & Dual Curved Ivory Tusk biped armor mannequin for .bbmodel & preview."""
    e = []
    # Base Biped Silhouette
    e.append(_armor_box([3.3, 23.5, 3.3], [12.7, 32.7, 12.7], _std_biped_uv_faces(0, 0, 8, 8, 8)))  # Hood
    e.append(_armor_box([3.6, 12.0, 5.4], [12.4, 24.0, 10.6], _std_biped_uv_faces(16, 16, 8, 12, 4)))  # Parka
    e.append(_armor_box([-0.7, 12.0, 5.6], [3.6, 24.0, 10.4], _std_biped_uv_faces(40, 16, 4, 12, 4)))  # R Arm
    e.append(_armor_box([12.4, 12.0, 5.6], [16.7, 24.0, 10.4], _std_biped_uv_faces(40, 16, 4, 12, 4)))  # L Arm
    e.append(_armor_box([3.6, 0.0, 5.6], [8.0, 12.0, 10.4], _std_biped_uv_faces(0, 16, 4, 12, 4)))  # R Leg
    e.append(_armor_box([8.0, 0.0, 5.6], [12.4, 12.0, 10.4], _std_biped_uv_faces(0, 16, 4, 12, 4)))  # L Leg

    # Shaggy Mammoth Hood Crest + Ear Flaps
    uv_crown = _auv(65, 1, 95, 10)
    uv_trim = _auv(65, 12, 95, 15)
    uv_tusk = _auv(65, 17, 83, 31)
    uv_bronze = _auv(85, 17, 95, 31)
    e.append(_armor_box([4.5, 32.3, 4.2], [11.5, 34.4, 11.8], uv_crown))
    e.append(_armor_box([3.8, 30.8, 2.5], [12.2, 32.6, 4.2], uv_trim))  # Plush cream brow ruff
    e.append(_armor_box([2.3, 24.0, 4.4], [3.5, 29.2, 8.8], uv_crown, rot={"origin": [3.3, 27.5, 6.6], "axis": "z", "angle": 22.5}))
    e.append(_armor_box([12.5, 24.0, 4.4], [13.7, 29.2, 8.8], uv_crown, rot={"origin": [12.7, 27.5, 6.6], "axis": "z", "angle": -22.5}))

    # TWO BOLD MULTI-SEGMENT CURVED IVORY TUSKS protruding in front of helmet!
    for side in (-1, 1):
        cx = lambda off: 8.0 + side * off
        xp = lambda a, b: (min(cx(a), cx(b)), max(cx(a), cx(b)))
        # 1. Bronze socket collar on cheek
        x0, x1 = xp(4.3, 6.2)
        e.append(_armor_box([x0, 24.1, 1.9], [x1, 26.1, 4.6], uv_bronze))
        # 2. Tusk base extending forward & slightly down
        x0, x1 = xp(4.5, 6.1)
        e.append(_armor_box([x0, 22.9, -0.9], [x1, 24.8, 2.3], uv_tusk,
                            rot={"origin": [cx(5.3), 24.2, 2.0], "axis": "x", "angle": 22.5}))
        # 3. Tusk mid curve sweeping forward & upward (overlapping base cleanly)
        x0, x1 = xp(4.7, 6.3)
        e.append(_armor_box([x0, 22.8, -3.5], [x1, 25.6, -0.3], uv_tusk,
                            rot={"origin": [cx(5.5), 23.6, -0.7], "axis": "x", "angle": -22.5}))
        # 4. Tusk upward-inward curved ivory tip (overlapping mid cleanly)
        x0, x1 = xp(4.3, 5.7)
        e.append(_armor_box([x0, 24.6, -3.5], [x1, 29.2, -1.7], uv_tusk,
                            rot={"origin": [cx(5.0), 25.0, -2.6], "axis": "z", "angle": side * 22.5}))

    # Thick Shaggy Fur Cloak Collar + Bone Clasps + Fur Pauldrons & Bracers
    uv_cloak = _auv(97, 1, 127, 21)
    uv_clasp = _auv(97, 23, 127, 31)
    uv_pauldron = _auv(1, 33, 31, 49)
    uv_cuff = _auv(1, 51, 31, 63)
    e.append(_armor_box([2.2, 20.5, 4.6], [13.8, 24.4, 11.8], uv_cloak))
    e.append(_armor_box([3.2, 16.5, 10.4], [12.8, 22.5, 12.2], uv_cloak, rot={"origin": [8, 22, 10.6], "axis": "x", "angle": 22.5}))
    e.append(_armor_box([6.6, 20.0, 4.4], [9.4, 22.4, 5.6], uv_clasp))
    e.append(_armor_box([-1.8, 20.8, 5.0], [3.8, 25.0, 11.0], uv_pauldron, rot={"origin": [3.4, 23.5, 8.0], "axis": "z", "angle": 22.5}))
    e.append(_armor_box([12.2, 20.8, 5.0], [17.8, 25.0, 11.0], uv_pauldron, rot={"origin": [12.6, 23.5, 8.0], "axis": "z", "angle": -22.5}))
    e.append(_armor_box([-1.2, 13.0, 5.3], [4.0, 16.5, 10.7], uv_cuff))
    e.append(_armor_box([12.0, 13.0, 5.3], [17.2, 16.5, 10.7], uv_cuff))

    # Fur Greaves & Wide Cream-Trimmed Snow Boots
    uv_greave = _auv(33, 33, 63, 49)
    uv_sole = _auv(33, 51, 63, 63)
    e.append(_armor_box([3.4, 5.0, 5.0], [8.0, 8.4, 10.8], uv_greave))
    e.append(_armor_box([8.0, 5.0, 5.0], [12.6, 8.4, 10.8], uv_greave))
    e.append(_armor_box([3.2, 0.0, 4.0], [7.9, 3.6, 10.8], uv_sole))
    e.append(_armor_box([8.1, 0.0, 4.0], [12.8, 3.6, 10.8], uv_sole))

    model = {
        "textures": {"tex": rid("models/armor/mammoth_fur_3d"), "particle": rid("item/mammoth_fur_helmet")},
        "elements": e,
    }
    groups = [
        ("hood_and_curved_tusks", [0] + list(range(6, 18)), [8, 28, 8]),
        ("fur_cloak_and_pauldrons", [1, 2, 3] + list(range(18, 25)), [8, 19, 8]),
        ("greaves_and_snow_boots", [4, 5] + list(range(25, len(e))), [8, 6, 8]),
    ]
    return model, groups


def _armor_model_quads(model_json: dict, tex_arr: np.ndarray):
    """Build quads supporting non-square 128x64 armor UV textures."""
    th, tw, _ = tex_arr.shape
    quads = []
    for el in model_json["elements"]:
        x0, y0, z0 = el["from"]
        x1, y1, z1 = el["to"]
        rot = json.loads(json.dumps(el["rotation"])) if "rotation" in el else None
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
        from generate_lab_art import _rot_vec
        for fname, fdata in el["faces"].items():
            pts = [_rot_vec(v, rot) for v in face_verts[fname]]
            p0, p1, p2, p3 = pts
            n = np.cross(p3 - p0, p1 - p0)
            nl = np.linalg.norm(n)
            if nl < 1e-8:
                continue
            n /= nl
            u0 = fdata["uv"][0] * (tw / 16.0)
            v0 = fdata["uv"][1] * (th / 16.0)
            u1 = fdata["uv"][2] * (tw / 16.0)
            v1 = fdata["uv"][3] * (th / 16.0)
            uvs = [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]
            quads.append((pts, uvs, n, True, False))
    return quads


def write_armor_3d_preview(dino_model, dino_tex, mammoth_model, mammoth_tex, out_path: Path):
    """Render Front, 3/4 Left, 3/4 Right, Back, Helmet Closeup, and 128x64 UV sheets for both 3D armor sets."""
    W, H = 1284, 930
    sheet = Image.new("RGBA", (W, H), (14, 18, 26, 255))
    d = ImageDraw.Draw(sheet)

    ft = ImageFont.truetype("C:/Windows/Fonts/segoeuib.ttf", 22) if Path("C:/Windows/Fonts/segoeuib.ttf").exists() else ImageFont.load_default()
    fh = ImageFont.truetype("C:/Windows/Fonts/segoeuib.ttf", 15) if Path("C:/Windows/Fonts/segoeuib.ttf").exists() else ImageFont.load_default()
    fs = ImageFont.truetype("C:/Windows/Fonts/segoeui.ttf", 11) if Path("C:/Windows/Fonts/segoeui.ttf").exists() else ImageFont.load_default()

    d.text((22, 18), "DINOWORLD — 3D SCULPTED SPECIES ARMOR SHOWCASE (128×64 UV MANNEQUINS)", font=ft, fill=(242, 246, 255, 255))
    d.text((22, 46), "T-Rex Fang & Osteoderm Armor (dino_hide_3d.png)  •  Woolly Mammoth Dual-Tusk Fur Armor (mammoth_fur_3d.png)", font=fs, fill=(154, 174, 198, 255))

    sets = [
        ("1. DINO HIDE EXPEDITION ARMOR — T-Rex Snout, White Fangs, Dorsal Spines & Boot Claws", dino_model, dino_tex, 78),
        ("2. MAMMOTH FUR WINTER ARMOR — Shaggy Hood, Curved Twin Ivory Tusks & Fur Cloak", mammoth_model, mammoth_tex, 496),
    ]
    angles = [
        ((0.0, 0.16, -0.98), "Front"),
        ((-0.62, 0.30, -0.78), "3/4 Front-Left"),
        ((0.62, 0.30, -0.78), "3/4 Front-Right"),
        ((0.55, 0.25, 0.80), "3/4 Back-Spines/Cloak"),
    ]

    for title, mjson, tex_im, y0 in sets:
        d.rounded_rectangle((22, y0, W - 22, y0 + 398), radius=12, fill=(24, 30, 41, 255), outline=(66, 82, 104, 255), width=2)
        d.text((38, y0 + 12), title, font=fh, fill=(135, 232, 224, 255))

        tex_arr = np.array(tex_im.convert("RGBA"), dtype=np.uint8)
        quads = _armor_model_quads(mjson, tex_arr)
        # Head-only closeup quads (helmet + snout/tusks)
        head_only = {"elements": [el for el in mjson["elements"] if el["from"][1] >= 22.5 and el["from"][0] >= 1.5 and el["to"][0] <= 14.5]}
        head_quads = _armor_model_quads(head_only, tex_arr)

        for idx, (cam, lbl) in enumerate(angles):
            bx = 38 + idx * 194
            by = y0 + 42
            d.rounded_rectangle((bx, by, bx + 184, by + 236), radius=8, fill=(17, 22, 30, 255), outline=(48, 60, 76, 255))
            ren = render_mc_block_model(quads, tex_arr, cam, out_size=172, ss=2)
            sheet.alpha_composite(ren, (bx + 6, by + 18))
            d.text((bx + 92, by + 220), lbl, font=fs, fill=(145, 162, 184, 255), anchor="mm")

        # Helmet Closeup + 128x64 UV Sheet on the right
        hx, hy = 814, y0 + 42
        d.rounded_rectangle((hx, hy, hx + 190, hy + 236), radius=8, fill=(17, 22, 30, 255), outline=(72, 92, 116, 255))
        hren = render_mc_block_model(head_quads, tex_arr, (-0.48, 0.22, -0.85), out_size=172, ss=2)
        sheet.alpha_composite(hren, (hx + 9, hy + 18))
        d.text((hx + 95, hy + 220), "Helmet Closeup", font=fs, fill=(245, 200, 110, 255), anchor="mm")

        ux, uy = 1018, y0 + 42
        d.rounded_rectangle((ux, uy, ux + 230, uy + 236), radius=8, fill=(17, 22, 30, 255), outline=(48, 60, 76, 255))
        d.text((ux + 115, uy + 18), "128×64 3D UV Sheet", font=fs, fill=(145, 162, 184, 255), anchor="mm")
        # 128x64 scaled to 208x104 inside box
        sheet.alpha_composite(tex_im.resize((208, 104), Image.NEAREST), (ux + 11, uy + 58))
        d.rectangle((ux + 10, uy + 57, ux + 219, uy + 162), outline=(64, 78, 98, 255))

        # Bottom caption bar inside card
        d.text((38, y0 + 292), "Regions: (0,0)..(64,32) Biped Base  |  (64,0)..(96,16) Snout/Crown  |  (64,16)..(96,32) Fangs/Tusks  |  (96,0)..(128,32) Spines/Cloak  |  (0..64,32..64) Pauldrons/Claws/Boots", font=fs, fill=(165, 182, 204, 255))

        # Also show the 4 redesigned 16x16 icons for this set cleanly below
        prefix = "dino_hide" if "DINO" in title else "mammoth_fur"
        for slot_i, slot in enumerate(("helmet", "chestplate", "leggings", "boots")):
            ix = 38 + slot_i * 156
            iy = y0 + 318
            d.rounded_rectangle((ix, iy, ix + 146, iy + 64), radius=6, fill=(19, 25, 34, 255), outline=(52, 66, 84, 255))
            icon_im = Image.open(ASSET / f"textures/item/{prefix}_{slot}.png").convert("RGBA")
            sheet.alpha_composite(icon_im.resize((48, 48), Image.NEAREST), (ix + 8, iy + 8))
            d.text((ix + 64, iy + 26), slot.title(), font=fs, fill=(210, 224, 240, 255))

    out_path.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(out_path)
    print(f"Saved 3D armor showcase to {out_path} ({sheet.size[0]}x{sheet.size[1]})")


def build_mammoth_fur_armor_layers() -> tuple[Image.Image, Image.Image]:
    """Build standard 64x32 mammoth_fur_layer_1.png and mammoth_fur_layer_2.png."""
    F = "#6B432B"
    F_HI = "#946242"
    F_LO = "#452818"
    EDGE = "#24130A"
    CREAM = "#EADCC0"
    CREAM_HI = "#FFF9EB"
    BRONZE = "#C98D32"

    # --- LAYER 1 ---
    l1 = Image.new("RGBA", (64, 32), (0, 0, 0, 0))
    # Helmet hood
    _fill_rect_rgba(l1, 8, 0, 16, 8, F)
    _fill_rect_rgba(l1, 9, 1, 15, 7, F_HI)
    _fill_rect_rgba(l1, 0, 8, 32, 13, F)
    _fill_rect_rgba(l1, 7, 8, 17, 10, CREAM)  # plush cream fleece brow ruff
    _fill_rect_rgba(l1, 8, 8, 16, 9, CREAM_HI)
    for x in (9, 10, 13, 14):
        l1.putpixel((x, 11), (0, 0, 0, 0))
        l1.putpixel((x, 12), (0, 0, 0, 0))
    for x in (2, 3, 20, 21):
        l1.putpixel((x, 10), _rgba(CREAM_HI))
        l1.putpixel((x, 11), _rgba(BRONZE))
    _fill_rect_rgba(l1, 24, 12, 32, 14, F_LO)
    for x in range(1, 31, 3):
        l1.putpixel((x, 9 if x >= 18 else 10), _rgba(F_LO))
        l1.putpixel((x, 4 if 8 <= x < 16 else 8), _rgba(F_HI))

    # Chestplate winter parka
    _fill_rect_rgba(l1, 20, 16, 28, 20, CREAM)
    _fill_rect_rgba(l1, 22, 16, 26, 20, (0, 0, 0, 0))
    _fill_rect_rgba(l1, 16, 20, 40, 29, F)
    for sx in range(17, 39, 2):
        for sy in range(22, 27, 2):
            l1.putpixel((sx, sy), _rgba(F_HI if (sx + sy) % 4 == 0 else F_LO))
    _fill_rect_rgba(l1, 20, 20, 28, 22, CREAM)  # fleece collar
    _fill_rect_rgba(l1, 23, 22, 25, 27, F_LO)
    for py in (22, 24, 26):
        l1.putpixel((23, py), _rgba(CREAM_HI))
        l1.putpixel((24, py), _rgba(BRONZE))
    _fill_rect_rgba(l1, 16, 27, 40, 29, CREAM)  # fleece lower trim
    _fill_rect_rgba(l1, 21, 29, 27, 31, F_LO)

    # Arms (fur sleeves + cream cuffs)
    _fill_rect_rgba(l1, 44, 16, 48, 20, F_HI)
    _fill_rect_rgba(l1, 40, 20, 56, 27, F)
    _fill_rect_rgba(l1, 40, 27, 56, 29, CREAM)

    # Boots (cream fleece cuffs + dark fur/hide boots)
    _fill_rect_rgba(l1, 8, 16, 12, 20, F_LO)
    _fill_rect_rgba(l1, 0, 26, 16, 28, CREAM)
    _fill_rect_rgba(l1, 0, 28, 16, 31, F_LO)
    _fill_rect_rgba(l1, 0, 31, 16, 32, EDGE)
    _fill_rect_rgba(l1, 5, 28, 7, 29, BRONZE)

    # --- LAYER 2 ---
    l2 = Image.new("RGBA", (64, 32), (0, 0, 0, 0))
    _fill_rect_rgba(l2, 4, 16, 8, 20, F_LO)
    _fill_rect_rgba(l2, 0, 20, 16, 29, F)
    _fill_rect_rgba(l2, 0, 25, 16, 27, CREAM)  # fleece knee wrap
    _fill_rect_rgba(l2, 0, 28, 16, 29, F_LO)
    _fill_rect_rgba(l2, 16, 27, 40, 32, F_LO)
    _fill_rect_rgba(l2, 16, 27, 40, 29, CREAM)  # braided cream belt
    _fill_rect_rgba(l2, 23, 27, 25, 29, BRONZE)

    return l1, l2


# ==============================================================================
# 128x64 3D ARMOR TEXTURES, .BBMODEL MANNEQUINS & 3D ARMOR SHOWCASE PREVIEW
# ==============================================================================

def _tex_rect(im: Image.Image, x0: int, y0: int, x1: int, y1: int, base, hi=None, lo=None, pattern=None):
    _fill_rect_rgba(im, x0, y0, x1, y1, base)
    if hi:
        _fill_rect_rgba(im, x0, y0, x1, min(y1, y0 + 2), hi)
    if lo:
        _fill_rect_rgba(im, x0, max(y0, y1 - 2), x1, y1, lo)
    if pattern == "scales" and hi and lo:
        for py in range(y0 + 1, y1 - 1, 2):
            for px in range(x0 + (py % 4 == 0), x1 - 1, 3):
                im.putpixel((px, py), _rgba(lo))
                if px + 1 < x1:
                    im.putpixel((px + 1, py), _rgba(hi))
    elif pattern == "fur" and hi and lo:
        for py in range(y0 + 1, y1 - 1, 2):
            for px in range(x0 + (py % 3), x1 - 1, 2):
                im.putpixel((px, py), _rgba(hi if (px + py) % 4 == 0 else lo))
    elif pattern == "teeth" and hi and lo:
        for px in range(x0, x1, 2):
            for py in range(y0, y1):
                im.putpixel((px, py), _rgba(hi if py > y0 + 3 else lo))


def build_dino_hide_3d_texture(l1: Image.Image, l2: Image.Image) -> Image.Image:
    """Build 128x64 3D armor texture matching DinoArmorClient's shared UV layout."""
    G = "#367D4E"
    G_HI = "#5DB572"
    G_LO = "#204F30"
    EDGE = "#13291B"
    LEATH = "#6D5632"
    LEATH_LO = "#47371E"
    AMBER = "#E3A42B"
    AMBER_HI = "#FFE27D"
    WHITE = "#F7F3E6"
    IVORY = "#D6CEB8"

    tex = Image.new("RGBA", (128, 64), (0, 0, 0, 0))
    # (0,0)..(64,32): Base biped armor (merge layer_1 + legging upper leg into 0..16,20..26)
    tex.alpha_composite(l1, (0, 0))
    leg_crop = l2.crop((0, 16, 16, 26))
    tex.alpha_composite(leg_crop, (0, 16))
    # Hat overlay (32..64, 0..16): subtle amber brow & temple scale trim
    _tex_rect(tex, 32, 8, 64, 11, G_HI, AMBER_HI, G_LO, pattern="scales")
    for ex in (41, 42, 45, 46):
        tex.putpixel((ex, 10), _rgba(AMBER_HI))

    # (64,0)..(96,16): T-Rex snout scales (64..96, 0..11) + golden-amber brow ridge (64..96, 11..16)
    _tex_rect(tex, 64, 0, 96, 11, G, G_HI, G_LO, pattern="scales")
    _fill_rect_rgba(tex, 74, 3, 76, 5, EDGE)  # nostril dark dimples
    _fill_rect_rgba(tex, 82, 3, 84, 5, EDGE)
    _tex_rect(tex, 64, 11, 96, 16, AMBER, AMBER_HI, LEATH_LO, pattern="scales")

    # (64,16)..(96,32): Sharp white T-Rex teeth/fangs (64..84, 16..32) + jaw gum/amber trim (84..96, 16..32)
    _tex_rect(tex, 64, 16, 84, 32, WHITE, "#FFFFFF", IVORY, pattern="teeth")
    _tex_rect(tex, 84, 16, 96, 32, G_LO, AMBER, EDGE, pattern="scales")

    # (96,0)..(128,32): Osteoderm dorsal spines (96..128, 0..22) + neck armor scales (96..128, 22..32)
    _tex_rect(tex, 96, 0, 128, 22, G_LO, AMBER_HI, EDGE, pattern="scales")
    _fill_rect_rgba(tex, 108, 0, 116, 22, AMBER)
    _tex_rect(tex, 96, 22, 128, 32, G, G_HI, LEATH_LO, pattern="scales")

    # (0,32)..(32,64): Shoulder pauldrons (0..32, 32..50) + claw gauntlet bracers (0..32, 50..64)
    _tex_rect(tex, 0, 32, 32, 50, G, G_HI, G_LO, pattern="scales")
    _fill_rect_rgba(tex, 0, 46, 32, 49, AMBER)
    _tex_rect(tex, 0, 50, 32, 64, LEATH, AMBER_HI, LEATH_LO)

    # (32,32)..(64,64): Knee armor plates (32..64, 32..50) + 3D ivory boot claws & dark soles (32..64, 50..64)
    _tex_rect(tex, 32, 32, 64, 50, G, G_HI, G_LO, pattern="scales")
    _fill_rect_rgba(tex, 32, 46, 64, 49, LEATH)
    _tex_rect(tex, 32, 50, 50, 64, WHITE, "#FFFFFF", IVORY, pattern="teeth")
    _tex_rect(tex, 50, 50, 64, 64, LEATH_LO, LEATH, EDGE)

    return tex


def build_mammoth_fur_3d_texture(l1: Image.Image, l2: Image.Image) -> Image.Image:
    """Build 128x64 3D armor texture matching DinoArmorClient's shared UV layout."""
    F = "#6B432B"
    F_HI = "#946242"
    F_LO = "#452818"
    EDGE = "#24130A"
    CREAM = "#EADCC0"
    CREAM_HI = "#FFF9EB"
    BRONZE = "#C98D32"
    BRONZE_HI = "#F2C166"
    IVORY = "#FAF4E4"
    IVORY_LO = "#CFC1A3"

    tex = Image.new("RGBA", (128, 64), (0, 0, 0, 0))
    tex.alpha_composite(l1, (0, 0))
    tex.alpha_composite(l2.crop((0, 16, 16, 26)), (0, 16))
    # Hat overlay (32..64, 0..16): thick cream fleece brow hood edge
    _tex_rect(tex, 32, 7, 64, 10, CREAM, CREAM_HI, F_LO, pattern="fur")

    # (64,0)..(96,16): Mammoth shaggy crown (64..96, 0..11) + cream ear/cheek fleece trim (64..96, 11..16)
    _tex_rect(tex, 64, 0, 96, 11, F, F_HI, F_LO, pattern="fur")
    _tex_rect(tex, 64, 11, 96, 16, CREAM, CREAM_HI, F_LO, pattern="fur")

    # (64,16)..(96,32): Curved ivory tusks (64..84, 16..32) + bronze tusk collars (84..96, 16..32)
    _tex_rect(tex, 64, 16, 84, 32, IVORY, "#FFFFFF", IVORY_LO)
    for gy in (19, 24, 29):
        _fill_rect_rgba(tex, 64, gy, 84, gy + 1, IVORY_LO)
    _tex_rect(tex, 84, 16, 96, 32, BRONZE, BRONZE_HI, EDGE)
    _fill_rect_rgba(tex, 86, 18, 88, 20, EDGE)
    _fill_rect_rgba(tex, 92, 26, 94, 28, EDGE)

    # (96,0)..(128,32): Thick shaggy fur cloak collar (96..128, 0..22) + bone clasps (96..128, 22..32)
    _tex_rect(tex, 96, 0, 128, 22, F, CREAM_HI, F_LO, pattern="fur")
    _fill_rect_rgba(tex, 96, 16, 128, 22, CREAM)
    _tex_rect(tex, 96, 22, 128, 32, BRONZE, IVORY, F_LO)

    # (0,32)..(32,64): Fur pauldrons (0..32, 32..50) + bone-studded bracer cuffs (0..32, 50..64)
    _tex_rect(tex, 0, 32, 32, 50, F, F_HI, F_LO, pattern="fur")
    _fill_rect_rgba(tex, 0, 45, 32, 50, CREAM)
    _tex_rect(tex, 0, 50, 32, 64, CREAM, CREAM_HI, BRONZE)

    # (32,32)..(64,64): Shaggy fur knee greaves (32..64, 32..50) + winter snow-boot soles (32..64, 50..64)
    _tex_rect(tex, 32, 32, 64, 50, F, CREAM, F_LO, pattern="fur")
    _tex_rect(tex, 32, 50, 64, 64, F_LO, CREAM, EDGE)

    return tex


def _auv(px0: float, py0: float, px1: float, py1: float) -> list[float]:
    """Convert pixel coordinates in 128x64 sheet to Minecraft [0..16] UV units."""
    return [round(px0 / 8.0, 4), round(py0 / 4.0, 4), round(px1 / 8.0, 4), round(py1 / 4.0, 4)]


def _armor_box(frm, to, face_uvs, rot=None):
    if isinstance(face_uvs, list):
        faces = {d: {"texture": "#tex", "uv": face_uvs} for d in ("north", "south", "east", "west", "up", "down")}
    else:
        faces = {d: {"texture": "#tex", "uv": uv} for d, uv in face_uvs.items()}
    return _gelem(frm, to, faces, rot=rot)


def _std_biped_uv_faces(u, v, w, h, d):
    return {
        "up": _auv(u + d, v, u + d + w, v + d),
        "down": _auv(u + d + w, v, u + d + 2 * w, v + d),
        "west": _auv(u, v + d, u + d, v + d + h),
        "north": _auv(u + d, v + d, u + d + w, v + d + h),
        "east": _auv(u + d + w, v + d, u + 2 * d + w, v + d + h),
        "south": _auv(u + 2 * d + w, v + d, u + 2 * d + 2 * w, v + d + h),
    }


def build_dino_hide_armor_3d_model() -> tuple[dict, list]:
    """Full 3D T-Rex fang & dorsal-spine biped armor mannequin for .bbmodel & preview."""
    e = []
    # Base Biped Silhouette (Y=0..32, centered X=8, Z=8, facing North -Z)
    e.append(_armor_box([3.5, 23.5, 3.5], [12.5, 32.5, 12.5], _std_biped_uv_faces(0, 0, 8, 8, 8)))  # Head
    e.append(_armor_box([3.8, 12.0, 5.6], [12.2, 24.0, 10.4], _std_biped_uv_faces(16, 16, 8, 12, 4)))  # Body
    e.append(_armor_box([-0.5, 12.0, 5.8], [3.8, 24.0, 10.2], _std_biped_uv_faces(40, 16, 4, 12, 4)))  # Right Arm
    e.append(_armor_box([12.2, 12.0, 5.8], [16.5, 24.0, 10.2], _std_biped_uv_faces(40, 16, 4, 12, 4)))  # Left Arm
    e.append(_armor_box([3.8, 0.0, 5.8], [8.0, 12.0, 10.2], _std_biped_uv_faces(0, 16, 4, 12, 4)))  # Right Leg
    e.append(_armor_box([8.0, 0.0, 5.8], [12.2, 12.0, 10.2], _std_biped_uv_faces(0, 16, 4, 12, 4)))  # Left Leg

    # T-Rex Helmet Sculpted Snout, Brow Ridges, Cheek Jaw & 6 White Fangs
    uv_snout = _auv(65, 1, 95, 10)
    uv_brow = _auv(65, 12, 95, 15)
    uv_fang = _auv(65, 17, 83, 31)
    uv_jaw = _auv(85, 17, 95, 31)
    e.append(_armor_box([5.0, 27.6, -2.0], [11.0, 31.4, 4.2], uv_snout))  # Protruding T-Rex snout
    e.append(_armor_box([6.0, 31.2, -1.5], [10.0, 32.6, 5.5], uv_snout))  # Nasal ridge crest
    # Flared golden-amber brow horns
    e.append(_armor_box([3.2, 31.2, 0.5], [5.4, 33.2, 5.5], uv_brow, rot={"origin": [4.3, 31.5, 3.0], "axis": "z", "angle": 22.5}))
    e.append(_armor_box([10.6, 31.2, 0.5], [12.8, 33.2, 5.5], uv_brow, rot={"origin": [11.7, 31.5, 3.0], "axis": "z", "angle": -22.5}))
    # Lower jaw cheek frames
    e.append(_armor_box([3.1, 23.6, 1.0], [4.2, 27.6, 6.5], uv_jaw))
    e.append(_armor_box([11.8, 23.6, 1.0], [12.9, 27.6, 6.5], uv_jaw))
    # 6 sharp downward-pointing white T-Rex fangs along upper snout rim
    for fx, fz in ((5.15, -1.7), (10.0, -1.7), (5.1, 0.2), (10.05, 0.2), (5.15, 2.1), (10.0, 2.1)):
        e.append(_armor_box([fx, 25.4, fz], [fx + 0.85, 27.7, fz + 0.95], uv_fang))
    # Front central premaxillary fangs
    e.append(_armor_box([6.45, 25.7, -2.1], [7.3, 27.7, -1.25], uv_fang))
    e.append(_armor_box([8.7, 25.7, -2.1], [9.55, 27.7, -1.25], uv_fang))

    # Chestplate Dorsal Osteoderm Spines (4 staggered crests down the back +Z)
    uv_spine = _auv(97, 1, 127, 21)
    for idx, sy in enumerate((21.8, 18.8, 15.8, 13.0)):
        sz_to = 13.2 if idx < 2 else 12.4
        e.append(_armor_box([7.1, sy, 10.2], [8.9, sy + 2.2, sz_to], uv_spine,
                            rot={"origin": [8.0, sy + 1.0, 10.4], "axis": "x", "angle": -22.5}))

    # Spiked Shoulder Pauldrons & Claw Bracers
    uv_pauldron = _auv(1, 33, 31, 49)
    uv_bracer = _auv(1, 51, 31, 63)
    e.append(_armor_box([-1.8, 20.8, 5.2], [4.0, 25.0, 10.8], uv_pauldron, rot={"origin": [3.5, 23.5, 8.0], "axis": "z", "angle": 22.5}))
    e.append(_armor_box([12.0, 20.8, 5.2], [17.8, 25.0, 10.8], uv_pauldron, rot={"origin": [12.5, 23.5, 8.0], "axis": "z", "angle": -22.5}))
    e.append(_armor_box([-1.1, 13.2, 5.4], [4.1, 16.5, 10.6], uv_bracer))
    e.append(_armor_box([11.9, 13.2, 5.4], [17.1, 16.5, 10.6], uv_bracer))

    # Legging Knee Plates & 3D Reptile Boot Claws
    uv_knee = _auv(33, 33, 63, 49)
    uv_claw = _auv(33, 51, 49, 63)
    e.append(_armor_box([4.2, 5.5, 4.9], [7.6, 8.2, 6.2], uv_knee))
    e.append(_armor_box([8.4, 5.5, 4.9], [11.8, 8.2, 6.2], uv_knee))
    for lx in (4.1, 5.4, 6.7, 8.3, 9.6, 10.9):
        e.append(_armor_box([lx, 0.0, 3.3], [lx + 0.9, 1.6, 5.9], uv_claw))

    model = {
        "textures": {"tex": rid("models/armor/dino_hide_3d"), "particle": rid("item/dino_hide_helmet")},
        "elements": e,
    }
    groups = [
        ("helmet_trex_snout_fangs", [0] + list(range(6, 18)), [8, 28, 8]),
        ("chestplate_spines_pauldrons", [1, 2, 3] + list(range(18, 26)), [8, 18, 8]),
        ("leggings_and_claw_boots", [4, 5] + list(range(26, len(e))), [8, 6, 8]),
    ]
    return model, groups


def build_mammoth_fur_armor_3d_model() -> tuple[dict, list]:
    """Full 3D Mammoth Fur & Dual Curved Ivory Tusk biped armor mannequin for .bbmodel & preview."""
    e = []
    # Base Biped Silhouette
    e.append(_armor_box([3.3, 23.5, 3.3], [12.7, 32.7, 12.7], _std_biped_uv_faces(0, 0, 8, 8, 8)))  # Hood
    e.append(_armor_box([3.6, 12.0, 5.4], [12.4, 24.0, 10.6], _std_biped_uv_faces(16, 16, 8, 12, 4)))  # Parka
    e.append(_armor_box([-0.7, 12.0, 5.6], [3.6, 24.0, 10.4], _std_biped_uv_faces(40, 16, 4, 12, 4)))  # R Arm
    e.append(_armor_box([12.4, 12.0, 5.6], [16.7, 24.0, 10.4], _std_biped_uv_faces(40, 16, 4, 12, 4)))  # L Arm
    e.append(_armor_box([3.6, 0.0, 5.6], [8.0, 12.0, 10.4], _std_biped_uv_faces(0, 16, 4, 12, 4)))  # R Leg
    e.append(_armor_box([8.0, 0.0, 5.6], [12.4, 12.0, 10.4], _std_biped_uv_faces(0, 16, 4, 12, 4)))  # L Leg

    # Shaggy Mammoth Hood Crest + Ear Flaps
    uv_crown = _auv(65, 1, 95, 10)
    uv_trim = _auv(65, 12, 95, 15)
    uv_tusk = _auv(65, 17, 83, 31)
    uv_bronze = _auv(85, 17, 95, 31)
    e.append(_armor_box([4.5, 32.3, 4.2], [11.5, 34.4, 11.8], uv_crown))
    e.append(_armor_box([3.8, 30.8, 2.5], [12.2, 32.6, 4.2], uv_trim))  # Plush cream brow ruff
    e.append(_armor_box([2.3, 24.0, 4.4], [3.5, 29.2, 8.8], uv_crown, rot={"origin": [3.3, 27.5, 6.6], "axis": "z", "angle": 22.5}))
    e.append(_armor_box([12.5, 24.0, 4.4], [13.7, 29.2, 8.8], uv_crown, rot={"origin": [12.7, 27.5, 6.6], "axis": "z", "angle": -22.5}))

    # TWO BOLD MULTI-SEGMENT CURVED IVORY TUSKS protruding in front of helmet!
    for side in (-1, 1):
        cx = lambda off: 8.0 + side * off
        xp = lambda a, b: (min(cx(a), cx(b)), max(cx(a), cx(b)))
        # 1. Bronze socket collar on cheek
        x0, x1 = xp(4.3, 6.2)
        e.append(_armor_box([x0, 24.1, 1.9], [x1, 26.1, 4.6], uv_bronze))
        # 2. Tusk base extending forward & slightly down
        x0, x1 = xp(4.5, 6.1)
        e.append(_armor_box([x0, 22.9, -0.9], [x1, 24.8, 2.3], uv_tusk,
                            rot={"origin": [cx(5.3), 24.2, 2.0], "axis": "x", "angle": 22.5}))
        # 3. Tusk mid curve sweeping forward & upward (overlapping base cleanly)
        x0, x1 = xp(4.7, 6.3)
        e.append(_armor_box([x0, 22.8, -3.5], [x1, 25.6, -0.3], uv_tusk,
                            rot={"origin": [cx(5.5), 23.6, -0.7], "axis": "x", "angle": -22.5}))
        # 4. Tusk upward-inward curved ivory tip (overlapping mid cleanly)
        x0, x1 = xp(4.3, 5.7)
        e.append(_armor_box([x0, 24.6, -3.5], [x1, 29.2, -1.7], uv_tusk,
                            rot={"origin": [cx(5.0), 25.0, -2.6], "axis": "z", "angle": side * 22.5}))

    # Thick Shaggy Fur Cloak Collar + Bone Clasps + Fur Pauldrons & Bracers
    uv_cloak = _auv(97, 1, 127, 21)
    uv_clasp = _auv(97, 23, 127, 31)
    uv_pauldron = _auv(1, 33, 31, 49)
    uv_cuff = _auv(1, 51, 31, 63)
    e.append(_armor_box([2.2, 20.5, 4.6], [13.8, 24.4, 11.8], uv_cloak))
    e.append(_armor_box([3.2, 16.5, 10.4], [12.8, 22.5, 12.2], uv_cloak, rot={"origin": [8, 22, 10.6], "axis": "x", "angle": 22.5}))
    e.append(_armor_box([6.6, 20.0, 4.4], [9.4, 22.4, 5.6], uv_clasp))
    e.append(_armor_box([-1.8, 20.8, 5.0], [3.8, 25.0, 11.0], uv_pauldron, rot={"origin": [3.4, 23.5, 8.0], "axis": "z", "angle": 22.5}))
    e.append(_armor_box([12.2, 20.8, 5.0], [17.8, 25.0, 11.0], uv_pauldron, rot={"origin": [12.6, 23.5, 8.0], "axis": "z", "angle": -22.5}))
    e.append(_armor_box([-1.2, 13.0, 5.3], [4.0, 16.5, 10.7], uv_cuff))
    e.append(_armor_box([12.0, 13.0, 5.3], [17.2, 16.5, 10.7], uv_cuff))

    # Fur Greaves & Wide Cream-Trimmed Snow Boots
    uv_greave = _auv(33, 33, 63, 49)
    uv_sole = _auv(33, 51, 63, 63)
    e.append(_armor_box([3.4, 5.0, 5.0], [8.0, 8.4, 10.8], uv_greave))
    e.append(_armor_box([8.0, 5.0, 5.0], [12.6, 8.4, 10.8], uv_greave))
    e.append(_armor_box([3.2, 0.0, 4.0], [7.9, 3.6, 10.8], uv_sole))
    e.append(_armor_box([8.1, 0.0, 4.0], [12.8, 3.6, 10.8], uv_sole))

    model = {
        "textures": {"tex": rid("models/armor/mammoth_fur_3d"), "particle": rid("item/mammoth_fur_helmet")},
        "elements": e,
    }
    groups = [
        ("hood_and_curved_tusks", [0] + list(range(6, 18)), [8, 28, 8]),
        ("fur_cloak_and_pauldrons", [1, 2, 3] + list(range(18, 25)), [8, 19, 8]),
        ("greaves_and_snow_boots", [4, 5] + list(range(25, len(e))), [8, 6, 8]),
    ]
    return model, groups


def _armor_model_quads(model_json: dict, tex_arr: np.ndarray):
    """Build quads supporting non-square 128x64 armor UV textures."""
    th, tw, _ = tex_arr.shape
    quads = []
    for el in model_json["elements"]:
        x0, y0, z0 = el["from"]
        x1, y1, z1 = el["to"]
        rot = json.loads(json.dumps(el["rotation"])) if "rotation" in el else None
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
        from generate_lab_art import _rot_vec
        for fname, fdata in el["faces"].items():
            pts = [_rot_vec(v, rot) for v in face_verts[fname]]
            p0, p1, p2, p3 = pts
            n = np.cross(p3 - p0, p1 - p0)
            nl = np.linalg.norm(n)
            if nl < 1e-8:
                continue
            n /= nl
            u0 = fdata["uv"][0] * (tw / 16.0)
            v0 = fdata["uv"][1] * (th / 16.0)
            u1 = fdata["uv"][2] * (tw / 16.0)
            v1 = fdata["uv"][3] * (th / 16.0)
            uvs = [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]
            quads.append((pts, uvs, n, True, False))
    return quads


def write_armor_3d_preview(dino_model, dino_tex, mammoth_model, mammoth_tex, out_path: Path):
    """Render Front, 3/4 Left, 3/4 Right, Back, Helmet Closeup, and 128x64 UV sheets for both 3D armor sets."""
    W, H = 1284, 930
    sheet = Image.new("RGBA", (W, H), (14, 18, 26, 255))
    d = ImageDraw.Draw(sheet)

    ft = ImageFont.truetype("C:/Windows/Fonts/segoeuib.ttf", 22) if Path("C:/Windows/Fonts/segoeuib.ttf").exists() else ImageFont.load_default()
    fh = ImageFont.truetype("C:/Windows/Fonts/segoeuib.ttf", 15) if Path("C:/Windows/Fonts/segoeuib.ttf").exists() else ImageFont.load_default()
    fs = ImageFont.truetype("C:/Windows/Fonts/segoeui.ttf", 11) if Path("C:/Windows/Fonts/segoeui.ttf").exists() else ImageFont.load_default()

    d.text((22, 18), "DINOWORLD — 3D SCULPTED SPECIES ARMOR SHOWCASE (128×64 UV MANNEQUINS)", font=ft, fill=(242, 246, 255, 255))
    d.text((22, 46), "T-Rex Fang & Osteoderm Armor (dino_hide_3d.png)  •  Woolly Mammoth Dual-Tusk Fur Armor (mammoth_fur_3d.png)", font=fs, fill=(154, 174, 198, 255))

    sets = [
        ("1. DINO HIDE EXPEDITION ARMOR — T-Rex Snout, White Fangs, Dorsal Spines & Boot Claws", dino_model, dino_tex, 78),
        ("2. MAMMOTH FUR WINTER ARMOR — Shaggy Hood, Curved Twin Ivory Tusks & Fur Cloak", mammoth_model, mammoth_tex, 496),
    ]
    angles = [
        ((0.0, 0.16, -0.98), "Front"),
        ((-0.62, 0.30, -0.78), "3/4 Front-Left"),
        ((0.62, 0.30, -0.78), "3/4 Front-Right"),
        ((0.55, 0.25, 0.80), "3/4 Back-Spines/Cloak"),
    ]

    for title, mjson, tex_im, y0 in sets:
        d.rounded_rectangle((22, y0, W - 22, y0 + 398), radius=12, fill=(24, 30, 41, 255), outline=(66, 82, 104, 255), width=2)
        d.text((38, y0 + 12), title, font=fh, fill=(135, 232, 224, 255))

        tex_arr = np.array(tex_im.convert("RGBA"), dtype=np.uint8)
        quads = _armor_model_quads(mjson, tex_arr)
        # Head-only closeup quads (helmet + snout/tusks)
        head_only = {"elements": [el for el in mjson["elements"] if el["from"][1] >= 22.5 and el["from"][0] >= 1.5 and el["to"][0] <= 14.5]}
        head_quads = _armor_model_quads(head_only, tex_arr)

        for idx, (cam, lbl) in enumerate(angles):
            bx = 38 + idx * 194
            by = y0 + 42
            d.rounded_rectangle((bx, by, bx + 184, by + 236), radius=8, fill=(17, 22, 30, 255), outline=(48, 60, 76, 255))
            ren = render_mc_block_model(quads, tex_arr, cam, out_size=172, ss=2)
            sheet.alpha_composite(ren, (bx + 6, by + 18))
            d.text((bx + 92, by + 220), lbl, font=fs, fill=(145, 162, 184, 255), anchor="mm")

        # Helmet Closeup + 128x64 UV Sheet on the right
        hx, hy = 814, y0 + 42
        d.rounded_rectangle((hx, hy, hx + 190, hy + 236), radius=8, fill=(17, 22, 30, 255), outline=(72, 92, 116, 255))
        hren = render_mc_block_model(head_quads, tex_arr, (-0.48, 0.22, -0.85), out_size=172, ss=2)
        sheet.alpha_composite(hren, (hx + 9, hy + 18))
        d.text((hx + 95, hy + 220), "Helmet Closeup", font=fs, fill=(245, 200, 110, 255), anchor="mm")

        ux, uy = 1018, y0 + 42
        d.rounded_rectangle((ux, uy, ux + 230, uy + 236), radius=8, fill=(17, 22, 30, 255), outline=(48, 60, 76, 255))
        d.text((ux + 115, uy + 18), "128×64 3D UV Sheet", font=fs, fill=(145, 162, 184, 255), anchor="mm")
        # 128x64 scaled to 208x104 inside box
        sheet.alpha_composite(tex_im.resize((208, 104), Image.NEAREST), (ux + 11, uy + 58))
        d.rectangle((ux + 10, uy + 57, ux + 219, uy + 162), outline=(64, 78, 98, 255))

        # Bottom caption bar inside card
        d.text((38, y0 + 292), "Regions: (0,0)..(64,32) Biped Base  |  (64,0)..(96,16) Snout/Crown  |  (64,16)..(96,32) Fangs/Tusks  |  (96,0)..(128,32) Spines/Cloak  |  (0..64,32..64) Pauldrons/Claws/Boots", font=fs, fill=(165, 182, 204, 255))

        # Also show the 4 redesigned 16x16 icons for this set cleanly below
        prefix = "dino_hide" if "DINO" in title else "mammoth_fur"
        for slot_i, slot in enumerate(("helmet", "chestplate", "leggings", "boots")):
            ix = 38 + slot_i * 156
            iy = y0 + 318
            d.rounded_rectangle((ix, iy, ix + 146, iy + 64), radius=6, fill=(19, 25, 34, 255), outline=(52, 66, 84, 255))
            icon_im = Image.open(ASSET / f"textures/item/{prefix}_{slot}.png").convert("RGBA")
            sheet.alpha_composite(icon_im.resize((48, 48), Image.NEAREST), (ix + 8, iy + 8))
            d.text((ix + 64, iy + 26), slot.title(), font=fs, fill=(210, 224, 240, 255))

    out_path.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(out_path)
    print(f"Saved 3D armor showcase to {out_path} ({sheet.size[0]}x{sheet.size[1]})")


# ==============================================================================
# BLOCKSTATES, VALIDATION & VISUAL SHOWCASE PREVIEW
# ==============================================================================

def _facing_variants(model_path: str) -> dict:
    variants = {}
    for facing, yrot in (("north", 0), ("east", 90), ("south", 180), ("west", 270)):
        v = {"model": model_path}
        if yrot:
            v["y"] = yrot
        variants[f"facing={facing}"] = v
    return variants


def _render_item_3d(model_json: dict, tex_arr: np.ndarray, out_size=128) -> Image.Image:
    quads = _model_quads(model_json, tex_arr, 0.0)
    return render_mc_block_model(quads, tex_arr, (0.62, 0.45, -0.78), out_size=out_size, ss=2)


def write_exploration_preview(block_models: dict, item_3d_models: dict, item_icons: dict, armor_layers: dict, out_path: Path):
    """Render a crisp showcase grid of all 6 blocks, 13 items (incl. 3D), and 4 armor UV sheets."""
    cols = 4
    pad = 22
    cw, ch = 310, 212
    top_h = 74

    block_cards = [
        ("wild_dino_nest", "Wild Dino Nest (Full / Empty)", block_models["wild_dino_nest"]),
        ("ancient_trap_plate", "Ancient Trap Plate", block_models["ancient_trap_plate"]),
        ("tyrant_skull_trophy", "Tyrant Skull Trophy", block_models["tyrant_skull_trophy"]),
        ("mammoth_tusk_trophy", "Mammoth Tusk Trophy", block_models["mammoth_tusk_trophy"]),
        ("fossil_display_pedestal", "Fossil Pedestal (Amber)", block_models["fossil_display_pedestal_1"]),
        ("fossil_display_pedestal", "Fossil Pedestal (Ammonite)", block_models["fossil_display_pedestal_2"]),
        ("paleontologist_desk", "Paleontologist Desk", block_models["paleontologist_desk"]),
    ]

    # Row 1-2: 7 block 3D cards + 1 empty/summary or 3D binoculars/cryo cards -> 8 cards = 2 rows of 4!
    # Plus items: 13 items -> 4 rows (or 2 rows of compact cards + 1 row of armor layer sheets)
    n_block_rows = 2
    n_item_rows = 4
    armor_row_h = 190
    W = pad * 2 + cols * cw
    H = pad * 2 + top_h + n_block_rows * ch + 36 + n_item_rows * 140 + 36 + armor_row_h

    sheet = Image.new("RGBA", (W, H), (15, 19, 27, 255))
    d = ImageDraw.Draw(sheet)

    ft = ImageFont.truetype("C:/Windows/Fonts/segoeuib.ttf", 22) if Path("C:/Windows/Fonts/segoeuib.ttf").exists() else ImageFont.load_default()
    fh = ImageFont.truetype("C:/Windows/Fonts/segoeuib.ttf", 14) if Path("C:/Windows/Fonts/segoeuib.ttf").exists() else ImageFont.load_default()
    fs = ImageFont.truetype("C:/Windows/Fonts/segoeui.ttf", 11) if Path("C:/Windows/Fonts/segoeui.ttf").exists() else ImageFont.load_default()

    d.text((pad, pad), "DINOWORLD — EXPLORATION EXPANSION 3D MODELS, PIXEL-ART GEAR & ARMOR", font=ft, fill=(242, 246, 255, 255))
    d.text((pad, pad + 30), "6 Blockbench 3D Blocks (+variants) • 2 3D Handheld Items • 13 16×16 Icons • 4 64×32 Armor Layer Sheets", font=fs, fill=(154, 174, 198, 255))

    # --- Section 1: 3D Blocks (8 cards across 2 rows of 4) ---
    y_cursor = pad + top_h
    cards_s1 = list(block_cards) + [("wild_dino_nest", "Wild Dino Nest (Harvested)", block_models["wild_dino_nest_empty"])]
    for idx, (tex_id, title, mjson) in enumerate(cards_s1):
        r, c = divmod(idx, cols)
        x, y = pad + c * cw, y_cursor + r * ch
        d.rounded_rectangle((x + 5, y + 5, x + cw - 5, y + ch - 5), radius=10, fill=(25, 31, 42, 255), outline=(62, 76, 96, 255), width=2)
        d.text((x + 14, y + 12), title, font=fh, fill=(135, 232, 224, 255))
        tex_arr = np.array(Image.open(ASSET / f"textures/block/{tex_id}.png").convert("RGBA"), dtype=np.uint8)
        quads = _model_quads(mjson, tex_arr, 0.0)
        for vi, (cam_dir, lbl) in enumerate((((-0.62, 0.45, -0.78), "Front-Left"), ((0.62, 0.45, -0.78), "Front-Right"))):
            bx = x + 14 + vi * 144
            by = y + 38
            d.rounded_rectangle((bx, by, bx + 136, by + 154), radius=8, fill=(18, 23, 31, 255), outline=(48, 58, 74, 255))
            ren = render_mc_block_model(quads, tex_arr, cam_dir, out_size=124, ss=2)
            sheet.alpha_composite(ren, (bx + 6, by + 4))
            d.text((bx + 68, by + 142), lbl, font=fs, fill=(140, 156, 178, 255), anchor="mm")

    # --- Section 2: 13 Exploration Items (with 3D renders for binoculars & cryo_pod) ---
    y_cursor += n_block_rows * ch + 10
    d.text((pad, y_cursor), "EXPLORATION GEAR, TOOLS & ARMOR ICONS (16×16 @ 4× + 3D HANDHELD MODELS)", font=fh, fill=(245, 200, 110, 255))
    y_cursor += 26

    item_ch = 140
    for idx, iid in enumerate(EXPLORATION_ITEMS):
        r, c = divmod(idx, cols)
        x, y = pad + c * cw, y_cursor + r * item_ch
        d.rounded_rectangle((x + 5, y + 5, x + cw - 5, y + item_ch - 5), radius=10, fill=(25, 31, 42, 255), outline=(62, 76, 96, 255), width=2)
        d.text((x + 14, y + 12), iid, font=fh, fill=(135, 232, 224, 255))

        icon = item_icons[iid]
        bx, by = x + 16, y + 38
        d.rounded_rectangle((bx, by, bx + 84, by + 84), radius=8, fill=(18, 23, 31, 255), outline=(48, 58, 74, 255))
        sheet.alpha_composite(icon.resize((64, 64), Image.NEAREST), (bx + 10, by + 10))

        rx = x + 112
        d.rounded_rectangle((rx, by, x + cw - 16, by + 84), radius=8, fill=(20, 26, 35, 255), outline=(52, 66, 84, 255))
        if iid in item_3d_models:
            tex_arr = np.array(Image.open(ASSET / f"textures/item/{iid}_3d.png").convert("RGBA"), dtype=np.uint8)
            ren3d = _render_item_3d(item_3d_models[iid], tex_arr, out_size=76)
            sheet.alpha_composite(ren3d, (rx + (x + cw - 16 - rx - 76) // 2, by + 4))
        else:
            # Minecraft inventory slot style @ 3x
            sx = rx + (x + cw - 16 - rx - 54) // 2
            sy = by + 15
            d.rectangle((sx, sy, sx + 53, sy + 53), fill=(139, 139, 139, 255), outline=(55, 55, 55, 255))
            sheet.alpha_composite(icon.resize((48, 48), Image.NEAREST), (sx + 3, sy + 3))

    # --- Section 3: 4 Armor Layer UV Sheets (64x32 @ 4x) ---
    y_cursor += n_item_rows * item_ch + 10
    d.text((pad, y_cursor), "MINECRAFT BIPED ARMOR LAYER SHEETS (64×32 UV LAYOUT @ 4×)", font=fh, fill=(245, 200, 110, 255))
    y_cursor += 26

    armor_keys = [
        ("dino_hide_layer_1", "dino_hide_layer_1.png"),
        ("dino_hide_layer_2", "dino_hide_layer_2.png"),
        ("mammoth_fur_layer_1", "mammoth_fur_layer_1.png"),
        ("mammoth_fur_layer_2", "mammoth_fur_layer_2.png"),
    ]
    for idx, (akey, label) in enumerate(armor_keys):
        x = pad + idx * cw
        y = y_cursor
        d.rounded_rectangle((x + 5, y + 5, x + cw - 5, y + 160), radius=10, fill=(25, 31, 42, 255), outline=(62, 76, 96, 255), width=2)
        d.text((x + 14, y + 12), label, font=fh, fill=(135, 232, 224, 255))
        bx, by = x + 26, y + 38
        d.rectangle((bx - 2, by - 2, bx + 257, by + 129), fill=(18, 22, 30, 255), outline=(54, 68, 86, 255))
        sheet.alpha_composite(armor_layers[akey].resize((256, 128), Image.NEAREST), (bx, by))

    out_path.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(out_path)
    print(f"Saved exploration preview showcase to {out_path} ({sheet.size[0]}x{sheet.size[1]})")


def generate(preview_path: str | None = None):
    block_models = {}

    # 1. Wild Dino Nest (harvested=false / harvested=true)
    img, nest_full, nest_empty, nest_groups = build_wild_dino_nest()
    validate_model_json("wild_dino_nest", nest_full)
    validate_model_json("wild_dino_nest_empty", nest_empty)
    save_tex(img, "wild_dino_nest")
    write(ASSET / "models/block/wild_dino_nest.json", nest_full)
    write(ASSET / "models/block/wild_dino_nest_empty.json", nest_empty)
    write(ASSET / "models/item/wild_dino_nest.json", {"parent": rid("block/wild_dino_nest")})
    write(ASSET / "blockstates/wild_dino_nest.json", {
        "variants": {
            "harvested=false": {"model": rid("block/wild_dino_nest")},
            "harvested=true": {"model": rid("block/wild_dino_nest_empty")},
        }
    })
    save_bbmodel("wild_dino_nest", nest_full, img, "wild_dino_nest", folder="block", groups_map=nest_groups)
    block_models["wild_dino_nest"] = nest_full
    block_models["wild_dino_nest_empty"] = nest_empty

    # 2. Ancient Trap Plate (no properties)
    img, trap_m, trap_groups = build_ancient_trap_plate()
    validate_model_json("ancient_trap_plate", trap_m)
    save_tex(img, "ancient_trap_plate")
    write(ASSET / "models/block/ancient_trap_plate.json", trap_m)
    write(ASSET / "models/item/ancient_trap_plate.json", {"parent": rid("block/ancient_trap_plate")})
    write(ASSET / "blockstates/ancient_trap_plate.json", {"variants": {"": {"model": rid("block/ancient_trap_plate")}}})
    save_bbmodel("ancient_trap_plate", trap_m, img, "ancient_trap_plate", folder="block", groups_map=trap_groups)
    block_models["ancient_trap_plate"] = trap_m

    # 3. Tyrant Skull Trophy (facing=north|east|south|west)
    img, skull_m, skull_groups = build_tyrant_skull_trophy()
    validate_model_json("tyrant_skull_trophy", skull_m)
    save_tex(img, "tyrant_skull_trophy")
    write(ASSET / "models/block/tyrant_skull_trophy.json", skull_m)
    write(ASSET / "models/item/tyrant_skull_trophy.json", {"parent": rid("block/tyrant_skull_trophy")})
    write(ASSET / "blockstates/tyrant_skull_trophy.json", {"variants": _facing_variants(rid("block/tyrant_skull_trophy"))})
    save_bbmodel("tyrant_skull_trophy", skull_m, img, "tyrant_skull_trophy", folder="block", groups_map=skull_groups)
    block_models["tyrant_skull_trophy"] = skull_m

    # 4. Mammoth Tusk Trophy (facing=north|east|south|west)
    img, tusk_m, tusk_groups = build_mammoth_tusk_trophy()
    validate_model_json("mammoth_tusk_trophy", tusk_m)
    save_tex(img, "mammoth_tusk_trophy")
    write(ASSET / "models/block/mammoth_tusk_trophy.json", tusk_m)
    write(ASSET / "models/item/mammoth_tusk_trophy.json", {"parent": rid("block/mammoth_tusk_trophy")})
    write(ASSET / "blockstates/mammoth_tusk_trophy.json", {"variants": _facing_variants(rid("block/mammoth_tusk_trophy"))})
    save_bbmodel("mammoth_tusk_trophy", tusk_m, img, "mammoth_tusk_trophy", folder="block", groups_map=tusk_groups)
    block_models["mammoth_tusk_trophy"] = tusk_m

    # 5. Fossil Display Pedestal (facing=..., specimen=0..6)
    img, ped_models, ped_groups = build_fossil_display_pedestal()
    save_tex(img, "fossil_display_pedestal")
    ped_variants = {}
    for spec_id, pm in ped_models.items():
        suffix = "" if spec_id == 0 else f"_specimen_{spec_id}"
        validate_model_json(f"fossil_display_pedestal{suffix}", pm)
        write(ASSET / f"models/block/fossil_display_pedestal{suffix}.json", pm)
        for facing, yrot in (("north", 0), ("east", 90), ("south", 180), ("west", 270)):
            v = {"model": rid(f"block/fossil_display_pedestal{suffix}")}
            if yrot:
                v["y"] = yrot
            ped_variants[f"facing={facing},specimen={spec_id}"] = v
    write(ASSET / "models/item/fossil_display_pedestal.json", {"parent": rid("block/fossil_display_pedestal")})
    write(ASSET / "blockstates/fossil_display_pedestal.json", {"variants": ped_variants})
    save_bbmodel("fossil_display_pedestal", ped_models[1], img, "fossil_display_pedestal", folder="block", groups_map=ped_groups)
    block_models["fossil_display_pedestal"] = ped_models[0]
    block_models["fossil_display_pedestal_1"] = ped_models[1]
    block_models["fossil_display_pedestal_2"] = ped_models[2]

    # 6. Paleontologist Desk (facing=north|east|south|west)
    img, desk_m, desk_groups = build_paleontologist_desk()
    validate_model_json("paleontologist_desk", desk_m)
    save_tex(img, "paleontologist_desk")
    write(ASSET / "models/block/paleontologist_desk.json", desk_m)
    write(ASSET / "models/item/paleontologist_desk.json", {"parent": rid("block/paleontologist_desk")})
    write(ASSET / "blockstates/paleontologist_desk.json", {"variants": _facing_variants(rid("block/paleontologist_desk"))})
    save_bbmodel("paleontologist_desk", desk_m, img, "paleontologist_desk", folder="block", groups_map=desk_groups)
    block_models["paleontologist_desk"] = desk_m

    # 7-19. Items (icons + 3D handheld models for paleo_binoculars & dino_cryo_pod)
    item_icons = {}
    from inventory_pixels import ART
    for iid, fn in ITEM_RENDERERS.items():
        icon = ART[iid] if iid in ART else fn()
        assert icon.size == (16, 16) and icon.mode == "RGBA", f"{iid} icon must be 16x16 RGBA"
        tex_path = ASSET / f"textures/item/{iid}.png"
        tex_path.parent.mkdir(parents=True, exist_ok=True)
        icon.save(tex_path)
        item_icons[iid] = icon

    item_3d_models = {}
    for iid, builder in (("paleo_binoculars", build_paleo_binoculars_3d), ("dino_cryo_pod", build_dino_cryo_pod_3d)):
        atlas, mjson, grps = builder()
        # Validate item bounds [-16, 32]
        for idx, el in enumerate(mjson["elements"]):
            for ax in range(3):
                assert -16.0 <= el["from"][ax] <= 32.0 and -16.0 <= el["to"][ax] <= 32.0, f"{iid}[{idx}] OOB"
        (ASSET / f"textures/item/{iid}_3d.png").parent.mkdir(parents=True, exist_ok=True)
        atlas.save(ASSET / f"textures/item/{iid}_3d.png")
        write(ASSET / f"models/item/{iid}.json", mjson)
        save_bbmodel(iid, mjson, atlas, f"{iid}_3d", folder="item", groups_map=grps)
        item_3d_models[iid] = mjson

    for iid in EXPLORATION_ITEMS:
        if iid in item_3d_models:
            continue
        parent = "minecraft:item/handheld" if iid in ("archaeology_brush", "fossil_pickaxe") else "minecraft:item/generated"
        write(ASSET / f"models/item/{iid}.json", {
            "parent": parent,
            "textures": {"layer0": rid(f"item/{iid}")},
        })

    # Armor Layer Sheets (64x32 fallback + 128x64 3D Armor Textures + .bbmodel + armor_3d_preview.png)
    armor_layers = {}
    d_l1, d_l2 = build_dino_hide_armor_layers()
    m_l1, m_l2 = build_mammoth_fur_armor_layers()
    d_3d_tex = build_dino_hide_3d_texture(d_l1, d_l2)
    m_3d_tex = build_mammoth_fur_3d_texture(m_l1, m_l2)
    armor_dir = ASSET / "textures/models/armor"
    armor_dir.mkdir(parents=True, exist_ok=True)
    for key, im in (
        ("dino_hide_layer_1", d_l1),
        ("dino_hide_layer_2", d_l2),
        ("mammoth_fur_layer_1", m_l1),
        ("mammoth_fur_layer_2", m_l2),
    ):
        assert im.size == (64, 32) and im.mode == "RGBA"
        im.save(armor_dir / f"{key}.png")
        armor_layers[key] = im

    assert d_3d_tex.size == (128, 64) and m_3d_tex.size == (128, 64)
    d_3d_tex.save(armor_dir / "dino_hide_3d.png")
    m_3d_tex.save(armor_dir / "mammoth_fur_3d.png")

    d_armor_m, d_armor_g = build_dino_hide_armor_3d_model()
    m_armor_m, m_armor_g = build_mammoth_fur_armor_3d_model()
    save_bbmodel("dino_hide_armor", d_armor_m, d_3d_tex, "dino_hide_3d", folder="models/armor", groups_map=d_armor_g)
    save_bbmodel("mammoth_fur_armor", m_armor_m, m_3d_tex, "mammoth_fur_3d", folder="models/armor", groups_map=m_armor_g)

    write_armor_3d_preview(d_armor_m, d_3d_tex, m_armor_m, m_3d_tex, BB_DIR / "armor_3d_preview.png")

    out_preview = Path(preview_path) if preview_path else (BB_DIR / "exploration_assets_preview.png")
    write_exploration_preview(block_models, item_3d_models, item_icons, armor_layers, out_preview)
    print(f"Generated 6 exploration 3D blocks (+variants), 13 items (2 with 3D handheld models), 4x 64x32 + 2x 128x64 armor textures, and {len(list(BB_DIR.glob('*.bbmodel')))} .bbmodel sources.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--preview", help="Optional path for exploration_assets_preview.png")
    args = parser.parse_args()
    generate(args.preview)
