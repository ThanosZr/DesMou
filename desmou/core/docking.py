"""Private desktop layout v2; pure validation, no I/O or document execution."""
import re

CURRENT_ID = 'current-layout'
MAX_VIEWS = 32
MAX_PRESETS = 20
ID = re.compile(r'[A-Za-z0-9][A-Za-z0-9._:-]{0,127}')
SHA = re.compile(r'[0-9a-f]{40}')
SNAPSHOT = re.compile(r'[0-9a-f]{64}')


def require(condition):
    if not condition:
        raise ValueError('invalid desktop layout')


def fields(value, names):
    require(type(value) is dict and set(value) == set(names.split()))


def match(pattern, value):
    return type(value) is str and pattern.fullmatch(value) is not None


def integer(value, low, high):
    return type(value) is int and low <= value <= high


def clean_text(value, limit, empty=False):
    return (type(value) is str and len(value) <= limit and (empty or bool(value.strip()))
            and all(ord(c) >= 32 and ord(c) != 127 and not 0xD800 <= ord(c) <= 0xDFFF for c in value))


def document_ref(value):
    fields(value, 'snapshot path blob')
    path = value['path']
    require(match(SNAPSHOT, value['snapshot']) and match(SHA, value['blob']))
    require(clean_text(path, 2048) and '\\' not in path and all(p not in ('', '.', '..') for p in path.split('/')))
    # This is an opaque catalogue locator, never a local filesystem path.


def validate(value):
    require(type(value) is dict and type(value.get('schema_version')) is int and value['schema_version'] in (2, 3))
    version = value['schema_version']
    fields(value, 'schema_version name views groups split maximized active_view sidebar_visible' + (' floating' if version == 3 else ''))
    require(clean_text(value['name'], 100) and integer(value['split'], 25, 75))
    require(type(value['sidebar_visible']) is bool)
    views = value['views']
    require(type(views) is list and 1 <= len(views) <= MAX_VIEWS)
    index = {}
    for view in views:
        fields(view, 'id kind ref visible year period page zoom')
        ident, kind, ref = view['id'], view['kind'], view['ref']
        require(match(ID, ident) and ident not in index)
        require(type(kind) is str and kind in ('home', 'help', 'course', 'planner', 'document'))
        require(type(view['visible']) is bool)
        require(clean_text(view['year'], 4, True) and (view['year'] in ('', '?') or re.fullmatch(r'[0-9]{4}', view['year'])))
        require(clean_text(view['period'], 80, True))
        require(integer(view['page'], 1, 100000) and integer(view['zoom'], 10, 1000))
        if kind == 'course':
            require(match(ID, ref))
        elif kind == 'document':
            document_ref(ref)
        else:
            require(ref is None)
        if kind != 'course':
            require(view['year'] == view['period'] == '')
        if kind != 'document':
            require(view['page'] == 1 and view['zoom'] == 100)
        index[ident] = view
    if version == 3:
        floating = value['floating']
        require(type(floating) is list and 1 <= len(floating) <= 4)
        floated = set()
        for hint in floating:
            fields(hint, 'id x y width height')
            ident = hint['id']
            require(match(ID, ident) and ident in index and ident not in floated)
            require(index[ident]['kind'] in ('course', 'document') and index[ident]['visible'])
            require(integer(hint['x'], -32768, 32768) and integer(hint['y'], -32768, 32768))
            require(integer(hint['width'], 320, 8192) and integer(hint['height'], 240, 8192))
            floated.add(ident)
    groups = value['groups']
    require(type(groups) is list and len(groups) == 2)
    seen, active = set(), []
    for group in groups:
        fields(group, 'tabs active')
        tabs = group['tabs']
        require(type(tabs) is list and len(tabs) <= MAX_VIEWS)
        visible = []
        for ident in tabs:
            require(match(ID, ident) and ident in index and ident not in seen)
            seen.add(ident)
            if index[ident]['visible']:
                visible.append(ident)
        current = group['active']
        require((current is None and not visible) or (match(ID, current) and current in visible))
        active.append(current)
    require(seen == set(index) and any(active))
    maximized = value['maximized']
    require(maximized is None or (integer(maximized, 0, 1) and active[maximized] is not None))
    focus = value['active_view']
    require(match(ID, focus) and focus in active)
    require(maximized is None or focus == active[maximized])
    return value


def default_layout():
    return {'schema_version': 2, 'name': 'Default', 'split': 50, 'maximized': None,
            'active_view': 'home-1', 'sidebar_visible': True,
            'views': [{'id': 'home-1', 'kind': 'home', 'ref': None, 'visible': True,
                       'year': '', 'period': '', 'page': 1, 'zoom': 100}],
            'groups': [{'tabs': ['home-1'], 'active': 'home-1'}, {'tabs': [], 'active': None}]}
