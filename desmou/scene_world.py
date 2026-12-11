"""The scene engine's worlds, read and checked by DesMou's backend (D439 (b), D442; docs/DESMOU_SCENE_BACKEND_DESIGN.md §4).

A world is data: a JSON file in ``web/scene/worlds/<id>.json`` (shipped with the program's pages, never served as a file).
The page receives it only through ``GET /scene-world/<id>``, after this module has checked it:

* the schema: a version, a closed set of kinds and keys (an unknown key is refused), the type and range of every field;
* the files: every model and texture a scene names must be in the pinned table of the installed release
  (``desmou.scene_assets.SCENE_FILES``), with the right kind of file; the answer carries each one's URL under
  ``/scene-assets/``, SHA-256 and size, and their total must stay within the owner's budget (150 MB, D438);
* a scene's quality profiles (plan §3: Low, Medium, High, Ultra) as data with their ranges; the globe has none (it is light,
  design §5);
* (D451, P3) a scene's colour grades (one per key of the timecycle: white balance, lift/gamma/gain, contrast, hue, saturation)
  and its final image (`post`: the tone mapping, the exposure's adaptation, the bloom, the lens, the TAA's feedback).

A world that breaks a rule is refused with the rule's name (a test failure, never a state the page sees). The answer is
the checked world with its defaults filled, the asset index and the profiles, and its SHA-256 (the route's ETag).
Nothing of the person is in a world or in the answer.
"""
import hashlib
import json
import re
from pathlib import Path

from desmou.scene_assets import SCENE_FILES

WORLD_VERSION = 1
BUDGET_BYTES = 150 * 1000 * 1000  # D438: «Έως 150 MB»
NAME = re.compile(r'^[a-z0-9][a-z0-9_-]{0,39}$')
COLOUR = re.compile(r'^#[0-9a-f]{6}$')
TIERS = ('low', 'medium', 'high', 'ultra')


class WorldError(ValueError):
    """A broken world: ``rule`` names what it broke and ``where`` the field."""
    def __init__(self, rule, where=''):
        super().__init__(rule + (' at ' + where if where else ''))
        self.rule, self.where = rule, where


def _keys(obj, where, required, optional=()):
    if type(obj) is not dict:
        raise WorldError('not-an-object', where)
    missing = [k for k in required if k not in obj]
    unknown = [k for k in obj if k not in required and k not in optional]
    if missing:
        raise WorldError('missing-key', where + '.' + missing[0])
    if unknown:
        raise WorldError('unknown-key', where + '.' + unknown[0])


def _num(value, lo, hi, where, integer=False):
    if type(value) is bool or not isinstance(value, (int, float)) or (integer and type(value) is not int) \
            or value != value or not lo <= value <= hi:
        raise WorldError('out-of-range', where)
    return value


def _name(value, where):
    if type(value) is not str or not NAME.match(value):
        raise WorldError('bad-name', where)
    return value


def _choice(value, options, where):
    # by value and type: in Python 0 == False and 1 == True == 1.0, which a world must not mix up
    if not any(type(value) is type(o) and value == o for o in options):
        raise WorldError('bad-choice', where)
    return value


def _list(value, lo, hi, where):
    if type(value) is not list or not lo <= len(value) <= hi:
        raise WorldError('bad-list', where)
    return value


def _vec3(value, where, limit=100000):
    _list(value, 3, 3, where)
    return [_num(v, -limit, limit, '%s[%d]' % (where, i)) for i, v in enumerate(value)]


def _file(value, suffixes, where):
    if type(value) is not str or value not in SCENE_FILES:
        raise WorldError('unknown-file', where)
    if not value.endswith(suffixes):
        raise WorldError('wrong-file-kind', where)
    return value


def _models(models):
    if type(models) is not dict or not 1 <= len(models) <= 64:
        raise WorldError('bad-list', 'models')
    out = {}
    for name, m in models.items():
        where = 'models.' + _name(name, 'models')
        _keys(m, where, ('lod',), ('distances', 'wind', 'texture'))
        lod = _list(m['lod'], 1, 4, where + '.lod')
        chain = []
        for i, level in enumerate(lod):
            if type(level) is str and level.startswith('impostor:'):
                if i != len(lod) - 1 or i == 0:
                    raise WorldError('impostor-not-last', '%s.lod[%d]' % (where, i))
                chain.append(level)
            else:
                chain.append(_file(level, ('.glb',), '%s.lod[%d]' % (where, i)))
        distances = m.get('distances', [])
        _list(distances, len(lod) - 1, len(lod) - 1, where + '.distances')
        for i, d in enumerate(distances):
            _num(d, 1, 5000, '%s.distances[%d]' % (where, i))
            if i and d <= distances[i - 1]:
                raise WorldError('not-increasing', '%s.distances[%d]' % (where, i))
        entry = {'lod': chain, 'distances': list(distances)}
        if 'wind' in m:
            _keys(m['wind'], where + '.wind', ('bend', 'flutter'))
            entry['wind'] = {'bend': _num(m['wind']['bend'], 0, 1, where + '.wind.bend'),
                             'flutter': _num(m['wind']['flutter'], 0, 4, where + '.wind.flutter')}
        if 'texture' in m:
            entry['texture'] = _file(m['texture'], ('.png', '.jpg'), where + '.texture')
        out[name] = entry
    return out


SIZES = ('1k', '2k', '4k')


def _textures(textures):
    if type(textures) is not dict or len(textures) > 64:
        raise WorldError('bad-list', 'textures')
    out = {}
    for name, t in textures.items():
        where = 'textures.' + _name(name, 'textures')
        _keys(t, where, ('file',), ('space', 'repeat', 'sizes'))
        out[name] = {'file': _file(t['file'], ('.jpg', '.png', '.hdr'), where + '.file'),
                     'space': _choice(t.get('space', 'srgb'), ('srgb', 'linear'), where + '.space'),
                     'repeat': _num(t.get('repeat', 1), 0.01, 1000, where + '.repeat')}
        # D449: larger pictures of the same texture, chosen by the tier's `textures` (plan §3); `file` is the smallest
        if 'sizes' in t:
            sizes = t['sizes']
            if type(sizes) is not dict or not 1 <= len(sizes) <= 3:
                raise WorldError('bad-list', where + '.sizes')
            out[name]['sizes'] = {}
            for size, f in sizes.items():
                _choice(size, SIZES, where + '.sizes')
                if f.endswith('.hdr'):
                    raise WorldError('wrong-file-kind', where + '.sizes.' + size)
                out[name]['sizes'][size] = _file(f, ('.jpg', '.png'), where + '.sizes.' + size)
    return out


def _timecycle(keys):
    _list(keys, 1, 8, 'timecycle')
    out = []
    for i, k in enumerate(keys):
        where = 'timecycle[%d]' % i
        _keys(k, where, ('hour', 'sky'), ('exposure', 'lut', 'fog', 'wind', 'lamps', 'hdri', 'hdriIntensity', 'hdriFrom', 'bloom'))
        hour = _num(k['hour'], 0, 23.999, where + '.hour')
        if out and hour <= out[-1]['hour']:
            raise WorldError('not-increasing', where + '.hour')
        out.append({'hour': hour, 'sky': _choice(k['sky'], ('dawn', 'day', 'dusk', 'night'), where + '.sky'),
                    'exposure': _num(k.get('exposure', 0), -10, 10, where + '.exposure'),
                    'lut': _name(k['lut'], where + '.lut') if 'lut' in k else None,
                    'fog': _num(k.get('fog', 0), 0, 0.2, where + '.fog'), 'wind': _num(k.get('wind', 0), 0, 2, where + '.wind'),
                    'lamps': _num(k.get('lamps', 0), 0, 1, where + '.lamps'),
                    # D449: the key's HDRI (a texture of the world that is an .hdr) and its brightness over the sky
                    'hdri': _name(k['hdri'], where + '.hdri') if 'hdri' in k else None,
                    'hdriIntensity': _num(k.get('hdriIntensity', 1), 0, 100, where + '.hdriIntensity'),
                    'hdriFrom': _num(k.get('hdriFrom', 3), -10, 90, where + '.hdriFrom'),
                    # D451: the bloom of the key, a factor of the post's
                    'bloom': _num(k.get('bloom', 1), 0, 4, where + '.bloom')})
    return out


def _layout(rules, models, textures):
    _list(rules, 1, 64, 'layout')
    out, roads = [], 0
    for i, r in enumerate(rules):
        where = 'layout[%d]' % i
        if type(r) is not dict or 'kind' not in r:
            raise WorldError('missing-key', where + '.kind')
        kind = _choice(r['kind'], ('road', 'row', 'area', 'sea', 'block', 'traffic', 'lamps'), where + '.kind')
        if kind == 'road':
            _keys(r, where, ('kind', 'from', 'to', 'lanes', 'width'), ('wet', 'texture', 'pavement'))
            item = {'kind': kind, 'from': _vec3(r['from'], where + '.from'), 'to': _vec3(r['to'], where + '.to'),
                    'lanes': _num(r['lanes'], 1, 8, where + '.lanes', True), 'width': _num(r['width'], 2, 40, where + '.width'),
                    'wet': _num(r.get('wet', 0), 0, 1, where + '.wet')}
            if 'texture' in r:
                item['texture'] = r['texture'] if r['texture'] in textures else _bad('unknown-texture', where + '.texture')
            if 'pavement' in r:  # D449: the pavements' texture
                item['pavement'] = r['pavement'] if r['pavement'] in textures else _bad('unknown-texture', where + '.pavement')
            roads += 1
        elif kind == 'row':
            _keys(r, where, ('kind', 'model', 'side', 'offset', 'every'), ('jitter', 'seed', 'along'))
            names = r['model'] if type(r['model']) is list else [r['model']]
            _list(names, 1, 8, where + '.model')
            for n in names:
                if n not in models:
                    raise WorldError('unknown-model', where + '.model')
            if r.get('along', 'road') != 'road' or not roads:
                raise WorldError('no-road-before', where + '.along')
            item = {'kind': kind, 'model': names, 'side': _choice(r['side'], (-1, 1), where + '.side'),
                    'offset': _num(r['offset'], 0, 200, where + '.offset'), 'every': _num(r['every'], 1, 500, where + '.every'),
                    'jitter': _num(r.get('jitter', 0), 0, 50, where + '.jitter'), 'seed': _num(r.get('seed', 0), 0, 2 ** 31 - 1, where + '.seed', True),
                    'along': 'road'}
        elif kind == 'area':
            _keys(r, where, ('kind', 'texture', 'polygon'))
            if r['texture'] not in textures:
                raise WorldError('unknown-texture', where + '.texture')
            poly = _list(r['polygon'], 3, 64, where + '.polygon')
            pts = []
            for j, p in enumerate(poly):
                _list(p, 2, 2, '%s.polygon[%d]' % (where, j))
                pts.append([_num(v, -100000, 100000, '%s.polygon[%d]' % (where, j)) for v in p])
            item = {'kind': kind, 'texture': r['texture'], 'polygon': pts}
        elif kind == 'sea':
            _keys(r, where, ('kind', 'from'), ('waves', 'swell', 'sand'))
            item = {'kind': kind, 'from': _num(r['from'], -100000, 100000, where + '.from'), 'waves': _num(r.get('waves', 4), 0, 8, where + '.waves', True),
                    'swell': _num(r.get('swell', 0.4), 0, 5, where + '.swell')}  # D449: the waves' height (metres)
            if 'sand' in r:  # D449: the beach's texture
                item['sand'] = r['sand'] if r['sand'] in textures else _bad('unknown-texture', where + '.sand')
        elif kind == 'lamps':
            # D449: street lamps along the road (a model), lit from the timecycle's `lamps`; the nearest light the road
            _keys(r, where, ('kind', 'model', 'side', 'offset', 'every'), ('seed', 'color', 'height'))
            if r['model'] not in models:
                raise WorldError('unknown-model', where + '.model')
            if not roads:
                raise WorldError('no-road-before', where + '.model')
            colour = r.get('color', '#ffd59a')
            if type(colour) is not str or not COLOUR.match(colour):
                raise WorldError('bad-colour', where + '.color')
            item = {'kind': kind, 'model': r['model'], 'side': _choice(r['side'], (-1, 0, 1), where + '.side'),
                    'offset': _num(r['offset'], 0, 200, where + '.offset'), 'every': _num(r['every'], 4, 500, where + '.every'),
                    'seed': _num(r.get('seed', 0), 0, 2 ** 31 - 1, where + '.seed', True), 'color': colour,
                    'height': _num(r.get('height', 3.3), 0.5, 30, where + '.height')}
        elif kind == 'block':
            _keys(r, where, ('kind', 'generator', 'side', 'every', 'floors', 'palette'), ('seed', 'texture', 'neon'))
            floors = _list(r['floors'], 2, 2, where + '.floors')
            lo, hi = (_num(f, 1, 80, '%s.floors[%d]' % (where, j), True) for j, f in enumerate(floors))
            if lo > hi:
                raise WorldError('not-increasing', where + '.floors')
            palette = _list(r['palette'], 1, 12, where + '.palette')
            for j, c in enumerate(palette):
                if type(c) is not str or not COLOUR.match(c):
                    raise WorldError('bad-colour', '%s.palette[%d]' % (where, j))
            item = {'kind': kind, 'generator': _choice(r['generator'], ('artdeco',), where + '.generator'),
                    'side': _choice(r['side'], (-1, 1), where + '.side'), 'every': _num(r['every'], 4, 500, where + '.every'),
                    'floors': [lo, hi], 'palette': list(palette), 'seed': _num(r.get('seed', 0), 0, 2 ** 31 - 1, where + '.seed', True)}
            if 'texture' in r:
                item['texture'] = r['texture'] if r['texture'] in textures else _bad('unknown-texture', where + '.texture')
            if 'neon' in r:  # D451: the neon tubes' colours
                neon = _list(r['neon'], 1, 8, where + '.neon')
                for j, c in enumerate(neon):
                    if type(c) is not str or not COLOUR.match(c):
                        raise WorldError('bad-colour', '%s.neon[%d]' % (where, j))
                item['neon'] = list(neon)
        else:
            _keys(r, where, ('kind', 'lanes', 'cars', 'density'), ('seed', 'speed'))
            lanes = _list(r['lanes'], 1, 8, where + '.lanes')
            cars = _list(r['cars'], 1, 16, where + '.cars')
            for n in cars:
                if n not in models:
                    raise WorldError('unknown-model', where + '.cars')
            item = {'kind': kind, 'lanes': [_num(x, -50, 50, '%s.lanes[%d]' % (where, j)) for j, x in enumerate(lanes)],
                    'cars': list(cars), 'density': _num(r['density'], 0, 1, where + '.density'),
                    'seed': _num(r.get('seed', 0), 0, 2 ** 31 - 1, where + '.seed', True)}
            if 'speed' in r:  # D451: the cars' speeds, metres per second, lowest and highest
                speed = _list(r['speed'], 2, 2, where + '.speed')
                lo, hi = (_num(v, 0, 60, '%s.speed[%d]' % (where, j)) for j, v in enumerate(speed))
                if lo > hi:
                    raise WorldError('not-increasing', where + '.speed')
                item['speed'] = [lo, hi]
        out.append(item)
    return out


def _bad(rule, where):
    raise WorldError(rule, where)


GRADE = {  # D451: a colour grade (web/scene/parts/grade.js): key -> (low, high, default)
    'temperature': (-1, 1, 0), 'tint': (-1, 1, 0), 'saturation': (0, 3, 1), 'contrast': (0, 3, 1), 'hue': (-180, 180, 0)}
GRADE_RGB = {'lift': (-0.5, 0.5, 0), 'gamma': (0.2, 5, 1), 'gain': (0, 3, 1)}


def _grades(grades):
    if type(grades) is not dict or not 1 <= len(grades) <= 16:
        raise WorldError('bad-list', 'grades')
    out = {}
    for name, g in grades.items():
        where = 'grades.' + _name(name, 'grades')
        _keys(g, where, (), tuple(GRADE) + tuple(GRADE_RGB))
        item = {k: _num(g.get(k, d), lo, hi, where + '.' + k) for k, (lo, hi, d) in GRADE.items()}
        for k, (lo, hi, d) in GRADE_RGB.items():
            rgb = _list(g.get(k, [d, d, d]), 3, 3, where + '.' + k)
            item[k] = [_num(v, lo, hi, '%s.%s[%d]' % (where, k, j)) for j, v in enumerate(rgb)]
        out[name] = item
    return out


POST = {  # D451: the final image (plan §2.2 post): part -> key -> check, with the defaults filled
    'exposure': {'adapt': (lambda v, w: _choice(v, (False, True), w), False), 'range': (lambda v, w: _num(v, 0, 4, w), 0.5),
                 'speed': (lambda v, w: _num(v, 0.01, 20, w), 1.5)},
    'bloom': {'intensity': (lambda v, w: _num(v, 0, 20, w), 0.8), 'threshold': (lambda v, w: _num(v, 0, 100, w), 1.0),
              'smoothing': (lambda v, w: _num(v, 0, 1, w), 0.2), 'radius': (lambda v, w: _num(v, 0, 1, w), 0.7)},
    'lens': {'vignette': (lambda v, w: _num(v, 0, 1, w), 0.4), 'grain': (lambda v, w: _num(v, 0, 1, w), 0.0),
             'aberration': (lambda v, w: _num(v, 0, 0.05, w), 0.0)},
    'taa': {'feedback': (lambda v, w: _num(v, 0, 0.98, w), 0.9)},
}


def _post(post):
    _keys(post, 'post', (), ('tonemap', 'lut', 'gradeStrength') + tuple(POST))
    out = {'tonemap': _choice(post.get('tonemap', 'agx'), ('agx', 'aces', 'neutral', 'reinhard', 'linear'), 'post.tonemap'),
           'lut': _num(post.get('lut', 32), 8, 64, 'post.lut', True), 'gradeStrength': _num(post.get('gradeStrength', 1), 0, 1, 'post.gradeStrength')}
    for part, keys in POST.items():
        given = post.get(part, {})
        _keys(given, 'post.' + part, (), tuple(keys))
        out[part] = {k: check(given.get(k, default), 'post.%s.%s' % (part, k)) for k, (check, default) in keys.items()}
    return out


PROFILE = {  # key -> (check, where it comes from in plan §3)
    'renderScale': lambda v, w: _num(v, 0.25, 2, w),
    'shadowMaps': lambda v, w: _num(v, 0, 4, w, True),
    'shadowSize': lambda v, w: _choice(v, (512, 1024, 2048, 4096), w),
    'lampShadows': lambda v, w: _num(v, 0, 16, w, True),
    'ao': lambda v, w: _choice(v, ('none', 'sao-half', 'gtao-half', 'gtao-full'), w),
    'water': lambda v, w: _choice(v, ('env', 'planar-half', 'planar-full'), w),
    'aa': lambda v, w: _choice(v, ('fxaa', 'smaa', 'taa', 'taa+smaa'), w),
    'bloomLevels': lambda v, w: _num(v, 1, 8, w, True),
    'dof': lambda v, w: _choice(v, ('off', 'on', 'bokeh'), w),
    'motionBlur': lambda v, w: _choice(v, (False, True), w),
    'lodBias': lambda v, w: _num(v, 0.1, 4, w),
    'textures': lambda v, w: _choice(v, ('1k', '2k', '4k'), w),
    'aniso': lambda v, w: _choice(v, (1, 2, 4, 8, 16), w),
    'palms': lambda v, w: _num(v, 0, 10000, w, True),
    'budgetMs': lambda v, w: _num(v, 4, 100, w),
}
# D449: optional, with the default of each tier: how far from the camera the cascaded shadows reach (metres)
PROFILE_OPTIONAL = {'shadowFar': lambda v, w: _num(v, 10, 2000, w)}
SHADOW_FAR = {'low': 60, 'medium': 100, 'high': 150, 'ultra': 250}


def _profiles(profiles):
    _keys(profiles, 'profiles', TIERS)
    out = {}
    for tier in TIERS:
        where = 'profiles.' + tier
        _keys(profiles[tier], where, tuple(PROFILE), tuple(PROFILE_OPTIONAL))
        out[tier] = {k: PROFILE[k](profiles[tier][k], where + '.' + k) for k in PROFILE}
        out[tier]['shadowFar'] = PROFILE_OPTIONAL['shadowFar'](profiles[tier].get('shadowFar', SHADOW_FAR[tier]), where + '.shadowFar')
    order = [out[t]['budgetMs'] for t in TIERS]
    if order != sorted(order, reverse=True):
        raise WorldError('not-increasing', 'profiles.budgetMs')
    return out


def _globe(g):
    _keys(g, 'globe', ('sphere', 'anchors', 'ring'), ('links', 'views'))
    _keys(g['sphere'], 'globe.sphere', ('radius', 'grid', 'color'), ('gridColor',))  # D443: gridColor, ring.color, views (defaults filled)
    _keys(g['ring'], 'globe.ring', ('radius', 'max'), ('color',))
    _keys(g['anchors'], 'globe.anchors', ('course', 'person', 'tool', 'window'))
    colour = lambda v, w: v if type(v) is str and COLOUR.match(v) else _bad('bad-colour', w)
    out = {'sphere': {'radius': _num(g['sphere']['radius'], 0.1, 100, 'globe.sphere.radius'),
                      'grid': _num(g['sphere']['grid'], 0, 64, 'globe.sphere.grid', True),
                      'color': colour(g['sphere']['color'], 'globe.sphere.color'),
                      'gridColor': colour(g['sphere'].get('gridColor', '#3a5280'), 'globe.sphere.gridColor')},
           'ring': {'radius': _num(g['ring']['radius'], 0.1, 200, 'globe.ring.radius'), 'max': _num(g['ring']['max'], 0, 200, 'globe.ring.max', True),
                    'color': colour(g['ring'].get('color', '#9aa8c4'), 'globe.ring.color')},
           'anchors': {}}
    for kind in ('course', 'person', 'tool', 'window'):
        a = g['anchors'][kind]
        _keys(a, 'globe.anchors.' + kind, ('color', 'size'))
        out['anchors'][kind] = {'color': colour(a['color'], 'globe.anchors.%s.color' % kind),
                                'size': _num(a['size'], 1, 64, 'globe.anchors.%s.size' % kind)}
    links = g.get('links', {'color': '#9fb4d8', 'opacity': 0.45})
    _keys(links, 'globe.links', ('color', 'opacity'))
    out['links'] = {'color': colour(links['color'], 'globe.links.color'), 'opacity': _num(links['opacity'], 0, 1, 'globe.links.opacity')}
    views = g.get('views', {'color': '#e8eefc'})
    _keys(views, 'globe.views', ('color',))
    out['views'] = {'color': colour(views['color'], 'globe.views.color')}
    return out


def check_world(raw, wid):
    """The checked, normalised world of id `wid` (a parsed JSON object); WorldError on any broken rule."""
    _keys(raw, 'world', ('id', 'version', 'kind'), ('profiles', 'release', 'day', 'timecycle', 'models', 'textures', 'layout', 'globe', 'grades', 'post'))
    if raw['id'] != wid or _name(raw['id'], 'id') != wid:
        raise WorldError('id-not-file-name', 'id')
    if raw['version'] != WORLD_VERSION or type(raw['version']) is not int:
        raise WorldError('unknown-version', 'version')
    kind = _choice(raw['kind'], ('scene', 'globe'), 'kind')
    world = {'id': wid, 'version': WORLD_VERSION, 'kind': kind}
    files = set()
    if kind == 'scene':
        for key in ('profiles', 'release', 'day', 'timecycle', 'models', 'textures', 'layout'):
            if key not in raw:
                raise WorldError('missing-key', 'world.' + key)
        if 'globe' in raw:
            raise WorldError('unknown-key', 'world.globe')
        world['profiles'] = _profiles(raw['profiles'])
        world['release'] = _choice(raw['release'], ('ocean-assets-v2',), 'release')  # D449
        _keys(raw['day'], 'day', ('minutes', 'start'))
        world['day'] = {'minutes': _num(raw['day']['minutes'], 1, 240, 'day.minutes'), 'start': _num(raw['day']['start'], 0, 23.999, 'day.start')}
        world['timecycle'] = _timecycle(raw['timecycle'])
        world['textures'] = _textures(raw['textures'])
        world['models'] = _models(raw['models'])
        world['layout'] = _layout(raw['layout'], world['models'], world['textures'])
        for i, k in enumerate(world['timecycle']):
            if k['hdri'] is not None and (k['hdri'] not in world['textures'] or not world['textures'][k['hdri']]['file'].endswith('.hdr')):
                raise WorldError('unknown-texture', 'timecycle[%d].hdri' % i)
        # D451: the grades (each key's `lut` names one) and the final image
        world['grades'] = _grades(raw['grades']) if 'grades' in raw else {}
        for i, k in enumerate(world['timecycle']):
            if k['lut'] is not None and world['grades'] and k['lut'] not in world['grades']:
                raise WorldError('unknown-grade', 'timecycle[%d].lut' % i)
        world['post'] = _post(raw.get('post', {}))
        for m in world['models'].values():
            files.update(level for level in m['lod'] if not level.startswith('impostor:'))
            if 'texture' in m:
                files.add(m['texture'])
        files.update(t['file'] for t in world['textures'].values())
        files.update(f for t in world['textures'].values() for f in t.get('sizes', {}).values())
    else:
        for key in ('profiles', 'release', 'day', 'timecycle', 'models', 'textures', 'layout', 'grades', 'post'):
            if key in raw:
                raise WorldError('unknown-key', 'world.' + key)
        if 'globe' not in raw:
            raise WorldError('missing-key', 'world.globe')
        world['globe'] = _globe(raw['globe'])
    assets = {name: {'url': '/scene-assets/' + name, 'sha256': SCENE_FILES[name][0], 'bytes': SCENE_FILES[name][1]} for name in sorted(files)}
    if sum(a['bytes'] for a in assets.values()) > BUDGET_BYTES:
        raise WorldError('over-budget', 'assets')
    answer = {'world': world, 'assets': assets}
    body = json.dumps(answer, sort_keys=True, ensure_ascii=False, separators=(',', ':')).encode('utf-8')
    return answer, body, hashlib.sha256(body).hexdigest()


class Worlds:
    """The worlds of one folder, each read and checked once (the files ship with the program and do not change)."""
    MAX = 256 * 1024

    def __init__(self, folder):
        self.folder = Path(folder)
        self._kept = {}

    def get(self, wid):
        """(answer, body, sha256) of a shipped world; KeyError when there is none by that id."""
        if type(wid) is not str or not NAME.match(wid):
            raise KeyError('not a world')
        if wid not in self._kept:
            path = self.folder / (wid + '.json')
            try:
                raw = path.read_bytes()
            except OSError:
                raise KeyError('not a world')
            if len(raw) > self.MAX:
                raise WorldError('too-large', wid)
            self._kept[wid] = check_world(json.loads(raw.decode('utf-8'), parse_constant=lambda c: _bad('not-json', c)), wid)
        return self._kept[wid]
