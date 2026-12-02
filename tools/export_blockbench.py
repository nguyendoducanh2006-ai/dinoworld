"""Export the stage-one Blockbench mesh projects and their embedded atlases.

Usage: python tools/export_blockbench.py
The GeckoLib skeleton and its indexed polygon surfaces share a Bedrock geo file.
"""
import base64
import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / 'src/main/resources/assets/dinoworld'


def rotate(vertex, angles):
    x, y, z = vertex
    for axis, angle in enumerate(map(math.radians, angles)):
        c, s = math.cos(angle), math.sin(angle)
        if axis == 0:
            y, z = c*y-s*z, s*y+c*z
        elif axis == 1:
            x, z = c*x+s*z, -s*x+c*z
        else:
            x, y = c*x-s*y, s*x+c*y
    return x, y, z


def append_element(mesh, element, resolution):
    indices = {}
    for key, point in element['vertices'].items():
        transformed = rotate(point, element.get('rotation', [0, 0, 0]))
        position = [round(v+p, 5) for v, p in zip(transformed, element['origin'])]
        indices[key] = len(mesh['positions'])
        mesh['positions'].append(position)
    # Store the UV per face corner so seams survive without duplicating positions.
    for face in element['faces'].values():
        corners = []
        for key in face['vertices']:
            uv = [round(a/b, 7) for a, b in zip(face['uv'][key], resolution)]
            corners.append([indices[key], *uv])
        if len(corners) not in (3, 4):
            raise ValueError(f"Triangulate or quadrangulate {element['name']} before export")
        mesh['faces'].append(corners)


def export(species, appearance):
    project = json.loads((ROOT/'models'/(species + '.bbmodel')).read_text(encoding='utf-8'))
    groups = {g['uuid']: g for g in project['groups']}
    elements = {e['uuid']: e for e in project['elements']}
    resolution = [project['resolution'][k] for k in ['width', 'height']]
    bones = []

    def visit(node, parent=None):
        group = groups[node['uuid']]
        bone = {'name':group['name'], 'pivot':group['origin']}
        if parent:
            bone['parent'] = parent
        if any(group.get('rotation', [])):
            bone['rotation'] = group['rotation']
        bones.append(bone)
        geometry = {'positions':[], 'faces':[]}
        for child in node['children']:
            if isinstance(child, dict):
                visit(child, group['name'])
            else:
                element = elements[child]
                if element.get('export', True):
                    append_element(geometry, element, resolution)
        if geometry['faces']:
            bone['dinoworld_mesh'] = geometry

    for node in project['outliner']:
        visit(node)
    description = {'identifier':'geometry.dinoworld.'+species, 'texture_width':resolution[0],
                   'texture_height':resolution[1], 'visible_bounds_width':12, 'visible_bounds_height':6,
                   'visible_bounds_offset':[0,2,0]}
    geo = {'format_version':'1.12.0','minecraft:geometry':[{'description':description,'bones':bones}]}
    out = ASSETS/'geo'/(appearance['geometry']+'.geo.json')
    out.write_text(json.dumps(geo,separators=(',',':'))+'\n',encoding='utf-8')
    texture, = project['textures']
    prefix, encoded = texture['source'].split(',',1)
    if prefix != 'data:image/png;base64':
        raise ValueError('Embed one PNG atlas per project before export')
    (ASSETS/'textures/entity'/(species+'.png')).write_bytes(base64.b64decode(encoded, validate=True))


if __name__ == '__main__':
    for species, appearance in json.loads((ROOT/'catalog/implemented.json').read_text()).items():
        export(species, appearance)
