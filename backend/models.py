"""Pydantic models shared by every backend module.

Field names here are the contract. frontend/src/types.ts mirrors the PUBLIC
view of these models; never rename a field in one place only.
"""
from __future__ import annotations

from typing import Literal, Optional

from pydantic import BaseModel, Field

StepStatus = Literal['correct', 'first_error', 'consequential', 'later_error',
                     'uncertain', 'unsupported']
Phase = Literal['confirm', 'diagnose', 'teach', 'repair', 'reread', 'transfer', 'teachback',
                'mastered', 'handoff']
HypState = Literal['open', 'leaning', 'supported', 'weakened', 'ruled_out']
MoveType = Literal['probe', 'locate', 'counterexample', 'representation',
                   'prerequisite', 'faded_example', 'repair', 'misread', 'transfer', 'teachback',
                   'handoff']
Rung = Literal['counterexample', 'representation', 'prerequisite', 'faded_example']
LADDER: list[str] = ['counterexample', 'representation', 'prerequisite', 'faded_example']


class Step(BaseModel):
    idx: int
    text: str                      # normalised, e.g. '2(x+3)=14'
    latex: str = ''
    confidence: float = 1.0        # from the vision model; 1.0 for typed/cached input
    status: StepStatus = 'uncertain'
    box: Optional[list[int]] = None  # where the line is in the attempt photo [ymin, xmin, ymax, xmax], 0..1000
    alt: str = ''                  # a second reading of the photo that differs from `text`


class Hypothesis(BaseModel):
    id: str                        # a bug id, or 'slip', or 'prerequisite'
    label: str
    source: Literal['bug_match', 'baseline', 'ai_proposed']
    state: HypState = 'open'
    supports: list[str] = []
    weakens: list[str] = []
    uncertainty: Literal['high', 'medium', 'low'] = 'high'
    probe_hits: int = 0            # observations that matched this hypothesis' prediction
    probe_misses: int = 0          # observations that contradicted it
    error_type: str = ''           # calculation | rule | method (logic) | basics: filled when sent


class CheckItem(BaseModel):
    """A gradable task. SERVER ONLY: `answer` must never reach the client."""
    kind: Literal['expand', 'simplify', 'solve', 'value', 'locate', 'drill']
    ask: str                       # shown to the student
    target: str                    # expression/equation the task is about (shown)
    answer: str                    # canonical answer text (hidden)


class Move(BaseModel):
    type: MoveType
    payload: dict = {}             # shown to the student
    check: Optional[CheckItem] = None   # server only


class PublicMove(BaseModel):
    type: MoveType
    payload: dict = {}


class Session(BaseModel):
    id: str
    persona: Optional[Literal['quick', 'confused']] = None
    domain: str = 'linear'             # 'linear' | 'quadratic' | 'ap' | 'coord' | 'trig'
    problem: Optional[dict] = None     # recognised problem for non-linear domains (kind + numbers)
    question: str
    steps: list[Step]
    first_error: Optional[int] = None
    concept: str = 'distributive_property'
    hypotheses: list[Hypothesis] = []
    ledger_note: str = ''          # e.g. 'no known pattern'
    target_bug: Optional[str] = None
    phase: Phase = 'confirm'
    rung: int = 0
    fails_on_rung: int = 0
    failed_rungs: list[str] = []
    locate_fails: int = 0
    struggle: int = 0
    transfer_fails: int = 0
    answer_revealed: bool = False
    mastered: bool = False
    asked_probes: list[str] = []
    drill_index: int = 0
    drill_results: list[dict] = []     # {'concept', 'ask', 'passed'}
    rung_history: list[dict] = []      # {'rung', 'item', 'reply', 'result'}
    bug_hits: list[dict] = []          # {'where', 'bug_id'}  (Mistake DNA, session only)
    teachback: Optional[dict] = None
    transfer_attempts: list[dict] = []
    confidence: list[dict] = []
    log: list[dict] = []
    pending_move: Optional[Move] = None
    ai_rule: Optional[dict] = None       # a wrong rule proposed by the LLM and verified by SymPy (server only)
    misread_checked: bool = False      # the 'did I read line N right?' question has been asked
    misread_ok: bool = False
    experiments: int = 0
    last_experiment: Optional[dict] = None
    pending_preds: dict[str, str] = {}  # server only: hypothesis id -> predicted value (str)
    twin: Optional[dict] = None        # server only: {'text', 'solution'}
    correct_step: str = ''             # server only, used by the leak guard
    correct_final: str = ''            # server only
    # finishing the student's own solution (tutor/repair.py)
    original_steps: list[str] = []     # the working exactly as confirmed
    repair_lines: list[str] = []       # the student's own lines that check out so far
    repair_complete: bool = False
    corrected_solution: list[str] = [] # the finished, fully checked solution, written by the student
    taught_rules: list[str] = []       # rules already taught: a repeat gets a short reminder first
    past_errors: list[dict] = []       # every mistake worked on, in order
    reminder_line: Optional[int] = None
    repair_idk: int = 0
    solution_shown: bool = False       # the worked solution was shown (never counts as mastery)
    created: float = 0.0


SERVER_ONLY_FIELDS = {'correct_step', 'correct_final', 'twin', 'pending_preds', 'pending_move'}


# ---------- request bodies ----------
class DemoStartReq(BaseModel):
    persona: Literal['quick', 'confused']
    topic: Literal['linear', 'quadratic', 'ap', 'coord', 'trig', 'interest', 'word'] = 'linear'


class TypedStartReq(BaseModel):
    question: str = Field(min_length=1, max_length=120)
    steps: list[str] = Field(min_length=1, max_length=20)


class ConfirmReq(BaseModel):
    session_id: str = Field(max_length=64)
    steps: list[str] = Field(min_length=1, max_length=20)
    question: Optional[str] = Field(default=None, max_length=120)


class TurnReq(BaseModel):
    session_id: str = Field(max_length=64)
    text: str = Field(default='', max_length=500)
    confidence: Optional[int] = Field(default=None, ge=1, le=5)


class SessionReq(BaseModel):
    session_id: str = Field(max_length=64)


class SandboxReq(BaseModel):
    session_id: str = Field(max_length=64)
    claim: str = Field(max_length=80)
    values: dict[str, int]


class TransferReq(BaseModel):
    session_id: str = Field(max_length=64)
    steps: list[str] = Field(min_length=1, max_length=15)
    confidence: Optional[int] = Field(default=None, ge=1, le=5)


# ---------- responses ----------
class TransferResult(BaseModel):
    valid_steps: bool
    final_correct: bool
    mastered: bool
    statuses: list[StepStatus]
    first_error: Optional[int]


class Update(BaseModel):
    """Returned by /confirm, /turn, /transfer/submit and inside /demo/step."""
    session_id: str
    phase: Phase
    steps: list[Step]
    first_error: Optional[int]
    ledger: list[Hypothesis]
    ledger_note: str = ''
    move: Optional[PublicMove]
    message: str
    struggle: int
    rung: int
    question_mismatch: bool = False
    transfer_result: Optional[TransferResult] = None
    last_experiment: Optional[dict] = None   # the probe just answered: what each explanation predicted


class StartResponse(BaseModel):
    session_id: str
    question: str
    steps: list[Step]
    needs_retake: bool = False
    retake_reason: str = ''
    phase: Phase = 'confirm'
    simulated: bool = False
    domain: str = 'linear'


class DemoStepResponse(BaseModel):
    student_reply: str
    simulated: bool = True
    update: Update


class SandboxResponse(BaseModel):
    left: str
    right: str
    equal: bool
    left_work: str
    right_work: str
    message: str
