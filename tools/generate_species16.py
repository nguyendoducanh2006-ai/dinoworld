"""Generate and validate the in-game skin set from the original exports."""
import json
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from PIL import Image
import numpy as np
from group8_preview import build, root, species

dest=root/'models16'

def verify(s):
    source=json.loads((root/s['sources']['geometry']).read_bytes())
    result=json.loads((dest/s['assets']['geometry']).read_bytes())
    g=result['minecraft:geometry'][0]
    base=source['minecraft:geometry'][0]
    size=g['description']['texture_width']
    assert size==g['description']['texture_height']
    used=np.zeros((size,size),bool)
    for b in g['bones']:
        for cube in b.get('cubes',[]):
            faces=cube.pop('uv')
            assert set(faces)=={'up','down','north','south','west','east'}
            for f in faces.values():
                x,y=f['uv']
                w,h=f['uv_size']
                if h<0:y+=h;h=-h
                assert 0<x<x+w<size and 0<y<y+h<size
                assert not used[y:y+h,x:x+w].any()
                used[y:y+h,x:x+w]=True
    for b in base['bones']:
        for cube in b.get('cubes',[]):cube.pop('uv')
    for d in (base,g):
        for key in ('texture_width','texture_height','identifier'):d['description'].pop(key)
    assert source==result,s['id']
    for name in s['assets']['textures'].values():
        with Image.open(dest/name) as im:
            assert im.size==(size,size) and im.mode=='RGBA'
            im.verify()

def generate(s):
    build(s,dest)
    verify(s)

if __name__=='__main__':
    assert len(species)==127
    with ProcessPoolExecutor(max_workers=5) as pool:
        list(pool.map(generate,species))
    print('Verified all 127 species')
