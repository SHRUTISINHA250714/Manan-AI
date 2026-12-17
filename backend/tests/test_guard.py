"""Leak rule: the answer is never shown before transfer; templates never leak."""
from demo.personas import Persona, load_cache
from tutor import policy
from tutor.guard import leaks
from tutor.moves import template


def _diag():
    c = load_cache('confused')
    s = policy.new_session('g', c['question'], c['lines'], persona='confused')
    policy.confirm(s, [st.text for st in s.steps])
    return s


def test_message_with_final_answer_before_transfer_is_rejected():
    s = _diag()
    assert s.correct_final == 'x = 4'
    assert leaks('So the answer is x = 4, well done', s)
    assert leaks('it should be 2x+6=14', s)
    assert leaks('4 = x', s)


def test_no_false_positive_on_similar_text():
    s = _diag()
    assert not leaks('x = 40 is not it', s)
    assert not leaks('look at 2x = 4 again', s)
    assert not leaks('Work out 3(x + 2) when x = 1.', s)


def test_transfer_phase_guards_the_twin_answer():
    s = _diag()
    policy.handle_turn(s, '5')
    policy.handle_turn(s, '5x+5')
    assert s.phase == 'repair'
    assert leaks('so x = 4', s)                       # while finishing, the ORIGINAL answer is still guarded
    policy.handle_turn(s, '2x+6=14\n2x=8\nx=4')
    assert s.phase == 'transfer'
    assert leaks('the answer is x = 3', s)          # twin 3(x+4)=21 in DEMO_MODE


def test_templates_never_leak_in_either_path():
    for persona in ('quick', 'confused'):
        c = load_cache(persona)
        s, p = policy.new_session('t' + persona, c['question'], c['lines'], persona=persona), Persona(persona)
        policy.confirm(s, [st.text for st in s.steps])
        for _ in range(25):
            if s.phase in ('mastered', 'handoff', 'teachback'):
                break
            assert not leaks(template(s.pending_move, s), s)
            if s.phase == 'transfer':
                policy.submit_transfer(s, p.transfer_steps(s.twin['text']))
            else:
                policy.handle_turn(s, p.reply(s.pending_move))


def test_sentence_punctuation_does_not_hide_a_leak():
    s = _diag()
    assert leaks('Easy: x = 4. Want another?', s)
    assert leaks('Check this.x = 4', s)
    assert not leaks('x = 4.5 is a different number', s)
