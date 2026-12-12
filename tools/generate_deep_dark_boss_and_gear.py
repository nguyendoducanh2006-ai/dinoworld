"""Generate Blockbench 3D models, GeckoLib boss geo/anim/textures, 3D sculpted armor textures, greatsword item models, loot tables, recipes, advancements, translations, and preview renders for Sculk Sovereign & Endgame Sets."""
import base64
from io import BytesIO
import json
from pathlib import Path
import random
import uuid
import numpy as np
from PIL import Image, ImageDraw

from sovereign_surface import DENSITY, blade_light, detail_face, luminous_part
from generate_expansion import ASSET, CONFIG, DATA, ROOT, rid, write, shaped
from generate_lab_art import (
    _model_quads,
    render_mc_block_model,
)


OUT_BB = ROOT / "models/deep_dark_boss"
OUT_BB.mkdir(parents=True, exist_ok=True)


def _uuid(seed: str) -> str:
    return str(uuid.uuid5(uuid.NAMESPACE_DNS, f"dinoworld.bossgear.{seed}"))


def _png_b64(im: Image.Image) -> str:
    buf = BytesIO()
    im.save(buf, format="PNG")
    return "data:image/png;base64," + base64.b64encode(buf.getvalue()).decode("ascii")


def save_png(path: Path, im: Image.Image):
    path.parent.mkdir(parents=True, exist_ok=True)
    im.save(path)


# ---------------------------------------------------------------------------
# 1. Sculk Sovereign GeckoLib 4 Geometry, Animations, Textures & .bbmodel
# ---------------------------------------------------------------------------

# Material ramps run from the contact shadow to the chipped highlight.
RAMPS = {
    'slate': '080d18 101828 1c2637 303b4b 475565 697a85',
    'vein': '070d18 10192b 1c2836 303b49 415561 667881',
    'black': '020309 070913 0b101c 131825 1b2231 34354a',
    'bone': '514443 807263 a99b82 d2c6a9 ece2c3 fff9df',
    'gold': '753115 b94b10 ec841a ffb839 ffe477 fff6bf',
    'ice': '104365 1d7695 42b6d9 83e2f8 c4faff f3ffff',
    'teal': '061325 0c2737 104055 136275 169796 49d5cb',
    'tip': '115263 128995 1cbbbe 42e2dc 94fff2 d3ffff',
    'core': '00667e 01a6be 11d4df 44fafa a6ffff f8ffff',
    'steel': '191826 2a283b 414156 565869 7b8292 acafbc',
    'wrap': '191220 241c27 382835 4f3d46 79605b a28265',
    'fire': '8e2712 d1450d f96f0d ffaa12 fff152 fffff0',
}
RAMPS = {k: [bytes.fromhex(c) for c in v.split()] for k, v in RAMPS.items()}


def paint_face(tex, glow, box, style, face, rng, exposed):
    """Draw a separate low-res relief for each plane. Keep fractures continuous."""
    u, v, w, h = box
    palette = RAMPS[style]
    def dot(x, y, level, ink=palette, lit=False):
        if 0 <= x < w and 0 <= y < h:
            rgba = (*ink[min(5, max(0, level))], 255)
            tex.putpixel((u+x, v+y), rgba)
            if lit:
                glow.putpixel((u+x, v+y), rgba)

    crystal = style in ('tip', 'ice', 'gold', 'core', 'fire')
    dim = int(face == 'down')
    mid = rng.uniform(.34, .66)
    for y in range(h):
        for x in range(w):
            a, b = (x+.5)/w, (y+.5)/h
            if crystal:
                ridge = mid + .32*(b-.5)
                k = (5 if abs(a-ridge) < .12 else 4 if a < ridge else 2)
                k += int(b < .2) - int(b > .8)
                if style == 'core':
                    k = (5 if abs(a-.5)+abs(b-.5) < .37 else 3 if a < .5 else 2)
                    k += int(exposed) - int(not exposed and tex.width == 512)
                elif style in ('ice','gold') and h >= 3:
                    k += int(b < .42) - int(a > .78 or b > .78)
            else:
                k = 3 + int(a+b < .72) - int(a+b > 1.35)
                if min(w,h) >= 4:
                    if y == 0 or x == 0:
                        k = 4 if x+y < .7*(w+h) else 3
                    if x == w-1 or y == h-1:
                        k = 1
                    if x+y < 2 or x+y > w+h-5:
                        k -= 1
            dot(x,y,k-dim,lit=style == 'core' or (style == 'tip' and b < .69))

    if style == 'fire' and h <= 3:
        for j in range(h):
            for i in range(w):
                dot(i,j,4 if i == w//2 and j == h//2 else 2 if j else 1)
    if crystal or min(w,h) < 3:
        return
    # Overlapping angular flakes with a bevel on the light-facing edge.
    for _ in range(w*h//19):
        x,y = rng.randrange(1,w-1),rng.randrange(1,h-1)
        reach = rng.randint(1, max(2,w//3))
        for i in range(min(w-1-x, reach)):
            j = y-i//3
            if 0 < j < h-1:
                dot(x+i,j,2-dim)
                dot(x+i,j-1,4-dim)
    if min(w,h) >= (3 if style == 'vein' else 5) and style in ('bone','vein','slate','teal'):
        vein = style == 'vein' and face in ('north','east','west')
        x = rng.randrange(1,w-1)
        for y in range(rng.randint(2,h-1)):
            if rng.random() < .46:
                x = max(1,min(w-2,x+rng.choice((-1,1))))
            dot(x+1,y,1 if vein else 4)
            if vein:
                dot(x,y,3 if y < h*.55 else 2, RAMPS['tip'], y < h*.55)
                if y == h//3:
                    for i in range(1, w//3+1):
                        dot(x+i,y+i//2,2,RAMPS['teal'])
            else:
                dot(x,y,1)


def net(x, y, z, u=0, v=0):
    return dict(west=(u,v+z,z,y), north=(u+z,v+z,x,y),
                east=(u+z+x,v+z,z,y), south=(u+2*z+x,v+z,x,y),
                up=(u+z,v,x,z), down=(u+z+x,v,x,z))


class Sculpture:
    """One set of boxes feeds the runtime mesh and its editable Blockbench file."""
    def __init__(self, name, size):
        self.name, self.size = name, size
        self.bones = {}
        self.parts = []

    def bone(self, name, parent=None, pivot=(0,0,0)):
        self.bones[name] = dict(name=name, pivot=pivot, cubes=[])
        if parent:
            self.bones[name]['parent'] = parent
        return name

    def box(self, group, style, x,y,z, w,h,d, rx=0,ry=0,rz=0):
        # Centred box, in model pixels. Geometry and UV spans are independent.
        spans = [max(1,round(t)) for t in (w,h,d)]
        c = dict(origin=[round(a-b/2,4) for a,b in zip((x,y,z),(w,h,d))], size=[w,h,d])
        if rx or ry or rz:
            c.update(pivot=[x,y,z],rotation=[rx,ry,rz])
        self.parts.append((group,c,spans,style))
        self.bones[group]['cubes'].append(c)

    def pack(self):
        width,height = self.size
        skyline = [0]*width
        def rect(part):
            x,y,z = part[2]
            return 2*(x+z), y+z
        for part in sorted(self.parts,key=lambda p:rect(p)[1],reverse=True):
            w,h = rect(part)
            v,u = min((max(skyline[i:i+w]),i) for i in range(width-w+1))
            assert v+h <= height, (self.name,v+h,height)
            skyline[u:u+w] = [v+h]*w
            part[1]['uv'] = [u,v]
        print(self.name, len(self.parts), 'cubes, UV rows:',max(skyline))

    def paint(self, exposed=False):
        gear = self.name != 'boss_sculk_sovereign'
        size = tuple(t*DENSITY for t in self.size) if gear else self.size
        img = Image.new('RGBA',size)
        glow = Image.new('RGBA',size)
        rng = random.Random(841)
        for group,c,spans,style in self.parts:
            for face,area in net(*spans,*c['uv']).items():
                if gear:
                    detail_face(img,area,group,c,style,face,rng,self.name.startswith("abyssal"))
                else:
                    paint_face(img,glow,area,style,face,rng,exposed)
        return img,glow

    def editable(self, tex, armor=False):
        groups,roots,elements = {},[],[]
        for name,b in self.bones.items():
            g = dict(name=name,origin=b['pivot'],uuid=_uuid(self.name+name),children=[])
            groups[name] = g
            (groups[b['parent']]['children'] if 'parent' in b else roots).append(g)
        for i,(name,c,spans,style) in enumerate(self.parts):
            lo = list(c['origin'])
            hi = [round(a+b,4) for a,b in zip(lo,c['size'])]
            pivot = c.get('pivot',self.bones[name]['pivot'])
            rot = c.get('rotation',[0,0,0])
            if armor:
                # Java Y points down, BB Y up. Armor data is local to the limb.
                ox,oy,oz = self.bones[name]['pivot']
                lo,hi = [ox+lo[0],oy-hi[1],oz+lo[2]],[ox+hi[0],oy-lo[1],oz+hi[2]]
                pivot = [(a+b)/2 for a,b in zip(lo,hi)]
                rot = [-rot[0],rot[1],-rot[2]]
            else:
                lo[0],hi[0] = -hi[0],-lo[0]
                pivot = [-pivot[0],*pivot[1:]]
                rot = [-rot[0],-rot[1],rot[2]]
            faces = {}
            for side,(u,v,w,h) in net(*spans,*c['uv']).items():
                uv = [u,v,u+w,v+h]
                if side == 'up':
                    uv = [u+w,v+h,u,v]
                if side == 'down':
                    uv = [u+w,v,u,v+h]
                faces[side] = dict(uv=[a*DENSITY for a in uv] if armor else uv,texture=0)
            uid = _uuid(f'{self.name}.{i}')
            elements.append(dict(name=f'{name}_{style}_{i}',type='cube',uuid=uid,
                origin=pivot,rotation=rot,faces=faces,box_uv=False,to=hi,**{'from':lo}))
            groups[name]['children'].append(uid)
        if not armor:
            for g in groups.values():
                g['origin'] = [-g['origin'][0],*g['origin'][1:]]
        write(OUT_BB / (self.name+'.bbmodel'), dict(
            meta=dict(format_version='4.10',model_format='free',box_uv=False),
            name=self.name,resolution=dict(width=tex.width,height=tex.height),
            elements=elements,outliner=roots,
            textures=[dict(name=self.name+'.png',id='0',source=_png_b64(tex))]))


def build_sculk_sovereign():
    m = Sculpture('boss_sculk_sovereign',(512,512))
    b,q = m.bone,m.box
    b('root')
    body = b('body','root',(0,34,5))
    chest = b('chest',body,(0,36,-4))
    neck = b('neck',chest,(0,40,-16))
    skull = b('head',neck,(0,48,-30))
    jaw = b('jaw',skull,(0,45,-32))
    q(body,'bone',0,32,3,20,17,27)
    q(body,'slate',0,39,4,23,14,29)
    q(chest,'black',0,35,-13,22,20,15,-8)
    q(chest,'vein',0,43,-11,24,10,17,-9)
    for i in range(3):
        z,y = -18-6*i,43+3.5*i
        q(neck,'bone',0,y-3,z,14,12,8,-28)
        q(neck,'vein' if i != 1 else 'slate',0,y+3,z,17,11,7,-28)
        q(neck,'teal',0,y+9,z+1,4,5,4,22)

    # Open-jawed skull. Recessed cavities are backed by a charcoal inner skull.
    q(skull,'black',0,51,-37,17,12,14)
    q(skull,'bone',0,52,-31,19,13,5)
    q(skull,'bone',0,57,-37,19,4,14,-5)
    q(skull,'bone',0,50,-46,13,9,12)
    q(skull,'bone',0,48,-54,12,7,7)
    q(skull,'bone',0,53,-51,6,4,14,-9)
    q(skull,'bone',0,55,-45,9,4,9,-12)
    q(skull,'bone',0,51,-58,4,5,2)
    q(jaw,'black',0,40,-44,11,3,23,20)
    q(jaw,'bone',0,34,-55,13,4,4,20)
    for x in (-3,-1,1,3):
        q(skull,'bone',x,43.7,-56.5,1,3,2,-8)
        q(jaw,'bone',x,36.5,-55.8,1,3,1,16)
    for side,s in [('right',1),('left',-1)]:
        q(skull,'bone',s*9,47,-38,4,4,15,4)
        q(skull,'bone',s*9,53,-42,3,9,3,-15)
        q(skull,'bone',s*9,57,-38,4,4,10,-12)
        q(skull,'bone',s*6,59,-39,4,3,8,-13)
        q(skull,'black',s*7,51,-46,2,5,5,-18)
        q(skull,'bone',s*7,47,-48,3,3,11)
        q(skull,'black',s*4,51,-57,3,3,3)
        q(skull,'bone',s*6,50,-55,2,5,4)
        q(jaw,'bone',s*8,43,-33,5,7,7,21)
        q(jaw,'bone',s*7,39,-42,4,5,16,21)
        q(jaw,'bone',s*5,35,-52,3,4,10,20)
        for i in range(7):
            z = -56+2.85*i
            x = s*(5+.32*i)
            length = (4,3,3,5,3,4,2)[i]
            q(skull,'bone',x,45-length/2,z,2,length,2,-8)
            q(skull,'bone',x,44.5-length,z+.4,1,2,1,-16)
            q(jaw,'bone',x,37+1.04*i,z+1,1,3,1,18)
        horn = b('antler_'+side,skull,(s*9,55,-33))
        for x,y,z,w,h,d,angle,style in [
            (11,56,-32,6,4,5,22,'black'),(15,58,-31,7,3,4,30,'teal'),
            (20,61,-30,7,3,3,24,'teal'),(23,65,-30,3,8,3,-9,'teal'),
            (23,70,-30,2,4,2,0,'tip'),(20,68,-30,5,2,2,-26,'teal'),
            (18,70,-30,2,4,2,8,'tip'),(26,63,-30,5,2,2,-32,'teal'),
            (28,61,-30,2,4,2,0,'tip'),(15,62,-32,2,7,2,9,'teal'),
            (15,66,-32,2,3,2,0,'tip'),(19,58,-30,2,5,2,0,'teal'),
            (19,55,-30,1,3,1,0,'tip')]:
            q(horn,style,s*x,y,z+.031*x+.019*y-1.8,w+1,h+1,d,0,0,-s*angle)

    # Broad sail; let the dorsal blades fan out over the hips.
    sail = b('sail',body,(0,45,2))
    for i,h in enumerate((7,12,17,21,23,21,18,13,8)):
        z = -14+4.7*i
        y = 44-max(0,i-3)*1.25
        t = (i-3)*5
        q(sail,'slate',0,y+h/2,z,5+int(i in (1,3,5,7)),h,5,t)
        q(sail,'teal',0,y+h-1,z+h*.007*t,4,6,4,t)
        q(sail,'tip',0,y+h+3,z+h*.009*t,3,4,3,t)
    core = b('echo_core',chest,(0,33,-22))
    for y,w,d in [(0,10,7),(3,7,6),(-3,7,6),(5,4,4),(-5,4,4),(7,2,2),(-7,2,2)]:
        q(core,'core',0,33+y,-22,w,3,d)
    q(core,'core',0,33,-25.45,7,7,3,0,0,45)
    q(core,'core',0,33,-26.4,4,4,2,0,0,45)
    for side,s in [('right',1),('left',-1)]:
        for i in range(6):
            z,y = -12+5.7*i,44-i*1.25
            q(body,'vein' if i in (0,3,5) else 'slate',s*10,y,z,7,10,6,12,0,-s*12)
            q(body,'teal',s*14,y+4,z,8,4,4,0,s*18,-s*34)
            q(body,'ice',s*17,y+6,z+1,3,2,2,0,s*18,-s*34)
            q(body,'teal',s*14,y-2,z+1,5,2,2,0,-s*22,0)
        ribs = b('ribcage_'+side,chest,(s*11,33,-13))
        for i in range(5):
            y = 41-4*i
            x = 11-abs(i-2)*.85
            q(ribs,'bone',s*x,y,-17,3,2,10,9,-s*9,0)
            q(ribs,'bone',s*(x-1),y-1,-23,3,2,6,9,s*39,0)
            q(ribs,'bone',s*(x-4),y-1.6,-26,6,2,3,0,s*10,s*9)
        arm = b('arm_'+side,chest,(s*14,40,-12))
        fore = b('forearm_'+side,arm,(s*18,26,-7))
        hand = b('hand_'+side,fore,(s*19,17,-21))
        q(arm,'bone',s*15,38,-13,8,7,8,15)
        q(arm,'bone',s*17,32,-10,6,14,6,22,0,s*13)
        q(arm,'teal',s*17,31,-10,7,3,7,22,0,s*13)
        q(fore,'bone',s*18,25,-10,7,8,9,38)
        q(fore,'vein',s*19,21,-15,8,8,12,34)
        q(fore,'slate',s*19,18,-20,7,7,5,32)
        q(fore,'teal',s*19,27,-11,4,9,4,35)
        q(hand,'slate',s*19,16,-23,9,5,7,25)
        for k in range(-1,2):
            x,z = s*(19+k*3.4),-28+abs(k)*2
            q(hand,'black',x,14,z+2,3,4,7,30,k*8)
            q(hand,'bone',x,11,z-2,2,3,6,48)
            q(hand,'ice',x,8,z-4,2,4,2,-8)
            q(hand,'tip',x,5,z-3,1,4,1,32)
        thigh = b('leg_'+side,'root',(s*10,35,6))
        shin = b('shin_'+side,thigh,(s*11,21,0))
        ankle = b('ankle_'+side,shin,(s*11,10,10))
        foot = b('foot_'+side,ankle,(s*11,3,7))
        q(thigh,'vein',s*11,29,4,11,19,13,-18)
        q(thigh,'slate',s*12,22,0,10,8,10,-17)
        q(thigh,'vein',s*16,31,4,4,12,9,-18)
        q(shin,'slate',s*11,15,5,8,16,8,42)
        q(shin,'black',s*11,11,10,7,6,7,24)
        q(ankle,'slate',s*11,7,8,6,10,7,-17)
        q(foot,'slate',s*11,3,5,9,5,9)
        for k in range(-1,2):
            q(foot,'slate',s*11+3.5*k,2,-1+abs(k),3,4,9,0,k*11)
            q(foot,'bone',s*11+4*k,1.5,-6+abs(k),2,3,4,0,k*11)
    parent = body
    for i,(y,z,w,angle) in enumerate([(33,22,15,15),(29,36,12,12),(28,50,9,-6),(32,64,7,-24)]):
        parent = b(f'tail_{i+1}',parent,(0,y,z-7))
        q(parent,'bone',0,y-2,z,w,w-3,16,angle)
        for j in (-1,1):
            q(parent,'vein' if j == 1 else 'slate',0,y+2-j*angle*.065,z+3.6*j,w+1,w-2,8,angle)
            q(parent,'teal',0,y+w/2+3-j*angle*.065,z+3.6*j,3,5,3,28)
    club = b('club',parent,(0,35,70))
    q(club,'slate',0,38,77,15,13,15,-24)
    q(club,'vein',0,40,82,12,12,9,-24)
    for s in (-1,1):
        for z in (74,81):
            q(club,'teal',s*8,39,z,8,4,4,0,-s*24,s*12)
            q(club,'tip',s*12,40,z+2,4,2,2,0,-s*24,s*12)
        q(club,'teal',0,39+s*8,78,5,8,5,s*20)
        q(club,'tip',0,39+s*13,80,3,4,3,s*20)
    q(club,'tip',0,43,88,4,4,7,-24)
    assert len(m.parts) >= 250
    # Extend the neck by three pixels. Move the entire skull assembly,
    # including all rotation anchors, so the jaw and antlers stay articulated.
    def advance(point):
        x,y,z = point
        return [x,y+1,z-3]

    for name in ('head','jaw','antler_left','antler_right'):
        node = m.bones[name]
        node['pivot'] = advance(node['pivot'])
        for cube in node['cubes']:
            cube['origin'] = advance(cube['origin'])
            if 'pivot' in cube:
                cube['pivot'] = advance(cube['pivot'])
    m.pack()
    for suffix in ('','_exposed'):
        img,glow = m.paint(bool(suffix))
        assert glow.getchannel('A').histogram()[255] < img.getchannel('A').histogram()[255] * .08
        path = ASSET / 'textures/entity/bosses'
        save_png(path / (m.name+suffix+'.png'),img)
        save_png(path / (m.name+suffix+'_glowmask.png'),glow)
        if not suffix:
            m.editable(img)
    for _,c,_,_ in m.parts:
        if 'pivot' in c:
            assert all(abs(o+d/2-p)<.001 for o,d,p in zip(c['origin'],c['size'],c['pivot']))
    write(ASSET / 'geo/bosses' / (m.name+'.geo.json'), {
        'format_version':'1.12.0',
        'minecraft:geometry':[dict(description=dict(identifier='geometry.'+m.name,
            texture_width=512,texture_height=512,visible_bounds_width=16,
            visible_bounds_height=11,visible_bounds_offset=[0,4,0]),bones=list(m.bones.values()))]})

    # GeckoLib 4 Animations
    anims = {
        "format_version": "1.8.0",
        "animations": {
            "animation.boss_sculk_sovereign.idle": {
                "loop": True,
                "animation_length": 4.0,
                "bones": {
                    "chest": {"rotation": {"0.0": [0, 0, 0], "2.0": [3, 0, 0], "4.0": [0, 0, 0]}},
                    "neck": {"rotation": {"0.0": [-2, 0, 0], "2.0": [2, 0, 0], "4.0": [-2, 0, 0]}},
                    "jaw": {"rotation": {"0.0": [0, 0, 0], "2.0": [10, 0, 0], "4.0": [0, 0, 0]}},
                    "tail_1": {"rotation": {"0.0": [0, -6, 0], "2.0": [0, 6, 0], "4.0": [0, -6, 0]}},
                    "tail_2": {"rotation": {"0.0": [0, -8, 0], "2.0": [0, 8, 0], "4.0": [0, -8, 0]}},
                },
            },
            "animation.boss_sculk_sovereign.walk": {
                "loop": True,
                "animation_length": 1.6,
                "bones": {
                    "leg_right": {"rotation": {"0.0": [-24, 0, 0], "0.8": [24, 0, 0], "1.6": [-24, 0, 0]}},
                    "leg_left": {"rotation": {"0.0": [24, 0, 0], "0.8": [-24, 0, 0], "1.6": [24, 0, 0]}},
                    "arm_right": {"rotation": {"0.0": [15, 0, 0], "0.8": [-15, 0, 0], "1.6": [15, 0, 0]}},
                    "arm_left": {"rotation": {"0.0": [-15, 0, 0], "0.8": [15, 0, 0], "1.6": [-15, 0, 0]}},
                    "body": {"position": {"0.0": [0, 0, 0], "0.4": [0, 2, 0], "0.8": [0, 0, 0], "1.2": [0, 2, 0], "1.6": [0, 0, 0]}},
                },
            },
            "animation.boss_sculk_sovereign.attack_claw_swipe": {
                "animation_length": 0.9,
                "bones": {
                    "chest": {"rotation": {"0.0": [0, 0, 0], "0.3": [-8, -22, 0], "0.55": [14, 24, 0], "0.9": [0, 0, 0]}},
                    "arm_right": {"rotation": {"0.0": [0, 0, 0], "0.25": [-55, 0, 20], "0.5": [35, 0, -15], "0.9": [0, 0, 0]}},
                    "arm_left": {"rotation": {"0.0": [0, 0, 0], "0.25": [-30, 0, -15], "0.55": [25, 0, 10], "0.9": [0, 0, 0]}},
                },
            },
            "animation.boss_sculk_sovereign.attack_tail_slam": {
                "animation_length": 1.2,
                "bones": {
                    "body": {"rotation": {"0.0": [0, 0, 0], "0.4": [0, 45, 0], "0.8": [0, -65, 0], "1.2": [0, 0, 0]}},
                    "tail_1": {"rotation": {"0.0": [0, 0, 0], "0.4": [15, 35, 0], "0.8": [-20, -45, 0], "1.2": [0, 0, 0]}},
                    "tail_2": {"rotation": {"0.0": [0, 0, 0], "0.4": [10, 30, 0], "0.8": [-15, -40, 0], "1.2": [0, 0, 0]}},
                },
            },
            "animation.boss_sculk_sovereign.attack_sonic_roar": {
                "animation_length": 1.5,
                "bones": {
                    "chest": {"rotation": {"0.0": [0, 0, 0], "0.4": [-22, 0, 0], "1.0": [-18, 0, 0], "1.5": [0, 0, 0]}},
                    "neck": {"rotation": {"0.0": [0, 0, 0], "0.4": [-25, 0, 0], "1.5": [0, 0, 0]}},
                    "jaw": {"rotation": {"0.0": [0, 0, 0], "0.35": [42, 0, 0], "1.0": [38, 0, 0], "1.5": [0, 0, 0]}},
                },
            },
            "animation.boss_sculk_sovereign.core_expose": {"animation_length": 7.0, "bones": {}},
            "animation.boss_sculk_sovereign.stagger": {
                "animation_length": 2.5,
                "bones": {
                    "body": {"rotation": {"0.0": [0, 0, 0], "0.3": [6, 0, 0], "1.8": [4, 0, 0], "2.5": [0, 0, 0]}},
                    "head": {"rotation": {"0.0": [0, 0, 0], "0.3": [-9, 0, -10], "1.8": [-5, 0, 10], "2.5": [0, 0, 0]}},
                },
            },
        },
    }
    for action in ('core_expose', 'stagger'):
        clip = anims['animations']['animation.boss_sculk_sovereign.'+action]
        end = clip['animation_length']
        bones = clip['bones']
        for side,sign in [('left',-1),('right',1)]:
            bones['ribcage_'+side] = {'rotation':{
                str(k):[0,-sign*angle,0] for k,angle in [
                    (0.0,0),(.1,6),(.3,47),(.48,58),(end-.45,58),(end-.15,12),(end,0)]}}
        bones['neck'] = {'rotation':{'0.0':[0,0,0], '0.5':[-15,0,0],
                                     str(end-.4):[-15,0,0], str(end):[0,0,0]}}
        bones['echo_core'] = {'scale':{str(k): [a,a,a] for k,a in [
            (0.0,1),(.48,1.32),(1.2,1.16),(end-.45,1.32),(end,1)]}}
    for clip in anims['animations'].values():
        assert clip['bones'].keys() <= m.bones.keys()
    write(ASSET / "animations/bosses/boss_sculk_sovereign.animation.json", anims)

def armor_mesh(abyss):
    name = 'abyssal_scale' if abyss else 'scarab'
    m = Sculpture(name+'_3d',(128,64))
    b,q = m.bone,m.box
    head = b('head',pivot=(0,24,0))
    chest = b('chest_plate',pivot=(0,24,0))
    waist = b('legs_waist',pivot=(0,24,0))
    skull = 'bone' if abyss else 'slate'
    trim = 'bone' if abyss else 'steel'
    tooth = 'bone' if abyss else 'gold'
    q(head,'black',0,-4,0,9.1,9,9.1)
    q(head,skull,0,-8,0,9.65,2,9.7)
    q(head,skull,0,-6.9,-5,8,2.9,4.7)
    q(head,skull,0,-7.1,-7,6.6,2,1.6)
    q(head,skull,0,-.25,-4.85,7,1.2,2)
    q(head,'black',0,-3.1,-4.6,7,3.8,.6)
    q(chest,'slate',0,5.4,0,9.4,10.8,5.55)
    q(chest,'black',0,8.1,-.05,9.55,2.5,5.8)
    q(chest,'steel',0,7.3,-3,4.5,.65,.65)
    q(waist,'slate',0,11,0,9.05,2,5)
    q(waist,trim,0,10.75,-.05,9.8,1.35,6.2)
    q(waist,'slate',0,12.7,-3,3.9,3.4,.8)
    q(waist,'steel',0,14.5,-3,2.55,.6,.75)
    for i in range(4):
        q(head,'teal' if abyss else 'gold',0,-9.3-i*.16,-5.6+i*2.85,1.3,1.9+i*.22,1.6,-24)
        if abyss:
            q(head,'tip',0,-10.4-i*.27,-5.1+i*2.85,.8,1.25,1,-24)
    if abyss:
        q(chest,'teal',0,4,-3.15,3,4,1.2)
        q(chest,'core',0,4,-4.01,1.85,3.65,.86)
        q(chest,'core',0,4,-3.88,2.55,2.55,.68,0,0,45)
        for i in range(4):
            q(chest,'teal',0,1+i*2.4,3.75,1.8,2.3,3,-24)
            q(chest,'tip',0,.35+i*2.4,5,1.2,1.45,2,-24)
    for s,side in [(-1,'right'),(1,'left')]:
        tone = 'tip' if abyss else ('gold' if s < 0 else 'ice')
        q(head,'black',s*1.95,-7,-7.87,.94,.84,.35)
        q(head,skull,s*4.45,-5.8,-1,1.25,5.1,6.7)
        q(head,skull,s*4.1,-1.25,-2.8,1.38,1.65,6,18)
        q(head,'black',s*4.45,-6.5,-3.9,1.55,2.45,2.3)
        q(head,'black',s*4.55,-6.65,-4.95,1.75,1.98,.98)
        if not abyss:
            q(head,'fire',s*4.53,-6.69,-5.82,1.32,1.12,.61,0,0,-s*18)
            q(head,'gold',s*2.68,-9.44,-3.5,.94,2.7,1.42,-26,0,s*11)
            q(head,'fire',s*2.89,-10.86,-2.8,.61,1.31,1,-26,0,s*12)
            q(head,'steel',s*4.56,-7.74,-5.1,1.52,.54,2.34,0,0,-s*9)
            q(head,'gold',s*4.45,-5.23,-.7,.8,.9,5.8,21)
            q(head,'gold',s*4.8,-6.6,1.8,.85,1.9,1,-32)
            q(head,'gold',s*2,-5.58,-6.3,4,.56,2.3)
            q(head,'gold',s*2,-1.02,-5.15,3.8,.58,1.64)
        else:
            q(head,'tip',s*1.65,-3.55,-4.97,1.75,.73,.45)
            for x,y,w,h,angle,mat in [
                (5.7,-6.9,2.6,1.7,-22,'black'),(7.15,-7.8,2.1,1,-30,'teal'),
                (8.1,-9,1,2.8,9,'teal'),(7.7,-10.5,.8,1.3,-30,'tip'),
                (6.95,-10.85,1.2,.65,12,'tip'),(6.8,-8.8,.56,1.8,-5,'tip'),
                (8.6,-7.7,.57,1.85,-12,'tip')]:
                q(head,mat,s*x,y,.25+.045*x+.031*y,w,h,1,0,0,s*angle)
        for j,length in enumerate([.8,1.1,1.78]):
            q(head,tooth,s*(.68+1.23*j),-5.45+length/2,-6.55,.65,length,.85,0,0,s*7)
            q(head,tooth,s*(1.1+1.04*j),-.9-length*.38,-5.35,.57,length*.83,.79,0,0,-s*12)
            q(head,tooth,s*4,-5.25,-4+j*1.23,.6,1,.6)
        q(waist,tone,s*.73,10.96,-3.5,1.42,1.73,.85,0,0,s*14)
        q(chest,tone,s*2.6,8.7,-3.04,.56,1.45,.45,0,0,s*22)
        if abyss:
            for i in range(3):
                q(chest,'bone',s*2.76,2.33+i*1.71,-3.25,2.4,.72,.9,0,0,-s*11)
                q(chest,'bone',s*4.33,2+i*1.71,-2.7,1.6,.79,1,0,-s*40)
            q(chest,'bone',s*4.3,1.25,0,1,3.2,6.4)
        else:
            # Raised twin elytra, thorax, mandibles and three pairs of legs.
            q(chest,tone,s*.81,4.9,-3.63,1.55,2.85,1.34)
            q(chest,tone,s*.72,2.86,-3.6,1.5,.95,1.1)
            q(chest,tone,s*.38,1.94,-3.39,.74,.75,.95)
            q(chest,tone,s*1.92,2.03,-3.17,.57,1.64,.61,0,0,s*34)
            q(chest,tone,s*2.21,1.1,-3.2,.42,.85,.51,0,0,-s*18)
            for i in range(3):
                a = 2.15-.18*i
                q(chest,tone,s*a,3.35+1.18*i,-3.28,1.33,.46,.61,0,0,s*(i-1)*25)
                q(chest,tone,s*(a+.66),3.77+1.27*i,-3.3,.48,1,.54,0,0,-s*22)

        arm = b(side+'_arm',pivot=(s*5,22,0))
        q(arm,'slate',s,-.25,0,5.42,4.5,5.8)
        q(arm,'steel',s,1.75,0,5.75,.68,6.05)
        q(arm,'black',s,2.53,0,5.13,.75,5.7)
        q(arm,'vein',s*1.63,-.6,0,5.05,3.85,6.34,0,0,s*15)
        q(arm,trim,s*.2,-.98,0,.76,4.95,6.57,0,0,s*12)
        q(arm,'vein',s,6.19,0,4.98,4.57,5.1)
        q(arm,trim,s,4.15,0,5.13,.83,5.26)
        q(arm,'steel',s,8.16,0,5.14,.78,5.23)
        q(arm,tone,s*1.4,6.1,-2.61,.58,2,.4,0,0,-s*26)
        if abyss:
            for i in range(2):
                q(arm,'bone',s*(2.6+i*.69),-1+i*1.69,-3.22,2.74,.73,.71,0,0,s*35)
                q(arm,'bone',s*(3.35+i*1.18),-2.84+i*2.04,0,1.47,3.64,1.74,0,0,s*(25+17*i))
                q(arm,'bone',s*(4.17+i*1.53),-4.47+i*2.41,0,.79,1.58,.95,0,0,s*20)
        else:
            q(arm,'ice',s*2,-1,-3.24,1.3,.52,.44)
            q(arm,'ice',s*1.5,-.55,-3.26,.49,1.71,.43,0,0,s*12)
            q(arm,tone,s*.77,1.28,-3.24,.79,.79,.42)
            for z in (-1.85,1.85):
                for x,y,w,h,a,mat in [(4.57,-.54,3.56,1.92,-9,'bone'),
                        (6.82,-1.73,1.69,2.97,37,'bone'),(7.81,-3.72,1.26,2.57,9,'bone'),
                        (7.53,-5.49,.92,1.95,-27,'ice')]:
                    q(arm,mat,s*x,y,z+.04*x,w,h,1.38,0,0,s*a)
        pivot = (s*1.9,12,0)
        leg = b(side+'_greaves',pivot=pivot)
        boot = b(side+'_boots',pivot=pivot)
        q(leg,'black',0,2.95,0,4.28,5.87,4.42)
        q(leg,'slate',s*1.62,1.5,0,2.1,4.45,5.15,0,0,-s*12)
        q(leg,trim,s*1.97,3.52,0,2.22,.54,5.26,0,0,-s*12)
        q(leg,tone,s*.6,3.1,-2.38,.61,2.6,.58,0,0,-s*20)
        q(boot,'slate',0,8.7,0,4.52,6.5,4.96)
        q(boot,trim,0,6.4,0,4.74,1,5.14)
        q(boot,trim,0,6.45,-2.92,3.25,2.91,1.04)
        q(boot,'black',0,6.45,-3.46,2.3,1.59,.47)
        for k in (-1,1):
            q(boot,tone,k*.49,6.47,-3.73,.62,.83,.34,0,0,k*21)
            q(boot,tone,k*.82,8.66,-2.58,.63,1.68,.46,0,0,k*17)
        q(boot,'steel',0,9.72,0,4.78,.7,5.17)
        q(boot,'slate',0,10.99,-.58,4.72,2.35,6.52)
        for k in (-1,0,1):
            q(boot,'bone' if abyss else tone,k*1.48,11.39,-4.26,.83,1.43,1.68,21)
    for group,c,spans,mat in m.parts:
        density = .78
        if group == head and mat in ('fire','tip'):
            density = 1.65
        if group == chest and mat in ('core','gold','ice'):
            density = 1.85
        if group.endswith('_arm') and mat == 'vein':
            density = 1.02
        spans[:] = [max(1,round(t*density)) for t in c["size"]]
    m.pack()
    return m


def build_armor_textures():
    # Use deformation instead of fractional UV offsets on the vanilla ModelPart net.
    methods = []
    for abyss in (False,True):
        m = armor_mesh(abyss)
        tex,_ = m.paint()
        save_png(ASSET / 'textures/models/armor' / (m.name+'.png'),tex)
        m.editable(tex,armor=True)
        lines = ['    static void '+('abyssal' if abyss else 'scarab')+'(PartDefinition root) {']
        for name in m.bones:
            anchor = 'root.getChild("'+name+'")'
            if name in ('chest_plate','legs_waist'):
                anchor = 'root.getChild("body").addOrReplaceChild("'+name+'", CubeListBuilder.create(), PartPose.ZERO)'
            if name.endswith(('_boots','_greaves')):
                side,slot = name.split('_')
                anchor = f'root.getChild("{side}_leg").addOrReplaceChild("{slot}", CubeListBuilder.create(), PartPose.ZERO)'
            lines.append('        PartDefinition '+name+' = '+anchor+';')
            if name in ('head','chest_plate'):
                for kind in ('shell','light'):
                    lines.append(f'        PartDefinition {name}_{kind} = {name}.addOrReplaceChild("{kind}", CubeListBuilder.create(), PartPose.ZERO);')
            for i,(parent,c,spans,mat) in enumerate(m.parts):
                if parent != name:
                    continue
                center = [a+b/2 for a,b in zip(c['origin'],c['size'])]
                args = [*c['uv'],*spans,*center,*c['size'],*c.get('rotation',[0,0,0])]
                nums = ', '.join(str(x) if j < 5 else f'{round(x,4):g}F' for j,x in enumerate(args))
                target = name
                if name in ('head','chest_plate'):
                    target += '_light' if luminous_part(name,c,mat) else '_shell'
                lines.append(f'        box({target}, "{mat}_{i}", {nums});')
        methods.append('\n'.join(lines+['    }']))
    code = """package com.dinoworldteam.dinoworld.client;

import net.minecraft.client.model.geom.PartPose;
import net.minecraft.client.model.geom.builders.CubeDeformation;
import net.minecraft.client.model.geom.builders.CubeListBuilder;
import net.minecraft.client.model.geom.builders.PartDefinition;

// Generated by tools/generate_deep_dark_boss_and_gear.py together with the UV atlases.
final class SovereignArmorGeometry {
    private SovereignArmorGeometry() {}

    private static void box(PartDefinition parent, String id, int u, int v, int w, int h, int d,
                            float x, float y, float z, float width, float height, float depth,
                            float pitch, float yaw, float roll) {
        float radians = (float) Math.PI / 180F;
        var shell = new CubeDeformation((width-w)/2, (height-h)/2, (depth-d)/2);
        parent.addOrReplaceChild(id, CubeListBuilder.create().texOffs(u, v)
                        .addBox(-w/2F, -h/2F, -d/2F, w, h, d, shell),
                PartPose.offsetAndRotation(x, y, z, pitch*radians, yaw*radians, roll*radians));
    }

"""
    path = ROOT / 'src/main/java/com/dinoworldteam/dinoworld/client/SovereignArmorGeometry.java'
    path.write_text(code+'\n\n'.join(methods)+'\n}\n',encoding='utf8')


def build_icons():
    # 1. abyssal_boss_scale (32x32): serrated black-deepslate dragon/boss scale + radiant cyan echo crystal core
    im = Image.new("RGBA", (32, 32), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.polygon([(16, 2), (27, 10), (26, 21), (16, 29), (6, 21), (5, 10)], fill="#1A222B", outline="#32B8C8", width=1)
    d.polygon([(16, 5), (24, 11), (23, 20), (16, 26), (9, 20), (8, 11)], fill="#27323F")
    d.polygon([(16, 8), (20, 14), (16, 22), (12, 14)], fill="#52F2FC", outline="#CFFFFF", width=1)
    d.line([(6, 15), (10, 15), (12, 19)], fill="#38D8E6", width=1)
    d.line([(26, 15), (22, 15), (20, 19)], fill="#38D8E6", width=1)
    for sign in (-1,1):
        for x,y in [(10,9),(8,17),(5,23)]:
            ox = 16+sign*x
            d.polygon([(ox-sign*4,y),(ox+sign,y-5),(ox+sign*4,y),(ox,y+6),
                       (ox-sign*3,y+4)],fill='#253346',outline='#090f20')
            d.line([(ox-sign*3,y),(ox+sign,y-4),(ox+sign*2,y-2)],fill='#617184')
            d.line([(ox,y+4),(ox+sign*2,y),(ox+sign,y-2)],fill='#158392')
    d.polygon([(16,9),(17,15),(16,21),(13,14)],fill='#cafffa')
    d.line([(17,15),(19,14),(16,21)],fill='#20b8be')
    im.save(ASSET / "textures/item/abyssal_boss_scale.png")
    write(ASSET / "models/item/abyssal_boss_scale.json", {"parent": "minecraft:item/generated", "textures": {"layer0": rid("item/abyssal_boss_scale")}})

    def save_armor_icons(prefix, base_c, rim_l, rim_r, core_c):
        # Helmet
        h = Image.new("RGBA", (32, 32), (0, 0, 0, 0))
        dh = ImageDraw.Draw(h)
        dh.rectangle((6, 9, 25, 24), fill=base_c, outline=rim_l, width=1)
        dh.rectangle((4, 6, 8, 14), fill=rim_l)
        dh.rectangle((23, 6, 27, 14), fill=rim_r)
        dh.rectangle((14, 4, 17, 10), fill=core_c)
        dh.rectangle((9, 17, 22, 23), fill="#121418")
        for fx in (10, 14, 18, 21):
            dh.rectangle((fx, 17, fx + 1, 19), fill="#F2E6C8")
        h.save(ASSET / f"textures/item/{prefix}_helmet.png")

        # Chestplate
        c = Image.new("RGBA", (32, 32), (0, 0, 0, 0))
        dc = ImageDraw.Draw(c)
        dc.rectangle((4, 6, 10, 14), fill=rim_l)
        dc.rectangle((21, 6, 27, 14), fill=rim_r)
        dc.rectangle((8, 7, 23, 25), fill=base_c, outline=core_c, width=1)
        dc.rectangle((12, 12, 15, 19), fill=rim_l)
        dc.rectangle((16, 12, 19, 19), fill=rim_r)
        dc.rectangle((14, 14, 17, 17), fill=core_c)
        c.save(ASSET / f"textures/item/{prefix}_chestplate.png")

        # Leggings
        l = Image.new("RGBA", (32, 32), (0, 0, 0, 0))
        dl = ImageDraw.Draw(l)
        dl.rectangle((7, 5, 24, 12), fill=base_c, outline=core_c, width=1)
        dl.rectangle((7, 12, 14, 26), fill=base_c, outline=rim_l, width=1)
        dl.rectangle((17, 12, 24, 26), fill=base_c, outline=rim_r, width=1)
        l.save(ASSET / f"textures/item/{prefix}_leggings.png")

        # Boots
        b = Image.new("RGBA", (32, 32), (0, 0, 0, 0))
        db = ImageDraw.Draw(b)
        db.rectangle((5, 13, 14, 25), fill=base_c, outline=rim_l, width=1)
        db.rectangle((17, 13, 26, 25), fill=base_c, outline=rim_r, width=1)
        db.rectangle((4, 22, 14, 26), fill=rim_l)
        db.rectangle((17, 22, 27, 26), fill=rim_r)
        b.save(ASSET / f"textures/item/{prefix}_boots.png")

        for slot in ("helmet", "chestplate", "leggings", "boots"):
            tid = f"{prefix}_{slot}"
            write(ASSET / f"models/item/{tid}.json", {"parent": "minecraft:item/generated", "textures": {"layer0": rid(f"item/{tid}")}})

    save_armor_icons("scarab", "#282632", "#F5B838", "#5AE0FA", "#FFF0AA")
    save_armor_icons("abyssal_scale", "#1A222B", "#E8DFCA", "#48F0FA", "#B8FFFF")


# ---------------------------------------------------------------------------
# 4. 3D Blockbench Greatswords (64x64 Atlas, Valid [-16..32] Item Bounds)
# ---------------------------------------------------------------------------

def _export_item_bbmodel(name: str, model_json: dict, tex: Image.Image, tex_name: str, groups: dict[str, list[int]]):
    elements = []
    uuids = []
    for idx, el in enumerate(model_json["elements"]):
        eu = _uuid(f"sword.{name}.{idx}")
        uuids.append(eu)
        faces = {
            d: {"uv": [v * (tex.width/16) for v in fdata["uv"]], "texture": 0}
            for d, fdata in el["faces"].items()
        }
        elements.append({
            "name": f"part_{idx}",
            "box_uv": False,
            "from": el["from"],
            "to": el["to"],
            "origin": el.get("rotation", {}).get("origin", [8, 8, 8]),
            "rotation": [0, 0, el.get("rotation", {}).get("angle", 0)],
            "faces": faces,
            "type": "cube",
            "uuid": eu,
        })
    outliner = [
        {"name": g, "origin": [8, 8, 8], "uuid": _uuid(f"sgrp.{name}.{g}"), "children": [uuids[i] for i in idxs]}
        for g, idxs in groups.items()
    ]
    write(OUT_BB / f"{name}.bbmodel", {
        "meta": {"format_version": "4.10", "model_format": "java_block", "box_uv": False},
        "name": name,
        "resolution": {"width": tex.width, "height": tex.height},
        "elements": elements,
        "outliner": outliner,
        "textures": [{"name": f"{tex_name}.png", "id": "0", "source": _png_b64(tex)}],
    })


def greatsword(abyss):
    name = 'abyssal_echo_greatsword' if abyss else 'scarab_greatsword'
    m = Sculpture(name,(64,64))

    def add(group,style,x,y,w,h,d=1.2,angle=0,z=8):
        if group not in m.bones:
            m.bone(group)
        m.box(group,style,8+x,y,z,w,h,d,0,0,angle)

    add('Grip','wrap',0,-1.5,1.57,10,1.65)
    for i in range(4):
        add('Binding','bone' if abyss else 'black',0,-5+i*2.12,1.79,.88,1.83,22.5)
    add('Pommel','slate',0,-6.7,2.6,1.36,2.48)
    if abyss:
        add('Pommel','tip',0,-8.18,2.47,2.47,1.98,45)
        add('Pommel','core',0,-8.19,1.31,1.31,2.34,45)
        add('Heart','black',0,4.1,4.48,4.48,2.53,45)
        add('Heart','bone',0,4.1,3.5,3.5,2.72,45)
        add('Heart','teal',0,4.1,2.99,2.99,2.89,45)
        add('Heart','core',0,4.1,2.08,2.08,3.12,45)
        for i in range(8):
            y = 7.26+2.58*i
            add('Resonance','core' if i in (1,4,6) else 'tip',0,y,.71,3.18,.65,
                22.5 if i & 1 else -22.5)
    else:
        add('Spine','black',0,16,2.25,22.2,1.76)
        add('Spine','slate',0,15,.89,20,1.95)
        for y in (9.4,25.5):
            add('Spine','steel',0,y,1.86,1.86,2.14,45)
            add('Spine','black',0,y,1.36,1.36,2.29,45)
        add('Pommel','black',0,-8,2.4,2.4,1.48,45)

    for s in (-1,1):
        if abyss:
            add('Guard','vein',s*4.3,4.03,5.54,1.73,1.92,-22.5*s)
            add('Guard','teal',s*4.05,4.21,4.4,.62,2.11,-22.5*s)
            add('Antlers','bone',s*6.73,3.43,1.2,3.02,1.45,-22.5*s)
            add('Antlers','bone',s*6.89,5.36,.64,1.83,1.24,22.5*s)
            add('Antlers','bone',s*5.25,4.42,.86,2.2,1.14,22.5*s)
            add('Antlers','bone',s*4.33,2.33,.93,2.4,1.32,-22.5*s)
            add('Blade','vein',s*2.03,16.13,2.51,21.13,1.55)
            add('Blade','black',s*1.06,16.04,.49,20.08,1.81)
            add('Blade','slate',s*2.17,27.12,1.73,4.76,1.54,22.5*s)
            add('Edge','bone',s*1.76,29.24,.92,4.7,1.28,22.5*s)
            add('Edge','bone',s*2.57,27.24,.88,3.97,1.18,22.5*s)
            add('Edge','bone',s*3.27,16.04,.64,19.55,1.2)
            for i in range(5):
                y = 8.07+i*3.87
                add('Fangs','bone',s*3.56,y,.92,2.59,1.33,22.5*s)
                add('Fangs','bone',s*4.14,y-.92,.58,1.65,1.2,22.5*s)
        else:
            tone,light = ('gold','fire') if s > 0 else ('ice','ice')
            add('Pommel',tone,s*1.17,-7.53,.82,2,1.69,-22.5*s)
            add('Pommel',tone,s*.76,-8.94,.87,1.82,1.71,-45*s)
            add('Wing',tone,s*.91,3.08,1.76,3.66,3.08)
            add('Thorax',tone,s*1,5.44,1.96,1.14,3.27)
            add('Thorax',tone,s*.53,6.49,1,.91,2.89)
            add('Mandible',tone,s*2.97,5.8,2.41,.94,2,22.5*s)
            add('Mandible',tone,s*4.08,7.12,.9,2.5,1.87,22.5*s)
            add('Mandible',light,s*3.49,8.18,.71,1.26,1.6,45*s)
            for i in range(3):
                add('Legs',tone,s*(3.74-i*.61),4.47-i*1.44,4.53-i*.97,.78,1.81,-s*i*22.5)
                add('Legs',tone,s*(6-i*1.41),5.21-i*2.9,.71,2.16,1.52,
                    s*22.5 if i else -s*22.5)
            add('Blade',tone,s*1.83,17.58,1.61,17.55,1.49)
            add('Blade',light,s*2.75,17.63,.72,15.59,1.18)
            for y,direction in [(10,1),(25,-1)]:
                add('Barbs',tone,s*2.91,y,1.42,2.87,1.39,s*direction*22.5)
                add('Barbs',light,s*3.41,y,.73,2.62,1.21,s*direction*22.5)
            for i in range(5):
                add('Point',light if i > 3 else tone,s*(2.72-i*.59),26.39+1.1*i,
                    1.67-i*.23,1.45,1.42-i*.12,22.5*s)
            add('Spine','black',s*.89,26.7,1.22,4.05,1.67,22.5*s)
    for _,c,spans,_ in m.parts:
        w,h,d = c['size']
        spans[:] = [max(1,round(w*1.8)),max(1,round(h*1.3)),max(1,round(d*.72))]
    m.pack()
    tex,_ = m.paint()
    elements,groups = [],{}
    for i,(group,c,spans,mat) in enumerate(m.parts):
        groups.setdefault(group,[]).append(i)
        a = c['origin']
        b = [round(v+t,4) for v,t in zip(a,c['size'])]
        assert min(a) >= -16 and max(b) <= 32
        faces = {side:dict(texture='#0',uv=[u/4,v/4,(u+w)/4,(v+h)/4])
                 for side,(u,v,w,h) in net(*spans,*c['uv']).items()}
        el = {'from':a,'to':b,'faces':faces}
        if 'rotation' in c:
            el['rotation'] = dict(axis='z',angle=c['rotation'][2],origin=c['pivot'])
        light = blade_light(group,mat)
        if light:
            el['neoforge_data'] = dict(block_light=light,sky_light=light,ambient_occlusion=False)
            el['shade'] = False
        elements.append(el)
    assert 45 <= len(elements) <= 65
    display = {
        'gui': dict(rotation=[0,0,-43],translation=[-1,-1,0],scale=[.47]*3),
        'ground': dict(rotation=[0,0,45],translation=[0,3,0],scale=[.48]*3),
        'fixed': dict(rotation=[0,180,0],translation=[0,-1,0],scale=[.38]*3),
    }
    for hand,s in [('righthand',1),('lefthand',-1)]:
        # The vanilla sprite is already diagonal. Subtract 45 degrees from
        # handheld's roll and compensate for the distance to the grip centre.
        display['thirdperson_'+hand] = dict(rotation=[0,-90*s,10*s],
            translation=[0,7.1,0],scale=[.76]*3)
        display['firstperson_'+hand] = dict(rotation=[0,-90*s,-20*s],
            translation=[-.35,4.85,1.7],scale=[.53]*3)
    texname = name+'_3d'
    model = dict(texture_size=list(tex.size),elements=elements,display=display,
                 textures={'0':rid('item/'+texname),'particle':rid('item/'+texname)})
    save_png(ASSET / f'textures/item/{texname}.png',tex)
    write(ASSET / f'models/item/{name}.json',model)
    _export_item_bbmodel(name,model,tex,texname,groups)
    return model,tex


def build_greatswords():
    return *greatsword(False),*greatsword(True)


def build_data_and_translations():
    # Boss Loot Table: guarantees 4..6 Abyssal Boss Scales
    write(DATA / "loot_table/entities/boss_sculk_sovereign.json", {
        "type": "minecraft:entity",
        "pools": [{
            "rolls": 1,
            "entries": [{
                "type": "minecraft:item",
                "name": rid("abyssal_boss_scale"),
                "functions": [{
                    "function": "minecraft:set_count",
                    "count": {"type": "minecraft:uniform", "min": 4, "max": 6},
                }],
            }],
        }],
    })

    # 5 Primordial Scarab recipes (3x3, 7..8 ingredients each)
    scarab_key = {
        "T": "tyrant_scarab",
        "M": "mammoth_scarab",
        "N": "minecraft:netherite_ingot",
        "G": "minecraft:gold_block",
        "O": "minecraft:obsidian",
        "B": "minecraft:blue_ice",
        "R": "minecraft:blaze_rod",
    }
    scarab_recipes = {
        "scarab_helmet": ["GNG", "T M", "O O"],
        "scarab_chestplate": ["T M", "GNG", "ONO"],
        "scarab_leggings": ["TNT", "M M", "O O"],
        "scarab_boots": ["T M", "NON", "G B"],
        "scarab_greatsword": ["TGM", "BNO", " R "],
    }
    for rname, pat in scarab_recipes.items():
        used = {c: scarab_key[c] for row in pat for c in row if c != " "}
        shaped(rname, pat, used)
        write(DATA / f"advancement/recipes/combat/{rname}.json", {
            "parent": "minecraft:recipes/root",
            "criteria": {"has_scarab": {"trigger": "minecraft:inventory_changed", "conditions": {"items": [{"items": rid("tyrant_scarab")}]}}},
            "requirements": [["has_scarab"]],
            "rewards": {"recipes": [rid(rname)]},
        })

    # 5 Abyssal Scale recipes (3x3, 7..9 ingredients upgrading Scarab gear + Abyssal Boss Scale)
    abyssal_key = {
        "A": "abyssal_boss_scale",
        "B": "minecraft:bone_block",
        "E": "minecraft:echo_shard",
        "H": "scarab_helmet",
        "C": "scarab_chestplate",
        "L": "scarab_leggings",
        "F": "scarab_boots",
        "S": "scarab_greatsword",
    }
    abyssal_recipes = {
        "abyssal_scale_helmet": ["AAA", "BHB", "E E"],
        "abyssal_scale_chestplate": ["ABA", "ACA", "EAE"],
        "abyssal_scale_leggings": ["AAA", "ELE", "B B"],
        "abyssal_scale_boots": ["A A", "BFB", "E E"],
        "abyssal_echo_greatsword": ["EAE", "ASA", "EBE"],
    }
    for rname, pat in abyssal_recipes.items():
        used = {c: abyssal_key[c] for row in pat for c in row if c != " "}
        shaped(rname, pat, used)
        write(DATA / f"advancement/recipes/combat/{rname}.json", {
            "parent": "minecraft:recipes/root",
            "criteria": {"has_scale": {"trigger": "minecraft:inventory_changed", "conditions": {"items": [{"items": rid("abyssal_boss_scale")}]}}},
            "requirements": [["has_scale"]],
            "rewards": {"recipes": [rid(rname)]},
        })

    # Advancements
    write(DATA / "advancement/prehistoric_journey/slay_sculk_sovereign.json", {
        "parent": rid("prehistoric_journey/deep_dark_realm"),
        "display": {
            "icon": {"id": rid("abyssal_boss_scale")},
            "title": {"translate": "adv.dinoworld.slay_sculk_sovereign"},
            "description": {"translate": "adv.dinoworld.slay_sculk_sovereign.desc"},
            "frame": "challenge",
            "show_toast": True,
            "announce_to_chat": True,
            "hidden": False,
        },
        "criteria": {
            "kill": {"trigger": "minecraft:player_killed_entity", "conditions": {"entity": {"type": rid("boss_sculk_sovereign")}}},
        },
    })
    write(DATA / "advancement/prehistoric_journey/forge_abyssal_gear.json", {
        "parent": rid("prehistoric_journey/slay_sculk_sovereign"),
        "display": {
            "icon": {"id": rid("abyssal_echo_greatsword")},
            "title": {"translate": "adv.dinoworld.forge_abyssal_gear"},
            "description": {"translate": "adv.dinoworld.forge_abyssal_gear.desc"},
            "frame": "challenge",
            "show_toast": True,
            "announce_to_chat": True,
            "hidden": False,
        },
        "criteria": {
            "sword": {"trigger": "minecraft:inventory_changed", "conditions": {"items": [{"items": rid("abyssal_echo_greatsword")}]}},
        },
    })

    # Translations
    t = {
        "entity.dinoworld.boss_sculk_sovereign": ("Sculk Sovereign", "Chúa Tể Hư Vô Sculk"),
        "entity.dinoworld.boss_sculk_sovereign.exposed": ("Sculk Sovereign [ECHO CORE EXPOSED!]", "Chúa Tể Sculk [LÕI VỌNG ÂM ĐANG MỞ!]"),
        "msg.dinoworld.boss.core_strike": ("RESONANT ECHO CORE STRIKE! 2.5x DMG + Boss Staggered + Vitality Restored", "TRÚNG ĐIỂM YẾU LÕI VỌNG ÂM! 2.5× Sát thương + Choáng Boss + Hồi phục sinh lực"),
        "msg.dinoworld.boss.sculk_scan": ("Sculk Sovereign · HP: %s · Chest State: %s", "Chúa Tể Sculk · Máu: %s · Lõi ngực: %s"),
        "msg.dinoworld.boss.already_awake": ("Sculk Sovereign is already awaiting in the arena!", "Chúa Tể Sculk vẫn đang hiện diện trong đấu trường!"),
        "msg.dinoworld.portal_preparing": ("Preparing destination… Stay in the portal.", "Đang chuẩn bị điểm đến… Hãy ở trong cổng."),
        "msg.dinoworld.sculk_ready": ("Sculk Abyss: follow the winding viaduct to challenge Sculk Sovereign in the final arena.", "Vực Sâu Sculk: đi theo cầu đá chữ S tới đấu trường cuối để khiêu chiến Chúa Tể Sculk."),
        "tooltip.dinoworld.scarab_armor.1": ("Primordial Scarab Set: +5% dmg reduction/piece (20% full set)", "Giáp Bọ Hung Nguyên Thủy: Giảm +5% sát thương/món (20% đủ 4 món)"),
        "tooltip.dinoworld.scarab_armor.2": ("4 pieces: Full Fire & Blizzard/Freeze Immunity", "Đủ 4 món: Miễn nhiễm hoàn toàn Lửa & Đóng băng/Bão tuyết"),
        "tooltip.dinoworld.scarab_greatsword": ("Twin-Scarab Edge (20 DMG): Ignites + Frost-Slows foes", "Kiếm Song Bọ Hung (20 DMG): Vừa Thiêu đốt vừa Đóng băng kẻ địch"),
        "tooltip.dinoworld.abyssal_armor.1": ("Strongest Armor: +8.75% dmg reduction/piece (35% full set)", "Giáp Mạnh Nhất Game: Giảm +8.75% sát thương/món (35% đủ 4 món)"),
        "tooltip.dinoworld.abyssal_armor.2": ("4 pieces: Immune to Darkness/Wither/Fire/Ice + Echo Repulse <30% HP", "Đủ 4 món: Miễn Darkness/Wither/Lửa/Băng + Sóng đẩy lùi <30% Máu"),
        "tooltip.dinoworld.abyssal_echo_greatsword.1": ("Strongest Blade (32 DMG, +1 Reach)", "Vũ Khí Mạnh Nhất Game (32 DMG, +1 Tầm đánh)"),
        "tooltip.dinoworld.abyssal_echo_greatsword.2": ("Right-Click: Cast 14-block piercing Sonic Slash (22 DMG)", "Chuột phải: Phóng Sóng Xung Âm xuyên thấu 14 block (22 DMG)"),
        "adv.dinoworld.slay_sculk_sovereign": ("Heart of the Abyss", "Trái Tim Vực Sâu"),
        "adv.dinoworld.slay_sculk_sovereign.desc": ("Shatter Sculk Sovereign's Resonant Echo Core and claim Abyssal Boss Scales.", "Đánh vỡ Lõi Vọng Âm của Chúa Tể Sculk và thu thập Vảy Chúa Tể Vực Sâu."),
        "adv.dinoworld.forge_abyssal_gear": ("Apex Sovereign's Edge", "Đỉnh Cao Kỷ Nguyên Hư Vô"),
        "adv.dinoworld.forge_abyssal_gear.desc": ("Forge the Abyssal Echo Greatsword from Abyssal Boss Scales.", "Chế tạo Đại Kiếm Vọng Âm Vực Sâu từ Vảy Boss Deep Dark."),
    }
    for name in (
        "abyssal_boss_scale",
        "scarab_helmet", "scarab_chestplate", "scarab_leggings", "scarab_boots", "scarab_greatsword",
        "abyssal_scale_helmet", "abyssal_scale_chestplate", "abyssal_scale_leggings", "abyssal_scale_boots", "abyssal_echo_greatsword",
    ):
        row = CONFIG["items"][name]
        t["item.dinoworld." + name] = (row["en"], row["vi"])

    for loc, idx in [("en_us", 0), ("vi_vn", 1)]:
        path = ASSET / f"lang/{loc}.json"
        lang = json.loads(path.read_bytes())
        lang.update({k: v[idx] for k, v in t.items()})
        write(path, lang)


def generate():
    build_sculk_sovereign()
    build_armor_textures()
    build_icons()
    m1, tex1, m2, tex2 = build_greatswords()
    build_data_and_translations()

    # Render clean preview card of swords + scale
    sheet = Image.new("RGBA", (960, 420), (14, 18, 26, 255))
    arr1 = np.array(tex1.convert("RGBA"), dtype=np.uint8)
    arr2 = np.array(tex2.convert("RGBA"), dtype=np.uint8)
    r1 = render_mc_block_model(_model_quads(m1, arr1, 0.0), arr1, (0.55, 0.35, -0.75), out_size=260, ss=2)
    r2 = render_mc_block_model(_model_quads(m2, arr2, 0.0), arr2, (0.55, 0.35, -0.75), out_size=260, ss=2)
    sc_icon = Image.open(ASSET / "textures/item/abyssal_boss_scale.png").resize((96, 96), Image.NEAREST)
    sheet.alpha_composite(sc_icon, (48, 160))
    sheet.alpha_composite(r1, (220, 80))
    sheet.alpha_composite(r2, (560, 80))
    sheet.save(OUT_BB / "boss_and_gear_preview.png")
    print("Generated Sculk Sovereign GeckoLib boss, 2 endgame armor sets, 2 3D greatswords, 10 recipes, loot table & preview.")


if __name__ == "__main__":
    generate()
