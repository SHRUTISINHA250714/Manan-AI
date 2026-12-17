"""Step-by-step verification with SymPy. The LLM is never consulted here."""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Optional, Union

import sympy as sp

from verify.parse import (X, Line, ParseError, Unsupported, Var, line_text,
                          parse_line, to_sympy)

Solution = Union[sp.Rational, str]          # a number, or 'all' / 'none'


def solution(line: Line) -> Solution:
    if line.kind != 'eq':
        raise Unsupported('not an equation')
    expr = sp.expand(to_sympy(line.left) - to_sympy(line.right))
    if not expr.free_symbols <= {X}:
        raise Unsupported('unknown symbol')
    p = sp.Poly(expr, X)
    if p.degree() > 1:
        raise Unsupported('not linear')
    if p.degree() <= 0:
        return 'all' if expr == 0 else 'none'
    a, b = p.all_coeffs()
    return -b / a


def same_meaning(a: Line, b: Line) -> bool:
    """Equations: same solution set. Expressions: algebraically identical."""
    if a.kind == 'eq' and b.kind == 'eq':
        return solution(a) == solution(b)
    if a.kind == 'expr' and b.kind == 'expr':
        return sp.expand(to_sympy(a.left) - to_sympy(b.left)) == 0
    raise Unsupported('mixed line types')


def sides_equal(a: Line, b: Line) -> bool:
    """Stronger than same_meaning: each side identical (either orientation for equations)."""
    if a.kind != b.kind:
        return False

    def eq(p, q):
        return sp.expand(to_sympy(p) - to_sympy(q)) == 0

    if a.kind == 'expr':
        return eq(a.left, b.left)
    return (eq(a.left, b.left) and eq(a.right, b.right)) or (eq(a.left, b.right) and eq(a.right, b.left))


def same_structure(a: Line, b: Line) -> bool:
    """Same written form (AST equality), either orientation for equations. 2x+6=14 is NOT
    the same structure as 2(x+3)=14, although sides_equal says they are algebraically equal."""
    if a.kind != b.kind:
        return False
    return a == b or (a.kind == 'eq' and a.left == b.right and a.right == b.left)


def final_value(line: Optional[Line]) -> Optional[sp.Rational]:
    """x = number (or number = x) -> number, else None."""
    if line is None or line.kind != 'eq':
        return None
    for var_side, num_side in ((line.left, line.right), (line.right, line.left)):
        if isinstance(var_side, Var) and var_side.name == 'x':
            try:
                v = to_sympy(num_side)
            except Unsupported:
                return None
            if not v.free_symbols:
                return v
    return None


@dataclass
class VerifyResult:
    first_error: Optional[int]
    statuses: list[str]
    final_value: Optional[sp.Rational] = None
    final_correct: Optional[bool] = None     # final value checked against the question
    question_mismatch: bool = False          # line 0 differs from the question text
    flags: list[str] = field(default_factory=list)


def _try_parse(text: str):
    try:
        return parse_line(text)
    except ParseError:
        return None
    except Unsupported:
        return 'unsupported'


def verify(texts: list[str], question: Optional[str] = None) -> VerifyResult:
    lines = [_try_parse(t) for t in texts]
    statuses: list[str] = []
    first: Optional[int] = None

    # line 0
    l0 = lines[0]
    statuses.append('uncertain' if l0 is None else 'unsupported' if l0 == 'unsupported' else 'correct')

    for i in range(1, len(lines)):
        prev, cur = lines[i - 1], lines[i]
        if cur is None or prev is None:
            statuses.append('uncertain')
            continue
        if cur == 'unsupported' or prev == 'unsupported':
            statuses.append('unsupported')
            continue
        try:
            ok = same_meaning(prev, cur)
        except Unsupported:
            statuses.append('unsupported')
            continue
        if first is None:
            if ok:
                statuses.append('correct')
            else:
                first = i
                statuses.append('first_error')
        else:
            # after the first error: does this line follow correctly from the line above?
            statuses.append('consequential' if ok else 'later_error')

    res = VerifyResult(first_error=first, statuses=statuses)

    q_line = None
    if question:
        q_line = _try_parse(question)
        if isinstance(q_line, Line) and isinstance(l0, Line):
            try:
                res.question_mismatch = not same_meaning(q_line, l0)
            except Unsupported:
                res.question_mismatch = True
    reference = q_line if isinstance(q_line, Line) else l0
    last = lines[-1] if isinstance(lines[-1], Line) else None
    res.final_value = final_value(last) if len(lines) > 1 else None
    if res.final_value is not None and isinstance(reference, Line) and reference.kind == 'eq':
        try:
            sol = solution(reference)
            res.final_correct = (sol == res.final_value)
        except Unsupported:
            res.final_correct = None
        if res.final_correct and first is not None:
            res.flags.append('correct_answer_from_invalid_steps')
    return res


def correct_next_line(prev_text: str) -> str:
    """The deterministic 'what this line should say' used by locate and the leak guard:
    the previous line with every bracket expanded and like terms collected."""
    line = parse_line(prev_text)
    left = sp.expand(to_sympy(line.left))
    if line.kind == 'expr':
        return pretty(left)
    return f'{pretty(left)} = {pretty(sp.expand(to_sympy(line.right)))}'


def final_text(question: str) -> str:
    sol = solution(parse_line(question))
    return f'x = {sol}' if not isinstance(sol, str) else ''


def pretty(e: sp.Expr) -> str:
    """SymPy expression -> student-style text that our parser reads back: 2*x + 6 -> 2x + 6."""
    return str(e).replace('**', '^').replace('*x', 'x')


__all__ = ['solution', 'same_meaning', 'sides_equal', 'same_structure', 'verify', 'VerifyResult', 'final_value',
           'correct_next_line', 'final_text', 'pretty', 'line_text']
