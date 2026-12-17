"""TC11: each bug reproduces its own example; unknown error gives baselines only."""
import pytest

from bugs.library import BUGS, EXAMPLES
from bugs.matcher import build_hypotheses, match_bugs
from verify.parse import parse_line
from verify.steps import same_meaning, sides_equal


@pytest.mark.parametrize('bug_id', list(BUGS))
def test_bug_reproduces_example_by_equivalence(bug_id):
    prev, buggy = EXAMPLES[bug_id]
    outs = BUGS[bug_id](parse_line(prev))
    assert any(sides_equal(o, parse_line(buggy)) for o in outs)   # never compared by printed form


@pytest.mark.parametrize('bug_id', list(BUGS))
def test_matcher_finds_bug_on_its_example(bug_id):
    prev, buggy = EXAMPLES[bug_id]
    assert bug_id in [m.bug_id for m in match_bugs(prev, buggy)]


@pytest.mark.parametrize('bug_id', list(BUGS))
def test_bug_output_is_actually_wrong(bug_id):
    prev, _ = EXAMPLES[bug_id]
    for o in BUGS[bug_id](parse_line(prev)):
        assert not same_meaning(parse_line(prev), o)


def test_rule_that_does_not_apply_returns_nothing():
    assert BUGS['dist_sign_lost'](parse_line('3(x+2)')) == []
    assert BUGS['minus_bracket'](parse_line('x+3')) == []


def test_demo_line_matches_only_dist_first_only():
    assert [(m.bug_id, m.exact) for m in match_bugs('2(x+3)=14', '2x+3=14')] == [('dist_first_only', True)]


def test_rule_applied_then_correct_work_still_matches():
    assert [(m.bug_id, m.exact) for m in match_bugs('2(x+3)=14', '2x=11')] == [('dist_first_only', False)]


def test_unknown_error_gives_baselines_only():
    hyps = build_hypotheses('2x=10', 'x=7', 2)
    assert [h.id for h in hyps] == ['slip', 'prerequisite']


def test_hypotheses_start_open_with_matcher_support():
    hyps = build_hypotheses('2(x+3)=14', '2x+3=14', 2)
    assert [h.id for h in hyps] == ['dist_first_only', 'slip', 'prerequisite']
    assert all(h.state == 'open' and h.uncertainty == 'high' for h in hyps)
    assert hyps[0].supports and hyps[0].source == 'bug_match'
