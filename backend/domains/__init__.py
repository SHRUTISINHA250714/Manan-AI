"""Maths domains beyond linear equations. Recognition is deterministic (never the LLM).

Order matters: trig words and coordinate pairs are the most specific signals; an AP needs
AP wording; a quadratic needs x^2. Anything else stays on the original linear path.
"""
from __future__ import annotations

from typing import Optional

from domains.ap import DOMAIN as AP
from domains.base import Domain, Problem
from domains.coord import DOMAIN as COORD
from domains.quadratic import DOMAIN as QUAD
from domains.trig import DOMAIN as TRIG

DOMAINS: dict[str, Domain] = {d.name: d for d in (TRIG, COORD, AP, QUAD)}
TOPICS = ['linear', 'quadratic', 'ap', 'coord', 'trig']
TOPIC_TITLES = {'linear': 'Linear equations', 'quadratic': QUAD.title, 'ap': AP.title,
                'coord': COORD.title, 'trig': TRIG.title}


def detect(question: str) -> Optional[Problem]:
    for d in DOMAINS.values():
        try:
            p = d.recognise(question or '')
        except Exception:                      # a recogniser must never break the request
            p = None
        if p is not None:
            return p
    return None


def get(name: str) -> Domain:
    return DOMAINS[name]


def rule_label(bug_id: str) -> Optional[str]:
    for d in DOMAINS.values():
        if bug_id in d.rules:
            return d.rules[bug_id].label
    return None
