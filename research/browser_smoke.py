"""Optional browser smoke test. Requires Playwright and Chromium; not runtime dependencies."""
from pathlib import Path
import tempfile
import threading
import os
from playwright.sync_api import sync_playwright
from vincent.server import make_server


def run():
    with tempfile.TemporaryDirectory() as d, make_server(0,Path(d)/'browser.sqlite3') as server:
        thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
        try:
            with sync_playwright() as p:
                browser=p.chromium.launch(executable_path=os.environ.get('CHROMIUM_PATH') or None,headless=True,args=['--no-sandbox'])
                page=browser.new_page(viewport={'width':1440,'height':960})
                errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
                page.goto(f'http://127.0.0.1:{server.server_port}/')
                page.wait_for_function("localStorage.getItem('vincent-session') !== null")
                page.get_by_role('button',name='The mountain shortcut').click()
                page.get_by_text('Conditional alternative: 40 minutes.',exact=False).wait_for()
                page.get_by_role('button',name='Why?',exact=True).click()
                page.get_by_text('I work backward from the original goal',exact=False).wait_for()
                page.reload();page.get_by_text('I work backward from the original goal',exact=False).wait_for()
                page.locator('#message').fill('confirm: Use mountain trail (hypothetical)')
                page.get_by_role('button',name='Send ↑').click()
                page.get_by_text('Best available modeled plan: 40 minutes.',exact=False).wait_for()
                page.get_by_role('button',name='New conversation').click()
                page.wait_for_function("document.querySelectorAll('.message').length === 0")
                page.get_by_role('button',name='Repurpose a resource').click()
                page.get_by_text('Best available modeled plan: 17 minutes.',exact=False).wait_for()
                page.get_by_role('button',name='Discover a new alternative').click()
                page.get_by_text('Conditional alternative: 17 minutes.',exact=False).wait_for()
                page.locator('#message').fill('observe: reuse strip drawer no')
                page.get_by_role('button',name='Send ↑').click()
                page.get_by_text('1 surviving rules',exact=False).wait_for()
                page.screenshot(path='research/browser-preview.png',full_page=True)
                page.set_viewport_size({'width':390,'height':844})
                assert page.evaluate('document.documentElement.scrollWidth <= innerWidth'), 'Mobile horizontal overflow'
                assert not errors,errors
                browser.close()
                print('PASS: example, follow-up, reload persistence, explicit status update, new session, second example, discovery, observation, mobile layout, no JS exceptions')
        finally:server.shutdown();thread.join(timeout=5)

if __name__=='__main__':run()
