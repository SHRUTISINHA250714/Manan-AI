"""The tutor loop for the non-linear domains.

Same phases, ladder, ledger rules, failure rules, leak guard and handoff as tutor/policy.py;
only the maths behind each step comes from the session's Domain. policy.py dispatches here
when session.domain != 'linear', so the linear path is untouched.
"""
from __future__ import annotations

import json
import random
import re
from dataclasses import dataclass, field
from typing import Any, Optional

from bugs.library import BASELINE_LABELS
from config import settings
from domains import get as get_domain
from domains.base import Domain, Problem, fmt_value, nice, read_labelled, same_value, show, split_statements
from models import LADDER, CheckItem, Hypothesis, Move, Session, Step, TransferResult, Update
from probes.select import _state, top_hypothesis
from tutor.phrase import classify_reply, rubric
from tutor.sandbox import evaluate

N_ITEMS = 12


# ================================================================ line checks
@dataclass
class LineCheck:
    status: str                                # ok | wrong | formula | unreadable
    value: Any = None                          # the deciding value (the first wrong one, if wrong)
    q: Optional[str] = None                    # quantity the line claims to be (None: unlabelled)
    values: list = field(default_factory=list)
    context: str = ''                          # trig: the term a fact line is about


def check_line(dom: Domain, text: str, p: Problem) -> LineCheck:
    custom = getattr(dom, 'check_line', None)
    if custom:
        return custom(text, p)
    truth = dom.quantities(p)
    results = []
    for st in split_statements(text):
        r = dom.read_line(st, p)
        if r.kind != 'value':
            results.append(LineCheck(r.kind))
            continue
        q = dom.label_to_q(r.label, p)
        targets = [truth[q]] if q in truth else list(truth.values())
        q = q if q in truth else None
        if any(all(same_value(v, t, r.approx) for v in r.values) for t in targets):
            results.append(LineCheck('ok', r.values[-1], q, r.values))
            continue
        dev = r.values[-1]
        if q is not None:
            dev = next(v for v in r.values if not same_value(v, targets[0], r.approx))
        results.append(LineCheck('wrong', dev, q, r.values))
    for c in results:
        if c.status == 'wrong':
            return c
    oks = [c for c in results if c.status == 'ok']
    if oks:
        return oks[-1]
    return results[0] if results else LineCheck('unreadable')


def line_rules(dom: Domain, chk: LineCheck, p: Problem) -> list[str]:
    custom = getattr(dom, 'line_rules', None)
    if custom:
        return custom(chk, p)
    hits = []
    for rid, rule in dom.rules.items():
        if p.kind not in rule.kinds:
            continue
        rq = dom.rule_quantities(rid, p)
        keys = [chk.q] if chk.q else list(rq.keys())
        if any(same_value(chk.value, c, True) for k in keys for c in rq.get(k, [])):
            hits.append(rid)
    return hits


@dataclass
class DomainVerify:
    statuses: list
    first_error: Optional[int]
    final_correct: bool
    checks: list


def verify_lines(dom: Domain, texts: list[str], p: Problem) -> DomainVerify:
    statuses, first, wrong_vals, checks = [], None, [], []
    matched_q = set()
    for i, t in enumerate(texts):
        c = check_line(dom, t, p)
        checks.append(c)
        if c.status == 'unreadable':
            statuses.append('uncertain')
        elif c.status == 'formula':
            statuses.append('unsupported')
        elif c.status == 'ok':
            statuses.append('correct')
            matched_q.add(c.q)
        elif first is None:
            first = i
            statuses.append('first_error')
            wrong_vals.append(c.value)
        else:
            carried = any(same_value(c.value, w, True) for w in wrong_vals) or (
                isinstance(c.value, frozenset) and any(same_value(x, w, True) for x in c.value for w in wrong_vals
                                                       if not isinstance(w, (frozenset, tuple))))
            statuses.append('consequential' if carried else 'later_error')
            wrong_vals.append(c.value)
    ans = dom.answer(p)
    last_i = next((i for i in range(len(checks) - 1, -1, -1) if checks[i].status in ('ok', 'wrong')), None)
    final = checks[last_i] if last_i is not None else None
    final_ok = bool(final and final.status == 'ok' and same_value(final.value, ans, True)
                    and dom.is_final_form(texts[last_i]))
    if not final_ok and isinstance(ans, tuple) and {'x', 'y'} <= matched_q and first is None:
        final_ok = True                          # x and y found on separate lines
    if (first is None and final is not None and final.status == 'ok' and not final_ok
            and dom.is_final_form(texts[last_i]) and not same_value(final.value, ans, True)
            and any(dom.applies(r, p) and same_value(final.value, dom.predicted_answer(r, p), True)
                    for r in dom.rules)):
        # every line is right, but the last one answers a different question (the amount, not the
        # interest): a logic error at the end, not a calculation error
        first = last_i
        statuses[last_i] = 'first_error'
        checks[last_i] = LineCheck('wrong', final.value, 'ans', final.values)
    return DomainVerify(statuses, first, final_ok, checks)


# ================================================================ helpers
def _dom(s: Session) -> tuple[Domain, Problem]:
    return get_domain(s.domain), Problem.from_dict(s.problem)


def _policy():
    from tutor import policy
    return policy


def _item(inst: Problem, dom: Domain) -> CheckItem:
    return CheckItem(kind='value', ask=_ask(inst), target=json.dumps(inst.to_dict()), answer=fmt_value(dom.answer(inst)))


def _ask(inst: Problem) -> str:
    t = inst.text
    return t if t.endswith(('.', '?')) else t + '.'


def item_problem(item: CheckItem) -> Optional[Problem]:
    try:
        return Problem.from_dict(json.loads(item.target))
    except (ValueError, KeyError, TypeError):
        return None


def _instances(dom: Domain, p: Problem, start: int, rule: Optional[str], avoid: list[dict]) -> Problem:
    """A fresh problem of the same kind: never the student's own, never one already used,
    and (when a rule is targeted) one where the rule gives a different answer."""
    fallback = None
    for k in range(N_ITEMS):
        inst = dom.instance(p.kind, start + k)
        if inst.params == p.params or inst.params in avoid:
            continue
        fallback = fallback or inst
        if rule is None or rule not in dom.rules or dom.applies(rule, inst):
            return inst
    return fallback or dom.instance(p.kind, start + 1)


def grade_value(dom: Domain, inst: Problem, text: str) -> str:
    v = dom.read_answer(text, inst)
    if v is None:
        return 'unreadable'
    return 'correct' if same_value(v, dom.answer(inst), bool(re.search(r'\d\.\d', text))) else 'wrong'


def _reply_numbers(text: str) -> list:
    t = re.sub(r'\b(or|and)\b', ',', text.lower())
    t = re.sub(r'x\s*=', '', t)
    out = []
    for piece in t.split(','):
        r = read_labelled(piece)
        if r.kind == 'value' and not isinstance(r.values[-1], tuple):
            out.append(r.values[-1])
    return out


def grade_drill(answer: str, text: str) -> str:
    want = _reply_numbers(answer)
    got = _reply_numbers(text)
    if not got:
        return 'unreadable'
    if len(want) > 1:
        ok = len(got) == len(want) and same_value(frozenset(got), frozenset(want), True)
    else:
        ok = same_value(got[-1], want[0], True)
    return 'correct' if ok else 'wrong'


# ================================================================ confirm
def confirm(s: Session, texts: list[str]) -> Update:
    P = _policy()
    dom, p = _dom(s)
    old = {st.text: st for st in s.steps}
    res = verify_lines(dom, texts, p)
    s.steps = [Step(idx=i, text=t, latex='', confidence=old[t].confidence if t in old else 1.0,
                    box=old[t].box if t in old else None, alt=old[t].alt if t in old else '', status=res.statuses[i])
               for i, t in enumerate(texts)]
    unreadable = [i + 1 for i, st in enumerate(res.statuses) if st == 'uncertain']
    if unreadable and (res.first_error is None or min(unreadable) < res.first_error + 1):
        return P.update(s, P._say(s, f'I could not read line {unreadable[0]} as maths. Could you retype it?'))
    s.first_error = res.first_error
    s.correct_final = fmt_value(dom.answer(p))
    P._log(s, 'student', 'confirmed transcription')
    s.original_steps = list(texts)

    if res.first_error is None:
        if res.final_correct:
            s.repair_complete, s.corrected_solution = True, list(texts)
            return P.update(s, start_transfer(s, prefix='Every step checks out and your answer is right.'))
        from tutor import repair
        return P.update(s, repair.start(s, texts, prefix='Every line so far checks out, but the solution is not '
                                                         'finished yet.'))
    from tutor import misread
    if misread.should_ask(s, texts, res.first_error):
        return P.update(s, misread.ask(s, texts, res.first_error))
    return P.update(s, diagnose_at(s, res.checks[res.first_error], res.first_error))


def diagnose_at(s: Session, chk: 'LineCheck', fe: int) -> str:
    """Build the ledger for the wrong line `fe` and send the probe (or the locate move)."""
    dom, p = _dom(s)
    s.first_error = fe
    bug_ids = line_rules(dom, chk, p)
    shown = dom.show_check(chk) if hasattr(dom, 'show_check') else show(chk.value)
    s.hypotheses = [Hypothesis(id=b, label=dom.rules[b].label, source='bug_match',
                               supports=[f'Line {fe + 1} gives {shown}, which is exactly what this rule predicts'])
                    for b in bug_ids]
    s.hypotheses += [Hypothesis(id='slip', label=BASELINE_LABELS['slip'], source='baseline'),
                     Hypothesis(id='prerequisite', label=BASELINE_LABELS['prerequisite'], source='baseline')]
    s.target_bug = bug_ids[0] if bug_ids else None
    s.ledger_note = '' if bug_ids else 'no known pattern'
    s.concept = dom.rules[s.target_bug].concept if s.target_bug else next(iter(dom.drills))
    s.bug_hits += [{'where': f'line {fe + 1}', 'bug_id': b} for b in bug_ids]
    s.phase = 'diagnose'
    lead = ''
    if s.target_bug and dom.rules[s.target_bug].error_type == 'method':
        lead = (f'Your arithmetic in line {fe + 1} may well be right. The question is whether the method fits '
                f'this situation.')
    hook = getattr(dom, 'diagnosis_lead', None)          # word problems: name the sentence the line came from
    if hook:
        lead = hook(chk, p, fe) or lead
    return next_probe_or_locate(s, lead)


# ================================================================ probes
def choose_probe(s: Session, dom: Domain, p: Problem):
    open_h = [h for h in s.hypotheses if h.state in ('open', 'leaning') and h.id != 'prerequisite']
    if not any(h.source == 'bug_match' for h in open_h):
        return None
    best = None
    for idx in range(N_ITEMS):
        inst = dom.instance(p.kind, idx)
        pid = f'{p.kind}:{idx}'
        if pid in s.asked_probes or inst.params == p.params:
            continue
        preds = {h.id: dom.predicted_answer(h.id, inst) for h in open_h}
        distinct: list = []
        for v in preds.values():
            if not any(same_value(v, d) for d in distinct):
                distinct.append(v)
        if len(distinct) >= 2 and (best is None or len(distinct) > best[0]):
            best = (len(distinct), pid, inst, preds)
    return None if best is None else best[1:]


def next_probe_or_locate(s: Session, lead: str = '') -> str:
    P = _policy()
    dom, p = _dom(s)
    chosen = choose_probe(s, dom, p)
    if chosen is None:
        s.phase = 'teach'
        return P._send(s, locate_move(s), lead)
    pid, inst, preds = chosen
    s.asked_probes.append(pid)
    s.pending_preds = {k: fmt_value(v) for k, v in preds.items()}
    item = _item(inst, dom)
    mv = Move(type='probe', payload={'ask': item.ask, 'probe_id': pid, 'kind': 'evaluate', 'expr': inst.text,
                                     'env': {}}, check=item)
    return P._send(s, mv, lead)


def apply_evidence(s: Session, dom: Domain, inst: Problem, preds: dict, v) -> None:
    hit = False
    for h in s.hypotheses:
        if h.id not in preds:
            continue
        pv = preds[h.id]
        if same_value(pv, v, True):
            hit = True
            h.probe_hits += 1
            h.supports.append(f'Probe answer {show(v)} matches what this explanation predicts')
        else:
            h.probe_misses += 1
            h.weakens.append(f'Probe answer {show(v)} differs from the predicted {show(pv)}')
        _state(h)
    if not hit:
        pr = next(h for h in s.hypotheses if h.id == 'prerequisite')
        pr.probe_hits += 1
        pr.supports.append(f'Probe answer {show(v)} fits no known rule: check the basics')
        _state(pr)


# ================================================================ moves
def locate_move(s: Session) -> Move:
    fe = s.first_error
    explain = s.ledger_note == 'no known pattern' and s.locate_fails == 0
    ask = f'Look at line {fe + 1}. Write what it should say.'
    return Move(type='locate', payload={'ask': ask, 'line': fe, 'attempt': s.locate_fails + 1,
                                        'explain_first': explain, 'value_check': True},
                check=CheckItem(kind='locate', ask=ask, target=s.steps[fe].text, answer=''))


def _used(s: Session) -> list[dict]:
    """Problems already put to the student (probes and check items): never asked twice."""
    dom, p = _dom(s)
    used = [json.loads(r['target'])['params'] for r in s.rung_history if r.get('target')]
    for pid in s.asked_probes:
        kind, _, idx = pid.partition(':')
        if idx.isdigit():
            used.append(dom.instance(kind, int(idx)).params)
    return used


def rung_move(s: Session) -> Move:
    dom, p = _dom(s)
    rung = LADDER[s.rung]
    idx = 2 * s.rung + s.fails_on_rung
    inst = _instances(dom, p, idx, s.target_bug, _used(s))
    item = _item(inst, dom)
    if rung == 'counterexample':
        c = dom.rules[s.target_bug].claim
        result = evaluate(c['claim'], c['values']).model_dump()
        return Move(type='counterexample',
                    payload={'claim': c['claim'], 'claim_display': c['display'], 'values': c['values'],
                             'result': result, 'ask': item.ask, 'attempt': s.fails_on_rung + 1}, check=item)
    if rung == 'representation':
        method = bool(s.target_bug in dom.rules and dom.rules[s.target_bug].error_type == 'method')
        return Move(type='representation',
                    payload={'views': dom.representation(p, s.target_bug), 'ask': item.ask,
                             'attempt': s.fails_on_rung + 1, 'situation': method}, check=item)
    if rung == 'prerequisite':
        drills = dom.drills.get(s.concept, [])
        if s.drill_index < len(drills):
            q, a = drills[s.drill_index]
            return Move(type='prerequisite',
                        payload={'stage': 'drill', 'drill': s.concept, 'ask': q, 'index': s.drill_index + 1,
                                 'total': len(drills)},
                        check=CheckItem(kind='drill', ask=q, target='', answer=a))
        return Move(type='prerequisite',
                    payload={'stage': 'check', 'ask': item.ask, 'attempt': s.fails_on_rung + 1,
                             'back': f'Now back to {dom.title.lower()}.'}, check=item)
    ex1 = _instances(dom, p, 8, None, [inst.params])
    ex2 = _instances(dom, p, 9, None, [inst.params, ex1.params])
    return Move(type='faded_example',
                payload={'examples': [[ex1.text] + dom.worked(ex1), [ex2.text] + dom.worked(ex2)],
                         'your_turn': [inst.text, '?'], 'ask': item.ask, 'attempt': s.fails_on_rung + 1},
                check=item)


def enter_rung(s: Session) -> str:
    P = _policy()
    dom, _ = _dom(s)
    s.fails_on_rung = 0
    if LADDER[s.rung] == 'prerequisite':
        s.drill_index = 0
    if LADDER[s.rung] == 'counterexample' and not (s.target_bug in dom.rules and dom.rules[s.target_bug].claim):
        s.rung = 1                                  # no rule to test with numbers: start at representation
    return P._send(s, rung_move(s))


# ================================================================ turns
def handle_turn(s: Session, text: str, confidence: Optional[int] = None) -> Update:
    P = _policy()
    dom, p = _dom(s)
    if s.phase == 'transfer':
        steps = [t for t in re.split(r'[\n;]+', text) if t.strip()]
        return submit_transfer(s, steps, confidence)
    mv = s.pending_move
    P._log(s, 'student', text, mv.type)

    if mv.type == 'teachback':
        statement, expr = dom.teachback(p.kind, s.target_bug)
        r = rubric(statement, expr, text)
        s.teachback = {'explanation': text, **r.model_dump()}
        s.phase = 'mastered'
        s.pending_move = None
        return P.update(s, P._say(s, 'Thank you, that is a clear explanation to keep. Your summary is ready.'))

    cls = classify_reply(mv.payload.get('ask', ''), text)
    if cls.intent in ('off_topic', 'rule_restatement'):
        return P.update(s, P._say(s, P.moves.reask_template(mv, s, cls.intent)))
    idk = cls.intent == 'idk'
    if idk:
        s.struggle += 1

    if mv.type == 'probe':
        inst = item_problem(mv.check)
        v = None if idk else dom.read_answer(text, inst)
        if v is None and not idk:
            return P.update(s, P._say(s, P.moves.reask_template(mv, s, 'unreadable')))
        if v is not None:
            preds = {k: dom.read_answer(val, inst) for k, val in s.pending_preds.items()}
            apply_evidence(s, dom, inst, {k: x for k, x in preds.items() if x is not None}, v)
            P.record_experiment(s, mv.payload.get('ask', ''), text, dict(s.pending_preds),
                                {k: x is not None and same_value(x, v, True) for k, x in preds.items()})
        s.pending_preds = {}
        s.phase = 'teach'
        return P.update(s, after_probe(s))

    if mv.type == 'prerequisite' and mv.payload['stage'] == 'drill':
        g = 'wrong' if idk else grade_drill(mv.check.answer, text)
        if g == 'unreadable':
            return P.update(s, P._say(s, P.moves.reask_template(mv, s, 'unreadable')))
        s.drill_results.append({'concept': mv.payload['drill'], 'ask': mv.check.ask, 'reply': text,
                                'passed': g == 'correct'})
        s.drill_index += 1
        return P.update(s, P._send(s, rung_move(s)))

    if mv.type == 'locate':
        g = 'wrong' if idk else _grade_locate(dom, p, mv, text)
        if g == 'unreadable':
            return P.update(s, P._say(s, P.moves.reask_template(mv, s, 'unreadable')))
        if g == 'correct':
            from tutor import repair
            return P.update(s, repair.after_fix(s, text, 'Yes, that line is right now.'))
        s.locate_fails += 1
        s.struggle += 0 if idk else 1
        if s.locate_fails >= 2:
            s.rung = 0 if (s.target_bug in dom.rules and dom.rules[s.target_bug].claim) else 1
            return P.update(s, enter_rung(s))
        return P.update(s, P._send(s, locate_move(s)))

    inst = item_problem(mv.check)
    g = 'wrong' if idk else grade_value(dom, inst, text)
    if g == 'unreadable':
        return P.update(s, P._say(s, P.moves.reask_template(mv, s, 'unreadable')))
    _check_evidence(s, dom, inst, text)
    s.rung_history.append({'rung': LADDER[s.rung], 'item': mv.check.ask, 'reply': text, 'result': g,
                           'target': mv.check.target})
    return P.update(s, after_check(s, g == 'correct', idk))


def _norm(t: str) -> str:
    return re.sub(r'\s+', '', t.lower().replace('×', '*').replace('√', 'sqrt'))


def _grade_locate(dom: Domain, p: Problem, mv: Move, text: str) -> str:
    if _norm(text) == _norm(mv.check.target):
        return 'wrong'                                   # copying the line back is not a correction
    c = check_line(dom, text, p)
    if c.status in ('unreadable', 'formula'):
        return 'unreadable'
    return 'correct' if c.status == 'ok' else 'wrong'


def _check_evidence(s: Session, dom: Domain, inst: Problem, text: str) -> None:
    """A check answer equal to a rule's prediction is extra evidence for that rule (Mistake DNA)."""
    v = dom.read_answer(text, inst)
    if v is None:
        return
    for h in s.hypotheses:
        if h.source != 'bug_match' or not dom.applies(h.id, inst):
            continue
        pred = dom.predicted_answer(h.id, inst)
        if same_value(v, pred, True):
            h.probe_hits += 1
            h.supports.append(f'Check answer "{text.strip()[:40]}" is what this rule predicts')
            s.bug_hits.append({'where': f'check: {inst.text}', 'bug_id': h.id})
        else:
            h.probe_misses += 1
            h.weakens.append(f'Check answer "{text.strip()[:40]}" is not what this rule predicts')
        _state(h)


def after_probe(s: Session) -> str:
    P = _policy()
    dom, _ = _dom(s)
    top = top_hypothesis(s.hypotheses)
    if top.id == 'slip':
        return P._send(s, locate_move(s))
    if top.id == 'prerequisite':
        s.rung = LADDER.index('prerequisite')
    else:
        s.target_bug = top.id
        s.concept = dom.rules[top.id].concept
        s.rung = 0
    return enter_rung(s)


def after_check(s: Session, correct: bool, idk: bool) -> str:
    P = _policy()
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
            return P._handoff(s, f'{len(s.failed_rungs)} teaching approaches did not work yet')
        return enter_rung(s)
    if LADDER[s.rung] == 'prerequisite':
        dom, _ = _dom(s)
        s.drill_index = len(dom.drills.get(s.concept, []))
    return P._send(s, rung_move(s))


# ================================================================ transfer
def start_transfer(s: Session, prefix: str = '') -> str:
    P = _policy()
    dom, p = _dom(s)
    s.phase = 'transfer'
    avoid = [a['params'] for a in s.transfer_attempts if a.get('params')]
    if settings.demo_mode:
        start = 10 + s.transfer_fails
    else:
        start = random.Random(f'{s.id}:{s.transfer_fails}').randrange(N_ITEMS)
    inst = _instances(dom, p, start, None, avoid)
    s.twin = {'text': inst.text, 'solution': fmt_value(dom.answer(inst)), 'problem': inst.to_dict()}
    mv = Move(type='transfer',
              payload={'problem': inst.text, 'problem_text': inst.text, 'task': inst.text,
                       'attempt': s.transfer_fails + 1, 'ask': f'{_ask(inst)} Show each step on its own line.'},
              check=CheckItem(kind='solve', ask='transfer', target=json.dumps(inst.to_dict()),
                              answer=s.twin['solution']))
    return P._send(s, mv, prefix)


def check_transfer(s: Session, steps: list[str]) -> tuple[TransferResult, DomainVerify]:
    dom, _ = _dom(s)
    inst = Problem.from_dict(s.twin['problem'])
    work = [t for t in steps if t.strip()]
    if work and (_norm(work[0]) in _norm(inst.text) or _norm(inst.text).endswith(_norm(work[0]))):
        work = work[1:]                                  # the student copied the problem as line 1
    res = verify_lines(dom, work, inst) if work else DomainVerify([], None, False, [])
    checked = [st for st in res.statuses if st != 'unsupported']
    valid = (res.first_error is None and bool(work) and all(st in ('correct', 'unsupported') for st in res.statuses)
             and len(checked) >= 2)
    r = TransferResult(valid_steps=valid, final_correct=res.final_correct,
                       mastered=valid and res.final_correct and not s.answer_revealed,
                       statuses=res.statuses, first_error=res.first_error)
    return r, res


def submit_transfer(s: Session, steps: list[str], confidence: Optional[int] = None) -> Update:
    P = _policy()
    if s.phase != 'transfer' or not s.twin:
        raise P.PhaseError('no transfer problem is open')
    dom, _ = _dom(s)
    P._log(s, 'student', ' | '.join(steps), 'transfer')
    r, res = check_transfer(s, steps)
    inst = Problem.from_dict(s.twin['problem'])
    s.transfer_attempts.append({'problem': s.twin['text'], 'steps': steps, 'params': inst.params, **r.model_dump()})
    if confidence is not None:
        s.confidence.append({'value': confidence, 'problem': s.twin['text'], 'correct': r.mastered})
    if r.mastered:
        s.mastered = True
        s.phase = 'teachback'
        statement, _ = dom.teachback(inst.kind, s.target_bug)
        return P.update(s, P._send(s, Move(type='teachback', payload={'ask': f'Explain to a friend why {statement}.',
                                                                       'statement': statement})),
                        transfer_result=r)
    if res.first_error is not None:
        for b in line_rules(dom, res.checks[res.first_error], inst):
            s.bug_hits.append({'where': f'transfer {s.twin["text"]}', 'bug_id': b})
    s.transfer_fails += 1
    if s.transfer_fails >= 2:
        return P.update(s, P._handoff(s, 'two transfer problems did not check out'), transfer_result=r)
    if r.final_correct and not r.valid_steps:
        lead = ('Your answer is right, but not every step checks out (or there are too few steps to check), '
                'so it does not count yet.')
    elif r.first_error is not None:
        lead = f'Check this step: line {r.first_error + 1} of your working does not check out.'
    else:
        lead = 'The working is not complete yet.'
    return P.update(s, start_transfer(s, prefix=lead), transfer_result=r)


# ================================================================ summary helpers
def mission(s: Session) -> list[dict]:
    dom, p = _dom(s)
    rng = random.Random(s.id)
    used = [p.params]
    out = []
    for stage in ('recognise', 'apply', 'transfer'):
        inst = _instances(dom, p, rng.randrange(N_ITEMS), None, used)
        used.append(inst.params)
        out.append({'stage': stage, 'ask': _ask(inst), 'answer': nice(dom.answer(inst))
                    if not isinstance(dom.answer(inst), (tuple, frozenset)) else fmt_value(dom.answer(inst))})
    return out


def root_cause(s: Session) -> tuple[str, str]:
    dom, _ = _dom(s)
    failed = [d['concept'] for d in s.drill_results if not d['passed']]
    for c in failed:
        if c in dom.root_causes:
            return dom.root_causes[c]
    return ('the prerequisite drills were passed, so the gap is specific to this rule',
            'two worked examples side by side, with the student explaining each line aloud to a teacher')
