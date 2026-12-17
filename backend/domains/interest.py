"""Simple and compound interest: the topic where LOGIC (method) errors are most common.

A word problem can go wrong in two very different ways:
  * a CALCULATION error: the method fits the situation, but a number is worked out wrong
    (1.1^2 written as 1.11). The fix is the arithmetic on that line.
  * a LOGIC error: every number is worked out correctly, but for a method that does not fit
    the situation: simple interest where the money compounds, the amount where the question
    asks for the interest, yearly periods where interest is added every six months, months
    used as years. Re-checking the arithmetic cannot find these; the student has to look at
    the SITUATION again (what does the bank hold in year 2?).
Rules here carry error_type 'method' or 'rule'; the tutor starts a method error with the
situation (a year-by-year table), never with an algebra counterexample.
Not on the CBSE Class 10 syllabus (it is Class 8, and ICSE Class 9), included because it is the
clearest place to show logic errors next to calculation errors.
"""
from __future__ import annotations

import re
from typing import Optional

import sympy as sp

from domains.base import Domain, Problem, Reading, Rule, fmt_num, label_key, read_labelled

R = sp.Rational


def money(v) -> str:
    return '₹' + fmt_num(v)


class Interest(Domain):
    name = 'interest'
    title = 'Simple and compound interest'
    rules = {
        'ci_half_yearly_ignored': Rule('ci_half_yearly_ignored',
                                       'Compounds once a year when interest is added every six months', 'periods',
                                       ('ci',), error_type='method'),
        'ci_used_si': Rule('ci_used_si', 'Uses simple interest when the money compounds', 'situation', ('ci',),
                           error_type='method'),
        'int_amount_vs_interest': Rule('int_amount_vs_interest',
                                       'Answers a different quantity (the amount instead of the interest, or the reverse)',
                                       'asked', ('si', 'ci'), error_type='method'),
        'si_months_as_years': Rule('si_months_as_years', 'Uses the number of months as if it were years', 'periods',
                                   ('si',), error_type='method'),
        'si_rate_not_percent': Rule('si_rate_not_percent', 'Uses the rate R as a whole number, without dividing by 100',
                                    'percent', ('si',),
                                    {'claim': 'a*b*c=a*b*c/100', 'values': {'a': 100, 'b': 5, 'c': 2},
                                     'display': 'If SI = P × R × T (a = P, b = R, c = T), then ₹100 at 5% for 2 years earns ₹1000. '
                                                'Check: compare P × R × T with P × R × T / 100'},
                                    error_type='rule'),
    }
    drills = {
        'situation': [('₹1000 earns 10% interest in year 1. How much money is in the account at the end of year 1?',
                       '1100'),
                      ('In year 2 the bank pays 10% on everything in the account, ₹1100. How much interest is that?',
                       '110')],
        'asked': [('The amount is ₹1210 and the principal is ₹1000. How much is the interest?', '210'),
                  ('The interest is ₹150 on a principal of ₹2000. What is the amount?', '2150')],
        'periods': [('Interest is added every 6 months for 2 years. How many times is it added?', '4'),
                    ('A loan runs for 9 months. What fraction of a year is that? (write it as a fraction)', '3/4')],
        'percent': [('What is 10% of 500?', '50'), ('What is 8% of 250?', '20')],
    }
    root_causes = {
        'situation': ('the student does not yet picture interest being added to the account each year, so '
                      '"interest on interest" has no meaning for them (a logic gap, not a calculation gap)',
                      'a passbook role-play with a teacher: write the balance at the end of each year, '
                      'then work out the next year\'s interest from that balance'),
        'asked': ('the student solves correctly but does not re-read what the question asks for '
                  '(amount = principal + interest)',
                  'before solving, underline the quantity asked for and write "Answer: ___ = ?" as line 1'),
        'periods': ('the student does not yet convert the time and the rate to the period the interest is '
                    'added in (months to years, half-years to periods)',
                    'a timeline drawn with a teacher, marking every point where interest is added'),
        'percent': ('percentages are not yet secure, so R% is used as R',
                    'percent as "out of 100" with 100-square grids, then R% of P as P × R / 100'),
    }

    # --------------------------------------------------------------- recognise
    def recognise(self, question: str) -> Optional[Problem]:
        q = question.replace(',', '') if re.search(r'\d,\d{3}', question) else question
        low = q.lower()
        if 'interest' not in low:
            return None
        compound = 'compound' in low
        if not compound and 'simple' not in low:
            return None
        mp = re.search(r'(?:₹|rs\.?|inr|rupees)\s*(\d+)', low) or re.search(r'(\d+)\s*(?:rupees|rs\b)', low) \
            or re.search(r'(?:principal|sum|of)\s*(?:of\s*)?(\d{3,})', low)
        mr = re.search(r'(\d+(?:\.\d+)?)\s*(?:%|per\s*cent|percent)', low)
        mt = re.search(r'(\d+)\s*(years?|months?)', low)
        if not (mp and mr and mt):
            return None
        P, rate = int(mp.group(1)), mr.group(1)
        if '.' in rate:
            return None
        Rr = int(rate)
        months = int(mt.group(1)) * (12 if mt.group(2).startswith('year') else 1)
        if not (100 <= P <= 10_000_000 and 1 <= Rr <= 50 and 1 <= months <= 120):
            return None
        freq = 2 if re.search(r'half[\s-]*year|six months|6 months|semi', low) and compound else 1
        asked = 'amount' if re.search(r'\bamount\b', low) and not re.search(r'find (?:the )?(?:compound |simple )?interest', low) else 'interest'
        if compound and (months * freq) % 12:
            return None                                  # whole periods only
        return self.make('ci' if compound else 'si', P, Rr, months, freq, asked)

    def make(self, kind: str, P: int, Rr: int, months: int, freq: int = 1, asked: str = 'interest') -> Problem:
        span = f'{months // 12} year{"s" if months != 12 else ""}' if months % 12 == 0 else f'{months} months'
        what = 'amount' if asked == 'amount' else ('compound interest' if kind == 'ci' else 'simple interest')
        how = ' compounded half-yearly' if freq == 2 else (' compounded annually' if kind == 'ci' else '')
        text = f'Find the {what} on ₹{P} for {span} at {Rr}% per annum{how}'
        return Problem(self.name, kind, {'P': P, 'R': Rr, 'months': months, 'freq': freq, 'asked': asked}, text)

    # --------------------------------------------------------------- truth
    @staticmethod
    def _si(P, Rr, months):
        return R(P * Rr * months, 1200)

    @staticmethod
    def _ci_amount(P, Rr, months, freq):
        n = months * freq // 12
        return sp.Integer(P) * (1 + R(Rr, 100 * freq)) ** n

    def _amount(self, p: Problem, *, si=False, freq=None, months=None, pct=True):
        P, Rr = p.params['P'], p.params['R']
        m = p.params['months'] if months is None else months
        if p.kind == 'si' or si:
            return P + (self._si(P, Rr, m) if pct else sp.Integer(P * Rr * m) / 12)
        return self._ci_amount(P, Rr, m, p.params['freq'] if freq is None else freq)

    def quantities(self, p: Problem) -> dict:
        P, Rr, m, f = p.params['P'], p.params['R'], p.params['months'], p.params['freq']
        A = self._amount(p)
        q = {'P': sp.Integer(P), 'R': sp.Integer(Rr), 'A': A, 'I': A - P, 'T': R(m, 12)}
        if p.kind == 'ci':
            n = m * f // 12
            r = R(Rr, 100 * f)
            q['n'] = sp.Integer(n)
            q['f'] = 1 + r                                # the growth factor 1 + R/100
            q['fn'] = (1 + r) ** n
            if f == 2:
                q['r'] = R(Rr, f)                         # rate per half-year
            for k in range(1, n + 1):                     # period by period: interest, then the balance
                q[f'i{k}'] = P * (1 + r) ** (k - 1) * r
                q[f'A{k}'] = P * (1 + r) ** k
        q['ans'] = A if p.params['asked'] == 'amount' else A - P
        return q

    def label_to_q(self, label, p):
        k = label_key(label)
        if not k:
            return None
        if k in ('p', 'principal'):
            return 'P'
        if k in ('r', 'rate'):
            return 'r' if p.params['freq'] == 2 and k == 'r' else 'R'
        if k in ('t', 'time'):
            return 'T'
        if k == 'n':
            return 'n' if p.kind == 'ci' else 'T'
        if k in ('a', 'amount'):
            return 'ans' if p.params['asked'] == 'amount' else 'A'
        if k in ('si', 'ci', 'i', 'interest'):
            return 'ans' if p.params['asked'] == 'interest' else 'I'
        m = re.fullmatch(r'a(\d+)', k)
        if m and p.kind == 'ci':
            return f'A{m.group(1)}'
        return None

    def read_line(self, text: str, p: Problem) -> Reading:
        t = re.sub(r'(\d),(?=\d{3}\b)', r'\1', text)
        t = re.sub(r'₹|\brs\.?\s*|\binr\b|rupees', '', t, flags=re.I)
        t = re.sub(r'(\d+(?:\.\d+)?)\s*%', r'(\1/100)', t)   # 10% -> (10/100)
        t = re.sub(r'\b(years?|yrs?|months?)\b', '', t, flags=re.I)
        r = read_labelled(t)
        if r.kind == 'value' and r.label and label_key(r.label) in ('r', 'rate') and re.search(r'%', text):
            r.values = [v * 100 for v in r.values]       # 'R = 10%' means R = 10
        return r

    def secrets(self, p: Problem) -> list[str]:
        a = self.answer(p)
        return [f'={fmt_num(a)}', f'is{fmt_num(a)}', f'equals{fmt_num(a)}', f'₹{fmt_num(a)}']

    # --------------------------------------------------------------- rules
    def rule_quantities(self, rule_id: str, p: Problem) -> dict:
        P, Rr, m = p.params['P'], p.params['R'], p.params['months']
        asked = p.params['asked']
        truth = self.quantities(p)
        A_true, I_true = truth['A'], truth['I']
        A = None
        if rule_id == 'ci_used_si' and p.kind == 'ci':
            A = P + self._si(P, Rr, m)
        elif rule_id == 'ci_half_yearly_ignored' and p.kind == 'ci' and p.params['freq'] == 2:
            A = self._ci_amount(P, Rr, m, 1)
        elif rule_id == 'si_months_as_years' and p.kind == 'si' and m % 12:
            A = P + self._si(P, Rr, 12 * m)
        elif rule_id == 'si_rate_not_percent' and p.kind == 'si':
            A = P + 100 * self._si(P, Rr, m)
        elif rule_id == 'int_amount_vs_interest':
            wrong = A_true if asked == 'interest' else I_true
            return {'ans': [wrong], ('I' if asked == 'interest' else 'A'): [wrong]}
        if A is None or A == A_true:
            return {}
        I = A - P
        return {'ans': [A if asked == 'amount' else I], 'A': [A], 'I': [I]}

    # --------------------------------------------------------------- items
    SI = [(5000, 8, 36, 'interest'), (2000, 5, 24, 'interest'), (8000, 6, 9, 'interest'), (1500, 10, 36, 'amount'),
          (4000, 7, 24, 'interest'), (6000, 4, 6, 'amount'), (2500, 12, 36, 'interest'), (3000, 9, 8, 'interest'),
          (1200, 15, 24, 'amount'), (7000, 5, 36, 'interest'), (9000, 8, 4, 'interest'), (4500, 6, 24, 'amount')]
    CI = [(8000, 10, 24, 1, 'interest'), (5000, 4, 24, 1, 'interest'), (2000, 10, 12, 2, 'interest'),
          (10000, 5, 24, 1, 'amount'), (4000, 20, 12, 2, 'interest'), (1000, 10, 36, 1, 'interest'),
          (6000, 10, 24, 1, 'amount'), (16000, 5, 24, 1, 'interest'), (1600, 10, 12, 2, 'amount'),
          (2500, 20, 24, 1, 'interest'), (3000, 10, 24, 1, 'interest'), (12000, 10, 12, 2, 'interest')]

    def instance(self, kind: str, idx: int) -> Problem:
        if kind == 'si':
            P, Rr, m, a = self.SI[idx % 12]
            return self.make('si', P, Rr, m, 1, a)
        P, Rr, m, f, a = self.CI[idx % 12]
        return self.make('ci', P, Rr, m, f, a)

    def _lines(self, p: Problem) -> list[tuple[str, str]]:
        P, Rr, m, f = p.params['P'], p.params['R'], p.params['months'], p.params['freq']
        asked = p.params['asked']
        q = self.quantities(p)
        A, I = q['A'], q['I']
        if p.kind == 'si':
            T = R(m, 12)
            Ts = fmt_num(T)
            out = [(f'P = {P}, R = {Rr}, T = {Ts}',
                    'Read the principal P, the rate R% per year and the time T in YEARS'
                    + (f' ({m} months = {m}/12 of a year).' if m % 12 else '.')),
                   (f'SI = {P} × {Rr} × {Ts} / 100', 'Simple interest is paid on the principal only: SI = P × R × T / 100.'),
                   (f'SI = {fmt_num(I)}', 'Work it out.')]
            if asked == 'amount':
                out.append((f'A = {P} + {fmt_num(I)} = {fmt_num(A)}',
                            'The question asks for the AMOUNT: principal + interest.'))
            return out
        n = q['n']
        r = R(Rr, f)
        out = [(f'P = {P}, R = {fmt_num(r)}, n = {n}',
                'Read P. Interest is added ' + ('every six months, so the rate per period is half of '
                                                f'{Rr}% and there are {n} periods.' if f == 2 else
                                                f'once a year, so there are {n} periods of {Rr}%.')),
               (f'A = {P} × (1 + {fmt_num(r)}/100)^{n}',
                'Compound interest: each period, interest is paid on the whole balance, so the balance is '
                'multiplied by (1 + R/100) every period.'),
               (f'A = {fmt_num(A)}', 'Work it out.')]
        if asked == 'interest':
            out.append((f'CI = {fmt_num(A)} - {P} = {fmt_num(I)}',
                        'The question asks for the INTEREST: amount - principal.'))
        return out

    def worked(self, p: Problem) -> list[str]:
        return [a for a, _ in self._lines(p)]

    def reasons(self, p: Problem) -> list[str]:
        return [b for _, b in self._lines(p)]

    def correct_lines(self, p: Problem) -> list[str]:
        return self.worked(p)[1:]

    def buggy_lines(self, p: Problem, rule_id: str) -> list[str]:
        P, Rr, m = p.params['P'], p.params['R'], p.params['months']
        rq = self.rule_quantities(rule_id, p)
        if not rq:
            return self.correct_lines(p)
        ans = fmt_num(rq['ans'][0])
        lab = 'A' if p.params['asked'] == 'amount' else ('CI' if p.kind == 'ci' else 'SI')
        if rule_id == 'ci_used_si':
            si = self._si(P, Rr, m)
            lines = [f'SI = {P} × {Rr} × {fmt_num(R(m, 12))} / 100 = {fmt_num(si)}']
            return lines + ([f'A = {P} + {fmt_num(si)} = {ans}'] if lab == 'A' else [f'CI = {ans}'])
        if rule_id == 'int_amount_vs_interest':
            return self.correct_lines(p)[:-1] + [f'{lab} = {ans}'] if p.params['asked'] == 'interest' else \
                [f'{"CI" if p.kind == "ci" else "SI"} = {ans}', f'A = {ans}']
        return [f'{lab} = {ans}']

    def representation(self, p: Problem, rule_id: Optional[str]) -> dict:
        """The situation itself, year by year: the bank balance, and the interest each year."""
        P, Rr = 1000, 10
        cols = ['Year', 'Balance at the start', 'Compound: interest this year', 'Simple: interest this year']
        rows, bal = [], sp.Integer(P)
        for y in range(1, 4):
            i = bal * R(Rr, 100)
            rows.append([str(y), money(bal), money(i), money(R(P * Rr, 100))])
            bal += i
        if rule_id == 'ci_half_yearly_ignored':
            cols = ['Half-year', 'Balance at the start', 'Interest (5% each half-year)', 'Added once a year at 10%']
            rows, bal = [], sp.Integer(P)
            for h in range(1, 5):
                i = bal * R(5, 100)
                rows.append([str(h), money(bal), money(i), money(R(100)) if h % 2 == 0 else '—'])
                bal += i
        elif rule_id in ('int_amount_vs_interest', 'si_months_as_years', 'si_rate_not_percent'):
            cols = ['Quantity', 'Meaning', '₹1000 at 10% for 2 years (simple)']
            rows = [['P', 'money put in (principal)', '₹1000'],
                    ['SI', 'extra money earned', '₹1000 × 10 × 2 / 100 = ₹200'],
                    ['A', 'money at the end = P + SI', '₹1200'],
                    ['T', 'time in YEARS (6 months = 1/2)', '2']]
        return {'symbolic': {'from': 'SI = P × R × T / 100',
                             'to': 'A = P(1 + R/100)^n, CI = A - P'},
                'table': {'columns': cols, 'rows': rows}, 'blocks': None,
                'example': 'Follow ₹1000 at 10% per year in the bank'}

    def teachback(self, kind: str, rule_id: Optional[str]) -> tuple[str, str]:
        if rule_id == 'int_amount_vs_interest':
            return ('the interest is the amount minus the principal, so ₹1210 - ₹1000 = ₹210', '1210 1000 210')
        if rule_id in ('ci_half_yearly_ignored', 'si_months_as_years'):
            return ('10% a year compounded half-yearly for 2 years means 4 periods of 5%', '4 5')
        if kind == 'si':
            return ('₹1000 at 10% simple interest earns ₹100 every year', '1000 10 100')
        return ('₹1000 at 10% compound interest earns ₹100 in year 1 but ₹110 in year 2', '100 110')


DOMAIN = Interest()
