import type {
  DemoStepResponse, Persona, SandboxResponse, StartResponse, Summary, Topic, TopicInfo, Update,
} from '../types';

const BASE = '/api';

async function handle<T>(res: Response): Promise<T> {
  if (!res.ok) {
    let detail = res.statusText;
    try { detail = (await res.json()).detail ?? detail; } catch { /* not JSON */ }
    throw new Error(typeof detail === 'string' ? detail : JSON.stringify(detail));
  }
  return res.json() as Promise<T>;
}

async function post<T>(path: string, body: unknown): Promise<T> {
  return handle<T>(await fetch(BASE + path, {
    method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body),
  }));
}

async function get<T>(path: string): Promise<T> {
  return handle<T>(await fetch(BASE + path));
}

export const api = {
  health: () => get<{ status: string; demo_mode: boolean; llm_configured: boolean }>('/health'),
  startDemo: (persona: Persona, topic: Topic = 'linear') => post<StartResponse>('/demo/start', { persona, topic }),
  startTyped: (question: string, steps: string[]) => post<StartResponse>('/start', { question, steps }),
  topics: () => get<TopicInfo[]>('/topics'),
  analyze: async (question: File, attempt: File) => {
    const fd = new FormData();
    fd.append('question_image', question);
    fd.append('attempt_image', attempt);
    return handle<StartResponse>(await fetch(BASE + '/analyze', { method: 'POST', body: fd }));
  },
  confirm: (session_id: string, steps: string[], question?: string) =>
    post<Update>('/confirm', { session_id, steps, question }),
  turn: (session_id: string, text: string, confidence?: number) =>
    post<Update>('/turn', { session_id, text, confidence }),
  demoStep: (session_id: string) => post<DemoStepResponse>('/demo/step', { session_id }),
  sandbox: (session_id: string, claim: string, values: Record<string, number>) =>
    post<SandboxResponse>('/sandbox', { session_id, claim, values }),
  submitTransfer: (session_id: string, steps: string[], confidence?: number) =>
    post<Update>('/transfer/submit', { session_id, steps, confidence }),
  summary: (session_id: string) => get<Summary>(`/summary/${session_id}`),
};
