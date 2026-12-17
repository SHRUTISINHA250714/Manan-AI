"""How well does 'LLM proposes, SymPy disposes' explain wrong steps the rule library does NOT know?

Live Gemini, one call per case (needs GEMINI_API_KEY). Every case is a real-looking wrong step whose
misconception is not one of the 7 linear rules (checked below: the library must find nothing). For each case:
  proposed  - Gemini returned at least one candidate
  verified  - at least one candidate passed every SymPy check (tutor/hypothesize.py)
  expected  - the kept rule predicts the same wrong answers as the misconception I wrote down for the case,
              on 3 fresh probes (checked by code, not by reading)
Usage: python scripts/ai_hypothesis_eval.py
"""
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from bugs.matcher import match_bugs                       # noqa: E402
from tutor import hypothesize                             # noqa: E402
from tutor.hypothesize import Proposal, Proposals, check  # noqa: E402

# (line before, student's line, the misconception as a claim + binding, in words)
CASES = [
    ('x/2 + x/3 = 5', '2x/5 = 5', 'a/b+a/c=2a/(b+c)', {'a': 'x', 'b': '2', 'c': '3'}, 'adds tops and bottoms of fractions'),
    ('3x = 12', 'x = 12 - 3', 'ax=b => x=b-a', {'a': '3', 'b': '12'}, 'subtracts the coefficient instead of dividing'),
    ('3(2x) + 4 = 22', '5x + 4 = 22', 'a(bx)=(a+b)x', {'a': '3', 'b': '2'}, 'adds instead of multiplying'),
    ('x/3 + 2 = 5', 'x + 2 = 15', 'x/a+b=c => x+b=ac', {'a': '3', 'b': '2', 'c': '5'}, 'multiplies one term by the denominator'),
    ('-3x = 12', 'x = 4', '-ax=b => x=b/a', {'a': '3', 'b': '12'}, 'drops the minus sign when dividing'),
    ('6x = 18', 'x = 108', 'ax=b => x=ab', {'a': '6', 'b': '18'}, 'multiplies instead of dividing'),
    ('5 - 2x = 1', '3x = 1', 'a-bx=(a-b)x', {'a': '5', 'b': '2'}, 'combines a number with an x-term'),
    ('x/4 = 3', 'x = 3/4', 'x/a=b => x=b/a', {'a': '4', 'b': '3'}, 'divides instead of multiplying'),
    ('2(x - 3) = 8', '2x - 3 = 8', 'a(b-c)=ab-c', {'a': '2', 'b': 'x', 'c': '3'}, 'multiplies only the first term (minus)'),
    ('4x + 2x = 18', '8x = 18', 'ax+bx=abx', {'a': '4', 'b': '2'}, 'multiplies coefficients when adding like terms'),
    ('x/5 = 2', 'x = 7', 'x/a=b => x=b+a', {'a': '5', 'b': '2'}, 'adds instead of multiplying'),
    ('3(x + 4) = 2(x + 4)', '3 = 2', 'a=a', {}, 'cancels a factor that could be zero (no rule expected)'),
]


def same_rule(a: dict, b: dict) -> bool:
    if a.get('kind') != b.get('kind'):
        return False
    pa, pb = hypothesize.probes_for(a), hypothesize.probes_for(b)
    return bool(pa and pb) and [str(w) for _, w, _ in pa] == [str(w) for _, w, _ in pb]


n = proposed = verified = expected = 0
for prev, cur, claim, binding, words in CASES:
    known = match_bugs(prev, cur)
    if known:
        print(f'SKIP {prev} -> {cur}: the library already knows it ({[m.bug_id for m in known]})')
        continue
    n += 1
    mine = check(prev, cur, Proposal(label=words, claim=claim, binding=binding)) if binding else None
    from tutor.phrase import _llm_json
    out = _llm_json(hypothesize.PROMPT.format(prev=prev, cur=cur, n0=1, n1=2), Proposals)
    cands = out.candidates if out else []
    kept = next((k for k in (check(prev, cur, p) for p in cands[:3]) if k), None)
    proposed += bool(cands)
    verified += bool(kept)
    hit = bool(kept and mine and same_rule(kept, mine))
    expected += hit
    print(f'{prev:22} -> {cur:12} | {len(cands)} proposed | '
          + (f'kept: {kept["display"]:28} "{kept["label"]}"' if kept else 'none kept')
          + (' | MATCHES expected' if hit else ''))
    time.sleep(4)                                            # stay under the free-tier rate limit
print(f'\ncases: {n}  proposed: {proposed}  verified: {verified}  same as expected misconception: {expected}')
