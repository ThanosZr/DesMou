import http.server
import json
from pathlib import Path
import tempfile
import threading
import unittest
from desmou.sync import PublicTransport, PublicCache, SyncService, IntegrityError, Unavailable, git_hash


class Context:
    def __init__(self):
        self.cancel = False
        self.waits = []
    def checkpoint(self, progress=None):
        if self.cancel:
            raise InterruptedError()
    def wait(self, delay):
        self.waits.append(delay)
        self.checkpoint()
    def commit(self, action):
        self.checkpoint()
        action()


class Wire(unittest.TestCase):
    def setUp(self):
        self.calls = []
        self.responses = []
        owner = self
        class Handler(http.server.BaseHTTPRequestHandler):
            def do_GET(self):
                owner.calls.append((self.path, self.headers.get('If-None-Match'), self.headers.get('Authorization')))
                status, body, headers = owner.responses.pop(0)
                self.send_response(status)
                for k,v in headers.items():
                    self.send_header(k,v)
                self.end_headers()
                self.wfile.write(body)
            def log_message(self,*args):
                pass
        self.server = http.server.ThreadingHTTPServer(('127.0.0.1',0), Handler)
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()
        self.url = 'http://127.0.0.1:'+str(self.server.server_port)
        self.t = PublicTransport(timeout=0.5, attempts=2)
        self.ctx = Context()
    def tearDown(self):
        self.server.shutdown()
        self.server.server_close()
        self.thread.join()
    def test_conditional_and_no_credentials(self):
        self.responses.extend([(200,b'abc',{'ETag':'"v1"'}),(304,b'',{})])
        self.assertEqual(self.t._get(self.url,self.ctx),(b'abc','"v1"'))
        self.assertEqual(self.t._get(self.url,self.ctx,'"v1"'),(None,'"v1"'))
        self.assertEqual(self.calls,[('/',None,None),('/','"v1"',None)])
    def test_rate_limit_retry_and_recovery(self):
        self.responses.extend([(429,b'',{'Retry-After':'2'}),(200,b'ok',{})])
        self.assertEqual(self.t._get(self.url,self.ctx)[0],b'ok')
        self.assertEqual(self.ctx.waits,[2])
    def test_long_rate_limit(self):
        self.responses.append((403,b'',{'Retry-After':'120'}))
        with self.assertRaises(Unavailable): self.t._get(self.url,self.ctx)
        self.assertEqual(len(self.calls),1)
    def test_interrupted_response(self):
        self.responses.extend([(200,b'x',{'Content-Length':'4'})]*2)
        with self.assertRaises(Unavailable): self.t._get(self.url,self.ctx)
        self.responses.append((200,b'good',{'Content-Length':'4'}))
        self.assertEqual(self.t._get(self.url,self.ctx)[0],b'good')
    def test_redirect_blocked(self):
        self.responses.append((302,b'',{'Location':self.url+'/elsewhere'}))
        with self.assertRaises(Unavailable): self.t._get(self.url,self.ctx)
        self.assertEqual(len(self.calls),1)
    def test_size_limit(self):
        self.responses.append((200,b'abc',{}))
        with self.assertRaises(IntegrityError): self.t._get(self.url,self.ctx,limit=2)
    def test_cancel_before_request(self):
        self.ctx.cancel=True
        with self.assertRaises(InterruptedError): self.t._get(self.url,self.ctx)
        self.assertEqual(self.calls,[])
    def test_blob_checksum_mismatch_wire(self):
        self.responses.append((200,b'bad',{'Content-Length':'3'}))
        read=self.t._get
        self.t._get=lambda url,ctx,**kw: read(self.url,ctx,**kw)
        entry={'path':'data.csv','size':3,'type':'blob','sha':git_hash(b'yes')}
        with self.assertRaises(IntegrityError): self.t.blob('atlas','a'*40,entry,self.ctx)
    def test_truncated_tree_expansion(self):
        root='a'*40; child='b'*40
        def item(sha,truncated,entries):
            return (200,json.dumps({'sha':sha,'truncated':truncated,'tree':entries}).encode(),{})
        self.responses.extend([item(root,True,[]),item(root,False,[{'path':'demo','sha':child,'type':'tree','mode':'040000'}]),item(child,False,[{'path':'test.pdf','sha':git_hash(b'x'),'type':'blob','mode':'100644','size':1}])])
        read=self.t._get
        self.t._get=lambda url,ctx,**kw: read(self.url+'/'+url.split('/')[-1],ctx,**kw)
        entries=self.t.tree('mplas',root,self.ctx)
        self.assertEqual([e['path'] for e in entries],['demo','demo/test.pdf'])
        self.assertEqual(len(self.calls),3)
    def test_cancel_running_http_read(self):
        from desmou.workers.scheduler import Scheduler, TERMINAL
        import time
        started=threading.Event(); release=threading.Event()
        class Slow(http.server.BaseHTTPRequestHandler):
            def do_GET(self):
                self.send_response(200); self.send_header('Content-Length','131072'); self.end_headers()
                self.wfile.write(b'x'*65536); self.wfile.flush(); started.set()
                release.wait(2)
                try: self.wfile.write(b'y'*65536)
                except OSError: pass
            def log_message(self,*args): pass
        server=http.server.ThreadingHTTPServer(('127.0.0.1',0),Slow)
        thread=threading.Thread(target=server.serve_forever,daemon=True); thread.start()
        url='http://127.0.0.1:'+str(server.server_port)
        scheduler=Scheduler({'read':lambda payload,ctx: {'size':len(self.t._get(url,ctx)[0])}})
        try:
            key=scheduler.submit('read','wire',1,{})
            self.assertTrue(started.wait(2))
            self.assertEqual(scheduler.cancel(key)['state'],'cancelling')
            release.set()
            deadline=time.monotonic()+2
            while scheduler.status(key)['state'] not in TERMINAL and time.monotonic()<deadline: time.sleep(.01)
            result=scheduler.status(key)
            self.assertEqual(result['state'],'cancelled'); self.assertIsNone(result['result'])
        finally:
            release.set(); scheduler.close(); server.shutdown(); server.server_close(); thread.join()
    def test_network_failure(self):
        self.server.shutdown()
        self.server.server_close()
        with self.assertRaises(Unavailable): self.t._get(self.url,self.ctx)


class Cache(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.cache = PublicCache(self.root)
        self.ctx = Context()
    def test_dedup_and_corruption(self):
        data=b'synthetic'; sha=git_hash(data)
        self.assertEqual(self.cache.put(sha,data,self.ctx),data)
        self.cache.put(sha,data,self.ctx)
        with self.cache.db() as db:
            self.assertEqual(db.execute('SELECT count(*) FROM blobs').fetchone()[0],1)
            db.execute('UPDATE blobs SET data=?',(b'bad',))
        with self.assertRaises(IntegrityError): self.cache.get(sha)
    def test_mismatch_never_written(self):
        sha=git_hash(b'good')
        with self.assertRaises(IntegrityError): self.cache.put(sha,b'bad',self.ctx)
        self.assertIsNone(self.cache.get(sha))
    def test_cancel_publish_and_restart(self):
        first=self.cache.publish(None,{'revision':1},self.ctx)
        self.ctx.cancel=True
        with self.assertRaises(InterruptedError): self.cache.publish(first,{'revision':2},self.ctx)
        reopened=PublicCache(self.root)
        self.assertEqual(reopened.head(),(first,{'revision':1}))
        self.ctx.cancel=False
        second=reopened.publish(first,{'revision':2},self.ctx)
        self.assertEqual(reopened.snapshot(first),{'revision':1})
        self.assertEqual(reopened.head()[0],second)
        with self.assertRaises(IntegrityError): reopened.publish(first,{'revision':3},self.ctx)
    def test_private_isolation(self):
        private=self.root/'private'; private.mkdir()
        f=private/'sentinel.txt'; f.write_bytes(b'synthetic private')
        self.cache.publish(None,{'revision':1},self.ctx)
        self.assertEqual(f.read_bytes(),b'synthetic private')
        self.assertFalse((self.root/'portable').exists())
        self.assertFalse((self.root/'community').exists())
    def test_manifest_corruption(self):
        self.cache.publish(None,{'revision':1},self.ctx)
        with self.cache.db() as db: db.execute('UPDATE snapshots SET data=?',('{}',))
        with self.assertRaises(IntegrityError): self.cache.head()

class CommitBoundary(unittest.TestCase):
    def test_cancel_after_commit_is_not_cancelled(self):
        from desmou.workers.scheduler import Scheduler
        import time
        committed = threading.Event()
        release = threading.Event()
        def handler(payload, ctx):
            ctx.commit(committed.set)
            release.wait(2)
            return {'committed':True}
        scheduler = Scheduler({'commit-test':handler})
        self.addCleanup(scheduler.close)
        self.addCleanup(release.set)
        job = scheduler.submit('commit-test','source',1,{})
        self.assertTrue(committed.wait(2))
        self.assertEqual(scheduler.cancel(job)['state'],'running')
        release.set()
        deadline = time.monotonic()+2
        while scheduler.status(job)['state']=='running' and time.monotonic()<deadline: time.sleep(.01)
        self.assertEqual(scheduler.status(job)['state'],'succeeded')

class Service(unittest.TestCase):
    def test_incremental_selective_and_offline(self):
        # Synthetic transport; actual source reconciliation is exercised separately in CI.
        from types import SimpleNamespace
        from desmou.sync import SOURCES
        artifact = {'path':'1o_Εξάμηνο/Demo/2026/KΑΝ/demo.pdf','type':'blob','size':3,'sha':git_hash(b'pdf')}
        class Transport:
            def __init__(self): self.calls=[]; self.revision=1; self.offline=False
            def head(self, kind, ctx, etag=None):
                if self.offline: raise Unavailable('offline')
                tag=str(self.revision if kind=='atlas' else 1)
                if etag==tag: return None
                return {'commit':tag*40,'tree':tag*40,'etag':tag}
            def tree(self, kind, tree, ctx):
                self.calls.append(('tree',kind))
                if kind=='mplas': return [artifact]
                data=(kind+tree[0]).encode()
                return [{'path':SOURCES[kind][1],'type':'blob','size':len(data),'sha':git_hash(data)}]
            def blob(self, kind, commit, entry, ctx):
                self.calls.append(('blob',kind))
                return b'pdf' if kind=='mplas' else (kind+commit[0]).encode()
        class SyntheticService(SyncService):
            def catalogue(self, manifest):
                return SimpleNamespace(courses={}), [], [], [SimpleNamespace(path=artifact['path'])], []
        with tempfile.TemporaryDirectory() as root:
            t=Transport(); service=SyntheticService(root,t); ctx=Context()
            first=service.sync({},ctx)['snapshot']
            self.assertNotIn(('blob','mplas'),t.calls)
            self.assertIsNone(service.cache.get(artifact['sha']))
            t.calls.clear()
            self.assertEqual(service.sync({},ctx)['snapshot'],first)
            self.assertEqual(t.calls,[])
            t.revision=2
            second=service.sync({},ctx)['snapshot']
            self.assertNotEqual(first,second)
            self.assertEqual(t.calls,[('tree','atlas'),('blob','atlas')])
            self.assertEqual(service.cache.snapshot(first)['atlas']['commit'],'1'*40)
            selection={'snapshot':first,'path':artifact['path']}
            service.download(selection,ctx)
            self.assertEqual(service.cache.get(artifact['sha']),b'pdf')
            t.calls.clear()
            service.download(selection,ctx)
            self.assertEqual(t.calls,[])
            with self.assertRaises(ValueError): service.download({'snapshot':first,'path':'other'},ctx)
            t.offline=True
            with self.assertRaisesRegex(Unavailable, 'offline'):
                service.sync({},ctx,allow_offline=False)
            self.assertEqual(service.cache.head()[0],second)
            self.assertEqual(service.sync({},ctx),{'snapshot':second,'offline':True})
            self.assertEqual(service.download(selection,ctx)['size'],3)


class Probe(unittest.TestCase):
    def test_second_read_keeps_transport_reason_and_fails_on_integrity(self):
        import contextlib
        import io
        from unittest.mock import patch
        from tools import live_sync
        first = {'offline':False, 'courses':2, 'exams':3}
        with patch.object(live_sync, 'SyncService') as factory:
            service = factory.return_value
            service.transport.rate_limit_reset = None
            service.transport.failure = 'http_429_rate_limited'
            for args, code in [([], 3), (['--annotate-unavailable'], 0)]:
                service.sync.side_effect = [first, Unavailable('rate limit')]
                with contextlib.redirect_stdout(io.StringIO()) as out:
                    self.assertEqual(live_sync.main(args), code)
                self.assertEqual(json.loads(out.getvalue().splitlines()[0])['live_public_read'], 'unavailable')
                self.assertIn('http_429_rate_limited', out.getvalue())
                self.assertNotIn('passed', out.getvalue())
                self.assertFalse(service.sync.call_args.kwargs['allow_offline'])
            service.sync.side_effect = [first, IntegrityError('bad tree')]
            with self.assertRaises(IntegrityError):
                live_sync.main(['--annotate-unavailable'])
            service.sync.side_effect = [first, {'offline':True}]
            with self.assertRaisesRegex(RuntimeError, 'incremental live sync'):
                live_sync.main(['--annotate-unavailable'])


class Api(unittest.TestCase):
    def test_explicit_jobs_and_session_boundary(self):
        from http.client import HTTPConnection
        from desmou.api.server import Server
        from unittest.mock import patch
        import time
        calls=[]
        def handler(payload, ctx):
            calls.append(payload)
            return {'ok':True}
        with patch('desmou.api.server.public_handlers',return_value={'public-sync':handler,'public-download':handler}):
            server=Server()
        thread=threading.Thread(target=server.serve_forever,daemon=True); thread.start()
        try:
            def request(path,payload,authorized=True):
                conn=HTTPConnection('127.0.0.1',server.server_port,timeout=3)
                headers={'Content-Type':'application/json','Origin':server.origin}
                if authorized: headers['X-DesMou-Session']=server.secret
                try:
                    conn.request('POST',path,json.dumps(payload),headers)
                    r=conn.getresponse(); return r.status,json.loads(r.read())
                finally: conn.close()
            self.assertEqual(calls,[])
            self.assertEqual(request('/api/public-sync',{'revision':1},False)[0],403)
            self.assertEqual(request('/api/public-sync',{'revision':1,'notes':'synthetic'})[0],400)
            self.assertEqual(request('/api/public-download',{'snapshot':'a'*64,'path':'../private'})[0],400)
            status,result=request('/api/public-sync',{'revision':1}); self.assertEqual(status,202)
            key=result['id']; deadline=time.monotonic()+2
            while server.scheduler.status(key)['state'] not in {'succeeded','failed','cancelled','timed_out','stale'} and time.monotonic()<deadline: time.sleep(.01)
            self.assertEqual(server.scheduler.status(key)['state'],'succeeded')
            self.assertEqual(calls,[{}])
            status,result=request('/api/public-download',{'snapshot':'a'*64,'path':'demo.pdf'}); self.assertEqual(status,202)
            key=result['id']; deadline=time.monotonic()+2
            while server.scheduler.status(key)['state'] not in {'succeeded','failed','cancelled','timed_out','stale'} and time.monotonic()<deadline: time.sleep(.01)
            self.assertEqual(server.scheduler.status(key)['state'],'succeeded')
            self.assertEqual(calls[-1],{'snapshot':'a'*64,'path':'demo.pdf'})
        finally:
            server.shutdown(); server.server_close(); server.scheduler.close(); thread.join()


if __name__ == '__main__': unittest.main()
