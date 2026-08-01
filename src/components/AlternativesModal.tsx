/**
 * AlternativesModal — shows 3 swap alternatives for a stop.
 */

import type { AlternativeStop } from '../types';
import { CATEGORY_ICONS } from '../types';

interface AlternativesModalProps {
  isOpen: boolean;
  alternatives: AlternativeStop[];
  stopName: string;
  onSelect: (alternative: AlternativeStop) => void;
  onClose: () => void;
  isLoading: boolean;
}

export default function AlternativesModal({
  isOpen,
  alternatives,
  stopName,
  onSelect,
  onClose,
  isLoading,
}: AlternativesModalProps) {
  if (!isOpen) return null;

  return (
    <div
      className="fixed inset-0 z-50 flex items-center justify-center p-4"
      role="dialog"
      aria-modal="true"
      aria-label={`Alternatives for ${stopName}`}
    >
      {/* Backdrop */}
      <div
        className="absolute inset-0 bg-black/40 backdrop-blur-sm"
        onClick={onClose}
      />

      {/* Modal */}
      <div className="relative card-glass p-6 max-w-md w-full animate-slide-up">
        <h3 className="font-display text-xl font-semibold mb-1">
          Swap "{stopName}"
        </h3>
        <p className="text-sm text-gray-500 mb-4">
          Choose an alternative nearby place:
        </p>

        {isLoading ? (
          <div className="space-y-3">
            <div className="skeleton h-16 w-full" />
            <div className="skeleton h-16 w-full" />
            <div className="skeleton h-16 w-full" />
          </div>
        ) : alternatives.length === 0 ? (
          <p className="text-sm text-gray-500 py-4 text-center">
            No alternatives available for this category in the area.
          </p>
        ) : (
          <ul className="space-y-2">
            {alternatives.map((alt) => (
              <li key={alt.osm_id}>
                <button
                  onClick={() => onSelect(alt)}
                  className="w-full text-left p-3 rounded-xl border-2 border-gray-100 bg-white
                             hover:border-teal-300 hover:bg-teal-50 transition-all duration-200
                             focus:outline-none focus:ring-2 focus:ring-teal-500"
                  id={`alt-${alt.osm_id}`}
                >
                  <div className="flex items-center gap-2">
                    <span>{CATEGORY_ICONS[alt.category] || '📍'}</span>
                    <span className="font-medium">{alt.name}</span>
                  </div>
                  {alt.description && (
                    <p className="text-xs text-gray-500 mt-1 ml-7">
                      {alt.description}
                    </p>
                  )}
                  <div className="text-xs text-gray-400 mt-1 ml-7">
                    Quality score: {Math.round(alt.score * 100)}%
                  </div>
                </button>
              </li>
            ))}
          </ul>
        )}

        <button
          onClick={onClose}
          className="btn-ghost mt-4 w-full text-center"
          id="close-alternatives"
        >
          Cancel
        </button>
      </div>
    </div>
  );
}
