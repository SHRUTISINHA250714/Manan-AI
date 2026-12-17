"""Trigonometric values (NCERT Class 10, chapter 8): evaluate expressions at 0, 30, 45, 60, 90 degrees.

Wrong rules are transformations of the expression tree (swap sin and cos, invert tan,
read sin^2 as 2 sin), so a rule's prediction is computed, never hand-written.
A 'fact line' such as 'sin 60 = 1/2' is checked against the true value of its trig term.
"""
from __future__ import annotations

import re
from fractions import Fraction
from typing import Optional

import sympy as sp

from domains.base import (Domain, Problem, Reading, Rule, _strip, eval_part, fmt_num, nice, read_labelled,
                          same_value, times_x, unlatex)
from verify.parse import (ALL_FUNCS, Div, Func, Neg, Num, Pow, Prod, Sum, Unsupported, parse_side, to_sympy,
                          to_text)

ANGLES = (0, 30, 45, 60, 90)
TRIG = re.compile(r'sin|cos|tan', re.I)
FACT = re.compile(r'^\s*\(?\s*(sin|cos|tan)\s*(\^\s*2)?\s*\(?\s*\d+\s*\)?\s*°?\s*\)?\s*(\^\s*2)?\s*$', re.I)


def display(node) -> str:
    t = to_text(node)
    t = re.sub(r'\((sin|cos|tan)\((\d+)\)\)\^2', r'\1²\2°', t)
    t = re.sub(r'(sin|cos|tan)\((\d+)\)', r'\1 \2°', t)
    return t.replace('*', ' × ')


def _transform(node, rule: str, which: Optional[int], counter: list):
    """Apply a wrong rule to every matching node (which=None) or only the which-th one."""
    def hit() -> bool:
        i = counter[0]
        counter[0] += 1
        return which is None or which == i

    if isinstance(node, Pow) and rule == 'trig_square_double' and isinstance(node.base, Func) \
            and node.base.name != 'sqrt' and node.exp == 2:
        if hit():
            return Prod((Num(Fraction(2)), node.base))
        return node
    if isinstance(node, Func):
        if rule == 'trig_swap' and node.name in ('sin', 'cos'):
            if hit():
                return Func('cos' if node.name == 'sin' else 'sin', node.arg)
        elif rule == 'trig_tan_inverse' and node.name == 'tan':
            if hit():
                return Div(Num(Fraction(1)), node)
        return node
    if isinstance(node, Neg):
        return Neg(_transform(node.arg, rule, which, counter))
    if isinstance(node, Sum):
        return Sum(tuple(_transform(t, rule, which, counter) for t in node.terms))
    if isinstance(node, Prod):
        return Prod(tuple(_transform(f, rule, which, counter) for f in node.factors))
    if isinstance(node, Div):
        return Div(_transform(node.num, rule, which, counter), _transform(node.den, rule, which, counter))
    if isinstance(node, Pow):
        return Pow(_transform(node.base, rule, which, counter), node.exp)
    return node


def _value(node):
    v = to_sympy(node)
    if v.has(sp.zoo, sp.oo, sp.nan):
        raise Unsupported('undefined')
    return sp.nsimplify(sp.simplify(v))


def rule_values(node, rule: str) -> list:
    """Every value the rule can produce: applied everywhere first, then to one place at a time."""
    counter = [0]
    _transform(node, rule, None, counter)
    n = counter[0]
    out, true = [], _value(node)
    for which in [None] + list(range(n if n > 1 else 0)):
        try:
            v = _value(_transform(node, rule, which, [0]))
        except (Unsupported, ZeroDivisionError):
            continue
        if not same_value(v, true) and not any(same_value(v, o) for o in out):
            out.append(v)
    return out if n else []


def _angles_ok(node) -> bool:
    if isinstance(node, Func):
        if node.name == 'sqrt':
            return _angles_ok(node.arg)
        if not isinstance(node.arg, Num) or node.arg.value not in ANGLES:
            return False
        return not (node.name == 'tan' and node.arg.value == 90)
    for child in getattr(node, 'terms', ()) + getattr(node, 'factors', ()):
        if not _angles_ok(child):
            return False
    for attr in ('arg', 'base', 'num', 'den'):
        if hasattr(node, attr) and not isinstance(node, Func) and not _angles_ok(getattr(node, attr)):
            return False
    return True


class Trig(Domain):
    name = 'trig'
    title = 'Trigonometry values'
    rules = {
        'trig_swap': Rule('trig_swap', 'sin and cos values swapped (sin 30° taken as √3/2)', 'special_angles',
                          ('trig_eval',),
                          {'claim': 'sin(a)=cos(a)', 'values': {'a': 30}, 'display': 'sin a = cos a (a in degrees)'}),
        'trig_tan_inverse': Rule('trig_tan_inverse', 'tan taken upside down (cos/sin instead of sin/cos)',
                                 'tan_ratio', ('trig_eval',),
                                 {'claim': 'tan(a)=cos(a)/sin(a)', 'values': {'a': 60},
                                  'display': 'tan a = cos a / sin a (a in degrees)'}),
        'trig_square_double': Rule('trig_square_double', 'sin²θ read as 2 × sin θ', 'squares_trig',
                                   ('trig_eval',),
                                   {'claim': '(sin(a))^2=2sin(a)', 'values': {'a': 30},
                                    'display': '(sin a)^2 = 2 sin a (a in degrees)'}),
    }
    drills = {
        'special_angles': [('A right triangle has a 30° angle, opposite side 1 and hypotenuse 2. What is sin 30°?', '1/2'),
                           ('In the same triangle the adjacent side is sqrt(3). What is cos 30°?', 'sqrt(3)/2')],
        'tan_ratio': [('In a right triangle, opposite = 1 and adjacent = 1. What is tan of that angle?', '1'),
                      ('If sin A = sqrt(3)/2 and cos A = 1/2, what is sin A / cos A?', 'sqrt(3)')],
        'squares_trig': [('What is (1/2)^2?', '1/4'), ('What is (sqrt(3)/2)^2?', '3/4')],
    }
    root_causes = {
        'special_angles': ('the special-triangle values (which side is opposite, which is adjacent) are not yet secure',
                           'draw the 30-60-90 triangle with a teacher and read sin and cos off the sides'),
        'tan_ratio': ('tan as opposite over adjacent (sin/cos) is not yet secure',
                      'label opposite and adjacent on triangles, then build tan from the two sides'),
        'squares_trig': ('the notation sin²θ = (sin θ)² is not yet secure',
                         'rewrite each sin²θ as (sin θ)(sin θ) before substituting values'),
    }

    # --------------------------------------------------------------- recognise
    def recognise(self, question: str) -> Optional[Problem]:
        if not TRIG.search(question):
            return None
        q = times_x(unlatex(question).replace('−', '-').replace('·', '*').replace('×', '*'))
        q = re.sub(r'^.*?\b(evaluate|find the value of|value of|simplify|find|compute|calculate)\b\s*:?\s*', '',
                   q, flags=re.I)
        q = q.strip().rstrip('.?').strip()
        try:
            node = parse_side(q, allowed_vars=frozenset(), allowed_funcs=ALL_FUNCS)
            _value(node)
        except Unsupported:
            return None
        if not _angles_ok(node):
            return None
        return Problem(self.name, 'trig_eval', {'expr': to_text(node)}, f'Evaluate {display(node)}')

    def _node(self, p: Problem):
        return parse_side(p.params['expr'], allowed_vars=frozenset(), allowed_funcs=ALL_FUNCS)

    # --------------------------------------------------------------- truth
    def quantities(self, p: Problem) -> dict:
        return {'ans': _value(self._node(p))}

    def check_line(self, text: str, p: Problem):
        """Override: a fact line ('sin 60 = sqrt(3)/2') is checked against its own trig term."""
        from domains.engine import LineCheck
        t = times_x(_strip(text))
        parts = [x.strip() for x in t.split('=') if x.strip()]
        if not parts:
            return LineCheck('unreadable')
        ref, context = self.answer(p), self._node(p)
        first = parts[0]
        if FACT.match(first) and len(parts) > 1:
            _, fv = eval_part(first)
            if fv is not None:
                ref = fv
                context = parse_side(first.replace('°', ''), allowed_vars=frozenset(), allowed_funcs=ALL_FUNCS)
                parts = parts[1:]
        approx = bool(re.search(r'\d\.\d', t))
        values = []
        for part in parts:
            _, v = eval_part(part)
            if v is None:
                continue
            values.append(v)
            if not same_value(v, ref, approx):
                return LineCheck('wrong', value=v, q='ans', values=values, context=to_text(context))
        if not values:
            return LineCheck('formula' if re.search(r'[A-Za-z]', t) else 'unreadable')
        return LineCheck('ok', value=values[-1], q='ans', values=values)

    def line_rules(self, check, p: Problem) -> list[str]:
        node = parse_side(check.context, allowed_vars=frozenset(), allowed_funcs=ALL_FUNCS) if check.context \
            else self._node(p)
        return [rid for rid in self.rules if any(same_value(check.value, v, True) for v in rule_values(node, rid))]

    # --------------------------------------------------------------- rules
    def rule_quantities(self, rule_id: str, p: Problem) -> dict:
        vals = rule_values(self._node(p), rule_id)
        return {'ans': vals} if vals else {}

    # --------------------------------------------------------------- items
    TRIG_ITEMS = ['2 sin 30 + tan 60 cos 30', 'sin 60', 'tan 30', 'sin^2 30 + cos^2 30', '4 sin 30 cos 60',
                  'tan 60 sin 60', 'cos^2 30 + sin 30', '2 cos 60 + tan 45', 'sin^2 60 + tan 45',
                  '3 tan 30 sin 60', 'cos 30 + 2 sin^2 45', 'tan 45 + 2 sin 30']

    def instance(self, kind: str, idx: int) -> Problem:
        return self.recognise('Evaluate ' + self.TRIG_ITEMS[idx % len(self.TRIG_ITEMS)])

    def worked(self, p: Problem) -> list[str]:
        node = self._node(p)
        sub = re.sub(r'(sin|cos|tan)\((\d+)\)', lambda m: f'({nice(_value(parse_side(m.group(0), frozenset(), ALL_FUNCS)))})',
                     p.params['expr'])
        return [f'= {sub.replace("sqrt", "√")}'.replace('*', ' × '), f'= {nice(_value(node))}']

    def reasons(self, p: Problem) -> list[str]:
        return ['Replace each trig value by its exact value from the special-angle table '
                '(sin 30° = 1/2, cos 30° = √3/2, tan 60° = √3, ...). A square applies to the value.',
                'Multiply and add the exact values.']

    def correct_lines(self, p: Problem) -> list[str]:
        return [ln.replace('√', 'sqrt') for ln in self.worked(p)]

    def buggy_lines(self, p: Problem, rule_id: str) -> list[str]:
        q = self.rule_quantities(rule_id, p)
        if not q:
            return self.correct_lines(p)
        node = _transform(self._node(p), rule_id, None, [0])
        sub = re.sub(r'(sin|cos|tan)\((\d+)\)', lambda m: f'({fmt_num(_value(parse_side(m.group(0), frozenset(), ALL_FUNCS)))})',
                     to_text(node))
        return [f'= {sub}', f'= {fmt_num(q["ans"][0])}']

    def representation(self, p: Problem, rule_id: Optional[str]) -> dict:
        cols = ['θ', 'sin θ', 'cos θ', 'tan θ']
        if rule_id == 'trig_swap':
            cols.append('sin θ (your rule)')
        elif rule_id == 'trig_tan_inverse':
            cols.append('tan θ (your rule)')
        elif rule_id == 'trig_square_double':
            cols += ['sin²θ', '2 sin θ (your rule)']
        rows = []
        for a in ANGLES:
            s, c = sp.sin(sp.pi * a / 180), sp.cos(sp.pi * a / 180)
            t = 'not defined' if a == 90 else nice(sp.nsimplify(s / c))
            row = [f'{a}°', nice(s), nice(c), t]
            if rule_id == 'trig_swap':
                row.append(nice(c))
            elif rule_id == 'trig_tan_inverse':
                row.append('not defined' if a == 0 else nice(sp.nsimplify(c / s)))
            elif rule_id == 'trig_square_double':
                row += [nice(sp.nsimplify(s * s)), nice(2 * s)]
            rows.append(row)
        return {'symbolic': {'from': 'tan θ = sin θ / cos θ', 'to': 'tan 60° = (√3/2) ÷ (1/2) = √3'},
                'table': {'columns': cols, 'rows': rows}, 'blocks': None, 'example': 'special angles'}

    def teachback(self, kind: str, rule_id: Optional[str]) -> tuple[str, str]:
        if rule_id == 'trig_tan_inverse':
            return ('tan 60° = sin 60° / cos 60° = sqrt(3)', '60 3')
        if rule_id == 'trig_square_double':
            return ('sin²30° = (1/2)^2 = 1/4, not 2 × 1/2', '30 2 4')
        return ('sin 30° = 1/2 and cos 30° = sqrt(3)/2 in the 30-60-90 triangle', '30 1 2 3')


DOMAIN = Trig()
