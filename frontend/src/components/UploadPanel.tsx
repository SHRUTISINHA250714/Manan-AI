import { useEffect, useRef, useState, type DragEvent } from 'react';
import { Camera, Check, FileText, FolderOpen, ImagePlus, Rows3, Scissors, Sun, type LucideIcon } from 'lucide-react';
import { btnPrimary, btnSecondary, btnSmall, card } from '../ui';
import Spinner from './Spinner';
import { preparePhoto, QUALITY_TEXT, RETAKE_TEXT, type Prepared } from '../lib/photo';
import TutorAvatar from './TutorAvatar';

interface Props {
  onAnalyze: (question: File, attempt: File, attemptUrl: string | null) => void;
  needsRetake: boolean;
  retakeReason?: string;
  loading: boolean;
  onBack: () => void;
}

const TYPES = ['image/jpeg', 'image/png', 'image/webp', 'image/heic', 'image/heif'];
const MAX_BYTES = 8 * 1024 * 1024;              // same limit as the server

function validate(f: File): string | null {
  if (!TYPES.includes(f.type)) {
    return /\.(heic|heif)$/i.test(f.name)
      ? 'This browser cannot read HEIC photos. Please export the photo as JPEG and try again.'
      : 'Please choose a JPEG, PNG, WebP or HEIC photo.';
  }
  if (f.size > MAX_BYTES) return `This photo is ${(f.size / 1048576).toFixed(1)} MB. The limit is 8 MB.`;
  return null;
}

const isHeic = (f: File) => f.type === 'image/heic' || f.type === 'image/heif';

interface SlotProps {
  n: number;
  icon: LucideIcon;
  id: string;
  title: string;
  hint: string;
  file: File | null;
  error: string | null;
  warning: string;
  disabled: boolean;
  onPick: (f: File) => void;
  onRemove: () => void;
}

function PhotoSlot({ n, icon: Icon, id, title, hint, file, error, warning, disabled, onPick, onRemove }: SlotProps) {
  const browseRef = useRef<HTMLInputElement>(null);
  const cameraRef = useRef<HTMLInputElement>(null);
  const [dragging, setDragging] = useState(false);
  const [url, setUrl] = useState<string | null>(null);

  useEffect(() => {                                 // preview only; the image is never stored
    if (!file || isHeic(file)) { setUrl(null); return; }
    const u = URL.createObjectURL(file);
    setUrl(u);
    return () => URL.revokeObjectURL(u);
  }, [file]);

  const take = (list: FileList | null) => { if (list && list[0]) onPick(list[0]); };
  const onDrop = (e: DragEvent) => { e.preventDefault(); setDragging(false); if (!disabled) take(e.dataTransfer.files); };

  return (
    <div className={`${card} flex min-w-0 flex-col p-5 transition-shadow duration-300 ${file ? 'ring-2 ring-emerald-200' : ''}`}>
      <div className="mb-4 flex items-center gap-3">
        <span aria-hidden="true" className={`flex h-10 w-10 shrink-0 items-center justify-center rounded-xl text-white shadow-md transition-all duration-300 ${
          file ? 'bg-gradient-to-br from-emerald-500 to-teal-500' : 'bg-gradient-to-br from-indigo-500 to-violet-600'}`}>
          {file ? <Check className="pop-in h-5 w-5" strokeWidth={3} /> : <Icon className="h-5 w-5" />}
        </span>
        <div className="min-w-0">
          <h2 id={`${id}-title`} className="font-semibold text-slate-900"><span className="sr-only">{n}. </span>{title}</h2>
          <p className="text-sm text-slate-600">{hint}</p>
        </div>
      </div>
      <input ref={browseRef} id={`${id}-browse`} type="file" accept={TYPES.join(',')} className="sr-only" tabIndex={-1}
        onChange={(e) => { take(e.target.files); e.target.value = ''; }} />
      <input ref={cameraRef} type="file" accept="image/*" capture="environment" className="sr-only" tabIndex={-1}
        onChange={(e) => { take(e.target.files); e.target.value = ''; }} />

      {!file ? (
        <div
          onDragOver={(e) => { e.preventDefault(); setDragging(true); }}
          onDragLeave={() => setDragging(false)}
          onDrop={onDrop}
          className={`group flex flex-1 flex-col items-center justify-center gap-3 rounded-2xl border-2 border-dashed px-4 py-10 text-center transition-all duration-200 ${
            dragging ? 'scale-[1.01] border-indigo-500 bg-indigo-50' : 'border-indigo-200 bg-gradient-to-b from-indigo-50/40 to-white hover:border-indigo-400'}`}
        >
          <span aria-hidden="true" className={`flex h-14 w-14 items-center justify-center rounded-full bg-white text-indigo-600 shadow-md ring-1 ring-indigo-100 transition-transform duration-300 ${dragging ? 'scale-110' : 'group-hover:-translate-y-1'}`}>
            <ImagePlus className="h-7 w-7" />
          </span>
          <p className="text-sm text-slate-600"><span className="hidden sm:inline">Drag a photo here, or</span><span className="sm:hidden">Add a photo</span></p>
          <div className="flex flex-wrap justify-center gap-2">
            <button type="button" className={`${btnSmall} sm:hidden`} disabled={disabled} onClick={() => cameraRef.current?.click()}
              aria-describedby={`${id}-title`}><Camera aria-hidden="true" className="h-3.5 w-3.5" />Take photo</button>
            <button type="button" className={btnSmall} disabled={disabled} onClick={() => browseRef.current?.click()}
              aria-describedby={`${id}-title`}><FolderOpen aria-hidden="true" className="h-3.5 w-3.5" />Browse files</button>
          </div>
          <p className="text-xs text-slate-500">JPEG, PNG, WebP or HEIC · up to 8 MB</p>
        </div>
      ) : (
        <div className="fade-in flex flex-1 flex-col gap-3">
          <div className="flex aspect-[4/3] items-center justify-center overflow-hidden rounded-2xl border border-slate-200 bg-slate-100 shadow-inner">
            {url
              ? <img src={url} alt={`Preview: ${title}`} className="h-full w-full object-contain" />
              : <span className="px-3 text-center text-sm text-slate-600">Photo ready (no preview for HEIC)</span>}
          </div>
          <div className="flex min-w-0 items-center gap-2">
            <p className="min-w-0 flex-1 truncate text-sm text-slate-700" title={file.name}>{file.name}</p>
            <button type="button" className={btnSmall} disabled={disabled} onClick={() => browseRef.current?.click()}
              aria-label={`Replace ${title}`}>Replace</button>
            <button type="button" className={btnSmall} disabled={disabled} onClick={onRemove}
              aria-label={`Remove ${title}`}>Remove</button>
          </div>
        </div>
      )}
      {error && <p role="alert" className="mt-2 text-sm text-red-700">{error}</p>}
      {!error && warning && (
        <p role="status" data-role="quality-warning" className="fade-in mt-2 rounded-lg border border-amber-300 bg-amber-50 px-3 py-2 text-sm text-amber-900">
          {warning} You can still use it, but a clearer photo means fewer lines to check.
        </p>
      )}
    </div>
  );
}

export default function UploadPanel({ onAnalyze, needsRetake, retakeReason = '', loading, onBack }: Props) {
  const [question, setQuestion] = useState<File | null>(null);
  const [attempt, setAttempt] = useState<File | null>(null);
  const [prepared, setPrepared] = useState<{ q: Prepared | null; a: Prepared | null }>({ q: null, a: null });
  const [errors, setErrors] = useState<{ q: string | null; a: string | null }>({ q: null, a: null });

  // Each photo is straightened, shrunk and contrast-stretched in the browser as soon as it is picked; a dark or
  // blurry photo gets a warning while the student can still retake it.
  const pick = (which: 'q' | 'a') => (f: File) => {
    const err = validate(f);
    setErrors((e) => ({ ...e, [which]: err }));
    if (err) return;
    (which === 'q' ? setQuestion : setAttempt)(f);
    setPrepared((p) => ({ ...p, [which]: null }));
    preparePhoto(f).then((pr) => setPrepared((p) => ({ ...p, [which]: pr })));
  };
  const drop = (which: 'q' | 'a') => () => {
    (which === 'q' ? setQuestion : setAttempt)(null);
    setPrepared((p) => ({ ...p, [which]: null }));
  };
  const ready = !!question && !!attempt && !!prepared.q && !!prepared.a;

  return (
    <div className="mx-auto w-full max-w-5xl space-y-5">
      {needsRetake && !loading && (
        <div role="alert" className="fade-in rounded-xl border border-amber-300 bg-amber-50 px-4 py-3 text-sm text-amber-900">
          <span className="font-semibold">The photo was hard to read.</span>{' '}
          {RETAKE_TEXT[retakeReason] ?? 'Please retake it in good light, flat and upright.'}
        </div>
      )}

      {loading ? (
        <div className={`${card} fade-in flex flex-col items-center gap-5 px-6 py-12 text-center`}>
          <TutorAvatar size={96} mood="thinking" />
          <div>
            <p className="text-lg font-semibold text-slate-900">Reading your handwriting…</p>
            <p className="mt-1 text-sm text-slate-600">This usually takes a few seconds. Next, you will check every line.</p>
          </div>
          <ol className="stagger flex flex-wrap justify-center gap-2 text-xs font-medium text-slate-600" aria-hidden="true">
            <li className="rounded-full border border-indigo-200 bg-indigo-50 px-3 py-1 text-indigo-700">Reading the question</li>
            <li className="rounded-full border border-slate-200 bg-white px-3 py-1">Reading each line</li>
            <li className="rounded-full border border-slate-200 bg-white px-3 py-1">Getting ready to check</li>
          </ol>
          <div className="h-1.5 w-full max-w-xs overflow-hidden rounded-full bg-slate-200" aria-hidden="true">
            <div className="bar-shimmer h-full w-2/3 rounded-full" />
          </div>
        </div>
      ) : (
        <div className="stagger grid gap-5 md:grid-cols-2">
          <PhotoSlot n={1} icon={FileText} id="question" title="The question" hint="The printed or written question." file={question}
            error={errors.q} warning={QUALITY_TEXT[prepared.q?.quality ?? 'ok']} disabled={loading} onPick={pick('q')} onRemove={drop('q')} />
          <PhotoSlot n={2} icon={Rows3} id="attempt" title="Your working" hint="Every line of your attempt, top to bottom." file={attempt}
            error={errors.a} warning={QUALITY_TEXT[prepared.a?.quality ?? 'ok']} disabled={loading} onPick={pick('a')} onRemove={drop('a')} />
        </div>
      )}

      <section aria-label="Tips for a readable photo" className={`${card} p-4`}>
        <p className="text-xs font-semibold uppercase tracking-wider text-slate-500">Tips for a readable photo</p>
        <ul className="mt-3 grid gap-3 text-sm text-slate-700 sm:grid-cols-2 lg:grid-cols-4">
          {[
            { Icon: Sun, t: 'Good light, no shadow across the page.' },
            { Icon: FileText, t: 'Page flat and upright, filling most of the frame.' },
            { Icon: Rows3, t: 'One step per line, so each line can be checked.' },
            { Icon: Scissors, t: 'Cross out mistakes with one line; they are ignored.' },
          ].map(({ Icon, t }) => (
            <li key={t} className="flex items-start gap-2.5">
              <span aria-hidden="true" className="flex h-8 w-8 shrink-0 items-center justify-center rounded-lg bg-indigo-50 text-indigo-600"><Icon className="h-4 w-4" /></span>
              <span>{t}</span>
            </li>
          ))}
        </ul>
      </section>

      <div className="flex flex-col-reverse gap-3 sm:flex-row sm:justify-between">
        <button type="button" className={btnSecondary} onClick={onBack} disabled={loading}>
          <span aria-hidden="true">←</span> Back
        </button>
        <button type="button" className={btnPrimary} disabled={!ready || loading}
          onClick={() => ready && onAnalyze(prepared.q!.file, prepared.a!.file, prepared.a!.url)}>
          {loading ? <Spinner label="Reading…" /> : <>Read my working <span aria-hidden="true">→</span></>}
        </button>
      </div>
      <p className="text-center text-xs text-slate-500">Photos are sent once for reading and are never stored.</p>
    </div>
  );
}
