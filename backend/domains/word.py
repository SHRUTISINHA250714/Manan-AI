"""Word problems: checking the SETUP, not just the arithmetic.

In a word problem most mistakes happen before any algebra: the sentence is turned into the wrong
equation (perimeter written for area, the years added to the father only, consecutive odd numbers
written as x and x + 1). The algebra after that can be perfect. So this domain checks each line
against the SITUATION:
  * an equation line is right when the true values of the unknowns make it true. 'x(x + 3) = 40' is
    right when x is the breadth (5) or the length (8) of the real rectangle; '2(x + x + 3) = 40' is not;
  * a wrong equation is matched to a wrong rule when the rule's own (wrong) solution satisfies it:
    the perimeter rule gives breadth 8.5, and 2(8.5 + 11.5) = 40;
  * an answer line is checked number by number against the roles (length, breadth, son, father, ...);
  * the diagnosis names the SENTENCE the equation came from, or checks the student's own answer
    against each sentence. It never shows the right equation or the right numbers.
Recognition is deterministic: three families (rectangle area, consecutive integers, ages), each by a
regular expression over the question. Anything else is not claimed by this domain.
Student text is only parsed by verify.parse (no eval, no sympify); every SymPy expression here is built
by this code from integers.
"""
from __future__ import annotations

import re
from itertools import permutations
from typing import Optional

import sympy as sp

from domains.base import Domain, Problem, Rule, fmt_num, same_value
from verify.parse import parse_side, to_sympy

R = sp.Rational
LETTERS = frozenset('abcdefghijklmnopqrstuvwxyz')
NUM = r'-?\d+(?:\.\d+)?(?:/\d+)?'
TIMES = {'twice': 2, 'double': 2, 'thrice': 3, 'two': 2, 'three': 3, 'four': 4, 'five': 5, 'six': 6, 'seven': 7}


def dec(v) -> str:
    """8.5 rather than 17/2 when the decimal ends; otherwise the exact form."""
    v = sp.nsimplify(v)
    if v.is_Rational and not v.is_Integer:
        q = int(v.q)
        while q % 2 == 0:
            q //= 2
        while q % 5 == 0:
            q //= 5
        if q == 1:
            return ('%f' % float(v)).rstrip('0').rstrip('.')
    return fmt_num(v)


def _num(t: str):
    t = t.strip()
    if '/' in t:
        a, b = t.split('/')
        return R(int(float(a)), int(b)) if float(a).is_integer() and int(b) else None
    return sp.nsimplify(t) if '.' in t else sp.Integer(int(t))


def _times(word: str) -> Optional[int]:
    w = word.strip().lower()
    if w.isdigit():
        return int(w)
    return TIMES.get(w)


def _eval_numeric(part: str):
    try:
        return to_sympy(parse_side(part, allowed_vars=frozenset()))
    except Exception:
        return None


class Word(Domain):
    name = 'word'
    title = 'Word problems (setting up the equation)'
    rules = {
        'rect_perimeter_for_area': Rule('rect_perimeter_for_area',
                                        'Writes the perimeter 2(L + B) where the question gives the area L × B',
                                        'area', ('rect',), error_type='method'),
        'age_shift_one_side': Rule('age_shift_one_side',
                                   'Adds (or takes away) the years for only one of the two people', 'time',
                                   ('ages',), error_type='method'),
        'age_times_reversed': Rule('age_times_reversed', 'Puts "n times" on the wrong person', 'time', ('ages',),
                                   error_type='method'),
        'consec_step_one': Rule('consec_step_one',
                                'Writes consecutive odd (or even) numbers as x and x + 1', 'consecutive',
                                ('consec',), error_type='method'),
        'word_negative_answer': Rule('word_negative_answer',
                                     'Keeps the negative root, though a length or a "positive" number cannot be negative',
                                     'sign', ('rect', 'consec'), error_type='method'),
    }
    drills = {
        'area': [('A rectangle is 6 m long and 4 m wide. What is its area in m²?', '24'),
                 ('The same rectangle: what is its perimeter in m?', '20')],
        'time': [('A son is 10 now. How old will he be in 5 years?', '15'),
                 ('His father is 30 now. How old will the father be in 5 years?', '35')],
        'consecutive': [('What is the next odd number after 7?', '9'),
                        ('What is the next even number after 12?', '14')],
        'sign': [('x^2 = 49 has two roots, 7 and -7. Which one can be the side of a square, in m?', '7'),
                 ('Two consecutive POSITIVE integers multiply to 30. The roots are 5 and -6. Which root starts the pair?',
                  '5')],
    }
    root_causes = {
        'area': ('the student translates "area" into the first rectangle formula that comes to mind, without '
                 'checking which quantity the sentence gives (a reading-the-situation gap, not algebra)',
                 'draw the rectangle, label length and breadth, and write next to it "area = L × B, '
                 'perimeter = 2(L + B)" before forming the equation'),
        'time': ('the student does not yet picture that time passes for BOTH people, so the years are added '
                 'to one age only (or "n times" is attached to the wrong person)',
                 'an age table with a teacher: rows for each person, columns "now" and "after t years", '
                 'filled in before any equation is written'),
        'consecutive': ('the student reads "consecutive" as "the next whole number" even for odd or even '
                        'numbers', 'list five consecutive odd numbers and write the gap between them'),
        'sign': ('the student solves the quadratic correctly but does not check the roots against the '
                 'situation (a length, an age or a "positive" number)',
                 'end every word problem with one line: "check: does the answer make sense?"'),
    }

    # --------------------------------------------------------------- recognise
    def recognise(self, question: str) -> Optional[Problem]:
        q = ' '.join((question or '').lower().split())
        q = q.replace('²', '^2').replace('−', '-')
        m = re.search(r'length .*?is (\d+)\s*(?:m|cm|metres?|meters?|units?)? more than (?:its |the )?(?:breadth|width)', q)
        a = re.search(r'area (?:of [a-z ]+ )?is (\d+)', q)
        if m and a and 'rectangle' in q:
            k, A = int(m.group(1)), int(a.group(1))
            b = (-k + sp.sqrt(k * k + 4 * A)) / 2
            if b.is_integer and b > 0 and A <= 5000:
                return self.make_rect(k, A)
        m = re.search(r'product of two consecutive (positive )?(odd |even )?(?:natural numbers|integers|numbers|whole numbers)'
                      r'.*?is (\d+)', q)
        if m:
            k = 2 if m.group(2) else 1
            P = int(m.group(3))
            n = (-k + sp.sqrt(k * k + 4 * P)) / 2
            if n.is_integer and n > 0 and P <= 10000:
                par = (m.group(2) or '').strip()
                if par and (int(n) % 2 == 1) != (par == 'odd'):
                    return None
                return self.make_consec(k, P, par)
        m = re.search(r'(father|mother) is (\w+) times? as old as (?:his |her |the )?(son|daughter)'
                      r'|(father|mother) is (twice|thrice) as old as (?:his |her |the )?(son|daughter)', q)
        if m:
            older = m.group(1) or m.group(4)
            younger = m.group(3) or m.group(6)
            mult = _times(m.group(2) or m.group(5))
            w = re.search(r'(?:after|in) (\d+) years?.*?(?:will be|would be) (\w+)(?: times)? as old', q)
            g = re.search(r'(\d+) years? ago.*?was (\w+)(?: times)? as old', q)
            if mult and (w or g):
                when = 'after' if w else 'ago'
                hit = w or g
                t, n = int(hit.group(1)), _times(hit.group(2))
                if n and n != mult:
                    return self.make_ages(mult, t, n, when, older, younger)
        return None

    def make_rect(self, k: int, A: int) -> Problem:
        text = (f'The length of a rectangle is {k} m more than its breadth. Its area is {A} m². '
                f'Find its length and breadth.')
        return Problem(self.name, 'rect', {'k': k, 'A': A}, text)

    def make_consec(self, k: int, P: int, par: str = '') -> Problem:
        kind = f'{par} ' if par else ''
        text = f'The product of two consecutive positive {kind}integers is {P}. Find the integers.'
        return Problem(self.name, 'consec', {'k': k, 'P': P, 'par': par}, text)

    def make_ages(self, m: int, t: int, n: int, when: str, older='father', younger='son') -> Problem:
        pron = 'his' if older == 'father' else 'her'
        tw = {2: 'twice', 3: 'three times', 4: 'four times', 5: 'five times'}
        first = f'A {older} is {tw.get(m, f"{m} times")} as old as {pron} {younger}.'
        second = (f'After {t} years, the {older} will be {tw.get(n, f"{n} times")} as old as the {younger}.'
                  if when == 'after' else
                  f'{t} years ago, the {older} was {tw.get(n, f"{n} times")} as old as the {younger}.')
        text = f'{first} {second} Find their present ages.'
        return Problem(self.name, 'ages', {'m': m, 't': t, 'n': n, 'when': when, 'older': older, 'younger': younger},
                       text)

    # --------------------------------------------------------------- truth
    @staticmethod
    def _ages(m, t, n, when, variant='true'):
        s, f = sp.symbols('s f')
        sg = 1 if when == 'after' else -1
        first = sp.Eq(f, m * s)
        second = {'true': sp.Eq(f + sg * t, n * (s + sg * t)),
                  'older_only': sp.Eq(f + sg * t, n * s),
                  'younger_only': sp.Eq(f, n * (s + sg * t)),
                  'reversed': sp.Eq(n * (f + sg * t), s + sg * t)}[variant]
        sol = sp.solve([first, second], [s, f], dict=True)
        return {'s': sol[0][s], 'f': sol[0][f]} if sol else None

    def roles(self, p: Problem) -> dict:
        """The true value of each unknown in the situation."""
        if p.kind == 'rect':
            k, A = p.params['k'], p.params['A']
            b = (-k + sp.sqrt(k * k + 4 * A)) / 2
            return {'b': sp.Integer(b), 'l': sp.Integer(b + k)}
        if p.kind == 'consec':
            k, P = p.params['k'], p.params['P']
            n = (-k + sp.sqrt(k * k + 4 * P)) / 2
            return {'n1': sp.Integer(n), 'n2': sp.Integer(n + k)}
        a = self._ages(p.params['m'], p.params['t'], p.params['n'], p.params['when'])
        return {'s': a['s'], 'f': a['f']}

    def negative_roots(self, p: Problem) -> list:
        r = self.roles(p)
        if p.kind == 'rect':
            return [-r['l'], -r['b']]
        if p.kind == 'consec':
            return [-r['n2'], -r['n1']]
        return []

    def quantities(self, p: Problem) -> dict:
        q = dict(self.roles(p))
        q['ans'] = frozenset(q.values())
        return q

    ROLE_WORDS = {'rect': {'breadth': 'b', 'width': 'b', 'length': 'l', 'b': 'b', 'l': 'l'},
                  'consec': {'first': 'n1', 'smaller': 'n1', 'second': 'n2', 'larger': 'n2', 'bigger': 'n2'},
                  'ages': {'son': 's', 'daughter': 's', 'father': 'f', 'mother': 'f'}}
    ROLE_NAMES = {'b': 'breadth', 'l': 'length', 'n1': 'smaller integer', 'n2': 'larger integer', 's': 'younger',
                  'f': 'older'}

    def role_name(self, p: Problem, r: str) -> str:
        if p.kind == 'ages':
            return p.params['younger'] if r == 's' else p.params['older']
        return self.ROLE_NAMES[r]

    # --------------------------------------------------------------- reading lines
    @staticmethod
    def _clean(text: str) -> str:
        t = text.lower().replace('²', '^2').replace('×', '*').replace('·', '*').replace('−', '-').replace('–', '-')
        t = re.sub(r"[’']s\b", '', t)
        t = re.sub(r'\bages?\b|\bpresent\b|\bof the\b|\bthe\b|\bis\b(?=\s*=)', ' ', t)
        t = re.sub(r'(\d)\s*(?:sq\.?\s*m|m\^2|cm\^2|cm|metres?|meters?|m|years?|yrs?|units?)\b', r'\1', t)
        # a leading 'so', 'hence', 'answer:'... is filler; whole words only ('son' must stay 'son')
        t = re.sub(r'^\s*(?:∴|(?:therefore|hence|so|thus)\b|answer\s*[:=]?|ans\b\s*[:=]?)\s*', '', t)
        return ' '.join(t.split()).strip(' .')

    def _valid_numbers(self, p: Problem) -> list:
        return list(self.roles(p).values()) + self.negative_roots(p)

    def check_line(self, text: str, p: Problem):
        from domains.engine import LineCheck
        t = self._clean(text)
        if not t:
            return LineCheck('unreadable')
        words = set(re.findall(r'[a-z]{2,}', t)) - {'sqrt'}
        if words & {'let', 'be', 'assume', 'suppose'}:
            return LineCheck('formula')
        roles = self.roles(p)
        # 'The integers are 7 and 8', 'Son is 5 and father is 15': an answer sentence
        if re.search(r'\b(are|is)\b', t) and '=' not in t:
            nums = [_num(x) for x in re.findall(NUM, t)]
            nums = [x for x in nums if x is not None]
            if not nums:
                return LineCheck('formula')
            labelled = self._labelled_sentence(t, p)
            if labelled:
                for r, v in labelled:
                    if not same_value(v, roles[r], True):
                        return LineCheck('wrong', v, r, [v])
                return LineCheck('ok', frozenset(v for _, v in labelled), None, [v for _, v in labelled])
            bad = next((x for x in nums if not any(same_value(x, v, True) for v in roles.values())), None)
            if bad is not None:
                return LineCheck('wrong', frozenset(nums), None, nums)
            return LineCheck('ok', frozenset(nums), None, nums)
        results = [self._statement(st, p, roles) for st in re.split(r'\s*(?:,|;|\band\b|\bor\b)\s*', t) if st.strip()]
        answer = [c for c in results if c.q and c.status in ('ok', 'wrong')]
        if len(answer) >= 2 and any(c.status == 'wrong' for c in answer):
            vals = [c.values[-1] for c in answer]             # 'breadth = 4, length = 10': the answer as a pair
            return LineCheck('wrong', frozenset(vals), None, vals)
        for c in results:
            if c.status == 'wrong':
                return c
        oks = [c for c in results if c.status == 'ok']
        if not oks:
            return results[0] if results else LineCheck('unreadable')
        vals = [v for c in oks for v in c.values]
        if vals:
            return LineCheck('ok', frozenset(vals), None, vals)
        return LineCheck('ok', None, None, [], context=oks[-1].context)

    def _labelled_sentence(self, t: str, p: Problem) -> list:
        out = []
        for word, r in self.ROLE_WORDS[p.kind].items():
            if len(word) < 3:
                continue
            m = re.search(rf'\b{word}\b\D*?({NUM})', t)
            if m:
                out.append((r, _num(m.group(1))))
        return out

    def _statement(self, st: str, p: Problem, roles: dict):
        from domains.engine import LineCheck
        st = st.strip()
        parts = [x.strip() for x in st.split('=')]
        if len(parts) < 2 or not all(parts):
            if len(parts) == 1 and parts[0] and not re.search(r'[a-z]', parts[0]):
                return LineCheck('unreadable')
            return LineCheck('formula')
        label = parts[0]
        rw = self.ROLE_WORDS[p.kind]
        if label in rw and len(label) > 1:                     # 'length = 8', 'son = 5 + 0 = 5'
            r = rw[label]
            if any(re.search(r'[a-z]', x) for x in parts[1:]):
                return LineCheck('formula')                    # a definition: 'length = x + 3'
            vals = []
            for x in parts[1:]:
                v = _eval_numeric(x)
                if v is None:
                    return LineCheck('unreadable')
                vals.append(v)
                if not same_value(v, roles[r], True):
                    return LineCheck('wrong', v, r, vals)
            return LineCheck('ok', vals[-1], r, vals)
        if re.search(r'[a-z]{2,}', st.replace('sqrt', '')):
            return LineCheck('formula')
        letters = sorted(set(re.findall(r'[a-z]', st.replace('sqrt', ''))))
        if not letters:                                        # '8 × 5 = 40': arithmetic only
            vals = [_eval_numeric(x) for x in parts]
            if any(v is None for v in vals):
                return LineCheck('unreadable')
            bad = next((v for v in vals[1:] if not same_value(v, vals[0], True)), None)
            return LineCheck('wrong', bad, None, vals) if bad is not None else LineCheck('ok', None, None, [])
        if len(letters) > 2:
            return LineCheck('formula')
        if len(letters) == 1 and len(parts) == 2 and parts[0] == letters[0] and not re.search(r'[a-z]', parts[1]):
            v = _eval_numeric(parts[1])                        # 'x = 5': a root
            if v is None:
                return LineCheck('unreadable')
            ok = any(same_value(v, w, True) for w in self._valid_numbers(p))
            return LineCheck('ok' if ok else 'wrong', v, None, [v])
        try:
            sides = [to_sympy(parse_side(x, allowed_vars=frozenset(letters))) for x in parts]
        except Exception:
            return LineCheck('unreadable')
        eqs = [sides[i] - sides[i + 1] for i in range(len(sides) - 1)]
        syms = [sp.Symbol(c) for c in letters]
        if self._satisfied(eqs, syms, list(roles.values())):
            return LineCheck('ok', None, None, [], context=st)
        return LineCheck('wrong', self._solutions(eqs[-1], syms), None, [], context=st)

    @staticmethod
    def _satisfied(eqs, syms, values) -> bool:
        for combo in permutations(values, len(syms)):
            sub = dict(zip(syms, combo))
            if all(sp.simplify(e.subs(sub)) == 0 for e in eqs):
                return True
        return False

    @staticmethod
    def _solutions(eq, syms):
        if len(syms) != 1:
            return frozenset()
        try:
            sols = sp.solve(eq, syms[0])
        except Exception:
            return frozenset()
        real = [s for s in sols if s.is_real]
        return real[0] if len(real) == 1 else frozenset(real)

    def show_check(self, chk) -> str:
        if chk.context:
            return f'the equation {chk.context}'
        v = chk.value
        if isinstance(v, frozenset):
            return ', '.join(dec(x) for x in sorted(v, key=float))
        return dec(v) if v is not None else 'this line'

    def is_final_form(self, text: str) -> bool:
        return True

    def read_answer(self, text: str, p: Problem):
        t = self._clean(text or '')
        if '=' in t and re.search(r'[a-z]', t.replace('sqrt', '')) and not self._labelled_sentence(t, p):
            return self._equation_answer(t, p)
        nums = [_num(x) for x in re.findall(NUM, (text or '').replace('−', '-'))]
        nums = [x for x in nums if x is not None]
        if not nums:
            return None
        return frozenset(nums) if len(nums) > 1 else nums[0]

    def _equation_answer(self, t: str, p: Problem):
        """A reply that is an equation ('x(x + 3) = 40', 'x = 5'): what the student's setup leads to.
        An equation the true values satisfy is the right setup, so it counts as the right answer;
        otherwise its positive root is read as the first unknown, the way the student set it up."""
        st = next((s for s in re.split(r'\s*(?:,|;|\band\b|\bor\b)\s*', t)
                   if '=' in s and re.search(r'[a-z]', s.replace('sqrt', ''))), '')
        letters = sorted(set(re.findall(r'[a-z]', st.replace('sqrt', ''))))
        if len(letters) != 1 or re.search(r'[a-z]{2,}', st.replace('sqrt', '')):
            return None
        parts = [x.strip() for x in st.split('=')]
        if len(parts) != 2 or not all(parts):
            return None
        try:
            sides = [to_sympy(parse_side(x, allowed_vars=frozenset(letters))) for x in parts]
        except Exception:
            return None
        eq, x = sides[0] - sides[1], sp.Symbol(letters[0])
        if self._satisfied([eq], [x], list(self.roles(p).values())):
            return self.answer(p)
        roots = self._solutions(eq, [x])
        roots = sorted(roots, key=float) if isinstance(roots, frozenset) else [roots]
        roots = [r for r in roots if r.is_real]
        if not roots:
            return None
        r = next((v for v in roots if v > 0), roots[0])
        k = p.params.get('k')
        return frozenset({r, r + k}) if p.kind in ('rect', 'consec') and k else r

    # --------------------------------------------------------------- wrong rules
    def rule_systems(self, rule_id: str, p: Problem) -> list[dict]:
        """Every way of holding the rule, as the role values it leads to (signs not filtered)."""
        out = []
        if p.kind == 'rect' and rule_id == 'rect_perimeter_for_area':
            k, A = p.params['k'], p.params['A']
            b = R(A, 4) - R(k, 2)
            out.append({'b': b, 'l': b + k})
        elif p.kind == 'rect' and rule_id == 'word_negative_answer':
            r = self.roles(p)
            out.append({'b': -r['l'], 'l': -r['b']})
        elif p.kind == 'consec' and rule_id == 'word_negative_answer':
            r = self.roles(p)
            out.append({'n1': -r['n2'], 'n2': -r['n1']})
        elif p.kind == 'consec' and rule_id == 'consec_step_one' and p.params['k'] == 2:
            P = p.params['P']
            for n in ((-1 + sp.sqrt(1 + 4 * P)) / 2, (-1 - sp.sqrt(1 + 4 * P)) / 2):
                out.append({'n1': n, 'n2': n + 1})
        elif p.kind == 'ages' and rule_id in ('age_shift_one_side', 'age_times_reversed'):
            variants = ['older_only', 'younger_only'] if rule_id == 'age_shift_one_side' else ['reversed']
            for v in variants:
                a = self._ages(p.params['m'], p.params['t'], p.params['n'], p.params['when'], v)
                if a:
                    out.append(a)
        truth = self.roles(p)
        return [s for s in out if not all(same_value(s[k], truth[k]) for k in truth)]

    def rule_quantities(self, rule_id: str, p: Problem) -> dict:
        if rule_id not in self.rules or p.kind not in self.rules[rule_id].kinds:
            return {}
        systems = self.rule_systems(rule_id, p)
        if rule_id != 'word_negative_answer':
            systems = [s for s in systems if all(v.is_real and v > 0 for v in s.values())] or systems[:1]
        if not systems:
            return {}
        s = systems[0]
        q = {k: [v] for k, v in s.items()}
        q['ans'] = [frozenset(s.values())]
        return q

    def line_rules(self, chk, p: Problem) -> list[str]:
        hits = []
        for rid, rule in self.rules.items():
            if p.kind not in rule.kinds:
                continue
            for sysv in self.rule_systems(rid, p):
                if chk.context:
                    try:
                        letters = sorted(set(re.findall(r'[a-z]', chk.context.replace('sqrt', ''))))
                        parts = chk.context.split('=')
                        sides = [to_sympy(parse_side(x, allowed_vars=frozenset(letters))) for x in parts]
                    except Exception:
                        continue
                    eqs = [sides[i] - sides[i + 1] for i in range(len(sides) - 1)]
                    if self._satisfied(eqs, [sp.Symbol(c) for c in letters], list(sysv.values())):
                        hits.append(rid)
                        break
                elif chk.value is not None:
                    v = chk.value
                    if isinstance(v, frozenset):
                        if v and all(any(same_value(x, w, True) for w in sysv.values()) for x in v):
                            hits.append(rid)
                            break
                    elif (chk.q and chk.q in sysv and same_value(v, sysv[chk.q], True)) or \
                            (not chk.q and any(same_value(v, w, True) for w in sysv.values())):
                        hits.append(rid)
                        break
        return hits

    # --------------------------------------------------------------- diagnosis: name the sentence
    def sentences(self, p: Problem) -> list[str]:
        return [s.strip() for s in re.split(r'(?<=\.)\s+', p.text) if s.strip() and not s.startswith('Find')]

    def diagnosis_lead(self, chk, p: Problem, fe: int) -> str:
        sents = self.sentences(p)
        if chk.context:
            nums = set(re.findall(r'\d+', chk.context))
            hit = [s for s in sents if nums & set(re.findall(r'\d+', s))]
            target = hit[-1] if hit else sents[-1]
            return (f'Line {fe + 1} is the equation you built from the question. Your algebra may be fine; '
                    f'the question is whether the equation says what this sentence says: "{target}"')
        vals = sorted(chk.value, key=float) if isinstance(chk.value, frozenset) else []
        if len(vals) == 2:
            return self.check_against_sentences(p, vals, fe)
        return ''

    def check_against_sentences(self, p: Problem, vals: list, fe: int) -> str:
        """Test the student's OWN two numbers against each sentence. Uses only their numbers."""
        a, b = vals
        s1, s2 = (self.sentences(p) + ['', ''])[:2]
        if p.kind == 'rect':
            k, A = p.params['k'], p.params['A']
            ok1, ok2 = same_value(b - a, k), same_value(a * b, A)
            c1 = f'{dec(b)} is {dec(b - a)} more than {dec(a)}'
            c2 = f'{dec(b)} × {dec(a)} = {dec(a * b)}'
        elif p.kind == 'consec':
            k, P = p.params['k'], p.params['P']
            ok1 = same_value(b - a, k) and (a > 0) and (not p.params['par'] or (a.is_integer and int(a) % 2 == (1 if p.params['par'] == 'odd' else 0)))
            ok2 = same_value(a * b, P)
            c1 = f'{dec(a)} and {dec(b)} are {dec(b - a)} apart' + ('' if a > 0 else ', and they are not positive')
            c2 = f'{dec(a)} × {dec(b)} = {dec(a * b)}'
        else:
            m, t, n, when = p.params['m'], p.params['t'], p.params['n'], p.params['when']
            sg = 1 if when == 'after' else -1
            ok1 = same_value(b, m * a)
            ok2 = same_value(b + sg * t, n * (a + sg * t))
            c1 = f'{dec(b)} is {dec(b / a) if a else "?"} times {dec(a)}'
            c2 = (f'{"in" if sg > 0 else ""} {t} years {"later" if sg > 0 else "earlier"} the ages are '
                  f'{dec(b + sg * t)} and {dec(a + sg * t)}').strip()
        verdict = lambda ok: 'fits' if ok else 'does NOT fit'
        lead = f'Let us test your answer in line {fe + 1} against each sentence of the question. '
        if not s2:   # both facts are in one sentence: quote it once
            return lead + f'"{s1}" {c1}: that {verdict(ok1)}. {c2}: that {verdict(ok2)}.'
        return lead + f'"{s1}" {c1}: that {verdict(ok1)}. "{s2}" {c2}: that {verdict(ok2)}.'

    # --------------------------------------------------------------- items
    RECT = [(3, 40), (2, 24), (4, 60), (5, 84), (1, 30), (6, 72), (2, 48), (3, 28), (7, 60), (4, 45), (1, 56), (5, 36)]
    CONSEC = [(1, 56, ''), (2, 63, 'odd'), (1, 42, ''), (2, 80, 'even'), (1, 132, ''), (2, 143, 'odd'),
              (1, 90, ''), (2, 120, 'even'), (1, 72, ''), (2, 99, 'odd'), (1, 110, ''), (2, 168, 'even')]
    AGES = [(3, 5, 2, 'after'), (4, 5, 3, 'after'), (3, 10, 2, 'after'), (5, 5, 3, 'after'), (4, 4, 6, 'ago'),
            (3, 5, 4, 'ago'), (3, 6, 2, 'after'), (4, 6, 3, 'after'), (2, 5, 3, 'ago'), (5, 4, 3, 'after'),
            (3, 8, 2, 'after'), (4, 2, 5, 'ago')]

    def instance(self, kind: str, idx: int) -> Problem:
        if kind == 'rect':
            return self.make_rect(*self.RECT[idx % 12])
        if kind == 'consec':
            return self.make_consec(*self.CONSEC[idx % 12])
        return self.make_ages(*self.AGES[idx % 12])

    def _lines(self, p: Problem) -> list[tuple[str, str]]:
        r = self.roles(p)
        if p.kind == 'rect':
            k, A, b, l = p.params['k'], p.params['A'], r['b'], r['l']
            return [(f'Let breadth = x, length = x + {k}',
                     f'Name the unknown. The length is {k} m more than the breadth, so it is x + {k}.'),
                    (f'x(x + {k}) = {A}', 'The AREA of a rectangle is length × breadth (not 2(L + B), the perimeter).'),
                    (f'x^2 + {k}x - {A} = 0', 'Expand and bring everything to one side.'),
                    (f'(x + {l})(x - {b}) = 0', f'Factorise: two numbers that multiply to -{A} and add to {k}.'),
                    (f'x = {b} or x = -{l}', 'Each bracket can be zero.'),
                    (f'breadth = {b}, length = {l}', 'A breadth cannot be negative, so x = '
                                                     f'{b}. Check: {l} × {b} = {A}.')]
        if p.kind == 'consec':
            k, P, a, c = p.params['k'], p.params['P'], r['n1'], r['n2']
            what = 'odd' if p.params['par'] == 'odd' else 'even' if p.params['par'] == 'even' else ''
            gap = (f'Consecutive {what} numbers differ by 2, so they are x and x + 2.' if k == 2
                   else 'Consecutive integers differ by 1, so they are x and x + 1.')
            return [(f'Let the integers be x and x + {k}', gap),
                    (f'x(x + {k}) = {P}', 'Their PRODUCT is given.'),
                    (f'x^2 + {k}x - {P} = 0', 'Expand and bring everything to one side.'),
                    (f'(x + {c})(x - {a}) = 0', f'Factorise: two numbers that multiply to -{P} and add to {k}.'),
                    (f'x = {a} or x = -{c}', 'Each bracket can be zero.'),
                    (f'The integers are {a} and {c}', 'The integers must be positive, so x = '
                                                     f'{a}. Check: {a} × {c} = {P}.')]
        m, t, n, when = p.params['m'], p.params['t'], p.params['n'], p.params['when']
        y, o = p.params['younger'], p.params['older']
        s, f = r['s'], r['f']
        sg, op = (1, '+') if when == 'after' else (-1, '-')
        lhs = f'{m}x {op} {t}'
        rhs = f'{n}(x {op} {t})'
        return [(f'Let {y} = x, {o} = {m}x', f'Name the unknown: the {y}\'s present age. The {o} is {m} times as old.'),
                (f'{lhs} = {rhs}', f'{t} years {"later" if sg > 0 else "earlier"} BOTH ages change by {t}: '
                                   f'the {o} is {m}x {op} {t} and the {y} is x {op} {t}.'),
                (f'{lhs} = {n}x {op} {n * t}', 'Expand the bracket.'),
                (f'x = {s}', 'Collect x on one side and the numbers on the other.'),
                (f'{y} = {s}, {o} = {f}', f'Check: {f} = {m} × {s}, and {f + sg * t} = {n} × {s + sg * t}.')]

    def worked(self, p: Problem) -> list[str]:
        return [a for a, _ in self._lines(p)]

    def reasons(self, p: Problem) -> list[str]:
        return [b for _, b in self._lines(p)]

    def buggy_lines(self, p: Problem, rule_id: str) -> list[str]:
        rq = self.rule_quantities(rule_id, p)
        if not rq:
            return self.correct_lines(p)
        good = self.worked(p)
        if rule_id == 'word_negative_answer':
            vals = sorted(rq['ans'][0], key=float)
            if p.kind == 'rect':
                return good[:-1] + [f'breadth = {dec(rq["b"][0])}, length = {dec(rq["l"][0])}']
            return good[:-1] + [f'The integers are {dec(vals[0])} and {dec(vals[1])}']
        if p.kind == 'rect':
            k, A = p.params['k'], p.params['A']
            b, l = rq['b'][0], rq['l'][0]
            return [good[0], f'2(x + x + {k}) = {A}', f'4x + {2 * k} = {A}', f'x = {dec(b)}',
                    f'breadth = {dec(b)}, length = {dec(l)}']
        if p.kind == 'consec':
            P = p.params['P']
            return ['Let the integers be x and x + 1', f'x(x + 1) = {P}', f'x^2 + x - {P} = 0']
        m, t, n, when = p.params['m'], p.params['t'], p.params['n'], p.params['when']
        op = '+' if when == 'after' else '-'
        y, o = p.params['younger'], p.params['older']
        s = rq['s'][0]
        f = rq['f'][0]
        if rule_id == 'age_times_reversed':
            eq = f'{n}({m}x {op} {t}) = x {op} {t}'
        else:
            older_only = self._ages(m, t, n, when, 'older_only')
            eq = (f'{m}x {op} {t} = {n}x' if older_only and same_value(older_only['s'], s)
                  else f'{m}x = {n}(x {op} {t})')
        return [good[0], eq, f'x = {dec(s)}', f'{y} = {dec(s)}, {o} = {dec(f)}']

    def representation(self, p: Problem, rule_id: Optional[str]) -> dict:
        """A small example of the SITUATION (never this problem's numbers)."""
        if p.kind == 'rect':
            cols = ['Breadth B', 'Length L = B + 2', 'Area = L × B', 'Perimeter = 2(L + B)']
            rows = [[str(b), str(b + 2), str(b * (b + 2)), str(2 * (2 * b + 2))] for b in (2, 3, 4, 5)]
            return {'symbolic': {'from': 'Perimeter = 2(L + B), the distance around', 'to': 'Area = L × B, the space inside'},
                    'table': {'columns': cols, 'rows': rows}, 'blocks': None,
                    'example': 'A rectangle whose length is 2 m more than its breadth: area and perimeter are different numbers'}
        if p.kind == 'consec':
            cols = ['x', 'Next integer x + 1', 'Next ODD number x + 2', 'Next EVEN number (x even) x + 2']
            rows = [['3', '4', '5', '—'], ['7', '8', '9', '—'], ['4', '5', '—', '6'], ['10', '11', '—', '12']]
            return {'symbolic': {'from': 'consecutive integers: x, x + 1', 'to': 'consecutive odd / even numbers: x, x + 2'},
                    'table': {'columns': cols, 'rows': rows}, 'blocks': None,
                    'example': 'Odd numbers go 3, 5, 7, 9: the gap is 2, not 1'}
        cols = ['Person', 'Age now', 'Age in 5 years', 'Age 5 years ago']
        rows = [['Son', 'x = 10', 'x + 5 = 15', 'x - 5 = 5'], ['Father', '3x = 30', '3x + 5 = 35', '3x - 5 = 25']]
        return {'symbolic': {'from': 'only one person gets older', 'to': 'BOTH people get t years older (or younger)'},
                'table': {'columns': cols, 'rows': rows}, 'blocks': None,
                'example': 'Fill an age table first: one row per person, one column per time'}

    def teachback(self, kind: str, rule_id: Optional[str]) -> tuple[str, str]:
        if rule_id == 'word_negative_answer':
            return ('a length, an age or a "positive" number cannot be negative, so the negative root is rejected',
                    'negative')
        if kind == 'rect':
            return ('a 6 m by 4 m rectangle has area 6 × 4 = 24 m², while 2(6 + 4) = 20 m is its perimeter', '24 20')
        if kind == 'consec':
            return ('consecutive odd numbers such as 7 and 9 differ by 2, so after x comes x + 2', '2')
        return ('in 5 years BOTH people are 5 years older, so ages 30 and 10 become 35 and 15', '35 15')

    def secrets(self, p: Problem) -> list[str]:
        r = self.roles(p)
        out = []
        for k, v in r.items():
            name = self.role_name(p, k)
            out += [f'{name}={dec(v)}', f'{name}is{dec(v)}']
        vals = sorted(r.values(), key=float)
        out += [f'{dec(vals[0])}and{dec(vals[1])}', f'{dec(vals[1])}and{dec(vals[0])}']
        return out


DOMAIN = Word()
