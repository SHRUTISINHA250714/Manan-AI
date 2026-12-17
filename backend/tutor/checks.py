"""Check items: every intervention ends in a task whose answer SymPy knows.

Success and failure are never a judgment call by the LLM. Items come from
deterministic families so a failed item is always followed by a FRESH item.
Index for rung r, attempt k is 2*r + k (0..7); indices 8 and 9 are the
worked examples used by the faded-example rung.
"""
from __future__ import annotations

import re
from typing import Literal, Optional

import sympy as sp

from bugs.library import BUGS
from models import CheckItem
from verify.parse import (X, Div, Line, Neg, Pow, Prod, Sum, Unsupported, line_text,
                          parse_line, parse_side, to_sympy)
from verify.steps import pretty, same_meaning, same_structure, solution

Grade = Literal['correct', 'wrong', 'unreadable']

FAMILY_OF: dict[str, str] = {
    'dist_first_only': 'expand_pos',
    'dist_sign_lost': 'expand_neg',
    'minus_bracket': 'neg_bracket',
    'combine_unlike': 'combine',
    'transpose_no_flip': 'solve_add',
    'one_side_only': 'solve_add',
    'divide_one_term': 'solve_lin',
}

PARAMS: dict[str, list[tuple]] = {
    'expand_pos': [(5, 1), (6, 1), (3, 5), (2, 7), (4, 2), (5, 3), (2, 6), (7, 2), (4, 3), (5, 2)],
    'expand_neg': [(5, 1), (6, 1), (3, 5), (2, 7), (4, 2), (5, 3), (2, 6), (7, 2), (4, 3), (5, 2)],
    'neg_bracket': [(10, 4), (12, 5), (9, 2), (11, 6), (8, 3), (13, 4), (10, 7), (14, 2), (9, 5), (12, 3)],
    'combine': [(3, 4), (5, 2), (2, 7), (4, 5), (6, 1), (3, 8), (2, 5), (5, 6), (4, 3), (6, 2)],
    'solve_add': [(7, 5), (4, 9), (6, 3), (8, 2), (5, 6), (9, 4), (3, 8), (6, 7), (2, 5), (7, 3)],
    'solve_lin': [(3, 6, 5), (2, 5, 4), (4, 3, 2), (5, 2, 3), (3, 4, 6), (2, 7, 5),
                  (4, 1, 3), (5, 3, 2), (3, 2, 4), (2, 3, 6)],
}

# Examples used by the representation rung (never the student's own question).
REP_EXAMPLE: dict[str, str] = {
    'expand_pos': '3(x+2)', 'expand_neg': '3(x-2)', 'neg_bracket': '10-(x+3)',
    'combine': '4x+3', 'solve_add': 'x+3=10', 'solve_lin': '3x+6=21',
}

TEACHBACK: dict[str, tuple[str, str]] = {
    # family -> (statement the student explains, the expression whose terms must be mentioned)
    'expand_pos': ('3(x + 4) = 3x + 12', '3(x+4)'),
    'expand_neg': ('3(x - 4) = 3x - 12', '3(x-4)'),
    'neg_bracket': ('10 - (x + 4) = 6 - x', '10-(x+4)'),
    'combine': ('3x + 4 + 2x = 5x + 4', '3x+4+2x'),
    'solve_add': ('x + 5 = 12 gives x = 7, not 17', 'x+5=12'),
    'solve_lin': ('3x + 6 = 21 gives x = 5', '3x+6=21'),
}


def family_for(bug_id: Optional[str], prev_text: str) -> str:
    """Family of the target bug, or a structural fallback when no bug matched."""
    if bug_id in FAMILY_OF:
        return FAMILY_OF[bug_id]
    return 'expand_pos' if '(' in prev_text else 'solve_add'


def make_check(family: str, idx: int) -> CheckItem:
    p = PARAMS[family][idx % len(PARAMS[family])]
    if family == 'expand_pos':
        a, b = p
        return CheckItem(kind='expand', ask=f'Expand {a}(x + {b}).', target=f'{a}(x+{b})', answer=f'{a}x+{a * b}')
    if family == 'expand_neg':
        a, b = p
        return CheckItem(kind='expand', ask=f'Expand {a}(x - {b}).', target=f'{a}(x-{b})', answer=f'{a}x-{a * b}')
    if family == 'neg_bracket':
        c, b = p
        return CheckItem(kind='simplify', ask=f'Simplify {c} - (x + {b}).', target=f'{c}-(x+{b})',
                         answer=f'{c - b}-x')
    if family == 'combine':
        a, b = p
        return CheckItem(kind='simplify', ask=f'Simplify {a}x + {b} + 2x.', target=f'{a}x+{b}+2x',
                         answer=f'{a + 2}x+{b}')
    if family == 'solve_add':
        n, b = p
        return CheckItem(kind='solve', ask=f'Solve x + {b} = {n + b}. What is x?', target=f'x+{b}={n + b}',
                         answer=str(n))
    if family == 'solve_lin':
        a, b, n = p
        return CheckItem(kind='solve', ask=f'Solve {a}x + {b} = {a * n + b}. What is x?',
                         target=f'{a}x+{b}={a * n + b}', answer=str(n))
    raise ValueError(family)


def worked_example(family: str, idx: int) -> list[str]:
    """A fully worked example on a DIFFERENT problem (allowed: it reveals no answer of the student's)."""
    p = PARAMS[family][idx % len(PARAMS[family])]
    if family in ('expand_pos', 'expand_neg'):
        a, b = p
        s = '+' if family == 'expand_pos' else '-'
        return [f'{a}(x {s} {b})', f'{a}·x {s} {a}·{b}', f'{a}x {s} {a * b}']
    if family == 'neg_bracket':
        c, b = p
        return [f'{c} - (x + {b})', f'{c} - x - {b}', f'{c - b} - x']
    if family == 'combine':
        a, b = p
        return [f'{a}x + {b} + 2x', f'{a}x + 2x + {b}', f'{a + 2}x + {b}']
    if family == 'solve_add':
        n, b = p
        return [f'x + {b} = {n + b}', f'x + {b} - {b} = {n + b} - {b}', f'x = {n}']
    a, b, n = p
    return [f'{a}x + {b} = {a * n + b}', f'{a}x = {a * n + b} - {b}', f'{a}x = {a * n}', f'x = {n}']


# ------------------------------------------------------------- grading
_SEGMENT = re.compile(r'[0-9x+\-*/^().= ×·−]+')


def extract_line(text: str) -> Optional[Line]:
    """Longest parseable maths segment in a reply that contains a digit or x."""
    segs = sorted((s.strip() for s in _SEGMENT.findall(text.lower())), key=len, reverse=True)
    for seg in segs:
        if not re.search(r'[0-9x]', seg):
            continue
        try:
            return parse_line(seg)
        except Unsupported:
            continue
    return None


def is_expanded(n) -> bool:
    """No bracket left to multiply out: no k(...) product with a sum, no -(sum), no (sum)^n, no (sum)/k."""
    if isinstance(n, Prod):
        return not any(isinstance(f, (Sum, Neg)) and _has_sum(f) for f in n.factors) and all(map(is_expanded, n.factors))
    if isinstance(n, Neg):
        return not isinstance(n.arg, Sum) and is_expanded(n.arg)
    if isinstance(n, Sum):
        return all(not isinstance(t, Sum) and is_expanded(t) for t in n.terms)
    if isinstance(n, Pow):
        return not _has_sum(n.base)
    if isinstance(n, Div):
        return not _has_sum(n.num) and is_expanded(n.den)
    return True


def _has_sum(n) -> bool:
    if isinstance(n, Sum):
        return True
    if isinstance(n, Neg):
        return _has_sum(n.arg)
    return False


def is_collected(n) -> bool:
    """At most one x-term and one constant term at the top level."""
    from bugs.library import const_value, terms, x_coeff
    ts = terms(n)
    return (sum(1 for t in ts if x_coeff(t) is not None) <= 1
            and sum(1 for t in ts if const_value(t) is not None) <= 1
            and all(x_coeff(t) is not None or const_value(t) is not None for t in ts))


def grade(item: CheckItem, text: str) -> Grade:
    line = extract_line(text)
    if line is None:
        return 'unreadable'
    try:
        if item.kind in ('expand', 'simplify') or (item.kind == 'drill' and 'x' in item.answer):
            # '5(x+1) = 5x + 5' -> grade the right-hand side (the student's result)
            node = line.right if line.kind == 'eq' else line.left
            ok = same_meaning(Line('expr', node), Line('expr', parse_side(item.answer)))
            ok = ok and is_expanded(node)
            if item.kind in ('simplify', 'drill'):
                ok = ok and is_collected(node)
            return 'correct' if ok else 'wrong'
        if item.kind in ('solve', 'value', 'drill'):
            from probes.select import reply_value
            v = reply_value(text)
            if v is None:
                return 'unreadable'
            return 'correct' if v == sp.nsimplify(item.answer) else 'wrong'
        if item.kind == 'locate':
            prev = parse_line(item.target)
            if line.kind != prev.kind or same_structure(line, prev):
                return 'wrong'                          # copying the line back is not a correction
            return 'correct' if same_meaning(line, parse_line(item.answer)) else 'wrong'
    except Unsupported:
        return 'unreadable'
    return 'wrong'


def bug_predictions(item: CheckItem, hyp_ids: list[str]) -> dict[str, str]:
    """What each bug hypothesis predicts for this check item (used as extra ledger evidence)."""
    out = {}
    try:
        line = parse_line(item.target)
    except Unsupported:
        return out
    for h in hyp_ids:
        if h not in BUGS:
            continue
        for cand in BUGS[h](line):
            try:
                if not same_meaning(line, cand):
                    out[h] = (str(solution(cand)) if cand.kind == 'eq' else pretty(sp.expand(to_sympy(cand.left))))
                    break
            except Unsupported:
                continue
    return out


def matches_prediction(item: CheckItem, text: str, predicted: str) -> bool:
    line = extract_line(text)
    if line is None:
        return False
    try:
        if item.kind == 'solve':
            from probes.select import reply_value
            return reply_value(text) == sp.nsimplify(predicted)
        node = line.right if (line.kind == 'eq' and line.right is not None) else line.left
        return same_meaning(Line('expr', node), Line('expr', parse_side(predicted)))
    except Unsupported:
        return False


# -------------------------------------------------------- representation
def representation(family: str, bug_id: Optional[str]) -> dict:
    """Three views: symbolic, number table (x = 1, 2, 3), blocks (expand_pos only)."""
    ex = parse_line(REP_EXAMPLE[family])
    rule = None
    if bug_id in BUGS:
        for cand in BUGS[bug_id](ex):
            try:
                if not same_meaning(ex, cand):
                    rule = cand
                    break
            except Unsupported:
                continue
    if ex.kind == 'expr':
        orig = to_sympy(ex.left)
        correct = sp.expand(orig)
        cols = ['x', line_text(ex)] + ([f'{line_text(rule)} (your rule)'] if rule else []) + [pretty(correct)]
        rows = []
        for xv in (1, 2, 3):
            row = [str(xv), str(orig.subs(X, xv))]
            if rule:
                row.append(str(to_sympy(rule.left).subs(X, xv)))
            row.append(str(correct.subs(X, xv)))
            rows.append(row)
        blocks = None
        if family == 'expand_pos':
            a, b = ex.left.factors[0].value, ex.left.factors[1].terms[1].value
            blocks = {'groups': int(a), 'b': int(b)}
        return {'symbolic': {'from': line_text(ex), 'to': pretty(correct)},
                'table': {'columns': cols, 'rows': rows}, 'blocks': blocks}
    true_x = solution(ex)
    xs = [true_x] + ([solution(rule)] if rule else [])
    lhs, rhs = to_sympy(ex.left), to_sympy(ex.right)
    cols = ['x', f'left side {line_text(Line("expr", ex.left))}', f'right side {line_text(Line("expr", ex.right))}', 'balanced?']
    rows = [[str(v), str(lhs.subs(X, v)), str(rhs.subs(X, v)), 'yes' if lhs.subs(X, v) == rhs.subs(X, v) else 'no']
            for v in xs]
    return {'symbolic': {'from': line_text(ex), 'to': f'x = {true_x}'},
            'table': {'columns': cols, 'rows': rows}, 'blocks': None}
