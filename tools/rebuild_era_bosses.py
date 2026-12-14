"""Rebuild the two era bosses in place, retaining the authored rigs and skill timing."""
import base64, json, math, random, uuid
from pathlib import Path
from PIL import Image

ROOT = Path(__file__).resolve().parents[1] / 'models/bosses'
colors = dict(hide='443539', rock='382f38', slate='56454a', belly='773d33', lip='46232b',
              tongue='9e4545', eye='ffac23', ember='fd6420', dark='21191f', tooth='ead6ae',
              basalt='433638', magma='fd6817', gold='ffcf46', trunk='955e42',
              mantle='bddef3', frost='a1edff', wool='633728', mane='86472d', beard='42251f', snow='ddebf6',
              ice='65b9ec', blue='326899', light='68faff', ivory='eadaba', nail='897461')
def box(b,m,x,y,z,w,h,d,rx=0,ry=0,rz=0):
    parts.append((b,m,[round(x,3),round(y,3),round(z,3)],[w,h,d],[rx,ry,rz]))

# Keep the hips fixed. Translate the whole shoulder girdle, including limb pivots.
RIB_EXTENSION = 12
HIP_LIFT = 5
STRIDE = 8

def rex_height(bone):
    if bone.startswith(('hind_foot', 'hind_ankle')) or bone == 'root':
        return 0
    return HIP_LIFT / 2 if bone.startswith('hind_shin') else HIP_LIFT


def rex():
    # Deep chest and a long pelvic section with a continuous rust-red underside.
    for b,y,z,w,h,d,angle in [
        ('body',35,4,22,21,26,0), ('body',36,-9,23,22,14,-3),
        ('chest',37,-21,21,22,16,-7), ('neck_1',39,-30,17,18,12,-12),
        ('neck_2',42,-38,15,16,11,-10)]:
        box(b,'hide',0,y,z,w,h,d,angle)
        box(b,'belly',0,y-h*.39,z,w-1,9,d+1,angle)
        for s in (-1,1):
            box(b,'basalt',s*(w/2-1),y+2,z,5,h-3,d-1,angle,0,s*5)
    for j,(z,y,w,h,d) in enumerate([(22,35,18,17,20),(38,34,14,13,19),
                                     (54,33,10,10,18),(68,33,7,7,14),(79,34,4,4,10)]):
        b='tail_'+str(min(j+1,4))
        box(b,'basalt' if j<4 else 'rock',0,y+1,z,w,h-1,d)
        box(b,'belly',0,y-h*.32,z,w-1,max(2,h//2),d-1)
    # Volcanic spines grow from dark sockets into orange and yellow tips.
    ridge=[('neck_2',-40,50,4),('neck_1',-33,49,5),('chest',-26,48,3),
           ('chest',-20,48,7),('chest',-14,47,10),('body',-8,47,7),
           ('body',-1,46,5),('body',7,45,4),('body',14,44,3),
           ('tail_1',22,43,4),('tail_1',29,42,3),('tail_2',37,40,3),
           ('tail_2',45,39,2),('tail_3',55,38,2),('tail_4',66,36,2)]
    for j,(b,z,y,h) in enumerate(ridge):
        for side in ([-1,1] if 2<=j<=7 else [0]):
            x=side*3
            height=h-(1 if side<0 else 0)
            box(b,'rock',x,y-.8,z,5,4,6,-13)
            box(b,'magma',x,y+height*.36,z+.5,4,height+1,4,-15,0,side*10)
            box(b,'ember',x+side*.4,y+height*.76,z+1,3,max(2,height//2),3,-15)
            box(b,'gold',x+side*.5,y+height,z+1.3,2,2,2,-15)
    # Compact skull with a dark jaw hinge, amber throat and individually spaced teeth.
    b='head'
    box(b,'rock',0,43,-46,17,14,13)
    box(b,'rock',0,43,-56,15,10,11)
    box(b,'hide',0,43,-62,14,9,6)
    box(b,'slate',0,48,-58,12,2,11,-4)
    box(b,'dark',0,39,-56,14,2,17)
    box(b,'tongue',0,38,-48,12,4,9)
    box(b,'ember',0,37,-49,10,5,5)
    box(b,'gold',0,37,-52,7,3,1)
    for s in (-1,1):
        box(b,'dark',s*8.45,44,-49,2,6,8)
        box(b,'eye',s*9.4,44,-49,1,3,4)
        box(b,'gold',s*9.6,44,-49.6,1,2,2)
        box(b,'slate',s*8.4,47,-49,5,3,12,-19)
        box(b,'hide',s*8.3,40.5,-47,4,4,11,9)
        box(b,'dark',s*7.05,45,-62,1,2,3,-17)
        box(b,'rock',s*6,49,-44,5,3,7,-17)
        for i,z in enumerate([-52,-55,-58,-61,-64]):
            h=[2,3,2,4,3][i]
            box(b,'tooth',s*5.9,38.7-h/2,z,2,h,2)
            box(b,'ivory',s*5.9,38.5-h,z+.2,1,2,1,-9)
            if i<4:
                box('jaw','tooth',s*5.4,36.5,z-1,1,3,1,10)
        box('jaw','belly',s*6.6,35,-46,3,7,8,-22)
    for x in [-4,-1,2,4.5]:
        box(b,'tooth',x,37,-64,1,3,2)
        box('jaw','ivory',x,36,-62,1,2,1,12)
    box('jaw','belly',0,33,-52,13,5,22)
    box('jaw','lip',0,35.5,-53,11,1,19)
    box('jaw','tongue',0,36,-52,8,2,15,5)
    for s,side in [(1,'right'),(-1,'left')]:
        b='arm_'+side
        box(b,'slate',s*11,33,-28,6,5,7,14)
        box(b,'hide',s*11,29,-27,5,8,6,18)
        box('forearm_'+side,'slate',s*11,24,-30,5,9,4,-52)
        box('hand_'+side,'rock',s*11,21,-34,5,4,4)
        for j in [-1,1]:
            box('hand_'+side,'dark',s*11+j*1.6,19,-36,2,5,2,-28)
            box('hand_'+side,'ivory',s*11+j*1.6,16.5,-36,1,3,1,26)
        b='hind_leg_'+side
        x=s*11
        box(b,'hide',x,31,2,12,21,15,-12)
        box(b,'basalt',x+s*4,32,2,6,18,13,-12)
        box(b,'slate',x+s*4.3,37,1,6,5,12,-12)
        box(b,'rock',x,24,-2,10,9,11)
        box('hind_shin_'+side,'hide',x,17,3,9,21,10,29)
        box('hind_shin_'+side,'basalt',x+s*3,17,4,5,16,9,29)
        box('hind_ankle_'+side,'basalt',x,9,7,9,14,9,-14)
        b='hind_foot_'+side
        box(b,'rock',x,3,3,10,6,10)
        for j in [-1,0,1]:
            z=-5+abs(j)*2
            box(b,'hide',x+4*j,2.5,z,4,5,10,0,j*10)
            box(b,'nail',x+4.5*j,2,z-5,3,4,4,-8)
            box(b,'ivory',x+4.5*j,1.5,z-7,2,3,2)

def mammoth():
    # Snow mantles overlap a brown, shaggy silhouette, tallest at the shoulder.
    for b,z,y,w,h,d in [('body',14,34,35,32,24),('body',1,36,36,35,16),
                        ('chest',-12,39,38,39,17),('neck',-23,40,33,32,15)]:
        box(b,'wool',0,y,z,w,h,d)
        box(b,'beard',0,y-h/2,z,w-3,7,d-1)
        box(b,'mantle',0,y+h/2+.5,z,w+1,5,d+1)
        for s in (-1,1):
            for j in range(0,d-2,5):
                x=s*(w/2-.4)
                Z=z-d/2+j+2
                box(b,'mane',x,y+4,Z,4,h-9,6,4,0,s*3)
                box(b,'wool',x,y-9,Z+1,5,rng.randint(14,21),5,9)
                box(b,'beard',x,y-h/2,Z+2,4,rng.randint(6,12),4,13)
                box(b,'snow',s*(w/2+.2),y+h/2-.8,Z,4,rng.randint(4,8),5)
    for b,z,h,size in [('body',20,50,5),('body',8,54,6),('chest',-5,58,10),('chest',-14,59,7),('neck',-23,55,4)]:
        for s in (-1,1):
            x=s*(6+rng.randint(0,4))
            box(b,'ice',x,h+size*.4,z,4,size+3,5,-23,0,s*12)
            box(b,'frost',x+s,h+size,z+1,3,3,4,-23,0,s*12)
    box('head','mane',0,42,-36,25,25,21)
    box('head','mantle',0,55,-36,26,5,22)
    box('head','wool',0,33,-39,22,13,15)
    box('jaw','beard',0,28,-42,12,9,11)
    box('tail_1','wool',0,31,29,4,18,4,-28)
    box('tail_1','beard',0,23,33,6,7,6,-28)
    # Trunk hangs between the tusks, curling back at the tip.
    for j,(y,z,w,rx) in enumerate([(41,-47,10,-19),(35,-49,10,-15),(29,-51,9,-13),
                                     (23,-52,9,-8),(17,-53,8,0),(11,-52,7,15),(6,-49,6,42)]):
        b='trunk_'+str(min(3,j//2+1))
        box(b,'trunk',0,y,z,w,7,w,rx)
        box(b,'frost' if j==6 else 'wool',0,y-2.6,z,w,2,w+1,rx)
    box('trunk_3','dark',0,3.5,-47,3,1,4,42)
    box('head','ice',0,48,-48,5,11,4,-24)
    box('head','frost',0,44,-50,3,4,3,-24)
    for s,side in [(1,'right'),(-1,'left')]:
        b='head'
        box(b,'beard',s*14,41,-33,5,16,11,10,0,16*s)
        box(b,'mane',s*15,43,-34,5,14,12,9,0,16*s)
        box(b,'dark',s*9,43,-46,8,6,4)
        box(b,'light',s*9,42.6,-48.6,5,2,1,0,0,s*9)
        box(b,'light',s*13.25,42.6,-46.5,1,2,4)
        box(b,'ice',s*8,46.5,-47,13,5,5,0,0,s*12)
        box(b,'blue',s*13,44,-42,4,10,8,9)
        box(b,'ice',s*13.1,40,-41,4,4,7,14)
        box(b,'ice',s*6,58,-39,4,6,5,-25,0,14*s)
        box(b,'mane',s*9,36,-46,7,11,7,-15)
        # Shoulder ice with a bright facet and broken icicle fringe.
        box('chest','blue',s*20,42,-15,6,16,15)
        box('chest','ice',s*21,43,-15,6,14,13)
        box('chest','frost',s*24,45,-17,3,6,7,-29)
        for i in range(3):
            z=-20+5*i
            box('chest','ice',s*24,47-i*3,z,4,8,4,16,0,39*s)
            size=[7,12,6][i]
            box('chest','ice',s*22,36-size/3,z,3,size,3)
            box('chest','frost',s*22,36-size*.8,z,1,4,1)
        # Wide ivory roots, glacial bands and a short hooked tip.
        arc=[(9,36,-46),(11,29,-50),(13,24,-55),(15,21,-61),(17,21,-67),
             (18,24,-72),(18,29,-75),(17,34,-76),(16,37,-75)]
        for j,((x,y,z),(u,v,t)) in enumerate(zip(arc,arc[1:])):
            a=round(-math.degrees(math.atan2(t-z,v-y)))
            w=[7,7,6,6,5,4,3,2][j]
            X,Y,Z=s*(x+u)/2,(y+v)/2,(z+t)/2
            material=['ivory','ivory','ivory','ivory','ice','ice','ice','frost'][j]
            box(b,material,X,Y,Z,w,round(math.dist((x,y,z),(u,v,t)))+2,w,a)
            if j==2:box(b,'frost',X,Y,Z,w+1,2,w+1,a)
        for front,z in [(True,-16),(False,16)]:
            x=13*s
            leg=('front_leg_' if front else 'hind_leg_')+side
            lower=('front_lower_' if front else 'hind_shin_')+side
            foot=('front_foot_' if front else 'hind_foot_')+side
            box(leg,'wool',x,24,z,13,21,14)
            box(lower,'wool',x,12,z,12,16,13)
            box(lower,'mantle',x,7,z,13,4,14)
            box(foot,'beard',x,3,z,13,6,14)
            for j in range(-1,2):
                box(foot,'nail',x+4*j,2,z-6,4,4,4)
                box(lower,'snow',x+4*j,9,z-6,3,rng.randint(2,5),2)

def paint(mat,rect,normal,mask,hot,hotmask):
    x0,y0,x1,y1=rect
    w,h=x1-x0,y1-y0
    fur=mat in ('wool','mane','beard','trunk')
    marks={}
    # Jagged fracture with a single fork, clipped to this UV island.
    path={}
    if w>=4 and h>=5 and mat in ('basalt','ice','blue','rock','trunk','mane','hide','wool','mantle'):
        x=rng.randint(w//4,w*3//4)
        for y in range(h):
            if rng.random()<.48:x=max(0,min(w-1,x+rng.choice([-1,1])))
            path[x,y]=True
            if y==h//2:
                sign=1 if x<w/2 else -1
                for i in range(1,1+w//3):path[x+i*sign,y+i//2]=False
    streaks=[rng.uniform(-.15,.12) for _ in range(w+2)]
    frost_depth=[rng.randint(0,2) for _ in range(w)]
    for y in range(h):
        for x in range(w):
            X,Y=x0+x,y0+y
            grain=marks.setdefault((x//3,y//2),rng.uniform(-.11,.12))
            shade=1.13-.23*y/h+grain+rng.uniform(-.06,.06)
            if fur:shade+=streaks[x+int(y/h*2)]
            if x==0 or y==0: shade+=.13
            if x==w-1 or y==h-1: shade-=.17
            if mat in ('blue','frost','ice') and abs(x-y*.55-1)<.85:shade+=.26
            if mat=='mantle' and y>=h-frost_depth[x]:shade-=.18
            if mat in ('basalt','slate','rock') and w>6 and x==int(w*.6-y*.32):shade-=.17
            base=colors[mat]
            if mat=='magma': base='ffb124' if y<h*.35 else 'ff6510' if y<h*.68 else 'a93718'
            glow=mat in ('gold','light','eye','ember','magma')
            if mat=='basalt' and (x,y) in path and y<.71*h:
                base='ff8d23' if y<.46*h else 'e44d12'
                glow=True
            if mat=='ice' and (x,y) in path and path[x,y]:base='b6f5ff'
            rgb=tuple(min(255,round(c*shade)) for c in bytes.fromhex(base))+(255,)
            normal[X,Y]=rgb
            if glow:mask[X,Y]=rgb
            r,g,b,_=rgb
            lit=glow
            if 'mammoth' in name:
                hot_color=(int(.83*r),min(255,int(g*1.04)),min(255,int(b*1.22)),255)
                if mat in ('ice','blue','frost','mantle'):
                    hot_color=(int(r*.73),min(255,g+34),min(255,b+58),255)
                icy_edge = (mat in ('ice','frost') and y==0) or (mat=='mantle' and y==h-1 and h>=4)
                if glow or icy_edge or ((x,y) in path and (mat in ('blue','ice','trunk','mantle') or
                        (mat=='mane' and path[x,y] and y<h*.45))):
                    hot_color=(153,250,255,255) if glow or y<h*.55 else (70,201,255,255)
                    lit=True
            else:
                hot_color=(min(255,int(r*1.38)),int(g*.76),int(b*.74),255)
                if glow or (x,y) in path:
                    hot_color=(255,206,68,255) if glow else (255,96,13,255)
                    if mat=='magma': hot_color=(255,222,87,255) if y<h*.46 else (255,111,8,255)
                    lit=True
            hot[X,Y]=hot_color
            if lit:hotmask[X,Y]=hot_color

def uid(k):
    return str(uuid.uuid5(uuid.NAMESPACE_URL,name+str(k)))

def rebuild(folder):
    global name,rng,parts
    name=folder.name
    rng=random.Random(741)
    parts=[]
    frost='mammoth' in name
    (mammoth if frost else rex)()
    if not frost:
        # Stagger the stance from hip to toes to keep both silhouettes readable.
        for bone,mat,center,size,rot in parts:
            side=1 if bone.endswith('_right') else -1
            if bone.startswith('hind_'):
                center[2]+=side*round(STRIDE*max(0,1-center[1]/36),2)
            center[1]+=rex_height(bone)
            if bone.startswith(('hand_', 'forearm_')):
                center[2]+=side*(2 if bone.startswith('hand_') else 1)
                center[1]+=side
    geo,bb,anim=[folder/(name+ext) for ext in ('.geo.json','.bbmodel','.animation.json')]
    model,project,clips=[json.loads(p.read_text(encoding='utf8')) for p in (geo,bb,anim)]
    geometry=model['minecraft:geometry'][0]
    width=1024 if frost else 512
    geometry['description'].update(texture_width=width,texture_height=512,visible_bounds_width=22,visible_bounds_height=12,visible_bounds_offset=[0,3,0])
    bones={v['name']:v for v in geometry['bones']}
    for v in bones.values():v.pop('cubes',None)
    # The new mesh already models joint angles in its cubes.
    for v in bones.values():
        v.pop('rotation',None)
    if not frost:
        for s,side in [(1,'right'),(-1,'left')]:
            for joint,x,y,z in [('arm',10,34,-17),('forearm',11,28,-16),('hand',11,23,-22),
                                ('hind_shin',11,23,-2),('hind_ankle',11,11,7),('hind_foot',11,4,5)]:
                if joint.startswith('hind_'):
                    z+=s*round(STRIDE*(1-y/36),2)
                elif joint=='hand':
                    z+=2*s
                    y+=s
                bones[joint+'_'+side]['pivot']=[s*x,y,z]
        for joint,z in [('chest',-3),('neck_1',-11),('neck_2',-20)]:
            bones[joint]['pivot'][2]=z-RIB_EXTENSION
        for joint in ('arm','forearm','hand'):
            for side in ('left','right'):
                bones[joint+'_'+side]['pivot'][2]-=RIB_EXTENSION
        bones['head']['pivot']=[0,42,-41]
        bones['jaw']['pivot']=[0,37,-42]
        # Always start from rest coordinates so running the generator twice
        # cannot move the hips or the dorsal chain a second time.
        rest_y={'body':35.6914,'chest':35.6914,'neck_1':36.1914,'neck_2':39.1914,
                'hind_leg_left':36.1914,'hind_leg_right':36.1914}
        for joint,group in bones.items():
            base=36.6914 if joint.startswith('tail_') else rest_y.get(joint,group['pivot'][1])
            group['pivot'][1]=base+rex_height(joint)
        bones['neck_1']['rotation']=[-12,0,0]
        bones['head']['rotation']=[10,0,0]
    else:
        for i,pivot in enumerate([[0,44,-46],[0,32,-50],[0,20,-52]],1):
            bones['trunk_'+str(i)]['pivot']=pivot
    groups={}
    def visit(node):
        groups[node['name']]=node
        node['children']=[k for k in node['children'] if isinstance(k,dict)]
        for child in node['children']: visit(child)
    visit(project['outliner'][0])
    project['resolution']={'width':width,'height':512}
    project['elements']=[]
    atlas=Image.new('RGBA',(width,512))
    glow=Image.new('RGBA',atlas.size)
    hot=atlas.copy()
    hotmask=glow.copy()
    u=v=row=0
    for i,(bone,m,p,size,angles) in enumerate(sorted(parts,key=lambda c:-sum(c[3][1:]))):
        w,h,d=size
        if u+2*(w+d)>width:u=0;v+=row;row=0
        assert v+h+d<=512,(name,v,h,d)
        row=max(row,h+d+1)
        org=[round(a-b/2,3) for a,b in zip(p,size)]
        cube=dict(origin=org,size=size,uv=[u,v],pivot=p,rotation=angles)
        bones[bone].setdefault('cubes',[]).append(cube)
        faces={}
        for face,a,b,c,e in [('east',0,d,d,h),('north',d,d,w,h),('west',d+w,d,d,h),
                              ('south',2*d+w,d,w,h),('up',d,0,w,d),('down',d+w,0,w,d)]:
            rect=[u+a,v+b,u+a+c,v+b+e]
            paint(m,rect,atlas.load(),glow.load(),hot.load(),hotmask.load())
            if face=='up': rect=rect[2:]+rect[:2]
            if face=='down':rect=[rect[2],rect[1],rect[0],rect[3]]
            faces[face]=dict(uv=rect,texture=0)
        x,y,z=org
        rx,ry,rz=angles
        project['elements'].append(dict(name=f'{bone}_{m}_{i}',box_uv=True,autouv=0,
            to=[-x,y+h,z+d],origin=[-p[0],p[1],p[2]],rotation=[-rx,-ry,rz],
            uv_offset=[u,v],faces=faces,type='cube',uuid=uid(i),**{'from':[-x-w,y,z]}))
        groups[bone]['children'].append(uid(i))
        u+=2*(w+d)+1
    for key,group in groups.items():
        x,y,z=bones[key]['pivot']
        group['origin']=[-x,y,z]
        group['rotation']=[-bones[key].get('rotation',[0])[0],0,0]
    tex=folder/'textures'
    def save(im,suffix): im.save(tex/(name+suffix+'.png'))
    save(atlas,'')
    save(glow,'_glowmask')
    save(glow,'_emissive')
    save(hot,'_enraged')
    save(hotmask,'_enraged_glowmask')
    sleep=atlas.copy()
    sleep.paste((37,25,29,255),(0,0,width,512),glow)
    save(sleep,'_sleeping')
    skeleton=atlas.convert('L').point(lambda x:min(255,65+x)).convert('RGBA')
    skeleton.putalpha(atlas.getchannel('A'))
    save(skeleton,'_skeleton')
    texture=project['textures'][0]
    texture.update(width=width,height=512,uv_width=width,uv_height=512,source='data:image/png;base64,'+
                   base64.b64encode((tex/(name+'.png')).read_bytes()).decode())
    project['textures']=[texture]
    def motion(clip,bone,keys):
        label='animation.'+name+'.'+clip
        entry=clips['animations'][label]
        bbclip=next(c for c in project['animations'] if c['name']==label)
        group=bbclip['animators'].setdefault(groups[bone]['uuid'],dict(name=bone,type='bone',keyframes=[]))
        group['keyframes']=[k for k in group['keyframes'] if k['channel']!='rotation']
        track=entry['bones'].setdefault(bone,{})['rotation']={}
        for j,vec in enumerate(keys):
            t=round(entry['animation_length']*j/(len(keys)-1),4)
            track[str(t)]=dict(vector=vec,lerp_mode='catmullrom')
            group['keyframes'].append(dict(channel='rotation',time=t,uuid=uid(label+bone+str(j)),
                data_points=[dict(zip('xyz',map(str,vec)))],interpolation='catmullrom',color=-1))
    # One-shot transitions return all animated joints to their rest pose.
    # Replace the legacy looping charge so its forward pitch cannot bury the tusks.
    transition='charge_avalanche' if frost else 'phase2_enrage'
    label='animation.'+name+'.'+transition
    entry=clips['animations'][label]
    entry.update(loop=False,bones={})
    editor=next(c for c in project['animations'] if c['name']==label)
    editor.update(loop='once',animators={})
    if frost:
        motion(transition,'neck',[[x,0,0] for x in [0,3,-6,-8,-2,0]])
        motion(transition,'head',[[x,0,0] for x in [0,2,-5,-7,-4,0]])
        for j in range(1,4):
            motion(transition,'trunk_'+str(j),[[x,0,0] for x in [0,0,-12,-18,-8,0]])
        # Keep the tusks above ground on the new frost burst.
        motion('attack_trunk_slam','head',[[x,0,0] for x in [0,-10,-5,3,0]])
        motion('attack_trunk_slam','trunk_1',[[x,0,0] for x in [0,-38,-25,4,0]])
        motion('attack_trunk_slam','trunk_2',[[x,0,0] for x in [0,-20,-10,5,0]])
        for j in range(1,4):
            motion('idle','trunk_'+str(j),[[round(4*math.sin(k*math.pi/4-j)),round(5*math.cos(k*math.pi/4-j)),0] for k in range(9)])
        motion('blizzard_trumpet','trunk_3',[[x,0,0] for x in [0,12,28,30,22,12,0]])
    else:
        motion(transition,'chest',[[x,0,0] for x in [0,5,-4,-6,-4,0,0]])
        motion(transition,'head',[[x,0,0] for x in [0,8,-10,-12,-8,1,0]])
        motion(transition,'jaw',[[x,0,0] for x in [21,10,38,45,41,27,21]])
        motion('idle','jaw',[[x,0,0] for x in [21,26,23,30,21]])
        for s,side in [(1,'right'),(-1,'left')]:
            motion('idle','arm_'+side,[[x*s,0,0] for x in [0,5,0,-5,0]])
            motion('idle','hand_'+side,[[x,0,0] for x in [0,-9,3,7,0]])
        motion('roar_shockwave','jaw',[[x,0,0] for x in [7,13,36,31,38,25,7]])
        motion('idle','tail_4',[[0,y,0] for y in [0,7,0,-7,0]])
    for path,obj in [(geo,model),(anim,clips),(bb,project)]:
        path.write_text(json.dumps(obj,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    print(name,len(parts),'cubes',len(clips['animations']),'animations',v+row-1,'atlas rows')

if __name__=='__main__':
    for boss in ['boss_tyrant_trex','boss_alpha_mammoth']:
        rebuild(ROOT/boss)
