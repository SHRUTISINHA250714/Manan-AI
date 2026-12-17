"""When no known wrong rule explains a line: the LLM PROPOSES rules, SymPy DISPOSES.

The library of wrong rules (bugs/library.py) is finite. A student will eventually make a mistake it does not
know, and then the tutor could only ask about the step itself ("no known pattern"). Here Gemini is asked to
propose up to three wrong rules that would turn line N-1 into line N. Each must be written as an executable
claim in the sandbox language (`a(b+c)=ab+c`, letters a, b, c, x), with a binding saying which parts of the
student's line play a, b and c. A proposal is kept only if ALL of these hold, checked by this code, not by the LLM:

  1. the claim parses with our whitelist parser (never eval or sympify on LLM text);
  2. the claim is FALSE in general (else it is a true law, not a mistake), and its left side is not a bare letter;
  3. the left side, with the binding, really appears in line N-1 (as written, spaces ignored);
  4. replacing it by the right side turns line N-1 into exactly line N, up to a constant factor
     (the student may also have tidied the line in the same step).

A kept rule enters the evidence ledger as an OPEN hypothesis, like any other. It is then tested like any other:
a probe on fresh numbers where the rule and the right method give different answers. So the LLM never decides
what the student believes; the student's own answer does.
"""
from __future__ import annotations

import logging
import random
import re
from typing import Literal, Optional

import sympy as sp
from pydantic import BaseModel, Field

from config import settings
from probes.templates import Probe
from verify.parse import (DEFAULT_VARS, SANDBOX_VARS, X, Div, Func, Neg, Pow, Prod, Sum, Unsupported, Var,
                          free_vars, parse_line, parse_side, substitute, to_sympy, to_text)

log = logging.getLogger('manan.hypothesize')

Concept = Literal['multiplication', 'signs_integers', 'grouping', 'distributive_property', 'algebraic_expansion',
                  'linear_equations']
Family = Literal['expand_pos', 'expand_neg', 'neg_bracket', 'combine', 'solve_add', 'solve_lin']


class Proposal(BaseModel):
    label: str = Field(max_length=90, description='The wrong rule in plain words for a Class 10 student')
    claim: str = Field(max_length=80, description="'correct form = student form' or 'equation => student equation'")
    binding: dict[str, str] = Field(default_factory=dict, description='a/b/c -> the part of the line it stands for')
    concept: Concept = 'linear_equations'
    family: Family = 'solve_lin'


class Proposals(BaseModel):
    candidates: list[Proposal] = Field(default_factory=list, max_length=3)


PROMPT = """A Class 10 student solving a linear equation went from one line to the next, and the step is wrong.
Propose up to 3 WRONG RULES (misconceptions) that would produce exactly this step.

Line {n0}: {prev}
Line {n1}: {cur}

For each rule give:
- label: the wrong rule in plain words, at most 12 words, e.g. "Adds the denominators when adding fractions".
- claim, in ONE of two forms, using ONLY the letters a, b, c and x, digits, + - * / ^ and brackets:
  * a wrong REWRITE of part of the line: "correct form = what the student wrote instead",
    e.g. "a(b+c)=ab+c", "a/b+a/c=2a/(b+c)", "ax+bx=abx". The two sides must NOT be equal in general.
  * a wrong SOLVING STEP for the whole equation: "equation => what the student wrote next",
    e.g. "ax=b => x=b-a", "x/a=b => x=b/a", "-ax=b => x=b/a". It must give a different x in general.
- binding: which part of line {n0} each letter a, b, c stands for, written as it appears in the line
  (e.g. {{"a": "2", "b": "x", "c": "3"}}). Do not bind x.
- concept: the prerequisite it shows a gap in (one of: multiplication, signs_integers, grouping,
  distributive_property, algebraic_expansion, linear_equations).
- family: the kind of practice item that would help (expand_pos, expand_neg, neg_bracket, combine, solve_add,
  solve_lin).
Do not solve the equation and do not write the correct line. Return JSON only."""


# ------------------------------------------------------------------ checking a proposal
def _put(node, parts: dict):
    """Replace the letters a, b, c by parts of the student's line (nodes, not numbers)."""
    if isinstance(node, Var):
        return parts.get(node.name, node)
    if isinstance(node, Neg):
        return Neg(_put(node.arg, parts))
    if isinstance(node, Sum):
        return Sum(tuple(_put(t, parts) for t in node.terms))
    if isinstance(node, Prod):
        return Prod(tuple(_put(f, parts) for f in node.factors))
    if isinstance(node, Div):
        return Div(_put(node.num, parts), _put(node.den, parts))
    if isinstance(node, Pow):
        return Pow(_put(node.base, parts), node.exp)
    if isinstance(node, Func):
        return Func(node.name, _put(node.arg, parts))
    return node


def _norm(t: str) -> str:
    t = t.lower().replace('×', '*').replace('−', '-').replace('·', '*')
    return re.sub(r'[\s*]', '', t)


def _at(node, vals: dict):
    """Value of a claim side for numbers (the parser only divides by numbers)."""
    v = sp.nsimplify(sp.simplify(to_sympy(substitute(node, vals))))
    return None if v.has(sp.zoo, sp.nan, sp.oo) else v


def _general_false(left, right, names) -> bool:
    rng = random.Random(7)
    for _ in range(12):
        vals = {k: rng.choice([2, 3, 5, 7, 11, -4]) for k in names}
        try:
            l, r = _at(left, vals), _at(right, vals)
        except Exception:
            continue
        if l is not None and r is not None and l != r:
            return True
    return False


def _canonical(p: Proposal) -> Optional[Proposal]:
    """Letters bound to the same part are one letter; the rest are renamed a, b, c (a 'd' is common)."""
    claim = p.claim.replace(' ', '').lower()
    if not re.fullmatch(r'[abcdx0-9+\-*/^().=>]+', claim):
        return None
    used = [ch for ch in 'abcd' if ch in claim]
    if not set(used) <= set(p.binding):
        return None
    first_for: dict = {}
    merge: dict = {}
    for ch in used:
        merge[ch] = first_for.setdefault(_norm(p.binding[ch]), ch)
    kept = [ch for ch in used if merge[ch] == ch]
    if len(kept) > 3:
        return None
    rename = {ch: 'abc'[i] for i, ch in enumerate(kept)}
    out = ''.join(rename[merge[ch]] if ch in merge else ch for ch in claim)
    return Proposal(label=p.label, claim=out, binding={rename[ch]: p.binding[ch] for ch in kept},
                    concept=p.concept, family=p.family)


def _eq_d(line):
    return sp.expand(to_sympy(line.left) - to_sympy(line.right))


def _proportional(a, b) -> bool:
    if a == 0 or b == 0:
        return False
    r = sp.simplify(a / b)
    return bool(r.is_number and r != 0)


def _solve_num(line, vals):
    from verify.parse import Line
    from verify.steps import solution
    return solution(Line('eq', substitute(line.left, vals), substitute(line.right, vals)))


def _check_equation(prev: str, cur: str, p: Proposal) -> Optional[dict]:
    """'ax=b => x=b-a': the first equation must BE line N-1 and the second must BE line N (each up to a constant
    factor), and the two must give a different x for most numbers."""
    e1_t, e2_t = p.claim.split('=>')
    e1, e2 = parse_line(e1_t, allowed_vars=SANDBOX_VARS), parse_line(e2_t, allowed_vars=SANDBOX_VARS)
    if e1.kind != 'eq' or e2.kind != 'eq':
        return None
    names = free_vars(e1.left) | free_vars(e1.right) | free_vars(e2.left) | free_vars(e2.right)
    if 'x' not in names:
        return None
    letters = names - {'x'}
    bind = {k: parse_side(v, allowed_vars=DEFAULT_VARS) for k, v in p.binding.items() if k in letters}
    from verify.parse import Line
    i1 = Line('eq', _put(e1.left, bind), _put(e1.right, bind))
    i2 = Line('eq', _put(e2.left, bind), _put(e2.right, bind))
    A, B = parse_line(prev), parse_line(cur)
    if A.kind != 'eq' or B.kind != 'eq':
        return None
    if not (_proportional(_eq_d(i1), _eq_d(A)) and _proportional(_eq_d(i2), _eq_d(B))):
        return None
    rng = random.Random(11)
    differs = False
    for _ in range(12):
        vals = {k: rng.choice([2, 3, 5, 7, -4]) for k in letters}
        try:
            if _solve_num(e1, vals) != _solve_num(e2, vals):
                differs = True
                break
        except Exception:
            continue
    if not differs:
        return None
    return {'kind': 'equation', 'claim': p.claim.replace(' ', ''),
            'display': re.sub(r'\((-[a-c])\)x', r'\1x',
                              f'{to_text(e1.left)} = {to_text(e1.right)}  →  {to_text(e2.left)} = {to_text(e2.right)}'),
            'label': p.label.strip().rstrip('.')[:90], 'concept': p.concept, 'family': p.family,
            'binding': {k: p.binding[k] for k in sorted(letters)}}


def check(prev: str, cur: str, p: Proposal) -> Optional[dict]:
    """The kept rule (claim, display, binding, sandbox values) or None. Pure: no LLM, no network."""
    try:
        p = _canonical(p)
        if p is None:
            return None
        if '=>' in p.claim:
            return _check_equation(prev, cur, p)
        claim = parse_line(p.claim.replace(' ', ''), allowed_vars=SANDBOX_VARS)
        if claim.kind != 'eq':
            return None
        letters = (free_vars(claim.left) | free_vars(claim.right)) - {'x'}
        if not letters or not set(p.binding) >= letters or set(p.binding) - SANDBOX_VARS:
            return None
        if re.fullmatch(r'[abcx]', p.claim.split('=')[0].strip()):
            return None                                     # 'a = a + c' explains any slip: not a rule
        names = free_vars(claim.left) | free_vars(claim.right)
        if not _general_false(claim.left, claim.right, names):
            return None
        bind_nodes = {k: parse_side(v, allowed_vars=DEFAULT_VARS) for k, v in p.binding.items() if k in letters}
        l_node = _put(claim.left, bind_nodes)
        r_node = _put(claim.right, bind_nodes)
        if _norm(to_text(l_node)) not in _norm(prev):
            return None                                     # the rule must act on something really in the line
        delta = sp.expand(to_sympy(r_node) - to_sympy(l_node))
        if delta == 0:
            return None
        A, B = parse_line(prev), parse_line(cur)
        if A.kind != 'eq' or B.kind != 'eq':
            return None
        dA = sp.expand(to_sympy(A.left) - to_sympy(A.right))
        dB = sp.expand(to_sympy(B.left) - to_sympy(B.right))
        for sign in (1, -1):
            t = sp.expand(dA + sign * delta)
            if t == 0:
                continue
            ratio = sp.simplify(dB / t)
            if ratio.is_number and ratio != 0:
                values = _sandbox_values(claim.left, claim.right, names)
                if values is None:
                    return None
                display = f'{to_text(claim.left)} = {to_text(claim.right)}'
                return {'kind': 'rewrite', 'claim': p.claim.replace(' ', ''), 'display': display, 'values': values,
                        'label': p.label.strip().rstrip('.')[:90], 'concept': p.concept, 'family': p.family,
                        'binding': {k: p.binding[k] for k in sorted(letters)}}
    except (Unsupported, ValueError, TypeError, ZeroDivisionError, KeyError):
        return None
    return None


def _sandbox_values(left, right, names) -> Optional[dict]:
    for vals in ({'a': 2, 'b': 3, 'c': 4, 'x': 5}, {'a': 3, 'b': 5, 'c': 2, 'x': 4}, {'a': 4, 'b': 7, 'c': 3, 'x': 2}):
        v = {k: n for k, n in vals.items() if k in names}
        try:
            l, r = _at(left, v), _at(right, v)
        except Exception:
            continue
        if l is not None and r is not None and l != r:
            return v
    return None


# ------------------------------------------------------------------ probes for a kept rule
def probes_for(rule: dict) -> list[tuple[Probe, sp.Expr, sp.Expr]]:
    """Fresh-number probes: (probe, what the rule predicts, the right value). Never the student's own line."""
    if rule.get('kind') == 'equation':
        return _equation_probes(rule)
    claim = parse_line(rule['claim'], allowed_vars=SANDBOX_VARS)
    names = free_vars(claim.left) | free_vars(claim.right)
    out = []
    for i, (vals, xv) in enumerate((({'a': 3, 'b': 4, 'c': 5}, 2), ({'a': 5, 'b': 2, 'c': 6}, 3),
                                    ({'a': 4, 'b': 6, 'c': 3}, 1))):
        num = {k: n for k, n in vals.items() if k in names}
        l_node, r_node = substitute(claim.left, num), substitute(claim.right, num)
        try:
            right = sp.nsimplify(to_sympy(l_node).subs(X, xv))
            wrong = sp.nsimplify(to_sympy(r_node).subs(X, xv))
        except Exception:
            continue
        if right == wrong or right.has(sp.zoo, sp.nan) or wrong.has(sp.zoo, sp.nan):
            continue
        expr = to_text(l_node)
        has_x = 'x' in free_vars(claim.left)
        ask = f'Work out {expr} when x = {xv}.' if has_x else f'Work out {expr}.'
        out.append((Probe(id=f'ai{i + 1}', kind='evaluate', expr=expr.replace(' ', ''),
                          env={'x': xv} if has_x else {}, ask=ask), wrong, right))
    return out


def _equation_probes(rule: dict) -> list:
    e1_t, e2_t = rule['claim'].split('=>')
    e1, e2 = parse_line(e1_t, allowed_vars=SANDBOX_VARS), parse_line(e2_t, allowed_vars=SANDBOX_VARS)
    names = (free_vars(e1.left) | free_vars(e1.right) | free_vars(e2.left) | free_vars(e2.right)) - {'x'}
    out = []
    for i, vals in enumerate(({'a': 4, 'b': 20, 'c': 3}, {'a': 5, 'b': 15, 'c': 2}, {'a': 3, 'b': 24, 'c': 6})):
        v = {k: n for k, n in vals.items() if k in names}
        try:
            right, wrong = _solve_num(e1, v), _solve_num(e2, v)
        except Exception:
            continue
        if right == wrong or isinstance(right, str) or isinstance(wrong, str):
            continue
        eq = f'{to_text(substitute(e1.left, v))} = {to_text(substitute(e1.right, v))}'
        eq = re.sub(r'\((-\d+)\)x', r'\1x', eq)
        out.append((Probe(id=f'ai{i + 1}', kind='solve', expr=eq.replace(' ', ''), ask=f'Solve {eq}. What is x?'),
                    sp.nsimplify(wrong), sp.nsimplify(right)))
    return out


# ------------------------------------------------------------------ the LLM call
def propose(prev: str, cur: str, n: int) -> Optional[dict]:
    """Ask the LLM, keep the first proposal that passes every check. None when nothing passes (or no LLM)."""
    if not (settings.ai_hypotheses and settings.llm_configured):
        return None
    from tutor.phrase import _llm_json
    out = _llm_json(PROMPT.format(prev=prev, cur=cur, n0=n - 1, n1=n), Proposals)
    if not out:
        return None
    for p in out.candidates[:3]:
        kept = check(prev, cur, p)
        log.info('AI proposal %r -> %s', p.claim, 'kept' if kept else 'rejected')
        if kept and probes_for(kept):
            return kept
    return None
