"""Twin problems and strict mastery.

Mastery = every submitted step verified by SymPy + correct final answer + at least two
working lines + no answer to THIS problem ever revealed. A right answer from invalid
steps is not mastery. A worked example on a different problem does not count as revealing.
"""
from __future__ import annotations

import random
from typing import Optional

from models import Session, TransferResult
from verify.parse import Unsupported, parse_line
from verify.steps import same_structure, solution, verify

DEMO_TWINS = [('3(x+4)=21', 3), ('4(x+2)=28', 5)]     # fixed in DEMO_MODE so the video is reproducible


def make_twin(original_solution, rng: random.Random, avoid: tuple[str, ...] = ()) -> tuple[str, int]:
    for _ in range(200):
        a, b, n = rng.randint(2, 5), rng.randint(1, 6), rng.randint(1, 9)
        text = f'{a}(x+{b})={a * (n + b)}'
        if text in avoid or n == original_solution:
            continue
        if solution(parse_line(text)) == n:          # verified by SymPy before it is shown
            return text, n
    raise RuntimeError('could not generate a twin')


def solve_steps(eq_text: str) -> list[str]:
    """Correct worked steps for a(x+b)=c. Used by the simulated quick student only."""
    line = parse_line(eq_text)
    a = int(line.left.factors[0].value)
    b = int(line.left.factors[1].terms[1].value)
    c = int(line.right.value)
    return [f'{a}x+{a * b}={c}', f'{a}x={c - a * b}', f'x={(c - a * b) // a}']


def check_transfer(s: Session, steps: list[str]) -> TransferResult:
    twin = s.twin['text']
    work = [t for t in steps if t.strip()]
    try:
        if work and same_structure(parse_line(work[0]), parse_line(twin)):
            work = work[1:]                          # the student copied the problem as line 1
    except Unsupported:
        pass
    res = verify([twin] + work)
    valid = res.first_error is None and all(st == 'correct' for st in res.statuses) and len(work) >= 2
    final_ok = res.final_value is not None and res.final_value == s.twin['solution']
    return TransferResult(valid_steps=valid, final_correct=final_ok,
                          mastered=valid and final_ok and not s.answer_revealed,
                          statuses=res.statuses[1:], first_error=(res.first_error - 1) if res.first_error else None)


def is_mastered(s: Session, steps: list[str]) -> bool:
    return check_transfer(s, steps).mastered


def first_error_pair(twin: str, steps: list[str]) -> Optional[tuple[str, str]]:
    lines = [twin] + [t for t in steps if t.strip()]
    res = verify(lines)
    if res.first_error is None:
        return None
    return lines[res.first_error - 1], lines[res.first_error]
