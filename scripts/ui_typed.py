"""A real (non-simulated) student in headless Edge: upload two photos (live Gemini), confirm,
then type every answer. Expects mastery on the DEMO_MODE twin 3(x+4)=21."""
import pathlib

from playwright.sync_api import sync_playwright

HERE = pathlib.Path(__file__).parent
DOCS = HERE.parent / 'docs'
SHOTS = HERE / 'shots'


def send(page, text):
    page.fill('#tutor-answer', text)
    page.get_by_role('button', name='Send answer').click()
    page.wait_for_function("() => !document.querySelector('#tutor-answer') || !document.querySelector('#tutor-answer').disabled")
    page.wait_for_timeout(300)
    msgs = page.locator('text=Tutor').all()
    print(f'  sent {text!r}')


with sync_playwright() as p:
    b = p.chromium.launch(channel='msedge', headless=True)
    page = b.new_page(viewport={'width': 390, 'height': 844})
    errors = []
    page.on('pageerror', lambda e: errors.append(str(e)))
    page.goto('http://localhost:5173/')
    page.get_by_role('button', name='Upload my working').click()
    page.set_input_files('#question-browse', str(DOCS / 'sample-question.png'))
    page.set_input_files('#attempt-browse', str(DOCS / 'sample-working.png'))
    page.wait_for_timeout(300)
    page.screenshot(path=SHOTS / 'typed-01-upload.png', full_page=True)
    page.get_by_role('button', name='Read my working').click()
    page.wait_for_selector('text=Check what I read', timeout=60000)
    page.wait_for_timeout(400)
    print('question field after cleanup:', page.input_value('#question-input'))
    page.screenshot(path=SHOTS / 'typed-02-confirm.png', full_page=True)
    page.get_by_role('button', name='Confirm steps').click()
    page.wait_for_selector('#tutor-answer')
    send(page, 'banana')                  # off topic: asked again, not counted
    send(page, '9')                       # probe: correct value -> slip -> locate
    send(page, '2(x+3)=14')               # copying the line back is rejected
    send(page, '2x + 6 = 14')             # locate correct -> back to the own problem
    send(page, '2x = 8\nx = 4')            # finish own solution -> transfer
    page.wait_for_selector('#transfer-0')
    for i, line in enumerate(['3x + 12 = 21', '3x = 9', 'x = 3']):
        page.fill(f'#transfer-{i}', line)
    page.get_by_role('button', name='4', exact=True).click()
    page.get_by_role('button', name='Check my working').click()
    page.wait_for_selector('#tutor-answer')
    page.screenshot(path=SHOTS / 'typed-03-teachback.png', full_page=False)
    send(page, 'because the 3 multiplies both x and 4')
    page.wait_for_selector('text=Your learning summary', timeout=20000)
    page.wait_for_timeout(500)
    page.screenshot(path=SHOTS / 'typed-04-summary.png', full_page=False)
    print('summary shows mastery:', page.get_by_text('Mastery verified').count() > 0,
          '| simulated badge present:', page.get_by_text('Simulated student').count() > 0)
    print('page errors:', errors or 'none')
    b.close()
