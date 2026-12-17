import { btnSmall } from '../ui';

interface Props { error: string | null; onRetry: (() => void) | null; onDismiss?: () => void }

export default function ErrorBanner({ error, onRetry, onDismiss }: Props) {
  if (!error) return null;
  return (
    <div role="alert" className="fade-in mx-auto mb-4 flex w-full max-w-6xl flex-wrap items-start gap-3 rounded-xl border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-900">
      <span aria-hidden="true" className="mt-0.5 font-bold">!</span>
      <p className="min-w-0 flex-1 break-words">
        <span className="font-semibold">Something went wrong. </span>
        {error}
      </p>
      <div className="flex gap-2">
        {onRetry && <button type="button" className={btnSmall} onClick={onRetry}>Retry</button>}
        {onDismiss && (
          <button type="button" className={btnSmall} onClick={onDismiss} aria-label="Dismiss error">Dismiss</button>
        )}
      </div>
    </div>
  );
}
