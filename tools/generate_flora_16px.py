# -*- coding: utf-8 -*-
"""Generate Group 2A Vanilla-style 16x16 flora assets (2 palm leaves + 12 saplings + 17 cross plants + 1 moss carpet)
in this checkout."""

import hashlib
import json
import pathlib
from PIL import Image

ROOT = pathlib.Path(__file__).resolve().parents[1]
ASSETS = ROOT / "src/generated/resources/assets/dinoworld"
SCRATCH = ROOT / "build/flora-preview"

SAPLINGS = [
    "araucaria_sapling", "archaeopteris_sapling", "cordaites_sapling", "cycadeoidea_sapling",
    "ginkgo_sapling", "glossopteris_sapling", "lepidodendron_sapling", "metasequoia_sapling",
    "podocarpus_sapling", "sigillaria_sapling", "williamsonia_sapling", "wollemia_sapling",
]

CROSS_PLANTS = [
    "ancient_kelp", "archaefructus", "calamites", "cladoxylon", "cooksonia",
    "dicksonia", "equisetum", "fern_meadow", "neuropteris", "osmunda",
    "pachypteris", "pecopteris", "psilophyton", "rhynia", "sagenopteris",
    "sanmiguelia", "tempskya",
]


def hex_c(h: str, a: int = 255):
    h = h.lstrip("#")
    return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16), a)


def stamp16(rows: list[str], pal: dict) -> Image.Image:
    assert len(rows) == 16 and all(len(r) == 16 for r in rows)
    im = Image.new("RGBA", (16, 16), (0, 0, 0, 0))
    for y, row in enumerate(rows):
        for x, ch in enumerate(row):
            if ch != ".":
                im.putpixel((x, y), pal[ch])
    return im


def strip_dark_outline_for_world(inv_im: Image.Image) -> Image.Image:
    """Remove pitch-black outer GUI outline pixels from 1.5 16x16 inventory sprites
    so they render naturally as crisp Vanilla cross plants/saplings in 3D world space."""
    src = inv_im.convert("RGBA")
    out = src.copy()
    w, h = src.size
    px = src.load()
    for y in range(h):
        for x in range(w):
            r, g, b, a = px[x, y]
            if a < 128:
                continue
            if r < 42 and g < 42 and b < 42:
                for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                    nx, ny = x + dx, y + dy
                    if not (0 <= nx < w and 0 <= ny < h) or px[nx, ny][3] < 128:
                        out.putpixel((x, y), (0, 0, 0, 0))
                        break
    # Anchor bottom-most non-transparent pixel flush to y=15 so plant sits cleanly on soil!
    bbox = out.getbbox()
    if bbox and bbox[3] < 16:
        shift_y = 16 - bbox[3]
        grounded = Image.new("RGBA", (16, 16), (0, 0, 0, 0))
        grounded.alpha_composite(out, (0, shift_y))
        return grounded
    return out


def build_handcrafted_textures() -> dict[str, Image.Image]:
    tex = {}

    # 2 Palm / Cycad leaves (16x16 minecraft:block/leaves)
    tex["cycadeoidea_leaves"] = stamp16([
        ".DDM.LMD.DML.MD.",
        "DMLLDMLLDMLMDLLD",
        "MLLHMLMDMLLHMLDM",
        ".DMD.MLLDMLL.MD.",
        "DMLLDMHD.MLLDMLM",
        "MLLHMLM.DMLLDMHD",
        ".DMLL.DMLM.MLLD.",
        "DMLMDMLLHDMLLDML",
        "MLLHDMLL.MLLHMLL",
        ".DMLLDMLMDMLL.D.",
        "DMLMDMLLHMLLDMLM",
        "MLLH.MLLDMLLHMHD",
        ".DMLDMLL.DMLD.M.",
        "DMLLDMHDMLLDMLLD",
        "MLLHMLLDMLLHMLLD",
        ".DMD.DML.DMD.MD.",
    ], {"D": hex_c("#264f21"), "M": hex_c("#3e742d"), "L": hex_c("#5b963b"), "H": hex_c("#80b84b")})

    tex["williamsonia_leaves"] = stamp16([
        ".DML.MDM.DML.MD.",
        "DMLLDMLLDMLLDMLD",
        "MLLH.MLLDMHL.MLM",
        ".DMADMLL.MLLDML.",
        "DMLLDMHDMLLDMLLD",
        "MLLHMLL.DMLLHMHD",
        ".DMLDMLMDMLL.MD.",
        "DMLLDMLLHMLLDMLM",
        "MLLHDMLL.MLLBMLL",
        ".DMLL.MLMDMLL.D.",
        "DMLMDMLLHMLLDMLM",
        "MLLHMLMDMLLH.MHD",
        ".DML.MLLDMLADML.",
        "DMLLDMHDMLLDMLLD",
        "MLLHMLLDMLLHMLLD",
        ".DMD.DML.DMD.ML.",
    ], {"D": hex_c("#1f532c"), "M": hex_c("#347a40"), "L": hex_c("#51a152"), "H": hex_c("#7cc463"), "A": hex_c("#e8b648"), "B": hex_c("#d99230")})

    # 4 bespoke 16x16 cross plants (replacing 163-185 voxel models)
    tex["dicksonia"] = stamp16([
        "....DD....DD....",
        "..DMLLD..DLLMD..",
        ".DMLLHLMMLHLLMD.",
        ".DLLHLLMMLLHLLD.",
        "..DMLHLMMLHLMD..",
        "...DDMLLLLMD....",
        "....DDMLLMDD....",
        ".....DMMLLD.....",
        "......dttd......",
        "......dtbd......",
        "......dbtd......",
        "......dttd......",
        "......dtbd......",
        "......dbtd......",
        ".....ddttdd.....",
        ".....ddbbdd.....",
    ], {"D": hex_c("#1f4d26"), "M": hex_c("#397a34"), "L": hex_c("#5ea540"), "H": hex_c("#9ad058"), "d": hex_c("#3a2417"), "b": hex_c("#593924"), "t": hex_c("#7a5236")})

    tex["osmunda"] = stamp16([
        ".......DD.......",
        "....D.DMLD.D....",
        "...DMDMLHMDMD...",
        "..DMLDMLLDMLMD..",
        ".DMLLDMHLDMLLMD.",
        "..DMLDMLHLDMLD..",
        ".DMLLDMLLDMLLMD.",
        "..DMLDMHLDMLLD..",
        ".DMLDDMLLDDMLMD.",
        "..DMLDMHLDMLLD..",
        "...DMLMLLMLMD...",
        "....DMLLLLMD....",
        ".....DMLLMD.....",
        "......DMMD......",
        "......DMMD......",
        ".....DDMMDD.....",
    ], {"D": hex_c("#194b34"), "M": hex_c("#2d8254"), "L": hex_c("#4eb66e"), "H": hex_c("#8ce08e")})

    tex["fern_meadow"] = stamp16([
        "................",
        "................",
        "...DD......DD...",
        "..DMLD....DMLD..",
        ".DMLHMD..DMHLMD.",
        "..DMLHMD.DMHLD..",
        ".DMLHLLMDMLHLMD.",
        "..DMLLHLLMLLMD..",
        ".DMLLHMLLMHLLMD.",
        "..DMLHLLLLHLMD..",
        "..DMLLHLLHLLMD..",
        "...DMLLLLLLMD...",
        "....DMMLLMMD....",
        "....DDMMMMDD....",
        "...DDMMMMMMDD...",
        "..DDMMMMMMMMDD..",
    ], {"D": hex_c("#2a5422"), "M": hex_c("#528e32"), "L": hex_c("#82bc3f"), "H": hex_c("#c2e466")})

    tex["equisetum"] = stamp16([
        ".......SS.......",
        "...SS..SS.......",
        "...SS..KK..SS...",
        "..MLLM.MM..SS...",
        "...MM.MLLM.KK...",
        "...KK..MM.MLLM..",
        "..MLLM.KK..MM...",
        "...MM.MLLM.KK...",
        "...KK..MM.MLLM..",
        "..MLLM.KK..MM...",
        "...MM.MLLM.KK...",
        "...KK..MM.MLLM..",
        "..MLLM.KK..MM...",
        "...MM..MM..KK...",
        "...DD..DD..DD...",
        "..DDD..DD..DDD..",
    ], {"D": hex_c("#254822"), "K": hex_c("#1d3a1a"), "M": hex_c("#4d8a38"), "L": hex_c("#86c252"), "S": hex_c("#d8ba5c")})

    # Ancient Moss carpet (16x16)
    tex["ancient_moss"] = stamp16([
        "DMLLDMLLMDMLLDML",
        "MLLHMLLHLMLLHMLL",
        "LMLLDMLMMLMLLDML",
        "DMLMMLHLLDMLMMLL",
        "MLLDMLMLLDMLLDML",
        "LLHLMLLDMLMLLHLM",
        "DMLMDMLLHLMLLDML",
        "MLLHMLMLLDMLLHML",
        "LMLLDMLLHDMLLDML",
        "DMLMMLLDMLMLLDML",
        "MLLDMLHLMLLHLMLL",
        "LLHLMLLDMLMLLDML",
        "DMLMDMLLHLMLLHML",
        "MLLHMLMLLDMLLDML",
        "LMLLDMLLHDMLLDML",
        "DMLMMLLDMLMLLDML",
    ], {"D": hex_c("#275024"), "M": hex_c("#447d34"), "L": hex_c("#69a643"), "H": hex_c("#9ed05e")})

    return tex


def write_json(path: pathlib.Path, obj):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def generate(peer_assets: pathlib.Path | None = None):
    tex = build_handcrafted_textures()

    # Remaining 13 cross plants + 12 saplings from cleaned 1.5 16x16 inventory icons
    for name in CROSS_PLANTS + SAPLINGS:
        if name not in tex:
            inv_path = ASSETS / f"textures/item/inventory/{name}.png"
            assert inv_path.exists(), f"Missing inventory icon: {inv_path}"
            im = strip_dark_outline_for_world(Image.open(inv_path))
            # Ensure non-empty valid sprite
            opaque_cnt = sum(1 for r, g, b, a in im.get_flattened_data() if a >= 128)
            assert opaque_cnt >= 25, f"Sprite {name} has too few opaque pixels: {opaque_cnt}"
            tex[name] = im

    assert len(tex) == 32, f"Expected 32 Group 2A textures, got {len(tex)}"

    # Build model JSON dicts for all 32 blocks
    models = {}
    for leaf in ("cycadeoidea_leaves", "williamsonia_leaves"):
        models[leaf] = {
            "parent": "minecraft:block/leaves",
            "render_type": "minecraft:cutout_mipped",
            "textures": {
                "all": f"dinoworld:block/{leaf}"
            },
        }
    for name in CROSS_PLANTS + SAPLINGS:
        models[name] = {
            "parent": "minecraft:block/cross",
            "render_type": "minecraft:cutout",
            "textures": {
                "cross": f"dinoworld:block/{name}"
            },
        }
    models["ancient_moss"] = {
        "parent": "minecraft:block/block",
        "render_type": "minecraft:cutout",
        "textures": {
            "moss": "dinoworld:block/ancient_moss",
            "particle": "dinoworld:block/ancient_moss",
        },
        "elements": [
            {
                "from": [0.0, 0.0, 0.0],
                "to": [16.0, 1.0, 16.0],
                "faces": {
                    "up": {"texture": "#moss", "uv": [0, 0, 16, 16]},
                    "down": {"texture": "#moss", "uv": [0, 0, 16, 16], "cullface": "down"},
                    "north": {"texture": "#moss", "uv": [0, 15, 16, 16]},
                    "south": {"texture": "#moss", "uv": [0, 15, 16, 16]},
                    "east": {"texture": "#moss", "uv": [0, 15, 16, 16]},
                    "west": {"texture": "#moss", "uv": [0, 15, 16, 16]},
                },
            }
        ],
    }

    targets = [ASSETS] + ([peer_assets] if peer_assets is not None and peer_assets.exists() else [])
    for name in sorted(tex):
        im = tex[name]
        assert im.size == (16, 16) and im.mode == "RGBA"
        for root_a in targets:
            tp = root_a / f"textures/block/{name}.png"
            tp.parent.mkdir(parents=True, exist_ok=True)
            im.save(tp)
            write_json(root_a / f"models/block/{name}.json", models[name])

    # Verify NeoForge == Fabric parity across all 32 textures & 32 models
    if len(targets) == 2:
        for name in sorted(tex):
            for rel in (f"textures/block/{name}.png", f"models/block/{name}.json"):
                h1 = hashlib.sha256((ASSETS / rel).read_bytes()).hexdigest()
                h2 = hashlib.sha256((peer_assets / rel).read_bytes()).hexdigest()
                assert h1 == h2, f"Parity mismatch on {rel}"

    # Save quick 32-icon mosaic to scratch for visual self-check
    cols = 8
    rows = 4
    m = Image.new("RGBA", (cols * 76 + 16, rows * 76 + 16), (24, 28, 36, 255))
    for i, name in enumerate(sorted(tex)):
        r, c = divmod(i, cols)
        m.alpha_composite(tex[name].resize((64, 64), Image.Resampling.NEAREST), (14 + c * 76, 14 + r * 76))
    SCRATCH.mkdir(parents=True, exist_ok=True)
    m.convert("RGB").save(SCRATCH / "verify_group2a_all32.png")
    print(f"APPLIED Group 2A: {len(tex)} 16x16 textures + {len(models)} block models synced to {len(targets)} resource directories!")


if __name__ == "__main__":
    generate()
