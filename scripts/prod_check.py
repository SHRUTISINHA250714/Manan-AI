"""Run every topic's two simulated students against a deployed URL over real HTTP.
Usage: python scripts/prod_check.py https://your-app.vercel.app"""
import sys
import time

import httpx

BASE = sys.argv[1].rstrip('/') + '/api'
HEADER = 'X-Manan-State'
ok = True
with httpx.Client(timeout=60) as c:
    for topic in ['linear', 'quadratic', 'ap', 'coord', 'trig']:
        for persona in ('quick', 'confused'):
            t0, token = time.time(), None

            def call(method, path, **kw):
                global token
                r = c.request(method, BASE + path, headers={HEADER: token} if token else {}, **kw)
                token = r.headers.get(HEADER, token)
                r.raise_for_status()
                return r.json()

            sid = call('POST', '/demo/start', json={'persona': persona, 'topic': topic})['session_id']
            phase, turns, leaks = None, 0, 0
            for _ in range(25):
                d = call('POST', '/demo/step', json={'session_id': sid})
                turns += 1
                leaks += '"answer"' in str(d) or 'correct_final' in str(d)
                phase = d['update']['phase']
                if phase in ('mastered', 'handoff'):
                    break
            sm = call('GET', f'/summary/{sid}')
            want = 'mastered' if persona == 'quick' else 'handoff'
            good = phase == want and sm['outcome'] == want and not leaks
            ok &= good
            print(f'{topic:9} {persona:8} -> {phase:8} turns={turns:2} leaks={leaks} '
                  f'{time.time() - t0:5.1f}s {"OK" if good else "FAIL"}')
print('ALL OK' if ok else 'FAILURES')
