"""Two real browser pages against one synthetic workspace. No remote writes."""
import json
import os
from pathlib import Path
import subprocess
import tempfile
from unittest.mock import patch

from desmou.workflow.auth import Credentials, MemoryStore
from tools.browser_e2e import running_server
from tools.doctools_e2e import seed_documents
from tools.fake_github import FakeGitHub
from tools.study_e2e import REPO, PATH, BODY
from tools.synthetic_cache import seed, offline_public_sources


def run():
    fake = FakeGitHub().start()
    try:
        fake.add_repo(REPO, 'Owner')
        fake.put_file(REPO, PATH, BODY.encode(), 'Owner')
        with tempfile.TemporaryDirectory() as root, offline_public_sources(), patch.dict(
                os.environ, DESMOU_GITHUB_TEST_BASE=fake.base):
            seed(root, courses_panel='popup')
            with running_server(root) as server:
                server.workflow.credentials = Credentials(MemoryStore())
                server.workflow.set_config({'value': {'repo': REPO, 'client_id': 'Iv23liFAKEFAKEFAKE00',
                                                       'app': '', 'window': 'browser', 'keep_signin': False},
                                            'expected': None})
                _, _, tex = seed_documents(server)
                exam = server.workflow.published()['exams'][0]
                subprocess.run(['node', str(Path(__file__).with_suffix('.js'))],
                               input=json.dumps(dict(origin=server.origin, secret=server.secret, exam=exam, tex=tex['id'])),
                               text=True, timeout=100, check=True)
                notes = [d for d in server.documents.list()['documents'] if d['title'] == 'Private study notes']
                assert len(notes) == 1
                saved = server.documents.read({'id': notes[0]['id'], 'path': 'main.md'})['content']
                assert 'revision two' in saved and 'secret-answer' not in saved and 'revision one' not in saved
                assert all(method == 'GET' for method, *_ in fake.calls)
                assert server.documents.files(tex['id'])['cover']['author'] == 'Α. Φοιτητής & Σία'
                print('FAKE repository read only. One current notes copy. LaTeX author persisted.')
    finally:
        fake.stop()


if __name__ == '__main__':
    run()
