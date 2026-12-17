"""Restricted parser for student algebra.

SECURITY: student text is NEVER passed to eval, sympify or parse_expr
(parse_expr calls eval internally). This module tokenises against a strict
whitelist, parses with a small recursive-descent grammar into our own AST, and
only then builds SymPy objects from the AST. Size limits stop resource
exhaustion (e.g. 9^9^9^9).

Grammar (implicit multiplication allowed: 2x, 2(x+3), (x+1)(x+2)):
    line   := expr ['=' expr]
    expr   := term (('+' | '-') term)*
    term   := unary (('*' | '/' | <implicit>) unary)*
    unary  := ('-' | '+') unary | power
    power  := atom ['^' INT]
    atom   := NUMBER | VAR | FUNC atom | '(' expr ')'

FUNC (sqrt, sin, cos, tan) is accepted only when the caller passes allowed_funcs.
The default is none, so linear-equation parsing is exactly as before. Trig angles
are in degrees, as in Class 10.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from fractions import Fraction
from typing import Optional, Union

import sympy as sp

MAX_LEN = 120        # characters per line after normalisation
MAX_DEPTH = 8        # bracket nesting
MAX_POW = 3          # largest exponent accepted
MAX_DIGITS = 9       # digits per number literal
X = sp.Symbol('x')
DEFAULT_VARS = frozenset({'x'})
SANDBOX_VARS = frozenset({'a', 'b', 'c', 'x'})
NO_FUNCS: frozenset = frozenset()
ALL_FUNCS = frozenset({'sqrt', 'sin', 'cos', 'tan'})


class Unsupported(Exception):
    """Valid input that is outside the supported mathematics (e.g. division by x)."""


class ParseError(Unsupported):
    """Unreadable input: characters outside the whitelist or broken syntax."""


# ----------------------------------------------------------------- AST
@dataclass(frozen=True)
class Num:
    value: Fraction
    raw: str = field(default='', compare=False)   # as written ('5.5'), display only


@dataclass(frozen=True)
class Var:
    name: str


@dataclass(frozen=True)
class Neg:
    arg: 'Node'


@dataclass(frozen=True)
class Sum:
    terms: tuple


@dataclass(frozen=True)
class Prod:
    factors: tuple


@dataclass(frozen=True)
class Div:
    num: 'Node'
    den: 'Node'


@dataclass(frozen=True)
class Pow:
    base: 'Node'
    exp: int


@dataclass(frozen=True)
class Func:
    name: str                 # 'sqrt' | 'sin' | 'cos' | 'tan'  (trig in degrees)
    arg: 'Node'


Node = Union[Num, Var, Neg, Sum, Prod, Div, Pow, Func]


@dataclass(frozen=True)
class Line:
    kind: str                 # 'expr' | 'eq'
    left: Node
    right: Optional[Node] = None


# ----------------------------------------------------------- normalise
_REPLACE = [('**', '^'), ('×', '*'), ('·', '*'), ('⋅', '*'), ('÷', '/'), ('−', '-'),
            ('–', '-'), ('—', '-'), ('X', 'x'), ('[', '('), (']', ')'),
            ('{', '('), ('}', ')'), (':', '/'), ('²', '^2'), ('³', '^3'), ('√', 'sqrt'), ('°', '')]


def normalise(text: str) -> str:
    s = text.strip()
    for a, b in _REPLACE:
        s = s.replace(a, b)
    s = re.sub(r'\s+', '', s)
    # sin^2 30 / sin²30  ->  (sin30)^2   (textbook notation for a squared trig value)
    return re.sub(r'(sin|cos|tan)\^(\d)(\d+(?:\.\d+)?|\([^()]*\))', r'(\1\3)^\2', s)


# ----------------------------------------------------------- tokenise
_TOKEN = re.compile(r'(\d+(?:\.\d+)?)|(sqrt|sin|cos|tan)|([a-z])|([-+*/^()=])')


def tokenize(s: str, allowed_vars=DEFAULT_VARS, allowed_funcs=NO_FUNCS) -> list[tuple[str, str]]:
    if not s:
        raise ParseError('empty line')
    if len(s) > MAX_LEN:
        raise ParseError('line too long')
    out, pos = [], 0
    while pos < len(s):
        m = _TOKEN.match(s, pos)
        if not m:
            raise ParseError(f'character {s[pos]!r} is not allowed')
        num, func, var, op = m.groups()
        if func is not None and func not in allowed_funcs:
            raise ParseError(f'{func!r} is not supported here')
        if func is not None:
            out.append(('func', func))
        elif num is not None:
            if len(num.replace('.', '')) > MAX_DIGITS:
                raise ParseError('number too long')
            out.append(('num', num))
        elif var is not None:
            if var not in allowed_vars:
                raise ParseError(f'letter {var!r} is not allowed')
            out.append(('var', var))
        else:
            out.append(('op', op))
        pos = m.end()
    return out


# ------------------------------------------------------------- parser
class _Parser:
    def __init__(self, tokens):
        self.t, self.i, self.depth = tokens, 0, 0

    def peek(self):
        return self.t[self.i] if self.i < len(self.t) else (None, None)

    def take(self, value=None):
        tok = self.peek()
        if tok[0] is None or (value is not None and tok[1] != value):
            raise ParseError('unexpected end or symbol')
        self.i += 1
        return tok

    def expr(self) -> Node:
        terms = [self.term()]
        while self.peek() in (('op', '+'), ('op', '-')):
            op = self.take()[1]
            t = self.term()
            terms.append(t if op == '+' else Neg(t))
        return terms[0] if len(terms) == 1 else Sum(tuple(terms))

    def term(self) -> Node:
        node = self.unary()
        while True:
            kind, val = self.peek()
            if (kind, val) == ('op', '*'):
                self.take()
                node = _mul(node, self.unary())
            elif (kind, val) == ('op', '/'):
                self.take()
                node = Div(node, self.unary())
            elif kind in ('num', 'var', 'func') or (kind, val) == ('op', '('):
                node = _mul(node, self.unary())          # implicit multiplication
            else:
                return node

    def unary(self) -> Node:
        if self.peek() == ('op', '-'):
            self.take()
            return Neg(self.unary())
        if self.peek() == ('op', '+'):
            self.take()
            return self.unary()
        return self.power()

    def power(self) -> Node:
        base = self.atom()
        if self.peek() == ('op', '^'):
            self.take()
            kind, val = self.take()
            if kind != 'num' or '.' in val or int(val) > MAX_POW:
                raise Unsupported(f'only whole-number powers up to {MAX_POW}')
            return Pow(base, int(val))
        return base

    def atom(self) -> Node:
        kind, val = self.take()
        if kind == 'num':
            return Num(Fraction(val), raw=val)
        if kind == 'var':
            return Var(val)
        if kind == 'func':
            self.depth += 1
            if self.depth > MAX_DEPTH:
                raise ParseError('too many nested brackets')
            arg = self.atom()                  # sin30, sqrt(9+16): the argument is one atom
            self.depth -= 1
            return Func(val, arg)
        if val == '(':
            self.depth += 1
            if self.depth > MAX_DEPTH:
                raise ParseError('too many nested brackets')
            node = self.expr()
            self.take(')')
            self.depth -= 1
            return node
        raise ParseError(f'unexpected {val!r}')


def _mul(a: Node, b: Node) -> Node:
    if isinstance(a, Prod):
        return Prod(a.factors + (b,))
    return Prod((a, b))


def parse_side(text: str, allowed_vars=DEFAULT_VARS, allowed_funcs=NO_FUNCS) -> Node:
    p = _Parser(tokenize(normalise(text), allowed_vars, allowed_funcs))
    node = p.expr()
    if p.i != len(p.t):
        raise ParseError('unexpected symbol')
    return node


def parse_line(text: str, allowed_vars=DEFAULT_VARS, allowed_funcs=NO_FUNCS) -> Line:
    s = normalise(text)
    parts = s.split('=')
    if len(parts) == 1:
        return Line('expr', parse_side(parts[0], allowed_vars, allowed_funcs))
    if len(parts) == 2:
        return Line('eq', parse_side(parts[0], allowed_vars, allowed_funcs),
                    parse_side(parts[1], allowed_vars, allowed_funcs))
    raise ParseError('more than one =')


# ------------------------------------------------------------ to SymPy
def to_sympy(node: Node) -> sp.Expr:
    if isinstance(node, Num):
        return sp.Rational(node.value.numerator, node.value.denominator)
    if isinstance(node, Var):
        return sp.Symbol(node.name)
    if isinstance(node, Neg):
        return -to_sympy(node.arg)
    if isinstance(node, Sum):
        return sp.Add(*[to_sympy(t) for t in node.terms])
    if isinstance(node, Prod):
        return sp.Mul(*[to_sympy(f) for f in node.factors])
    if isinstance(node, Div):
        den = to_sympy(node.den)
        if den.free_symbols:
            raise Unsupported('division by an expression containing a variable')
        if den == 0:
            raise Unsupported('division by zero')
        return to_sympy(node.num) / den
    if isinstance(node, Pow):
        return to_sympy(node.base) ** node.exp
    if isinstance(node, Func):
        arg = to_sympy(node.arg)
        if node.name == 'sqrt':
            if arg.is_number and arg < 0:
                raise Unsupported('square root of a negative number')
            return sp.sqrt(arg)
        if arg.free_symbols:
            raise Unsupported('trig of an expression containing a variable')
        rad = arg * sp.pi / 180                      # Class 10 trig is in degrees
        return {'sin': sp.sin, 'cos': sp.cos, 'tan': sp.tan}[node.name](rad)
    raise Unsupported('unknown node')


# ------------------------------------------------------------- display
def _num_text(v: Fraction) -> str:
    return str(v.numerator) if v.denominator == 1 else f'{v.numerator}/{v.denominator}'


def to_text(node: Node) -> str:
    """Human-readable text that this parser can read back (round-trip safe)."""
    if isinstance(node, Num):
        return node.raw or _num_text(node.value)
    if isinstance(node, Var):
        return node.name
    if isinstance(node, Neg):
        inner = node.arg
        s = to_text(inner)
        return f'-({s})' if isinstance(inner, (Sum, Neg)) or s.startswith('-') else f'-{s}'
    if isinstance(node, Sum):
        out = to_text(node.terms[0])
        if isinstance(node.terms[0], Sum):
            out = f'({out})'
        for t in node.terms[1:]:
            if isinstance(t, Neg):
                s = to_text(t.arg)
                out += f' - ({s})' if isinstance(t.arg, (Sum, Neg)) or s.startswith('-') else f' - {s}'
            elif isinstance(t, Num) and t.value < 0:
                out += f' - {_num_text(-t.value)}'
            elif isinstance(t, Sum):
                out += f' + ({to_text(t)})'
            else:
                out += f' + {to_text(t)}'
        return out
    if isinstance(node, Prod):
        parts: list[str] = []
        prev = None
        for f in node.factors:
            s = to_text(f)
            if isinstance(f, (Sum, Neg, Div)) or (isinstance(f, Num) and (f.value < 0 or '/' in s)):
                s = f'({s})'
            if prev is None:
                parts.append(s)
            elif s.startswith('(') or isinstance(f, Var) or (isinstance(f, Pow) and isinstance(f.base, Var)):
                parts.append(s)                     # juxtapose: 2x, 2(x + 3), x(x + 1)
            else:
                parts.append('*' + s)               # 3*4 must never print as 34
            prev = f
        return ''.join(parts)
    if isinstance(node, Div):
        a, b = to_text(node.num), to_text(node.den)
        if isinstance(node.num, (Sum, Neg)):
            a = f'({a})'
        if not isinstance(node.den, (Num, Var)):
            b = f'({b})'
        return f'{a}/{b}'
    if isinstance(node, Pow):
        b = to_text(node.base)
        if not isinstance(node.base, (Num, Var)):
            b = f'({b})'
        return f'{b}^{node.exp}'
    if isinstance(node, Func):
        return f'{node.name}({to_text(node.arg)})'
    raise Unsupported('unknown node')


def line_text(line: Line) -> str:
    return to_text(line.left) if line.right is None else f'{to_text(line.left)} = {to_text(line.right)}'


def to_latex(node: Node) -> str:
    if isinstance(node, Num):
        if node.raw:
            return node.raw
        v = node.value
        return str(v.numerator) if v.denominator == 1 else rf'\frac{{{v.numerator}}}{{{v.denominator}}}'
    if isinstance(node, Var):
        return node.name
    if isinstance(node, Neg):
        inner = to_latex(node.arg)
        return rf'-\left({inner}\right)' if isinstance(node.arg, (Sum, Neg)) else f'-{inner}'
    if isinstance(node, Sum):
        out = to_latex(node.terms[0])
        for t in node.terms[1:]:
            if isinstance(t, Neg):
                inner = to_latex(t.arg)
                out += rf' - \left({inner}\right)' if isinstance(t.arg, (Sum, Neg)) else f' - {inner}'
            else:
                out += f' + {to_latex(t)}'
        return out
    if isinstance(node, Prod):
        out, first = '', True
        for f in node.factors:
            s = to_latex(f)
            if isinstance(f, (Sum, Neg)):
                s = rf'\left({s}\right)'
            if not first and isinstance(f, Num):
                out += r' \times '
            out += s
            first = False
        return out
    if isinstance(node, Div):
        return rf'\frac{{{to_latex(node.num)}}}{{{to_latex(node.den)}}}'
    if isinstance(node, Pow):
        b = to_latex(node.base)
        if not isinstance(node.base, (Num, Var)):
            b = rf'\left({b}\right)'
        return f'{b}^{{{node.exp}}}'
    if isinstance(node, Func):
        inner = to_latex(node.arg)
        if node.name == 'sqrt':
            return rf'\sqrt{{{inner}}}'
        return rf'\{node.name} {inner}^\circ' if isinstance(node.arg, (Num, Var)) else rf'\{node.name}\left({inner}\right)^\circ'
    raise Unsupported('unknown node')


def line_latex(line: Line) -> str:
    return to_latex(line.left) if line.right is None else f'{to_latex(line.left)} = {to_latex(line.right)}'


def substitute(node: Node, values: dict[str, int]) -> Node:
    """Replace variables by numbers inside the AST (used to show sandbox working)."""
    if isinstance(node, Var):
        return Num(Fraction(values[node.name])) if node.name in values else node
    if isinstance(node, Neg):
        return Neg(substitute(node.arg, values))
    if isinstance(node, Sum):
        return Sum(tuple(substitute(t, values) for t in node.terms))
    if isinstance(node, Prod):
        return Prod(tuple(substitute(f, values) for f in node.factors))
    if isinstance(node, Div):
        return Div(substitute(node.num, values), substitute(node.den, values))
    if isinstance(node, Pow):
        return Pow(substitute(node.base, values), node.exp)
    if isinstance(node, Func):
        return Func(node.name, substitute(node.arg, values))
    return node


def free_vars(node: Node) -> set[str]:
    if isinstance(node, Var):
        return {node.name}
    if isinstance(node, Neg):
        return free_vars(node.arg)
    if isinstance(node, (Sum, Prod)):
        items = node.terms if isinstance(node, Sum) else node.factors
        return set().union(*(free_vars(i) for i in items))
    if isinstance(node, Div):
        return free_vars(node.num) | free_vars(node.den)
    if isinstance(node, Pow):
        return free_vars(node.base)
    if isinstance(node, Func):
        return free_vars(node.arg)
    return set()
