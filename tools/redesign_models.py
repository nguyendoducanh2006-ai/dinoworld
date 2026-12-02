import json
import uuid
import base64
import io
import math
import os
from PIL import Image, ImageDraw

OUTPUT_DIR = r"D:\Minecraft_modding\dinasour_mod\model_test"
os.makedirs(OUTPUT_DIR, exist_ok=True)

def make_cube(name, origin_pt, size_pt, pivot=None, rotation=None, uv=[0, 0]):
    uid = str(uuid.uuid4())
    if pivot is None:
        pivot = [origin_pt[0] + size_pt[0] / 2, origin_pt[1] + size_pt[1] / 2, origin_pt[2] + size_pt[2] / 2]
    if rotation is None:
        rotation = [0, 0, 0]
        
    dx, dy, dz = size_pt
    from_pt = [round(origin_pt[0], 2), round(origin_pt[1], 2), round(origin_pt[2], 2)]
    to_pt = [round(origin_pt[0] + dx, 2), round(origin_pt[1] + dy, 2), round(origin_pt[2] + dz, 2)]
    
    u, v = uv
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
        "from": from_pt,
        "to": to_pt,
        "autouv": 1,
        "color": 0,
        "origin": [round(pivot[0], 2), round(pivot[1], 2), round(pivot[2], 2)],
        "rotation": [round(rotation[0], 2), round(rotation[1], 2), round(rotation[2], 2)],
        "uv_offset": uv,
        "faces": faces,
        "type": "cube",
        "uuid": uid,
        "_geo_origin": from_pt,
        "_geo_size": [round(dx, 2), round(dy, 2), round(dz, 2)]
    }

def create_texture(theme, width=128, height=128):
    img = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    
    if theme == "t_rex":
        base = (72, 86, 52)      # Deep hunter olive
        belly = (162, 154, 120)  # Counter-shaded khaki
        stripe = (38, 48, 28)    # Camo shadow
        eye = (245, 158, 11)     # Amber
        teeth = (240, 235, 220)  # Bone ivory
        
        for x in range(width):
            for y in range(height):
                n = ((x * 19 + y * 29) % 23) - 11
                col = belly if y > 70 else base
                r = max(0, min(255, col[0] + n))
                g = max(0, min(255, col[1] + n))
                b = max(0, min(255, col[2] + n))
                img.putpixel((x, y), (r, g, b, 255))
                
        # Subtle organic tiger-stripe bands
        for x in range(0, width, 8):
            for y in range(0, 70):
                if (x + y // 2) % 14 < 4:
                    orig = img.getpixel((x, y))
                    r = int(orig[0] * 0.5 + stripe[0] * 0.5)
                    g = int(orig[1] * 0.5 + stripe[1] * 0.5)
                    b = int(orig[2] * 0.5 + stripe[2] * 0.5)
                    img.putpixel((x, y), (r, g, b, 255))
                    
        # Eyes, teeth, claws palette
        draw.rectangle([112, 0, 127, 8], fill=teeth)
        draw.rectangle([112, 9, 120, 16], fill=eye)
        draw.rectangle([121, 9, 127, 16], fill=(20, 20, 20))
        draw.rectangle([112, 18, 127, 26], fill=(35, 35, 35)) # Claws
        
    elif theme == "velociraptor":
        base = (185, 140, 80)     # Warm desert ochre
        belly = (220, 195, 155)   # Light sand belly
        stripe = (120, 55, 30)    # Rust brown feathers
        wing = (75, 80, 95)       # Slate primary feathers
        eye = (250, 204, 21)      # Golden raptor eye
        claw = (25, 25, 25)       # Black sickle claw
        
        for x in range(width):
            for y in range(height):
                n = ((x * 13 + y * 27) % 17) - 8
                col = belly if y > 75 else base
                r = max(0, min(255, col[0] + n))
                g = max(0, min(255, col[1] + n))
                b = max(0, min(255, col[2] + n))
                img.putpixel((x, y), (r, g, b, 255))
                
        for x in range(0, width, 6):
            for y in range(0, 75):
                if (x + y // 3) % 12 < 4:
                    orig = img.getpixel((x, y))
                    r = int(orig[0] * 0.55 + stripe[0] * 0.45)
                    g = int(orig[1] * 0.55 + stripe[1] * 0.45)
                    b = int(orig[2] * 0.55 + stripe[2] * 0.45)
                    img.putpixel((x, y), (r, g, b, 255))
                    
        draw.rectangle([90, 0, 110, 45], fill=wing)
        draw.rectangle([112, 0, 127, 10], fill=claw)
        draw.rectangle([112, 11, 120, 18], fill=eye)
        draw.rectangle([121, 11, 127, 18], fill=(15, 15, 15))
        
    elif theme == "triceratops":
        base = (105, 98, 88)      # Leathery slate brown
        belly = (145, 138, 125)   # Pale underside
        frill_accent = (170, 75, 45) # Terracotta frill
        horn = (230, 222, 200)    # Weathered bone horn
        beak = (45, 40, 35)       # Keratin beak
        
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
                draw.rectangle([x, y, x+2, y+2], fill=(70, 64, 56))
                
        # Frill display pattern
        draw.rectangle([80, 0, 105, 40], fill=frill_accent)
        draw.ellipse([84, 8, 101, 24], outline=(230, 175, 70), width=2)
        draw.rectangle([108, 0, 127, 28], fill=horn)
        draw.rectangle([108, 29, 127, 40], fill=beak)

    buffered = io.BytesIO()
    img.save(buffered, format="PNG")
    b64_str = "data:image/png;base64," + base64.b64encode(buffered.getvalue()).decode("utf-8")
    return img, b64_str

def package_model(name, cubes, group_tree, animations_data, texture_b64, tex_width=128, tex_height=128):
    cube_map = {c['name']: c['uuid'] for c in cubes}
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
            "origin": node.get('pivot', [0, 0, 0]),
            "rotation": node.get('rotation', [0, 0, 0]),
            "color": 0,
            "children": ch_uuids,
            "reset": False,
            "shade": True,
            "mirror_uv": False,
            "autouv": 0,
            "isOpen": True,
            "primary_selected": False
        }
        groups_flat.append(grp_obj)
        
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
    
    # 1. BBMODEL (GeckoLib Animated Model)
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
        "elements": [
            {k: v for k, v in c.items() if not k.startswith('_geo_')} for c in cubes
        ],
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
    
    # 2. GeckoLib Geometry 1.12.0
    cube_obj_map = {c['name']: c for c in cubes}
    
    def compile_bones(node, parent_name=None):
        bone = {
            "name": node['name'],
            "pivot": node.get('pivot', [0, 0, 0]),
            "rotation": node.get('rotation', [0, 0, 0])
        }
        if parent_name:
            bone["parent"] = parent_name
            
        cb_list = []
        for cname in node.get('cubes', []):
            if cname in cube_obj_map:
                c = cube_obj_map[cname]
                cb_list.append({
                    "origin": c['_geo_origin'],
                    "size": c['_geo_size'],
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
    
    # 3. GeckoLib Animation JSON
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

# ==============================================================================
# REDESIGN 1: TYRANNOSAURUS REX (ORIGINAL MODEL)
# ==============================================================================
def redesign_trex():
    cubes = []
    
    # Pelvis / Lower Body
    cubes.append(make_cube("lowerBody_box", [-5, 11, -3], [10, 13, 14], [0, 17.5, 4], [0, 0, 0], [0, 0]))
    cubes.append(make_cube("belly_pad", [-4.5, 8.5, -1], [9, 3, 10], [0, 10, 4], [0, 0, 0], [0, 28]))
    
    # Chest / Upper Body
    cubes.append(make_cube("upperBody_box", [-5.5, 12, -14], [11, 13, 12], [0, 18.5, -8], [0, 0, 0], [48, 0]))
    cubes.append(make_cube("back_spine1", [-1, 25, -12], [2, 2.5, 6], [0, 26, -9], [0, 0, 0], [0, 0]))
    cubes.append(make_cube("back_spine2", [-1, 24, 0], [2, 2.5, 8], [0, 25, 4], [0, 0, 0], [0, 10]))
    
    # Neck
    cubes.append(make_cube("neck_box", [-3.5, 16, -22], [7, 9, 10], [0, 20.5, -17], [0, 0, 0], [0, 42]))
    
    # Skull & Head
    cubes.append(make_cube("skull_box", [-4, 16.5, -30], [8, 9, 8], [0, 21, -26], [0, 0, 0], [35, 42]))
    cubes.append(make_cube("snout_upper", [-3, 18.5, -39], [6, 6.5, 9], [0, 21.75, -34.5], [0, 0, 0], [68, 42]))
    cubes.append(make_cube("snout_tip", [-2.5, 19, -42], [5, 5.5, 3], [0, 21.75, -40.5], [0, 0, 0], [99, 42]))
    
    # Lacrimal Brow Ridges (Original angles giving the iconic gaze)
    cubes.append(make_cube("brow_ridge_left", [-4.2, 24, -29], [2, 2.5, 5], [-3.2, 25.25, -26.5], [0, -12, 0], [112, 8]))
    cubes.append(make_cube("brow_ridge_right", [2.2, 24, -29], [2, 2.5, 5], [3.2, 25.25, -26.5], [0, 12, 0], [112, 8]))
    
    # Teeth (Upper Jaw)
    cubes.append(make_cube("teeth_upper_L", [-2.9, 16.5, -38.5], [0.8, 2, 8.5], [-2.5, 17.5, -34.25], [0, 0, 0], [112, 0]))
    cubes.append(make_cube("teeth_upper_R", [2.1, 16.5, -38.5], [0.8, 2, 8.5], [2.5, 17.5, -34.25], [0, 0, 0], [112, 0]))
    
    # Lower Jaw
    cubes.append(make_cube("mandible_box", [-2.5, 14.5, -38], [5, 3.5, 11], [0, 16.25, -32.5], [0, 0, 0], [0, 62]))
    cubes.append(make_cube("teeth_lower_L", [-2.4, 18, -37.5], [0.6, 1.5, 7.5], [-2.1, 18.75, -33.75], [0, 0, 0], [112, 0]))
    cubes.append(make_cube("teeth_lower_R", [1.8, 18, -37.5], [0.6, 1.5, 7.5], [2.1, 18.75, -33.75], [0, 0, 0], [112, 0]))
    cubes.append(make_cube("throat_box", [-3, 14.5, -27], [6, 4, 7], [0, 16.5, -23.5], [0, 0, 0], [33, 62]))
    
    # Tiny Forelimbs
    cubes.append(make_cube("left_upper_arm", [-6.2, 12.5, -13], [2, 4, 2.5], [-5.2, 14.5, -11.75], [0, 0, 0], [60, 62]))
    cubes.append(make_cube("left_lower_arm", [-6.2, 8.5, -14], [1.8, 4.5, 2], [-5.3, 10.75, -13], [0, 0, 0], [70, 62]))
    cubes.append(make_cube("left_claws", [-6.2, 6.8, -15.5], [1.8, 2, 2.2], [-5.3, 7.8, -14.4], [0, 0, 0], [112, 18]))
    
    cubes.append(make_cube("right_upper_arm", [4.2, 12.5, -13], [2, 4, 2.5], [5.2, 14.5, -11.75], [0, 0, 0], [60, 62]))
    cubes.append(make_cube("right_lower_arm", [4.4, 8.5, -14], [1.8, 4.5, 2], [5.3, 10.75, -13], [0, 0, 0], [70, 62]))
    cubes.append(make_cube("right_claws", [4.4, 6.8, -15.5], [1.8, 2, 2.2], [5.3, 7.8, -14.4], [0, 0, 0], [112, 18]))
    
    # Hindquarters - Left Leg
    cubes.append(make_cube("left_thigh", [-8.5, 10, -1], [4.5, 12, 9], [-6.25, 16, 3.5], [0, 0, 0], [80, 62]))
    cubes.append(make_cube("left_shin", [-8, 2.5, 4.5], [3.5, 10, 4.5], [-6.25, 7.5, 6.75], [0, 0, 0], [0, 78]))
    cubes.append(make_cube("left_foot", [-8.5, 0, 1.5], [4.5, 3, 6.5], [-6.25, 1.5, 4.75], [0, 0, 0], [17, 78]))
    cubes.append(make_cube("left_claws_hind", [-8.5, 0, -1.5], [4.5, 2, 3], [-6.25, 1, 0], [0, 0, 0], [112, 18]))
    
    # Hindquarters - Right Leg
    cubes.append(make_cube("right_thigh", [4, 10, -1], [4.5, 12, 9], [6.25, 16, 3.5], [0, 0, 0], [80, 62]))
    cubes.append(make_cube("right_shin", [4.5, 2.5, 4.5], [3.5, 10, 4.5], [6.25, 7.5, 6.75], [0, 0, 0], [0, 78]))
    cubes.append(make_cube("right_foot", [4, 0, 1.5], [4.5, 3, 6.5], [6.25, 1.5, 4.75], [0, 0, 0], [17, 78]))
    cubes.append(make_cube("right_claws_hind", [4, 0, -1.5], [4.5, 2, 3], [6.25, 1, 0], [0, 0, 0], [112, 18]))
    
    # 4-stage Tail
    cubes.append(make_cube("tail1_box", [-4, 14.5, 10], [8, 9, 11], [0, 19, 15.5], [0, 0, 0], [40, 78]))
    cubes.append(make_cube("tail2_box", [-3, 14.8, 20.5], [6, 8, 11], [0, 18.8, 26], [0, 0, 0], [79, 78]))
    cubes.append(make_cube("tail3_box", [-2, 15.5, 31], [4, 6.5, 11], [0, 18.75, 36.5], [0, 0, 0], [0, 98]))
    cubes.append(make_cube("tail4_box", [-1.5, 16, 41.5], [3, 5, 14], [0, 18.5, 48.5], [0, 0, 0], [31, 98]))
    
    # Hierarchical Bone Tree
    group_tree = [
        {
            "name": "root",
            "pivot": [0, 0, 0],
            "groups": [
                {
                    "name": "lowerBody",
                    "pivot": [0, 18, 4],
                    "rotation": [-2, 0, 0],
                    "cubes": ["lowerBody_box", "belly_pad", "back_spine2"],
                    "groups": [
                        {
                            "name": "upperBody",
                            "pivot": [0, 18, -4],
                            "rotation": [6, 0, 0],
                            "cubes": ["upperBody_box", "back_spine1"],
                            "groups": [
                                {
                                    "name": "neck",
                                    "pivot": [0, 20, -13],
                                    "rotation": [-28, 0, 0],
                                    "cubes": ["neck_box"],
                                    "groups": [
                                        {
                                            "name": "head",
                                            "pivot": [0, 21, -22],
                                            "rotation": [24, 0, 0],
                                            "cubes": ["skull_box", "snout_upper", "snout_tip", "teeth_upper_L", "teeth_upper_R"],
                                            "groups": [
                                                {
                                                    "name": "browL",
                                                    "pivot": [-3.2, 25, -26.5],
                                                    "cubes": ["brow_ridge_left"]
                                                },
                                                {
                                                    "name": "browR",
                                                    "pivot": [3.2, 25, -26.5],
                                                    "cubes": ["brow_ridge_right"]
                                                },
                                                {
                                                    "name": "lowerJaw",
                                                    "pivot": [0, 17, -22],
                                                    "rotation": [0, 0, 0],
                                                    "cubes": ["mandible_box", "teeth_lower_L", "teeth_lower_R", "throat_box"]
                                                }
                                            ]
                                        }
                                    ]
                                },
                                {
                                    "name": "leftUpperArm",
                                    "pivot": [-5.2, 15, -11.5],
                                    "rotation": [38, 0, 0],
                                    "cubes": ["left_upper_arm"],
                                    "groups": [
                                        {
                                            "name": "leftLowerArm",
                                            "pivot": [-5.3, 11, -13],
                                            "rotation": [-45, 0, 0],
                                            "cubes": ["left_lower_arm", "left_claws"]
                                        }
                                    ]
                                },
                                {
                                    "name": "rightUpperArm",
                                    "pivot": [5.2, 15, -11.5],
                                    "rotation": [38, 0, 0],
                                    "cubes": ["right_upper_arm"],
                                    "groups": [
                                        {
                                            "name": "rightLowerArm",
                                            "pivot": [5.3, 11, -13],
                                            "rotation": [-45, 0, 0],
                                            "cubes": ["right_lower_arm", "right_claws"]
                                        }
                                    ]
                                }
                            ]
                        },
                        {
                            "name": "tail1",
                            "pivot": [0, 19, 10],
                            "rotation": [-3, 0, 0],
                            "cubes": ["tail1_box"],
                            "groups": [
                                {
                                    "name": "tail2",
                                    "pivot": [0, 18.5, 20.5],
                                    "rotation": [4, 0, 0],
                                    "cubes": ["tail2_box"],
                                    "groups": [
                                        {
                                            "name": "tail3",
                                            "pivot": [0, 18.5, 31],
                                            "rotation": [-2, 0, 0],
                                            "cubes": ["tail3_box"],
                                            "groups": [
                                                {
                                                    "name": "tail4",
                                                    "pivot": [0, 18, 41.5],
                                                    "rotation": [-3, 0, 0],
                                                    "cubes": ["tail4_box"]
                                                }
                                            ]
                                        }
                                    ]
                                }
                            ]
                        }
                    ]
                },
                {
                    "name": "leftThigh",
                    "pivot": [-6.25, 17, 3],
                    "rotation": [-18, 0, 0],
                    "cubes": ["left_thigh"],
                    "groups": [
                        {
                            "name": "leftLeg",
                            "pivot": [-6.25, 11, 5],
                            "rotation": [16, 0, 0],
                            "cubes": ["left_shin"],
                            "groups": [
                                {
                                    "name": "leftFoot",
                                    "pivot": [-6.25, 2.5, 4],
                                    "rotation": [2, 0, 0],
                                    "cubes": ["left_foot", "left_claws_hind"]
                                }
                            ]
                        }
                    ]
                },
                {
                    "name": "rightThigh",
                    "pivot": [6.25, 17, 3],
                    "rotation": [-18, 0, 0],
                    "cubes": ["right_thigh"],
                    "groups": [
                        {
                            "name": "rightLeg",
                            "pivot": [6.25, 11, 5],
                            "rotation": [16, 0, 0],
                            "cubes": ["right_shin"],
                            "groups": [
                                {
                                    "name": "rightFoot",
                                    "pivot": [6.25, 2.5, 4],
                                    "rotation": [2, 0, 0],
                                    "cubes": ["right_foot", "right_claws_hind"]
                                }
                            ]
                        }
                    ]
                }
            ]
        }
    ]
    
    animations = [
        {
            "name": "animation.tyrannosaurus.idle",
            "loop": "loop",
            "length": 2.6,
            "animators": {
                "upperBody": {
                    "rotation": {
                        "0.0": [0, 0, 0],
                        "1.3": [2, 0, 0],
                        "2.6": [0, 0, 0]
                    }
                },
                "neck": {
                    "rotation": {
                        "0.0": [0, 0, 0],
                        "1.3": [-3, 2, 0],
                        "2.6": [0, 0, 0]
                    }
                },
                "head": {
                    "rotation": {
                        "0.0": [0, 0, 0],
                        "1.3": [2, -2, 0],
                        "2.6": [0, 0, 0]
                    }
                },
                "lowerJaw": {
                    "rotation": {
                        "0.0": [0, 0, 0],
                        "1.3": [4, 0, 0],
                        "2.6": [0, 0, 0]
                    }
                },
                "tail1": {
                    "rotation": {
                        "0.0": [0, 0, 0],
                        "1.3": [0, 5, 0],
                        "2.6": [0, 0, 0]
                    }
                },
                "tail2": {
                    "rotation": {
                        "0.0": [0, 0, 0],
                        "1.3": [0, 7, 0],
                        "2.6": [0, 0, 0]
                    }
                }
            }
        },
        {
            "name": "animation.tyrannosaurus.walk",
            "loop": "loop",
            "length": 1.6,
            "animators": {
                "leftThigh": {
                    "rotation": {
                        "0.0": [-24, 0, 0],
                        "0.8": [24, 0, 0],
                        "1.6": [-24, 0, 0]
                    }
                },
                "rightThigh": {
                    "rotation": {
                        "0.0": [24, 0, 0],
                        "0.8": [-24, 0, 0],
                        "1.6": [24, 0, 0]
                    }
                },
                "lowerBody": {
                    "rotation": {
                        "0.0": [0, -3, -1],
                        "0.8": [0, 3, 1],
                        "1.6": [0, -3, -1]
                    }
                },
                "tail1": {
                    "rotation": {
                        "0.0": [0, 8, 0],
                        "0.8": [0, -8, 0],
                        "1.6": [0, 8, 0]
                    }
                }
            }
        },
        {
            "name": "animation.tyrannosaurus.attack",
            "loop": "hold_on_last_frame",
            "length": 1.1,
            "animators": {
                "neck": {
                    "rotation": {
                        "0.0": [0, 0, 0],
                        "0.3": [-18, 0, 0],
                        "0.6": [22, 0, 0],
                        "1.1": [0, 0, 0]
                    }
                },
                "lowerJaw": {
                    "rotation": {
                        "0.0": [0, 0, 0],
                        "0.4": [38, 0, 0],
                        "0.7": [0, 0, 0],
                        "1.1": [0, 0, 0]
                    }
                }
            }
        }
    ]
    
    tex_img, tex_b64 = create_texture("t_rex")
    tex_path = os.path.join(OUTPUT_DIR, "t_rex_texture.png")
    tex_img.save(tex_path)
    
    bbmodel, geo_json, anim_json = package_model("t_rex", cubes, group_tree, animations, tex_b64)
    
    with open(os.path.join(OUTPUT_DIR, "t_rex.bbmodel"), "w", encoding="utf-8") as f:
        json.dump(bbmodel, f, indent=2)
    with open(os.path.join(OUTPUT_DIR, "t_rex.geo.json"), "w", encoding="utf-8") as f:
        json.dump(geo_json, f, indent=2)
    with open(os.path.join(OUTPUT_DIR, "t_rex.animation.json"), "w", encoding="utf-8") as f:
        json.dump(anim_json, f, indent=2)
        
    print(f"Redesigned T-Rex: {len(cubes)} cubes, {len(animations)} animations.")

# ==============================================================================
# REDESIGN 2: VELOCIRAPTOR (ORIGINAL MODEL)
# ==============================================================================
def redesign_velociraptor():
    cubes = []
    
    # Body
    cubes.append(make_cube("lowerBody_box", [-2.5, 9.5, 0], [5, 6, 8], [0, 12.5, 4], [0, 0, 0], [0, 0]))
    cubes.append(make_cube("upperBody_box", [-3, 9, -7], [6, 7, 8], [0, 12.5, -3], [0, 0, 0], [27, 0]))
    
    # Neck & Head
    cubes.append(make_cube("neck_box", [-2, 11, -14], [4, 5, 8], [0, 13.5, -10], [0, 0, 0], [0, 15]))
    cubes.append(make_cube("head_box", [-2, 12.5, -20], [4, 4.5, 7], [0, 14.75, -16.5], [0, 0, 0], [25, 15]))
    cubes.append(make_cube("snout_upper", [-1.5, 13, -26], [3, 3.5, 6], [0, 14.75, -23], [0, 0, 0], [48, 15]))
    cubes.append(make_cube("head_crest", [-0.8, 15.5, -19], [1.6, 3, 5], [0, 17, -16.5], [-18, 0, 0], [0, 29]))
    
    # Lower Jaw
    cubes.append(make_cube("lowerJaw_box", [-1.2, 11.8, -25], [2.4, 1.8, 6], [0, 12.7, -22], [0, 0, 0], [15, 29]))
    
    # Feathered Wings (Left & Right)
    cubes.append(make_cube("left_upper_arm", [-3.8, 9, -6], [1.5, 3.5, 2], [-3.05, 10.75, -5], [0, 0, 0], [33, 29]))
    cubes.append(make_cube("left_lower_arm", [-4.2, 6.5, -6.5], [1.4, 3.5, 1.8], [-3.5, 8.25, -5.6], [0, 0, 0], [41, 29]))
    cubes.append(make_cube("left_hand_claws", [-4.2, 4.8, -7.5], [1.4, 2.2, 1.8], [-3.5, 5.9, -6.6], [0, 0, 0], [48, 29]))
    cubes.append(make_cube("left_wing_feathers", [-4.5, 5, -5], [0.6, 4.5, 6], [-4.2, 7.25, -2], [-15, 10, 0], [90, 0]))
    
    cubes.append(make_cube("right_upper_arm", [2.3, 9, -6], [1.5, 3.5, 2], [3.05, 10.75, -5], [0, 0, 0], [33, 29]))
    cubes.append(make_cube("right_lower_arm", [2.8, 6.5, -6.5], [1.4, 3.5, 1.8], [3.5, 8.25, -5.6], [0, 0, 0], [41, 29]))
    cubes.append(make_cube("right_hand_claws", [2.8, 4.8, -7.5], [1.4, 2.2, 1.8], [3.5, 5.9, -6.6], [0, 0, 0], [48, 29]))
    cubes.append(make_cube("right_wing_feathers", [3.9, 5, -5], [0.6, 4.5, 6], [4.2, 7.25, -2], [-15, -10, 0], [90, 0]))
    
    # Hind Limbs with SICKLE KILLING CLAWS
    cubes.append(make_cube("left_thigh", [-4.5, 6.5, 1], [2.5, 7, 5], [-3.25, 10, 3.5], [0, 0, 0], [56, 0]))
    cubes.append(make_cube("left_shin", [-4, 2.5, 3], [2, 6, 2.5], [-3, 5.5, 4.25], [0, 0, 0], [56, 13]))
    cubes.append(make_cube("left_foot", [-4.2, 0, 0], [2.2, 1.5, 4.5], [-3.1, 0.75, 2.25], [0, 0, 0], [56, 22]))
    cubes.append(make_cube("left_toes_walk", [-4.2, 0, -2.5], [1.5, 1.2, 2.5], [-3.45, 0.6, -1.25], [0, 0, 0], [56, 29]))
    # Sickle Claw (Retracted, raised upward!)
    cubes.append(make_cube("left_sickle_claw", [-2.6, 1.2, -1.5], [0.8, 2.8, 2.2], [-2.2, 2.6, -0.4], [-40, 0, 0], [112, 0]))
    
    cubes.append(make_cube("right_thigh", [2, 6.5, 1], [2.5, 7, 5], [3.25, 10, 3.5], [0, 0, 0], [56, 0]))
    cubes.append(make_cube("right_shin", [2, 2.5, 3], [2, 6, 2.5], [3, 5.5, 4.25], [0, 0, 0], [56, 13]))
    cubes.append(make_cube("right_foot", [2, 0, 0], [2.2, 1.5, 4.5], [3.1, 0.75, 2.25], [0, 0, 0], [56, 22]))
    cubes.append(make_cube("right_toes_walk", [2.7, 0, -2.5], [1.5, 1.2, 2.5], [3.45, 0.6, -1.25], [0, 0, 0], [56, 29]))
    # Sickle Claw (Right)
    cubes.append(make_cube("right_sickle_claw", [1.8, 1.2, -1.5], [0.8, 2.8, 2.2], [2.2, 2.6, -0.4], [-40, 0, 0], [112, 0]))
    
    # 3-segment Tail with Feather Plumage Fan
    cubes.append(make_cube("tail1_box", [-1.8, 10.5, 7.5], [3.6, 4.5, 7], [0, 12.75, 11], [0, 0, 0], [0, 39]))
    cubes.append(make_cube("tail2_box", [-1.3, 11, 14], [2.6, 3.5, 9], [0, 12.75, 18.5], [0, 0, 0], [22, 39]))
    cubes.append(make_cube("tail3_box", [-0.9, 11.5, 22.5], [1.8, 2.5, 11], [0, 12.75, 28], [0, 0, 0], [46, 39]))
    cubes.append(make_cube("tail_fan_L", [-3.5, 12.2, 25], [2.6, 0.6, 10], [-2.2, 12.5, 30], [0, -10, 0], [70, 0]))
    cubes.append(make_cube("tail_fan_R", [0.9, 12.2, 25], [2.6, 0.6, 10], [2.2, 12.5, 30], [0, 10, 0], [70, 0]))

    # Hierarchical Bone Tree
    group_tree = [
        {
            "name": "root",
            "pivot": [0, 0, 0],
            "groups": [
                {
                    "name": "lowerBody",
                    "pivot": [0, 12, 3],
                    "rotation": [0, 0, 0],
                    "cubes": ["lowerBody_box"],
                    "groups": [
                        {
                            "name": "upperBody",
                            "pivot": [0, 12, -2],
                            "rotation": [5, 0, 0],
                            "cubes": ["upperBody_box"],
                            "groups": [
                                {
                                    "name": "neck",
                                    "pivot": [0, 13, -7],
                                    "rotation": [-20, 0, 0],
                                    "cubes": ["neck_box"],
                                    "groups": [
                                        {
                                            "name": "head",
                                            "pivot": [0, 14, -14],
                                            "rotation": [16, 0, 0],
                                            "cubes": ["head_box", "snout_upper", "head_crest"],
                                            "groups": [
                                                {
                                                    "name": "lowerJaw",
                                                    "pivot": [0, 12.5, -16],
                                                    "cubes": ["lowerJaw_box"]
                                                }
                                            ]
                                        }
                                    ]
                                },
                                {
                                    "name": "leftUpperArm",
                                    "pivot": [-3, 11, -5],
                                    "rotation": [24, -10, 0],
                                    "cubes": ["left_upper_arm"],
                                    "groups": [
                                        {
                                            "name": "leftLowerArm",
                                            "pivot": [-3.5, 8.5, -5.5],
                                            "rotation": [-38, 12, 0],
                                            "cubes": ["left_lower_arm", "left_hand_claws", "left_wing_feathers"]
                                        }
                                    ]
                                },
                                {
                                    "name": "rightUpperArm",
                                    "pivot": [3, 11, -5],
                                    "rotation": [24, 10, 0],
                                    "cubes": ["right_upper_arm"],
                                    "groups": [
                                        {
                                            "name": "rightLowerArm",
                                            "pivot": [3.5, 8.5, -5.5],
                                            "rotation": [-38, -12, 0],
                                            "cubes": ["right_lower_arm", "right_hand_claws", "right_wing_feathers"]
                                        }
                                    ]
                                }
                            ]
                        },
                        {
                            "name": "tail1",
                            "pivot": [0, 13, 7.5],
                            "rotation": [-4, 0, 0],
                            "cubes": ["tail1_box"],
                            "groups": [
                                {
                                    "name": "tail2",
                                    "pivot": [0, 13, 14],
                                    "rotation": [2, 0, 0],
                                    "cubes": ["tail2_box"],
                                    "groups": [
                                        {
                                            "name": "tail3",
                                            "pivot": [0, 13, 22.5],
                                            "rotation": [3, 0, 0],
                                            "cubes": ["tail3_box", "tail_fan_L", "tail_fan_R"]
                                        }
                                    ]
                                }
                            ]
                        }
                    ]
                },
                {
                    "name": "leftThigh",
                    "pivot": [-3.25, 11, 3],
                    "rotation": [-12, 0, 0],
                    "cubes": ["left_thigh"],
                    "groups": [
                        {
                            "name": "leftLeg",
                            "pivot": [-3, 6.5, 4],
                            "rotation": [24, 0, 0],
                            "cubes": ["left_shin"],
                            "groups": [
                                {
                                    "name": "leftFoot",
                                    "pivot": [-3.1, 1.5, 3],
                                    "rotation": [-12, 0, 0],
                                    "cubes": ["left_foot", "left_toes_walk", "left_sickle_claw"]
                                }
                            ]
                        }
                    ]
                },
                {
                    "name": "rightThigh",
                    "pivot": [3.25, 11, 3],
                    "rotation": [-12, 0, 0],
                    "cubes": ["right_thigh"],
                    "groups": [
                        {
                            "name": "rightLeg",
                            "pivot": [3, 6.5, 4],
                            "rotation": [24, 0, 0],
                            "cubes": ["right_shin"],
                            "groups": [
                                {
                                    "name": "rightFoot",
                                    "pivot": [3.1, 1.5, 3],
                                    "rotation": [-12, 0, 0],
                                    "cubes": ["right_foot", "right_toes_walk", "right_sickle_claw"]
                                }
                            ]
                        }
                    ]
                }
            ]
        }
    ]
    
    animations = [
        {
            "name": "animation.velociraptor.idle",
            "loop": "loop",
            "length": 2.0,
            "animators": {
                "neck": {
                    "rotation": {
                        "0.0": [0, 0, 0],
                        "0.7": [-4, 6, 0],
                        "1.4": [3, -5, 0],
                        "2.0": [0, 0, 0]
                    }
                },
                "tail1": {
                    "rotation": {
                        "0.0": [0, 0, 0],
                        "1.0": [0, -6, 0],
                        "2.0": [0, 0, 0]
                    }
                },
                "tail2": {
                    "rotation": {
                        "0.0": [0, 0, 0],
                        "1.0": [0, -8, 0],
                        "2.0": [0, 0, 0]
                    }
                }
            }
        },
        {
            "name": "animation.velociraptor.run",
            "loop": "loop",
            "length": 0.7,
            "animators": {
                "leftThigh": {
                    "rotation": {
                        "0.0": [-38, 0, 0],
                        "0.35": [38, 0, 0],
                        "0.7": [-38, 0, 0]
                    }
                },
                "rightThigh": {
                    "rotation": {
                        "0.0": [38, 0, 0],
                        "0.35": [-38, 0, 0],
                        "0.7": [38, 0, 0]
                    }
                },
                "lowerBody": {
                    "rotation": {
                        "0.0": [12, 0, 0],
                        "0.35": [8, 0, 0],
                        "0.7": [12, 0, 0]
                    }
                },
                "tail1": {
                    "rotation": {
                        "0.0": [0, 10, 0],
                        "0.35": [0, -10, 0],
                        "0.7": [0, 10, 0]
                    }
                }
            }
        },
        {
            "name": "animation.velociraptor.pounce",
            "loop": "hold_on_last_frame",
            "length": 1.0,
            "animators": {
                "root": {
                    "position": {
                        "0.0": [0, 0, 0],
                        "0.4": [0, 10, -7],
                        "0.8": [0, 2, -12],
                        "1.0": [0, 0, -12]
                    }
                },
                "leftThigh": {
                    "rotation": {
                        "0.0": [0, 0, 0],
                        "0.4": [-55, 0, 0],
                        "0.8": [10, 0, 0],
                        "1.0": [0, 0, 0]
                    }
                },
                "rightThigh": {
                    "rotation": {
                        "0.0": [0, 0, 0],
                        "0.4": [-55, 0, 0],
                        "0.8": [10, 0, 0],
                        "1.0": [0, 0, 0]
                    }
                },
                "lowerJaw": {
                    "rotation": {
                        "0.0": [0, 0, 0],
                        "0.4": [28, 0, 0],
                        "0.8": [0, 0, 0],
                        "1.0": [0, 0, 0]
                    }
                }
            }
        }
    ]
    
    tex_img, tex_b64 = create_texture("velociraptor")
    tex_path = os.path.join(OUTPUT_DIR, "velociraptor_texture.png")
    tex_img.save(tex_path)
    
    bbmodel, geo_json, anim_json = package_model("velociraptor", cubes, group_tree, animations, tex_b64)
    
    with open(os.path.join(OUTPUT_DIR, "velociraptor.bbmodel"), "w", encoding="utf-8") as f:
        json.dump(bbmodel, f, indent=2)
    with open(os.path.join(OUTPUT_DIR, "velociraptor.geo.json"), "w", encoding="utf-8") as f:
        json.dump(geo_json, f, indent=2)
    with open(os.path.join(OUTPUT_DIR, "velociraptor.animation.json"), "w", encoding="utf-8") as f:
        json.dump(anim_json, f, indent=2)
        
    print(f"Redesigned Velociraptor: {len(cubes)} cubes, {len(animations)} animations.")

# ==============================================================================
# REDESIGN 3: TRICERATOPS (ORIGINAL MODEL)
# ==============================================================================
def redesign_triceratops():
    cubes = []
    
    # Body
    cubes.append(make_cube("lowerBody_box", [-5.5, 8.5, -2], [11, 10, 11], [0, 13.5, 3.5], [0, 0, 0], [0, 0]))
    cubes.append(make_cube("upperBody_box", [-6, 9, -12], [12, 11, 11], [0, 14.5, -6.5], [0, 0, 0], [45, 0]))
    cubes.append(make_cube("shoulder_hump", [-4.5, 20, -10], [9, 2.5, 7], [0, 21.25, -6.5], [0, 0, 0], [0, 22]))
    
    # Neck & Head Base
    cubes.append(make_cube("neck_box", [-3.5, 10, -18], [7, 8, 7], [0, 14, -14.5], [0, 0, 0], [33, 22]))
    cubes.append(make_cube("head_box", [-4, 11, -25], [8, 8, 8], [0, 15, -21], [0, 0, 0], [62, 22]))
    cubes.append(make_cube("snout_box", [-3, 10, -32], [6, 7, 8], [0, 13.5, -28], [0, 0, 0], [0, 38]))
    cubes.append(make_cube("beak_upper", [-2, 8.5, -36], [4, 6, 5], [0, 11.5, -33.5], [0, 0, 0], [29, 38]))
    cubes.append(make_cube("beak_bottom", [-1.6, 8.5, -34.5], [3.2, 3, 5], [0, 10, -32], [0, 0, 0], [48, 38]))
    cubes.append(make_cube("lowerJaw_box", [-2.5, 8.5, -29], [5, 3.5, 6], [0, 10.25, -26], [0, 0, 0], [65, 38]))
    
    # Nasal Horn
    cubes.append(make_cube("noseHorn_box", [-1, 16.5, -32.5], [2, 4.5, 2.5], [0, 18.75, -31.25], [-15, 0, 0], [108, 0]))
    
    # Flaring Frill Shield (Central frill + Angled left/right wings)
    cubes.append(make_cube("frill_center", [-5, 17, -21], [10, 13, 1.8], [0, 23.5, -20.1], [0, 0, 0], [0, 54]))
    cubes.append(make_cube("frill_left_wing", [-11.5, 19, -20.5], [7, 11, 1.6], [-8, 24.5, -19.7], [0, 0, 0], [24, 54]))
    cubes.append(make_cube("frill_right_wing", [4.5, 19, -20.5], [7, 11, 1.6], [8, 24.5, -19.7], [0, 0, 0], [24, 54]))
    
    # 2-segment Curved Brow Horns
    # Left Horn
    cubes.append(make_cube("left_horn_base", [-4.2, 18.5, -24.5], [2.2, 2.8, 5.5], [-3.1, 19.9, -21.75], [0, 0, 0], [108, 8]))
    cubes.append(make_cube("left_horn_tip", [-3.9, 19.8, -31], [1.6, 2.2, 7.5], [-3.1, 20.9, -27.25], [0, 0, 0], [108, 17]))
    # Right Horn
    cubes.append(make_cube("right_horn_base", [2, 18.5, -24.5], [2.2, 2.8, 5.5], [3.1, 19.9, -21.75], [0, 0, 0], [108, 8]))
    cubes.append(make_cube("right_horn_tip", [2.3, 19.8, -31], [1.6, 2.2, 7.5], [3.1, 20.9, -27.25], [0, 0, 0], [108, 17]))
    
    # Forelegs (Stout front pillars)
    cubes.append(make_cube("front_L_upper", [-7.5, 4.5, -10], [3.5, 7, 4], [-5.75, 8, -8], [0, 0, 0], [42, 54]))
    cubes.append(make_cube("front_L_lower", [-7.2, 0, -9.5], [3, 5, 3.5], [-5.7, 2.5, -7.75], [0, 0, 0], [58, 54]))
    
    cubes.append(make_cube("front_R_upper", [4, 4.5, -10], [3.5, 7, 4], [5.75, 8, -8], [0, 0, 0], [42, 54]))
    cubes.append(make_cube("front_R_lower", [4.2, 0, -9.5], [3, 5, 3.5], [5.7, 2.5, -7.75], [0, 0, 0], [58, 54]))
    
    # Hindlegs (Muscular rear pillars)
    cubes.append(make_cube("back_L_thigh", [-8, 5.5, 1], [4, 8, 5.5], [-6, 9.5, 3.75], [0, 0, 0], [72, 54]))
    cubes.append(make_cube("back_L_foot", [-7.8, 0, 1.5], [3.5, 6, 4.5], [-6.05, 3, 3.75], [0, 0, 0], [92, 54]))
    
    cubes.append(make_cube("back_R_thigh", [4, 5.5, 1], [4, 8, 5.5], [6, 9.5, 3.75], [0, 0, 0], [72, 54]))
    cubes.append(make_cube("back_R_foot", [4.3, 0, 1.5], [3.5, 6, 4.5], [6.05, 3, 3.75], [0, 0, 0], [92, 54]))
    
    # 3-segment Tail
    cubes.append(make_cube("tail1_box", [-3.5, 12, 8.5], [7, 6.5, 7], [0, 15.25, 12], [0, 0, 0], [0, 70]))
    cubes.append(make_cube("tail2_box", [-2.5, 10.5, 15], [5, 5, 7.5], [0, 13, 18.75], [0, 0, 0], [29, 70]))
    cubes.append(make_cube("tail3_box", [-1.5, 9, 22], [3, 3.5, 8], [0, 10.75, 26], [0, 0, 0], [55, 70]))

    # Hierarchical Bone Tree
    group_tree = [
        {
            "name": "root",
            "pivot": [0, 0, 0],
            "groups": [
                {
                    "name": "lowerBody",
                    "pivot": [0, 13.5, 3.5],
                    "rotation": [0, 0, 0],
                    "cubes": ["lowerBody_box"],
                    "groups": [
                        {
                            "name": "upperBody",
                            "pivot": [0, 14.5, -6.5],
                            "rotation": [0, 0, 0],
                            "cubes": ["upperBody_box", "shoulder_hump"],
                            "groups": [
                                {
                                    "name": "neck",
                                    "pivot": [0, 14, -14.5],
                                    "rotation": [-12, 0, 0],
                                    "cubes": ["neck_box"],
                                    "groups": [
                                        {
                                            "name": "head",
                                            "pivot": [0, 15, -21],
                                            "rotation": [16, 0, 0],
                                            "cubes": ["head_box", "snout_box", "beak_upper", "beak_bottom", "lowerJaw_box"],
                                            "groups": [
                                                {
                                                    "name": "frill",
                                                    "pivot": [0, 17, -21],
                                                    "rotation": [-46, 0, 0],
                                                    "cubes": ["frill_center"],
                                                    "groups": [
                                                        {
                                                            "name": "frillL",
                                                            "pivot": [-5, 20, -21],
                                                            "rotation": [-1, -16, 18],
                                                            "cubes": ["frill_left_wing"]
                                                        },
                                                        {
                                                            "name": "frillR",
                                                            "pivot": [5, 20, -21],
                                                            "rotation": [-1, 16, -18],
                                                            "cubes": ["frill_right_wing"]
                                                        }
                                                    ]
                                                },
                                                {
                                                    "name": "noseHorn",
                                                    "pivot": [0, 16.5, -31],
                                                    "rotation": [-45, 0, 0],
                                                    "cubes": ["noseHorn_box"]
                                                },
                                                {
                                                    "name": "leftHorn1",
                                                    "pivot": [-3.1, 19.9, -21.75],
                                                    "rotation": [-42, -5, -10],
                                                    "cubes": ["left_horn_base"],
                                                    "groups": [
                                                        {
                                                            "name": "leftHorn2",
                                                            "pivot": [-3.1, 20.9, -27.25],
                                                            "rotation": [16, 0, 0],
                                                            "cubes": ["left_horn_tip"]
                                                        }
                                                    ]
                                                },
                                                {
                                                    "name": "rightHorn1",
                                                    "pivot": [3.1, 19.9, -21.75],
                                                    "rotation": [-42, 5, 10],
                                                    "cubes": ["right_horn_base"],
                                                    "groups": [
                                                        {
                                                            "name": "rightHorn2",
                                                            "pivot": [3.1, 20.9, -27.25],
                                                            "rotation": [16, 0, 0],
                                                            "cubes": ["right_horn_tip"]
                                                        }
                                                    ]
                                                }
                                            ]
                                        }
                                    ]
                                },
                                {
                                    "name": "frontLeftLeg",
                                    "pivot": [-5.75, 8, -8],
                                    "rotation": [-5, 0, 0],
                                    "cubes": ["front_L_upper"],
                                    "groups": [
                                        {
                                            "name": "frontLeftFoot",
                                            "pivot": [-5.7, 2.5, -7.75],
                                            "rotation": [5, 0, 0],
                                            "cubes": ["front_L_lower"]
                                        }
                                    ]
                                },
                                {
                                    "name": "frontRightLeg",
                                    "pivot": [5.75, 8, -8],
                                    "rotation": [-5, 0, 0],
                                    "cubes": ["front_R_upper"],
                                    "groups": [
                                        {
                                            "name": "frontRightFoot",
                                            "pivot": [5.7, 2.5, -7.75],
                                            "rotation": [5, 0, 0],
                                            "cubes": ["front_R_lower"]
                                        }
                                    ]
                                }
                            ]
                        },
                        {
                            "name": "tail1",
                            "pivot": [0, 15, 8.5],
                            "rotation": [-18, 0, 0],
                            "cubes": ["tail1_box"],
                            "groups": [
                                {
                                    "name": "tail2",
                                    "pivot": [0, 13, 15],
                                    "rotation": [-8, 0, 0],
                                    "cubes": ["tail2_box"],
                                    "groups": [
                                        {
                                            "name": "tail3",
                                            "pivot": [0, 11, 22],
                                            "rotation": [10, 0, 0],
                                            "cubes": ["tail3_box"]
                                        }
                                    ]
                                }
                            ]
                        }
                    ]
                },
                {
                    "name": "backLeftLeg",
                    "pivot": [-6, 9.5, 3.75],
                    "rotation": [5, 0, 0],
                    "cubes": ["back_L_thigh"],
                    "groups": [
                        {
                            "name": "backLeftFoot",
                            "pivot": [-6.05, 3, 3.75],
                            "rotation": [-5, 0, 0],
                            "cubes": ["back_L_foot"]
                        }
                    ]
                },
                {
                    "name": "backRightLeg",
                    "pivot": [6, 9.5, 3.75],
                    "rotation": [5, 0, 0],
                    "cubes": ["back_R_thigh"],
                    "groups": [
                        {
                            "name": "backRightFoot",
                            "pivot": [6.05, 3, 3.75],
                            "rotation": [-5, 0, 0],
                            "cubes": ["back_R_foot"]
                        }
                    ]
                }
            ]
        }
    ]
    
    animations = [
        {
            "name": "animation.triceratops.idle",
            "loop": "loop",
            "length": 2.4,
            "animators": {
                "head": {
                    "rotation": {
                        "0.0": [0, 0, 0],
                        "1.2": [3, 2, -1],
                        "2.4": [0, 0, 0]
                    }
                },
                "tail1": {
                    "rotation": {
                        "0.0": [0, 0, 0],
                        "1.2": [0, 5, 0],
                        "2.4": [0, 0, 0]
                    }
                },
                "tail2": {
                    "rotation": {
                        "0.0": [0, 0, 0],
                        "1.2": [0, 7, 0],
                        "2.4": [0, 0, 0]
                    }
                }
            }
        },
        {
            "name": "animation.triceratops.walk",
            "loop": "loop",
            "length": 1.4,
            "animators": {
                "frontLeftLeg": {
                    "rotation": {
                        "0.0": [-18, 0, 0],
                        "0.7": [18, 0, 0],
                        "1.4": [-18, 0, 0]
                    }
                },
                "frontRightLeg": {
                    "rotation": {
                        "0.0": [18, 0, 0],
                        "0.7": [-18, 0, 0],
                        "1.4": [18, 0, 0]
                    }
                },
                "backLeftLeg": {
                    "rotation": {
                        "0.0": [18, 0, 0],
                        "0.7": [-18, 0, 0],
                        "1.4": [18, 0, 0]
                    }
                },
                "backRightLeg": {
                    "rotation": {
                        "0.0": [-18, 0, 0],
                        "0.7": [18, 0, 0],
                        "1.4": [-18, 0, 0]
                    }
                },
                "head": {
                    "rotation": {
                        "0.0": [0, 0, 0],
                        "0.7": [-2, 0, 0],
                        "1.4": [0, 0, 0]
                    }
                }
            }
        },
        {
            "name": "animation.triceratops.charge",
            "loop": "hold_on_last_frame",
            "length": 1.0,
            "animators": {
                "head": {
                    "rotation": {
                        "0.0": [0, 0, 0],
                        "0.3": [22, 0, 0],
                        "0.6": [26, 0, 0],
                        "1.0": [4, 0, 0]
                    }
                },
                "frontLeftLeg": {
                    "rotation": {
                        "0.0": [0, 0, 0],
                        "0.3": [-30, 0, 0],
                        "0.6": [30, 0, 0],
                        "1.0": [0, 0, 0]
                    }
                }
            }
        }
    ]
    
    tex_img, tex_b64 = create_texture("triceratops")
    tex_path = os.path.join(OUTPUT_DIR, "triceratops_texture.png")
    tex_img.save(tex_path)
    
    bbmodel, geo_json, anim_json = package_model("triceratops", cubes, group_tree, animations, tex_b64)
    
    with open(os.path.join(OUTPUT_DIR, "triceratops.bbmodel"), "w", encoding="utf-8") as f:
        json.dump(bbmodel, f, indent=2)
    with open(os.path.join(OUTPUT_DIR, "triceratops.geo.json"), "w", encoding="utf-8") as f:
        json.dump(geo_json, f, indent=2)
    with open(os.path.join(OUTPUT_DIR, "triceratops.animation.json"), "w", encoding="utf-8") as f:
        json.dump(anim_json, f, indent=2)
        
    print(f"Redesigned Triceratops: {len(cubes)} cubes, {len(animations)} animations.")

if __name__ == "__main__":
    print("Executing complete redesign based on reference principles...")
    redesign_trex()
    redesign_velociraptor()
    redesign_triceratops()
    print("SUCCESS: All 3 models redesigned into model_test!")
