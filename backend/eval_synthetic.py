"""Synthetic evaluation (PDF section 7): 30 wrong solutions built from the bug library,
plus slips and arithmetic errors. Reports first-error detection and bug-match rate.

HONESTY NOTE: these solutions are generated from the SAME rules the matcher knows,
so the bug-match rate is optimistic by construction. It is not evidence about real
students or learning gains. Run:  python eval_synthetic.py
"""
import random

from bugs.library import BUGS
from bugs.matcher import match_bugs
from verify.parse import line_text, parse_line
from verify.steps import same_meaning, verify

rng = random.Random(2026)
cases = []                                    # (lines, true_first_error, true_bug or None)

TEMPLATES = {
    'dist_first_only': lambda a, b, n: f'{a}(x+{b})={a * (n + b)}',
    'dist_sign_lost': lambda a, b, n: f'{a}(x-{b})={a * (n - b)}',
    'minus_bracket': lambda a, b, n: f'{a * n + 20}-(x+{b})={a * n + 20 - n - b}',
    'transpose_no_flip': lambda a, b, n: f'x+{b}={n + b}',
    'divide_one_term': lambda a, b, n: f'{a}x+{b}={a * n + b}',
    'combine_unlike': lambda a, b, n: f'{a}x+{b}={a * n + b}',
    'one_side_only': lambda a, b, n: f'x+{b}={n + b}',
}
for bug, make in TEMPLATES.items():               # 7 bugs x 3 = 21 bug cases
    for _ in range(3):
        a, b, n = rng.randint(2, 6), rng.randint(1, 7), rng.randint(1, 9)
        q = make(a, b, n)
        out = next(c for c in BUGS[bug](parse_line(q)) if not same_meaning(parse_line(q), c))
        cases.append(([q, line_text(out)], 1, bug))
for _ in range(5):                               # 5 arithmetic slips: ax = c -> x = wrong
    a, n = rng.randint(2, 6), rng.randint(2, 9)
    cases.append(([f'{a}x={a * n}', f'x={n + 1}'], 1, None))
for _ in range(4):                               # 4 slips after a correct expansion
    a, b, n = rng.randint(2, 6), rng.randint(1, 7), rng.randint(1, 9)
    cases.append(([f'{a}(x+{b})={a * (n + b)}', f'{a}x+{a * b}={a * (n + b)}', f'{a}x={a * n + 1}'], 2, None))

detected = sum(verify(lines).first_error == fe for lines, fe, _ in cases)
bug_cases = [(l, fe, b) for l, fe, b in cases if b]
matched = sum(b in [m.bug_id for m in match_bugs(l[fe - 1], l[fe])] for l, fe, b in bug_cases)
no_false = sum(not match_bugs(l[fe - 1], l[fe]) for l, fe, b in cases if b is None)
print(f'cases: {len(cases)} (SYNTHETIC, generated from the matcher\'s own rules)')
print(f'first-error located correctly: {detected}/{len(cases)}')
print(f'bug correctly matched: {matched}/{len(bug_cases)}  (optimistic by construction)')
print(f'slips with no spurious bug match: {no_false}/{len(cases) - len(bug_cases)}')
