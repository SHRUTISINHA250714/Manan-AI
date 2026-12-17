"""New topics in the real UI (headless Edge): each topic's demo students end to end, plus the typed path.
Checks overflow, console errors and KaTeX errors; saves screenshots to tools/shots/."""
import pathlib
import sys

from playwright.sync_api import sync_playwright

import os
URL = os.environ.get('MANAN_URL', 'http://localhost:5173/')
SHOTS = pathlib.Path(__file__).parent / 'shots'
SHOTS.mkdir(exist_ok=True)
WIDTHS = [int(w) for w in sys.argv[1:]] or [390, 1440]
TOPICS = [('quadratic', 'Quadratics'), ('ap', 'AP'), ('coord', 'Coordinates'), ('trig', 'Trigonometry'),
          ('interest', 'Interest (logic errors)'), ('word', 'Word problems (setup)')]
if os.environ.get('ONLY'):
    TOPICS = [t for t in TOPICS if t[0] in os.environ['ONLY'].split(',')]
experiments: list[str] = []
problems: list[str] = []


def check(page, label):
    over = page.evaluate('document.documentElement.scrollWidth - window.innerWidth')
    if over > 0:
        problems.append(f'{label}: overflows sideways by {over}px')
    if page.locator('.katex-error').count():
        problems.append(f'{label}: KaTeX error')


def wait_idle(page):
    page.wait_for_function("""() => {
        const b = [...document.querySelectorAll('button')].find(x => x.textContent.includes('Play next'));
        return document.body.innerText.includes('Your learning summary') || (b && !b.disabled);
    }""", timeout=20000)


def demo(page, w, topic, label, persona):
    page.goto(URL)
    page.wait_for_selector('text=Find where your thinking changed')
    page.get_by_role('radio', name=label).click()
    page.get_by_role('button', name=f'{persona.capitalize()} student (simulated)').click()
    page.wait_for_selector('text=Check what I read')
    check(page, f'{w} {topic} {persona} confirm')
    page.screenshot(path=SHOTS / f'd-{w}-{topic}-{persona}-1-confirm.png', full_page=True)
    turns = 0
    for turn in range(1, 20):
        page.get_by_role('button', name='Play next (simulated student)').click()
        wait_idle(page)
        page.wait_for_timeout(300)
        check(page, f'{w} {topic} {persona} turn {turn}')
        if turn == 3:
            page.screenshot(path=SHOTS / f'd-{w}-{topic}-{persona}-2-lab.png', full_page=w >= 768)
        turns = turn
        if page.locator('[data-role=experiment]').count() and f'{topic} {persona}' not in experiments:
            experiments.append(f'{topic} {persona}')
            page.screenshot(path=SHOTS / f'd-{w}-{topic}-{persona}-exp.png', full_page=w >= 768)
        if page.get_by_text('Your learning summary').count():
            break
    page.wait_for_selector('text=Your learning summary')
    page.wait_for_timeout(300)
    check(page, f'{w} {topic} {persona} summary')
    page.screenshot(path=SHOTS / f'd-{w}-{topic}-{persona}-3-summary.png', full_page=True)
    body = page.inner_text('body')
    want = 'Mastery' if persona == 'quick' else 'teacher'
    if want.lower() not in body.lower():
        problems.append(f'{w} {topic} {persona}: summary missing "{want}"')
    print(f'{w} {topic:9} {persona:8} turns={turns}')


def typed(page, w):
    page.goto(URL)
    page.get_by_role('button', name='Type it instead').click()
    page.wait_for_selector('#typed-question')
    page.get_by_role('button', name='Coordinate geometry').click()
    check(page, f'{w} typed form')
    page.screenshot(path=SHOTS / f'd-{w}-typed-1-form.png', full_page=True)
    page.get_by_role('button', name='Check my working').click()
    page.wait_for_selector('text=Check what I read')
    page.get_by_role('button', name='Confirm steps').click()
    page.wait_for_selector('#tutor-answer', timeout=20000)
    page.wait_for_timeout(400)
    check(page, f'{w} typed lab')
    page.screenshot(path=SHOTS / f'd-{w}-typed-2-lab.png', full_page=w >= 768)
    print(f'{w} typed path ok')


with sync_playwright() as p:
    browser = p.chromium.launch(channel='msedge', headless=True)
    for w in WIDTHS:
        ctx = browser.new_context(viewport={'width': w, 'height': 860 if w >= 1024 else 780})
        page = ctx.new_page()
        page.on('console', lambda m, w=w: m.type == 'error' and problems.append(f'{w} console: {m.text}'))
        page.on('pageerror', lambda e, w=w: problems.append(f'{w} page error: {e}'))
        for topic, label in TOPICS:
            for persona in ('quick', 'confused'):
                demo(page, w, topic, label, persona)
        typed(page, w)
        ctx.close()
    browser.close()

print('experiment cards seen:', experiments)
print('\n'.join(problems) if problems else 'NO PROBLEMS')
