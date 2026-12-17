"""The photo path in the real UI (live Gemini, 2-3 calls): render a question and an attempt in a handwriting
font, upload them, and check the confirm screen shows a crop of the photo beside each line.
The attempt has 2x = 3 where 2x = 8 is right (8 read as 3 is the classic misread), so the Lab should first ask
'did I read line 3 right?' before diagnosing. Screenshots go to tools/shots/."""
import os
import pathlib
import tempfile

from playwright.sync_api import sync_playwright

URL = os.environ.get('MANAN_URL', 'http://localhost:5173/')
SHOTS = pathlib.Path(__file__).parent / 'shots'
SHOTS.mkdir(exist_ok=True)
Q = ['Solve: 2(x + 3) = 14']
A = ['2(x + 3) = 14', '2x + 6 = 14', '2x = 3', 'x = 4']
problems = []


def html(lines):
    rows = ''.join(f'<p>{t}</p>' for t in lines)
    return (f"<html><body style='margin:0;background:#fffef6'><div id=c style='padding:30px 50px;width:800px;"
            f"font:44px \"Segoe Print\",cursive;color:#1b2a6b'>{rows}</div></body></html>")


with sync_playwright() as p:
    b = p.chromium.launch(channel='msedge', headless=True)
    tmp = pathlib.Path(tempfile.mkdtemp())
    pg = b.new_page(viewport={'width': 900, 'height': 700})
    for name, lines in (('q.png', Q), ('a.png', A)):
        pg.set_content(html(lines))
        pg.locator('#c').screenshot(path=tmp / name)
    page = b.new_page(viewport={'width': 1280, 'height': 900})
    page.on('pageerror', lambda e: problems.append(f'page error: {e}'))
    page.on('response', lambda r: '/api/analyze' in r.url and print('analyze ->', r.status, r.text()[:1500]))
    page.goto(URL)
    page.get_by_role('button', name='Upload my working').click()
    page.set_input_files('#question-browse', str(tmp / 'q.png'))
    page.set_input_files('#attempt-browse', str(tmp / 'a.png'))
    page.wait_for_function("[...document.querySelectorAll('button')].some(b => b.textContent.includes('Read my working') && !b.disabled)")
    page.wait_for_timeout(300)
    page.get_by_role('button', name='Read my working').click()
    page.wait_for_selector('text=Reading your handwriting', timeout=5000)
    try:
        page.wait_for_selector('text=Check what I read', timeout=120000)
    except Exception:
        page.screenshot(path=SHOTS / 'photo-0-stuck.png', full_page=True)
        print('STUCK:', page.inner_text('main')[:600])
        raise
    page.wait_for_timeout(800)
    crops = page.locator('[role=img][aria-label^="Your handwriting for line"]').count()
    print('photo crops on the confirm screen:', crops)
    if crops < 3:
        problems.append(f'only {crops} photo crops')
    page.screenshot(path=SHOTS / 'photo-1-confirm.png', full_page=True)
    page.get_by_role('button', name='Confirm steps').click()
    page.wait_for_selector('#tutor-answer', timeout=60000)
    page.wait_for_timeout(800)
    body = page.inner_text('body')
    asked = 'did i read line' in body.lower()
    print('misread question asked:', asked)
    print('tutor said:', page.locator('[data-role=tutor-msg]').last.inner_text()[:300])
    page.screenshot(path=SHOTS / 'photo-2-reread.png', full_page=True)
    if asked:
        page.fill('#tutor-answer', '2x = 8')
        page.get_by_role('button', name='Send answer').click()
        page.wait_for_timeout(6000)
        page.screenshot(path=SHOTS / 'photo-3-after.png', full_page=True)
        print('after retyping:', page.locator('[data-role=tutor-msg]').last.inner_text()[:160])
        if 'did i read line' in page.inner_text('body').lower():
            problems.append('still asking about the line after it was retyped')
    else:
        problems.append('the misread question was not asked')
    b.close()
print('\n'.join(problems) if problems else 'PASS')
