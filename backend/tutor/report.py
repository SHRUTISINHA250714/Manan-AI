"""Session summary and the deterministic teacher note."""
from __future__ import annotations

from collections import Counter
from typing import Optional

from bugs.library import BUG_LABELS
from models import Session
from transfer.mission import make_mission
from tutor.graph import root_cause
from tutor.moves import HANDOFF_SENTENCE


def _label(bug_id: str) -> str:
    if bug_id in BUG_LABELS:
        return BUG_LABELS[bug_id]
    from domains import rule_label
    return rule_label(bug_id) or bug_id


def recurring_pattern(s: Session) -> Optional[str]:
    """Mistake DNA, session only. Describes a pattern in THIS session, never labels the student."""
    counts = Counter(h['bug_id'] for h in s.bug_hits)
    repeated = [b for b, n in counts.items() if n >= 2]
    if not repeated:
        return None
    b = repeated[0]
    name = (s.ai_rule or {}).get('label', b) if b == 'ai_rule' else _label(b)
    return f'Recurring pattern in this session: "{name}" was seen {counts[b]} times.'


def confidence_flags(s: Session) -> list[str]:
    return [f'Confident ({c["value"]}/5) but {c["problem"]} did not check out: worth checking understanding.'
            for c in s.confidence if c['value'] >= 4 and not c['correct']]


def teacher_note(s: Session) -> str:
    sim = ' (SIMULATED STUDENT)' if s.persona else ''
    fe = s.first_error
    lines = [f'MANAN AI: note for the teacher{sim}', '', f'Question: {s.question}']
    if s.domain != 'linear':
        from domains import TOPIC_TITLES
        lines.append(f'Topic: {TOPIC_TITLES.get(s.domain, s.domain)}.')
    if fe is not None and (s.domain != 'linear' or fe == 0):
        lines.append(f'First error: line {fe + 1}, "{s.steps[fe].text}", which does not check out.')
    elif fe is not None:
        lines.append(f'First error: line {fe + 1}, "{s.steps[fe].text}", which does not follow from line {fe}, '
                     f'"{s.steps[fe - 1].text}".')
    bugs = [h for h in s.hypotheses if h.source == 'bug_match']
    if bugs:
        from domains import ERROR_TYPE_TITLES, error_type_of
        for h in bugs:
            lines.append(f'Matched rule (provisional, {h.state}): {h.label}.')
        kind = error_type_of(bugs[0].id)
        why = {'method': 'the numbers are right for a method that does not fit the situation; re-checking the '
                         'arithmetic will not find it, so start from the situation',
               'rule': 'a rule or formula is misremembered; the arithmetic around it is fine'}.get(kind, '')
        lines.append(f'Type of error: {ERROR_TYPE_TITLES[kind]}{" (" + why + ")" if why else ""}.')
    else:
        lines.append('Matched rule: none of the known patterns for this topic matched.')
    probes = [e for e in s.log if e.get('move') == 'probe' and e['actor'] == 'student']
    for h in s.hypotheses:
        for ev in h.supports + h.weakens:
            if ev.startswith('Probe answer'):
                lines.append(f'Probe evidence for "{h.label}": {ev}.')
    if not probes:
        lines.append('Probe: none asked.')
    if s.rung_history:
        lines.append('Teaching approaches tried:')
        for r in s.rung_history:
            lines.append(f'  - {r["rung"]}: "{r["item"]}" -> "{r["reply"]}" ({r["result"]})')
    if s.drill_results:
        lines.append('Prerequisite drills: ' + '; '.join(
            f'{d["ask"]} {"passed" if d["passed"] else "not passed"}' for d in s.drill_results) + '.')
    errs = errors_found(s)
    if len(errs) > 1:
        lines.append('Mistakes worked on, in order: ' + '; '.join(
            f'line {e["line"]} "{e["text"]}"' + (f' ({", ".join(e["labels"])})' if e.get('labels') else '')
            for e in errs) + '.')
    if s.repair_complete:
        lines.append('The student finished their own solution with every line checked: '
                     + ' | '.join(s.corrected_solution) + '.')
    elif s.repair_lines:
        lines.append('Own solution reached (all lines checked): ' + ' | '.join(s.repair_lines) + '; not finished.')
    if s.solution_shown:
        lines.append('The worked solution was shown to the student after the session ended.')
    for t in s.transfer_attempts:
        lines.append(f'Transfer {t["problem"]}: steps valid {t["valid_steps"]}, final answer correct {t["final_correct"]}.')
    if s.domain != 'linear':
        from domains.engine import root_cause as domain_root_cause
        cause, activity = domain_root_cause(s)
    else:
        cause, activity = root_cause(s.drill_results)
    lines += [f'Suspected root cause (provisional): {cause}.', f'Suggested activity with a human: {activity}.',
              '', f'{HANDOFF_SENTENCE} All hypotheses above are provisional, not a diagnosis of the student.']
    return '\n'.join(lines)


def _mission(s: Session) -> list[dict]:
    if s.domain != 'linear':
        from domains.engine import mission
        return mission(s)
    return make_mission(s.id)


def _typed(hyps):
    from domains import typed
    return typed(hyps)


def errors_found(s: Session) -> list[dict]:
    """Every mistake worked on in this problem, in order (archived ones plus the current one)."""
    out = list(s.past_errors)
    fe = s.first_error
    if fe is not None and s.steps and fe < len(s.steps):
        cur = {'line': fe + 1, 'text': s.steps[fe].text,
               'rules': [h.id for h in s.hypotheses if h.source == 'bug_match'],
               'labels': [h.label for h in s.hypotheses if h.source == 'bug_match']}
        if not any(e['line'] == cur['line'] and e['text'] == cur['text'] for e in out):
            out.append(cur)
    from domains import error_type_of
    # a line with no matched rule: the step itself went wrong (most often a calculation slip)
    return [{**e, 'type': error_type_of(e['rules'][0]) if e.get('rules') else 'calculation'} for e in out]


def build_summary(s: Session) -> dict:
    outcome = 'mastered' if s.mastered and s.phase in ('teachback', 'mastered') else \
              'handoff' if s.phase == 'handoff' else 'in_progress'
    top = next((h for h in s.hypotheses if h.source == 'bug_match'), None)
    out = {
        'session_id': s.id,
        'outcome': outcome,
        'simulated': bool(s.persona),
        'question': s.question,
        'first_error': s.first_error,
        'misconception': top.model_dump() if top else None,
        'evidence': [h.model_dump() for h in _typed(s.hypotheses)],
        'transfer': s.transfer_attempts,
        'teachback': s.teachback,
        'mission': (_mission(s) if outcome == 'mastered' else []),
        'domain': s.domain,
        'original_steps': s.original_steps,
        'corrected_solution': s.corrected_solution if s.repair_complete else [],
        'partial_solution': [] if s.repair_complete else s.repair_lines,
        'repair_complete': s.repair_complete,
        'errors': errors_found(s),
        'solution_available': outcome in ('handoff', 'mastered'),
        'solution_shown': s.solution_shown,
        'pattern': recurring_pattern(s),
        'confidence_flags': confidence_flags(s),
        'teacher_note': teacher_note(s) if outcome == 'handoff' else None,
        'handoff_sentence': HANDOFF_SENTENCE if outcome == 'handoff' else None,
    }
    return out
