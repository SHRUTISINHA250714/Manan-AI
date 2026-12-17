"""Security rule: student text never reaches eval/sympify/parse_expr; whitelist enforced."""
import pathlib

import pytest

from verify.parse import ParseError, Unsupported, line_text, parse_line, parse_side

BACKEND = pathlib.Path(__file__).resolve().parent.parent


@pytest.mark.parametrize('bad', [
    '__import__("os").system("ls")', 'exec(1)', 'lambda: 1', 'x.__class__', 'a+b', '1e9', 'x;1',
    'x==2', '2(x+3)=14=3', '', '   ', 'x' * 200, '(' * 12 + 'x' + ')' * 12, '9^9^9^9', 'x^99', '2^-1',
    '1234567890123', 'x$2', 'sin(x)',
])
def test_rejects_unsafe_or_unsupported(bad):
    with pytest.raises(Unsupported):
        parse_line(bad)


def test_parse_error_is_subclass_of_unsupported():
    assert issubclass(ParseError, Unsupported)


@pytest.mark.parametrize('src,expected', [
    ('2(x+3)=14', '2(x + 3) = 14'), ('2x+3', '2x + 3'), ('3(x-2)', '3(x - 2)'), ('-(x+3)', '-(x + 3)'),
    ('10-(x+3)', '10 - (x + 3)'), ('2×(x+3) = 14', '2(x + 3) = 14'), ('X−3', 'x - 3'), ('x/2+3=4', 'x/2 + 3 = 4'), ('x=5.5', 'x = 5.5'),
    ('2*3', '2*3'), ('(x+1)(x+2)', '(x + 1)(x + 2)'), ('5.5', '5.5'),
])
def test_normalises_and_round_trips(src, expected):
    text = line_text(parse_line(src))
    assert text == expected
    assert parse_line(text) == parse_line(expected)            # printed text parses back


def test_no_eval_path_in_source():
    for f in BACKEND.rglob('*.py'):
        if 'tests' in f.parts or '.venv' in f.parts:
            continue
        src = f.read_text()
        for banned in ('eval(', 'exec(', 'sympify(', 'parse_expr(', 'S(text', 'sp.S('):
            assert banned not in src, f'{banned} found in {f}'


def test_sandbox_variables_only_when_allowed():
    from verify.parse import SANDBOX_VARS
    parse_side('a(b+c)', SANDBOX_VARS)
    with pytest.raises(ParseError):
        parse_side('a(b+c)')
