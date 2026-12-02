"""Generate 13 bespoke 32x32 pixel-art icons (unique silhouettes, zero vanilla/mod duplication) for DinoWorld gear, maps, weapons, darts, treats & portal cores."""
import argparse
import json
import math
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / "src/generated/resources/assets/dinoworld"

GEAR_IDS = (
    "ancient_explorer_map",
    "ancient_map_fragment",
    "field_scanner_book",
    "basic_tranq_rifle",
    "apex_tranq_rifle",
    "tranq_dart",
    "apex_tranq_dart",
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


def px(im: Image.Image, x: int, y: int, col):
    if 0 <= x < im.width and 0 <= y < im.height:
        im.putpixel((x, y), col)


def add_outline(im: Image.Image, outline=(16, 18, 24, 255)) -> Image.Image:
    """Add a clean 1px 4-neighbor dark outline around all non-transparent pixels."""
    src = im.copy()
    out = Image.new("RGBA", im.size, (0, 0, 0, 0))
    sp = src.load()
    w, h = src.size
    for y in range(h):
        for x in range(w):
            if sp[x, y][3] >= 32:
                continue
            has_nbr = False
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                nx, ny = x + dx, y + dy
                if 0 <= nx < w and 0 <= ny < h and sp[nx, ny][3] >= 128:
                    has_nbr = True
                    break
            if has_nbr:
                out.putpixel((x, y), outline)
    out.alpha_composite(src)
    return out


# ==============================================================================
# 1. EXPEDITION MAPS
# ==============================================================================
def draw_ancient_explorer_map() -> Image.Image:
    im = Image.new("RGBA", (32, 32), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    # Rolled wooden & brass top/bottom scroll rods
    d.rectangle((3, 3, 28, 6), fill=(128, 80, 38, 255))
    d.line((4, 4, 27, 4), fill=(176, 120, 62, 255))
    for rx in (3, 27):
        d.rectangle((rx, 3, rx + 1, 6), fill=(224, 178, 72, 255))

    d.rectangle((3, 24, 28, 27), fill=(128, 80, 38, 255))
    d.line((4, 25, 27, 25), fill=(176, 120, 62, 255))
    for rx in (3, 27):
        d.rectangle((rx, 24, rx + 1, 27), fill=(224, 178, 72, 255))

    # Warm parchment sheet
    d.rectangle((5, 7, 26, 23), fill=(232, 206, 152, 255))
    d.line((6, 7, 25, 7), fill=(184, 146, 86, 255))
    d.line((5, 8, 5, 22), fill=(214, 182, 122, 255))
    d.line((26, 8, 26, 22), fill=(196, 162, 102, 255))

    # Turquoise expedition valley contour + dotted crimson path
    for x, y in ((10, 18), (12, 17), (14, 17), (16, 15), (18, 14), (20, 13)):
        px(im, x, y, (38, 168, 164, 255))
    for x, y in ((12, 14), (14, 12), (17, 11)):
        px(im, x, y, (176, 136, 82, 255))

    # Bold Crimson X mark at top-right
    for i in range(5):
        px(im, 19 + i, 9 + i, (214, 42, 42, 255))
        px(im, 23 - i, 9 + i, (214, 42, 42, 255))
    px(im, 21, 11, (255, 110, 96, 255))

    # Bronze compass medallion anchored at bottom-left
    d.ellipse((3, 17, 13, 27), fill=(196, 146, 52, 255))
    d.ellipse((5, 19, 11, 25), fill=(28, 42, 54, 255))
    d.line((8, 19, 8, 21), fill=(72, 235, 220, 255))
    d.line((8, 23, 8, 25), fill=(230, 82, 68, 255))
    px(im, 8, 22, (255, 236, 152, 255))
    return add_outline(im, (34, 24, 16, 255))


def draw_ancient_map_fragment() -> Image.Image:
    im = Image.new("RGBA", (32, 32), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    # Jagged torn parchment polygon
    poly = [(6, 7), (16, 5), (21, 8), (26, 6), (25, 15), (22, 19), (24, 25), (15, 26), (9, 23), (5, 17)]
    d.polygon(poly, fill=(224, 192, 134, 255))
    # Charred amber edges
    for x, y in ((6, 7), (7, 7), (15, 6), (16, 5), (21, 8), (25, 7), (24, 24), (15, 25), (6, 17)):
        px(im, x, y, (148, 96, 46, 255))
    # Inner lighter parchment fiber highlight
    d.rectangle((9, 10, 21, 20), fill=(238, 212, 158, 255))
    # Dashed red route fragment + partial X in corner
    for x, y in ((11, 18), (13, 16), (15, 15)):
        px(im, x, y, (196, 54, 48, 255))
    for i in range(4):
        px(im, 17 + i, 10 + i, (214, 46, 42, 255))
        px(im, 20 - i, 10 + i, (214, 46, 42, 255))
    # Tiny dark fossil claw impression on left
    d.line((10, 12, 11, 15), fill=(112, 74, 38, 255))
    d.line((12, 11, 13, 15), fill=(112, 74, 38, 255))
    d.line((14, 12, 14, 15), fill=(112, 74, 38, 255))
    return add_outline(im, (38, 26, 16, 255))


# ==============================================================================
# 2. FIELD BIO-SCANNER DEVICE
# ==============================================================================
def draw_field_scanner_book() -> Image.Image:
    im = Image.new("RGBA", (32, 32), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    # Copper antenna + glowing violet amethyst tip on top-left
    d.rectangle((8, 4, 9, 8), fill=(198, 122, 64, 255))
    px(im, 8, 3, (176, 94, 245, 255))
    px(im, 9, 3, (220, 165, 255, 255))
    px(im, 8, 2, (242, 212, 255, 255))

    # Rugged slate handheld tablet chassis
    d.rectangle((6, 7, 25, 28), fill=(52, 66, 82, 255))
    d.line((7, 8, 24, 8), fill=(96, 118, 140, 255))
    d.line((7, 8, 7, 27), fill=(84, 104, 126, 255))
    d.line((7, 28, 24, 28), fill=(30, 38, 48, 255))
    # Bronze corner bumpers
    for bx, by in ((5, 7), (25, 7), (5, 27), (25, 27)):
        px(im, bx, by, (214, 142, 66, 255))

    # Recessed cyan Bio-Radar CRT screen
    d.rectangle((9, 10, 22, 20), fill=(12, 42, 54, 255))
    d.rectangle((10, 11, 21, 19), fill=(18, 86, 104, 255))
    # Sonar crosshair & dino EKG trace
    d.line((15, 11, 15, 19), fill=(32, 146, 164, 255))
    d.line((10, 15, 21, 15), fill=(32, 146, 164, 255))
    d.line((10, 16, 12, 16), fill=(92, 250, 224, 255))
    d.line((12, 16, 14, 12), fill=(92, 250, 224, 255))
    d.line((14, 12, 16, 18), fill=(92, 250, 224, 255))
    d.line((16, 18, 18, 15), fill=(92, 250, 224, 255))
    d.line((18, 15, 21, 15), fill=(92, 250, 224, 255))
    # Radar target dot
    px(im, 19, 12, (255, 220, 72, 255))

    # Tactile keypad & 3 glowing LEDs on lower grip
    d.rectangle((9, 22, 22, 26), fill=(36, 46, 58, 255))
    px(im, 10, 23, (82, 245, 130, 255))
    px(im, 12, 23, (255, 196, 64, 255))
    px(im, 14, 23, (235, 76, 76, 255))
    d.rectangle((17, 23, 21, 25), fill=(76, 98, 122, 255))
    px(im, 18, 24, (132, 224, 246, 255))
    return add_outline(im, (14, 18, 24, 255))


# ==============================================================================
# 3. TRANQUILIZER RIFLES (DIAGONAL SILHOUETTE)
# ==============================================================================
def draw_basic_tranq_rifle() -> Image.Image:
    im = Image.new("RGBA", (32, 32), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    # Warm mahogany shoulder stock & grip (bottom-left)
    d.line((3, 27, 9, 21), fill=(116, 68, 36, 255), width=4)
    d.line((4, 26, 9, 21), fill=(154, 96, 52, 255), width=2)
    d.line((10, 22, 12, 26), fill=(98, 56, 28, 255), width=2)

    # Steel receiver + heavy copper-trimmed barrel up to top-right
    d.line((9, 21, 26, 4), fill=(138, 152, 168, 255), width=3)
    d.line((9, 20, 25, 4), fill=(208, 220, 232, 255), width=1)
    # Copper barrel collar & muzzle tip
    d.rectangle((24, 4, 27, 7), fill=(212, 128, 62, 255))
    d.rectangle((18, 10, 20, 12), fill=(212, 128, 62, 255))
    px(im, 27, 4, (248, 184, 110, 255))

    # Lime-green pneumatic sedative tank slung below barrel
    d.line((14, 20, 21, 13), fill=(52, 148, 68, 255), width=3)
    d.line((15, 19, 20, 14), fill=(122, 246, 112, 255), width=1)

    # Top brass optic scope with bright cyan lens
    d.line((10, 14, 16, 8), fill=(192, 148, 52, 255), width=2)
    px(im, 16, 7, (76, 232, 255, 255))
    px(im, 10, 14, (76, 232, 255, 255))
    return add_outline(im, (16, 18, 22, 255))


def draw_apex_tranq_rifle() -> Image.Image:
    im = Image.new("RGBA", (32, 32), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    # Angular Netherite-obsidian tactical stock & grip
    d.line((3, 27, 11, 19), fill=(48, 42, 54, 255), width=5)
    d.line((4, 26, 10, 20), fill=(76, 68, 86, 255), width=2)
    d.line((10, 22, 12, 27), fill=(42, 36, 48, 255), width=3)
    px(im, 4, 28, (214, 152, 48, 255))

    # Glowing Blaze-Amber energy chamber core inside receiver
    d.rectangle((10, 14, 15, 19), fill=(58, 48, 66, 255))
    d.rectangle((12, 15, 14, 17), fill=(255, 168, 42, 255))
    px(im, 13, 16, (255, 244, 156, 255))

    # Twin split Sculk-Echo Cyan rail barrels reaching top-right
    d.line((12, 16, 26, 2), fill=(22, 92, 108, 255), width=2)
    d.line((13, 15, 27, 2), fill=(68, 242, 232, 255), width=1)
    d.line((15, 19, 29, 5), fill=(22, 92, 108, 255), width=2)
    d.line((16, 18, 29, 6), fill=(68, 242, 232, 255), width=1)
    # Glowing core plasma between rails
    d.line((15, 15, 26, 4), fill=(255, 196, 62, 255), width=1)
    px(im, 27, 4, (255, 255, 220, 255))

    # Diamond hologram sight mounted above chamber
    d.line((10, 12, 15, 7), fill=(68, 60, 78, 255), width=2)
    px(im, 12, 8, (96, 246, 255, 255))
    px(im, 13, 7, (192, 255, 255, 255))
    return add_outline(im, (14, 12, 20, 255))


# ==============================================================================
# 4. TRANQUILIZER DARTS (SYRINGE PROJECTILES)
# ==============================================================================
def draw_tranq_dart() -> Image.Image:
    im = Image.new("RGBA", (32, 32), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    # Sharp steel hypodermic needle tip (top-right)
    d.line((21, 10, 27, 4), fill=(208, 220, 232, 255), width=1)
    px(im, 28, 3, (124, 255, 96, 255))  # serum tip drop

    # Neon-lime glass sedative ampoule cylinder
    d.line((11, 20, 21, 10), fill=(42, 142, 56, 255), width=4)
    d.line((12, 19, 20, 11), fill=(118, 248, 92, 255), width=2)
    # Glass specular highlight + brass cap
    d.line((13, 17, 18, 12), fill=(214, 255, 198, 255), width=1)
    d.rectangle((19, 9, 21, 11), fill=(218, 166, 58, 255))
    d.rectangle((9, 19, 11, 21), fill=(218, 166, 58, 255))

    # Poppy crimson-orange feathered stabilizer tail (bottom-left)
    d.line((4, 27, 10, 21), fill=(198, 48, 38, 255), width=3)
    d.line((4, 23, 8, 23), fill=(238, 78, 52, 255), width=2)
    d.line((8, 24, 8, 28), fill=(238, 78, 52, 255), width=2)
    px(im, 5, 26, (255, 148, 86, 255))
    return add_outline(im, (16, 18, 22, 255))


def draw_apex_tranq_dart() -> Image.Image:
    im = Image.new("RGBA", (32, 32), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    # Jagged Echo-crystal barbed spear needle (top-right)
    d.line((20, 11, 28, 3), fill=(52, 232, 224, 255), width=2)
    px(im, 24, 5, (182, 255, 255, 255))
    px(im, 26, 7, (182, 255, 255, 255))
    px(im, 28, 3, (240, 255, 255, 255))

    # Heavy dark obsidian & golden Glowstone pressurized cryo chamber
    d.line((10, 21, 20, 11), fill=(28, 42, 62, 255), width=5)
    d.line((11, 20, 19, 12), fill=(58, 214, 255, 255), width=2)
    # Golden glowstone containment rings
    for rx, ry in ((18, 12), (14, 16), (11, 19)):
        px(im, rx, ry, (255, 214, 72, 255))
        px(im, rx + 1, ry + 1, (255, 214, 72, 255))

    # Royal purple-violet & gold quad fins
    d.line((3, 28, 10, 21), fill=(154, 62, 228, 255), width=3)
    d.line((3, 23, 8, 23), fill=(192, 102, 255, 255), width=2)
    d.line((8, 24, 8, 29), fill=(192, 102, 255, 255), width=2)
    px(im, 4, 23, (255, 216, 86, 255))
    px(im, 8, 28, (255, 216, 86, 255))
    return add_outline(im, (14, 14, 24, 255))


# ==============================================================================
# 5. TAMING TREATS (3 DISTINCT TIERS)
# ==============================================================================
def draw_basic_taming_treat() -> Image.Image:
    im = Image.new("RGBA", (32, 32), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    # Golden-baked Safari Biscuit Medallion
    d.ellipse((5, 6, 26, 27), fill=(196, 134, 48, 255))
    d.ellipse((7, 8, 24, 25), fill=(236, 186, 82, 255))
    # Braided wheat golden ribbon across bottom rim
    for x in range(8, 24, 2):
        px(im, x, 22, (214, 164, 52, 255))
        px(im, x + 1, 21, (252, 222, 118, 255))
    # Studded ruby-red apple bites
    for ax, ay in ((9, 11), (21, 11), (9, 19), (21, 19)):
        d.rectangle((ax, ay, ax + 1, ay + 1), fill=(214, 42, 48, 255))
        px(im, ax, ay, (255, 112, 98, 255))
    # Sparkling Cyan Diamond-Sugar Star emblem in center
    for i in range(-3, 4):
        px(im, 15 + i, 16, (58, 228, 245, 255))
        px(im, 15, 16 + i, (58, 228, 245, 255))
    d.rectangle((14, 15, 16, 17), fill=(182, 252, 255, 255))
    px(im, 15, 16, (255, 255, 255, 255))
    return add_outline(im, (42, 26, 12, 255))


def draw_amber_taming_treat() -> Image.Image:
    im = Image.new("RGBA", (32, 32), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    # Ivory dino bone skewer protruding diagonally
    d.line((5, 26, 26, 5), fill=(216, 208, 190, 255), width=3)
    d.line((6, 25, 25, 6), fill=(248, 244, 234, 255), width=1)
    for bx, by in ((4, 25), (6, 27), (25, 4), (27, 6)):
        d.rectangle((bx, by, bx + 1, by + 1), fill=(244, 238, 224, 255))

    # Rich seared prime chop center
    d.ellipse((7, 8, 23, 24), fill=(142, 38, 34, 255))
    d.ellipse((9, 10, 21, 22), fill=(188, 62, 52, 255))
    # Marbling + bone eye
    d.ellipse((11, 13, 14, 16), fill=(244, 226, 198, 255))

    # Thick dripping golden-amber honey resin glaze over top-right half
    amber_pts = [(10, 8), (19, 8), (24, 13), (23, 19), (19, 17), (16, 22), (13, 18), (9, 16)]
    d.polygon(amber_pts, fill=(242, 156, 28, 255))
    d.line((12, 10, 19, 10), fill=(255, 228, 114, 255))
    px(im, 16, 13, (255, 248, 188, 255))
    px(im, 15, 21, (255, 212, 76, 255))
    return add_outline(im, (38, 18, 12, 255))


def draw_glacial_taming_treat() -> Image.Image:
    im = Image.new("RGBA", (32, 32), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    # Tusk-ivory skewer
    d.line((6, 25, 25, 6), fill=(208, 218, 228, 255), width=3)
    for bx, by in ((4, 24), (6, 26), (24, 4), (26, 6)):
        d.rectangle((bx, by, bx + 1, by + 1), fill=(236, 244, 252, 255))

    # Spiky serrated ice-crystal ribs sprouting behind/around meat
    spikes = [
        [(15, 3), (12, 10), (18, 10)],
        [(4, 14), (10, 11), (10, 17)],
        [(28, 15), (21, 12), (21, 18)],
        [(9, 6), (13, 12), (7, 13)],
        [(23, 24), (17, 19), (19, 25)],
    ]
    for poly in spikes:
        d.polygon(poly, fill=(84, 218, 248, 255))

    # Deep crimson-berry frozen cut in center
    d.ellipse((9, 10, 22, 23), fill=(122, 36, 58, 255))
    d.ellipse((11, 12, 20, 21), fill=(176, 52, 78, 255))
    # Translucent frost crystal glaze bars + glint
    d.line((11, 12, 19, 16), fill=(154, 246, 255, 255), width=2)
    d.line((12, 19, 18, 13), fill=(214, 255, 255, 255), width=1)
    px(im, 15, 5, (238, 255, 255, 255))
    return add_outline(im, (14, 28, 42, 255))


def draw_apex_taming_treat() -> Image.Image:
    im = Image.new("RGBA", (32, 32), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    # Dark Netherite octagonal laboratory chalice/platter
    dish = [(10, 6), (21, 6), (27, 12), (27, 21), (21, 27), (10, 27), (4, 21), (4, 12)]
    d.polygon(dish, fill=(48, 42, 58, 255))
    d.polygon([(11, 8), (20, 8), (25, 13), (25, 20), (20, 25), (11, 25), (6, 20), (6, 13)], fill=(78, 70, 96, 255))

    # Corner gems (top Amber relics, bottom Cyan/Diamond)
    px(im, 7, 10, (255, 178, 44, 255))
    px(im, 24, 10, (72, 236, 255, 255))
    px(im, 7, 22, (72, 236, 255, 255))
    px(im, 24, 22, (255, 178, 44, 255))

    # Swirling Omega Bio-Feast core (Amber left, Glacial right, Gold top)
    d.ellipse((9, 10, 22, 23), fill=(242, 168, 44, 255))
    d.pieslice((9, 10, 22, 23), start=-60, end=120, fill=(46, 206, 232, 255))
    d.ellipse((12, 13, 19, 20), fill=(255, 234, 132, 255))

    # Radiant 4-point Nether Star crown in center
    for i in range(-5, 6):
        px(im, 15 + i, 16, (255, 252, 228, 255))
        px(im, 15, 16 + i, (255, 252, 228, 255))
    for i in (-2, -1, 1, 2):
        px(im, 15 + i, 16 + i, (255, 220, 96, 255))
        px(im, 15 + i, 16 - i, (255, 220, 96, 255))
    px(im, 15, 16, (255, 255, 255, 255))
    return add_outline(im, (18, 14, 24, 255))


# ==============================================================================
# 6. DIMENSIONAL PORTAL CORES (GYROSCOPE VS HEX-CRYO TESSERACT)
# ==============================================================================
def draw_mesozoic_portal_key() -> Image.Image:
    im = Image.new("RGBA", (32, 32), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    # Outer circular brass/gold astrolabe rings (tilted ellipses simulated cleanly)
    d.ellipse((3, 8, 28, 23), outline=(218, 156, 48, 255), width=2)
    d.ellipse((8, 3, 23, 28), outline=(244, 196, 78, 255), width=2)

    # Central molten volcanic core sphere
    d.ellipse((8, 8, 23, 23), fill=(176, 46, 24, 255))
    d.ellipse((10, 10, 21, 21), fill=(246, 136, 32, 255))
    d.ellipse((12, 12, 19, 19), fill=(255, 218, 72, 255))

    # Glowing Ender-Emerald vertical pupil slit inside core
    d.rectangle((14, 13, 17, 18), fill=(22, 122, 92, 255))
    d.line((15, 13, 16, 18), fill=(96, 255, 188, 255))
    px(im, 15, 15, (224, 255, 238, 255))

    # Cardinal gold rivet nodes + ember sparks
    for rx, ry in ((15, 3), (16, 3), (15, 28), (16, 28), (3, 15), (28, 15)):
        px(im, rx, ry, (255, 242, 156, 255))
    px(im, 6, 6, (255, 152, 48, 255))
    px(im, 25, 25, (255, 152, 48, 255))
    return add_outline(im, (28, 14, 10, 255))


def draw_ice_age_portal_key() -> Image.Image:
    im = Image.new("RGBA", (32, 32), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    # 6-pointed Quartz-Diamond Frost Star Cage
    cx, cy = 15.5, 15.5
    for ang_deg in range(0, 360, 60):
        rad = math.radians(ang_deg)
        x1 = int(round(cx + 12.0 * math.cos(rad)))
        y1 = int(round(cy + 12.0 * math.sin(rad)))
        d.line((int(cx), int(cy), x1, y1), fill=(142, 234, 255, 255), width=2)
        px(im, x1, y1, (240, 255, 255, 255))

    # Hexagonal quartz ring
    hex_pts = []
    for ang_deg in range(30, 390, 60):
        rad = math.radians(ang_deg)
        hex_pts.append((int(round(cx + 9.5 * math.cos(rad))), int(round(cy + 9.5 * math.sin(rad)))))
    d.polygon(hex_pts, outline=(196, 246, 255, 255), fill=(28, 98, 156, 255))

    # Swirling Deep Sapphire-Cyan Cryo Prism Core
    d.ellipse((10, 10, 21, 21), fill=(42, 168, 232, 255))
    d.polygon([(15, 10), (21, 16), (15, 22), (10, 16)], fill=(128, 246, 255, 255))
    d.rectangle((14, 14, 17, 17), fill=(242, 255, 255, 255))
    return add_outline(im, (14, 24, 42, 255))


# ==============================================================================
# 7. GROWTH SERUM & STUNT ELIXIR PHIALS
# ==============================================================================
def draw_growth_serum() -> Image.Image:
    im = Image.new("RGBA", (32, 32), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    # Cork & gold neck collar
    d.rectangle((11, 3, 16, 6), fill=(168, 114, 58, 255))
    d.rectangle((10, 6, 17, 8), fill=(232, 182, 62, 255))
    # Rounded glowing amber-ruby bio-flask
    d.rounded_rectangle((6, 9, 21, 27), radius=4, fill=(46, 58, 72, 255))
    d.rounded_rectangle((8, 12, 19, 25), radius=3, fill=(216, 64, 38, 255))
    d.rounded_rectangle((8, 16, 19, 25), radius=2, fill=(255, 168, 44, 255))
    # Specular glass sheen
    d.line((9, 13, 9, 22), fill=(255, 238, 188, 255), width=1)
    # Bold bright lime-gold upward growth arrow badge on right
    d.rectangle((23, 13, 25, 24), fill=(116, 248, 86, 255))
    d.polygon([(20, 14), (24, 7), (28, 14)], fill=(148, 255, 112, 255))
    px(im, 24, 9, (255, 255, 210, 255))
    return add_outline(im, (22, 16, 18, 255))


def draw_stunt_elixir() -> Image.Image:
    im = Image.new("RGBA", (32, 32), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    # Crystal stopper & silver ring
    d.rectangle((11, 4, 16, 7), fill=(182, 228, 255, 255))
    d.rectangle((10, 7, 17, 9), fill=(146, 162, 182, 255))
    # Angular diamond cryo-violet flask
    d.polygon([(11, 9), (16, 9), (21, 17), (18, 27), (9, 27), (6, 17)], fill=(48, 52, 76, 255))
    d.polygon([(11, 13), (16, 13), (19, 18), (16, 25), (11, 25), (8, 18)], fill=(124, 62, 214, 255))
    d.polygon([(11, 18), (16, 18), (18, 21), (16, 25), (11, 25), (9, 21)], fill=(72, 218, 248, 255))
    px(im, 10, 15, (214, 246, 255, 255))
    # Bold downward cryo-cyan shrink chevron/arrow on right
    d.rectangle((23, 9, 25, 19), fill=(76, 228, 255, 255))
    d.polygon([(20, 18), (24, 26), (28, 18)], fill=(162, 248, 255, 255))
    px(im, 24, 23, (255, 255, 255, 255))
    return add_outline(im, (14, 18, 28, 255))


def draw_dino_saddle() -> Image.Image:
    im = Image.new("RGBA", (32, 32), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    # Crimson armored saddle blanket drape
    d.polygon([(5, 13), (26, 13), (27, 23), (21, 21), (10, 21), (4, 23)], fill=(142, 28, 36, 255))
    d.line((5, 22, 10, 20), fill=(214, 172, 68, 255), width=1)
    d.line((21, 20, 26, 22), fill=(214, 172, 68, 255), width=1)
    # Sculpted chocolate-leather seat + raised cantle & pommel
    d.rounded_rectangle((7, 9, 24, 18), radius=3, fill=(116, 62, 28, 255))
    d.rectangle((9, 6, 13, 12), fill=(154, 88, 42, 255))
    d.rectangle((18, 7, 22, 12), fill=(154, 88, 42, 255))
    d.rectangle((11, 10, 20, 15), fill=(184, 108, 54, 255))
    # Dinosaur bone protective side horn guards
    d.polygon([(8, 6), (10, 4), (11, 8)], fill=(238, 228, 202, 255))
    d.polygon([(23, 6), (21, 4), (20, 8)], fill=(238, 228, 202, 255))
    # Golden armor crest buckle & center rivet
    d.rectangle((14, 12, 17, 16), fill=(248, 198, 62, 255))
    px(im, 15, 13, (255, 244, 172, 255))
    # Iron stirrup straps & steel stirrup D-rings on left/right
    d.line((9, 18, 9, 25), fill=(86, 48, 22, 255), width=2)
    d.line((22, 18, 22, 25), fill=(86, 48, 22, 255), width=2)
    d.rectangle((7, 24, 11, 28), outline=(188, 202, 218, 255), width=1)
    d.rectangle((20, 24, 24, 28), outline=(188, 202, 218, 255), width=1)
    px(im, 8, 25, (232, 242, 255, 255))
    px(im, 21, 25, (232, 242, 255, 255))
    return add_outline(im, (24, 16, 14, 255))


RENDERERS = {
    "ancient_explorer_map": draw_ancient_explorer_map,
    "ancient_map_fragment": draw_ancient_map_fragment,
    "field_scanner_book": draw_field_scanner_book,
    "basic_tranq_rifle": draw_basic_tranq_rifle,
    "apex_tranq_rifle": draw_apex_tranq_rifle,
    "tranq_dart": draw_tranq_dart,
    "apex_tranq_dart": draw_apex_tranq_dart,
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


def write_preview_sheet(icons_by_id, out_path: str):
    vi = json.loads((ASSETS / "lang/vi_vn.json").read_text(encoding="utf-8"))
    en = json.loads((ASSETS / "lang/en_us.json").read_text(encoding="utf-8"))
    cols, rows = 4, 4
    cw, ch = 316, 212
    pad, top_h = 24, 78
    W, H = pad * 2 + cols * cw, pad * 2 + top_h + rows * ch
    sheet = Image.new("RGBA", (W, H), (16, 20, 28, 255))
    d = ImageDraw.Draw(sheet)

    ft = ImageFont.truetype("C:/Windows/Fonts/segoeuib.ttf", 22) if Path("C:/Windows/Fonts/segoeuib.ttf").exists() else ImageFont.load_default()
    fh = ImageFont.truetype("C:/Windows/Fonts/segoeuib.ttf", 14) if Path("C:/Windows/Fonts/segoeuib.ttf").exists() else ImageFont.load_default()
    fs = ImageFont.truetype("C:/Windows/Fonts/segoeui.ttf", 11) if Path("C:/Windows/Fonts/segoeui.ttf").exists() else ImageFont.load_default()

    d.text((pad, pad), "DINOWORLD — 16 ICON 32×32 ĐỘC QUYỀN (BẢN ĐỒ, SỔ QUÉT, SÚNG, ĐẠN, MỒI, THUỐC, YÊN CƯỠI, LÕI CỔNG)", font=ft, fill=(242, 246, 255, 255))
    d.text((pad, pad + 32), "Thiết kế hoàn toàn mới không trùng vanilla hay bất kỳ item nào trong mod · Trái: 4× (128px) · Phải: ô túi đồ 3× (48px)",
           font=fs, fill=(154, 174, 198, 255))

    descs = {
        "ancient_explorer_map": "Cuộn bản đồ da dê + la bàn đồng + X đỏ",
        "ancient_map_fragment": "Mảnh giấy xé viền cháy + dấu vuốt",
        "field_scanner_book": "Máy quét + ăng-ten tím + radar 48m",
        "basic_tranq_rifle": "Súng hơi + ống thuốc mê xanh",
        "apex_tranq_rifle": "Railgun Netherite + nòng kép Echo",
        "tranq_dart": "Ống tiêm mê neon + đuôi lông đỏ",
        "apex_tranq_dart": "Phi tiêu Echo + 4 cánh tím vàng",
        "basic_taming_treat": "Bánh quy lúa mì + táo + kim cương",
        "amber_taming_treat": "Thịt xiên xương phủ hổ phách",
        "glacial_taming_treat": "Thịt đông kết gai băng xanh",
        "apex_taming_treat": "Đĩa Netherite 3 tinh chất + Sao",
        "growth_serum": "Bình hổ phách-đỏ + mũi tên tăng lớn",
        "stunt_elixir": "Lọ tinh thể tím-lam + mũi tên thu bé",
        "dino_saddle": "Yên da giáp xương khủng long + bàn đạp thép",
        "mesozoic_portal_key": "Con quay đồng thau + mắt Ender",
        "ice_age_portal_key": "Bông tuyết thạch anh + lõi băng",
    }

    for idx, gid in enumerate(GEAR_IDS):
        r, c = divmod(idx, cols)
        x = pad + c * cw
        y = pad + top_h + r * ch
        d.rounded_rectangle((x + 6, y + 6, x + cw - 6, y + ch - 6), radius=10, fill=(26, 33, 44, 255), outline=(64, 78, 98, 255), width=2)
        title = vi.get(f"item.dinoworld.{gid}", en.get(f"item.dinoworld.{gid}", gid))
        d.text((x + 16, y + 16), f"{idx + 1}. {title}", font=fh, fill=(135, 232, 224, 255))
        d.text((x + 16, y + 36), descs[gid], font=fs, fill=(178, 194, 214, 255))

        icon = icons_by_id[gid]
        bx, by = x + 16, y + 58
        d.rounded_rectangle((bx, by, bx + 136, by + 136), radius=8, fill=(20, 26, 34, 255), outline=(54, 68, 86, 255))
        sheet.alpha_composite(icon.resize((128, 128), Image.NEAREST), (bx + 4, by + 4))

        rx = x + 162
        d.rounded_rectangle((rx, by, x + cw - 16, by + 136), radius=8, fill=(198, 198, 198, 255), outline=(92, 92, 92, 255))
        sx, sy = rx + (x + cw - 16 - rx - 54) // 2, y + 86
        d.rectangle((sx, sy, sx + 53, sy + 53), fill=(139, 139, 139, 255))
        d.line((sx, sy, sx + 50, sy), fill=(55, 55, 55, 255), width=3)
        d.line((sx, sy, sx, sy + 50), fill=(55, 55, 55, 255), width=3)
        d.line((sx + 3, sy + 52, sx + 53, sy + 52), fill=(255, 255, 255, 255), width=3)
        d.line((sx + 52, sy + 3, sx + 52, sy + 53), fill=(255, 255, 255, 255), width=3)
        sheet.alpha_composite(icon.resize((48, 48), Image.NEAREST), (sx + 3, sy + 3))
        d.text(((rx + x + cw - 16) // 2, by + 120), "Ô túi đồ 3×", font=fs, fill=(48, 48, 48, 255), anchor="mm")

    out = Path(out_path)
    out.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(out)
    print(f"Saved 15-gear showcase preview to {out} ({sheet.size[0]}x{sheet.size[1]})")


def generate(preview_path=None):
    generated = {}
    for gid, fn in RENDERERS.items():
        icon = fn()
        assert icon.size == (32, 32) and icon.mode == "RGBA"
        tex_path = ASSETS / f"textures/item/{gid}.png"
        tex_path.parent.mkdir(parents=True, exist_ok=True)
        icon.save(tex_path)
        write(ASSETS / f"models/item/{gid}.json", {
            "parent": "minecraft:item/generated",
            "textures": {"layer0": f"dinoworld:item/{gid}"},
        })
        generated[gid] = icon
    print(f"Generated {len(generated)} bespoke 32x32 textures & item models.")
    if preview_path:
        write_preview_sheet(generated, preview_path)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--preview", help="Optional path for comparison preview sheet.")
    args = parser.parse_args()
    generate(args.preview)
