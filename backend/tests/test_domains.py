"""New maths domains: quadratic equations, arithmetic progressions, coordinate geometry, trigonometry.

Every example here is NEW (not from the master prompt). Each domain is tested for:
recognition, step checking (including alternative correct forms), wrong-rule detection,
probe discrimination, sandbox counterexamples, strict transfer mastery, the leak guard,
and full API journeys for both simulated students.
"""
import pytest
import sympy as sp
from fastapi.testclient import TestClient

from domains import DOMAINS, detect, get
from domains.base import Problem, fmt_value, same_value
from domains.demos import DEMOS
from domains.engine import check_line, line_rules, verify_lines
from main import app
from tutor.guard import leaks
from tutor.sandbox import evaluate
from verify.parse import ALL_FUNCS, ParseError, Unsupported, parse_line, parse_side, to_sympy

c = TestClient(app)


# ------------------------------------------------------------------ parser extensions
def test_functions_are_off_by_default():
    with pytest.raises(ParseError):
        parse_line('sin30')
    with pytest.raises(ParseError):
        parse_line('sqrt(9)')


@pytest.mark.parametrize('text,value', [
    ('sqrt(9+16)', 5), ('√25', 5), ('sin30', sp.Rational(1, 2)), ('2sin30cos60', sp.Rational(1, 2)),
    ('sin^2 60 + cos^2 60', 1), ('sin²45', sp.Rational(1, 2)), ('tan45', 1), ('cos 90', 0),
])
def test_function_values(text, value):
    assert sp.simplify(to_sympy(parse_side(text, frozenset(), ALL_FUNCS)) - value) == 0


@pytest.mark.parametrize('bad', ['__import__("os")', 'sin(x)', 'exp(2)', 'log10', 'sqrt(-4)', 'sin30;1'])
def test_parser_still_rejects_unsafe_or_unsupported(bad):
    with pytest.raises(Unsupported):
        to_sympy(parse_side(bad, frozenset(), ALL_FUNCS))


# ------------------------------------------------------------------ recognition
@pytest.mark.parametrize('question,domain,kind,params', [
    ('Solve x² − 7x + 10 = 0', 'quadratic', 'quad', {'a': 1, 'b': -7, 'c': 10}),
    ('Find the roots of 2x^2 + x - 6 = 0', 'quadratic', 'quad', {'a': 2, 'b': 1, 'c': -6}),
    ('Solve x^2 = 9x', 'quadratic', 'quad', {'a': 1, 'b': -9, 'c': 0}),
    ('Find the 20th term of the AP 4, 9, 14, ...', 'ap', 'ap_nth', {'a': 4, 'd': 5, 'n': 20}),
    ('Which is the 15th term of the A.P. 10, 7, 4, …?', 'ap', 'ap_nth', {'a': 10, 'd': -3, 'n': 15}),
    ('Find the sum of first 12 terms of the AP 5, 8, 11, ...', 'ap', 'ap_sum', {'a': 5, 'd': 3, 'n': 12}),
    ('For an AP with a = 6 and d = 4, find a_8', 'ap', 'ap_nth', {'a': 6, 'd': 4, 'n': 8}),
    ('Find the distance between the points (−1, 3) and (5, −5)', 'coord', 'distance',
     {'x1': -1, 'y1': 3, 'x2': 5, 'y2': -5}),
    ('Find the mid-point of the segment joining (4, -2) and (-6, 8)', 'coord', 'midpoint',
     {'x1': 4, 'y1': -2, 'x2': -6, 'y2': 8}),
    ('Find the coordinates of the point which divides the join of (-1, 7) and (4, -3) in the ratio 2:3',
     'coord', 'section', {'x1': -1, 'y1': 7, 'x2': 4, 'y2': -3, 'm': 2, 'n': 3}),
    ('Evaluate: sin 60° cos 30° + sin 30° cos 60°', 'trig', 'trig_eval', None),
    ('Find the value of 2 tan²45 + cos²30 − sin²60', 'trig', 'trig_eval', None),
])
def test_recognition(question, domain, kind, params):
    p = detect(question)
    assert p is not None and p.domain == domain and p.kind == kind
    if params is not None:
        assert p.params == params


@pytest.mark.parametrize('question', ['2(x + 3) = 14', '5x - 3 = 2x + 9', '3(x - 4) = 21', 'Solve 7 - (x + 2) = 1',
                                      'Evaluate tan 90', 'Find the 3rd term of 1, 2, 4, ...'])
def test_other_questions_stay_on_the_linear_path_or_are_rejected(question):
    assert detect(question) is None


def test_trig_answers_at_standard_angles():
    t = get('trig')
    assert same_value(t.answer(detect('Evaluate sin 60 cos 30 + sin 30 cos 60')), 1)
    assert same_value(t.answer(detect('Evaluate 2 tan^2 45 + cos^2 30 - sin^2 60')), 2)
    assert same_value(t.answer(detect('Evaluate 2 sin 30 + tan 60 cos 30')), sp.Rational(5, 2))


# ------------------------------------------------------------------ step checking
def _status(question, line):
    p = detect(question)
    return check_line(get(p.domain), line, p).status


@pytest.mark.parametrize('question,line,status', [
    # quadratic: every equivalent form of the working is accepted
    ('Solve x^2 - 7x + 10 = 0', 'x^2 - 2x - 5x + 10 = 0', 'ok'),
    ('Solve x^2 - 7x + 10 = 0', 'x(x - 2) - 5(x - 2) = 0', 'ok'),
    ('Solve x^2 - 7x + 10 = 0', '(x - 5)(x - 2) = 0', 'ok'),
    ('Solve x^2 - 7x + 10 = 0', 'x = 2 or x = 5', 'ok'),
    ('Solve x^2 - 7x + 10 = 0', 'x = 5, 2', 'ok'),
    ('Solve x^2 - 7x + 10 = 0', 'x - 2 = 0 or x - 5 = 0', 'ok'),
    ('Solve x^2 - 7x + 10 = 0', 'x = (7 ± sqrt(9))/2', 'ok'),
    ('Solve x^2 - 7x + 10 = 0', 'D = 49 - 40 = 9', 'ok'),
    ('Solve x^2 - 7x + 10 = 0', 'a = 1, b = -7, c = 10', 'ok'),
    ('Solve x^2 - 7x + 10 = 0', 'a = 1, b = 7, c = 10', 'wrong'),
    ('Solve x^2 - 7x + 10 = 0', 'x = (-b ± sqrt(D))/2a', 'formula'),
    ('Solve x^2 - 7x + 10 = 0', '(x + 5)(x + 2) = 0', 'wrong'),
    ('Solve x^2 - 7x + 10 = 0', 'x = 5', 'wrong'),
    ('Solve x^2 - 7x + 10 = 0', 'D = 49 + 40 = 89', 'wrong'),
    # AP: labels, chains and formula lines
    ('Find the 20th term of the AP 4, 9, 14, ...', 'a = 4, d = 9 - 4 = 5', 'ok'),
    ('Find the 20th term of the AP 4, 9, 14, ...', 'a20 = a + (n - 1)d', 'formula'),
    ('Find the 20th term of the AP 4, 9, 14, ...', 'a20 = 4 + 19 × 5', 'ok'),
    ('Find the 20th term of the AP 4, 9, 14, ...', 't20 = 4 + 95 = 99', 'ok'),
    ('Find the 20th term of the AP 4, 9, 14, ...', 'a20 = 4 + 20 × 5', 'wrong'),
    ('Find the 20th term of the AP 4, 9, 14, ...', 'd = 4 - 9 = -5', 'wrong'),
    ('Find the sum of first 12 terms of the AP 5, 8, 11, ...', 'S12 = 12/2 [2 × 5 + 11 × 3]', 'ok'),
    ('Find the sum of first 12 terms of the AP 5, 8, 11, ...', 'S12 = 6 × 43 = 258', 'ok'),
    ('Find the sum of first 12 terms of the AP 5, 8, 11, ...', 'S12 = 12 × 43 = 516', 'wrong'),
    # coordinate geometry
    ('Find the distance between (-1, 3) and (5, -5)', 'd = sqrt((5 - (-1))^2 + (-5 - 3)^2)', 'ok'),
    ('Find the distance between (-1, 3) and (5, -5)', 'd^2 = 36 + 64 = 100', 'ok'),
    ('Find the distance between (-1, 3) and (5, -5)', 'AB = sqrt(100) = 10 units', 'ok'),
    ('Find the distance between (-1, 3) and (5, -5)', 'AB = 100', 'wrong'),
    ('Find the distance between (-1, 3) and (5, -5)', 'd = 6 + 8 = 14', 'wrong'),
    ('Find the midpoint of (4, -2) and (-6, 8)', 'M = ((4 + (-6))/2, (-2 + 8)/2)', 'ok'),
    ('Find the midpoint of (4, -2) and (-6, 8)', 'x = (4 - 6)/2 = -1', 'ok'),
    ('Find the midpoint of (4, -2) and (-6, 8)', 'M(-1, 3)', 'ok'),
    ('Find the midpoint of (4, -2) and (-6, 8)', 'M = (-2, 6)', 'wrong'),
    # trig: fact lines are checked against their own term
    ('Evaluate 2 sin 30 + tan 60 cos 30', 'sin 30 = 1/2', 'ok'),
    ('Evaluate 2 sin 30 + tan 60 cos 30', 'tan 60 = √3', 'ok'),
    ('Evaluate 2 sin 30 + tan 60 cos 30', '= 2(1/2) + √3(√3/2)', 'ok'),
    ('Evaluate 2 sin 30 + tan 60 cos 30', '= 2.5', 'ok'),
    ('Evaluate 2 sin 30 + tan 60 cos 30', 'sin 30 = √3/2', 'wrong'),
    ('Evaluate 2 sin 30 + tan 60 cos 30', '= 1 + 1/2', 'wrong'),
    # what the vision model actually returned for a trig photo (production test): LaTeX, 'x' for times, 'deg'
    ('Evaluate 4 sin 30 deg cos 60 deg', r'= 4 x \sqrt{3}/2 x \sqrt{3}/2', 'wrong'),
    ('Evaluate 4 sin 30 deg cos 60 deg', r'= 4 \times \frac{1}{2} \times \frac{1}{2}', 'ok'),
    ('Find the 12th term of the AP 5, 9, 13, ...', 'a12 = 5 + 11 x 4', 'ok'),
])
def test_line_checks(question, line, status):
    assert _status(question, line) == status


def test_first_error_and_consequential_lines():
    p = detect('Find the 20th term of the AP 4, 9, 14, ...')
    r = verify_lines(get('ap'), ['a = 4, d = 5', 'a20 = 4 + 20 × 5', 'a20 = 104'], p)
    assert r.statuses == ['correct', 'first_error', 'consequential'] and r.first_error == 1
    assert not r.final_correct
    r = verify_lines(get('ap'), ['a = 4, d = 5', 'a20 = a + (n - 1)d', 'a20 = 4 + 19 × 5', 'a20 = 99'], p)
    assert r.first_error is None and r.final_correct and r.statuses[1] == 'unsupported'


def test_midpoint_found_coordinate_by_coordinate_counts_as_final():
    p = detect('Find the midpoint of (4, -2) and (-6, 8)')
    r = verify_lines(get('coord'), ['x = (4 + (-6))/2 = -1', 'y = (-2 + 8)/2 = 3'], p)
    assert r.first_error is None and r.final_correct


# ------------------------------------------------------------------ wrong-rule detection (every rule)
@pytest.mark.parametrize('question,line,rule', [
    ('Solve x^2 - 7x + 10 = 0', 'x = -2 or x = -5', 'quad_root_sign'),
    ('Solve x^2 - 7x + 10 = 0', 'x = 5', 'quad_lost_root'),
    ('Solve x^2 = 9x', 'x = 9', 'quad_lost_root'),
    ('Solve 2x^2 - 7x + 3 = 0', 'x = (7 ± 5)/2', 'quad_formula_2'),
    ('Solve x^2 - 5x - 14 = 0', 'D = 25 - 56 = -31', 'quad_disc_sign'),
    ('Find the 20th term of the AP 4, 9, 14, ...', 'a20 = 4 + 20 × 5', 'ap_n_not_n_minus_1'),
    ('Find the 20th term of the AP 4, 9, 14, ...', 'd = 4 - 9 = -5', 'ap_d_reversed'),
    ('Find the sum of first 12 terms of the AP 5, 8, 11, ...', 'S12 = 12 × (10 + 33)', 'ap_sum_no_half'),
    ('Find the distance between (-1, 3) and (5, -5)', 'AB = 6^2 + 8^2 = 100', 'dist_no_sqrt'),
    ('Find the distance between (-1, 3) and (5, -5)', 'd = 6 + 8 = 14', 'dist_add_diffs'),
    ('Find the distance between (1, 2) and (4, 6)', 'd = sqrt(5^2 + 8^2)', 'dist_add_coords'),
    ('Find the midpoint of (4, -2) and (-6, 8)', 'M = ((-6 - 4)/2, (8 + 2)/2)', 'mid_subtract'),
    ('Find the midpoint of (4, -2) and (-6, 8)', 'M = (-2, 6)', 'mid_no_half'),
    ('Find the point which divides the join of (1, 2) and (6, 7) in the ratio 2 : 3', 'P = (3, 4)', None),
    ('Find the point which divides the join of (1, 2) and (6, 7) in the ratio 2 : 3', 'P = (4, 5)', 'section_swap'),
    ('Find the point which divides the join of (1, 2) and (6, 7) in the ratio 2 : 3', 'P = (3.5, 4.5)',
     'section_midpoint'),
    ('Evaluate 2 sin 30 + tan 60 cos 30', 'sin 30 = √3/2', 'trig_swap'),
    ('Evaluate 2 sin 30 + tan 60 cos 30', '= 1 + 1/2', 'trig_tan_inverse'),
    ('Evaluate sin^2 30 + cos^2 60', '= 2(1/2) + 2(1/2)', 'trig_square_double'),
])
def test_every_rule_is_detected(question, line, rule):
    p = detect(question)
    dom = get(p.domain)
    chk = check_line(dom, line, p)
    if rule is None:
        assert chk.status == 'ok'
        return
    assert chk.status == 'wrong'
    assert rule in line_rules(dom, chk, p)


def test_an_unknown_slip_matches_no_rule():
    p = detect('Find the 20th term of the AP 4, 9, 14, ...')
    chk = check_line(get('ap'), 'a20 = 4 + 95 = 98', p)
    assert chk.status == 'wrong' and line_rules(get('ap'), chk, p) == []


@pytest.mark.parametrize('name', list(DOMAINS))
def test_every_rule_is_probe_able_and_every_item_is_verified(name):
    """Each rule must disagree with the truth on some practice item (so a probe can test it),
    and every practice item must have a computable answer."""
    dom = DOMAINS[name]
    kinds = {k for r in dom.rules.values() for k in r.kinds}
    for kind in kinds:
        for i in range(12):
            dom.answer(dom.instance(kind, i))
    for rid, rule in dom.rules.items():
        assert any(dom.applies(rid, dom.instance(k, i)) for k in rule.kinds for i in range(12)), rid


@pytest.mark.parametrize('name', list(DOMAINS))
def test_sandbox_claims_are_real_counterexamples(name):
    for rid, rule in DOMAINS[name].rules.items():
        if rule.claim:
            r = evaluate(rule.claim['claim'], rule.claim['values'])
            assert not r.equal, rid


def test_sandbox_rejects_undefined_values():
    with pytest.raises(Unsupported):
        evaluate('tan(a)=cos(a)/sin(a)', {'a': 90})


# ------------------------------------------------------------------ simulated students
def _run(topic, persona):
    sid = c.post('/api/demo/start', json={'persona': persona, 'topic': topic}).json()['session_id']
    bodies, phases = [], []
    for _ in range(25):
        res = c.post('/api/demo/step', json={'session_id': sid})
        assert res.status_code == 200, res.text
        bodies.append(res.text)
        u = res.json()['update']
        phases.append(u['phase'])
        if u['phase'] in ('mastered', 'handoff'):
            break
    return sid, bodies, phases


@pytest.mark.parametrize('topic', ['quadratic', 'ap', 'coord', 'trig'])
def test_quick_student_reaches_mastery(topic):
    sid, bodies, phases = _run(topic, 'quick')
    assert phases[-1] == 'mastered' and 'transfer' in phases and 'teachback' in phases
    sm = c.get(f'/api/summary/{sid}').json()
    assert sm['outcome'] == 'mastered' and sm['simulated'] and len(sm['mission']) == 3
    assert sm['domain'] == topic


@pytest.mark.parametrize('topic', ['quadratic', 'ap', 'coord', 'trig'])
def test_confused_student_is_handed_off_with_the_rule_supported(topic):
    sid, bodies, phases = _run(topic, 'confused')
    assert phases[-1] == 'handoff' and 'mastered' not in phases
    sm = c.get(f'/api/summary/{sid}').json()
    bug = next(e for e in sm['evidence'] if e['id'] == DEMOS[topic]['bug'])
    assert bug['state'] == 'supported'
    note = sm['teacher_note']
    assert 'SIMULATED' in note and 'not a diagnosis' in note and 'Topic:' in note
    for b in bodies:                                     # server-only fields never leave the server
        assert '"answer"' not in b and 'correct_final' not in b and 'pending_preds' not in b


@pytest.mark.parametrize('topic', ['quadratic', 'ap', 'coord', 'trig'])
def test_no_tutor_message_reveals_the_answer_before_mastery(topic):
    from store import get as get_session
    sid, _, _ = _run(topic, 'confused')
    s = get_session(sid)
    p = Problem.from_dict(s.problem)
    ans = get(topic).answer(p)
    sec = [fmt_value(ans).replace(' ', '')]
    for e in s.log:
        if e['actor'] == 'tutor' and e['phase'] not in ('transfer', 'teachback', 'mastered'):
            msg = e['text'].replace(' ', '')
            for x in sec:
                assert f'={x}' not in msg and f'is{x}' not in msg, (e['text'], x)


def test_guard_flags_a_leaked_domain_answer():
    sid = c.post('/api/demo/start', json={'persona': 'confused', 'topic': 'ap'}).json()['session_id']
    c.post('/api/demo/step', json={'session_id': sid})
    from store import get as get_session
    s = get_session(sid)
    assert leaks('So the 10th term is 39, right?', s)
    assert leaks('a10 = 39. Does that make sense?', s)
    assert not leaks('Try the 12th term of 2, 7, 12. What do you get?', s)


# ------------------------------------------------------------------ typed start (no photo)
def test_typed_start_for_a_new_quadratic_and_a_real_student_turn():
    r = c.post('/api/start', json={'question': 'Solve x^2 - 9x + 14 = 0',
                                   'steps': ['(x - 7)(x - 2) = 0', 'x = -7 or x = -2']}).json()
    assert r['domain'] == 'quadratic' and not r['simulated']
    u = c.post('/api/confirm', json={'session_id': r['session_id'], 'steps': [s['text'] for s in r['steps']]}).json()
    assert u['first_error'] == 1 and u['ledger'][0]['id'] == 'quad_root_sign'
    assert u['move']['type'] == 'probe'
    probe = detect(u['move']['payload']['expr'])                  # answer it the way the rule predicts
    flipped = ', '.join(str(-v) for v in get('quadratic').answer(probe))
    u = c.post('/api/turn', json={'session_id': r['session_id'], 'text': f'x = {flipped}'}).json()
    assert u['ledger'][0]['state'] == 'leaning' and u['move']['type'] == 'counterexample'


def test_editing_the_question_at_confirm_switches_topic():
    r = c.post('/api/start', json={'question': 'Solve: AP question', 'steps': ['a10 = 3 + 9 × 4', 'a10 = 39']}).json()
    assert r['domain'] == 'linear'
    u = c.post('/api/confirm', json={'session_id': r['session_id'], 'steps': ['a10 = 3 + 9 × 4', 'a10 = 39'],
                                     'question': 'Find the 10th term of the AP 3, 7, 11, ...'}).json()
    assert u['phase'] == 'transfer' and u['first_error'] is None


def test_topics_endpoint_lists_all_six():
    t = c.get('/api/topics').json()
    assert [x['id'] for x in t] == ['linear', 'quadratic', 'ap', 'coord', 'trig', 'interest', 'word']


# ------------------------------------------------------------------ strict mastery on transfer
def _to_transfer(topic):
    sid = c.post('/api/demo/start', json={'persona': 'quick', 'topic': topic}).json()['session_id']
    for _ in range(6):
        u = c.post('/api/demo/step', json={'session_id': sid}).json()['update']
        if u['phase'] == 'transfer':
            return sid, u
    raise AssertionError('never reached transfer')


def test_transfer_needs_checked_steps_not_just_the_answer():
    sid, u = _to_transfer('ap')
    from store import get as get_session
    s = get_session(sid)
    inst = Problem.from_dict(s.twin['problem'])
    ans = fmt_value(get('ap').answer(inst))
    r = c.post('/api/transfer/submit', json={'session_id': sid, 'steps': [f'= {ans}']}).json()
    assert r['transfer_result']['final_correct'] and not r['transfer_result']['mastered']


def test_transfer_with_correct_working_is_mastered():
    sid, u = _to_transfer('coord')
    from store import get as get_session
    s = get_session(sid)
    inst = Problem.from_dict(s.twin['problem'])
    steps = get('coord').correct_lines(inst)
    r = c.post('/api/transfer/submit', json={'session_id': sid, 'steps': steps, 'confidence': 3}).json()
    assert r['transfer_result']['mastered'] and r['phase'] == 'teachback'


def test_linear_sessions_are_untouched():
    r = c.post('/api/demo/start', json={'persona': 'quick'}).json()
    assert r['domain'] == 'linear' and r['question'].replace(' ', '') == '2(x+3)=14'
