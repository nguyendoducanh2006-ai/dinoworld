"""Generate 32x32 Bản 3 (Lab Bio-Card) DNA item textures and models for all 127 species."""
import argparse
import json
import math
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
MANIFEST = ROOT / "docs/all_127_species_manifest.json"
ASSETS = ROOT / "src/generated/resources/assets/dinoworld"

ICE_IDS = {"great_auk", "haasts_eagle", "passenger_pigeon", "basilosaurus", "stellers_sea_cow"}
FLAT_TOP_IDS = {"giant_stingray", "trilobite", "eurypterus"}
FULL_BODY_IDS = {
    "giant_stingray",
    "jaekelopterus",
    "pulmonoscorpius",
    "anomalocaris",
    "arthropleura",
    "eurypterus",
    "hallucigenia",
    "meganeura",
    "trilobite",
}

DIET_COLORS = {
    "carnivore": (235, 75, 75),
    "herbivore": (88, 210, 96),
    "piscivore": (72, 178, 245),
    "omnivore": (242, 185, 65),
}


def rot_x(deg):
    a = math.radians(deg)
    c, s = math.cos(a), math.sin(a)
    return np.array([[1, 0, 0, 0], [0, c, -s, 0], [0, s, c, 0], [0, 0, 0, 1]], dtype=np.float64)


def rot_y(deg):
    a = math.radians(deg)
    c, s = math.cos(a), math.sin(a)
    return np.array([[c, 0, s, 0], [0, 1, 0, 0], [-s, 0, c, 0], [0, 0, 0, 1]], dtype=np.float64)


def rot_z(deg):
    a = math.radians(deg)
    c, s = math.cos(a), math.sin(a)
    return np.array([[c, -s, 0, 0], [s, c, 0, 0], [0, 0, 1, 0], [0, 0, 0, 1]], dtype=np.float64)


def trans(v):
    m = np.eye(4, dtype=np.float64)
    m[:3, 3] = v
    return m


def bedrock_transform(pivot, rotation):
    if not rotation or (rotation[0] == 0 and rotation[1] == 0 and rotation[2] == 0):
        return np.eye(4, dtype=np.float64)
    rx, ry, rz = rotation
    # Bedrock coordinates: Rz(+rz) @ Ry(-ry) @ Rx(-rx) around pivot.
    r = rot_z(rz) @ rot_y(-ry) @ rot_x(-rx)
    return trans(pivot) @ r @ trans([-pivot[0], -pivot[1], -pivot[2]])


def build_bone_matrices(bones):
    by_name = {b["name"]: b for b in bones}
    mats = {}

    def get_mat(name):
        if name in mats:
            return mats[name]
        b = by_name[name]
        parent = b.get("parent")
        pm = get_mat(parent) if parent and parent in by_name else np.eye(4, dtype=np.float64)
        piv = b.get("pivot", [0.0, 0.0, 0.0])
        rot = b.get("rotation", [0.0, 0.0, 0.0])
        m = pm @ bedrock_transform(piv, rot)
        mats[name] = m
        return m

    for b in bones:
        get_mat(b["name"])
    return mats


def cube_quads_and_uvs(cube, bone_mirror):
    ox, oy, oz = cube["origin"]
    dx, dy, dz = cube["size"]
    inf = float(cube.get("inflate", 0.0))
    x0, y0, z0 = ox - inf, oy - inf, oz - inf
    x1, y1, z1 = ox + dx + inf, oy + dy + inf, oz + dz + inf
    mirror = bool(cube.get("mirror", bone_mirror))

    c000 = np.array([x0, y0, z0])
    c100 = np.array([x1, y0, z0])
    c010 = np.array([x0, y1, z0])
    c110 = np.array([x1, y1, z0])
    c001 = np.array([x0, y0, z1])
    c101 = np.array([x1, y0, z1])
    c011 = np.array([x0, y1, z1])
    c111 = np.array([x1, y1, z1])

    uv = cube.get("uv", [0, 0])
    if isinstance(uv, dict):
        face_defs = [
            ("north", [c110, c010, c000, c100]),
            ("south", [c011, c111, c101, c001]),
            ("east", [c111, c110, c100, c101]),
            ("west", [c010, c011, c001, c000]),
            ("up", [c111, c011, c010, c110]),
            ("down", [c100, c000, c001, c101]),
        ]
        out = []
        for fname, verts in face_defs:
            finfo = uv.get(fname)
            if not finfo:
                continue
            u0, v0 = finfo["uv"]
            su, sv = finfo.get("uv_size", [1, 1])
            uvs = [(u0, v0), (u0 + su, v0), (u0 + su, v0 + sv), (u0, v0 + sv)]
            out.append((verts, uvs))
        return out

    u, v = float(uv[0]), float(uv[1])
    udx, udy, udz = dx, dy, dz

    def rect_uvs(u_a, v_a, u_b, v_b, flip_u=False):
        if flip_u:
            u_a, u_b = u_b, u_a
        return [(u_a, v_a), (u_b, v_a), (u_b, v_b), (u_a, v_b)]

    north_uv = rect_uvs(u + udz, v + udz, u + udz + udx, v + udz + udy, mirror)
    south_uv = rect_uvs(u + 2 * udz + udx, v + udz, u + 2 * udz + 2 * udx, v + udz + udy, mirror)
    east_box = (u, v + udz, u + udz, v + udz + udy)
    west_box = (u + udz + udx, v + udz, u + 2 * udz + udx, v + udz + udy)
    if mirror:
        east_box, west_box = west_box, east_box
    east_uv = rect_uvs(*east_box, mirror)
    west_uv = rect_uvs(*west_box, mirror)
    up_uv = rect_uvs(u + udz, v, u + udz + udx, v + udz, mirror)
    down_uv = rect_uvs(u + udz + udx, v + udz, u + udz + 2 * udx, v, mirror)

    return [
        ([c110, c010, c000, c100], north_uv),
        ([c011, c111, c101, c001], south_uv),
        ([c111, c110, c100, c101], east_uv),
        ([c010, c011, c001, c000], west_uv),
        ([c111, c011, c010, c110], up_uv),
        ([c100, c000, c001, c101], down_uv),
    ]


def extract_triangles(bones, bone_filter=None):
    mats = build_bone_matrices(bones)
    tris = []
    for b in bones:
        if bone_filter is not None and b["name"] not in bone_filter:
            continue
        bmat = mats[b["name"]]
        bone_mirror = bool(b.get("mirror", False))
        for cube in b.get("cubes", []):
            dx, dy, dz = cube["size"]
            if dx <= 0 and dy <= 0 and dz <= 0:
                continue
            ox, oy, oz = cube["origin"]
            crot = cube.get("rotation")
            if crot and (crot[0] != 0 or crot[1] != 0 or crot[2] != 0):
                cpiv = cube.get("pivot", [ox + dx * 0.5, oy + dy * 0.5, oz + dz * 0.5])
                cmat = bmat @ bedrock_transform(cpiv, crot)
            else:
                cmat = bmat

            for verts, uvs in cube_quads_and_uvs(cube, bone_mirror):
                wverts = [(cmat @ np.array([v[0], v[1], v[2], 1.0], dtype=np.float64))[:3] for v in verts]
                p0, p1, p2, p3 = wverts
                n_out = np.cross(p3 - p0, p1 - p0)
                n_len = np.linalg.norm(n_out)
                if n_len < 1e-8:
                    continue
                n_out = n_out / n_len
                u0, u1, u2, u3 = uvs
                tris.append((p0, p1, p2, u0, u1, u2, n_out))
                tris.append((p0, p2, p3, u0, u2, u3, n_out))
    return tris


def view_matrix(yaw_deg, pitch_deg):
    y_rad = math.radians(90.0 + yaw_deg)
    p_rad = math.radians(-pitch_deg)
    cy, sy = math.cos(y_rad), math.sin(y_rad)
    cp, sp = math.cos(p_rad), math.sin(p_rad)
    ry = np.array([[cy, 0, sy], [0, 1, 0], [-sy, 0, cy]], dtype=np.float64)
    rx = np.array([[1, 0, 0], [0, cp, -sp], [0, sp, cp]], dtype=np.float64)
    return rx @ ry


def rasterize_model(
    tris,
    tex_arr,
    out_w=18,
    out_h=18,
    yaw_deg=24.0,
    pitch_deg=10.0,
    padding=0.03,
    ss=3,
    saturation_boost=1.22,
    contrast_boost=1.10,
    brightness_lift=0.0,
):
    if not tris:
        return Image.new("RGBA", (out_w, out_h), (0, 0, 0, 0))

    vm = view_matrix(yaw_deg, pitch_deg)
    all_pts = np.array([v for t in tris for v in (t[0], t[1], t[2])], dtype=np.float64)
    vpts = all_pts @ vm.T
    min_x, min_y = vpts[:, 0].min(), vpts[:, 1].min()
    max_x, max_y = vpts[:, 0].max(), vpts[:, 1].max()
    span_x = max(1e-4, max_x - min_x)
    span_y = max(1e-4, max_y - min_y)

    rw, rh = out_w * ss, out_h * ss
    avail_w = rw * (1.0 - 2.0 * padding)
    avail_h = rh * (1.0 - 2.0 * padding)
    scale = min(avail_w / span_x, avail_h / span_y)
    cx_model = 0.5 * (min_x + max_x)
    cy_model = 0.5 * (min_y + max_y)
    cx_img = rw * 0.5
    cy_img = rh * 0.5

    th, tw, _ = tex_arr.shape
    color_buf = np.zeros((rh, rw, 4), dtype=np.uint8)
    z_buf = np.full((rh, rw), -1e12, dtype=np.float64)

    light_dir = np.array([0.35, 0.78, 0.52], dtype=np.float64)
    light_dir /= np.linalg.norm(light_dir)

    for p0, p1, p2, uv0, uv1, uv2, n_out in tris:
        n_view = vm @ n_out
        vp = np.vstack([p0, p1, p2]) @ vm.T
        sx = (vp[:, 0] - cx_model) * scale + cx_img
        sy = cy_img - (vp[:, 1] - cy_model) * scale
        sz = vp[:, 2]

        area = (sx[1] - sx[0]) * (sy[2] - sy[0]) - (sx[2] - sx[0]) * (sy[1] - sy[0])
        if abs(area) < 1e-6:
            continue

        x0 = max(0, int(math.floor(min(sx))))
        x1 = min(rw - 1, int(math.ceil(max(sx))))
        y0 = max(0, int(math.floor(min(sy))))
        y1 = min(rh - 1, int(math.ceil(max(sy))))
        if x1 < x0 or y1 < y0:
            continue

        xs = np.arange(x0, x1 + 1, dtype=np.float64) + 0.5
        ys = np.arange(y0, y1 + 1, dtype=np.float64) + 0.5
        gx, gy = np.meshgrid(xs, ys)

        w0 = ((sx[1] - gx) * (sy[2] - gy) - (sx[2] - gx) * (sy[1] - gy)) / area
        w1 = ((sx[2] - gx) * (sy[0] - gy) - (sx[0] - gx) * (sy[2] - gy)) / area
        w2 = 1.0 - w0 - w1

        inside = (w0 >= -1e-4) & (w1 >= -1e-4) & (w2 >= -1e-4)
        if not np.any(inside):
            continue

        z_val = w0 * sz[0] + w1 * sz[1] + w2 * sz[2]
        sub_z = z_buf[y0 : y1 + 1, x0 : x1 + 1]
        vis = inside & (z_val > sub_z)
        if not np.any(vis):
            continue

        u_val = w0 * uv0[0] + w1 * uv1[0] + w2 * uv2[0]
        v_val = w0 * uv0[1] + w1 * uv1[1] + w2 * uv2[1]

        iu = np.clip(np.floor(u_val[vis]).astype(np.int32), 0, tw - 1)
        iv = np.clip(np.floor(v_val[vis]).astype(np.int32), 0, th - 1)
        sampled = tex_arr[iv, iu]

        opaque = sampled[:, 3] > 20
        if not np.any(opaque):
            continue

        shade = 0.80 + 0.28 * max(0.0, float(np.dot(n_view, light_dir)))
        if abs(n_view[1]) > 0.7:
            shade += 0.06
        elif abs(n_view[0]) > 0.7:
            shade -= 0.03

        vy, vx = np.where(vis)
        vy = vy[opaque] + y0
        vx = vx[opaque] + x0
        z_new = z_val[vis][opaque]

        rgb = sampled[opaque, :3].astype(np.float32) * shade + brightness_lift
        if saturation_boost != 1.0 or contrast_boost != 1.0:
            mean = rgb.mean(axis=1, keepdims=True)
            rgb = mean + (rgb - mean) * saturation_boost
            rgb = 128.0 + (rgb - 128.0) * contrast_boost
        rgb = np.clip(rgb, 0, 255).astype(np.uint8)

        z_buf[vy, vx] = z_new
        color_buf[vy, vx, :3] = rgb
        color_buf[vy, vx, 3] = 255

    blk = color_buf.reshape(out_h, ss, out_w, ss, 4).transpose(0, 2, 1, 3, 4).reshape(out_h, out_w, ss * ss, 4)
    center_idx = (ss * ss) // 2
    alphas = blk[:, :, :, 3] > 0
    hit_count = alphas.sum(axis=2)
    out = np.zeros((out_h, out_w, 4), dtype=np.uint8)
    mask = hit_count >= max(1, (ss * ss + 1) // 3)
    c_pix = blk[:, :, center_idx, :]
    c_ok = c_pix[:, :, 3] > 0
    out[mask & c_ok] = c_pix[mask & c_ok]
    need_avg = mask & (~c_ok)
    if np.any(need_avg):
        ys, xs = np.where(need_avg)
        for y, x in zip(ys, xs):
            pts = blk[y, x][alphas[y, x]]
            out[y, x, :3] = pts[:, :3].mean(axis=0).astype(np.uint8)
            out[y, x, 3] = 255
    return Image.fromarray(out, "RGBA")


def add_outline(img, color):
    arr = np.array(img, dtype=np.uint8)
    opaque = arr[:, :, 3] > 0
    pad = np.pad(opaque, 1, mode="constant", constant_values=False)
    neigh = pad[:-2, 1:-1] | pad[2:, 1:-1] | pad[1:-1, :-2] | pad[1:-1, 2:]
    edge = neigh & (~opaque)
    out = arr.copy()
    out[edge] = color
    return Image.fromarray(out, "RGBA")


def era_palette(species):
    if species.get("hybrid"):
        return {
            "kind": "hybrid",
            "primary": (196, 118, 255),
            "secondary": (255, 209, 102),
            "bright": (245, 212, 255),
            "screen": (56, 44, 78, 255),
            "grid": (72, 56, 98, 255),
            "rim": (205, 170, 245, 255),
        }
    is_ice = species["group"] in ("CenozoicMammalAI", "FlightlessBirdAI") or species["id"] in ICE_IDS
    if is_ice:
        return {
            "kind": "ice_age",
            "primary": (64, 204, 238),
            "secondary": (196, 245, 255),
            "bright": (225, 250, 255),
            "screen": (42, 56, 72, 255),
            "grid": (52, 68, 86, 255),
            "rim": (150, 212, 236, 255),
        }
    return {
        "kind": "mesozoic",
        "primary": (244, 162, 54),
        "secondary": (62, 224, 168),
        "bright": (255, 236, 168),
        "screen": (42, 56, 72, 255),
        "grid": (52, 68, 86, 255),
        "rim": (212, 192, 148, 255),
    }


def select_portrait_bones(bones, sid):
    if sid in FULL_BODY_IDS:
        return None, True
    children = {}
    by_name = {b["name"]: b for b in bones}
    for b in bones:
        p = b.get("parent")
        if p:
            children.setdefault(p, []).append(b["name"])
    if "head" not in by_name:
        return None, True
    sel = set()
    stack = ["head"]
    while stack:
        cur = stack.pop()
        if cur in sel:
            continue
        sel.add(cur)
        stack.extend(children.get(cur, []))
    cube_count = sum(len(by_name[n].get("cubes", [])) for n in sel if n in by_name)
    if cube_count <= 2:
        return None, True
    if "neck_upper" in by_name:
        sel.add("neck_upper")
    elif "neck" in by_name:
        sel.add("neck")
    return sel, False


def choose_camera(tris, full_body, sid):
    pts = np.array([v for t in tris for v in (t[0], t[1], t[2])], dtype=np.float64)
    dx = pts[:, 0].max() - pts[:, 0].min()
    dz = max(1e-4, pts[:, 2].max() - pts[:, 2].min())
    if sid in FLAT_TOP_IDS:
        return (32.0, 56.0)
    if full_body:
        return (34.0, 34.0) if dx > 0.7 * dz else (24.0, 20.0)
    if dx > 1.9 * dz:
        return (52.0, 30.0)
    if dx > 1.25 * dz:
        return (34.0, 14.0)
    return (24.0, 10.0)


def render_bio_card(species):
    sid = species["id"]
    geo = json.loads((ROOT / species["sources"]["geometry"]).read_text(encoding="utf-8"))["minecraft:geometry"][0]
    bones = geo["bones"]
    tex_arr = np.array(Image.open(ROOT / species["sources"]["textures"]["male"]).convert("RGBA"), dtype=np.uint8)

    bfilter, full_body = select_portrait_bones(bones, sid)
    tris = extract_triangles(bones, bfilter)
    yaw, pitch = choose_camera(tris, full_body, sid)

    portrait = rasterize_model(tris, tex_arr, 18, 18, yaw_deg=yaw, pitch_deg=pitch, padding=0.03, ss=3)
    parr = np.array(portrait, dtype=np.uint8)
    opaque = parr[:, :, 3] > 0
    pal = era_palette(species)
    if np.any(opaque):
        rgb = parr[opaque, :3].astype(np.float32)
        mean_luma = float((0.3 * rgb[:, 0] + 0.59 * rgb[:, 1] + 0.11 * rgb[:, 2]).mean())
    else:
        mean_luma = 128.0

    if mean_luma < 68.0:
        portrait = rasterize_model(
            tris,
            tex_arr,
            18,
            18,
            yaw_deg=yaw,
            pitch_deg=pitch,
            padding=0.03,
            ss=3,
            saturation_boost=1.24,
            contrast_boost=1.12,
            brightness_lift=18.0,
        )
        outline_col = pal["rim"]
    else:
        outline_col = (12, 16, 22, 255)

    # Pad 18x18 into 20x20 before outlining so outer border never clips at the screen edge
    padded = Image.new("RGBA", (20, 20), (0, 0, 0, 0))
    padded.paste(portrait, (1, 1))
    portrait_outlined = add_outline(padded, outline_col)

    diet_col = DIET_COLORS.get(species.get("diet"), (200, 200, 200))
    card = Image.new("RGBA", (32, 32), (0, 0, 0, 0))
    d = ImageDraw.Draw(card)

    # Beveled metallic laboratory bio-cartridge
    d.rectangle((1, 2, 30, 29), fill=(48, 60, 74, 255), outline=(18, 24, 30, 255))
    d.line((2, 3, 29, 3), fill=(122, 140, 158, 255))
    d.line((2, 3, 2, 28), fill=(96, 114, 130, 255))
    d.line((2, 28, 29, 28), fill=(26, 34, 42, 255))
    d.line((29, 3, 29, 28), fill=(26, 34, 42, 255))
    for px, py in [(29, 2), (30, 2), (30, 3), (28, 2)]:
        card.putpixel((px, py), (0, 0, 0, 0))
    for px, py in [(28, 3), (29, 4)]:
        card.putpixel((px, py), (18, 24, 30, 255))

    # Left vertical DNA double-helix column
    d.rectangle((3, 5, 7, 26), fill=(16, 22, 30, 255))
    for y in range(6, 26):
        s = math.sin((y - 6) * 0.75)
        x_a = int(round(5.0 + 1.5 * s))
        x_b = int(round(5.0 - 1.5 * s))
        if (y % 3) == 1:
            d.line((x_a, y, x_b, y), fill=(*pal["secondary"], 230))
        card.putpixel((x_a, y), (*pal["primary"], 255))
        card.putpixel((x_b, y), (*pal["bright"], 255))

    # Top diet / hybrid LED status strip
    d.rectangle((9, 5, 27, 6), fill=(*diet_col, 255))
    if species.get("hybrid"):
        d.rectangle((18, 5, 27, 6), fill=(*pal["secondary"], 255))

    # Portrait display well (x=9..28, y=8..27)
    d.rectangle((9, 8, 28, 27), fill=pal["screen"])
    for gy in range(11, 27, 4):
        d.line((10, gy, 27, gy), fill=pal["grid"])
    d.line((9, 27, 28, 27), fill=(*pal["primary"], 255))

    pb = portrait_outlined.getbbox()
    if pb:
        pc = portrait_outlined.crop(pb)
        screen = Image.new("RGBA", (20, 20), (0, 0, 0, 0))
        screen.alpha_composite(pc, ((20 - pc.width) // 2, (20 - pc.height) // 2))
        card.alpha_composite(screen, (9, 8))
    return card


def write_contact_sheet(cards, out_path):
    cols = 13
    rows = math.ceil(len(cards) / cols)
    cw, ch = 108, 96
    pad = 20
    top = 56
    W = pad * 2 + cols * cw
    H = pad * 2 + top + rows * ch
    sheet = Image.new("RGBA", (W, H), (20, 24, 32, 255))
    d = ImageDraw.Draw(sheet)

    font_title = ImageFont.truetype("C:/Windows/Fonts/segoeuib.ttf", 20) if Path("C:/Windows/Fonts/segoeuib.ttf").exists() else ImageFont.load_default()
    font_lbl = ImageFont.truetype("C:/Windows/Fonts/segoeui.ttf", 10) if Path("C:/Windows/Fonts/segoeui.ttf").exists() else ImageFont.load_default()
    d.text((pad, pad), f"DINOWORLD — TOÀN BỘ {len(cards)} THẺ DNA BẢN 3 (32×32 → 64×64)", font=font_title, fill=(242, 246, 252, 255))

    for idx, (sid, img) in enumerate(cards):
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
    print(f"Saved contact sheet ({len(cards)} items) to {out}")


def generate(sheet_path=None):
    species_list = json.loads(MANIFEST.read_bytes())
    tex_dir = ASSETS / "textures/item/dna"
    model_dir = ASSETS / "models/item"
    tex_dir.mkdir(parents=True, exist_ok=True)
    model_dir.mkdir(parents=True, exist_ok=True)

    cards = []
    for sp in species_list:
        sid = sp["id"]
        img = render_bio_card(sp)
        img.save(tex_dir / f"{sid}_dna.png")
        model = {"parent": "minecraft:item/generated", "textures": {"layer0": f"dinoworld:item/dna/{sid}_dna"}}
        (model_dir / f"{sid}_dna.json").write_text(json.dumps(model, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        cards.append((sid, img))

    print(f"Generated {len(cards)} 32x32 DNA card textures and item models.")
    if sheet_path:
        write_contact_sheet(cards, sheet_path)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--sheet", help="Optional path to save a labeled contact sheet of all 127 DNA cards.")
    args = parser.parse_args()
    generate(args.sheet)
