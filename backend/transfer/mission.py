"""Repair mission: three verified practice problems listed in the summary (not interactive)."""
from __future__ import annotations

import random

import sympy as sp

from verify.parse import parse_line, parse_side, to_sympy
from verify.steps import pretty, solution


def make_mission(seed: str) -> list[dict]:
    rng = random.Random(seed)
    a, b = rng.randint(2, 6), rng.randint(1, 7)
    recognise = {'stage': 'recognise', 'ask': f'Expand {a}(x + {b}).',
                 'answer': pretty(sp.expand(to_sympy(parse_side(f'{a}(x+{b})'))))}
    a, b, n = rng.randint(2, 5), rng.randint(1, 6), rng.randint(1, 9)
    apply_ = {'stage': 'apply', 'ask': f'Solve {a}(x + {b}) = {a * (n + b)}.', 'answer': f'x = {n}'}
    a, b, n = rng.randint(2, 4), rng.randint(1, 5), rng.randint(1, 6)
    transfer = {'stage': 'transfer', 'ask': f'Solve {a}(2x + {b}) = {a * (2 * n + b)}.', 'answer': f'x = {n}'}
    # every problem is checked by SymPy before it is shown
    if sp.expand(to_sympy(parse_side(recognise['ask'][7:-1])) - to_sympy(parse_side(recognise['answer']))) != 0:
        raise RuntimeError('mission item failed verification')
    for item in (apply_, transfer):
        if solution(parse_line(item['ask'][6:-1])) != int(item['answer'].split('=')[1]):
            raise RuntimeError('mission item failed verification')
    return [recognise, apply_, transfer]
