"""Bounded server-authoritative ownership for actual desktop app windows."""
import copy
import hmac
import secrets
import threading
import time

from desmou.core.docking import default_layout, validate, integer, fields, document_ref, require


def checked_view(view):
    layout = default_layout()
    layout['views'] = [view]
    layout['groups'][0] = {'tabs': [view['id']], 'active': view['id']}
    layout['active_view'] = view['id']
    validate(layout)
    require(view['visible'] and view['kind'] in ('course', 'document'))
    return copy.deepcopy(view)


def checked_geometry(value):
    fields(value, 'x y width height')
    require(integer(value['x'], -32768, 32768) and integer(value['y'], -32768, 32768))
    require(integer(value['width'], 320, 8192) and integer(value['height'], 240, 8192))
    return dict(value)


class NativeWindows:
    def __init__(self, launch=None, clock=time.monotonic):
        self.launch, self.clock = launch, clock
        self.lock = threading.RLock()
        self.records = {}

    @staticmethod
    def public(record):
        return copy.deepcopy({key: record[key] for key in ('view', 'geometry', 'state', 'drag', 'focus', 'open', 'return_requested')})

    def create(self, payload):
        fields(payload, 'view geometry lang')
        view = checked_view(payload['view']); geometry = checked_geometry(payload['geometry'])
        require(payload['lang'] in ('en', 'el'))
        with self.lock:
            if self.launch is None: raise OSError('desktop host unavailable')
            if view['id'] in self.records or len(self.records) >= 4: raise OverflowError('window limit')
            record = {'view': view, 'geometry': geometry, 'lang': payload['lang'], 'state': 'opening',
                      'ticket': secrets.token_hex(16), 'claimed': None, 'token': None, 'drag': secrets.token_hex(16),
                      'focus': 0, 'open': None, 'return_requested': False, 'deadline': self.clock()+20, 'host': None}
            self.records[view['id']] = record
            try:
                record['host'] = self.launch(record['ticket'], geometry)
            except BaseException:
                self.records.pop(view['id'], None)
                raise
            return self.public(record)

    def _refresh(self, record):
        if (record['state'] == 'opening' and self.clock() > record['deadline']) or record['host'].exited():
            record['state'] = 'closed'
            record['token'] = record['ticket'] = None

    def can_claim(self, ticket):
        with self.lock:
            for record in self.records.values():
                self._refresh(record)
                if record['state'] == 'opening' and record['ticket'] and hmac.compare_digest(ticket, record['ticket']):
                    return True
                if record['claimed'] and hmac.compare_digest(ticket, record['claimed']):
                    # D080: the ticket was on the host's command line; a second claim means
                    # another process holds it, so the window loses its capability.
                    record['state'] = 'closed'; record['token'] = None
                    return False
            return False

    def claim(self, ticket):
        with self.lock:
            for record in self.records.values():
                self._refresh(record)
                if record['state'] == 'opening' and record['ticket'] and hmac.compare_digest(ticket, record['ticket']):
                    record['claimed'] = ticket
                    record['ticket'] = None; record['token'] = secrets.token_hex(32); record['state'] = 'active'
                    return {**self.public(record), 'session': record['token'], 'lang': record['lang']}
            raise KeyError('invalid window claim')

    def auth(self, token):
        with self.lock:
            for record in self.records.values():
                self._refresh(record)
                if record['state'] == 'active' and record['token'] and hmac.compare_digest(token, record['token']):
                    return record
            return None

    def active(self, record):
        with self.lock:
            self._refresh(record)
            return self.records.get(record['view']['id']) is record and record['state'] == 'active'

    def own_state(self, record):
        with self.lock:
            if not self.active(record): raise KeyError('closed window')
            return self.public(record)

    def update(self, record, data):
        fields(data, 'view geometry')
        with self.lock:
            if not self.active(record): raise KeyError('closed window')
            fields(data['view'], 'id page zoom year period')
            view = checked_view({**record['view'], **data['view']})
            require(view['id'] == record['view']['id'])
            record['view'] = view; record['geometry'] = checked_geometry(data['geometry'])
            return self.public(record)

    def list(self):
        with self.lock:
            for record in self.records.values(): self._refresh(record)
            return {'supported': self.launch is not None, 'windows': [self.public(record) for record in self.records.values()]}

    def focus(self, ident):
        with self.lock:
            record = self.records[ident]
            if record['state'] == 'active': record['focus'] += 1
            return self.public(record)

    def request_open(self, record, ref):
        document_ref(ref)
        with self.lock:
            if not self.active(record) or record['view']['kind'] != 'course': raise ValueError('not a course window')
            record['open'] = copy.deepcopy(ref)

    def consume_open(self, ident):
        with self.lock:
            record = self.records[ident]; ref = record['open']; record['open'] = None
            return ref

    def request_return(self, ident, drag=None):
        """Ask the owner to flush its latest view state before relinquishing it."""
        with self.lock:
            record = self.records[ident]
            self._refresh(record)
            if drag is not None and (not isinstance(drag, str) or not hmac.compare_digest(record['drag'], drag)):
                raise ValueError('invalid dock transfer')
            if record['state'] == 'active':
                record['return_requested'] = True
            return self.public(record)

    def close(self, ident, drag=None):
        with self.lock:
            record = self.records[ident]
            if drag is not None and not hmac.compare_digest(record['drag'], drag): raise ValueError('invalid dock transfer')
            self.records.pop(ident); record['token'] = record['ticket'] = None; record['state'] = 'closed'
            result = self.public(record)
        record['host'].close()
        return result

    def return_child(self, record, state):
        with self.lock:
            self.update(record, state)
            record['state'] = 'closed'; record['token'] = record['ticket'] = None
        # Main will reclaim the record and close the process after reading the final state.

    def shutdown(self):
        with self.lock: ids = list(self.records)
        for ident in ids:
            try: self.close(ident)
            except KeyError: pass
