"""Simple and compound interest: logic (method) errors are told apart from calculation errors,
and a logic error is taught from the situation, not from the arithmetic."""
import pytest
from fastapi.testclient import TestClient

from domains import detect, error_type_of, get
from domains.engine import line_rules, verify_lines
from main import app

c = TestClient(app)
dom = get('interest')
CI_Q = 'Find the compound interest on ₹8000 for 2 years at 10% per annum compounded annually'


def first_rules(q, lines):
    p = detect(q)
    r = verify_lines(dom, lines, p)
    rules = line_rules(dom, r.checks[r.first_error], p) if r.first_error is not None else []
    return r, rules


@pytest.mark.parametrize('q, kind, answer', [
    (CI_Q, 'ci', 1680),
    ('Find the amount on Rs 5,000 at 8% per annum simple interest for 3 years', 'si', 6200),
    ('Find the simple interest on ₹8000 at 6% per annum for 9 months', 'si', 360),
    ('Find the compound interest on ₹2000 for 1 year at 10% per annum compounded half-yearly', 'ci', 205),
])
def test_recognises_interest_questions(q, kind, answer):
    p = detect(q)
    assert p.domain == 'interest' and p.kind == kind and dom.answer(p) == answer


def test_other_topics_are_not_taken_for_interest():
    assert detect('Solve 2(x + 3) = 14') is None
    assert detect('Find the 10th term of the AP 3, 7, 11, ...').domain == 'ap'


@pytest.mark.parametrize('lines', [
    ['P = 8000, R = 10%, n = 2', 'A = 8000(1 + 10/100)^2', 'A = 9680', 'CI = 9680 - 8000 = 1680'],
    ['Interest for year 1 = 8000 × 10/100 = 800', 'A1 = 8800', 'Interest year 2 = 880', 'A = 9680', 'CI = 1680'],
    ['A = Rs 8,000 × 1.21 = Rs 9,680', 'CI = ₹1,680'],
])
def test_right_methods_written_different_ways_all_check_out(lines):
    r, _ = first_rules(CI_Q, lines)
    assert r.first_error is None and r.final_correct


@pytest.mark.parametrize('q, lines, rule', [
    (CI_Q, ['SI = 8000 × 10 × 2 / 100 = 1600', 'CI = 1600'], 'ci_used_si'),
    (CI_Q, ['A = 8000 × (1.1)^2', 'A = 9680'], 'int_amount_vs_interest'),          # right sums, wrong quantity
    (CI_Q, ['A = 8000 × (1.1)^2', '= 9680'], 'int_amount_vs_interest'),            # even unlabelled
    ('Find the compound interest on ₹2000 for 1 year at 10% per annum compounded half-yearly',
     ['A = 2000 × 1.1', 'CI = 200'], 'ci_half_yearly_ignored'),
    ('Find the simple interest on ₹8000 at 6% per annum for 9 months', ['SI = 8000 × 6 × 9 / 100 = 4320'],
     'si_months_as_years'),
])
def test_logic_errors_are_found_and_typed_as_method_errors(q, lines, rule):
    r, rules = first_rules(q, lines)
    assert r.first_error is not None and rules[0] == rule and error_type_of(rule) == 'method'


def test_a_calculation_slip_matches_no_rule_and_is_typed_as_calculation():
    r, rules = first_rules(CI_Q, ['A = 8000 × 1.21', 'A = 9860', 'CI = 1860'])
    assert r.first_error == 1 and rules == [] and error_type_of('slip') == 'calculation'
    _, rules = first_rules('Find the simple interest on ₹2000 at 5% per annum for 2 years', ['SI = 2000 × 5 × 2 = 20000'])
    assert rules == ['si_rate_not_percent'] and error_type_of(rules[0]) == 'rule'


def test_a_logic_error_is_taught_from_the_situation_not_the_arithmetic():
    sid = c.post('/api/demo/start', json={'persona': 'confused', 'topic': 'interest'}).json()['session_id']
    u = c.post('/api/demo/step', json={'session_id': sid}).json()['update']
    assert u['message'].startswith('Your arithmetic in line 1 may well be right. The question is whether the method fits')
    assert u['ledger'][0]['id'] == 'ci_used_si' and u['ledger'][0]['error_type'] == 'method'
    u = c.post('/api/demo/step', json={'session_id': sid}).json()['update']
    assert u['move']['type'] == 'representation' and u['move']['payload']['situation']   # no algebra sandbox
    assert 'picture the situation' in u['message']
    assert u['move']['payload']['views']['table']['columns'][0] == 'Year'


def test_both_students_end_as_expected_and_the_note_names_the_error_type():
    out = {}
    for persona in ('quick', 'confused'):
        sid = c.post('/api/demo/start', json={'persona': persona, 'topic': 'interest'}).json()['session_id']
        for _ in range(16):
            r = c.post('/api/demo/step', json={'session_id': sid}).json()
            u = r['update']
            if u['phase'] not in ('mastered',):
                assert '1680' not in u['message']              # the answer never leaks before mastery
            if u['phase'] in ('mastered', 'handoff'):
                break
        out[persona] = c.get(f'/api/summary/{sid}').json()
    assert out['quick']['outcome'] == 'mastered' and out['quick']['errors'][0]['type'] == 'calculation'
    assert out['confused']['outcome'] == 'handoff' and out['confused']['errors'][0]['type'] == 'method'
    assert 'Type of error: Logic error (wrong method)' in out['confused']['teacher_note']
