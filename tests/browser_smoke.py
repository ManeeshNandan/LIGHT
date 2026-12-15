import os
from pathlib import Path
from playwright.sync_api import sync_playwright

ROOT=Path(__file__).resolve().parents[1]
with sync_playwright() as p:
    browser=p.chromium.launch()
    for viewport in ({'width':1440,'height':900},{'width':390,'height':844}):
        context=browser.new_context(viewport=viewport)
        page=context.new_page()
        errors=[]
        page.on('pageerror',lambda error:errors.append(str(error)))
        page.goto('http://127.0.0.1:8765/')
        page.locator('#eid').fill('1001')
        page.locator('#loginForm button').click()
        page.locator('#content .chart-panel').first.wait_for()
        assert page.locator('#content .chart-panel').count()>=8
        page.locator('#heroNew').click()
        page.locator('#create [name=title]').fill('Browser smoke test')
        page.locator('#create [name=body]').fill('Fictional browser test')
        page.locator('#create [name=target]').select_option('Helpdesk')
        page.locator('#create button[type=submit],#create button.primary').click()
        page.locator('#list').get_by_text('Browser smoke test',exact=True).wait_for()
        assert not errors, errors
        page.locator('#logout').click()
        page.locator('#eid').fill('9006')
        page.locator('#loginForm button').click()
        row=page.locator('#list article').filter(has_text='Browser smoke test')
        row.get_by_role('button',name='View ticket').click()
        page.locator('#demoAttend').click()
        page.locator('#demoDep [name=owner]').fill('Synthetic vendor')
        page.locator('#demoDep [name=reason]').fill('Inspect device')
        page.locator('#demoDep button').click()
        page.get_by_role('button',name='Complete dependency 1').click()
        page.locator('#reply [name=body]').fill('Private troubleshooting')
        page.locator('#reply [name=internal]').check()
        page.locator('#reply button.primary').click()
        page.locator('#list article').filter(has_text='Browser smoke test').get_by_role('button',name='View ticket').click()
        page.locator('#reply [name=status]').select_option('Resolved')
        page.locator('#reply [name=resolution_reason]').fill('Restored service')
        page.locator('#reply button.primary').click()
        page.locator('#logout').click()
        page.locator('#eid').fill('1001')
        page.locator('#loginForm button').click()
        page.locator('#list article').filter(has_text='Browser smoke test').get_by_role('button',name='View ticket').click()
        assert page.locator('#modal').get_by_text('Private troubleshooting',exact=True).count()==0
        page.locator('#modal').get_by_text('Resolution / closure: Restored service',exact=True).wait_for()
        page.locator('#reply [name=rating]').select_option('5')
        page.locator('#reply button.primary').click()
        page.locator('#list article').filter(has_text='Browser smoke test').get_by_role('button',name='View ticket').click()
        page.locator('#reply [name=reopen]').check()
        page.locator('#reply [name=body]').fill('Problem returned')
        page.locator('#reply button.primary').click()
        page.locator('#list article').filter(has_text='Browser smoke test').get_by_text('Open',exact=True).wait_for()
        assert not errors, errors
        page.screenshot(path=str(ROOT/'browser-artifacts'/('mobile.png' if viewport['width']==390 else 'desktop.png')),full_page=True)
        context.close()
    browser.close()
