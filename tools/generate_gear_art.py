"""Generate 26 authentic 16x16 Minecraft pixel-art item icons & TaCZ-inspired 3D firearm models for DinoWorld."""
import argparse
import json
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / "src/generated/resources/assets/dinoworld"

GEAR_IDS = (
    "basic_tranq_rifle",
    "apex_tranq_rifle",
    "tranq_dart",
    "apex_tranq_dart",
    "frozen_meat",
    "mesozoic_relic",
    "glacial_relic",
    "carnivore_ration",
    "herbivore_ration",
    "fish_ration",
    "insect_ration",
    "ancient_inscribed_stone",
    "mutagen_dna",
    "boss_locator_map",
    "ancient_explorer_map",
    "ancient_map_fragment",
    "field_scanner_book",
    "basic_taming_treat",
    "amber_taming_treat",
    "glacial_taming_treat",
    "apex_taming_treat",
    "growth_serum",
    "stunt_elixir",
    "dino_saddle",
    "mesozoic_portal_key",
    "ice_age_portal_key",
)


def write(path: Path, obj):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def _rgba(hex_or_tuple):
    if isinstance(hex_or_tuple, tuple):
        return hex_or_tuple if len(hex_or_tuple) == 4 else (*hex_or_tuple, 255)
    h = hex_or_tuple.lstrip("#")
    if len(h) == 6:
        return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16), 255)
    return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16), int(h[6:8], 16))


def grid(rows: list[str], palette: dict) -> Image.Image:
    """Build a crisp 16x16 RGBA pixel-art sprite directly from a 16-row ASCII pixel map."""
    assert len(rows) == 16 and all(len(r) == 16 for r in rows), f"Grid must be 16x16, got {[len(r) for r in rows]}"
    pal = {k: _rgba(v) for k, v in palette.items()}
    im = Image.new("RGBA", (16, 16), (0, 0, 0, 0))
    pix = im.load()
    for y, row in enumerate(rows):
        for x, ch in enumerate(row):
            if ch != ".":
                pix[x, y] = pal[ch]
    return im


def add_outline(im: Image.Image, outline=(18, 20, 26, 255)) -> Image.Image:
    """Add a 1px 4-neighbor dark outline around opaque pixels if not already outlined."""
    src = im.copy()
    out = Image.new("RGBA", im.size, (0, 0, 0, 0))
    sp = src.load()
    w, h = src.size
    oc = _rgba(outline)
    for y in range(h):
        for x in range(w):
            if sp[x, y][3] >= 32:
                continue
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                nx, ny = x + dx, y + dy
                if 0 <= nx < w and 0 <= ny < h and sp[nx, ny][3] >= 128:
                    out.putpixel((x, y), oc)
                    break
    out.alpha_composite(src)
    return out


# ==============================================================================
# REDESIGNED ITEMS (16x16 AUTHENTIC MINECRAFT PIXEL ART)
# ==============================================================================

def draw_basic_tranq_rifle() -> Image.Image:
    # 45-deg classic tranquilizer carbine: dark walnut stock, iron receiver, brass valve, cyan canister, steel barrel
    pal = {
        "K": "#161B22",  # outline
        "W": "#6B4226",  # walnut mid
        "w": "#8C5835",  # walnut hi
        "d": "#4A2C18",  # walnut shadow
        "S": "#6E7B8B",  # steel body
        "s": "#A8B5C4",  # steel highlight
        "D": "#46505C",  # steel dark
        "C": "#24C9B8",  # cyan serum vial
        "c": "#7FFAE9",  # vial glint
        "B": "#D49B38",  # brass clamp/bolt
    }
    return grid([
        "................",
        ".............KsK",
        "............KsSK",
        "...........KsDK.",
        "..........KsDK..",
        "........KBsDK...",
        ".......KsSSK....",
        "......KccSK.....",
        ".....KcCSBK.....",
        "....KSSSDK......",
        "...KwWWDKK......",
        "..KwWWdK........",
        ".KwwWdK.........",
        ".KdWdK..........",
        "..KKK...........",
        "................",
    ], pal)


def draw_apex_tranq_rifle() -> Image.Image:
    # Heavy Echo-Rail Tranquilizer Sniper Rifle: obsidian/netherite body, top scope, glowing echo/violet core
    pal = {
        "K": "#110F18",  # dark obsidian outline
        "N": "#3A3646",  # netherite armor
        "n": "#5C566E",  # netherite highlight
        "D": "#24212C",  # netherite deep
        "E": "#12949C",  # echo teal
        "e": "#5FF5F2",  # echo bright
        "V": "#9D3AE8",  # mutagen violet glow
        "v": "#E39BFF",  # violet glint
        "G": "#DDA434",  # gilded trim
    }
    return grid([
        "..............KK",
        ".............KeK",
        "............KEnK",
        "..........KKeDK.",
        ".........KGnDK..",
        ".......KKeNDK...",
        "......KvVGDK....",
        ".....KeVNDK.....",
        "....KnNEK.......",
        "...KnNDKK.......",
        "..KNDDNK........",
        ".KnnNDKK........",
        ".KDDnK..........",
        "KNDnK...........",
        ".KKK............",
        "................",
    ], pal)


def draw_tranq_dart() -> Image.Image:
    # Crisp 45-deg tranquilizer syringe dart: steel tip, glowing lime-cyan fluid cylinder, brass ring, crimson flights
    pal = {
        "K": "#171C24",
        "S": "#9DAAC0",
        "s": "#E6EEF8",
        "B": "#D69E36",
        "L": "#36D88C",
        "l": "#9EFFCF",
        "R": "#D93838",
        "r": "#FF7568",
    }
    return grid([
        "................",
        ".............KK.",
        "............KsK.",
        "...........KSK..",
        "..........KBK...",
        ".........KlLK...",
        "........KlLK....",
        ".......KlLK.....",
        "......KLBK......",
        ".....KBK........",
        "....KRrK........",
        "...KRrK.........",
        "..KRK.KK........",
        "..KK..KRK.......",
        ".......KK.......",
        "................",
    ], pal)


def draw_apex_tranq_dart() -> Image.Image:
    # Heavy broadhead Echo-violet dart with gilded stabilizer vanes
    pal = {
        "K": "#13101D",
        "E": "#17B8B8",
        "e": "#82FFFF",
        "G": "#E8B43C",
        "g": "#FFE994",
        "V": "#A63BE8",
        "v": "#EEB2FF",
        "R": "#582285",
        "B": "#C98D28",
    }
    return grid([
        ".............KK.",
        "............KeK.",
        "...........KeEK.",
        "..........KEGgK.",
        ".........KGvVK..",
        "........KGvVK...",
        ".......KvvVK....",
        "......KVVRK.....",
        ".....KGBGK......",
        "....KGRK........",
        "...KgVK.........",
        "..KgVK.KK.......",
        ".KggK.KVK.......",
        "..KK..KVK.......",
        ".......KK.......",
        "................",
    ], pal)


def draw_frozen_meat() -> Image.Image:
    # Vanilla Minecraft bone-in slab encrusted in frosty cyan glaze & icicles
    pal = {
        "K": "#1B2840",
        "M": "#C44248",
        "m": "#E87074",
        "d": "#8C262B",
        "B": "#EAE2CE",
        "b": "#B8AE98",
        "I": "#48C4E8",
        "i": "#B8F8FF",
        "w": "#F0FFFF",
    }
    return grid([
        "................",
        ".....KKKKKK.....",
        "...KKiiwwIiKK...",
        "..KiImmMMMmiIK..",
        ".KiMMmMMMMMmMIK.",
        ".KiMMmBBBmMMMIK.",
        ".KIMMBbBBbMMdIK.",
        "..KIMMBBBddIIK..",
        "..KIIdddIIIIIK..",
        "...KKIIiIIIIK...",
        "....KiIKKiIK....",
        "....KIK..KIK....",
        ".....K....K.....",
        "................",
        "................",
        "................",
    ], pal)


def draw_mesozoic_relic() -> Image.Image:
    # Faceted Fossil Amber Gemstone with dark prehistoric mosquito/fern trapped inside
    pal = {
        "K": "#2E1706",
        "O": "#D46D0D",
        "A": "#F5A01C",
        "a": "#FFD95A",
        "w": "#FFF7C4",
        "F": "#3E1B08",  # trapped insect silhouette
    }
    return grid([
        "................",
        "......KKKK......",
        "....KKawwwKK....",
        "...KawwAAAAAK...",
        "..KawAAAFAAAAK..",
        "..KaAAFFFFFAAK..",
        ".KAaAAFAAAFAAOK.",
        ".KAAAAAFAAAAOOK.",
        ".KAAAFAAAFAAOOK.",
        "..KAAAFAAAOAOK..",
        "..KOAAAOAAOOOK..",
        "...KOAOOOOOOK...",
        "....KKOOOOKK....",
        "......KKKK......",
        "................",
        "................",
    ], pal)


def draw_glacial_relic() -> Image.Image:
    # 3-prong Sapphire Cryo Crystal Cluster emerging from dark permafrost stone base
    pal = {
        "K": "#0D1A2B",
        "C": "#1BA8DF",
        "c": "#7EEBFF",
        "w": "#ECFEFF",
        "D": "#115C94",
        "R": "#3A4656",
        "r": "#5B6A7E",
    }
    return grid([
        ".......KK.......",
        "......KwK.......",
        ".....KwcCK......",
        "..KK.KwcDK......",
        ".KwcKKwcDK..KK..",
        ".KwcDKwcDK.KwcK.",
        "..KwDKwcDK.KwCK.",
        "..KcDKwCDKKKcDK.",
        "...KCKcDDcCCDK..",
        "...KcDDcCDDDK...",
        "..KrrRDDDrrRK...",
        "..KRRRRRRRRRK...",
        "...KKKKKKKKK....",
        "................",
        "................",
        "................",
    ], pal)


def draw_carnivore_ration() -> Image.Image:
    # Compact steel tactical ration tin with crimson hazard band and seared meat inside
    pal = {
        "K": "#151920",
        "S": "#4F5A68",
        "s": "#8C98A8",
        "D": "#2D343E",
        "R": "#D13630",
        "r": "#FF6A5E",
        "M": "#A84A2A",
        "m": "#D47244",
    }
    return grid([
        "................",
        "..KKKKKKKKKKKK..",
        ".KssssssssssssK.",
        ".KsRRRRRRRRRRsK.",
        ".KsRrRRRRRRRRsK.",
        ".KSSSSSSSSSSSSK.",
        ".KSmmMMmmMMmmSK.",
        ".KSMmMMMmMMmMSK.",
        ".KSMMMMMMMMMMSK.",
        ".KSDDDDDDDDDDSK.",
        ".KsRRRRRRRRRRsK.",
        ".KDDDDDDDDDDDDK.",
        "..KKKKKKKKKKKK..",
        "................",
        "................",
        "................",
    ], pal)


def draw_herbivore_ration() -> Image.Image:
    # Compact botanical olive-steel ration tin with emerald leaf emblem
    pal = {
        "K": "#141D15",
        "S": "#495B4A",
        "s": "#849E86",
        "D": "#2B382C",
        "G": "#3FB84C",
        "g": "#8DF276",
        "E": "#257A34",
    }
    return grid([
        "................",
        "..KKKKKKKKKKKK..",
        ".KssssssssssssK.",
        ".KsGGGGGGGGGGsK.",
        ".KsGgGGGGGGGGsK.",
        ".KSSSSSSSSSSSSK.",
        ".KSDDDgGGDDDDDK.",
        ".KSDDgGGggGDDDK.",
        ".KSDDgGEGggDDDK.",
        ".KSDDDEEgDDDDDK.",
        ".KsGGGGGGGGGGsK.",
        ".KDDDDDDDDDDDDK.",
        "..KKKKKKKKKKKK..",
        "................",
        "................",
        "................",
    ], pal)


def draw_fish_ration() -> Image.Image:
    # Naval azure-steel seafood ration tin with embossed cyan fish fillet
    pal = {
        "K": "#101B26",
        "S": "#4B5D70",
        "s": "#8AA2BA",
        "D": "#293542",
        "B": "#228AD4",
        "b": "#6CD9FF",
        "F": "#D8EFFA",
    }
    return grid([
        "................",
        "..KKKKKKKKKKKK..",
        ".KssssssssssssK.",
        ".KsBBBBBBBBBBsK.",
        ".KsBbBBBBBBBBsK.",
        ".KSSSSSSSSSSSSK.",
        ".KSDbFFFFFFbDDK.",
        ".KSbFFFbFFFFbDK.",
        ".KSDbFFFFFFbDDK.",
        ".KSDDDDDDDDDDDK.",
        ".KsBBBBBBBBBBsK.",
        ".KDDDDDDDDDDDDK.",
        "..KKKKKKKKKKKK..",
        "................",
        "................",
        "................",
    ], pal)


def draw_insect_ration() -> Image.Image:
    # Amber-bronze protein chitin cube tin with golden honeycomb grid
    pal = {
        "K": "#24190C",
        "S": "#6A5030",
        "s": "#A88454",
        "D": "#3F2E1A",
        "H": "#E69B1E",
        "h": "#FFE066",
        "B": "#8C5214",
    }
    return grid([
        "................",
        "..KKKKKKKKKKKK..",
        ".KssssssssssssK.",
        ".KsHHHHHHHHHHsK.",
        ".KsHhHHHHHHHHsK.",
        ".KSSSSSSSSSSSSK.",
        ".KSHhBHhBHhBHSK.",
        ".KSHBHhBHhBHBHK.",
        ".KSHhBHHHHHhBHK.",
        ".KSDDDDDDDDDDSK.",
        ".KsHHHHHHHHHHsK.",
        ".KDDDDDDDDDDDDK.",
        "..KKKKKKKKKKKK..",
        "................",
        "................",
        "................",
    ], pal)


def draw_ancient_inscribed_stone() -> Image.Image:
    # Chipped carved slate stele with glowing prehistoric claw/helix rune
    pal = {
        "K": "#1A1E26",
        "T": "#636B78",
        "t": "#8E98A8",
        "D": "#424854",
        "G": "#28C8B8",
        "g": "#92FFF2",
        "A": "#F0A832",
    }
    return grid([
        "................",
        "...KKKKKKKKK....",
        "..KttttttTTDK...",
        ".KtTTTTTTTDDK...",
        ".KtTTgGGTTTDK...",
        ".KtTTGKTTTTDK...",
        ".KtTggGgTTTDK...",
        ".KtTTTTgATTDK...",
        ".KtTTGGggTTDK...",
        ".KtTTTggTTTDK...",
        ".KtDDDDDDDDDK...",
        ".KDDDDDDDDDK....",
        "..KKKKKKKKK.....",
        "................",
        "................",
        "................",
    ], pal)


def draw_mutagen_dna() -> Image.Image:
    # Glowing Purple Mutagen DNA vial: silver caps, crystal vial, vivid magenta-purple double helix
    pal = {
        "K": "#170C24",
        "S": "#8C9AB0",
        "s": "#DFE8F5",
        "M": "#932CE6",
        "m": "#EC8CFF",
        "w": "#FCEBFF",
        "D": "#51128A",
        "G": "#2A1B3D",
    }
    return grid([
        "................",
        ".....KKKKKK.....",
        "....KssssssK....",
        ".....KSSSDK.....",
        "....KGwMMwGK....",
        "....KGmMMmGK....",
        "....KGDMmDGK....",
        "....KGDmMDGK....",
        "....KGmMwDGK....",
        "....KGMmmDGK....",
        "....KGDmMDGK....",
        "....KGsDDsGK....",
        ".....KSSSDK.....",
        "....KSSSSSSK....",
        ".....KKKKKK.....",
        "................",
    ], pal)


def draw_boss_locator_map() -> Image.Image:
    # Distinct crimson-gold parchment chart with brass ring and crimson Boss target star
    pal = {
        "K": "#241410",
        "G": "#DDA232",
        "g": "#FFE282",
        "P": "#EAD1A2",
        "p": "#FBF0D2",
        "D": "#B8945C",
        "R": "#D42626",
        "r": "#FF6B5B",
    }
    return grid([
        "................",
        "..KKKKKKKKKKKK..",
        ".KgGGGggggGGgGK.",
        ".KGppppppppppGK.",
        ".KGppDDDDDDppGK.",
        ".KGpDRpDDpRDpGK.",
        ".KGpDpRrRpDpDGK.",
        ".KGpDDrrrDDDpGK.",
        ".KGpDpRrRpDpDGK.",
        ".KGpDRppppRDpGK.",
        ".KGpDDDDDDDDpGK.",
        ".KgGGGGGGGGGGgK.",
        "..KKKKKKKKKKKK..",
        "................",
        "................",
        "................",
    ], pal)


# ==============================================================================
# REMAINING GEAR ICONS (CLEANED TO MATCHING 16x16 PIXEL ART)
# ==============================================================================

def draw_ancient_explorer_map() -> Image.Image:
    pal = {
        "K": "#20170C", "W": "#7E4E24", "G": "#E0B248", "P": "#E6CE9A",
        "p": "#F8E8C4", "T": "#28ABA4", "R": "#D62E2E", "B": "#223244",
    }
    return grid([
        "................",
        "..KGGGGGGGGGKK..",
        "..KWWWWWWWWWWK..",
        "...KppppppppK...",
        "...KpTpRppRpK...",
        "...KppTpRRpPK...",
        "...KppTTRRpPK...",
        "...KpppRppRpK...",
        "..KKKppTppPPK...",
        ".KGGGKppppPPK...",
        ".KGBGKWWWWWWK...",
        ".KGGGKGGGGGGK...",
        "..KKKKKKKKKKK...",
        "................",
        "................",
        "................",
    ], pal)


def draw_ancient_map_fragment() -> Image.Image:
    pal = {"K": "#2A1E12", "P": "#DFC48E", "p": "#F6E4BE", "B": "#6C4C28", "R": "#C93434"}
    return grid([
        "................",
        "................",
        "....KKKKK.......",
        "...KpPPPPKK.....",
        "..KpPBpPPPBK....",
        "..KpPPRpPPPK....",
        "...KPPpRPPK.....",
        "...KPPPpPPPK....",
        "....KPPBPPK.....",
        "....KPPPPK......",
        ".....KKKK.......",
        "................",
        "................",
        "................",
        "................",
        "................",
    ], pal)


def draw_field_scanner_book() -> Image.Image:
    pal = {"K": "#151924", "C": "#C47034", "G": "#E4B242", "S": "#1B2E40", "L": "#48F0DA", "V": "#B852F2"}
    return grid([
        "...........KK...",
        "..........KVK...",
        "..........KCK...",
        "..KKKKKKKKKKK...",
        ".KGGGGGGGGGGGK..",
        ".KGCSSSSSSSCGK..",
        ".KGCSLLLLLSCGK..",
        ".KGCSLSSSLSCGK..",
        ".KGCSLLLLLSCGK..",
        ".KGCSSSSSSSCGK..",
        ".KGCCCCGCCCCGK..",
        ".KGGGGGGGGGGGK..",
        "..KKKKKKKKKKK...",
        "................",
        "................",
        "................",
    ], pal)


def draw_basic_taming_treat() -> Image.Image:
    pal = {"K": "#2A1C0A", "T": "#C99342", "t": "#F0BF68", "R": "#D93838", "D": "#48E4F8"}
    return grid([
        "................",
        ".....KKKKKK.....",
        "...KKtTTTTTKK...",
        "..KtTTtDDDDtTK..",
        ".KtTTTTDDDtTTTK.",
        ".KTTTTTRRRTTTTK.",
        ".KTTtTTRRRTTTTK.",
        "..KTTTTTTTTTTK..",
        "...KKTTTTTTKK...",
        ".....KKKKKK.....",
        "................",
        "................",
        "................",
        "................",
        "................",
        "................",
    ], pal)


def draw_amber_taming_treat() -> Image.Image:
    pal = {"K": "#2C1606", "M": "#B83C34", "m": "#E46858", "A": "#F49E1C", "a": "#FFE26A", "B": "#EEE4CE"}
    return grid([
        "...........KKK..",
        "..........KBBK..",
        "........KKaAK...",
        "......KKmmAaK...",
        "....KKmmMMaK....",
        "...KmMMMAaK.....",
        "..KmMMMaAK......",
        "..KMMaAK........",
        ".KBBKAK.........",
        ".KBBK...........",
        "..KK............",
        "................",
        "................",
        "................",
        "................",
        "................",
    ], pal)


def draw_glacial_taming_treat() -> Image.Image:
    pal = {"K": "#14263B", "M": "#5A78A0", "m": "#84A8D0", "I": "#38BCE8", "i": "#AEF6FF", "w": "#FFFFFF", "B": "#DDEAF2"}
    return grid([
        "...........KKK..",
        "..........KBBK..",
        "........KKiwK...",
        "......KKmiIK....",
        "....KKmmMIK.....",
        "...KmMMiIK......",
        "..KmMMiIK.......",
        "..KMMiIK........",
        ".KBBKK..........",
        ".KBBK...........",
        "..KK............",
        "................",
        "................",
        "................",
        "................",
        "................",
    ], pal)


def draw_apex_taming_treat() -> Image.Image:
    pal = {"K": "#150F1E", "N": "#3F384A", "G": "#E8B43C", "A": "#F49E1C", "C": "#3CD8F4", "w": "#FFF6C4"}
    return grid([
        "......KKKK......",
        "....KKGwwGKK....",
        "...KGNwAAwNGK...",
        "..KGNNwCCwNNGK..",
        ".KGNwCCCCCCwNGK.",
        ".KGNNwAAAAwNNGK.",
        "..KGGNNwwNNGGK..",
        "...KKGGGGGGKK...",
        ".....KKKKKK.....",
        "................",
        "................",
        "................",
        "................",
        "................",
        "................",
        "................",
    ], pal)


def draw_growth_serum() -> Image.Image:
    pal = {"K": "#221208", "G": "#C4D6E8", "B": "#8E5828", "O": "#F07C18", "o": "#FFD44A", "w": "#FFF6C8"}
    return grid([
        "......KKKK......",
        ".....KBBBBK.....",
        "......KGGK......",
        ".....KGGGGK.....",
        "....KGwOOwGK....",
        "...KGoOwwOoGK...",
        "...KGoOwwOoGK...",
        "...KGOOOOOOGK...",
        "...KGOOOOOOGK...",
        "....KGGGGGGK....",
        ".....KKKKKK.....",
        "................",
        "................",
        "................",
        "................",
        "................",
    ], pal)


def draw_stunt_elixir() -> Image.Image:
    pal = {"K": "#140D22", "G": "#C2D2E8", "P": "#4E2478", "V": "#B848F2", "C": "#48E2F4", "w": "#FFFFFF"}
    return grid([
        "......KKKK......",
        ".....KPPPPK.....",
        "......KGGK......",
        ".....KGCCGK.....",
        "....KGCwwCGK....",
        "....KGVCCVGK....",
        "....KGVCCVGK....",
        ".....KGVVGK.....",
        "......KKKK......",
        "................",
        "................",
        "................",
        "................",
        "................",
        "................",
        "................",
    ], pal)


def draw_dino_saddle() -> Image.Image:
    pal = {"K": "#22140A", "L": "#9E5C2A", "l": "#C87E46", "R": "#B8342C", "S": "#9AA6B8", "G": "#E2B23C"}
    return grid([
        "................",
        "....KKKKKKK.....",
        "...KllLLLLlK....",
        "..KlLLLLRRLLK...",
        ".KlLLLRRRRLLlK..",
        ".KLLRRRRRRRLLK..",
        "..KLLGGGGGGLLK..",
        "..KSLK....KLSK..",
        "..KSK......KSK..",
        "..KKK......KKK..",
        "................",
        "................",
        "................",
        "................",
        "................",
        "................",
    ], pal)


def draw_mesozoic_portal_key() -> Image.Image:
    pal = {"K": "#241806", "G": "#D69E2C", "g": "#FFE26E", "O": "#E86C14", "E": "#28D6A4", "w": "#D4FFF0"}
    return grid([
        "......KKKK......",
        "....KKgGGgKK....",
        "...KgGEEEEGgK...",
        "..KgGEwEEwEGgK..",
        "..KGEwEEEEwEGK..",
        "..KGOEEEEEEOGK..",
        "...KgGEEEEGgK...",
        "....KKgGGgKK....",
        "......KKKK......",
        "................",
        "................",
        "................",
        "................",
        "................",
        "................",
        "................",
    ], pal)


def draw_ice_age_portal_key() -> Image.Image:
    pal = {"K": "#102034", "Q": "#E4E8F0", "C": "#24C8EC", "c": "#8CF6FF", "w": "#FFFFFF"}
    return grid([
        ".......KK.......",
        "...KK.KwwK.KK...",
        "..KccKKwCKKccK..",
        "...KcCCwwCCcK...",
        ".KKKCCwwwwCCKKK.",
        "KwwCCwCCCCwCCwwK",
        ".KKKCCwwwwCCKKK.",
        "...KcCCwwCCcK...",
        "..KccKKCCKKccK..",
        "...KK.KwwK.KK...",
        ".......KK.......",
        "................",
        "................",
        "................",
        "................",
        "................",
    ], pal)


RENDERERS = {
    "basic_tranq_rifle": draw_basic_tranq_rifle,
    "apex_tranq_rifle": draw_apex_tranq_rifle,
    "tranq_dart": draw_tranq_dart,
    "apex_tranq_dart": draw_apex_tranq_dart,
    "frozen_meat": draw_frozen_meat,
    "mesozoic_relic": draw_mesozoic_relic,
    "glacial_relic": draw_glacial_relic,
    "carnivore_ration": draw_carnivore_ration,
    "herbivore_ration": draw_herbivore_ration,
    "fish_ration": draw_fish_ration,
    "insect_ration": draw_insect_ration,
    "ancient_inscribed_stone": draw_ancient_inscribed_stone,
    "mutagen_dna": draw_mutagen_dna,
    "boss_locator_map": draw_boss_locator_map,
    "ancient_explorer_map": draw_ancient_explorer_map,
    "ancient_map_fragment": draw_ancient_map_fragment,
    "field_scanner_book": draw_field_scanner_book,
    "basic_taming_treat": draw_basic_taming_treat,
    "amber_taming_treat": draw_amber_taming_treat,
    "glacial_taming_treat": draw_glacial_taming_treat,
    "apex_taming_treat": draw_apex_taming_treat,
    "growth_serum": draw_growth_serum,
    "stunt_elixir": draw_stunt_elixir,
    "dino_saddle": draw_dino_saddle,
    "mesozoic_portal_key": draw_mesozoic_portal_key,
    "ice_age_portal_key": draw_ice_age_portal_key,
}


# ==============================================================================
# TaCZ-INSPIRED 3D VOXEL FIREARM MODELS (16x16 PALETTE ATLAS + 3D DISPLAY)
# ==============================================================================

def _uv_box(frm, to, uv_rect, tex_key="tex"):
    u0, v0, u1, v1 = uv_rect
    return {
        "from": frm,
        "to": to,
        "faces": {d: {"texture": f"#{tex_key}", "uv": [u0, v0, u1, v1]} for d in ("north", "south", "east", "west", "up", "down")},
    }


def make_3d_gun_assets(apex: bool):
    """Build a 16x16 UV palette atlas + TaCZ-inspired multi-part 3D rifle JSON aligned along -Z."""
    atlas = Image.new("RGBA", (16, 16), (0, 0, 0, 255))
    # 4x4 4px swatch tiles across 16x16:
    # (0,0) chassis metal  (1,0) dark frame  (2,0) stock / wood  (3,0) glowing canister / echo core
    # (0,1) highlight trim (1,1) brass/gold  (2,1) scope lens    (3,1) grip rubber
    swatches = (
        ("#3B3646" if apex else "#5D6978", "#221F2A" if apex else "#3C444F", "#2D2936" if apex else "#734626", "#9D3AE8" if apex else "#26C8B8"),
        ("#676078" if apex else "#9BA8B8", "#DFA636", "#58F2F0" if apex else "#74F8E6", "#1D1B22"),
    )
    for row in range(2):
        for col in range(4):
            c = _rgba(swatches[row][col])
            for y in range(row * 8, (row + 1) * 8):
                for x in range(col * 4, (col + 1) * 4):
                    atlas.putpixel((x, y), c)

    uv_chassis = [0.5, 0.5, 3.5, 7.5]
    uv_dark = [4.5, 0.5, 7.5, 7.5]
    uv_stock = [8.5, 0.5, 11.5, 7.5]
    uv_core = [12.5, 0.5, 15.5, 7.5]
    uv_trim = [0.5, 8.5, 3.5, 15.5]
    uv_gold = [4.5, 8.5, 7.5, 15.5]
    uv_lens = [8.5, 8.5, 11.5, 15.5]
    uv_grip = [12.5, 8.5, 15.5, 15.5]

    elems = [
        # Main Upper & Lower Receiver
        _uv_box([6.7, 6.8, 4.5], [9.3, 9.6, 12.2], uv_chassis),
        _uv_box([7.0, 5.8, 5.2], [9.0, 6.9, 11.6], uv_dark),
        # Stock Shoulder Pad
        _uv_box([6.9, 5.4, 12.2], [9.1, 8.8, 15.8], uv_stock),
        _uv_box([7.0, 4.2, 14.5], [9.0, 6.2, 16.0], uv_grip),
        # Angled Pistol Grip + Trigger Guard
        {
            "from": [7.2, 2.2, 9.8],
            "to": [8.8, 6.0, 11.4],
            "rotation": {"origin": [8.0, 5.8, 10.6], "axis": "x", "angle": 22.5},
            "faces": {d: {"texture": "#tex", "uv": uv_grip} for d in ("north", "south", "east", "west", "up", "down")},
        },
        _uv_box([7.6, 4.3, 7.6], [8.4, 5.8, 9.8], uv_dark),
        # Extended Barrel + Handguard / Suppressor
        _uv_box([7.3, 7.6, -5.0 if apex else -2.8], [8.7, 9.0, 4.6], uv_trim if apex else uv_chassis),
        _uv_box([7.1, 7.4, -7.2 if apex else -4.2], [8.9, 9.2, -4.6 if apex else -2.5], uv_dark if apex else uv_gold),
        # Underbarrel Tranquilizer Serum Canister
        _uv_box([7.2, 6.2, -0.8], [8.8, 7.5, 4.6], uv_core),
        _uv_box([7.0, 6.1, 1.4], [9.0, 7.6, 2.3], uv_gold),
        # Top Tactical Rail & Optical Scope
        _uv_box([7.4, 9.6, 4.2], [8.6, 10.2, 11.2], uv_gold if apex else uv_dark),
        _uv_box([7.5, 10.2, 6.0], [8.5, 11.0, 6.8], uv_dark),
        _uv_box([7.5, 10.2, 9.4], [8.5, 11.0, 10.2], uv_dark),
        _uv_box([7.1, 10.8, 4.4 if apex else 5.0], [8.9, 12.6, 11.2 if apex else 10.6], uv_chassis),
        _uv_box([7.4, 11.1, 4.1 if apex else 4.8], [8.6, 12.3, 4.5 if apex else 5.1], uv_lens),
    ]
    if apex:
        # Side Echo Stabilizer Coils
        elems.append(_uv_box([6.1, 7.5, -1.5], [6.9, 8.9, 4.8], uv_lens))
        elems.append(_uv_box([9.1, 7.5, -1.5], [9.9, 8.9, 4.8], uv_lens))

    model = {
        "textures": {"tex": f"dinoworld:item/{'apex_tranq_rifle' if apex else 'basic_tranq_rifle'}_3d", "particle": f"dinoworld:item/{'apex_tranq_rifle' if apex else 'basic_tranq_rifle'}"},
        "elements": elems,
        "display": {
            "thirdperson_righthand": {"rotation": [0, 0, 0], "translation": [0, 1.6, -2.5], "scale": [0.72, 0.72, 0.72]},
            "thirdperson_lefthand": {"rotation": [0, 0, 0], "translation": [0, 1.6, -2.5], "scale": [0.72, 0.72, 0.72]},
            "firstperson_righthand": {"rotation": [0, 0, 0], "translation": [-1.2, 2.8, -1.0], "scale": [0.78, 0.78, 0.78]},
            "firstperson_lefthand": {"rotation": [0, 0, 0], "translation": [-1.2, 2.8, -1.0], "scale": [0.78, 0.78, 0.78]},
            "ground": {"rotation": [0, 0, 0], "translation": [0, 3.0, 0], "scale": [0.55, 0.55, 0.55]},
            "fixed": {"rotation": [0, 90, 0], "translation": [0, 0, 0], "scale": [0.78, 0.78, 0.78]},
            "gui": {"rotation": [24, 132, -20], "translation": [0.4, 0.2, 0], "scale": [0.75, 0.75, 0.75]},
        },
    }
    return atlas, model


def write_preview_sheet(icons_by_id, out_path: str):
    vi = json.loads((ASSETS / "lang/vi_vn.json").read_text(encoding="utf-8"))
    en = json.loads((ASSETS / "lang/en_us.json").read_text(encoding="utf-8"))
    cols, rows = 4, 4
    cw, ch = 310, 198
    pad, top_h = 22, 74
    show_ids = GEAR_IDS[:16]
    W, H = pad * 2 + cols * cw, pad * 2 + top_h + rows * ch
    sheet = Image.new("RGBA", (W, H), (16, 20, 28, 255))
    d = ImageDraw.Draw(sheet)

    ft = ImageFont.truetype("C:/Windows/Fonts/segoeuib.ttf", 20) if Path("C:/Windows/Fonts/segoeuib.ttf").exists() else ImageFont.load_default()
    fh = ImageFont.truetype("C:/Windows/Fonts/segoeuib.ttf", 13) if Path("C:/Windows/Fonts/segoeuib.ttf").exists() else ImageFont.load_default()
    fs = ImageFont.truetype("C:/Windows/Fonts/segoeui.ttf", 11) if Path("C:/Windows/Fonts/segoeui.ttf").exists() else ImageFont.load_default()

    d.text((pad, pad), "DINOWORLD — REDESIGNED 16×16 MINECRAFT PIXEL-ART ITEMS & TaCZ-STYLE TRANQ RIFLES", font=ft, fill=(242, 246, 255, 255))
    d.text((pad, pad + 28), "Đúng chuẩn pixel-art 16×16 Minecraft (viền 1px, đổ bóng top-left) · Súng có model 3D + tư thế cầm 2 tay · Trái: 6× · Phải: Ô túi đồ 3×", font=fs, fill=(154, 174, 198, 255))

    for idx, gid in enumerate(show_ids):
        r, c = divmod(idx, cols)
        x = pad + c * cw
        y = pad + top_h + r * ch
        d.rounded_rectangle((x + 6, y + 6, x + cw - 6, y + ch - 6), radius=10, fill=(26, 33, 44, 255), outline=(64, 78, 98, 255), width=2)
        title = vi.get(f"item.dinoworld.{gid}", en.get(f"item.dinoworld.{gid}", gid))
        d.text((x + 14, y + 14), f"{idx + 1}. {title}", font=fh, fill=(135, 232, 224, 255))
        d.text((x + 14, y + 32), gid, font=fs, fill=(158, 176, 198, 255))

        icon = icons_by_id[gid]
        bx, by = x + 16, y + 54
        d.rounded_rectangle((bx, by, bx + 116, by + 116), radius=8, fill=(20, 26, 34, 255), outline=(54, 68, 86, 255))
        sheet.alpha_composite(icon.resize((96, 96), Image.NEAREST), (bx + 10, by + 10))

        rx = x + 146
        d.rounded_rectangle((rx, by, x + cw - 16, by + 116), radius=8, fill=(198, 198, 198, 255), outline=(92, 92, 92, 255))
        sx, sy = rx + (x + cw - 16 - rx - 54) // 2, by + 24
        d.rectangle((sx, sy, sx + 53, sy + 53), fill=(139, 139, 139, 255))
        d.line((sx, sy, sx + 50, sy), fill=(55, 55, 55, 255), width=3)
        d.line((sx, sy, sx, sy + 50), fill=(55, 55, 55, 255), width=3)
        d.line((sx + 3, sy + 52, sx + 53, sy + 52), fill=(255, 255, 255, 255), width=3)
        d.line((sx + 52, sy + 3, sx + 52, sy + 53), fill=(255, 255, 255, 255), width=3)
        sheet.alpha_composite(icon.resize((48, 48), Image.NEAREST), (sx + 3, sy + 3))
        d.text(((rx + x + cw - 16) // 2, by + 98), "16×16 @ 3×", font=fs, fill=(48, 48, 48, 255), anchor="mm")

    out = Path(out_path)
    out.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(out)
    print(f"Saved redesigned 16x16 gear & gun showcase to {out} ({sheet.size[0]}x{sheet.size[1]})")


def generate(preview_path=None):
    generated = {}
    bb_weapons = {"basic_tranq_rifle", "apex_tranq_rifle", "tranq_dart", "apex_tranq_dart"}
    from inventory_pixels import ART
    for gid, fn in RENDERERS.items():
        icon = ART[gid] if gid in ART else fn()
        assert icon.size == (16, 16) and icon.mode == "RGBA", f"{gid} must be 16x16 RGBA"
        tex_path = ASSETS / f"textures/item/{gid}.png"
        tex_path.parent.mkdir(parents=True, exist_ok=True)
        icon.save(tex_path)
        bb_src = ROOT / f"models/weapons/{gid}.bbmodel"
        bb_tex = ASSETS / f"textures/item/{gid}_3d.png"
        bb_model = ASSETS / f"models/item/{gid}.json"
        if gid in bb_weapons and bb_src.exists() and bb_tex.exists() and bb_model.exists():
            pass
        elif gid in ("basic_tranq_rifle", "apex_tranq_rifle"):
            atlas, gun_model = make_3d_gun_assets(gid.startswith("apex"))
            atlas.save(ASSETS / f"textures/item/{gid}_3d.png")
            write(ASSETS / f"models/item/{gid}.json", gun_model)
        else:
            write(ASSETS / f"models/item/{gid}.json", {
                "parent": "minecraft:item/generated",
                "textures": {"layer0": f"dinoworld:item/{gid}"},
            })
        generated[gid] = icon
    for stale in ("dinosaur_bone", "ice_age_bone"):
        for p in (ASSETS / f"textures/item/{stale}.png", ASSETS / f"models/item/{stale}.json"):
            if p.exists():
                p.unlink()
    print(f"Generated {len(generated)} 16x16 Minecraft pixel-art item icons & 2 3D rifle models.")
    if preview_path:
        write_preview_sheet(generated, preview_path)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--preview", help="Optional path for comparison preview sheet.")
    args = parser.parse_args()
    generate(args.preview)
