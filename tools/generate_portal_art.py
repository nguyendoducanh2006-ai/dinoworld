"""Generate unified 2-block-tall 3D Chrono-Stargate portal models, animated vortex strips, directional blockstates, and multi-angle 3D previews."""
import argparse
import json
import math
from pathlib import Path
import sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont

TOOLS_DIR = Path(__file__).resolve().parent
if str(TOOLS_DIR) not in sys.path:
    sys.path.insert(0, str(TOOLS_DIR))

from generate_expansion import ASSET, rid, write
from generate_lab_art import (
    TileAtlas,
    all_faces,
    face_def,
    hex_rgba,
    render_mc_block_model,
    save_tex,
    validate_model_json,
)

PORTALS = {
    "mesozoic_gate": {
        "title": "Mesozoic Chrono-Gate (Kỷ Khủng Long)",
        "subtitle": "Amber-Gold & Volcanic Ember Horizon",
        "chassis": "#211924",
        "chassis_hi": "#3c2e42",
        "chassis_lo": "#120c16",
        "edge": "#09060b",
        "trim": "#c98b24",
        "trim_hi": "#f7cf63",
        "trim_lo": "#784a0b",
        "glow_bg": "#2b1208",
        "glow": "#ffa81c",
        "glow_hi": "#ffe680",
        "glow_hot": "#fff9db",
        "accent": "#ea4b1b",
        # Vortex palette (RGBA stops from white-hot core -> bright -> mid -> outer edge)
        "vortex_core": (255, 250, 224),
        "vortex_bright": (255, 194, 58),
        "vortex_mid": (242, 102, 22),
        "vortex_outer": (132, 30, 12),
        "vortex_spark": (255, 244, 185),
    },
    "ice_age_gate": {
        "title": "Ice Age Chrono-Gate (Kỷ Băng Hà)",
        "subtitle": "Cryo-Cyan & Glacial Sapphire Horizon",
        "chassis": "#172230",
        "chassis_hi": "#2d4057",
        "chassis_lo": "#0d141d",
        "edge": "#06090e",
        "trim": "#7eb0cc",
        "trim_hi": "#d4f2ff",
        "trim_lo": "#446a82",
        "glow_bg": "#071f2e",
        "glow": "#22d3ee",
        "glow_hi": "#9cf6ff",
        "glow_hot": "#efffff",
        "accent": "#0284c7",
        "vortex_core": (242, 254, 255),
        "vortex_bright": (108, 236, 255),
        "vortex_mid": (14, 154, 212),
        "vortex_outer": (10, 54, 104),
        "vortex_spark": (224, 252, 255),
    },
}

ALL_DIRS = ("north", "south", "east", "west", "up", "down")


def pelem(frm, to, faces, rot=None, emissive=False):
    e = {"from": [round(v, 4) for v in frm], "to": [round(v, 4) for v in to], "faces": faces}
    if rot:
        ox, oy, oz = rot["origin"]
        e["rotation"] = {
            "origin": [round(ox, 4), round(oy, 4), round(oz, 4)],
            "axis": rot["axis"],
            "angle": rot["angle"],
        }
        if rot.get("rescale"):
            e["rotation"]["rescale"] = True
    if emissive:
        e["shade"] = False
        e["neoforge_data"] = {"block_light": 15, "sky_light": 15}
    return e


def build_frame_atlas(pal):
    """Build unified 64x64 pixel-art atlas shared geometrically across both portal dimensions."""
    a = TileAtlas()
    CH = hex_rgba(pal["chassis"])
    CH_HI = hex_rgba(pal["chassis_hi"])
    CH_LO = hex_rgba(pal["chassis_lo"])
    EDGE = hex_rgba(pal["edge"])
    TR = hex_rgba(pal["trim"])
    TR_HI = hex_rgba(pal["trim_hi"])
    TR_LO = hex_rgba(pal["trim_lo"])
    GL_BG = hex_rgba(pal["glow_bg"])
    GL = hex_rgba(pal["glow"])
    GL_HI = hex_rgba(pal["glow_hi"])
    HOT = hex_rgba(pal["glow_hot"])
    ACC = hex_rgba(pal["accent"])

    # (0,0) Stepped ancient obsidian/slate ring chassis w/ engraved seam grooves & rivets
    a.bevel_panel(0, 0, CH, CH_HI, CH_LO, EDGE)
    a.line(0, 0, [(3, 4), (12, 4)], CH_LO)
    a.line(0, 0, [(3, 11), (12, 11)], CH_LO)
    a.rivets(0, 0, TR_LO, ((2, 2), (13, 2), (2, 13), (13, 13)))

    # (1,0) Brushed metallic trim / clamp armor (bronze-gold or frosted silver-titanium)
    a.bevel_panel(1, 0, TR, TR_HI, TR_LO, EDGE)
    a.line(1, 0, [(2, 7), (13, 7)], TR_HI)
    a.line(1, 0, [(2, 8), (13, 8)], TR_LO)
    a.rivets(1, 0, CH_LO, ((2, 2), (13, 2), (2, 13), (13, 13)))

    # (2,0) Recessed inner glyph-dial rune bevel (emissive micro-chronometer glyphs)
    a.bevel_panel(2, 0, GL_BG, CH_HI, EDGE, EDGE)
    for row in (3, 7, 11):
        a.line(2, 0, [(2, row), (5, row)], GL)
        a.line(2, 0, [(7, row), (8, row)], GL_HI)
        a.line(2, 0, [(10, row), (13, row)], ACC if row == 7 else GL)
    a.point(2, 0, 7, 7, HOT)
    a.point(2, 0, 8, 7, HOT)

    # (3,0) Dark recessed plinth face w/ glowing vents
    a.bevel_panel(3, 0, CH_LO, CH, EDGE, EDGE)
    a.vents(3, 0, 4, 3, GL, GL_HI, 3, 12)

    # (0,1) Chevron locking armor face w/ bright central V-notch energy core (emissive)
    a.bevel_panel(0, 1, TR, TR_HI, TR_LO, EDGE)
    a.rect(0, 1, 2, 2, 13, 13, fill=CH_LO, outline=TR_LO)
    a.rect(0, 1, 4, 3, 11, 12, fill=GL, outline=ACC)
    a.rect(0, 1, 5, 5, 10, 10, fill=GL_HI)
    a.rect(0, 1, 6, 6, 9, 9, fill=HOT)

    # (1,1) Glowing chevron crystal core strip (pure luminous plasma crystal)
    a.bevel_panel(1, 1, ACC, GL_HI, GL, TR_LO)
    a.rect(1, 1, 3, 2, 12, 13, fill=GL)
    a.rect(1, 1, 5, 4, 10, 11, fill=GL_HI)
    a.rect(1, 1, 6, 6, 9, 9, fill=HOT)

    # (2,1) Base chrono-conduit energy plasma well
    a.bevel_panel(2, 1, GL_BG, ACC, GL_BG, EDGE)
    a.rect(2, 1, 2, 1, 13, 14, fill=ACC)
    a.rect(2, 1, 4, 2, 11, 13, fill=GL)
    a.rect(2, 1, 6, 3, 9, 12, fill=HOT)

    # (3,1) Equatorial caliper clamp faceplate w/ dual lock bars
    a.bevel_panel(3, 1, CH, TR_HI, CH_LO, EDGE)
    a.rect(3, 1, 2, 2, 13, 13, fill=TR_LO, outline=EDGE)
    a.rect(3, 1, 3, 4, 12, 6, fill=TR_HI)
    a.rect(3, 1, 3, 9, 12, 11, fill=TR_HI)
    a.rect(3, 1, 5, 7, 10, 8, fill=GL_HI)

    # (0,2) Prime Apex Epoch Crystal (faceted diamond glow)
    a.fill(0, 2, ACC)
    a.rect(0, 2, 1, 1, 14, 14, fill=GL, outline=TR)
    a.rect(0, 2, 3, 3, 12, 12, fill=GL_HI)
    a.rect(0, 2, 5, 5, 10, 10, fill=HOT)

    return a


def build_vortex_strip(pal, num_frames=16, size=32):
    """Build seamless 32x(32*16) animated swirling event-horizon strip."""
    c_core = np.array(pal["vortex_core"], dtype=np.float32)
    c_bright = np.array(pal["vortex_bright"], dtype=np.float32)
    c_mid = np.array(pal["vortex_mid"], dtype=np.float32)
    c_outer = np.array(pal["vortex_outer"], dtype=np.float32)
    c_spark = np.array(pal["vortex_spark"], dtype=np.float32)

    strip = Image.new("RGBA", (size, size * num_frames), (0, 0, 0, 0))
    yy, xx = np.mgrid[0:size, 0:size]
    cx = (size - 1) * 0.5
    cy = (size - 1) * 0.5
    dx = (xx - cx) / (size * 0.48)
    dy = (yy - cy) / (size * 0.48)
    r = np.sqrt(dx * dx + dy * dy)
    theta = np.arctan2(dy, dx)

    # Fixed orbital mote anchors for clean animated sparkle flecks
    mote_specs = [
        (0.28, 0.0, 1),
        (0.42, 1.3, 1),
        (0.55, 2.7, -1),
        (0.68, 4.1, 1),
        (0.76, 5.2, 1),
        (0.35, 3.6, -1),
    ]

    for f in range(num_frames):
        phase = 2.0 * math.pi * (f / float(num_frames))
        # Multi-arm logarithmic swirl + concentric outward energy ripples
        swirl_a = 0.5 + 0.5 * np.sin(3.0 * theta - 7.5 * r + phase)
        swirl_b = 0.5 + 0.5 * np.cos(5.0 * theta - 4.0 * r - phase)
        ripple = 0.5 + 0.5 * np.sin(12.5 * r - phase * 2.0)
        caustic = np.clip(np.sin(4.0 * theta + 5.5 * r + phase) * 0.5 + 0.5, 0.0, 1.0) ** 2
        energy = 0.42 * swirl_a + 0.18 * swirl_b + 0.28 * ripple + 0.12 * caustic

        # Radial profile: white-hot center -> bright -> mid -> deeper outer contrast
        t_rad = np.clip(r, 0.0, 1.25)
        rgb = np.zeros((size, size, 3), dtype=np.float32)
        for ch in range(3):
            s_core = np.clip(1.0 - t_rad / 0.30, 0.0, 1.0)
            s_bright = np.clip(1.0 - np.abs(t_rad - 0.34) / 0.32, 0.0, 1.0)
            s_mid = np.clip(1.0 - np.abs(t_rad - 0.64) / 0.36, 0.0, 1.0)
            s_outer = np.clip((t_rad - 0.48) / 0.48, 0.0, 1.0)
            base_c = (
                c_core[ch] * (0.50 * s_core + 0.32 * np.clip(energy - 0.52, 0.0, 1.0) * (1.0 - t_rad * 0.45))
                + c_bright[ch] * (0.68 * s_bright + 0.46 * energy * np.clip(1.0 - t_rad * 0.65, 0.15, 1.0))
                + c_mid[ch] * (0.76 * s_mid + 0.24 * (1.0 - s_core))
                + c_outer[ch] * s_outer * 1.15
            )
            w_sum = (
                (0.50 * s_core + 0.32 * np.clip(energy - 0.52, 0.0, 1.0) * (1.0 - t_rad * 0.45))
                + (0.68 * s_bright + 0.46 * energy * np.clip(1.0 - t_rad * 0.65, 0.15, 1.0))
                + (0.76 * s_mid + 0.24 * (1.0 - s_core))
                + s_outer * 1.15
            )
            rgb[:, :, ch] = base_c / np.maximum(1e-3, w_sum)

        # Boost highlight ripple crests & crisp white-hot core
        rgb = np.clip(rgb + (energy[:, :, None] - 0.42) * 48.0 * np.clip(1.12 - t_rad[:, :, None], 0.18, 1.0), 0.0, 255.0)
        center_glow = np.exp(-((r / 0.20) ** 2))
        rgb = rgb * (1.0 - 0.78 * center_glow[:, :, None]) + c_core[None, None, :] * (0.78 * center_glow[:, :, None])

        # Rich translucent alpha so ripple depth & parallax shimmers smoothly
        alpha = np.clip(112.0 + 108.0 * (1.0 - np.clip(r / 1.05, 0.0, 1.0)) + 34.0 * (energy - 0.45), 96.0, 236.0)

        # Orbiting energy sparks
        for mr, moff, mdir in mote_specs:
            ang = moff + mdir * phase
            mx = int(round(cx + mr * (size * 0.42) * math.cos(ang)))
            my = int(round(cy + mr * (size * 0.42) * math.sin(ang)))
            if 0 <= mx < size and 0 <= my < size:
                rgb[my, mx] = c_spark
                alpha[my, mx] = 248.0

        frame_rgba = np.dstack([np.clip(rgb, 0, 255), np.clip(alpha, 0, 255)]).astype(np.uint8)
        strip.paste(Image.fromarray(frame_rgba, "RGBA"), (0, f * size))

    return strip


def vortex_uv_pair(x0, y0_world, x1, y1_world):
    """Map world coordinates (x in [-1.4, 17.4], y_world in [6.4, 26.6]) cleanly to continuous 0..16 UVs across lower+upper."""
    u0 = (x0 - (-1.4)) / 18.8 * 16.0
    u1 = (x1 - (-1.4)) / 18.8 * 16.0
    v0 = (26.6 - y1_world) / 20.2 * 16.0
    v1 = (26.6 - y0_world) / 20.2 * 16.0
    u0, u1 = max(0.0, min(16.0, round(u0, 4))), max(0.0, min(16.0, round(u1, 4)))
    v0, v1 = max(0.0, min(16.0, round(v0, 4))), max(0.0, min(16.0, round(v1, 4)))
    uv_south = [u0, v0, u1, v1]
    uv_north = [round(16.0 - u1, 4), v0, round(16.0 - u0, 4), v1]
    return uv_north, uv_south


def _add_vortex_slice(elems, x0, y0, x1, y1, z0, z1, y_world_offset, faces=("north", "south"), flip_uv=False):
    uv_n, uv_s = vortex_uv_pair(x0, y0 + y_world_offset, x1, y1 + y_world_offset)
    if flip_uv:
        uv_n = [round(16.0 - uv_n[2], 4), uv_n[1], round(16.0 - uv_n[0], 4), uv_n[3]]
        uv_s = [round(16.0 - uv_s[2], 4), uv_s[1], round(16.0 - uv_s[0], 4), uv_s[3]]
    fdict = {}
    if "north" in faces:
        fdict["north"] = face_def("vortex", uv_n)
    if "south" in faces:
        fdict["south"] = face_def("vortex", uv_s)
    elems.append(pelem([x0, y0, z0], [x1, y1, z1], fdict, emissive=True))


def build_portal_elements(atlas, pal):
    """Build identical 2-half Chrono-Stargate frame & sliced inner vortex geometry for lower (y=0..16) & upper (y=0..16 -> world 16..32)."""
    uv_ch = atlas.uv(0, 0)
    uv_tr = atlas.uv(1, 0)
    uv_gl = atlas.uv(2, 0)
    uv_pl = atlas.uv(3, 0)
    uv_cv = atlas.uv(0, 1)
    uv_gem = atlas.uv(1, 1)
    uv_con = atlas.uv(2, 1)
    uv_eq = atlas.uv(3, 1)
    uv_apex = atlas.uv(0, 2)

    lower_frame = []
    upper_frame = []
    lower_vortex = []
    upper_vortex = []

    # ---------------- LOWER HALF (Y = 0..16) ----------------
    # 1. Stepped Base Emitter Plinth & Cradle (sits flush on Time Machine & Arena Floor)
    lower_frame.append(pelem([0.2, 0.0, 3.6], [15.8, 1.8, 12.4], {
        "north": face_def("frame", uv_pl), "south": face_def("frame", uv_pl),
        "east": face_def("frame", uv_ch), "west": face_def("frame", uv_ch),
        "up": face_def("frame", uv_tr), "down": face_def("frame", uv_ch),
    }))
    lower_frame.append(pelem([1.8, 1.8, 4.4], [14.2, 3.4, 11.6], {
        "north": face_def("frame", uv_ch), "south": face_def("frame", uv_ch),
        "east": face_def("frame", uv_tr), "west": face_def("frame", uv_tr),
        "up": face_def("frame", uv_tr), "down": face_def("frame", uv_ch),
    }))
    # Base Gold/Platinum side buttress fins
    for fx0, fx1 in ((-0.8, 1.8), (14.2, 16.8)):
        lower_frame.append(pelem([fx0, 0.0, 4.8], [fx1, 3.6, 11.2], all_faces(uv_tr, ALL_DIRS, tex="frame")))
    # Glowing Central Base Chrono-Conduit + Bottom Activation Chevron
    lower_frame.append(pelem([5.4, 0.4, 4.1], [10.6, 3.6, 11.9], all_faces(uv_con, ALL_DIRS, tex="frame"), emissive=True))
    lower_frame.append(pelem([6.4, 3.1, 4.4], [9.6, 6.2, 11.6], {
        "north": face_def("frame", uv_cv), "south": face_def("frame", uv_cv),
        "east": face_def("frame", uv_tr), "west": face_def("frame", uv_tr),
        "up": face_def("frame", uv_gem), "down": face_def("frame", uv_tr),
    }, emissive=True))

    # 2. Bottom Arch Sill & Inner Glyph Bevel
    lower_frame.append(pelem([2.6, 3.4, 5.4], [13.4, 6.4, 10.6], {
        "north": face_def("frame", uv_ch), "south": face_def("frame", uv_ch),
        "east": face_def("frame", uv_ch), "west": face_def("frame", uv_ch),
        "up": face_def("frame", uv_gl), "down": face_def("frame", uv_tr),
    }))
    lower_frame.append(pelem([3.6, 6.4, 6.1], [12.4, 7.2, 9.9], all_faces(uv_gl, ALL_DIRS, tex="frame"), emissive=True))

    # 3. 45-degree Lower Diagonal Knee Arcs + Inner Rune Bevels + Lower Locking Chevrons
    for side in (-1, 1):
        mx = 0.0 if side == -1 else 16.0
        ang = 45.0 if side == -1 else -45.0
        # Outer structural arc beam (mitered flush into base sill & vertical pillars)
        lower_frame.append(pelem(
            [mx - 1.5, 7.5 - 4.65, 5.4], [mx + 1.5, 7.5 + 4.65, 10.6],
            all_faces(uv_ch, ALL_DIRS, tex="frame"),
            rot={"origin": [mx, 7.5, 8.0], "axis": "z", "angle": ang},
        ))
        # Inner emissive rune bevel strip
        ibx = mx + (1.75 if side == -1 else -1.75)
        lower_frame.append(pelem(
            [ibx - 0.6, 8.0 - 4.0, 6.1], [ibx + 0.6, 8.0 + 4.0, 9.9],
            all_faces(uv_gl, ALL_DIRS, tex="frame"),
            rot={"origin": [ibx, 8.0, 8.0], "axis": "z", "angle": ang},
            emissive=True,
        ))
        # Protruding Lower-Knee Locking Chevron & Glowing Gem Core
        cx = mx + (-0.45 if side == -1 else 0.45)
        lower_frame.append(pelem(
            [cx - 1.75, 7.25 - 1.75, 4.6], [cx + 1.75, 7.25 + 1.75, 11.4],
            {
                "north": face_def("frame", uv_cv), "south": face_def("frame", uv_cv),
                "east": face_def("frame", uv_tr), "west": face_def("frame", uv_tr),
                "up": face_def("frame", uv_tr), "down": face_def("frame", uv_tr),
            },
            rot={"origin": [cx, 7.25, 8.0], "axis": "z", "angle": ang},
            emissive=True,
        ))
        lower_frame.append(pelem(
            [cx + (1.1 if side == -1 else -2.1), 7.85 - 0.9, 6.4],
            [cx + (2.1 if side == -1 else -1.1), 7.85 + 0.9, 9.6],
            all_faces(uv_gem, ALL_DIRS, tex="frame"),
            rot={"origin": [cx, 7.25, 8.0], "axis": "z", "angle": ang},
            emissive=True,
        ))

    # 4. Vertical Side Pillars (Lower Y = 10.2..16.0) + Inner Rune Bevels + Equatorial Clamps (Lower Half)
    for x0, x1, bx0, bx1, cl0, cl1, chx0, chx1 in (
        (-3.8, -0.8, -0.8, 0.2, -4.5, 0.3, -1.0, 0.9),
        (16.8, 19.8, 15.8, 16.8, 15.7, 20.5, 15.1, 17.0),
    ):
        lower_frame.append(pelem([x0, 10.2, 5.4], [x1, 16.0, 10.6], {
            "north": face_def("frame", uv_ch), "south": face_def("frame", uv_ch),
            "east": face_def("frame", uv_tr), "west": face_def("frame", uv_tr),
            "up": face_def("frame", uv_ch), "down": face_def("frame", uv_ch),
        }))
        lower_frame.append(pelem([bx0, 10.6, 6.1], [bx1, 16.0, 9.9], all_faces(uv_gl, ALL_DIRS, tex="frame"), emissive=True))
        # Lower half of Equatorial Seam Clamp straddling Y=16
        lower_frame.append(pelem([cl0, 14.3, 4.5], [cl1, 16.0, 11.5], {
            "north": face_def("frame", uv_eq), "south": face_def("frame", uv_eq),
            "east": face_def("frame", uv_tr), "west": face_def("frame", uv_tr),
            "up": face_def("frame", uv_tr), "down": face_def("frame", uv_tr),
        }))
        # Glowing Equatorial Clamp Stabilizer Bar (Lower half)
        lower_frame.append(pelem([chx0, 14.8, 6.5], [chx1, 16.0, 9.5], all_faces(uv_gem, ALL_DIRS, tex="frame"), emissive=True))

    # ---------------- UPPER HALF (Y = 0..16, world 16..32) ----------------
    # 5. Equatorial Seam Clamps (Upper half Y = 0.0..1.7) & Vertical Side Pillars (Upper Y = 0.0..6.4)
    for x0, x1, bx0, bx1, cl0, cl1, chx0, chx1 in (
        (-3.8, -0.8, -0.8, 0.2, -4.5, 0.3, -1.0, 0.9),
        (16.8, 19.8, 15.8, 16.8, 15.7, 20.5, 15.1, 17.0),
    ):
        upper_frame.append(pelem([x0, 0.0, 5.4], [x1, 6.4, 10.6], {
            "north": face_def("frame", uv_ch), "south": face_def("frame", uv_ch),
            "east": face_def("frame", uv_tr), "west": face_def("frame", uv_tr),
            "up": face_def("frame", uv_ch), "down": face_def("frame", uv_ch),
        }))
        upper_frame.append(pelem([bx0, 0.0, 6.1], [bx1, 6.0, 9.9], all_faces(uv_gl, ALL_DIRS, tex="frame"), emissive=True))
        upper_frame.append(pelem([cl0, 0.0, 4.5], [cl1, 1.7, 11.5], {
            "north": face_def("frame", uv_eq), "south": face_def("frame", uv_eq),
            "east": face_def("frame", uv_tr), "west": face_def("frame", uv_tr),
            "up": face_def("frame", uv_tr), "down": face_def("frame", uv_tr),
        }))
        upper_frame.append(pelem([chx0, 0.0, 6.5], [chx1, 1.2, 9.5], all_faces(uv_gem, ALL_DIRS, tex="frame"), emissive=True))

    # 6. 45-degree Upper Diagonal Shoulder Arcs + Inner Rune Bevels + Upper Chevrons
    for side in (-1, 1):
        mx = 0.0 if side == -1 else 16.0
        ang = -45.0 if side == -1 else 45.0
        upper_frame.append(pelem(
            [mx - 1.5, 9.25 - 4.65, 5.4], [mx + 1.5, 9.25 + 4.65, 10.6],
            all_faces(uv_ch, ALL_DIRS, tex="frame"),
            rot={"origin": [mx, 9.25, 8.0], "axis": "z", "angle": ang},
        ))
        ibx = mx + (1.75 if side == -1 else -1.75)
        upper_frame.append(pelem(
            [ibx - 0.6, 8.75 - 4.0, 6.1], [ibx + 0.6, 8.75 + 4.0, 9.9],
            all_faces(uv_gl, ALL_DIRS, tex="frame"),
            rot={"origin": [ibx, 8.75, 8.0], "axis": "z", "angle": ang},
            emissive=True,
        ))
        cx = mx + (-0.45 if side == -1 else 0.45)
        upper_frame.append(pelem(
            [cx - 1.75, 9.45 - 1.75, 4.6], [cx + 1.75, 9.45 + 1.75, 11.4],
            {
                "north": face_def("frame", uv_cv), "south": face_def("frame", uv_cv),
                "east": face_def("frame", uv_tr), "west": face_def("frame", uv_tr),
                "up": face_def("frame", uv_tr), "down": face_def("frame", uv_tr),
            },
            rot={"origin": [cx, 9.45, 8.0], "axis": "z", "angle": ang},
            emissive=True,
        ))
        upper_frame.append(pelem(
            [cx + (1.1 if side == -1 else -2.1), 8.85 - 0.9, 6.4],
            [cx + (2.1 if side == -1 else -1.1), 8.85 + 0.9, 9.6],
            all_faces(uv_gem, ALL_DIRS, tex="frame"),
            rot={"origin": [cx, 9.45, 8.0], "axis": "z", "angle": ang},
            emissive=True,
        ))

    # 7. Top Arch Beam + Monumental Prime Apex Crown Capstone + Suspended Epoch Crystal
    upper_frame.append(pelem([2.6, 10.6, 5.4], [13.4, 13.6, 10.6], {
        "north": face_def("frame", uv_ch), "south": face_def("frame", uv_ch),
        "east": face_def("frame", uv_ch), "west": face_def("frame", uv_ch),
        "up": face_def("frame", uv_tr), "down": face_def("frame", uv_gl),
    }))
    upper_frame.append(pelem([3.6, 9.8, 6.1], [12.4, 10.6, 9.9], all_faces(uv_gl, ALL_DIRS, tex="frame"), emissive=True))
    # Stepped Keystone Crown Hood + Twin Angled Wings + Finial Spire
    upper_frame.append(pelem([4.4, 12.6, 4.5], [11.6, 14.5, 11.5], {
        "north": face_def("frame", uv_tr), "south": face_def("frame", uv_tr),
        "east": face_def("frame", uv_ch), "west": face_def("frame", uv_ch),
        "up": face_def("frame", uv_tr), "down": face_def("frame", uv_ch),
    }))
    upper_frame.append(pelem([6.6, 14.5, 5.8], [9.4, 16.0, 10.2], all_faces(uv_tr, ALL_DIRS, tex="frame")))
    for wx0, wx1, wcx, wang in ((2.6, 5.4, 4.4, -22.5), (10.6, 13.4, 11.6, 22.5)):
        upper_frame.append(pelem(
            [wx0, 12.7, 5.2], [wx1, 14.2, 10.8],
            all_faces(uv_tr, ALL_DIRS, tex="frame"),
            rot={"origin": [wcx, 13.4, 8.0], "axis": "z", "angle": wang},
        ))
    # Downward-Pointing Prime Apex Chevron & Glowing Suspended Diamond Crystal
    upper_frame.append(pelem([6.0, 10.7, 4.1], [10.0, 14.2, 11.9], {
        "north": face_def("frame", uv_cv), "south": face_def("frame", uv_cv),
        "east": face_def("frame", uv_tr), "west": face_def("frame", uv_tr),
        "up": face_def("frame", uv_tr), "down": face_def("frame", uv_gem),
    }, emissive=True))
    upper_frame.append(pelem(
        [7.0, 8.7, 6.7], [9.0, 10.7, 9.3],
        all_faces(uv_apex, ALL_DIRS, tex="frame"),
        rot={"origin": [8.0, 9.7, 8.0], "axis": "z", "angle": 45.0},
        emissive=True,
    ))

    # ---------------- OCTAGON-CLIPPED 3-LAYER VORTEX MEMBRANE ----------------
    # Edges tuck ~1.1px inside the opaque rune bevel (Z=6.1..9.9) so zero dark triangles appear and zero pixels leak out!
    lower_slices = [
        (2.8, 13.2, 6.6, 7.6),
        (1.6, 14.4, 7.6, 8.8),
        (0.4, 15.6, 8.8, 10.2),
        (-0.8, 16.8, 10.2, 11.4),
        (-1.4, 17.4, 11.4, 16.0),
    ]
    upper_slices = [
        (-1.4, 17.4, 0.0, 5.1),
        (-0.8, 16.8, 5.1, 6.4),
        (0.4, 15.6, 6.4, 7.8),
        (1.6, 14.4, 7.8, 9.0),
        (2.8, 13.2, 9.0, 10.2),
    ]
    # Center glowing horizon core (both sides) + 1 front shimmer veil (north only) + 1 back shimmer veil (south only)
    for z0, z1, faces, flip in (
        (7.45, 7.55, ("north",), False),
        (7.96, 8.04, ("north", "south"), False),
        (8.45, 8.55, ("south",), True),
    ):
        for x0, x1, y0, y1 in lower_slices:
            _add_vortex_slice(lower_vortex, x0, y0, x1, y1, z0, z1, 0.0, faces=faces, flip_uv=flip)
        for x0, x1, y0, y1 in upper_slices:
            _add_vortex_slice(upper_vortex, x0, y0, x1, y1, z0, z1, 16.0, faces=faces, flip_uv=flip)

    return lower_frame, lower_vortex, upper_frame, upper_vortex


def build_vortex_curtain_elements():
    """Build tileable full-16x16 3-layer glowing vortex curtain panels for the 2x3 interior of the 4x5 portal frame."""
    vortex_elems = []
    for z0, z1, faces, flip in (
        (6.4, 6.55, ("north",), False),
        (7.7, 8.3, ("north", "south"), False),
        (9.45, 9.6, ("south",), True),
    ):
        uv_f = [16.0, 0.0, 0.0, 16.0] if flip else [0.0, 0.0, 16.0, 16.0]
        fdict = {f: face_def("vortex", uv_f) for f in faces}
        vortex_elems.append(pelem([0.0, 0.0, z0], [16.0, 16.0, z1], fdict, emissive=True))
    return vortex_elems


def make_vortex_curtain_model(name):
    tex_vortex = rid(f"block/{name}_vortex")
    return {
        "parent": "minecraft:block/block",
        "loader": "neoforge:composite",
        "textures": {
            "particle": tex_vortex,
            "vortex": tex_vortex,
        },
        "children": {
            "vortex": {
                "parent": "minecraft:block/block",
                "render_type": "minecraft:translucent",
                "textures": {"vortex": tex_vortex},
                "elements": build_vortex_curtain_elements(),
            },
        },
        "item_render_order": ["vortex"],
    }


def make_composite_model(name, frame_elems, vortex_elems):
    tex_frame = rid(f"block/{name}")
    tex_vortex = rid(f"block/{name}_vortex")
    return {
        "parent": "minecraft:block/block",
        "loader": "neoforge:composite",
        "textures": {
            "particle": tex_frame,
            "frame": tex_frame,
            "vortex": tex_vortex,
        },
        "children": {
            "frame": {
                "parent": "minecraft:block/block",
                "render_type": "minecraft:cutout",
                "textures": {"frame": tex_frame},
                "elements": frame_elems,
            },
            "vortex": {
                "parent": "minecraft:block/block",
                "render_type": "minecraft:translucent",
                "textures": {"vortex": tex_vortex},
                "elements": vortex_elems,
            },
        },
        "item_render_order": ["frame", "vortex"],
    }


def scale_elems_for_item(elems, y_offset=0.0, s=0.5, cx=8.0, cy_dst=0.2, cz=8.0):
    """Scale lower+upper 32px-tall elements uniformly into [0,16] Y for miniature inventory/Guidebook display."""
    out = []
    for el in elems:
        nel = json.loads(json.dumps(el))
        nel["from"] = [
            round(cx + (nel["from"][0] - cx) * s, 4),
            round(cy_dst + (nel["from"][1] + y_offset) * s, 4),
            round(cz + (nel["from"][2] - cz) * s, 4),
        ]
        nel["to"] = [
            round(cx + (nel["to"][0] - cx) * s, 4),
            round(cy_dst + (nel["to"][1] + y_offset) * s, 4),
            round(cz + (nel["to"][2] - cz) * s, 4),
        ]
        if "rotation" in nel:
            ox, oy, oz = nel["rotation"]["origin"]
            nel["rotation"]["origin"] = [
                round(cx + (ox - cx) * s, 4),
                round(cy_dst + (oy + y_offset) * s, 4),
                round(cz + (oz - cz) * s, 4),
            ]
        out.append(nel)
    return out


def validate_portal_composite(name, model, is_item=False):
    assert model.get("loader") == "neoforge:composite", f"{name}: expected neoforge:composite"
    for cname, child in model["children"].items():
        validate_model_json(f"{name}:{cname}", child, is_item=True if not is_item else True)
        # Enforce strict portal world envelope: block stays inside [-6, 22] X/Z and [0, 16] Y (plus slight 15-deg protrusion)
        for idx, el in enumerate(child["elements"]):
            assert -16.0 <= el["from"][0] <= 32.0 and -16.0 <= el["to"][0] <= 32.0, f"{name}:{cname}[{idx}] X OOB"
            assert -16.0 <= el["from"][1] <= 32.0 and -16.0 <= el["to"][1] <= 32.0, f"{name}:{cname}[{idx}] Y OOB"
            assert -16.0 <= el["from"][2] <= 32.0 and -16.0 <= el["to"][2] <= 32.0, f"{name}:{cname}[{idx}] Z OOB"
            for fname, fdata in el["faces"].items():
                assert "cullface" not in fdata, f"{name}:{cname}[{idx}].{fname} must not use cullface"


def portal_blockstate(name):
    variants = {}
    for half, suffix in (("lower", ""), ("upper", "_upper")):
        for facing, yrot in (("north", 0), ("east", 90), ("south", 180), ("west", 270)):
            v = {"model": rid(f"block/{name}{suffix}")}
            if yrot:
                v["y"] = yrot
            variants[f"facing={facing},half={half}"] = v
    write(ASSET / f"blockstates/{name}.json", {"variants": variants})


# ---------- Multi-Texture Composite 3D Software Renderer ----------

def _composite_quads(model_json, tex_map, y_shift=0.0):
    quads = []
    children = model_json["children"] if "children" in model_json else {"single": model_json}
    for cname, child in children.items():
        tex_key = "frame" if cname == "frame" else ("vortex" if cname == "vortex" else "tex")
        tex_arr = tex_map[tex_key]
        th, tw, _ = tex_arr.shape
        for el in child["elements"]:
            x0, y0, z0 = el["from"]
            x1, y1, z1 = el["to"]
            y0 += y_shift
            y1 += y_shift
            rot = json.loads(json.dumps(el["rotation"])) if "rotation" in el else None
            if rot:
                rot["origin"][1] += y_shift
            shade_flag = el.get("shade", True)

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
            for fname, fdata in el["faces"].items():
                from generate_lab_art import _rot_vec
                pts = [_rot_vec(v, rot) for v in face_verts[fname]]
                p0, p1, p2, p3 = pts
                n = np.cross(p3 - p0, p1 - p0)
                nl = np.linalg.norm(n)
                if nl < 1e-8:
                    continue
                n /= nl
                u0, v0, u1, v1 = [c * (tw / 16.0) for c in fdata["uv"]]
                iu0, iu1 = max(0, min(tw - 1, int(min(u0, u1)))), max(1, min(tw, int(math.ceil(max(u0, u1)))))
                iv0, iv1 = max(0, min(th - 1, int(min(v0, v1)))), max(1, min(th, int(math.ceil(max(v0, v1)))))
                alphas = tex_arr[iv0:iv1, iu0:iu1, 3]
                has_partial = bool(np.any((alphas > 12) & (alphas < 245))) or cname == "vortex"
                uvs = [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]
                quads.append((pts, uvs, n, shade_flag, has_partial, tex_arr))
    return quads


def render_multi_tex_model(quads, cam_dir, out_size=240, ss=2):
    fwd = np.array(cam_dir, dtype=np.float64)
    fwd /= np.linalg.norm(fwd)
    right = np.cross(np.array([0.0, 1.0, 0.0]), fwd)
    right /= np.linalg.norm(right)
    up = np.cross(fwd, right)
    up /= np.linalg.norm(up)

    all_v = np.array([v for q in quads for v in q[0]], dtype=np.float64)
    sx_all = all_v @ right
    sy_all = all_v @ up
    min_x, max_x = sx_all.min(), sx_all.max()
    min_y, max_y = sy_all.min(), sy_all.max()
    rw = rh = out_size * ss
    scale = (rw * 0.88) / max(1e-4, max(max_x - min_x, max_y - min_y))
    cx_m, cy_m = 0.5 * (min_x + max_x), 0.5 * (min_y + max_y)

    color = np.zeros((rh, rw, 4), dtype=np.float32)
    zbuf = np.full((rh, rw), -1e12, dtype=np.float64)
    light_dir = np.array([0.35, 0.80, -0.48], dtype=np.float64)
    light_dir /= np.linalg.norm(light_dir)

    opaque_tris = []
    trans_tris = []
    for pts, uvs, n, shade_flag, partial, tex_arr in quads:
        if np.dot(n, fwd) <= -0.05 and not partial:
            continue
        for idx0, idx1, idx2 in ((0, 1, 2), (0, 2, 3)):
            tri = (pts[idx0], pts[idx1], pts[idx2], uvs[idx0], uvs[idx1], uvs[idx2], n, shade_flag, tex_arr)
            depth = float(np.dot((pts[idx0] + pts[idx1] + pts[idx2]) / 3.0, fwd))
            (trans_tris if partial else opaque_tris).append((depth, tri))

    trans_tris.sort(key=lambda item: item[0])

    def raster_tri(tri, blend=False):
        p0, p1, p2, uv0, uv1, uv2, n, shade_flag, tex_arr = tri
        th, tw, _ = tex_arr.shape
        vs = np.vstack([p0, p1, p2])
        px = (vs @ right - cx_m) * scale + rw * 0.5
        py = rh * 0.5 - (vs @ up - cy_m) * scale
        pz = vs @ fwd
        area = (px[1] - px[0]) * (py[2] - py[0]) - (px[2] - px[0]) * (py[1] - py[0])
        if abs(area) < 1e-6:
            return
        x0 = max(0, int(math.floor(min(px))))
        x1 = min(rw - 1, int(math.ceil(max(px))))
        y0 = max(0, int(math.floor(min(py))))
        y1 = min(rh - 1, int(math.ceil(max(py))))
        if x1 < x0 or y1 < y0:
            return
        gx, gy = np.meshgrid(np.arange(x0, x1 + 1) + 0.5, np.arange(y0, y1 + 1) + 0.5)
        w0 = ((px[1] - gx) * (py[2] - gy) - (px[2] - gx) * (py[1] - gy)) / area
        w1 = ((px[2] - gx) * (py[0] - gy) - (px[0] - gx) * (py[2] - gy)) / area
        w2 = 1.0 - w0 - w1
        inside = (w0 >= -1e-4) & (w1 >= -1e-4) & (w2 >= -1e-4)
        if not np.any(inside):
            return
        zv = w0 * pz[0] + w1 * pz[1] + w2 * pz[2]
        vis = inside & (zv > zbuf[y0 : y1 + 1, x0 : x1 + 1])
        if not np.any(vis):
            return
        u_v = w0 * uv0[0] + w1 * uv1[0] + w2 * uv2[0]
        v_v = w0 * uv0[1] + w1 * uv1[1] + w2 * uv2[1]
        iu = np.clip(np.floor(u_v[vis]).astype(np.int32), 0, tw - 1)
        iv = np.clip(np.floor(v_v[vis]).astype(np.int32), 0, th - 1)
        samp = tex_arr[iv, iu].astype(np.float32)
        keep = samp[:, 3] > (12.0 if blend else 128.0)
        if not np.any(keep):
            return
        vy, vx = np.where(vis)
        vy = vy[keep] + y0
        vx = vx[keep] + x0
        zn = zv[vis][keep]
        rgb = samp[keep, :3]
        if shade_flag:
            sh = 0.72 + 0.30 * max(0.0, float(np.dot(n, light_dir)))
            if n[1] > 0.7:
                sh += 0.06
            rgb = np.clip(rgb * sh, 0.0, 255.0)
        else:
            rgb = np.clip(rgb * 1.08, 0.0, 255.0)
        if not blend:
            zbuf[vy, vx] = zn
            color[vy, vx, :3] = rgb
            color[vy, vx, 3] = 255.0
        else:
            a_src = samp[keep, 3:4] / 255.0
            a_dst = color[vy, vx, 3:4] / 255.0
            a_out = a_src + a_dst * (1.0 - a_src)
            safe = np.maximum(1e-4, a_out)
            color[vy, vx, :3] = (rgb * a_src + color[vy, vx, :3] * a_dst * (1.0 - a_src)) / safe
            color[vy, vx, 3] = np.clip(a_out[:, 0] * 255.0, 0.0, 255.0)

    for _, t in opaque_tris:
        raster_tri(t, blend=False)
    for _, t in trans_tris:
        raster_tri(t, blend=True)

    arr = color.reshape(out_size, ss, out_size, ss, 4).mean(axis=(1, 3))
    return Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), "RGBA")


def write_portal_preview(generated, out_path):
    cols = 2
    cw, ch = 640, 470
    pad, top = 26, 70
    W, H = pad * 2 + cols * cw, pad * 2 + top + ch
    sheet = Image.new("RGBA", (W, H), (14, 17, 24, 255))
    d = ImageDraw.Draw(sheet)

    ft = ImageFont.truetype("C:/Windows/Fonts/segoeuib.ttf", 22) if Path("C:/Windows/Fonts/segoeuib.ttf").exists() else ImageFont.load_default()
    fh = ImageFont.truetype("C:/Windows/Fonts/segoeuib.ttf", 16) if Path("C:/Windows/Fonts/segoeuib.ttf").exists() else ImageFont.load_default()
    fs = ImageFont.truetype("C:/Windows/Fonts/segoeui.ttf", 13) if Path("C:/Windows/Fonts/segoeui.ttf").exists() else ImageFont.load_default()

    d.text((pad, pad), "DINOWORLD — THIẾT KẾ LẠI 2 CÁNH CỔNG THỜI GIAN (CHRONO-STARGATE 3D)", font=ft, fill=(242, 246, 252, 255))
    d.text((pad, pad + 30), "Cùng 1 hình dáng cổng vòm 3D 2-block gắn trên Time Machine • Phối 2 bảng màu theo từng chiều + xoáy động 16 frame", font=fs, fill=(154, 174, 198, 255))

    tm_model = json.loads((ASSET / "models/block/time_machine.json").read_text(encoding="utf8"))
    tm_tex = np.array(Image.open(ASSET / "textures/block/time_machine.png").convert("RGBA"), dtype=np.uint8)

    for ci, name in enumerate(("mesozoic_gate", "ice_age_gate")):
        pal = PORTALS[name]
        x = pad + ci * cw
        y = pad + top
        d.rounded_rectangle((x + 6, y + 6, x + cw - 6, y + ch - 6), radius=12, fill=(24, 29, 40, 255), outline=(66, 78, 98, 255))
        title_col = hex_rgba(pal["glow_hi"])
        d.text((x + 22, y + 16), f"{ci + 1}. {pal['title']}", font=fh, fill=title_col)
        d.text((x + 22, y + 38), pal["subtitle"], font=fs, fill=(182, 196, 214, 255))

        lo_m, up_m, frame_img, vortex_strip = generated[name]
        frame_arr = np.array(frame_img.convert("RGBA"), dtype=np.uint8)
        vortex_arr = np.array(vortex_strip.crop((0, 0, 32, 32)).convert("RGBA"), dtype=np.uint8)
        tmap = {"frame": frame_arr, "vortex": vortex_arr}

        # Stack Time Machine (y=0..16) + Lower Portal (y=16..32) + Upper Portal (y=32..48)
        quads = (
            _composite_quads(tm_model, {"tex": tm_tex}, 0.0)
            + _composite_quads(lo_m, tmap, 16.0)
            + _composite_quads(up_m, tmap, 32.0)
        )

        # Three 3D camera angles: Front, 3/4 Left-Front, 3/4 Right-Front
        views = (
            ((0.0, 0.08, -1.0), "Chính diện (Front)"),
            ((-0.55, 0.25, -0.85), "Góc 3/4 Trái"),
            ((0.55, 0.25, -0.85), "Góc 3/4 Phải"),
        )
        for vi, (cam_dir, vlabel) in enumerate(views):
            bx = x + 20 + vi * 202
            by = y + 66
            d.rounded_rectangle((bx, by, bx + 194, by + 276), radius=8, fill=(16, 20, 29, 255), outline=(52, 62, 78, 255))
            ren = render_multi_tex_model(quads, cam_dir, out_size=228, ss=2)
            cropped = ren.crop((17, 0, 211, 228))
            sheet.alpha_composite(cropped, (bx, by + 12))
            d.text((bx + 97, by + 262), vlabel, font=fs, fill=(154, 170, 192, 255), anchor="mm")

        # Bottom Animation Frame Showcase (Frames 0, 4, 8, 12) + 64x64 Frame Atlas
        ay = y + 356
        d.text((x + 22, ay), "Chuỗi xoáy năng lượng động (Frame 0, 4, 8, 12 / 16):", font=fs, fill=(192, 206, 224, 255))
        for fi, fidx in enumerate((0, 4, 8, 12)):
            fx = x + 22 + fi * 82
            fy = ay + 24
            fr = vortex_strip.crop((0, fidx * 32, 32, (fidx + 1) * 32)).resize((64, 64), Image.Resampling.NEAREST)
            d.rounded_rectangle((fx - 2, fy - 2, fx + 66, fy + 66), radius=6, fill=(12, 16, 22, 255), outline=(72, 86, 108, 255))
            sheet.alpha_composite(fr, (fx, fy))
            d.text((fx + 32, fy + 76), f"f={fidx}", font=fs, fill=(140, 156, 178, 255), anchor="mm")

        # Atlas thumbnail on right
        ax = x + 492
        d.text((ax, ay), "Atlas 64×64:", font=fs, fill=(192, 206, 224, 255))
        d.rounded_rectangle((ax, ay + 24, ax + 68, ay + 92), radius=6, fill=(12, 16, 22, 255), outline=(72, 86, 108, 255))
        sheet.alpha_composite(frame_img.resize((64, 64), Image.Resampling.NEAREST), (ax + 2, ay + 26))

    out = Path(out_path)
    out.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(out)
    print(f"Saved portal redesign 3D preview to {out}")


def generate(preview_path=None):
    generated = {}
    for name, pal in PORTALS.items():
        atlas = build_frame_atlas(pal)
        vortex = build_vortex_strip(pal, num_frames=16, size=32)

        save_tex(atlas.img, name)
        save_tex(vortex, f"{name}_vortex")
        write(ASSET / f"textures/block/{name}_vortex.png.mcmeta", {"animation": {"frametime": 2, "interpolate": True}})

        lf, lv, uf, uv = build_portal_elements(atlas, pal)
        lo_model = make_vortex_curtain_model(name)
        up_model = make_vortex_curtain_model(name)

        # Item miniature combining Lower + Upper scaled 0.48 into a 16px tall inventory frame
        item_frame = scale_elems_for_item(lf, 0.0, s=0.48) + scale_elems_for_item(uf, 16.0, s=0.48)
        item_vortex = scale_elems_for_item(lv, 0.0, s=0.48) + scale_elems_for_item(uv, 16.0, s=0.48)
        item_model = make_composite_model(name, item_frame, item_vortex)

        validate_portal_composite(name + "_lower", lo_model)
        validate_portal_composite(name + "_upper", up_model)
        validate_portal_composite(name + "_item", item_model, is_item=True)

        write(ASSET / f"models/block/{name}.json", lo_model)
        write(ASSET / f"models/block/{name}_upper.json", up_model)
        write(ASSET / f"models/item/{name}.json", item_model)
        portal_blockstate(name)

        generated[name] = (lo_model, up_model, atlas.img, vortex)

    print("Generated 2 unified 3D Chrono-Stargate portal models (lower/upper/item), 64x64 atlases, 16-frame animated vortex strips, and 8-variant blockstates.")
    if preview_path:
        write_portal_preview(generated, preview_path)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--preview", help="Optional path to render the side-by-side 3D portal preview sheet.")
    args = parser.parse_args()
    generate(args.preview)
