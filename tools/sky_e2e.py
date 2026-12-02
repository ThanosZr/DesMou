"""Offline visual lifecycle smoke; software/GPU availability is reported honestly."""
from tools.e2e_engine import launch as launch_engine  # USER D257: chromium, firefox or webkit
import json
import tempfile
from pathlib import Path
from tools.browser_e2e import running_server


def main():
    from playwright.sync_api import sync_playwright, expect
    with tempfile.TemporaryDirectory(prefix='desmou-sky-e2e-') as root, sync_playwright() as pw, running_server(Path(root).resolve()) as server:
        browser=launch_engine(pw)
        try:
            context=browser.new_context(viewport={'width':1280,'height':800},reduced_motion='reduce');page=context.new_page();errors=[];foreign=[]
            page.on('pageerror',lambda _:errors.append(True));page.on('request',lambda r:foreign.append(True) if not r.url.startswith(server.origin+'/') else None)
            page.goto(server.origin+'/#'+server.secret+':en');expect(page.locator('.hero-card')).to_be_visible();expect(page.locator('#state')).to_contain_text('No validated snapshot')
            page.wait_for_timeout(2400)
            result=page.locator('.hero').evaluate("e=>({gpu:e.classList.contains('sky-gpu'),fallback:getComputedStyle(e).backgroundImage.includes('gradient'),canvas:e.querySelector('canvas')?.width||0,rendered:e.querySelector('canvas')?.dataset.rendered==='true'})")
            assert result['fallback'] and (not result['gpu'] or result['canvas']>0 and result['rendered'])
            page.locator('#static').click();expect(page.locator('#static')).to_have_attribute('aria-pressed','true')
            page.locator('#help').click();expect(page.locator('.hero')).to_have_count(0)
            page.locator('#home').click();expect(page.locator('.hero-card')).to_be_visible()
            assert not errors and not foreign
            print(json.dumps({'sky_ui':'passed','gpu':result['gpu'],'css_fallback':result['fallback'],'reduced_motion':True,'external_requests':0}))
        finally:browser.close()


if __name__=='__main__':main()
