"""Generate 14 ancient worldgen sites, 2 boss arenas, 2 arrival shrines and their loot tables."""
import argparse
import gzip
import math
import random
import struct
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
from generate_expansion import DATA, OUT, loot, rid, write

SITES = [
    "abandoned_research_station",
    "fossil_excavation_ruins",
    "prehistoric_volcano",
    "meteor_impact_crater",
    "frozen_mammoth_cavern",
    "sunken_marine_lab",
    "ancient_amber_ziggurat",
    "ruined_aviary_biodome",
    "jurassic_gate_outpost",
    "mesozoic_dna_vault",
    "glacial_dna_outpost",
    "prehistoric_sanctuary_island",
    "prehistoric_lost_valley",
    "glacial_sanctuary_island",
    "deep_dark_fossil_sanctum",
    "ancient_city_hybrid_vault",
    "nether_soul_graveyard",
    "nether_basalt_forge",
    "end_chrono_observatory",
]


def utf(s: str) -> bytes:
    b = s.encode("utf-8")
    return struct.pack(">H", len(b)) + b


def kind(v) -> int:
    return {int: 3, str: 8, list: 9, dict: 10}[type(v)]


def encode(v) -> bytes:
    if isinstance(v, int):
        return struct.pack(">i", v)
    if isinstance(v, str):
        return utf(v)
    if isinstance(v, list):
        elem_kind = kind(v[0]) if v else 0
        return bytes([elem_kind]) + struct.pack(">i", len(v)) + b"".join(encode(x) for x in v)
    return b"".join(bytes([kind(x)]) + utf(k) + encode(x) for k, x in v.items()) + b"\0"


def _canon_block(block_id: str, props: dict | None = None):
    if not props:
        return (block_id, ())
    return (block_id, tuple(sorted((str(k), str(v)) for k, v in props.items())))


def _save_template(name: str, cells: dict):
    max_x = max(x for x, y, z in cells) + 1
    max_y = max(y for x, y, z in cells) + 1
    max_z = max(z for x, y, z in cells) + 1
    assert max_x <= 80 and max_y <= 64 and max_z <= 80, f"{name} exceeds authored 80x64x80 budget: {(max_x, max_y, max_z)}"

    palette = []
    pal_index = {}
    blocks = []
    for (x, y, z), (b, props, nbt) in sorted(cells.items()):
        key = _canon_block(b, props)
        idx = pal_index.get(key)
        if idx is None:
            idx = len(palette)
            pal_index[key] = idx
            entry_pal = {"Name": b}
            if props:
                entry_pal["Properties"] = {str(k): str(v) for k, v in sorted(props.items())}
            palette.append(entry_pal)
        entry = {"pos": [x, y, z], "state": idx}
        if nbt:
            entry["nbt"] = nbt
        blocks.append(entry)

    obj = {
        "DataVersion": 3955,
        "size": [max_x, max_y, max_z],
        "palette": palette,
        "blocks": blocks,
        "entities": [],
    }
    path = DATA / f"structure/{name}.nbt"
    path.parent.mkdir(parents=True, exist_ok=True)
    payload = gzip.compress(b"\x0a\x00\x00" + encode(obj), mtime=0)
    tmp = path.with_suffix(".nbt.tmp")
    tmp.write_bytes(payload)
    for attempt in range(5):
        try:
            tmp.replace(path)
            break
        except OSError:
            if attempt == 4:
                raise
            import time
            time.sleep(0.1)
    return obj


def structure(id: str, template_name: str, biomes, spacing: int, salt: int, terrain_adaptation: str = "beard_thin", start_y: int = 0, heightmap: str | None = "WORLD_SURFACE_WG", liquid_settings: str | None = None, spawn_overrides: dict | None = None, step: str = "surface_structures"):
    write(
        DATA / f"worldgen/template_pool/{id}.json",
        {
            "fallback": "minecraft:empty",
            "elements": [
                {
                    "weight": 1,
                    "element": {
                        "element_type": "minecraft:single_pool_element",
                        "location": rid(template_name),
                        "processors": {"processors": []},
                        "projection": "rigid",
                    },
                }
            ],
        },
    )
    struct_def = {
        "type": "minecraft:jigsaw",
        "biomes": biomes,
        "step": step,
        "terrain_adaptation": terrain_adaptation,
        "spawn_overrides": spawn_overrides or {},
        "start_pool": rid(id),
        "size": 1,
        "start_height": {"absolute": start_y},
        "max_distance_from_center": 80,
        "use_expansion_hack": False,
    }
    if heightmap:
        struct_def["project_start_to_heightmap"] = heightmap
    if liquid_settings:
        struct_def["liquid_settings"] = liquid_settings
    write(DATA / f"worldgen/structure/{id}.json", struct_def)
    write(
        DATA / f"worldgen/structure_set/{id}.json",
        {
            "structures": [{"structure": rid(id), "weight": 1}],
            "placement": {"type": "minecraft:random_spread", "spacing": spacing, "separation": max(4, spacing // 3), "salt": salt},
        },
    )


# ==============================================================================
# BOSS ERA COLOSSEUM ARENA GEOMETRY (Used for 3D Showcase alongside TimeTravel.java)
# ==============================================================================
def sample_boss_arena(ice: bool) -> dict:
    from ancient_architecture import build
    name = "mammoth_ancient_arena" if ice else "tyrant_ancient_arena"
    return _save_template(name, build(name).cells)



BLOCK_COLORS = {
    "minecraft:stone_bricks": (122, 122, 124),
    "minecraft:mossy_stone_bricks": (98, 122, 92),
    "minecraft:cracked_stone_bricks": (106, 106, 108),
    "minecraft:chiseled_stone_bricks": (132, 132, 134),
    "minecraft:chiseled_polished_blackstone": (54, 48, 56),
    "minecraft:polished_blackstone_bricks": (46, 40, 48),
    "minecraft:cracked_polished_blackstone_bricks": (38, 34, 42),
    "minecraft:polished_blackstone_brick_slab": (52, 46, 54),
    "minecraft:gilded_blackstone": (182, 134, 42),
    "minecraft:polished_deepslate": (68, 70, 76),
    "minecraft:cobbled_deepslate": (76, 78, 84),
    "minecraft:deepslate": (72, 74, 82),
    "minecraft:polished_andesite": (136, 138, 138),
    "minecraft:andesite": (132, 132, 132),
    "minecraft:smooth_stone": (158, 158, 158),
    "minecraft:smooth_stone_slab": (162, 162, 162),
    "minecraft:stone": (125, 125, 125),
    "minecraft:cobblestone": (118, 118, 118),
    "minecraft:mossy_cobblestone": (98, 118, 86),
    "minecraft:gravel": (134, 130, 126),
    "minecraft:tuff": (108, 110, 102),
    "minecraft:calcite": (222, 224, 220),
    "minecraft:dirt": (134, 96, 66),
    "minecraft:coarse_dirt": (118, 84, 58),
    "minecraft:packed_mud": (142, 106, 80),
    "minecraft:mud_bricks": (136, 104, 82),
    "minecraft:grass_block": (98, 146, 72),
    "minecraft:moss_block": (88, 124, 52),
    "minecraft:moss_carpet": (92, 130, 56),
    "minecraft:azalea_leaves": (86, 128, 58),
    "minecraft:oak_leaves": (74, 118, 48),
    "minecraft:oxidized_cut_copper": (84, 162, 134),
    "minecraft:oxidized_cut_copper_slab": (92, 172, 142),
    "minecraft:cyan_terracotta": (86, 94, 96),
    "minecraft:brown_terracotta": (82, 54, 38),
    "minecraft:brown_wool": (108, 72, 46),
    "minecraft:cyan_wool": (22, 156, 158),
    "minecraft:cyan_stained_glass": (64, 172, 198),
    "minecraft:green_stained_glass": (102, 154, 66),
    "minecraft:tinted_glass": (52, 44, 58),
    "minecraft:glass": (182, 224, 240),
    "minecraft:orange_stained_glass": (236, 128, 38),
    "minecraft:yellow_stained_glass": (244, 212, 62),
    "minecraft:light_blue_stained_glass": (128, 214, 250),
    "minecraft:honey_block": (238, 162, 42),
    "minecraft:raw_gold_block": (232, 184, 48),
    "minecraft:yellow_concrete": (238, 178, 32),
    "minecraft:black_concrete": (28, 30, 34),
    "minecraft:red_terracotta": (152, 68, 52),
    "minecraft:red_sandstone": (184, 96, 48),
    "minecraft:white_concrete": (218, 222, 224),
    "minecraft:white_wool": (232, 232, 232),
    "minecraft:light_gray_wool": (156, 158, 158),
    "minecraft:orange_wool": (234, 118, 32),
    "minecraft:iron_bars": (134, 142, 148),
    "minecraft:iron_block": (216, 220, 224),
    "minecraft:iron_trapdoor": (198, 202, 208),
    "minecraft:chain": (74, 80, 90),
    "minecraft:lantern": (244, 192, 86),
    "minecraft:soul_lantern": (98, 228, 242),
    "minecraft:shroomlight": (246, 176, 84),
    "minecraft:sea_lantern": (176, 228, 222),
    "minecraft:campfire": (236, 132, 42),
    "minecraft:fire": (255, 168, 42),
    "minecraft:lava": (236, 96, 28),
    "minecraft:water": (56, 112, 212),
    "minecraft:magma_block": (174, 68, 34),
    "minecraft:netherrack": (112, 52, 52),
    "minecraft:blackstone": (44, 38, 46),
    "minecraft:basalt": (72, 70, 76),
    "minecraft:obsidian": (34, 24, 52),
    "minecraft:crying_obsidian": (72, 34, 124),
    "minecraft:amethyst_block": (154, 96, 214),
    "minecraft:ancient_debris": (122, 84, 72),
    "minecraft:bone_block": (228, 224, 204),
    "minecraft:smooth_quartz_stairs": (236, 232, 224),
    "minecraft:smooth_quartz_slab": (236, 232, 224),
    "minecraft:quartz_block": (234, 228, 220),
    "minecraft:sandstone": (214, 202, 156),
    "minecraft:smooth_sandstone": (222, 210, 166),
    "minecraft:terracotta": (152, 92, 68),
    "minecraft:prismarine_bricks": (98, 172, 156),
    "minecraft:dark_prismarine": (48, 92, 78),
    "minecraft:stripped_spruce_log": (118, 86, 52),
    "minecraft:stripped_oak_log": (168, 136, 86),
    "minecraft:dark_oak_log": (66, 46, 28),
    "minecraft:stripped_dark_oak_log": (78, 56, 36),
    "minecraft:dark_oak_planks": (68, 44, 24),
    "minecraft:dark_oak_fence": (64, 42, 22),
    "minecraft:dark_oak_stairs": (68, 44, 24),
    "minecraft:spruce_planks": (114, 82, 48),
    "minecraft:oak_planks": (162, 130, 78),
    "minecraft:spruce_fence": (108, 76, 44),
    "minecraft:spruce_stairs": (114, 82, 48),
    "minecraft:spruce_slab": (114, 82, 48),
    "minecraft:spruce_trapdoor": (104, 72, 42),
    "minecraft:hay_block": (208, 172, 62),
    "minecraft:chest": (166, 118, 48),
    "minecraft:barrel": (132, 98, 62),
    "minecraft:lectern": (172, 128, 68),
    "minecraft:bookshelf": (154, 118, 66),
    "minecraft:crafting_table": (158, 114, 68),
    "minecraft:packed_ice": (132, 174, 228),
    "minecraft:blue_ice": (106, 158, 246),
    "minecraft:ice": (158, 204, 252),
    "minecraft:snow_block": (236, 244, 250),
    "minecraft:sand": (218, 206, 158),
    "minecraft:stone_brick_stairs": (124, 124, 126),
    "minecraft:sculk": (14, 38, 48),
    "minecraft:sculk_catalyst": (24, 96, 108),
    "minecraft:reinforced_deepslate": (42, 52, 56),
    "minecraft:deepslate_bricks": (64, 68, 74),
    "minecraft:deepslate_tiles": (52, 56, 62),
    "minecraft:polished_deepslate": (72, 76, 82),
    "minecraft:deepslate_tile_wall": (52, 56, 62),
    "minecraft:deepslate_tile_slab": (52, 56, 62),
    "minecraft:deepslate_tile_stairs": (52, 56, 62),
    "minecraft:gray_wool": (72, 76, 80),
    "minecraft:blue_wool": (48, 72, 162),
    "minecraft:cyan_wool": (26, 138, 154),
    "dinoworld:hybrid_splicing_chamber": (146, 88, 214),
    "dinoworld:ancient_trap_plate": (118, 96, 48),
    "dinoworld:paleontologist_desk": (148, 108, 62),
    "minecraft:nether_bricks": (62, 32, 38),
    "minecraft:cracked_nether_bricks": (54, 28, 34),
    "minecraft:red_nether_bricks": (88, 28, 36),
    "minecraft:nether_brick_wall": (62, 32, 38),
    "minecraft:nether_brick_slab": (62, 32, 38),
    "minecraft:nether_brick_stairs": (62, 32, 38),
    "minecraft:soul_soil": (72, 56, 46),
    "minecraft:end_stone_bricks": (218, 224, 162),
    "minecraft:end_stone_brick_wall": (218, 224, 162),
    "minecraft:end_stone_brick_slab": (218, 224, 162),
    "minecraft:end_stone_brick_stairs": (218, 224, 162),
    "minecraft:purpur_block": (168, 120, 174),
    "minecraft:purpur_pillar": (178, 134, 184),
    "minecraft:magenta_stained_glass": (196, 88, 206),
    "dinoworld:dna_analyzer": (196, 108, 48),
    "dinoworld:archaeology_analyzer": (68, 172, 156),
    "dinoworld:egg_incubator": (216, 134, 48),
    "dinoworld:food_synthesizer": (132, 186, 78),
    "dinoworld:feeder": (146, 114, 62),
    "dinoworld:mesozoic_fossil_ore": (148, 128, 92),
    "dinoworld:ice_age_fossil_ore": (132, 154, 172),
    "dinoworld:permafrost_ice_age_fossil_ore": (118, 168, 202),
    "dinoworld:permafrost_dirt": (114, 132, 136),
    "dinoworld:ancient_inscribed_stone": (96, 134, 132),
    "dinoworld:prehistoric_mud": (74, 58, 46),
    "dinoworld:volcanic_basalt": (56, 52, 58),
    "dinoworld:volcanic_ash": (86, 84, 88),
    "dinoworld:meteorite_rock": (66, 52, 82),
    "dinoworld:ancient_glacier_ice": (118, 182, 238),
    "dinoworld:metasequoia_log": (132, 74, 46),
    "dinoworld:metasequoia_leaves": (74, 132, 68),
    "dinoworld:ancient_kelp": (58, 144, 92),
    "dinoworld:dicksonia": (72, 138, 62),
    "dinoworld:cycadeoidea_sapling": (88, 146, 68),
    "dinoworld:fern_meadow": (68, 128, 56),
}

def _render_iso_voxels(struct_obj: dict, tile_w: int, tile_h: int) -> Image.Image:
    im = Image.new("RGBA", (tile_w, tile_h), (14, 18, 26, 255))
    d = ImageDraw.Draw(im)
    pal = struct_obj.get("palette", [])
    voxels = []
    for blk in struct_obj["blocks"]:
        name = blk.get("_b") or pal[blk["state"]]["Name"]
        if name in ("minecraft:air", "minecraft:cobweb", "minecraft:fern", "minecraft:short_grass", "minecraft:vine"):
            continue
        x, y, z = blk["pos"]
        voxels.append((x + z, y, x, z, name))

    if not voxels:
        return im
    xs = [x for _, y, x, z, _ in voxels]
    ys = [y for _, y, x, z, _ in voxels]
    zs = [z for _, y, x, z, _ in voxels]
    cx = (min(xs) + max(xs)) / 2.0
    cz = (min(zs) + max(zs)) / 2.0
    cy = (min(ys) + max(ys)) / 2.0
    span_x = max(xs) - min(xs) + 2
    span_z = max(zs) - min(zs) + 2
    span_y = max(ys) - min(ys) + 2
    scale = min((tile_w * 0.94) / ((span_x + span_z) * 0.85), (tile_h * 0.88) / ((span_x + span_z) * 0.42 + span_y * 0.96))
    ux, uy = scale * 0.85, scale * 0.42
    vy = scale * 0.96

    voxels.sort(key=lambda t: (t[2] + t[3], t[1], t[2]))
    ox, oy = tile_w * 0.5, tile_h * 0.56
    for _, y, x, z, name in voxels:
        rx, ry, rz = x - cx, y - cy, z - cz
        px = ox + (rx - rz) * ux
        py = oy + (rx + rz) * uy - ry * vy
        base = BLOCK_COLORS.get(name, (132, 136, 144))
        top_c = tuple(min(255, int(c * 1.12)) for c in base) + (255,)
        left_c = tuple(int(c * 0.84) for c in base) + (255,)
        right_c = tuple(int(c * 0.66) for c in base) + (255,)
        d.polygon([(px, py - vy), (px + ux, py - vy + uy), (px, py - vy + 2 * uy), (px - ux, py - vy + uy)], fill=top_c)
        d.polygon([(px - ux, py - vy + uy), (px, py - vy + 2 * uy), (px, py + 2 * uy), (px - ux, py + uy)], fill=left_c)
        d.polygon([(px, py - vy + 2 * uy), (px + ux, py - vy + uy), (px + ux, py + uy), (px, py + 2 * uy)], fill=right_c)
    return im


def write_preview_sheet(structs: list, out_path: str, header_title: str, header_sub: str):
    cols, rows = 3, 2
    cw, ch = 430, 310
    pad, top_h = 24, 74
    W, H = pad * 2 + cols * cw, pad * 2 + top_h + rows * ch
    sheet = Image.new("RGBA", (W, H), (14, 18, 26, 255))
    d = ImageDraw.Draw(sheet)

    ft = ImageFont.truetype("C:/Windows/Fonts/segoeuib.ttf", 22) if Path("C:/Windows/Fonts/segoeuib.ttf").exists() else ImageFont.load_default()
    fh = ImageFont.truetype("C:/Windows/Fonts/segoeuib.ttf", 14) if Path("C:/Windows/Fonts/segoeuib.ttf").exists() else ImageFont.load_default()
    fs = ImageFont.truetype("C:/Windows/Fonts/segoeui.ttf", 11) if Path("C:/Windows/Fonts/segoeui.ttf").exists() else ImageFont.load_default()

    d.text((pad, pad), header_title, font=ft, fill=(242, 246, 255, 255))
    d.text((pad, pad + 32), header_sub, font=fs, fill=(154, 174, 198, 255))

    for idx, (title, subtitle, obj) in enumerate(structs):
        r, c = divmod(idx, cols)
        x0, y0 = pad + c * cw, pad + top_h + r * ch
        d.rounded_rectangle((x0 + 6, y0 + 6, x0 + cw - 6, y0 + ch - 6), radius=10, fill=(22, 28, 38, 255), outline=(64, 78, 98, 255), width=2)
        d.text((x0 + 16, y0 + 14), f"{idx + 1}. {title}", font=fh, fill=(135, 232, 224, 255))
        d.text((x0 + 16, y0 + 34), subtitle, font=fs, fill=(178, 194, 214, 255))
        iso = _render_iso_voxels(obj, cw - 32, ch - 68)
        sheet.alpha_composite(iso, (x0 + 16, y0 + 54))

    out = Path(out_path)
    out.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(out)
    print(f"Saved preview sheet to {out} ({sheet.size[0]}x{sheet.size[1]})")


def write_new_5_preview_sheet(built: dict, out_path: str):
    cols, rows = 3, 2
    cw, ch = 430, 310
    pad, top_h = 24, 74
    W, H = pad * 2 + cols * cw, pad * 2 + top_h + rows * ch
    sheet = Image.new("RGBA", (W, H), (14, 18, 26, 255))
    d = ImageDraw.Draw(sheet)

    ft = ImageFont.truetype("C:/Windows/Fonts/segoeuib.ttf", 22) if Path("C:/Windows/Fonts/segoeuib.ttf").exists() else ImageFont.load_default()
    fh = ImageFont.truetype("C:/Windows/Fonts/segoeuib.ttf", 14) if Path("C:/Windows/Fonts/segoeuib.ttf").exists() else ImageFont.load_default()
    fs = ImageFont.truetype("C:/Windows/Fonts/segoeui.ttf", 11) if Path("C:/Windows/Fonts/segoeui.ttf").exists() else ImageFont.load_default()

    d.text((pad, pad), "DINOWORLD — 5 CÔNG TRÌNH & DI TÍCH TIỀN SỬ BỔ SUNG (TỔNG 9 DI TÍCH + 2 ĐẤU TRƯỜNG)", font=ft, fill=(242, 246, 255, 255))
    d.text((pad, pad + 32), "Ảnh dựng 3D Isometric trực tiếp từ cấu trúc .nbt: Băng Hà · Đáy Biển · Rừng Rậm · Vòm Bay · Cổng Kỷ Jura", font=fs, fill=(154, 174, 198, 255))

    cards = [
        ("Hang Khai Quật Băng Hà", f"{'×'.join(map(str, built['frozen_mammoth_cavern']['size']))} · Ma Mút & ngà khổng lồ đóng băng + cầu gỗ", built["frozen_mammoth_cavern"]),
        ("Trạm Nghiên Cứu Đáy Biển", f"{'×'.join(map(str, built['sunken_marine_lab']['size']))} · Thánh đường đá dưới biển + mái tầng + phòng kín", built["sunken_marine_lab"]),
        ("Đền Hổ Phách Cổ Đại", f"{'×'.join(map(str, built['ancient_amber_ziggurat']['size']))} · Đền bậc thang + hầm mộ + thánh điện Hổ Phách", built["ancient_amber_ziggurat"]),
        ("Nhà Kính Vòm Bay Đổ Nát", f"{'×'.join(map(str, built['ruined_aviary_biodome']['size']))} · Vòm kính vỡ + Thủy sam cổ xuyên mái", built["ruined_aviary_biodome"]),
        ("Cổng Kỷ Jura & Tháp Kiểm Lâm", f"{'×'.join(map(str, built['jurassic_gate_outpost']['size']))} · Cổng 4 chậu lửa + tháp canh chéo chữ X", built["jurassic_gate_outpost"]),
    ]
    for idx, (title, subtitle, obj) in enumerate(cards):
        r, c = divmod(idx, cols)
        x0, y0 = pad + c * cw, pad + top_h + r * ch
        d.rounded_rectangle((x0 + 6, y0 + 6, x0 + cw - 6, y0 + ch - 6), radius=10, fill=(22, 28, 38, 255), outline=(64, 78, 98, 255), width=2)
        d.text((x0 + 16, y0 + 14), f"{idx + 1}. {title}", font=fh, fill=(135, 232, 224, 255))
        d.text((x0 + 16, y0 + 34), subtitle, font=fs, fill=(178, 194, 214, 255))
        iso = _render_iso_voxels(obj, cw - 32, ch - 68)
        sheet.alpha_composite(iso, (x0 + 16, y0 + 54))

    # 6th card: clean Biome & Rewards summary card
    x0, y0 = pad + 2 * cw, pad + top_h + ch
    d.rounded_rectangle((x0 + 6, y0 + 6, x0 + cw - 6, y0 + ch - 6), radius=10, fill=(22, 28, 38, 255), outline=(64, 78, 98, 255), width=2)
    d.text((x0 + 18, y0 + 18), "TỔNG HỢP 9 DI TÍCH & RƯƠNG KHO BÁU", font=fh, fill=(255, 214, 98, 255))
    notes = [
        "1. Băng Hà: Quần xã Tuyết & Thung lũng Băng",
        "   Loot: Di vật băng, Thịt đông lạnh, Xương băng",
        "2. Đáy Biển: Đại dương (OCEAN_FLOOR_WG · không ngập)",
        "   Loot: DNA quái biển, Yên cưỡi, Tim đại dương",
        "3. Đền Hổ Phách: Rừng rậm, Đầm lầy & Rừng Dương xỉ",
        "   Loot: Di vật hổ phách, Mồi hổ phách, Thuốc lớn",
        "4. Vòm Bay: Rừng rậm, Rừng tre & Dương xỉ",
        "   Loot: DNA loài bay, Thuốc thu nhỏ, Yên cưỡi",
        "5. Cổng Jura: Đồng bằng, Thảo nguyên & Tuế cổ",
        "   Loot: Sổ khảo sát, Súng mê, Đạn mê, Yên cưỡi",
        "→ Dùng Bản đồ thám hiểm cổ để định vị cả 9!",
    ]
    for i, line in enumerate(notes):
        col = (148, 240, 178, 255) if i == len(notes) - 1 else ((195, 225, 248, 255) if line[0].isdigit() else (164, 178, 198, 255))
        d.text((x0 + 18, y0 + 52 + i * 21), line, font=fs, fill=col)

    out = Path(out_path)
    out.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(out)
    print(f"Saved 5-new-structure preview to {out} ({sheet.size[0]}x{sheet.size[1]})")


def generate(preview_path: str | None = None, new_preview_path: str | None = None):
    biome_sets = {
        "abandoned_research_station": ["minecraft:plains", "minecraft:savanna", "minecraft:forest", "minecraft:jungle", "minecraft:bamboo_jungle"],
        "fossil_excavation_ruins": ["minecraft:plains", "minecraft:savanna", "minecraft:badlands", "minecraft:desert", "minecraft:windswept_savanna"],
        "prehistoric_volcano": ["minecraft:badlands", "minecraft:stony_peaks", "minecraft:windswept_hills", "minecraft:savanna_plateau"],
        "meteor_impact_crater": ["minecraft:plains", "minecraft:savanna", "minecraft:badlands", "minecraft:stony_peaks", "minecraft:desert"],
        "frozen_mammoth_cavern": ["minecraft:snowy_plains", "minecraft:snowy_taiga", "minecraft:ice_spikes", "minecraft:frozen_peaks", "minecraft:grove"],
        "sunken_marine_lab": ["minecraft:ocean", "minecraft:deep_ocean", "minecraft:warm_ocean", "minecraft:lukewarm_ocean", "minecraft:deep_cold_ocean"],
        "ancient_amber_ziggurat": ["minecraft:jungle", "minecraft:sparse_jungle", "minecraft:swamp", "minecraft:mangrove_swamp"],
        "ruined_aviary_biodome": ["minecraft:jungle", "minecraft:bamboo_jungle", "minecraft:sparse_jungle", "minecraft:forest"],
        "jurassic_gate_outpost": ["minecraft:plains", "minecraft:savanna", "minecraft:sparse_jungle", "minecraft:savanna_plateau"],
        "mesozoic_dna_vault": [rid("fern_forest"), rid("cycad_lowlands"), rid("paleo_marsh")],
        "glacial_dna_outpost": [rid("mammoth_steppe"), rid("glacial_taiga"), rid("ice_valley")],
        "prehistoric_sanctuary_island": ["minecraft:ocean", "minecraft:warm_ocean", "minecraft:lukewarm_ocean", "minecraft:deep_ocean"],
        "prehistoric_lost_valley": ["minecraft:plains", "minecraft:savanna", "minecraft:forest", "minecraft:jungle"],
        "glacial_sanctuary_island": ["minecraft:cold_ocean", "minecraft:frozen_ocean", "minecraft:deep_cold_ocean", "minecraft:snowy_plains"],
        "deep_dark_fossil_sanctum": ["minecraft:deep_dark"],
        "ancient_city_hybrid_vault": ["minecraft:deep_dark"],
        "nether_soul_graveyard": ["minecraft:soul_sand_valley", "minecraft:nether_wastes"],
        "nether_basalt_forge": ["minecraft:basalt_deltas", "minecraft:crimson_forest", "minecraft:warped_forest"],
        "end_chrono_observatory": ["minecraft:end_highlands", "minecraft:end_midlands"],
    }
    # (spacing, terrain_adaptation, start_y, heightmap, liquid_settings, step)
    configs = {
        "abandoned_research_station": (34, "beard_thin", -3, "WORLD_SURFACE_WG", None, "surface_structures"),
        "fossil_excavation_ruins": (28, "none", -12, "WORLD_SURFACE_WG", None, "surface_structures"),
        "prehistoric_volcano": (75, "beard_thin", -3, "WORLD_SURFACE_WG", None, "surface_structures"),
        "meteor_impact_crater": (48, "none", -4, "WORLD_SURFACE_WG", None, "surface_structures"),
        "frozen_mammoth_cavern": (36, "beard_thin", -3, "WORLD_SURFACE_WG", None, "surface_structures"),
        "sunken_marine_lab": (42, "beard_thin", -3, "OCEAN_FLOOR_WG", "ignore_waterlogging", "surface_structures"),
        "ancient_amber_ziggurat": (38, "beard_thin", -3, "WORLD_SURFACE_WG", None, "surface_structures"),
        "ruined_aviary_biodome": (40, "beard_thin", -3, "WORLD_SURFACE_WG", None, "surface_structures"),
        "jurassic_gate_outpost": (36, "beard_thin", -3, "WORLD_SURFACE_WG", None, "surface_structures"),
        "mesozoic_dna_vault": (24, "beard_thin", -4, "WORLD_SURFACE_WG", None, "surface_structures"),
        "glacial_dna_outpost": (24, "beard_thin", -4, "WORLD_SURFACE_WG", None, "surface_structures"),
        "prehistoric_sanctuary_island": (38, "beard_thin", -3, "WORLD_SURFACE_WG", None, "surface_structures"),
        "prehistoric_lost_valley": (42, "beard_thin", -4, "WORLD_SURFACE_WG", None, "surface_structures"),
        "glacial_sanctuary_island": (40, "beard_thin", -3, "WORLD_SURFACE_WG", None, "surface_structures"),
        "deep_dark_fossil_sanctum": (24, "encapsulate", -40, None, None, "underground_structures"),
        "ancient_city_hybrid_vault": (32, "beard_box", -51, None, None, "underground_structures"),
        "nether_soul_graveyard": (26, "beard_box", 36, None, None, "underground_structures"),
        "nether_basalt_forge": (28, "beard_box", 42, None, None, "underground_structures"),
        "end_chrono_observatory": (34, "beard_box", -3, "WORLD_SURFACE_WG", None, "surface_structures"),
    }
    sanctuary_spawns = {
        "prehistoric_sanctuary_island": {
            "creature": {
                "bounding_box": "piece",
                "spawns": [
                    {"type": rid("triceratops"), "weight": 28, "minCount": 2, "maxCount": 4},
                    {"type": rid("velociraptor"), "weight": 26, "minCount": 2, "maxCount": 4},
                    {"type": rid("stegosaurus"), "weight": 24, "minCount": 2, "maxCount": 4},
                    {"type": rid("parasauralophus"), "weight": 24, "minCount": 2, "maxCount": 4},
                    {"type": rid("t_rex"), "weight": 20, "minCount": 1, "maxCount": 2},
                    {"type": rid("brachiosaurus"), "weight": 20, "minCount": 1, "maxCount": 3},
                    {"type": rid("pteranodon"), "weight": 22, "minCount": 2, "maxCount": 4},
                ],
            }
        },
        "prehistoric_lost_valley": {
            "creature": {
                "bounding_box": "piece",
                "spawns": [
                    {"type": rid("triceratops"), "weight": 28, "minCount": 2, "maxCount": 4},
                    {"type": rid("velociraptor"), "weight": 26, "minCount": 2, "maxCount": 4},
                    {"type": rid("stegosaurus"), "weight": 25, "minCount": 2, "maxCount": 4},
                    {"type": rid("parasauralophus"), "weight": 25, "minCount": 2, "maxCount": 4},
                    {"type": rid("ankylosaurus"), "weight": 24, "minCount": 2, "maxCount": 3},
                    {"type": rid("spinosaurus"), "weight": 20, "minCount": 1, "maxCount": 2},
                    {"type": rid("therizinosaurus"), "weight": 20, "minCount": 1, "maxCount": 2},
                ],
            }
        },
        "glacial_sanctuary_island": {
            "creature": {
                "bounding_box": "piece",
                "spawns": [
                    {"type": rid("woolly_mammoth"), "weight": 28, "minCount": 2, "maxCount": 4},
                    {"type": rid("smilodon"), "weight": 26, "minCount": 2, "maxCount": 4},
                    {"type": rid("dire_wolf"), "weight": 26, "minCount": 2, "maxCount": 4},
                    {"type": rid("woolly_rhinoceros"), "weight": 24, "minCount": 2, "maxCount": 3},
                    {"type": rid("dodo"), "weight": 30, "minCount": 3, "maxCount": 5},
                    {"type": rid("megaloceros"), "weight": 24, "minCount": 2, "maxCount": 4},
                ],
            }
        },
    }

    built = {}
    for i, name in enumerate(SITES):
        from ancient_architecture import build
        built[name] = _save_template(name, build(name).cells)
        spacing, adapt, sy, hmap, liq, step = configs[name]
        structure(name, name, biome_sets[name], spacing, 64621 + i, adapt, sy, hmap, liq, sanctuary_spawns.get(name), step=step)

    # Chest Loot Tables (all 14 sites + End City Time Machine)
    loot_tables = {
        "abandoned_research_station": ([("field_scanner_book", 2), ("t_rex_dna", 2), ("velociraptor_dna", 2), ("ancient_inscribed_stone", 6), ("ancient_map_fragment", 5), ("mutagen_dna", 5), ("growth_serum", 1), ("dino_saddle", 1)], 5),
        "fossil_excavation_ruins": ([("mesozoic_fossil", 10), ("mutagen_dna", 6), ("mesozoic_relic", 3), ("ancient_map_fragment", 4), ("prehistoric_plant_fossil", 4), ("basic_taming_treat", 2)], 5),
        "prehistoric_volcano": ([("mesozoic_relic", 4), ("ancient_inscribed_stone", 5), ("meteorite_rock", 4), ("amber_taming_treat", 3), ("minecraft:obsidian", 4), ("ancient_map_fragment", 3)], 4),
        "meteor_impact_crater": ([("meteorite_rock", 6), ("minecraft:ancient_debris", 1), ("mutagen_dna", 8), ("mesozoic_relic", 3), ("apex_tranq_dart", 2), ("ancient_map_fragment", 4)], 4),
        "frozen_mammoth_cavern": ([("glacial_relic", 4), ("frozen_meat", 6), ("ice_age_fossil", 7), ("woolly_mammoth_dna", 2), ("smilodon_dna", 2), ("glacial_taming_treat", 2), ("ancient_map_fragment", 4)], 5),
        "sunken_marine_lab": ([("mosasaurus_dna", 2), ("megalodon_dna", 2), ("plesiosaurus_dna", 2), ("dino_saddle", 2), ("apex_tranq_dart", 2), ("minecraft:heart_of_the_sea", 1), ("ancient_map_fragment", 3)], 5),
        "ancient_amber_ziggurat": ([("mesozoic_relic", 5), ("amber_taming_treat", 3), ("ancient_inscribed_stone", 5), ("growth_serum", 2), ("minecraft:raw_gold", 4), ("spinosaurus_dna", 2), ("ancient_map_fragment", 4)], 5),
        "ruined_aviary_biodome": ([("quetzalcoatlus_dna", 2), ("pteranodon_dna", 2), ("archaeopteryx_dna", 2), ("stunt_elixir", 2), ("dino_saddle", 1), ("metasequoia_sapling", 3), ("ancient_map_fragment", 3)], 5),
        "jurassic_gate_outpost": ([("field_scanner_book", 1), ("basic_tranq_rifle", 1), ("tranq_dart", 5), ("amber_taming_treat", 3), ("dino_saddle", 2), ("t_rex_dna", 1), ("ancient_map_fragment", 4)], 5),
        "mesozoic_dna_vault": ([("boss_locator_map", 5), ("mesozoic_relic", 4), ("mesozoic_fossil", 6), ("ancient_inscribed_stone", 5), ("mutagen_dna", 6), ("t_rex_dna", 2), ("spinosaurus_dna", 2), ("triceratops_dna", 2), ("velociraptor_dna", 2), ("amber_taming_treat", 2)], 6),
        "glacial_dna_outpost": ([("boss_locator_map", 5), ("glacial_relic", 4), ("ice_age_fossil", 6), ("frozen_meat", 5), ("ancient_inscribed_stone", 5), ("mutagen_dna", 6), ("woolly_mammoth_dna", 2), ("smilodon_dna", 2), ("dire_wolf_dna", 2), ("dodo_dna", 2), ("glacial_taming_treat", 2)], 6),
        "prehistoric_sanctuary_island": ([("araucaria_sapling", 3), ("metasequoia_sapling", 3), ("amber_taming_treat", 3), ("t_rex_dna", 2), ("triceratops_dna", 2), ("mesozoic_relic", 4), ("ancient_map_fragment", 4), ("dino_saddle", 1)], 6),
        "prehistoric_lost_valley": ([("ginkgo_sapling", 3), ("lepidodendron_sapling", 3), ("amber_taming_treat", 3), ("spinosaurus_dna", 2), ("therizinosaurus_dna", 2), ("mutagen_dna", 6), ("ancient_map_fragment", 4), ("growth_serum", 1)], 6),
        "glacial_sanctuary_island": ([("wollemia_sapling", 3), ("podocarpus_sapling", 3), ("glacial_taming_treat", 3), ("woolly_mammoth_dna", 2), ("smilodon_dna", 2), ("glacial_relic", 4), ("frozen_meat", 6), ("ancient_map_fragment", 4)], 6),
        "deep_dark_fossil_sanctum": ([("t_rex_dna", 2), ("spinosaurus_dna", 2), ("velociraptor_dna", 3), ("triceratops_dna", 3), ("mosasaurus_dna", 2), ("woolly_mammoth_dna", 2), ("smilodon_dna", 2), ("allosaurus_dna", 2), ("mesozoic_fossil", 6), ("ice_age_fossil", 5), ("ancient_inscribed_stone", 4), ("basic_taming_treat", 4), ("tranq_dart", 6), ("archaeology_brush", 1), ("minecraft:torch", 8), ("minecraft:gray_wool", 6), ("minecraft:iron_ingot", 5)], 6),
        "ancient_city_hybrid_vault": ([("indominus_rex_dna", 2), ("indoraptor_dna", 2), ("spinoraptor_dna", 2), ("stegoceratops_dna", 2), ("ankylodocus_dna", 2), ("carnoraptor_dna", 2), ("koolasaurus_dna", 2), ("yudon_dna", 1), ("mammotherium_dna", 2), ("apex_tranq_rifle", 1), ("basic_tranq_rifle", 1), ("apex_tranq_dart", 5), ("mutagen_dna", 8), ("dino_cryo_pod", 1), ("boss_locator_map", 2), ("paleo_binoculars", 1), ("growth_serum", 2), ("apex_taming_treat", 3), ("ancient_map_fragment", 4), ("minecraft:echo_shard", 3), ("minecraft:enchanted_golden_apple", 1)], 7),
        "nether_soul_graveyard": ([("mutagen_dna", 7), ("mesozoic_relic", 4), ("glacial_relic", 4), ("ancient_inscribed_stone", 5), ("t_rex_dna", 2), ("spinosaurus_dna", 2), ("allosaurus_dna", 2), ("woolly_mammoth_dna", 2), ("amber_taming_treat", 3), ("apex_tranq_dart", 4), ("ancient_map_fragment", 4), ("minecraft:soul_lantern", 4), ("minecraft:bone_block", 6), ("minecraft:gold_ingot", 5), ("minecraft:netherite_scrap", 2)], 6),
        "nether_basalt_forge": ([("mutagen_dna", 8), ("meteorite_rock", 6), ("volcanic_basalt", 8), ("fossil_pickaxe", 1), ("dino_hide_helmet", 1), ("dino_hide_chestplate", 1), ("apex_tranq_dart", 5), ("growth_serum", 2), ("stunt_elixir", 2), ("mesozoic_relic", 4), ("ancient_map_fragment", 4), ("minecraft:ancient_debris", 2), ("minecraft:blaze_rod", 5), ("minecraft:obsidian", 6)], 6),
        "end_chrono_observatory": ([("mesozoic_portal_key", 1), ("ice_age_portal_key", 1), ("time_machine", 1), ("indominus_rex_dna", 2), ("indoraptor_dna", 2), ("yudon_dna", 2), ("spinoraptor_dna", 2), ("mammotherium_dna", 2), ("ankylodocus_dna", 2), ("mutagen_dna", 10), ("dino_cryo_pod", 1), ("paleo_binoculars", 1), ("apex_tranq_rifle", 1), ("apex_taming_treat", 3), ("boss_locator_map", 2), ("minecraft:ender_pearl", 6), ("minecraft:shulker_shell", 3)], 7),
    }
    for sname, (entries, rolls) in loot_tables.items():
        write(DATA / f"loot_table/chests/{sname}.json", loot(entries, rolls, "chest"))

    for k, vals in [("expedition_ruins", [rid(n) for n in SITES]), ("expedition_end", ["minecraft:end_city"])]:
        write(DATA / f"tags/worldgen/structure/{k}.json", {"replace": False, "values": vals})
    write(OUT / "data/neoforge/loot_modifiers/global_loot_modifiers.json", {"replace": False, "entries": [rid("end_city_machine"), rid("ancient_city_paleo_loot")]})
    write(
        DATA / "loot_modifiers/end_city_machine.json",
        {
            "type": "neoforge:add_table",
            "conditions": [{"condition": "neoforge:loot_table_id", "loot_table_id": "minecraft:chests/end_city_treasure"}],
            "table": rid("chests/time_machine"),
        },
    )
    write(
        DATA / "loot_modifiers/ancient_city_paleo_loot.json",
        {
            "type": "neoforge:add_table",
            "conditions": [{"condition": "neoforge:loot_table_id", "loot_table_id": "minecraft:chests/ancient_city"}],
            "table": rid("chests/ancient_city_hybrid_vault"),
        },
    )
    write(DATA / "loot_table/chests/time_machine.json", loot([("time_machine", 1)], 1, "chest"))

    from ancient_architecture import build
    for name in ("tyrant_ancient_arena","mammoth_ancient_arena","mesozoic_arrival_shrine","glacial_arrival_shrine"):
        _save_template(name,build(name).cells)

    sizes = ", ".join(f"{k}={built[k]['size']}" for k in SITES)
    print(f"Generated {len(SITES)} redesigned .nbt structures & {len(loot_tables)} chest loot tables ({sizes}).")

    if preview_path:
        showcase = [
            ("Trạm nghiên cứu bỏ hoang", f"{'×'.join(map(str, built['abandoned_research_station']['size']))} · Tu viện đá rêu, sân cột & máy khảo cổ", built["abandoned_research_station"]),
            ("Khu khai quật hóa thạch", f"{'×'.join(map(str, built['fossil_excavation_ruins']['size']))} · Khu khai quật bậc thang, xương khổng lồ & đền đá", built["fossil_excavation_ruins"]),
            ("Núi lửa tiền sử & Đền cổ", f"{'×'.join(map(str, built['prehistoric_volcano']['size']))} · Núi lửa, dòng dung nham & đền đá đen", built["prehistoric_volcano"]),
            ("Hố thiên thạch & Trạm quan sát", f"{'×'.join(map(str, built['meteor_impact_crater']['size']))} · Vành va chạm, lõi tinh thể & đền quan sát", built["meteor_impact_crater"]),
            ("Đấu trường T. rex Bạo Chúa", "65×31×65 · Đấu trường đá đen, khán đài & cột gãy", sample_boss_arena(False)),
            ("Thánh địa Ma Mút Kỷ Băng Hà", "65×31×65 · Đấu trường băng giá, khán đài & đèn linh hồn", sample_boss_arena(True)),
        ]
        write_preview_sheet(showcase, preview_path, "DINOWORLD — 6 CÔNG TRÌNH CỐT LÕI (4 DI TÍCH TÁI THIẾT KẾ + 2 ĐẤU TRƯỜNG BOSS)", "Ảnh dựng 3D Isometric trực tiếp từ cấu trúc NBT & khối đấu trường thật trong game")

    if new_preview_path:
        write_new_5_preview_sheet(built, new_preview_path)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--preview", help="Optional path for original 6-structure preview PNG.")
    parser.add_argument("--new-preview", help="Optional path for 5-new-structure preview PNG.")
    args = parser.parse_args()
    generate(args.preview, args.new_preview)
