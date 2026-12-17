// Mirrors the PUBLIC view of backend/models.py. Never add server-only fields
// (check, answer, correct_step, correct_final, twin, pending_preds) here.

export type StepStatus =
  | 'correct' | 'first_error' | 'consequential' | 'later_error' | 'uncertain' | 'unsupported';
export type Phase =
  | 'confirm' | 'reread' | 'diagnose' | 'teach' | 'repair' | 'transfer' | 'teachback' | 'mastered' | 'handoff';
export type HypState = 'open' | 'leaning' | 'supported' | 'weakened' | 'ruled_out';
export type MoveType =
  | 'probe' | 'locate' | 'counterexample' | 'representation' | 'prerequisite'
  | 'faded_example' | 'repair' | 'misread' | 'transfer' | 'teachback' | 'handoff';
export type Persona = 'quick' | 'confused';
export type Topic = 'linear' | 'quadratic' | 'ap' | 'coord' | 'trig' | 'interest' | 'word';
/** calculation: right method, a number went wrong. rule: a misremembered rule or formula.
 *  method: a LOGIC error, right numbers for a method that does not fit the situation. */
export type ErrorType = 'calculation' | 'rule' | 'method' | 'basics' | '';
export interface TopicInfo { id: Topic; title: string; question: string; sample: string[] }

/** box: where the line is in the attempt photo, [ymin, xmin, ymax, xmax] in 0..1000. alt: a second reading that differs. */
export interface Step {
  idx: number; text: string; latex: string; confidence: number; status: StepStatus;
  box?: number[] | null; alt?: string;
}

/** A probe the student has ALREADY answered: what each explanation predicted, and which one matched. */
export interface Experiment {
  n: number; ask: string; reply: string;
  results: { id: string; label: string; predicted: string; match: boolean }[];
}

export interface Hypothesis {
  id: string; label: string; source: 'bug_match' | 'baseline' | 'ai_proposed';
  state: HypState; supports: string[]; weakens: string[];
  uncertainty: 'high' | 'medium' | 'low'; probe_hits: number; probe_misses: number;
  error_type?: ErrorType;
}

export interface Move { type: MoveType; payload: Record<string, any> }

export interface TransferResult {
  valid_steps: boolean; final_correct: boolean; mastered: boolean;
  statuses: StepStatus[]; first_error: number | null;
}

/** Returned by /confirm, /turn, /transfer/submit and inside /demo/step. */
export interface Update {
  session_id: string; phase: Phase; steps: Step[]; first_error: number | null;
  ledger: Hypothesis[]; ledger_note: string; move: Move | null; message: string;
  struggle: number; rung: number; question_mismatch: boolean;
  transfer_result: TransferResult | null;
  last_experiment?: Experiment | null;
}
/** The PDF's TurnResponse is the subset of Update that /turn always fills. */
export type TurnResponse = Update;

export interface StartResponse {
  session_id: string; question: string; steps: Step[];
  needs_retake: boolean; retake_reason?: string; phase: Phase; simulated: boolean; domain: string;
}

export interface DemoStepResponse { student_reply: string; simulated: true; update: Update }

export interface SandboxResponse {
  left: string; right: string; equal: boolean; left_work: string; right_work: string; message: string;
}

export interface MissionItem { stage: 'recognise' | 'apply' | 'transfer'; ask: string; answer: string }

export interface Summary {
  session_id: string; outcome: 'mastered' | 'handoff' | 'in_progress'; simulated: boolean;
  question: string; first_error: number | null; misconception: Hypothesis | null;
  evidence: Hypothesis[]; transfer: (TransferResult & { problem: string; steps: string[] })[];
  teachback: { explanation: string; mentions_every_term: boolean; gives_a_reason: boolean } | null;
  mission: MissionItem[]; pattern: string | null; confidence_flags: string[];
  teacher_note: string | null; handoff_sentence: string | null;
  domain?: string; original_steps: string[]; corrected_solution: string[]; partial_solution: string[];
  repair_complete: boolean; errors: FoundError[]; solution_available: boolean; solution_shown: boolean;
}

export interface FoundError { line: number; text: string; rules: string[]; labels: string[]; type?: ErrorType }
export interface WorkedStep { line: string; reason: string }
export interface SolutionResponse { steps: WorkedStep[]; note: string }

export interface ChatItem { from: 'tutor' | 'student'; text: string; simulated?: boolean }
