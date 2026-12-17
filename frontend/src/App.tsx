import { useCallback, useEffect, useReducer, useState, type ReactNode } from 'react';
import { Camera, ClipboardCheck, FlaskConical, Keyboard, Trophy } from 'lucide-react';
import AppHeader from './components/AppHeader';
import DemoControls from './components/DemoControls';
import ErrorBanner from './components/ErrorBanner';
import EvidenceLedger from './components/EvidenceLedger';
import HomeView from './components/HomeView';
import JourneyProgress from './components/JourneyProgress';
import Maths from './components/Maths';
import PageHeader from './components/PageHeader';
import SiteFooter from './components/SiteFooter';
import StepTimeline from './components/StepTimeline';
import SummaryView from './components/SummaryView';
import Toast from './components/Toast';
import TranscriptConfirm from './components/TranscriptConfirm';
import TutorChat from './components/TutorChat';
import TypedEntry from './components/TypedEntry';
import UploadPanel from './components/UploadPanel';
import Workspace from './components/Workspace';
import { api } from './services/api';
import { initialState, reducer, type State } from './state/reducer';
import type { Persona, Topic } from './types';

type StartView = 'home' | 'upload' | 'type';

const LAB_STAGE: Record<string, string> = {
  reread: 'Checking what I read',
  diagnose: 'Finding the pattern', teach: 'Working on it', repair: 'Finishing your solution', transfer: 'New problem', teachback: 'Explain it',
};

/** Where the student is on Home → Upload → Confirm → Lab → Summary. Pure function of state. */
function journey(s: State, view: StartView): { current: number; sub?: string } {
  if (s.screen === 'start') return { current: view === 'home' ? 1 : 2 };
  if (s.screen === 'confirm') return { current: 3 };
  if (s.screen === 'workspace') return { current: 4, sub: LAB_STAGE[s.phase] };
  return { current: 5 };
}

export default function App() {
  const [state, dispatch] = useReducer(reducer, initialState);
  const [view, setView] = useState<StartView>('home');
  const [toast, setToast] = useState<string | null>(null);
  const [photo, setPhoto] = useState<string | null>(null);      // the processed attempt photo, kept in memory only
  const id = state.sessionId ?? '';

  // Every API call goes through run(): loading on, errors into the banner, Retry re-runs the same call.
  const run = useCallback(function run(fn: () => Promise<void>) {
    dispatch({ type: 'LOADING', retry: () => run(fn) });
    fn().catch((e: unknown) => dispatch({ type: 'ERROR', message: e instanceof Error ? e.message : String(e) }));
  }, []);

  const onStart = (persona: Persona, topic: Topic = 'linear') =>
    run(async () => dispatch({ type: 'START_DEMO', persona, data: await api.startDemo(persona, topic) }));
  const onTyped = (question: string, steps: string[]) =>
    run(async () => dispatch({ type: 'ANALYZED', data: await api.startTyped(question, steps) }));
  const onAnalyze = (q: File, a: File, attemptUrl: string | null) =>
    run(async () => { setPhoto(attemptUrl); dispatch({ type: 'ANALYZED', data: await api.analyze(q, a) }); });
  const onConfirm = (lines: string[], q: string) =>
    run(async () => {
      const u = await api.confirm(id, lines, q || undefined);
      dispatch({ type: 'CONFIRMED', data: u });
      if (u.phase !== 'confirm') setToast('Transcription confirmed');
    });
  const onSend = (text: string, confidence?: number) => {
    dispatch({ type: 'STUDENT_SAID', text });
    run(async () => dispatch({ type: 'TURN', data: await api.turn(id, text, confidence) }));
  };
  const onSubmitTransfer = (steps: string[], confidence?: number) => {
    dispatch({ type: 'STUDENT_SAID', text: steps.join('\n') });
    run(async () => dispatch({ type: 'TRANSFER_RESULT', data: await api.submitTransfer(id, steps, confidence) }));
  };
  const onPlayNext = () =>
    run(async () => {
      const d = await api.demoStep(id);
      dispatch({ type: 'STUDENT_SAID', text: d.student_reply, simulated: true });
      dispatch({ type: 'TURN', data: d.update });
    });
  const onRestart = () => { dispatch({ type: 'RESET' }); setView('home'); setPhoto(null); };

  // The session has ended: load the summary.
  useEffect(() => {
    if ((state.phase === 'mastered' || state.phase === 'handoff') && state.screen === 'workspace' && state.sessionId) {
      if (state.phase === 'mastered') setToast('Mastery verified');
      run(async () => dispatch({ type: 'SUMMARY', data: await api.summary(id) }));
    }
  }, [state.phase, state.screen]);                       // eslint-disable-line react-hooks/exhaustive-deps

  useEffect(() => { window.scrollTo({ top: 0, behavior: 'smooth' }); }, [state.screen, view]);

  const j = journey(state, view);
  const labels = ['Home', state.demoPersona ? 'Demo photo' : view === 'type' ? 'Type' : 'Upload', 'Confirm steps', 'Misconception Lab', 'Summary'];
  const ended = state.phase === 'mastered' || state.phase === 'handoff';
  const lastTutor = [...state.chat].reverse().find((c) => c.from === 'tutor');
  const demo = state.demoPersona && (
    <DemoControls persona={state.demoPersona} onPlayNext={onPlayNext} disabled={state.loading || ended} loading={state.loading} />
  );
  const inLab = state.screen === 'workspace';

  let content: ReactNode;
  if (state.screen === 'start' && view === 'home') {
    content = <HomeView onUpload={() => setView('upload')} onType={() => setView('type')} onStart={onStart} loading={state.loading} />;
  } else if (state.screen === 'start' && view === 'type') {
    content = (
      <>
        <PageHeader icon={Keyboard} step="Step 2 of 5" title="Type your working" subtitle="No photo needed: type the question and each line of your attempt." width="max-w-5xl" />
        <TypedEntry onSubmit={onTyped} loading={state.loading} onBack={() => setView('home')} />
      </>
    );
  } else if (state.screen === 'start') {
    content = (
      <>
        <PageHeader icon={Camera} step="Step 2 of 5" title="Upload your working" subtitle="Two photos: the question, and your attempt." width="max-w-5xl" />
        <UploadPanel onAnalyze={onAnalyze} needsRetake={state.needsRetake} retakeReason={state.retakeReason} loading={state.loading} onBack={() => setView('home')} />
      </>
    );
  } else if (state.screen === 'confirm') {
    content = (
      <>
        <PageHeader icon={ClipboardCheck} step="Step 3 of 5" title="Check what I read" subtitle="Fix anything I misread. Nothing is graded until you confirm." width="max-w-3xl" />
        <TranscriptConfirm question={state.question} steps={state.steps} questionMismatch={state.questionMismatch} photo={state.demoPersona ? null : photo}
          serverMessage={state.chat.length ? lastTutor?.text : undefined} loading={state.loading}
          onConfirm={onConfirm} onBack={onRestart} />
        {demo && <div className="mx-auto mt-4 w-full max-w-3xl">{demo}</div>}
      </>
    );
  } else if (inLab) {
    content = (
      <div className="lab-grid mx-auto flex w-full max-w-6xl flex-col lg:min-h-0 lg:flex-1">
        <div className="mb-4 flex flex-wrap items-center gap-3">
          <span aria-hidden="true" className="flex h-10 w-10 shrink-0 items-center justify-center rounded-xl bg-gradient-to-br from-indigo-500 to-violet-600 text-white shadow-md shadow-indigo-500/30">
            <FlaskConical className="h-5 w-5" />
          </span>
          <h1 className="text-2xl font-bold tracking-tight text-slate-900">Misconception Lab</h1>
          <p className="min-w-0 rounded-full border border-slate-200 bg-white/80 px-3 py-1 text-sm text-slate-600 shadow-sm">
            Question: <span className="text-slate-900"><Maths text={state.question} /></span>
          </p>
        </div>
        <div className="lg:min-h-0 lg:flex-1">
          <Workspace
            stepsKey={state.steps.map((s) => s.status).join()}
            evidenceKey={JSON.stringify(state.ledger.map((h) => [h.state, h.supports.length, h.weakens.length]))}
            steps={<StepTimeline steps={state.steps} firstError={state.firstError} selected={state.selectedStep}
              onSelect={(idx) => dispatch({ type: 'SELECT_STEP', idx })} />}
            tutor={<TutorChat chat={state.chat} move={state.move} phase={state.phase} loading={state.loading} sessionId={id}
              steps={state.steps} rung={state.rung} photo={photo} experiment={state.experiment} transferResult={state.transferResult} onSend={onSend}
              onSubmitTransfer={onSubmitTransfer} onSandboxResult={(r) => dispatch({ type: 'SANDBOX_RESULT', data: r })}
              demo={demo} />}
            evidence={<EvidenceLedger ledger={state.ledger} ledgerNote={state.ledgerNote} struggle={state.struggle} />}
          />
        </div>
      </div>
    );
  } else if (state.summary) {
    content = (
      <>
        <PageHeader icon={Trophy} step="Step 5 of 5" title="Your learning summary" subtitle="What was found, what was tried, and what to do next." width="max-w-4xl" />
        <SummaryView summary={state.summary} onRestart={onRestart} />
      </>
    );
  }

  return (
    <div className={`app-bg flex min-h-dvh flex-col ${inLab ? 'lg:h-dvh' : ''}`}>
      <a href="#main" className="sr-only focus:not-sr-only focus:absolute focus:left-2 focus:top-2 focus:z-50 focus:rounded-lg focus:bg-white focus:px-3 focus:py-2 focus:shadow">
        Skip to content
      </a>
      <AppHeader persona={state.demoPersona} canRestart={state.screen !== 'start'}
        confirmRestart={state.screen === 'confirm' || (inLab && !ended)} onRestart={onRestart}>
        <JourneyProgress current={j.current} labels={labels} subLabel={j.sub} />
      </AppHeader>
      <main id="main" key={`${state.screen}-${view}`} className={`page-enter flex-1 px-4 py-6 sm:px-6 sm:py-8 ${inLab ? 'lg:flex lg:min-h-0 lg:flex-col lg:py-5' : ''}`}>
        <ErrorBanner error={state.error} onRetry={state.lastAction}
          onDismiss={() => dispatch({ type: 'ERROR', message: '' })} />
        {content}
      </main>
      {!inLab && <SiteFooter />}
      <Toast message={toast} onDone={() => setToast(null)} />
    </div>
  );
}
