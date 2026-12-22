"""Regenerate species items, localized names and server data from the manifest."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'src/generated/resources'
ASSETS = OUT / 'assets/dinoworld'
DATA = OUT / 'data/dinoworld'

def write(path, obj):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, ensure_ascii=False, indent=2) + '\n', encoding='utf8')

def item_model(item, texture):
    write(ASSETS / f'models/item/{item}.json', {'parent':'minecraft:item/generated','textures':{'layer0':texture}})

def generate():
    species = json.loads((ROOT/'docs/all_127_species_manifest.json').read_bytes())
    langs = {loc:json.loads((ASSETS/f'lang/{loc}.json').read_bytes()) for loc in ('vi_vn','en_us')}
    for s in species:
        ident = s['id']
        for locale, lang in langs.items():
            vi = locale=='vi_vn'
            name = s['vietnamese_name' if vi else 'english_name']
            lang['entity.dinoworld.'+ident] = name
            for suffix, prefix, ending in [('spawn_egg','Trứng triệu hồi','Spawn Egg'),('dna','DNA','DNA'),('embryo','Phôi','Embryo'),('egg','Trứng','Egg')]:
                lang[f'item.dinoworld.{ident}_{suffix}'] = f'{prefix} {name}' if vi else f'{name} {ending}'
            lang['block.dinoworld.dna_splicer'] = 'Máy ghép DNA' if vi else 'DNA Splicer'
            lang['itemGroup.dinoworld.main'] = 'DinoWorld'
            lang['tooltip.dinoworld.hybrid'] = 'Lai tạo từ: %s + %s' if vi else 'Hybrid of: %s + %s'
            lang['tooltip.dinoworld.splicer'] = 'Cầm DNA của hai loài ở hai tay rồi dùng máy.' if vi else 'Use with one parent DNA in each hand.'
            lang['message.dinoworld.invalid_pair'] = 'Hai mẫu này không tạo thành cặp lai.' if vi else 'These samples do not form a hybrid pair.'
        for suffix in ('spawn_egg', 'dna', 'embryo', 'egg'):
            item_model(f'{ident}_{suffix}', f'dinoworld:item/{suffix}/{ident}_{suffix}')
        write(DATA/f'loot_table/entities/{ident}.json',{'type':'minecraft:entity','pools':[{'rolls':1,'entries':[{'type':'minecraft:item','name':f'dinoworld:{ident}_dna'}],'conditions':[{'condition':'minecraft:random_chance','chance':0.04}]}]})
        if s['hybrid']:
            write(DATA/f'recipes/dna_splicer/{ident}.json',{'type':'dinoworld:dna_splicer','parents':[f'dinoworld:{p}_dna' for p in s['hybrid']['parents']],'result':f'dinoworld:{ident}_embryo','tier':s['hybrid']['tier']})
        mod_file = DATA/f'neoforge/biome_modifier/{ident}.json'
        if s['hybrid'] or not s['spawnBiomes']:
            if mod_file.exists():
                mod_file.unlink()
        else:
            write(mod_file,{'type':'neoforge:add_spawns','biomes':s['spawnBiomes'],'spawners':{'type':f'dinoworld:{ident}','weight':s['spawnWeight'],'minCount':s['groupMin'],'maxCount':s['groupMax']}})
    write(OUT/'data/minecraft/tags/entity_type/can_breathe_under_water.json',{'replace':False,'values':['dinoworld:'+s['id'] for s in species if not s['airBreather']]})
    for loc,lang in langs.items(): write(ASSETS/f'lang/{loc}.json',dict(sorted(lang.items())))
    write(DATA/'recipe/dna_splicer.json',{'type':'minecraft:crafting_shaped','pattern':['IGI','RCR','III'],'key':{k:{'item':'minecraft:'+v} for k,v in [('I','iron_ingot'),('G','glass'),('R','redstone'),('C','crafting_table') ]},'result':{'id':'dinoworld:dna_splicer'}})
    write(DATA/'loot_table/blocks/dna_splicer.json',{'type':'minecraft:block','pools':[{'rolls':1,'entries':[{'type':'minecraft:item','name':'dinoworld:dna_splicer'}]}]})

if __name__=='__main__': generate()
