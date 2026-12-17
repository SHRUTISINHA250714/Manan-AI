"""TC12, 13, 14, 16: disagreement-based probe selection and the 1-then-2 evidence rule."""
import pytest
import sympy as sp

from bugs.matcher import build_hypotheses
from probes.select import apply_evidence, choose_probe, predict, reply_value, top_hypothesis
from probes.templates import TEMPLATES


def _hyps():
    return build_hypotheses('2(x+3)=14', '2x+3=14', 2)


def test_chosen_probe_separates_top_hypotheses():
    probe, preds = choose_probe(_hyps(), [])
    assert probe.ask == 'Work out 3(x + 2) when x = 1.'
    assert preds == {'dist_first_only': 5, 'slip': 9}
    assert len(set(preds.values())) >= 2


@pytest.mark.parametrize('bug_id', list(TEMPLATES))
def test_every_template_discriminates_its_bug_from_slip(bug_id):
    for t in TEMPLATES[bug_id]:
        assert predict(bug_id, t) != predict('slip', t)


def test_no_probe_when_only_baselines():
    assert choose_probe(build_hypotheses('2x=10', 'x=7', 2), []) is None


def test_probe_not_repeated():
    first, _ = choose_probe(_hyps(), [])
    second, _ = choose_probe(_hyps(), [first.id])
    assert second.id != first.id


def test_evidence_one_then_two_rule():
    hyps = _hyps()
    _, preds = choose_probe(hyps, [])
    apply_evidence(hyps, preds, sp.Integer(5))                # bug-consistent answer
    h = {x.id: x for x in hyps}
    assert h['dist_first_only'].state == 'leaning' and h['slip'].state == 'weakened'
    apply_evidence(hyps, preds, sp.Integer(5))
    assert h['dist_first_only'].state == 'supported' and h['slip'].state == 'ruled_out'
    assert h['dist_first_only'].uncertainty == 'low'


def test_quick_answer_weakens_bug():
    hyps = _hyps()
    _, preds = choose_probe(hyps, [])
    apply_evidence(hyps, preds, sp.Integer(9))
    h = {x.id: x for x in hyps}
    assert h['dist_first_only'].state == 'weakened' and h['slip'].state == 'leaning'
    assert h['prerequisite'].state == 'open'
    assert top_hypothesis(hyps).id == 'slip'


def test_unexplained_answer_points_to_prerequisite():
    hyps = _hyps()
    _, preds = choose_probe(hyps, [])
    apply_evidence(hyps, preds, sp.Integer(7))
    assert top_hypothesis(hyps).id == 'prerequisite'


def test_mixed_evidence_returns_to_open():
    hyps = _hyps()
    _, preds = choose_probe(hyps, [])
    apply_evidence(hyps, preds, sp.Integer(5))
    apply_evidence(hyps, preds, sp.Integer(9))
    assert hyps[0].state == 'open' and hyps[0].uncertainty == 'high'


@pytest.mark.parametrize('text,value', [('9', 9), ('x = 7', 7), ('I think it is 9', 9), ('3*1+6=9', 9),
                                        ('idk', None), ('banana', None)])
def test_reply_value(text, value):
    assert reply_value(text) == (None if value is None else sp.Integer(value))
