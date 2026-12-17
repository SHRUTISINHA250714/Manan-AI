"""LLM proposes wrong rules, SymPy disposes: only a rule that reproduces the student's step exactly is kept,
and it is then tested by a probe like any other hypothesis. The LLM is mocked here (no network)."""
from fastapi.testclient import TestClient

from main import app
from tutor import hypothesize, policy
from tutor.hypothesize import Proposal, Proposals, check, probes_for

c = TestClient(app)
FRACTIONS = ('x/2 + x/3 = 5', '2x/5 = 5')                       # adds tops and bottoms: not in the library
GOOD = Proposal(label='Adds the tops and the bottoms of two fractions', claim='a/b+a/c=2a/(b+c)',
                binding={'a': 'x', 'b': '2', 'c': '3'}, concept='multiplication', family='combine')


def test_a_rule_that_reproduces_the_step_is_kept_with_fresh_probes():
    kept = check(*FRACTIONS, GOOD)
    assert kept and kept['display'] == 'a/b + a/c = 2a/(b + c)'
    probe, wrong, right = probes_for(kept)[0]
    assert wrong != right and '/2 + ' not in probe.ask                # fresh numbers, never the student's line


def test_proposals_that_do_not_fit_are_rejected():
    wrong_binding = GOOD.model_copy(update={'binding': {'a': 'x', 'b': '2', 'c': '5'}})     # not in the line
    true_law = GOOD.model_copy(update={'claim': 'a/b+a/c=a(b+c)/(bc)'})                       # not a mistake
    any_slip = Proposal(label='x', claim='a=a-c', binding={'a': '5', 'c': '1'})              # explains anything
    other_step = Proposal(label='x', claim='a/b+a/c=2a/(b+c)', binding={'a': 'x', 'b': '2', 'c': '3'})
    assert not check(*FRACTIONS, wrong_binding) and not check(*FRACTIONS, true_law)
    assert not check(*FRACTIONS, any_slip) and not check('x/2 + x/3 = 5', 'x/5 = 5', other_step)
    assert not check(*FRACTIONS, Proposal(label='x', claim='__import__("os")', binding={}))


def start(monkeypatch, proposals):
    monkeypatch.setattr(hypothesize.settings, 'ai_hypotheses', True)
    monkeypatch.setattr(type(hypothesize.settings), 'llm_configured', property(lambda self: True))
    monkeypatch.setattr('tutor.phrase._llm_json', lambda prompt, schema: proposals if schema is Proposals else None)
    s = policy.new_session('ai-test', FRACTIONS[0], [{'text': t, 'confidence': 1.0} for t in FRACTIONS])
    return s, policy.confirm(s, list(FRACTIONS))


def test_a_verified_proposal_enters_the_ledger_and_the_students_answer_decides(monkeypatch):
    s, u = start(monkeypatch, Proposals(candidates=[Proposal(label='bad', claim='a=a-c', binding={'a': '5', 'c': '1'}),
                                                    GOOD]))
    assert u.ledger[0].id == 'ai_rule' and u.ledger[0].source == 'ai_proposed' and u.ledger_note == ''
    assert 'checked by exact maths' in u.ledger[0].supports[0]
    assert u.move.type == 'probe' and u.move.payload['probe_id'] == 'ai1'
    wrong = s.pending_preds['ai_rule']
    u = policy.handle_turn(s, wrong)                                  # answers as the rule predicts
    assert u.ledger[0].state == 'leaning' and u.move.type == 'counterexample'
    assert u.move.payload['claim'] == 'a/b+a/c=2a/(b+c)'               # the sandbox tests the AI's rule


def test_no_proposal_or_no_llm_keeps_the_old_behaviour(monkeypatch):
    s, u = start(monkeypatch, None)
    assert u.ledger_note == 'no known pattern' and all(h.source != 'ai_proposed' for h in u.ledger)
    assert s.ai_rule is None


def test_the_ai_rule_never_reaches_the_browser(monkeypatch):
    s, u = start(monkeypatch, Proposals(candidates=[GOOD]))
    body = u.model_dump_json()
    assert 'ai_rule"' not in body.replace('"id":"ai_rule"', '') and 'binding' not in body
