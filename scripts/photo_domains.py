"""Photo test for the new topics: render a question + working per topic, send to /api/analyze (live Gemini),
confirm what was read, and print the diagnosis. Synthetic handwriting-style FONT, not real handwriting.
Usage: python photo_domains.py https://your-app.vercel.app"""
import io
import json
import sys
import urllib.request
import uuid

from PIL import Image, ImageDraw, ImageFont

BASE = sys.argv[1].rstrip('/') + '/api'
CASES = {
    'quadratic': (['Solve x² − 9x + 14 = 0'], ['(x − 7)(x − 2) = 0', 'x = −7 or x = −2']),
    'ap': (['Find the 12th term of the AP 5, 9, 13, ...'], ['a = 5, d = 4', 'a12 = 5 + 12 × 4', 'a12 = 53']),
    'coord': (['Find the distance between (1, 2) and (7, 10)'], ['d = (7 − 1) + (10 − 2)', 'd = 6 + 8', 'd = 14']),
    'trig': (['Evaluate 4 sin 30° cos 60°'], ['= 4 × √3/2 × √3/2', '= 3']),
}


def render(lines, path):
    font = ImageFont.truetype('C:/Windows/Fonts/segoepr.ttf', 50)
    img = Image.new('RGB', (1100, 120 + 100 * len(lines)), 'white')
    d = ImageDraw.Draw(img)
    for i, t in enumerate(lines):
        d.text((50, 50 + i * 100), t, fill=(20, 30, 90), font=font)
    img.save(path)
    buf = io.BytesIO()
    img.save(buf, 'PNG')
    return buf.getvalue()


def post(path, body, ctype, token=None):
    h = {'Content-Type': ctype}
    if token:
        h['X-Manan-State'] = token
    req = urllib.request.Request(BASE + path, data=body, headers=h, method='POST')
    with urllib.request.urlopen(req, timeout=90) as r:
        return json.loads(r.read()), r.headers.get('X-Manan-State', token)


for topic, (ql, wl) in CASES.items():
    q, a = render(ql, f'shots/photo-{topic}-q.png'), render(wl, f'shots/photo-{topic}-a.png')
    b = uuid.uuid4().hex
    body = b''
    for name, data in (('question_image', q), ('attempt_image', a)):
        body += (f'--{b}\r\nContent-Disposition: form-data; name="{name}"; filename="{name}.png"\r\n'
                 'Content-Type: image/png\r\n\r\n').encode() + data + b'\r\n'
    body += f'--{b}--\r\n'.encode()
    try:
        r, tok = post('/analyze', body, f'multipart/form-data; boundary={b}')
    except Exception as e:
        print(f'{topic}: analyze failed: {e}')
        continue
    print(f'\n[{topic}] read question: {r["question"]!r} -> domain {r["domain"]}')
    for s in r['steps']:
        print(f'   {s["confidence"]:.2f}  {s["text"]}')
    u, tok = post('/confirm', json.dumps({'session_id': r['session_id'], 'steps': [s['text'] for s in r['steps']]}).encode(),
                  'application/json', tok)
    print('   first error line:', None if u['first_error'] is None else u['first_error'] + 1,
          '| ledger:', [(h['id'], h['state']) for h in u['ledger']], '| next:', u['move']['type'] if u['move'] else None)
