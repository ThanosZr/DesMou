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
