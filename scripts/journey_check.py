"""Play both simulated students through the running app (via the Vite proxy) and print each turn.
Also checks that no response body carries a server-only field. Usage: python journey_check.py [base_url]"""
import json
import sys
import urllib.request

BASE = sys.argv[1] if len(sys.argv) > 1 else 'http://localhost:5173/api'
SECRETS = ('"answer"', 'correct_step', 'correct_final', 'pending_preds', '"twin"')
leaks = []


def call(path, body=None):
    req = urllib.request.Request(BASE + path, data=json.dumps(body).encode() if body is not None else None,
                                 headers={'Content-Type': 'application/json'}, method='POST' if body is not None else 'GET')
    with urllib.request.urlopen(req, timeout=30) as r:
        text = r.read().decode()
    leaks.extend(f'{path}: {s}' for s in SECRETS if s in text)
    return json.loads(text)


print('health', call('/health'))
for persona in ('quick', 'confused'):
    print(f'\n=== {persona} (simulated) ===')
    sid = call('/demo/start', {'persona': persona})['session_id']
    for turn in range(1, 20):
        d = call('/demo/step', {'session_id': sid})
        u = d['update']
        mv = u['move'] or {}
        ledger = ', '.join(f"{h['id']}={h['state']}" for h in u['ledger'])
        ask = mv.get('payload', {}).get('ask', mv.get('payload', {}).get('problem', ''))
        print(f"{turn:>2}. sent {d['student_reply']!r:44.44} -> {u['phase']:<9} {mv.get('type', '-'):<15} {ask[:40]!r} | {ledger}")
        if u['phase'] in ('mastered', 'handoff'):
            break
    s = call(f'/summary/{sid}')
    print('summary outcome:', s['outcome'], '| simulated:', s['simulated'], '| mission items:', len(s['mission']),
          '| pattern:', s['pattern'])
    if s['teacher_note']:
        print(s['teacher_note'])
    call(f'/session/{sid}')

print('\nsecret leaks:', leaks or 'none')
