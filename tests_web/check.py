"""Offline release acceptance: python tests_web/check.py [--browser path] [--screenshots]."""
import argparse
import csv
import json
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
URL = (ROOT / 'web/index.html').as_uri()
DATA = json.loads((ROOT / 'outputs/dashboard.json').read_text(encoding='utf-8'))
V2 = json.loads((ROOT / 'outputs/v2.json').read_text(encoding='utf-8'))
base, shift = V2['scenarios']
args = argparse.ArgumentParser()
args.add_argument('--browser', help='Local Chromium binary (defaults to Playwright Chromium)')
args.add_argument('--screenshots', action='store_true')
options = args.parse_args()
preview = ROOT / 'tests_web/previews'


def cash(value):
    return '₡' + f'{value:,}'.replace(',', '.')


def check(browser, width, height):
    context = browser.new_context(viewport={'width': width, 'height': height}, accept_downloads=True, offline=True, reduced_motion="reduce")
    page = context.new_page()
    page.set_default_timeout(3500)
    errors = []
    page.on('pageerror', lambda exc: errors.append(str(exc)))
    page.on('console', lambda msg: errors.append(msg.text) if msg.type == 'error' else None)
    page.on('request', lambda req: errors.append(req.url) if req.url.startswith(('http:', 'https:')) else None)
    page.goto(URL)
    page.wait_for_selector('#trend svg')
    assert page.evaluate('JSON.parse(document.getElementById("data").textContent)') == DATA
    assert page.evaluate('Array.from(document.images).every(i => i.closest("[hidden]") || i.naturalWidth>0)')
    page.evaluate('document.fonts.ready')
    assert page.evaluate('JSON.parse(document.getElementById("v2").textContent)') == V2
    def download_csv(selector):
        with page.expect_download() as download:
            page.click(selector)
        return list(csv.DictReader(download.value.path().read_text(encoding='utf-8-sig').splitlines()))

    def inspect(view):
        assert page.evaluate('document.documentElement.scrollWidth <= innerWidth'), (width, view)
        assert not errors, errors
        if options.screenshots and width in [1440, 390] and view in ('resumen','escenarios'):
            preview.mkdir(exist_ok=True)
            page.screenshot(path=preview / f'{view}-{width}.png',full_page=width>1000)
            page.screenshot(path=preview / f'{view}-{width}-viewport.png')
        elif options.screenshots and width == 1440:
            page.screenshot(path=preview / f'{view}.png',full_page=True)
    def move(view):
        page.click(f'nav a[href="#{view}"]')
        page.wait_for_selector('#'+view)
        inspect(view)
    inspect('resumen')
    assert page.inner_text('#saving') == cash(base['savings_vs_challenger_crc'])
    assert cash(base['savings_vs_challenger_crc']) in page.inner_text('#readout')
    page.click('#help')
    page.click('#accept')
    assert not page.is_visible('#detail')
    page.select_option('#against','peak')
    assert cash(next(m['savings_crc'] for m in DATA['models'] if m['id']=='boost')) in page.inner_text('#methodHint')
    page.select_option('#against','thermal_value')
    page.click('[data-mode="day"]')
    page.locator('#trend').press('Home')
    assert cash(base['daily'][0]['savings_crc']) in page.inner_text('#readout')
    page.locator('#trend').press('ArrowRight')
    assert page.get_attribute('#trend','aria-valuenow') == '2'
    page.click('summary')
    assert page.is_visible('#explain')
    move('escenarios')
    assert page.inner_text('#whatIf') == cash(base['savings_vs_challenger_crc'])
    page.select_option('#cap','30')
    r = base['capacity'][-1]
    assert cash(r['savings_crc']) == page.inner_text('#whatIf')
    page.select_option('#recovery','0.25')
    page.select_option('#fee','8000')
    savings = (r['captured_value_crc']-r['challenger_captured_value_crc'])//4-12000*base['days']
    assert cash(savings) == page.inner_text('#whatIf')
    assert cash(base['uninspected_loss_crc']+r['inspections']*8000-r['challenger_captured_value_crc']//4) in page.inner_text('#whatDelta')
    page.locator('#slider').press('Home')
    assert page.input_value('#cap') == '1'
    page.click('#reset')
    assert cash(base['savings_vs_challenger_crc']) == page.inner_text('#whatIf')
    assert page.input_value('#cap') == str(DATA['assumptions']['capacity'])
    move('cola')
    assert page.locator('#queue tr').count()==10
    page.click('#next')
    assert base['queue'][10]['lot'] in page.inner_text('#queue')
    page.click('#prev')
    first = base['queue'][0]
    page.locator('#queue button').first.press('Enter')
    assert first['lot'] in page.inner_text('#detailTitle') and cash(first['benefit_crc']) in page.inner_text('#detail')
    page.keyboard.press('Escape')
    assert page.evaluate('document.activeElement.textContent') == first['lot']
    assert len(download_csv('#download')) == len(base['queue'])
    page.select_option('#hub',first['hub'])
    page.select_option('#state','yes')
    chosen = [r for r in base['queue'] if r['hub']==first['hub'] and r['selected']]
    assert page.locator('#queue tr').count()==len(chosen)
    rows = download_csv('#download')
    assert [r['lot'] for r in rows] == [r['lot'] for r in chosen]
    assert all(int(r['rank'])==e['rank'] and int(r['benefit_crc'])==e['benefit_crc'] for r,e in zip(rows,chosen))
    page.fill('#search','nonexistent')
    assert page.is_visible('#empty') and page.is_disabled('#download')
    page.click('#clear')
    page.fill('#search',first['lot'].lower())
    assert page.locator('#queue tr').count()==1
    move('modelos')
    assert page.locator('#modelRows tr').count()==len(base['policies']) and page.is_visible('#prPlot svg')
    page.select_option('#periodChoice','shift')
    assert not page.is_visible('#prPlot') and page.is_visible('#shiftNote')
    comparison = download_csv('#compareCSV')
    assert [int(m['cost_crc']) for m in comparison]==[m['cost_crc'] for m in shift['policies']]
    assert all(m['scenario']=='shift' and m['start']==shift['start'] and m['end']==shift['end'] for m in comparison)
    move('calidad')
    assert not page.is_visible('#periodLabel')
    issues = download_csv('#exceptions')
    assert all(o['scenario']=='intake' and o['date']==V2['quality']['date'] for o in issues)
    assert [o['lot'] for o in issues] == [o['lot'] for o in V2['quality']['cases']]
    page.go_back()
    page.wait_for_selector('#modelos')
    page.click('nav a[href="#resumen"]')
    page.wait_for_selector('#resumen')
    assert page.inner_text('#saving') == cash(shift['savings_vs_challenger_crc'])
    page.click('.primary')
    page.wait_for_selector('#cola')
    rows = download_csv('#download')
    assert len(rows)==DATA['assumptions']['capacity'] and all(r['scenario']=='shift' and r['date']==shift['end'] for r in rows)
    assert [r['lot'] for r in rows]==[o['lot'] for o in shift['queue'] if o['selected']]
    assert not errors, errors
    context.close()
    print(f'PASS {width}×{height}: data, charts, navigation, sensitivity, filters, empty state, CSV, no overflow / network / console errors')


with sync_playwright() as pw:
    browser = pw.chromium.launch(executable_path=options.browser, args=['--disable-dev-shm-usage'])
    for w,h in ((1440,960), (390,844), (768,1024), (320,675)):
        check(browser,w,h)
    browser.close()
