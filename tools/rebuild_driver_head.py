"""Compile reviewed CC0 MakeHuman graphical data into the driver's local, self-contained GLB.

No MakeHuman program code is used. Inputs and their provenance are pinned in
docs/DESMOU_HUMAN_ASSET.md. Run with --sources pointing at the downloaded source folder.
Only head/neck faces and short hair are included; helper geometry is discarded.
"""
import argparse
from collections import defaultdict
import hashlib
import json
from pathlib import Path
import struct

import numpy as np

INPUTS = {
    'base.obj': '8e761e6624b8f54536409135d1636da63b32486a90d4897f84e121d144f6fb4c',
    'caucasian-male-young.target': '70e228ba7164737dae664454394536fc5935fa48d333c1a97d77e2dc6eacc5f5',
    'universal-male-young-averagemuscle-averageweight.target': '4ba5396ddabda448ece15650a566fbebfbb10239256ccb201e8f883429e12249',
    'young_lightskinned_male_diffuse.png': '862a26e335e958b70534cb5f0d7c47ef30ab148a56c42b3e9da969cf76f12963',
    'short02_diffuse.png': '47fe33831a3929567c733356dd66243116e05df2ace1f884ddca0080b728229f',
    'short02.obj': '48f979114adfa712165a69cc55c45a70831af1fb3cba8e2a89120f0c87407b64',
    'short02.mhclo': '625736cdb73e6d094df6e5a2df18f371781f1d2cd37b0ae15795c5d7051c3ec2',
}
ORIGIN = np.array([0., 7.8277, .47])


def obj(text):
    points, uv, faces = [], [], []
    group = 'body'
    for line in text.splitlines():
        fields = line.split()
        if not fields:
            continue
        if fields[0] == 'v':
            points.append([float(v) for v in fields[1:4]])
        elif fields[0] == 'vt':
            uv.append([float(fields[1]), float(fields[2])])
        elif fields[0] == 'g':
            group = fields[1]
        elif fields[0] == 'f':
            corners = [tuple(int(v) - 1 for v in field.split('/')[:2]) for field in fields[1:]]
            faces.append((group, corners))
    return np.array(points), np.array(uv), faces


def subdivide(points, faces):
    """One Catmull–Clark step; keep the neck's open boundary and original UV seams."""
    edges = defaultdict(list)
    adjacent = defaultdict(list)
    for fi, corners in enumerate(faces):
        for i, (vertex, _) in enumerate(corners):
            adjacent[vertex].append(fi)
            edge = tuple(sorted((vertex, corners[(i + 1) % len(corners)][0])))
            edges[edge].append(fi)
    centres = [np.mean([points[i] for i, _ in f], axis=0) for f in faces]
    output = list(points.copy())
    incident = defaultdict(list)
    boundary = defaultdict(list)
    edge_ids = {}
    for (a, b), fids in edges.items():
        incident[a].append((points[a] + points[b]) / 2)
        incident[b].append((points[a] + points[b]) / 2)
        if len(fids) == 1:
            boundary[a].append(b);boundary[b].append(a)
            point = (points[a] + points[b]) / 2
        else:
            point = (points[a] + points[b] + sum(centres[f] for f in fids)) / (2 + len(fids))
        edge_ids[(a, b)] = len(output);output.append(point)
    for vertex, fids in adjacent.items():
        neighbours = boundary.get(vertex, [])
        if len(neighbours) == 2:
            output[vertex] = points[vertex] * .75 + (points[neighbours[0]] + points[neighbours[1]]) * .125
        elif not neighbours:
            n = len(fids)
            output[vertex] = (np.mean([centres[f] for f in fids], axis=0) + 2 * np.mean(incident[vertex], axis=0)
                              + (n - 3) * points[vertex]) / n
    result = []
    for corners, centre in zip(faces, centres):
        ci = len(output);output.append(centre)
        uvc = np.mean([uv for _, uv in corners], axis=0)
        for k, (vertex, uv) in enumerate(corners):
            next_v, next_uv = corners[(k + 1) % len(corners)]
            prev_v, prev_uv = corners[k - 1]
            result.append([(vertex, uv), (edge_ids[tuple(sorted((vertex, next_v)))], (uv + next_uv) / 2),
                           (ci, uvc), (edge_ids[tuple(sorted((prev_v, vertex)))], (prev_uv + uv) / 2)])
    return np.array(output), result


def buffers(points, faces):
    normals = np.zeros_like(points)
    for corners in faces:
        a = points[corners[0][0]]
        for i in range(1, len(corners) - 1):
            ids = [corners[k][0] for k in (0, i, i + 1)]
            n = np.cross(points[ids[1]] - a, points[ids[2]] - a)
            for vertex in ids:
                normals[vertex] += n
    lengths = np.linalg.norm(normals, axis=1)
    normals /= np.maximum(lengths, 1e-12)[:, None]
    remap, pos, norm, tex, indices = {}, [], [], [], []
    for corners in faces:
        polygon = []
        for vertex, uv in corners:
            key = (vertex, *np.round(uv, 8))
            if key not in remap:
                remap[key] = len(pos);pos.append((points[vertex] - ORIGIN) * .1)
                norm.append(normals[vertex]);tex.append([uv[0], 1 - uv[1]])
            polygon.append(remap[key])
        for i in range(1, len(polygon) - 1):
            indices.extend((polygon[0], polygon[i], polygon[i + 1]))
    return (np.array(pos, dtype='<f4'), np.array(norm, dtype='<f4'), np.array(tex, dtype='<f4'),
            np.array(indices, dtype='<u4'))


def build(sources, output):
    for name, digest in INPUTS.items():
        if hashlib.sha256((sources / name).read_bytes()).hexdigest() != digest:
            raise ValueError('Unreviewed source: ' + name)
    points, uvs, all_faces = obj((sources / 'base.obj').read_text())
    for name in ('caucasian-male-young.target', 'universal-male-young-averagemuscle-averageweight.target'):
        for line in (sources / name).read_text().splitlines():
            fields = line.split()
            if len(fields) == 4 and fields[0].isdigit():
                points[int(fields[0])] += np.array([float(v) for v in fields[1:]])
    faces = [[(i, uvs[t]) for i, t in face] for group, face in all_faces
             if group == 'body' and min(points[i, 1] for i, _ in face) > 6.65]
    head_points, head_faces = subdivide(points, faces)
    # Extend the anatomical neck into the jacket collar. The original crop is
    # an irregular mesh boundary; an open jagged edge would show above clothing.
    counts = defaultdict(int)
    oriented = {}
    for face in head_faces:
        for i, corner in enumerate(face):
            following = face[(i + 1) % len(face)]
            edge = tuple(sorted((corner[0], following[0])))
            counts[edge] += 1;oriented[edge] = (corner, following)
    neck = [oriented[e] for e, count in counts.items() if count == 1
            and max(head_points[i, 1] for i in e) < 7.3]
    ring = {a[0] for edge in neck for a in edge}
    for i, point in enumerate(head_points):
        if point[1] >= 7.3:
            continue
        t = min(1., max(0., (7.3 - point[1]) / .65));t = t * t * (3 - 2 * t)
        angle = np.arctan2(point[2] - .64, point[0])
        point[0] = point[0] * (1 - t) + .605 * np.cos(angle) * t
        point[2] = point[2] * (1 - t) + (.64 + .535 * np.sin(angle)) * t
        point[1] -= .50 * t
        if i in ring:
            point[:] = [.605 * np.cos(angle), 6.15, .64 + .535 * np.sin(angle)]
    head = buffers(head_points, head_faces)
    hair_points, hair_uv, hair_faces = obj((sources / 'short02.obj').read_text())
    scales = np.ones(3);rows = []
    for line in (sources / 'short02.mhclo').read_text().splitlines():
        fields = line.split()
        if not fields:
            continue
        if fields[0] in ('x_scale', 'y_scale', 'z_scale'):
            axis = 'xyz'.index(fields[0][0]);a, b = map(int, fields[1:3])
            scales[axis] = abs(points[a, axis] - points[b, axis]) / float(fields[3])
        elif len(fields) == 9 and fields[0].isdigit():
            ids = list(map(int, fields[:3]));weights = np.array([float(x) for x in fields[3:6]])
            offset = np.array([float(x) for x in fields[6:9]])
            rows.append(np.sum(points[ids] * weights[:, None], axis=0) + offset * scales)
    if len(rows) != len(hair_points):
        raise ValueError('Hair mapping does not cover every vertex')
    hair = buffers(np.array(rows), [[(i, hair_uv[t]) for i, t in f] for _, f in hair_faces])
    binary = bytearray()
    gltf = {'asset': {'version': '2.0', 'generator': 'DesMou CC0 head compiler',
                      'copyright': 'CC0-1.0; MakeHuman community graphical assets. See DESMOU_HUMAN_ASSET.md'},
            'scene': 0, 'scenes': [{'nodes': [0, 1]}], 'nodes': [{'name': 'anatomical-head', 'mesh': 0}, {'name': 'short-hair', 'mesh': 1}],
            'meshes': [], 'accessors': [], 'bufferViews': [], 'buffers': [], 'images': [], 'textures': [],
            'samplers': [{'magFilter': 9729, 'minFilter': 9987, 'wrapS': 33071, 'wrapT': 33071}],
            'materials': [{'name': 'CC0 anatomical skin', 'pbrMetallicRoughness': {'baseColorTexture': {'index': 0}, 'metallicFactor': 0, 'roughnessFactor': .66}},
                          {'name': 'CC0 hair', 'pbrMetallicRoughness': {'baseColorTexture': {'index': 1}, 'baseColorFactor': [.32, .25, .20, 1], 'metallicFactor': 0, 'roughnessFactor': .92},
                           'alphaMode': 'MASK', 'alphaCutoff': .38, 'doubleSided': True}]}

    def view(data, target=None):
        binary.extend(b'\x00' * (-len(binary) % 4))
        entry = {'buffer': 0, 'byteOffset': len(binary), 'byteLength': len(data)}
        if target:
            entry['target'] = target
        binary.extend(data);gltf['bufferViews'].append(entry)
        return len(gltf['bufferViews']) - 1

    def accessor(array, kind, component, target, bounds=False):
        entry = {'bufferView': view(array.tobytes(), target), 'componentType': component, 'count': len(array), 'type': kind}
        if bounds:
            entry.update(min=array.min(0).tolist(), max=array.max(0).tolist())
        gltf['accessors'].append(entry)
        return len(gltf['accessors']) - 1

    for material, (p, n, uv, idx) in enumerate((head, hair)):
        attrs = {key: accessor(arr, kind, 5126, 34962, key == 'POSITION')
                 for key, arr, kind in [('POSITION', p, 'VEC3'), ('NORMAL', n, 'VEC3'), ('TEXCOORD_0', uv, 'VEC2')]}
        gltf['meshes'].append({'primitives': [{'attributes': attrs, 'indices': accessor(idx, 'SCALAR', 5125, 34963), 'material': material}]})
    for name in ('young_lightskinned_male_diffuse.png', 'short02_diffuse.png'):
        gltf['images'].append({'bufferView': view((sources / name).read_bytes()), 'mimeType': 'image/png'})
        gltf['textures'].append({'sampler': 0, 'source': len(gltf['images']) - 1})
    eyes = []
    for side in ('l', 'r'):
        indices = {i for group, face in all_faces if group == 'joint-' + side + '-eye' for i, _ in face}
        eyes.append(((points[sorted(indices)].mean(0) - ORIGIN) * .1).tolist())
    gltf['scenes'][0]['extras'] = {'eyes': eyes, 'source': 'MakeHuman CC0', 'head_parts': 2}
    binary.extend(b'\x00' * (-len(binary) % 4));gltf['buffers'] = [{'byteLength': len(binary)}]
    text = json.dumps(gltf, separators=(',', ':'), ensure_ascii=True).encode();text += b' ' * (-len(text) % 4)
    data = struct.pack('<III', 0x46546C67, 2, 28 + len(text) + len(binary)) + struct.pack('<I4s', len(text), b'JSON') + text
    data += struct.pack('<I4s', len(binary), b'BIN\x00') + binary
    output.parent.mkdir(parents=True, exist_ok=True);output.write_bytes(data)
    return {'size': len(data), 'sha256': hashlib.sha256(data).hexdigest(),
            'head_vertices': len(head[0]), 'head_triangles': len(head[3]) // 3,
            'hair_vertices': len(hair[0]), 'hair_triangles': len(hair[3]) // 3, 'eyes': eyes}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--sources', type=Path, required=True)
    parser.add_argument('--output', type=Path, default=Path('web/ocean-drive/assets/human-head.glb'))
    args = parser.parse_args()
    print(json.dumps(build(args.sources, args.output), indent=2))


if __name__ == '__main__':
    main()
