"""Screenshots of the livelier UI and the interest (logic error) topic. Checks for overflow and errors."""
import os
import pathlib

from playwright.sync_api import sync_playwright

URL = os.environ.get('MANAN_URL', 'http://localhost:5173/')
SHOTS = pathlib.Path(__file__).parent / 'shots'
SHOTS.mkdir(exist_ok=True)
ok = True
with sync_playwright() as p:
    b = p.chromium.launch(channel='msedge', headless=True)
    for w, h in [(390, 844), (1440, 900)]:
        page = b.new_page(viewport={'width': w, 'height': h})
        errors = []
        page.on('pageerror', lambda e: errors.append(str(e)))
        page.on('console', lambda m: m.type == 'error' and errors.append(m.text))
        page.goto(URL)
        page.wait_for_timeout(600)
        page.screenshot(path=SHOTS / f'lively-home-{w}.png', full_page=True)
        page.get_by_role('radio', name='Interest (logic errors)').click()
        page.get_by_role('button', name='Confused student (simulated)').click()
        page.get_by_role('button', name='Confirm steps').click()
        page.wait_for_selector('text=may well be right')
        page.wait_for_timeout(500)
        page.screenshot(path=SHOTS / f'lively-probe-{w}.png', full_page=False)
        for _ in range(2):
            page.get_by_role('button', name='Play next').click()
            page.wait_for_timeout(900)
        page.screenshot(path=SHOTS / f'lively-situation-{w}.png', full_page=False)
        ok &= page.get_by_text('Logic error').count() > 0 and page.get_by_text('picture the situation').count() > 0
        for _ in range(12):
            if page.get_by_text('Your learning summary').count():
                break
            page.get_by_role('button', name='Play next').click()
            page.wait_for_timeout(700)
        page.wait_for_selector('text=Your learning summary', timeout=20000)
        page.wait_for_timeout(500)
        page.screenshot(path=SHOTS / f'lively-summary-{w}.png', full_page=True)
        over = page.evaluate('document.documentElement.scrollWidth > window.innerWidth')
        print(w, 'overflow:', over, '| errors:', errors or 'none')
        ok &= not over and not errors
        page.close()
    b.close()
print('RESULT:', 'PASS' if ok else 'FAIL')
