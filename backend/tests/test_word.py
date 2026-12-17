"""Word problems: the SETUP is checked against the situation, the wrong equation is matched to a rule,
and the tutor names the sentence (or tests the student's own answer) without giving anything away."""
from fastapi.testclient import TestClient

from domains import detect
from domains.engine import line_rules, verify_lines
from domains.word import DOMAIN as W
from main import app

c = TestClient(app)
RECT = 'The length of a rectangle is 3 m more than its breadth. Its area is 40 m². Find its length and breadth.'
AGES = 'A father is 3 times as old as his son. After 5 years, he will be twice as old as his son. Find their present ages.'


def test_three_families_are_recognised_and_other_questions_are_not():
    assert detect(RECT).kind == 'rect' and detect(AGES).kind == 'ages'
    assert detect('The product of two consecutive positive odd integers is 63. Find them.').params['k'] == 2
    assert detect('Solve 2(x + 3) = 14') is None
    assert detect('The product of two consecutive integers is 50.') is None     # no whole-number answer


def test_any_correct_setup_is_accepted_whatever_the_letter_stands_for():
    p = detect(RECT)
    for line in ['x(x + 3) = 40', 'y(y - 3) = 40', 'l × b = 40', 'x^2 + 3x - 40 = 0', 'length = 5 + 3 = 8']:
        assert verify_lines(W, [line], p).statuses == ['correct'], line


def test_perimeter_for_area_is_a_logic_error_named_by_its_sentence():
    p = detect(RECT)
    r = verify_lines(W, ['Let breadth = x, length = x + 3', '2(x + x + 3) = 40', 'x = 8.5'], p)
    assert r.statuses == ['unsupported', 'first_error', 'consequential']
    chk = r.checks[1]
    assert line_rules(W, chk, p) == ['rect_perimeter_for_area']
    assert W.rules['rect_perimeter_for_area'].error_type == 'method'
    lead = W.diagnosis_lead(chk, p, 1)
    assert 'Its area is 40' in lead and '8' not in lead.replace('40', '')         # names the sentence, no answer


def test_ages_one_sided_shift_and_negative_roots_are_caught():
    p = detect(AGES)
    r = verify_lines(W, ['Let son = x, father = 3x', '3x = 2(x + 5)'], p)
    assert r.first_error == 1 and line_rules(W, r.checks[1], p) == ['age_shift_one_side']
    q = detect('The product of two consecutive positive integers is 56. Find the integers.')
    r = verify_lines(W, ['x(x + 1) = 56', 'x = 7 or x = -8', 'The integers are -8 and -7'], q)
    assert r.first_error == 2 and line_rules(W, r.checks[2], q) == ['word_negative_answer']


def test_a_wrong_answer_is_tested_against_each_sentence_with_the_students_own_numbers():
    p = detect(RECT)
    msg = W.diagnosis_lead(verify_lines(W, ['breadth = 4, length = 10'], p).checks[0], p, 0)
    assert '10 is 6 more than 4: that does NOT fit' in msg and '10 × 4 = 40' in msg and 'that fits' in msg


def test_word_demos_run_to_a_diagnosis_without_leaking_the_answer():
    for persona, first in (('quick', 5), ('confused', 1)):
        d = c.post('/api/demo/start', json={'persona': persona, 'topic': 'word'}).json()
        u = c.post('/api/confirm', json={'session_id': d['session_id'], 'steps': [s['text'] for s in d['steps']]}).json()
        assert u['first_error'] == first
        bodies = [u['message']]
        for _ in range(8):
            r = c.post('/api/demo/step', json={'session_id': d['session_id']})
            if r.status_code != 200:
                break
            bodies.append(r.json()['update']['message'])
            if r.json()['update']['phase'] in ('mastered', 'handoff', 'transfer'):
                break
        joined = ' '.join(bodies).replace(' ', '').lower()
        assert 'breadth=5,length=8' not in joined and 'length=8' not in joined


def test_answer_sentences_finish_the_solution_and_one_sentence_questions_are_quoted_once():
    p = detect(AGES)
    for last in ('Son is 5 and father is 15', 'The son is 5 and the father is 15', 'son = 5, father = 15',
                 'So son = 5, father = 15'):
        r = verify_lines(W, ['Let son = x, father = 3x', '3x + 5 = 2(x + 5)', 'x = 5', last], p)
        assert r.first_error is None and r.final_correct, last   # 'son' is not read as 'so' + 'n'
    q = detect('The product of two consecutive integers is 56. Find the integers.')
    r = verify_lines(W, ['x(x + 1) = 56', 'x = 7', 'The integers are 7 and 9'], q)
    msg = W.diagnosis_lead(r.checks[r.first_error], q, r.first_error)
    assert '""' not in msg and '7 × 9 = 63: that does NOT fit' in msg


def test_an_equation_reply_is_read_as_the_setup_it_states():
    """Probe replies like 'x(x + 3) = 40' are the student's setup: a right equation is a right answer."""
    from domains import get
    d = get('word')
    p = d.recognise('The length of a rectangle is 3 m more than its breadth. Its area is 40 m². '
                    'Find its length and breadth.')
    want = d.answer(p)
    for right in ('x*(x+3)=40', 'x(x - 3) = 40', 'x^2 + 3x - 40 = 0', 'x = 5', 'breadth = 5, length = 8'):
        assert d.read_answer(right, p) == want, right
    perimeter = d.read_answer('2(x + x + 3) = 40', p)          # the perimeter rule's own prediction
    assert perimeter != want and perimeter == d.rule_quantities('rect_perimeter_for_area', p)['ans'][0]
