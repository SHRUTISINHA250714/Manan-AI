"""TC15, 16: one counterexample disproves; one match never proves."""
import pytest

from tutor.sandbox import SANDBOX_CLAIMS, evaluate
from verify.parse import Unsupported


def test_first_only_rule_gives_counterexample():
    r = evaluate('a(b+c)=ab+c', {'a': 2, 'b': 3, 'c': 4})
    assert (r.left, r.right, r.equal) == ('14', '10', False)
    assert r.left_work == '2(3 + 4) = 14' and r.right_work == '2*3 + 4 = 10'
    assert 'not true in general' in r.message


def test_true_identity_is_not_called_proven():
    r = evaluate('a(b+c)=ab+ac', {'a': 2, 'b': 3, 'c': 4})
    assert r.equal is True
    assert 'does not prove' in r.message and 'proven' not in r.message.replace('does not prove', '')


def test_wrong_rule_can_match_by_coincidence_without_being_proven():
    r = evaluate('a(b+c)=ab+c', {'a': 1, 'b': 3, 'c': 4})       # a = 1 hides the error
    assert r.equal is True and 'does not prove' in r.message


@pytest.mark.parametrize('bug_id', list(SANDBOX_CLAIMS))
def test_every_claim_has_a_default_counterexample(bug_id):
    c = SANDBOX_CLAIMS[bug_id]
    assert evaluate(c['claim'], c['values']).equal is False


@pytest.mark.parametrize('claim,values', [('a(b+c)', {'a': 1, 'b': 1, 'c': 1}), ('a+b=c', {'a': 1}),
                                          ('a=b', {'a': 5000, 'b': 1}), ('a+d=b', {'a': 1, 'b': 2, 'd': 3})])
def test_bad_sandbox_input_rejected(claim, values):
    with pytest.raises(Unsupported):
        evaluate(claim, values)
