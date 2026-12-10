"""Deterministic ancient masonry, built in Minecraft blocks at world scale."""
import math
import random

AIR = "minecraft:air"
PROFILES = {
    "abandoned_research_station": (64, 56, "cloister", "warm"),
    "fossil_excavation_ruins": (64, 64, "excavation", "warm"),
    "prehistoric_volcano": (80, 80, "volcano", "volcanic"),
    "meteor_impact_crater": (72, 72, "crater", "volcanic"),
    "frozen_mammoth_cavern": (68, 64, "cavern", "ice"),
    "sunken_marine_lab": (64, 64, "marine", "marine"),
    "ancient_amber_ziggurat": (72, 72, "ziggurat", "warm"),
    "ruined_aviary_biodome": (64, 64, "aviary", "warm"),
    "jurassic_gate_outpost": (72, 48, "gate", "warm"),
    "mesozoic_dna_vault": (56, 56, "vault", "warm"),
    "glacial_dna_outpost": (56, 56, "vault", "ice"),
    "prehistoric_sanctuary_island": (80, 80, "island", "warm"),
    "prehistoric_lost_valley": (80, 80, "valley", "warm"),
    "glacial_sanctuary_island": (80, 80, "island", "ice"),
    "tyrant_ancient_arena": (65, 65, "arena", "volcanic"),
    "mammoth_ancient_arena": (65, 65, "arena", "ice"),
    "mesozoic_arrival_shrine": (25, 25, "arrival", "warm"),
    "glacial_arrival_shrine": (25, 25, "arrival", "ice"),
}

class Ruin:
    def __init__(self, name):
        self.name = name
        self.width, self.depth, self.layout, self.climate = PROFILES[name]
        self.cells = {}
        self.rng = random.Random("ancient-v2:" + name)
        self.routes = []
        self.chests = []

    def put(self, x, y, z, block, props=None, nbt=None):
        if 0 <= x < self.width and 0 <= z < self.depth and 0 <= y < 64:
            if ":" not in block:
                block = "minecraft:" + block
            self.cells[x,y,z] = (block, props, nbt)

    def stone(self, x, y, z):
        # Coherent moss pockets and age bands avoid a confetti surface.
        noise = math.sin(x*.31+z*.27) + math.cos(z*.43-y*.23)
        if self.climate == "volcanic":
            return "cracked_polished_blackstone_bricks" if (x+2*y+z)%7<2 else "polished_blackstone_bricks"
        if self.climate == "marine" and noise < 0:
            return "prismarine_bricks" if (x+y+z)%4 else "prismarine"
        if self.climate == "ice":
            return "cracked_stone_bricks" if (x+y+z)%5<2 else "stone_bricks"
        if noise > .6:
            return "mossy_stone_bricks" if (x+y+z)%3 else "mossy_cobblestone"
        return "cracked_stone_bricks" if (x+2*y+z)%7<2 else "stone_bricks"

    def box(self, x0,y0,z0,x1,y1,z1, block=None, props=None):
        for x in range(x0,x1+1):
            for y in range(y0,y1+1):
                for z in range(z0,z1+1):
                    self.put(x,y,z,block or self.stone(x,y,z),props)

    def clear(self,x0,y0,z0,x1,y1,z1):
        self.box(x0,y0,z0,x1,y1,z1,AIR)

    def floor(self,x0,z0,x1,z1,y=2):
        self.box(x0,0,z0,x1,y,z1)
        self.clear(x0,y+1,z0,x1,y+19,z1)
        for x in range(x0,x1+1):
            for z in range(z0,z1+1):
                if x%8==0 or z%8==0:
                    self.put(x,y,z,"chiseled_stone_bricks")

    def column(self,x,y,z,height,broken=False):
        # Foundations prevent columns floating on sloped terrain.
        for px in range(x-1,x+2):
            for pz in range(z-1,z+2):
                if self.cells.get((px,y-1,pz),(AIR,))[0]==AIR:
                    self.box(px,0,pz,px,y-1,pz)
        self.box(x-1,y,z-1,x+1,y,z+1,"chiseled_stone_bricks")
        h = max(3,height-5) if broken else height
        self.box(x,y+1,z,x,y+h,z)
        for k in (3,7):
            if k<h:
                self.box(x-1,y+k,z-1,x+1,y+k,z+1)
        if not broken:
            self.box(x-1,y+h,z-1,x+1,y+h,z+1,"chiseled_stone_bricks")
            self.box(x-2,y+h+1,z-2,x+2,y+h+1,z+2,"stone_brick_slab",{"type":"bottom","waterlogged":"false"})
        else:
            self.box(x+2,y,z+1,x+5,y+1,z+2,"mossy_cobblestone")

    def arch(self,x,y,z,width=9,height=10,axis="x"):
        def p(u,v,b,depth=1):
            for d in range(depth):
                self.put(x+u if axis=="x" else x+d,y+v,z+d if axis=="x" else z+u,b)
        for u in range(width):
            rise=min(u,width-1-u,3)
            for v in range(height):
                if u<2 or u>=width-2 or v>=height-1-rise:
                    p(u,v,self.stone(x+u,y+v,z),2)
        for u in range(-1,width+1):
            p(u,height,"chiseled_stone_bricks",3)
        for u in range(0,width,2):
            p(u,height+1,"stone_brick_wall")
        self.routes.append([x+width//2,y,z+1] if axis=="x" else [x+1,y,z+width//2])

    def hall(self,x,z,w,d,y=3,height=11):
        self.floor(x,z,x+w-1,z+d-1,y-1)
        for px in (x,x+w-1):
            self.box(px,y,z,px,y+height,z+d-1)
        for pz in (z,z+d-1):
            self.box(x,y,pz,x+w-1,y+height,pz)
        for pz in (z,z+d-1):
            self.clear(x+w//2-2,y,pz,x+w//2+2,y+6,pz)
        for px in (x,x+w-1):
            for pz in range(z+4,z+d-3,6):
                self.clear(px,y+3,pz,px,y+6,pz+1)
        for layer in range(4):
            self.box(x+layer,y+height+layer,z-1,x+w-1-layer,y+height+layer,z+d)
        self.facade(x,z,w,d,y,height)
        # A deliberate collapsed roof bay reveals the interior.
        if self.climate!="marine":
            self.clear(x+2,y+height,z+d//2,x+6,y+height+4,z+d//2+4)
        self.arch(x+w//2-4,y,z-1,9,8)
        for px in (x+2,x+w-3):
            for pz in (z+2,z+d-3):
                self.column(px,y,pz,height-1)
        self.chest(x+3,y,z+3)
        self.put(x+w-4,y,z+d-4,"decorated_pot")
        self.put(x+w//2,y,z+d//2,"lectern",{"facing":"south","has_book":"false","powered":"false"})

    def facade(self,x,z,w,d,y,height):
        # Projecting buttresses, shadowed niches and carved horizontal bands.
        for px in (x-1,x+w):
            for pz in range(z+1,z+d-1,5):
                self.box(px,y,pz,px,y+height-1,pz)
                self.put(px,y+height,pz,"chiseled_stone_bricks")
                self.put(px,y+height+1,pz,"stone_brick_wall")
        for pz in (z-1,z+d):
            for px in range(x+1,x+w-1,4):
                if abs(px-(x+w//2))<4:continue
                self.box(px,y,pz,px,y+height-1,pz)
                self.put(px,y+height-1,pz,"chiseled_stone_bricks")
                self.put(px,y+height+1,pz,"stone_brick_wall")
        for level in (2,height-2):
            for px in range(x,x+w):
                for pz in (z,z+d-1):
                    if abs(px-(x+w//2))>=3:
                        self.put(px,y+level,pz,"chiseled_stone_bricks")
            for pz in range(z+1,z+d-1):
                for px in (x,x+w-1):
                    self.put(px,y+level,pz,"chiseled_stone_bricks")
        # Roof ridge repeated with small stone crest ornaments.
        if w>=15:
            for pz in range(z+3,z+d-2,5):
                self.box(x+w//2-1,y+height+4,pz-1,x+w//2+1,y+height+4,pz+1)
                self.put(x+w//2,y+height+5,pz,"chiseled_stone_bricks")
                self.put(x+w//2,y+height+6,pz,"stone_brick_wall")

    def chest(self,x,y,z):
        if self.name.endswith("_arena"):
            return
        self.put(x,y,z,"chest",{"facing":"south","type":"single","waterlogged":"false"},
                 {"id":"minecraft:chest","LootTable":"dinoworld:chests/"+self.name})
        self.put(x,y+1,z,AIR)
        self.chests.append([x,y,z])

    def tree(self,x,y,z,height=16):
        cold=self.climate=="ice"
        log="dinoworld:wollemia_log" if cold else "dinoworld:metasequoia_log"
        leaves="dinoworld:wollemia_leaves" if cold else "dinoworld:metasequoia_leaves"
        for px in (x,x+1):
            for pz in (z,z+1):
                if self.cells.get((px,y-1,pz),(AIR,))[0]==AIR:
                    self.box(px,0,pz,px,y-1,pz,"mossy_cobblestone")
        self.box(x,y,z,x+1,y+height,z+1,log,{"axis":"y"})
        for dx,dz in ((1,0),(-1,0),(0,1),(0,-1)):
            for step in range(1,8):
                self.box(x+dx*step,y+max(0,4-step//2),z+dz*step,x+dx*step+1,y+max(0,4-step//2)+1,z+dz*step+1,log,{"axis":"x" if dx else "z"})
        for dy,r in ((height-4,6),(height-1,5),(height+2,3)):
            for dx in range(-r,r+1):
                for dz in range(-r,r+1):
                    if dx*dx+dz*dz<r*r:
                        self.put(x+dx,y+dy,z+dz,leaves,{"distance":"1","persistent":"true","waterlogged":"false"})

    def weather(self):
        # Grounded rubble and moss on exposed masonry, never inside doors.
        for (x,y,z),(b,p,n) in list(self.cells.items()):
            if n or y<3 or self.cells.get((x,y+1,z),(AIR,))[0]!=AIR:
                continue
            if b.endswith(("stone_bricks","cobblestone")) and self.rng.random()<.07:
                self.put(x,y+1,z,"snow" if self.climate=="ice" else "moss_carpet")
        # Attached vines descend along warm stone, never float in open air.
        if self.climate=="warm":
            for (x,y,z),(b,props,nbt) in list(self.cells.items()):
                if y<6 or not b.endswith("stone_bricks") or (x*13+z*7+y)%53:continue
                for dx,dz,face in ((0,1,"north"),(0,-1,"south"),(1,0,"west"),(-1,0,"east")):
                    if self.cells.get((x+dx,y,z+dz),(AIR,))[0]!=AIR:continue
                    for drop in range(4):
                        if self.cells.get((x+dx,y-drop,z+dz),(AIR,))[0]!=AIR:break
                        if self.cells.get((x,y-drop,z),(AIR,))[0]==AIR:break
                        self.put(x+dx,y-drop,z+dz,"vine",{face:"true"})
                    break
        for x,y,z in self.routes:
            self.clear(x-1,y,z,x+1,y+2,z)
        self.chests=[list(p) for p,b in self.cells.items() if b[0]=="minecraft:chest"]
        for x,y,z in self.chests:
            self.clear(x,y+1,z,x,y+2,z)

def courtyard(r):
    w,d=r.width,r.depth
    r.floor(2,2,w-3,d-3)
    # Processional entry, long colonnades, secondary chambers and sanctuary.
    r.arch(w//2-6,3,d-7,13,14)
    for x in (7,w-8):
        for z in range(10,d-9,8):
            r.column(x,3,z,10,broken=(z//8+x)%4==0)
        r.box(x-1,14,7,x+1,14,d-10)
    r.hall(w//2-10,7,21,19,height=13)
    for x in (13,w-20):
        r.hall(x,d-24,8,11,height=7)
    for x in (w//2-5,w//2+5):
        r.box(x,2,30,x,2,d-12,"chiseled_stone_bricks")
    r.box(w//2-3,2,31,w//2+3,2,37,"water")
    r.box(w//2-4,1,30,w//2+4,1,38,"mossy_cobblestone")
    if r.climate!="ice":
        r.tree(10,3,12,16)
    else:
        r.tree(w-12,3,12,17)
    r.chest(w//2-7,3,12)
    if r.name=="abandoned_research_station":
        for i,m in enumerate(["dna_analyzer","archaeology_analyzer","egg_incubator","food_synthesizer"]):
            r.put(w//2-6+i*4,3,21,"dinoworld:"+m,{"facing":"south"})
    elif "vault" in r.name or "outpost" in r.name:
        r.put(w//2,3,21,"dinoworld:dna_analyzer" if r.climate!="ice" else "dinoworld:archaeology_analyzer",{"facing":"south"})

def ziggurat(r):
    w,d=r.width,r.depth
    r.floor(2,2,w-3,d-3)
    for tier in range(6):
        inset=6+tier*4
        r.box(inset,3+tier*3,inset,w-1-inset,5+tier*3,d-1-inset)
        r.box(inset,5+tier*3,inset,w-1-inset,5+tier*3,inset,"chiseled_stone_bricks")
    for step in range(19):
        z=d-6-step
        r.box(w//2-3,3,z,w//2+3,3+step,z)
        r.box(w//2-3,3+step,z,w//2+3,3+step,z,"stone_brick_stairs",{"facing":"north","half":"bottom","shape":"straight","waterlogged":"false"})
    r.hall(w//2-7,d//2-7,15,15,21,9)
    # The processional stair meets a continuous landing at the upper doorway.
    r.box(w//2-3,18,d//2+7,w//2+3,20,d-23)
    r.clear(w//2-3,21,d//2+8,w//2+3,27,d-23)
    # Accessible gallery through the lower tier and two side crypts.
    r.clear(w//2-2,3,5,w//2+2,8,d//2+7)
    r.clear(14,3,14,w-15,8,20)
    for x in (15,w-16):
        r.chest(x,3,17)
        r.column(x,3,24,10,True)
    r.put(w//2,23,d//2,"shroomlight")
    r.box(w//2-1,24,d//2-1,w//2+1,26,d//2+1,"honey_block")
    r.arch(w//2-5,3,4,11,10)
    r.tree(8,3,d-12,18)

def fossil(r):
    w,d=r.width,r.depth
    r.floor(2,2,w-3,d-3,y=7)
    # Terraced excavation with a broad ramp and an ancient retaining wall.
    for level in range(3):
        r.clear(9+level*4,2+level*2,9+level*4,w-10-level*4,10,d-10-level*4)
    for step in range(7):
        r.box(w//2-3,1+step,d-20+step,w//2+3,1+step,d-20+step,"stone_brick_stairs",{"facing":"south","half":"bottom","shape":"straight","waterlogged":"false"})
    for x in range(18,w-17):
        r.put(x,3,d//2,"bone_block",{"axis":"x"})
        if x%4==0:
            for sign in (-1,1):
                for k in range(1,7):
                    r.put(x,3+(k//3),d//2+sign*k,"bone_block",{"axis":"z"})
    r.box(15,3,d//2-2,18,6,d//2+2,"bone_block")
    r.clear(14,4,d//2,16,5,d//2+1)
    for x in range(15,w-15,4):
        r.put(x,2,d//2-9,"dinoworld:mesozoic_fossil_ore")
    r.hall(4,4,17,13,8,10)
    r.arch(w//2-5,8,d-8,11,12)
    for x in (6,w-7):
        for z in (24,38,50):
            r.column(x,8,z,9,True)
    r.chest(w-9,8,9)
    r.put(9,8,21,"campfire",{"lit":"true","signal_fire":"false","waterlogged":"false","facing":"north"})

def mountain(r):
    w,d=r.width,r.depth
    cx,cz=w//2,d//2
    volcano=r.layout=="volcano"
    # Elliptical, ridged landform with a low, walkable outer terrace.
    for x in range(w):
        for z in range(d):
            dx,dz=x-cx,z-cz
            dist=math.hypot(dx,dz)
            if dist>w/2-2:continue
            ripple=1.4*math.sin(x*.37)+1.1*math.cos(z*.27)
            h=max(1,int((w/2-2-dist)*.85+ripple)) if volcano else max(2,int(4+8*math.exp(-((dist-21)/6)**2)+ripple))
            if volcano and dist<8:h=23
            for y in range(h+1):
                b="dinoworld:volcanic_basalt" if volcano else "tuff"
                if y==h:b="blackstone" if volcano else "mossy_cobblestone"
                if volcano and y==h and (dist<7 or abs(dx-5*math.sin(z*.12))<1.6 and dz>0):b="lava"
                if not volcano and dist<5 and y==h:b="dinoworld:meteorite_rock"
                r.put(x,y,z,b)
    r.hall(8,d-22,21,15,7,10)
    # Walk down from the sanctuary terrace to the terrain edge.
    for step in range(7):
        z=d-8+step;level=6-step
        r.box(16,0,z,20,level,z)
        r.clear(16,level+1,z,20,12,z)
        r.box(16,level,z,20,level,z,"stone_brick_stairs",
              {"facing":"north","half":"bottom","shape":"straight","waterlogged":"false"})
    for x in (cx-15,cx+15):
        for z in (cz-16,cz+16):
            r.column(x,12,z,11,True)
    if volcano:
        r.box(cx-2,23,cz-2,cx+2,23,cz+2,"lava")
        r.put(17,7,d-17,"gilded_blackstone")
    else:
        r.box(cx-2,3,cz-2,cx+2,7,cz+2,"amethyst_block")
        r.put(cx,8,cz,"crying_obsidian")
        r.put(cx,2,cz,"ancient_debris")
    r.chest(12,7,d-17)

def cavern(r):
    w,d=r.width,r.depth
    r.floor(1,1,w-2,d-2)
    # Ribbed ice grotto surrounds a ruined funerary hall.
    for x in range(3,w-3):
        for z in range(3,d-3):
            radial=((x-w/2)/(w/2-4))**2+((z-d/2)/(d/2-4))**2
            roof=8+int(24*math.sqrt(max(0,1-radial)))
            if radial>1:continue
            if abs(x-w//2)<5 and z>d//2:continue
            for y in range(max(3,roof-2),roof+1):
                r.put(x,y,z,"dinoworld:ancient_glacier_ice" if (x+z)%5 else "packed_ice")
            if radial>.83:
                r.box(x,3,z,x,roof,z,"packed_ice")
    r.arch(w//2-8,3,d-10,17,17)
    for x in (14,w-15):
        for z in range(15,d-14,10):
            r.column(x,3,z,12)
    # Giant mammoth burial effigy with curved ivory tusks.
    r.box(w//2-5,4,d//2-7,w//2+5,11,d//2+6,"brown_wool")
    for x in (w//2-4,w//2+4):
        for z in (d//2-5,d//2+4):
            r.box(x,3,z,x+1,6,z+1,"bone_block")
    r.box(w//2-3,7,d//2+6,w//2+3,13,d//2+10,"brown_wool")
    for sign in (-1,1):
        for k in range(8):
            r.put(w//2+sign*(3+k//3),7+max(0,k-4),d//2+10+k,"bone_block",{"axis":"z"})
    r.box(8,3,12,11,5,15,"dinoworld:ice_age_fossil_ore")
    r.chest(w//2-10,3,d//2)
    r.chest(w//2+10,3,d//2)

def marine(r):
    w,d=r.width,r.depth
    r.floor(2,2,w-3,d-3)
    # Sealed stone basilica and dry airlock, with exterior drowned arcades.
    r.hall(16,13,33,33,3,14)
    r.box(17,3,14,47,20,44,"prismarine_bricks")
    r.clear(18,3,15,46,16,43)
    # Corbelled sanctuary roof: seven receding stone terraces, not a flat cuboid.
    r.clear(16,18,13,48,28,45)
    for tier in range(7):
        r.box(16+tier,18+tier,13+tier,48-tier,18+tier,45-tier,"prismarine_bricks")
        for x in range(17+tier,48-tier,5):
            r.put(x,19+tier,13+tier,"dark_prismarine")
            r.put(x,19+tier,45-tier,"dark_prismarine")
    r.box(29,25,26,35,26,32,"dark_prismarine")
    r.box(31,27,28,33,28,30,"sea_lantern")
    # Buttresses and inset glazed windows retain the dry inner chamber.
    for x in (15,49):
        for z in range(16,44,6):
            r.box(x,3,z,x,16,z+1,"dark_prismarine")
            r.box(x-1,3,z-1,x+1,4,z+2,"prismarine_bricks")
            r.put(x,17,z,"sea_lantern")
    for x in (17,47):
        for z in range(20,41,6):
            r.box(x,7,z,x,11,z+1,"cyan_stained_glass")
    r.box(17,6,14,47,6,14,"dark_prismarine")
    r.box(17,14,14,47,14,14,"dark_prismarine")
    for x in range(19,47,6):
        for z in (17,41):
            r.column(x,3,z,11)
    r.clear(30,3,44,34,7,58)
    r.box(28,3,45,28,9,59,"dark_prismarine")
    r.box(36,3,45,36,9,59,"dark_prismarine")
    r.box(28,9,45,36,9,59,"dark_prismarine")
    for z in (46,57):
        for x in range(29,36):
            r.box(x,3,z,x,8,z,"glass")
    r.put(32,3,57,"iron_door",{"half":"lower","facing":"north","hinge":"left","open":"false","powered":"false"})
    r.put(32,4,57,"iron_door",{"half":"upper","facing":"north","hinge":"left","open":"false","powered":"false"})
    r.put(32,3,56,"stone_pressure_plate",{"powered":"false"})
    r.put(32,3,58,"stone_pressure_plate",{"powered":"false"})
    r.put(32,3,46,"iron_door",{"half":"lower","facing":"north","hinge":"left","open":"false","powered":"false"})
    r.put(32,4,46,"iron_door",{"half":"upper","facing":"north","hinge":"left","open":"false","powered":"false"})
    for z in (45,47):r.put(32,3,z,"stone_pressure_plate",{"powered":"false"})
    for x in (9,54):
        for z in (12,24,36,48):
            r.column(x,3,z,12,True)
            r.put(x+2,3,z,"dinoworld:ancient_kelp")
    for x in (23,41):
        for z in (22,35):
            r.put(x,16,z,"sea_lantern")
    r.put(26,3,22,"dinoworld:dna_analyzer",{"facing":"south"})
    r.chest(24,3,20);r.chest(40,3,20)

def aviary(r):
    courtyard(r)
    w,d=r.width,r.depth
    r.tree(w//2,3,d//2+7,23)
    for x in range(16,w-15,8):
        for z in (32,39):
            r.column(x,3,z,9)
        r.arch(x,12,32,9,11,axis="z")
    for x in (w//2-8,w//2+8):
        r.column(x+1,3,28,6)
        r.box(x,10,26,x+2,10,30,"mossy_cobblestone")
        r.put(x+1,11,28,"hay_block")
    r.put(w//2-5,3,17,"dinoworld:egg_incubator",{"facing":"south"})

def gate(r):
    w,d=r.width,r.depth
    r.floor(2,2,w-3,d-3)
    for x in (8,w-25):
        r.hall(x,12,17,21,height=17)
        for tier in range(4):
            r.box(x-1+tier,24+tier,11+tier,x+17-tier,24+tier,33-tier)
    r.arch(w//2-8,3,24,17,18)
    r.arch(w//2-8,3,28,17,18)
    r.box(w//2-8,21,24,w//2+8,22,30,"chiseled_stone_bricks")
    for x in (5,w-6):
        for z in (8,d-9):r.column(x,3,z,12,True)
    r.put(16,3,17,"dinoworld:feeder",{"facing":"south"})
    r.box(15,2,22,18,2,24,"water")
    r.tree(w-10,3,d-10,16)

def island(r):
    w,d=r.width,r.depth
    ice=r.climate=="ice"
    # Broad terraces instead of a cuboid platform; landform fades into sea/valley.
    for x in range(w):
        for z in range(d):
            dist=math.hypot((x-w/2)*.95,z-d/2)
            if dist>w/2-1:continue
            h=max(1,min(10,int((w/2-dist)*.5)))
            for y in range(h+1):
                b="stone" if y<h-2 else "dirt"
                if y==h:b="snow_block" if ice else "grass_block"
                r.put(x,y,z,b)
    r.hall(26,24,25,21,11,13)
    r.arch(w//2-6,11,58,13,15)
    for x in (17,61):
        for z in (24,40,54):r.column(x,11,z,10,True)
    for x,z in ((14,20),(60,16),(17,62),(62,60)):
        r.tree(x,8,z,17)
    for step in range(10):
        r.box(w//2-3,step+1,d-4-step,w//2+3,step+1,d-4-step,"stone_brick_stairs",{"facing":"north","half":"bottom","shape":"straight","waterlogged":"false"})
    r.box(34,10,49,45,10,55,"water" if not ice else "blue_ice")
    if r.layout=="valley":
        for x in range(5,14):
            for z in range(8,d-8):
                h=int(19+5*math.sin(z*.16))
                r.box(x,1,z,x,h,z,"mossy_cobblestone")
        r.put(33,11,29,"campfire",{"lit":"true","signal_fire":"false","waterlogged":"false","facing":"north"})
    r.chest(29,11,28)

def arena(r):
    c=32
    for x in range(65):
        for z in range(65):
            dist=math.hypot(x-c,z-c)
            if dist>32:continue
            r.box(x,0,z,x,2,z)
            r.clear(x,3,z,x,30,z)
            if 23<dist<31 and abs(x-c)>4 and abs(z-c)>4:
                h=3+int((dist-23)/2)
                r.box(x,3,z,x,h,z)
            if dist<21 and (x%8==0 or z%8==0):
                r.put(x,2,z,"chiseled_stone_bricks")
    for a in range(0,360,30):
        x=c+round(28*math.cos(math.radians(a)));z=c+round(28*math.sin(math.radians(a)))
        r.column(x,3,z,16,broken=a in (60,210))
        if a not in (60,210):
            r.put(x,21,z,"soul_lantern" if r.climate=="ice" else "lantern",{"hanging":"false","waterlogged":"false"})
    r.arch(26,3,58,13,16)
    r.arch(26,3,5,13,16)
    for x in (11,53):
        r.arch(x,3,26,13,14,axis="z")
    r.put(c,2,c,"dinoworld:ancient_glacier_ice" if r.climate=="ice" else "dinoworld:volcanic_basalt")

def arrival(r):
    r.floor(1,1,23,23)
    for x in (4,20):
        for z in (6,18):
            r.column(x,3,z,9,broken=(x==4 and z==18))
    r.arch(8,3,2,9,11)
    r.arch(8,3,21,9,11)
    for z in range(5,21):
        for x in (7,17):
            r.put(x,2,z,"chiseled_stone_bricks")
    r.box(8,2,7,16,2,17,"chiseled_stone_bricks")
    for x,z in ((5,12),(20,12)):
        r.put(x,3,z,"chiseled_stone_bricks")
        r.put(x,4,z,"soul_lantern" if r.climate=="ice" else "lantern",
              {"hanging":"false","waterlogged":"false"})
    # The active portal is placed here by TimeTravel; keep its 4x5 volume empty.
    r.clear(10,3,9,16,9,16)

BUILDERS = {"cloister":courtyard,"vault":courtyard,"excavation":fossil,"volcano":mountain,"crater":mountain,
            "cavern":cavern,"marine":marine,"ziggurat":ziggurat,"aviary":aviary,"gate":gate,
            "island":island,"valley":island,"arena":arena,"arrival":arrival}

def build(name):
    r=Ruin(name)
    BUILDERS[r.layout](r)
    r.weather()
    return r
