"""One 16px inventory family for each species. Entity textures are read-only."""
from pathlib import Path
import colorsys
import json
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
ICE = {'great_auk','haasts_eagle','passenger_pigeon','basilosaurus','stellers_sea_cow'}

# A helix ampoule, embryo tank, intact egg and hatchling in a split shell.
SHAPES = {
'dna': """
..KKKKKKKK
.KXHHllllSK
.KlrrrroosK
..KKKKKKKK
..KX1tt2cK
..KH21t1cK
..Kx111tcK
..KHt12tcK
..KX1tt1cK
..KH21t1cK
..Kx111tcK
..KHt12tcK
..KX1tt1cK
..KlxcccsK
...KSSssK
....KKKK
""",
'embryo': """
..KKKKKKKKKK
.KXHHHlllSSsK
.KlrrrroosssK
..KKKKKKKKKK
.KXxcttttttcK
.KHcKKKKtttcK
.KXK1112KttcK
.KxK1K22KttcK
.KcK2232Kt1cK
.KctKK32K12cK
.KctttK2223cK
.KxccttKKKtcK
..KKKKKKKKKK
.KHlllSSSrrsK
.KSSsssssssdK
..KKKKKKKKKK
""",
'egg': """
.....KKKK
....K1112K
...K1X1122K
...KX11222K
..K11122223K
..K11222223K
.K1122222223K
.K1222222223K
.K1222222233K
.K2222222233K
.K2222222333K
..K22223333K
..K33333334K
...K444444K
....KKKKKK
""",
'spawn_egg': """
.....KKKKK
....K11112K
...K1222222K
..KK22XK222K
.K1122KK223K
K12K2222233K
K333333K223K
.KKKKKK2223K
..K1K.K1K23KK
..K11K12K2K1K
..K212224222K
..K222442233K
...K3222233K
...K3333334K
....KrooooK
.....KKKKK
"""
}
# Pigment clusters follow shell contours. Distinct hatchling profiles.
SPOTS = [
 ((5,4),(6,4),(5,5),(9,7),(10,7),(9,8),(4,10),(5,10)),
 ((8,3),(9,3),(7,4),(6,5),(5,6),(4,7),(3,7),(8,10),(8,9)),
 ((4,6),(5,6),(6,7),(7,7),(8,6),(9,6),(10,5),(6,10),(7,10)),
 ((5,3),(6,3),(6,4),(7,5),(8,5),(9,5),(4,8),(4,9),(5,9)),
 ((8,4),(9,4),(8,5),(3,8),(4,8),(5,8),(5,9),(9,10),(10,9))
]

def blend(a,b,t):
    return tuple(round(x*(1-t)+y*t) for x,y in zip(a,b))

def palette(sp):
    src=ROOT/sp['sources']['textures']['male']
    if not src.exists():
        src=ROOT/'src/generated/resources/assets/dinoworld'/sp['assets']['textures']['male']
    with Image.open(src) as im:
        colors=im.convert('RGBA').getcolors(im.width*im.height)
    swatches=sorted(((n,c[:3]) for n,c in colors if c[3]>128 and 40<sum(c[:3])<710),reverse=True)
    base=swatches[0][1]
    accent=max(swatches[:100],key=lambda p:(max(p[1])-min(p[1]))*p[0]**0.12)[1]
    h,s,v=colorsys.rgb_to_hsv(*(c/255 for c in blend(base,accent,.40)))
    ice=sp['group'] in ('CenozoicMammalAI','FlightlessBirdAI') or sp['id'] in ICE
    hybrid=bool(sp['hybrid'])
    rim,edge=('e3a3ff','8549c2') if hybrid else ('acf6ff','3888da') if ice else ('ffe792','cd8634')
    if hybrid:
        h=.73+(h-.5)*.18
    elif s<.10:
        h=.55 if ice or sp['habitat']=='water' else .09
    body=tuple(round(255*c) for c in colorsys.hsv_to_rgb(h,max(.25,min(.85,s*1.3)),.49+v*.44))
    light=blend(body,(255,248,206),.56)
    dark=blend(body,(25,17,39),.45)
    shade=blend(body,(20,15,33),.72)
    mark=blend(accent,(34,22,39),.52)
    return dict(zip('12345ro',[light,body,dark,shade,mark,tuple(bytes.fromhex(rim)),tuple(bytes.fromhex(edge))]))

def render(sp,colors):
    inks={k:tuple(bytes.fromhex(v)) for k,v in colors.items()}
    inks.update(palette(sp))
    group=sp['group']
    sid=sp['id']
    for kind,template in SHAPES.items():
        rows=template.split()
        im=Image.new('RGBA',(16,16))
        def put(x,y,c):
            im.putpixel((x+1,y),(*inks[c],255))
        for y,row in enumerate(rows):
            for x,c in enumerate(row):
                if c!='.': put(x,y,c)
        if kind=='egg':
            for x,y in SPOTS[sum(sid.encode())%len(SPOTS)]:
                put(x,y,'5')
            if sp['hybrid']:
                for x,y in ((6,8),(7,8),(7,9)):put(x,y,'r')
        if kind=='spawn_egg':
            def stamp(x,y,rows):
                for dy,line in enumerate(rows.split()):
                    for dx,c in enumerate(line):
                        if c=='.':
                            im.putpixel((x+1+dx,y+dy),(0,0,0,0))
                        elif c!='-':
                            put(x+dx,y+dy,c)
            if group=='CarnivoreLandAI':
                for x in (2,5):put(x,6,'W')
            elif group in ('FlyingCreatureAI','FlightlessBirdAI'):
                for x,y in ((0,5),(1,4),(1,5),(2,4),(2,5)):put(x,y,'G')
            elif group=='CenozoicMammalAI':
                for x,y,c in ((9,1,'K'),(10,0,'K'),(11,0,'K'),(11,1,'K'),(10,1,'1'),(10,2,'3'),(3,5,'K')):put(x,y,c)
            elif group=='HerbivoreLandAI':
                for x,y,c in ((10,1,'W'),(11,0,'W'),(12,0,'K'),(11,1,'B'),(12,1,'K'),(11,2,'K'),(3,3,'W')):put(x,y,c)
            elif group=='AquaticSwimAI':
                for x,y in ((9,4),(10,5),(9,6)):put(x,y,'4')
            if sid in ('woolly_mammoth','mastodon','palaeoloxodon','deinotherium','mammotherium'):
                stamp(0,0,"....KKKKKK ...K111112K ..K11222222K .K1222XK223K .K1222KK223K .K122222233K .K12KWK2233K .K12KWKK223K .K12WBK .K1WBK K21KK KK3K")
            elif sid in ('triceratops','stegoceratops','monostegotops','pachyrhinosaurus','protoceratops'):
                stamp(1,0,"..WK..KKKKKK ..KBKK12212K ...KB122233K .WKK2XK2232K .K1K2KK2233K")
            elif sid in ('megalodon','hammerhead_shark','helicoprion','stethacanthus'):
                stamp(0,0,".......KKK ...KKKK11K ..K1112222K .K1122XK222K K11222KK223K KXHHHHHHH23K .KWKWKWK223K ..KWWWW2223K")
            elif sid in ('stegosaurus','spinosaurus','spinoraptor','dimetrodon','priotrodon','ankylosaurus','ankylodocus'):
                stamp(9,0,"KK.K K2K1K -211K --1K --2KK --21K --2K")
            elif sid in ('brachiosaurus','diplodocus','argentinosaurus','apatosaurus','mamenchisaurus','patagotitan'):
                stamp(0,0,"...KKKKKK ..K111112K .K122XK22K K1122KK23K K2K222223K K333KK123K .KKK.K123K .....K123K")
            elif sid in ('velociraptor','pyroraptor','utahraptor','deinonychus','indoraptor','troodon'):
                stamp(8,0,"KKKKKK 2113K 222KK 22221K ---KK")
            elif group in ('FlyingCreatureAI','FlightlessBirdAI') and sid!='meganeura':
                stamp(0,3,"...KK2 ..KFGG .KFGGG KGGggg KKKKKK")
            elif sid in ('smilodon','cave_lion','thylacine','dire_wolf'):
                stamp(1,4,"K122 K222 KWKK .WK")
            elif sid in ('trilobite','anomalocaris','hallucigenia','eurypterus','pulmonoscorpius','arthropleura','jaekelopterus','meganeura'):
                stamp(0,0,".K..K ..K.K ..K2K .K122XKK K22XK22K K22KK222 .K322222 K2K2KKK .K.K")
        yield kind,im

def save_species(asset,colors):
    species=json.loads((ROOT/'docs/all_127_species_manifest.json').read_bytes())
    for sp in species:
        for kind,icon in render(sp,colors):
            dest=asset/'textures/item'/kind
            dest.mkdir(parents=True,exist_ok=True)
            icon.save(dest/f"{sp['id']}_{kind}.png")
