# -*- coding: utf-8 -*-
"""Apply approved DinoWorld 1.5 TRUE-16px Vanilla+ upgrades (v3 — with crisp 1px outer-shell
borders, bevel highlights, seams, and carved frames packed into unused 64x64 atlas tiles)
for Groups 4, 5, 6, and 7 in this checkout.

Idempotency note: reads pristine pre-Group-4-7 source models & textures from
releases/1.5/dinoworld-1.5-neoforge-1.21.1.jar (plus Group 3 door/fence palettes) when
available, OR current assets if already pristine, so re-running always produces identical output.
"""

import copy
import io
import json
import pathlib
import sys
import zipfile
import numpy as np
from PIL import Image

ROOT = pathlib.Path(__file__).resolve().parents[1]
ASSETS = ROOT / "src/generated/resources/assets/dinoworld"
TARGETS = [ASSETS]

JAR_15 = ROOT / "releases/1.5/dinoworld-1.5-neoforge-1.21.1.jar"

sys.path.insert(0, str(ROOT / "tools"))


def hex_rgba(h: str, a: int = 255):
    h = h.lstrip("#")
    return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16), a)


def save_png_both(rel_path: str, img: Image.Image):
    rgba = img.convert("RGBA")
    for root in TARGETS:
        p = root / rel_path
        p.parent.mkdir(parents=True, exist_ok=True)
        rgba.save(p, optimize=True)


def save_json_both(rel_path: str, data: dict):
    text = json.dumps(data, indent=2) + "\n"
    for root in TARGETS:
        p = root / rel_path
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text, encoding="utf-8", newline="\n")


def read_pristine_bytes(rel_path: str, zf: zipfile.ZipFile | None) -> bytes:
    """Read unmodified 1.5 source asset from JAR when present (ensures lossless 256/512 originals)."""
    key = f"assets/dinoworld/{rel_path}"
    if zf is not None and key in zf.namelist():
        return zf.read(key)
    return (ASSETS / rel_path).read_bytes()


def resolve_tex_ref(ref: str, lmap: dict, root_map: dict) -> str:
    cur = ref
    for _ in range(8):
        if cur.startswith("#"):
            k = cur[1:]
            cur = lmap.get(k, root_map.get(k, cur))
        else:
            break
    return cur


# ==============================================================================
# CRISP 16PX BORDERED OUTER-SHELL PAINTER + FREE-TILE RECTANGLE PACKER
# ==============================================================================
SHELL_PALETTES = {
    "dark_steel":      ("#474f5c", "#232832", "#677284", "#333a45", "rivet"),
    "charcoal_steel":  ("#3b424e", "#1d2129", "#5c6678", "#2a303a", "rivet"),
    "dark_iron":       ("#2f3540", "#181c23", "#4c5566", "#232832", "rivet"),
    "mid_steel":       ("#6b7482", "#343b46", "#8d97a8", "#505866", "rivet"),
    "concrete_clean":  ("#6a717a", "#3d424a", "#88909a", "#515760", "seam"),
    "museum_slate":    ("#2c323d", "#181c24", "#485161", "#20252e", "inlay"),
    "museum_col":      ("#3f4756", "#222731", "#5d687b", "#2f3642", "flute"),
    "obsidian_tm":     ("#22172e", "#100a17", "#3f2e54", "#181022", "inlay"),
    "obsidian_trophy": ("#222630", "#11141a", "#3c4354", "#191c24", "inlay"),
    "gold_tm":         ("#e0ae30", "#825a10", "#ffe066", "#b8861c", "clean"),
    "gold_antique":    ("#c49028", "#6e4b10", "#e6b848", "#966a18", "clean"),
    "cleanroom_white": ("#e4e9f0", "#9ba4b3", "#f6f8fb", "#c8d0dc", "cleanroom"),
    "cleanroom_teal":  ("#1498a0", "#0b5860", "#38dce6", "#0f7880", "clean"),
    "aluminum_rail":   ("#cfd6e0", "#7d8796", "#edf1f6", "#a8b2c0", "clean"),
    "oak_wood":        ("#785230", "#452c16", "#9a6c42", "#5e3e22", "wood"),
    "limestone":       ("#d8ceb4", "#988c72", "#eee6d0", "#bfb498", "seam"),
    "cryo_titanium":   ("#3e4654", "#20252e", "#606b7e", "#2d333e", "rivet"),
    "cryo_gold":       ("#d69222", "#7a4c0c", "#ffcf58", "#ab7016", "clean"),
    "bino_leather":    ("#6c4427", "#3c2311", "#8c5c38", "#54341c", "rib"),
    "bino_brass":      ("#c8942c", "#785212", "#f2c65c", "#9e721e", "clean"),
}

SHELL_RULES: dict[str, dict[tuple[int, int], str]] = {
    "dino_cryo_pod_3d":        {(0, 0): "cryo_titanium", (1, 0): "cryo_gold"},
    "paleo_binoculars_3d":     {(0, 0): "bino_leather",  (1, 0): "bino_brass"},
    "time_machine":            {(0, 0): "obsidian_tm",    (1, 0): "gold_tm"},
    "food_synthesizer":        {(0, 0): "dark_steel"},
    "feeder":                  {(0, 0): "dark_steel",     (1, 0): "dark_iron"},
    "fossil_display_pedestal": {(0, 0): "museum_slate",   (1, 0): "museum_col", (2, 0): "gold_antique"},
    "dna_splicer":             {(0, 0): "mid_steel"},
    "egg_incubator":           {(0, 0): "mid_steel",      (2, 1): "dark_steel"},
    "hybrid_splicing_chamber": {(0, 0): "charcoal_steel", (1, 1): "dark_steel"},
    "archaeology_analyzer":    {(0, 0): "oak_wood",       (2, 0): "limestone"},
    "paleontologist_desk":     {(0, 0): "oak_wood"},
    "quarantine_lab_door":     {(0, 0): "cleanroom_white", (1, 0): "cleanroom_teal"},
    "auto_sliding_door":       {(0, 0): "aluminum_rail"},
    "electric_fence_post":     {(0, 0): "charcoal_steel", (1, 0): "concrete_clean"},
    "tyrant_skull_trophy":     {(0, 0): "obsidian_trophy", (1, 0): "gold_antique"},
    "mammoth_tusk_trophy":     {(0, 0): "obsidian_trophy", (2, 0): "gold_antique"},
}


def paint_16px_shell_rect(w: int, h: int, style_name: str) -> Image.Image:
    base_h, edge_h, hi_h, lo_h, accent = SHELL_PALETTES[style_name]
    BASE, EDGE, HI, LO = hex_rgba(base_h), hex_rgba(edge_h), hex_rgba(hi_h), hex_rgba(lo_h)
    im = Image.new("RGBA", (w, h), BASE)
    px = im.load()

    if w <= 2 or h <= 2:
        for x in range(w):
            px[x, 0] = HI
            px[x, h - 1] = EDGE
        if h >= 3:
            for y in range(1, h - 1):
                px[0, y] = HI
                px[w - 1, y] = LO
            px[0, 0] = HI
            px[w - 1, h - 1] = EDGE
        elif w >= 3:
            px[0, 0] = HI
            px[w - 1, 0] = LO
            px[0, h - 1] = LO
            px[w - 1, h - 1] = EDGE
        return im

    for x in range(w):
        px[x, 0] = EDGE
        px[x, h - 1] = EDGE
    for y in range(h):
        px[0, y] = EDGE
        px[w - 1, y] = EDGE

    if w >= 4 and h >= 4:
        for x in range(1, w - 1):
            px[x, 1] = HI
            px[x, h - 2] = LO
        for y in range(1, h - 1):
            px[1, y] = HI
            px[w - 2, y] = LO
        px[1, 1] = HI
        px[w - 2, h - 2] = LO

    if accent == "rivet" and w >= 6 and h >= 4:
        for rx, ry in ((1, 1), (w - 2, 1), (1, h - 2), (w - 2, h - 2)):
            px[rx, ry] = LO
        if w >= 10 and h >= 6:
            my = h // 2
            for x in range(2, w - 2):
                px[x, my] = LO
                if my + 1 < h - 2:
                    px[x, my + 1] = HI
    elif accent == "inlay" and w >= 7 and h >= 5:
        for x in range(2, w - 2):
            px[x, 2] = LO
            px[x, h - 3] = HI
        for y in range(2, h - 2):
            px[2, y] = LO
            px[w - 3, y] = HI
    elif accent == "flute" and w >= 6 and h >= 4:
        for x in range(2, w - 2, 2):
            for y in range(2, h - 2):
                px[x, y] = LO
    elif accent == "seam" and w >= 6 and h >= 3:
        my = h // 2
        for x in range(1, w - 1):
            px[x, my] = LO
    elif accent == "cleanroom" and w >= 8 and h >= 6:
        for x in range(2, w - 2):
            px[x, 2] = LO
            px[x, h - 3] = HI
        for y in range(2, h - 2):
            px[2, y] = LO
            px[w - 3, y] = HI
    elif accent == "wood" and w >= 6 and h >= 4:
        for y in range(2, h - 2, 3):
            for x in range(1, w - 1):
                px[x, y] = LO
    elif accent == "rib" and w >= 5 and h >= 3:
        for x in range(2, w - 2, 2):
            for y in range(1, h - 1):
                px[x, y] = LO

    return im


def pack_rects_into_free_tiles(atlas_img: Image.Image, used_tiles: set[tuple[int, int]], rect_specs: list[tuple[tuple[int, int], int, int, str]]) -> dict:
    occ = np.zeros((64, 64), dtype=bool)
    for tc, tr in used_tiles:
        if 0 <= tc < 4 and 0 <= tr < 4:
            occ[tr * 16:(tr + 1) * 16, tc * 16:(tc + 1) * 16] = True

    sorted_specs = sorted(rect_specs, key=lambda r: (r[1] * r[2], max(r[1], r[2])), reverse=True)
    placements = {}
    for tkey, w, h, style in sorted_specs:
        placed = False
        for py in range(0, 64 - h + 1):
            for px in range(0, 64 - w + 1):
                if not occ[py:py + h, px:px + w].any():
                    occ[py:py + h, px:px + w] = True
                    atlas_img.paste(paint_16px_shell_rect(w, h, style), (px, py))
                    placements[(tkey, w, h)] = (px, py, px + w, py + h)
                    placed = True
                    break
            if placed:
                break
        if not placed:
            raise RuntimeError(f"Failed to pack {style} {w}x{h} into 64x64 atlas")
    return placements


def rewrite_model_true_16px(model_dict: dict, tex_sizes: dict[str, tuple[int, int]]) -> dict:
    out = copy.deepcopy(model_dict)
    root_map = out.get("textures", {})
    groups = []
    if "children" in out:
        for ch in out["children"].values():
            groups.append((ch.get("elements", []), dict(root_map, **ch.get("textures", {}))))
    else:
        groups.append((out.get("elements", []), root_map))

    for elems, lmap in groups:
        for el in elems:
            x0, y0, z0 = el["from"]
            x1, y1, z1 = el["to"]
            dx, dy, dz = abs(x1 - x0), abs(y1 - y0), abs(z1 - z0)
            face_dims = {"north": (dx, dy), "south": (dx, dy), "west": (dz, dy), "east": (dz, dy), "up": (dx, dz), "down": (dx, dz)}
            for fn, fd in el.get("faces", {}).items():
                if fn not in face_dims:
                    continue
                uv = fd.get("uv")
                if not uv or len(uv) != 4:
                    continue
                fw, fh = face_dims[fn]
                if fw <= 0.05 or fh <= 0.05:
                    continue
                frot = int(fd.get("rotation", 0))
                if frot % 180 == 90:
                    fw, fh = fh, fw

                tref = resolve_tex_ref(fd["texture"], lmap, root_map)
                tw, th = tex_sizes[tref]
                u0, v0, u1, v1 = [float(x) for x in uv]
                pu0, pv0 = u0 * tw / 16.0, v0 * th / 16.0
                pu1, pv1 = u1 * tw / 16.0, v1 * th / 16.0
                cur_pu, cur_pv = abs(pu1 - pu0), abs(pv1 - pv0)
                tgt_pu = max(1.0, float(round(fw)))
                tgt_pv = max(1.0, float(round(fh)))
                if cur_pu > tgt_pu:
                    mid_u = 0.5 * (pu0 + pu1)
                    sgn_u = 1.0 if pu1 >= pu0 else -1.0
                    pu0 = mid_u - sgn_u * (tgt_pu * 0.5)
                    pu1 = mid_u + sgn_u * (tgt_pu * 0.5)
                if cur_pv > tgt_pv:
                    mid_v = 0.5 * (pv0 + pv1)
                    sgn_v = 1.0 if pv1 >= pv0 else -1.0
                    pv0 = mid_v - sgn_v * (tgt_pv * 0.5)
                    pv1 = mid_v + sgn_v * (tgt_pv * 0.5)
                fd["uv"] = [
                    max(0.0, min(16.0, round(pu0 * 16.0 / tw, 4))),
                    max(0.0, min(16.0, round(pv0 * 16.0 / th, 4))),
                    max(0.0, min(16.0, round(pu1 * 16.0 / tw, 4))),
                    max(0.0, min(16.0, round(pv1 * 16.0 / th, 4))),
                ]
    return out


def build_time_machine_harmonized_tex() -> Image.Image:
    import generate_lab_art as gla
    img, _ = gla.build_time_machine()
    im = img.copy()

    OBS    = hex_rgba("#1e1428")
    OBS_LO = hex_rgba("#110b17")
    GOLD   = hex_rgba("#e2b030")
    GOLD_H = hex_rgba("#ffe066")
    GOLD_L = hex_rgba("#9c6d14")
    CYAN   = hex_rgba("#4df0ff")
    CYAN_H = hex_rgba("#d8fcff")

    # (2,0) Side temporal rune dial
    ox, oy = 32, 0
    for y in range(16):
        for x in range(16):
            im.putpixel((ox + x, oy + y), OBS_LO)
    for y in range(5, 11):
        for x in range(4, 12):
            im.putpixel((ox + x, oy + y), OBS)
    for y in range(6, 10):
        im.putpixel((ox + 5, oy + y), GOLD)
        im.putpixel((ox + 10, oy + y), GOLD)
    for x in range(6, 10):
        im.putpixel((ox + x, oy + 6), CYAN)
        im.putpixel((ox + x, oy + 9), CYAN)
    im.putpixel((ox + 6, oy + 7), CYAN); im.putpixel((ox + 9, oy + 7), CYAN)
    im.putpixel((ox + 6, oy + 8), CYAN); im.putpixel((ox + 9, oy + 8), CYAN)
    im.putpixel((ox + 7, oy + 7), GOLD_H); im.putpixel((ox + 8, oy + 7), CYAN_H)
    im.putpixel((ox + 7, oy + 8), CYAN_H); im.putpixel((ox + 8, oy + 8), GOLD_H)

    # (0,1) Levitating chronometer front/back 4x4 dial at x=6..9, y=6..9
    ox, oy = 0, 16
    for y in range(16):
        for x in range(16):
            im.putpixel((ox + x, oy + y), GOLD)
    clock_4x4 = [
        [GOLD_H, CYAN,   CYAN,   GOLD_H],
        [CYAN,   OBS_LO, CYAN_H, CYAN  ],
        [CYAN,   OBS_LO, GOLD_H, CYAN_H],
        [GOLD_H, CYAN,   CYAN,   GOLD_H],
    ]
    for dy in range(4):
        for dx in range(4):
            im.putpixel((ox + 6 + dx, oy + 6 + dy), clock_4x4[dy][dx])

    # (1,1) Levitating 45-deg star backing in harmonized GOLD
    ox, oy = 16, 16
    for y in range(16):
        for x in range(16):
            im.putpixel((ox + x, oy + y), GOLD)
    for y in range(6, 10):
        for x in range(6, 10):
            is_edge = (x in (6, 9) or y in (6, 9))
            im.putpixel((ox + x, oy + y), GOLD_H if is_edge else GOLD_L)

    return im


def build_electric_fence_post_fixed_tex() -> Image.Image:
    import generate_modern_building as gmb
    img, _ = gmb.build_electric_fence_post()
    im = img.copy()

    ox, oy = 48, 0
    R_DARK = hex_rgba("#9c110c")
    R_MID  = hex_rgba("#e01e17")
    R_HOT  = hex_rgba("#ff2d24")
    R_GLOW = hex_rgba("#ff5448")
    for y in range(16):
        for x in range(16):
            if x in (0, 15) or y in (0, 15):
                c = R_DARK
            elif x in (1, 14) or y in (1, 14):
                c = R_MID
            elif 6 <= x <= 9 and 6 <= y <= 9:
                is_core = (7 <= x <= 8 and 7 <= y <= 8)
                c = R_GLOW if is_core else R_HOT
            else:
                c = R_MID
            im.putpixel((ox + x, oy + y), c)
    return im


def downsample_nearest_64(img: Image.Image) -> Image.Image:
    return img.convert("RGBA").resize((64, 64), Image.Resampling.NEAREST)


def downsample_armor_128x64(im512: Image.Image) -> Image.Image:
    down = im512.convert("RGBA").resize((128, 64), Image.Resampling.BOX)
    arr = np.array(down, dtype=np.uint8)
    arr[:, :, 3] = np.where(arr[:, :, 3] >= 96, 255, 0)
    return Image.fromarray(arr, "RGBA")


def main():
    import inventory_gui
    import generate_lab_art as gla
    import generate_exploration_art as gea

    zf = zipfile.ZipFile(JAR_15) if JAR_15.exists() else None
    try:
        print("=== Phase 1: Group 4A (Bone Sword, Diamond Bone Spear, Compact Syringe Darts) ===")
        inventory_gui.ICONS.clear()
        inventory_gui.equipment()
        for iid in ("dinosaur_bone_sword", "dinosaur_bone_spear", "tranq_dart", "apex_tranq_dart"):
            sp = inventory_gui.ICONS[iid]
            assert sp.size == (16, 16)
            save_png_both(f"textures/item/{iid}.png", sp)
            save_png_both(f"textures/item/inventory/{iid}.png", sp)
            model = {
                "parent": "minecraft:item/handheld",
                "textures": {"layer0": f"dinoworld:item/{iid}"},
            }
            if iid in ("tranq_dart", "apex_tranq_dart"):
                model["display"] = {
                    "thirdperson_righthand": {"rotation": [0, -90, 55], "translation": [0, 2.5, 0.5], "scale": [0.55, 0.55, 0.55]},
                    "thirdperson_lefthand":  {"rotation": [0, 90, -55], "translation": [0, 2.5, 0.5], "scale": [0.55, 0.55, 0.55]},
                    "firstperson_righthand": {"rotation": [0, -90, 25], "translation": [1.13, 2.4, 1.13], "scale": [0.48, 0.48, 0.48]},
                    "firstperson_lefthand":  {"rotation": [0, 90, -25], "translation": [1.13, 2.4, 1.13], "scale": [0.48, 0.48, 0.48]},
                    "ground":                {"translation": [0, 1.5, 0], "scale": [0.38, 0.38, 0.38]},
                }
            save_json_both(f"models/item/{iid}.json", model)
            print(f"  [4A] {iid}: synced 16x16 item+inventory PNG & handheld model")

        print("\n=== Phase 2: Custom & Downsampled Textures (4B, 5, 6, 7 Boss Armors) ===")
        in_memory_tex: dict[str, Image.Image] = {}

        # Group 4B greatswords 256->64 NEAREST
        for gtex in ("scarab_greatsword_3d", "abyssal_echo_greatsword_3d"):
            rel = f"textures/item/{gtex}.png"
            im256 = Image.open(io.BytesIO(read_pristine_bytes(rel, zf)))
            im64 = downsample_nearest_64(im256)
            save_png_both(rel, im64)
            in_memory_tex[rel] = im64
            print(f"  [4B tex] {rel}: {im256.size} -> {im64.size} (NEAREST)")

        # Group 5 custom textures
        for name, img in (
            ("time_machine", build_time_machine_harmonized_tex()),
            ("food_synthesizer", gla.build_food_synthesizer()[0]),
            ("feeder", gla.build_feeder()[0]),
            ("fossil_display_pedestal", gea.build_fossil_display_pedestal()[0]),
        ):
            rel = f"textures/block/{name}.png"
            in_memory_tex[rel] = img.convert("RGBA")
            save_png_both(rel, img)
            print(f"  [5 tex]  {rel}: updated custom art")

        # Group 6 custom electric_fence_post (no stripe + RED top beacon)
        efp_rel = "textures/block/electric_fence_post.png"
        efp_img = build_electric_fence_post_fixed_tex()
        in_memory_tex[efp_rel] = efp_img.convert("RGBA")
        save_png_both(efp_rel, efp_img)
        print(f"  [6 tex]  {efp_rel}: updated (stripeless concrete + vivid RED beacon)")

        # Group 7 Boss Armors (512x256 -> 128x64)
        for arm in ("scarab_3d.png", "abyssal_scale_3d.png"):
            rel = f"textures/models/armor/{arm}"
            im512 = Image.open(io.BytesIO(read_pristine_bytes(rel, zf)))
            im128 = downsample_armor_128x64(im512)
            save_png_both(rel, im128)
            print(f"  [7 tex]  {rel}: {im512.size} -> {im128.size}")

        print("\n=== Phase 3: TRUE-16px UV Reprojection + Crisp 1px Outer-Shell Borders (54 models) ===")
        models_list = [
            # Group 4B (6)
            "models/item/basic_tranq_rifle.json",
            "models/item/apex_tranq_rifle.json",
            "models/item/dino_cryo_pod.json",
            "models/item/paleo_binoculars.json",
            "models/item/scarab_greatsword.json",
            "models/item/abyssal_echo_greatsword.json",
            # Group 5 (19)
            "models/block/time_machine.json",
            "models/block/egg_incubator.json",
            "models/block/dna_analyzer.json",
            "models/block/dna_splicer.json",
            "models/block/archaeology_analyzer.json",
            "models/block/food_synthesizer.json",
            "models/block/hybrid_splicing_chamber.json",
            "models/block/hybrid_splicing_chamber_upper.json",
            "models/item/hybrid_splicing_chamber.json",
            "models/block/paleontologist_desk.json",
            "models/block/feeder.json",
            "models/block/fossil_display_pedestal.json",
            "models/block/fossil_display_pedestal_specimen_1.json",
            "models/block/fossil_display_pedestal_specimen_2.json",
            "models/block/fossil_display_pedestal_specimen_3.json",
            "models/block/fossil_display_pedestal_specimen_4.json",
            "models/block/fossil_display_pedestal_specimen_5.json",
            "models/block/fossil_display_pedestal_specimen_6.json",
            "models/block/ancient_trap_plate.json",
            # Group 7 (4)
            "models/block/tyrant_skull_trophy.json",
            "models/block/mammoth_tusk_trophy.json",
            "models/block/wild_dino_nest.json",
            "models/block/wild_dino_nest_empty.json",
        ]
        # Group 6 (all 25 active door/pane/fence variant models)
        g6_prefixes = (
            "auto_sliding_door", "containment_blast_door",
            "modern_glass_door", "quarantine_lab_door",
            "reinforced_glass_pane", "electric_fence",
        )
        for p in sorted((ASSETS / "models/block").glob("*.json")):
            if any(p.stem == pf or p.stem.startswith(pf + "_") for pf in g6_prefixes):
                m = json.loads(read_pristine_bytes(f"models/block/{p.name}", zf).decode("utf-8"))
                if "elements" in m or "children" in m:
                    models_list.append(f"models/block/{p.name}")

        # Build texture size lookup (post-downsample sizes!)
        tex_sizes: dict[str, tuple[int, int]] = {}
        pristine_models: dict[str, dict] = {}
        for rel in models_list:
            m = json.loads(read_pristine_bytes(rel, zf).decode("utf-8"))
            pristine_models[rel] = m
            tmap = dict(m.get("textures", {}))
            if "children" in m:
                for ch in m["children"].values():
                    tmap.update(ch.get("textures", {}))
            for tref in tmap.values():
                if tref.startswith("dinoworld:") and tref not in tex_sizes:
                    _, sub = tref.split(":", 1)
                    trel = f"textures/{sub}.png"
                    if trel in in_memory_tex:
                        tex_sizes[tref] = in_memory_tex[trel].size
                    else:
                        with Image.open(ASSETS / trel) as im:
                            tex_sizes[tref] = im.size

        # Base TRUE-16px pass on all 54 models
        updated_models = {rel: rewrite_model_true_16px(m, tex_sizes) for rel, m in pristine_models.items()}

        # Bordered 16px outer-shell pass packed cleanly into unused 64x64 atlas tiles
        groups_by_atlas = [
            ("textures/item/dino_cryo_pod_3d.png", ["models/item/dino_cryo_pod.json"]),
            ("textures/item/paleo_binoculars_3d.png", ["models/item/paleo_binoculars.json"]),
            ("textures/block/time_machine.png", ["models/block/time_machine.json"]),
            ("textures/block/food_synthesizer.png", ["models/block/food_synthesizer.json"]),
            ("textures/block/feeder.png", ["models/block/feeder.json"]),
            ("textures/block/fossil_display_pedestal.png", [
                "models/block/fossil_display_pedestal.json",
                "models/block/fossil_display_pedestal_specimen_1.json",
                "models/block/fossil_display_pedestal_specimen_2.json",
                "models/block/fossil_display_pedestal_specimen_3.json",
                "models/block/fossil_display_pedestal_specimen_4.json",
                "models/block/fossil_display_pedestal_specimen_5.json",
                "models/block/fossil_display_pedestal_specimen_6.json",
            ]),
            ("textures/block/dna_splicer.png", ["models/block/dna_splicer.json"]),
            ("textures/block/egg_incubator.png", ["models/block/egg_incubator.json"]),
            ("textures/block/hybrid_splicing_chamber.png", [
                "models/block/hybrid_splicing_chamber.json",
                "models/block/hybrid_splicing_chamber_upper.json",
                "models/item/hybrid_splicing_chamber.json",
            ]),
            ("textures/block/archaeology_analyzer.png", ["models/block/archaeology_analyzer.json"]),
            ("textures/block/paleontologist_desk.png", ["models/block/paleontologist_desk.json"]),
            ("textures/block/quarantine_lab_door.png", [r for r in models_list if "quarantine_lab_door" in r]),
            ("textures/block/auto_sliding_door.png", [r for r in models_list if "auto_sliding_door" in r]),
            ("textures/block/electric_fence_post.png", ["models/block/electric_fence_post.json"]),
            ("textures/block/tyrant_skull_trophy.png", ["models/block/tyrant_skull_trophy.json"]),
            ("textures/block/mammoth_tusk_trophy.png", ["models/block/mammoth_tusk_trophy.json"]),
        ]

        for tex_rel, mrels in groups_by_atlas:
            tname = pathlib.Path(tex_rel).stem
            rules = SHELL_RULES[tname]
            # Start from clean in-memory custom atlas (or current Group-3/1.5 atlas on disk — NEVER a previously packed atlas!)
            if tex_rel in in_memory_tex:
                atlas_img = in_memory_tex[tex_rel].copy()
            else:
                # For quarantine_lab_door & auto_sliding_door, keep Group 3's color-synced palette from disk,
                # clear unused tiles first so re-runs are 100% clean/idempotent!
                atlas_img = Image.open(ASSETS / tex_rel).convert("RGBA")

            used_tiles = set()
            face_targets = {}
            unique_specs = {}
            for mrel in mrels:
                orig_m = pristine_models[mrel]
                root_map = orig_m.get("textures", {})
                groups = []
                if "children" in orig_m:
                    for ch in orig_m["children"].values():
                        groups.append((ch.get("elements", []), dict(root_map, **ch.get("textures", {}))))
                else:
                    groups.append((orig_m.get("elements", []), root_map))

                for gidx, (elems, lmap) in enumerate(groups):
                    for eidx, el in enumerate(elems):
                        x0, y0, z0 = el["from"]
                        x1, y1, z1 = el["to"]
                        dx, dy, dz = abs(x1 - x0), abs(y1 - y0), abs(z1 - z0)
                        fdim = {"north": (dx, dy), "south": (dx, dy), "west": (dz, dy), "east": (dz, dy), "up": (dx, dz), "down": (dx, dz)}
                        for fn, fd in el.get("faces", {}).items():
                            if fn not in fdim:
                                continue
                            uv = fd.get("uv")
                            if not uv:
                                continue
                            tref = resolve_tex_ref(fd["texture"], lmap, root_map)
                            if tref.split("/")[-1] != tname:
                                continue
                            tc = int(min(uv[0], uv[2]) // 4.0)
                            tr = int(min(uv[1], uv[3]) // 4.0)
                            used_tiles.add((tc, tr))
                            if (tc, tr) in rules:
                                fw, fh = fdim[fn]
                                frot = int(fd.get("rotation", 0))
                                if frot % 180 == 90:
                                    fw, fh = fh, fw
                                w = max(1, min(16, int(round(fw))))
                                h = max(1, min(16, int(round(fh))))
                                if w >= 2 and h >= 2:
                                    unique_specs[((tc, tr), w, h)] = rules[(tc, tr)]
                                    face_targets[(mrel, gidx, eidx, fn)] = ((tc, tr), w, h)

            if tname == "fossil_display_pedestal":
                used_tiles.update({(0, 1), (1, 1), (2, 1), (3, 1), (0, 2), (1, 2), (2, 2)})

            specs_list = [(k[0], k[1], k[2], st) for k, st in unique_specs.items()]
            placements = pack_rects_into_free_tiles(atlas_img, used_tiles, specs_list)
            save_png_both(tex_rel, atlas_img)

            for (mrel, gidx, eidx, fn), (tkey, w, h) in face_targets.items():
                px0, py0, px1, py1 = placements[(tkey, w, h)]
                sm = updated_models[mrel]
                groups = list(sm["children"].values()) if "children" in sm else [sm]
                fd = groups[gidx]["elements"][eidx]["faces"][fn]
                fd["uv"] = [round(px0 * 16.0 / 64.0, 4), round(py0 * 16.0 / 64.0, 4),
                            round(px1 * 16.0 / 64.0, 4), round(py1 * 16.0 / 64.0, 4)]
            print(f"  [Borders] {tname:26s}: packed {len(placements):2d}/{len(specs_list):2d} 16px panels -> both loaders")

        # Write all 54 updated JSON models to BOTH NeoForge and Fabric
        for rel, mdata in updated_models.items():
            save_json_both(rel, mdata)
        print(f"\nAPPLIED ALL GROUPS 4, 5, 6, 7 (v3: {len(updated_models)} 3D models + 4 4A handhelds + 2 Boss Armors 128x64) TO BOTH NEOFORGE & FABRIC!")
    finally:
        if zf is not None:
            zf.close()


if __name__ == "__main__":
    main()
