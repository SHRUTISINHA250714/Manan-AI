"""Serverless mode (SESSION_SECRET set): the session lives only in the encrypted X-Manan-State token.
Memory is wiped before EVERY request, as on a cold serverless instance."""
import pytest
from fastapi.testclient import TestClient

import store
from config import settings
from main import app

c = TestClient(app)
MAX_HEADER = 0


@pytest.fixture(autouse=True)
def _secret(monkeypatch):
    monkeypatch.setattr(settings, 'session_secret', 'test-secret-not-for-production')


class Browser:
    """Keeps the latest token like frontend/src/services/api.ts does."""
    def __init__(self):
        self.token = None

    def call(self, method, path, **kw):
        global MAX_HEADER
        store.clear()                                        # cold instance: nothing in memory
        headers = {store.HEADER: self.token} if self.token else {}
        r = c.request(method, path, headers=headers, **kw)
        if store.HEADER in r.headers:
            self.token = r.headers[store.HEADER]
            MAX_HEADER = max(MAX_HEADER, len(self.token))
        return r


@pytest.mark.parametrize('topic', ['linear', 'quadratic', 'ap', 'coord', 'trig'])
@pytest.mark.parametrize('persona', ['quick', 'confused'])
def test_full_journey_survives_cold_starts(topic, persona):
    b = Browser()
    sid = b.call('POST', '/api/demo/start', json={'persona': persona, 'topic': topic}).json()['session_id']
    phase = None
    for _ in range(25):
        r = b.call('POST', '/api/demo/step', json={'session_id': sid})
        assert r.status_code == 200, r.text
        phase = r.json()['update']['phase']
        if phase in ('mastered', 'handoff'):
            break
    assert phase == ('mastered' if persona == 'quick' else 'handoff')
    sm = b.call('GET', f'/api/summary/{sid}').json()
    assert sm['outcome'] == phase


def test_token_is_needed_and_tamper_proof():
    b = Browser()
    sid = b.call('POST', '/api/demo/start', json={'persona': 'quick', 'topic': 'ap'}).json()['session_id']
    store.clear()
    assert c.post('/api/demo/step', json={'session_id': sid}).status_code == 404     # no token, no session
    bad = b.token[:-6] + ('A' if b.token[-6] != 'A' else 'B') + b.token[-5:]
    store.clear()
    assert c.post('/api/demo/step', json={'session_id': sid}, headers={store.HEADER: bad}).status_code == 404


def test_token_does_not_expose_answers():
    b = Browser()
    sid = b.call('POST', '/api/demo/start', json={'persona': 'confused', 'topic': 'ap'}).json()['session_id']
    b.call('POST', '/api/demo/step', json={'session_id': sid})
    assert 'correct_final' not in b.token and 'answer' not in b.token                  # opaque ciphertext
    s = store.decode(b.token)
    assert s is not None and s.correct_final == '39'                                    # only the server can read it


def test_tokens_stay_small_enough_for_a_header():
    # Vercel and browsers accept request headers far larger than this; keep a wide margin.
    print(f"largest token: {MAX_HEADER} bytes")
    assert 0 < MAX_HEADER < 12000, MAX_HEADER
