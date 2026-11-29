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
    # window. keep_signin false = a temporary Forum profile, removed when the window closes.
    'forum': {'url': 'https://shmmy.ntua.gr/forum/', 'search': '', 'courses': {}, 'window': 'browser', 'keep_signin': False},
}
# Keys added to v1 after a value could have been saved (iteration 10 -> 11): filled with
# their defaults when read, so a saved iteration 10 value stays valid instead of unsupported.
ADDED = {'forum': ('window', 'keep_signin'), 'course_list': ('view',)}  # view: slice 4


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
    for section, names in ADDED.items():
        part = value.get(section)
        if type(part) is dict:
            for name in names:
                part.setdefault(name, copy.deepcopy(DEFAULTS[section][name]))
    return value


def validate(value):
    """Return `value` if it is a complete, valid v1 settings object, else raise ValueError."""
    fields(value, 'schema_version course_list planner experimental contribution forum')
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
    fields(f, 'url search courses window keep_signin')
    require(f['window'] in FORUM_WINDOWS and type(f['keep_signin']) is bool)
    host = forum_host(f['url']) if f['url'] != '' else None
    require(f['url'] == '' or host is not None)
    require(f['search'] == '' or (host is not None and type(f['search']) is str and f['search'].count('{q}') == 1
                                  and forum_host(f['search'].replace('{q}', 'q')) == host))
    links = f['courses']
    require(type(links) is dict and len(links) <= MAX_FORUM_LINKS and (not links or host is not None))
    for course, link in links.items():
        require(ID.fullmatch(course) is not None and forum_host(link) == host)
    return value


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
