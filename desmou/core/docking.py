"""Private desktop layout v2-v4; pure validation, no I/O or document execution.

v4 (T006-A iteration 04, R41/R49) extends the same schema rather than adding a second
system: three docked areas (left, right, bottom) are always groups 0-2; extra tab
groups are in-app floating windows ("float", CSS pixels of the main viewport) or
separate OS windows hosted by the main realm ("window", screen pixels). Every view
keeps the docked area it returns to (its anchor). v2/v3 remain readable and are
migrated by the client; :func:`migrate` documents the same mapping for tests.

USER D188: one more group may be the tab strip at the top ("strip", like Chrome's tabs), and
the optional `strip` field says whether a strip tab or the docked workspace is shown and keeps
its tab groups (name, colour, collapsed, member views).
"""
import copy
import re

CURRENT_ID = 'current-layout'
MAX_VIEWS = 32
MAX_PRESETS = 20
MAX_FLOATS = 6
MAX_WINDOWS = 4
AREAS = ('left', 'right', 'bottom')
ID = re.compile(r'[A-Za-z0-9][A-Za-z0-9._:-]{0,127}')
SHA = re.compile(r'[0-9a-f]{40}')
SNAPSHOT = re.compile(r'[0-9a-f]{64}')
SHA256 = SNAPSHOT
KINDS = ('home', 'help', 'course', 'planner', 'document', 'navigator', 'forum', 'inbox', 'docs', 'editor', 'coursemap', 'organize', 'github', 'chat', 'features', 'connections', 'feed', 'imgtex', 'profile')  # imgtex: image → equation (D386); feed: plan D (D360); connections: D7 (D325); features: USER D216; navigator/forum: iteration 10 (R53, R54); inbox: 11 (R56); docs/editor: T007 (D099); coursemap/organize: T007 slice 4 (D120, D122); github: T008/T009 (D135)
DOC_ID = re.compile(r'doc-[0-9a-f]{32}')
PERSON_ID = re.compile(r'[0-9a-f]{64}')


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
    if type(value) is dict and 'file' in value:
        # R56 (iteration 11): a private file (Inbox or attached), by SHA-256; `name` is shown
        # only. Still never a filesystem path: the backend looks the content up by hash.
        fields(value, 'file name')
        name = value['name']
        require(match(SHA256, value['file']) and clean_text(name, 255) and '/' not in name and '\\' not in name and not name.startswith('.'))
        return
    if type(value) is dict and 'doc' in value:
        # T007 (D099): the last successful PDF of a private document, by document id and the
        # SHA-256 of that PDF (a newer compile gives a new reference).
        fields(value, 'doc pdf name')
        name = value['name']
        require(match(DOC_ID, value['doc']) and match(SHA256, value['pdf']) and clean_text(name, 255) and '/' not in name and '\\' not in name)
        return
    fields(value, 'snapshot path blob')
    path = value['path']
    require(match(SNAPSHOT, value['snapshot']) and match(SHA, value['blob']))
    require(clean_text(path, 2048) and '\\' not in path and all(p not in ('', '.', '..') for p in path.split('/')))
    # This is an opaque catalogue locator, never a local filesystem path.


def _view(view, version):
    fields(view, 'id kind ref visible year period page zoom' + (' anchor' if version == 4 else ''))
    kind, ref = view['kind'], view['ref']
    require(match(ID, view['id']))
    require(type(kind) is str and kind in KINDS)
    require(type(view['visible']) is bool)
    require(clean_text(view['year'], 4, True) and (view['year'] in ('', '?') or re.fullmatch(r'[0-9]{4}', view['year'])))
    require(clean_text(view['period'], 80, True))
    require(integer(view['page'], 1, 100000) and integer(view['zoom'], 10, 1000))
    if kind == 'course':
        require(match(ID, ref))
    elif kind == 'docs':
        # USER D249: Documents · Editor of one course (its documents, its own form), or of all.
        require(ref is None or match(ID, ref))
    elif kind == 'document':
        document_ref(ref)
    elif kind == 'editor':
        require(match(DOC_ID, ref))
    elif kind == 'profile':
        # D413 (S1): my profile (None) or a friend's, by their identity key; what it shows is read from the private store.
        require(ref is None or match(PERSON_ID, ref))
    else:
        require(ref is None)
    if kind != 'course':
        require(view['year'] == view['period'] == '')
    if kind != 'document':
        require(view['page'] == 1 and view['zoom'] == 100)
    if version == 4:
        require(type(view['anchor']) is str and view['anchor'] in AREAS)


def _geometry(value, place):
    fields(value, 'x y width height')
    if place == 'float':  # CSS pixels inside the main application viewport
        require(integer(value['x'], -4096, 16384) and integer(value['y'], -4096, 16384))
        require(integer(value['width'], 160, 16384) and integer(value['height'], 120, 16384))
    else:  # screen pixels of a separate OS window (multi-monitor coordinates may be negative)
        require(integer(value['x'], -32768, 32768) and integer(value['y'], -32768, 32768))
        require(integer(value['width'], 320, 8192) and integer(value['height'], 240, 8192))


def validate(value):
    require(type(value) is dict and type(value.get('schema_version')) is int and value['schema_version'] in (2, 3, 4))
    version = value['schema_version']
    if version == 4:
        return _validate_v4(value)
    fields(value, 'schema_version name views groups split maximized active_view sidebar_visible' + (' floating' if version == 3 else ''))
    require(clean_text(value['name'], 100) and integer(value['split'], 25, 75))
    require(type(value['sidebar_visible']) is bool)
    views = value['views']
    require(type(views) is list and 1 <= len(views) <= MAX_VIEWS)
    index = {}
    for view in views:
        _view(view, version)
        require(view['id'] not in index)
        index[view['id']] = view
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
        current = _tabs(group, index, seen)
        active.append(current)
    require(seen == set(index) and any(active))
    maximized = value['maximized']
    require(maximized is None or (integer(maximized, 0, 1) and active[maximized] is not None))
    focus = value['active_view']
    require(match(ID, focus) and focus in active)
    require(maximized is None or focus == active[maximized])
    return value


def _tabs(group, index, seen):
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
    return current


SIDEBAR_WIDTH = (180, 560)  # USER D173 (D175): the course sidebar's width in CSS pixels, optional
STRIP = 'strip'  # USER D188: the tab strip's group id and place
STRIP_COLORS = ('grey', 'blue', 'red', 'yellow', 'green', 'pink', 'purple', 'cyan', 'orange')
MAX_TAB_GROUPS = 16


def _strip(value, strip_tabs, strip_active):
    """The optional `strip` field: {shown, groups: [{id, name, color, collapsed, views}]}."""
    fields(value, 'shown groups')
    require(type(value['shown']) is bool and (not value['shown'] or strip_active is not None))
    tab_groups = value['groups']
    require(type(tab_groups) is list and len(tab_groups) <= MAX_TAB_GROUPS)
    ids, members = set(), set()
    for group in tab_groups:
        fields(group, 'id name color collapsed views')
        require(match(ID, group['id']) and group['id'] not in ids)
        ids.add(group['id'])
        require(clean_text(group['name'], 40, True) and group['color'] in STRIP_COLORS and type(group['collapsed']) is bool)
        views = group['views']
        require(type(views) is list and 1 <= len(views) <= MAX_VIEWS)
        for ident in views:
            require(match(ID, ident) and ident in strip_tabs and ident not in members)
            members.add(ident)



def _validate_v4(value):
    names = 'schema_version name views groups split bottom maximized active_view sidebar_visible'
    optional = [k for k in ('sidebar_width', 'strip') if type(value) is dict and k in value]
    fields(value, ' '.join([names] + optional))
    require(clean_text(value['name'], 100) and integer(value['split'], 25, 75) and integer(value['bottom'], 15, 70))
    require(type(value['sidebar_visible']) is bool)
    require('sidebar_width' not in value or integer(value['sidebar_width'], *SIDEBAR_WIDTH))
    views = value['views']
    require(type(views) is list and 1 <= len(views) <= MAX_VIEWS)
    index = {}
    for view in views:
        _view(view, 4)
        require(view['id'] not in index)
        index[view['id']] = view
    groups = value['groups']
    require(type(groups) is list and len(AREAS) <= len(groups) <= len(AREAS) + MAX_FLOATS + MAX_WINDOWS + 1)  # + the tab strip (D188)
    seen, ids, active, places = set(), set(), {}, {}
    for position, group in enumerate(groups):
        fields(group, 'id place tabs active geometry')
        ident, place = group['id'], group['place']
        require(match(ID, ident) and ident not in ids)
        ids.add(ident)
        if position < len(AREAS):
            require(ident == place == AREAS[position] and group['geometry'] is None)
        elif place == STRIP:  # USER D188: at most one tab strip, no geometry
            require(ident == STRIP and STRIP not in places.values() and group['geometry'] is None)
            require(type(group['tabs']) is list and len(group['tabs']) >= 1)
        else:
            require(type(place) is str and place in ('float', 'window') and ident not in AREAS and ident != STRIP)
            require(type(group['tabs']) is list and len(group['tabs']) >= 1)  # empty extra groups are not persisted
            _geometry(group['geometry'], place)
        active[ident] = _tabs(group, index, seen)
        places[ident] = place
    require(sum(p == 'float' for p in places.values()) <= MAX_FLOATS)
    require(sum(p == 'window' for p in places.values()) <= MAX_WINDOWS)
    require(seen == set(index) and any(v is not None for v in active.values()))
    maximized = value['maximized']
    # An OS window is maximized by the operating system, not by the saved layout.
    require(maximized is None or (match(ID, maximized) and maximized in places and places[maximized] not in ('window', STRIP)
                                  and active[maximized] is not None))
    strip = next((g for g in groups if g['place'] == STRIP), None)
    shown = False
    if 'strip' in value:
        require(strip is not None)
        _strip(value['strip'], set(strip['tabs']), active[STRIP])
        shown = value['strip']['shown']
    focus = value['active_view']
    require(match(ID, focus) and focus in active.values())
    # A shown strip tab has the focus; the workspace keeps its maximized area under it (D188).
    require(not shown or focus == active[STRIP])
    require(maximized is None or focus == active[maximized] or shown)
    return value


def migrate(value):
    """Validated v2/v3 layout -> v4, matching web/docking.js dockMigrate.

    Views keep their dock, gain the default anchor 'left' (where new views open), and
    the bottom area starts empty. v3 floating popup hints were placement suggestions for
    the removed popup prototype; they become no saved window (the view stays docked).
    """
    value = copy.deepcopy(validate(value))
    if value['schema_version'] == 4:
        return value
    groups = [{'id': area, 'place': area, 'tabs': [], 'active': None, 'geometry': None} for area in AREAS]
    for target, group in zip(groups, value['groups']):
        target['tabs'], target['active'] = list(group['tabs']), group['active']
    maximized = value['maximized']
    return validate({
        'schema_version': 4, 'name': value['name'],
        'views': [dict(view, anchor='left') for view in value['views']],
        'groups': groups, 'split': value['split'], 'bottom': 35,
        'maximized': None if maximized is None else AREAS[maximized],
        'active_view': value['active_view'], 'sidebar_visible': value['sidebar_visible'],
    })


def default_layout():
    # The server default stays v2 for compatibility with stored history; clients migrate.
    return {'schema_version': 2, 'name': 'Default', 'split': 50, 'maximized': None,
            'active_view': 'home-1', 'sidebar_visible': True,
            'views': [{'id': 'home-1', 'kind': 'home', 'ref': None, 'visible': True,
                       'year': '', 'period': '', 'page': 1, 'zoom': 100}],
            'groups': [{'tabs': ['home-1'], 'active': 'home-1'}, {'tabs': [], 'active': None}]}
