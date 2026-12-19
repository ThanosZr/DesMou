"""Private workspace settings v1; pure validation, no I/O.

Each open user decision of T006-A iteration 09 became a setting with its alternatives
(USER, 28/11/2026, iteration 10), so the user chooses in the app instead of before the
implementation:

- ``course_list`` (R57): grouping of the left course list (none, semester, year), what
  "year" means (year of study from the semesters, or the exam year recorded by the source),
  a filter (all, favourites, courses with exams or files), the private course favourites and
  (T007 slice 4) whether the left panel shows the course map (default) or the list.
- ``planner.crash_safe_drafts`` (R-18): unsaved planner forms are kept in the private
  store and offered again after a crash or restart.
- ``experimental`` (D087, D081, D076, all PROPOSED): targeted render when a separate window
  attaches, cacheable static sub-resources, Chromium's native omnibox popup. The defaults
  are the current behaviour until the same-runner CI before/after on Windows/macOS.
- ``contribution`` (R58): the route a reviewed package would take (an approved maintainer,
  R37, or the relay of D088 at a user-configured https address) and the license the
  contributor offers. Nothing is sent from these settings; the submit action is T006-D/T009.
- ``forum`` (R11/R43/R54, USER choice of iteration 10: links per course, no reading): the
  Forum address, an optional search address with ``{q}`` and course -> discussion links, all
  on the Forum's host. DesMou never reads, indexes or posts to the Forum; a click opens the
  link in the system browser, where the user's own Forum sign-in is.
  ``window`` and ``keep_signin`` (R56, USER choice of iteration 11): links may instead open in
  the DesMou Forum window, an isolated Chromium app window with its own profile whose downloads
  go to the private Inbox; that profile is temporary unless the user keeps the sign-in.
  Since USER D247/D249 the DesMou Forum window is the default (``window`` = ``app``); a value
  saved before (it has no ``workspace`` section) that still says ``browser`` reads as ``app``
  once, and the person's later choice is kept.
- ``workspace`` (USER D247/D249): how open views are grouped in every tab bar and under each
  course in the sidebar: by course (the default), by kind, or by hand (the earlier behaviour,
  with the strip's own tab groups), and whether the other courses' tabs fold away while one
  course is in use; and (USER D250) the font of the whole interface: the system's own UI font
  (Segoe UI on Windows; the default), Calibri as before, or the wide, legible Verdana; and the
  order of the left menu's buttons, as the person drags them; and (D2) the theme: the system's
  light or dark (the default), or light or dark chosen, in every DesMou window; and (D384) whether the startup picture is shown when DesMou
  opens (``intro``, on by default); and (D385) the left menu's symbols in one colour or each in its own soft colour (``rail``; since S2, D414 (b),
  D420, each in its own colour by default: a value saved before S2 cannot tell the old default from a choice, so it moves once to ``color``, as the
  Forum window did in D249, and ``rail_chosen`` marks that the person has chosen since); and (D412 (3), S2) where the left menu stands
  (``rail_place``: ``left``, the column, by default, or ``top``, a bar under the header that stays while a view scrolls). There is no setting for the
  layout since D346 (USER, 06/12/2026: «βγάλε το [παλιό], άσε μόνο το νέο»): the classic layout is gone and the new
  shell is the only one; a ``shell`` saved by D3–D345 (a choice, or the default written along with another setting)
  is dropped when a value is read, never judged.
- ``imgtex`` (D396, I4 of D370, USER D307): where the box «Εικόνα → εξίσωση» opens (``place``: a floating in-app window beside the
  page, the default; a tab; or a window of its own) and what follows a reading (``after``: ``show``, the default, never inserting by itself, or
  ``insert`` at the caret of the open solution).
- ``infra`` (track G, USER D322): the address of DesMou's infrastructure on the School's machine, empty
  by default («Δεν βρέθηκε υποδομή»); https, or http to this computer only (a local test infrastructure).
"""
import copy
import re
from urllib.parse import urlsplit

CURRENT_ID = 'current'
SCHEMA_VERSION = 1
GROUPS = ('none', 'semester', 'year')
YEAR_BASIS = ('study', 'exam')
FILTERS = ('all', 'favorites', 'material')
VIEWS = ('map', 'list')  # T007 slice 4 (D120): the left panel shows the course map or the list
ATTACH_RENDER = ('full', 'targeted')
ROUTES = ('maintainer', 'relay')
LICENSES = ('CC-BY-SA-4.0', 'CC-BY-4.0', 'CC0-1.0')
FORUM_WINDOWS = ('browser', 'app')
GROUPINGS = ('course', 'kind', 'manual')  # USER D247/D249
FONTS = ('system', 'classic', 'legible')  # USER D250: the system's UI font, Calibri as before, Verdana
IMGTEX_PLACES = ('float', 'tab', 'window')  # D396 (I4, D307): where the box «Εικόνα → εξίσωση» opens: a floating in-app window beside the page, a tab, or a window of its own
IMGTEX_AFTER = ('show', 'insert')  # D396: after a reading, only show it (default), or also put it at the caret of the open solution
RAILS = ('mono', 'color')  # D385 (USER 07/12/2026 20:20): the left menu's symbols in one colour (as before) or each in its own soft colour; colour by default since S2 (D414 (b))
COURSES_PANELS = ('popup', 'pinned')  # D426 (USER 10/12/2026 14:35): the courses list hidden, opened by its «Εμφάνιση» tab (default), or kept beside the rail
SCENE_ENGINES = ('street', 'miami-3d', 'ibiza-poster', 'classic-scene', 'photo-film', 'still', 'deprecated-procedural', 'classic', 'deprecated-classic', 'new', 'film')
SCENE_QUALITIES = ('auto', 'low', 'medium', 'high', 'ultra')  # D446: plan §3; auto = the renderer's hint and the run-time steps
GLOBES = ('off', 'instead', 'beside')  # D443 (D440 (2)): the Navigator's globe: not shown (default), in place of the Navigator's conversation, or beside it
SPACES = ('all', 'courses', 'community')  # S2b (D415, D420 (1)): «Όλα μαζί» at the first start
# D426 (USER 14:35, «τις επιλογές του χρήστη σχετικά με το τι θα εμφανίζεται»): the parts of the screens the person can hide.
DISPLAY_PARTS = ('home.hero', 'home.favorites', 'home.news', 'side.open', 'side.filters', 'side.counts', 'course.threads', 'course.forum',
                 'course.solutions', 'status.bar')
MAX_FORUM_TOPICS = 12  # D426: the Forum topics a person keeps per course (title and link), and at most 600 in all
RAIL_PLACES = ('left', 'top')  # D412 (3), S2 (D420): the left menu as the column at the left, or dragged to a bar at the top
TEXT_SIZES = ('small', 'normal', 'large', 'larger', 'largest')  # USER D365 (20:26): the size of the text of the whole interface; web/app.css scales the root (90, 100, 112.5, 125, 150 %)
THEMES = ('system', 'light', 'dim', 'dark', 'black')  # D2 (USER D285 (2), D308): the system's light or dark, or one chosen; D346 (USER 14:56): and the dark in three depths, dim, dark, black; web/theme.css
# USER D250: the buttons of the left menu (web/index.html), in the order the person put them;
# empty = DesMou's own order. Buttons not listed follow in DesMou's order.
MENU_IDS = ('home', 'help', 'features', 'reload', 'sync', 'cancel', 'planner', 'navigator', 'forum', 'discord', 'web', 'chat', 'feed', 'inbox', 'docs', 'organize', 'github', 'profile')
MAX_FAVORITES = 1000
MAX_FORUM_LINKS = 500
HOST = re.compile(r'(?:[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\.)+[a-z]{2,63}')
ID = re.compile(r'[A-Za-z0-9][A-Za-z0-9._:-]{0,127}')
# An https origin with an optional path; no credentials, port only if explicit, no query or
# fragment. Only stored: the relay is called by the Python backend at T006-D/T009, never here.
RELAY_URL = re.compile(r'https://(?:[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\.)+[a-z]{2,63}(?::[0-9]{1,5})?(?:/[A-Za-z0-9._~-]+)*/?')

DEFAULTS = {
    'schema_version': SCHEMA_VERSION,
    'course_list': {'group': 'none', 'year_basis': 'study', 'filter': 'all', 'favorites': [], 'view': 'map'},
    'planner': {'crash_safe_drafts': True},
    'experimental': {'attach_render': 'full', 'static_cache': False, 'native_omnibox': False},
    'contribution': {'route': 'maintainer', 'relay_url': '', 'license': 'CC-BY-SA-4.0'},
    # The ΣΗΜΜΥ Forum (USER, 28/11/2026). Its robots.txt disallows automated fetching, so only
    # links: no search address is guessed (the user may add one), nothing is read or indexed.
    # R56: 'browser' = the system browser (the iteration 10 behaviour); 'app' = the DesMou Forum
    # window, the default since USER D247/D249. keep_signin false = a temporary Forum profile,
    # removed when the window closes.
    # topics (D426): the Forum threads the person keeps per course, {course id: [[title, link], ...]}, on the Forum's host.
    'forum': {'url': 'https://shmmy.ntua.gr/forum/', 'search': '', 'courses': {}, 'window': 'app', 'keep_signin': False, 'topics': {}},
    # USER D247/D249: views grouped by course in the tab bars and under each course.
    # menu_hidden, menu_only: USER D271, U1/U2 (D272): the left menu's buttons the person hides, and
    # whether only the chosen ones are shown (False: all, the selection kept for later).
    'workspace': {'grouping': 'course', 'collapse_others': True, 'font': 'system', 'menu': [], 'menu_hidden': [], 'menu_only': False,
                  'theme': 'system', 'text_size': 'normal', 'intro': True, 'rail': 'color', 'rail_chosen': False, 'rail_place': 'left',
                  'courses_panel': 'popup', 'space': 'all', 'hide': [], 'scene': True, 'globe': 'off', 'scene_engine': 'street', 'scene_quality': 'auto', 'flight_music': True, 'flight_loop': True, 'flight_sound': False, 'flight_effects': True, 'flight_photo': 'panorama', 'flight_hd': False},  # D457: 7th Street background; D446: scene_engine, scene_quality; D443: globe; D426: courses_panel, hide; S2b: space  # font, menu: USER D250; theme: D2; text_size: D365; intro: D384; rail: D385; rail_chosen, rail_place: S2 (D420)
    'infra': {'url': ''},  # track G (USER D322): DesMou's infrastructure; '' = none (or DESMOU_INFRA_URL)
    'imgtex': {'place': 'float', 'after': 'show'},  # D396 (I4, D307, D370 §3.2): the box «Εικόνα → εξίσωση»: floating beside the page by default; a reading is shown, never inserted by itself
}
# Keys added to v1 after a value could have been saved (iteration 10 -> 11): filled with
# their defaults when read, so a saved iteration 10 value stays valid instead of unsupported.
ADDED = {'forum': ('window', 'keep_signin', 'topics'), 'course_list': ('view',), 'workspace': ('menu_hidden', 'menu_only', 'theme', 'text_size', 'intro', 'rail', 'rail_chosen', 'rail_place', 'courses_panel', 'space', 'hide', 'scene', 'globe', 'scene_engine', 'scene_quality', 'flight_music', 'flight_loop', 'flight_sound', 'flight_effects', 'flight_photo', 'flight_hd')}  # D446; D443: globe; D436: scene; D426: topics, courses_panel, space, hide  # view: slice 4; workspace: U2 (D272), D2, D365, D384, D385, S2 (D420)
# Sections added to v1 after a value could have been saved (USER D249): filled with their
# defaults when read. Their absence also marks a value saved before D249 (see upgrade).
ADDED_SECTIONS = ('workspace', 'infra', 'imgtex')  # infra: track G (D322); imgtex: D396


def require(condition):
    if not condition:
        raise ValueError('invalid workspace settings')


def fields(value, names):
    require(type(value) is dict and set(value) == set(names.split()))


def default_settings():
    return copy.deepcopy(DEFAULTS)


def upgrade(value):
    """A copy of a stored v1 value with the keys added since (ADDED) set to their defaults;
    anything else is returned unchanged for validate() to judge."""
    if type(value) is not dict or value.get('schema_version') != SCHEMA_VERSION:
        return value
    value = copy.deepcopy(value)
    if 'workspace' not in value and type(value.get('forum')) is dict and value['forum'].get('window', 'browser') == 'browser':
        # USER D249: the Forum opens in DesMou's own window by default. A value saved before
        # cannot tell the old default from a choice, so it moves once; saved again, it keeps
        # whatever the person chooses afterwards.
        value['forum']['window'] = 'app'
    w = value.get('workspace')
    if type(w) is dict and 'flight_sound' not in w and type(w.get('flight_music')) is bool:
        # The former music switch was also the only persistent sound preference.
        w['flight_sound'], w['flight_music'] = w['flight_music'], True
    if type(w) is dict and 'rail_chosen' not in w and w.get('rail', 'mono') == 'mono':
        # S2 (D414 (b), D420): the coloured rail is the default. A value saved before S2 says «mono» whether the person chose it or not
        # (every save writes every key), so it moves once, as the Forum window did (D249); rail_chosen, added below, marks it as moved,
        # and whatever the person picks afterwards stays.
        w['rail'] = 'color'
    for section in ADDED_SECTIONS:
        value.setdefault(section, copy.deepcopy(DEFAULTS[section]))
    for section, names in ADDED.items():
        part = value.get(section)
        if type(part) is dict:
            for name in names:
                part.setdefault(name, copy.deepcopy(DEFAULTS[section][name]))
    if type(value.get('workspace')) is dict:
        workspace = value['workspace']
        workspace.pop('shell', None)  # D346: the layout is no longer a setting (D3–D345 saved one)
        # Earlier defaults were saved even when the person had never picked a background.
        if workspace.get('scene_engine') in ('classic', 'deprecated-classic', 'new', 'film'):
            workspace['scene_engine'] = 'street'
    return value


def validate(value):
    """Return `value` if it is a complete, valid v1 settings object, else raise ValueError."""
    fields(value, 'schema_version course_list planner experimental contribution forum workspace infra imgtex')
    require(type(value['schema_version']) is int and value['schema_version'] == SCHEMA_VERSION)
    c = value['course_list']
    fields(c, 'group year_basis filter favorites view')
    require(c['group'] in GROUPS and c['year_basis'] in YEAR_BASIS and c['filter'] in FILTERS and c['view'] in VIEWS)
    favorites = c['favorites']
    # The elements are checked before the set: a list or object among them made set() raise
    # TypeError instead of ValueError (checks per piece part 2, D161).
    require(type(favorites) is list and len(favorites) <= MAX_FAVORITES
            and all(type(x) is str and ID.fullmatch(x) for x in favorites) and len(set(favorites)) == len(favorites))
    fields(value['planner'], 'crash_safe_drafts')
    require(type(value['planner']['crash_safe_drafts']) is bool)
    e = value['experimental']
    fields(e, 'attach_render static_cache native_omnibox')
    require(e['attach_render'] in ATTACH_RENDER and type(e['static_cache']) is bool and type(e['native_omnibox']) is bool)
    r = value['contribution']
    fields(r, 'route relay_url license')
    require(r['route'] in ROUTES and r['license'] in LICENSES and type(r['relay_url']) is str and len(r['relay_url']) <= 300)
    url = r['relay_url']
    require(url == '' or (RELAY_URL.fullmatch(url) is not None and _port_ok(url)))
    require(r['route'] != 'relay' or url != '')  # the relay route needs the deployed address
    f = value['forum']
    fields(f, 'url search courses window keep_signin topics')
    require(f['window'] in FORUM_WINDOWS and type(f['keep_signin']) is bool)
    host = forum_host(f['url']) if f['url'] != '' else None
    require(f['url'] == '' or host is not None)
    require(f['search'] == '' or (host is not None and type(f['search']) is str and f['search'].count('{q}') == 1
                                  and forum_host(f['search'].replace('{q}', 'q')) == host))
    links = f['courses']
    require(type(links) is dict and len(links) <= MAX_FORUM_LINKS and (not links or host is not None))
    for course, link in links.items():
        require(ID.fullmatch(course) is not None and forum_host(link) == host)
    topics = f['topics']  # D426
    require(type(topics) is dict and (not topics or host is not None) and sum(len(x) if type(x) is list else 0 for x in topics.values()) <= 600)
    for course, rows in topics.items():
        require(ID.fullmatch(course) is not None and type(rows) is list and 1 <= len(rows) <= MAX_FORUM_TOPICS)
        for row in rows:
            require(type(row) is list and len(row) == 2 and type(row[0]) is str and 1 <= len(row[0].strip()) <= 200 and row[0] == row[0].strip()
                    and type(row[1]) is str and len(row[1]) <= 500 and forum_host(row[1]) == host)
    w = value['workspace']
    fields(w, 'grouping collapse_others font menu menu_hidden menu_only theme text_size intro rail rail_chosen rail_place courses_panel space hide scene globe scene_engine scene_quality flight_music flight_loop flight_sound flight_effects flight_photo flight_hd')
    require(all(type(w[k]) is bool for k in ('flight_music', 'flight_loop', 'flight_sound', 'flight_effects', 'flight_hd')))
    require(w['flight_photo'] in ('panorama', 'toast'))
    require(w['grouping'] in GROUPINGS and type(w['collapse_others']) is bool and w['font'] in FONTS and w['text_size'] in TEXT_SIZES)
    menu = w['menu']
    require(type(menu) is list and len(menu) <= len(MENU_IDS) and all(type(x) is str and x in MENU_IDS for x in menu) and len(set(menu)) == len(menu))
    hidden = w['menu_hidden']  # U2 (D272): at least one button always stays
    require(type(hidden) is list and len(hidden) < len(MENU_IDS) and all(type(x) is str and x in MENU_IDS for x in hidden) and len(set(hidden)) == len(hidden))
    require(type(w['menu_only']) is bool)
    require(type(w['theme']) is str and w['theme'] in THEMES)
    require(type(w['intro']) is bool)  # D384
    require(type(w['scene']) is bool)  # D436
    require(type(w['globe']) is str and w['globe'] in GLOBES)  # D443
    require(type(w['scene_engine']) is str and w['scene_engine'] in SCENE_ENGINES and type(w['scene_quality']) is str and w['scene_quality'] in SCENE_QUALITIES)  # D446
    require(type(w['rail']) is str and w['rail'] in RAILS)  # D385
    require(type(w['rail_chosen']) is bool)  # S2 (D420)
    require(type(w['rail_place']) is str and w['rail_place'] in RAIL_PLACES)  # S2 (D412 (3))
    require(type(w['courses_panel']) is str and w['courses_panel'] in COURSES_PANELS)  # D426
    require(type(w['space']) is str and w['space'] in SPACES)  # S2b
    hide = w['hide']  # D426
    require(type(hide) is list and all(type(x) is str and x in DISPLAY_PARTS for x in hide) and len(set(hide)) == len(hide))
    fields(value['imgtex'], 'place after')  # D396
    require(type(value['imgtex']['place']) is str and value['imgtex']['place'] in IMGTEX_PLACES)
    require(type(value['imgtex']['after']) is str and value['imgtex']['after'] in IMGTEX_AFTER)
    fields(value['infra'], 'url')
    url = value['infra']['url']
    require(type(url) is str and (url == '' or infra_address(url)))
    return value


def infra_address(url):
    """Track G (D322): an infrastructure's address as desmou.core.infra accepts it."""
    from desmou.core.infra import valid_base
    return valid_base(url)


def forum_host(url):
    """Host of an https link without credentials, or None. Query and fragment are allowed
    (Forum topics are often `viewtopic.php?t=…#p…`); whitespace and control characters not."""
    if type(url) is not str or not 8 < len(url) <= 500 or any(c.isspace() or ord(c) < 32 or ord(c) == 127 for c in url):
        return None
    try:
        parts = urlsplit(url)
        port = parts.port
    except ValueError:
        return None
    host = parts.hostname or ''
    if parts.scheme != 'https' or '@' in parts.netloc or not HOST.fullmatch(host) or (port is not None and not 1 <= port <= 65535) or port == 443:
        return None
    if parts.netloc.lower() != host + ('' if port is None else ':%d' % port):
        return None  # IDN, brackets or other host forms are refused rather than normalised
    return parts.netloc.lower()


def _port_ok(url):
    host = url[8:].split('/', 1)[0]
    return ':' not in host or 1 <= int(host.rsplit(':', 1)[1]) <= 65535
