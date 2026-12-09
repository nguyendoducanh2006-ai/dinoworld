"""Generate the journey tree, field records and survival crafting recipes."""
import json
from generate_expansion import ASSET, DATA, OUT, ROWS, recipe, rid, shaped, write

def trigger(name, **conditions):
    return {'trigger': 'minecraft:'+name, 'conditions': conditions}

def placed(block):
    return trigger('placed_block', location=[{'condition':'minecraft:block_state_property','block':rid(block)}])

def killed(boss):
    return trigger('player_killed_entity', entity={'type':rid(boss)})

def generate():
    recipes={
        'field_scanner_book':(['GCG','ABA',' C '],{'G':'minecraft:gold_ingot','C':'minecraft:copper_ingot','A':'minecraft:amethyst_shard','B':'minecraft:book'}),
        'basic_tranq_rifle':(['III','RCR','G G'],{'I':'minecraft:iron_ingot','R':'minecraft:redstone','C':'minecraft:crossbow','G':'minecraft:copper_ingot'}),
        'apex_tranq_rifle':(['ENE','BRB','DND'],{'E':'minecraft:echo_shard','N':'minecraft:netherite_ingot','B':'minecraft:blaze_rod','R':'basic_tranq_rifle','D':'minecraft:diamond'}),
        'basic_taming_treat':(['WAW','ADA',' W '],{'W':'minecraft:wheat','A':'minecraft:apple','D':'minecraft:diamond'}),
        'amber_taming_treat':(['BHB','DRD','BHB'],{'B':'minecraft:beef','H':'minecraft:honey_bottle','D':'mesozoic_fossil','R':'mesozoic_relic'}),
        'glacial_taming_treat':(['FHF','IRI','FHF'],{'F':'frozen_meat','H':'minecraft:honey_bottle','I':'ice_age_fossil','R':'glacial_relic'}),
        'apex_taming_treat':(['MNG','ESE','GDM'],{'M':'mesozoic_relic','N':'minecraft:netherite_block','G':'glacial_relic','E':'minecraft:golden_apple','S':'minecraft:nether_star','D':'minecraft:diamond_block'}),
        'growth_serum':(['MGM','BDB','GHG'],{'M':'minecraft:bone_meal','G':'minecraft:golden_carrot','B':'mesozoic_fossil','D':'minecraft:blaze_powder','H':'minecraft:honey_bottle'}),
        'stunt_elixir':(['SFS','AQA','SIS'],{'S':'minecraft:sugar','F':'minecraft:fermented_spider_eye','A':'mutagen_dna','Q':'minecraft:blue_ice','I':'glacial_relic'}),
        'dino_saddle':(['LIL','LWL','BGB'],{'L':'minecraft:leather','I':'minecraft:iron_ingot','W':'minecraft:red_wool','B':'mesozoic_fossil','G':'minecraft:gold_ingot'}),
        'mesozoic_portal_key':(['BMB','FEF','BRB'],{'B':'minecraft:blaze_powder','M':'meteorite_rock','F':'mesozoic_fossil','E':'minecraft:ender_eye','R':'mesozoic_relic'}),
        'ice_age_portal_key':(['QGQ','FEF','QRQ'],{'Q':'minecraft:quartz','G':'ancient_glacier_ice','F':'ice_age_fossil','E':'minecraft:ender_eye','R':'glacial_relic'}),
        'ancient_glacier_ice':(['BBB','BRB','BBB'],{'B':'minecraft:blue_ice','R':'glacial_relic'}),
        'boss_locator_map':(['EFE','RMR','EFE'],{'E':'minecraft:ender_pearl','F':'ancient_map_fragment','R':'mutagen_dna','M':'ancient_explorer_map'}),
    }
    for name,(pattern,key) in recipes.items():shaped(name,pattern,key)
    shaped('mutagen_dna',['ARA','GBG','ASA'],{'A':'minecraft:amethyst_shard','R':'minecraft:redstone','G':'minecraft:glowstone_dust','B':'minecraft:bone_meal','S':'minecraft:slime_ball'},16)
    shaped('tranq_dart',['ASA',' P ','ASA'],{'A':'minecraft:arrow','S':'minecraft:slime_ball','P':'minecraft:poppy'},4)
    shaped('apex_tranq_dart',['DED',' G ','DED'],{'D':'tranq_dart','E':'minecraft:echo_shard','G':'minecraft:glowstone_dust'},4)
    languages=[json.loads((ASSET/f'lang/{k}.json').read_bytes()) for k in ['en_us','vi_vn']]
    def loc(key,en,vi):
        for table,text in zip(languages,[en,vi]):table[key]=text
    def node(key,parent,icon,en,vi,desc,mo,criterion=None,frame='task'):
        path='prehistoric_journey'+('/'+key if key else '')
        pre='adv.dinoworld.'+(key or 'journey')
        loc(pre,en,vi);loc(pre+'.desc',desc,mo)
        display={'title':{'translate':pre},'description':{'translate':pre+'.desc'},'icon':{'id':rid(icon)},'frame':frame,'show_toast':bool(key),'announce_to_chat':bool(key),'hidden':False}
        obj={'display':display,'criteria':{'done':criterion or trigger('impossible')}}
        if not key:display['background']='minecraft:textures/gui/advancements/backgrounds/stone.png'
        else:obj['parent']=rid('prehistoric_journey'+('/'+parent if parent else ''))
        if key=='master':
            obj['criteria']={b:killed(b) for b in ['boss_tyrant_trex','boss_alpha_mammoth']}
            obj['requirements']=[[b] for b in obj['criteria']]
        write(DATA/f'advancement/{path}.json',obj)
    node('','','ancient_inscribed_stone','Prehistoric Journey','Hành trình tiền sử','Read the stone record and bring its inhabitants back to life.','Khám phá dấu tích cổ đại và hồi sinh những loài từng sinh sống ở đây.',trigger('tick'))
    node('excavate','','mesozoic_fossil','First excavation','Nhát cuốc đầu tiên','Mine a fossil ore.','Khai thác một khối quặng hóa thạch.')
    node('decode','excavate','archaeology_analyzer','Written in stone','Lời khắc trên đá','Decode an inscribed stone.','Giải mã một viên đá khắc cổ.')
    node('map','decode','ancient_explorer_map','Piece by piece','Tám mảnh ghép','Craft an expedition map from eight fragments.','Ghép tám mảnh cổ với một bản đồ trống.',trigger('recipe_crafted',recipe_id=rid('ancient_explorer_map')))
    node('analyze_dna','map','dna_analyzer','A trace of life','Dấu vết sự sống','Recover DNA from a fossil sample.','Chiết xuất DNA từ mẫu hóa thạch.')
    node('hatch','analyze_dna','egg_incubator','First heartbeat','Nhịp tim đầu tiên','Hatch a juvenile in an incubator.','Ấp nở một con non bằng máy ấp.')
    node('scan','','field_scanner_book','Field notes','Nhật ký thực địa','Examine a living creature with the field scanner.','Dùng sách kiểm tra một sinh vật.')
    node('build_feeder','scan','feeder','Feeding station','Bữa ăn đầu ngày','Place an automatic feeder.','Đặt máng ăn tự động.',placed('feeder'))
    node('feed','build_feeder','herbivore_ration','At the trough','Bên máng ăn','Supply a feeder that a hungry animal visits.','Cho thức ăn vào máng để một con vật đói đến ăn.')
    node('tame_grazer','feed','basic_taming_treat','Gentle company','Người bạn hiền','Tame a herbivore with a basic treat.','Thuần hóa một loài ăn cỏ bằng thức ăn thuần hóa cơ bản.')
    node('tame_predator','tame_grazer','basic_tranq_rifle','Sleeping giant','Gã khổng lồ say ngủ','Sedate and tame a large predator.','Gây mê và thuần hóa một loài săn mồi lớn.')
    node('classic_three','tame_predator','t_rex_dna','The classic three','Bộ ba kinh điển','Tame Tyrannosaurus, Triceratops and Velociraptor.','Thuần hóa T. rex, Triceratops và Velociraptor.',frame='challenge')
    node('build_chamber','','hybrid_splicing_chamber','Splicing laboratory','Phòng lai tạo','Place a hybrid splicing chamber.','Đặt buồng lai tạo Hybrid.',placed('hybrid_splicing_chamber'))
    node('splice','build_chamber','indominus_rex_embryo','Paired genomes','Hai bộ gen','Splice two compatible DNA samples.','Kết hợp hai mẫu DNA tương thích.')
    node('tame_hybrid','splice','apex_taming_treat','Stable bond','Liên kết ổn định','Keep a sedated hybrid fed and hydrated while bonding.','Duy trì no và đủ nước cho con lai trong lúc thuần hóa.')
    node('superhybrid','tame_hybrid','indoraptor_embryo','Superhybrid','Siêu lai','Produce an Indoraptor or Monostegotops embryo.','Tạo phôi Indoraptor hoặc Monostegotops.',frame='challenge')
    node('machine','','time_machine','An unexpected cargo','Kiện hàng vượt thời gian','Recover a time machine from an End City.','Thu hồi cỗ máy thời gian từ End City.',trigger('inventory_changed',items=[{'items':rid('time_machine')}]))
    node('dinosaur_era','machine','mesozoic_portal_key','Before the ice','Trước kỷ băng','Enter the Dinosaur Era.','Bước vào Kỷ Khủng Long.',trigger('changed_dimension',to=rid('dinosaur_era')))
    node('ice_age_era','dinosaur_era','ice_age_portal_key','Beyond the glacier','Bên kia sông băng','Enter the Ice Age.','Bước vào Kỷ Băng Hà.',trigger('changed_dimension',to=rid('ice_age_era')))
    node('tyrant','ice_age_era','mesozoic_relic','Fall of the tyrant','Bạo chúa ngã xuống','Defeat the Tyrant T. rex.','Hạ gục T. rex Bạo Chúa.',killed('boss_tyrant_trex'),'challenge')
    node('alpha','tyrant','glacial_relic','End of the blizzard','Bão tuyết tan','Defeat the Alpha Mammoth.','Hạ gục Ma Mút Đầu Đàn.',killed('boss_alpha_mammoth'),'challenge')
    node('master','alpha','minecraft:nether_star','Master of Prehistoric Eras','Bá Chủ Xuyên Thời Gian','Defeat both era bosses.','Đánh bại cả hai boss thời tiền sử.',frame='challenge')
    for key,en,vi in [
        ('status','%s\nOwner: %s\n%s · %s\nHealth: %s/%s\nOrder: %s\n%s','%s\nChủ: %s\n%s · %s\nMáu: %s/%s\nLệnh: %s\n%s'),
        ('needs','Hunger\n%s\nThirst\n%s\nTorpor: %s\nTemper: %s\nDiet: %s','Đói\n%s\nKhát\n%s\nĐộ mê: %s\nTính khí: %s\nThức ăn: %s'),
        ('locked','Decode inscribed stones at an archaeology analyzer to unlock this field record.','Giải mã đá khắc ở máy phân tích khảo cổ để mở hồ sơ của loài.'),
        ('wild','Wild','Hoang dã'),('owned','Tamed','Đã thuần hóa'),('male','Male','Đực'),('female','Female','Cái'),('young','Juvenile','Con non'),('adult','Adult','Trưởng thành'),('stay','Stay','Đứng yên'),('follow','Follow','Đi theo'),('free','Roam','Tự do'),('angry','Aggressive','Hung dữ'),('calm','Calm','Bình tĩnh'),('herbivore','Plants','Thực vật'),('piscivore','Fish','Cá'),('carnivore','Meat','Thịt')]:loc('scan.dinoworld.'+key,en,vi)
    for key,en,vi in [
        ('feeder','Feed: %s ×%s','Trong máng: %s ×%s'),('lab','%s  %s  %s%%  %s°C','%s  %s  %s%%  %s°C'),
        ('tame_conditions','Requires sedation. Hybrids also need at least 60 hunger and thirst.','Cần gây mê. Con lai còn cần ít nhất 60 điểm no và nước.'),
        ('bond','Bonding for 10 seconds. Keep both needs at 60 or above.','Duy trì độ no và nước từ 60 trong 10 giây.'),
        ('bond_failed','Bonding interrupted. Check water, food and sedation.','Thuần hóa gián đoạn. Hãy kiểm tra nước, thức ăn và độ mê.'),
        ('upgrade_chamber','Build a hybrid splicing chamber using this component.','Dùng bộ phận này để chế tạo buồng lai Hybrid.')]:loc('msg.dinoworld.'+key,en,vi)
    biomes={'overworld':('Overworld wilds & waters','tự nhiên và vùng nước Overworld'),'cycad_lowlands':('cycad lowlands','đồng bằng tuế'),'fern_forest':('fern forest','rừng dương xỉ'),'ice_valley':('ice valley','thung lũng băng'),'mammoth_steppe':('mammoth steppe','thảo nguyên ma mút'),'glacial_taiga':('glacial taiga','rừng lá kim băng giá'),'paleo_marsh':('prehistoric marsh','đầm lầy tiền sử'),'fossil_river':('fossil river','sông hóa thạch'),'ammonite_sea':('ammonite sea','biển cúc đá'),'volcanic_highlands':('volcanic highlands','cao nguyên núi lửa'),'glacial_sea':('glacial sea','biển băng'),'meltwater_river':('meltwater river','sông băng tan')}
    homes=json.loads((OUT/'dinoworld/era_spawns.json').read_bytes())
    by_id={s['id']:s for s in ROWS}
    for s in ROWS:
        key='lore.dinoworld.'+s['id']
        if s['hybrid']:
            a,b=(by_id[k] for k in s['hybrid']['parents'])
            loc(key,f"Lab lineage: {a['english_name']} × {b['english_name']}. Incubate the embryo and use apex sedation.",f"Phả hệ lai: {a['vietnamese_name']} × {b['vietnamese_name']}. Phôi cần máy ấp; con trưởng thành cần đạn mê cao cấp.")
        else:
            home=homes[s['id']][0] if homes.get(s['id']) else 'overworld';en,vi=biomes.get(home,(home.replace('_',' '),'tự nhiên Overworld'))
            en_diet,vi_diet={'herbivore':('plants','thực vật'),'piscivore':('fish','cá'),'carnivore':('meat','thịt')}[s['diet']]
            loc(key,f"{s['english_name']}\nHabitat: {en}. Feeds on {en_diet}. Field groups number {s['groupMin']}–{s['groupMax']}.",f"{s['vietnamese_name']}\nSinh cảnh: {vi}. Ăn {vi_diet}. Thường gặp theo nhóm {s['groupMin']}–{s['groupMax']} cá thể.")
    for name,(en,vi) in biomes.items():loc('biome.dinoworld.'+name,en.capitalize(),vi.capitalize())
    for name,en,vi in [('boss_tyrant_trex','Tyrant T. rex','T. rex Bạo Chúa'),('boss_alpha_mammoth','Alpha Mammoth','Ma Mút Đầu Đàn')]:loc('entity.dinoworld.'+name,en,vi)
    loc('tooltip.dinoworld.splicer','Upgrade to a hybrid splicing chamber.','Nâng cấp thành buồng lai tạo Hybrid.')
    for k,table in zip(['en_us','vi_vn'],languages):write(ASSET/f'lang/{k}.json',table)
if __name__=='__main__':generate()

