"""Coordinate geometry (NCERT Class 10, chapter 7): distance, midpoint and section formula."""
from __future__ import annotations

import re
from typing import Optional

import sympy as sp

from domains.base import Domain, Problem, Reading, Rule, fmt_num, label_key, nice, read_labelled

PT = r'\(\s*(-?\d+)\s*,\s*(-?\d+)\s*\)'


def _pt(x, y) -> str:
    return f'({x}, {y})'


class Coord(Domain):
    name = 'coord'
    title = 'Coordinate geometry'
    rules = {
        'dist_no_sqrt': Rule('dist_no_sqrt', 'Square root left out (the answer is d², not d)', 'squares',
                             ('distance',),
                             {'claim': 'sqrt(a^2+b^2)=a^2+b^2', 'values': {'a': 3, 'b': 4},
                              'display': 'sqrt(a^2 + b^2) = a^2 + b^2'}),
        'dist_add_diffs': Rule('dist_add_diffs', 'Differences added instead of squared and rooted', 'squares',
                               ('distance',),
                               {'claim': 'sqrt(a^2+b^2)=a+b', 'values': {'a': 3, 'b': 4},
                                'display': 'sqrt(a^2 + b^2) = a + b'}),
        'dist_add_coords': Rule('dist_add_coords', 'Coordinates added instead of subtracted (x₂ + x₁)', 'signs',
                                ('distance',),
                                {'claim': '(a+b)^2=(a-b)^2', 'values': {'a': 5, 'b': 2},
                                 'display': '(a + b)^2 = (a - b)^2'}),
        'mid_subtract': Rule('mid_subtract', 'Midpoint found with a difference ((x₂ − x₁)/2)', 'average',
                             ('midpoint',),
                             {'claim': '(a+b)/2=(b-a)/2', 'values': {'a': 2, 'b': 6},
                              'display': '(a + b)/2 = (b - a)/2'}),
        'mid_no_half': Rule('mid_no_half', 'Midpoint without halving (x₁ + x₂, y₁ + y₂)', 'average',
                            ('midpoint',),
                            {'claim': '(a+b)/2=a+b', 'values': {'a': 2, 'b': 6},
                             'display': '(a + b)/2 = a + b'}),
        'section_swap': Rule('section_swap', 'Ratio paired with the wrong point (m·x₁ + n·x₂)', 'ratio',
                             ('section',)),
        'section_midpoint': Rule('section_midpoint', 'Ratio ignored (midpoint used instead)', 'ratio',
                                 ('section',)),
    }
    drills = {
        'squares': [('What is (-3)^2?', '9'), ('What is sqrt(25)?', '5')],
        'signs': [('What is 2 - (-4)?', '6'), ('What is -1 - 5?', '-6')],
        'average': [('What number is exactly halfway between 2 and 8?', '5'),
                    ('What number is exactly halfway between -4 and 6?', '1')],
        'ratio': [('Split 10 in the ratio 2 : 3. What is the first part?', '4'),
                  ('A point is 2/5 of the way from 0 to 10. Where is it?', '4')],
    }
    root_causes = {
        'squares': ('squaring negatives and square roots are not yet secure',
                    'draw the right triangle on squared paper and count the two legs before using Pythagoras'),
        'signs': ('subtracting negative coordinates is not yet secure',
                  'number-line walks for differences such as 2 - (-4)'),
        'average': ('the midpoint as an average ("halfway between") is not yet secure',
                    'find halfway points on a number line first, then on a grid'),
        'ratio': ('splitting a length in a ratio is not yet secure',
                  'split strips of paper in the ratio 2 : 3 with a teacher, then on a number line'),
    }

    # --------------------------------------------------------------- recognise
    def recognise(self, question: str) -> Optional[Problem]:
        q = question.replace('−', '-').replace('–', '-')
        pts = re.findall(PT, q)
        if len(pts) < 2:
            return None
        (x1, y1), (x2, y2) = [tuple(map(int, p)) for p in pts[:2]]
        low = q.lower()
        if 'ratio' in low or 'divides' in low:
            m = re.search(r'(\d+)\s*:\s*(\d+)', q)
            if not m:
                return None
            return self.make('section', x1, y1, x2, y2, int(m.group(1)), int(m.group(2)))
        if 'mid' in low:
            return self.make('midpoint', x1, y1, x2, y2)
        if 'distance' in low or 'length' in low or 'how far' in low:
            return self.make('distance', x1, y1, x2, y2)
        return None

    def make(self, kind, x1, y1, x2, y2, m=1, n=1) -> Problem:
        A, B = _pt(x1, y1), _pt(x2, y2)
        params = {'x1': x1, 'y1': y1, 'x2': x2, 'y2': y2}
        if kind == 'distance':
            text = f'Find the distance between the points {A} and {B}'
        elif kind == 'midpoint':
            text = f'Find the midpoint of the line segment joining {A} and {B}'
        else:
            params.update({'m': m, 'n': n})
            text = f'Find the point that divides the line segment joining {A} and {B} in the ratio {m} : {n}'
        return Problem(self.name, kind, params, text)

    # --------------------------------------------------------------- truth
    @staticmethod
    def _xy(p):
        P = p.params
        return P['x1'], P['y1'], P['x2'], P['y2']

    def quantities(self, p: Problem) -> dict:
        x1, y1, x2, y2 = self._xy(p)
        if p.kind == 'distance':
            d2 = sp.Integer((x2 - x1) ** 2 + (y2 - y1) ** 2)
            return {'ans': sp.sqrt(d2), 'd2': d2, 'dx': sp.Integer(abs(x2 - x1)), 'dy': sp.Integer(abs(y2 - y1)),
                    'dx2': sp.Integer((x2 - x1) ** 2), 'dy2': sp.Integer((y2 - y1) ** 2)}
        if p.kind == 'midpoint':
            mx, my = sp.Rational(x1 + x2, 2), sp.Rational(y1 + y2, 2)
        else:
            m, n = p.params['m'], p.params['n']
            mx, my = sp.Rational(m * x2 + n * x1, m + n), sp.Rational(m * y2 + n * y1, m + n)
        return {'ans': (mx, my), 'x': mx, 'y': my}

    def label_to_q(self, label, p):
        k = label_key(label)
        if not k:
            return None
        if p.kind == 'distance':
            if k.endswith('^2') or k.endswith('²'):
                return 'd2'
            if re.fullmatch(r'[a-z]{1,2}|distance', k):
                return 'ans'
            return None
        if k == 'x' or k.startswith('x='):
            return 'x'
        if k == 'y':
            return 'y'
        if re.fullmatch(r'[a-z]{1,2}|midpoint|point', k):
            return 'ans'
        return None

    # --------------------------------------------------------------- rules
    def rule_quantities(self, rule_id: str, p: Problem) -> dict:
        x1, y1, x2, y2 = self._xy(p)
        truth = self.quantities(p)
        out: dict = {}
        if rule_id == 'dist_no_sqrt':
            out['ans'] = [truth['d2']]
        elif rule_id == 'dist_add_diffs':
            out['ans'] = [sp.Integer(abs(x2 - x1) + abs(y2 - y1)), sp.Integer((x2 - x1) + (y2 - y1))]
        elif rule_id == 'dist_add_coords':
            d2 = sp.Integer((x2 + x1) ** 2 + (y2 + y1) ** 2)
            out['d2'] = [d2]
            out['ans'] = [sp.sqrt(d2)]
        elif rule_id == 'mid_subtract':
            out['ans'] = [(sp.Rational(x2 - x1, 2), sp.Rational(y2 - y1, 2))]
        elif rule_id == 'mid_no_half':
            out['ans'] = [(sp.Integer(x1 + x2), sp.Integer(y1 + y2))]
        elif rule_id == 'section_swap':
            m, n = p.params['m'], p.params['n']
            out['ans'] = [(sp.Rational(m * x1 + n * x2, m + n), sp.Rational(m * y1 + n * y2, m + n))]
        elif rule_id == 'section_midpoint':
            out['ans'] = [(sp.Rational(x1 + x2, 2), sp.Rational(y1 + y2, 2))]
        if rule_id in self.rules and p.kind not in self.rules[rule_id].kinds:
            return {}
        if out.get('ans'):
            out['ans'] = [v for v in out['ans'] if not _same(v, truth['ans'])]
            if not out['ans']:
                return {}
            if isinstance(out['ans'][0], tuple):
                out['x'] = [out['ans'][0][0]]
                out['y'] = [out['ans'][0][1]]
        return out

    # --------------------------------------------------------------- items
    DIST = [(2, 3, 5, 7), (1, 1, 7, 9), (-1, 2, 2, 6), (0, 0, 5, 12), (3, -2, 9, 6), (-4, 1, 4, 7),
            (2, -1, 7, 11), (1, 4, 9, 10), (-2, -3, 1, 1), (6, 2, 14, 17), (0, 5, 8, -1), (3, 3, 15, 8)]
    MID = [(2, 3, 4, 7), (-2, 5, 6, 1), (1, -3, 7, 5), (0, 4, 8, 10), (3, 6, -5, 2), (4, -2, 10, 8),
           (-6, 1, 2, 9), (5, 5, 9, -3), (1, 2, 11, 6), (-4, -4, 6, 2), (2, 9, 8, 1), (7, 0, -1, 4)]
    SEC = [(-1, 7, 4, -3, 2, 3), (1, 2, 6, 7, 2, 3), (0, 0, 9, 6, 1, 2), (2, 1, 8, 10, 1, 2),
           (-3, 4, 7, -6, 3, 2), (4, 8, 1, -1, 2, 1), (0, 6, 10, 1, 3, 2), (5, 2, -5, 12, 1, 4),
           (2, -2, 8, 4, 1, 1), (1, 1, 13, 7, 1, 3), (-2, 0, 6, 8, 3, 1), (3, 9, 9, 3, 2, 1)]

    def instance(self, kind: str, idx: int) -> Problem:
        if kind == 'distance':
            return self.make('distance', *self.DIST[idx % 12])
        if kind == 'midpoint':
            return self.make('midpoint', *self.MID[idx % 12])
        x1, y1, x2, y2, m, n = self.SEC[idx % 12]
        return self.make('section', x1, y1, x2, y2, m, n)

    def worked(self, p: Problem) -> list[str]:
        x1, y1, x2, y2 = self._xy(p)
        q = self.quantities(p)
        if p.kind == 'distance':
            return [f'd = sqrt((x2 - x1)^2 + (y2 - y1)^2)',
                    f'd = sqrt(({x2} - ({x1}))^2 + ({y2} - ({y1}))^2)',
                    f'd = sqrt({(x2 - x1) ** 2} + {(y2 - y1) ** 2}) = sqrt({q["d2"]})',
                    f'd = {fmt_num(q["ans"])}']
        mx, my = q['ans']
        if p.kind == 'midpoint':
            return ['M = ((x1 + x2)/2, (y1 + y2)/2)',
                    f'M = (({x1} + {x2})/2, ({y1} + {y2})/2)',
                    f'M = ({fmt_num(mx)}, {fmt_num(my)})']
        m, n = p.params['m'], p.params['n']
        return ['P = ((m x2 + n x1)/(m + n), (m y2 + n y1)/(m + n))',
                f'P = (({m}×{x2} + {n}×({x1}))/{m + n}, ({m}×{y2} + {n}×({y1}))/{m + n})',
                f'P = ({fmt_num(mx)}, {fmt_num(my)})']

    def reasons(self, p: Problem) -> list[str]:
        if p.kind == 'distance':
            return ['Distance formula: Pythagoras on the grid (across and up are the two short sides).',
                    'Substitute: across = x2 - x1, up = y2 - y1.',
                    'Square each difference (a square is never negative) and add.', 'Take the square root.']
        if p.kind == 'midpoint':
            return ['Midpoint: the AVERAGE of the x-coordinates and of the y-coordinates.',
                    'Substitute the two points.', 'Add, then halve, each coordinate.']
        return ['Section formula for the ratio m : n: m goes with the SECOND point, n with the first.',
                'Substitute the points and the ratio.', 'Work out each coordinate.']

    def correct_lines(self, p: Problem) -> list[str]:
        return self.worked(p)[1:]

    def buggy_lines(self, p: Problem, rule_id: str) -> list[str]:
        x1, y1, x2, y2 = self._xy(p)
        q = self.rule_quantities(rule_id, p)
        if not q:
            return self.correct_lines(p)
        a = q['ans'][0]
        if rule_id == 'dist_no_sqrt':
            return [f'd = ({x2} - ({x1}))^2 + ({y2} - ({y1}))^2', f'd = {fmt_num(a)}']
        if rule_id == 'dist_add_diffs':
            return [f'd = ({x2} - ({x1})) + ({y2} - ({y1}))', f'd = {fmt_num(a)}']
        if rule_id == 'dist_add_coords':
            return [f'd = sqrt(({x2} + {x1})^2 + ({y2} + {y1})^2)', f'd = {fmt_num(a)}']
        return [f'P = ({fmt_num(a[0])}, {fmt_num(a[1])})']

    def representation(self, p: Problem, rule_id: Optional[str]) -> dict:
        kind = p.kind
        ex = self.instance(kind, 3 if kind != 'section' else 2)
        if ex.params == p.params:
            ex = self.instance(kind, 4)
        x1, y1, x2, y2 = self._xy(ex)
        q = self.quantities(ex)
        wrong = self.rule_quantities(rule_id, ex).get('ans') if rule_id else None
        if kind == 'distance':
            rows = [['across (x₂ − x₁)', f'{x2} − ({x1})', str(x2 - x1)],
                    ['up (y₂ − y₁)', f'{y2} − ({y1})', str(y2 - y1)],
                    ['across² + up²', f'{(x2 - x1) ** 2} + {(y2 - y1) ** 2}', str(q['d2'])],
                    ['distance = √(across² + up²)', f'√{q["d2"]}', nice(q['ans'])]]
            if wrong:
                rows.append(['your rule', '', nice(wrong[0])])
            return {'symbolic': {'from': 'd = sqrt((x2 - x1)^2 + (y2 - y1)^2)', 'to': f'd = {nice(q["ans"])}'},
                    'table': {'columns': ['step (right triangle)', 'working', 'value'], 'rows': rows},
                    'blocks': None, 'example': ex.text}
        mx, my = q['ans']
        rows = [['A', str(x1), str(y1)], ['B', str(x2), str(y2)],
                ['correct point', nice(mx), nice(my)]]
        if wrong:
            rows.append(['your rule', nice(wrong[0][0]), nice(wrong[0][1])])
        sym = '((x1 + x2)/2, (y1 + y2)/2)' if kind == 'midpoint' else '((m x2 + n x1)/(m + n), (m y2 + n y1)/(m + n))'
        return {'symbolic': {'from': sym, 'to': f'({nice(mx)}, {nice(my)})'},
                'table': {'columns': ['point', 'x', 'y'], 'rows': rows}, 'blocks': None, 'example': ex.text}

    def teachback(self, kind: str, rule_id: Optional[str]) -> tuple[str, str]:
        if kind == 'midpoint':
            return ('the midpoint of (2, 3) and (4, 7) is (3, 5), the average of each coordinate', '2 4 3')
        if kind == 'section':
            return ('the point dividing (1, 2) to (6, 7) in the ratio 2 : 3 is (3, 4), 2/5 of the way from the first point',
                    '2 3 5')
        return ('the distance from (2, 3) to (5, 7) is sqrt(3^2 + 4^2) = 5', '3 4 5')

    def secrets(self, p: Problem) -> list[str]:
        a = self.answer(p)
        if isinstance(a, tuple):
            return [f'({fmt_num(a[0])},{fmt_num(a[1])})']
        return [f'={fmt_num(a)}', f'is{fmt_num(a)}']


def _same(a, b) -> bool:
    from domains.base import same_value
    return same_value(a, b)


DOMAIN = Coord()
