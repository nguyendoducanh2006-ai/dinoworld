"""Add missing sound tracks to the editable models and their GeckoLib exports.

Run from any directory with Python 3. Only sound tracks are edited. Authored
tracks take precedence. Ambiguous or conflicting edits are reported before writing.
"""
import json
import os
import re
import uuid
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / 'src/main/resources/assets/dinoworld'
PROFILES = {
    'giant_predator': 't_rex allosaurus carnotaurus giganotosaurus megalosaurus metriacanthosaurus monolophosaurus ostafrikasaurus yutyrannus yudon indominus_rex pachygalosaurus priotrodon',
    'fish_hunter': 'spinosaurus baryonyx suchomimus spinoraptor',
    'raptor': 'compsognathus velociraptor deinonychus utahraptor pyroraptor troodon carnoraptor indoraptor dilophosaurus',
    'longneck': 'argentinosaurus brachiosaurus diplodocus ankylodocus apatosaurus mamenchisaurus patagotitan',
    'armored': 'ankylosaurus kentrosaurus stegosaurus glyptodon',
    'horned': 'triceratops pachyrhinosaurus protoceratops monostegotops stegoceratops pachycephalosaurus',
    'grazer': 'therizinosaurus iguanodon maiasaura parasauralophus megatherium',
    'fur_predator': 'andrewsarchus arctodus_simus cave_bear cave_lion dire_wolf smilodon thylacine',
    'ungulate': 'aurochs elasmotherium indricoceros macrauchenia megaloceros paraceratherium toxodon woolly_rhinoceros quagga javan_rhinoceros',
    'elephant': 'deinotherium mastodon palaeoloxodon mammotherium woolly_mammoth',
    'membrane': 'dimorphodon dsungaripterus metriaphodon pteranodon pterodactylus quetzalcoatlus suchoripterus',
    'feather': 'archaeopteryx haasts_eagle passenger_pigeon great_auk dodo aepyornis dinornis',
    'marsh': 'deinosuchus sarcosuchus koolasaurus ostaposaurus koolasuchus microposaurus prionosuchus dimetrodon',
    'fish': 'alligator_gar arapaima arowana coelacanth goliath_tigerfish redtail_catfish sturgeon hammerhead_shark helicoprion megalodon sawfish stethacanthus dunkleosteus giant_stingray diplocaulus tiktaalik',
    'flipper': 'archelon megarchelon dunkleosaurus elasmosaurus plesiosaurus liopleurodon mosasaurus ichthyosaurus basilosaurus stellers_sea_cow',
    'insect': 'meganeura arthropleura pulmonoscorpius',
    'sea_joint': 'jaekelopterus anomalocaris eurypterus hallucigenia trilobite',
    'snake': 'titanoboa',
}
FAMILY = {s: p for p, names in PROFILES.items() for s in names.split()}
WET = {'fish', 'flipper', 'sea_joint'}
VOICES = {
    'giant_predator':'roar', 'fish_hunter':'rasp', 'raptor':'chirp',
    'longneck':'resonance', 'armored':'grunt', 'horned':'bellow',
    'grazer':'resonance','fur_predator':'growl','ungulate':'bellow',
    'elephant':'trumpet','membrane':'screech','feather':'chirp','marsh':'rumble',
}
INTENTS = {
    'rest':'idle sit sleep stand_idle bask bask_gape ambush_wait knockout camouflage_crouch',
    'step':'walk run charge charge_bullrush ram_charge ram hop_scurry stalk_crouch stalk_quad climb walk_seafloor mudflat_pushup',
    'swim':'swim swim_fast swim_underwater turn_left turn_right hammer_sweep sand_scan boomerang_glide headstand_drift',
    'surface':'breach_leap dolphin_spin_jump surface_leap_snap',
    'wing':'fly fly_fast glide dive hover takeoff land attack_swoop dive_swoop dart_dodge',
    'food':'eat eat_canopy eat_tree eat_swallow drink',
    'voice':'roar bellow bellow_roar trumpet howl call speak curious_chirp whale_song rear_hiss echo_click',
    'bite':'attack attack_bite attack_hatchet_bite attack_nip attack_beak_bite attack_saber_bite attack_savage_bite attack_strike side_snap crushing_snap fish_lunge surface_snap neck_coil_strike neck_strike coil_strike',
    'grab':'attack_grab attack_grab_shake fang_thrash',
    'suck':'air_gulp whisker_gulp benthic_vacuum',
    'claw':'attack_claw_slash attack_claw_swipe attack_paw_swipe attack_slash attack_slash_right attack_slash_left attack_sickle_kick attack_thumb_stab attack_kick attack_sting',
    'head':'attack_headbutt attack_boss_ram attack_horn_ram attack_gore attack_horn_gore attack_horn_toss attack_tusk_gore attack_antler_gore attack_antler_clash',
    'tail':'tail_whip attack_tail_sweep attack_tail_right attack_tail_left attack_thagomizer attack_whip_tail attack_club_right attack_club_left attack_club_smash attack_mace_right attack_mace_left attack_telson_whip attack_tail_sting',
    'watercut':'attack_saw_slash buzzsaw_slice',
    'spin':'barrel_roll death_roll shell_ram_spin',
    'jump':'pounce_leap leap jump_leap',
    'display':'threat_display threaten threat threat_gape threat_headshake intimidate frill_display frill_threat display feather_display sail_display sail_threat antler_display anvil_threat dome_display alert_scan',
    'posture':'stand_up rear_stand bipedal_rear rear_threat armor_hunker defend_hunker shell_hunker coil_defend coil_rest',
    'slither':'slither slither_fast turn_coil constrict_wrap',
    'dig':'burrow burrow_dig sand_bury sand_dig nest_tend',
    'trunk':'trunk_sweep trunk_slam snow_sweep',
    'pincer':'attack_pincer attack_pincer_lunge',
    'stomp':'attack_stomp ram_windup',
    'other':'tongue_flick death ambush_submerge venom_spit beached',
}
INTENT = {k: kind for kind, names in INTENTS.items() for k in names.split()}

# Individual cuts in seconds on the authored timelines. The last two values
# set gain and playback pitch relative to the shared recording.
SPECIAL_CUES = {
    'attack_peck': [('air', .36, .24, 1.15), ('beak', .55, .67, 1)],
    'peck_bite': [('beak', .55, .62, 1.08)],
    'browse_high': [('leaf', 1.40, .45, .94)],
    'attack_grasp': [('water_cut', .34, .38, 1.05), ('wet_snap', .60, .5, 1.2)],
    'ambush_hover': [('water_drift', 1.35, .09, .96)],
    'threat_spread': [('water_push', .43, .34, 1.1)],
    'attack_tail_whip': [('whip', .66, .82, .91)],
    'neck_sweep': [('air', .72, .53, .76)],
    'wing_flap_happy': [('feather', .27, .49, 1.04), ('feather', .97, .44, 1.1)],
    'preen': [('ruffle', .63, .27, 1.18)],
    'burrow_hide': [('silt', .2, .09, .92)],
    'telson_strike': [('water_cut', .49, .57, 1.1)],
    'paddle_burst': [('paddle', .27, .67, 1.18)],
    'attack_pinch': [('clack', .55, .53, .87)],
    'molt_flex': [('scale', 1.12, .20, .82)],
    'attack_talon_strike': [('feather', .24, .57, .89), ('claw', .47, .72, 1.04)],
    'spine_bristle': [('water_drift', .5, .13, 1.20)],
    'neck_probe': [('water_drift', .57, .13, 1.12)],
    'curl_defense': [('silt', .18, .08, 1.02)],
    'sponge_graze': [('suction', .65, .20, 1.29)],
    'snort_call': [('snort', .47, .84, .85)],
    'mud_wallow': [('mud', .93, .62, .78), ('mud', 2.95, .53, .85)],
    'flock_dart': [('feather', .09, .47, 1.22), ('air', .49, .34, 1.17)],
    'bark_call': [('grunt', .36, .75, 1.42), ('snort', 1.48, .34, 1.1)],
    'rear_up': [('hoof', .19, .45, .92), ('hoof', 2.06, .72, .89)],
    'gallop': [('hoof', .11, .55, 1.07), ('hoof', .24, .68, .98), ('hoof', .375, .81, .91)],
    'kelp_graze': [('chew', 1.20, .34, .78), ('suction', 2.64, .31, .87)],
    'surface_breathe': [('surface_out', .85, .38, .86), ('breath', 1.0, .82, .80)],
    'tail_slap': [('water_cut', .50, .43, .82), ('splash', .70, .87, .76)],
    'herd_call': [('resonance', .56, .56, .76)],
    'wide_yawn': [('breath', .68, .40, .88)],
    'bipedal_hop': [('paw', .13, .43, 1.08), ('paw', .90, .66, .97)],
    'defensive_curl': [('joint', .56, .25, .90), ('silt', 3.40, .16, 1)],
    'antenna_sweep': [('water_drift', .48, .09, 1.21)],
    'sand_scurry': [('silt', .10, .25, 1.23), ('silt', .40, .22, 1.16)],
    'spine_brace': [('joint', .43, .14, .95)],
}

def channel(clip, bone, prop='rotation', axis=0):
    frames = clip['bones'].get(bone, {}).get(prop, {})
    return sorted((float(t), v['vector'][axis]) for t, v in frames.items())

def extremes(points, maximum=True):
    sign = 1 if maximum else -1
    return [t for (_, a), (t, b), (_, c) in zip(points, points[1:], points[2:])
            if (b-a)*sign > 0 and (b-c)*sign >= 0]

def jaw_closures(clip):
    points = channel(clip,'jaw')
    if not points: return []
    span = max(v for _,v in points) - min(v for _,v in points)
    result = []
    for start in extremes(points):
        index = next(i for i,p in enumerate(points) if p[0] == start)
        end = index + 1
        while end+1 < len(points) and points[end+1][1] < points[end][1]:
            end += 1
        if points[index][1]-points[end][1] > max(3, span*.35):
            result.append(points[end][0])
    return result

def track(species, action, clip):
    family, length = FAMILY[species], clip['animation_length']
    wet = family in WET
    # Stable differences in delivery without separate copies of the shared samples.
    tuning = .92 + (sum(species.encode()) % 15)/100
    if species in ('argentinosaurus','t_rex','megalodon'): tuning=.85
    if species in ('compsognathus','pterodactylus'): tuning=1.14
    markers = {}
    def add(event, time, volume=.7, pitch=1):
        at=round(max(0, min(time, length-.025)),4)
        key=f'{at:.4f}'.rstrip('0').rstrip('.') or '0'
        if key in markers: raise ValueError(f'Overlapping cues: {species}/{action} at {key}')
        markers[key]={'effect':f'dinoworld:{event}|{volume:.2f}|{pitch:.3f}'}
    def at(event, fraction, volume=.7, pitch=1):
        add(event, fraction*length, volume, pitch)
    if action in SPECIAL_CUES:
        for sound, time, gain, pitch in SPECIAL_CUES[action]:
            add(sound, time, gain, pitch*tuning)
        return markers
    kind = INTENT[action]
    step = {
        'raptor':'step_light','membrane':'step_light','feather':'step_light','insect':'joint',
        'sea_joint':'silt','marsh':'mud','fish':'mud','fur_predator':'paw','ungulate':'hoof',
    }.get(family,'step_heavy')
    voice = VOICES.get(family,'hiss')
    voice = {'aepyornis':'rumble', 'dinornis':'resonance', 'dodo':'grunt',
             'passenger_pigeon':'resonance', 'haasts_eagle':'screech'}.get(species, voice)
    if species in ('aepyornis','dinornis','javan_rhinoceros'): step = 'step_heavy'
    if species=='anomalocaris' and action=='dive_swoop':
        at('water_cut', .40, .63, tuning)
        return markers
    if action=='attack_kick' and species in ('quagga','aepyornis','dinornis'):
        at('air', .42, .55, tuning)
        return markers
    if kind=='rest':
        event='water_drift' if wet else 'joint' if family=='insect' else 'scale' if family=='snake' else 'breath'
        at(event,.52,.08 if action in ('ambush_wait','sleep','camouflage_crouch') else .16,tuning)
    elif kind=='step':
        times=extremes(channel(clip,'body','position',1),False) or [length*.24,length*.74]
        fast=action in ('run','charge','ram_charge','ram','charge_bullrush')
        volume=.16 if action.startswith('stalk') else .8 if fast else .56
        for i,t in enumerate(times[:4]):
            add('scrape' if action=='climb' else step,t,volume,tuning*(1.04 if i%2 else 1))
    elif kind=='swim':
        soft=action in ('turn_left','turn_right','headstand_drift','boomerang_glide','sand_scan','hammer_sweep')
        at('water_drift' if soft else 'paddle' if family=='flipper' else 'water_push',.28,.16 if soft else .53,tuning)
        if action=='swim_fast': at('water_push',.78,.39,tuning*1.08)
    elif kind=='surface':
        at('surface_out',.12,.65,tuning)
        if action=='surface_leap_snap':at('snap',.48,.5,tuning)
        at('splash',.86,.85,tuning)
    elif kind=='wing':
        if family=='insect':
            if action in ('fly','fly_fast','hover'):add('buzz_'+action,0,.55,1)
            else:at('buzz_pass',.08,.54,1.1 if action=='dart_dodge' else 1)
        elif action in ('glide','dive','attack_swoop','dive_swoop'):
            at('air',.32,.18 if action=='glide' else .52,tuning)
        else:
            event='feather' if family=='feather' else 'membrane'
            at(event,.15 if action=='land' else .32,.72,tuning)
            if action=='land':at('paw',.72,.4,tuning)
            if action=='takeoff':at('paw',.08,.46,tuning)
    elif kind=='food':
        event='gulp' if action in ('drink','eat_swallow') else 'suction' if wet else 'leaf' if family in ('longneck','armored','horned','grazer','ungulate','elephant') else 'nibble' if family in ('feather','membrane','insect') else 'chew'
        if action=='eat' and species in ('aepyornis','dinornis'): event='leaf'
        if action=='eat' and species in ('haasts_eagle','great_auk','stellers_sea_cow'): event='chew'
        for i,t in enumerate((jaw_closures(clip) or [length*.54])[:3]):
            add(event,t,.46 if i==0 else .34,tuning)
    elif kind=='voice':
        event={'curious_chirp':'chirp','howl':'howl','whale_song':'song','rear_hiss':'hiss','echo_click':'click','trumpet':'trumpet','bellow_roar':'rumble','bellow':'bellow'}.get(action,voice)
        opens=extremes(channel(clip,'jaw'))
        if species=='velociraptor' and action=='call':
            add('chirp',.22,.75,1.04);add('chirp',.72,.59,.94)
        elif action=='echo_click':
            for f in (.22,.34,.61):at(event,f,.57,tuning)
        else:
            onset=max(.025,(opens[0] if opens else length*.36)-min(.26,length*.19))
            if species=='t_rex' and action=='roar':add('breath',.16,.52,.88);onset=.53;event='roar_long'
            add(event,onset,.55 if action=='speak' else .92,tuning)
    elif kind in ('bite','grab'):
        jaws=jaw_closures(clip)
        close=jaws[0] if jaws else length*.55
        if kind=='grab':close=min(close,length*.34)
        event='crush' if action=='crushing_snap' else 'wet_snap' if wet or action in ('surface_snap','fish_lunge') else 'beak' if action=='attack_beak_bite' or family in ('feather','membrane') else 'snap'
        add('water_push' if wet or action=='fish_lunge' else 'air',max(.02,close-min(.2,close*.6)),.45,tuning)
        add(event,close,.8,tuning)
        if kind=='grab':at('water_push' if wet else 'ruffle',.74,.61,tuning)
    elif kind=='suck':
        if action=='air_gulp':
            add('surface_out',.70,.27,tuning);add('gulp',.75,.76,tuning)
        else:at('suction',.37,.63,tuning)
    elif kind in ('claw','tail','head','watercut','pincer','stomp','trunk'):
        event={'claw':'claw','head':'rush','tail':'whip','watercut':'water_cut','pincer':'clack','stomp':'stomp','trunk':'brush'}[kind]
        if kind=='tail' and wet:event='water_cut'
        if 'club' in action or 'mace' in action:event='club'
        if action=='attack_antler_clash':event='antler'
        if action=='ram_windup':event='scrape'
        if action=='snow_sweep':event='snow'
        if action=='trunk_slam':event='club'
        if action=='attack_paw_swipe':event='ruffle'
        if action=='attack_sting':event='whip'
        at(event,.46 if kind not in ('stomp','pincer') else .55,.72,tuning)
        if action=='trunk_slam':add('stomp',.8,.83,tuning)
    elif kind=='spin':
        at('water_roll',.15,.75,tuning);at('water_push',.66,.52,tuning)
    elif kind=='jump':
        at(step,.12,.75,tuning);at('air',.42,.36,tuning)
    elif kind=='display':
        event='water_drift' if wet else 'joint' if family=='insect' else 'feather' if action in ('display','feather_display') else 'ruffle' if 'frill' in action or 'sail' in action else 'snort'
        at(event,.3,.48,tuning)
    elif kind=='posture':
        event='scale' if family in ('snake','armored','insect') or 'hunker' in action else 'water_drift' if wet else 'ruffle'
        at(event,.32,.27,tuning)
    elif kind=='slither':at('scale',.18,.58 if action=='slither_fast' else .36,tuning)
    elif kind=='dig':
        at('leaf' if action=='nest_tend' else 'silt' if wet else 'dig',.23,.61,tuning)
        at('silt' if wet else 'scrape',.66,.32,tuning)
    else:
        event={'tongue_flick':'tongue','death':'fall','ambush_submerge':'submerge','venom_spit':'spit','beached':'mud'}[action]
        at(event,.75 if action=='death' else .4,.10 if action=='tongue_flick' else .55,tuning)
    return dict(sorted(markers.items(), key=lambda x:float(x[0])))

def json_text(data):
    return json.dumps(data,indent=2,ensure_ascii=False)

def checked_insert(path, original, field, edits, expected):
    """Insert one property per clip without reserializing any existing geometry."""
    raw=original.decode('utf-8-sig')
    newline='\r\n' if '\r\n' in raw else '\n'
    pattern=re.compile(r'(?m)^( *)"'+field+r'": \{')
    index=0
    def replace(match):
        nonlocal index
        item=edits[index]; index+=1
        if item is None:return match[0]
        pad=match[1]
        inner=json_text(item)[1:-1].strip('\n')
        if field=='animators':
            return match[0]+newline+newline.join(pad+line for line in inner.splitlines())+','
        return newline.join(pad+line[2:] for line in inner.splitlines())+','+newline+match[0]
    updated=pattern.sub(replace,raw)
    if index!=len(edits) or json.loads(updated)!=expected:
        raise ValueError(f'Layout changed in {path}. Original file was preserved.')
    prefix=b'\xef\xbb\xbf' if original.startswith(b'\xef\xbb\xbf') else b''
    return prefix+updated.encode('utf8')

def editor_track(keys, model, bank, clip_name):
    keyframes=[]
    for i,(at,sound) in enumerate(keys.items()):
        event=sound['effect']; sid=event.split('|')[0].removeprefix('dinoworld:')
        variants=bank[sid]['sounds']
        sample=variants[i%len(variants)].split(':')[1]
        audio=ASSETS/'sounds'/(sample+'.ogg')
        if not audio.is_file():raise FileNotFoundError(audio)
        kfid=str(uuid.uuid5(uuid.NAMESPACE_URL,f'dinoworld/{clip_name}/{at}/{sid}'))
        keyframes.append({'channel':'sound','data_points':[{'effect':event,'file':Path(os.path.relpath(audio,model.parent)).as_posix()}],
                          'uuid':kfid,'time':float(at),'color':-1,'interpolation':'linear'})
    return {'name':'Effects','type':'effect','keyframes':keyframes}

def main():
    bank=json.loads((ASSETS/'sounds.json').read_bytes())
    pending=[];counts=Counter()
    for model in sorted((ROOT/'models').glob('*/*.bbmodel')):
        species=model.parent.name
        export=model.with_suffix('.animation.json')
        raw_model,raw_export=model.read_bytes(),export.read_bytes()
        native,game=json.loads(raw_model),json.loads(raw_export)
        native_by_name={a['name']:a for a in native['animations']}
        assert set(native_by_name)==set(game['animations'])
        game_edits=[]; model_edits={}
        for name,clip in game['animations'].items():
            action=name.rsplit('.',1)[-1];anim=native_by_name[name]['animators']
            raw_track=anim.get('effects',{}).get('keyframes',[])
            editor_keys={str(float(k['time'])):k['data_points'][0]['effect'] for k in raw_track if k['channel']=='sound'}
            keys=clip.get('sound_effects')
            if keys is None and editor_keys:keys={t:{'effect':e} for t,e in editor_keys.items()}
            if keys is None:keys=track(species,action,clip)
            if not keys:raise ValueError(f'Empty sound track: {name}')
            if editor_keys and editor_keys!={str(float(t)):k['effect'] for t,k in keys.items()}:
                raise ValueError(f'Conflicting sound tracks: {name}')
            if 'sound_effects' in clip:game_edits.append(None)
            else:
                clip['sound_effects']=keys;game_edits.append({'sound_effects':keys})
            if not editor_keys:
                if 'effects' in anim:raise ValueError(f'Existing non-sound effects require a merge: {name}')
                anim['effects']=editor_track(keys,model,bank,name);model_edits[name]={'effects':anim['effects']}
            counts['clips']+=1;counts['cues']+=len(keys)
        edits=[model_edits.get(a['name']) for a in native['animations']]
        for path,raw,field,changes,target in [(model,raw_model,'animators',edits,native),(export,raw_export,'bones',game_edits,game)]:
            if any(changes):pending.append((path,raw,checked_insert(path,raw,field,changes,target)))
        counts['species']+=1
    for path,original,updated in pending:
        if path.read_bytes()!=original:raise RuntimeError(f'Concurrent edit in {path}')
        tmp=path.with_suffix(path.suffix+'.audio.tmp')
        with tmp.open('xb') as output:output.write(updated)
        tmp.replace(path)
    print(dict(counts), 'updated files:',len(pending))

if __name__=='__main__':
    main()
