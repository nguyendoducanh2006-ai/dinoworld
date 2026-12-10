"""Audit architecture for scale, loot access and unobstructed combat/arrival zones."""
from collections import deque
from pathlib import Path
from ancient_architecture import PROFILES, build, AIR

ROOT=Path(__file__).resolve().parents[1]
PASS={AIR,"minecraft:vine","minecraft:moss_carpet","minecraft:snow","minecraft:stone_pressure_plate",
      "dinoworld:ancient_trap_plate","minecraft:iron_door","minecraft:water","minecraft:lantern","minecraft:soul_lantern"}
def verify():
    assert {"mesozoic_arrival_shrine","glacial_arrival_shrine"}.issubset(PROFILES), "Both portal arrival shrines need authored templates"
    total=0
    for name in PROFILES:
        r=build(name)
        def block(p):return r.cells.get(p,(AIR,))[0]
        def walk(p):
            x,y,z=p
            return (0<=x<r.width and 0<=z<r.depth and 2<=y<60
                    and block(p) in PASS and block((x,y+1,z)) in PASS and block((x,y-1,z)) not in PASS)
        assert len(r.cells)<250000, (name,"placement budget")
        if r.layout=="arena":
            for x in range(18,47):
                for z in range(18,47):
                    assert block((x,2,z)) not in PASS, (name,"arena floor")
                    assert all(block((x,y,z))==AIR for y in range(3,12)),(name,"boss clearance")
        if r.layout=="arrival":
            assert walk((12,3,12)),(name,"safe arrival")
            assert all(block((14,y,z))==AIR for y in range(3,8) for z in range(11,15)),(name,"return portal clearance")
        starts=[]
        for (x,y,z) in r.cells:
            if x<=4 or x>=r.width-5 or z<=4 or z>=r.depth-5:
                for foot_y in (y,y+1):
                    if walk((x,foot_y,z)):starts.append((x,foot_y,z))
        seen=set(starts);q=deque(starts)
        while q:
            x,y,z=q.popleft()
            for dx,dz in ((1,0),(-1,0),(0,1),(0,-1)):
                for dy in (0,1,-1):
                    p=(x+dx,y+dy,z+dz)
                    if p not in seen and walk(p):
                        seen.add(p);q.append(p)
        for x,y,z in r.chests:
            assert block((x,y+1,z))==AIR,(name,"chest lid blocked",(x,y,z))
            assert any((x+dx,y+dy,z+dz) in seen for dx,dz in ((1,0),(-1,0),(0,1),(0,-1)) for dy in (0,-1,1)),(name,"unreachable chest",(x,y,z))
            data=r.cells[x,y,z][2]
            loot=ROOT/"src/generated/resources/data"/(data["LootTable"].replace(":","/loot_table/")+".json")
            assert loot.exists(),(name,"missing loot",str(loot))
            total+=1
        if r.layout=="marine":
            start=(32,8,28);water_seen={start};queue=deque([start])
            while queue:
                x,y,z=queue.popleft()
                for dx,dy,dz in ((1,0,0),(-1,0,0),(0,1,0),(0,-1,0),(0,0,1),(0,0,-1)):
                    p=(x+dx,y+dy,z+dz)
                    if p in water_seen or block(p) not in {AIR,"minecraft:stone_pressure_plate"}:continue
                    assert 16<=p[0]<=48 and 2<=p[1]<=28 and 13<=p[2]<=59,("Basilica flood path",p)
                    water_seen.add(p);queue.append(p)
        print(name, "OK", len(r.cells), "cells",len(r.chests),"accessible loot chests")
    print(f"PASS: {len(PROFILES)} structures; {total} chests; combat/portal clearance; dry basilica.")
if __name__=="__main__": verify()
