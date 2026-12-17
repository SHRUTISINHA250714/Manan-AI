"""Measure transcription on REAL photos, line by line (live Gemini, 2-3 calls per photo).

Folder layout, one sub-folder per attempt:
    photos/
      01/question.jpg   attempt.jpg   expected.txt   (expected.txt: one line of working per line, as written)
      02/...
Usage: python photo_eval.py photos [base_url]      (default base_url http://localhost:8000/api)
Prints, per attempt, which lines were read exactly (spaces ignored), which were flagged as unsure (confidence
below 0.85 or a second reading that differs), and a total. A misread line that was NOT flagged is the number
that matters: the student is the only safety net for those."""
import json
import mimetypes
import pathlib
import sys
import urllib.error
import urllib.request
import uuid

root = pathlib.Path(sys.argv[1])
BASE = sys.argv[2] if len(sys.argv) > 2 else 'http://localhost:8000/api'


def post(q: pathlib.Path, a: pathlib.Path) -> dict:
    bd = uuid.uuid4().hex
    body = b''
    for name, f in (('question_image', q), ('attempt_image', a)):
        mime = mimetypes.guess_type(f.name)[0] or 'image/jpeg'
        body += (f'--{bd}\r\nContent-Disposition: form-data; name="{name}"; filename="{f.name}"\r\n'
                 f'Content-Type: {mime}\r\n\r\n').encode() + f.read_bytes() + b'\r\n'
    body += f'--{bd}--\r\n'.encode()
    req = urllib.request.Request(BASE + '/analyze', data=body,
                                 headers={'Content-Type': f'multipart/form-data; boundary={bd}'})
    return json.load(urllib.request.urlopen(req, timeout=180))


norm = lambda t: ''.join(t.split()).replace('×', '*').replace('−', '-').lower()
total = exact = flagged_wrong = silent_wrong = 0
for d in sorted(p for p in root.iterdir() if p.is_dir()):
    q = next(d.glob('question.*'), None)
    a = next(d.glob('attempt.*'), None)
    exp = [l for l in (d / 'expected.txt').read_text(encoding='utf-8').splitlines() if l.strip()]
    if not (q and a and exp):
        print(f'{d.name}: missing question/attempt/expected.txt, skipped')
        continue
    try:
        r = post(q, a)
    except urllib.error.HTTPError as e:
        print(f'{d.name}: HTTP {e.code} {e.read()[:120]!r}')
        continue
    if r['needs_retake']:
        print(f'{d.name}: asked for a retake ({r.get("retake_reason") or "no reason"})')
        continue
    got = r['steps']
    print(f'{d.name}: {len(got)} lines read, {len(exp)} expected')
    for i, want in enumerate(exp):
        s = got[i] if i < len(got) else None
        ok = s is not None and norm(s['text']) == norm(want)
        unsure = s is not None and (s['confidence'] < 0.85 or bool(s.get('alt')))
        total += 1
        exact += ok
        flagged_wrong += (not ok) and unsure
        silent_wrong += (not ok) and not unsure
        mark = 'ok  ' if ok else ('FLAG' if unsure else 'MISS')
        print(f'  {mark} line {i + 1}: expected {want!r:24} read {s["text"] if s else None!r} '
              f'conf={s["confidence"] if s else 0:.2f} alt={s.get("alt") if s else ""!r}')
print(f'\nlines: {total}  read exactly: {exact}  misread but flagged: {flagged_wrong}  '
      f'misread and NOT flagged: {silent_wrong}')
