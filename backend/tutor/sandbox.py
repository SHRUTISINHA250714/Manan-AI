"""Counterfactual sandbox: the student's claimed rule against the true value, for numbers they pick.

One counterexample disproves a rule. One match NEVER proves it.
"""
from __future__ import annotations

import sympy as sp

from models import SandboxResponse
from verify.parse import ALL_FUNCS, SANDBOX_VARS, Unsupported, free_vars, parse_line, substitute, to_sympy, to_text

# claim: 'true form = buggy form', in variables a, b, c (and x where needed)
SANDBOX_CLAIMS: dict[str, dict] = {
    'dist_first_only': {'claim': 'a(b+c)=ab+c', 'display': 'a(b + c) = ab + c', 'values': {'a': 2, 'b': 3, 'c': 4}},
    'dist_sign_lost': {'claim': 'a(b-c)=ab+ac', 'display': 'a(b - c) = ab + ac', 'values': {'a': 2, 'b': 5, 'c': 3}},
    'minus_bracket': {'claim': 'a-(b+c)=a-b+c', 'display': 'a - (b + c) = a - b + c', 'values': {'a': 10, 'b': 3, 'c': 2}},
    'combine_unlike': {'claim': 'ax+b=(a+b)x', 'display': 'ax + b = (a + b)x', 'values': {'a': 2, 'b': 3, 'x': 4}},
    'transpose_no_flip': {'claim': '(b+a)+a=b', 'display': 'If x + a = b then x = b + a. Check: put x = b + a back into x + a',
                          'values': {'a': 3, 'b': 14}},
    'one_side_only': {'claim': 'b+a=b', 'display': 'If x + a = b then x = b. Check: put x = b back into x + a',
                      'values': {'a': 3, 'b': 14}},
    'divide_one_term': {'claim': 'a(c/a-b)+b=c', 'display': 'If ax + b = c then x + b = c/a. Check: put x = c/a - b back into ax + b',
                        'values': {'a': 2, 'b': 6, 'c': 14}},
}


def evaluate(claim: str, values: dict[str, int]) -> SandboxResponse:
    line = parse_line(claim, allowed_vars=SANDBOX_VARS, allowed_funcs=ALL_FUNCS)
    if line.kind != 'eq':
        raise Unsupported('a claim needs exactly one =')
    needed = free_vars(line.left) | free_vars(line.right)
    if not needed <= set(values):
        raise Unsupported(f'give a value for: {", ".join(sorted(needed - set(values)))}')
    if any(abs(v) > 999 for v in values.values()):
        raise Unsupported('use numbers between -999 and 999')
    vals = {k: v for k, v in values.items() if k in needed}
    lw, rw = substitute(line.left, vals), substitute(line.right, vals)
    left, right = sp.nsimplify(sp.simplify(to_sympy(lw))), sp.nsimplify(sp.simplify(to_sympy(rw)))
    if any(v.has(sp.zoo, sp.oo, sp.nan) for v in (left, right)):
        raise Unsupported('not defined for these numbers (division by zero)')
    equal = bool(left == right)
    if equal:
        msg = (f'Both sides give {left} for these numbers. One match does not prove a rule: '
               f'try different numbers to test it again.')
    else:
        msg = (f'The two sides differ ({left} and {right}), so this rule is not true in general: '
               f'one counterexample is enough to disprove it. What causes the gap of {left - right}?')
    return SandboxResponse(left=str(left), right=str(right), equal=equal,
                           left_work=f'{to_text(lw)} = {left}', right_work=f'{to_text(rw)} = {right}', message=msg)
