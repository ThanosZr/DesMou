"""Roles and solution states of the Mplas workflow (T008, USER D135; R07, R08, D013). Pure, no I/O.

Roles (DESMOU_REQUIREMENTS "Ρόλοι"): Reader (reads, no sign-in), Contributor (signed in, may
propose), Solver (λύτης: submits a solution as a pull request), Reviewer (ελεγκτής: independent
scientific check), Coordinator (συντονιστής: confirms the procedure and publishes), Maintainer
(technical administration, not a reviewer by default). The sandbox repository lists who is who in
``.desmou/roles.json`` on its default branch, a file only the maintainer may change (code owner).

The state of a submission is computed from GitHub's records of its pull request, never from
DesMou's own UI, so an approval given on github.com or in GitHub Mobile counts the same:
- an approval counts only for the exact commit it was given on (R07 "same revision"); after a new
  push it is stale and must be given again;
- the author's own review never counts (GitHub refuses it anyway);
- a person counts once, by their latest decisive review (approve, request changes, dismissed;
  a plain comment does not change it, as on GitHub);
- ready for publication = at least ``required_reviews`` distinct reviewers and one coordinator
  (a different person) approved the current head, and no reviewer's, coordinator's or
  maintainer's latest review requests changes (anyone may review a public repository: the
  others' requests are shown as objections for the coordinator, R08, and do not block);
- published = merged; withdrawn = closed without merge.
"""
import re

from desmou import legacy

SCHEMA = 'desmou-roles-v1'
ROLES = ('coordinators', 'reviewers', 'solvers', 'maintainers')
LOGIN = re.compile(r'[A-Za-z0-9](?:[A-Za-z0-9]|-(?=[A-Za-z0-9])){0,38}')
SHA1 = re.compile(r'[0-9a-f]{40}')
MAX_PEOPLE = 500
STATES = ('SUBMITTED', 'IN_REVIEW', 'CHANGES_REQUESTED', 'READY_FOR_PUBLICATION', 'PUBLISHED', 'WITHDRAWN')
DECISIVE = ('APPROVED', 'CHANGES_REQUESTED', 'DISMISSED')


def require(condition, what='invalid roles file'):
    if not condition:
        raise ValueError(what)


def valid_login(value):
    return type(value) is str and LOGIN.fullmatch(value) is not None


def validate_roles(value):
    """The roles file as stored in the sandbox; raises ValueError. Logins are kept as written
    and compared without case (GitHub logins are case-insensitive)."""
    require(type(value) is dict and set(value) == {'schema', 'required_reviews', *ROLES})
    require(value['schema'] in (SCHEMA, legacy.PREV_ROLES_SCHEMA, legacy.ROLES_SCHEMA))  # a roles file written before D378 or D330 reads the same
    require(type(value['required_reviews']) is int and 2 <= value['required_reviews'] <= 5)  # R07: two at least
    for role in ROLES:
        people = value[role]
        require(type(people) is list and len(people) <= MAX_PEOPLE and all(valid_login(x) for x in people))
        require(len({x.lower() for x in people}) == len(people))
    require(value['coordinators'], 'the roles file names no coordinator')
    require(len(value['reviewers']) >= value['required_reviews'], 'the roles file names fewer reviewers than it requires')
    return value


def roles_of(roles, login):
    """The roles of `login` (lower-case comparison), e.g. ['reviewers']; [] for a reader."""
    low = login.lower()
    return [r for r in ROLES if any(x.lower() == low for x in roles[r])]


def may_submit(roles, login):
    """Solvers listed, or anyone with write access when the list is empty (GitHub decides who
    may push; DesMou only explains)."""
    return not roles['solvers'] or 'solvers' in roles_of(roles, login)


def _people(roles, role):
    return {x.lower() for x in roles[role]}


def latest_decisive(reviews):
    """{login(lower): review} with each person's latest decisive review, in GitHub's order."""
    out = {}
    for r in reviews:
        if r['state'] in DECISIVE:
            out[r['user'].lower()] = r
    return out


def evaluate(pr, reviews, roles):
    """The state of a submission's pull request.

    `pr`: {number, state 'open'|'closed', merged, draft, author, head} (head = 40-hex commit);
    `reviews`: [{id, user, state, commit_id}] in GitHub's (chronological) order; `roles`: a valid
    roles file. Returns a dict with the state, what counted and what is missing (for the UI and
    the confirmation key); nothing is decided from anything but these records.
    """
    author, head = pr['author'].lower(), pr['head']
    required = roles['required_reviews']
    reviewers, coordinators = _people(roles, 'reviewers'), _people(roles, 'coordinators')
    team = reviewers | coordinators | _people(roles, 'maintainers')
    latest = latest_decisive(reviews)
    approved_now, stale, blocking, objections, ignored = set(), [], [], [], []
    for login, r in sorted(latest.items()):
        if login == author:
            ignored.append({'login': r['user'], 'reason': 'author'})
            continue
        if r['state'] == 'CHANGES_REQUESTED':
            # In a public repository anyone may "request changes"; only the team's blocks (R08:
            # the coordinator weighs the others' objections).
            (blocking if login in team else objections).append({'login': r['user'], 'commit': r['commit_id'], 'review': r['id']})
        elif r['state'] == 'APPROVED':
            if r['commit_id'] == head:
                approved_now.add(login)
            else:
                stale.append({'login': r['user'], 'commit': r['commit_id'], 'review': r['id']})
    for login in sorted(approved_now - reviewers - coordinators):
        ignored.append({'login': latest[login]['user'], 'reason': 'not a reviewer'})
    # A coordinator counts as the coordinator or as a reviewer, never as both (independence).
    coordinator, counted = None, sorted(approved_now & reviewers)
    for c in sorted(approved_now & coordinators):
        others = sorted((approved_now & reviewers) - {c})
        if len(others) >= required:
            coordinator, counted = c, others
            break
    if coordinator is None and approved_now & coordinators:
        c = sorted(approved_now & coordinators)[0]
        coordinator, counted = c, sorted((approved_now & reviewers) - {c})
    ready = coordinator is not None and len(counted) >= required and not blocking
    commented = any(r['user'].lower() != author for r in reviews)
    if pr['merged']:
        state = 'PUBLISHED'
    elif pr['state'] == 'closed':
        state = 'WITHDRAWN'
    elif blocking:
        state = 'CHANGES_REQUESTED'
    elif ready:
        state = 'READY_FOR_PUBLICATION'
    elif commented:
        state = 'IN_REVIEW'
    else:
        state = 'SUBMITTED'
    name = {x.lower(): x for x in (r['user'] for r in reviews)}
    return {'state': state, 'number': pr['number'], 'head': head, 'draft': bool(pr['draft']), 'author': pr['author'],
            'ready': ready, 'reviewers': [name[x] for x in counted], 'coordinator': name.get(coordinator) if coordinator else None,
            'missing': {'reviewers': max(0, required - len(counted)), 'coordinator': coordinator is None},
            'stale': stale, 'blocking': blocking, 'objections': objections, 'ignored': ignored, 'required_reviews': required}
