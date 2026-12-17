"""Every page at phone and desktop width: home, upload, type, confirm, lab, summary (mastery and handoff).
Fails on horizontal overflow or a console error. Set MANAN_URL for a deployment."""
import os
import pathlib

from playwright.sync_api import sync_playwright

URL = os.environ.get('MANAN_URL', 'http://localhost:5173/')
SHOTS = pathlib.Path(__file__).parent / 'shots'
SHOTS.mkdir(exist_ok=True)
ok = True


def check(page, name, w, errors):
    global ok
    page.wait_for_timeout(700)
    over = page.evaluate('document.documentElement.scrollWidth > window.innerWidth + 1')
    page.screenshot(path=SHOTS / f'tour-{name}-{w}.png', full_page=name in ('home', 'summary-mastered', 'summary-handoff'))
    print(f'  {name:18} overflow={over} errors={errors or "none"}')
    ok &= not over and not errors
    errors.clear()


def play_to_summary(page):
    for _ in range(25):
        if page.get_by_text('Your learning summary').count():
            break
        btn = page.get_by_role('button', name='Play next')
        if btn.count() and btn.is_enabled():
            btn.click()
        page.wait_for_timeout(600)
    page.wait_for_selector('text=Your learning summary', timeout=20000)


with sync_playwright() as p:
    b = p.chromium.launch(channel='msedge', headless=True)
    for w, h in [(390, 844), (1440, 900)]:
        print(f'=== {w}px')
        page = b.new_page(viewport={'width': w, 'height': h})
        errors = []
        page.on('pageerror', lambda e: errors.append(str(e)))
        page.on('console', lambda m: m.type == 'error' and errors.append(m.text))
        page.goto(URL)
        page.evaluate('window.scrollTo(0, document.body.scrollHeight)')      # trigger every scroll reveal
        page.wait_for_timeout(900)
        page.evaluate('window.scrollTo(0, 0)')
        check(page, 'home', w, errors)

        page.get_by_role('button', name='Upload my working').click()
        check(page, 'upload', w, errors)
        page.get_by_role('button', name='Back').click()

        page.get_by_role('button', name='Type it instead').first.click()
        page.wait_for_selector('#typed-question')
        page.get_by_role('button', name='Simple and compound interest').click()
        check(page, 'type', w, errors)
        page.get_by_role('button', name='Check my working').click()
        page.wait_for_selector('text=Check what I read')
        check(page, 'confirm', w, errors)
        page.get_by_role('button', name='Confirm steps').click()
        page.wait_for_selector('#tutor-answer')
        check(page, 'lab', w, errors)
        page.close()

        for persona, name in [('Quick', 'summary-mastered'), ('Confused', 'summary-handoff')]:
            page = b.new_page(viewport={'width': w, 'height': h})
            page.on('pageerror', lambda e: errors.append(str(e)))
            page.on('console', lambda m: m.type == 'error' and errors.append(m.text))
            page.goto(URL)
            page.get_by_role('button', name=f'{persona} student (simulated)').click()
            page.get_by_role('button', name='Confirm steps').click()
            page.wait_for_selector('text=Play next')
            if persona == 'Confused':
                for _ in range(3):
                    page.get_by_role('button', name='Play next').click()
                    page.wait_for_timeout(700)
                check(page, 'lab-teaching', w, errors)
            play_to_summary(page)
            page.evaluate('window.scrollTo(0, document.body.scrollHeight)')
            page.wait_for_timeout(900)
            page.evaluate('window.scrollTo(0, 0)')
            check(page, name, w, errors)
            page.close()
    b.close()
print('RESULT:', 'PASS' if ok else 'FAIL')
