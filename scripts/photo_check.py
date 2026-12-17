"""Render a question image and a working image, then send both through /api/analyze (live Gemini).
This is a synthetic, typed-looking image, not real handwriting. Usage: python photo_check.py [base_url]"""
import io
import json
import sys
import urllib.request
import uuid

from PIL import Image, ImageDraw, ImageFont

BASE = sys.argv[1] if len(sys.argv) > 1 else 'http://localhost:5173/api'


def render(lines, path=None):
    try:
        font = ImageFont.truetype('C:/Windows/Fonts/segoepr.ttf', 54)      # Segoe Print: handwriting-like
    except OSError:
        font = ImageFont.truetype('C:/Windows/Fonts/arial.ttf', 54)
    img = Image.new('RGB', (900, 120 + 100 * len(lines)), 'white')
    d = ImageDraw.Draw(img)
    for i, t in enumerate(lines):
        d.text((60, 50 + i * 100), t, fill=(20, 30, 90), font=font)
    buf = io.BytesIO()
    img.save(buf, 'PNG')
    if path:
        img.save(path)
    return buf.getvalue()


def multipart(files):
    b = uuid.uuid4().hex
    body = b''
    for name, data in files.items():
        body += (f'--{b}\r\nContent-Disposition: form-data; name="{name}"; filename="{name}.png"\r\n'
                 f'Content-Type: image/png\r\n\r\n').encode() + data + b'\r\n'
    return body + f'--{b}--\r\n'.encode(), f'multipart/form-data; boundary={b}'


q = render(['Solve: 2(x + 3) = 14'], sys.argv[2] if len(sys.argv) > 2 else None)
a = render(['2(x + 3) = 14', '2x + 3 = 14', '2x = 11', 'x = 5.5'], sys.argv[3] if len(sys.argv) > 3 else None)
body, ctype = multipart({'question_image': q, 'attempt_image': a})
req = urllib.request.Request(BASE + '/analyze', data=body, headers={'Content-Type': ctype}, method='POST')
try:
    with urllib.request.urlopen(req, timeout=60) as r:
        out = json.loads(r.read())
except urllib.error.HTTPError as e:
    print('HTTP', e.code, e.read().decode()[:400])
    sys.exit(1)
print('needs_retake:', out['needs_retake'], '| question:', out['question'])
for s in out['steps']:
    print(f"  line {s['idx'] + 1}: {s['text']!r:20} confidence {s['confidence']}")
if out['session_id']:
    u = json.loads(urllib.request.urlopen(urllib.request.Request(
        BASE + '/confirm', data=json.dumps({'session_id': out['session_id'], 'steps': [s['text'] for s in out['steps']]}).encode(),
        headers={'Content-Type': 'application/json'}, method='POST'), timeout=30).read())
    print('after confirm:', u['phase'], '| first_error line', (u['first_error'] or -1) + 1, '| move', (u['move'] or {}).get('type'))
    print('tutor:', u['message'])
