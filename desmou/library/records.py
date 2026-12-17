"""Bounded, private-only record contracts. No publication schema."""
import json
import re
from desmou import portable as p
from desmou.core.docking import validate as validate_docking
from desmou.core.settings import validate as validate_settings
from desmou.core.organize import validate as validate_organize
from desmou.core.annotations import validate as validate_annotations
from desmou.core.ink import validate as validate_ink
from desmou.workflow.store import validate_config as validate_github, validate_outbox
from desmou.workflow.study import validate as validate_study, validate_figures

FIELDS = {
    'course': 'title selected identity_status sources',
    'exam': 'course_id exam_id observation_id date time timezone sources selected override_date override_time',
    'plan': 'title date_from date_to',
    'task': 'course_id title date priority done',
    'note': 'course_id text',
    'progress': 'course_id subject_kind subject_id sources percent topic_ids',
    'draft': 'title format text sources',
    'collection': 'name',
    'tag': 'name',
    'favorite': 'item_kind item_id sources pinned_revision label collection_ids tag_ids',
    'layout': 'schema_version name views active_view',
    'preferences': 'schema_version language theme reduced_motion ambient_motion recommendations_enabled use_ratings',
    'reminder': 'observation_id enabled offsets_minutes',
    'settings': 'schema_version course_list planner experimental contribution forum workspace infra imgtex',  # desmou.core.settings (workspace: USER D249; infra: track G, D322; imgtex: D396)
    # R56 (iteration 11): a file of the Inbox copied into the private store for a course.
    'attachment': 'course_id sha256 name size media year period problem source forum',
    # T007 slice 1 (USER D099): a private study document (Markdown or LaTeX); its files are
    # in <root>/private/documents/<id>/, this record holds what it is for. T007 slice 2
    # (D107): `statement`, the PDF it solves: None, a private stored file {sha256, name} or a
    # file of the public snapshot {path, blob}. Records saved before slice 2 read as None.
    # T007 slice 3 (D115): `cover`, the cover page: None or the fields of COVER_FIELDS.
    'document': 'title format template main course_id year period problem statement cover',
    # T007 slice 4 (D122): the private organization of the exam repository's files
    # (rename, other course/year/period), applied over the public snapshot; desmou.core.organize.
    'organize': 'schema_version items',
    # T007 slice 5 (D127): comments on the pages of one PDF; desmou.core.annotations.
    'annotation': 'ref name course_id notes',
    # USER D231 (4): drawings on the pages of one PDF (highlighter, pen, text boxes); desmou.core.ink.
    'ink': 'ref name items',
    # T008/T009 (USER D135): the GitHub configuration (sandbox repository, the App's client ID,
    # where GitHub pages open) and the outbox of prepared submissions; desmou.workflow.store.
    'github': 'repo client_id app window keep_signin',  # app (D387): the GitHub App's name, '' in a record kept before it existed
    'outbox': 'doc_id repo folder base branch license title fingerprint files created state pull sent_at previous',
    'study': 'repo path sha title lines seen notes',
    'study_figures': 'items',  # hashed study-relative slots to expected Git blobs, no bytes
    'study_page': 'page zoom',  # manual bookmark per exact study and PDF, outside note revisions
}
DOCUMENT_FORMATS = ('markdown', 'latex')
DOCUMENT_TEMPLATES = ('solution', 'thesis', 'blank')
# The cover page of a document (T007 slice 3, D115): single-line texts the person typed, a
# style (plain: title, subtitle, author, date; team: the solutions team layout of Markdown
# Studio with solver and two reviewers) and an accent colour. Private like the record.
COVER_FIELDS = ('style', 'brand', 'title', 'subtitle', 'author', 'reviewer_a', 'reviewer_b', 'date', 'tagline', 'accent')
COVER_STYLES = ('plain', 'team')
ATTACHMENT_MEDIA = ('pdf', 'image', 'document', 'archive', 'text', 'program', 'other')
MAX_ATTACHMENT_SIZE = 64 * 1024 * 1024
SHA256 = re.compile(r'[0-9a-f]{64}')
SOURCE_HOST = re.compile(r'(?:[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\.)*[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?(?::[0-9]{1,5})?')


def file_name(value):
    """A file name shown as text: no path separator, control character or leading dot."""
    p.require(type(value) is str and 0 < len(value) <= 255 and '/' not in value and '\\' not in value
              and not value.startswith('.') and all(ord(c) >= 32 and ord(c) != 127 and not 0xD800 <= ord(c) <= 0xDFFF for c in value))


def ident(value):
    p.require(p.match(p.ID, value))


def optional_id(value):
    if value is not None:
        ident(value)


def identifiers(value):
    p.require(type(value) is list and len(value) <= 1000)
    for item in value:
        ident(item)
    p.require(len(value) == len(set(value)))


def boolean(value):
    p.require(type(value) is bool)


def source_list(value, required=False):
    p.require(type(value) is list and len(value) <= 100)
    if required or value:
        p.sources(value)


def text(value, limit=2000, nonempty=True):
    p.require(isinstance(value, str) and len(value) <= limit and (not nonempty or bool(value.strip())))


def layout(value):
    p.require(type(value['schema_version']) is int and value['schema_version'] == 1)
    text(value['name'])
    views = value['views']
    p.require(type(views) is list and len(views) <= 64)
    ids = set()
    for view in views:
        p.object_fields(view, 'id document_id kind group visible page zoom geometry'.split())
        ident(view['id']); optional_id(view['document_id']); ident(view['group'])
        p.require(view['id'] not in ids and view['kind'] in ('problem', 'solution', 'document', 'forum', 'library', 'planner', 'tool'))
        ids.add(view['id']); boolean(view['visible'])
        p.require(p.integer(view['page'], 1, 100000) and p.integer(view['zoom'], 10, 1000))
        g = view['geometry']
        if g is not None:
            p.require(type(g) is list and len(g) == 4 and all(p.integer(x, -100000, 100000) for x in g) and g[2] > 0 and g[3] > 0)
    optional_id(value['active_view'])
    p.require(value['active_view'] is None or value['active_view'] in ids)


def encode(kind, entity_id, value):
    ident(entity_id)
    p.require(kind in FIELDS)
    p.walk(value)
    desktop_layout = kind == 'layout' and type(value) is dict and value.get('schema_version') in (2, 3, 4)
    if desktop_layout:
        validate_docking(value)
    else:
        fields = FIELDS[kind].split()
        if kind == 'github' and type(value) is dict and 'app' not in value:
            fields.remove('app')  # written before the App's name existed
        if kind == 'study' and type(value) is dict:
            fields.extend(k for k in ('done', 'attempt', 'figure_set') if k in value)  # older records omit these
        p.object_fields(value, fields)
    v = value
    if kind == 'course':
        text(v['title']); boolean(v['selected']); source_list(v['sources'], True)
        p.require(v['identity_status'] in ('canonical_reference', 'unresolved'))
        p.require(entity_id.startswith('unresolved:') if v['identity_status'] == 'unresolved' else entity_id.startswith('ntua-ece:course:'))
    elif kind == 'exam':
        for key in ('course_id', 'exam_id', 'observation_id'):
            ident(v[key])
        p.require(entity_id == v['observation_id'] and v['timezone'] == 'Europe/Athens')
        for key in ('date', 'override_date'):
            p.day(v[key])
        for key in ('time', 'override_time'):
            p.require(v[key] is None or p.match(p.TIME, v[key]))
        boolean(v['selected']); source_list(v['sources'], True)
    elif kind == 'plan':
        text(v['title']); p.day(v['date_from']); p.day(v['date_to'])
        p.require(v['date_from'] is None or v['date_to'] is None or v['date_from'] <= v['date_to'])
    elif kind == 'task':
        optional_id(v['course_id']); text(v['title']); p.day(v['date']); boolean(v['done'])
        p.require(p.integer(v['priority'], 0, 3))
    elif kind == 'note':
        optional_id(v['course_id']); text(v['text'], 200000, False)
    elif kind == 'progress':
        optional_id(v['course_id']); ident(v['subject_id']); identifiers(v['topic_ids'])
        p.require(v['subject_kind'] in ('problem', 'topic') and p.integer(v['percent'], 0, 100))
        source_list(v['sources'], v['subject_kind'] == 'problem')
    elif kind == 'draft':
        text(v['title']); text(v['text'], 200000, False); source_list(v['sources'])
        p.require(v['format'] in ('markdown', 'latex', 'text'))
    elif kind in ('collection', 'tag'):
        text(v['name'], 200)
    elif kind == 'favorite':
        p.require(v['item_kind'] in ('problem', 'exam', 'solution', 'document', 'forum', 'material', 'course'))
        ident(v['item_id']); optional_id(v['pinned_revision']); text(v['label']); source_list(v['sources'])
        identifiers(v['collection_ids']); identifiers(v['tag_ids'])
    elif kind == 'layout':
        if not desktop_layout:
            layout(v)
    elif kind == 'preferences':
        p.require(type(v['schema_version']) is int and v['schema_version'] == 1 and v['language'] in ('el', 'en') and v['theme'] in ('system', 'light', 'dark', 'sky'))
        for key in ('reduced_motion', 'ambient_motion', 'recommendations_enabled', 'use_ratings'):
            boolean(v[key])
    elif kind == 'settings':
        p.require(entity_id == 'current')
        validate_settings(v)
    elif kind == 'organize':
        p.require(entity_id == 'current')
        validate_organize(v)
    elif kind == 'annotation':
        validate_annotations(entity_id, v)
    elif kind == 'ink':
        validate_ink(entity_id, v)
    elif kind == 'github':
        validate_github(entity_id, v)
    elif kind == 'outbox':
        validate_outbox(entity_id, v)
    elif kind == 'study_figures':
        validate_figures(entity_id, v['items'])
    elif kind == 'study_page':
        p.require(p.match(SHA256, entity_id) and p.integer(v['page'], 1, 100000) and p.integer(v['zoom'], 10, 1000))
    elif kind == 'study':
        validate_study(entity_id, v)
    elif kind == 'attachment':
        ident(v['course_id']); p.require(p.match(SHA256, v['sha256'])); file_name(v['name'])
        p.require(p.integer(v['size'], 1, MAX_ATTACHMENT_SIZE) and v['media'] in ATTACHMENT_MEDIA)
        p.require(type(v['year']) is str and (v['year'] in ('', '?') or re.fullmatch('[0-9]{4}', v['year'])))
        text(v['period'], 80, False); text(v['problem'], 120, False)
        p.require(all(ord(c) >= 32 for c in v['period'] + v['problem']))
        p.require(type(v['source']) is str and (v['source'] == '' or SOURCE_HOST.fullmatch(v['source'])) and len(v['source']) <= 260)
        boolean(v['forum']); p.require(not v['forum'] or v['source'] != '')
    elif kind == 'document':
        p.require(entity_id.startswith('doc-') and v['format'] in DOCUMENT_FORMATS and v['template'] in DOCUMENT_TEMPLATES)
        text(v['title'], 200); file_name(v['main'])
        p.require(v['main'].endswith('.md' if v['format'] == 'markdown' else '.tex'))
        optional_id(v['course_id'])
        p.require(type(v['year']) is str and (v['year'] in ('', '?') or re.fullmatch('[0-9]{4}', v['year'])))
        text(v['period'], 80, False); text(v['problem'], 120, False)
        p.require(all(ord(c) >= 32 for c in v['title'] + v['period'] + v['problem']))
        st = v['statement']
        if st is not None:
            p.require(type(st) is dict and set(st) in ({'sha256', 'name'}, {'path', 'blob'}))
            if 'sha256' in st:
                p.require(p.match(SHA256, st['sha256'])); file_name(st['name'])
            else:
                p.require(type(st['path']) is str and 0 < len(st['path']) <= 1024 and not st['path'].startswith('/')
                          and '\\' not in st['path'] and all(part not in ('', '.', '..') for part in st['path'].split('/'))
                          and all(ord(c) >= 32 and ord(c) != 127 for c in st['path']))
                p.require(type(st['blob']) is str and re.fullmatch('[0-9a-f]{40}|[0-9a-f]{64}', st['blob']) is not None)
        cover = v['cover']
        if cover is not None:
            p.object_fields(cover, COVER_FIELDS)
            p.require(cover['style'] in COVER_STYLES and type(cover['accent']) is str and re.fullmatch('#[0-9a-f]{6}', cover['accent']) is not None)
            for key in COVER_FIELDS[1:-1]:
                text(cover[key], 200, False)
                p.require(all(ord(c) >= 32 and ord(c) != 127 and not 0xD800 <= ord(c) <= 0xDFFF for c in cover[key]))
    elif kind == 'reminder':
        ident(v['observation_id']); boolean(v['enabled'])
        a = v['offsets_minutes']
        p.require(type(a) is list and len(a) <= 10 and all(p.integer(x, 0, 43200) for x in a) and len(set(a)) == len(a))
    raw = json.dumps(v, ensure_ascii=False, sort_keys=True, separators=(',', ':'), allow_nan=False)
    p.require(len(raw.encode('utf-8')) <= 1048576)
    return raw
