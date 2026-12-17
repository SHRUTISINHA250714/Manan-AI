"""Diagnostic probe templates. Only x is used so the parser whitelist stays tight."""
from __future__ import annotations

from typing import Literal

from pydantic import BaseModel


class Probe(BaseModel):
    id: str
    kind: Literal['evaluate', 'solve']
    expr: str                  # evaluate: '3*(x+2)'   solve: 'x+5=12'
    env: dict[str, int] = {}   # evaluate only: {'x': 1}
    ask: str


TEMPLATES: dict[str, list[Probe]] = {
    'dist_first_only': [
        Probe(id='dfo1', kind='evaluate', expr='3(x+2)', env={'x': 1}, ask='Work out 3(x + 2) when x = 1.'),
        Probe(id='dfo2', kind='evaluate', expr='4(x+5)', env={'x': 2}, ask='Work out 4(x + 5) when x = 2.'),
    ],
    'dist_sign_lost': [
        Probe(id='dsl1', kind='evaluate', expr='3(x-2)', env={'x': 5}, ask='Work out 3(x - 2) when x = 5.'),
    ],
    'minus_bracket': [
        Probe(id='mb1', kind='evaluate', expr='10-(x+3)', env={'x': 2}, ask='Work out 10 - (x + 3) when x = 2.'),
    ],
    'transpose_no_flip': [
        Probe(id='tnf1', kind='solve', expr='x+5=12', ask='Solve x + 5 = 12. What is x?'),
    ],
    'divide_one_term': [
        Probe(id='dot1', kind='solve', expr='3x+6=21', ask='Solve 3x + 6 = 21. What is x?'),
    ],
    'combine_unlike': [
        Probe(id='cu1', kind='evaluate', expr='4x+3', env={'x': 2}, ask='Work out 4x + 3 when x = 2.'),
    ],
    'one_side_only': [
        Probe(id='oso1', kind='solve', expr='x+4=10', ask='Solve x + 4 = 10. What is x?'),
    ],
}
