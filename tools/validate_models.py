"""Validate the shipped species sources. Use --legacy for the old model_test prototypes."""
import argparse
import json
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]


def read_json(path):
    return json.loads(path.read_bytes())


def validate_species(species):
    files = species["sources"]
    geometry = ROOT / files["geometry"]
    model = geometry.with_name(geometry.name.removesuffix(".geo.json") + ".bbmodel")
    if not read_json(model)["elements"]:
        raise ValueError(f"Empty model {model.name}")
    geo = read_json(geometry)["minecraft:geometry"][0]
    desc = geo["description"]
    bones = {bone["name"] for bone in geo["bones"]}
    if not bones or len(bones) != len(geo["bones"]):
        raise ValueError("Empty or duplicate bones")
    referenced = {bone["parent"] for bone in geo["bones"] if bone.get("parent")}
    animations = read_json(ROOT / files["animation"])["animations"]
    for animation in animations.values():
        referenced.update(animation.get("bones", {}))
    if referenced - bones:
        raise ValueError(f"Unknown bones {sorted(referenced - bones)}")
    clips = {name.rsplit(".", 1)[-1] for name in animations}
    if clips != set(species["clips"]):
        raise ValueError(f"Clip mismatch {sorted(clips ^ set(species['clips']))}")
    movement = read_json(ROOT / files["animData"])["animations"]
    if movement.keys() - animations.keys():
        raise ValueError("Movement metadata references a missing animation")
    textures = files["textures"]
    if not textures or textures.keys() != species["assets"]["textures"].keys():
        raise ValueError("Missing texture variants")
    for name in textures.values():
        with Image.open(ROOT / name) as image:
            if image.width * desc["texture_height"] != image.height * desc["texture_width"]:
                raise ValueError(f"Wrong UV aspect ratio {name}")
            image.verify()
    return len(textures)


def validate():
    manifest = read_json(ROOT / "docs/all_127_species_manifest.json")
    if len(manifest) != 127 or len({s["id"] for s in manifest}) != len(manifest):
        raise SystemExit("Expected 127 distinct species in the build manifest")
    errors = []
    textures = 0
    for species in manifest:
        try:
            textures += validate_species(species)
        except (OSError, ValueError, KeyError, IndexError, TypeError, SyntaxError) as error:
            errors.append(f"{species['id']}: {error}")
    if errors:
        raise SystemExit("\n".join(errors))
    print(f"PASS: {len(manifest)} species, geometry, animation, metadata and {textures} textures")


def validate_legacy():
    import glob
    import os
    files = glob.glob('model_test/*.*')
    print(f"Total files in model_test: {len(files)}")

    models = ['t_rex', 'velociraptor', 'triceratops']
    for m in models:
        print(f"\n--- Checking Model: {m} ---")
        bbmodel_path = f"model_test/{m}.bbmodel"
        geo_path = f"model_test/{m}.geo.json"
        anim_path = f"model_test/{m}.animation.json"
        tex_path = f"model_test/{m}_texture.png"

        # Check files exist
        for p in [bbmodel_path, geo_path, anim_path, tex_path]:
            if not os.path.exists(p):
                print(f"MISSING: {p}")
            else:
                print(f"EXISTS: {p} ({os.path.getsize(p)} bytes)")

        # Validate .bbmodel
        with open(bbmodel_path, 'r', encoding='utf-8') as f:
            bb = json.load(f)
            meta = bb.get("meta", {})
            print(f"  BBModel: format={meta.get('model_format')}, box_uv={meta.get('box_uv')}, elements={len(bb.get('elements', []))}, outliner={len(bb.get('outliner', []))}, textures={len(bb.get('textures', []))}, anims={len(bb.get('animations', []))}")

        # Validate .geo.json
        with open(geo_path, 'r', encoding='utf-8') as f:
            geo = json.load(f)
            ver = geo.get("format_version")
            geom_list = geo.get("minecraft:geometry", [])
            geom = geom_list[0] if geom_list else {}
            ident = geom.get("description", {}).get("identifier")
            bones = geom.get("bones", [])
            cubes_count = sum(len(b.get("cubes", [])) for b in bones)
            print(f"  GeoJSON: format_version={ver}, identifier={ident}, bones={len(bones)}, cubes={cubes_count}")

        # Validate .animation.json
        with open(anim_path, 'r', encoding='utf-8') as f:
            anim = json.load(f)
            ver = anim.get("format_version")
            anims = anim.get("animations", {})
            print(f"  AnimationJSON: format_version={ver}, animations={list(anims.keys())}")

    print("\nALL CHECKS COMPLETED!")

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--legacy", action="store_true", help="Inspect the three model_test prototypes")
    if parser.parse_args().legacy:
        validate_legacy()
    else:
        validate()
