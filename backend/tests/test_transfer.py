"""TC24, 25, 26: twin generation and strict mastery."""
import random

from models import Session
from transfer.generate import check_transfer, make_twin, solve_steps
from transfer.mission import make_mission
from verify.parse import parse_line
from verify.steps import solution


def test_twin_has_integer_solution_and_differs_from_original():
    rng = random.Random(1)
    for _ in range(50):
        text, n = make_twin(4, rng)
        sol = solution(parse_line(text))
        assert sol == n and sol.is_Integer and n != 4


def _s(twin='3(x+4)=21', n=3):
    return Session(id='t', question='2(x+3)=14', steps=[], twin={'text': twin, 'solution': n})


def test_valid_steps_and_correct_answer_is_mastery():
    assert check_transfer(_s(), solve_steps('3(x+4)=21')).mastered


def test_correct_answer_from_invalid_steps_is_not_mastery():
    r = check_transfer(_s(), ['3x+4=21', '3x=9', 'x=3'])          # wrong line, right answer
    assert r.final_correct and not r.valid_steps and not r.mastered


def test_bare_answer_is_not_mastery():
    r = check_transfer(_s(), ['x=3'])
    assert r.final_correct and not r.mastered


def test_unreadable_step_is_not_mastery():
    r = check_transfer(_s(), ['3x+12=21', '3x=?', 'x=3'])
    assert not r.mastered


def test_revealed_answer_blocks_mastery():
    s = _s()
    s.answer_revealed = True
    assert not check_transfer(s, solve_steps('3(x+4)=21')).mastered


def test_copied_problem_line_is_ignored_and_expanded_first_line_kept():
    assert check_transfer(_s(), ['3(x+4)=21', '3x+12=21', '3x=9', 'x=3']).mastered
    assert check_transfer(_s(), ['3x+12=21', '3x=9', 'x=3']).mastered


def test_mission_problems_are_verified():
    m = make_mission('seed')
    assert [x['stage'] for x in m] == ['recognise', 'apply', 'transfer']
