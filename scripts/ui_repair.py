"""Finish-your-own-solution flow in headless Edge (typed entry, no photos needed).

Session 1: 3(2x - 4) + 5 = 19 with two mistakes. Fix line 2, carry on, hit the second mistake,
fix it, finish the student's own solution, then reach the new problem.
Session 2: get stuck while finishing ('I don't know' three times), hand off, open the full solution.
Set MANAN_URL to test a deployment (default http://localhost:5173/)."""
import os
import pathlib

from playwright.sync_api import sync_playwright

URL = os.environ.get('MANAN_URL', 'http://localhost:5173/')
SHOTS = pathlib.Path(__file__).parent / 'shots'
SHOTS.mkdir(exist_ok=True)
Q = '3(2x - 4) + 5 = 19'
WORK = '3(2x - 4) + 5 = 19\n6x - 4 + 5 = 19\n6x + 1 = 19\n6x = 18\nx = 3'


def last_tutor(page):
    return page.locator('p.whitespace-pre-line').filter(has_not=page.locator('.font-mono')).all()[-1].inner_text()


def send(page, text):
    page.fill('#tutor-answer', text)
    page.get_by_role('button', name='Send answer').click()
    page.wait_for_function("() => !document.querySelector('#tutor-answer') || !document.querySelector('#tutor-answer').disabled")
    page.wait_for_timeout(400)
    msg = page.locator('.bg-indigo-50 p.whitespace-pre-line').last.inner_text()
    print(f'  student: {text!r}\n  tutor:   {msg}')
    return msg


def start(page):
    page.goto(URL)
    page.get_by_role('button', name='Type it instead').click()
    page.fill('#typed-question', Q)
    page.fill('#typed-work', WORK)
    page.get_by_role('button', name='Check my working').click()
    page.get_by_role('button', name='Confirm steps').click()
    page.wait_for_selector('#tutor-answer')
    print('  tutor:  ', page.locator('.bg-indigo-50 p.whitespace-pre-line').last.inner_text())


ok = True
with sync_playwright() as p:
    b = p.chromium.launch(channel='msedge', headless=True)
    for w, h in [(390, 844), (1440, 900)]:
        print(f'=== session 1 at {w}px')
        page = b.new_page(viewport={'width': w, 'height': h})
        errors = []
        page.on('pageerror', lambda e: errors.append(str(e)))
        start(page)
        send(page, '9')                                   # probe answered correctly: a slip, rewrite the line
        m = send(page, '6x - 12 + 5 = 19')                # fixed line 2: back to the own problem
        panel = page.get_by_text('Your own solution')
        ok &= panel.count() > 0 and 'line 3' in m
        ok &= page.locator('li.stale-line').count() == 3     # old lines 3-5 shown struck through
        page.screenshot(path=SHOTS / f'repair-01-panel-{w}.png', full_page=False)
        send(page, '6x - 7 = 19')
        m = send(page, '6x = 19 - 7')                     # second mistake: a new diagnosis
        ok &= 'line 4' in m
        ans = page.locator('.bg-indigo-50 p.whitespace-pre-line').last.inner_text()
        # answer the probe 'Solve x + b = c' correctly, then rewrite the line when asked
        import re
        mm = re.search(r'x \+ (\d+) = (\d+)', ans)
        if mm:
            m = send(page, f'x = {int(mm.group(2)) - int(mm.group(1))}')
        for _ in range(4):
            if 'Your own solution' in page.content() and 'line 5' in m:
                break
            m = send(page, '6x = 26')
        m = send(page, 'x = 13/3')
        ok &= page.locator('#transfer-0').count() > 0
        page.screenshot(path=SHOTS / f'repair-02-transfer-{w}.png', full_page=False)
        print('  reached the new problem:', page.locator('#transfer-0').count() > 0, '| page errors:', errors or 'none')
        page.close()

    print('=== session 2: stuck while finishing, then the full solution')
    page = b.new_page(viewport={'width': 1024, 'height': 900})
    errors = []
    page.on('pageerror', lambda e: errors.append(str(e)))
    start(page)
    send(page, '9')
    send(page, '6x - 12 + 5 = 19')
    for _ in range(3):
        page.get_by_role('button', name='I don’t know').click()
        page.wait_for_timeout(700)
    page.wait_for_selector('text=Your learning summary', timeout=20000)
    page.wait_for_timeout(400)
    ok &= page.get_by_text('Your solution so far').count() > 0
    page.get_by_role('button', name='Show me the full solution').click()
    page.wait_for_selector('text=does not count as mastery')
    page.wait_for_timeout(300)
    steps = page.locator('section:has-text("Full worked solution") li').all_inner_texts()
    print('  worked solution:', [s.split('\n')[0] for s in steps])
    ok &= len(steps) >= 4
    page.screenshot(path=SHOTS / 'repair-03-summary.png', full_page=True)
    print('  page errors:', errors or 'none')
    b.close()
print('RESULT:', 'PASS' if ok else 'FAIL')
