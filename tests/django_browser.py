import os
from pathlib import Path
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).resolve().parents[1]
with sync_playwright() as p:
    browser=p.chromium.launch()
    page=browser.new_page(viewport={'width':1440,'height':900})
    errors=[]
    page.on('pageerror',lambda e:errors.append(str(e)))
    def login(user):
        page.goto('http://127.0.0.1:8766/login/')
        page.locator('[name=username]').fill(user)
        page.locator('[name=password]').fill('Browser-test-only-123!')
        page.locator('button[type=submit]').click()
        page.wait_for_url('http://127.0.0.1:8766/')
    def logout():
        page.locator('form[action="/logout/"] button').click()
        page.wait_for_url('**/login/')
    login('browser19-employee')
    page.goto('http://127.0.0.1:8766/?new=1')
    f=page.locator('#raise')
    f.locator('[name=title]').fill('Browser19 hardware issue')
    f.locator('[name=description]').fill('Synthetic')
    f.locator('[name=team]').select_option(label='Browser19 team')
    f.locator('[name=category]').select_option(label='Hardware')
    f.locator('[name=spec_device_type]').fill('Desktop')
    f.locator('[name=spec_model_number]').fill('MODEL19')
    f.locator('[name=spec_location]').fill('Synthetic ward')
    f.locator('button[type=submit]').click()
    page.get_by_text('Browser19 hardware issue',exact=True).wait_for()
    logout()
    login('browser19-agent')
    page.locator('article').filter(has_text='Browser19 hardware issue').get_by_role('link',name='Open ticket').click()
    page.locator('#milestone [value=attend]').click()
    page.locator('#milestone [value=attend]').wait_for()
    page.wait_for_function("document.querySelector('#milestone [value=attend]').disabled")
    page.locator('#reply [name=status]').select_option('hold')
    page.locator('#reply [name=reply]').fill('Awaiting vendor')
    page.locator('#reply button[type=submit]').click()
    page.get_by_text('On hold · Normal',exact=True).wait_for()
    page.screenshot(path=str(ROOT/'browser-artifacts'/'django-ticket.png'),full_page=True)
    logout()
    login('browser19-head')
    page.goto('http://127.0.0.1:8766/analytics/')
    page.get_by_role('heading',name='Pending tickets & complaint trends').wait_for()
    page.screenshot(path=str(ROOT/'browser-artifacts'/'django-analytics.png'),full_page=True)
    assert not errors, errors
    browser.close()
