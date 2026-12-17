"""Maths domains beyond linear equations. Recognition is deterministic (never the LLM).

Order matters: trig words and coordinate pairs are the most specific signals; an AP needs
AP wording; a quadratic needs x^2. Anything else stays on the original linear path.
"""
from __future__ import annotations

from typing import Optional

from domains.ap import DOMAIN as AP
from domains.base import Domain, Problem
from domains.coord import DOMAIN as COORD
from domains.interest import DOMAIN as INTEREST
from domains.quadratic import DOMAIN as QUAD
from domains.trig import DOMAIN as TRIG
from domains.word import DOMAIN as WORD

DOMAINS: dict[str, Domain] = {d.name: d for d in (INTEREST, WORD, TRIG, COORD, AP, QUAD)}
TOPICS = ['linear', 'quadratic', 'ap', 'coord', 'trig', 'interest', 'word']
TOPIC_TITLES = {'linear': 'Linear equations', 'quadratic': QUAD.title, 'ap': AP.title,
                'coord': COORD.title, 'trig': TRIG.title,
                'interest': INTEREST.title, 'word': WORD.title}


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


ERROR_TYPE_TITLES = {'calculation': 'Calculation slip', 'rule': 'Rule error',
                     'method': 'Logic error (wrong method)', 'basics': 'Gap in the basics'}


def error_type_of(hyp_id: str) -> str:
    """calculation: the method is right, a number is wrong. rule: a misremembered rule or formula.
    method: a LOGIC error, every number right for a method that does not fit the situation."""
    if hyp_id == 'slip':
        return 'calculation'
    if hyp_id == 'prerequisite':
        return 'basics'
    for d in DOMAINS.values():
        if hyp_id in d.rules:
            return d.rules[hyp_id].error_type
    return 'rule'


def typed(hyps: list) -> list:
    return [h.model_copy(update={'error_type': error_type_of(h.id)}) for h in hyps]


def rule_label(bug_id: str) -> Optional[str]:
    for d in DOMAINS.values():
        if bug_id in d.rules:
            return d.rules[bug_id].label
    return None
