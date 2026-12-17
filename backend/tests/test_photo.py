"""Bad handwriting: two readings merged, a misread asked about before any diagnosis, specific retake reasons,
and the probe 'experiment' record that appears only after the student has answered."""
from fastapi.testclient import TestClient

from main import app
from tutor import policy
from vision.extract import TranscribedLine, Transcription, merge_readings

c = TestClient(app)


def T(*lines, **kw):
    return Transcription(question='2(x + 3) = 14', lines=[TranscribedLine(text=t, confidence=0.95) for t in lines], **kw)


# ------------------------------------------------------------------ two readings
def test_two_readings_that_disagree_lower_confidence_and_keep_the_other_reading():
    m = merge_readings(T('2(x+3)=14', '2x + 6 = 14', '2x = 3'), T('2(x + 3) = 14', '2x+6=14', '2x = 8'))
    assert [l.alt for l in m.lines] == ['', '', '2x = 8']            # spacing differences are not disagreements
    assert m.lines[2].confidence <= 0.6 and m.lines[0].confidence == 0.95


def test_a_line_only_one_reading_saw_is_marked_unsure_and_a_failed_second_reading_changes_nothing():
    m = merge_readings(T('2(x+3)=14', '2x = 8'), T('2(x+3)=14'))
    assert m.lines[1].confidence <= 0.7
    a = T('2(x+3)=14')
    assert merge_readings(a, None) == a and merge_readings(a, Transcription(needs_retake=True)) == a


# ------------------------------------------------------------------ misread check
def photo_session(lines, conf=0.95):
    s = policy.new_session('photo-test', '2(x + 3) = 14', [{'text': t, 'confidence': conf} for t in lines])
    return s, lines


def test_a_line_one_misread_away_from_right_is_asked_about_without_giving_the_fix():
    s, lines = photo_session(['2(x + 3) = 14', '2x + 6 = 14', '2x = 3', 'x = 4'])    # 8 read as 3
    u = policy.confirm(s, lines)
    assert u.phase == 'reread' and u.move.type == 'misread' and u.first_error == 2
    assert 'Is line 3 exactly "2x = 3"?' in u.message and '8' not in u.message and u.message.count('?') == 1
    u = policy.handle_turn(s, '2x = 8')                                # the student types what they wrote
    assert u.phase == 'transfer' and [st.text for st in u.steps][2] == '2x = 8'


def test_yes_means_the_line_was_read_right_and_diagnosis_starts():
    s, lines = photo_session(['2(x + 3) = 14', '2x + 3 = 14', '2x = 11', 'x = 5.5'], conf=0.8)
    u = policy.confirm(s, lines)
    assert u.phase == 'reread'                                         # low confidence: always asked
    u = policy.handle_turn(s, 'no')
    assert u.phase == 'reread' and 'type line 2 exactly' in u.message
    u = policy.handle_turn(s, 'yes')
    assert u.phase in ('diagnose', 'teach') and u.message.startswith('Thanks for checking.')
    assert u.ledger[0].id == 'dist_first_only'


def test_typed_and_demo_lines_are_never_questioned():
    s, lines = photo_session(['2(x + 3) = 14', '2x + 6 = 14', '2x = 3', 'x = 4'], conf=1.0)
    assert policy.confirm(s, lines).phase in ('diagnose', 'teach')


def test_a_specific_retake_reason_reaches_the_browser(monkeypatch):
    monkeypatch.setattr('web.routes.transcribe', lambda *a: Transcription(needs_retake=True, retake_reason='dark'))
    files = {'question_image': ('q.png', b'x', 'image/png'), 'attempt_image': ('a.png', b'x', 'image/png')}
    r = c.post('/api/analyze', files=files).json()
    assert r['needs_retake'] and r['retake_reason'] == 'dark'


def test_photo_positions_and_second_readings_reach_the_confirm_screen(monkeypatch):
    t = Transcription(question='2(x + 3) = 14', lines=[
        TranscribedLine(text='2(x + 3) = 14', confidence=0.97, box=[100, 50, 180, 900]),
        TranscribedLine(text='2x + 6 = 14', confidence=0.6, box=[200, 50, 280, 900], alt='2x + 8 = 14')])
    monkeypatch.setattr('web.routes.transcribe', lambda *a: t)
    files = {'question_image': ('q.png', b'x', 'image/png'), 'attempt_image': ('a.png', b'x', 'image/png')}
    steps = c.post('/api/analyze', files=files).json()['steps']
    assert steps[0]['box'] == [100, 50, 180, 900] and steps[1]['alt'] == '2x + 8 = 14'


# ------------------------------------------------------------------ experiment record
def test_the_experiment_result_appears_only_after_the_probe_is_answered():
    sid = c.post('/api/demo/start', json={'persona': 'confused'}).json()['session_id']
    probe = c.post('/api/demo/step', json={'session_id': sid}).json()['update']
    assert probe['move']['type'] == 'probe' and probe['last_experiment'] is None
    after = c.post('/api/demo/step', json={'session_id': sid}).json()['update']
    e = after['last_experiment']
    assert e['n'] == 1 and e['reply'] == '5'
    assert {r['id']: (r['predicted'], r['match']) for r in e['results']} == {'dist_first_only': ('5', True), 'slip': ('9', False)}
    nxt = c.post('/api/demo/step', json={'session_id': sid}).json()['update']
    assert nxt['last_experiment'] is None                               # shown once, for the turn it happened


def test_one_failed_reading_is_not_a_failed_photo(monkeypatch):
    from vision import extract
    calls = []

    def fake(client, prompt, *a):
        calls.append(prompt)
        if prompt == extract.TRANSCRIBE_PROMPT:
            raise RuntimeError('503 high demand')
        return T('2(x+3)=14', '2x + 6 = 14')
    monkeypatch.setattr(extract, 'gemini_client', lambda: object())
    monkeypatch.setattr(extract, '_call', fake)
    t = extract.transcribe(b'q', 'image/png', b'a', 'image/png')
    assert len(calls) == 2 and [l.text for l in t.lines] == ['2(x+3)=14', '2x + 6 = 14']
