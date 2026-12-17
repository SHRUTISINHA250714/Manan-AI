"""Match the first wrong line against the bug library and build the hypothesis ledger."""
from __future__ import annotations

from dataclasses import dataclass

from bugs.library import BASELINE_LABELS, BUG_LABELS, BUGS
from models import Hypothesis
from verify.parse import Unsupported, parse_line
from verify.steps import same_meaning, sides_equal


@dataclass
class BugMatch:
    bug_id: str
    exact: bool          # True: student line is exactly the rule's output, side by side
                         # False: same solution as the rule's output (rule applied, then more correct work)


def match_bugs(prev_text: str, student_text: str) -> list[BugMatch]:
    try:
        prev = parse_line(prev_text)
        stud = parse_line(student_text)
    except Unsupported:
        return []
    hits: list[BugMatch] = []
    for bug_id, fn in BUGS.items():
        for cand in fn(prev):
            try:
                if cand.kind != stud.kind or same_meaning(prev, cand):
                    continue                    # rule did not produce a wrong line here
                if sides_equal(cand, stud):
                    hits.append(BugMatch(bug_id, True))
                    break
                if cand.kind == 'eq' and same_meaning(cand, stud):
                    hits.append(BugMatch(bug_id, False))
                    break
            except Unsupported:
                continue
    return hits


def build_hypotheses(prev_text: str, student_text: str, step_no: int) -> list[Hypothesis]:
    hyps = []
    for m in match_bugs(prev_text, student_text):
        why = (f'Line {step_no} is exactly what this rule produces from line {step_no - 1}'
               if m.exact else
               f'Line {step_no} has the same solution as this rule applied to line {step_no - 1}')
        hyps.append(Hypothesis(id=m.bug_id, label=BUG_LABELS[m.bug_id], source='bug_match',
                               supports=[why]))
    hyps.append(Hypothesis(id='slip', label=BASELINE_LABELS['slip'], source='baseline'))
    hyps.append(Hypothesis(id='prerequisite', label=BASELINE_LABELS['prerequisite'], source='baseline'))
    return hyps
