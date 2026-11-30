"""A PDF handed to Chromium's own viewer, on the person's click (USER D230 (2), D231 (3)).

Offered only when DesMou's sandboxed renderer is missing. The page asks
`POST /api/pdf-external {ref}` (session, the same refs as the preview); the server keeps the
PDF's bytes under a random ticket for a short time and answers its URL, which the page opens in
a window of its own (`GET /pdf-external/<ticket>`: a navigation carries no session header).
Chromium's viewer then parses the PDF inside Chromium's own sandbox, not DesMou's (D176's rule
holds for DesMou's renderer); private comments and SyncTeX are not shown there.

Bounds: at most 4 tickets, each for 5 minutes and at most 4 requests; the newest replace the
oldest. The bytes are the cached, checked PDF (no path, no other file)."""
import secrets
import threading
import time
import re

TTL = 300
MAX_TICKETS = 4
MAX_USES = 4
TICKET = re.compile(r'[A-Za-z0-9_-]{43}')


class ExternalPdfs:
    def __init__(self, clock=time.monotonic):
        self.lock = threading.Lock()
        self.items = {}  # ticket -> [data, name, deadline, uses]
        self.clock = clock

    def _expire(self, now):
        for ticket in [t for t, item in self.items.items() if item[2] <= now or item[3] >= MAX_USES]:
            del self.items[ticket]

    def put(self, data, name):
        ticket = secrets.token_urlsafe(32)
        with self.lock:
            now = self.clock()
            self._expire(now)
            while len(self.items) >= MAX_TICKETS:
                del self.items[next(iter(self.items))]
            self.items[ticket] = [data, name, now + TTL, 0]
        return ticket

    def get(self, ticket):
        if not isinstance(ticket, str) or not TICKET.fullmatch(ticket):
            return None
        with self.lock:
            now = self.clock()
            self._expire(now)
            item = self.items.get(ticket)
            if item is None:
                return None
            item[3] += 1
            return item[0], item[1]


def file_name(ref):
    """A plain file name for Chromium's title bar and its download button."""
    path = ref.get('path') if isinstance(ref, dict) else None
    name = path.rsplit('/', 1)[-1] if isinstance(path, str) else ''
    name = re.sub(r'[\x00-\x1f\x7f"\\/:*?<>|]+', '_', name).strip(' .')[:120]
    return name if name.lower().endswith('.pdf') else 'document.pdf'
