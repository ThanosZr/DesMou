"""The solutions repository on each course page (USER 09/12/2026, D406 (a): «να διαβάζεται το repo και να ενημερώνονται
τα μαθήματα με και χωρίς σφραγίδα λύτη ή κάποιο στάδιο, σχόλια λύσης»). Pure, no I/O.

What the board says comes only from GitHub's records, read by the backend (desmou.api.workflow):

- the tree of the default branch (desmou.workflow.published): what is published, with or without a merged pull
  request behind it;
- the pull requests of the submission branches (``submissions/…``) and, per pull request, its reviews, its files
  and the roles file at its base: the stage is ``model.evaluate``'s, the stamp is the confirmation key of the
  approved head (``key.compute``), exactly as the GitHub view's detail computes them.

A published solution carries a stamp when one merged pull request brought every displayed file
(same path and blob id), including its Markdown figures and any companion PDF. Closed pull requests
without a merge are left out.

Everything here is somebody else's text (titles, logins, review comments): it is bounded here and drawn as text by
the page, never as markup.
"""
from desmou.catalogue.adapters import MPLAS_PERIODS, PERIODS
from desmou.workflow import github, key as keys, model, published

MAX_PULLS = 200      # pull requests of submission branches read per refresh (newest first)
MAX_COMMENTS = 20    # the newest review comments kept per pull request
MAX_BODY = 600       # characters of one comment
MAX_TITLE = 200
STAGES = ('stamped', 'published', 'ready', 'changes', 'review', 'submitted')  # the page's order: approved first (D301)


def _layout_folder(path):
    """(exam folder, file or source name) of a path in the repository's layout, else None."""
    if type(path) is not str:
        return None
    parts = path.split('/')
    if len(parts) < 5 or not all(published._part(p) for p in parts[:4]):
        return None
    name = parts[4]
    if len(parts) == 5 and (name == published.STATEMENT or published.SOLUTION.fullmatch(name)):
        return '/'.join(parts[:4]), name
    if len(parts) > 5 and published.SOLUTION_DIR.fullmatch(name):
        return '/'.join(parts[:4]), name
    return None


def pull_folder(files):
    """The one exam folder a pull request's files belong to (its lysi*.pdf, lysi*/…, thema.pdf), or None when it
    touches none or more than one."""
    folders = {found[0] for f in files if (found := _layout_folder(f.get('path'))) is not None}
    return folders.pop() if len(folders) == 1 else None


def pull_pdfs(files, folder):
    """The statement and solution PDFs of a pull request in its folder, as they are at its head: [{path, name, problem,
    blob}] (removed files left out)."""
    out = []
    for f in files:
        found = _layout_folder(f.get('path'))
        if found is None or found[0] != folder or not found[1].endswith('.pdf') or f.get('blob') is None:
            continue
        if not model.SHA1.fullmatch(f['blob']):
            continue
        name = found[1]
        out.append({'path': f['path'], 'name': name, 'blob': f['blob'],
                    'problem': None if name == published.STATEMENT else (name[5:-4] or None)})
    return sorted(out, key=lambda p: (p['name'] != published.STATEMENT, p['problem'] is not None, p['problem'] or ''))


def pull_markdowns(files, folder):
    """Markdown and local figures among the files of the pull request's head."""
    entries = [{'path': f['path'], 'sha': f.get('blob')} for f in files
               if (found := _layout_folder(f.get('path'))) is not None and found[0] == folder]
    return [f for e in published.parse(entries) for f in published.exam_files(e) if f.get('format') == 'markdown']


def comments(reviews, head):
    """The review comments of a pull request, oldest first, the newest MAX_COMMENTS: every review with text, and every
    approval or request for changes (a decision is a comment even without words). `current`: given on the head."""
    out = []
    for r in reviews:
        body = r.get('body') if type(r.get('body')) is str else ''
        body = body.strip()
        if not body and r.get('state') not in ('APPROVED', 'CHANGES_REQUESTED'):
            continue
        out.append({'user': r['user'], 'state': r['state'] if r.get('state') in ('APPROVED', 'CHANGES_REQUESTED', 'COMMENTED', 'DISMISSED') else 'COMMENTED',
                    'body': body[:MAX_BODY] + ('…' if len(body) > MAX_BODY else ''), 'at': r.get('submitted_at') if type(r.get('submitted_at')) is str else None,
                    'current': r.get('commit_id') == head})
    return out[-MAX_COMMENTS:]


def entry(repo, pr, reviews, files, roles):
    """What the board keeps of one pull request (also what is cached between refreshes, keyed by its head, its update
    time and its state). `files`: GitHub's files of the pull request ({path, blob|None, status})."""
    result = model.evaluate(pr, reviews, roles)
    folder = pull_folder(files)
    stamp = None
    approved = result['coordinator'] and not result['missing']['reviewers'] and not result['blocking']
    if pr['merged'] and approved:
        try:
            k = keys.compute(repo, pr['number'], pr['head'], keys.content_hash(files), result['coordinator'])
        except ValueError:
            k = None
        if k:
            stamp = {'solver': pr['author'], 'reviewers': result['reviewers'], 'coordinator': result['coordinator'], 'key': k,
                     'line': keys.line(k, repo, pr['number'], pr['head'])}
    if pr['merged']:
        stage = 'stamped' if stamp else 'published'
    else:
        stage = {'READY_FOR_PUBLICATION': 'ready', 'CHANGES_REQUESTED': 'changes', 'IN_REVIEW': 'review'}.get(result['state'], 'submitted')
    return {'number': pr['number'], 'title': (pr.get('title') or '')[:MAX_TITLE], 'author': pr['author'], 'url': pr.get('url'),
            'state': result['state'], 'stage': stage, 'merged': bool(pr['merged']), 'open': pr['state'] == 'open',
            'head': pr['head'], 'head_repo': pr.get('head_repo'), 'updated_at': pr.get('updated_at'),
            'folder': folder, 'pdfs': pull_pdfs(files, folder) if folder else [],
            'markdowns': pull_markdowns(files, folder) if folder else [],
            'reviewers': result['reviewers'], 'required': result['required_reviews'], 'coordinator': result['coordinator'],
            'missing': result['missing'], 'stale': [x['login'] for x in result['stale']], 'blocking': [x['login'] for x in result['blocking']],
            'objections': [x['login'] for x in result['objections']], 'stamp': stamp, 'comments': comments(reviews, pr['head'])}


def _name(value):
    """A login as GitHub wrote it (a person, `ghost`, or an app such as `name[bot]`): shown as text, so only bounded here."""
    return type(value) is str and 0 < len(value) <= 100 and value.isprintable()


def kept_entry(value):
    """An entry() read back from this device's file, or None when anything in it is not what entry() writes (the file
    is never trusted: a path outside the layout, a blob that is no id, an unknown stage are dropped)."""
    if (type(value) is not dict or type(value.get('number')) is not int or not 0 < value['number'] < 10 ** 9 or value.get('stage') not in STAGES
            or type(value.get('pdfs')) is not list or type(value.get('comments')) is not list or type(value.get('head')) is not str
            or not model.SHA1.fullmatch(value['head']) or not _name(value.get('author'))
            or (value.get('head_repo') is not None and (type(value['head_repo']) is not str or not github.REPO.fullmatch(value['head_repo'])))):
        return None
    folder = value.get('folder')
    if folder is not None and (type(folder) is not str or _layout_folder(folder + '/' + published.STATEMENT) is None):
        return None
    pdfs = [p for p in value['pdfs'] if type(p) is dict and type(p.get('blob')) is str and model.SHA1.fullmatch(p['blob'])
            and (found := _layout_folder(p.get('path'))) is not None and found[0] == folder and found[1] == p.get('name') and found[1].endswith('.pdf')]
    notes = [c for c in value['comments'] if type(c) is dict and _name(c.get('user')) and type(c.get('body')) is str
             and len(c['body']) <= MAX_BODY + 1][-MAX_COMMENTS:]
    stamp = value.get('stamp')
    if stamp is not None and (type(stamp) is not dict or not _name(stamp.get('solver')) or not model.valid_login(stamp.get('coordinator'))
                              or keys.normalize(str(stamp.get('key'))) != stamp.get('key') or type(stamp.get('reviewers')) is not list):
        return None
    if (stamp is not None) != (value['stage'] == 'stamped'):
        return None
    if stamp is not None:
        # Cached display records cannot relax the independent-person rule.
        if stamp['solver'] != value['author']:
            # GitHub can reattribute a deleted account or an app. Retain the
            # published row but never display someone else's approval stamp.
            if value['author'] == 'ghost' or value['author'].endswith('[bot]'):
                return kept_entry({**value, 'stage': 'published', 'stamp': None})
            return None
        reviewers, required = stamp['reviewers'], value.get('required')
        if (value.get('merged') is not True or value.get('open') is not False
                or type(required) is not int or not 2 <= required <= 5 or len(reviewers) < required
                or stamp['coordinator'] != value.get('coordinator')
                or reviewers != value.get('reviewers') or value.get('blocking') != []):
            return None
        people = [stamp['solver'], stamp['coordinator'], *reviewers]
        if not all(model.valid_login(n) for n in people) or len({n.lower() for n in people}) != len(people):
            return None
    markdowns = value.get('markdowns')
    if type(markdowns) is list:
        files = [f for m in markdowns if type(m) is dict for f in [m, *published.figure_files(m)]]
        value = {**value, 'markdowns': pull_markdowns([{'path': f.get('path'), 'blob': f.get('sha')} for f in files], folder)}
    else:
        value = {k: v for k, v in value.items() if k != 'markdowns'}
    return {**value, 'pdfs': pdfs, 'comments': notes}


def same_pull(old, pr):
    """Whether a kept entry still describes `pr` as GitHub lists it now (nothing to read again)."""
    return (type(old) is dict and 'markdowns' in old and old.get('number') == pr['number'] and old.get('head') == pr['head']
            and old.get('updated_at') == pr.get('updated_at') and old.get('merged') == bool(pr['merged'])
            and old.get('open') == (pr['state'] == 'open'))


def period_id(period):
    """The catalogue's period of a folder name (desmou.catalogue.adapters.MPLAS_PERIODS), so a board exam lands in the
    same column of the course page's grid as the catalogue's files of that exam."""
    return MPLAS_PERIODS.get(period, period if period in PERIODS else 'unknown')


def build(exams, entries, course_of=None):
    """The board: one item per exam folder that has something published or submitted, sorted like the published list.

    `exams`: published.parse's list; `entries`: entry()'s of the pull requests (newest first); `course_of`: a function
    of `<semester>/<course>` to the catalogue's course id (None when it does not resolve)."""
    merged = {}
    for entry in entries:
        if entry['merged'] and entry['folder']:
            paths = {(f['path'], f['blob']) for f in entry['pdfs']}
            for markdown in entry.get('markdowns', []):
                paths.update((f['path'], f['sha']) for f in [markdown, *published.figure_files(markdown)])
            merged.setdefault(entry['folder'], []).append((entry, paths))
    items = {}

    def item(folder):
        if folder not in items:
            semester, course, year, period = folder.split('/')
            items[folder] = {'folder': folder, 'semester': semester, 'course': course, 'year': year, 'period': period,
                             'period_id': period_id(period), 'course_key': semester + '/' + course,
                             'course_id': course_of(semester + '/' + course) if course_of else None,
                             'statement': None, 'solutions': [], 'submissions': []}
        return items[folder]

    for exam in exams:
        it = item(exam['folder'])
        if exam['statement']:
            it['statement'] = dict(exam['statement'])
        for s in exam['solutions']:
            paths = {(f['path'], f['sha']) for rep in published.representations(s) for f in [rep, *published.figure_files(rep)]}
            bring = next((e for e, submitted in merged.get(exam['folder'], ()) if paths <= submitted), None)
            it['solutions'].append({**s, 'stage': bring['stage'] if bring else 'published', 'stamp': bring['stamp'] if bring else None,
                                    'pull': bring['number'] if bring else None, 'comments': bring['comments'] if bring else []})
    for e in entries:
        if e['open'] and e['folder']:
            item(e['folder'])['submissions'].append(e)
    rank = {s: i for i, s in enumerate(STAGES)}
    for it in items.values():
        it['solutions'].sort(key=lambda s: (rank[s['stage']], s['problem'] is not None, s['problem'] or ''))
        it['submissions'].sort(key=lambda s: (rank[s['stage']], -s['number']))
    return sorted(items.values(), key=lambda e: (e['semester'], e['course'], published._descending(e['year']), e['period']))
