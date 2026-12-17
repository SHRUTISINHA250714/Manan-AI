"""Six-node knowledge graph. Drives the prerequisite drill only; there is no graph screen."""
from __future__ import annotations

GRAPH: dict[str, list[str]] = {
    'multiplication': [],
    'signs_integers': [],
    'grouping': ['multiplication'],
    'distributive_property': ['multiplication', 'grouping'],
    'algebraic_expansion': ['distributive_property', 'signs_integers'],
    'linear_equations': ['algebraic_expansion'],
}

BUG_TO_CONCEPT: dict[str, str] = {
    'dist_first_only': 'distributive_property',
    'dist_sign_lost': 'signs_integers',
    'minus_bracket': 'signs_integers',
    'transpose_no_flip': 'signs_integers',
    'one_side_only': 'signs_integers',
    'divide_one_term': 'distributive_property',   # dividing a sum distributes over every term
    'combine_unlike': 'grouping',
}

# (question, answer, kind) — kind 'value' compares numbers, 'simplify' needs a collected expression.
DRILLS: dict[str, list[tuple[str, str, str]]] = {
    'multiplication': [('What is 3 x 5?', '15', 'value'), ('What is 4 x 7?', '28', 'value')],
    'signs_integers': [('What is -(-3)?', '3', 'value'), ('What is -(4)?', '-4', 'value')],
    'grouping': [('Simplify (x+2)+(x+2)+(x+2)', '3x+6', 'simplify')],
}


def drills_for(concept: str) -> list[tuple[str, str, str, str]]:
    """Drills for the concept's direct prerequisites, in order (one level only: TC20 not built).
    A leaf concept drills itself. Returns (drill_concept, question, answer, kind)."""
    prereqs = GRAPH.get(concept) or [concept]
    out = [(p, q, a, k) for p in prereqs for (q, a, k) in DRILLS.get(p, [])]
    return out


ROOT_CAUSE = {
    'grouping': ('multiplication is secure but the student does not yet read brackets as grouping',
                 'physically group objects in twos and count them with a teacher, then write the grouping as a bracket'),
    'multiplication': ('multiplication facts are not yet secure',
                       'times-table practice with arrays of counters before returning to brackets'),
    'signs_integers': ('integer signs are not yet secure',
                       'number-line walks for adding and subtracting negatives, then signed brackets'),
    None: ('the prerequisite drills were passed, so the gap is specific to this rule',
           'two worked examples side by side, with the student explaining each line aloud to a teacher'),
}


def root_cause(drill_results: list[dict]) -> tuple[str, str]:
    failed = [d['concept'] for d in drill_results if not d['passed']]
    for c in ('multiplication', 'signs_integers', 'grouping'):
        if c in failed:
            return ROOT_CAUSE[c]
    return ROOT_CAUSE[None]
