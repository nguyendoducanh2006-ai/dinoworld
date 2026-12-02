# -*- coding: utf-8 -*-
"""Debug UV atlas: one solid colour per face plus edge markers.

Used to verify how Blockbench samples box-UV rectangles (which rect is
up/down and whether lateral faces are sampled bottom-up).

Marker convention per lateral rect: a WHITE row on the rect's first row and a
BLACK row on its last row, so a render tells us the sampling direction.
"""

import json
import os

from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
BUILD = os.path.join(ROOT, "dino_model", "alligator_gar", "build")

COLOURS = {
    "up": (255, 0, 0, 255),
    "down": (0, 0, 255, 255),
    "east": (0, 200, 0, 255),
    "west": (255, 240, 0, 255),
    "north": (255, 0, 255, 255),
    "south": (0, 220, 220, 255),
}

with open(os.path.join(BUILD, "uv_map.json"), encoding="utf-8") as f:
    plan = json.load(f)

w, h = plan["texture"]
img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
dr = ImageDraw.Draw(img)

for name, cube in plan["cubes"].items():
    for face, rect in cube["faces"].items():
        dr.rectangle(rect, fill=COLOURS[face])
        x0, y0, x1, y1 = rect
        if face in ("east", "west", "north", "south") and y1 - y0 >= 2:
            dr.line([(x0, y0), (x1 - 1, y0)], fill=(255, 255, 255, 255))
            dr.line([(x0, y1 - 1), (x1 - 1, y1 - 1)], fill=(0, 0, 0, 255))

out = os.path.join(BUILD, "debug_uv.png")
img.save(out)
print(out)
