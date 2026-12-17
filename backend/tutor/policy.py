r"""Tutor policy: the whole session state machine.

    confirm -> diagnose (probe sent) -> teach (locate move or ladder rung)
            -> transfer (twin) -> teachback -> mastered
                               \-> handoff (honest message + teacher note)

Failure rules:
  - a rung fails after 2 failed check items (each retry is a FRESH item);
  - handoff after 3 failed rungs, after running off the ladder, or after 2 failed transfers;
  - 'idk' or blank counts as a failed check; unreadable/off-topic replies are asked again, not counted;
  - a failed rung is never repeated; the struggle score only drives tone.
"""
from __future__ import annotations

import random
import re
from typing import Optional

from bugs.matcher import build_hypotheses, match_bugs
from config import settings
from models import LADDER, Hypothesis, PublicMove, Session, Step, Update
from probes.select import _state, apply_evidence, choose_probe, predict, reply_value, top_hypothesis
from transfer.generate import DEMO_TWINS, check_transfer, first_error_pair, make_twin
from tutor import checks, moves
from tutor.graph import BUG_TO_CONCEPT, drills_for
from tutor.phrase import classify_reply, phrase, rubric
from tutor.sandbox import SANDBOX_CLAIMS
from verify.parse import Unsupported, line_latex, line_text, parse_line
from verify.steps import correct_next_line, final_text, same_structure, solution, verify


class PhaseError(Exception):
    """Request does not fit the session's current phase (HTTP 409)."""


# ---------------------------------------------------------------- helpers
def _latex(text: str) -> str:
    try:
        return line_latex(parse_line(text))
    except Unsupported:
        return ''


def _log(s: Session, actor: str, text: str, move_type: Optional[str] = None) -> None:
    s.log.append({'actor': actor, 'text': text, 'move': move_type, 'phase': s.phase,
                  'simulated': bool(s.persona) and actor == 'student'})


def _send(s: Session, move, prefix: str = '') -> str:
    s.pending_move = move
    msg = phrase(move, s)
    if prefix:
        msg = f'{prefix} {msg}'
    _log(s, 'tutor', msg, move.type)
    return msg


def _say(s: Session, msg: str) -> str:
    _log(s, 'tutor', msg, s.pending_move.type if s.pending_move else None)
    return msg


def update(s: Session, message: str, **extra) -> Update:
    pm = s.pending_move
    return Update(session_id=s.id, phase=s.phase, steps=s.steps, first_error=s.first_error,
                  ledger=_typed(s.hypotheses), ledger_note=s.ledger_note,
                  move=PublicMove(type=pm.type, payload=pm.payload) if pm else None,
                  message=message, struggle=s.struggle, rung=s.rung, last_experiment=s.last_experiment, **extra)


def _typed(hyps):
    from domains import typed
    return typed(hyps)


def _same(a, b) -> bool:
    try:
        return abs(float(a) - float(b)) < 1e-9
    except (TypeError, ValueError):
        return str(a) == str(b)


def record_experiment(s: Session, ask: str, answer: str, predicted: dict, matched: dict) -> None:
    """After a probe is answered (never before): what each explanation predicted, and which one matched.
    Shown in the Lab as an experiment result; the probe is never the student's own problem."""
    s.experiments += 1
    labels = {h.id: h.label for h in s.hypotheses}
    s.last_experiment = {
        'n': s.experiments, 'ask': ask, 'reply': answer,
        'results': [{'id': k, 'label': labels.get(k, k), 'predicted': str(v), 'match': bool(matched.get(k))}
                    for k, v in predicted.items()],
    }


def new_session(session_id: str, question: str, lines: list[dict], persona: Optional[str] = None) -> Session:
    steps = [Step(idx=i, text=l['text'], latex=_latex(l['text']), confidence=float(l.get('confidence', 1.0)),
                  box=l.get('box'), alt=l.get('alt', ''))
             for i, l in enumerate(lines)]
    s = Session(id=session_id, persona=persona, question=question, steps=steps)
    _set_domain(s)
    return s


def _set_domain(s: Session) -> None:
    """Deterministic topic recognition from the question text (never the LLM)."""
    from domains import detect
    p = detect(s.question)
    s.domain, s.problem = ('linear', None) if p is None else (p.domain, p.to_dict())


# ---------------------------------------------------------------- confirm
def confirm(s: Session, texts: list[str], question: Optional[str] = None) -> Update:
    if s.phase != 'confirm':
        raise PhaseError('already confirmed')
    if question:
        s.question = question.strip()
        _set_domain(s)
    texts = [t.strip() for t in texts if t.strip()]
    if not texts:
        raise PhaseError('no lines to check')
    if s.domain != 'linear':
        from domains import engine
        return engine.confirm(s, texts)
    old = {st.text: st for st in s.steps}
    res = verify(texts, s.question)
    s.steps = [Step(idx=i, text=t, latex=_latex(t), confidence=old[t].confidence if t in old else 1.0,
                    box=old[t].box if t in old else None, alt=old[t].alt if t in old else '', status=res.statuses[i])
               for i, t in enumerate(texts)]
    if res.question_mismatch:
        return update(s, _say(s, 'Line 1 does not match the question. Could you check the first line '
                                 'against the photo and fix whichever one is misread?'), question_mismatch=True)
    unreadable = [i + 1 for i, st in enumerate(res.statuses) if st == 'uncertain']
    if unreadable and (res.first_error is None or min(unreadable) < res.first_error + 1):
        return update(s, _say(s, f'I could not read line {unreadable[0]} as maths. Could you retype it?'))
    s.first_error = res.first_error
    try:
        s.correct_final = final_text(s.question)
    except Unsupported:
        s.correct_final = ''
    _log(s, 'student', 'confirmed transcription')
    s.original_steps = list(texts)

    if res.first_error is None:
        if res.final_correct:
            s.phase = 'transfer'
            s.repair_complete, s.corrected_solution = True, list(texts)
            return update(s, _start_transfer(s, prefix='Every step checks out and your answer is right.'))
        from tutor import repair
        return update(s, repair.start(s, texts, prefix='Every line so far checks out, but the solution is not '
                                                       'finished yet.'))
    from tutor import misread
    if misread.should_ask(s, texts, res.first_error):
        return update(s, misread.ask(s, texts, res.first_error))
    return update(s, diagnose_at(s, texts, res.first_error))


def diagnose_at(s: Session, texts: list[str], fe: int) -> str:
    """Build the ledger for the first wrong line `fe` and send the probe (or the locate move)."""
    s.first_error = fe
    prev, cur = texts[fe - 1], texts[fe]
    step = correct_next_line(prev)
    s.correct_step = '' if same_structure(parse_line(step), parse_line(prev)) else step
    s.hypotheses = build_hypotheses(prev, cur, fe + 1)
    bug_ids = [h.id for h in s.hypotheses if h.source == 'bug_match']
    if not bug_ids and s.persona is None:             # simulated students stay deterministic
        _ai_hypothesis(s, prev, cur, fe)
        bug_ids = [h.id for h in s.hypotheses if h.source == 'ai_proposed']
    s.target_bug = bug_ids[0] if bug_ids else None
    s.ledger_note = '' if bug_ids else 'no known pattern'
    s.concept = (s.ai_rule['concept'] if s.target_bug == 'ai_rule'
                 else BUG_TO_CONCEPT.get(s.target_bug, 'distributive_property'))
    s.bug_hits += [{'where': f'line {fe + 1}', 'bug_id': b} for b in bug_ids]
    s.phase = 'diagnose'
    return _next_probe_or_locate(s)


def _ai_hypothesis(s: Session, prev: str, cur: str, fe: int) -> None:
    """No known rule fits: let the LLM propose rules, keep only one SymPy has verified (tutor/hypothesize.py)."""
    from tutor import hypothesize
    try:
        kept = hypothesize.propose(prev, cur, fe + 1)
    except Exception:                                     # a proposal must never break the diagnosis
        kept = None
    if not kept:
        return
    s.ai_rule = kept
    bind = ', '.join(f'{k} = {v}' for k, v in kept['binding'].items())
    s.hypotheses.insert(0, Hypothesis(
        id='ai_rule', label=kept['label'], source='ai_proposed',
        supports=[f'Proposed by AI, then checked by exact maths: the rule {kept["display"]} (with {bind}) turns '
                  f'line {fe} into exactly line {fe + 1}']))


def _has_claim(s: Session) -> bool:
    return s.target_bug in SANDBOX_CLAIMS or (s.target_bug == 'ai_rule' and bool(s.ai_rule)
                                              and s.ai_rule.get('kind') == 'rewrite')


def _next_probe_or_locate(s: Session) -> str:
    if s.ai_rule and any(h.id == 'ai_rule' and h.state in ('open', 'leaning') for h in s.hypotheses):
        from tutor import hypothesize
        for probe, wrong, right in hypothesize.probes_for(s.ai_rule):
            if probe.id in s.asked_probes:
                continue
            s.asked_probes.append(probe.id)
            s.pending_preds = {'ai_rule': str(wrong), 'slip': str(right)}
            return _send(s, moves.probe_move(probe, right))
    chosen = choose_probe([h for h in s.hypotheses if h.source != 'ai_proposed'], s.asked_probes)
    if chosen is None:                       # nothing discriminates: ask the student about the step itself
        s.phase = 'teach'
        return _send(s, moves.locate_move(s))
    probe, preds = chosen
    s.asked_probes.append(probe.id)
    s.pending_preds = {k: str(v) for k, v in preds.items()}
    return _send(s, moves.probe_move(probe, predict('slip', probe)))


# ------------------------------------------------------------------ turns
def handle_turn(s: Session, text: str, confidence: Optional[int] = None) -> Update:
    if s.phase in ('confirm',):
        raise PhaseError('confirm the transcription first')
    if s.phase in ('mastered', 'handoff'):
        raise PhaseError('this session has ended; see the summary')
    s.last_experiment = None
    if s.phase == 'reread':
        from tutor import misread
        return misread.handle(s, text)
    if s.phase == 'repair':
        from tutor import repair
        return repair.handle(s, text)
    if s.domain != 'linear':
        from domains import engine
        return engine.handle_turn(s, text, confidence)
    if s.phase == 'transfer':                # typed transfer work: one step per line
        steps = [t for t in re.split(r'[\n;]+', text) if t.strip()]
        return submit_transfer(s, steps, confidence)
    mv = s.pending_move
    _log(s, 'student', text, mv.type)

    if mv.type == 'teachback':
        statement, expr = checks.TEACHBACK[moves.family(s)]
        r = rubric(statement, expr, text)
        s.teachback = {'explanation': text, **r.model_dump()}
        s.phase = 'mastered'
        s.pending_move = None
        return update(s, _say(s, 'Thank you, that is a clear explanation to keep. Your summary is ready.'))

    cls = classify_reply(mv.payload.get('ask', ''), text)
    if cls.intent in ('off_topic', 'rule_restatement'):
        return update(s, _say(s, moves.reask_template(mv, s, cls.intent)))
    idk = cls.intent == 'idk'
    if idk:
        s.struggle += 1

    if mv.type == 'probe':
        v = None if idk else reply_value(text)
        if v is None and not idk:
            return update(s, _say(s, moves.reask_template(mv, s, 'unreadable')))
        if v is not None:
            preds = {k: moves.pred_value(p) for k, p in s.pending_preds.items()}
            apply_evidence(s.hypotheses, preds, v)
            record_experiment(s, mv.payload.get('ask', ''), text, dict(s.pending_preds),
                              {k: (pv is not None and _same(pv, v)) for k, pv in preds.items()})
        s.pending_preds = {}
        s.phase = 'teach'
        return update(s, _after_probe(s))

    if mv.type == 'prerequisite' and mv.payload['stage'] == 'drill':
        g = 'wrong' if idk else checks.grade(mv.check, text)
        if g == 'unreadable':
            return update(s, _say(s, moves.reask_template(mv, s, 'unreadable')))
        s.drill_results.append({'concept': mv.payload['drill'], 'ask': mv.check.ask, 'reply': text,
                                'passed': g == 'correct'})
        s.drill_index += 1
        return update(s, _send(s, moves.rung_move(s)))

    g = 'wrong' if idk else checks.grade(mv.check, text)
    if g == 'unreadable':
        return update(s, _say(s, moves.reask_template(mv, s, 'unreadable')))

    if mv.type == 'locate':
        if g == 'correct':
            from tutor import repair
            fixed = checks.extract_line(text)
            return update(s, repair.after_fix(s, line_text(fixed) if fixed else text, 'Yes, that line is right now.'))
        s.locate_fails += 1
        s.struggle += 0 if idk else 1
        if s.locate_fails >= 2:
            s.rung = 0 if _has_claim(s) else 1
            return update(s, _enter_rung(s))
        return update(s, _send(s, moves.locate_move(s)))

    # a ladder rung's check item
    _check_evidence(s, mv.check, text)
    s.rung_history.append({'rung': LADDER[s.rung], 'item': mv.check.ask, 'reply': text, 'result': g})
    return update(s, _after_check(s, g == 'correct', idk))


def _check_evidence(s: Session, item, text: str) -> None:
    """A check answer that equals a bug's prediction is extra evidence for that bug (and Mistake DNA)."""
    bug_hyps = [h for h in s.hypotheses if h.source == 'bug_match']
    preds = checks.bug_predictions(item, [h.id for h in bug_hyps])
    for h in bug_hyps:
        if h.id not in preds:
            continue
        if checks.matches_prediction(item, text, preds[h.id]):
            h.probe_hits += 1
            h.supports.append(f'Check answer "{text.strip()[:40]}" is what this rule predicts')
            s.bug_hits.append({'where': f'check: {item.ask}', 'bug_id': h.id})
        else:
            h.probe_misses += 1
            h.weakens.append(f'Check answer "{text.strip()[:40]}" is not what this rule predicts')
        _state(h)


def _after_probe(s: Session) -> str:
    top = top_hypothesis(s.hypotheses)
    if top.id == 'slip':
        return _send(s, moves.locate_move(s))
    if top.id == 'prerequisite':
        s.rung = LADDER.index('prerequisite')
    else:
        s.target_bug = top.id
        s.concept = BUG_TO_CONCEPT.get(top.id, s.concept)
        s.rung = 0
    return _enter_rung(s)


def _enter_rung(s: Session) -> str:
    s.fails_on_rung = 0
    if LADDER[s.rung] == 'prerequisite':
        s.drill_index = 0
    if LADDER[s.rung] == 'counterexample' and not _has_claim(s):
        s.rung = 1                                  # no rule to test: start at representation
    return _send(s, moves.rung_move(s))


def _after_check(s: Session, correct: bool, idk: bool) -> str:
    if correct:
        from tutor import repair
        s.struggle = 0
        return repair.after_lesson(s, 'Yes, that is right.')
    s.fails_on_rung += 1
    if not idk:
        s.struggle += 1
    if s.fails_on_rung >= 2:
        s.failed_rungs.append(LADDER[s.rung])
        s.rung += 1
        s.fails_on_rung = 0
        if len(s.failed_rungs) >= 3 or s.rung >= len(LADDER):
            return _handoff(s, f'{len(s.failed_rungs)} teaching approaches did not work yet')
        return _enter_rung(s)
    if LADDER[s.rung] == 'prerequisite':
        s.drill_index = len(drills_for(s.concept))   # drills are not repeated on the retry
    return _send(s, moves.rung_move(s))              # a fresh check item, never the same wording


# --------------------------------------------------------------- transfer
def _start_transfer(s: Session, prefix: str = '') -> str:
    s.phase = 'transfer'
    try:
        orig = parse_line(s.question)
        orig_sol = solution(orig)
    except Unsupported:
        orig_sol = None
    if settings.demo_mode:
        text, n = DEMO_TWINS[min(s.transfer_fails, len(DEMO_TWINS) - 1)]
    else:
        avoid = tuple(a['problem'] for a in s.transfer_attempts)
        text, n = make_twin(orig_sol, random.Random(f'{s.id}:{s.transfer_fails}'), avoid)
    s.twin = {'text': text, 'solution': n}
    return _send(s, moves.transfer_move(s), prefix)


def submit_transfer(s: Session, steps: list[str], confidence: Optional[int] = None) -> Update:
    if s.phase != 'transfer' or not s.twin:
        raise PhaseError('no transfer problem is open')
    if s.domain != 'linear':
        from domains import engine
        return engine.submit_transfer(s, steps, confidence)
    _log(s, 'student', ' | '.join(steps), 'transfer')
    r = check_transfer(s, steps)
    s.transfer_attempts.append({'problem': s.twin['text'], 'steps': steps, **r.model_dump()})
    if confidence is not None:
        s.confidence.append({'value': confidence, 'problem': s.twin['text'], 'correct': r.mastered})
    if r.mastered:
        s.mastered = True
        s.phase = 'teachback'
        return update(s, _send(s, moves.teachback_move(s)), transfer_result=r)

    pair = first_error_pair(s.twin['text'], steps)
    if pair:
        for m in match_bugs(*pair):
            s.bug_hits.append({'where': f'transfer {s.twin["text"]}', 'bug_id': m.bug_id})
    s.transfer_fails += 1
    if s.transfer_fails >= 2:
        return update(s, _handoff(s, 'two transfer problems did not check out'), transfer_result=r)
    if r.final_correct and not r.valid_steps:
        lead = 'Your answer is right, but not every step checks out (or there are too few steps to check), so it does not count yet.'
    elif r.first_error is not None:
        lead = f'Check this step: line {r.first_error + 1} of your working does not follow from the line before.'
    else:
        lead = 'The working is not complete yet.'
    s.phase = 'transfer'
    return update(s, _start_transfer(s, prefix=lead), transfer_result=r)


# ---------------------------------------------------------------- handoff
def _handoff(s: Session, reason: str) -> str:
    s.phase = 'handoff'
    return _send(s, moves.handoff_move(s, reason))
