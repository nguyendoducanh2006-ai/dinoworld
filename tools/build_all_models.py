import json
import os
from PIL import Image
from gecko_engine import create_cube, create_texture, package_geckolib_model

OUTPUT_DIR = r"D:\Minecraft_modding\dinasour_mod\model_test"
os.makedirs(OUTPUT_DIR, exist_ok=True)

# ==============================================================================
# 1. TYRANNOSAURUS REX (T-REX)
# ==============================================================================
def build_trex():
    cubes = []
    
    # Body & Torso
    cubes.append(create_cube("chest", [-7, 20, -10], [7, 35, 6], [0, 27, 0], [0, 0, 0], [0, 0]))
    cubes.append(create_cube("belly", [-6, 17, -8], [6, 20, 4], [0, 18.5, -2], [0, 0, 0], [0, 42]))
    cubes.append(create_cube("hips", [-6.5, 21, 6], [6.5, 34, 18], [0, 27.5, 12], [0, 0, 0], [42, 0]))
    cubes.append(create_cube("dorsal_scute_1", [-1, 35, -7], [1, 37, -3], [0, 36, -5], [0, 0, 0], [0, 0]))
    cubes.append(create_cube("dorsal_scute_2", [-1, 35, 0], [1, 37, 4], [0, 36, 2], [0, 0, 0], [0, 4]))
    cubes.append(create_cube("dorsal_scute_3", [-1, 34, 8], [1, 36, 12], [0, 35, 10], [0, 0, 0], [0, 8]))
    
    # Neck & Head
    cubes.append(create_cube("neck", [-5, 25, -18], [5, 34, -9], [0, 29.5, -13.5], [-12, 0, 0], [0, 52]))
    cubes.append(create_cube("skull", [-5.5, 26, -28], [5.5, 35, -18], [0, 30.5, -23], [4, 0, 0], [28, 52]))
    cubes.append(create_cube("brow_ridge_left", [-5.6, 33, -27], [-3.4, 36, -22], [-4.5, 34.5, -24.5], [0, 0, -8], [0, 72]))
    cubes.append(create_cube("brow_ridge_right", [3.4, 33, -27], [5.6, 36, -22], [4.5, 34.5, -24.5], [0, 0, 8], [0, 72]))
    cubes.append(create_cube("snout", [-4, 27, -38], [4, 34, -28], [0, 30.5, -33], [0, 0, 0], [54, 52]))
    cubes.append(create_cube("snout_tip", [-3.5, 28, -42], [3.5, 33, -38], [0, 30.5, -40], [0, 0, 0], [78, 52]))
    cubes.append(create_cube("upper_teeth_left", [-3.9, 25, -38], [-3.3, 27, -29], [-3.6, 26, -33.5], [0, 0, 0], [112, 0]))
    cubes.append(create_cube("upper_teeth_right", [3.3, 25, -38], [3.9, 27, -29], [3.6, 26, -33.5], [0, 0, 0], [112, 0]))
    
    # Lower Jaw
    cubes.append(create_cube("jaw_mandible", [-3.5, 22, -37], [3.5, 26, -20], [0, 24, -28.5], [4, 0, 0], [0, 80]))
    cubes.append(create_cube("lower_teeth_left", [-3.4, 26, -36], [-2.9, 27.5, -28], [-3.15, 26.75, -32], [0, 0, 0], [112, 4]))
    cubes.append(create_cube("lower_teeth_right", [2.9, 26, -36], [3.4, 27.5, -28], [3.15, 26.75, -32], [0, 0, 0], [112, 4]))
    cubes.append(create_cube("throat_dewlap", [-3.8, 22, -20], [3.8, 25, -12], [0, 23.5, -16], [0, 0, 0], [28, 80]))
    
    # Forelimbs (Tiny T-rex arms with 2 claws)
    cubes.append(create_cube("left_upper_arm", [-8.5, 21, -8], [-6.5, 26, -5], [-7.5, 23.5, -6.5], [20, 0, 0], [80, 0]))
    cubes.append(create_cube("left_forearm", [-8.2, 17, -9], [-6.8, 21, -6], [-7.5, 19, -7.5], [-35, 0, 0], [80, 10]))
    cubes.append(create_cube("left_claws", [-8.2, 15, -11], [-6.8, 17, -8], [-7.5, 16, -9.5], [-35, 0, 0], [80, 18]))
    
    cubes.append(create_cube("right_upper_arm", [6.5, 21, -8], [8.5, 26, -5], [7.5, 23.5, -6.5], [20, 0, 0], [80, 0]))
    cubes.append(create_cube("right_forearm", [6.8, 17, -9], [8.2, 21, -6], [7.5, 19, -7.5], [-35, 0, 0], [80, 10]))
    cubes.append(create_cube("right_claws", [6.8, 15, -11], [8.2, 17, -8], [7.5, 16, -9.5], [-35, 0, 0], [80, 18]))
    
    # Massive Hind Legs (Left Leg)
    cubes.append(create_cube("left_thigh", [-13.5, 16, 6], [-6.5, 30, 16], [-10, 23, 11], [0, 0, 0], [78, 18]))
    cubes.append(create_cube("left_shin", [-12, 7, 10], [-8, 18, 15], [-10, 12.5, 12.5], [-20, 0, 0], [92, 0]))
    cubes.append(create_cube("left_ankle", [-11.5, 2, 7], [-8.5, 8, 12], [-10, 5, 9.5], [25, 0, 0], [92, 15]))
    cubes.append(create_cube("left_foot", [-12.5, 0, 1], [-7.5, 3, 11], [-10, 1.5, 6], [0, 0, 0], [54, 80]))
    cubes.append(create_cube("left_toes", [-12.5, 0, -3], [-7.5, 2.2, 1], [-10, 1.1, -1], [0, 0, 0], [78, 80]))
    
    # Massive Hind Legs (Right Leg)
    cubes.append(create_cube("right_thigh", [6.5, 16, 6], [13.5, 30, 16], [10, 23, 11], [0, 0, 0], [78, 18]))
    cubes.append(create_cube("right_shin", [8, 7, 10], [12, 18, 15], [10, 12.5, 12.5], [-20, 0, 0], [92, 0]))
    cubes.append(create_cube("right_ankle", [8.5, 2, 7], [11.5, 8, 12], [10, 5, 9.5], [25, 0, 0], [92, 15]))
    cubes.append(create_cube("right_foot", [7.5, 0, 1], [12.5, 3, 11], [10, 1.5, 6], [0, 0, 0], [54, 80]))
    cubes.append(create_cube("right_toes", [7.5, 0, -3], [12.5, 2.2, 1], [10, 1.1, -1], [0, 0, 0], [78, 80]))
    
    # Counterbalancing Tail (4 segments)
    cubes.append(create_cube("tail1", [-5, 23, 18], [5, 32, 28], [0, 27.5, 23], [-5, 0, 0], [0, 96]))
    cubes.append(create_cube("tail2", [-4, 23, 28], [4, 30, 40], [0, 26.5, 34], [-3, 0, 0], [26, 96]))
    cubes.append(create_cube("tail3", [-3, 23, 40], [3, 28, 52], [0, 25.5, 46], [2, 0, 0], [50, 96]))
    cubes.append(create_cube("tail4", [-2, 23, 52], [2, 26, 64], [0, 24.5, 58], [4, 0, 0], [72, 96]))
    
    # Bone Rig Hierarchy
    group_tree = [
        {
            "name": "root",
            "origin": [0, 0, 0],
            "groups": [
                {
                    "name": "waist",
                    "origin": [0, 24, 6],
                    "cubes": ["hips"],
                    "groups": [
                        {
                            "name": "body",
                            "origin": [0, 24, 0],
                            "cubes": ["chest", "belly", "dorsal_scute_1", "dorsal_scute_2", "dorsal_scute_3"],
                            "groups": [
                                {
                                    "name": "neck",
                                    "origin": [0, 28, -10],
                                    "cubes": ["neck"],
                                    "groups": [
                                        {
                                            "name": "head",
                                            "origin": [0, 29, -18],
                                            "cubes": ["skull", "brow_ridge_left", "brow_ridge_right", "snout", "snout_tip", "upper_teeth_left", "upper_teeth_right"],
                                            "groups": [
                                                {
                                                    "name": "jaw",
                                                    "origin": [0, 24, -20],
                                                    "cubes": ["jaw_mandible", "lower_teeth_left", "lower_teeth_right", "throat_dewlap"]
                                                }
                                            ]
                                        }
                                    ]
                                },
                                {
                                    "name": "left_arm",
                                    "origin": [-7.5, 23.5, -6.5],
                                    "cubes": ["left_upper_arm", "left_forearm", "left_claws"]
                                },
                                {
                                    "name": "right_arm",
                                    "origin": [7.5, 23.5, -6.5],
                                    "cubes": ["right_upper_arm", "right_forearm", "right_claws"]
                                }
                            ]
                        },
                        {
                            "name": "tail1",
                            "origin": [0, 27, 18],
                            "cubes": ["tail1"],
                            "groups": [
                                {
                                    "name": "tail2",
                                    "origin": [0, 26, 28],
                                    "cubes": ["tail2"],
                                    "groups": [
                                        {
                                            "name": "tail3",
                                            "origin": [0, 25, 40],
                                            "cubes": ["tail3"],
                                            "groups": [
                                                {
                                                    "name": "tail4",
                                                    "origin": [0, 24, 52],
                                                    "cubes": ["tail4"]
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
                    "name": "left_leg",
                    "origin": [-10, 23, 11],
                    "cubes": ["left_thigh"],
                    "groups": [
                        {
                            "name": "left_shin",
                            "origin": [-10, 16, 12],
                            "cubes": ["left_shin", "left_ankle"],
                            "groups": [
                                {
                                    "name": "left_foot",
                                    "origin": [-10, 2, 8],
                                    "cubes": ["left_foot", "left_toes"]
                                }
                            ]
                        }
                    ]
                },
                {
                    "name": "right_leg",
                    "origin": [10, 23, 11],
                    "cubes": ["right_thigh"],
                    "groups": [
                        {
                            "name": "right_shin",
                            "origin": [10, 16, 12],
                            "cubes": ["right_shin", "right_ankle"],
                            "groups": [
                                {
                                    "name": "right_foot",
                                    "origin": [10, 2, 8],
                                    "cubes": ["right_foot", "right_toes"]
                                }
                            ]
                        }
                    ]
                }
            ]
        }
    ]
    
    # Keyframe animations
    animations = [
        {
            "name": "animation.t_rex.idle",
            "loop": "loop",
            "length": 2.5,
            "animators": {
                "neck": {
                    "rotation": {
                        "0.0": [0, 0, 0],
                        "1.25": [3, 2, 0],
                        "2.5": [0, 0, 0]
                    }
                },
                "head": {
                    "rotation": {
                        "0.0": [0, 0, 0],
                        "1.25": [-2, -3, 0],
                        "2.5": [0, 0, 0]
                    }
                },
                "tail1": {
                    "rotation": {
                        "0.0": [0, 0, 0],
                        "1.25": [0, 4, 0],
                        "2.5": [0, 0, 0]
                    }
                },
                "tail2": {
                    "rotation": {
                        "0.0": [0, 0, 0],
                        "1.25": [0, 6, 0],
                        "2.5": [0, 0, 0]
                    }
                },
                "jaw": {
                    "rotation": {
                        "0.0": [0, 0, 0],
                        "1.25": [6, 0, 0],
                        "2.5": [0, 0, 0]
                    }
                }
            }
        },
        {
            "name": "animation.t_rex.walk",
            "loop": "loop",
            "length": 1.6,
            "animators": {
                "left_leg": {
                    "rotation": {
                        "0.0": [-25, 0, 0],
                        "0.8": [25, 0, 0],
                        "1.6": [-25, 0, 0]
                    }
                },
                "right_leg": {
                    "rotation": {
                        "0.0": [25, 0, 0],
                        "0.8": [-25, 0, 0],
                        "1.6": [25, 0, 0]
                    }
                },
                "body": {
                    "rotation": {
                        "0.0": [0, -3, -2],
                        "0.8": [0, 3, 2],
                        "1.6": [0, -3, -2]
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
            "name": "animation.t_rex.attack",
            "loop": "hold_on_last_frame",
            "length": 1.2,
            "animators": {
                "neck": {
                    "rotation": {
                        "0.0": [0, 0, 0],
                        "0.3": [-20, 0, 0],
                        "0.6": [25, 0, 0],
                        "1.2": [0, 0, 0]
                    }
                },
                "jaw": {
                    "rotation": {
                        "0.0": [0, 0, 0],
                        "0.4": [35, 0, 0],
                        "0.7": [0, 0, 0],
                        "1.2": [0, 0, 0]
                    }
                }
            }
        }
    ]
    
    tex_img, tex_b64 = create_texture("t_rex")
    tex_path = os.path.join(OUTPUT_DIR, "t_rex_texture.png")
    tex_img.save(tex_path)
    
    bbmodel, geo_json, anim_json = package_geckolib_model("t_rex", cubes, group_tree, animations, tex_b64)
    
    with open(os.path.join(OUTPUT_DIR, "t_rex.bbmodel"), "w", encoding="utf-8") as f:
        json.dump(bbmodel, f, indent=2)
    with open(os.path.join(OUTPUT_DIR, "t_rex.geo.json"), "w", encoding="utf-8") as f:
        json.dump(geo_json, f, indent=2)
    with open(os.path.join(OUTPUT_DIR, "t_rex.animation.json"), "w", encoding="utf-8") as f:
        json.dump(anim_json, f, indent=2)
        
    print(f"Generated T-Rex: {len(cubes)} cubes, {len(animations)} animations.")

# ==============================================================================
# 2. VELOCIRAPTOR
# ==============================================================================
def build_velociraptor():
    cubes = []
    
    # Body
    cubes.append(create_cube("chest", [-3.5, 12, -6], [3.5, 19, 4], [0, 15.5, -1], [0, 0, 0], [0, 0]))
    cubes.append(create_cube("abdomen", [-3, 12, 4], [3, 18, 11], [0, 15, 7.5], [0, 0, 0], [22, 0]))
    
    # Neck & Head
    cubes.append(create_cube("neck1", [-2.5, 14, -12], [2.5, 19, -5], [0, 16.5, -8.5], [-22, 0, 0], [0, 23]))
    cubes.append(create_cube("neck2", [-2, 17, -17], [2, 21, -11], [0, 19, -14], [25, 0, 0], [16, 23]))
    cubes.append(create_cube("skull", [-2.5, 18, -25], [2.5, 23, -16], [0, 20.5, -20.5], [4, 0, 0], [28, 23]))
    cubes.append(create_cube("head_crest", [-0.8, 21, -18], [0.8, 25, -14], [0, 23, -16], [-15, 0, 0], [44, 23]))
    cubes.append(create_cube("snout", [-2, 19, -32], [2, 22.5, -25], [0, 20.75, -28.5], [0, 0, 0], [0, 36]))
    cubes.append(create_cube("jaw", [-1.8, 17.2, -31], [1.8, 19.5, -18], [0, 18.35, -24.5], [3, 0, 0], [18, 36]))
    
    # Feathered Wings / Arms (Left)
    cubes.append(create_cube("left_upper_arm", [-5, 13, -4], [-3.5, 17, -1], [-4.25, 15, -2.5], [20, -10, 0], [40, 0]))
    cubes.append(create_cube("left_forearm", [-5.2, 10, -5], [-4, 14, -1], [-4.6, 12, -3], [-35, 15, 0], [40, 8]))
    cubes.append(create_cube("left_hand_claws", [-5.2, 8, -7], [-4, 11, -4], [-4.6, 9.5, -5.5], [-35, 15, 0], [40, 15]))
    cubes.append(create_cube("left_wing_feathers", [-5.3, 8, -4], [-4.8, 14, 3], [-5.05, 11, -0.5], [-20, 10, 0], [90, 0]))
    
    # Feathered Wings / Arms (Right)
    cubes.append(create_cube("right_upper_arm", [3.5, 13, -4], [5, 17, -1], [4.25, 15, -2.5], [20, 10, 0], [40, 0]))
    cubes.append(create_cube("right_forearm", [4, 10, -5], [5.2, 14, -1], [4.6, 12, -3], [-35, -15, 0], [40, 8]))
    cubes.append(create_cube("right_hand_claws", [4, 8, -7], [5.2, 11, -4], [4.6, 9.5, -5.5], [-35, -15, 0], [40, 15]))
    cubes.append(create_cube("right_wing_feathers", [4.8, 8, -4], [5.3, 14, 3], [5.05, 11, -0.5], [-20, -10, 0], [90, 0]))
    
    # Hind Legs with Enlarged Sickle Killing Claw (Left)
    cubes.append(create_cube("left_thigh", [-6.5, 10, 3], [-3.5, 18, 9], [-5, 14, 6], [0, 0, 0], [54, 0]))
    cubes.append(create_cube("left_shin", [-6, 4, 5], [-4, 12, 8], [-5, 8, 6.5], [-30, 0, 0], [54, 15]))
    cubes.append(create_cube("left_ankle", [-5.8, 1, 3], [-4.2, 6, 6], [-5, 3.5, 4.5], [35, 0, 0], [54, 25]))
    cubes.append(create_cube("left_foot", [-6.2, 0, 0], [-3.8, 1.5, 5], [-5, 0.75, 2.5], [0, 0, 0], [38, 36]))
    cubes.append(create_cube("left_toes", [-6.2, 0, -3], [-3.8, 1.2, 0], [-5, 0.6, -1.5], [0, 0, 0], [50, 36]))
    # SICKLE CLAW: Raised, curved killing talon!
    cubes.append(create_cube("left_sickle_base", [-4.7, 1.2, -1], [-3.7, 2.5, 1], [-4.2, 1.85, 0], [-25, 0, 0], [112, 0]))
    cubes.append(create_cube("left_sickle_claw", [-4.5, 2.2, -2.5], [-3.7, 4.2, -0.5], [-4.1, 3.2, -1.5], [-45, 0, 0], [112, 5]))
    
    # Hind Legs with Sickle Claw (Right)
    cubes.append(create_cube("right_thigh", [3.5, 10, 3], [6.5, 18, 9], [5, 14, 6], [0, 0, 0], [54, 0]))
    cubes.append(create_cube("right_shin", [4, 4, 5], [6, 12, 8], [5, 8, 6.5], [-30, 0, 0], [54, 15]))
    cubes.append(create_cube("right_ankle", [4.2, 1, 3], [5.8, 6, 6], [5, 3.5, 4.5], [35, 0, 0], [54, 25]))
    cubes.append(create_cube("right_foot", [3.8, 0, 0], [6.2, 1.5, 5], [5, 0.75, 2.5], [0, 0, 0], [38, 36]))
    cubes.append(create_cube("right_toes", [3.8, 0, -3], [6.2, 1.2, 0], [5, 0.6, -1.5], [0, 0, 0], [50, 36]))
    # SICKLE CLAW: Right
    cubes.append(create_cube("right_sickle_base", [3.7, 1.2, -1], [4.7, 2.5, 1], [4.2, 1.85, 0], [-25, 0, 0], [112, 0]))
    cubes.append(create_cube("right_sickle_claw", [3.7, 2.2, -2.5], [4.5, 4.2, -0.5], [4.1, 3.2, -1.5], [-45, 0, 0], [112, 5]))
    
    # Long Stiffened Rudder Tail with Feather Fan
    cubes.append(create_cube("tail1", [-2, 14, 11], [2, 18, 20], [0, 16, 15.5], [-5, 0, 0], [0, 48]))
    cubes.append(create_cube("tail2", [-1.5, 14, 20], [1.5, 17, 31], [0, 15.5, 25.5], [2, 0, 0], [14, 48]))
    cubes.append(create_cube("tail3", [-1, 14, 31], [1, 16.5, 43], [0, 15.25, 37], [3, 0, 0], [28, 48]))
    cubes.append(create_cube("tail4", [-0.8, 14.2, 43], [0.8, 16, 53], [0, 15.1, 48], [2, 0, 0], [42, 48]))
    cubes.append(create_cube("tail_fan_horizontal", [-3, 14.8, 45], [3, 15.6, 57], [0, 15.2, 51], [0, 0, 0], [60, 48]))
    cubes.append(create_cube("tail_fan_vertical", [-0.4, 16, 47], [0.4, 18, 55], [0, 17, 51], [0, 0, 0], [74, 48]))

    # Bone Rig Hierarchy
    group_tree = [
        {
            "name": "root",
            "origin": [0, 0, 0],
            "groups": [
                {
                    "name": "waist",
                    "origin": [0, 15, 4],
                    "cubes": ["abdomen"],
                    "groups": [
                        {
                            "name": "body",
                            "origin": [0, 15, 0],
                            "cubes": ["chest"],
                            "groups": [
                                {
                                    "name": "neck1",
                                    "origin": [0, 16, -6],
                                    "cubes": ["neck1"],
                                    "groups": [
                                        {
                                            "name": "neck2",
                                            "origin": [0, 18, -12],
                                            "cubes": ["neck2"],
                                            "groups": [
                                                {
                                                    "name": "head",
                                                    "origin": [0, 20, -17],
                                                    "cubes": ["skull", "snout", "head_crest"],
                                                    "groups": [
                                                        {
                                                            "name": "jaw",
                                                            "origin": [0, 18, -18],
                                                            "cubes": ["jaw"]
                                                        }
                                                    ]
                                                }
                                            ]
                                        }
                                    ]
                                },
                                {
                                    "name": "left_wing",
                                    "origin": [-4, 15, -3],
                                    "cubes": ["left_upper_arm", "left_forearm", "left_hand_claws", "left_wing_feathers"]
                                },
                                {
                                    "name": "right_wing",
                                    "origin": [4, 15, -3],
                                    "cubes": ["right_upper_arm", "right_forearm", "right_hand_claws", "right_wing_feathers"]
                                }
                            ]
                        },
                        {
                            "name": "tail1",
                            "origin": [0, 16, 11],
                            "cubes": ["tail1"],
                            "groups": [
                                {
                                    "name": "tail2",
                                    "origin": [0, 15.5, 20],
                                    "cubes": ["tail2"],
                                    "groups": [
                                        {
                                            "name": "tail3",
                                            "origin": [0, 15, 31],
                                            "cubes": ["tail3"],
                                            "groups": [
                                                {
                                                    "name": "tail4",
                                                    "origin": [0, 15, 43],
                                                    "cubes": ["tail4", "tail_fan_horizontal", "tail_fan_vertical"]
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
                    "name": "left_leg",
                    "origin": [-5, 14, 6],
                    "cubes": ["left_thigh"],
                    "groups": [
                        {
                            "name": "left_shin",
                            "origin": [-5, 10, 6.5],
                            "cubes": ["left_shin", "left_ankle"],
                            "groups": [
                                {
                                    "name": "left_foot",
                                    "origin": [-5, 1, 3],
                                    "cubes": ["left_foot", "left_toes", "left_sickle_base", "left_sickle_claw"]
                                }
                            ]
                        }
                    ]
                },
                {
                    "name": "right_leg",
                    "origin": [5, 14, 6],
                    "cubes": ["right_thigh"],
                    "groups": [
                        {
                            "name": "right_shin",
                            "origin": [5, 10, 6.5],
                            "cubes": ["right_shin", "right_ankle"],
                            "groups": [
                                {
                                    "name": "right_foot",
                                    "origin": [5, 1, 3],
                                    "cubes": ["right_foot", "right_toes", "right_sickle_base", "right_sickle_claw"]
                                }
                            ]
                        }
                    ]
                }
            ]
        }
    ]
    
    # Animations
    animations = [
        {
            "name": "animation.velociraptor.idle",
            "loop": "loop",
            "length": 2.0,
            "animators": {
                "neck2": {
                    "rotation": {
                        "0.0": [0, 0, 0],
                        "0.8": [-5, 10, 0],
                        "1.4": [4, -8, 0],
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
                        "1.0": [0, -10, 0],
                        "2.0": [0, 0, 0]
                    }
                },
                "left_wing": {
                    "rotation": {
                        "0.0": [0, 0, 0],
                        "1.0": [5, 0, 4],
                        "2.0": [0, 0, 0]
                    }
                },
                "right_wing": {
                    "rotation": {
                        "0.0": [0, 0, 0],
                        "1.0": [5, 0, -4],
                        "2.0": [0, 0, 0]
                    }
                }
            }
        },
        {
            "name": "animation.velociraptor.run",
            "loop": "loop",
            "length": 0.8,
            "animators": {
                "left_leg": {
                    "rotation": {
                        "0.0": [-40, 0, 0],
                        "0.4": [40, 0, 0],
                        "0.8": [-40, 0, 0]
                    }
                },
                "right_leg": {
                    "rotation": {
                        "0.0": [40, 0, 0],
                        "0.4": [-40, 0, 0],
                        "0.8": [40, 0, 0]
                    }
                },
                "waist": {
                    "rotation": {
                        "0.0": [15, 0, 0],
                        "0.4": [10, 0, 0],
                        "0.8": [15, 0, 0]
                    }
                },
                "tail1": {
                    "rotation": {
                        "0.0": [0, 10, 0],
                        "0.4": [0, -10, 0],
                        "0.8": [0, 10, 0]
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
                        "0.4": [0, 12, -8],
                        "0.8": [0, 2, -14],
                        "1.0": [0, 0, -14]
                    }
                },
                "left_leg": {
                    "rotation": {
                        "0.0": [0, 0, 0],
                        "0.4": [-60, 0, 0],
                        "0.8": [10, 0, 0],
                        "1.0": [0, 0, 0]
                    }
                },
                "right_leg": {
                    "rotation": {
                        "0.0": [0, 0, 0],
                        "0.4": [-60, 0, 0],
                        "0.8": [10, 0, 0],
                        "1.0": [0, 0, 0]
                    }
                },
                "jaw": {
                    "rotation": {
                        "0.0": [0, 0, 0],
                        "0.4": [30, 0, 0],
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
    
    bbmodel, geo_json, anim_json = package_geckolib_model("velociraptor", cubes, group_tree, animations, tex_b64)
    
    with open(os.path.join(OUTPUT_DIR, "velociraptor.bbmodel"), "w", encoding="utf-8") as f:
        json.dump(bbmodel, f, indent=2)
    with open(os.path.join(OUTPUT_DIR, "velociraptor.geo.json"), "w", encoding="utf-8") as f:
        json.dump(geo_json, f, indent=2)
    with open(os.path.join(OUTPUT_DIR, "velociraptor.animation.json"), "w", encoding="utf-8") as f:
        json.dump(anim_json, f, indent=2)
        
    print(f"Generated Velociraptor: {len(cubes)} cubes, {len(animations)} animations.")

# ==============================================================================
# 3. TRICERATOPS
# ==============================================================================
def build_triceratops():
    cubes = []
    
    # Massive Barrel Body
    cubes.append(create_cube("chest", [-8, 12, -9], [8, 26, 5], [0, 19, -2], [0, 0, 0], [0, 0]))
    cubes.append(create_cube("shoulder_hump", [-6, 26, -7], [6, 29, 2], [0, 27.5, -2.5], [0, 0, 0], [0, 40]))
    cubes.append(create_cube("abdomen", [-7.5, 11, 5], [7.5, 25, 19], [0, 18, 12], [0, 0, 0], [42, 0]))
    cubes.append(create_cube("belly", [-7, 9, -5], [7, 12, 15], [0, 10.5, 5], [0, 0, 0], [42, 40]))
    cubes.append(create_cube("dorsal_ridge", [-1, 25, 2], [1, 27.5, 18], [0, 26.25, 10], [0, 0, 0], [0, 52]))
    
    # Neck & Skull
    cubes.append(create_cube("neck", [-5, 14, -16], [5, 23, -8], [0, 18.5, -12], [0, 0, 0], [20, 52]))
    cubes.append(create_cube("head_base", [-6, 14, -25], [6, 24, -16], [0, 19, -20.5], [8, 0, 0], [46, 52]))
    cubes.append(create_cube("snout", [-4, 13, -33], [4, 21, -25], [0, 17, -29], [0, 0, 0], [70, 52]))
    cubes.append(create_cube("beak_upper", [-3, 11, -38], [3, 18, -33], [0, 14.5, -35.5], [0, 0, 0], [86, 52]))
    cubes.append(create_cube("beak_lower", [-2.5, 11, -36], [2.5, 14, -30], [0, 12.5, -33], [0, 0, 0], [98, 52]))
    cubes.append(create_cube("lower_jaw", [-3.5, 11, -30], [3.5, 15, -19], [0, 13, -24.5], [0, 0, 0], [0, 68]))
    
    # The Nasal Horn
    cubes.append(create_cube("nasal_horn_base", [-1.5, 21, -32], [1.5, 24, -29], [0, 22.5, -30.5], [-12, 0, 0], [108, 0]))
    cubes.append(create_cube("nasal_horn_tip", [-1, 24, -31.5], [1, 27, -29.5], [0, 25.5, -30.5], [-18, 0, 0], [108, 8]))
    
    # Left Brow Horn (Long forward-sweeping horn)
    cubes.append(create_cube("left_horn_base", [-6, 23, -25], [-3.5, 26, -21], [-4.75, 24.5, -23], [-35, -10, 0], [108, 14]))
    cubes.append(create_cube("left_horn_mid", [-5.7, 25, -29], [-3.7, 28, -24], [-4.7, 26.5, -26.5], [-45, -10, 0], [108, 20]))
    cubes.append(create_cube("left_horn_tip", [-5.4, 27, -35], [-4, 29.5, -29], [-4.7, 28.25, -32], [-55, -10, 0], [108, 26]))
    
    # Right Brow Horn
    cubes.append(create_cube("right_horn_base", [3.5, 23, -25], [6, 26, -21], [4.75, 24.5, -23], [-35, 10, 0], [108, 14]))
    cubes.append(create_cube("right_horn_mid", [3.7, 25, -29], [5.7, 28, -24], [4.7, 26.5, -26.5], [-45, 10, 0], [108, 20]))
    cubes.append(create_cube("right_horn_tip", [4, 27, -35], [5.4, 29.5, -29], [4.7, 28.25, -32], [-55, 10, 0], [108, 26]))
    
    # The Majestic Armored Frill (Shield)
    cubes.append(create_cube("frill_lower", [-8, 20, -18], [8, 28, -13], [0, 24, -15.5], [38, 0, 0], [0, 80]))
    cubes.append(create_cube("frill_mid", [-11, 25, -16], [11, 35, -12], [0, 30, -14], [38, 0, 0], [32, 80]))
    cubes.append(create_cube("frill_top", [-10, 34, -14], [10, 41, -11], [0, 37.5, -12.5], [38, 0, 0], [78, 80]))
    
    # Defensive Frill Spikes (Epoccipitals)
    cubes.append(create_cube("frill_spike_left_side", [-13.5, 28, -15], [-11, 32, -13], [-12.25, 30, -14], [38, 0, 0], [108, 32]))
    cubes.append(create_cube("frill_spike_right_side", [11, 28, -15], [13.5, 32, -13], [12.25, 30, -14], [38, 0, 0], [108, 32]))
    cubes.append(create_cube("frill_spike_top_left", [-8, 41, -13], [-5, 44, -11], [-6.5, 42.5, -12], [38, 0, 0], [108, 36]))
    cubes.append(create_cube("frill_spike_top_center", [-2, 41, -13], [2, 44, -11], [0, 42.5, -12], [38, 0, 0], [108, 36]))
    cubes.append(create_cube("frill_spike_top_right", [5, 41, -13], [8, 44, -11], [6.5, 42.5, -12], [38, 0, 0], [108, 36]))
    
    # Front Legs (Pillar-like stout legs)
    cubes.append(create_cube("front_left_leg_upper", [-11.5, 6, -8], [-6.5, 16, -2], [-9, 11, -5], [0, 0, 0], [0, 96]))
    cubes.append(create_cube("front_left_foot", [-11.5, 0, -9], [-6.5, 6, -2], [-9, 3, -5.5], [0, 0, 0], [0, 112]))
    
    cubes.append(create_cube("front_right_leg_upper", [6.5, 6, -8], [11.5, 16, -2], [9, 11, -5], [0, 0, 0], [0, 96]))
    cubes.append(create_cube("front_right_foot", [6.5, 0, -9], [11.5, 6, -2], [9, 3, -5.5], [0, 0, 0], [0, 112]))
    
    # Back Legs
    cubes.append(create_cube("back_left_thigh", [-12.5, 8, 8], [-7, 20, 16], [-9.75, 14, 12], [0, 0, 0], [28, 96]))
    cubes.append(create_cube("back_left_foot", [-12.5, 0, 8], [-7, 8, 15], [-9.75, 4, 11.5], [0, 0, 0], [28, 112]))
    
    cubes.append(create_cube("back_right_thigh", [7, 8, 8], [12.5, 20, 16], [9.75, 14, 12], [0, 0, 0], [28, 96]))
    cubes.append(create_cube("back_right_foot", [7, 0, 8], [12.5, 8, 15], [9.75, 4, 11.5], [0, 0, 0], [28, 112]))
    
    # Stout Tail
    cubes.append(create_cube("tail1", [-4.5, 17, 19], [4.5, 24, 27], [0, 20.5, 23], [-12, 0, 0], [56, 96]))
    cubes.append(create_cube("tail2", [-3, 14, 27], [3, 20, 36], [0, 17, 31.5], [-10, 0, 0], [74, 96]))
    cubes.append(create_cube("tail3", [-2, 11, 36], [2, 16, 45], [0, 13.5, 40.5], [-6, 0, 0], [92, 96]))
    
    # Hierarchy
    group_tree = [
        {
            "name": "root",
            "origin": [0, 0, 0],
            "groups": [
                {
                    "name": "body",
                    "origin": [0, 18, 0],
                    "cubes": ["chest", "shoulder_hump", "abdomen", "belly", "dorsal_ridge"],
                    "groups": [
                        {
                            "name": "neck",
                            "origin": [0, 18, -9],
                            "cubes": ["neck"],
                            "groups": [
                                {
                                    "name": "head",
                                    "origin": [0, 19, -16],
                                    "cubes": [
                                        "head_base", "snout", "beak_upper",
                                        "nasal_horn_base", "nasal_horn_tip",
                                        "left_horn_base", "left_horn_mid", "left_horn_tip",
                                        "right_horn_base", "right_horn_mid", "right_horn_tip"
                                    ],
                                    "groups": [
                                        {
                                            "name": "frill",
                                            "origin": [0, 20, -16],
                                            "cubes": [
                                                "frill_lower", "frill_mid", "frill_top",
                                                "frill_spike_left_side", "frill_spike_right_side",
                                                "frill_spike_top_left", "frill_spike_top_center", "frill_spike_top_right"
                                            ]
                                        },
                                        {
                                            "name": "jaw",
                                            "origin": [0, 13, -20],
                                            "cubes": ["lower_jaw", "beak_lower"]
                                        }
                                    ]
                                }
                            ]
                        },
                        {
                            "name": "tail1",
                            "origin": [0, 20, 19],
                            "cubes": ["tail1"],
                            "groups": [
                                {
                                    "name": "tail2",
                                    "origin": [0, 17, 27],
                                    "cubes": ["tail2"],
                                    "groups": [
                                        {
                                            "name": "tail3",
                                            "origin": [0, 13.5, 36],
                                            "cubes": ["tail3"]
                                        }
                                    ]
                                }
                            ]
                        }
                    ]
                },
                {
                    "name": "front_left_leg",
                    "origin": [-9, 14, -5],
                    "cubes": ["front_left_leg_upper", "front_left_foot"]
                },
                {
                    "name": "front_right_leg",
                    "origin": [9, 14, -5],
                    "cubes": ["front_right_leg_upper", "front_right_foot"]
                },
                {
                    "name": "back_left_leg",
                    "origin": [-9.75, 17, 12],
                    "cubes": ["back_left_thigh", "back_left_foot"]
                },
                {
                    "name": "back_right_leg",
                    "origin": [9.75, 17, 12],
                    "cubes": ["back_right_thigh", "back_right_foot"]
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
                        "1.2": [4, 3, -1],
                        "2.4": [0, 0, 0]
                    }
                },
                "tail1": {
                    "rotation": {
                        "0.0": [0, 0, 0],
                        "1.2": [0, 6, 0],
                        "2.4": [0, 0, 0]
                    }
                },
                "tail2": {
                    "rotation": {
                        "0.0": [0, 0, 0],
                        "1.2": [0, 8, 0],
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
                "front_left_leg": {
                    "rotation": {
                        "0.0": [-20, 0, 0],
                        "0.7": [20, 0, 0],
                        "1.4": [-20, 0, 0]
                    }
                },
                "front_right_leg": {
                    "rotation": {
                        "0.0": [20, 0, 0],
                        "0.7": [-20, 0, 0],
                        "1.4": [20, 0, 0]
                    }
                },
                "back_left_leg": {
                    "rotation": {
                        "0.0": [20, 0, 0],
                        "0.7": [-20, 0, 0],
                        "1.4": [20, 0, 0]
                    }
                },
                "back_right_leg": {
                    "rotation": {
                        "0.0": [-20, 0, 0],
                        "0.7": [20, 0, 0],
                        "1.4": [-20, 0, 0]
                    }
                },
                "head": {
                    "rotation": {
                        "0.0": [0, 0, 0],
                        "0.7": [-3, 0, 0],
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
                        "0.3": [25, 0, 0],
                        "0.6": [30, 0, 0],
                        "1.0": [5, 0, 0]
                    }
                },
                "front_left_leg": {
                    "rotation": {
                        "0.0": [0, 0, 0],
                        "0.3": [-35, 0, 0],
                        "0.6": [35, 0, 0],
                        "1.0": [0, 0, 0]
                    }
                }
            }
        }
    ]
    
    tex_img, tex_b64 = create_texture("triceratops")
    tex_path = os.path.join(OUTPUT_DIR, "triceratops_texture.png")
    tex_img.save(tex_path)
    
    bbmodel, geo_json, anim_json = package_geckolib_model("triceratops", cubes, group_tree, animations, tex_b64)
    
    with open(os.path.join(OUTPUT_DIR, "triceratops.bbmodel"), "w", encoding="utf-8") as f:
        json.dump(bbmodel, f, indent=2)
    with open(os.path.join(OUTPUT_DIR, "triceratops.geo.json"), "w", encoding="utf-8") as f:
        json.dump(geo_json, f, indent=2)
    with open(os.path.join(OUTPUT_DIR, "triceratops.animation.json"), "w", encoding="utf-8") as f:
        json.dump(anim_json, f, indent=2)
        
    print(f"Generated Triceratops: {len(cubes)} cubes, {len(animations)} animations.")

if __name__ == "__main__":
    print("Building all 3 GeckoLib Animated Models...")
    build_trex()
    build_velociraptor()
    build_triceratops()
    print("All models successfully built in:", OUTPUT_DIR)
