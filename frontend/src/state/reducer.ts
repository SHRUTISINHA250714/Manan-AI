import type {
  ChatItem, Experiment, Hypothesis, Move, Persona, Phase, SandboxResponse, StartResponse, Step, Summary,
  TransferResult, Update,
} from '../types';

export type Screen = 'start' | 'confirm' | 'workspace' | 'summary';

export interface State {
  screen: Screen;
  sessionId: string | null;
  question: string;
  phase: Phase;
  steps: Step[];
  firstError: number | null;
  ledger: Hypothesis[];
  ledgerNote: string;
  move: Move | null;
  chat: ChatItem[];
  rung: number;
  struggle: number;
  questionMismatch: boolean;
  needsRetake: boolean;
  retakeReason: string;
  experiment: Experiment | null;       // the probe just answered (deviation: not in the PDF's state list)
  sandbox: SandboxResponse | null;
  transferResult: TransferResult | null;
  summary: Summary | null;
  demoPersona: Persona | null;
  selectedStep: number | null;
  loading: boolean;
  error: string | null;
  lastAction: (() => void) | null;     // re-run on Retry
}

export const initialState: State = {
  screen: 'start', sessionId: null, question: '', phase: 'confirm', steps: [], firstError: null,
  ledger: [], ledgerNote: '', move: null, chat: [], rung: 0, struggle: 0, questionMismatch: false,
  needsRetake: false, retakeReason: '', experiment: null, sandbox: null, transferResult: null, summary: null, demoPersona: null,
  selectedStep: null, loading: false, error: null, lastAction: null,
};

export type Action =
  | { type: 'LOADING'; retry: () => void }
  | { type: 'START_DEMO'; persona: Persona; data: StartResponse }
  | { type: 'ANALYZED'; data: StartResponse }
  | { type: 'CONFIRMED'; data: Update }
  | { type: 'STUDENT_SAID'; text: string; simulated?: boolean }
  | { type: 'TURN'; data: Update }
  | { type: 'SANDBOX_RESULT'; data: SandboxResponse }
  | { type: 'TRANSFER_RESULT'; data: Update }
  | { type: 'SUMMARY'; data: Summary }
  | { type: 'SELECT_STEP'; idx: number | null }
  | { type: 'ERROR'; message: string }
  | { type: 'RESET' };

function applyUpdate(s: State, u: Update): State {
  const ended = u.phase === 'mastered' || u.phase === 'handoff';
  return {
    ...s,
    sessionId: u.session_id, phase: u.phase, steps: u.steps, firstError: u.first_error,
    ledger: u.ledger, ledgerNote: u.ledger_note, move: u.move, rung: u.rung, struggle: u.struggle,
    questionMismatch: u.question_mismatch, experiment: u.last_experiment ?? null,
    transferResult: u.transfer_result ?? s.transferResult,
    chat: u.message ? [...s.chat, { from: 'tutor', text: u.message }] : s.chat,
    screen: u.phase === 'confirm' ? 'confirm' : ended ? s.screen : 'workspace',
    loading: false, error: null,
  };
}

export function reducer(s: State, a: Action): State {
  switch (a.type) {
    case 'LOADING':
      return { ...s, loading: true, error: null, lastAction: a.retry };
    case 'START_DEMO':
      return { ...initialState, screen: 'confirm', demoPersona: a.persona, sessionId: a.data.session_id,
               question: a.data.question, steps: a.data.steps };
    case 'ANALYZED':
      return a.data.needs_retake
        ? { ...s, loading: false, needsRetake: true, retakeReason: a.data.retake_reason ?? '' }
        : { ...initialState, screen: 'confirm', sessionId: a.data.session_id, question: a.data.question,
            steps: a.data.steps };
    case 'CONFIRMED':
    case 'TURN':
    case 'TRANSFER_RESULT':
      return applyUpdate(s, a.data);
    case 'STUDENT_SAID':
      return { ...s, chat: [...s.chat, { from: 'student', text: a.text, simulated: a.simulated }] };
    case 'SANDBOX_RESULT':
      return { ...s, sandbox: a.data, loading: false };
    case 'SUMMARY':
      return { ...s, summary: a.data, screen: 'summary', loading: false };
    case 'SELECT_STEP':
      return { ...s, selectedStep: a.idx };
    case 'ERROR':
      return { ...s, loading: false, error: a.message };
    case 'RESET':
      return initialState;
  }
}
