"""Drive every topic's quick and confused simulated student through the API and print the trace.
Run from backend/:  python ../scripts/domain_journey.py [topic]"""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / "backend"))
import sys

from fastapi.testclient import TestClient

from main import app

c = TestClient(app)
topics = sys.argv[1:] or ['quadratic', 'ap', 'coord', 'trig']
for topic in topics:
    for persona in ('quick', 'confused'):
        r = c.post('/api/demo/start', json={'persona': persona, 'topic': topic}).json()
        sid = r['session_id']
        print(f'\n===== {topic} / {persona}  domain={r["domain"]}  Q: {r["question"]}')
        for n in range(25):
            res = c.post('/api/demo/step', json={'session_id': sid})
            if res.status_code != 200:
                print('  STOP', res.status_code, res.text[:200])
                break
            u = res.json()['update']
            mv = u['move']['type'] if u['move'] else None
            print(f'  [{u["phase"]:9}] student: {res.json()["student_reply"][:70]!r}')
            print(f'               tutor({mv}): {u["message"][:150]}')
            if n == 0:
                print('               statuses:', [s['status'] for s in u['steps']],
                      [(h['id'], h['state']) for h in u['ledger']])
            if u['phase'] in ('mastered', 'handoff'):
                break
        sm = c.get(f'/api/summary/{sid}').json()
        print('  OUTCOME:', sm['outcome'], '| ledger:', [(e['id'], e['state']) for e in sm['evidence']])
        if sm['teacher_note']:
            print('  NOTE:', sm['teacher_note'].replace('\n', ' / ')[:600])
        if sm['mission']:
            print('  MISSION:', sm['mission'])
