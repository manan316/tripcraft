/**
 * DisambiguationList — shows Nominatim candidate matches for user selection.
 */

import type { GeocodingCandidate } from '../types';

interface DisambiguationListProps {
  candidates: GeocodingCandidate[];
  onSelect: (candidate: GeocodingCandidate) => void;
  onCancel: () => void;
}

export default function DisambiguationList({
  candidates,
  onSelect,
  onCancel,
}: DisambiguationListProps) {
  return (
    <div className="animate-fade-up">
      <div className="card-glass p-6 max-w-lg mx-auto">
        <h3 className="font-display text-xl font-semibold mb-2">
          Multiple matches found
        </h3>
        <p className="text-gray-500 text-sm mb-4">
          We found several places matching your search. Please select the correct one:
        </p>

        <ul className="space-y-2" role="listbox" aria-label="Destination candidates">
          {candidates.map((candidate, idx) => (
            <li key={candidate.place_id || idx}>
              <button
                type="button"
                onClick={() => onSelect(candidate)}
                className="w-full text-left p-3 rounded-xl border-2 border-gray-100 bg-white
                           hover:border-teal-300 hover:bg-teal-50 transition-all duration-200
                           focus:outline-none focus:ring-2 focus:ring-teal-500"
                id={`candidate-${idx}`}
                role="option"
              >
                <div className="font-medium text-charcoal">
                  {candidate.display_name}
                </div>
                <div className="text-xs text-gray-400 mt-1">
                  {candidate.osm_type} · {candidate.address_type}
                  {candidate.importance > 0 && ` · relevance: ${Math.round(candidate.importance * 100)}%`}
                </div>
              </button>
            </li>
          ))}
        </ul>

        <button
          type="button"
          onClick={onCancel}
          className="btn-ghost mt-4 w-full text-center"
          id="cancel-disambiguation"
        >
          ← Try a different search
        </button>
      </div>
    </div>
  );
}
