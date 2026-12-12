"""Generate the approved Deep Dark realm, scarab progression and portal art."""
import copy, math, random
from PIL import Image, ImageDraw
from generate_expansion import ROOT, OUT, ASSET, DATA, CONFIG, rid, write, shaped
from generate_paleoflora import vanilla

def gradient(a,b,low,high):
    return {'type':'minecraft:y_clamped_gradient','from_y':a,'to_y':b,'from_value':low,'to_value':high}
def combine(kind,a,b): return {'type':'minecraft:'+kind,'argument1':a,'argument2':b}
def block(name): return {'type':'minecraft:block','result_state':{'Name':'minecraft:'+name}}

def generate_resources():
    settings=vanilla('worldgen/noise_settings/caves')
    settings['noise'].update(min_y=0,height=256)
    settings.update(default_block={'Name':'minecraft:deepslate'},sea_level=-63,disable_mob_generation=True)
    # Tighter cavern height (~70 blocks) with craggy 3D relief, jagged floor spires,
    # and high-frequency ceiling noise forming natural stalactite spires across the entire dimension.
    relief=combine('mul',.48,{'type':'minecraft:noise','noise':'minecraft:erosion','xz_scale':1.2,'y_scale':.28})
    floor_roof=combine('max',gradient(32,68,1,-1),gradient(104,140,-1,1))
    pillars=combine('add',-.76,{'type':'minecraft:noise','noise':'minecraft:continentalness','xz_scale':1.8,'y_scale':.06})
    stalactite_noise=combine('mul',1.05,{'type':'minecraft:noise','noise':'minecraft:continentalness','xz_scale':5.2,'y_scale':.06})
    roof_stalactites=combine('add',gradient(96,130,-2.0,.48),stalactite_noise)
    spire_noise=combine('mul',1.05,{'type':'minecraft:noise','noise':'minecraft:continentalness','xz_scale':4.8,'y_scale':.06})
    floor_spires=combine('add',gradient(44,70,.42,-2.0),spire_noise)
    settings['noise_router']['final_density']={'type':'minecraft:interpolated','argument':combine('max',combine('max',combine('max',combine('add',floor_roof,relief),pillars),roof_stalactites),floor_spires)}
    old=vanilla('worldgen/noise_settings/caves')['surface_rule']['sequence'][:2]
    ceil_cond={'type':'minecraft:stone_depth','offset':0,'add_surface_depth':False,'secondary_depth_range':0,'surface_type':'ceiling'}
    settings['surface_rule']={'type':'minecraft:sequence','sequence':old+[
        {'type':'minecraft:condition','if_true':{'type':'minecraft:stone_depth','offset':0,'add_surface_depth':False,'secondary_depth_range':0,'surface_type':'floor'},'then_run':block('sculk')},
        {'type':'minecraft:condition','if_true':ceil_cond,'then_run':{'type':'minecraft:sequence','sequence':[
            {'type':'minecraft:condition','if_true':{'type':'minecraft:noise_threshold','noise':'minecraft:surface','min_threshold':0.35,'max_threshold':1.0},'then_run':block('sculk')},
            {'type':'minecraft:condition','if_true':{'type':'minecraft:noise_threshold','noise':'minecraft:surface','min_threshold':-0.45,'max_threshold':-0.12},'then_run':block('dripstone_block')},
            {'type':'minecraft:condition','if_true':{'type':'minecraft:noise_threshold','noise':'minecraft:surface','min_threshold':-0.12,'max_threshold':0.35},'then_run':block('tuff')}]}},
        block('deepslate')]}
    write(DATA/'worldgen/noise_settings/deep_dark_realm.json',settings)
    typ=vanilla('dimension_type/the_nether')
    typ.update(ambient_light=.08,coordinate_scale=1.0,height=256,logical_height=256,min_y=0,
               ultrawarm=False,piglin_safe=False,respawn_anchor_works=False,infiniburn='#minecraft:infiniburn_overworld',
               monster_spawn_block_light_limit=0,monster_spawn_light_level=0)
    write(DATA/'dimension_type/deep_dark_realm.json',typ)
    biome=vanilla('worldgen/biome/deep_dark')
    biome.update(has_precipitation=False,carvers={},features=[[] for _ in range(11)])
    biome['effects'].update(fog_color=0x071B26,sky_color=0x03080D,water_color=0x143842,water_fog_color=0x06151D,
        particle={'options':{'type':'minecraft:sculk_soul'},'probability':.0015})
    biome['features'][7]=[rid('realm_ceiling_dripstone'),rid('realm_ceiling_spires'),rid('realm_ceiling_sculk_glow'),rid('realm_floor_spires'),'minecraft:sculk_vein',rid('realm_sculk_patch')]
    biome['features'][9]=['minecraft:glow_lichen']
    write(DATA/'worldgen/biome/sculk_hollows.json',biome)
    write(DATA/'worldgen/configured_feature/realm_sculk_patch.json',vanilla('worldgen/configured_feature/sculk_patch_deep_dark'))
    floor_scan=[
        {'type':'minecraft:in_square'},
        {'type':'minecraft:height_range','height':{'type':'minecraft:uniform','min_inclusive':{'absolute':38},'max_inclusive':{'absolute':76}}},
        {'type':'minecraft:environment_scan','direction_of_search':'down','max_steps':32,
         'target_condition':{'type':'minecraft:solid'},
         'allowed_search_condition':{'type':'minecraft:matching_blocks','blocks':'minecraft:air'}},
        {'type':'minecraft:random_offset','xz_spread':0,'y_spread':1},
        {'type':'minecraft:biome'}]
    write(DATA/'worldgen/placed_feature/realm_sculk_patch.json',{
        'feature':rid('realm_sculk_patch'),'placement':[{'type':'minecraft:count','count':14}]+floor_scan})
    write(DATA/'worldgen/configured_feature/realm_floor_spires.json',{
        'type':'minecraft:block_column','config':{
            'allowed_placement':{'type':'minecraft:matching_blocks','blocks':'minecraft:air'},
            'direction':'up','prioritize_tip':True,
            'layers':[
                {'height':{'type':'minecraft:uniform','min_inclusive':2,'max_inclusive':9},
                 'provider':{'type':'minecraft:weighted_state_provider','entries':[
                     {'data':{'Name':'minecraft:deepslate'},'weight':5},
                     {'data':{'Name':'minecraft:cobbled_deepslate'},'weight':4},
                     {'data':{'Name':'minecraft:tuff'},'weight':2},
                     {'data':{'Name':'minecraft:sculk'},'weight':3}]}},
                {'height':1,'provider':{'type':'minecraft:simple_state_provider','state':{'Name':'minecraft:pointed_dripstone','Properties':{'thickness':'tip','vertical_direction':'up','waterlogged':'false'}}}}]}})
    write(DATA/'worldgen/placed_feature/realm_floor_spires.json',{'feature':rid('realm_floor_spires'),'placement':[{'type':'minecraft:count','count':34}]+floor_scan})
    ceil_scan=[
        {'type':'minecraft:in_square'},
        {'type':'minecraft:height_range','height':{'type':'minecraft:uniform','min_inclusive':{'absolute':86},'max_inclusive':{'absolute':132}}},
        {'type':'minecraft:environment_scan','direction_of_search':'up','max_steps':32,
         'target_condition':{'type':'minecraft:solid'},
         'allowed_search_condition':{'type':'minecraft:matching_blocks','blocks':'minecraft:air'}},
        {'type':'minecraft:random_offset','xz_spread':0,'y_spread':-1},
        {'type':'minecraft:biome'}]
    cluster=vanilla('worldgen/configured_feature/dripstone_cluster')
    cluster['config'].update(
        floor_to_ceiling_search_range=128,
        height={'type':'minecraft:uniform','min_inclusive':5,'max_inclusive':14},
        radius={'type':'minecraft:uniform','min_inclusive':3,'max_inclusive':8},
        density={'type':'minecraft:uniform','min_inclusive':0.45,'max_exclusive':0.85},
        chance_of_dripstone_column_at_max_distance_from_center=0.25)
    write(DATA/'worldgen/configured_feature/realm_ceiling_dripstone.json',cluster)
    write(DATA/'worldgen/placed_feature/realm_ceiling_dripstone.json',{'feature':rid('realm_ceiling_dripstone'),'placement':[{'type':'minecraft:count','count':24}]+ceil_scan})
    write(DATA/'worldgen/configured_feature/realm_ceiling_spires.json',{
        'type':'minecraft:block_column','config':{
            'allowed_placement':{'type':'minecraft:matching_blocks','blocks':'minecraft:air'},
            'direction':'down','prioritize_tip':True,
            'layers':[
                {'height':{'type':'minecraft:uniform','min_inclusive':2,'max_inclusive':11},
                 'provider':{'type':'minecraft:weighted_state_provider','entries':[
                     {'data':{'Name':'minecraft:deepslate'},'weight':5},
                     {'data':{'Name':'minecraft:cobbled_deepslate'},'weight':4},
                     {'data':{'Name':'minecraft:tuff'},'weight':3},
                     {'data':{'Name':'minecraft:dripstone_block'},'weight':2},
                     {'data':{'Name':'minecraft:sculk'},'weight':2}]}},
                {'height':1,'provider':{'type':'minecraft:simple_state_provider','state':{'Name':'minecraft:pointed_dripstone','Properties':{'thickness':'tip','vertical_direction':'down','waterlogged':'false'}}}}]}})
    write(DATA/'worldgen/placed_feature/realm_ceiling_spires.json',{'feature':rid('realm_ceiling_spires'),'placement':[{'type':'minecraft:count','count':48}]+ceil_scan})
    write(DATA/'worldgen/configured_feature/realm_ceiling_sculk_glow.json',{
        'type':'minecraft:block_column','config':{
            'allowed_placement':{'type':'minecraft:matching_blocks','blocks':'minecraft:air'},
            'direction':'down','prioritize_tip':True,
            'layers':[
                {'height':{'type':'minecraft:uniform','min_inclusive':1,'max_inclusive':2},
                 'provider':{'type':'minecraft:weighted_state_provider','entries':[
                     {'data':{'Name':'minecraft:sculk'},'weight':6},
                     {'data':{'Name':'minecraft:cyan_stained_glass'},'weight':2},
                     {'data':{'Name':'minecraft:sea_lantern'},'weight':1}]}},
                {'height':1,'provider':{'type':'minecraft:simple_state_provider','state':{'Name':'minecraft:sculk'}}}]}})
    write(DATA/'worldgen/placed_feature/realm_ceiling_sculk_glow.json',{'feature':rid('realm_ceiling_sculk_glow'),'placement':[{'type':'minecraft:count','count':10}]+ceil_scan})
    write(DATA/'dimension/deep_dark_realm.json',{'type':rid('deep_dark_realm'),'generator':{
        'type':'minecraft:noise','settings':rid('deep_dark_realm'),
        'biome_source':{'type':'minecraft:fixed','biome':rid('sculk_hollows')}}})
    shaped('deep_dark_portal_key',['TET','ENE','MEM'],
           {'T':'tyrant_scarab','M':'mammoth_scarab','E':'minecraft:echo_shard','N':'minecraft:nether_star'})
    for boss,scarab in [('boss_tyrant_trex','tyrant_scarab'),('boss_alpha_mammoth','mammoth_scarab')]:
        write(DATA/f'loot_table/entities/{boss}.json',{'type':'minecraft:entity','pools':[{
            'rolls':1,'entries':[{'type':'minecraft:item','name':rid(scarab)}]}]})
    write(DATA/'advancement/recipes/misc/deep_dark_portal_key.json',{'parent':'minecraft:recipes/root',
        'criteria':{'scarab':{'trigger':'minecraft:inventory_changed','conditions':{'items':[{'items':rid('tyrant_scarab')}]}}},
        'requirements':[['scarab']],'rewards':{'recipes':[rid('deep_dark_portal_key')]}})
    write(DATA/'advancement/prehistoric_journey/deep_dark_realm.json',{
        'parent':rid('prehistoric_journey/master'),'display':{'icon':{'id':rid('deep_dark_portal_key')},
        'title':{'translate':'adv.dinoworld.deep_dark_realm'},'description':{'translate':'adv.dinoworld.deep_dark_realm.desc'},
        'frame':'challenge','show_toast':True,'announce_to_chat':True,'hidden':False},
        'criteria':{'entered':{'trigger':'minecraft:changed_dimension','conditions':{'to':rid('deep_dark_realm')}}}})
    write(DATA/'loot_table/blocks/deep_dark_gate.json',{'type':'minecraft:block','pools':[]})
    additions={
      'dimension.dinoworld.deep_dark_realm':('Sculk Abyss','Vực Sâu Sculk'),
      'biome.dinoworld.sculk_hollows':('Sculk Hollows','Hang Vực Sculk'),
      'adv.dinoworld.deep_dark_realm':('Beyond the ancient gate','Bên kia cổng cổ'),
      'adv.dinoworld.deep_dark_realm.desc':('Enter the Sculk Abyss. The final arena awaits.','Bước vào Vực Sâu Sculk. Đấu trường cuối đang chờ.'),
      'msg.dinoworld.sculk_invalid':('Use on the intact reinforced-deepslate Ancient City frame; clear its interior first.','Dùng lên khung deepslate gia cố nguyên vẹn của Ancient City; dọn trống lòng cổng trước.'),
      'msg.dinoworld.sculk_dimension':('This seal can only open an Ancient City gate in the Overworld.','Ấn này chỉ mở cổng Ancient City ở Overworld.'),
      'msg.dinoworld.sculk_open':('The ancient gate is open.','Cổng cổ đã mở.'),
      'msg.dinoworld.sculk_active':('This gate is already active.','Cổng này đã được kích hoạt.'),
      'msg.dinoworld.sculk_unavailable':('Realm unavailable. Restart the world with the updated mod.','Dimension chưa sẵn sàng. Hãy khởi động lại thế giới với bản mod mới.'),
      'msg.dinoworld.sculk_dismount':('Dismount before crossing the ancient gate.','Xuống thú cưỡi trước khi đi qua cổng cổ.'),
      'msg.dinoworld.sculk_safe_exit':('No safe return space. Clear the area beside your original gate.','Không có chỗ quay về an toàn. Hãy dọn khoảng trống cạnh cổng gốc.'),
      'msg.dinoworld.sculk_ready':('Sculk Abyss: follow the blue-lit bridge to the empty final arena.','Vực Sâu Sculk: đi theo cầu đèn xanh tới đấu trường cuối (boss sẽ bổ sung sau).')}
    for name in ('tyrant_scarab','mammoth_scarab','deep_dark_portal_key'):
        row=CONFIG['items'][name];additions['item.dinoworld.'+name]=(row['en'],row['vi'])
    additions['block.dinoworld.deep_dark_gate']=('Deep Dark Gate','Cổng Vực Sâu Sculk')
    import json
    for loc,index in [('en_us',0),('vi_vn',1)]:
        path=ASSET/f'lang/{loc}.json';lang=json.loads(path.read_bytes())
        lang.update({k:v[index] for k,v in additions.items()});write(path,lang)

def generate_art():
    for name,light,mid,dark in [('tyrant_scarab','#FFE59B','#CF8D24','#624214'),('mammoth_scarab','#D8FFFF','#60C6D8','#225571')]:
        im=Image.new('RGBA',(32,32));d=ImageDraw.Draw(im)
        # Symmetrical segmented shell, antennae and six hooked legs at true pixel resolution.
        for yy in (12,17,22):
            d.line([(9,yy),(5,yy-2),(3,yy+2)],fill=dark,width=2)
            d.line([(22,yy),(26,yy-2),(28,yy+2)],fill=dark,width=2)
        d.polygon([(9,10),(12,7),(19,7),(23,11),(24,22),(20,27),(12,27),(8,22)],fill=dark)
        d.rectangle((10,12,21,22),fill=mid);d.rectangle((12,23,19,25),fill=mid)
        d.line((15,12,15,24),fill=dark,width=2)
        d.rectangle((11,12,13,19),fill=light);d.rectangle((18,13,20,17),fill=light)
        d.rectangle((12,7,19,11),fill=mid);d.point((13,8),fill=light);d.point((18,8),fill=light)
        d.line([(13,7),(10,4),(11,2)],fill=light,width=2);d.line([(18,7),(21,4),(20,2)],fill=light,width=2)
        im.save(ASSET/f'textures/item/{name}.png')
    im=Image.new('RGBA',(32,32));d=ImageDraw.Draw(im)
    d.polygon([(16,1),(29,16),(16,30),(2,16)],fill='#23333B',outline='#75DEE5',width=2)
    for x,y,c in [(10,10,'#E9B849'),(22,10,'#E9B849'),(10,22,'#91EBEF'),(22,22,'#91EBEF')]:
        d.rectangle((x-2,y-3,x+2,y+3),fill=c);d.line((x,y-2,x,y+3),fill='#18313B')
    d.polygon([(16,10),(21,16),(16,21),(11,16)],fill='#E4FFFF')
    im.save(ASSET/'textures/item/deep_dark_portal_key.png')
    for name in ('tyrant_scarab','mammoth_scarab','deep_dark_portal_key'):
        write(ASSET/f'models/item/{name}.json',{'parent':'minecraft:item/generated','textures':{'layer0':rid('item/'+name)}})
    frames=Image.new('RGBA',(16,128));random.seed(731)
    seeds=[(random.randrange(16),random.randrange(16)) for _ in range(18)]
    for frame in range(8):
        for x in range(16):
            for y in range(16):
                glow=int(12+10*math.sin((x+y-frame*2)*.65))
                frames.putpixel((x,y+16*frame),(4,22+glow,32+glow,205))
        for x,y in seeds:frames.putpixel(((x+frame//2)%16,(y+frame)%16+16*frame),(40,164,183,235))
    frames.save(ASSET/'textures/block/deep_dark_gate.png')
    write(ASSET/'textures/block/deep_dark_gate.png.mcmeta',{'animation':{'frametime':4,'interpolate':True}})
    tex=rid('block/deep_dark_gate')
    write(ASSET/'models/block/deep_dark_gate.json',{'render_type':'minecraft:translucent','ambientocclusion':False,
        'textures':{'portal':tex,'particle':tex},'elements':[{'from':[0,0,7.5],'to':[16,16,8.5],
        'faces':{k:{'texture':'#portal','uv':[0,0,16,16]} for k in ('north','south')}}]})
    write(ASSET/'blockstates/deep_dark_gate.json',{'variants':{
        'axis=x':{'model':rid('block/deep_dark_gate')},'axis=z':{'model':rid('block/deep_dark_gate'),'y':90}}})
    # Item-free gate is not craftable or obtainable in survival.
    write(ASSET/'models/item/deep_dark_gate.json',{'parent':rid('block/deep_dark_gate')})

if __name__=='__main__':
    generate_resources();generate_art()
    print('Generated Deep Dark dimension, biome, scarab loot, key recipe, translations and textures.')
