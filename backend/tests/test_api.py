"""TC29, 30: API flow in DEMO_MODE, needs_retake, LLM failure falls back to templates."""
import io

from fastapi.testclient import TestClient

from config import settings
from main import app
from tutor import phrase as ph
from vision.extract import Transcription

c = TestClient(app)


def _start(persona='quick'):
    return c.post('/api/demo/start', json={'persona': persona}).json()


def test_health():
    assert c.get('/api/health').json()['status'] == 'ok'


def test_demo_start_confirm_turn_flow():
    r = _start()
    assert r['simulated'] and [s['text'] for s in r['steps']][1] == '2x+3=14'
    u = c.post('/api/confirm', json={'session_id': r['session_id'], 'steps': [s['text'] for s in r['steps']]}).json()
    assert u['phase'] == 'diagnose' and u['first_error'] == 1 and u['move']['type'] == 'probe'
    assert [s['status'] for s in u['steps']] == ['correct', 'first_error', 'consequential', 'consequential']
    assert 'check' not in u['move']
    t = c.post('/api/turn', json={'session_id': r['session_id'], 'text': '9'}).json()
    assert t['phase'] == 'teach' and t['move']['type'] == 'locate'


def test_secrets_never_in_any_response():
    r = _start('confused')
    sid = r['session_id']
    bodies = []
    for _ in range(14):
        resp = c.post('/api/demo/step', json={'session_id': sid})
        if resp.status_code != 200:
            break
        bodies.append(resp.text)
    bodies.append(c.get(f'/api/session/{sid}').text)
    for b in bodies:
        assert '"answer"' not in b and 'correct_step' not in b and 'correct_final' not in b
        assert 'pending_preds' not in b and '"twin"' not in b


def test_demo_step_runs_confused_to_handoff_and_summary():
    sid = _start('confused')['session_id']
    for _ in range(20):
        d = c.post('/api/demo/step', json={'session_id': sid}).json()
        assert d['simulated'] is True
        if d['update']['phase'] == 'handoff':
            break
    s = c.get(f'/api/summary/{sid}').json()
    assert s['outcome'] == 'handoff' and 'I have not found a way that worked yet' in s['teacher_note']
    assert s['simulated'] and 'SIMULATED' in s['teacher_note']
    assert c.post('/api/demo/step', json={'session_id': sid}).status_code == 409


def test_demo_step_runs_quick_to_mastery():
    sid = _start('quick')['session_id']
    for _ in range(10):
        d = c.post('/api/demo/step', json={'session_id': sid}).json()
        if d['update']['phase'] == 'mastered':
            break
    s = c.get(f'/api/summary/{sid}').json()
    assert s['outcome'] == 'mastered' and len(s['mission']) == 3 and s['teacher_note'] is None


def test_sandbox_endpoint():
    sid = _start()['session_id']
    r = c.post('/api/sandbox', json={'session_id': sid, 'claim': 'a(b+c)=ab+c', 'values': {'a': 2, 'b': 3, 'c': 4}})
    assert r.json()['equal'] is False
    bad = c.post('/api/sandbox', json={'session_id': sid, 'claim': '__import__("os")', 'values': {}})
    assert bad.status_code == 422


def test_unknown_session_404_and_wrong_phase_409():
    assert c.post('/api/turn', json={'session_id': 'nope', 'text': '1'}).status_code == 404
    sid = _start()['session_id']
    assert c.post('/api/turn', json={'session_id': sid, 'text': '1'}).status_code == 409


def test_analyze_unreadable_image_returns_needs_retake(monkeypatch):
    monkeypatch.setattr('web.routes.transcribe', lambda *a: Transcription(needs_retake=True))
    files = {'question_image': ('q.png', io.BytesIO(b'x'), 'image/png'),
             'attempt_image': ('a.png', io.BytesIO(b'x'), 'image/png')}
    r = c.post('/api/analyze', files=files).json()
    assert r['needs_retake'] is True and r['steps'] == []


def test_analyze_rejects_non_images():
    files = {'question_image': ('q.txt', io.BytesIO(b'x'), 'text/plain'),
             'attempt_image': ('a.png', io.BytesIO(b'x'), 'image/png')}
    assert c.post('/api/analyze', files=files).status_code == 415


def test_analyze_without_key_is_503_not_crash():
    files = {'question_image': ('q.png', io.BytesIO(b'x'), 'image/png'),
             'attempt_image': ('a.png', io.BytesIO(b'x'), 'image/png')}
    assert c.post('/api/analyze', files=files).status_code == 503


class _BrokenModels:
    def generate_content(self, **kw):
        raise RuntimeError('quota exceeded')


class _LeakyModels:
    def generate_content(self, **kw):
        class R:
            text = '{"message": "Easy: x = 4. Want another?"}'
        return R()


def _live(monkeypatch, models):
    monkeypatch.setattr(settings, 'demo_mode', False)
    monkeypatch.setattr(settings, 'gemini_api_key', 'k')
    monkeypatch.setattr(settings, 'gemini_model', 'm')
    monkeypatch.setattr(ph, 'gemini_client', lambda: type('C', (), {'models': models})())


def test_llm_failure_falls_back_to_templates(monkeypatch):
    _live(monkeypatch, _BrokenModels())
    sid = _start()['session_id']
    u = c.post('/api/confirm', json={'session_id': sid, 'steps': ['2(x+3)=14', '2x+3=14', '2x=11', 'x=5.5']}).json()
    assert u['message'] == 'Let us test an idea. Work out 3(x + 2) when x = 1. What do you get?'


def test_leaky_llm_message_is_replaced_by_template(monkeypatch):
    _live(monkeypatch, _LeakyModels())
    sid = _start()['session_id']
    u = c.post('/api/confirm', json={'session_id': sid, 'steps': ['2(x+3)=14', '2x+3=14', '2x=11', 'x=5.5']}).json()
    assert 'x = 4' not in u['message'] and u['message'].startswith('Let us test an idea')
