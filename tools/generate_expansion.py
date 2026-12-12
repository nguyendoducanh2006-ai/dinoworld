"""Generate resource/data pack JSON for the prehistoric gameplay expansion."""
import json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'src/generated/resources'
ASSET=OUT/'assets/dinoworld'
DATA=OUT/'data/dinoworld'
CONFIG=json.loads((ROOT/'src/main/resources/dinoworld/gameplay.json').read_bytes())
ROWS=json.loads((ROOT/'docs/all_127_species_manifest.json').read_bytes())
def write(p,obj):
    p.parent.mkdir(parents=True,exist_ok=True)
    p.write_text(json.dumps(obj,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
def rid(s):return s if ':' in s else 'dinoworld:'+s
def recipe(name,inputs,amount=1):
    write(DATA/f'recipe/{name}.json',{'type':'minecraft:crafting_shapeless','ingredients':[{'item':rid(i)} for i in inputs],'result':{'id':rid(name),'count':amount}})
def shaped(name,pattern,key,amount=1):
    total=sum(1 for row in pattern for ch in row if ch!=' ')
    assert 6<=total<=9,f'{name} shaped recipe must use 6-9 items, got {total}'
    write(DATA/f'recipe/{name}.json',{'type':'minecraft:crafting_shaped','pattern':pattern,'key':{k:{'item':rid(v)} for k,v in key.items()},'result':{'id':rid(name),'count':amount}})
def loot(entries,rolls=1,kind='block'):
    return {'type':'minecraft:'+kind,'pools':[{'rolls':rolls,'entries':[{'type':'minecraft:item','name':rid(i),'weight':w} for i,w in entries]}]}
CUSTOM_ITEM_ICONS={'tyrant_scarab','mammoth_scarab','deep_dark_portal_key','guidebook','ancient_explorer_map','ancient_map_fragment','boss_locator_map','mutagen_dna','field_scanner_book','basic_tranq_rifle','apex_tranq_rifle','tranq_dart','apex_tranq_dart','basic_taming_treat','amber_taming_treat','glacial_taming_treat','apex_taming_treat','growth_serum','stunt_elixir','dino_saddle','mesozoic_portal_key','ice_age_portal_key','mesozoic_fossil','ice_age_fossil','prehistoric_plant_fossil','frozen_meat','mesozoic_relic','glacial_relic','carnivore_ration','herbivore_ration','fish_ration','insect_ration','ancient_inscribed_stone','paleo_binoculars','dino_cryo_pod','dino_tracker_collar','archaeology_brush','fossil_pickaxe','dino_hide_helmet','dino_hide_chestplate','dino_hide_leggings','dino_hide_boots','mammoth_fur_helmet','mammoth_fur_chestplate','mammoth_fur_leggings','mammoth_fur_boots'}
CUSTOM_BLOCK_TEX={'mesozoic_fossil_ore','deepslate_mesozoic_fossil_ore','ice_age_fossil_ore','deepslate_ice_age_fossil_ore','permafrost_ice_age_fossil_ore','electric_fence_post','electric_fence','reinforced_observation_glass','reinforced_glass_pane','containment_concrete','hazard_warning_block','lab_wall_panel','lab_floor_tile','lab_light_panel','steel_catwalk_grate','auto_sliding_door','modern_glass_door','containment_blast_door','quarantine_lab_door'}
def bone_weapons():
    shaped('dinosaur_bone_spear',[' BF',' SC','LSL'],{'B':'minecraft:bone_block','F':'mesozoic_fossil','S':'minecraft:stick','C':'minecraft:copper_ingot','L':'minecraft:leather'})
    shaped('dinosaur_bone_sword',[' F ','CBC','LSL'],{'F':'mesozoic_fossil','C':'minecraft:copper_ingot','B':'minecraft:bone_block','L':'minecraft:leather','S':'minecraft:stick'})
    names=['dinosaur_bone_spear','dinosaur_bone_sword']
    tag_path=OUT/'data/minecraft/tags/item/swords.json'
    tag=json.loads(tag_path.read_bytes()) if tag_path.exists() else {'replace':False,'values':[]}
    tag['values']=list(dict.fromkeys(tag['values']+[rid(n) for n in names]))
    write(tag_path,tag)
    for name in names:
        write(DATA/f'advancement/recipes/combat/{name}.json',{
            'parent':'minecraft:recipes/root',
            'criteria':{'has_fossil':{'trigger':'minecraft:inventory_changed','conditions':{'items':[{'items':rid('mesozoic_fossil')}]}}},
            'requirements':[['has_fossil']],'rewards':{'recipes':[rid(name)]}})
    for loc,field in [('en_us','en'),('vi_vn','vi')]:
        path=ASSET/f'lang/{loc}.json'
        lang=json.loads(path.read_bytes())
        for name in names:lang['item.dinoworld.'+name]=CONFIG['items'][name][field]
        write(path,lang)

def common():
    bone_weapons()
    langs={k:json.loads((ASSET/f'lang/{k}.json').read_bytes()) for k in ['en_us','vi_vn']}
    for category in ('blocks','items'):
        for name,row in CONFIG[category].items():
            key=('block.' if category=='blocks' else 'item.')+'dinoworld.'+name
            for loc,lang in langs.items():lang[key]=row['en' if loc=='en_us' else 'vi']
            if category=='items':
                tex=rid('item/'+name) if name in CUSTOM_ITEM_ICONS else 'minecraft:item/'+row['texture']
                if not ((ROOT/f'models/weapons/{name}.bbmodel').exists() and (ASSET/f'models/item/{name}.json').exists()):
                    write(ASSET/f'models/item/{name}.json',{'parent':'minecraft:item/generated','textures':{'layer0':tex}})
            else:
                t=rid('block/'+name) if name in CUSTOM_BLOCK_TEX else 'minecraft:block/'+row['texture']
                write(ASSET/f'blockstates/{name}.json',{'variants':{'':{'model':'dinoworld:block/'+name}}})
                write(ASSET/f'models/block/{name}.json',{'parent':'minecraft:block/cube_all','textures':{'all':t}})
                write(ASSET/f'models/item/{name}.json',{'parent':'dinoworld:block/'+name})
                write(DATA/f'loot_table/blocks/{name}.json',({'type':'minecraft:block','pools':[]} if row['kind'] in ('gate','spike') else loot([(name,1)])))
    for key,(en,vi) in {
      'empty':('Empty','Trống'),'lab':('%s ×%s  %s  %s/%s s','%s ×%s  %s  %s/%s giây'),
      'discovered':('Decoded field record: %s','Đã giải mã hồ sơ: %s'),'incubator_required':('Place this in an egg incubator.','Hãy đặt vào máy ấp trứng.'),
      'no_site':('No expedition site in range. Try another region or the End.','Không tìm thấy di tích gần đây. Thử vùng khác hoặc The End.'),
      'boss_map_era_only':('Use this locator inside Dinosaur Era or Ice Age Era.','Chỉ dùng bản đồ này bên trong Kỷ Khủng Long hoặc Kỷ Băng Hà.'),
      'boss_located':('Nearest Era Boss marked at X=%s, Z=%s.','Đã định vị Boss Kỷ nguyên gần nhất tại X=%s, Z=%s.'),
      'catalyst':('Requires 30–100 Purple Mutagen DNA to splice.','Cần 30–100 DNA Đột Biến Tím để lai tạo.'),
      'mutagen_short':('Splice requires %s Purple Mutagen DNA (only have %s).','Cần %s DNA Đột Biến Tím cho lần lai này (chỉ có %s).'),
      'machine_failed':('Process failed! Sample lost during operation.','Quá trình thất bại! Mẫu vật đã bị hỏng.'),
      'trap_triggered':('Ancient dart trap triggered!','Đã kích hoạt bẫy phi tiêu cổ đại!'),
      'pedestal_removed':('Retrieved %s from display pedestal.','Đã lấy %s khỏi bệ trưng bày.'),
      'pedestal_invalid':('Hold a fossil, DNA sample, relic, or boss trophy to display.','Hãy cầm hóa thạch, DNA, di vật hoặc chiến tích Boss để trưng bày.'),
      'pedestal_placed':('Displayed %s on the pedestal!','Đã đặt %s lên bệ trưng bày!'),
      'desk_guide_header':('=== Paleontologist Field Barter ===','=== Trao đổi Bàn Nghiên Cứu ==='),
      'desk_guide_t1':('Hold 4 fossils/stones -> Era Boss Locator Map / Apex Darts (x4)','Cầm 4 hóa thạch/đá cổ -> Bản đồ Boss / Phi tiêu tối thượng (x4)'),
      'desk_guide_t2':('Hold 6 fossils/stones -> Purple Mutagen DNA (x6)','Cầm 6 hóa thạch/đá cổ -> DNA Đột Biến Tím (x6)'),
      'desk_guide_t3':('Hold 8 fossils/stones -> Dino Cryo-Pod','Cầm 8 hóa thạch/đá cổ -> Hộp đông lạnh khủng long'),
      'nest_empty':('This wild nest has already been harvested. Wait for eggs to regrow.','Ổ trứng này đã bị thu hoạch. Hãy chờ trứng mới.'),
      'nest_alert':('Harvested egg! %s nearby adult dinosaur(s) are furious!','Đã lấy trứng! %s khủng long trưởng thành gần đó đang nổi giận!'),
      'nest_harvested':('Recovered wild egg: %s','Đã thu hoạch trứng hoang: %s'),
      'trophy_mammoth_aura':('Mammoth Tusk Trophy Aura active (%s-block radius): heals pets & boosts incubators!','Hào quang Ngà Ma Mút (bán kính %s block): hồi máu thú thuần & tăng tốc máy ấp!'),
      'trophy_tyrant_aura':('Tyrant Skull Trophy Aura active (%s-block radius): heals pets & boosts incubators!','Hào quang Sọ Bạo Chúa (bán kính %s block): hồi máu thú thuần & tăng tốc máy ấp!'),
      'desk_need_four':('Need at least 4 fossils or inscribed stones to trade.','Cần ít nhất 4 hóa thạch hoặc đá khắc cổ để trao đổi.'),
      'desk_trade_unavailable':('Trade unavailable for this item.','Không thể trao đổi vật phẩm này.'),
      'desk_traded':('Traded fossils for %s x%s!','Đã đổi hóa thạch lấy %s ×%s!')}.items():
        langs['en_us']['msg.dinoworld.'+key]=en;langs['vi_vn']['msg.dinoworld.'+key]=vi
    for key,(en,vi) in {
      'key.categories.dinoworld':('DinoWorld','DinoWorld'),
      'key.dinoworld.reload':('Reload Tranq Rifle','Nạp đạn súng gây mê'),
      'hud.dinoworld.ammo':('Ammo: %s / %s','Đạn: %s / %s'),
      'hud.dinoworld.reloading':('Reloading...','Đang nạp đạn...'),
      'hud.dinoworld.out_of_ammo':('Out of darts! Press [R] to reload.','Hết đạn! Nhấn [R] để nạp đạn.'),
      'tooltip.dinoworld.gun_controls':('LMB: Shoot · RMB: Scope · [R]: Reload','Chuột trái: Bắn · Chuột phải: Ống ngắm · [R]: Nạp đạn')}.items():
        langs['en_us'][key]=en;langs['vi_vn'][key]=vi
    for k,lang in langs.items():write(ASSET/f'lang/{k}.json',lang)
    for era in ('mesozoic','ice_age'):
        entries=[('ancient_inscribed_stone',15),('prehistoric_plant_fossil',10),(era+'_fossil',28),('mutagen_dna',16),('minecraft:bone',10),('minecraft:bone_meal',8)]
        entries+= [('mesozoic_relic',6)] if era=='mesozoic' else [('glacial_relic',6),('frozen_meat',14),('minecraft:beef',3),('minecraft:porkchop',3),('minecraft:mutton',3)]
        ore=era+'_fossil_ore'
        ore_loot=loot(entries)
        ore_loot['pools'].append({'rolls':1,'entries':[{'type':'minecraft:item','name':rid('mutagen_dna'),'functions':[{'function':'minecraft:set_count','count':{'type':'minecraft:uniform','min':6,'max':14}}]}]})
        for name in [k for k in CONFIG['blocks'] if k.endswith(ore)]:write(DATA/f'loot_table/blocks/{name}.json',ore_loot)
        targets=[{'target':{'predicate_type':'minecraft:tag_match','tag':'minecraft:'+tag},'state':{'Name':rid(prefix+ore)}} for tag,prefix in [('stone_ore_replaceables',''),('deepslate_ore_replaceables','deepslate_')]]
        if era=='ice_age':targets.append({'target':{'predicate_type':'minecraft:block_match','block':'minecraft:packed_ice'},'state':{'Name':rid('permafrost_'+ore)}})
        write(DATA/f'worldgen/configured_feature/{ore}.json',{'type':'minecraft:ore','config':{'size':7,'discard_chance_on_air_exposure':0.0,'targets':targets}})
        write(DATA/f'worldgen/placed_feature/{ore}.json',{'feature':rid(ore),'placement':[{'type':'minecraft:count','count':9},{'type':'minecraft:in_square'},{'type':'minecraft:height_range','height':{'type':'minecraft:uniform','min_inclusive':{'absolute':-48},'max_inclusive':{'absolute':96}}},{'type':'minecraft:biome'}]})
        biomes='#minecraft:is_overworld' if era=='mesozoic' else ['minecraft:snowy_plains','minecraft:snowy_taiga','minecraft:ice_spikes','minecraft:frozen_ocean','minecraft:frozen_peaks']
        write(DATA/f'neoforge/biome_modifier/{ore}.json',{'type':'neoforge:add_features','biomes':biomes,'features':rid(ore),'step':'underground_ores'})
    for k,items in {'carnivore':['beef','porkchop','chicken','mutton','rabbit'],'herbivore':['wheat','carrot','beetroot','kelp','apple'],'fish':['cod','salmon','tropical_fish'],'insect':['spider_eye','fermented_spider_eye']}.items():
        write(DATA/f'tags/item/foods/{k}.json',{'replace':False,'values':['minecraft:'+v for v in items]})
    for k,(pattern,key) in {
        'dna_analyzer':(['IGI','RBR','IQI'],{'I':'minecraft:iron_ingot','G':'minecraft:glass','R':'minecraft:redstone','B':'minecraft:iron_block','Q':'minecraft:quartz'}),
        'archaeology_analyzer':(['CGC','RBR','CDC'],{'C':'minecraft:copper_ingot','G':'minecraft:glass','R':'minecraft:redstone','B':'minecraft:brush','D':'minecraft:copper_block'}),
        'egg_incubator':(['GGG','CFC','HCH'],{'G':'minecraft:glass','C':'minecraft:copper_ingot','F':'minecraft:furnace','H':'minecraft:hay_block'}),
        'hybrid_splicing_chamber':(['DAD','BSB','TAT'],{'D':'minecraft:diamond','A':'minecraft:amethyst_block','B':'minecraft:iron_block','S':'dna_splicer','T':'minecraft:tinted_glass'}),
        'food_synthesizer':(['IHI','CSC','IRI'],{'I':'minecraft:iron_ingot','H':'minecraft:hopper','C':'minecraft:copper_ingot','S':'minecraft:smoker','R':'minecraft:redstone'}),
        'feeder':(['IHI','YBY','ICI'],{'I':'minecraft:iron_ingot','H':'minecraft:hopper','Y':'minecraft:hay_block','B':'minecraft:barrel','C':'minecraft:copper_ingot'}),
        'ancient_explorer_map':(['FFF','FMF','FFF'],{'F':'ancient_map_fragment','M':'minecraft:map'}),
        'paleo_binoculars':(['GCG','E E','CGC'],{'G':'minecraft:gold_ingot','C':'minecraft:copper_ingot','E':'minecraft:emerald'}),
        'dino_cryo_pod':(['IBI','GMG','IDI'],{'I':'minecraft:iron_ingot','B':'minecraft:blue_ice','G':'minecraft:glass','M':'mutagen_dna','D':'minecraft:diamond'}),
        'dino_tracker_collar':(['LCL','RDR','LCL'],{'L':'minecraft:leather','C':'minecraft:copper_ingot','R':'minecraft:redstone','D':'minecraft:diamond'}),
        'archaeology_brush':(['FFF','CGC',' S '],{'F':'minecraft:feather','C':'minecraft:copper_ingot','G':'minecraft:gold_ingot','S':'minecraft:stick'}),
        'fossil_pickaxe':(['DFD',' S ','CSC'],{'D':'minecraft:diamond','F':'mesozoic_fossil','S':'minecraft:stick','C':'minecraft:copper_ingot'}),
        'dino_hide_helmet':(['LLL','LRL','C C'],{'L':'minecraft:leather','R':'mesozoic_relic','C':'minecraft:copper_ingot'}),
        'dino_hide_chestplate':(['L L','LRL','LLL'],{'L':'minecraft:leather','R':'mesozoic_relic'}),
        'dino_hide_leggings':(['LLL','LRL','L L'],{'L':'minecraft:leather','R':'mesozoic_relic'}),
        'dino_hide_boots':(['L L','LRL','C C'],{'L':'minecraft:leather','R':'mesozoic_relic','C':'minecraft:copper_ingot'}),
        'mammoth_fur_helmet':(['WWW','WRW','I I'],{'W':'minecraft:brown_wool','R':'glacial_relic','I':'minecraft:iron_ingot'}),
        'mammoth_fur_chestplate':(['W W','WRW','WWW'],{'W':'minecraft:brown_wool','R':'glacial_relic'}),
        'mammoth_fur_leggings':(['WWW','WRW','W W'],{'W':'minecraft:brown_wool','R':'glacial_relic'}),
        'mammoth_fur_boots':(['W W','WRW','L L'],{'W':'minecraft:brown_wool','R':'glacial_relic','L':'minecraft:leather'}),
        'fossil_display_pedestal':(['GGG','RSR','SSS'],{'G':'minecraft:glass','R':'minecraft:red_wool','S':'minecraft:polished_andesite'}),
        'paleontologist_desk':(['MBB','PPP','P P'],{'M':'minecraft:map','B':'minecraft:brush','P':'minecraft:oak_planks'})
    }.items():shaped(k,pattern,key)
    write(OUT/'data/minecraft/tags/block/mineable/pickaxe.json',{'replace':False,'values':[rid(k) for k,v in CONFIG['blocks'].items() if v['kind'] in ('ore','machine','chamber','device','rock','fence_post','electric_fence','reinforced_glass','reinforced_pane','building','light','grate','auto_door','modern_door','blast_door','lab_door','exploration_site')]})

    from generate_deep_dark import generate_resources, generate_art
    generate_resources();generate_art()

if __name__=='__main__':common()

