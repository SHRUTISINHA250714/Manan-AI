"""Simulated students. Rule-based POLICIES that answer whatever move they receive,
using the same BUGS functions as the matcher, so the branching is real and not a
recording. Every reply they produce is labelled simulated in the log and the UI.
"""
from __future__ import annotations

import json
import re
from pathlib import Path

import sympy as sp

from bugs.library import BUGS
from models import Move
from transfer.generate import solve_steps
from verify.parse import X, Unsupported, line_text, parse_line, to_sympy
from verify.steps import pretty, same_meaning, solution

CACHE = Path(__file__).parent / 'cache'


def load_cache(persona: str) -> dict:
    return json.loads((CACHE / f'{persona}.json').read_text())


class Persona:
    def __init__(self, kind: str, bug_id: str = 'dist_first_only'):
        self.kind = kind
        self.bug = bug_id

    # --- the buggy rule applied once, then everything else done correctly
    def _buggy(self, text: str):
        line = parse_line(text)
        for cand in BUGS[self.bug](line):
            try:
                if not same_meaning(line, cand):
                    return cand
            except Unsupported:
                continue
        return line                                  # rule does not apply: behaves correctly

    def reply(self, move: Move) -> str:
        if move.type == 'handoff':
            return ''
        correct = move.check.answer if move.check else None
        if self.kind == 'quick':
            return self._quick(move, correct)
        return self._confused(move, correct)

    def _quick(self, move: Move, correct) -> str:
        if move.type == 'repair':
            if self.kind == 'quick':                 # knows the method: finishes from the last line that checks out
                from tutor.repair import linear_solution
                prev = (move.payload.get('accepted') or [move.payload['question']])[-1]
                return '\n'.join(t for t, _ in linear_solution(prev)) or 'idk'
            return 'idk'
        if move.type == 'teachback':
            m = re.match(r'(\d+)\(x [+-] (\d+)\)', move.payload['statement'])
            if m:
                return f'because both x and {m.group(2)} get multiplied by {m.group(1)}'
            return 'because whatever you do to one side you must do to the other side'
        return correct or ''

    def _confused(self, move: Move, correct) -> str:
        p = move.payload
        if move.type == 'prerequisite' and p.get('stage') == 'drill':
            return correct if p['drill'] in ('multiplication', 'signs_integers') else 'idk'
        if move.type == 'probe':
            cand = self._buggy(p['expr'])
            if p['kind'] == 'evaluate':
                return str(sp.nsimplify(to_sympy(cand.left).subs(X, p['env']['x'])))
            return f'x = {solution(cand)}'
        if move.type == 'locate':
            return line_text(self._buggy(move.check.target))
        if move.type == 'teachback':
            return 'you multiply the first one'
        # ladder check items: apply the wrong rule to the task
        cand = self._buggy(move.check.target)
        if cand.kind == 'eq':
            return f'x = {solution(cand)}'
        return pretty(sp.expand(to_sympy(cand.left)))

    def transfer_steps(self, twin_text: str) -> list[str]:
        if self.kind == 'quick':
            return [twin_text] + solve_steps(twin_text)
        cand = self._buggy(twin_text)                # e.g. 3(x+4)=21 -> 3x+4=21, then correct algebra
        l = sp.expand(to_sympy(cand.left))
        r = to_sympy(cand.right)
        const = l.subs(X, 0)
        return [twin_text, f'{pretty(l)}={r}', f'{pretty(l - const)}={r - const}', f'x={solution(cand)}']

    def confidence(self) -> int:
        return 4
