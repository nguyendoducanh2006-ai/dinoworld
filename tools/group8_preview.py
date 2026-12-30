"""Build a five-species resource pack, without touching production assets."""
import json, math, random, zipfile
from pathlib import Path
from PIL import Image
import numpy as np

root=Path(__file__).resolve().parents[1]
out=root/'previews/group8'
assets=out/'pack/assets/dinoworld'
ids=['t_rex','triceratops','velociraptor','woolly_mammoth','titanoboa']
species=json.loads((root/'docs/all_127_species_manifest.json').read_bytes())

def faces(c):
    x,y,z=c['size']
    w,h,d=map(math.floor,(x,y,z))
    u,v=c['uv']
    yield 'west',(u+d+w,v+d,d,h),(z,y)
    yield 'east',(u,v+d,d,h),(z,y)
    yield 'north',(u+d,v+d,w,h),(x,y)
    yield 'south',(u+d+w+d,v+d,w,h),(x,y)
    yield 'up',(u+d,v,w,d),(x,z)
    yield 'down',(u+d+w,v,w,d),(x,z)

groups={s['id']:s['group'] for s in species}
fur=set('andrewsarchus arctodus_simus aurochs cave_bear cave_lion dire_wolf mammotherium mastodon megaloceros megatherium smilodon thylacine woolly_mammoth woolly_rhinoceros'.split())
feathers=set('archaeopteryx deinonychus haasts_eagle passenger_pigeon great_auk pyroraptor yutyrannus'.split())

def paint(im,w,h,id,bone,index,side,skin,seed):
    # Keep landmarks on the original UV island, build highlights on the target grid.
    a=np.array(im.resize((w,h),0),dtype=float)
    if id not in ids and (w<im.width or h<im.height) and skin!='skeleton':
        # A sub-pixel stripe can otherwise disappear or turn into a solid band.
        filtered=np.asarray(im.resize((w,h),Image.Resampling.BOX),dtype=float)
        opaque=(filtered[:,:,3]==255)&(a[:,:,3]==255)
        a[opaque,:3]=a[opaque,:3]*.4+filtered[opaque,:3]*.6
    rng=random.Random(seed)
    Y,X=np.mgrid[0:h,0:w]
    rgb=a[:,:,:3]
    value=rgb.mean(axis=2)
    relief=np.zeros((h,w))
    if skin!='skeleton' and min(w,h)>=3:
        head=bone=='head'
        special=(value>176)|(value<27)|((rgb[:,:,0]>155)&(rgb[:,:,1]<115))
        # Soften isolated speckle within the same material.
        src=rgb.copy()
        weight=np.ones((h,w,1))
        for dx,dy in [(1,0),(-1,0),(0,1),(0,-1)]:
            near=np.take(np.take(src,np.clip(np.arange(w)+dx,0,w-1),axis=1),np.clip(np.arange(h)+dy,0,h-1),axis=0)
            k=(np.abs(near-src).max(axis=2)<48)[:,:,None]*.65
            rgb+=near*k
            weight+=k
        rgb/=weight
        if id in fur and not bone.startswith(('tusk','horn','antler','claw','tooth','teeth')):
            for x in range(0,w,2):
                for y in range(rng.randrange(-3,1),h,5):
                    length=rng.randint(3,6)
                    v=rng.choice([-18,-10,7,12,17])
                    relief[max(y,0):y+length,x:x+2]+=v
                    relief[max(y+length-2,0):y+length+1,x:x+1]-=8
            relief+=np.round(10-21*Y/h)
        elif id=='titanoboa':
            # Staggered scale plates, gold rims on the dark saddles.
            for y in range(0,h,3):
                for x in range(rng.randint(-3,0),w,4):
                    b=rng.choice([-10,-5,0,4,8])
                    relief[y:y+2,max(x,0):x+4]+=b
                    relief[y+2:y+3,max(x+1,0):x+3]+=b-9
                    relief[y:y+1,max(x,0):x+2]+=8
            if not head and index==0 and (bone.startswith(('seg','neck')) or bone=='body'):
                if side in ['east','west']:
                    r=abs(X-w*.5)/(.4*w)+abs(Y-h*.25)/(.55*h)
                    relief+=np.where(r<.8,-22,np.where(r<1.02,25,0))
                elif side=='up':
                    r=abs(X-w*.5)/(.39*w)+abs(Y-h*.5)/(.39*h)
                    relief+=np.where(r<.74,-24,np.where(r<1.0,27,0))
            if head and index==0 and side in ['east','west']:
                relief+=np.where((Y>h*.55)&(Y<h*.75),-15,0)
        elif groups[id]=='AquaticSwimAI' and not bone.startswith(('eye','teeth','jaw')):
            if side in ('west','east','south','north'):
                relief+=np.round(8-15*Y/h)
                if bone.startswith(('body','chest','tail','neck','seg')):
                    relief+=np.where(Y==int(h*.45),11,0)
            if id in ('alligator_gar','arapaima','arowana','coelacanth','goliath_tigerfish','sturgeon'):
                for y in range(0,h,3):
                    for x in range(-2 if y%2 else 0,w,4):
                        relief[y:y+2,max(0,x):x+3]+=rng.choice([-6,5,9])
                        relief[y+2:y+3,max(0,x+1):x+3]-=8
        elif id in feathers or groups[id]=='FlightlessBirdAI':
            for y in range(0,h,4):
                for x in range(0,w,3):
                    v=rng.randint(-8,10)
                    relief[y:y+3,x:x+3]+=v
                    relief[y+2:y+4,x+1:x+2]+=v+7
                    relief[y+3:y+4,x:x+1]-=9
        elif id=='velociraptor':
            relief+=np.where((X+Y//2)%4==0,-12,4)
            if side in ('east','west') and bone in ('body','neck_upper','neck_base','chest'):
                relief+=np.where(Y==int(h*.36),20,0)
        else:
            for y in range(0,h,2):
                for x in range(0,w,3):
                    v=rng.choice([-10,-6,0,5,10])
                    relief[y:y+2,x:x+2]=v
                    relief[y,x:x+2]+=6
            if id=='t_rex' and side in ('east','west') and index==0 and bone in ('body','chest','neck_base','hind_leg_left','hind_leg_right'):
                for f,l in ((.22,.38),(.53,.6),(.81,.32)):
                    relief-=np.where((Y<l*h)&(abs(X-w*f+Y*.18)<1.7-Y/h*2),22,0)
            if id=='triceratops' and bone=='frill':
                relief+=np.where((Y==1)|(X==1)|(X==w-2),21,0)
        relief[0,:]+=7
        relief[-1,:]-=10
        relief[:,0]+=4
        relief[:,-1]-=5
        contrast=np.array([1.09,1.07,1.04]) if id!='woolly_mammoth' else np.array([1.14,1.08,1.02])
        toned=(rgb-87)*contrast+90+relief[:,:,None]
        rgb[:]=np.where(special[:,:,None],src,np.round(toned/4)*4)
        if groups[id] in ('CarnivoreLandAI','HerbivoreLandAI') and ('leg_' in bone or 'shin_' in bone) and min(w,h)>=5:
            # Break up the grid on the limbs with tapered bands.
            base=np.median(src,axis=(0,1))
            band=np.abs(Y/h-.24-.21*(X/w))<.12*(1-X/w)
            band|=np.abs(Y/h-.65+.16*(X/w))<.09*(X/w)
            shade=relief*.6+10-24*Y/h-34*band
            rgb[:]=base*.65+rgb*.35+shade[:,:,None]
        eye_cube=index in (7,8) if id=='titanoboa' else index==0
        if id not in ids and (head or 'eye' in bone) and side in ('east','west') and 'sleeping' not in skin:
            # Preserve single-pixel irises when rounding a small face down.
            original=np.array(im,dtype=float)
            dark=original[:,:,:3].max(axis=2)<38
            adjacent=np.zeros_like(dark)
            adjacent[:,1:]|=dark[:,:-1]
            adjacent[:,:-1]|=dark[:,1:]
            accent=(original[:,:,0]>165)&(original[:,:,1]>70)&(original[:,:,2]<92)
            points=np.argwhere(adjacent & accent & (original[:,:,3]>225))
            if 0<len(points)<=16:
                for yy,xx in points:
                    tx=int((xx+.5)*w/im.width)
                    ty=int((yy+.5)*h/im.height)
                    rgb[ty,tx]=original[yy,xx,:3]
                if len(points)>=3:
                    yy,xx=points[0]
                    rgb[int((yy+.5)*h/im.height),int((xx+.5)*w/im.width)]=[255,232,163]
        if id in ids and head and eye_cube and side in ('east','west') and 'sleeping' not in skin:
            # Eye art on the outward-facing side of the skull.
            palette={'#':(27,19,16),'o':(162,74,20),'a':(255,178,41),
                     'y':(255,223,109),'*':(255,248,212),'b':(87,48,28)}
            x,y,rows={
              't_rex':(0,1,['b#####b','##ooo##','#a*##o#','#ya##a#','#oa##a#','b#####b','..bbb..']),
              'woolly_mammoth':(0,4,['bbbbbb','b####b','#*###b','#b##o#','bboo#b','.bbb..']),
              'triceratops':(1,2,['###','*#o','a##']),
              'velociraptor':(1,1,['y##','a#o','o##']),
              'titanoboa':(3,0,['..######..','.#o*##ao#.','#ay*##yaa#','#oya##yao#','.#oo##oo#.','..######..'])
            }[id]
            view=rgb if side=='west' else rgb[:,::-1]
            for j,row in enumerate(rows):
                for k,p in enumerate(row):
                    if p!='.' and x+k<w and y+j<h:view[y+j,x+k]=palette[p]
    return Image.fromarray(a.clip(0,255).astype('uint8'))

def build(sp,assets=assets):
    key=sp['id']
    data=json.loads((root/sp['sources']['geometry']).read_bytes())
    g=data['minecraft:geometry'][0]
    islands=[]
    ratio=sp['scale']
    for b in g['bones']:
        for i,c in enumerate(b.get('cubes',[])):
            mapping={}
            for side,src,(w,h) in faces(c):
                W,H=max(1,round(w*ratio)),max(1,round(h*ratio))
                # Keep a full source texel for pupils, eyelids and teeth, even
                # when a small animal has a lower world-space density.
                if key not in ids and (b['name'] in ('head','jaw') or 'eye' in b['name']):
                    W,H=max(W,src[2]),max(H,src[3])
                name=side
                if c.get('mirror',False) and side in ('up','down'):
                    name='down' if side=='up' else 'up'
                face={}
                mapping[name]=face
                islands.append((W,H,face,src,b['name'],i,side))
            c['uv']=mapping
    size=128
    while size<max(max(w,h)+2 for w,h,*_ in islands):
        size*=2
    while True:
        x=y=row=0
        for w,h,face,*_ in sorted(islands,key=lambda item:-item[1]):
            if x+w+2>size:
                y+=row;x=row=0
            face.update(uv=[x+1,y+1],uv_size=[w,h])
            x+=w+2;row=max(row,h+2)
        if y+row<=size:break
        size*=2
    for w,h,face,_,_,_,side in islands:
        if side=='down':
            face['uv'][1]+=h
            face['uv_size'][1]=-h
    desc=g['description']
    desc.update(identifier='geometry.'+key,texture_width=size,texture_height=size)
    path=assets/sp['assets']['geometry']
    path.parent.mkdir(exist_ok=True,parents=True)
    path.write_text(json.dumps(data,indent=2),encoding='utf8')
    count=0
    for skin,source in sp['sources']['textures'].items():
        atlas=Image.new('RGBA',(size,size))
        with Image.open(root/source) as original:
            src=original.convert('RGBA')
        for seed,(w,h,face,(u,v,sw,sh),bone,i,side) in enumerate(islands):
            tile=src.crop((u,v,u+sw,v+sh))
            tile=paint(tile,w,h,key,bone,i,side,skin,seed)
            x,y=face['uv'];y-=h if face['uv_size'][1]<0 else 0
            atlas.paste(Image.fromarray(np.pad(np.asarray(tile),((1,1),(1,1),(0,0)),mode='edge')),(x-1,y-1))
        dest=assets/sp['assets']['textures'][skin]
        dest.parent.mkdir(parents=True,exist_ok=True)
        atlas.save(dest)
        count+=1
    print(key,size,count,len(islands))

if __name__=='__main__':
    for sp in species:
        if sp['id'] in ids:build(sp)
    (out/'pack/pack.mcmeta').write_text(json.dumps({'pack':{'pack_format':34,'description':'DinoWorld | Group 8 - 16px Preview'}}))
    with zipfile.ZipFile(out/'DinoWorld-Group8-16px.zip','w',zipfile.ZIP_DEFLATED) as z:
        z.write(out/'pack/pack.mcmeta','pack.mcmeta')
        for sp in species:
            if sp['id'] in ids:
                for name in [sp['assets']['geometry'],*sp['assets']['textures'].values()]:
                    z.write(assets/name,'assets/dinoworld/'+name)
