"""Seven deterministic wrong rules ("bugs").

Each bug takes the PREVIOUS line (our AST, never re-evaluated by SymPy, so
the student's structure is preserved) and returns the list of lines the buggy
rule would write. An empty list means the rule does not apply.
Expression bugs are lifted to both sides of an equation.
Outputs are compared by mathematical equivalence elsewhere, never by text.
"""
from __future__ import annotations

from fractions import Fraction
from typing import Callable, Optional

from verify.parse import Div, Line, Neg, Node, Num, Prod, Sum, Var

BugFn = Callable[[Line], list[Line]]


# ------------------------------------------------------------- helpers
def const_value(n: Node) -> Optional[Fraction]:
    if isinstance(n, Num):
        return n.value
    if isinstance(n, Neg) and isinstance(n.arg, Num):
        return -n.arg.value
    return None


def x_coeff(n: Node) -> Optional[Fraction]:
    """k for terms of the form x, kx, -kx, x*k; else None."""
    if isinstance(n, Var) and n.name == 'x':
        return Fraction(1)
    if isinstance(n, Neg):
        k = x_coeff(n.arg)
        return -k if k is not None else None
    if isinstance(n, Prod) and len(n.factors) == 2:
        a, b = n.factors
        for c, v in ((a, b), (b, a)):
            if isinstance(v, Var) and v.name == 'x' and const_value(c) is not None:
                return const_value(c)
    return None


def terms(n: Node) -> tuple:
    return n.terms if isinstance(n, Sum) else (n,)


def make_sum(ts) -> Node:
    ts = tuple(ts)
    if not ts:
        return Num(Fraction(0))
    return ts[0] if len(ts) == 1 else Sum(ts)


def scale(k: Node, t: Node) -> Node:
    """k * t, keeping a leading minus outside: k * (-u) -> -(k u)."""
    if isinstance(t, Neg):
        return Neg(Prod((k, t.arg)))
    return Prod((k, t))


def strip_sign(t: Node) -> Node:
    if isinstance(t, Neg):
        return t.arg
    if isinstance(t, Num) and t.value < 0:
        return Num(-t.value)
    return t


def is_negative_term(t: Node) -> bool:
    return isinstance(t, Neg) or (isinstance(t, Num) and t.value < 0)


def x_term(k: Fraction) -> Node:
    if k == 1:
        return Var('x')
    if k == -1:
        return Neg(Var('x'))
    return Prod((Num(k), Var('x'))) if k > 0 else Neg(Prod((Num(-k), Var('x'))))


def rewrite(node: Node, fn: Callable[[Node], Optional[Node]]) -> Node:
    """Bottom-up rewrite: children first, then try fn on the node itself."""
    if isinstance(node, Neg):
        node = Neg(rewrite(node.arg, fn))
    elif isinstance(node, Sum):
        node = Sum(tuple(rewrite(t, fn) for t in node.terms))
    elif isinstance(node, Prod):
        node = Prod(tuple(rewrite(f, fn) for f in node.factors))
    elif isinstance(node, Div):
        node = Div(rewrite(node.num, fn), rewrite(node.den, fn))
    out = fn(node)
    return node if out is None else out


def lift(expr_fn: Callable[[Node], Optional[Node]]) -> BugFn:
    """Turn a node-level wrong rule into a line-level bug applied to both sides."""
    def run(line: Line) -> list[Line]:
        left = rewrite(line.left, expr_fn)
        right = rewrite(line.right, expr_fn) if line.right is not None else None
        if left == line.left and right == line.right:
            return []
        return [Line(line.kind, left, right)]
    return run


def _scaled_sum(n: Node):
    """Prod of exactly (constant, Sum) in either order -> (k_node, sum) else None."""
    if isinstance(n, Prod) and len(n.factors) == 2:
        a, b = n.factors
        if const_value(a) is not None and isinstance(b, Sum):
            return a, b
        if const_value(b) is not None and isinstance(a, Sum):
            return b, a
    return None


# --------------------------------------------------- expression bugs
def _dist_first_only(n: Node) -> Optional[Node]:
    """a(b + c) -> ab + c"""
    m = _scaled_sum(n)
    if not m:
        return None
    k, s = m
    return Sum((scale(k, s.terms[0]),) + s.terms[1:])


def _dist_sign_lost(n: Node) -> Optional[Node]:
    """a(b - c) -> ab + ac"""
    m = _scaled_sum(n)
    if not m or not any(is_negative_term(t) for t in m[1].terms):
        return None
    k, s = m
    return Sum(tuple(Prod((k, strip_sign(t))) for t in s.terms))


def _minus_bracket(n: Node) -> Optional[Node]:
    """-(b + c) -> -b + c"""
    if isinstance(n, Neg) and isinstance(n.arg, Sum):
        first, rest = n.arg.terms[0], n.arg.terms[1:]
        neg_first = first.arg if isinstance(first, Neg) else Neg(first)
        return Sum((neg_first,) + rest)
    return None


def _combine_unlike(n: Node) -> Optional[Node]:
    """kx + c -> (k + c)x   (first x-term absorbs the first constant)"""
    if not isinstance(n, Sum):
        return None
    xi = next((i for i, t in enumerate(n.terms) if x_coeff(t) is not None), None)
    ci = next((i for i, t in enumerate(n.terms) if const_value(t) not in (None, 0)), None)
    if xi is None or ci is None:
        return None
    merged = x_term(x_coeff(n.terms[xi]) + const_value(n.terms[ci]))
    out = [merged if i == xi else t for i, t in enumerate(n.terms) if i != ci]
    return make_sum(out)


dist_first_only = lift(_dist_first_only)
dist_sign_lost = lift(_dist_sign_lost)
minus_bracket = lift(_minus_bracket)
combine_unlike = lift(_combine_unlike)


# ----------------------------------------------------- equation bugs
def transpose_no_flip(line: Line) -> list[Line]:
    """x + 3 = 14 -> x = 14 + 3  (term moved across = without changing sign)"""
    if line.kind != 'eq':
        return []
    out = []
    lt = terms(line.left)
    ci = next((i for i, t in enumerate(lt) if const_value(t) is not None), None)
    if len(lt) > 1 and ci is not None:                       # constant from left to right
        rest = [t for i, t in enumerate(lt) if i != ci]
        out.append(Line('eq', make_sum(rest), make_sum(terms(line.right) + (lt[ci],))))
    rt = terms(line.right)
    xi = next((i for i, t in enumerate(rt) if x_coeff(t) is not None), None)
    if len(rt) > 1 and xi is not None:                       # x-term from right to left
        rest = [t for i, t in enumerate(rt) if i != xi]
        out.append(Line('eq', make_sum(lt + (rt[xi],)), make_sum(rest)))
    return out


def divide_one_term(line: Line) -> list[Line]:
    """2x + 6 = 14 -> x + 6 = 7  (only the x-term and the other side divided by k)"""
    if line.kind != 'eq':
        return []
    out = []
    for side, other, flip in ((line.left, line.right, False), (line.right, line.left, True)):
        ts = terms(side)
        if len(ts) < 2:
            continue
        xi = next((i for i, t in enumerate(ts) if x_coeff(t) not in (None, 0, 1)), None)
        if xi is None:
            continue
        k = x_coeff(ts[xi])
        new_side = make_sum([Var('x') if i == xi else t for i, t in enumerate(ts)])
        new_other = Div(other, Num(k))
        out.append(Line('eq', new_other, new_side) if flip else Line('eq', new_side, new_other))
    return out


def one_side_only(line: Line) -> list[Line]:
    """An operation applied to one side only, e.g. x + 3 = 14 -> x = 14 (3 removed on the left only)."""
    if line.kind != 'eq':
        return []
    out = []
    L, R = line.left, line.right
    lt, rt = terms(L), terms(R)
    ci = next((i for i, t in enumerate(lt) if const_value(t) is not None), None)
    if len(lt) > 1 and ci is not None:                       # constant removed from left only
        out.append(Line('eq', make_sum([t for i, t in enumerate(lt) if i != ci]), R))
    ci = next((i for i, t in enumerate(rt) if const_value(t) is not None), None)
    if len(rt) > 1 and ci is not None:                       # constant removed from right only
        out.append(Line('eq', L, make_sum([t for i, t in enumerate(rt) if i != ci])))
    k = x_coeff(L)
    if k not in (None, 0, 1) and const_value(R) is not None:  # division applied to one side only
        out.append(Line('eq', Var('x'), R))                     # kx = c -> x = c
        out.append(Line('eq', L, Num(const_value(R) / k)))     # kx = c -> kx = c/k (right divided only)
    return out


BUGS: dict[str, BugFn] = {
    'dist_first_only': dist_first_only,
    'dist_sign_lost': dist_sign_lost,
    'minus_bracket': minus_bracket,
    'transpose_no_flip': transpose_no_flip,
    'divide_one_term': divide_one_term,
    'combine_unlike': combine_unlike,
    'one_side_only': one_side_only,
}

BUG_LABELS: dict[str, str] = {
    'dist_first_only': 'Multiplies only the first term inside the bracket',
    'dist_sign_lost': 'Loses the minus sign when multiplying out a bracket',
    'minus_bracket': 'Changes the sign of only the first term after a minus bracket',
    'transpose_no_flip': 'Moves a term across = without changing its sign',
    'divide_one_term': 'Divides only one term of a side by the coefficient',
    'combine_unlike': 'Adds unlike terms (x-terms and numbers) together',
    'one_side_only': 'Applies an operation to one side of the equation only',
}

BASELINE_LABELS: dict[str, str] = {
    'slip': 'Knows the rule, made a slip',
    'prerequisite': 'Arithmetic or sign fluency gap',
}

# Example from the specification for every bug: (previous line, buggy line).
EXAMPLES: dict[str, tuple[str, str]] = {
    'dist_first_only': ('2(x+3)', '2x+3'),
    'dist_sign_lost': ('3(x-2)', '3x+6'),
    'minus_bracket': ('-(x+3)', '-x+3'),
    'transpose_no_flip': ('x+3=14', 'x=14+3'),
    'divide_one_term': ('2x+6=14', 'x+6=7'),
    'combine_unlike': ('2x+3', '5x'),
    'one_side_only': ('x+3=14', 'x=14'),
}
