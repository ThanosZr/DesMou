"""The Forum post of an approved solution (USER D135: "μέχρι το ανέβασμα στο forum με κλειδί
επιβεβαίωσης συντονιστή"). Pure, no I/O.

DesMou prepares the post and the person posts it themselves in the Forum window (R11, T011,
D092: DesMou never reads or posts to the Forum). The post has the solution's place, who solved,
reviewed and confirmed it (GitHub logins, as GitHub shows them), the links to the pull request,
the solution file and the source on GitHub, the licence and the key line that anyone can check. Plain text
and BBCode (many forums, phpBB among them, take BBCode; the Forum's software was not checked).
"""
from urllib.parse import quote

from desmou.workflow import key as keys


def blob_url(repo, ref, path):
    return 'https://github.com/%s/blob/%s/%s' % (repo, ref, '/'.join(quote(p, safe='') for p in path.split('/')))


def tree_url(repo, ref, path):
    return 'https://github.com/%s/tree/%s/%s' % (repo, ref, '/'.join(quote(p, safe='') for p in path.split('/')))


def post(info):
    """`info`: {key, repo, number, head, merge_commit|None, url, author, reviewers, coordinator,
    title, course, year, period, problem, license, pdf_path or markdown_path, source_path}. Returns {text,
    bbcode, subject, key_line}."""
    ref = info.get('merge_commit') or info['head']
    line = keys.line(info['key'], info['repo'], info['number'], info['head'])
    place = ' · '.join(x for x in (info.get('course') or '', ' '.join(x for x in (info.get('period') or '', str(info.get('year') or '')) if x),
                                    ('Θέμα %s' % info['problem']) if info.get('problem') else '') if x)
    pdf = info.get('pdf_path')
    kind = 'PDF' if pdf else 'Markdown'
    solution = blob_url(info['repo'], ref, pdf or info['markdown_path'])
    source = tree_url(info['repo'], ref, info['source_path'])
    who = [('Λύτης / Solver', '@' + info['author']),
           ('Ελεγκτές / Reviewers', ', '.join('@' + r for r in info['reviewers'])),
           ('Συντονιστής / Coordinator', '@' + info['coordinator'])]
    subject = 'Λύση: %s' % (info.get('title') or place)
    rows = [subject, place, ''] + ['%s: %s' % w for w in who] + [
        '', kind + ': ' + solution, 'Πηγή / Source: ' + source, 'Έγκριση / Approval: ' + info['url'],
        'Άδεια / Licence: ' + info['license'], '',
        'Κλειδί επιβεβαίωσης / Confirmation key:', line,
        'Έλεγχος: στο DesMou (Ροή GitHub → Έλεγχος κλειδιού) ή στη σελίδα της έγκρισης στο GitHub.',
        'Check: in DesMou (GitHub workflow → Check a key) or on the approval page on GitHub.']
    bb = ['[b]%s[/b]' % subject, place, ''] + ['[b]%s:[/b] %s' % w for w in who] + [
        '', '[url=%s]%s[/url] · [url=%s]Πηγή / Source[/url] · [url=%s]Έγκριση / Approval[/url]' % (solution, kind, source, info['url']),
        'Άδεια / Licence: ' + info['license'], '', '[b]Κλειδί επιβεβαίωσης / Confirmation key:[/b]', '[code]%s[/code]' % line]
    return {'subject': subject, 'text': '\n'.join(rows) + '\n', 'bbcode': '\n'.join(bb) + '\n', 'key_line': line,
            'pdf_url': solution if pdf else None, 'solution_url': solution, 'source_url': source}
