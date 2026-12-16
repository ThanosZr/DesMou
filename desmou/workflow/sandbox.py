"""The files that make a sandbox repository work like the Mplas workflow (USER D135). Pure, no I/O.

The owner creates the repository on github.com and uploads these files (Add file → Upload files,
no git needed); the protection rules are imported once (Settings → Rules → Rulesets → New ruleset
→ Import a ruleset). GitHub then enforces, for every pull request into the default branch:
- no direct push, no force push, no deletion of the default branch;
- ``required_reviews + 1`` approvals from people with write access, one of them a code owner
  (a coordinator, CODEOWNERS), the author's own never counting (GitHub rule);
- approvals dismissed by a new push, and the latest push approved by someone else;
- every review conversation resolved.
Who is a reviewer is not something GitHub can check in a repository of a personal account (no
teams); DesMou's state and confirmation key check it against ``.desmou/roles.json``, which only the
maintainer may change (code owner of ``/.desmou/`` and ``/.github/``). In an organization, the
same can be required on GitHub's side with teams (``required_reviewers`` of the ruleset), which
the README explains.
"""
import json

from desmou.workflow import model

BRANCH_PREFIX = 'submissions/'


def roles_file(coordinators, reviewers, solvers=(), maintainers=(), required_reviews=2):
    value = {'schema': model.SCHEMA, 'required_reviews': required_reviews, 'coordinators': list(coordinators),
             'reviewers': list(reviewers), 'solvers': list(solvers), 'maintainers': list(maintainers)}
    return model.validate_roles(value)


def panel_capacity(roles):
    """F5. Count eligible solver cases without exposing names or assuming GitHub access."""
    reviewers = {name.lower() for name in roles['reviewers']}
    chairs = {name.lower() for name in roles['coordinators']}
    required = roles['required_reviews']
    # With open submissions only the best case can be checked.
    authors = [name.lower() for name in roles['solvers']] or [None]
    possible = 0
    for author in authors:
        available = reviewers - {author}
        coordinators = chairs - {author}
        if len(available) >= required and coordinators and len(available | coordinators) > required:
            possible += 1
    return dict(checked=len(authors), possible=possible, hypothetical=not roles['solvers'])


def codeowners(roles, maintainer):
    if not model.valid_login(maintainer):
        raise ValueError('invalid maintainer')
    who = ' '.join('@' + c for c in roles['coordinators'])
    return '\n'.join([
        '# DesMou sandbox (Mplas workflow): a coordinator must approve every change;',
        '# the rules and the roles file only the maintainer.',
        '*            %s' % who,
        '/.github/    @%s' % maintainer,
        '/.desmou/     @%s' % maintainer, ''])


def ruleset_main(required_reviews=2):
    """The ruleset of the default branch, in the JSON format GitHub imports."""
    return {'name': 'DesMou: default branch', 'target': 'branch', 'enforcement': 'active',
            'conditions': {'ref_name': {'include': ['~DEFAULT_BRANCH'], 'exclude': []}},
            'rules': [{'type': 'deletion'}, {'type': 'non_fast_forward'},
                      {'type': 'pull_request', 'parameters': {
                          'required_approving_review_count': required_reviews + 1, 'dismiss_stale_reviews_on_push': True,
                          'require_code_owner_review': True, 'require_last_push_approval': True,
                          'required_review_thread_resolution': True, 'allowed_merge_methods': ['merge', 'squash']}}],
            'bypass_actors': []}


def ruleset_branches():
    """Branches other than ``submissions/…`` only by the repository's admins (actor 5 =
    the admin repository role; check it after the import)."""
    return {'name': 'DesMou: submission branches', 'target': 'branch', 'enforcement': 'active',
            'conditions': {'ref_name': {'include': ['~ALL'], 'exclude': ['refs/heads/' + BRANCH_PREFIX + '**']}},
            'rules': [{'type': 'creation'}],
            'bypass_actors': [{'actor_id': 5, 'actor_type': 'RepositoryRole', 'bypass_mode': 'always'}]}


PR_TEMPLATE = '''<!-- DesMou: ελεγκτές και συντονιστής / reviewers and coordinator -->
Έλεγχος (ελεγκτής) · Review (reviewer)
- [ ] Η λύση απαντά στην εκφώνηση και είναι σωστή · The solution answers the statement and is correct
- [ ] Το PDF αντιστοιχεί στην πηγή · The PDF matches the source
- [ ] Μη ελεγμένο κείμενο AI ελέγχθηκε ή αφαιρέθηκε · Unchecked AI text was checked or removed
- [ ] Τίποτα προσωπικό ή χωρίς άδεια · Nothing personal or unlicensed

Έγκριση με «Approve» στην ίδια έκδοση (μετά από νέα αλλαγή ξανά). Approve the same revision (again after a change).
'''


def readme(repo, roles):
    req = roles['required_reviews']
    return '\n'.join([
        '# %s · DesMou sandbox (ροή Mplas)' % repo, '',
        'Δοκιμαστικό αποθετήριο για τη ροή λύσεων του Mplas μέσα από το DesMou, χωρίς γνώσεις git. '
        'Μόνο συνθετικό ή αδειοδοτημένο περιεχόμενο.',
        'A sandbox for the Mplas solution workflow through DesMou, without git knowledge. Synthetic or licensed content only.', '',
        '## Δομή · Layout',
        'Στον φάκελο `εξάμηνο/μάθημα/έτος/περίοδος/` η εκφώνηση είναι `thema.pdf`. '
        'Η λύση είναι `lysi/main.md` για Markdown και `lysi.pdf` για PDF. Το PDF είναι προαιρετικό για Markdown. '
        'Για ένα πρόβλημα το όνομα είναι `lysi_<πρόβλημα>`. Τα σχήματα και το `desmou.json` είναι μαζί με την πηγή.', '',
        '## Ρόλοι · Roles (`.desmou/roles.json`)',
        '- Λύτης / Solver: υποβάλλει λύση ως pull request (κλάδος `%s…`).' % BRANCH_PREFIX,
        '- Ελεγκτής / Reviewer: ανεξάρτητος επιστημονικός έλεγχος· χρειάζονται %d διαφορετικοί, όχι ο λύτης, στην ίδια έκδοση.' % req,
        '- Συντονιστής / Coordinator: τελική έγκριση (code owner) και δημοσίευση (merge)· δίνει το κλειδί επιβεβαίωσης για το Forum.',
        '- Maintainer: κανόνες και ρόλοι (code owner των `/.github/` και `/.desmou/`).', '',
        '## Κανόνες στο GitHub · Rules enforced by GitHub',
        '- Καμία απευθείας αλλαγή στον κύριο κλάδο· μόνο pull request.',
        '- %d εγκρίσεις από άτομα με δικαίωμα εγγραφής, η μία από συντονιστή· η έγκριση του λύτη δεν μετράει.' % (req + 1),
        '- Νέα αλλαγή ακυρώνει τις εγκρίσεις· η τελευταία αλλαγή εγκρίνεται από άλλον.',
        '- Όλες οι συζητήσεις του ελέγχου κλείνουν πριν από τη δημοσίευση.', '',
        'Το DesMou ελέγχει επιπλέον ότι οι %d εγκρίσεις είναι από ελεγκτές του `roles.json` και βγάζει το κλειδί μόνο τότε. '
        'Σε organization το ίδιο μπορεί να το επιβάλει και το GitHub με teams (ruleset → Require review from specific teams).' % req, ''])


def kit(repo, maintainer, coordinators, reviewers, solvers=(), required_reviews=2):
    """{path: text} of the files to upload, and the two ruleset files to import."""
    roles = roles_file(coordinators, reviewers, solvers, (maintainer,), required_reviews)
    # A coordinator counts as the coordinator or as a reviewer, never as both (model.evaluate), so
    # with these roles no pull request could ever be ready: refused here, not after the upload.
    listed = {x.lower() for x in roles['reviewers']}
    if not any(len(listed - {c.lower()}) >= required_reviews for c in roles['coordinators']):
        raise ValueError('the reviewers must be at least %d people other than the coordinator' % required_reviews)
    if not panel_capacity(roles)['possible']:
        raise ValueError('no listed solver has an independent review panel')
    return {
        'README.md': readme(repo, roles),
        '.desmou/roles.json': json.dumps(roles, indent=2) + '\n',
        '.github/CODEOWNERS': codeowners(roles, maintainer),
        '.github/pull_request_template.md': PR_TEMPLATE,
        'rulesets/desmou-default-branch.json': json.dumps(ruleset_main(required_reviews), indent=2) + '\n',
        'rulesets/desmou-submission-branches.json': json.dumps(ruleset_branches(), indent=2) + '\n',
    }
