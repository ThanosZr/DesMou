"""Actual Chromium pop-up lifecycle with real backend; no OS focus claim."""
import json
import platform
import tempfile
from pathlib import Path
from tools.browser_e2e import running_server
from tools.pdf_portable_e2e import seed


def main():
    from playwright.sync_api import sync_playwright, expect
    with tempfile.TemporaryDirectory(prefix='desmou-window-e2e-') as directory, sync_playwright() as pw:
        root=Path(directory).resolve(strict=True); refs=seed(root)
        browser=pw.chromium.launch(headless=True)
        try:
            with running_server(root) as server:
                context=browser.new_context()
                page=context.new_page();page.set_default_timeout(40000)
                page.goto(server.origin+'/#'+server.secret+':en')
                expect(page.locator('#state')).to_have_text('Local cache loaded')
                index=page.evaluate('(path)=>data.courses.findIndex(c=>c.id===data.artifacts.find(a=>a.path===path).course_id)',refs[0]['path'])
                page.locator('#courses button').nth(index).click()
                course=page.locator('#left .panel').get_attribute('data-panel-view')
                page.locator('#left p').filter(has_text='alpha.pdf').get_by_role('button',name='Preview PDF').click()
                expect(page.locator('#left .panel')).to_have_attribute('data-pdf-ready','1:100',timeout=40000)
                document=page.locator('#left .panel').get_attribute('data-panel-view')
                with page.expect_popup() as popup:
                    page.locator('#left [data-dock-action="detach"]').click()
                pdf=popup.value
                expect(pdf.locator('#left .panel')).to_have_attribute('data-panel-view',document)
                expect(pdf.locator('#left .panel')).to_have_attribute('data-pdf-ready','1:100',timeout=40000)
                expect(page.locator('#left .panel')).to_have_attribute('data-panel-view',course)
                with page.expect_popup() as popup:
                    page.locator('#left [data-dock-action="detach"]').click()
                child=popup.value
                expect(child.locator('#left .panel')).to_have_attribute('data-panel-view',course)
                page.locator('#window-menu summary').click()
                expect(page.locator('#window-list [data-window-view="'+document+'"]')).to_contain_text('Separate window')
                expect(page.locator('#window-list [data-window-view="'+course+'"]')).to_contain_text('Separate window')
                pdf.locator('[data-pdf="next"]').click()
                expect(pdf.locator('#left .panel')).to_have_attribute('data-pdf-ready','2:100',timeout=40000)
                pdf.locator('[data-pdf="in"]').click()
                expect(pdf.locator('#left .panel')).to_have_attribute('data-pdf-ready','2:125',timeout=40000)
                page.wait_for_function('(id)=>dockTabs().find(t=>t.id===id).page===2&&dockTabs().find(t=>t.id===id).zoom===125',arg=document)
                page.wait_for_function('()=>!dockDirty&&!dockWriting')
                saved=page.evaluate("api('/api/layout')")
                assert saved['current']['schema_version']==3 and len(saved['current']['floating'])==2
                assert page.evaluate('()=>groups.flatMap(g=>g.tabs).filter(t=>t.detached).length')==2
                pdf.locator('#exit').click()
                expect(page.locator('#left .panel')).to_have_attribute('data-panel-view',document)
                expect(page.locator('#left .panel')).to_have_attribute('data-pdf-ready','2:125',timeout=40000)
                child.close()
                page.wait_for_function('()=>windowRecords.size===0')
                page.wait_for_function('()=>!dockDirty&&!dockWriting')
                assert page.evaluate('()=>dockTabs().every(t=>!t.detached)')
                page.locator('#window-menu summary').click()
                # Popup denied: no ownership change, no loss of view.
                page.evaluate("()=>{window.open=()=>null}")
                page.locator('#left [data-dock-action="detach"]').click()
                assert page.evaluate('()=>windowRecords.size===0')
                assert page.evaluate('(id)=>dockTabs().some(t=>t.id===id)',document)
                context.close()
            # Saved floating placements recover as docked tabs on a new session.
            from desmou.api.layout import LayoutAPI
            service=LayoutAPI(root); current=service.read()
            service.write({'id':'current-layout','expected':current['revision'],'value':saved['current']})
            with running_server(root) as server:
                context=browser.new_context();page=context.new_page()
                page.goto(server.origin+'/#'+server.secret+':en')
                expect(page.locator('#state')).to_have_text('Local cache loaded')
                assert page.evaluate('()=>windowHints.size===2&&windowRecords.size===0')
                assert page.evaluate('(id)=>dockTabs().some(t=>t.id===id&&t.page===2&&t.zoom===125)',document)
                context.close()
            print(json.dumps({'detached_browser':'passed','platform':platform.platform(),'browser':browser.version,
                              'popup_count':2,'independent_view':True,'redock':True,'closed_window_recovery':True,
                              'restart_docked_fallback':True,'popup_denial':True}))
        finally: browser.close()


if __name__=='__main__': main()
