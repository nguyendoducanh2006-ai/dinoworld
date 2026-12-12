"""Export registered bone weapon models and the selected in-game paleoflora design."""
import argparse
import json
import math
import random
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from generate_expansion import ROOT, ASSET, rid, write
from generate_paleoflora import Atlas64, solid_box, validate_model, DISPLAY_3D
from generate_lab_art import _model_quads, render_mc_block_model
from generate_exploration_art import save_bbmodel

WEAPONS = ROOT / "models/weapons"
PLANTS = ROOT / "models/flora_redesign"
WEAPON_NAMES = {"dinosaur_bone_spear":"Giáo nanh khủng long",
                "dinosaur_bone_sword":"Kiếm sống lưng khủng long"}
FLORA_NAMES = {"osmunda":"Dương xỉ Osmunda", "dicksonia":"Dương xỉ thân gỗ Dicksonia",
               "fern_meadow":"Thảm dương xỉ", "equisetum":"Bụi mộc tặc",
               "williamsonia_sapling":"Tuế Williamsonia", "cycadeoidea_sapling":"Tuế Cycadeoidea",
               "williamsonia_leaves":"Tán lá Williamsonia", "cycadeoidea_leaves":"Tán lá Cycadeoidea"}
PALETTE = ["#D6C69C","#F5EBCB","#8A7859","#553526","#98643D","#3B2926",
           "#B78142","#E1AE5E","#E78924","#4A5B38","#203B2C","#528B3C",
           "#86B850","#B7C875","#9A7E49","#213824"]

def atlas(plant=False):
    a=Atlas64();rng=random.Random(711 if plant else 512)
    for i,c in enumerate(PALETTE):
        base=tuple(bytes.fromhex(c[1:]));tx,ty=i%4,i//4
        a.tile_fill(tx,ty,(*base,255))
        for x in range(16):
            for y in range(16):
                delta=rng.choice((-9,-4,0,0,4,8))
                a.tile_px(tx,ty,x,y,tuple(max(0,min(255,v+delta)) for v in base)+(255,))
        if i in (0,1,2):
            for x,y in ((3,3),(10,8),(6,12)):
                a.tile_rect(tx,ty,x,y,x,y+2,fill=tuple(int(v*.66) for v in base)+(255,))
        if i in (3,4):
            for x in (2,7,12):
                a.tile_rect(tx,ty,x,0,x,15,fill=tuple(int(v*.72) for v in base)+(255,))
        if i in (5,6,7):
            a.tile_rect(tx,ty,0,0,15,0,fill=tuple(min(255,int(v*1.3)) for v in base)+(255,))
    if plant:
        # Opaque green stem tiles; dense cutout foliage is reserved for tile 10.
        ox,oy=32,32
        dark=(37,75,36,255);mid=(62,105,43,255);light=(86,130,55,255)
        for x in range(16):
            for y in range(16):
                cluster=((x//3)*5+(y//3)*7)%4
                col=(dark,mid,mid,light)[cluster]
                if (x*7+y*13)%29==0:col=(0,0,0,0)
                a.img.putpixel((ox+x,oy+y),col)
    return a

def uv(a,i):return a.uv(i%4,i//4)

class Shape:
    def __init__(self,a):self.a=a;self.elements=[];self.groups={}
    def box(self,lo,hi,tile,group,rot=None):
        e=solid_box(lo,hi,uv(self.a,tile),rot=rot)
        self.groups.setdefault(group,[]).append(len(self.elements));self.elements.append(e)

def weapon(name):
    a=atlas();s=Shape(a)
    if name=="dinosaur_bone_spear":
        s.box([7.3,-12,7.3],[8.7,18,8.7],3,"Cán gỗ")
        for y in range(-8,12,3):
            s.box([7.05,y,7.05],[8.95,y+.65,8.95],5,"Dây quấn da")
            s.box([6.95,y+.55,7.15],[9.05,y+.8,8.85],4,"Dây quấn da")
        for y in (-11,12,15.2,17):
            s.box([6.8,y,6.8],[9.2,y+.75,9.2],6,"Khớp đồng")
        for j,width in enumerate((4.7,4.3,3.7,3.1,2.5,1.9,1.2,.55)):
            y=17.75+j*1.6
            s.box([8-width/2,y,7.15],[8+width/2,y+1.6,8.85],0,"Mũi nanh")
            s.box([7.72,y,6.95],[8.28,y+1.6,9.05],1,"Sống nanh")
        s.box([7.5,13.4,6.5],[8.5,15,7],8,"Khảm hổ phách")
        for k in range(4):
            s.box([9+k*.4,11-k*1.8,7.6],[9.45+k*.4,12.5-k*1.8,8],5,"Dây buộc")
        s.box([10.4,4,7.3],[11.2,7,8.3],0,"Bùa răng")
        s.box([7.1,-13,7.1],[8.9,-11.5,8.9],2,"Chuôi xương")
    elif name=="dinosaur_bone_sword":
        s.box([6.9,-4,7],[9.1,6,9],3,"Chuôi")
        for y in range(-3,6,2):
            s.box([6.65,y,6.8],[9.35,y+.7,9.2],5,"Dây quấn")
        s.box([6,-5,6.4],[10,-3.6,9.6],0,"Đốt sống chuôi")
        s.box([7,-5.4,6.1],[9,-3.8,6.5],8,"Hổ phách")
        s.box([3,5.8,6.7],[13,7.2,9.3],2,"Chắn tay xương")
        for sign in (-1,1):
            s.box([8+sign*5-.7,6.3,6.8],[8+sign*5+.7,9,9.2],0,"Nanh chắn tay",
                  {"axis":"z","angle":sign*22.5,"origin":[8+sign*4,6.5,8]})
        for j in range(11):
            y=7+j*1.9;width=4.3 if j<6 else 4.3-(j-5)*.68
            center=8+(j/10)**2*1.9
            s.box([center-width/2,y,7.15],[center+width/2,y+1.9,8.85],0,"Lưỡi xương cong")
            s.box([center-.3,y,6.9],[center+.3,y+1.9,9.1],1,"Gờ sống lưỡi")
            if 1<=j<=7:
                s.box([center-width/2-.85,y,7.35],[center-width/2+.2,y+1.3,8.65],2,"Răng cưa hóa thạch",
                      {"axis":"z","angle":-22.5,"origin":[center-width/2,y,8]})
        for y in (9,13,17,21):
            s.box([8,y,6.82],[8.5,y+.45,6.94],2,"Vết khắc")
    else:
        raise ValueError("Unknown weapon: "+name)
    model={"textures":{"tex":rid("item/"+name),"particle":rid("item/"+name)},
           "elements":s.elements,"display":{
               "gui":{"rotation":[0,0,35],"scale":[.55,.55,.55]},
               "firstperson_righthand":{"rotation":[0,-90,20],"translation":[1,1,0],"scale":[.7,.7,.7]},
               "thirdperson_righthand":{"rotation":[0,-90,0],"translation":[0,2,0],"scale":[.65,.65,.65]},
               "ground":{"scale":[.35,.35,.35],"translation":[0,4,0]},
               "fixed":{"rotation":[0,0,0],"scale":[.55,.55,.55]}}}
    return a.img,model,s.groups

def leaf_crown(s,height,barrel=False):
    # Overlapping cuboid masses use the familiar Minecraft leaves silhouette.
    h=height
    for lo,hi in [
        ([3,h-1,3],[13,h+3,13]),
        ([0,h-2,5],[5,h+1,11]),([11,h-2,5],[16,h+1,11]),
        ([5,h-2,0],[11,h+1,5]),([5,h-2,11],[11,h+1,16]),
        ([5,h+3,5],[11,h+5,11])]:
        s.box(lo,hi,10,"Khối tán lá Minecraft")
    if barrel:
        s.box([6.7,h+4,6.7],[9.3,h+6,9.3],14,"Nón sinh sản")

def tube(s,points,width,tile,group):
    for a,b in zip(points,points[1:]):
        s.box([min(a[i],b[i])-width/2 for i in range(3)],
              [max(a[i],b[i])+width/2 for i in range(3)],tile,group)

def fiddlehead(s,base,height,radius,yaw,group):
    angle=math.radians(yaw)
    def point(x,y,z=0):
        return (base[0]+x*math.cos(angle)-z*math.sin(angle),
                base[1]+y,base[2]+x*math.sin(angle)+z*math.cos(angle))
    stem=[point(-1.4*(1-t)**2,height*t) for t in (0,.2,.4,.6,.8,1)]
    if base[1]>1:
        start=(8,base[1],8);end=stem[1]
        stem=[tuple(start[j]+(end[j]-start[j])*i/6 for j in range(3)) for i in range(6)]+stem[1:]
    tube(s,stem,.55,11,group+" / cuống")
    total=math.pi*2.55
    coil=[]
    for i in range(33):
        t=i/32;rad=radius*(1-.82*t);a=math.pi-total*t
        coil.append(point(radius+rad*math.cos(a),height+rad*math.sin(a)))
    tube(s,coil,.47,12,group+" / đầu cuộn")
    for k,t in enumerate((.38,.55,.71)):
        x=-1.4*(1-t)**2;y=height*t
        for side in (-1,1):
            leaf=[point(x,y),point(x+.6,y+.35,side*.7),
                  point(x+.8,y+.8,side*1.45),point(x+.5,y+1,side*1.6)]
            tube(s,leaf,.3,12 if k%2 else 11,group+" / lá non")

def plant(name):
    a=atlas(True);s=Shape(a)
    if name.endswith("_leaves"):
        s.box([0,0,0],[16,16,16],10,"Khối lá Minecraft")
        a.img=a.img.crop((32,32,48,48)).resize((64,64),Image.Resampling.NEAREST)
        for direction,face in s.elements[0]["faces"].items():
            face["cullface"]=direction
            face["uv"]=[0,0,16,16]
    elif name in ("williamsonia_sapling","cycadeoidea_sapling"):
        barrel=name.startswith("cycadeoidea")
        height=7 if barrel else 12;radius=2.4 if barrel else 1.15
        s.box([8-radius,0,8-radius],[8+radius,height,8+radius],3,"Thân có sẹo lá")
        for y in range(1,height,2):
            r=radius+.22
            s.box([8-r,y,8-r],[8+r,y+.45,8+r],4,"Sẹo cuống lá")
        leaf_crown(s,height,barrel)
    elif name in ("osmunda","dicksonia","fern_meadow"):
        if name=="dicksonia":
            s.box([6.5,0,6.5],[9.5,10,9.5],3,"Thân dương xỉ")
            for y in (2,4,6,8):
                s.box([6.2,y,6.2],[9.8,y+.4,9.8],4,"Sẹo lá")
            configs=[((7,10,7),9,2.8,0),((9,10,9),6.5,2.2,150),((7,10,9),5.4,1.8,260)]
        elif name=="osmunda":
            configs=[((6,0.275,7),11,3,0),((10,0.275,9),8,2.4,150),((7,0.275,10),6,1.9,260)]
        else:
            configs=[((4,.275,5),4.7,1.5,0),((11,.275,10),6.5,2,150),((5,.275,12),3.2,1.2,280)]
        for i,(base,h,rad,yaw) in enumerate(configs):
            fiddlehead(s,base,h,rad,yaw,f"Tàu lá {i+1}")

    elif name=="equisetum":
        for x,z,h in ((8,8,15),(4,6,10),(11,4,12),(12,11,9),(5,12,7)):
            s.box([x-.28,0,z-.28],[x+.28,h,z+.28],11,"Thân mộc tặc")
            for y in range(2,h,3):
                s.box([x-.38,y,z-.38],[x+.38,y+.3,z+.38],9,"Đốt thân")
                for dx,dz in ((1,0),(-1,0),(0,1),(0,-1)):
                    tube(s,[(x,y,z),(x+dx*1.6,y+.6,z+dz*1.6),
                            (x+dx*2.2,y+1.3,z+dz*2.2)],.2,12,"Cành vòng")
            s.box([x-.4,h,z-.4],[x+.4,h+1.2,z+.4],14,"Bông bào tử")
    model={"ambientocclusion":False,"render_type":"minecraft:cutout_mipped" if name.endswith("_leaves") else "minecraft:cutout",
           "textures":{"tex":rid("block/"+name),"particle":rid("block/"+name)},
           "elements":s.elements,"display":DISPLAY_3D}
    return a.img,model,s.groups

def save(name,im,model,groups,folder,destination,live):
    validate_model(name,model)
    destination.mkdir(parents=True,exist_ok=True)
    im.save(destination/f"{name}.png")
    write(destination/"java"/folder/f"{name}.json",model)
    save_bbmodel(name,model,im,name,folder,
                 [(k,v,[8,8,8]) for k,v in groups.items()],output_dir=destination)
    if live:
        im.save(ASSET/f"textures/{folder}/{name}.png")
        write(ASSET/f"models/{folder}/{name}.json",model)
        if folder=="block":
            write(ASSET/f"models/item/{name}.json",{"parent":rid("block/"+name)})

def preview(records,dest,title):
    cw,ch=410,480;cols=min(3,len(records));rows=math.ceil(len(records)/cols)
    sheet=Image.new("RGBA",(cols*cw+32,rows*ch+90),(17,24,30,255));d=ImageDraw.Draw(sheet)
    font=ImageFont.truetype("C:/Windows/Fonts/segoeuib.ttf",23)
    small=ImageFont.truetype("C:/Windows/Fonts/segoeui.ttf",16)
    d.text((24,20),title,font=font,fill="#E7DBC2")
    for i,(name,label,im,model) in enumerate(records):
        x=16+(i%cols)*cw;y=76+(i//cols)*ch
        d.rounded_rectangle((x,y,x+cw-12,y+ch-16),radius=12,fill="#202D32",outline="#496155",width=2)
        tex=np.array(im,dtype=np.uint8)
        quads=_model_quads(model,tex)
        view=render_mc_block_model(quads,tex,(.42,.32,-.86),out_size=380,ss=2)
        sheet.alpha_composite(view,(x+9,y+20))
        d.text((x+18,y+405),label,font=font,fill="#EEE2C8")
        d.text((x+18,y+440),f"{len(model['elements'])} khối · texture 64×64",font=small,fill="#A9C0B1")
    sheet.save(dest)

def generate_flora(previews=False):
    records=[]
    for name,label in FLORA_NAMES.items():
        im,model,groups=plant(name)
        save(name,im,model,groups,"block",PLANTS,True)
        records.append((name,label,im,model))
    if previews:
        preview(records,PLANTS/"flora_preview.png","DINOWORLD / THỰC VẬT CỔ ĐẠI")
        preview(records[:3],PLANTS/"ferns_preview.png","DINOWORLD / DƯƠNG XỈ — MẪU ĐẦU CUỘN")
    return records

def generate(previews=True):
    records=[]
    for name,label in WEAPON_NAMES.items():
        im,model,groups=weapon(name)
        save(name,im,model,groups,"item",WEAPONS,True)
        records.append((name,label,im,model))
    if previews:preview(records,WEAPONS/"weapons_preview.png","DINOWORLD / VŨ KHÍ XƯƠNG")
    records+=generate_flora(previews)
    report={name:{"elements":len(model["elements"]),"texture":[64,64],
                  "status":"in_game_visual" if name in FLORA_NAMES else "in_game_weapon"}
            for name,label,im,model in records}
    write(ROOT/"models/weapon_flora_manifest.json",report)
    print("Exported 2 live weapon models and 8 live flora models, with embedded-texture Blockbench sources.")

if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--no-preview",action="store_true")
    generate(not parser.parse_args().no_preview)
