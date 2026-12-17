"""Registry contract and authenticated loopback scopes (desktop host mocked)."""
import http.client
import json
import tempfile
import unittest
from pathlib import Path

from tools.browser_e2e import running_server


class Host:
    def __init__(self): self.closed = False
    def exited(self): return self.closed
    def close(self): self.closed = True


class NativeWindowHTTP(unittest.TestCase):
    def test_claim_scope_transfer_and_revoke(self):
        with tempfile.TemporaryDirectory() as temp, running_server(Path(temp).resolve()) as server:
            tickets = []; hosts = []
            def launch(ticket, geometry):
                tickets.append(ticket); host=Host(); hosts.append(host); return host
            server.native_windows.launch = launch
            def req(path, data=None, token=None):
                c = http.client.HTTPConnection('127.0.0.1',server.server_port,timeout=5)
                headers={'Origin':server.origin,'X-DesMou-Session':token or server.secret,'Content-Type':'application/json'}
                try:
                    c.request('GET' if data is None else 'POST',path,None if data is None else json.dumps(data),headers)
                    response=c.getresponse(); return response.status,json.loads(response.read())
                finally: c.close()
            view={'id':'view-1','kind':'course','ref':'synthetic','visible':True,'page':1,'zoom':100,'year':'','period':''}
            geometry={'x':-900,'y':80,'width':900,'height':700}
            self.assertEqual(req('/api/windows/create',{'view':view,'geometry':geometry,'lang':'el'})[0],200)
            self.assertEqual(req('/api/windows/create',{'view':view,'geometry':geometry,'lang':'el'})[0],400)
            status,claim=req('/api/window-claim',{},tickets[0]);self.assertEqual(status,200)
            child=claim['session']; self.assertNotEqual(child,server.secret)
            self.assertEqual(req('/api/window-claim',{},'0'*32)[0],403)  # unknown ticket (replay: test below)
            self.assertEqual(req('/api/layout',token=child)[0],403)
            self.assertEqual(req('/api/shutdown',{},child)[0],403)
            self.assertEqual(req('/api/windows/close',{'id':'view-1'},child)[0],403)
            self.assertEqual(req('/api/catalogue',token=child)[0],200)
            self.assertEqual(req('/api/pdf-preview',{'ref':{},'page':1,'zoom':100},child)[0],403)
            state={'view':{'id':'view-1','page':1,'zoom':100,'year':'2026','period':'winter'},'geometry':geometry}
            self.assertEqual(req('/api/window-state',state,child)[0],200)
            self.assertEqual(req('/api/window-state',{**state,'view':{**state['view'],'id':'wrong'}},child)[0],400)
            self.assertEqual(req('/api/windows/close',{'id':'view-1','drag':'invalid'})[0],400)
            self.assertEqual(req('/api/windows/focus',{'id':'view-1'})[1]['focus'],1)
            self.assertEqual(req('/api/windows/return',{'id':'view-1','drag':'invalid'})[0],400)
            self.assertEqual(req('/api/windows/return',{'id':'view-1'},child)[0],403)
            status,result=req('/api/windows/return',{'id':'view-1','drag':claim['drag']});self.assertEqual(status,200)
            self.assertTrue(result['return_requested']);self.assertFalse(hosts[0].closed)
            self.assertTrue(req('/api/window-self',token=child)[1]['return_requested'])
            final={**state,'view':{**state['view'],'year':'2027'},'geometry':{**geometry,'width':1000}}
            self.assertEqual(req('/api/window-return',final,child)[0],200)
            self.assertEqual(req('/api/window-self',token=child)[0],403)
            self.assertEqual(req('/api/windows')[1]['windows'][0]['view']['year'],'2027')
            self.assertFalse(hosts[0].closed)
            status,result=req('/api/windows/close',{'id':'view-1'});self.assertEqual(status,200)
            self.assertEqual(result['view']['year'],'2027');self.assertEqual(result['geometry']['width'],1000);self.assertTrue(hosts[0].closed)
            self.assertEqual(req('/api/window-self',token=child)[0],403)
            self.assertEqual(req('/api/windows')[1]['windows'],[])

    def test_child_scope_every_route(self):
        """Iteration 08 review R-16: every route of the server with a course and a document
        window token. Only the window routes, the catalogue and the window's own document are
        reachable; everything else is 403 whatever the body."""
        with tempfile.TemporaryDirectory() as temp, running_server(Path(temp).resolve()) as server:
            tickets = []
            server.native_windows.launch = lambda ticket, geometry: (tickets.append(ticket), Host())[1]
            def req(path, data=None, token=None):
                c = http.client.HTTPConnection('127.0.0.1', server.server_port, timeout=5)
                headers = {'Origin': server.origin, 'X-DesMou-Session': token or server.secret, 'Content-Type': 'application/json'}
                try:
                    c.request('GET' if data is None else 'POST', path, None if data is None else json.dumps(data), headers)
                    response = c.getresponse(); response.read(); return response.status
                finally: c.close()
            geometry = {'x': 0, 'y': 0, 'width': 900, 'height': 700}
            own = {'snapshot': 'a' * 64, 'path': 'synthetic/own.pdf', 'blob': 'b' * 40}
            views = [{'id': 'view-1', 'kind': 'course', 'ref': 'synthetic', 'visible': True, 'page': 1, 'zoom': 100, 'year': '', 'period': ''},
                     {'id': 'view-2', 'kind': 'document', 'ref': own, 'visible': True, 'page': 1, 'zoom': 100, 'year': '', 'period': ''}]
            tokens = []
            for view in views:
                self.assertEqual(req('/api/windows/create', {'view': view, 'geometry': geometry, 'lang': 'en'}), 200)
                claim = server.native_windows.claim(tickets[-1]); tokens.append(claim['session'])
            denied_get = ['/api/windows', '/api/status', '/api/layout', '/api/planner', '/api/jobs/' + '0' * 32]
            denied_post = {'/api/windows/create': {'view': views[0], 'geometry': geometry, 'lang': 'en'},
                           '/api/windows/focus': {'id': 'view-1'}, '/api/windows/consume': {'id': 'view-1'},
                           '/api/windows/return': {'id': 'view-1'}, '/api/windows/close': {'id': 'view-1'},
                           '/api/layout': {'id': 'current-layout', 'expected': None, 'value': None},
                           '/api/workflow/study/open': {}, '/api/workflow/study/page': {},
                           '/api/workflow/study/variant': {}, '/api/workflow/study/matches': {},
                           '/api/workflow/study/read': {'id': 'study-' + 'a'*64, 'field': 'attempt'},
                           '/api/workflow/study/edit': {'id': 'study-' + 'a'*64, 'field': 'attempt',
                                                        'expected': 'stale', 'text': 'example'},
                           '/api/workflow/study/reconnect': {},
                           '/api/workflow/study/statement': {},
                           '/api/workflow/study/statement/file': {},
                           '/api/workflow/study/release': {},
                           '/api/workflow/study/recent': {'before': None},
                           '/api/workflow/study/history': {'id': 'study-' + 'a'*64, 'before': None},
                           '/api/planner': {}, '/api/ready': {}, '/api/bootstrap-ready': {},
                           '/api/bootstrap-failed': {'stage': 'layout'}, '/api/shutdown': {},
                           '/api/jobs': {'revision': 1, 'steps': 1}, '/api/public-sync': {'revision': 1},
                           '/api/public-download': {'snapshot': 'a' * 64, 'path': 'x.pdf'},
                           '/api/jobs/' + '0' * 32 + '/cancel': {}, '/api/session-claim': {}, '/api/window-claim': {}}
            for token in tokens:
                for path in denied_get:
                    self.assertEqual(req(path, token=token), 403, path)
                for path, body in denied_post.items():
                    self.assertEqual(req(path, body, token), 403, path)
            self.assertFalse(server.stop.is_set() or server.ready.is_set())
            course, document = tokens
            self.assertEqual(req('/api/catalogue', token=course), 200)
            self.assertEqual(req('/api/window-self', token=document), 200)
            # PDF scope: a course window renders nothing; a document window only its own ref.
            other = {**own, 'path': 'synthetic/other.pdf'}
            self.assertEqual(req('/api/pdf-preview', {'ref': own, 'page': 1, 'zoom': 100}, course), 403)
            self.assertEqual(req('/api/pdf-preview', {'ref': other, 'page': 1, 'zoom': 100}, document), 403)
            self.assertNotEqual(req('/api/pdf-preview', {'ref': own, 'page': 1, 'zoom': 100}, document), 403)  # not cached here: 404
            # window-open is a course window's request to the main window (main decides), not a render.
            self.assertEqual(req('/api/window-open', other, course), 200)
            self.assertEqual(req('/api/window-open', other, document), 400)
            self.assertEqual(server.native_windows.consume_open('view-1'), other)

    def test_bad_view_and_expired_claim(self):
        from desmou.api.native_windows import NativeWindows
        clock=[0];tickets=[]
        def launch(ticket, geometry): tickets.append(ticket);return Host()
        windows=NativeWindows(launch,clock=lambda:clock[0])
        view={'id':'view-1','kind':'planner','ref':None,'visible':True,'page':1,'zoom':100,'year':'','period':''}
        geometry={'x':0,'y':0,'width':900,'height':700}
        with self.assertRaises(ValueError): windows.create({'view':view,'geometry':geometry,'lang':'en'})
        windows.create({'view':{**view,'kind':'course','ref':'demo'},'geometry':geometry,'lang':'en'})
        clock[0]=21;self.assertFalse(windows.can_claim(tickets[0]));self.assertEqual(windows.list()['windows'][0]['state'],'closed')
        windows.shutdown();self.assertFalse(windows.records)

    def test_claim_replay_revokes_the_window(self):
        """D080: the ticket is on the host's command line; a second claim of it means another
        process holds it, so the window's capability is revoked (fail closed)."""
        from desmou.api.native_windows import NativeWindows
        tickets=[];hosts=[]
        def launch(ticket, geometry): tickets.append(ticket);host=Host();hosts.append(host);return host
        windows=NativeWindows(launch)
        view={'id':'view-1','kind':'course','ref':'demo','visible':True,'page':1,'zoom':100,'year':'','period':''}
        windows.create({'view':view,'geometry':{'x':0,'y':0,'width':900,'height':700},'lang':'en'})
        child=windows.claim(tickets[0]);self.assertIsNotNone(windows.auth(child['session']))
        with self.assertRaises(KeyError): windows.claim(tickets[0])
        self.assertIsNotNone(windows.auth(child['session']))  # claim() alone does not revoke; the server asks can_claim first
        self.assertFalse(windows.can_claim(tickets[0]))
        self.assertIsNone(windows.auth(child['session']))
        self.assertEqual(windows.list()['windows'][0]['state'],'closed')
        self.assertEqual(windows.close('view-1')['state'],'closed');self.assertTrue(hosts[0].closed)

    def test_repeated_return_lifecycle_and_window_limit(self):
        from desmou.api.native_windows import NativeWindows
        tickets=[];hosts=[]
        def launch(ticket, geometry):
            tickets.append(ticket);host=Host();hosts.append(host);return host
        windows=NativeWindows(launch)
        geometry={'x':0,'y':0,'width':800,'height':600}
        for iteration in range(25):
            records=[]
            for index in range(4):
                view={'id':f'view-{index}','kind':'course','ref':'demo','visible':True,'page':1,'zoom':100,'year':'','period':''}
                row=windows.create({'view':view,'geometry':geometry,'lang':'en'})
                child=windows.claim(tickets[-1]);records.append((row,child,windows.auth(child['session'])))
            with self.assertRaises(OverflowError):
                windows.create({'view':{**view,'id':'view-5'},'geometry':geometry,'lang':'en'})
            for row,child,record in records:
                ident=row['view']['id'];windows.request_return(ident,child['drag'])
                state={'view':{'id':ident,'page':1,'zoom':100,'year':'2026','period':''},'geometry':geometry}
                windows.return_child(record,state)
                self.assertIsNone(windows.auth(child['session']))
                self.assertEqual(windows.close(ident)['view']['year'],'2026')
            self.assertEqual(windows.list()['windows'],[])
        self.assertEqual(len(hosts),100);self.assertTrue(all(host.closed for host in hosts))
