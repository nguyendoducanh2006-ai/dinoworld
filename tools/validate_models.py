import os
import glob
import json

def validate():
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

if __name__ == '__main__':
    validate()
