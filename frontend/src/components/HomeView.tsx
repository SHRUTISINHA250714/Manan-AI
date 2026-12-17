import { useState } from 'react';
import {
  ArrowRight, BrainCircuit, Calculator, Camera, Check, CheckCircle2, EyeOff, FlaskConical, Keyboard, Lightbulb,
  Route, ScanSearch, ShieldCheck, Sparkles, X,
} from 'lucide-react';
import type { Persona, Topic } from '../types';
import { btnPrimary, btnSecondary, card, cardHover, eyebrow, gradientText } from '../ui';
import DemoPicker, { TOPICS } from './DemoPicker';
import MathBackdrop from './MathBackdrop';
import Maths from './Maths';
import Reveal from './Reveal';
import TutorAvatar from './TutorAvatar';

interface Props { onUpload: () => void; onType: () => void; onStart: (persona: Persona, topic: Topic) => void; loading: boolean }

const HOW = [
  { Icon: Camera, title: 'Show your working', body: 'Photograph the question and every line of your attempt, or type it.' },
  { Icon: ScanSearch, title: 'Find where it changed', body: 'Each line is checked against the one before it with exact maths.' },
  { Icon: FlaskConical, title: 'Test why', body: 'One question that tells a slip, a wrong rule and a wrong method apart.' },
  { Icon: Route, title: 'Fix it, finish it', body: 'You repair your own solution, then prove it on a new problem.' },
];

const KINDS = [
  { Icon: Calculator, tone: 'from-sky-500 to-indigo-500', title: 'Calculation slip', eg: '8000 × 1.21 = 9860',
    body: 'The method fits; one number went wrong.', help: 'Rewrite just that line.' },
  { Icon: BrainCircuit, tone: 'from-rose-500 to-violet-500', title: 'Rule error', eg: '2(x + 3) → 2x + 3',
    body: 'A rule or formula is misremembered.', help: 'Test the rule with numbers until it breaks.' },
  { Icon: Lightbulb, tone: 'from-amber-500 to-orange-500', title: 'Logic error', eg: 'simple interest used for compound',
    body: 'Right numbers, wrong method for the situation.', help: 'Start from the situation, not the sums.' },
];

const COMPARE = {
  them: ['Shows a finished answer', 'Explains someone else’s method', 'Never finds out which rule you believe', 'A right answer counts, however you got it'],
  us: ['Finds the first line that changed', 'Tests why with one question', 'You fix and finish your own solution', 'Mastery only on a new problem, every step checked'],
};

const STATS = [
  { n: '7', label: 'maths topics' }, { n: '34', label: 'known wrong rules' },
  { n: '4', label: 'ways to teach' }, { n: '0', label: 'answers given away' },
];

function HeroPreview() {
  const lines = [
    { t: '2(x + 3) = 14', s: 'ok', c: 'border-l-emerald-500', chip: 'bg-emerald-50 text-emerald-800 border-emerald-200' },
    { t: '2x + 3 = 14', s: 'Check this step', c: 'border-l-amber-500 ring-2 ring-amber-200', chip: 'bg-amber-50 text-amber-900 border-amber-300' },
    { t: '2x = 11', s: 'Follows from line 2', c: 'border-l-slate-400', chip: 'bg-slate-100 text-slate-700 border-slate-200' },
  ];
  return (
    <div aria-hidden="true" className="relative mx-auto w-full max-w-md">
      <div className="bob-slow absolute -right-2 -top-6 z-10 hidden sm:block">
        <div className={`${card} flex items-center gap-2 px-3 py-2`}>
          <span className="h-2 w-2 animate-pulse rounded-full bg-emerald-500" />
          <span className="text-xs font-semibold text-slate-700">Every line checked by exact maths</span>
        </div>
      </div>
      <div className={`${card} ring-gradient bob p-4 sm:p-5`}>
        <p className="text-xs font-semibold uppercase tracking-wider text-slate-500">Your working</p>
        <ol className="stagger mt-3 space-y-2">
          {lines.map((l, i) => (
            <li key={l.t} className={`rounded-xl border border-l-4 border-slate-200 bg-white px-3 py-2 ${l.c}`}>
              <div className="flex items-center gap-2">
                <span className="w-4 text-xs font-semibold text-slate-400">{i + 1}</span>
                <span className="text-slate-900"><Maths text={l.t} /></span>
              </div>
              <span className={`ml-6 mt-1 inline-block rounded-full border px-2 py-px text-[11px] font-semibold ${l.chip}`}>{l.s}</span>
            </li>
          ))}
        </ol>
        <div className="mt-4 flex items-start gap-2.5">
          <TutorAvatar size={40} mood="curious" />
          <p className="rounded-2xl rounded-tl-sm border border-indigo-100 bg-indigo-50 px-3 py-2 text-sm text-slate-800">
            Line 2 is where things change. Let us test an idea: work out <Maths text="3(x + 2)" /> when x = 1.
          </p>
        </div>
      </div>
      <div className="bob absolute -bottom-6 -left-4 hidden sm:block" style={{ animationDelay: '1.2s' }}>
        <div className={`${card} px-3 py-2`}>
          <p className="text-[11px] font-semibold uppercase tracking-wider text-slate-500">Evidence</p>
          <p className="text-xs font-semibold text-slate-800">Multiplies only the first term <span className="ml-1 rounded-full border border-blue-200 bg-blue-50 px-1.5 text-blue-800">leaning</span></p>
        </div>
      </div>
    </div>
  );
}

export default function HomeView({ onUpload, onType, onStart, loading }: Props) {
  const [topic, setTopic] = useState<Topic>('linear');
  const pickTopic = (t: Topic) => {
    setTopic(t);
    document.getElementById('demo')?.scrollIntoView({ behavior: 'smooth', block: 'start' });
  };

  return (
    <div className="mx-auto w-full max-w-6xl space-y-16 sm:space-y-24">
      {/* ---------------- hero */}
      <section className="relative overflow-hidden rounded-[2rem] border border-indigo-100 bg-gradient-to-br from-white via-indigo-50/60 to-violet-50/60 px-5 py-10 sm:px-10 sm:py-14">
        <MathBackdrop />
        <div className="relative grid items-center gap-12 lg:grid-cols-[1.1fr_1fr]">
          <div className="stagger text-center lg:text-left">
            <p className={eyebrow}><Sparkles aria-hidden="true" className="h-3.5 w-3.5" /> Class 10 maths · free · no sign-up</p>
            <h1 className="mt-4 text-4xl font-extrabold leading-tight tracking-tight text-slate-900 sm:text-5xl">
              Find where your thinking <span className={gradientText}>changed</span>
            </h1>
            <p className="mx-auto mt-4 max-w-xl text-base text-slate-600 sm:text-lg lg:mx-0">
              MANAN AI does not hand you the answer. It finds the first line that changed your solution, tests why,
              and helps you fix it yourself.
            </p>
            <div className="mt-7 flex flex-wrap items-center justify-center gap-3 lg:justify-start">
              <button type="button" className={`${btnPrimary} px-6 py-3 text-base`} onClick={onUpload} disabled={loading}>
                <Camera aria-hidden="true" className="h-5 w-5" /> Upload my working <span aria-hidden="true">→</span>
              </button>
              <button type="button" className={`${btnSecondary} px-5 py-3 text-base`} onClick={onType} disabled={loading}>
                <Keyboard aria-hidden="true" className="h-5 w-5" /> Type it instead
              </button>
            </div>
            <ul className="mt-6 flex flex-wrap justify-center gap-x-5 gap-y-2 text-sm text-slate-600 lg:justify-start">
              <li className="flex items-center gap-1.5"><EyeOff aria-hidden="true" className="h-4 w-4 text-indigo-500" /> Photos never stored</li>
              <li className="flex items-center gap-1.5"><ShieldCheck aria-hidden="true" className="h-4 w-4 text-indigo-500" /> Exact maths checks</li>
              <li className="flex items-center gap-1.5"><CheckCircle2 aria-hidden="true" className="h-4 w-4 text-indigo-500" /> Works on any phone</li>
            </ul>
          </div>
          <div className="page-enter" style={{ animationDelay: '200ms' }}><HeroPreview /></div>
        </div>
      </section>

      {/* ---------------- numbers */}
      <Reveal>
        <dl className="grid grid-cols-2 gap-3 sm:grid-cols-4">
          {STATS.map((s) => (
            <div key={s.label} className={`${card} px-4 py-5 text-center`}>
              <dt className="sr-only">{s.label}</dt>
              <dd className={`tile-num text-3xl font-extrabold ${gradientText}`}>{s.n}</dd>
              <dd className="mt-1 text-sm text-slate-600">{s.label}</dd>
            </div>
          ))}
        </dl>
      </Reveal>

      {/* ---------------- how it works */}
      <section id="how" aria-labelledby="how-heading" className="scroll-mt-28">
        <Reveal className="text-center">
          <p className={eyebrow}>How it works</p>
          <h2 id="how-heading" className="mt-3 text-3xl font-bold tracking-tight text-slate-900">From a wrong answer to a <span className={gradientText}>fixed idea</span></h2>
        </Reveal>
        <ol className="relative mt-10 grid gap-8 md:grid-cols-4 md:gap-5">
          <span aria-hidden="true" className="absolute left-[12%] right-[12%] top-7 hidden h-0.5 bg-gradient-to-r from-indigo-200 via-violet-300 to-indigo-200 md:block" />
          {HOW.map((h, i) => (
            <Reveal as="li" key={h.title} delay={i * 110} className="relative text-center">
              <span className="relative mx-auto flex h-14 w-14 items-center justify-center rounded-2xl bg-gradient-to-br from-indigo-500 to-violet-600 text-white shadow-lg shadow-indigo-500/30">
                <h.Icon aria-hidden="true" className="h-6 w-6" />
                <span className="absolute -right-2 -top-2 flex h-6 w-6 items-center justify-center rounded-full border-2 border-white bg-slate-900 text-xs font-bold text-white">{i + 1}</span>
              </span>
              <p className="mt-4 font-semibold text-slate-900">{h.title}</p>
              <p className="mx-auto mt-1 max-w-[16rem] text-sm text-slate-600">{h.body}</p>
            </Reveal>
          ))}
        </ol>
      </section>

      {/* ---------------- three kinds of mistake */}
      <section aria-labelledby="kinds-heading">
        <Reveal className="text-center">
          <p className={eyebrow}>Not every mistake is the same</p>
          <h2 id="kinds-heading" className="mt-3 text-3xl font-bold tracking-tight text-slate-900">Three kinds of mistake, <span className={gradientText}>three kinds of help</span></h2>
          <p className="mx-auto mt-3 max-w-2xl text-slate-600">A slip needs a second look. A wrong rule needs testing. A wrong method needs the situation, because re-checking the arithmetic will never find it.</p>
        </Reveal>
        <div className="mt-10 grid gap-5 md:grid-cols-3">
          {KINDS.map((k, i) => (
            <Reveal key={k.title} delay={i * 120} className={`${cardHover} p-6`}>
              <span className={`flex h-11 w-11 items-center justify-center rounded-xl bg-gradient-to-br ${k.tone} text-white shadow-md`}>
                <k.Icon aria-hidden="true" className="h-5 w-5" />
              </span>
              <h3 className="mt-4 text-lg font-semibold text-slate-900">{k.title}</h3>
              <p className="mt-1 text-sm text-slate-600">{k.body}</p>
              <p className="mt-3 rounded-lg bg-slate-50 px-3 py-2 font-mono text-xs text-slate-700">{k.eg}</p>
              <p className="mt-3 flex items-center gap-1.5 text-sm font-semibold text-indigo-700"><ArrowRight aria-hidden="true" className="h-4 w-4" /> {k.help}</p>
            </Reveal>
          ))}
        </div>
      </section>

      {/* ---------------- topics */}
      <section id="topics" aria-labelledby="topics-heading" className="scroll-mt-28">
        <Reveal className="text-center">
          <p className={eyebrow}>Topics</p>
          <h2 id="topics-heading" className="mt-3 text-3xl font-bold tracking-tight text-slate-900">Seven topics, <span className={gradientText}>every step checked</span></h2>
        </Reveal>
        <div className="mt-10 grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
          {TOPICS.map((t, i) => (
            <Reveal key={t.id} delay={(i % 3) * 90}>
              <button type="button" onClick={() => pickTopic(t.id)} disabled={loading}
                aria-label={`${t.title}: choose for the demo`}
                className={`${cardHover} group flex h-full w-full flex-col p-5 text-left focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-indigo-500`}>
                <span className="flex items-center gap-3">
                  <span className="flex h-10 w-10 items-center justify-center rounded-xl bg-indigo-50 text-indigo-700 transition-colors duration-300 group-hover:bg-gradient-to-br group-hover:from-indigo-500 group-hover:to-violet-600 group-hover:text-white">
                    <t.Icon aria-hidden="true" className="h-5 w-5" />
                  </span>
                  <span className="font-semibold text-slate-900">{t.title}</span>
                </span>
                <span className="mt-3 block text-sm text-slate-600"><Maths text={t.question} /></span>
                <span className="mt-auto pt-4 text-sm font-semibold text-indigo-700">
                  Try a demo student <span aria-hidden="true" className="inline-block transition-transform group-hover:translate-x-1">→</span>
                </span>
              </button>
            </Reveal>
          ))}
        </div>
      </section>

      {/* ---------------- demo */}
      <Reveal as="section" id="demo" className={`${card} ring-gradient scroll-mt-28 p-5 sm:p-8`}>
        <div className="flex flex-wrap items-center gap-4">
          <TutorAvatar size={64} mood="happy" />
          <div className="min-w-0 flex-1">
            <h2 id="demo-heading" className="text-2xl font-bold tracking-tight text-slate-900">Or try a demo student</h2>
            <p className="mt-1 text-sm text-slate-600">Pick a topic, then a student. Watch the tutor work one turn at a time.</p>
          </div>
        </div>
        <div className="mt-6"><DemoPicker onStart={onStart} disabled={loading} topic={topic} onTopic={setTopic} /></div>
      </Reveal>

      {/* ---------------- comparison */}
      <section aria-labelledby="why-heading">
        <Reveal className="text-center">
          <p className={eyebrow}>Why not just show the answer?</p>
          <h2 id="why-heading" className="mt-3 text-3xl font-bold tracking-tight text-slate-900">Seeing an answer is not the same as <span className={gradientText}>fixing an idea</span></h2>
        </Reveal>
        <div className="mt-10 grid gap-5 md:grid-cols-2">
          <Reveal className={`${card} p-6`}>
            <p className="font-semibold text-slate-500">A typical answer app</p>
            <ul className="mt-4 space-y-3">
              {COMPARE.them.map((t) => (
                <li key={t} className="flex items-start gap-2.5 text-slate-600">
                  <span className="mt-0.5 flex h-5 w-5 shrink-0 items-center justify-center rounded-full bg-slate-100"><X aria-hidden="true" className="h-3 w-3 text-slate-500" strokeWidth={3} /></span>{t}
                </li>
              ))}
            </ul>
          </Reveal>
          <Reveal delay={120} className={`${card} ring-gradient bg-gradient-to-br from-white to-indigo-50/70 p-6`}>
            <p className="flex items-center gap-2 font-semibold text-indigo-700"><TutorAvatar size={26} still /> MANAN AI</p>
            <ul className="mt-4 space-y-3">
              {COMPARE.us.map((t) => (
                <li key={t} className="flex items-start gap-2.5 text-slate-800">
                  <span className="mt-0.5 flex h-5 w-5 shrink-0 items-center justify-center rounded-full bg-gradient-to-br from-indigo-500 to-violet-600"><Check aria-hidden="true" className="h-3 w-3 text-white" strokeWidth={3} /></span>{t}
                </li>
              ))}
            </ul>
          </Reveal>
        </div>
      </section>

      {/* ---------------- call to action */}
      <Reveal as="section" className="relative overflow-hidden rounded-[2rem] bg-gradient-to-br from-indigo-600 via-indigo-600 to-violet-600 px-6 py-12 text-center text-white shadow-xl shadow-indigo-500/25 sm:px-12">
        <div aria-hidden="true" className="pointer-events-none absolute inset-0 opacity-20" style={{ backgroundImage: 'radial-gradient(white 1px, transparent 1px)', backgroundSize: '20px 20px' }} />
        <div className="relative flex flex-col items-center">
          <TutorAvatar size={80} mood="happy" />
          <h2 className="mt-4 text-3xl font-bold tracking-tight">Got a question wrong? Find out why.</h2>
          <p className="mt-2 max-w-xl text-indigo-100">It takes two photos and about a minute. Nothing is stored.</p>
          <div className="mt-6 flex flex-wrap justify-center gap-3">
            <button type="button" onClick={onUpload} disabled={loading}
              className="inline-flex items-center gap-2 rounded-xl bg-white px-6 py-3 text-base font-semibold text-indigo-700 shadow-lg transition-all hover:-translate-y-0.5 hover:shadow-xl focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-white focus-visible:ring-offset-2 focus-visible:ring-offset-indigo-600 disabled:opacity-50">
              <Camera aria-hidden="true" className="h-5 w-5" /> Start with a photo
            </button>
            <button type="button" onClick={onType} disabled={loading}
              className="inline-flex items-center gap-2 rounded-xl border border-white/40 bg-white/10 px-5 py-3 text-base font-semibold text-white backdrop-blur transition-all hover:-translate-y-0.5 hover:bg-white/20 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-white disabled:opacity-50">
              <Keyboard aria-hidden="true" className="h-5 w-5" /> Type instead
            </button>
          </div>
        </div>
      </Reveal>
    </div>
  );
}
