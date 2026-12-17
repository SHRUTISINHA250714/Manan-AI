"""TC17, 18, 19, 22, 23: ladder, failure rules, handoff. Personas drive the engine directly (no API)."""
from demo.personas import Persona, load_cache
from models import LADDER
from tutor import policy


def _session(persona):
    c = load_cache(persona)
    return policy.new_session('t-' + persona, c['question'], c['lines'], persona=persona)


def _run(persona, max_turns=25):
    s, p = _session(persona), Persona(persona)
    trace = [policy.confirm(s, [st.text for st in s.steps]).move.type]
    for _ in range(max_turns):
        if s.phase in ('mastered', 'handoff'):
            break
        if s.phase == 'transfer':
            u = policy.submit_transfer(s, p.transfer_steps(s.twin['text']), p.confidence())
        else:
            u = policy.handle_turn(s, p.reply(s.pending_move))
        trace.append(u.move.type if u.move else None)
    return s, trace


def test_quick_path_probe_locate_transfer_mastered():
    s, trace = _run('quick')
    assert trace == ['probe', 'locate', 'repair', 'transfer', 'teachback', None]
    assert s.corrected_solution == ['2(x+3)=14', '2x + 6 = 14', '2x = 8', 'x = 4'] and s.repair_complete
    assert s.phase == 'mastered' and s.mastered and not s.answer_revealed
    assert s.teachback['mentions_every_term'] and s.teachback['gives_a_reason']


def test_confused_path_fails_three_rungs_then_handoff():
    s, trace = _run('confused')
    assert s.phase == 'handoff'
    assert s.failed_rungs == ['counterexample', 'representation', 'prerequisite']
    assert trace[0] == 'probe' and trace[-1] == 'handoff'
    assert [d['passed'] for d in s.drill_results] == [True, True, False]


def test_failed_rung_never_repeated_and_items_always_fresh():
    s, _ = _run('confused')
    rungs = [r['rung'] for r in s.rung_history]
    for i, r in enumerate(LADDER[:3]):
        assert rungs.count(r) == 2                        # exactly two check items per failed rung
    items = [r['item'] for r in s.rung_history]
    assert len(items) == len(set(items))                  # never the same check item twice


def test_idk_counts_as_failed_check_and_unreadable_does_not():
    s = _session('confused')
    policy.confirm(s, [st.text for st in s.steps])
    policy.handle_turn(s, '5')                            # probe -> rung 0
    assert s.pending_move.type == 'counterexample'
    policy.handle_turn(s, 'banana purple')                # off topic: asked again, not counted
    assert s.fails_on_rung == 0
    policy.handle_turn(s, 'x+?')                          # unreadable: not counted
    assert s.fails_on_rung == 0
    policy.handle_turn(s, 'idk')                          # counted
    assert s.fails_on_rung == 1
    policy.handle_turn(s, '')                             # blank counted -> rung 0 failed
    assert s.failed_rungs == ['counterexample'] and LADDER[s.rung] == 'representation'


def test_check_requires_expanded_form():
    s = _session('confused')
    policy.confirm(s, [st.text for st in s.steps])
    policy.handle_turn(s, '5')
    policy.handle_turn(s, '5(x+1)')                       # copying the task back is not expanding
    assert s.fails_on_rung == 1


def test_correct_check_goes_back_to_the_own_problem_then_transfer():
    s = _session('confused')
    policy.confirm(s, [st.text for st in s.steps])
    policy.handle_turn(s, '5')
    u = policy.handle_turn(s, '5x + 5')
    assert u.phase == 'repair' and u.move.type == 'repair' and u.move.payload['line'] == 2
    assert u.move.payload['accepted'] == ['2(x+3)=14']
    u = policy.handle_turn(s, '2x + 6 = 14\n2x = 8\nx = 4')
    assert u.phase == 'transfer' and u.move.type == 'transfer' and s.repair_complete


def test_no_known_pattern_asks_about_the_step():
    s = policy.new_session('np', '2x=10', [{'text': '2x=10'}, {'text': 'x=7'}])
    u = policy.confirm(s, ['2x=10', 'x=7'])
    assert u.ledger_note == 'no known pattern' and u.move.type == 'locate'
    assert [h.id for h in u.ledger] == ['slip', 'prerequisite']


def test_prerequisite_top_starts_at_rung_two():
    s = _session('confused')
    policy.confirm(s, [st.text for st in s.steps])
    u = policy.handle_turn(s, '7')                        # fits no rule
    assert u.move.type == 'prerequisite' and LADDER[s.rung] == 'prerequisite'


def test_two_failed_transfers_hand_off():
    s = _session('quick')
    policy.confirm(s, [st.text for st in s.steps])
    policy.handle_turn(s, '9')
    policy.handle_turn(s, '2x+6=14')
    assert s.phase == 'repair'
    policy.handle_turn(s, '2x=8\nx=4')
    assert s.phase == 'transfer'
    policy.submit_transfer(s, ['3x+4=21', '3x=17', 'x=17/3'])
    assert s.phase == 'transfer' and s.transfer_fails == 1
    u = policy.submit_transfer(s, ['4x+2=28', '4x=26', 'x=6.5'])
    assert u.phase == 'handoff' and u.move.type == 'handoff'


def test_correct_original_goes_straight_to_transfer():
    s = policy.new_session('ok', '2(x+3)=14', [{'text': t} for t in ['2(x+3)=14', '2x+6=14', '2x=8', 'x=4']])
    u = policy.confirm(s, ['2(x+3)=14', '2x+6=14', '2x=8', 'x=4'])
    assert u.phase == 'transfer' and u.first_error is None


def test_one_question_per_message_in_both_paths():
    for persona in ('quick', 'confused'):
        s, _ = _run(persona)
        for e in s.log:
            if e['actor'] == 'tutor' and e['move'] not in ('handoff', None, 'teachback'):
                assert e['text'].count('?') == 1, e['text']
