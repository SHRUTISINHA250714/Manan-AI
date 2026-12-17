"""A mistake the rule library does not know, typed in the real UI (live Gemini, 1-2 calls):
x/2 + x/3 = 5 -> 2x/5 = 5 (adds tops and bottoms). The ledger should show an 'AI-proposed · maths-checked' rule,
and the diagnostic question should use fresh numbers. Screenshot: tools/shots/ai-rule.png."""
import os
import pathlib

from playwright.sync_api import sync_playwright

URL = os.environ.get('MANAN_URL', 'http://localhost:5173/')
SHOTS = pathlib.Path(__file__).parent / 'shots'
problems = []
with sync_playwright() as p:
    b = p.chromium.launch(channel='msedge', headless=True)
    page = b.new_page(viewport={'width': 1440, 'height': 900})
    page.on('pageerror', lambda e: problems.append(f'page error: {e}'))
    page.goto(URL)
    page.get_by_role('button', name='Type it instead').click()
    page.fill('#typed-question', 'x/2 + x/3 = 5')
    page.fill('#typed-work', 'x/2 + x/3 = 5\n2x/5 = 5\nx = 12.5')
    page.get_by_role('button', name='Check my working').click()
    page.wait_for_selector('text=Check what I read')
    page.get_by_role('button', name='Confirm steps').click()
    page.wait_for_selector('#tutor-answer', timeout=60000)
    page.wait_for_timeout(1000)
    body = page.inner_text('body')
    badge = 'AI-proposed' in body
    print('AI-proposed rule in the ledger:', badge)
    print('tutor:', page.locator('[data-role=tutor-msg]').last.inner_text()[:200])
    page.screenshot(path=SHOTS / 'ai-rule.png', full_page=True)
    if not badge:
        problems.append('no AI-proposed rule (Gemini may be unavailable: see the backend log)')
    b.close()
print('\n'.join(problems) if problems else 'PASS')
