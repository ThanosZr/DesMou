"""Offline visual lifecycle smoke; software/GPU availability is reported honestly."""
from tools.e2e_engine import launch as launch_engine  # USER D257: chromium, firefox or webkit
import json
import tempfile
from pathlib import Path
from tools.browser_e2e import running_server, tool


def main():
    from playwright.sync_api import sync_playwright, expect
    with tempfile.TemporaryDirectory(prefix='desmou-sky-e2e-') as root, sync_playwright() as pw, running_server(Path(root).resolve()) as server:
        browser=launch_engine(pw)
        try:
            context=browser.new_context(viewport={'width':1280,'height':800},reduced_motion='reduce');page=context.new_page();errors=[];foreign=[]
            page.on('pageerror',lambda _:errors.append(True));page.on('request',lambda r:foreign.append(True) if not r.url.startswith(server.origin+'/') else None)
            page.goto(server.origin+'/#'+server.secret+':en');expect(page.locator('.hero-card')).to_be_visible()
            # D346: the sky is a poster in CSS at once (never an empty box, never a blur), and a 2D canvas fades in over it with its first picture.
            # (the home is drawn again several times while the program starts: the page's own hero is asked each time, never a handle that
            # a redraw has taken out of the page)
            poster=page.evaluate("()=>getComputedStyle(document.querySelector('.hero')).backgroundImage.includes('gradient')")
            assert poster, 'the poster is there before the canvas'
            expect(page.locator('.hero.sky-live .sky-clouds')).to_have_count(1,timeout=8000)
            page.wait_for_timeout(1900)  # the fade lasts 1.6 s
            result=page.evaluate("()=>{const e=document.querySelector('.hero');const c=e.querySelector('canvas.sky-clouds');return {live:e.classList.contains('sky-live'),fallback:getComputedStyle(e).backgroundImage.includes('gradient'),canvas:c?.width||0,rendered:c?.dataset.rendered==='true',opacity:c?+getComputedStyle(c).opacity:0,filter:getComputedStyle(e).filter+getComputedStyle(c).filter}}")
            assert result['fallback'] and result['live'] and result['canvas']>0 and result['rendered'] and result['opacity']>0.95, result
            assert 'blur' not in result['filter'], result
            # Dusk for the dark themes (the three depths), the day for light: the poster and the canvas follow the theme.
            tops={}
            for theme in ('light','dim','dark','black'):
                page.evaluate("t=>{document.documentElement.dataset.theme=t}",theme)
                page.wait_for_timeout(250)
                tops[theme]=page.locator('.hero').evaluate("e=>getComputedStyle(e).getPropertyValue('--poster')")
            assert tops['light']!=tops['dark']==tops['dim']==tops['black'], tops
            page.evaluate("t=>{document.documentElement.dataset.theme=t}",'system')
            # A redraw of the home takes the sky over: the same canvas, already live, nothing restarts (D346).
            page.evaluate("()=>{window.__sky=document.querySelector('canvas.sky-clouds')}")
            tool(page,'#static').click();expect(page.locator('#static')).to_have_attribute('aria-pressed','true')
            kept=page.evaluate("()=>{const e=document.querySelector('.hero');const c=e.querySelector('canvas.sky-clouds');return {same:c===window.__sky,live:e.classList.contains('sky-live'),opacity:+getComputedStyle(c).opacity}}")
            assert kept['same'] and kept['live'] and kept['opacity']>0.95, kept
            page.locator('#help').click();expect(page.locator('.hero')).to_have_count(0)
            page.locator('#home').click();expect(page.locator('.hero-card')).to_be_visible()
            assert not errors and not foreign
            print(json.dumps({'sky_ui':'passed','canvas_live':result['live'],'css_poster':result['fallback'],'reduced_motion':True,'external_requests':0}))
        finally:browser.close()


if __name__=='__main__':main()
