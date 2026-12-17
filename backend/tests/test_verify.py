"""TC01, 02, 03, 04, 07, 08, 10."""
from verify.steps import correct_next_line, final_text, verify

DEMO = ['2(x+3)=14', '2x+3=14', '2x=11', 'x=5.5']


def test_tc01_valid_expansion_is_correct():
    r = verify(['2(x+3)=14', '2x+6=14', '2x=8', 'x=4'], '2(x+3)=14')
    assert r.first_error is None and r.statuses == ['correct'] * 4 and r.final_correct is True


def test_tc02_first_only_distribution_is_first_error():
    r = verify(DEMO, '2(x+3)=14')
    assert r.first_error == 1
    assert r.statuses == ['correct', 'first_error', 'consequential', 'consequential']
    assert r.final_correct is False


def test_tc03_reordering_is_not_flagged():
    assert verify(['x+3=14', '14=x+3', 'x=11']).first_error is None
    assert verify(['x+3=14', '3+x=14']).first_error is None


def test_tc04_sign_error():
    r = verify(['3(x-2)=9', '3x+6=9'])
    assert r.first_error == 1


def test_tc07_arithmetic_slip():
    r = verify(['2x=8', 'x=3'])
    assert r.statuses == ['correct', 'first_error']


def test_tc08_correct_answer_from_invalid_steps_is_flagged():
    r = verify(['2(x+3)=14', '2x+3=14', '2x=8', 'x=4'], '2(x+3)=14')
    assert r.first_error == 1 and r.final_correct is True
    assert 'correct_answer_from_invalid_steps' in r.flags
    assert r.statuses[2] == 'later_error'          # 2x+3=14 -> 2x=8 is a second, separate error


def test_tc10_division_by_x_is_unsupported_not_graded():
    r = verify(['x/x=1', 'x=1'])
    assert r.statuses[1] == 'unsupported' and r.first_error is None


def test_unreadable_line_is_uncertain():
    r = verify(['2(x+3)=14', '2x+?=14', 'x=4'])
    assert r.statuses == ['correct', 'uncertain', 'uncertain']


def test_question_mismatch_detected():
    assert verify(['2(x+3)=16', '2x+6=16'], '2(x+3)=14').question_mismatch is True
    assert verify(DEMO, '2(x+3)=14').question_mismatch is False


def test_hidden_answers_computed_server_side():
    assert correct_next_line('2(x+3)=14') == '2x + 6 = 14'
    assert final_text('2(x+3)=14') == 'x = 4'
