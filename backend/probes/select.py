"""Disagreement-based probe selection and evidence updates.

A probe is useful only where the open hypotheses predict DIFFERENT answers.
Baselines ('slip', 'prerequisite') predict the correct value.
"""
from __future__ import annotations

import re
from typing import Optional

import sympy as sp

from bugs.library import BUGS
from models import Hypothesis
from probes.templates import TEMPLATES, Probe
from verify.parse import X, Line, Unsupported, parse_line, parse_side, to_sympy
from verify.steps import final_value, same_meaning, solution


def _value_of_line(line: Line, probe: Probe):
    if probe.kind == 'evaluate':
        return sp.nsimplify(to_sympy(line.left).subs(X, probe.env['x']))
    return solution(line)


def predict(hyp_id: str, probe: Probe):
    """The answer a student holding this hypothesis would give (a SymPy number, or 'all'/'none')."""
    line = parse_line(probe.expr)
    if hyp_id in ('slip', 'prerequisite'):
        return _value_of_line(line, probe)
    for cand in BUGS[hyp_id](line):
        try:
            if not same_meaning(line, cand):
                return _value_of_line(cand, probe)
        except Unsupported:
            continue
    return _value_of_line(line, probe)          # rule does not apply: predicts the correct value


def choose_probe(hyps: list[Hypothesis], asked: list[str]) -> Optional[tuple[Probe, dict]]:
    open_h = [h for h in hyps if h.state in ('open', 'leaning') and h.id != 'prerequisite']
    best = None
    for h in open_h:
        for t in TEMPLATES.get(h.id, []):
            if t.id in asked:
                continue
            preds = {k.id: predict(k.id, t) for k in open_h}
            n = len(set(preds.values()))
            if n >= 2 and (best is None or n > best[0]):
                best = (n, t, preds)
    return None if best is None else (best[1], best[2])


def _state(h: Hypothesis) -> None:
    hits, misses = h.probe_hits, h.probe_misses
    if hits and misses:
        h.state, h.uncertainty = 'open', 'high'          # mixed evidence: not settled either way
    elif hits >= 2:
        h.state, h.uncertainty = 'supported', 'low'
    elif hits == 1:
        h.state, h.uncertainty = 'leaning', 'medium'
    elif misses >= 2:
        h.state, h.uncertainty = 'ruled_out', 'low'
    elif misses == 1:
        h.state, h.uncertainty = 'weakened', 'medium'
    else:
        h.state, h.uncertainty = 'open', 'high'


def apply_evidence(hyps: list[Hypothesis], preds: dict, v, source: str = 'Probe answer') -> None:
    """One observation never settles a hypothesis: 1st -> leaning/weakened, 2nd -> supported/ruled_out.
    The matcher's evidence explains why a hypothesis exists; only observations move its state."""
    hit = False
    for h in hyps:
        if h.id not in preds:
            continue
        if preds[h.id] == v:
            hit = True
            h.probe_hits += 1
            h.supports.append(f'{source} {v} matches what this explanation predicts')
        else:
            h.probe_misses += 1
            h.weakens.append(f'{source} {v} differs from the predicted {preds[h.id]}')
        _state(h)
    if not hit:
        p = next(h for h in hyps if h.id == 'prerequisite')
        p.probe_hits += 1
        p.supports.append(f'{source} {v} fits no known rule: check arithmetic or signs')
        _state(p)


def top_hypothesis(hyps: list[Hypothesis]) -> Hypothesis:
    """Highest (hits - misses); ties go to the earlier entry (bug matches come first)."""
    return max(hyps, key=lambda h: (h.probe_hits - h.probe_misses, -hyps.index(h)))


_SEGMENT = re.compile(r'[0-9x+\-*/^().= ]+')


def reply_value(text: str):
    """Pull a single number out of a reply: '9', 'x = 7', '3*1+6=9', 'I got 9'. None if unreadable."""
    candidates = sorted((s.strip() for s in _SEGMENT.findall(text.lower())), key=len, reverse=True)
    for seg in candidates:
        if not re.search(r'\d', seg):
            continue
        try:
            line = parse_line(seg)
        except Unsupported:
            continue
        try:
            if line.kind == 'expr':
                v = to_sympy(line.left)
                if not v.free_symbols:
                    return sp.nsimplify(v)
            else:
                fv = final_value(line)
                if fv is not None:
                    return fv
                r = to_sympy(line.right)
                if not r.free_symbols:
                    return sp.nsimplify(r)
        except Unsupported:
            continue
    return None


__all__ = ['predict', 'choose_probe', 'apply_evidence', 'top_hypothesis', 'reply_value',
           'parse_side']
