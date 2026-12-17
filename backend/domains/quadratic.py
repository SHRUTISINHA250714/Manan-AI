"""Quadratic equations (NCERT Class 10, chapter 4): solve ax^2 + bx + c = 0.

A working line is checked by its SOLUTION SET: x^2 - 5x + 6 = 0, (x - 2)(x - 3) = 0 and
'x = 2 or x = 3' all have the set {2, 3}; '(x + 2)(x + 3) = 0' does not. Discriminant
lines ('D = 25 - 24 = 1') are checked against D. Roots come from SymPy on our own AST.
"""
from __future__ import annotations

import re
from typing import Optional

import sympy as sp

from domains.base import (Domain, Problem, Reading, Rule, _strip, _top_comma, fmt_num, label_key,
                          nice, number, read_labelled)
from verify.parse import X, Unsupported, parse_line, to_sympy
from verify.steps import pretty

SQRT = frozenset({'sqrt'})


def _poly_text(a: int, b: int, c: int) -> str:
    return pretty(sp.expand(a * X ** 2 + b * X + c))


def _expand_pm(s: str) -> list[str]:
    for tok in ('+/-', '+-', '±'):
        if tok in s:
            i = s.index(tok)
            return _expand_pm(s[:i] + '+' + s[i + len(tok):]) + _expand_pm(s[:i] + '-' + s[i + len(tok):])
    return [s]


def roots_of(expr) -> frozenset:
    poly = sp.Poly(sp.expand(expr), X)
    if poly.degree() < 1 or poly.degree() > 2:
        raise Unsupported('not a linear or quadratic equation')
    return frozenset(r for r in sp.roots(poly).keys() if r.is_real)


class Quadratic(Domain):
    name = 'quadratic'
    title = 'Quadratic equations'
    rules = {
        'quad_root_sign': Rule('quad_root_sign', 'Root signs flipped ((x − 2) = 0 read as x = −2)', 'zero_product',
                               ('quad',),
                               {'claim': '(-a-a)(-a-b)=0', 'values': {'a': 2, 'b': 3},
                                'display': 'If (x − a)(x − b) = 0 then x = −a. Check: put x = −a into (x − a)(x − b)'}),
        'quad_lost_root': Rule('quad_lost_root', 'Only one root kept (a root lost, e.g. by dividing by x)',
                               'square_roots', ('quad',)),
        'quad_formula_2': Rule('quad_formula_2', 'Quadratic formula divided by 2 instead of 2a', 'fractions',
                               ('quad',),
                               {'claim': 'c/(2a)=c/2', 'values': {'a': 2, 'c': 8},
                                'display': 'c/(2a) = c/2'}),
        'quad_disc_sign': Rule('quad_disc_sign', 'Sign slip in the discriminant (b² + 4ac instead of b² − 4ac)',
                               'signs', ('quad',),
                               {'claim': 'b^2-4a*c=b^2+4a*c', 'values': {'a': 1, 'b': 5, 'c': 6},
                                'display': 'b^2 - 4ac = b^2 + 4ac'}),
    }
    drills = {
        'zero_product': [('If (x - 4)(x + 1) = 0, what are the two values of x?', '4, -1'),
                         ('Which two numbers multiply to 6 and add to 5?', '2, 3')],
        'square_roots': [('Which two numbers give 49 when squared?', '7, -7'),
                         ('If x(x - 6) = 0, what are the two values of x?', '0, 6')],
        'fractions': [('What is (6 + 2)/4?', '2'), ('What is 10/(2 × 5)?', '1')],
        'signs': [('What is -4 × 1 × (-6)?', '24'), ('What is 25 - 4 × 1 × 6?', '1')],
    }
    root_causes = {
        'zero_product': ('the zero-product idea (a product is 0 only when a factor is 0) is not yet secure',
                         'substitute candidate values into each bracket with a teacher and see which makes it 0'),
        'square_roots': ('the idea that a quadratic can have two roots (including 0 and negatives) is not yet secure',
                         'list every number whose square is 49 with a teacher, then try x = 0 in x² = 5x'),
        'fractions': ('dividing a whole numerator by a product is not yet secure',
                      'fraction-bar practice: (6 + 2)/(2 × 2), done as one division'),
        'signs': ('multiplying negative numbers is not yet secure',
                  'sign-rule practice with -4ac for c negative and positive'),
    }

    # --------------------------------------------------------------- recognise
    def recognise(self, question: str) -> Optional[Problem]:
        q = question.replace('²', '^2').replace('−', '-').replace('X', 'x')
        m = re.search(r'[-+0-9x^ ().*/]*x\^2[-+0-9x^ ().*/]*=[-+0-9x^ ().*/]+', q)
        if not m:
            return None
        try:
            line = parse_line(m.group(0))
            expr = sp.expand(to_sympy(line.left) - to_sympy(line.right))
            poly = sp.Poly(expr, X)
        except (Unsupported, sp.PolynomialError):
            return None
        if poly.degree() != 2:
            return None
        coeffs = poly.all_coeffs()
        den = sp.ilcm(*[sp.fraction(c)[1] for c in coeffs])
        a, b, c = [int(v * den) for v in coeffs]
        if a < 0:
            a, b, c = -a, -b, -c
        return self.make(a, b, c)

    def make(self, a: int, b: int, c: int) -> Problem:
        return Problem(self.name, 'quad', {'a': a, 'b': b, 'c': c}, f'Solve {_poly_text(a, b, c)} = 0')

    # --------------------------------------------------------------- truth
    def _roots(self, p: Problem, disc=None, den=None) -> frozenset:
        a, b, c = p.params['a'], p.params['b'], p.params['c']
        if disc is None and den is None:
            return roots_of(a * X ** 2 + b * X + c)
        D = sp.Integer(b * b - 4 * a * c) if disc is None else disc
        if D < 0:
            return frozenset()
        den = 2 * a if den is None else den
        return frozenset({sp.nsimplify((-b + sp.sqrt(D)) / den), sp.nsimplify((-b - sp.sqrt(D)) / den)})

    def quantities(self, p: Problem) -> dict:
        a, b, c = p.params['a'], p.params['b'], p.params['c']
        D = sp.Integer(b * b - 4 * a * c)
        q = {'ans': self._roots(p), 'D': D, 'a': sp.Integer(a), 'b': sp.Integer(b), 'c': sp.Integer(c)}
        if D >= 0:
            q['sqrtD'] = sp.sqrt(D)
        q['x'] = q['ans']
        return q

    def label_to_q(self, label, p):
        k = label_key(label)
        if not k:
            return None
        if k == 'x':
            return 'ans'
        if k in ('a', 'b', 'c'):
            return k                              # coefficients are checked against the equation
        if k in ('d', 'δ', 'discriminant', 'b^2-4ac'):
            return 'D'
        if k in ('sqrt(d)', 'sqrtd', 'sqrt(b^2-4ac)', 'sqrt(δ)'):
            return 'sqrtD'
        return None

    def read_line(self, text: str, p: Problem) -> Reading:
        t = _strip(text).lower()
        if not t:
            return Reading('unreadable')
        t = re.sub(r'\b(or|and)\b', ',', t)
        if 'x' not in t and (re.search(r'[a-wyz]', t.replace('sqrt', '')) or ',' not in t):
            return read_labelled(text, SQRT)          # 'D = 25 - 24 = 1', or a single number
        roots: set = set()
        for st in _top_comma(t):
            st = st.strip()
            if not st:
                continue
            for v in _expand_pm(st):
                try:
                    if '=' in v:
                        line = parse_line(v, allowed_funcs=SQRT)
                        if line.kind != 'eq':
                            return Reading('unreadable')
                        roots |= roots_of(to_sympy(line.left) - to_sympy(line.right))
                    else:
                        roots.add(sp.nsimplify(number(v, SQRT)))
                except (Unsupported, sp.PolynomialError):
                    return Reading('formula' if re.search(r'[a-wyz]', v.replace('sqrt', '')) else 'unreadable')
        if not roots:
            return Reading('unreadable')
        return Reading('value', label='x', values=[frozenset(roots)], approx=bool(re.search(r'\d\.\d', t)))

    def is_final_form(self, text: str) -> bool:
        """Roots written out: 'x = 2 or x = 3', 'x = 2, 3', 'x = 3/2 ± sqrt(5)/2' (not an equation still to solve)."""
        from domains.base import simple_value_text
        t = re.sub(r'\b(or|and)\b', ',', _strip(text).lower())
        pieces = [x.strip() for x in _top_comma(t) if x.strip()]
        if not pieces:
            return False
        for piece in pieces:
            for v in _expand_pm(piece):
                rhs = v.split('=')[-1] if re.match(r'^\s*x\s*=', v) else (v if '=' not in v else None)
                if rhs is None or 'x' in rhs or not simple_value_text(rhs):
                    return False
        return True

    def read_answer(self, text: str, p: Problem):
        r = self.read_line(text, p)
        if r.kind != 'value':
            return None
        v = r.values[-1]
        return v if isinstance(v, frozenset) else frozenset({v})

    # --------------------------------------------------------------- rules
    def rule_quantities(self, rule_id: str, p: Problem) -> dict:
        a, b, c = p.params['a'], p.params['b'], p.params['c']
        roots = self._roots(p)
        out: dict = {}
        if rule_id == 'quad_root_sign':
            neg = frozenset(-r for r in roots)
            if neg != roots:
                out['ans'] = [neg]
        elif rule_id == 'quad_lost_root':
            if len(roots) == 2:
                rs = sorted(roots, key=float)
                keep = [r for r in rs if r != 0] if c == 0 else list(reversed(rs))
                out['ans'] = [frozenset({r}) for r in keep] + [frozenset({r}) for r in rs if r not in keep]
        elif rule_id == 'quad_formula_2':
            if a != 1:
                wrong = self._roots(p, den=sp.Integer(2))
                if wrong and wrong != roots:
                    out['ans'] = [wrong]
        elif rule_id == 'quad_disc_sign':
            if a * c != 0:
                D2 = sp.Integer(b * b + 4 * a * c)
                out['D'] = [D2]
                wrong = self._roots(p, disc=D2)
                if wrong and wrong != roots:
                    out['ans'] = [wrong]
        if out.get('ans'):
            out['x'] = out['ans']
        return out

    # --------------------------------------------------------------- items
    QUAD = [(1, -5, 6), (1, -7, 12), (1, -3, -10), (2, -7, 3), (1, 1, -6), (1, -6, 8), (2, -5, 2),
            (1, -9, 20), (1, 2, -8), (3, -10, 3), (1, -8, 15), (1, -4, -12)]

    def instance(self, kind: str, idx: int) -> Problem:
        return self.make(*self.QUAD[idx % len(self.QUAD)])

    def _factored(self, p: Problem) -> str:
        a, b, c = p.params['a'], p.params['b'], p.params['c']
        f = sp.factor(a * X ** 2 + b * X + c)
        return pretty(f).replace(')*(', ')(').replace('*(', '(')

    def _roots_text(self, roots) -> str:
        rs = sorted(roots, key=float)
        return ' or '.join(f'x = {fmt_num(r)}' for r in rs)

    def worked(self, p: Problem) -> list[str]:
        a, b, c = p.params['a'], p.params['b'], p.params['c']
        roots = self._roots(p)
        if all(r.is_rational for r in roots) and roots:
            return [f'{_poly_text(a, b, c)} = 0', f'{self._factored(p)} = 0', self._roots_text(roots)]
        D = b * b - 4 * a * c
        return [f'{_poly_text(a, b, c)} = 0', f'D = {b}^2 - 4({a})({c}) = {D}',
                f'x = ({-b} ± sqrt({D}))/{2 * a}', self._roots_text(roots)]

    def reasons(self, p: Problem) -> list[str]:
        if len(self.worked(p)) == 3:
            return ['Everything on one side, = 0 on the other.',
                    'Factorise: split the middle term using two numbers that multiply to a·c and add to b.',
                    'A product is 0 only when one of its factors is 0, so each bracket gives one root.']
        return ['Everything on one side, = 0 on the other.', 'Discriminant D = b^2 - 4ac (keep the signs of a, b, c).',
                'Quadratic formula x = (-b ± sqrt(D)) / 2a: the WHOLE top is divided by 2a.',
                'Work out the + and the - versions: two roots.']

    def correct_lines(self, p: Problem) -> list[str]:
        return self.worked(p)[1:]

    def buggy_lines(self, p: Problem, rule_id: str) -> list[str]:
        a, b, c = p.params['a'], p.params['b'], p.params['c']
        q = self.rule_quantities(rule_id, p)
        if rule_id == 'quad_formula_2' and q:
            D = b * b - 4 * a * c
            return [f'D = {b}^2 - 4({a})({c}) = {D}', f'x = ({-b} ± sqrt({D}))/2', self._roots_text(q['ans'][0])]
        if rule_id == 'quad_disc_sign' and q:
            D2 = q['D'][0]
            out = [f'D = {b}^2 + 4({a})({c}) = {D2}']
            if q.get('ans'):
                out.append(self._roots_text(q['ans'][0]))
            return out
        if q.get('ans'):
            return [f'{self._factored(p)} = 0', self._roots_text(q['ans'][0])]
        return self.correct_lines(p)

    def representation(self, p: Problem, rule_id: Optional[str]) -> dict:
        ex = self.make(1, -7, 12) if p.params != {'a': 1, 'b': -7, 'c': 12} else self.make(1, -5, 6)
        a, b, c = ex.params['a'], ex.params['b'], ex.params['c']
        roots = sorted(self._roots(ex), key=float)
        xs = list(roots)
        if rule_id == 'quad_root_sign':
            xs += [-r for r in roots]
        elif rule_id == 'quad_formula_2':
            xs += sorted(self._roots(ex, den=sp.Integer(2)), key=float)
        elif rule_id == 'quad_disc_sign':
            xs += sorted(self._roots(ex, disc=sp.Integer(b * b + 4 * a * c)), key=float)
        else:
            xs += [0, -roots[0]]
        seen, rows = set(), []
        poly = _poly_text(a, b, c)
        for v in xs:
            if v in seen:
                continue
            seen.add(v)
            val = sp.nsimplify(a * v * v + b * v + c)
            rows.append([nice(v), nice(val), 'yes' if val == 0 else 'no'])
        return {'symbolic': {'from': f'{poly} = 0', 'to': f'{self._factored(ex)} = 0'},
                'table': {'columns': ['x', f'value of {poly}', 'is it 0?'], 'rows': rows},
                'blocks': None, 'example': ex.text}

    def teachback(self, kind: str, rule_id: Optional[str]) -> tuple[str, str]:
        if rule_id == 'quad_lost_root':
            return ('x^2 = 5x has two roots, x = 0 and x = 5', '0 5')
        if rule_id == 'quad_formula_2':
            return ('for 2x^2 - 7x + 3 = 0 the whole of (7 ± 5) is divided by 2a = 4', '7 5 4')
        if rule_id == 'quad_disc_sign':
            return ('for x^2 - 5x + 6 = 0, D = 25 - 24 = 1', '25 24 1')
        return ('(x - 3)(x - 4) = 0 gives x = 3 or x = 4, not -3 and -4', '3 4')


DOMAIN = Quadratic()
