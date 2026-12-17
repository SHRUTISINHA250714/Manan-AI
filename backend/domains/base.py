"""Shared machinery for the non-linear domains (quadratics, AP, coordinate geometry, trig).

Every domain works the same way, so the tutor loop stays one loop:
  * a deterministic recogniser turns the question text into a Problem (kind + numbers);
  * the Problem has named QUANTITIES that SymPy computes (the answer, and checkable
    intermediates such as the discriminant D or a distance squared);
  * every working line is read into (label, values). A line is right when its values
    equal the quantity its label names (or, unlabelled, any quantity). Lines that are
    only a formula with letters ("a_n = a + (n - 1)d") are 'unsupported': not checked;
  * each wrong RULE predicts the quantities a student holding it would write, so the
    first wrong line can be matched, probes can discriminate between rules, and the
    simulated confused student can answer anything we ask.
Student text still goes only through verify.parse (no eval, no sympify).
"""
from __future__ import annotations

import random
import re
from dataclasses import dataclass, field
from typing import Optional, Union

import sympy as sp

from verify.parse import ALL_FUNCS, Unsupported, parse_line, parse_side, to_sympy

Number = sp.Expr
Value = Union[Number, tuple, frozenset]


# ------------------------------------------------------------------ problem
@dataclass
class Problem:
    domain: str
    kind: str
    params: dict
    text: str                                  # the question as shown to the student

    def to_dict(self) -> dict:
        return {'domain': self.domain, 'kind': self.kind, 'params': self.params, 'text': self.text}

    @staticmethod
    def from_dict(d: dict) -> 'Problem':
        return Problem(d['domain'], d['kind'], dict(d['params']), d['text'])


@dataclass
class Rule:
    id: str
    label: str                                 # shown in the evidence ledger
    concept: str                               # prerequisite concept for drills
    kinds: tuple                               # problem kinds the rule applies to
    claim: Optional[dict] = None               # sandbox claim {'claim','display','values'} or None
    error_type: str = 'rule'                   # 'rule': a misremembered rule or formula
                                               # 'method': a LOGIC error, the method does not fit the situation


@dataclass
class Reading:
    """One working line, read. kind: 'value' | 'formula' | 'unreadable'."""
    kind: str
    label: Optional[str] = None                # quantity name the line claims to be (None: unlabelled)
    values: list = field(default_factory=list)
    approx: bool = False


# ------------------------------------------------------------------ values
def _num_equal(a, b, approx: bool) -> bool:
    try:
        if sp.simplify(a - b) == 0:
            return True
        return approx and abs(float(a) - float(b)) < 0.01
    except (TypeError, ValueError):
        return False


def same_value(a: Value, b: Value, approx: bool = False) -> bool:
    if isinstance(a, tuple) or isinstance(b, tuple):
        return (isinstance(a, tuple) and isinstance(b, tuple) and len(a) == len(b)
                and all(_num_equal(x, y, approx) for x, y in zip(a, b)))
    if isinstance(a, frozenset) or isinstance(b, frozenset):
        if not (isinstance(a, frozenset) and isinstance(b, frozenset)) or len(a) != len(b):
            return False
        try:
            xa, xb = sorted(a, key=float), sorted(b, key=float)
        except TypeError:
            return False
        return all(_num_equal(x, y, approx) for x, y in zip(xa, xb))
    return _num_equal(a, b, approx)


def fmt_num(v) -> str:
    v = sp.nsimplify(v)
    s = str(v).replace('**', '^')
    return s


def fmt_value(v: Value) -> str:
    if isinstance(v, tuple):
        return '(' + ', '.join(fmt_num(x) for x in v) + ')'
    if isinstance(v, frozenset):
        return ', '.join(fmt_num(x) for x in sorted(v, key=float))
    return fmt_num(v)


def nice(v) -> str:
    """Student-friendly number: 3, -1/2, 5/2, √3/2."""
    s = re.sub(r'sqrt\((\d+)\)', r'√\1', fmt_num(v))
    return s.replace('sqrt', '√').replace('*√', '√').replace('*', '×')


def show(v) -> str:
    """Display any value: numbers via nice(), points '(3, 5)', root sets '2, 3'."""
    if isinstance(v, tuple):
        return '(' + ', '.join(nice(x) for x in v) + ')'
    if isinstance(v, frozenset):
        return ', '.join(nice(x) for x in sorted(v, key=float))
    return nice(v)


# ------------------------------------------------------------------ reading
_WORDS = re.compile(r'^\s*(=|∴|therefore|hence|so|thus|answer\s*[:=]?|ans\s*[:=]?)\s*', re.I)
_UNITS = re.compile(r'\s*(units?|sq\.?\s*units|cm|m)\s*\.?\s*$', re.I)


def unlatex(t: str) -> str:
    """What vision models sometimes return: LaTeX (\\sqrt{3}, \\frac{1}{2}, \\times) and 'deg' for degrees."""
    for _ in range(3):
        t = re.sub(r'\\frac\s*\{([^{}]*)\}\s*\{([^{}]*)\}', r'(\1)/(\2)', t)
        t = re.sub(r'\\sqrt\s*\{([^{}]*)\}', r'sqrt(\1)', t)
    t = re.sub(r'\\(times|cdot)', '*', t)
    t = re.sub(r'\\(sin|cos|tan|sqrt)', r'\1', t)
    t = t.replace('\\left', '').replace('\\right', '').replace('^\\circ', '').replace('\\circ', '')
    return re.sub(r'\s*\b(deg|degrees?)\b', '', t, flags=re.I)


def times_x(t: str) -> str:
    """'4 x 1/2' -> '4 * 1/2' where x can only mean 'times' (between a number or bracket and a number)."""
    return re.sub(r'(?<=[\d)])\s+[x×]\s+(?=[\d(√s])', ' * ', t)


def _strip(text: str) -> str:
    t = unlatex(text.strip())
    for _ in range(3):
        t = _WORDS.sub('', t)
    t = _UNITS.sub('', t).strip().rstrip('.')
    t = t.replace('≈', '=').replace('√', 'sqrt').replace('×', '*').replace('÷', '/').replace('−', '-')
    return t


def _top_comma(s: str) -> list[str]:
    out, depth, cur = [], 0, ''
    for ch in s:
        if ch in '([{':
            depth += 1
        elif ch in ')]}':
            depth -= 1
        if ch == ',' and depth == 0:
            out.append(cur)
            cur = ''
        else:
            cur += ch
    out.append(cur)
    return out


def _closing(s: str, i: int) -> int:
    depth = 0
    for j in range(i, len(s)):
        if s[j] in '([{':
            depth += 1
        elif s[j] in ')]}':
            depth -= 1
            if depth == 0:
                return j
    return -1


def number(text: str, funcs=ALL_FUNCS) -> Number:
    """A part with numbers only (and sqrt/sin/cos/tan). Raises Unsupported otherwise."""
    node = parse_side(text, allowed_vars=frozenset(), allowed_funcs=funcs)
    v = to_sympy(node)
    if v.free_symbols or v.has(sp.zoo, sp.oo, sp.nan) or not v.is_real:
        raise Unsupported('not a real number')
    return v


def eval_part(p: str, funcs=ALL_FUNCS) -> tuple[Optional[str], Optional[Value]]:
    """-> (glued label, value). 'M(3, 5)' -> ('M', (3, 5)); '3 + 36' -> (None, 39); 'a10' -> (None, None)."""
    p = p.strip()
    label = None
    m = re.match(r'^([A-Za-z][A-Za-z0-9_]*)\s*(\(.*\))$', p)
    if m and ',' in m.group(2) and not re.match(r'^(sqrt|sin|cos|tan)$', m.group(1)):
        label, p = m.group(1), m.group(2)
    if p.startswith('(') and _closing(p, 0) == len(p) - 1:
        inner = _top_comma(p[1:-1])
        if len(inner) == 2:
            try:
                return label, (number(inner[0], funcs), number(inner[1], funcs))
            except Unsupported:
                return label, None
    if len(_top_comma(p)) == 2 and not label:
        a, b = _top_comma(p)
        try:
            return None, (number(a, funcs), number(b, funcs))
        except Unsupported:
            return None, None
    try:
        return label, number(p, funcs)
    except Unsupported:
        return label, None


def read_labelled(text: str, funcs=ALL_FUNCS) -> Reading:
    """Generic line reader: 'a10 = 3 + 9 × 4 = 39', 'AB = sqrt(9 + 16) = 5', 'M = (3, 5)', '2 × 1/2'."""
    t = times_x(_strip(text))
    if not t:
        return Reading('unreadable')
    approx = bool(re.search(r'\d\.\d', t))
    label, values = None, []
    for part in t.split('='):
        part = part.strip()
        if not part:
            continue
        glued, v = eval_part(part, funcs)
        if v is None:
            if label is None:
                label = part
            continue
        if glued and label is None:
            label = glued
        values.append(v)
    if not values:
        return Reading('formula' if re.search(r'[A-Za-z]', t) else 'unreadable', label=label)
    return Reading('value', label=label, values=values, approx=approx)


def split_statements(text: str) -> list[str]:
    """'a = 3, d = 7 - 3 = 4' -> ['a = 3', 'd = 7 - 3 = 4'] (only when every comma piece has its own '=')."""
    pieces = _top_comma(text)
    if len(pieces) >= 2 and all('=' in x for x in pieces):
        return [x.strip() for x in pieces]
    return [text]


def simple_value_text(t: str) -> bool:
    """'39', '-1/2', '3sqrt(3)/2', 'sqrt(3)/2 + 1', '(3, -5/2)': yes.  '5 × 31', '3 + 36', '10/2(4 + 27)': no.
    A sum is only final when it contains a surd (it cannot be simplified further)."""
    t = t.strip().replace('√', 'sqrt').replace('−', '-')
    if t.startswith('(') and t.endswith(')') and ',' in t:
        return all(simple_value_text(x) for x in _top_comma(t[1:-1]))
    t = re.sub(r'(\d)\s*[*×]\s*sqrt', r'\1sqrt', t)
    body = re.sub(r'sqrt\s*\(\s*\d+\s*\)|sqrt\s*\d+', 'R', t).replace(' ', '')
    if re.search(r'[*×^(]', body):
        return False
    inner = body.lstrip('+-')
    return not (re.search(r'[+-]', inner) and 'R' not in body)


def label_key(label: Optional[str]) -> str:
    return re.sub(r'[\s_{}]', '', (label or '')).lower()


# ------------------------------------------------------------------ domain
class Domain:
    """Interface every domain implements. Methods take/return plain data so sessions stay JSON."""
    name = ''
    title = ''
    rules: dict[str, Rule] = {}
    drills: dict[str, list[tuple[str, str]]] = {}      # concept -> [(question, answer text)]
    root_causes: dict[str, tuple[str, str]] = {}       # concept -> (cause, activity)

    # --- recognise / describe
    def recognise(self, question: str) -> Optional[Problem]:
        raise NotImplementedError

    def ask(self, p: Problem) -> str:
        """The task as a sentence, e.g. 'Find the 10th term of the AP 3, 7, 11, ...'."""
        return p.text

    # --- truth
    def quantities(self, p: Problem) -> dict[str, Value]:
        """Named quantities; 'ans' is always the final answer."""
        raise NotImplementedError

    def answer(self, p: Problem) -> Value:
        return self.quantities(p)['ans']

    # --- reading student text
    def read_line(self, text: str, p: Problem) -> Reading:
        return read_labelled(text)

    def label_to_q(self, label: Optional[str], p: Problem) -> Optional[str]:
        """Map a written label to a quantity name; None = unlabelled/unknown (any quantity)."""
        return None

    def is_final_form(self, text: str) -> bool:
        """The line ends in a simplified value ('a10 = 39'), not an expression equal to it ('= 3 + 36')."""
        t = _strip(text)
        last = [x for x in t.split('=') if x.strip()]
        if not last:
            return False
        part = last[-1].strip()
        m = re.match(r'^[A-Za-z][A-Za-z0-9_]*\s*(\(.*\))$', part)
        return simple_value_text(m.group(1) if m else part)

    def read_answer(self, text: str, p: Problem) -> Optional[Value]:
        """A single reply value (probe or check answer)."""
        r = self.read_line(text, p)
        if r.kind != 'value':
            return None
        return r.values[-1]

    # --- wrong rules
    def rule_quantities(self, rule_id: str, p: Problem) -> dict[str, list[Value]]:
        """What a student holding the rule writes: quantity -> candidate values (first = most typical).
        Empty dict when the rule does not apply or gives the right answer for this problem."""
        raise NotImplementedError

    def instance(self, kind: str, idx: int) -> Problem:
        """A deterministic fresh problem of the same kind (idx selects one)."""
        raise NotImplementedError

    def worked(self, p: Problem) -> list[str]:
        raise NotImplementedError

    def representation(self, p: Problem, rule_id: Optional[str]) -> dict:
        raise NotImplementedError

    def teachback(self, kind: str, rule_id: Optional[str]) -> tuple[str, str]:
        """(statement to explain, tokens that a full explanation mentions)."""
        raise NotImplementedError

    def correct_lines(self, p: Problem) -> list[str]:
        """Correct working for p (the quick simulated student, and worked examples)."""
        return self.worked(p)

    def reasons(self, p: Problem) -> list[str]:
        """One reason per line of worked(p), shown with the full worked solution."""
        raise NotImplementedError

    def solution_steps(self, p: Problem) -> list[tuple[str, str]]:
        lines, why = self.worked(p), self.reasons(p)
        assert len(lines) == len(why), (p, lines, why)
        return list(zip(lines, why))

    def buggy_lines(self, p: Problem, rule_id: str) -> list[str]:
        """Working as a student holding the rule would write it (the confused simulated student)."""
        q = self.rule_quantities(rule_id, p)
        ans = q.get('ans') or q.get('x')
        return [f'= {fmt_value(ans[0])}'] if ans else self.worked(p)

    def secrets(self, p: Problem) -> list[str]:
        """Strings the leak guard looks for while this problem is open."""
        a = self.answer(p)
        if isinstance(a, tuple):
            return [fmt_value(a)]
        if isinstance(a, frozenset):
            return [f'x={fmt_num(v)}' for v in a]
        return [f'={fmt_num(a)}', f'is{fmt_num(a)}', f'equals{fmt_num(a)}']

    # --- helpers shared by subclasses
    def predicted_answer(self, rule_id: str, p: Problem) -> Value:
        if rule_id in self.rules:
            q = self.rule_quantities(rule_id, p)
            for key in ('ans', 'x'):
                if q.get(key):
                    return q[key][0]
        return self.answer(p)

    def applies(self, rule_id: str, p: Problem) -> bool:
        return rule_id in self.rules and p.kind in self.rules[rule_id].kinds and bool(self.rule_quantities(rule_id, p))


def rng_for(*parts) -> random.Random:
    return random.Random(':'.join(str(x) for x in parts))


__all__ = ['Problem', 'Rule', 'Reading', 'Domain', 'same_value', 'fmt_value', 'fmt_num', 'nice', 'number',
           'read_labelled', 'eval_part', 'split_statements', 'label_key', 'rng_for', 'parse_line', 'to_sympy', 'Unsupported']
