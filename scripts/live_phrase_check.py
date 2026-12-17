"""Run both simulated students with DEMO_MODE off, so Gemini phrases every tutor message.
Counts how many messages came from the LLM vs the template fallback, and re-checks each against the guard.
Run from manan-ai/backend with its venv."""
import sys

sys.path.insert(0, '.')
from config import settings  # noqa: E402

settings.demo_mode = False
from demo.personas import Persona, load_cache  # noqa: E402
from tutor import phrase as ph  # noqa: E402
from tutor import policy  # noqa: E402
from tutor.guard import leaks  # noqa: E402
from tutor.moves import template  # noqa: E402

stats = {'llm': 0, 'template': 0, 'bad': 0}
orig = ph.phrase


def spy(move, s):
    out = orig(move, s)
    kind = 'template' if out == template(move, s) else 'llm'
    stats[kind] += 1
    if move.type != 'handoff' and (out.count('?') != 1 or leaks(out, s)):
        stats['bad'] += 1
    print(f'   [{kind:8}] {move.type:<14} {out[:110]}')
    return out


policy.phrase = spy
for persona in ('quick', 'confused'):
    print(f'\n=== {persona} (simulated), live phrasing ===')
    c = load_cache(persona)
    s, p = policy.new_session('live-' + persona, c['question'], c['lines'], persona=persona), Persona(persona)
    policy.confirm(s, [st.text for st in s.steps])
    for _ in range(25):
        if s.phase in ('mastered', 'handoff'):
            break
        if s.phase == 'transfer':
            policy.submit_transfer(s, p.transfer_steps(s.twin['text']), p.confidence())
        else:
            policy.handle_turn(s, p.reply(s.pending_move))
    print('   ended in:', s.phase)
print('\n', stats)
