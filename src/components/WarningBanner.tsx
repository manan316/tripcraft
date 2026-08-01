/**
 * WarningBanner — displays edge-case warnings from the backend.
 */

interface WarningBannerProps {
  warnings: string[];
}

export default function WarningBanner({ warnings }: WarningBannerProps) {
  if (!warnings || warnings.length === 0) return null;

  return (
    <div
      className="bg-amber-50 border border-amber-200 rounded-xl p-4 mb-4 animate-fade-in"
      role="alert"
      aria-live="polite"
    >
      <div className="flex items-start gap-2">
        <span className="text-amber-500 text-lg flex-shrink-0">⚠️</span>
        <div>
          <h4 className="font-semibold text-amber-800 text-sm mb-1">
            Heads up
          </h4>
          <ul className="text-sm text-amber-700 space-y-1">
            {warnings.map((warning, idx) => (
              <li key={idx}>• {warning}</li>
            ))}
          </ul>
        </div>
      </div>
    </div>
  );
}
