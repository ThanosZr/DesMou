"""Offline real Chromium + authenticated production PDF route on Windows/macOS."""
import json
import platform
import tempfile
from pathlib import Path

from desmou.sync import PublicCache, SOURCES, git_hash
from tools.browser_e2e import running_server
from tools.pdf_e2e import run_pdf, seed_pdf


def seed(root):
    class Context:
        def checkpoint(self): pass
        def commit(self, action): action()
    ctx = Context()
    cache = PublicCache(root)
    manifest = {kind: {'commit': 'a'*40, 'tree': 'b'*40, 'etag': None, 'entries': []}
                for kind in SOURCES}
    flow = 'const RAW = ' + chr(96) + '\n#A|Demo\n3.4.1234.6|Demo\n' + chr(96) + ';'
    atlas = 'period_id,source_year,date,time,course,source_title,semester,category,flow,note,source_id,source_page,source_cell_id,source_date,source_time,date_status\n'
    atlas += 'winter,2027,18/01/2027,08:30,Demo,Demo,6,A,A,,demo,1,c1,,,inferred-year\n'
    for kind, value in [('flow', flow), ('atlas', atlas)]:
        data = value.encode()
        sha = git_hash(data)
        cache.put(sha, data, ctx)
        manifest[kind]['entries'] = [{'path': SOURCES[kind][1], 'type': 'blob',
            'mode': '100644', 'sha': sha, 'size': len(data)}]
    cache.publish(None, manifest, ctx)
    return seed_pdf(root)


def main():
    from playwright.sync_api import sync_playwright
    with tempfile.TemporaryDirectory(prefix='desmou-portable-e2e-') as root, sync_playwright() as pw:
        root = Path(root).resolve(strict=True)  # canonicalize trusted OS temporary directory
        refs = seed(root)
        browser = pw.chromium.launch(headless=True, chromium_sandbox=True)
        try:
            with running_server(root) as server:
                result = run_pdf(browser, server, refs)
            layout = result.pop('layout')
            with running_server(root) as server:
                restart = run_pdf(browser, server, refs, layout)
            print(json.dumps({'portable_pdf_browser': 'passed', 'platform': platform.platform(),
                'browser': browser.version, 'restart': restart, **result}))
        finally:
            browser.close()


if __name__ == '__main__': main()
