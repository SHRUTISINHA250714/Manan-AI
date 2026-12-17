"""Finish your own solution.

After the tutor has taught the first broken line, the student goes BACK to their own problem:
  * the lines before the error are kept, the fixed line is added, and the lines that were built
    on the error are shown as "redo these";
  * the student writes the next line, one (or several) at a time; SymPy checks each one;
  * a mistake with a rule that was ALREADY taught gets a one-line reminder first;
  * a new mistake (or a second miss after the reminder) is diagnosed and taught like the first;
  * when the last line is the right answer, the student's own corrected solution is complete,
    and only then comes the new problem that proves understanding (mastery is still gated there).
A worked solution of the original problem can be SHOWN after the session ends (handoff or
mastery). It is marked as shown and never counts as mastery.
Works for every topic: linear sessions use verify/steps.py, the others use the domain engine.
"""
from __future__ import annotations

import re
from typing import Optional

import sympy as sp

from models import Move, Session, Step

MAX_ERRORS = 4          # distinct mistakes taught in one problem before an honest handoff
MAX_IDK = 3             # "I don't know" replies while finishing before an honest handoff


def _P():
    from tutor import policy
    return policy


def _dom(s: Session):
    from domains import get
    from domains.base import Problem
    return get(s.domain), Problem.from_dict(s.problem)


def _norm(t: str) -> str:
    return re.sub(r'\s+', '', t.lower().replace('×', '*').replace('√', 'sqrt').replace('·', '*'))


# =================================================================== maths adapters
def check_next(s: Session, prev: Optional[str], line: str) -> tuple[str, list[str]]:
    """-> (verdict, matched wrong rules). verdict: ok | formula | copy | wrong | unreadable."""
    if prev is not None and _norm(prev) == _norm(line):
        return 'copy', []
    if s.domain == 'linear':
        from bugs.matcher import match_bugs
        from verify.parse import Unsupported, parse_line
        from verify.steps import same_meaning, same_structure
        try:
            cur = parse_line(line)
            ref = parse_line(prev if prev is not None else s.question)
            if same_structure(cur, ref):
                return 'copy', []
            if same_meaning(ref, cur):
                return 'ok', []
        except Unsupported:
            return 'unreadable', []
        return 'wrong', [m.bug_id for m in match_bugs(prev or s.question, line)]
    from domains.engine import check_line, line_rules
    dom, p = _dom(s)
    c = check_line(dom, line, p)
    if c.status == 'unreadable':
        return 'unreadable', []
    if c.status in ('ok', 'formula'):
        return c.status, []
    return 'wrong', line_rules(dom, c, p)


def is_complete(s: Session, lines: list[str]) -> bool:
    if not lines:
        return False
    if s.domain == 'linear':
        from verify.parse import Unsupported, parse_line
        from verify.steps import final_value, solution
        try:
            v = final_value(parse_line(lines[-1]))
            return v is not None and v == solution(parse_line(s.question))
        except Unsupported:
            return False
    from domains.engine import verify_lines
    dom, p = _dom(s)
    r = verify_lines(dom, lines, p)
    return r.first_error is None and r.final_correct


def linear_solution(eq_text: str) -> list[tuple[str, str]]:
    """Worked steps from a linear equation to x = value, each with its reason. Every line is
    produced and checked by SymPy (same solution set as the question)."""
    from verify.parse import X, parse_line, to_sympy
    from verify.steps import pretty, same_meaning, solution
    line = parse_line(eq_text)
    L, R = to_sympy(line.left), to_sympy(line.right)
    out: list[tuple[str, str]] = []
    Le, Re = sp.expand(L), sp.expand(R)
    if '(' in eq_text or Le != L or Re != R:
        out.append((f'{pretty(Le)} = {pretty(Re)}',
                    'Expand the brackets: multiply EVERY term inside by the number outside, keeping the signs.'))
    d = sp.expand(Le - Re)
    a, c = d.coeff(X, 1), -d.subs(X, 0)
    collected = f'{pretty(a * X)} = {pretty(c)}'
    if not out or _norm(collected) != _norm(out[-1][0]):
        out.append((collected, 'Collect the x terms on one side and the numbers on the other. A term that '
                               'crosses the = sign changes its sign (do the same to both sides).'))
    sol = solution(line)
    if a != 1:
        out.append((f'x = {pretty(sp.nsimplify(sol))}', f'Divide both sides by {pretty(a)}.'))
    for text, _ in out:                                   # every shown line is verified
        assert same_meaning(parse_line(text), line)
    return out


def worked_solution(s: Session) -> list[dict]:
    if s.domain == 'linear':
        return ([{'line': s.question, 'reason': 'The question.'}]
                + [{'line': t, 'reason': r} for t, r in linear_solution(s.question)])
    dom, p = _dom(s)
    return [{'line': p.text, 'reason': 'The question.'}] + [{'line': t, 'reason': r} for t, r in dom.solution_steps(p)]


def next_correct_lines(s: Session) -> list[str]:
    """What a student who knows the method writes next (the quick simulated student)."""
    if s.domain == 'linear':
        prev = s.repair_lines[-1] if s.repair_lines else s.question
        return [t for t, _ in linear_solution(prev)]
    dom, p = _dom(s)
    lines = dom.correct_lines(p)
    return lines if not s.repair_lines else lines[-1:]


# =================================================================== moves
def _repair_move(s: Session, reminder: str = '', cont: bool = False) -> Move:
    k = len(s.repair_lines) + 1
    stale = s.original_steps[len(s.repair_lines):] if not s.past_errors else []
    ask = f'Write line {k} of your own solution.'
    return Move(type='repair', payload={'ask': ask, 'accepted': list(s.repair_lines), 'stale': stale, 'line': k,
                                        'question': s.question, 'reminder': reminder, 'continuing': cont})


def start(s: Session, accepted: list[str], prefix: str = '') -> str:
    """Back to the student's own problem with `accepted` as the lines that check out so far."""
    P = _P()
    s.phase = 'repair'
    s.repair_lines = list(accepted)
    s.reminder_line = None
    if is_complete(s, s.repair_lines):
        return finish(s, prefix)
    return P._send(s, _repair_move(s), prefix)


def after_fix(s: Session, fixed_line: str, prefix: str) -> str:
    """The student rewrote the broken line correctly (locate move)."""
    _taught(s)
    fe = s.first_error or 0
    return start(s, [st.text for st in s.steps[:fe]] + [fixed_line.strip()], prefix)


def after_lesson(s: Session, prefix: str) -> str:
    """A teaching approach worked on a practice item: now apply it to the student's own line."""
    _taught(s)
    fe = s.first_error or 0
    return start(s, [st.text for st in s.steps[:fe]], f'{prefix} Now use that on your own working.')


def _taught(s: Session) -> None:
    if s.target_bug and s.target_bug not in s.taught_rules:
        s.taught_rules.append(s.target_bug)


def finish(s: Session, prefix: str = '') -> str:
    s.repair_complete = True
    s.corrected_solution = list(s.repair_lines)
    lead = (prefix + ' ' if prefix else '') + 'Your solution is now complete, and every line checks out.'
    if s.domain == 'linear':
        return _P()._start_transfer(s, prefix=lead)
    from domains import engine
    return engine.start_transfer(s, prefix=lead)


def _label(bug_id: str) -> str:
    from tutor.report import _label as label
    return label(bug_id)


# =================================================================== turns
def handle(s: Session, text: str):
    P = _P()
    mv = s.pending_move
    P._log(s, 'student', text, 'repair')
    lines = [t.strip() for t in re.split(r'[\n;]+', text or '') if t.strip()]
    from tutor.phrase import IDK
    if not lines or IDK.match(text or ''):
        s.repair_idk += 1
        s.struggle += 1
        if s.repair_idk >= MAX_IDK:
            return P.update(s, P._handoff(s, 'the solution could not be finished yet'))
        hint = ('That is okay. Look only at the last line that checks out, and do one small step to it: '
                'expand a bracket, move one term, or work out one part.')
        return P.update(s, P._send(s, _repair_move(s, reminder=hint)))
    for line in lines:
        prev = s.repair_lines[-1] if s.repair_lines else None
        verdict, bugs = check_next(s, prev, line)
        k = len(s.repair_lines) + 1
        if verdict == 'unreadable':
            note = f'I could not read "{line[:40]}" as maths, so it does not count.'
            return P.update(s, P._send(s, _repair_move(s, reminder=note)))
        if verdict == 'copy':
            return P.update(s, P._send(s, _repair_move(s, reminder='That is the same as the line before.')))
        if verdict in ('ok', 'formula'):
            s.repair_lines.append(line)
            continue
        return P.update(s, _wrong(s, line, bugs))
    if is_complete(s, s.repair_lines):
        return P.update(s, finish(s, 'Yes, that checks out.'))
    return P.update(s, P._send(s, _repair_move(s, cont=True), 'Yes, that checks out.'))


def _wrong(s: Session, line: str, bugs: list[str]) -> str:
    P = _P()
    idx = len(s.repair_lines)
    known = [b for b in bugs if b in s.taught_rules]
    if known and s.reminder_line != idx:
        s.reminder_line = idx
        s.struggle += 1
        note = (f'Check this step: line {idx + 1} looks like the same pattern we just worked on '
                f'("{_label(known[0])}"). Have another look.')
        return P._send(s, _repair_move(s, reminder=note))
    if len(s.past_errors) >= MAX_ERRORS:
        return P._handoff(s, f'{len(s.past_errors)} different mistakes were worked on in this problem')
    return diagnose_new(s, s.repair_lines + [line], idx)


def diagnose_new(s: Session, texts: list[str], fe: int) -> str:
    """A new mistake while finishing: archive the last error, then diagnose this one like the first."""
    _archive(s)
    s.rung, s.fails_on_rung, s.failed_rungs, s.locate_fails, s.drill_index = 0, 0, [], 0, 0
    s.pending_preds = {}
    s.reminder_line = None
    lead = f'Check this step: line {fe + 1} does not follow from line {fe}.' if fe else 'Check this step: line 1.'
    if s.domain == 'linear':
        from verify.steps import verify
        P = _P()
        res = verify(texts, s.question)
        s.steps = [Step(idx=i, text=t, latex=P._latex(t), status=res.statuses[i]) for i, t in enumerate(texts)]
        msg = P.diagnose_at(s, texts, fe)
    else:
        from domains import engine
        dom, p = _dom(s)
        res = engine.verify_lines(dom, texts, p)
        s.steps = [Step(idx=i, text=t, latex='', status=res.statuses[i]) for i, t in enumerate(texts)]
        msg = engine.diagnose_at(s, res.checks[fe], fe)
    if msg.lower().startswith(('check this step', f'line {fe + 1} does not')):
        return msg                                         # the move already says which line and why
    return f'{lead} {msg}'


def _archive(s: Session) -> None:
    """Record the error that was just taught (shown in the summary and the teacher note)."""
    if s.first_error is None or not s.steps:
        return
    fe = s.first_error
    if any(e['line'] == fe + 1 and e['text'] == s.steps[fe].text for e in s.past_errors):
        return
    s.past_errors.append({'line': fe + 1, 'text': s.steps[fe].text,
                          'rules': [h.id for h in s.hypotheses if h.source == 'bug_match'],
                          'labels': [h.label for h in s.hypotheses if h.source == 'bug_match'],
                          'taught': s.target_bug in s.taught_rules if s.target_bug else False})
