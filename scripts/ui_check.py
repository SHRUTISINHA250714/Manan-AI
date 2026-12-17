"""Drive both demo journeys in headless Edge at several widths.
Checks horizontal overflow and console errors on every screen, saves screenshots to tools/shots/."""
import pathlib
import sys

from playwright.sync_api import sync_playwright

import os
URL = os.environ.get('MANAN_URL', 'http://localhost:5173/')
SHOTS = pathlib.Path(__file__).parent / 'shots'
SHOTS.mkdir(exist_ok=True)
WIDTHS = [int(w) for w in sys.argv[1:]] or [360, 390, 768, 1024, 1440]
problems: list[str] = []


def check(page, label):
    over = page.evaluate('document.documentElement.scrollWidth - window.innerWidth')
    if over > 0:
        problems.append(f'{label}: page overflows sideways by {over}px')


def wait_idle(page):
    page.wait_for_function("""() => {
        const b = [...document.querySelectorAll('button')].find(x => x.textContent.includes('Play next'));
        return document.body.innerText.includes('Your learning summary') || (b && !b.disabled);
    }""", timeout=20000)


def journey(page, persona, w, shoot_at):
    page.goto(URL)
    page.wait_for_selector('text=Find where your thinking changed')
    page.wait_for_timeout(400)
    check(page, f'{w} home')
    if persona == 'confused':
        page.screenshot(path=SHOTS / f'{w}-01-home.png', full_page=w >= 768)
    page.get_by_role('button', name=f'{persona.capitalize()} student (simulated)').click()
    page.wait_for_selector('text=Check what I read')
    check(page, f'{w} {persona} confirm')
    page.screenshot(path=SHOTS / f'{w}-{persona}-02-confirm.png', full_page=w >= 768)
    for turn in range(1, 16):
        page.get_by_role('button', name='Play next (simulated student)').click()
        wait_idle(page)
        page.wait_for_timeout(350)
        check(page, f'{w} {persona} turn {turn}')
        if turn in shoot_at:
            page.screenshot(path=SHOTS / f'{w}-{persona}-turn{turn:02d}.png', full_page=w >= 768)
        if page.get_by_text('Your learning summary').count():
            break
    page.wait_for_selector('text=Your learning summary')
    page.wait_for_timeout(400)
    check(page, f'{w} {persona} summary')
    page.screenshot(path=SHOTS / f'{w}-{persona}-99-summary.png', full_page=w >= 768)


with sync_playwright() as p:
    browser = p.chromium.launch(channel='msedge', headless=True)
    for w in WIDTHS:
        ctx = browser.new_context(viewport={'width': w, 'height': 860 if w >= 1024 else 780})
        page = ctx.new_page()
        page.on('console', lambda m, w=w: m.type == 'error' and problems.append(f'{w} console: {m.text}'))
        page.on('pageerror', lambda e, w=w: problems.append(f'{w} page error: {e}'))
        journey(page, 'quick', w, shoot_at={1, 2, 3, 4})
        journey(page, 'confused', w, shoot_at={2, 4, 6, 9})
        page.goto(URL)
        page.get_by_role('button', name='Upload my working').click()
        page.wait_for_selector('text=Upload your working')
        check(page, f'{w} upload')
        page.screenshot(path=SHOTS / f'{w}-03-upload.png', full_page=w >= 768)
        ctx.close()
    browser.close()

print('problems:', *problems, sep='\n  ') if problems else print('no problems found')
