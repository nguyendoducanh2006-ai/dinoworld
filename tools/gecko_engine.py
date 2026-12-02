import json
import uuid
import base64
import io
import math
import os
from PIL import Image, ImageDraw

OUTPUT_DIR = r"D:\Minecraft_modding\dinasour_mod\model_test"
os.makedirs(OUTPUT_DIR, exist_ok=True)

def create_cube(name, from_pt, to_pt, origin=None, rotation=None, uv_offset=[0, 0], color=0):
    uid = str(uuid.uuid4())
    if origin is None:
        origin = [(from_pt[0] + to_pt[0]) / 2, (from_pt[1] + to_pt[1]) / 2, (from_pt[2] + to_pt[2]) / 2]
    if rotation is None:
        rotation = [0, 0, 0]
        
    dx = round(abs(to_pt[0] - from_pt[0]))
    dy = round(abs(to_pt[1] - from_pt[1]))
    dz = round(abs(to_pt[2] - from_pt[2]))
    
    u, v = uv_offset
    
    # Blockbench box UV face coordinates
    faces = {
        "north": {"uv": [u + dz, v + dz, u + dz + dx, v + dz + dy], "texture": 0},
        "south": {"uv": [u + 2 * dz + dx, v + dz, u + 2 * dz + 2 * dx, v + dz + dy], "texture": 0},
        "east":  {"uv": [u, v + dz, u + dz, v + dz + dy], "texture": 0},
        "west":  {"uv": [u + dz + dx, v + dz, u + 2 * dz + dx, v + dz + dy], "texture": 0},
        "up":    {"uv": [u + dz + dx, v + dz, u + dz, v], "texture": 0},
        "down":  {"uv": [u + dz + 2 * dx, v, u + dz + dx, v + dz], "texture": 0}
    }
    
    return {
        "name": name,
        "box_uv": True,
        "render_order": "default",
        "locked": False,
        "export": True,
        "scope": 0,
        "allow_mirror_modeling": True,
        "from": [round(from_pt[0], 2), round(from_pt[1], 2), round(from_pt[2], 2)],
        "to": [round(to_pt[0], 2), round(to_pt[1], 2), round(to_pt[2], 2)],
        "autouv": 1,
        "color": color,
        "origin": [round(origin[0], 2), round(origin[1], 2), round(origin[2], 2)],
        "rotation": [round(rotation[0], 2), round(rotation[1], 2), round(rotation[2], 2)],
        "uv_offset": uv_offset,
        "faces": faces,
        "type": "cube",
        "uuid": uid
    }

def create_texture(theme, width=128, height=128):
    img = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    
    if theme == "t_rex":
        base = (64, 82, 48) # Hunter olive green
        belly = (145, 138, 105) # Khaki counter-shading
        stripe = (34, 46, 28) # Dark camo stripe
        eye = (245, 158, 11) # Amber eye
        teeth = (235, 230, 215) # Bone teeth
        
        for x in range(width):
            for y in range(height):
                n = ((x * 17 + y * 31) % 19) - 9
                col = belly if y > 75 else base
                r = max(0, min(255, col[0] + n))
                g = max(0, min(255, col[1] + n))
                b = max(0, min(255, col[2] + n))
                img.putpixel((x, y), (r, g, b, 255))
                
        for x in range(0, width, 6):
            for y in range(0, 75):
                if (x + y // 2) % 12 < 3:
                    orig = img.getpixel((x, y))
                    r = int(orig[0] * 0.5 + stripe[0] * 0.5)
                    g = int(orig[1] * 0.5 + stripe[1] * 0.5)
                    b = int(orig[2] * 0.5 + stripe[2] * 0.5)
                    img.putpixel((x, y), (r, g, b, 255))
                    
        draw.rectangle([112, 0, 127, 8], fill=teeth)
        draw.rectangle([112, 9, 120, 16], fill=eye)
        draw.rectangle([121, 9, 127, 16], fill=(20, 20, 20))
        
    elif theme == "velociraptor":
        base = (175, 130, 70) # Desert ochre
        belly = (215, 190, 150) # Pale sand
        stripe = (110, 50, 25) # Rust red feathers
        wing = (70, 75, 90) # Slate quills
        eye = (250, 204, 21) # Yellow
        claw = (25, 25, 25) # Black claw
        
        for x in range(width):
            for y in range(height):
                n = ((x * 13 + y * 27) % 15) - 7
                col = belly if y > 80 else base
                r = max(0, min(255, col[0] + n))
                g = max(0, min(255, col[1] + n))
                b = max(0, min(255, col[2] + n))
                img.putpixel((x, y), (r, g, b, 255))
                
        for x in range(0, width, 5):
            for y in range(0, 80):
                if (x + y // 3) % 10 < 3:
                    orig = img.getpixel((x, y))
                    r = int(orig[0] * 0.55 + stripe[0] * 0.45)
                    g = int(orig[1] * 0.55 + stripe[1] * 0.45)
                    b = int(orig[2] * 0.55 + stripe[2] * 0.45)
                    img.putpixel((x, y), (r, g, b, 255))
                    
        draw.rectangle([90, 0, 110, 40], fill=wing)
        draw.rectangle([112, 0, 127, 8], fill=claw)
        draw.rectangle([112, 9, 120, 16], fill=eye)
        
    elif theme == "triceratops":
        base = (95, 90, 80) # Gray leathery
        belly = (135, 128, 115) # Pale underside
        frill_accent = (160, 70, 45) # Terracotta frill
        horn = (220, 212, 190) # Ivory horn
        beak = (40, 35, 30) # Keratin
        
        for x in range(width):
            for y in range(height):
                n = ((x * 23 + y * 19) % 21) - 10
                col = belly if y > 75 else base
                r = max(0, min(255, col[0] + n))
                g = max(0, min(255, col[1] + n))
                b = max(0, min(255, col[2] + n))
                img.putpixel((x, y), (r, g, b, 255))
                
        for x in range(0, width, 6):
            for y in range(0, 75, 6):
                draw.rectangle([x, y, x+2, y+2], fill=(60, 55, 48))
                
        draw.rectangle([80, 0, 105, 35], fill=frill_accent)
        draw.ellipse([85, 5, 100, 20], outline=(220, 160, 60), width=2)
        draw.rectangle([108, 0, 127, 25], fill=horn)
        draw.rectangle([108, 26, 127, 35], fill=beak)

    buffered = io.BytesIO()
    img.save(buffered, format="PNG")
    b64_str = "data:image/png;base64," + base64.b64encode(buffered.getvalue()).decode("utf-8")
    return img, b64_str

def package_geckolib_model(name, cubes, group_tree, animations_data, texture_b64, tex_width=128, tex_height=128):
    cube_map = {c['name']: c['uuid'] for c in cubes}
    
    # 1. Build groups and outliner
    groups_flat = []
    
    def process_node(node):
        grp_uid = str(uuid.uuid4())
        ch_uuids = []
        for cname in node.get('cubes', []):
            if cname in cube_map:
                ch_uuids.append(cube_map[cname])
                
        sub_groups = []
        for sub in node.get('groups', []):
            sub_res = process_node(sub)
            sub_groups.append(sub_res)
            ch_uuids.append(sub_res['uuid'])
            
        grp_obj = {
            "name": node['name'],
            "uuid": grp_uid,
            "export": True,
            "locked": False,
            "scope": 0,
            "selected": False,
            "visibility": True,
            "_static": {"properties": {}, "temp_data": {}},
            "origin": node.get('origin', [0, 0, 0]),
            "rotation": node.get('rotation', [0, 0, 0]),
            "color": node.get('color', 0),
            "children": ch_uuids,
            "reset": False,
            "shade": True,
            "mirror_uv": False,
            "autouv": 0,
            "isOpen": True,
            "primary_selected": False
        }
        groups_flat.append(grp_obj)
        
        # for outliner hierarchical representation
        outliner_node = {
            "uuid": grp_uid,
            "isOpen": True,
            "children": [cube_map[c] for c in node.get('cubes', []) if c in cube_map] + [s['outliner'] for s in sub_groups]
        }
        return {"uuid": grp_uid, "outliner": outliner_node}

    outliner_root = []
    for g in group_tree:
        res = process_node(g)
        outliner_root.append(res['outliner'])
        
    tex_uid = str(uuid.uuid4())
    
    # 2. Blockbench BBMODEL for GeckoLib
    bbmodel = {
        "meta": {
            "format_version": "5.0",
            "model_format": "geckolib_model",
            "box_uv": True
        },
        "name": name,
        "model_identifier": name,
        "visible_box": [1, 1, 0],
        "variable_placeholders": "",
        "multi_file_ruleset": "",
        "variable_placeholder_buttons": [],
        "timeline_setups": [],
        "unhandled_root_fields": {},
        "geckolib_modid": "dino_mod",
        "geckolib_model_type": {},
        "geckolib_filepath_cache": {},
        "resolution": {
            "width": tex_width,
            "height": tex_height
        },
        "elements": cubes,
        "groups": groups_flat,
        "outliner": outliner_root,
        "textures": [
            {
                "name": f"{name}_texture.png",
                "folder": "",
                "namespace": "",
                "id": "0",
                "particle": False,
                "render_mode": "default",
                "visible": True,
                "mode": "bitmap",
                "saved": True,
                "uuid": tex_uid,
                "source": texture_b64
            }
        ],
        "animations": animations_data
    }
    
    # 3. GeckoLib Geometry 1.12.0 (.geo.json)
    cube_obj_map = {c['name']: c for c in cubes}
    
    def compile_bones(node, parent_name=None):
        bone = {
            "name": node['name'],
            "pivot": node.get('origin', [0, 0, 0]),
            "rotation": node.get('rotation', [0, 0, 0])
        }
        if parent_name:
            bone["parent"] = parent_name
            
        cb_list = []
        for cname in node.get('cubes', []):
            if cname in cube_obj_map:
                c = cube_obj_map[cname]
                dx = abs(c['to'][0] - c['from'][0])
                dy = abs(c['to'][1] - c['from'][1])
                dz = abs(c['to'][2] - c['from'][2])
                cb_list.append({
                    "origin": [c['from'][0], c['from'][1], c['from'][2]],
                    "size": [round(dx, 2), round(dy, 2), round(dz, 2)],
                    "pivot": c['origin'],
                    "rotation": c['rotation'],
                    "uv": c['uv_offset']
                })
        if cb_list:
            bone["cubes"] = cb_list
            
        bones = [bone]
        for sub in node.get('groups', []):
            bones.extend(compile_bones(sub, node['name']))
        return bones

    all_geo_bones = []
    for g in group_tree:
        all_geo_bones.extend(compile_bones(g))

    geo_json = {
        "format_version": "1.12.0",
        "minecraft:geometry": [
            {
                "description": {
                    "identifier": f"geometry.{name}",
                    "texture_width": tex_width,
                    "texture_height": tex_height,
                    "visible_bounds_width": 5,
                    "visible_bounds_height": 4,
                    "visible_bounds_offset": [0, 1.5, 0]
                },
                "bones": all_geo_bones
            }
        ]
    }
    
    # 4. GeckoLib Animation JSON (.animation.json)
    anim_json = {
        "format_version": "1.8.0",
        "animations": {}
    }
    for anim in animations_data:
        aname = anim.get('name')
        length = anim.get('length', 1.0)
        loop = anim.get('loop', True)
        bones_data = {}
        for bname, bkeys in anim.get('animators', {}).items():
            bones_data[bname] = bkeys
        anim_json["animations"][aname] = {
            "loop": loop,
            "animation_length": length,
            "bones": bones_data
        }
        
    return bbmodel, geo_json, anim_json

print("GeckoLib packaging engine ready!")
