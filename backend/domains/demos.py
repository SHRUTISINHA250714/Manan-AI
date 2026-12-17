"""Demo attempts and simulated students for the new domains.

Each topic has a QUICK attempt (one arithmetic slip that matches no known rule) and a
CONFUSED attempt (one wrong rule from the domain's library, applied consistently).
The simulated students are rule-based policies: they answer whatever move arrives by
applying the same rule functions the matcher uses, so the branching is real.
"""
from __future__ import annotations

from domains import get as get_domain
from domains.base import Problem, fmt_value
from domains.engine import item_problem
from models import Move, Session

DEMOS: dict[str, dict] = {
    'quadratic': {
        'question': 'Solve x^2 - 5x + 6 = 0',
        'quick': ['x^2 - 2x - 3x + 6 = 0', 'x(x - 2) - 3(x - 2) = 0', '(x - 2)(x - 3) = 0', 'x = 2 or x = 4'],
        'confused': ['x^2 - 2x - 3x + 6 = 0', '(x - 2)(x - 3) = 0', 'x = -2 or x = -3'],
        'bug': 'quad_root_sign',
    },
    'ap': {
        'question': 'Find the 10th term of the AP 3, 7, 11, ...',
        'quick': ['a = 3, d = 7 - 3 = 4', 'a10 = 3 + (10 - 1) × 4', 'a10 = 3 + 9 × 4', 'a10 = 3 + 35', 'a10 = 38'],
        'confused': ['a = 3, d = 4', 'a10 = 3 + 10 × 4', 'a10 = 43'],
        'bug': 'ap_n_not_n_minus_1',
    },
    'coord': {
        'question': 'Find the distance between the points (2, 3) and (5, 7)',
        'quick': ['d = sqrt((5 - 2)^2 + (7 - 3)^2)', 'd = sqrt(9 + 16)', 'd = sqrt(24)'],
        'confused': ['d = (5 - 2) + (7 - 3)', 'd = 3 + 4', 'd = 7'],
        'bug': 'dist_add_diffs',
    },
    'trig': {
        'question': 'Evaluate 2 sin 30 + tan 60 cos 30',
        'quick': ['= 2 × 1/2 + sqrt(3) × sqrt(3)/2', '= 1 + 3/2', '= 4/2'],
        'confused': ['= 2 × sqrt(3)/2 + sqrt(3) × 1/2', '= sqrt(3) + sqrt(3)/2', '= 3sqrt(3)/2'],
        'bug': 'trig_swap',
    },
    'interest': {
        'question': 'Find the compound interest on ₹8000 for 2 years at 10% per annum compounded annually',
        'quick': ['A = 8000 × (1 + 10/100)^2', 'A = 8000 × 1.21', 'A = 9860', 'CI = 9860 - 8000 = 1860'],
        'confused': ['SI = 8000 × 10 × 2 / 100 = 1600', 'CI = 1600'],
        'bug': 'ci_used_si',
    },
    'word': {
        'question': 'The length of a rectangle is 3 m more than its breadth. Its area is 40 m². Find its length and breadth.',
        'quick': ['Let breadth = x, length = x + 3', 'x(x + 3) = 40', 'x^2 + 3x - 40 = 0', '(x + 8)(x - 5) = 0',
                  'x = 5', 'breadth = 5, length = 5 + 3 = 7'],
        'confused': ['Let breadth = x, length = x + 3', '2(x + x + 3) = 40', '4x + 6 = 40', 'x = 8.5',
                     'breadth = 8.5, length = 11.5'],
        'bug': 'rect_perimeter_for_area',
    },
}


def demo_lines(topic: str, persona: str) -> dict:
    d = DEMOS[topic]
    return {'question': d['question'], 'lines': [{'text': t, 'confidence': 1.0} for t in d[persona]]}


class DomainPersona:
    def __init__(self, kind: str, s: Session):
        self.kind = kind
        self.dom = get_domain(s.domain)
        self.p = Problem.from_dict(s.problem)
        self.bug = DEMOS[s.domain]['bug']

    def _answer(self, inst: Problem, buggy: bool) -> str:
        if buggy and self.dom.applies(self.bug, inst):
            return fmt_value(self.dom.predicted_answer(self.bug, inst))
        return fmt_value(self.dom.answer(inst))

    def reply(self, move: Move) -> str:
        if move.type == 'handoff':
            return ''
        if move.type == 'teachback':
            if self.kind == 'quick':
                statement, _ = self.dom.teachback(self.p.kind, None)
                return f'because {statement}: each step uses the rule exactly'
            return 'you just use the formula'
        if move.type == 'repair':
            if self.kind == 'quick':                 # knows the method: writes the remaining correct line(s)
                lines = self.dom.correct_lines(self.p)
                return '\n'.join(lines if not move.payload.get('accepted') else lines[-1:])
            return 'idk'
        if move.type == 'locate':
            if self.kind == 'quick':
                return self.dom.correct_lines(self.p)[-1]
            return self.dom.buggy_lines(self.p, self.bug)[-1]
        if move.type == 'prerequisite' and move.payload.get('stage') == 'drill':
            if self.kind == 'quick' or move.payload.get('index') == 1:
                return move.check.answer
            return 'idk'
        inst = item_problem(move.check)
        if inst is None:
            return 'idk'
        return self._answer(inst, buggy=self.kind == 'confused')

    def transfer_steps(self, twin: dict) -> list[str]:
        inst = Problem.from_dict(twin['problem'])
        if self.kind == 'quick':
            return self.dom.correct_lines(inst)
        return self.dom.buggy_lines(inst, self.bug)

    def confidence(self) -> int:
        return 4
