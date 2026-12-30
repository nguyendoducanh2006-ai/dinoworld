"""Generate bespoke 32x32 art for both fossil families (3 items + 5 ore blocks) and vibrant Overworld grass/foliage colormaps."""
import argparse
import colorsys
import io
import json
import math
import random
import zipfile
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "src/generated/resources"
ASSETS = OUT / "assets/dinoworld"
VANILLA_ASSETS = OUT / "assets/minecraft"
VANILLA_JAR = ROOT / "build/moddev/artifacts/neoforge-21.1.267-client-extra-aka-minecraft-resources.jar"


def write(path: Path, obj):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def px(im: Image.Image, x: int, y: int, col):
    if 0 <= x < im.width and 0 <= y < im.height:
        im.putpixel((x, y), col)


def add_outline(im: Image.Image, outline=(22, 18, 16, 255)) -> Image.Image:
    src = im.copy()
    out = Image.new("RGBA", im.size, (0, 0, 0, 0))
    sp = src.load()
    w, h = src.size
    for y in range(h):
        for x in range(w):
            if sp[x, y][3] >= 32:
                continue
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                nx, ny = x + dx, y + dy
                if 0 <= nx < w and 0 <= ny < h and sp[nx, ny][3] >= 128:
                    out.putpixel((x, y), outline)
                    break
    out.alpha_composite(src)
    return out


# ==============================================================================
# 1. THREE BESPOKE 32x32 FOSSIL ITEM ICONS (Mesozoic, Ice Age, Plant Fossil)
# ==============================================================================
def draw_mesozoic_fossil() -> Image.Image:
    """Warm amber-sandstone slab showing a spiral golden ammonite + curved theropod claw/rib fossil."""
    im = Image.new("RGBA", (32, 32), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    # Fractured warm sedimentary ochre rock tablet
    slab = [(5, 9), (12, 4), (24, 5), (28, 13), (26, 24), (17, 28), (6, 25), (3, 17)]
    d.polygon(slab, fill=(138, 102, 66, 255))
    inner = [(7, 10), (13, 6), (22, 7), (25, 13), (24, 22), (16, 26), (8, 23), (5, 17)]
    d.polygon(inner, fill=(168, 128, 84, 255))
    # Subtle warm highlight along top-left fracture bevel
    d.line([(6, 16), (7, 10), (13, 6), (22, 7)], fill=(196, 158, 108, 255), width=1)
    # Golden-amber crystalline mineral fissure
    for ax, ay in ((9, 21), (10, 20), (11, 19), (22, 10), (23, 11)):
        px(im, ax, ay, (238, 164, 48, 255))

    # Crisp Fibonacci spiral Ammonite & Ivory Rib imprint in center
    cx, cy = 14.5, 14.5
    for step in range(95):
        t = step * 0.14
        rad = 0.6 + 0.62 * t
        x = int(round(cx + rad * math.cos(t)))
        y = int(round(cy + rad * math.sin(t)))
        if 7 <= x <= 23 and 7 <= y <= 23:
            col = (246, 236, 206, 255) if step % 6 != 0 else (206, 178, 126, 255)
            px(im, x, y, col)
            px(im, x + 1, y, (236, 218, 176, 255))
    # Curved sharp theropod claw silhouette on bottom-right quadrant
    for dx, dy in ((18, 22), (19, 21), (20, 20), (21, 18), (22, 16), (20, 22), (21, 20)):
        px(im, dx, dy, (252, 242, 216, 255))
    px(im, 23, 15, (255, 252, 238, 255))
    return add_outline(im, (38, 24, 14, 255))


def draw_ice_age_fossil() -> Image.Image:
    """Frost-blue permafrost slate housing a bold sweeping ivory mammoth tusk & sabertooth fang."""
    im = Image.new("RGBA", (32, 32), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    # Angular dark frost-slate permafrost rock chunk for high contrast behind ivory bone
    chunk = [(6, 6), (17, 3), (26, 8), (28, 19), (22, 27), (10, 28), (4, 21), (4, 11)]
    d.polygon(chunk, fill=(46, 74, 106, 255))
    inner = [(8, 8), (16, 5), (24, 9), (25, 18), (20, 25), (11, 25), (6, 19), (6, 12)]
    d.polygon(inner, fill=(68, 108, 148, 255))
    # Crystalline frost specular rim & glowing glacier fractures
    d.line([(6, 12), (8, 8), (16, 5), (24, 9)], fill=(156, 224, 255, 255), width=1)
    for fx, fy in ((8, 11), (9, 12), (21, 22), (22, 21), (19, 15)):
        px(im, fx, fy, (112, 234, 255, 255))

    # Recessed dark shadow bed then bold continuous sweeping Ivory Mammoth Tusk
    tusk_pts = [(8, 19), (11, 22), (16, 22), (20, 19), (22, 14), (21, 9)]
    for i in range(len(tusk_pts) - 1):
        x0, y0 = tusk_pts[i]
        x1, y1 = tusk_pts[i + 1]
        d.line((x0, y0 + 1, x1, y1 + 1), fill=(36, 54, 78, 255), width=3)
    for i in range(len(tusk_pts) - 1):
        d.line((tusk_pts[i], tusk_pts[i + 1]), fill=(224, 232, 242, 255), width=3)
    for i in range(len(tusk_pts) - 1):
        d.line(((tusk_pts[i][0], tusk_pts[i][1] - 1), (tusk_pts[i + 1][0], tusk_pts[i + 1][1] - 1)), fill=(252, 250, 242, 255), width=1)

    # Prominent sabertooth skull/fang tooth top-left with dark shadow edge
    d.polygon([(9, 9), (15, 9), (13, 17), (10, 14)], fill=(36, 54, 78, 255))
    d.polygon([(9, 8), (14, 8), (12, 16), (10, 13)], fill=(244, 246, 250, 255))
    px(im, 21, 8, (255, 255, 255, 255))
    return add_outline(im, (16, 26, 42, 255))


def draw_prehistoric_plant_fossil() -> Image.Image:
    """Dark carbonaceous shale tablet imprinted with an intricate emerald-gold prehistoric fern frond."""
    im = Image.new("RGBA", (32, 32), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    tablet = [(6, 5), (23, 4), (27, 10), (26, 25), (18, 28), (6, 26), (4, 14)]
    d.polygon(tablet, fill=(56, 60, 58, 255))
    inner = [(8, 7), (21, 6), (25, 11), (24, 23), (17, 26), (8, 24), (6, 14)]
    d.polygon(inner, fill=(76, 82, 78, 255))
    d.line([(6, 14), (8, 7), (21, 6)], fill=(118, 126, 120, 255), width=1)
    # Emerald-gold fossilized fern frond spine & paired leaflets
    d.line((10, 23, 21, 9), fill=(198, 214, 96, 255), width=1)
    for step in range(5):
        bx = 12 + step * 2
        by = 21 - step * 3
        span = max(2, 5 - step // 2)
        for k in range(1, span + 1):
            col = (94, 198, 102, 255) if (k + step) % 2 == 0 else (164, 224, 104, 255)
            px(im, bx - k, by - k // 2, col)
            px(im, bx + k // 2, by + k - 1, col)
    px(im, 21, 9, (238, 248, 148, 255))
    return add_outline(im, (18, 22, 20, 255))


# ==============================================================================
# 2. FIVE SEAMLESS 16x16 VANILLA-STYLE FOSSIL ORE BLOCK TEXTURES
# ==============================================================================
MESOZOIC_ORE_PATTERN = [
    "................",
    "..ssss..........",
    ".sWBBWs......sA.",
    ".sBssBBs.....sh.",
    ".sBsWBsB........",
    ".sBAsWsB...sB...",
    "..sBBBs...sWBWs.",
    "...shh...sWBsBs.",
    "........sWBsBsh.",
    ".......sWBsBsh..",
    "..sA...sBsBsh...",
    "..sh...sBsh.sB..",
    "......sWBsh.sWs.",
    "......sshh..ssh.",
    "................",
    "................",
]

ICE_AGE_ORE_PATTERN = [
    "................",
    "..ss............",
    ".sWBs.......sC..",
    ".sWBs.......Ch..",
    "..sBsh..........",
    "...sh......sW...",
    "..........sWBs..",
    ".........sWWBh..",
    "..sC....sWWBh...",
    "..Ch...sWWBh....",
    "..s...sWWBh..C..",
    ".sWBsWWBBh..Ch..",
    "..sWWBBBhh......",
    "...sBhhh........",
    "................",
    "................",
]


def _load_vanilla_host_16(name: str, fallback_rgb, dark_rgb, light_rgb) -> Image.Image:
    if VANILLA_JAR.exists():
        with zipfile.ZipFile(VANILLA_JAR) as z:
            p = f"assets/minecraft/textures/block/{name}.png"
            if p in z.namelist():
                return Image.open(io.BytesIO(z.read(p))).convert("RGBA")
    rng = random.Random("fallback_" + name)
    im = Image.new("RGBA", (16, 16))
    for y in range(16):
        for x in range(16):
            v = rng.random()
            c = dark_rgb if v < 0.25 else light_rgb if v > 0.78 else fallback_rgb
            im.putpixel((x, y), c + (255,))
    return im


def _stamp_ore_16(base_im: Image.Image, pattern: list[str], palette: dict, shadow_factor: float, rim_add: int) -> Image.Image:
    out = base_im.copy()
    for y, row in enumerate(pattern):
        for x, ch in enumerate(row):
            if ch == ".":
                continue
            r, g, b, a = out.getpixel((x, y))
            if ch == "s":
                out.putpixel((x, y), (max(0, int(round(r * shadow_factor))), max(0, int(round(g * shadow_factor))), max(0, int(round(b * shadow_factor))), a))
            elif ch == "h":
                out.putpixel((x, y), (min(255, r + rim_add), min(255, g + rim_add), min(255, b + rim_add), a))
            else:
                out.putpixel((x, y), palette[ch])
    return out


def draw_mesozoic_fossil_ore():
    base = _load_vanilla_host_16("stone", (125, 125, 125), (98, 98, 98), (150, 150, 150))
    pal = {"W": (247, 237, 210, 255), "B": (216, 194, 148, 255), "A": (235, 160, 44, 255)}
    return _stamp_ore_16(base, MESOZOIC_ORE_PATTERN, pal, shadow_factor=0.64, rim_add=18)


def draw_deepslate_mesozoic_fossil_ore():
    base = _load_vanilla_host_16("deepslate", (74, 74, 80), (48, 48, 54), (96, 96, 104))
    pal = {"W": (250, 240, 212, 255), "B": (212, 186, 136, 255), "A": (245, 172, 54, 255)}
    return _stamp_ore_16(base, MESOZOIC_ORE_PATTERN, pal, shadow_factor=0.58, rim_add=16)


def draw_ice_age_fossil_ore():
    base = _load_vanilla_host_16("stone", (125, 125, 125), (98, 98, 98), (150, 150, 150))
    pal = {"W": (246, 251, 255, 255), "B": (200, 222, 236, 255), "C": (92, 216, 255, 255)}
    return _stamp_ore_16(base, ICE_AGE_ORE_PATTERN, pal, shadow_factor=0.64, rim_add=18)


def draw_deepslate_ice_age_fossil_ore():
    base = _load_vanilla_host_16("deepslate", (74, 74, 80), (48, 48, 54), (96, 96, 104))
    pal = {"W": (246, 251, 255, 255), "B": (192, 216, 232, 255), "C": (116, 228, 255, 255)}
    return _stamp_ore_16(base, ICE_AGE_ORE_PATTERN, pal, shadow_factor=0.58, rim_add=16)


def draw_permafrost_ice_age_fossil_ore():
    base = _load_vanilla_host_16("packed_ice", (134, 178, 228), (102, 148, 206), (176, 218, 252))
    pal = {"W": (255, 254, 246, 255), "B": (216, 214, 202, 255), "C": (226, 253, 255, 255)}
    return _stamp_ore_16(base, ICE_AGE_ORE_PATTERN, pal, shadow_factor=0.68, rim_add=18)


# ==============================================================================
# 3. VIBRANT BRIGHT OVERWORLD GRASS & FOLIAGE COLORMAPS (256x256)
# ==============================================================================
def _brighten_colormap(img: Image.Image, sat_mul: float, sat_add: float, val_mul: float, val_add: float, target_hue: float) -> Image.Image:
    src = img.convert("RGBA")
    out = Image.new("RGBA", src.size)
    sp = src.load()
    op = out.load()
    for y in range(src.height):
        for x in range(src.width):
            r, g, b, a = sp[x, y]
            h, s, v = colorsys.rgb_to_hsv(r / 255.0, g / 255.0, b / 255.0)
            if 0.19 <= h <= 0.36:
                h = h * 0.78 + target_hue * 0.22
            s = min(0.84, max(0.0, s * sat_mul + sat_add))
            v = min(0.90, max(0.0, v * val_mul + val_add))
            nr, ng, nb = colorsys.hsv_to_rgb(h, s, v)
            op[x, y] = (int(round(nr * 255)), int(round(ng * 255)), int(round(nb * 255)), a)
    return out


def generate_colormaps():
    with zipfile.ZipFile(VANILLA_JAR) as z:
        vanilla_grass = Image.open(io.BytesIO(z.read("assets/minecraft/textures/colormap/grass.png")))
        vanilla_foliage = Image.open(io.BytesIO(z.read("assets/minecraft/textures/colormap/foliage.png")))

    bright_grass = _brighten_colormap(vanilla_grass, sat_mul=1.18, sat_add=0.05, val_mul=1.13, val_add=0.04, target_hue=0.285)
    bright_foliage = _brighten_colormap(vanilla_foliage, sat_mul=1.12, sat_add=0.03, val_mul=1.09, val_add=0.03, target_hue=0.285)

    out_dir = VANILLA_ASSETS / "textures/colormap"
    out_dir.mkdir(parents=True, exist_ok=True)
    bright_grass.save(out_dir / "grass.png")
    bright_foliage.save(out_dir / "foliage.png")
    return vanilla_grass, bright_grass


# ==============================================================================
# 4. VISUAL PREVIEW SHEET (3 Items + 5 Isometric Ores + Grass Before/After)
# ==============================================================================
def _iso_cube(tex: Image.Image, size: int = 96) -> Image.Image:
    im = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    # Render a crisp 3D isometric voxel block with shaded top, left, and right faces
    t = tex.resize((32, 32), Image.NEAREST)
    pix = t.load()
    cx, cy = size * 0.5, size * 0.52
    u = size * 0.38
    v = size * 0.19
    h = size * 0.42
    d = ImageDraw.Draw(im)

    def quad(pts, col):
        d.polygon(pts, fill=col)

    # Top face (brightness 1.08), Left face (0.86), Right face (0.68)
    for py in range(32):
        for px_i in range(32):
            r, g, b, a = pix[px_i, py]
            u0, u1 = px_i / 32.0, (px_i + 1) / 32.0
            v0, v1 = py / 32.0, (py + 1) / 32.0

            def top_pt(uu, vv):
                return (cx + (uu - vv) * u, cy - h * 0.55 + (uu + vv) * v)

            quad([top_pt(u0, v0), top_pt(u1, v0), top_pt(u1, v1), top_pt(u0, v1)],
                 (min(255, int(r * 1.06)), min(255, int(g * 1.06)), min(255, int(b * 1.06)), a))

            def left_pt(uu, yy):
                return (cx - u + uu * u, cy - h * 0.55 + v + uu * v + yy * h)

            quad([left_pt(u0, v0), left_pt(u1, v0), left_pt(u1, v1), left_pt(u0, v1)],
                 (int(r * 0.86), int(g * 0.86), int(b * 0.86), a))

            def right_pt(vv, yy):
                return (cx + vv * u, cy - h * 0.55 + 2 * v - vv * v + yy * h)

            quad([right_pt(u0, v0), right_pt(u1, v0), right_pt(u1, v1), right_pt(u0, v1)],
                 (int(r * 0.68), int(g * 0.68), int(b * 0.68), a))
    return im


def write_preview(items: dict, blocks: dict, old_grass: Image.Image, new_grass: Image.Image, out_path: str):
    W, H = 1360, 740
    sheet = Image.new("RGBA", (W, H), (14, 18, 26, 255))
    d = ImageDraw.Draw(sheet)

    ft = ImageFont.truetype("C:/Windows/Fonts/segoeuib.ttf", 22) if Path("C:/Windows/Fonts/segoeuib.ttf").exists() else ImageFont.load_default()
    fh = ImageFont.truetype("C:/Windows/Fonts/segoeuib.ttf", 14) if Path("C:/Windows/Fonts/segoeuib.ttf").exists() else ImageFont.load_default()
    fs = ImageFont.truetype("C:/Windows/Fonts/segoeui.ttf", 12) if Path("C:/Windows/Fonts/segoeui.ttf").exists() else ImageFont.load_default()

    d.text((24, 20), "DINOWORLD — THIẾT KẾ LẠI 2 HỆ HÓA THẠCH (ITEM + 5 QUẶNG) & MÀU CỎ OVERWORLD TƯƠI SÁNG", font=ft, fill=(242, 246, 255, 255))
    d.text((24, 50), "Tách biệt hoàn toàn Kỷ Khủng Long (nền vàng hổ phách + cúc đá/móng vuốt) và Kỷ Băng Hà (nền băng lam + ngà Ma Mút)", font=fs, fill=(154, 174, 198, 255))

    # Row 1: 3 Fossil Item Icons (left half) + Overworld Grass Colormap Comparison (right half)
    item_meta = [
        ("mesozoic_fossil", "1. Hóa thạch Kỷ Khủng Long", "Đá cát vàng + Cúc đá + Móng vuốt"),
        ("ice_age_fossil", "2. Hóa thạch Kỷ Băng Hà", "Đá băng lam + Ngà Ma Mút + Răng kiếm"),
        ("prehistoric_plant_fossil", "3. Hóa thạch thực vật", "Đá phiến đen + Lá dương xỉ vàng lục"),
    ]
    for i, (iid, title, desc) in enumerate(item_meta):
        x = 24 + i * 265
        y = 84
        d.rounded_rectangle((x, y, x + 252, y + 230), radius=10, fill=(22, 28, 38, 255), outline=(64, 78, 98, 255), width=2)
        d.text((x + 14, y + 12), title, font=fh, fill=(135, 232, 224, 255))
        d.text((x + 14, y + 32), desc, font=fs, fill=(178, 194, 214, 255))
        icon = items[iid]
        d.rounded_rectangle((x + 16, y + 60, x + 152, y + 196), radius=8, fill=(16, 20, 28, 255), outline=(52, 66, 84, 255))
        sheet.alpha_composite(icon.resize((128, 128), Image.NEAREST), (x + 20, y + 64))
        d.rounded_rectangle((x + 164, y + 96, x + 236, y + 168), radius=8, fill=(186, 186, 186, 255), outline=(96, 96, 96, 255))
        sheet.alpha_composite(icon.resize((48, 48), Image.NEAREST), (x + 176, y + 108))
        d.text((x + 200, y + 180), "Ô túi đồ 3×", font=fs, fill=(168, 184, 204, 255), anchor="mm")

    # Right panel: Before / After Overworld Grass Biome Swatches
    gx, gy = 824, 84
    d.rounded_rectangle((gx, gy, W - 24, gy + 230), radius=10, fill=(22, 28, 38, 255), outline=(64, 78, 98, 255), width=2)
    d.text((gx + 16, gy + 12), "4. MÀU CỎ OVERWORLD (VANILLA → TƯƠI SÁNG)", font=fh, fill=(144, 245, 138, 255))
    d.text((gx + 16, gy + 32), "Lấy trực tiếp từ assets/minecraft/textures/colormap/grass.png", font=fs, fill=(178, 194, 214, 255))
    # Vanilla biome (temp, downfall) -> pixel coordinates (int((1-temp)*255), int((1-temp*downfall)*255))
    biomes = [
        ("Plains (Đồng bằng)", 0.8, 0.4),
        ("Forest (Rừng)", 0.7, 0.8),
        ("Meadow / Birches", 0.6, 0.6),
        ("Jungle (Rừng rậm)", 0.95, 0.9),
        ("Taiga (Lá kim)", 0.25, 0.8),
        ("Savanna (Thảo nguyên)", 0.95, 0.05),
    ]
    op, np_ = old_grass.load(), new_grass.load()
    for row_i, (bname, temp, down) in enumerate(biomes):
        px_c = max(0, min(255, int((1.0 - temp) * 255)))
        py_c = max(0, min(255, int((1.0 - temp * down) * 255)))
        oc = op[px_c, py_c]
        nc = np_[px_c, py_c]
        by = gy + 60 + row_i * 26
        d.text((gx + 16, by + 3), bname, font=fs, fill=(214, 224, 236, 255))
        d.rounded_rectangle((gx + 195, by, gx + 285, by + 20), radius=4, fill=oc, outline=(80, 90, 105, 255))
        d.text((gx + 298, by + 2), "→", font=fs, fill=(192, 220, 192, 255))
        d.rounded_rectangle((gx + 318, by, gx + 430, by + 20), radius=4, fill=nc, outline=(182, 244, 168, 255))
        d.text((gx + 440, by + 3), f"#{nc[0]:02X}{nc[1]:02X}{nc[2]:02X}", font=fs, fill=(168, 242, 162, 255))

    # Row 2: All 5 Redesigned 3D Fossil Ore Blocks
    d.text((24, 336), "5. BỘ 5 KHỐI QUẶNG HÓA THẠCH THIẾT KẾ LẠI (32×32 HD + MÔ HÌNH 3D)", font=fh, fill=(255, 214, 98, 255))
    ore_meta = [
        ("mesozoic_fossil_ore", "Quặng hóa thạch khủng long", "Đá thường + xương vàng hổ phách"),
        ("deepslate_mesozoic_fossil_ore", "Quặng khủng long đá sâu", "Đá sâu + cúc đá & sườn hổ phách"),
        ("ice_age_fossil_ore", "Quặng hóa thạch băng hà", "Đá xám lạnh + ngà & băng lam"),
        ("deepslate_ice_age_fossil_ore", "Quặng băng hà đá sâu", "Đá sâu tối + xương băng trắng"),
        ("permafrost_ice_age_fossil_ore", "Quặng hóa thạch đất băng", "Băng nén trong + ngà Ma Mút"),
    ]
    cw = 258
    for i, (bid, title, desc) in enumerate(ore_meta):
        x = 24 + i * (cw + 8)
        y = 366
        d.rounded_rectangle((x, y, x + cw, y + 344), radius=10, fill=(22, 28, 38, 255), outline=(64, 78, 98, 255), width=2)
        d.text((x + 14, y + 14), title, font=fh, fill=(135, 232, 224, 255))
        d.text((x + 14, y + 34), desc, font=fs, fill=(178, 194, 214, 255))
        tex = blocks[bid]
        cube = _iso_cube(tex, 152)
        sheet.alpha_composite(cube, (x + (cw - 152) // 2, y + 60))
        d.rounded_rectangle((x + (cw - 96) // 2, y + 230, x + (cw + 96) // 2, y + 326), radius=6, fill=(16, 20, 28, 255), outline=(56, 70, 88, 255))
        sheet.alpha_composite(tex.resize((84, 84), Image.NEAREST), (x + (cw - 84) // 2, y + 236))

    out = Path(out_path)
    out.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(out)
    print(f"Saved fossils & bright grass preview to {out} ({sheet.size[0]}x{sheet.size[1]})")


def generate(preview_path: str | None = None):
    item_fns = {
        "mesozoic_fossil": draw_mesozoic_fossil,
        "ice_age_fossil": draw_ice_age_fossil,
        "prehistoric_plant_fossil": draw_prehistoric_plant_fossil,
    }
    items = {}
    for iid, fn in item_fns.items():
        img = fn()
        assert img.size == (32, 32) and img.mode == "RGBA"
        p = ASSETS / f"textures/item/{iid}.png"
        p.parent.mkdir(parents=True, exist_ok=True)
        img.save(p)
        write(ASSETS / f"models/item/{iid}.json", {"parent": "minecraft:item/generated", "textures": {"layer0": f"dinoworld:item/{iid}"}})
        items[iid] = img

    block_fns = {
        "mesozoic_fossil_ore": draw_mesozoic_fossil_ore,
        "deepslate_mesozoic_fossil_ore": draw_deepslate_mesozoic_fossil_ore,
        "ice_age_fossil_ore": draw_ice_age_fossil_ore,
        "deepslate_ice_age_fossil_ore": draw_deepslate_ice_age_fossil_ore,
        "permafrost_ice_age_fossil_ore": draw_permafrost_ice_age_fossil_ore,
    }
    blocks = {}
    for bid, fn in block_fns.items():
        img = fn()
        assert img.size == (16, 16) and img.mode == "RGBA"
        p = ASSETS / f"textures/block/{bid}.png"
        p.parent.mkdir(parents=True, exist_ok=True)
        img.save(p)
        write(ASSETS / f"models/block/{bid}.json", {"parent": "minecraft:block/cube_all", "textures": {"all": f"dinoworld:block/{bid}"}})
        blocks[bid] = img

    old_grass, new_grass = generate_colormaps()
    print(f"Generated {len(items)} bespoke 32x32 fossil items, {len(blocks)} fossil ore blocks, and bright Overworld grass/foliage colormaps.")
    if preview_path:
        write_preview(items, blocks, old_grass, new_grass, preview_path)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--preview", help="Optional path for preview sheet.")
    args = parser.parse_args()
    generate(args.preview)
