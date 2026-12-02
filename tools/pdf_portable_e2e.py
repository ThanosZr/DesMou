"""Offline real Chromium + authenticated production PDF route on Windows/macOS."""
from tools.e2e_engine import launch as launch_engine  # USER D257: chromium, firefox or webkit
import json
import platform
import tempfile
from pathlib import Path

from tools.browser_e2e import running_server
from tools.pdf_e2e import run_pdf


def seed(root):
    # Kept for existing callers; the shared synthetic snapshot lives in tools.synthetic_cache.
    from tools.synthetic_cache import seed as synthetic_seed
    return synthetic_seed(root)


def main():
    from playwright.sync_api import sync_playwright
    with tempfile.TemporaryDirectory(prefix='desmou-portable-e2e-') as root, sync_playwright() as pw:
        root = Path(root).resolve(strict=True)  # canonicalize trusted OS temporary directory
        refs = seed(root)
        browser = launch_engine(pw, chromium_sandbox=True)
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
