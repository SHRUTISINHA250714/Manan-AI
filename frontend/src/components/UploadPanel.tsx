import { useEffect, useRef, useState, type DragEvent } from 'react';
import { btnPrimary, btnSecondary, btnSmall, card } from '../ui';
import Spinner from './Spinner';

interface Props {
  onAnalyze: (question: File, attempt: File) => void;
  needsRetake: boolean;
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
  id: string;
  title: string;
  hint: string;
  file: File | null;
  error: string | null;
  disabled: boolean;
  onPick: (f: File) => void;
  onRemove: () => void;
}

function PhotoSlot({ id, title, hint, file, error, disabled, onPick, onRemove }: SlotProps) {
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
    <div className={`${card} flex min-w-0 flex-col p-4`}>
      <div className="mb-3">
        <h2 id={`${id}-title`} className="font-semibold text-slate-900">{title}</h2>
        <p className="text-sm text-slate-600">{hint}</p>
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
          className={`flex flex-1 flex-col items-center justify-center gap-3 rounded-xl border-2 border-dashed px-4 py-8 text-center transition-colors ${
            dragging ? 'border-indigo-500 bg-indigo-50' : 'border-slate-300 bg-slate-50'}`}
        >
          <span aria-hidden="true" className="text-3xl text-slate-400">⬆</span>
          <p className="text-sm text-slate-600"><span className="hidden sm:inline">Drag a photo here, or</span><span className="sm:hidden">Add a photo</span></p>
          <div className="flex flex-wrap justify-center gap-2">
            <button type="button" className={`${btnSmall} sm:hidden`} disabled={disabled} onClick={() => cameraRef.current?.click()}
              aria-describedby={`${id}-title`}>Take photo</button>
            <button type="button" className={btnSmall} disabled={disabled} onClick={() => browseRef.current?.click()}
              aria-describedby={`${id}-title`}>Browse files</button>
          </div>
          <p className="text-xs text-slate-500">JPEG, PNG, WebP or HEIC · up to 8 MB</p>
        </div>
      ) : (
        <div className="fade-in flex flex-1 flex-col gap-3">
          <div className="flex aspect-[4/3] items-center justify-center overflow-hidden rounded-xl border border-slate-200 bg-slate-100">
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
    </div>
  );
}

export default function UploadPanel({ onAnalyze, needsRetake, loading, onBack }: Props) {
  const [question, setQuestion] = useState<File | null>(null);
  const [attempt, setAttempt] = useState<File | null>(null);
  const [errors, setErrors] = useState<{ q: string | null; a: string | null }>({ q: null, a: null });

  const pick = (which: 'q' | 'a') => (f: File) => {
    const err = validate(f);
    setErrors((e) => ({ ...e, [which]: err }));
    if (!err) (which === 'q' ? setQuestion : setAttempt)(f);
  };

  return (
    <div className="mx-auto w-full max-w-4xl space-y-5">
      {needsRetake && !loading && (
        <div role="alert" className="fade-in rounded-xl border border-amber-300 bg-amber-50 px-4 py-3 text-sm text-amber-900">
          <span className="font-semibold">The photo was hard to read.</span> Please retake it in good light, flat and upright.
        </div>
      )}

      {loading ? (
        <div className={`${card} fade-in flex flex-col items-center gap-4 px-6 py-12 text-center`}>
          <Spinner className="text-indigo-600" />
          <div>
            <p className="font-semibold text-slate-900">Reading your handwriting…</p>
            <p className="mt-1 text-sm text-slate-600">This usually takes a few seconds. Next, you will check every line.</p>
          </div>
          <div className="h-1.5 w-full max-w-xs overflow-hidden rounded-full bg-slate-200" aria-hidden="true">
            <div className="h-full w-1/3 animate-pulse rounded-full bg-indigo-500" />
          </div>
        </div>
      ) : (
        <div className="grid gap-4 md:grid-cols-2">
          <PhotoSlot id="question" title="1. The question" hint="The printed or written question." file={question}
            error={errors.q} disabled={loading} onPick={pick('q')} onRemove={() => setQuestion(null)} />
          <PhotoSlot id="attempt" title="2. Your working" hint="Every line of your attempt, top to bottom." file={attempt}
            error={errors.a} disabled={loading} onPick={pick('a')} onRemove={() => setAttempt(null)} />
        </div>
      )}

      <details className={`${card} px-4 py-3 text-sm text-slate-700`}>
        <summary className="cursor-pointer font-medium text-slate-900">Tips for a readable photo</summary>
        <ul className="mt-2 list-disc space-y-1 pl-5">
          <li>Good light, no shadow across the page.</li>
          <li>Page flat and upright, filling most of the frame.</li>
          <li>One step per line, so each line can be checked.</li>
          <li>Cross out mistakes with a single line; crossed-out work is ignored.</li>
        </ul>
      </details>

      <div className="flex flex-col-reverse gap-3 sm:flex-row sm:justify-between">
        <button type="button" className={btnSecondary} onClick={onBack} disabled={loading}>
          <span aria-hidden="true">←</span> Back
        </button>
        <button type="button" className={btnPrimary} disabled={!question || !attempt || loading}
          onClick={() => question && attempt && onAnalyze(question, attempt)}>
          {loading ? <Spinner label="Reading…" /> : <>Read my working <span aria-hidden="true">→</span></>}
        </button>
      </div>
      <p className="text-center text-xs text-slate-500">Photos are sent once for reading and are never stored.</p>
    </div>
  );
}
