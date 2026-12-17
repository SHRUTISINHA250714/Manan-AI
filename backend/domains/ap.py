"""Arithmetic progressions (NCERT Class 10, chapter 5): n-th term and sum of the first n terms."""
from __future__ import annotations

import re
from typing import Optional

import sympy as sp

from domains.base import Domain, Problem, Reading, Rule, fmt_value, label_key, read_labelled

ORD = {1: 'st', 2: 'nd', 3: 'rd'}


def ordinal(n: int) -> str:
    return f'{n}{"th" if 10 <= n % 100 <= 20 else ORD.get(n % 10, "th")}'


def seq_text(a: int, d: int) -> str:
    return ', '.join(str(a + i * d) for i in range(3)) + ', ...'


class AP(Domain):
    name = 'ap'
    title = 'Arithmetic progressions'
    rules = {
        'ap_n_not_n_minus_1': Rule('ap_n_not_n_minus_1', 'Uses a + n·d instead of a + (n − 1)·d', 'sequences',
                                   ('ap_nth', 'ap_sum'),
                                   {'claim': 'a+1*b=a', 'values': {'a': 3, 'b': 4},
                                    'display': 'If the n-th term is a + nd, the 1st term is a + 1·d. Check: compare a + 1·d with the 1st term a'}),
        'ap_d_reversed': Rule('ap_d_reversed', 'Common difference taken the wrong way round (a₁ − a₂)', 'signs',
                              ('ap_nth', 'ap_sum'),
                              {'claim': 'a+(a-c)=c', 'values': {'a': 3, 'c': 7},
                               'display': 'If d = a₁ − a₂, then a₁ + d gives a₂. Check: put d = a − c into a + d and compare with c'}),
        'ap_sum_no_half': Rule('ap_sum_no_half', 'Sum formula without the n/2 halving (n[2a + (n − 1)d])', 'pairing',
                               ('ap_sum',),
                               {'claim': 'b(2a+(b-1)c)=a+(a+c)', 'values': {'a': 3, 'b': 2, 'c': 4},
                                'display': 'S = n[2a + (n − 1)d]. Check with n = b = 2 terms: the first two terms add to a + (a + c)'}),
    }
    drills = {
        'sequences': [('What is the 4th number in 5, 8, 11, ...?', '14'),
                      ('In 5, 8, 11, ..., how many jumps of 3 take you from the 1st term to the 4th term?', '3')],
        'signs': [('What is 7 - 10?', '-3'), ('In 10, 7, 4, ..., what is the common difference?', '-3')],
        'pairing': [('What is 1 + 2 + 3 + 4 + 5 + 6?', '21'), ('In 1, 2, 3, 4, 5, 6, what is 1 + 6?', '7')],
    }
    root_causes = {
        'sequences': ('counting the jumps between terms is not yet secure (n terms have n − 1 gaps)',
                      'build the AP on a number line with a teacher and count the jumps, not the terms'),
        'signs': ('subtracting integers is not yet secure, so the common difference changes sign',
                  'number-line walks for differences, always "next term minus this term"'),
        'pairing': ('pairing first and last terms is not yet secure',
                    'Gauss pairing with cards: 1 + 6, 2 + 5, 3 + 4, then count the pairs'),
    }

    # --------------------------------------------------------------- recognise
    def recognise(self, question: str) -> Optional[Problem]:
        q = question.replace('−', '-').replace('…', '...')
        low = q.lower()
        if not re.search(r'\bA\.?\s*P\.?\b|arithmetic|progression|\bterm', q, re.I):
            return None
        a = d = None
        m = re.search(r'(-?\d+)\s*,\s*(-?\d+)\s*,\s*(-?\d+)', q)
        if m:
            x0, x1, x2 = map(int, m.groups())
            if x1 - x0 != x2 - x1:
                return None
            a, d = x0, x1 - x0
        else:
            ma = re.search(r'\ba\s*=\s*(-?\d+)', q)
            md = re.search(r'\bd\s*=\s*(-?\d+)', q)
            if ma and md:
                a, d = int(ma.group(1)), int(md.group(1))
        if a is None:
            return None
        ms = re.search(r'sum of (?:the )?first (\d+) terms', low)
        if ms:
            n = int(ms.group(1))
            kind = 'ap_sum'
        else:
            mn = re.search(r'(\d+)\s*(?:st|nd|rd|th)\s+term', low) or re.search(r'\ba_?\{?(\d+)\}?\b', low)
            if not mn:
                return None
            n = int(mn.group(1))
            kind = 'ap_nth'
        if not (1 <= n <= 200):
            return None
        return self.make(kind, a, d, n)

    def make(self, kind: str, a: int, d: int, n: int) -> Problem:
        if kind == 'ap_nth':
            text = f'Find the {ordinal(n)} term of the AP {seq_text(a, d)}'
        else:
            text = f'Find the sum of the first {n} terms of the AP {seq_text(a, d)}'
        return Problem(self.name, kind, {'a': a, 'd': d, 'n': n}, text)

    # --------------------------------------------------------------- truth
    @staticmethod
    def _nth(a, d, n):
        return sp.Integer(a + (n - 1) * d)

    @staticmethod
    def _sum(a, d, n):
        return sp.Rational(n, 2) * (2 * a + (n - 1) * d)

    def quantities(self, p: Problem) -> dict:
        a, d, n = p.params['a'], p.params['d'], p.params['n']
        q = {'d': sp.Integer(d), 'a': sp.Integer(a), 'n': sp.Integer(n)}
        if p.kind == 'ap_nth':
            q['ans'] = self._nth(a, d, n)
        else:
            q['l'] = self._nth(a, d, n)
            q['ans'] = self._sum(a, d, n)
        return q

    def label_to_q(self, label, p):
        k = label_key(label)
        if not k:
            return None
        if k == 'd':
            return 'd'
        if k == 'a' or k == 'a1':
            return 'a'
        if k == 'n':
            return 'n'
        n = str(p.params['n'])
        if p.kind == 'ap_sum':
            if k.startswith('s') or 'sum' in k:
                return 'ans'
            if k in ('l', 'an', f'a{n}', f't{n}', 'tn', 'lastterm'):
                return 'l'
            return None
        if k in ('an', f'a{n}', f't{n}', 'tn', 'nthterm', f'{n}thterm') or k.startswith('a') or k.startswith('t'):
            return 'ans'
        return None

    def read_line(self, text: str, p: Problem) -> Reading:
        return read_labelled(text)

    # --------------------------------------------------------------- rules
    def rule_quantities(self, rule_id: str, p: Problem) -> dict:
        a, d, n = p.params['a'], p.params['d'], p.params['n']
        out: dict = {}
        if rule_id == 'ap_n_not_n_minus_1':
            out['ans'] = [sp.Integer(a + n * d) if p.kind == 'ap_nth' else sp.Rational(n, 2) * (2 * a + n * d)]
            if p.kind == 'ap_sum':
                out['l'] = [sp.Integer(a + n * d)]
        elif rule_id == 'ap_d_reversed':
            if d == 0:
                return {}
            out['d'] = [sp.Integer(-d)]
            out['ans'] = [self._nth(a, -d, n) if p.kind == 'ap_nth' else self._sum(a, -d, n)]
            if p.kind == 'ap_sum':
                out['l'] = [self._nth(a, -d, n)]
        elif rule_id == 'ap_sum_no_half':
            if p.kind != 'ap_sum':
                return {}
            out['ans'] = [sp.Integer(n * (2 * a + (n - 1) * d))]
        truth = self.quantities(p)
        if out.get('ans') and out['ans'][0] == truth['ans']:
            return {}
        return out

    # --------------------------------------------------------------- items
    NTH = [(3, 4, 10), (2, 5, 12), (7, 3, 15), (5, 6, 8), (4, 7, 11), (10, 5, 9), (6, 2, 20), (1, 9, 7),
           (8, 4, 14), (9, 3, 16), (2, 7, 13), (5, 5, 18)]
    SUM = [(2, 3, 10), (1, 4, 8), (5, 2, 12), (3, 5, 6), (4, 3, 10), (6, 4, 8), (2, 5, 9), (7, 2, 11),
           (3, 4, 12), (1, 6, 10), (5, 3, 14), (2, 2, 20)]

    def instance(self, kind: str, idx: int) -> Problem:
        a, d, n = (self.NTH if kind == 'ap_nth' else self.SUM)[idx % 12]
        return self.make(kind, a, d, n)

    def worked(self, p: Problem) -> list[str]:
        a, d, n = p.params['a'], p.params['d'], p.params['n']
        if p.kind == 'ap_nth':
            return [f'a = {a}, d = {a + d} - {a} = {d}', f'a{n} = a + ({n} - 1)d',
                    f'a{n} = {a} + {n - 1} × {d}', f'a{n} = {a + (n - 1) * d}']
        s = self._sum(a, d, n)
        return [f'a = {a}, d = {d}, n = {n}', f'S{n} = n/2 [2a + (n - 1)d]',
                f'S{n} = {n}/2 × [2 × {a} + {n - 1} × {d}]', f'S{n} = {n}/2 × {2 * a + (n - 1) * d}',
                f'S{n} = {fmt_value(s)}']

    def reasons(self, p: Problem) -> list[str]:
        if p.kind == 'ap_nth':
            return ['Read the first term a, and the common difference d = (second term) - (first term).',
                    'n-th term: start at a and add d once for each JUMP. The n-th term is n - 1 jumps after the first.',
                    'Substitute a, n - 1 and d.', 'Multiply first, then add.']
        return ['Read the first term a, the common difference d and the number of terms n.',
                'Sum formula: n/2 pairs of (first + last), written as n/2 [2a + (n - 1)d].',
                'Substitute a, n and d.', 'Work out the bracket first.', 'Multiply by n/2.']

    def correct_lines(self, p: Problem) -> list[str]:
        a, d, n = p.params['a'], p.params['d'], p.params['n']
        if p.kind == 'ap_nth':
            return [f'a{n} = {a} + ({n} - 1) × {d}', f'a{n} = {a} + {(n - 1) * d}', f'a{n} = {a + (n - 1) * d}']
        return [f'S{n} = {n}/2 × (2 × {a} + {n - 1} × {d})', f'S{n} = {n}/2 × {2 * a + (n - 1) * d}',
                f'S{n} = {fmt_value(self._sum(a, d, n))}']

    def buggy_lines(self, p: Problem, rule_id: str) -> list[str]:
        a, d, n = p.params['a'], p.params['d'], p.params['n']
        if rule_id == 'ap_n_not_n_minus_1':
            if p.kind == 'ap_nth':
                return [f'a{n} = {a} + {n} × {d}', f'a{n} = {a + n * d}']
            return [f'S{n} = {n}/2 × (2 × {a} + {n} × {d})', f'S{n} = {fmt_value(sp.Rational(n, 2) * (2 * a + n * d))}']
        if rule_id == 'ap_d_reversed':
            if p.kind == 'ap_nth':
                return [f'd = {a} - {a + d} = {-d}', f'a{n} = {a} + ({n} - 1)({-d})', f'a{n} = {a - (n - 1) * d}']
            return [f'd = {-d}', f'S{n} = {fmt_value(self._sum(a, -d, n))}']
        if rule_id == 'ap_sum_no_half':
            return [f'S{n} = {n} × (2 × {a} + {n - 1} × {d})', f'S{n} = {n * (2 * a + (n - 1) * d)}']
        return self.correct_lines(p)

    def representation(self, p: Problem, rule_id: Optional[str]) -> dict:
        ex = self.make('ap_nth', 3, 4, 5)
        a, d = 3, 4
        cols = ['n', 'term (count the terms)', 'a + (n − 1)d']
        if rule_id == 'ap_n_not_n_minus_1':
            cols.append('a + nd (your rule)')
        elif rule_id == 'ap_d_reversed':
            cols.append('d = a₁ − a₂ (your rule)')
        elif rule_id == 'ap_sum_no_half':
            cols = ['n', 'add the terms', 'n/2 [2a + (n − 1)d]', 'n[2a + (n − 1)d] (your rule)']
        rows = []
        for n in range(1, 5):
            if rule_id == 'ap_sum_no_half':
                rows.append([str(n), str(sum(a + i * d for i in range(n))), fmt_value(self._sum(a, d, n)),
                             str(n * (2 * a + (n - 1) * d))])
                continue
            row = [str(n), str(a + (n - 1) * d), f'{a} + {n - 1}×{d} = {a + (n - 1) * d}']
            if rule_id == 'ap_n_not_n_minus_1':
                row.append(f'{a} + {n}×{d} = {a + n * d}')
            elif rule_id == 'ap_d_reversed':
                row.append(str(a - (n - 1) * d))
            rows.append(row)
        return {'symbolic': {'from': 'a_n = a + (n - 1)d', 'to': f'a_5 = 3 + 4 × 4 = {self._nth(a, d, 5)}'},
                'table': {'columns': cols, 'rows': rows}, 'blocks': None, 'example': ex.text}

    def teachback(self, kind: str, rule_id: Optional[str]) -> tuple[str, str]:
        if rule_id == 'ap_sum_no_half' or kind == 'ap_sum':
            return ('the sum of the first 4 terms of 3, 7, 11, ... is 4/2 × (2 × 3 + 3 × 4) = 36', '4 2 3')
        if rule_id == 'ap_d_reversed':
            return ('the common difference of 3, 7, 11, ... is 7 - 3 = 4, not 3 - 7', '7 3 4')
        return ('the 5th term of 3, 7, 11, ... is 3 + 4 × 4, using 4 jumps and not 5', '3 4 5')


DOMAIN = AP()
