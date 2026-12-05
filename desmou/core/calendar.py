"""Google Calendar's own «new event» page, filled in from the planner (USER D293, D294, P3 (a)).

The page never chooses an address: it sends a title and a start, and only this module builds the
link, always to `https://calendar.google.com/calendar/render` with `action=TEMPLATE`, the title and the
dates, nothing else. The person sees what is sent before the click (the button's own words) and
nothing is saved until he saves it on Google's page. No account, no token, nothing read back. The
calendar file of the same plan (.ics, for any calendar) is made in the page (web/planner.js)."""
import datetime
import re
from urllib.parse import urlencode

HOST = 'calendar.google.com'
BASE = 'https://calendar.google.com/calendar/render'
START = re.compile(r'(\d{4})-(\d{2})-(\d{2})(?:T([01]\d|2[0-3]):([0-5]\d))?')
MAX_TITLE = 200


def calendar_link(title, start, hours=3):
    """The address of Google's page for one event: `start` 'YYYY-MM-DD' (all day) or
    'YYYY-MM-DDTHH:MM' (a floating local time, `hours` long, 1 to 12); ValueError for anything else."""
    if type(title) is not str or any(ord(c) < 32 or ord(c) == 127 for c in title):
        raise ValueError('title')
    title = title.strip()
    if not 0 < len(title) <= MAX_TITLE:
        raise ValueError('title')
    if type(hours) is not int or isinstance(hours, bool) or not 1 <= hours <= 12:
        raise ValueError('hours')
    m = START.fullmatch(start) if type(start) is str else None
    if m is None:
        raise ValueError('start')
    day = datetime.date(int(m.group(1)), int(m.group(2)), int(m.group(3)))  # ValueError for 2027-02-30
    if m.group(4) is None:
        dates = '%s/%s' % (day.strftime('%Y%m%d'), (day + datetime.timedelta(days=1)).strftime('%Y%m%d'))
    else:
        begin = datetime.datetime(day.year, day.month, day.day, int(m.group(4)), int(m.group(5)))
        dates = '%s/%s' % (begin.strftime('%Y%m%dT%H%M%S'), (begin + datetime.timedelta(hours=hours)).strftime('%Y%m%dT%H%M%S'))
    return BASE + '?' + urlencode({'action': 'TEMPLATE', 'text': title, 'dates': dates})
