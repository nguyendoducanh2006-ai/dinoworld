"""Generate DinoWorld 1920x1080 animated backdrop, 512x512 overlay logo, 6-face panorama cubemap & mockup preview."""
import argparse
import math
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageEnhance, ImageFont

ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / "src/generated/resources/assets"
RAW_CANDIDATES = sorted(
    Path("C:/Users/Lenovo/.gemini/antigravity/brain/355c0a47-9de2-4819-a9da-b208b3f941be").glob("dinoworld_backdrop_raw*.jpg"),
    key=lambda p: p.stat().st_mtime,
    reverse=True,
)


def build_backdrop(raw_path: Path) -> Image.Image:
    im = Image.open(raw_path).convert("RGBA")
    im = im.resize((1920, 1080), Image.Resampling.LANCZOS)
    # Subtle contrast & saturation polish while keeping central area crisp for white UI text
    im = ImageEnhance.Color(im).enhance(1.06)
    im = ImageEnhance.Contrast(im).enhance(1.04)
    out = ASSETS / "dinoworld/textures/gui/title/dinoworld_backdrop.png"
    out.parent.mkdir(parents=True, exist_ok=True)
    im.save(out)
    return im


def build_logo() -> Image.Image:
    src = ROOT / "src/main/resources/logo.png"
    im = Image.open(src).convert("RGBA").resize((512, 512), Image.Resampling.LANCZOS)
    out = ASSETS / "dinoworld/textures/gui/title/dinoworld_logo.png"
    out.parent.mkdir(parents=True, exist_ok=True)
    im.save(out)
    return im


def build_cubemap_fallback(backdrop: Image.Image, size: int = 1024):
    """Build seamless 6-face minecraft panorama_0..5.png fallback from the DinoWorld valley artwork."""
    bw, bh = backdrop.size
    flipped = backdrop.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
    pano_strip = Image.new("RGBA", (bw * 2, bh))
    pano_strip.paste(backdrop, (0, 0))
    pano_strip.paste(flipped, (bw, 0))
    arr = np.asarray(pano_strip, dtype=np.uint8)
    pw, ph, _ = arr.shape[1], arr.shape[0], 4

    # Standard Minecraft panorama faces: 0=front(+z), 1=right(+x), 2=back(-z), 3=left(-x), 4=up(+y), 5=down(-y)
    yy, xx = np.meshgrid(
        np.linspace(-1.0, 1.0, size, dtype=np.float32),
        np.linspace(-1.0, 1.0, size, dtype=np.float32),
        indexing="ij",
    )

    bg_dir = ASSETS / "minecraft/textures/gui/title/background"
    bg_dir.mkdir(parents=True, exist_ok=True)

    sky_top = arr[0:60, :, :3].mean(axis=(0, 1))
    ground_col = arr[-60:, :, :3].mean(axis=(0, 1))

    for face in range(6):
        if face == 0:
            dx, dy, dz = xx, -yy, np.ones_like(xx)
        elif face == 1:
            dx, dy, dz = np.ones_like(xx), -yy, -xx
        elif face == 2:
            dx, dy, dz = -xx, -yy, -np.ones_like(xx)
        elif face == 3:
            dx, dy, dz = -np.ones_like(xx), -yy, xx
        elif face == 4:
            dx, dy, dz = xx, np.ones_like(xx), yy
        else:
            dx, dy, dz = xx, -np.ones_like(xx), -yy

        theta = np.arctan2(dx, dz)  # [-pi, pi]
        horiz = np.hypot(dx, dz)
        phi = np.arctan2(dy, horiz)  # [-pi/2, pi/2]

        u = np.mod((theta / (2.0 * math.pi) + 0.5) * pw, pw).astype(np.int32)
        v_raw = (0.5 - phi / (math.pi * 0.58)) * ph
        v = np.clip(v_raw, 0, ph - 1).astype(np.int32)
        sampled = arr[v, u].copy()

        # Smooth atmospheric pole blend for zenith/nadir so cube seams are invisible
        if face in (4, 5):
            pole_w = np.clip((np.abs(phi) - 0.35) / 0.9, 0.0, 1.0)[..., None]
            pole_col = sky_top if face == 4 else ground_col
            sampled[..., :3] = (sampled[..., :3] * (1.0 - pole_w) + pole_col * pole_w).astype(np.uint8)

        Image.fromarray(sampled, "RGBA").save(bg_dir / f"panorama_{face}.png")


def write_preview(backdrop: Image.Image, logo: Image.Image, out_path: Path):
    W, H = 1440, 560
    sheet = Image.new("RGBA", (W, H), (14, 18, 24, 255))
    d = ImageDraw.Draw(sheet)
    ft = ImageFont.truetype("C:/Windows/Fonts/segoeuib.ttf", 22) if Path("C:/Windows/Fonts/segoeuib.ttf").exists() else ImageFont.load_default()
    fh = ImageFont.truetype("C:/Windows/Fonts/segoeuib.ttf", 14) if Path("C:/Windows/Fonts/segoeuib.ttf").exists() else ImageFont.load_default()
    fs = ImageFont.truetype("C:/Windows/Fonts/segoeui.ttf", 12) if Path("C:/Windows/Fonts/segoeui.ttf").exists() else ImageFont.load_default()

    d.text((24, 20), "DINOWORLD — ANIMATED 60-FPS TITLE, GAME LOADING & WORLD LOADING BACKDROP", font=ft, fill=(242, 246, 255, 255))
    d.text((24, 48), "Ken Burns Zoom + Tro bụi núi lửa + Thằn lằn bay + Sương mù cổ đại + Bộ cubemap panorama_0..5 dự phòng", font=fs, fill=(160, 182, 206, 255))

    cw, ch = 446, 251
    cards = [
        ("1. Màn hình chính (Title Screen)", "Nền động trực tiếp sau logo Minecraft & các nút", "title"),
        ("2. Màn hình khởi động game (Loading Overlay)", "Nền động + Logo DinoWorld + thanh tiến độ hổ phách", "startup"),
        ("3. Màn hình tải thế giới (World / Dimension Load)", "Nền động + bản đồ chunk / chữ tải địa hình rõ nét", "world"),
    ]
    for i, (title, sub, mode) in enumerate(cards):
        x0 = 24 + i * (cw + 27)
        y0 = 88
        d.rounded_rectangle((x0 - 4, y0 - 4, x0 + cw + 4, y0 + ch + 86), radius=10, fill=(22, 28, 38, 255), outline=(66, 82, 102, 255), width=2)
        panel = backdrop.resize((cw, ch), Image.Resampling.LANCZOS).copy()
        if mode != "title":
            scrim = Image.new("RGBA", (cw, ch), (10, 12, 18, 120))
            panel = Image.alpha_composite(panel, scrim)
        pd = ImageDraw.Draw(panel)
        if mode == "title":
            pd.rectangle((cw // 2 - 90, 32, cw // 2 + 90, 62), fill=(35, 38, 45, 220), outline=(220, 224, 232, 255))
            pd.text((cw // 2, 47), "MINECRAFT", font=fh, fill=(255, 255, 255, 255), anchor="mm")
            for bi, lbl in enumerate(("Singleplayer", "Multiplayer", "Mods")):
                by = 92 + bi * 28
                pd.rectangle((cw // 2 - 76, by, cw // 2 + 76, by + 22), fill=(95, 98, 106, 235), outline=(24, 24, 28, 255))
                pd.text((cw // 2, by + 11), lbl, font=fs, fill=(255, 255, 255, 255), anchor="mm")
        elif mode == "startup":
            lg = logo.resize((88, 88), Image.Resampling.LANCZOS)
            panel.alpha_composite(lg, (cw // 2 - 44, 58))
            pd.rectangle((cw // 2 - 120, 174, cw // 2 + 120, 188), fill=(18, 20, 28, 240), outline=(232, 168, 56, 255))
            pd.rectangle((cw // 2 - 118, 176, cw // 2 + 48, 186), fill=(255, 176, 48, 255))
            pd.text((cw // 2, 204), "DinoWorld · Loading Resources...", font=fs, fill=(255, 228, 168, 255), anchor="mm")
        else:
            pd.rectangle((cw // 2 - 28, 84, cw // 2 + 28, 140), fill=(24, 28, 34, 230), outline=(92, 184, 112, 255))
            pd.rectangle((cw // 2 - 16, 96, cw // 2 + 16, 128), fill=(72, 214, 128, 240))
            pd.text((cw // 2, 166), "Loading world · 68%", font=fh, fill=(255, 255, 255, 255), anchor="mm")
        sheet.alpha_composite(panel, (x0, y0))
        d.text((x0 + 8, y0 + ch + 14), title, font=fh, fill=(135, 232, 224, 255))
        d.text((x0 + 8, y0 + ch + 38), sub, font=fs, fill=(182, 198, 218, 255))

    out_path.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(out_path)
    print(f"Saved preview sheet to {out_path}")


def generate(raw_path: str | None = None, preview_path: str | None = None):
    src = Path(raw_path) if raw_path else RAW_CANDIDATES[0]
    backdrop = build_backdrop(src)
    logo = build_logo()
    build_cubemap_fallback(backdrop, size=1024)
    print("Generated 1920x1080 backdrop, 512x512 logo & 6x 1024x1024 cubemap panorama faces.")
    if preview_path:
        write_preview(backdrop, logo, Path(preview_path))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--raw", help="Optional raw wide image path.")
    parser.add_argument("--preview", help="Optional preview collage path.")
    args = parser.parse_args()
    generate(args.raw, args.preview)
