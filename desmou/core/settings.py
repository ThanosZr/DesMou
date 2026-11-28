"""Private workspace settings v1; pure validation, no I/O.

Each open user decision of T006-A iteration 09 became a setting with its alternatives
(USER, 28/11/2026, iteration 10), so the user chooses in the app instead of before the
implementation:

- ``course_list`` (R57): grouping of the left course list (none, semester, year), what
  "year" means (year of study from the semesters, or the exam year recorded by the source),
  a filter (all, favourites, courses with exams or files) and the private course favourites.
- ``planner.crash_safe_drafts`` (R-18): unsaved planner forms are kept in the private
  store and offered again after a crash or restart.
- ``experimental`` (D087, D081, D076, all PROPOSED): targeted render when a separate window
  attaches, cacheable static sub-resources, Chromium's native omnibox popup. The defaults
  are the current behaviour until the same-runner CI before/after on Windows/macOS.
- ``contribution`` (R58): the route a reviewed package would take (an approved maintainer,
  R37, or the relay of D088 at a user-configured https address) and the license the
  contributor offers. Nothing is sent from these settings; the submit action is T006-D/T009.
"""
import copy
import re

CURRENT_ID = 'current'
SCHEMA_VERSION = 1
GROUPS = ('none', 'semester', 'year')
YEAR_BASIS = ('study', 'exam')
FILTERS = ('all', 'favorites', 'material')
ATTACH_RENDER = ('full', 'targeted')
ROUTES = ('maintainer', 'relay')
LICENSES = ('CC-BY-SA-4.0', 'CC-BY-4.0', 'CC0-1.0')
MAX_FAVORITES = 1000
ID = re.compile(r'[A-Za-z0-9][A-Za-z0-9._:-]{0,127}')
# An https origin with an optional path; no credentials, port only if explicit, no query or
# fragment. Only stored: the relay is called by the Python backend at T006-D/T009, never here.
RELAY_URL = re.compile(r'https://(?:[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\.)+[a-z]{2,63}(?::[0-9]{1,5})?(?:/[A-Za-z0-9._~-]+)*/?')

DEFAULTS = {
    'schema_version': SCHEMA_VERSION,
    'course_list': {'group': 'none', 'year_basis': 'study', 'filter': 'all', 'favorites': []},
    'planner': {'crash_safe_drafts': True},
    'experimental': {'attach_render': 'full', 'static_cache': False, 'native_omnibox': False},
    'contribution': {'route': 'maintainer', 'relay_url': '', 'license': 'CC-BY-SA-4.0'},
}


def require(condition):
    if not condition:
        raise ValueError('invalid workspace settings')


def fields(value, names):
    require(type(value) is dict and set(value) == set(names.split()))


def default_settings():
    return copy.deepcopy(DEFAULTS)


def validate(value):
    """Return `value` if it is a complete, valid v1 settings object, else raise ValueError."""
    fields(value, 'schema_version course_list planner experimental contribution')
    require(type(value['schema_version']) is int and value['schema_version'] == SCHEMA_VERSION)
    c = value['course_list']
    fields(c, 'group year_basis filter favorites')
    require(c['group'] in GROUPS and c['year_basis'] in YEAR_BASIS and c['filter'] in FILTERS)
    favorites = c['favorites']
    require(type(favorites) is list and len(favorites) <= MAX_FAVORITES and len(set(favorites)) == len(favorites)
            and all(type(x) is str and ID.fullmatch(x) for x in favorites))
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
    return value


def _port_ok(url):
    host = url[8:].split('/', 1)[0]
    return ':' not in host or 1 <= int(host.rsplit(':', 1)[1]) <= 65535
