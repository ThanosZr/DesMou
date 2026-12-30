"""Full layouts and a revision-pinned review against an in-memory GitHub transport."""
import base64
import hashlib
import json
from pathlib import Path
import tempfile
import unittest
from urllib.parse import urlsplit, unquote

from desmou.api.focus import Focus, file_path
from desmou.api.workflow import WorkflowAPI, Problem
from desmou.workflow import model, key
from desmou.workflow.auth import Credentials, MemoryStore


class MockGit:
    repo_id = 'example/solutions'

    def __init__(self):
        self.private = True
        self.refs = {'main': 'a' * 40}
        self.blobs = {}
        self.trees = {self.refs['main']: {}}
        self.commits = dict(self.refs)
        self.commits[self.refs['main']] = self.refs['main']
        self.reviews = []
        self.pr = None
        self.calls = []
        self.rules = dict(schema=model.SCHEMA, coordinators=['lead'], reviewers=['one', 'two'],
                          maintainers=[], solvers=[], required_reviews=2)

    def seed(self, item, data):
        h = key.git_blob_sha(data)
        self.blobs[h] = data
        self.trees['a'*40][file_path(item)] = h
        return h

    def request(self, method, url, body=None, token=None, **kw):
        who = token.split('_')[-1].strip('0')
        url = urlsplit(url)
        path = unquote(url.path)
        self.calls.append((method,path))
        if path == '/user':
            return 200, {'login':who}
        prefix = '/repos/' + self.repo_id
        assert path.startswith(prefix)
        path = path[len(prefix):]
        if not path:
            return 200, dict(full_name=self.repo_id,private=self.private,default_branch='main')
        if path.startswith('/git/ref/heads/'):
            h = self.refs.get(path[15:])
            return (200, {'object':{'sha':h}}) if h else (404,{})
        if path.startswith('/git/trees/'):
            tree = self.commits[path.split('/')[-1]]
            return 200, {'sha':tree,'tree':[dict(path=p,type='blob',sha=h,size=len(self.blobs[h]))
                                             for p,h in self.trees[tree].items()]}
        if path.startswith('/contents/'):
            if path != '/contents/.desmou/roles.json' or not self.rules:
                return 404,{}
            return 200, dict(encoding='base64',content=base64.b64encode(json.dumps(self.rules).encode()).decode())
        if path.startswith('/git/blobs/'):
            raw = self.blobs[path.split('/')[-1]]
            return 200,dict(encoding='base64',content=base64.b64encode(raw).decode(),size=len(raw))
        if path == '/git/blobs':
            data = base64.b64decode(body['content'])
            blob = key.git_blob_sha(data)
            self.blobs[blob] = data
            return 201,dict(sha=blob)
        if path.startswith('/git/commits/'):
            h = path.split('/')[-1]
            return 200,dict(sha=h,tree=dict(sha=self.commits[h]))
        if path == '/git/trees':
            entries = body['tree']
            assert len(entries)==1
            self.entry = entries[0]
            tree = dict(self.trees[body['base_tree']])
            tree[self.entry['path']] = self.entry['sha']
            h = hashlib.sha1(json.dumps(tree).encode()).hexdigest()
            self.trees[h] = tree
            return 201,dict(sha=h)
        if path == '/git/commits':
            h = hashlib.sha1(json.dumps(body).encode()).hexdigest()
            self.commits[h] = body['tree']
            return 201,dict(sha=h)
        if path == '/git/refs':
            branch=body['ref'].removeprefix('refs/heads/')
            assert branch not in self.refs and branch.startswith('solutions/')
            self.refs[branch] = body['sha']
            return 201,{}
        if path.startswith('/git/refs/heads/'):
            branch = path.removeprefix('/git/refs/heads/')
            assert branch != 'main' and body['force'] is False
            self.refs[branch] = self.pr['head']['sha'] = body['sha']
            return 200,{}
        if path == '/pulls':
            if method == 'GET':
                return 200,[self.pr] if self.pr and self.pr['state']=='open' else []
            branch=body['head']
            assert body['base']=='main'
            self.pr=dict(number=1, title=body['title'],draft=False,state='open',merged=False,user=dict(login=who),
                         head=dict(sha=self.refs[branch],ref=branch,repo={'full_name':self.repo_id}),
                         base=dict(sha=self.refs['main'],ref='main'))
            return 201,self.pr
        if path == '/pulls/1':
            return 200,self.pr
        if path == '/pulls/1/files':
            return 200,[dict(filename=self.entry['path'],sha=self.entry['sha'],status='modified')]
        if path == '/pulls/1/reviews':
            if method == 'GET':
                return 200,self.reviews
            assert body['commit_id']==self.pr['head']['sha']
            state={'APPROVE':'APPROVED','REQUEST_CHANGES':'CHANGES_REQUESTED','COMMENT':'COMMENTED'}[body['event']]
            self.reviews.append(dict(id=len(self.reviews)+1,user=dict(login=who),state=state,body=body['body'],
                                     commit_id=body['commit_id']))
            return 200,{}
        if path == '/pulls/1/merge':
            assert body['sha']==self.pr['head']['sha']
            self.refs['main']=body['sha']
            self.pr.update(merged=True,state='closed')
            return 200,{'merged':True}
        raise AssertionError((method,path))


class FocusTests(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root=Path(tmp.name)
        self.git=MockGit()
        self.api=WorkflowAPI(self.root,credentials=Credentials(MemoryStore()))
        self.api.http=self.git
        self.item='S1-K25'
        self.sha=self.git.seed(self.item,b'First\r\nSecond\r\n')
        p=self.root/file_path(self.item)
        p.parent.mkdir(parents=True)
        p.write_bytes(self.git.blobs[self.sha])
        self.rows={self.item:dict(code='1',title='Example',label='Draft',state='draft',
                                  revision=self.sha,group='',slot='K25',docs=[])}
        (self.root/'index.json').write_text(json.dumps(dict(repo=self.git.repo_id,default='solver',rows=self.rows)))
        self.app=Focus(self.api,self.root)

    def call(self,op,**kw):
        return self.app.handle(dict(op=op,**kw))

    def login(self,who):
        token='ghp_'+'0'*24+who
        self.assertEqual(self.call('token',token=token)['login'],who)

    def preview(self,text='Changed\n',**kw):
        return self.call('preview',item=self.item,sha=self.sha,text=text,**kw)

    def send(self,text='Changed\n',**kw):
        return self.call('send',ticket=self.preview(text,**kw)['ticket'],text=text)['head']

    def test_offline_drafts_and_preferences(self):
        self.assertEqual(self.call('start')['settings']['preset'],'solver')
        self.call('settings',preset='custom',compact=True,tools=['papers','docs'],list=True)
        self.call('draft',item=self.item,sha=self.sha,text='Local only')
        self.app=Focus(self.api,self.root)
        self.assertEqual(self.call('start')['settings']['tools'],['papers','docs'])
        self.assertEqual(self.call('read',item=self.item)['draft']['text'],'Local only')
        self.assertRaises(Problem,self.call,'read',item='../private')
        self.assertRaises(Problem,self.call,'document',item=self.item,part=-1,page=0)
        self.assertRaises(Problem,self.preview,'First\nSecond\n')
        self.assertEqual(self.git.calls,[])

    def test_study_pages_and_integrity_without_duplicate_pdf(self):
        self.app.load()
        sha='1'*40+'2'*24
        page=b'one page'
        folder=self.root/'previews'/sha
        folder.mkdir(parents=True)
        path=folder/'1.webp'
        path.write_bytes(page)
        self.app.rows[self.item]['docs']=[dict(sha=sha, pagesOnly=True, label='Study copy',
                                              answer=False, pages=[hashlib.sha256(page).hexdigest()])]
        self.assertTrue(self.call('start')['rows'][0]['docs'][0]['pagesOnly'])
        self.assertEqual(self.call('document', item=self.item, part=0, page=1), ('image/webp',page))
        self.assertRaises(Problem, self.call, 'document',item=self.item, part=0, page=0)
        path.write_bytes(b'changed')
        self.assertRaises(Problem, self.call, 'document',item=self.item, part=0, page=1)
        self.assertEqual(self.git.calls, [])

    def test_pins_are_local_and_limited_to_the_collection(self):
        self.assertEqual(self.call('start')['pins'], [])
        for _ in range(2):
            self.assertEqual(self.call('pin', item=self.item, on=True)['pins'], [self.item])
        self.assertEqual(self.call('start')['pins'], [self.item])
        self.assertRaises(Problem, self.call, 'pin', item='../outside', on=True)
        self.assertRaises(Problem, self.call, 'pin', item=self.item, on='false')
        self.assertEqual(self.call('pin', item=self.item, on=False)['pins'], [])

    def test_preview_private_destination_and_stale_base(self):
        self.login('solver')
        t=self.preview()['ticket']
        self.assertRaises(Problem,self.call,'send',ticket=t,text='Other')
        self.git.private=False
        self.assertRaises(Problem,self.call,'send',ticket=t,text='Changed\n')
        self.git.private=True
        self.git.seed(self.item,b'New')
        self.assertRaises(Problem,self.call,'send',ticket=t,text='Changed\n')
        self.assertFalse(any(m!='GET' for m,p in self.git.calls))

    def test_send_does_not_clear_a_newer_draft_from_a_second_window(self):
        self.login('solver')
        text = 'Changed\n'
        self.call('draft', item=self.item, text=text, sha=self.sha)
        ticket = self.preview(text)['ticket']
        other = Focus(self.api, self.root)
        other.handle(dict(op='draft', item=self.item, text='Newer edit', sha=self.sha))
        head = self.call('send', ticket=ticket, text=text)['head']
        self.assertEqual(self.call('read', item=self.item)['draft']['text'], 'Newer edit')
        self.assertEqual(self.git.blobs[self.git.entry['sha']], b'Changed\r\n')
        self.call('draft', item=self.item, number=1, text='Revision', sha=self.sha, head=head)
        self.send('Revision', number=1, head=head)
        self.assertIsNone(self.call('read', item=self.item, number=1)['draft'])
        self.assertEqual(self.call('read', item=self.item)['draft']['text'], 'Newer edit')

    def test_only_the_exact_submitted_draft_is_cleared(self):
        self.login('solver')
        self.call('draft', item=self.item, text='Changed\n', sha=self.sha)
        self.send()
        self.assertIsNone(self.call('read', item=self.item)['draft'])

    def test_connection_reports_only_current_role_and_revision(self):
        self.login('one')
        status = self.call('connect')
        self.assertEqual(status['base'], self.git.refs['main'])
        self.assertEqual(status['assigned'], ['reviewers'])
        self.assertEqual(status['required'], 2)
        self.assertIsNone(status['canPush'])
        self.git.rules = None
        self.assertFalse(self.call('connect')['roles'])
        self.assertEqual(self.call('connect')['assigned'], [])
        self.assertFalse(any(m != 'GET' for m, p in self.git.calls))

    def test_roles_absent_and_author_review(self):
        self.git.rules=None
        self.login('solver')
        head=self.send()
        self.assertIsNone(self.call('detail',number=1)['evaluation'])
        self.assertRaises(Problem,self.call,'review',number=1,head=head,event='APPROVE',body='')
        self.login('one')
        self.call('review',number=1,head=head,event='COMMENT',body='Comment')
        self.assertRaises(Problem,self.call,'merge',number=1,head=head)

    def test_full_review(self):
        self.login('solver')
        first=self.send()
        self.assertEqual(self.git.blobs[self.git.entry['sha']],b'Changed\r\n')
        self.assertEqual(self.call('queue')['list'][0]['item'],self.item)
        def review(who,head,event='APPROVE'):
            self.login(who)
            return self.call('review',number=1,head=head,event=event,body='Check')
        review('one',first)
        review('two',first,'REQUEST_CHANGES')
        self.assertEqual(self.call('detail',number=1)['evaluation']['state'],'CHANGES_REQUESTED')
        self.login('solver')
        second=self.send('Revised\n',number=1,head=first)
        self.assertNotEqual(first,second)
        self.assertRaises(Problem,review,'two',first)
        review('two',second)
        self.login('lead')
        self.assertRaises(Problem,self.call,'merge',number=1,head=second)
        review('one',second)
        review('lead',second)
        self.assertTrue(self.call('detail',number=1)['evaluation']['ready'])
        self.assertRaises(Problem,self.call,'merge',number=1,head=first)
        self.call('merge',number=1,head=second)
        self.assertEqual(self.call('update')['updates'],[self.item])
        self.app=Focus(self.api,self.root)
        self.assertEqual(self.call('read',item=self.item)['text'],'Revised\r\n')
        self.assertEqual((self.root/file_path(self.item)).read_bytes(),b'First\r\nSecond\r\n')

