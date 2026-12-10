"""Export authored structure block geometry to editable Blockbench projects and contact sheets."""
import base64
import io
import json
import uuid
import zipfile
from pathlib import Path
from PIL import Image, ImageDraw
from ancient_architecture import PROFILES, build, AIR
from generate_expansion import ROOT
from generate_paleo_sites import _save_template, _render_iso_voxels, write_preview_sheet

LABELS = dict(zip(PROFILES, [
    "Tu viện khảo cổ", "Khu khai quật hóa thạch", "Núi lửa & đền đá",
    "Hố thiên thạch", "Lăng mộ ma mút", "Thánh đường dưới biển",
    "Đền Hổ Phách", "Thánh điện dực long", "Cổng Kỷ Jura",
    "Kho DNA Khủng Long", "Kho DNA Băng Hà", "Đảo bảo tồn tiền sử",
    "Thung lũng thất lạc", "Đảo bảo tồn Băng Hà", "Đấu trường Bạo Chúa",
    "Đấu trường Ma Mút", "Sân đền Khủng Long", "Sân đền Băng Hà",
    "Thánh điện Deep Dark", "Kho Hybrid Ancient City",
    "Nghĩa địa Xương Nether", "Lò Rèn Bazan Nether", "Đài Thời Không The End",
]))
DEST = ROOT / "models/structures"
VANILLA = next((ROOT / "build/moddev/artifacts").glob("*client-extra*"))

def surface(cells):
    solid={p:b for p,b in cells.items() if b[0]!=AIR}
    return {p:b for p,b in solid.items() if any((p[0]+dx,p[1]+dy,p[2]+dz) not in solid for dx,dy,dz in [(1,0,0),(-1,0,0),(0,1,0),(0,-1,0),(0,0,1),(0,0,-1)])}

def export(name,r):
    visible=surface(r.cells)
    kinds=sorted(set(b[0] for b in visible.values()))
    atlas=Image.new("RGBA",(256,256))
    colors={}
    with zipfile.ZipFile(VANILLA) as van:
        for i,b in enumerate(kinds):
            ns,key=b.split(":")
            key=key.replace("_stairs","").replace("_slab","").replace("_wall","")
            if key=="stone_brick":key="stone_bricks"
            candidates=[f"assets/{ns}/textures/block/{key}.png",f"assets/{ns}/textures/block/{key}_side.png",f"assets/{ns}/textures/block/{key}_top.png"]
            im=None
            for path in candidates:
                local=ROOT/"src/generated/resources"/path
                if local.exists():im=Image.open(local).convert("RGBA");break
                if path in van.namelist():im=Image.open(io.BytesIO(van.read(path))).convert("RGBA");break
            if im is None:
                tint=(118,129,112,255)
                if "ice" in key:tint=(138,198,226,255)
                elif "water" in key:tint=(49,115,155,180)
                elif "lava" in key:tint=(238,108,32,255)
                elif "bone" in key:tint=(221,214,177,255)
                elif "leaves" in key:tint=(73,117,59,255)
                elif "chest" in key:tint=(147,99,49,255)
                im=Image.new("RGBA",(16,16),tint)
            im=im.crop((0,0,im.width,im.width)).resize((16,16),Image.Resampling.NEAREST)
            atlas.paste(im,((i%16)*16,(i//16)*16))
            colors[b]=i
    buf=io.BytesIO();atlas.save(buf,format="PNG")
    source="data:image/png;base64,"+base64.b64encode(buf.getvalue()).decode()
    texture_id=str(uuid.uuid5(uuid.NAMESPACE_URL,name+"/atlas"))
    elems=[];groups={}
    # Merge runs along X with identical state. Every block stays on the same world grid.
    consumed=set()
    for (x,y,z),(b,props,nbt) in sorted(visible.items(),key=lambda e:(e[0][1],e[0][2],e[0][0])):
        if (x,y,z) in consumed:continue
        end=x
        while not nbt and visible.get((end+1,y,z))==(b,props,nbt) and end-x<7:
            end+=1
        consumed.update((u,y,z) for u in range(x,end+1))
        tile=colors[b];u,v=(tile%16)*16,(tile//16)*16
        uid=str(uuid.uuid5(uuid.NAMESPACE_URL,f"{name}/{x}/{y}/{z}"))
        floor=y
        height=1
        if b.endswith("_slab"):
            height=.5
            if props and props.get("type")=="top":floor+=.5
        if b.endswith(("carpet",":snow")):height=.125
        elems.append({"name":b.split(":")[1],"type":"cube","uuid":uid,"from":[x,floor,z],"to":[end+1,floor+height,z+1],"origin":[x,y,z],"box_uv":False,
            "faces":{face:{"uv":[u,v,u+16,v+16],"texture":0} for face in ["north","south","east","west","up","down"]}})
        if b not in groups:groups[b]={"name":b.split(":")[1],"uuid":str(uuid.uuid5(uuid.NAMESPACE_URL,name+"/"+b)),"children":[]}
        groups[b]["children"].append(uid)
    obj={"meta":{"format_version":"4.10","model_format":"free","box_uv":False},"name":name,"model_identifier":name,"resolution":{"width":256,"height":256},"elements":elems,"outliner":list(groups.values()),
         "textures":[{"uuid":texture_id,"name":name+"_atlas","id":"0","width":256,"height":256,"uv_width":256,"uv_height":256,"source":source}]}
    DEST.mkdir(parents=True,exist_ok=True)
    (DEST/f"{name}.bbmodel").write_text(json.dumps(obj,separators=(",",":")),encoding="utf8")
    return len(elems)

def main():
    summary={};cards=[]
    for name in PROFILES:
        r=build(name);obj=_save_template(name,r.cells)
        count=export(name,r)
        summary[name]={"size":obj["size"],"blocks":len(r.cells),"preview_cubes":count,"chests":r.chests,"entrances":r.routes}
        cards.append((LABELS[name]," × ".join(map(str,obj["size"]))+" blocks",obj))
        print(name,obj["size"],count,"editable elements")
    (DEST/"manifest.json").write_text(json.dumps(summary,indent=2),encoding="utf8")
    for i in range(0,len(cards),6):
        write_preview_sheet(cards[i:i+6],str(DEST/f"ancient_structures_{i//6+1}.png"),"DINOWORLD · ANCIENT RUINS","Stone sanctuaries · weathered galleries · monumental terrain")
if __name__=="__main__":main()
