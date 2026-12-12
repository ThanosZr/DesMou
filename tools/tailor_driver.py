"""Compile MakeHuman CC0 garment topology and weights into the D463 head container."""
import argparse
import hashlib
import json
import struct
from pathlib import Path

import numpy as np
from tools.rebuild_driver_head import INPUTS, obj, subdivide

WEIGHTS = '0f3641d651ae3d00ad6b4ccee43142edb109d3bd909d27d9e4139ef1beed8625'
HEAD = '571903886c1d786b994e884fc590d36e40429110411c19c2ea33e374f4ced3ce'


def checked(file, digest):
    data = file.read_bytes()
    if hashlib.sha256(data).hexdigest() != digest:
        raise ValueError('Unknown input: ' + file.name)
    return data


def inputs(root):
    vertices, uv, faces = obj(checked(root/'base.obj', INPUTS['base.obj']).decode())
    for name in INPUTS:
        if name.endswith('.target'):
            for line in checked(root/name, INPUTS[name]).decode().splitlines():
                f = line.split()
                if len(f) == 4 and f[0].isdigit():
                    vertices[int(f[0])] += np.array(f[1:], float)
    rig = json.loads(checked(root/'default_weights.mhw', WEIGHTS))
    assert rig['license'] == 'CC0'
    return vertices, uv, faces, rig['weights']


def unit(v):
    return v / np.linalg.norm(v)


def align(a, b):
    a, b = unit(a), unit(b)
    x, y, z = np.cross(a, b)
    k = np.array([[0, -z, y], [z, 0, -x], [-y, x, 0]])
    return np.eye(3) + k + k @ k / (1 + a @ b)


def joints(v, faces):
    return {name[6:]: v[sorted({i for g, corners in faces if g == name for i, t in corners})].mean(0)
            for name in {g for g, f in faces if g.startswith('joint-l-') or g.startswith('joint-r-')}}


def sew(v, uv, faces, weights):
    # Centre the chest and tailor to the cockpit rig. The source pose has bent arms.
    # Rotate each segment into the same bind frame before interpolating adjacent panels.
    joint = joints(v, faces)
    mapped = np.zeros((len(v), 19))
    for name, pairs in weights.items():
        key = name.split('.')[0]
        offset = 12 if name.endswith('.L') else 5
        bone = {'spine01':2,'spine02':2,'spine03':1,'spine04':1,'spine05':0,
                'breast':2,'clavicle':offset,'shoulder01':offset,'neck01':2,'neck02':2}.get(key, 0)
        for group, index in [('upperarm',1),('lowerarm',2),('wrist',2),('upperleg',4),
                             ('lowerleg',5),('foot',6),('toe',6)]:
            if key.startswith(group):
                bone = offset + index
        for i, weight in pairs:
            mapped[i, bone] += weight
    mapped /= np.maximum(mapped.sum(1,keepdims=True), 1e-8)
    pos = v * [.099,.078,.099] + [0,.863,-.007]
    for side, prefix, base in [(1,'l-',12),(-1,'r-',5)]:
        for j, (first, last, origin, length) in enumerate([
                ('shoulder','elbow',[side*.182,1.317,.027],.315),
                ('elbow','hand',[side*.182,1.002,.027],.285),
                ('upper-leg','knee',[side*.086,.947,0],.43),
                ('knee','ankle',[side*.086,.517,0],.42)]):
            a = joint[prefix+first]
            d = joint[prefix+last]-a
            axis = unit(d)
            local = (v-a) @ align(axis, np.array([0.,-1.,0.])).T
            local *= [.103 if j<2 else .092,length/np.linalg.norm(d),.090 if j>=2 else .102]
            local += origin
            idx = base+[1,2,4,5][j]
            factor = mapped[:,idx:idx+1]
            if j in (1,3):
                factor = factor+mapped[:,idx+1:idx+2]
            pos += (local-(v*[.099,.078,.099]+[0,.863,-.007]))*factor
    # Subdivide positions and joint weights together to retain the common shoulder loop.
    garment = [[(i,uv[t]) for i,t in f] for g,f in faces if g=='helper-tights'
               and min(v[i,1] for i,t in f)>-7.40 and max(v[i,1] for i,t in f)<6.99]
    data, quads = subdivide(np.column_stack([pos,mapped]),garment)
    used = sorted({i for f in quads for i,u in f})
    p = data[used,:3]
    blend = data[used,3:]
    lookup = {i:j for j,i in enumerate(used)}
    cells = np.array([[lookup[i] for i,u in q] for q in quads])
    arm = blend[:,[6,7,13,14]].sum(1)
    leg = blend[:,[9,10,16,17]].sum(1)
    # Ease, gravity folds, elbow and knee creases, asymmetric seam tension.
    x,y,z = p.T.copy()
    side = np.sign(x)
    a = np.arctan2(z-.027,abs(x)-.182)
    t = 1.317-y
    folds = .0028*np.sin(88*t+2*np.sin(2*a)+.7*side)*np.exp(-((t-.323)/.052)**2)
    folds += .0017*np.sin(124*t+np.cos(a*3))*np.exp(-((t-.52)/.047)**2)
    r = np.hypot(abs(x)-.182,z-.027)
    dr = np.clip(.042+.024*np.clip(1-t/.57,0,1)-r,-.005,.014)+.005+folds
    ease = np.clip((arm-.18)/.78,0,1)
    p[:,0] += ease*(side*dr*np.cos(a)+.008*side)
    p[:,2] += ease*dr*np.sin(a)
    for i in range(len(p)):
        if arm[i]>.7 and y[i]<.767:
            p[i,1]=max(.745,y[i])
    waist = np.clip((1-arm)*(1-leg),0,1)*np.exp(-((y-1.10)/.21)**4)
    phi = np.arctan2(z-.015,x)
    tuck = .009+.0027*np.sin(68*y+3*np.cos(phi*3)+5*x)*np.exp(-((y-1.09)/.085)**2)+.0017*np.cos(phi*11+19*y)
    p[:,0] += waist*np.cos(phi)*tuck
    p[:,2] += waist*np.sin(phi)*tuck
    p[:,2] -= .015*waist*np.clip((z-.06)/.09,0,1)
    p[:,2] += .0021*leg*np.sin(93*y+25*x)*np.exp(-((y-.51)/.12)**2)
    p[:,1] = np.where((leg>.8)&(y<.136),.112+(y-.10)*.22,p[:,1])
    # Ease the trousers over the calf and make the collar edge level.
    a = np.arctan2(z,abs(x)-.086)
    ease = np.clip((.46-y)*4,0,1)*leg
    p[:,0] += ease*side*np.cos(a)*.009
    p[:,2] += ease*np.sin(a)*.013
    p[:,1] = np.where(y>1.36,1.36+(y-1.36)*.38,p[:,1])
    indices = np.argsort(-blend,axis=1,kind='stable')[:,:4]
    w = np.take_along_axis(blend,indices,axis=1)
    assert w.sum(1).min()>.001
    w /= w.sum(1,keepdims=True)
    mask = (y[cells].mean(1)>1.012)|(arm[cells].mean(1)>.38)
    return p,indices,w,cells,mask


def hand_asset(v, uv, faces, weights):
    """One continuous surface from forearm to fingertips. Mirror it at bind time."""
    joint = joints(v, faces)
    origin = joint['l-hand']
    chain = np.array([[joint[f'l-finger-{i}-{k}'] for k in range(1, 5)] for i in range(1, 6)])
    forward = unit(chain[1:, 0].mean(0)-origin)
    outside = unit(np.cross(chain[1, 0]-chain[4, 0],forward))
    frame = np.array([outside,np.cross(forward,outside),forward]).T
    rotation = align(np.array([0.,0.,1.]),unit(np.array([.01,.006,.10])))
    matrix = frame @ rotation.T * .087
    points = (v-origin) @ matrix
    bind = (chain-origin) @ matrix
    # Keep the cut under the knitted cuff, clear of the palm crease.
    def keep(i):
        x,y,z = points[i]
        return -.037<z<.22 and abs(x)<.10 and abs(y)<.10
    quads = [[(i,uv[t]) for i,t in q] for group,q in faces
             if group=='body' and all(keep(i) for i,t in q)]
    mapped = np.zeros((len(v),16))
    for name,pairs in weights.items():
        bone = 0
        if name.startswith('finger') and name.endswith('.L'):
            digit, segment = map(int,name[6:-2].split('-'))
            bone = (digit-1)*3+segment
        for i, weight in pairs:
            mapped[i,bone] += weight
    mapped /= np.maximum(mapped.sum(1,keepdims=True),1e-8)
    data, surface = subdivide(np.column_stack([points,mapped]),quads)
    used = sorted({i for q in surface for i,t in q})
    p = data[used,:3]
    blend = data[used,3:]
    lookup = {i:j for j,i in enumerate(used)}
    cells = np.array([[lookup[i] for i,t in q] for q in surface])
    ids = np.argsort(-blend,axis=1,kind='stable')[:,:4]
    w = np.take_along_axis(blend,ids,axis=1)
    assert w.sum(1).min()>.001
    w /= w.sum(1,keepdims=True)
    # Split UV seam vertices after subdivision, keeping identical bone weights at each copy.
    used_index = lookup
    lookup, base, tex, seam_cells = {}, [], [], []
    for q in surface:
        face = []
        for i, t in q:
            key = (i,*np.round(t,8))
            if key not in lookup:
                lookup[key] = len(base)
                base.append(used_index[i])
                tex.append([t[0],1-t[1]])
            face.append(lookup[key])
        seam_cells.append(face)
    return p[base],ids[base],w[base],np.array(seam_cells),bind,np.array(tex)



def pack(raw, hand, p, ids, w, cells, mask):
    size = struct.unpack_from('<I',raw,12)[0]
    doc = json.loads(raw[20:20+size])
    binary = bytearray(raw[28+size:])
    def accessor(data,kind,ctype):
        data = np.ascontiguousarray(data, dtype={5126:'<f4',5123:'<u2',5121:'u1'}[ctype])
        view = dict(buffer=0,byteOffset=len(binary),byteLength=data.nbytes)
        doc['bufferViews'].append(view)
        binary.extend(data.tobytes())
        binary.extend(bytes(-len(binary)%4))
        acc = dict(bufferView=len(doc['bufferViews'])-1,componentType=ctype,count=len(data),type=kind)
        if kind=='VEC3':
            acc.update(min=data.min(0).tolist(),max=data.max(0).tolist())
        doc['accessors'].append(acc)
        return len(doc['accessors'])-1
    attrs = dict(POSITION=accessor(p,'VEC3',5126),_BONES=accessor(ids,'VEC4',5121),
                 _WEIGHTS4=accessor(w,'VEC4',5126))
    for name,subset in [('jacket',cells[mask]),('trousers',cells[~mask])]:
        idx = subset[:,[0,1,2,0,2,3]].reshape(-1)
        doc['scenes'][0]['nodes'].append(len(doc['nodes']))
        doc['nodes'].append(dict(name=name,mesh=len(doc['meshes'])))
        doc['meshes'].append(dict(primitives=[dict(attributes=attrs,indices=accessor(idx,'SCALAR',5123))]))
    p,ids,w,cells,bind,tex = hand
    attrs = dict(POSITION=accessor(p,'VEC3',5126),_BONES=accessor(ids,'VEC4',5121),
                 _WEIGHTS4=accessor(w,'VEC4',5126))
    attrs["TEXCOORD_0"]=accessor(tex,"VEC2",5126)
    idx = cells[:,[0,1,2,0,2,3]].reshape(-1)
    doc['scenes'][0]['nodes'].append(len(doc['nodes']))
    doc['nodes'].append(dict(name='hand-form',mesh=len(doc['meshes']),extras=dict(chains=bind.tolist())))
    doc['meshes'].append(dict(primitives=[dict(attributes=attrs,indices=accessor(idx,'SCALAR',5123))]))
    doc['buffers'][0]['byteLength']=len(binary)
    desc=json.dumps(doc,separators=(',',':')).encode()
    desc+=b' '*(-len(desc)%4)
    return (struct.pack('<4sIII4s',b'glTF',2,28+len(desc)+len(binary),len(desc),b'JSON')+desc+
            struct.pack('<I4s',len(binary),b'BIN\0')+binary)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--sources',type=Path,required=True)
    parser.add_argument('--head',type=Path,required=True)
    parser.add_argument('--output',type=Path,default=Path('web/ocean-drive/assets/human-head.glb'))
    args = parser.parse_args()
    model = inputs(args.sources)
    buf = pack(checked(args.head,HEAD),hand_asset(*model),*sew(*model))
    args.output.write_bytes(buf)
    print(len(buf),hashlib.sha256(buf).hexdigest())
