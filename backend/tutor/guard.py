"""Answer-leak guard. Runs on EVERY tutor message (LLM or template) before it is sent.

Secrets by phase:
  confirm/diagnose/teach/handoff -> the original problem's correct next line and final answer
  transfer                       -> the twin's final answer (the original may now be discussed)
  teachback/mastered             -> nothing (mastery is already recorded)
Matching is conservative: a false positive only costs a fallback to the template.
"""
from __future__ import annotations

import re

from models import Session


def norm(t: str) -> str:
    t = t.lower()
    for a, b in (('×', ''), ('·', ''), ('*', ''), ('−', '-'), ('–', '-'), (' ', ''), ('\\left', ''), ('\\right', '')):
        t = t.replace(a, b)
    return t


def secrets(s: Session) -> list[str]:
    if s.phase in ('teachback', 'mastered'):
        return []
    if s.domain != 'linear' and s.problem:
        from domains import get
        from domains.base import Problem
        dom = get(s.domain)
        if s.phase == 'transfer':
            return dom.secrets(Problem.from_dict(s.twin['problem'])) if s.twin else []
        return dom.secrets(Problem.from_dict(s.problem))
    if s.phase == 'transfer':
        if not s.twin:
            return []
        sol = str(s.twin['solution'])
        return [f'x={sol}', f'{sol}=x']
    out = [s.correct_step]
    if s.correct_final:
        val = s.correct_final.split('=')[1].strip()
        out += [s.correct_final, f'{val}=x']
    return [x for x in out if x]


def leaks(msg: str, s: Session) -> bool:
    m = norm(msg)
    for sec in secrets(s):
        n = norm(sec)
        # 'x=4' must not match inside 'x=40' or '2x=4' (a digit before x makes it a coefficient).
        # Letters before x are fine: spaces are removed, so 'answer is x=4' becomes 'answerisx=4'.
        # A full stop ends a sentence ('x = 4.'); only '.digit' continues a number ('x = 4.5').
        lead = r'(?<![0-9])' if n[:1].isdigit() or n[:1] in ('x', '-', '(') else ''
        if re.search(lead + re.escape(n) + r'(?![0-9]|\.[0-9])', m):
            return True
    return False
