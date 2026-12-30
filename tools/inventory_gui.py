"""Generate GUI-only sprites for items whose world model is three dimensional."""
from pathlib import Path
import json
from PIL import Image
from inventory_pixels import COLORS

ROOT = Path(__file__).resolve().parents[1] / 'src/generated/resources'
ASSET = ROOT / 'assets/dinoworld'
ICONS = {}


def stamp(name, pattern, shades=()):
    rows = pattern.split()
    w = max(map(len, rows))
    assert w <= 16 and len(rows) <= 16, name
    ink = dict(COLORS, **{str(i): rgb for i, rgb in enumerate(shades)})
    canvas = Image.new('RGBA', (16, 16))
    for y, row in enumerate(rows, (16-len(rows))//2):
        for x, c in enumerate(row, (16-w)//2):
            if c != '.':
                canvas.putpixel((x, y), (*bytes.fromhex(ink[c]), 255))
    assert name not in ICONS
    ICONS[name] = canvas


def equipment():
    stamp('dinosaur_bone_sword', """
.............KKK
............KWWK
...........KWFBK
..........KWFBbK
.........KWFBbK
........KWFBbK
.......KWFBbK
..KK..KWFBbK
..KWKKWFBbK
..KBFKFBbK
...KbBKKK
...KaBFBKK
..KmKKbBBK
.KaK..KKKK
KWBK
KKK
""")
    stamp('dinosaur_bone_spear', """
..............KK
............KKWK
...........KWWFK
.........KKWWFBK
.........KWWFBBK
.........KFFbBK.
........KGaBBK..
.......KGaKKK...
......KvmK......
.....KvmK.......
....KGmK........
...KvmK.........
..KvmK..........
.KGmK...........
KvmK............
KK..............
""")
    stamp('scarab_greatsword', """
.............KTX
............KTCG
..........KXTsKG
.........KXCsKGF
........KTCsKGFK
.......KTCsKGFK
......KTCsKGFK
.T..KXTCsKGFK
.KC.KcCsKGFK
..cTTKsKGFGK
.TCCTGKKggK
..KcCGFg.GK
.KcKmKGg..G
.KmK.KG.G
KCsK..G
.TG
""")
    stamp('abyssal_echo_greatsword', """
.............W..
...........KsB.W
.........KBsK.BK
.........KsKTKsK
.......KBsKCTsK
.......KsKTCsWB
.W...KBsKXtsK
.BK..KsKTCsWB
.KcKKsKXtsK
..KcKCTKsWB
.WKCTXCKK
...KCTKcK
..KBKK.KcK
.KmK...WKB
KCTK.....W
.TK
""")
    for name,colors in [('basic_tranq_rifle',('91d87a','38745b','bf743e','6c3c26')),
                        ('apex_tranq_rifle',('f2acff','8657db','727490','36334c'))]:
        stamp(name, """
..............KK
.............KlK
............KsK
.......KK..KlK
......K0sKKsK
.....KsKKlSK
....KsKKH2K
....KKl21K3K
...Kl001K.K
..Ksl11KSK
.K23sKKKK
K22K3K
K23KK
K3K
KK
""", colors)
    for name,colors in [('tranq_dart',('a5ef51','438939')),('apex_tranq_dart',('ffaaff','913adc'))]:
        stamp(name, """
................
................
.............H..
............l...
...........s....
.........KK.....
........KX0K....
....K..KX01K....
.....KlK01K.....
......KssK......
.....KlKlK......
..K.KsK..K......
...KsK..........
....K...........
................
................
""", colors)
    stamp('dino_cryo_pod', """
....KKKKKK
..KKXHlllSKK
.KHlSSCCSSlsK
.KsKttttttKsK
.KlcXTTCctcSK
.KlcTXtTTtcSK
.KlcXtcTttcSK
.KlcXtCTCtcSK
.KlcXCTTTccSK
.KlcTTCCcccSK
.KsKttttttKsK
.KHlSSCCSSlsK
..KKSSssssKK
....KKKKKK
""")
    stamp('paleo_binoculars', """
...KKKK..KKKK
..KlSSsKKlSSsK
..KssssKKssssK
.KlSsdslSsssdK
.KSSssdKKSSssdK
KKKKKKKssKKKKKK
KlHHlSKKKlHHlSK
KSTTcsKdKSTTcsK
KsTctdK.KsTctdK
KstttdK.KstttdK
.KsssK...KsssK
..KKK.....KKK
""")


def lab():
    stamp('dna_analyzer', """
..KKKKKKKKKK
.KXHHllllllSK
.KlKKKKKKKKSK
.KHKCTttTCKsK
.KHKtcTTctKsK
.KHKtCTTCtKsK
.KHKCTttTCKsK
.KlKKKKKKKKSK
KKHlllHlllHSKK
KXHHHHHllSSllK
KlKKKKKKsEEssK
KlSssssSsCCssK
KSSSSSSSSSSssK
.KddKKKKKKddK
""")
    stamp('archaeology_analyzer', """
..KKKKKKKKKKK
.KXHHlllllllsK
.KHsKKKKKKKssK
.KlsKFGgK..KsK
.KlsKKKKK..KsK
.KlsK.G.G..KsK
.KlsKKbbbbKKsK
.KlsKBFGFbKKsK
KKssKKKKKKKssKK
KXHHHHHllllllsK
KlSsGGsGssKdssK
KlSSssssssssssK
KSSSSSSSSSSsssK
.KKKKKKKKKKKKK
""")
    stamp('dna_splicer', """
..KKKKK.KKKKK
.KHlllSKHlllSK
.KsKKKsKsKKKsK
.KlKTCsKsPEKsK
.KlKCCsKsPRKsK
.KlKCTsKsRPKsK
.KsKKKsKsKKKsK
.KSHCslSlRsHsK
KKlsCcSKsRrssKK
KXllsCQQPRsllsK
KlssKKNNKKsslsK
KlSEsssssssESsK
KSSSSSSSSSSsssK
.KKKKKKKKKKKKK
""")
    stamp('egg_incubator', """
....KKKKKK
..KKHllllsKK
.KHXHHHHHHxlK
.KXcttttttccK
KXcttKKKKtttcK
KXctKWWBBKttcK
KTtKWWbFBBKtcK
KCtKFWFBBbKtcK
KCtKFBbBbbKtcK
KcttKbbbbKttcK
KssGGGGGGggssK
KXHHHHHlllllsK
KlssPPPsGsssSK
KSSSSSSSSSSssK
.KKKKKKKKKKKK
""")
    stamp('hybrid_splicing_chamber', """
..KKKKKKKKKK
.KlSSSNNSSSsK
KKssKKKKKKssKK
KlKnNnnnnNnKsK
KsKsXnqqnnQKdK
KlKnXnNNnnqKsK
KsKqXnqNNnqKdK
KlKqXnNNqnqKsK
KsKqXNNqnnqKdK
KlKqXnNNqnqKsK
KsKqnnqNNnqKdK
KlKQnnnnnnQKsK
KKssKKKKKKssKK
KHlllSNNSSllsK
KssGGssssGGssK
.KKKKKKKKKKKK
""".replace('q','d').replace('Q','s'))
    stamp('food_synthesizer', """
.KKKKKKKKKKKK
KXHHHHHHllllsK
KlsKKKKKKKKssK
KlsKehhEEhKssK
KlsKhEeEehKssK
KlsKhhEehhKssK
KlsKKKKKKKKssK
KXHHHHHHllllsK
KlsEEEslssssSK
KSSKKKKKKKKSSK
KlsKddGGddKssK
KlsKKKKKKKKssK
KSSSSSSSSSSssK
.KKKKKKKKKKKK
""")
    stamp('feeder', """
...KKKKKKKK
..KlHHHHHlsK
..KsEEEEeEsK
..KlKKKKKKsK
..KsKddddKsK
.KKKKKKKKKKKK
KXHllRPGeeHHsK
KlKPRPRRGEEesK
KlKKKKKKKKKKsK
KSSSSGGGGSSssK
KsssssddssssdK
.KKKKKKKKKKKK
""")
    stamp('time_machine', """
.....KKKK
...KKHllsKK
..KHTTCCCTsK
.KHTcttttcTsK
.KTCtTttttCcK
KHcttTttGttcsK
KlcttTXGtttcsK
KlcttttttttcsK
.KTCttttttCcK
.KsTCccccCTsK
..KsTCCCCTsK
.KKKKSSSSKKKK
KHllSSTTSSllsK
KssGGssssGGssK
.KKKKKKKKKKKK
""")

def exhibits():
    stamp('paleontologist_desk', """
..........KKK
..KKKK...KGgK
.KWFBBK...KmK
.KWFBbK..KKmK
KKKKKKKKKKKKKKK
KBUUUUUUmmmmmaK
KmmmmmmmmmaaaaK
KaKKKKKKKmmmmKK
KmK.....KmGGmaK
KmK.....KaaaaaK
KaK.....KmGGmaK
KKK.....KKKKKKK
""")
    stamp('fossil_display_pedestal', """
..KKKKKKKKKK
.KXTTTTTTTTcK
.KTtKBFFBKtcK
.KTtKFWbbKtcK
.KTtKBBFBKtcK
.KTtKbbbbKtcK
.KTctKKKKctcK
KKHHHHHHHllsKK
KllSSSSSSSSssK
.KsGGGGGGGGsK
.KsSssssssSsK
KHHlllllllSSsK
KKKKKKKKKKKKKK
""")
    stamp('mammoth_tusk_trophy', """
.......KK
......KWBK
...KK.KWBK.KK
..KmKKKWFKKKmK
..KmavKFBKvamK
K.KaavKFBKvaaK
WKKavKFBbKvaaK
KWKKKFFBKavvaK
KWFFFWBbKaaaK
.KBBBBbKaaaK
..KKKKKvaaK
.....KaaaK
......KKK
""")
    stamp('tyrant_skull_trophy', """
.......KKKKK
.....KKWWFBBK
..KKKWWFFKKBBK
.KWWWWFFKddKBK
KWFbFFFBKKKBbK
KFBFFBBbBBbbK
KbbbKKKKKKKK
.KWKFKBKFKbK
..K.K.K.K.bK
..W.W.W.KBbK
.KBFBFBBbbK
..KKKKKKKK
""")
    stamp('electric_fence_post', """
....KKK
...KXPPK
...KRrrK
..KKKKKKK
.KHllSssSK
..KKlsKKK
...KlSK
...KGGK
...KssK
...KGGK
...KssK
...KlsK
...KlsK
..KKssKK
.KlSSsssK
.KKKKKKKK
""")
    stamp('ancient_trap_plate', """
......KKKK
....KKllSSKK
..KKlSSGGSSsKK
KKlSSGGssGGSSsKK
KlSSSssGGssSSssK
KssSSSSssSSSssdK
.KKssSSSSSssdKK
...KKssSssdKK
.....KKsdKK
.......KK
""")
    stamp('wild_dino_nest', """
....KKK..KKK
...KWWBKKBWBK
..KWFWBKBWFBK
.KKWFBKBKBbbKK
KGBbKBWFBKBGmaK
KammKUFBbKammvK
.KBGmaKKKmUBvK
.KmmUBBmmmaavK
..KavmmUUamvK
...KKvaavvKK
.....KKKKK
""")
    stamp('brood_nest', """
..KK.......KK
.KGGKKKKKKKGmK
KmUmvvvvaammmaK
KmamvaavvavmvaK
KGBmmvvvvmaGBaK
KammmUBBmmammvK
.KBGmaammmUBvK
.KmmUBBmmmaavK
..KavmmUUamvK
...KKvaavvKK
.....KKKKK
""")


def plants():
    sprites = {
        'fern': """
...222
..20012...222
.2012212.20012
.21.212.201.12
..12.2..212.2
..12..22.21
.212..12.12
..212.12.12.02
.2.11212.12012
.01221122112
..201211112.12
...2221122012
.....2212122
......2122
.......22
""",
        'frond': """
......02
...02.12.02
...0111212
.02.21122.02
.20122122012
...2011122
.02..212.02
.2012212012
...2011122
..02.212.02
..201212012
....21112
.....212
......12
......22
""",
        'stalk': """
......33
...3..12..3
...11212212
....221222
.3..2.12.2..3
.12.121212.12
..2122122212
...22.12.22
...12.12.12
.01212121212
..221212122
....22122
.....212
......12
......22
""",
        'kelp': """
.......02
......012
...02.12
...212212
....21112.02
.....212.012
...02.12112
...2121122
.02.2112..02
.012.212.012
..212212012
...2011112
....22212
......212
.......22
""",
        'broad': """
......02
.....0012
...020112.02
..00121120112
..20121121112
...211212112
.02.2212122
.012..12..02
.201121220112
..2012121112
....2112122
.....212
.....22
""",
        'mat': """
...02..02..02
.0212.012.0122
.012201121112
.2112112112202
02111212111212
.222212112222
....222222
""",
    }
    groups = {
        'fern':'osmunda dicksonia fern_meadow',
        'frond':'neuropteris pecopteris tempskya cladoxylon',
        'stalk':'calamites cooksonia equisetum psilophyton rhynia',
        'kelp':'ancient_kelp archaefructus',
        'broad':'pachypteris sagenopteris sanmiguelia',
        'mat':'ancient_moss',
    }
    for kind, ids in groups.items():
        for i, name in enumerate(ids.split()):
            motif=sprites[kind]
            if i%2:
                motif=' '.join(r.ljust(14,'.')[::-1] for r in motif.split())
            if name=='dicksonia':
                motif=' '.join(motif.split()[:10]+['.....KUBmK','.....KmmvK','.....KUBmK','.....KmmvK','.....KaaaK'])
            if name=='fern_meadow':
                motif=' '.join(motif.split()[:10]+['....222222'])
            if name=='archaefructus':
                motif='.....WWP '+'....PFGWP '+' '.join(motif.split()[1:])
            stamp(name,motif,[('bde959','62a135','245234','f8bd55'),
                              ('74e492','349965','154335','dc833d'),
                              ('d4ed77','89b53d','355327','eb9f42'),
                              ('95d567','549442','213e27','fbd665'),
                              ('b7d273','879b4d','33422c','c8e897')][i])


def trees():
    for path in sorted((ASSET/'models/item').glob('*_sapling.json')):
        tree=path.stem.removesuffix('_sapling')
        def shades(part):
            with Image.open(ASSET/f'textures/block/{tree}_{part}.png') as im:
                rgba=im.convert('RGBA')
                pixels=sorted((c[:3] for x in range(im.width) for y in range(im.height)
                               if (c := rgba.getpixel((x,y)))[3]>128),key=sum)
            return [bytes(max(10,min(255,int(v*factor))) for v in pixels[int((len(pixels)-1)*q)]).hex()
                    for q,factor in [(0.88,1.32),(0.55,1.05),(0.12,.78)]]
        leaves=shades('leaves')
        bark=shades('log')
        stamp(tree+'_sapling', """
......22
.....2002
...22001122
..2001121012
.20111211112
..212141222
.22012421022
2011224210112
2112124211212
.22224442222
.....345
....23452
....23452
...245.452
""",leaves+bark)
        stamp(tree+'_log', """
....KKKKKK
..KK666777KK
.K6678888777K
K667876678877K
K678677776887K
K017888888721K
K011777777211K
K120111211201K
K121012210201K
K021012210211K
K010112011210K
K021112010210K
.K2211201221K
..KK211222KK
....KKKKKK
""",bark+leaves+shades('log_top'))
        stamp(tree+'_planks', """
.KKKKKKKKKKKK
K000000200000K
K110111211011K
K222222222222K
K000200000000K
K111211101111K
K222222222222K
K000000000200K
K110111011211K
K222222222222K
K000020000000K
K111121101111K
.KKKKKKKKKKKK
""",shades('planks'))
        # Williamsonia and Cycadeoidea share the same world foliage.
        foliage = """
.2222.2222222
20010200110112
21011211021112
21221121221022
.2012120112212
21011221010112
21022111221222
22201122011212
20111201112112
21021121122012
21221222201212
.2112012112122
.221112112222
..2222.2222
"""
        if tree == 'cycadeoidea':
            foliage=' '.join(r.ljust(14,'.')[::-1] for r in foliage.split())
        stamp(tree+'_leaves',foliage,leaves)

def masonry():
    rock = """
..KKKKKKKKKK
.K0011001111K
K010011110111K
K101112111211K
K111121201112K
K112111110112K
K121100111211K
K111001211112K
K110111112212K
K111221111112K
K101111011122K
K111121111222K
.K2222222222K
..KKKKKKKKKK
"""
    for name, colors in {
        'volcanic_ash':'958b82 6b6668 484148',
        'prehistoric_mud':'766166 473e42 2f2525',
        'permafrost_dirt':'d9f5ff 806553 403c44',
        'meteorite_rock':'ff9840 413339 231f31',
        'volcanic_basalt':'545361 353445 242331',
    }.items():
        pattern=rock
        if name=='permafrost_dirt':
            pattern=pattern.replace('K010011110111K','K0x00000x0000K').replace('K101112111211K','Kx000xx000x00K')
        if name=='volcanic_basalt':
            pattern=' '.join(rock.split()[:2]+['K012011210212K','K011011211212K','K211021210112K']*3+rock.split()[-3:])
        stamp(name,pattern,colors.split())
    for name, colors in {
        'mesozoic_fossil_ore':'a7a19a 79767a 48434b',
        'ice_age_fossil_ore':'a5adb9 797983 454559',
        'deepslate_mesozoic_fossil_ore':'636271 43404e 272430',
        'deepslate_ice_age_fossil_ore':'565d73 3f4154 222232',
        'permafrost_ice_age_fossil_ore':'edffff 97b3c1 606b7d',
    }.items():
        rows=rock.split()
        motif=['..3333.','.34..34','34.33.4','34..4.4','.344.34','..3334.']
        for y,line in enumerate(motif,4):
            row=list(rows[y])
            for x,c in enumerate(line,4):
                if c!='.':row[x]=c
            rows[y]=''.join(row)
        stamp(name,' '.join(rows),colors.split()+('defcff 3296cd' if 'ice_age' in name else 'ffebaf c38446').split())
    stamp('ancient_glacier_ice', """
.KKKKKKKKKKKK
KXTTTTXTTTTTCK
KTTHHXTTHHXTCK
KTHHXTTHHXTCCK
KTHXTTHHXTCCcK
KTXTTHHXTCCtcK
KTTTHHXTCCttcK
KTTHHXTCCttCCK
KTHHXTCCttCCCK
KTHXTCCttCCTCK
KTXTCCttCCTCcK
KTTCcttCCTCccK
KCCCCCCccccttK
.KKKKKKKKKKKK
""")
    for name, front in {
        'lab_floor_tile':'HllllSllllH lSSSSsSSSSl lSSSSsSSSSl lSSSSsSSSSl Sssssssssss lSSSSsSSSSl lSSSSsSSSSl lSSSSsSSSSl HllllSllllH',
        'lab_wall_panel':'XHHHHHHHHHl HlllllllllS HlllllllllS HlllllllllS HlllllllllS tcCCTTTCCct HlllllllllS HlllllllllS lSSSSSSSSSs',
        'lab_light_panel':'HlllllllllH lXTTTTTTTXl lTXXXXXXXTl lTXXXXXXXTl lTXXXXXXXTl lTXXXXXXXTl lTXXXXXXXTl lXTTTTTTTXl HlllllllllH',
        'containment_concrete':'SSSlSSSSlSS SSSSSSSSSlS SSssSSSSSSS SSSSSSlSSSS SlSSSSSSSSS SSSSSSSssSS SSSlSSSSSSS SSsSSSlSSSS SSSSSSSSsSS',
        'steel_catwalk_grate':'sSSSSSSSSSs S..s...s..S S..s...s..S sSSSSSSSSSs S..s...s..S sSSSSSSSSSs S..s...s..S S..s...s..S sSSSSSSSSSs',
        'reinforced_observation_glass':'T...X....XT ...XT...XT. ..XT...XT.. .XT...XT... XT...XT...X T...XT...XT ...XT...XT. ..XT...XT.. .XT...XT..T',
        'hazard_warning_block':'GGdddGGGddd GdddGGGdddG dddGGGdddGG ddGGGdddGGG dGGGdddGGGd GGGdddGGGdd GGdddGGGddd GdddGGGdddG dddGGGdddGG',
    }.items():
        stamp(name,' '.join(['KKKKKKKKKKKKKKK','KXHlllllllllHsK']+
                            ['Kl'+row+'sK' for row in front.split()]+
                            ['KSSsssssssssSsK','KKKKKKKKKKKKKKK']))


def generate():
    ICONS.clear()
    equipment()
    lab()
    exhibits()
    plants()
    trees()
    masonry()
    required={p.stem for p in (ASSET/'models/item').glob('*.json')
              if json.loads(p.read_bytes()).get('parent') not in ('minecraft:item/generated','minecraft:item/handheld')}
    # World-only blocks have legacy model files but no registered BlockItem.
    required -= {'mesozoic_gate','ice_age_gate','deep_dark_gate','frost_spike'}
    if required != ICONS.keys():
        raise ValueError(f'GUI model index mismatch: {required ^ ICONS.keys()}')
    tex=ASSET/'textures/item/inventory'
    models=ASSET/'models/item/inventory'
    tex.mkdir(exist_ok=True)
    models.mkdir(exist_ok=True)
    for name,icon in ICONS.items():
        icon.save(tex/(name+'.png'))
        model={'parent':'minecraft:item/generated','textures':{'layer0':'dinoworld:item/inventory/'+name}}
        (models/(name+'.json')).write_text(json.dumps(model,indent=2)+'\n',encoding='utf8',newline='\n')
    (ROOT/'dinoworld-inventory.txt').write_text('\n'.join(sorted(ICONS))+'\n',encoding='utf8',newline='\n')


if __name__=='__main__':
    generate()
