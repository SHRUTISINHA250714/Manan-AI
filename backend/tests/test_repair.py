"""Finishing the student's OWN solution: fix a line, continue from it, a new mistake is taught where it
happens, a repeated mistake gets a reminder first, and the finished solution is the student's own.
The worked solution is only shown after the session ends and never counts as mastery."""
from fastapi.testclient import TestClient

from domains import detect, get
from domains.engine import verify_lines
from main import app
from tutor.repair import linear_solution
from verify.parse import parse_line
from verify.steps import same_meaning

c = TestClient(app)


def start(question, steps):
    r = c.post('/api/start', json={'question': question, 'steps': steps}).json()
    u = c.post('/api/confirm', json={'session_id': r['session_id'], 'steps': steps}).json()
    return r['session_id'], u


def turn(sid, text):
    r = c.post('/api/turn', json={'session_id': sid, 'text': text})
    assert r.status_code == 200, r.text
    return r.json()


def test_user_example_fix_line_two_continue_then_a_second_mistake_is_taught_too():
    sid, u = start('3(2x - 4) + 5 = 19', ['3(2x - 4) + 5 = 19', '6x - 4 + 5 = 19', '6x + 1 = 19', '6x = 18', 'x = 3'])
    assert u['first_error'] == 1 and u['ledger'][0]['id'] == 'dist_first_only' and u['move']['type'] == 'probe'
    u = turn(sid, '9')                                     # the probe: answered like a slip
    assert u['move']['type'] == 'locate'
    u = turn(sid, '6x - 12 + 5 = 19')                      # line 2 fixed
    assert u['phase'] == 'repair' and u['move']['payload']['line'] == 3
    assert u['move']['payload']['accepted'] == ['3(2x - 4) + 5 = 19', '6x - 12 + 5 = 19']
    assert u['move']['payload']['stale'] == ['6x + 1 = 19', '6x = 18', 'x = 3']   # built on the old line 2
    u = turn(sid, '6x - 7 = 19')
    assert u['phase'] == 'repair' and u['move']['payload']['line'] == 4
    u = turn(sid, '6x = 19 - 7')                           # a NEW mistake: sign not changed across =
    assert u['phase'] in ('diagnose', 'teach') and u['first_error'] == 3
    assert 'transpose_no_flip' in [h['id'] for h in u['ledger']]
    assert [s['text'] for s in u['steps']] == ['3(2x - 4) + 5 = 19', '6x - 12 + 5 = 19', '6x - 7 = 19', '6x = 19 - 7']
    for _ in range(4):                                     # answer probes like a slip until asked for the line
        if u['move']['type'] == 'locate':
            break
        u = turn(sid, 'x = 7' if 'x + 5' in u['move']['payload']['ask'] else '9')
    if u['move']['type'] != 'locate':                      # (the tutor may teach instead; both are fine)
        return
    u = turn(sid, '6x = 26')
    assert u['phase'] == 'repair' and u['move']['payload']['line'] == 5
    u = turn(sid, 'x = 13/3')
    assert u['phase'] == 'transfer' and 'Your solution is now complete' in u['message']
    sm = c.get(f'/api/summary/{sid}').json()
    assert sm['corrected_solution'] == ['3(2x - 4) + 5 = 19', '6x - 12 + 5 = 19', '6x - 7 = 19', '6x = 26', 'x = 13/3']
    assert [e['line'] for e in sm['errors']] == [2, 4]
    assert sm['original_steps'][1] == '6x - 4 + 5 = 19'


def test_a_rule_already_taught_gets_a_reminder_first():
    sid, u = start('3x + 4 = x + 10', ['3x + 4 = x + 10', '3x = x + 10 + 4', '2x = 14', 'x = 7'])
    assert u['ledger'][0]['id'] == 'transpose_no_flip' and u['move']['type'] == 'probe'
    u = turn(sid, 'x = 17')                                # the probe x + 5 = 12, answered with the wrong rule
    assert u['ledger'][0]['state'] == 'leaning' and u['move']['type'] == 'counterexample'
    ask = u['move']['payload']['ask']                      # 'Solve x + b = c. What is x?': answer it correctly
    import re
    b_, c_ = map(int, re.search(r'x \+ (\d+) = (\d+)', ask).groups())
    u = turn(sid, f'x = {c_ - b_}')
    assert u['phase'] == 'repair' and u['move']['payload']['accepted'] == ['3x + 4 = x + 10']
    assert u['move']['payload']['line'] == 2
    u = turn(sid, '3x = x + 6')
    assert u['phase'] == 'repair'
    u = turn(sid, '3x + x = 6')                            # the SAME rule again, this time with the x term
    assert u['phase'] == 'repair' and 'same pattern' in u['message'] and u['message'].count('?') == 1
    u = turn(sid, '3x - x = 6')
    u = turn(sid, '2x = 6\nx = 3')
    assert u['phase'] == 'transfer'
    sm = c.get(f'/api/summary/{sid}').json()
    assert sm['corrected_solution'] == ['3x + 4 = x + 10', '3x = x + 6', '3x - x = 6', '2x = 6', 'x = 3']


def test_a_repeated_rule_is_diagnosed_in_full_if_the_reminder_does_not_work():
    sid, u = start('3x + 4 = x + 10', ['3x + 4 = x + 10', '3x = x + 10 + 4'])
    turn(sid, 'x = 17')
    import re
    b_, c_ = map(int, re.search(r'x \+ (\d+) = (\d+)', c.get(f'/api/session/{sid}').json()['pending_move']['payload']['ask']).groups())
    turn(sid, f'x = {c_ - b_}')
    turn(sid, '3x = x + 6')
    u = turn(sid, '3x + x = 6')
    assert 'same pattern' in u['message']
    u = turn(sid, '3x + x = 6')                            # reminder did not help: full diagnosis of line 3
    assert u['phase'] in ('diagnose', 'teach') and u['first_error'] == 2


def test_incomplete_working_is_finished_not_rejected():
    sid, u = start('4(x - 2) = 12', ['4(x - 2) = 12', '4x - 8 = 12'])
    assert u['phase'] == 'repair' and u['move']['payload']['line'] == 3 and u['first_error'] is None
    u = turn(sid, '4x = 20')
    u = turn(sid, 'x = 5')
    assert u['phase'] == 'transfer'


def test_copy_and_unreadable_lines_do_not_count():
    sid, u = start('4(x - 2) = 12', ['4(x - 2) = 12', '4x - 8 = 12'])
    u = turn(sid, '4x - 8 = 12')
    assert u['phase'] == 'repair' and 'same as the line before' in u['message'] and u['message'].count('?') == 1
    u = turn(sid, 'banana')
    assert u['phase'] == 'repair' and u['move']['payload']['line'] == 3


def test_stuck_while_finishing_hands_off_and_the_worked_solution_can_then_be_shown():
    sid, u = start('4(x - 2) = 12', ['4(x - 2) = 12', '4x - 8 = 12'])
    assert c.post('/api/solution', json={'session_id': sid}).status_code == 409      # not while working
    for _ in range(3):
        u = turn(sid, 'idk')
    assert u['phase'] == 'handoff'
    sm = c.get(f'/api/summary/{sid}').json()
    assert sm['partial_solution'] == ['4(x - 2) = 12', '4x - 8 = 12'] and sm['solution_available']
    r = c.post('/api/solution', json={'session_id': sid}).json()
    assert [s['line'] for s in r['steps']] == ['4(x - 2) = 12', '4x - 8 = 12', '4x = 20', 'x = 5']
    assert all(s['reason'] for s in r['steps']) and 'does not count' in r['note']
    sm = c.get(f'/api/summary/{sid}').json()
    assert sm['solution_shown'] and 'worked solution was shown' in sm['teacher_note']


def test_linear_worked_solutions_are_verified():
    for q in ['3(2x - 4) + 5 = 19', '5x - 3 = 2x + 9', '7 - (x + 2) = 1', '2(x + 1) = 3(x - 1)', 'x/2 + 3 = 8']:
        eq = parse_line(q)
        steps = linear_solution(q)
        assert steps[-1][0].startswith('x = ')
        assert all(same_meaning(parse_line(t), eq) for t, _ in steps)


def test_every_topic_worked_solution_checks_out_line_by_line():
    from domains import DOMAINS
    for name, dom in DOMAINS.items():
        kinds = {k for r in dom.rules.values() for k in r.kinds}
        for kind in kinds:
            for i in range(12):
                p = dom.instance(kind, i)
                steps = dom.solution_steps(p)
                res = verify_lines(dom, [t for t, _ in steps], p)
                assert res.first_error is None and res.final_correct, (name, p.text, steps, res.statuses)


def test_new_topic_fix_then_finish_own_solution():
    q = 'Find the sum of the first 10 terms of the AP 2, 5, 8, ...'
    sid, u = start(q, ['a = 2, d = 3, n = 10', 'S10 = 10/2 × (4 + 10 × 3)', 'S10 = 5 × 34', 'S10 = 170'])
    assert u['first_error'] == 1 and 'ap_n_not_n_minus_1' in [h['id'] for h in u['ledger']]
    for _ in range(12):                                    # play the correct answer to whatever is asked
        if u['phase'] != 'diagnose' and u['phase'] != 'teach':
            break
        mv = u['move']
        if mv['type'] == 'locate':
            u = turn(sid, 'S10 = 10/2 × (4 + 9 × 3)')
            continue
        if mv['type'] == 'prerequisite' and mv['payload']['stage'] == 'drill':
            u = turn(sid, 'idk')
            continue
        p = detect(mv['payload'].get('expr') or mv['payload']['ask'])
        u = turn(sid, str(get('ap').answer(p)))
    assert u['phase'] in ('repair', 'transfer')
    if u['phase'] == 'repair':
        u = turn(sid, 'S10 = 5 × 31\nS10 = 155')
    assert u['phase'] == 'transfer'
    sm = c.get(f'/api/summary/{sid}').json()
    assert sm['corrected_solution'][-1] == 'S10 = 155' and sm['repair_complete']
    assert sm['corrected_solution'][1] == 'S10 = 10/2 × (4 + 9 × 3)'       # the student's own fixed line


def test_a_correct_but_unsimplified_last_line_is_not_a_finished_solution():
    from domains.base import simple_value_text
    assert simple_value_text('39') and simple_value_text('-1/2') and simple_value_text('3sqrt(3)/2')
    assert simple_value_text('sqrt(3)/2 + 1') and simple_value_text('(3, -5/2)') and simple_value_text('2 × sqrt(13)')
    assert not simple_value_text('5 × 31') and not simple_value_text('3 + 36') and not simple_value_text('10/2(4 + 27)')
    q = get('quadratic')
    assert q.is_final_form('x = 2 or x = 3') and q.is_final_form('x = 2, 3') and q.is_final_form('x = (5 ± 1)/2') is False
    assert not q.is_final_form('(x - 2)(x - 3) = 0')
    sid, u = start('Find the 10th term of the AP 3, 7, 11, ...', ['a = 3, d = 4', 'a10 = 3 + 9 × 4'])
    assert u['phase'] == 'repair'                          # right so far, but not finished
    u = turn(sid, 'a10 = 39')
    assert u['phase'] == 'transfer'
