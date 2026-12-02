"""Generate 32x32 Embryo A, Natural Egg (Spawn Egg B style), and Spawn Egg C assets for all 127 species."""
import argparse
import json
import math
import sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont

TOOLS_DIR = Path(__file__).resolve().parent
if str(TOOLS_DIR) not in sys.path:
    sys.path.insert(0, str(TOOLS_DIR))

import generate_dna_art as dna

ROOT = dna.ROOT
MANIFEST = dna.MANIFEST
ASSETS = dna.ASSETS

SUITE_PREVIEW_SPECIES = [
    ("t_rex", "T. rex (Khủng long)"),
    ("triceratops", "Triceratops (3 sừng)"),
    ("woolly_mammoth", "Ma mút (Kỷ Băng Hà)"),
    ("pteranodon", "Pteranodon (Sải cánh)"),
    ("giant_stingray", "Cá đuối khổng lồ"),
    ("indoraptor", "Indoraptor (Superhybrid)"),
]


def _clamp_rgb(rgb):
    return tuple(max(0, min(255, int(round(c)))) for c in rgb)


def extract_shell_palette(sp, tex_arr):
    """Extract cohesive species-tinted shell base, spot, and rim colors from texture."""
    pal = dna.era_palette(sp)
    flat = tex_arr.reshape(-1, 4)
    lum = flat[:, 0].astype(np.int32) + flat[:, 1].astype(np.int32) + flat[:, 2].astype(np.int32)
    mask = (flat[:, 3] > 200) & (lum > 75) & (lum < 680)
    pts = flat[mask, :3] if np.any(mask) else np.array([[180, 165, 140]])
    med = np.median(pts, axis=0)
    sat = pts.max(axis=1).astype(np.int32) - pts.min(axis=1).astype(np.int32)
    accent = pts[int(np.argmax(sat))] if len(pts) > 0 else med

    if pal["kind"] == "hybrid":
        base = _clamp_rgb((med[0] * 0.25 + 48 * 0.75, med[1] * 0.25 + 36 * 0.75, med[2] * 0.25 + 70 * 0.75))
        if len(sat) > 0 and sat.max() >= 60:
            spot = _clamp_rgb((accent[0] * 0.5 + pal["primary"][0] * 0.5, accent[1] * 0.5 + pal["primary"][1] * 0.5, accent[2] * 0.5 + pal["primary"][2] * 0.5))
        else:
            spot = _clamp_rgb(pal["secondary"])
        rim_tint = _clamp_rgb(pal["primary"])
    elif pal["kind"] == "ice_age":
        base = _clamp_rgb((med[0] * 0.32 + 206 * 0.68, med[1] * 0.32 + 226 * 0.68, med[2] * 0.32 + 236 * 0.68))
        spot = _clamp_rgb((med[0] * 0.45 + pal["primary"][0] * 0.55, med[1] * 0.45 + pal["primary"][1] * 0.55, med[2] * 0.45 + pal["primary"][2] * 0.55))
        rim_tint = _clamp_rgb(pal["secondary"])
    else:
        base = _clamp_rgb((med[0] * 0.42 + 216 * 0.58, med[1] * 0.42 + 196 * 0.58, med[2] * 0.42 + 158 * 0.58))
        dark_accent = tuple(int(c * 0.55) for c in pal["primary"])
        spot = _clamp_rgb((accent[0] * 0.55 + dark_accent[0] * 0.45, accent[1] * 0.55 + dark_accent[1] * 0.45, accent[2] * 0.55 + dark_accent[2] * 0.45))
        rim_tint = _clamp_rgb(pal["bright"])
    return base, spot, rim_tint


def egg_inside(x, y, cx=15.5, cy=16.5, rx=10.6, ry=13.2):
    """Organic tapered egg metric r <= 1.0."""
    ny = (y - cy) / ry
    taper = 0.85 + 0.17 * ny
    nx = (x - cx) / (rx * max(0.35, taper))
    return nx * nx + ny * ny


def paint_speckled_egg(im, sp, shell_palette, cy=16.5, rx=10.6, ry=13.2, y_min=0):
    """Paint shaded organic speckled egg directly onto RGBA canvas."""
    base, spot, _ = shell_palette
    pal = dna.era_palette(sp)
    spots = [(11, 13, 1.8), (19, 11, 1.6), (21, 18, 2.2), (10, 21, 2.0), (16, 25, 1.8), (22, 23, 1.4), (13, 8, 1.4)]

    for y in range(max(y_min, 2), 31):
        for x in range(3, 29):
            d = egg_inside(x, y, cx=15.5, cy=cy, rx=rx, ry=ry)
            if d > 1.0:
                continue
            if d >= 0.85:
                outline = (
                    (22, 20, 26, 255)
                    if (x + y > 28)
                    else (max(20, int(base[0] * 0.45)), max(20, int(base[1] * 0.45)), max(20, int(base[2] * 0.45)), 255)
                )
                im.putpixel((x, y), outline)
                continue

            nx, ny = (x - 15.5) / rx, (y - cy) / ry
            shade = max(0.58, min(1.18, 0.96 - 0.24 * nx - 0.22 * ny))
            c = list(base)
            for sx, sy, sr in spots:
                if (x - sx) ** 2 + (y - sy) ** 2 <= sr ** 2:
                    c = list(spot)
                    break
            if pal["kind"] == "hybrid" and (x * 3 + y * 5) % 19 == 0:
                c = list(pal["primary"])

            hi = 36 if (-0.55 < nx < -0.22 and -0.65 < ny < -0.20) else 0
            col = (
                max(0, min(255, int(c[0] * shade + hi))),
                max(0, min(255, int(c[1] * shade + hi))),
                max(0, min(255, int(c[2] * shade + hi))),
                255,
            )
            im.putpixel((x, y), col)


def choose_full_body_camera(tris, sid):
    """Choose readable 3D full-body camera angle matched to creature body proportions."""
    if not tris:
        return (24.0, 12.0)
    if sid in dna.FLAT_TOP_IDS:
        return (32.0, 56.0)
    pts = np.array([v for t in tris for v in (t[0], t[1], t[2])], dtype=np.float64)
    bx = pts[:, 0].max() - pts[:, 0].min()
    by = pts[:, 1].max() - pts[:, 1].min()
    bz = max(1e-4, pts[:, 2].max() - pts[:, 2].min())
    if bx > 0.85 * bz:
        return (38.0, 26.0)
    if by < 0.30 * bz:
        return (32.0, 32.0)
    return (24.0, 12.0)


def render_portrait_auto(bones, all_tris, tex_arr, sp, target_w, target_h, head_only=True, dark_bg=True):
    """Render 3D head or full-body sprite padded by 1px with background-aware contrast rim."""
    pal = dna.era_palette(sp)
    if head_only:
        bfilter, full_body = dna.select_portrait_bones(bones, sp["id"])
        tris = all_tris if bfilter is None else dna.extract_triangles(bones, bfilter)
        yaw, pitch = dna.choose_camera(tris, full_body, sp["id"])
    else:
        tris = all_tris
        yaw, pitch = choose_full_body_camera(tris, sp["id"])

    im = dna.rasterize_model(tris, tex_arr, target_w, target_h, yaw_deg=yaw, pitch_deg=pitch, padding=0.04, ss=3)
    arr = np.array(im, dtype=np.uint8)
    opaque = arr[:, :, 3] > 0
    luma = float((0.3 * arr[opaque, 0] + 0.59 * arr[opaque, 1] + 0.11 * arr[opaque, 2]).mean()) if np.any(opaque) else 128.0
    if luma < 68.0:
        im = dna.rasterize_model(
            tris,
            tex_arr,
            target_w,
            target_h,
            yaw_deg=yaw,
            pitch_deg=pitch,
            padding=0.04,
            ss=3,
            saturation_boost=1.24,
            contrast_boost=1.12,
            brightness_lift=18.0,
        )
        outline_col = pal["rim"] if dark_bg else (16, 20, 28, 255)
    else:
        outline_col = (16, 20, 28, 255)

    padded = Image.new("RGBA", (target_w + 2, target_h + 2), (0, 0, 0, 0))
    padded.paste(im, (1, 1))
    return dna.add_outline(padded, outline_col)


def place_centered(canvas, sprite, box_x, box_y, box_w, box_h):
    bb = sprite.getbbox()
    if not bb:
        return
    c = sprite.crop(bb)
    tmp = Image.new("RGBA", (box_w, box_h), (0, 0, 0, 0))
    tmp.alpha_composite(c, ((box_w - c.width) // 2, (box_h - c.height) // 2))
    canvas.alpha_composite(tmp, (box_x, box_y))


def render_embryo_a(sp, bones, all_tris, juv_tex):
    """Embryo A (32x32): Bio-Incubation Pod with steel caps, nutrient bath, LEDs & juvenile sprite."""
    pal = dna.era_palette(sp)
    diet_col = dna.DIET_COLORS.get(sp["diet"], (200, 200, 200))
    im = Image.new("RGBA", (32, 32), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)

    d.rectangle((6, 6, 25, 25), outline=(42, 58, 76, 255))
    c0 = (26, 48, 58) if pal["kind"] != "hybrid" else (46, 26, 72)
    c1 = pal["primary"]
    for y in range(7, 25):
        grad = 0.35 + 0.55 * (y - 7) / 17.0
        col = (
            int(c0[0] * (1 - 0.38 * grad) + c1[0] * 0.38 * grad),
            int(c0[1] * (1 - 0.38 * grad) + c1[1] * 0.38 * grad),
            int(c0[2] * (1 - 0.38 * grad) + c1[2] * 0.38 * grad),
            235,
        )
        for x in range(7, 25):
            im.putpixel((x, y), col)

    d.line((7, 7, 24, 7), fill=(*pal["secondary"], 180))
    d.line((8, 9, 8, 22), fill=(210, 242, 255, 190))
    d.line((23, 9, 23, 22), fill=(24, 34, 46, 150))
    for bx, by in [(10, 11), (21, 13), (11, 21), (20, 22)]:
        im.putpixel((bx, by), (*pal["bright"], 240))

    for y0, y1 in [(2, 6), (25, 29)]:
        d.rectangle((5, y0, 26, y1), fill=(52, 64, 78, 255), outline=(18, 24, 30, 255))
        d.line((6, y0 + 1, 25, y0 + 1), fill=(122, 140, 158, 255))
        d.line((6, y1 - 1, 25, y1 - 1), fill=(28, 36, 44, 255))
    for cx, cy in [(5, 2), (26, 2), (5, 29), (26, 29)]:
        im.putpixel((cx, cy), (0, 0, 0, 0))
    d.rectangle((10, 4, 21, 4), fill=(*diet_col, 255))
    if sp.get("hybrid"):
        d.rectangle((16, 4, 21, 4), fill=(*pal["secondary"], 255))
    d.rectangle((9, 27, 22, 27), fill=(*pal["primary"], 255))

    juv = render_portrait_auto(bones, all_tris, juv_tex, sp, 16, 15, head_only=False, dark_bg=True)
    place_centered(im, juv, 7, 7, 18, 18)

    for gy in (10, 11, 14, 15):
        r, g, b, a = im.getpixel((8, gy))
        if a > 0:
            im.putpixel((8, gy), (min(255, r + 40), min(255, g + 45), min(255, b + 50), 255))
    return im


def render_natural_egg(sp, bones, all_tris, male_tex, shell_palette):
    """Natural Egg (32x32): Intact speckled prehistoric egg matching species + 3D head portrait."""
    pal = dna.era_palette(sp)
    im = Image.new("RGBA", (32, 32), (0, 0, 0, 0))
    paint_speckled_egg(im, sp, shell_palette, cy=16.5, rx=10.6, ry=13.2)
    head = render_portrait_auto(bones, all_tris, male_tex, sp, 16, 16, head_only=True, dark_bg=(pal["kind"] == "hybrid"))
    place_centered(im, head, 7, 8, 18, 18)
    return im


def render_spawn_egg_c(sp, bones, all_tris, male_tex, shell_palette):
    """Spawn Egg C (32x32): Lab Pedestal Egg with steel base, LED strip & full-body adult sprite."""
    pal = dna.era_palette(sp)
    diet_col = dna.DIET_COLORS.get(sp["diet"], (200, 200, 200))
    im = Image.new("RGBA", (32, 32), (0, 0, 0, 0))

    paint_speckled_egg(im, sp, shell_palette, cy=13.5, rx=9.6, ry=11.4, y_min=2)
    d = ImageDraw.Draw(im)
    d.rectangle((5, 22, 26, 29), fill=(48, 60, 74, 255), outline=(18, 24, 30, 255))
    d.line((6, 23, 25, 23), fill=(122, 140, 158, 255))
    d.line((6, 28, 25, 28), fill=(26, 34, 42, 255))
    for cx, cy in [(5, 22), (26, 22), (5, 29), (26, 29)]:
        im.putpixel((cx, cy), (0, 0, 0, 0))
    d.rectangle((9, 25, 22, 26), fill=(*diet_col, 255))
    if sp.get("hybrid"):
        d.rectangle((16, 25, 22, 26), fill=(*pal["secondary"], 255))
    d.line((8, 22, 23, 22), fill=(*pal["primary"], 255))

    mini = render_portrait_auto(bones, all_tris, male_tex, sp, 17, 15, head_only=False, dark_bg=(pal["kind"] == "hybrid"))
    place_centered(im, mini, 6, 6, 20, 17)
    return im


def write_contact_sheet(items, title_text, out_path):
    cols = 13
    rows = math.ceil(len(items) / cols)
    cw, ch = 108, 96
    pad = 20
    top = 56
    w = pad * 2 + cols * cw
    h = pad * 2 + top + rows * ch
    sheet = Image.new("RGBA", (w, h), (20, 24, 32, 255))
    d = ImageDraw.Draw(sheet)

    font_title = ImageFont.truetype("C:/Windows/Fonts/segoeuib.ttf", 20) if Path("C:/Windows/Fonts/segoeuib.ttf").exists() else ImageFont.load_default()
    font_lbl = ImageFont.truetype("C:/Windows/Fonts/segoeui.ttf", 10) if Path("C:/Windows/Fonts/segoeui.ttf").exists() else ImageFont.load_default()
    d.text((pad, pad), title_text, font=font_title, fill=(242, 246, 252, 255))

    for idx, (sid, img) in enumerate(items):
        r, c = divmod(idx, cols)
        x = pad + c * cw
        y = pad + top + r * ch
        d.rounded_rectangle((x + 3, y + 3, x + cw - 3, y + ch - 3), radius=6, fill=(32, 38, 48, 255), outline=(58, 68, 84, 255))
        zoomed = img.resize((64, 64), Image.NEAREST)
        sheet.alpha_composite(zoomed, (x + (cw - 64) // 2, y + 8))
        label = sid if len(sid) <= 16 else sid[:15] + "…"
        d.text((x + cw // 2, y + 82), label, font=font_lbl, fill=(208, 218, 232, 255), anchor="mm")

    out = Path(out_path)
    out.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(out)
    print(f"Saved contact sheet ({len(items)} items) to {out}")


def write_four_item_suite_preview(by_id, out_path):
    font_title = ImageFont.truetype("C:/Windows/Fonts/segoeuib.ttf", 16) if Path("C:/Windows/Fonts/segoeuib.ttf").exists() else ImageFont.load_default()
    font_lbl = ImageFont.truetype("C:/Windows/Fonts/segoeuib.ttf", 14) if Path("C:/Windows/Fonts/segoeuib.ttf").exists() else ImageFont.load_default()
    font_sub = ImageFont.truetype("C:/Windows/Fonts/segoeui.ttf", 12) if Path("C:/Windows/Fonts/segoeui.ttf").exists() else ImageFont.load_default()

    headers = ["DNA (Bản 3)", "Embryo (A)", "Egg Tự nhiên", "Spawn Egg (C)"]
    slot_px = 54
    col_gap = 28
    lbl_w = 216
    row_h = slot_px + 12
    pad = 22
    w = pad * 2 + lbl_w + len(headers) * slot_px + (len(headers) - 1) * col_gap + 16
    h = pad * 2 + 62 + len(SUITE_PREVIEW_SPECIES) * row_h

    inv = Image.new("RGBA", (w, h), (28, 32, 38, 255))
    d = ImageDraw.Draw(inv)
    px0, py0, px1, py1 = 10, 10, w - 10, h - 10
    d.rectangle((px0, py0, px1, py1), fill=(198, 198, 198, 255), outline=(0, 0, 0, 255))
    d.rectangle((px0 + 3, py0 + 3, px1 - 3, py1 - 3), outline=(255, 255, 255, 255))
    d.line((px0 + 3, py1 - 3, px1 - 3, py1 - 3), fill=(85, 85, 85, 255), width=3)
    d.line((px1 - 3, py0 + 3, px1 - 3, py1 - 3), fill=(85, 85, 85, 255), width=3)

    d.text((px0 + 18, py0 + 14), "BỘ 4 VẬT PHẨM ĐỒNG BỘ (Tỉ lệ 3× Túi đồ Minecraft)", font=font_title, fill=(54, 54, 54, 255))
    for ci, col_title in enumerate(headers):
        cx = px0 + 18 + lbl_w + ci * (slot_px + col_gap) + slot_px // 2
        d.text((cx, py0 + 44), col_title, font=font_sub, fill=(44, 44, 44, 255), anchor="mm")

    for ri, (sid, label) in enumerate(SUITE_PREVIEW_SPECIES):
        ry = py0 + 62 + ri * row_h
        d.text((px0 + 18, ry + slot_px // 2), label, font=font_lbl, fill=(38, 38, 38, 255), anchor="lm")
        dna_img = Image.open(ASSETS / f"textures/item/dna/{sid}_dna.png").convert("RGBA")
        row_imgs = [dna_img, by_id[sid]["embryo"], by_id[sid]["egg"], by_id[sid]["spawn_egg"]]
        for ci, item_img in enumerate(row_imgs):
            sx = px0 + 18 + lbl_w + ci * (slot_px + col_gap)
            d.rectangle((sx, ry, sx + slot_px - 1, ry + slot_px - 1), fill=(139, 139, 139, 255))
            d.line((sx, ry, sx + slot_px - 4, ry), fill=(55, 55, 55, 255), width=3)
            d.line((sx, ry, sx, ry + slot_px - 4), fill=(55, 55, 55, 255), width=3)
            d.line((sx + 3, ry + slot_px - 2, sx + slot_px - 1, ry + slot_px - 2), fill=(255, 255, 255, 255), width=3)
            d.line((sx + slot_px - 2, ry + 3, sx + slot_px - 2, ry + slot_px - 1), fill=(255, 255, 255, 255), width=3)
            inv.alpha_composite(item_img.resize((48, 48), Image.NEAREST), (sx + 3, ry + 3))

    out = Path(out_path)
    out.parent.mkdir(parents=True, exist_ok=True)
    inv.save(out)
    print(f"Saved 4-item suite preview to {out}")


def write_item_model(path, texture_ref):
    path.write_text(
        json.dumps({"parent": "minecraft:item/generated", "textures": {"layer0": texture_ref}}, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )


def generate(sheets_dir=None):
    species_list = json.loads(MANIFEST.read_bytes())
    model_dir = ASSETS / "models/item"
    model_dir.mkdir(parents=True, exist_ok=True)
    dirs = {
        "embryo": ASSETS / "textures/item/embryo",
        "egg": ASSETS / "textures/item/egg",
        "spawn_egg": ASSETS / "textures/item/spawn_egg",
    }
    for d in dirs.values():
        d.mkdir(parents=True, exist_ok=True)

    embryos, eggs, spawn_eggs = [], [], []
    by_id = {}
    for sp in species_list:
        sid = sp["id"]
        bones = json.loads((ROOT / sp["sources"]["geometry"]).read_text(encoding="utf-8"))["minecraft:geometry"][0]["bones"]
        all_tris = dna.extract_triangles(bones, None)
        male_tex = np.array(Image.open(ROOT / sp["sources"]["textures"]["male"]).convert("RGBA"), dtype=np.uint8)
        juv_tex = np.array(Image.open(ROOT / sp["sources"]["textures"]["juvenile"]).convert("RGBA"), dtype=np.uint8)
        shell_palette = extract_shell_palette(sp, male_tex)

        img_embryo = render_embryo_a(sp, bones, all_tris, juv_tex)
        img_egg = render_natural_egg(sp, bones, all_tris, male_tex, shell_palette)
        img_spawn_egg = render_spawn_egg_c(sp, bones, all_tris, male_tex, shell_palette)

        img_embryo.save(dirs["embryo"] / f"{sid}_embryo.png")
        img_egg.save(dirs["egg"] / f"{sid}_egg.png")
        img_spawn_egg.save(dirs["spawn_egg"] / f"{sid}_spawn_egg.png")

        write_item_model(model_dir / f"{sid}_embryo.json", f"dinoworld:item/embryo/{sid}_embryo")
        write_item_model(model_dir / f"{sid}_egg.json", f"dinoworld:item/egg/{sid}_egg")
        write_item_model(model_dir / f"{sid}_spawn_egg.json", f"dinoworld:item/spawn_egg/{sid}_spawn_egg")

        embryos.append((sid, img_embryo))
        eggs.append((sid, img_egg))
        spawn_eggs.append((sid, img_spawn_egg))
        by_id[sid] = {"embryo": img_embryo, "egg": img_egg, "spawn_egg": img_spawn_egg}

    # Sync legacy t_rex spawn egg alias model so zero template_spawn_egg refs remain
    write_item_model(model_dir / "tyrannosaurus_rex_spawn_egg.json", "dinoworld:item/spawn_egg/t_rex_spawn_egg")

    print(f"Generated {len(species_list) * 3} 32x32 textures and item models (embryo, egg, spawn_egg).")
    if sheets_dir:
        sdir = Path(sheets_dir)
        write_contact_sheet(embryos, f"DINOWORLD — TOÀN BỘ {len(embryos)} EMBRYO A (32×32 → 64×64)", sdir / "all_127_embryo_sheet.png")
        write_contact_sheet(eggs, f"DINOWORLD — TOÀN BỘ {len(eggs)} TRỨNG TỰ NHIÊN (32×32 → 64×64)", sdir / "all_127_egg_sheet.png")
        write_contact_sheet(spawn_eggs, f"DINOWORLD — TOÀN BỘ {len(spawn_eggs)} SPAWN EGG C (32×32 → 64×64)", sdir / "all_127_spawn_egg_sheet.png")
        write_four_item_suite_preview(by_id, sdir / "four_item_suite_preview.png")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--sheets-dir", help="Optional artifact directory to export the 4 preview/contact sheets.")
    args = parser.parse_args()
    generate(args.sheets_dir)
