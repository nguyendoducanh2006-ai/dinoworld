"""Build two climate-driven dimensions and verify every natural species has a home."""
from generate_paleoflora import vanilla
from generate_paleo_sites import structure, SITES
from generate_expansion import *
MODERN_EXTANT={'alligator_gar','arapaima','arowana','coelacanth','giant_stingray','goliath_tigerfish','hammerhead_shark','javan_rhinoceros','redtail_catfish','sawfish','sturgeon'}
BIOMES={
 'dinosaur_era':{'fern_forest':'jungle','cycad_lowlands':'savanna','paleo_marsh':'swamp','fossil_river':'river','ammonite_sea':'warm_ocean','volcanic_highlands':'windswept_hills'},
 'ice_age_era':{'mammoth_steppe':'snowy_plains','glacial_taiga':'snowy_taiga','ice_valley':'ice_spikes','meltwater_river':'frozen_river','glacial_sea':'frozen_ocean'}}
def cold(s):return s['group'] in ('CenozoicMammalAI','FlightlessBirdAI') or s['id'] in ('great_auk','haasts_eagle','passenger_pigeon','basilosaurus','stellers_sea_cow')
def small_cold(s):return s['group']=='FlightlessBirdAI' or s['habitat']=='flying' or s['scale']<=1.15
RIVER_AQUATIC={'alligator_gar','arapaima','arowana','coelacanth','goliath_tigerfish','redtail_catfish','stethacanthus','sturgeon'}
VANILLA_VEG_STRIP=('trees_','bamboo','flower_','patch_pumpkin','patch_melon','patch_sugar_cane','patch_berry','patch_waterlily','vines','warm_ocean_vegetation','seagrass_','patch_tall_grass','patch_large_fern','patch_grass_','patch_dead_bush')
ERA_FLORA={
 'fern_forest':['lepidodendron_giant_tree_era','sigillaria_giant_tree_era','araucaria_giant_tree_era','metasequoia_giant_tree_era','archaeopteris_giant_tree_era','cordaites_giant_tree_era','dicksonia_patch_era','osmunda_patch_era','fern_meadow_patch_era','tempskya_patch_era','neuropteris_patch_era','pecopteris_patch_era','ancient_moss_patch_era'],
 'cycad_lowlands':['ginkgo_giant_tree_era','williamsonia_tree_era','cycadeoidea_tree_era','glossopteris_giant_tree_era','podocarpus_giant_tree_era','wollemia_giant_tree_era','sagenopteris_patch_era','pachypteris_patch_era','sanmiguelia_patch_era','cladoxylon_patch_era','psilophyton_patch_era','fern_meadow_patch_era'],
 'paleo_marsh':['lepidodendron_giant_tree_era','sigillaria_giant_tree_era','metasequoia_giant_tree_era','cordaites_tree_era','calamites_patch_era','equisetum_patch_era','cooksonia_patch_era','rhynia_patch_era','ancient_moss_patch_era','archaefructus_patch_era'],
 'volcanic_highlands':['araucaria_tree_era','wollemia_tree_era','cycadeoidea_tree_era','cooksonia_patch_era','rhynia_patch_era','psilophyton_patch_era','cladoxylon_patch_era'],
 'glacial_taiga':['metasequoia_sparse_tree_era','wollemia_sparse_tree_era','podocarpus_sparse_tree_era','ancient_moss_patch_era'],
 'mammoth_steppe':['wollemia_sparse_tree_era','ancient_moss_patch_era'],
 'ice_valley':['ancient_moss_patch_era'],
 'ammonite_sea':['ancient_kelp_patch_era','archaefructus_patch_era'],
 'fossil_river':['ancient_kelp_patch_era','archaefructus_patch_era'],
 'glacial_sea':['ancient_kelp_patch_era','archaefructus_patch_era'],
 'meltwater_river':['ancient_kelp_patch_era','archaefructus_patch_era'],
}
def homes(s):
    if s['hybrid'] or s['id'] in MODERN_EXTANT:return []
    if cold(s):
        if s['habitat']=='aquatic':return ['glacial_sea']
        if s['id']=='great_auk':return ['glacial_sea','meltwater_river']
        if s['habitat']=='flying':return ['glacial_taiga','mammoth_steppe']
        if s['id'] in ('woolly_mammoth','woolly_rhinoceros','elasmotherium'):return ['ice_valley','mammoth_steppe']
        return ['glacial_taiga','mammoth_steppe','ice_valley'] if small_cold(s) else ['glacial_taiga','mammoth_steppe']
    if s['habitat']=='aquatic':return ['fossil_river','paleo_marsh'] if s['id'] in RIVER_AQUATIC else ['ammonite_sea']
    if s['id'] in ('protoceratops','pachycephalosaurus'):
        return ['fern_forest','cycad_lowlands','volcanic_highlands']
    if s['id'] in ('maiasaura','parasauralophus','iguanodon'):
        return ['fern_forest','cycad_lowlands','paleo_marsh','fossil_river']
    if s['habitat']=='semi_aquatic':return ['paleo_marsh','fossil_river']
    if s['group']=='ArthropodLandAI':return ['fern_forest','paleo_marsh'] if s['id']=='arthropleura' else ['volcanic_highlands','fern_forest']
    if s['id'] in ('carnotaurus','dimetrodon','yutyrannus','t_rex'):return ['volcanic_highlands','cycad_lowlands','fern_forest']
    return ['fern_forest','cycad_lowlands']
def spawn_table(name, coldEra, assign):
    table={'creature': [], 'water_creature': []}
    wildlife=json.loads((ROOT/'src/main/resources/dinoworld/wildlife.json').read_text(encoding='utf-8'))
    for s in ROWS:
        if name not in assign[s['id']]:continue
        aquatic=s['habitat']=='aquatic'
        if aquatic:
            weight=max(16,s['spawnWeight']*8) if coldEra else max(24,s['spawnWeight']*14)
            low,high=max(2,s['groupMin']),min(7,s['groupMax']+2)
        elif s['diet']=='herbivore':
            weight,low,high=(48,3,5) if s['hitbox']['width']<=1.65 else (32,2,4)
        elif s['id'] in wildlife['territories']:
            weight,low,high=9,1,1
        elif s['id'] in wildlife['packs']:
            weight,low,high=14,2,3
        else:
            weight,low,high=12,1,2
        if coldEra and not aquatic and name in ('glacial_taiga','ice_valley','mammoth_steppe'):
            if s['diet']=='herbivore':
                low,high=2,3
            else:
                weight*=3
        table['water_creature' if aquatic else 'creature'].append(
            dict(type=rid(s['id']),weight=weight,minCount=low,maxCount=high))
    if coldEra and name in ('mammoth_steppe','glacial_taiga','ice_valley'):
        table['creature'].extend([
            dict(type='minecraft:rabbit',weight=34,minCount=2,maxCount=5),
            dict(type='minecraft:fox',weight=26,minCount=2,maxCount=4)])
    if name in ('glacial_sea','meltwater_river','fossil_river','paleo_marsh'):
        table['water_ambient']=[dict(type='minecraft:salmon',weight=1,minCount=3,maxCount=5)]
    return table

def apply_spawn_settings(b, name, coldEra, assign):
    # Great Auk is the sole CREATURE entry here, so reducing its weight alone
    # cannot reduce the number of flocks generated with new chunks.
    b['creature_spawn_probability']=0.10 if name in ('glacial_sea','meltwater_river') else 0.46
    for group in b['spawners']:b['spawners'][group]=[]
    b['spawners'].update(spawn_table(name,coldEra,assign))

def generate():
    assign={s['id']:homes(s) for s in ROWS}
    assert sum(bool(v) for v in assign.values())==109-len(MODERN_EXTANT)
    write(OUT/'dinoworld/era_spawns.json',assign)
    nest_feat = {
        'type': 'minecraft:random_patch',
        'config': {
            'tries': 1,
            'xz_spread': 3,
            'y_spread': 2,
            'feature': {
                'feature': {
                    'type': 'minecraft:simple_block',
                    'config': {
                        'to_place': {
                            'type': 'minecraft:simple_state_provider',
                            'state': {'Name': rid('wild_dino_nest'), 'Properties': {'harvested': 'false'}},
                        }
                    },
                },
                'placement': [
                    {
                        'type': 'minecraft:block_predicate_filter',
                        'predicate': {
                            'type': 'minecraft:all_of',
                            'predicates': [
                                {'type': 'minecraft:matching_blocks', 'blocks': 'minecraft:air'},
                                {
                                    'type': 'minecraft:matching_blocks',
                                    'offset': [0, -1, 0],
                                    'blocks': [
                                        'minecraft:grass_block', 'minecraft:dirt', 'minecraft:coarse_dirt',
                                        'minecraft:podzol', 'minecraft:snow_block', 'dinoworld:prehistoric_mud',
                                    ],
                                },
                            ],
                        },
                    }
                ],
            },
        },
    }
    write(DATA/'worldgen/configured_feature/wild_dino_nest_patch.json', nest_feat)
    write(DATA/'worldgen/placed_feature/wild_dino_nest_patch.json', {
        'feature': rid('wild_dino_nest_patch'),
        'placement': [
            {'type': 'minecraft:rarity_filter', 'chance': 8},
            {'type': 'minecraft:in_square'},
            {'type': 'minecraft:heightmap', 'heightmap': 'WORLD_SURFACE_WG'},
            {'type': 'minecraft:biome'},
        ],
    })
    write(DATA/'neoforge/biome_modifier/wild_dino_nest_refuge.json', {
        'type': 'neoforge:add_features',
        'biomes': ['minecraft:mushroom_fields', 'minecraft:bamboo_jungle', 'minecraft:sparse_jungle', 'minecraft:old_growth_pine_taiga', 'minecraft:old_growth_spruce_taiga'],
        'features': rid('wild_dino_nest_patch'),
        'step': 'vegetal_decoration',
    })
    for era,biomes in BIOMES.items():
        coldEra=era=='ice_age_era';params=[]
        for i,(name,base) in enumerate(biomes.items()):
            b=vanilla('worldgen/biome/'+base)
            b['temperature']=-.85 if coldEra else .95
            if name=='meltwater_river':
                b['temperature_modifier']='frozen'  # Use vanilla frozen-ocean warm patches for fishing.
            b['downfall']=.9 if coldEra or name!='volcanic_highlands' else .16
            b['effects']['sky_color']=0xB3D9FB if coldEra else 0x88CFC6
            b['effects']['grass_color']=0x9FB7B2 if coldEra else 0x47854A
            apply_spawn_settings(b,name,coldEra,assign)
            sea='sea' in name;river='river' in name
            veg=[f for f in b['features'][9] if not any(tok in f for tok in VANILLA_VEG_STRIP)]
            veg.extend(rid(feat) for feat in sorted(ERA_FLORA[name]))
            if not sea and not river:
                veg.append(rid('wild_dino_nest_patch'))
            b['features'][9]=veg
            b['features'][6].append(rid('ice_age_fossil_ore' if coldEra else 'mesozoic_fossil_ore'))
            write(DATA/f'worldgen/biome/{name}.json',b)
            terrain={'temperature':0,'humidity':0,'continentalness':[-1.2,-.22] if sea else [-.18,1.1],'erosion':0,'weirdness':0,'depth':0,'offset':0}
            if river:terrain.update(weirdness=[-.075,.075],erosion=[-.9,1],continentalness=[-.22,.6])
            elif not sea:terrain.update(weirdness=[.12,1] if i%2 else [-1,-.12],humidity=(i%3-1)*.55,erosion=-.7 if 'highlands' in name or 'valley' in name else .33)
            params.append({'biome':rid(name),'parameters':terrain})
        settings=vanilla('worldgen/noise_settings/overworld')
        surf='minecraft:snow_block' if coldEra else rid('prehistoric_mud')
        match=[rid('ice_valley'),rid('mammoth_steppe')] if coldEra else [rid('paleo_marsh')]
        top={'type':'minecraft:condition','if_true':{'type':'minecraft:biome','biome_is':match},'then_run':{'type':'minecraft:condition','if_true':{'type':'minecraft:stone_depth','offset':0,'add_surface_depth':False,'secondary_depth_range':0,'surface_type':'floor'},'then_run':{'type':'minecraft:block','result_state':{'Name':surf}}}}
        settings['surface_rule']={'type':'minecraft:sequence','sequence':[top,settings['surface_rule']]}
        write(DATA/f'worldgen/noise_settings/{era}.json',settings)
        write(DATA/f'dimension/{era}.json',{'type':'minecraft:overworld','generator':{'type':'minecraft:noise','settings':rid(era),'biome_source':{'type':'minecraft:multi_noise','biomes':params}}})
    structure('era_volcano','prehistoric_volcano',[rid(k) for k in ('volcanic_highlands','cycad_lowlands')],17,65002,'beard_thin',-3)
    era_biomes = {
        'abandoned_research_station': ['fern_forest', 'cycad_lowlands'],
        'fossil_excavation_ruins': ['cycad_lowlands', 'volcanic_highlands', 'fern_forest'],
        'meteor_impact_crater': ['cycad_lowlands', 'volcanic_highlands'],
        'frozen_mammoth_cavern': ['ice_valley', 'mammoth_steppe', 'glacial_taiga'],
        'sunken_marine_lab': ['ammonite_sea', 'glacial_sea'],
        'ancient_amber_ziggurat': ['fern_forest', 'paleo_marsh', 'cycad_lowlands'],
        'ruined_aviary_biodome': ['fern_forest', 'cycad_lowlands'],
        'jurassic_gate_outpost': ['cycad_lowlands', 'fern_forest'],
        'mesozoic_dna_vault': ['fern_forest', 'cycad_lowlands', 'paleo_marsh'],
        'glacial_dna_outpost': ['mammoth_steppe', 'glacial_taiga', 'ice_valley'],
    }
    for n, extra in era_biomes.items():
        path=DATA/f'worldgen/structure/{n}.json';data=json.loads(path.read_bytes());data['biomes']=list(dict.fromkeys(data['biomes']+[rid(k) for k in extra]));write(path,data)
    tag=DATA/'tags/worldgen/structure/expedition_ruins.json';d=json.loads(tag.read_bytes())
    for sid in ('era_volcano','mesozoic_dna_vault','glacial_dna_outpost'):
        if rid(sid) not in d['values']:d['values'].append(rid(sid))
    write(tag,d)
if __name__=='__main__':generate()

