"""Move builders and their template messages.

Every move has a deterministic template so the tutor never goes silent:
templates are used in DEMO_MODE, when no Gemini key is set, and whenever an
LLM message fails validation or the leak guard.
Rules: one question per message; no final answer before mastery; the
first-error card says 'check this step', never 'wrong'.
"""
from __future__ import annotations

import sympy as sp

from models import LADDER, CheckItem, Move, Session
from probes.templates import Probe
from tutor import checks
from tutor.graph import drills_for
from tutor.sandbox import SANDBOX_CLAIMS, evaluate
from verify.parse import line_text, parse_line


def _line_no(s: Session) -> int:
    return (s.first_error or 0) + 1            # 1-based for students


def family(s: Session) -> str:
    prev = s.steps[s.first_error - 1].text if s.first_error else s.question
    if s.target_bug == 'ai_rule' and s.ai_rule:
        return s.ai_rule['family']
    return checks.family_for(s.target_bug, prev)


def check_index(s: Session) -> int:
    return 2 * s.rung + s.fails_on_rung


# ----------------------------------------------------------- builders
def probe_move(probe: Probe, correct) -> Move:
    return Move(type='probe',
                payload={'ask': probe.ask, 'probe_id': probe.id, 'kind': probe.kind, 'expr': probe.expr, 'env': probe.env},
                check=CheckItem(kind='value', ask=probe.ask, target=probe.expr, answer=str(correct)))


def locate_move(s: Session) -> Move:
    fe = s.first_error
    prev = s.steps[fe - 1].text
    explain = s.ledger_note == 'no known pattern' and s.locate_fails == 0
    ask = f'Look at line {fe + 1}. Write what it should say.'
    return Move(type='locate',
                payload={'ask': ask, 'line': fe, 'attempt': s.locate_fails + 1, 'explain_first': explain},
                check=CheckItem(kind='locate', ask=ask, target=prev, answer=s.correct_step or prev))


def rung_move(s: Session) -> Move:
    rung = LADDER[s.rung]
    fam = family(s)
    item = checks.make_check(fam, check_index(s))
    if rung == 'counterexample':
        c = s.ai_rule if s.target_bug == 'ai_rule' and s.ai_rule else SANDBOX_CLAIMS[s.target_bug]
        result = evaluate(c['claim'], c['values']).model_dump()
        return Move(type='counterexample',
                    payload={'claim': c['claim'], 'claim_display': c['display'], 'values': c['values'],
                             'result': result, 'ask': item.ask, 'attempt': s.fails_on_rung + 1},
                    check=item)
    if rung == 'representation':
        return Move(type='representation',
                    payload={'views': checks.representation(fam, s.target_bug), 'ask': item.ask,
                             'attempt': s.fails_on_rung + 1},
                    check=item)
    if rung == 'prerequisite':
        drills = drills_for(s.concept)
        if s.drill_index < len(drills):
            concept, q, a, kind = drills[s.drill_index]
            return Move(type='prerequisite',
                        payload={'stage': 'drill', 'drill': concept, 'ask': q,
                                 'index': s.drill_index + 1, 'total': len(drills)},
                        check=CheckItem(kind='drill', ask=q, target=q, answer=a))
        return Move(type='prerequisite',
                    payload={'stage': 'check', 'ask': item.ask, 'attempt': s.fails_on_rung + 1},
                    check=item)
    # faded_example: two worked examples on other problems, then the student's turn (the check item)
    return Move(type='faded_example',
                payload={'examples': [checks.worked_example(fam, 8), checks.worked_example(fam, 9)],
                         'your_turn': [line_text(parse_line(item.target)), '?'], 'ask': item.ask,
                         'attempt': s.fails_on_rung + 1},
                check=item)


def transfer_move(s: Session) -> Move:
    text = s.twin['text']
    pretty = line_text(parse_line(text))
    return Move(type='transfer',
                payload={'problem': pretty, 'problem_text': text, 'attempt': s.transfer_fails + 1,
                         'ask': f'Solve {pretty} step by step, one line per row.'},
                check=CheckItem(kind='solve', ask='transfer', target=text, answer=str(s.twin['solution'])))


def teachback_move(s: Session) -> Move:
    statement, _ = checks.TEACHBACK[family(s)]
    return Move(type='teachback', payload={'ask': f'Explain to a friend why {statement}.', 'statement': statement})


def handoff_move(s: Session, reason: str) -> Move:
    return Move(type='handoff', payload={'reason': reason, 'note_available': True})


# ---------------------------------------------------------- templates
HANDOFF_SENTENCE = 'I have not found a way that worked yet.'


def _tone(s: Session) -> str:
    if s.struggle >= 3:
        return 'That is okay, this one is genuinely tricky. '
    if s.struggle >= 1:
        return 'Good effort. '
    return ''


def template(move: Move, s: Session) -> str:
    p = move.payload
    t = move.type
    if t == 'probe':
        ask = p['ask']
        return f'Let us test an idea. {as_question(ask)}'
    if t == 'locate':
        n = p['line'] + 1
        if p.get('explain_first') and (p.get('value_check') or n == 1):
            return (f'Line {n} does not check out, and it does not match a pattern I know. '
                    f'Please check this step: what should line {n} say?')
        if p.get('explain_first'):
            return (f'Line {n} does not follow from line {n - 1}, and it does not match a pattern I know. '
                    f'Please check this step: what should line {n} say?')
        if p['attempt'] > 1:
            return f'{_tone(s)}Have another look at line {n} on its own. Can you rewrite just that line?'
        return f'Check this step: line {n} is where things change. What should line {n} say?'
    if t == 'counterexample':
        r = p['result']
        v = ', '.join(f'{k} = {val}' for k, val in p['values'].items())
        if p['attempt'] > 1:
            return f'{_tone(s)}Here is a fresh one. {p["ask"]} What do you get?'
        return (f'{_tone(s)}Your line looks like it uses the rule {p["claim_display"]}. With {v}, the left side gives '
                f'{r["left"]} but the rule gives {r["right"]}, so the rule cannot be right. You can test other numbers '
                f'in the sandbox. Now: {p["ask"]} What do you get?')
    if t == 'misread':
        return (f'Before I check line {p["line"] + 1}: I am not sure I read your handwriting right. '
                f'Is line {p["line"] + 1} exactly "{p["text"]}"? Reply yes, or type the line as you wrote it.')
    if t == 'representation':
        if p['attempt'] > 1:
            return f'{_tone(s)}Try a fresh one with the views in mind. {p["ask"]} What do you get?'
        if p.get('situation'):
            ex = str(p.get('views', {}).get('example') or '').rstrip('.')
            what = (f'The table follows a small example ({ex[0].lower() + ex[1:]}); look at what each column means.'
                    if ex else 'Look at what each column of the table means.')
            return f'{_tone(s)}Before any formula, picture the situation. {what} {p["ask"]} What do you get?'
        shows = ('the symbols, a number table and blocks all show' if p.get('views', {}).get('blocks')
                 else 'the symbols and a number table both show')
        return f'{_tone(s)}Let us look at it another way: {shows} the same thing. {p["ask"]} What do you get?'
    if t == 'prerequisite':
        if p['stage'] == 'drill':
            lead = 'Let us warm up with a few quick ones. ' if p['index'] == 1 else ''
            return f'{_tone(s)}{lead}{as_question(p["ask"])}'
        return f'{_tone(s)}{p.get("back", "Now back to brackets.")} {p["ask"]} What do you get?'
    if t == 'faded_example':
        return (f'{_tone(s)}Here are two worked examples, step by step. Now it is your turn: {p["ask"]} '
                f'What do you get?')
    if t == 'repair':
        if p.get('reminder'):
            return f'{p["reminder"]} What should line {p["line"]} say?'
        if p.get('continuing'):
            return f'What is line {p["line"]}?'
        if p.get('stale'):
            return (f'Now back to your own problem. Your lines so far check out; the lines after them were built on '
                    f'the old line, so let us redo them. What is line {p["line"]}?')
        return f'Now back to your own problem. What is line {p["line"]}?'
    if t == 'transfer' and p.get('task'):
        lead = 'Here is one more problem of the same kind.' if p['attempt'] > 1 else \
            'Nice work. Now a new problem of the same kind.'
        return f'{lead} {p["task"].rstrip(".")}. Can you work it out, one step per line?'
    if t == 'transfer':
        if p['attempt'] > 1:
            return f'Here is one more problem of the same kind. Can you solve {p["problem"]}, one step per line?'
        return f'Nice work. Now a new problem of the same kind. Can you solve {p["problem"]}, one step per line?'
    if t == 'teachback':
        return f'Every step checks out. Last thing: how would you explain to a friend why {p["statement"]}?'
    if t == 'handoff':
        return (f'{HANDOFF_SENTENCE} That is my limit, not yours. I have written a short note for your teacher '
                f'that shows what we tried, so they can pick this up with you.')
    return 'Let us keep going.'


def as_question(ask: str) -> str:
    """Exactly one question: keep a question as-is, otherwise append 'What do you get?'."""
    ask = ask.strip()
    if ask.endswith('?'):
        return ask
    return (ask if ask.endswith('.') else ask + '.') + ' What do you get?'


def reask_template(move: Move, s: Session, reason: str) -> str:
    """Unreadable / off-topic / rule-restatement replies are asked again and NOT counted."""
    lead = {'unreadable': 'I could not read that as maths, so it does not count. ',
            'off_topic': 'Let us stay with this one. ',
            'rule_restatement': 'That describes the rule. Now write the answer as maths. '}.get(reason, '')
    return lead + as_question(move.payload.get('ask', ''))


def pred_value(text: str):
    return text if text in ('all', 'none') else sp.nsimplify(text)
